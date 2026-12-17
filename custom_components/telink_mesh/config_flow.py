"""Config flow for Telink Mesh."""

from __future__ import annotations

import asyncio

import logging
from typing import Any

from bleak import BleakClient

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
    async_ble_device_from_address,
    async_last_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_KEEP_CONNECTED,
    CONF_MESH_ID,
    CONF_MESH_NAME,
    CONF_MESH_PASSWORD,
    CONF_TEST,
    DOMAIN,
    TELINK_MANUFACTURER_ID,
    BRILONER_MANUFACTURER_ID,
    CONF_PROFILE,
    PROFILE_BRILONER,
    CONF_WHITE_MODE,
    CONF_ISOLATED,
    LEGACY_DOMAIN,
    DEFAULT_BRILONER_MESH_NAME,
    DEFAULT_BRILONER_MESH_PASSWORD,
)
from .device import AwoxAuthError, AwoxLamp, AwoxNotFound
from .discovery import has_legacy_entry, profile_for
from .briloner_device import BrilonerLamp
from .briloner_session import AddressUnconfirmed, NotificationUnavailable
from .auth_probe import (
    AuthProfileError,
    AuthRejected,
    AuthReplyError,
    credential_bytes,
    probe_authentication,
)
from .gatt_probe import ProbeCleanupError, ProbeNotFound, normalize_address, probe_gatt

_LOGGER = logging.getLogger(__name__)


def _is_telink(info: BluetoothServiceInfoBleak) -> bool:
    return profile_for(info) == "awox"



def _hand_over(hass, lamp: AwoxLamp) -> None:
    """Keep the probe connection open so async_setup_entry can adopt it (no reconnect gap)."""
    pending = hass.data.setdefault(DOMAIN, {}).setdefault("pending", {})
    old = pending.pop(lamp.mac, None)
    if old is not None and old is not lamp:
        hass.async_create_task(old.async_stop())
    pending[lamp.mac] = lamp

    async def _expire() -> None:
        await asyncio.sleep(120)
        if pending.get(lamp.mac) is lamp:
            pending.pop(lamp.mac)
            await lamp.async_stop()

    hass.async_create_background_task(_expire(), f"telink_mesh pending {lamp.mac}")


class TelinkMeshConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._discovered: dict[str, BluetoothServiceInfoBleak] = {}
        self._address: str | None = None

    def _legacy_configured(self, address: str) -> bool:
        return has_legacy_entry(self.hass.config_entries.async_entries(LEGACY_DOMAIN), address)

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        address = discovery_info.address.upper()
        if (discovery_info.name or "").lower() == "unpaired":
            return self.async_abort(reason="unpaired")
        profile = profile_for(discovery_info)
        if profile is None:
            return self.async_abort(reason="unsupported_profile")
        if self._legacy_configured(address):
            return self.async_abort(reason="legacy_configured")
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()
        self._address = address
        self._discovered[address] = discovery_info
        family = "Briloner / LIVARNO" if profile == PROFILE_BRILONER else "AwoX / EGLO"
        self.context["title_placeholders"] = {"name": f"{family} ({address})"}
        if profile == PROFILE_BRILONER:
            return await self.async_step_briloner_credentials()
        return await self.async_step_credentials()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_menu(
            step_id="user", menu_options=["awox", "briloner", "gatt_probe", "auth_probe"]
        )

    async def async_step_gatt_probe(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Explicit transport-only test; never create a config entry."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                address = normalize_address(user_input[CONF_ADDRESS])
            except ValueError:
                errors[CONF_ADDRESS] = "invalid_address"
            else:
                if self._legacy_configured(address):
                    return self.async_abort(reason="legacy_configured")
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                try:
                    result = await probe_gatt(
                        address,
                        lambda mac: async_ble_device_from_address(
                            self.hass, mac, connectable=True
                        ),
                        BleakClient,
                    )
                except ProbeNotFound:
                    errors["base"] = "not_found"
                except ProbeCleanupError:
                    _LOGGER.warning("GATT diagnostic: disconnection could not be confirmed")
                    return self.async_abort(reason="gatt_cleanup_failed")
                except TimeoutError:
                    errors["base"] = "gatt_timeout"
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("GATT diagnostic failed: %s", type(err).__name__)
                    errors["base"] = "gatt_failed"
                else:
                    services = result["services"]
                    _LOGGER.warning("Read-only GATT diagnostic: %s", result)
                    return self.async_abort(
                        reason="gatt_probe_complete",
                        description_placeholders={
                            "backend": result["backend"],
                            "services": str(len(services)),
                            "characteristics": str(sum(len(s["characteristics"]) for s in services)),
                        },
                    )
        return self.async_show_form(
            step_id="gatt_probe",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): str}),
            errors=errors,
        )

    async def async_step_auth_probe(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """One explicitly requested legacy mesh login, without device setup."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                address = normalize_address(user_input[CONF_ADDRESS])
            except ValueError:
                errors[CONF_ADDRESS] = "invalid_address"
            for field in (CONF_MESH_NAME, CONF_MESH_PASSWORD):
                try:
                    credential_bytes(user_input[field])
                except ValueError:
                    errors[field] = "auth_credential_length"

            if not errors:
                if self._legacy_configured(address):
                    return self.async_abort(reason="legacy_configured")
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                # Do not authenticate an arbitrary manually selected BLE device.
                info = async_last_service_info(self.hass, address, connectable=True)
                if info is None:
                    errors["base"] = "not_found"
                elif profile_for(info) != PROFILE_BRILONER:
                    errors["base"] = "auth_profile_mismatch"
                else:
                    try:
                        result = await probe_authentication(
                            address,
                            user_input[CONF_MESH_NAME],
                            user_input[CONF_MESH_PASSWORD],
                            lambda mac: async_ble_device_from_address(
                                self.hass, mac, connectable=True
                            ),
                            BleakClient,
                        )
                    except ProbeNotFound:
                        errors["base"] = "not_found"
                    except ProbeCleanupError:
                        _LOGGER.warning("Mesh authentication diagnostic: disconnection unconfirmed")
                        return self.async_abort(reason="gatt_cleanup_failed")
                    except AuthProfileError:
                        errors["base"] = "auth_profile_mismatch"
                    except AuthRejected:
                        _LOGGER.info("Mesh authentication diagnostic: credentials rejected")
                        errors["base"] = "invalid_auth"
                    except AuthReplyError:
                        _LOGGER.warning("Mesh authentication diagnostic: unexpected or truncated reply")
                        errors["base"] = "auth_reply_invalid"
                    except TimeoutError:
                        errors["base"] = "gatt_timeout"
                    except Exception as err:  # noqa: BLE001
                        # Do not log exceptions or packet data: they may contain secrets.
                        _LOGGER.warning("Mesh authentication diagnostic failed: %s", type(err).__name__)
                        errors["base"] = "auth_failed"
                    else:
                        _LOGGER.warning(
                            "Mesh authentication diagnostic: accepted; backend=%s; disconnected",
                            result["backend"],
                        )
                        return self.async_abort(
                            reason="auth_probe_complete",
                            description_placeholders={"backend": result["backend"]},
                        )

        return self.async_show_form(
            step_id="auth_probe",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ADDRESS): str,
                    vol.Required(CONF_MESH_NAME): str,
                    vol.Required(CONF_MESH_PASSWORD): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_briloner(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Select a connectable Briloner candidate, or enter its address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                address = normalize_address(user_input[CONF_ADDRESS])
            except ValueError:
                errors[CONF_ADDRESS] = "invalid_address"
            else:
                if self._legacy_configured(address):
                    return self.async_abort(reason="legacy_configured")
                info = async_last_service_info(self.hass, address, connectable=True)
                if info is None:
                    errors["base"] = "not_found"
                elif profile_for(info) != PROFILE_BRILONER:
                    errors["base"] = "auth_profile_mismatch"
                else:
                    await self.async_set_unique_id(address)
                    self._abort_if_unique_id_configured()
                    self._address = address
                    self._discovered[address] = info
                    return await self.async_step_briloner_credentials()
        current = self._async_current_ids(include_ignore=False)
        options = {
            info.address.upper(): f"Briloner / LIVARNO ({info.address.upper()}, RSSI {info.rssi})"
            for info in async_discovered_service_info(self.hass, connectable=True)
            if profile_for(info) == PROFILE_BRILONER
            and info.address.upper() not in current
            and not self._legacy_configured(info.address)
        }
        field = vol.Required(CONF_ADDRESS, default=next(iter(options))) if len(options) == 1 else vol.Required(CONF_ADDRESS)
        return self.async_show_form(
            step_id="briloner",
            data_schema=vol.Schema({field: vol.In(options) if options else str}),
            errors=errors,
        )

    async def async_step_briloner_credentials(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """User-confirmed login and individual-address verification; no power writes."""
        assert self._address is not None
        address = self._address
        errors: dict[str, str] = {}
        if self._legacy_configured(address):
            return self.async_abort(reason="legacy_configured")
        if user_input is not None:
            for field in (CONF_MESH_NAME, CONF_MESH_PASSWORD):
                try:
                    credential_bytes(user_input[field])
                except ValueError:
                    errors[field] = "auth_credential_length"
            if not user_input[CONF_ISOLATED]:
                errors[CONF_ISOLATED] = "isolation_required"
            if not errors:
                self._abort_if_unique_id_configured()
                lamp = BrilonerLamp(
                    self.hass, address, user_input[CONF_MESH_NAME],
                    user_input[CONF_MESH_PASSWORD], rgbw=user_input[CONF_WHITE_MODE],
                )
                try:
                    result = await lamp.async_probe()
                except AuthRejected:
                    errors["base"] = "invalid_auth"
                except AuthProfileError:
                    errors["base"] = "auth_profile_mismatch"
                except ProbeNotFound:
                    errors["base"] = "not_found"
                except NotificationUnavailable:
                    errors["base"] = "notification_unavailable"
                except AddressUnconfirmed:
                    errors["base"] = "address_unconfirmed"
                except ProbeCleanupError:
                    return self.async_abort(reason="gatt_cleanup_failed")
                except Exception as err:
                    _LOGGER.warning("Briloner setup failed: %s", type(err).__name__)
                    errors["base"] = "briloner_failed"
                else:
                    return self.async_create_entry(
                        title="Briloner RGB + White" if user_input[CONF_WHITE_MODE] else "Briloner RGB",
                        data={
                            CONF_ADDRESS: address,
                            CONF_MESH_NAME: user_input[CONF_MESH_NAME],
                            CONF_MESH_PASSWORD: user_input[CONF_MESH_PASSWORD],
                            CONF_MESH_ID: result["mesh_id"],
                            CONF_PROFILE: PROFILE_BRILONER,
                            CONF_WHITE_MODE: user_input[CONF_WHITE_MODE],
                        },
                    )
        return self.async_show_form(
            step_id="briloner_credentials",
            data_schema=vol.Schema({
                vol.Required(CONF_MESH_NAME, default=DEFAULT_BRILONER_MESH_NAME): str,
                vol.Required(CONF_MESH_PASSWORD, default=DEFAULT_BRILONER_MESH_PASSWORD): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Required(CONF_ISOLATED, default=False): bool,
                vol.Required(CONF_WHITE_MODE, default=False): bool,
            }),
            description_placeholders={"address": address},
            errors=errors,
        )

    async def async_step_awox(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._address = user_input[CONF_ADDRESS].upper()
            if self._legacy_configured(self._address):
                return self.async_abort(reason="legacy_configured")
            info = async_last_service_info(self.hass, self._address, connectable=True)
            if info is None or not _is_telink(info):
                return self.async_abort(reason="unsupported_profile")
            self._discovered[self._address] = info
            await self.async_set_unique_id(self._address)
            self._abort_if_unique_id_configured()
            return await self.async_step_credentials()

        current = self._async_current_ids(include_ignore=False)
        self._discovered.clear()
        for info in async_discovered_service_info(self.hass, connectable=True):
            if (
                _is_telink(info)
                and info.address.upper() not in current
                and not self._legacy_configured(info.address)
            ):
                self._discovered[info.address.upper()] = info

        if not self._discovered:
            return self.async_abort(reason="no_devices_found")

        options = {
            addr: f"AwoX / EGLO ({addr}, RSSI {info.rssi})"
            for addr, info in self._discovered.items()
        }
        return self.async_show_form(
            step_id="awox",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(options)}),
        )

    async def async_step_credentials(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        assert self._address
        if self._legacy_configured(self._address):
            return self.async_abort(reason="legacy_configured")
        info = self._discovered.get(self._address)
        placeholders = {
            "address": self._address,
            "via": info.source if info else "?",
            "rssi": str(info.rssi) if info else "?",
        }

        if user_input is not None:
            data = {
                CONF_ADDRESS: self._address,
                CONF_MESH_NAME: user_input[CONF_MESH_NAME],
                CONF_MESH_PASSWORD: user_input[CONF_MESH_PASSWORD],
                CONF_KEEP_CONNECTED: user_input[CONF_KEEP_CONNECTED],
            }
            for field in (CONF_MESH_NAME, CONF_MESH_PASSWORD):
                try:
                    credential_bytes(data[field])
                except ValueError:
                    errors[field] = "auth_credential_length"
            if not errors and user_input[CONF_TEST]:
                lamp = AwoxLamp(
                    self.hass, self._address, data[CONF_MESH_NAME], data[CONF_MESH_PASSWORD],
                    keep_connected=False,
                )
                try:
                    result = await lamp.async_probe(keep=True)
                except AwoxNotFound:
                    errors["base"] = "not_found"
                except AwoxAuthError:
                    errors["base"] = "invalid_auth"
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("AwoX setup probe failed: %s", type(err).__name__)
                    errors["base"] = "cannot_connect"
                else:
                    _LOGGER.info("AwoX setup probe completed; notification mode=%s", result.get("notify_mode"))
                    if result.get("mesh_id") is not None:
                        data[CONF_MESH_ID] = result["mesh_id"]
                    _hand_over(self.hass, lamp)

            if not errors:
                return self.async_create_entry(
                    title=f"AwoX / EGLO {self._address[-5:]}",
                    data=data,
                )

        len16 = vol.All(str, vol.Length(min=1, max=16))  # mesh name
        schema = vol.Schema(
            {
                vol.Required(CONF_MESH_NAME): len16,
                vol.Required(CONF_MESH_PASSWORD): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Required(CONF_KEEP_CONNECTED, default=True): bool,
                vol.Required(CONF_TEST, default=True): bool,
            }
        )
        return self.async_show_form(
            step_id="credentials",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )
