"""Bounded Bluetooth session for the experimental Briloner profile."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from . import briloner, telink
from .auth_probe import AuthProfileError, AuthRejected, AuthReplyError, credential_bytes
from .gatt_probe import ProbeCleanupError, ProbeError, normalize_address


_LOGGER = logging.getLogger(__name__)


class AddressUnconfirmed(ProbeError):
    """No unambiguous individual address and power status were received."""


class NotificationUnavailable(ProbeError):
    """No usable notification subscription."""


class BrilonerSession:
    def __init__(
        self, address: str, name: str, password: str, expected_id: int | None,
        on_update: Callable[[], None], on_disconnect: Callable[[], None],
        *, discovery_window: float = 4.0, detail_window: float = 2.0,
    ) -> None:
        self.mac = normalize_address(address)
        self._name = credential_bytes(name)
        self._password = credential_bytes(password)
        self.expected_id = expected_id
        self._on_update = on_update
        self._on_disconnect = on_disconnect
        self.discovery_window = discovery_window
        self.detail_window = detail_window
        self.client: Any = None
        self._key: bytes | None = None
        self.mesh_id: int | None = None
        self.online: briloner.OnlineReport | None = None
        self.detail: briloner.DetailReport | None = None
        self.notify_mode = "none"
        self._candidates: dict[int, briloner.OnlineReport] = {}
        self._detail_event = asyncio.Event()
        self._pending_detail = False
        self._close_failed = False
        self._closing = False
        self.rejected_packets = 0

    @property
    def connected(self) -> bool:
        return bool(self.client and self.client.is_connected and self._key and self.mesh_id is not None
                    and len(self._candidates) == 1 and self.mesh_id in self._candidates)

    def disconnected(self, client: Any) -> None:
        if client is not self.client or self._closing:
            return
        self._key = None
        self.mesh_id = None
        self.online = None
        self.detail = None
        self.notify_mode = "none"
        self._on_disconnect()

    def _notify(self, client: Any, data: bytearray) -> None:
        if client is not self.client or self._key is None or not client.is_connected:
            return
        report = briloner.decode_report(self._key, self.mac, bytes(data))
        if report is None:
            self.rejected_packets += 1
            return
        if isinstance(report, briloner.OnlineReport):
            self._candidates[report.mesh_id] = report
            if self.mesh_id is not None and len(self._candidates) > 1:
                self._on_update()
                return
            if self.mesh_id == report.mesh_id:
                self.online = report
                self._on_update()
        elif self.mesh_id is not None and (
            report.mesh_id == self.mesh_id or (report.mesh_id == 0 and self._pending_detail)
        ):
            self.detail = report
            self._detail_event.set()
            self._on_update()

    async def open(self, make_client: Callable[[Callable[[Any], None]], Any]) -> None:
        if self.client is not None or self._close_failed:
            raise ProbeCleanupError("Previous connection was not cleared")
        client = make_client(self.disconnected)
        self.client = client
        try:
            async with asyncio.timeout(30):
                await client.connect()
                if not client.is_connected:
                    raise ProbeError("Not connected")
                service = client.services.get_service(telink.SERVICE_UUID)
                if service is None:
                    raise AuthProfileError("Missing Telink service")
                pair = service.get_characteristic(telink.PAIR_CHAR_UUID)
                status = service.get_characteristic(telink.STATUS_CHAR_UUID)
                command = service.get_characteristic(telink.COMMAND_CHAR_UUID)
                if (pair is None or status is None or command is None
                    or not {"read", "write"}.issubset(pair.properties)
                    or not {"notify", "write"}.issubset(status.properties)
                    or "write" not in command.properties):
                    raise AuthProfileError("Missing required Telink characteristic properties")
                challenge = telink.new_session_random()
                await client.write_gatt_char(pair, telink.make_pair_packet(self._name, self._password, challenge), response=True)
                await asyncio.sleep(0.3)
                reply = bytes(await client.read_gatt_char(pair))
                if reply[:1] == bytes((telink.PAIR_FAILED,)):
                    raise AuthRejected("Mesh credentials rejected")
                if not 9 <= len(reply) <= 20 or reply[0] != telink.PAIR_OK:
                    raise AuthReplyError("Invalid authentication reply")
                self._key = telink.make_session_key(self._name, self._password, challenge, reply[1:9])
                await self._subscribe(client, status)
                # Enabling status notifications is not a lighting command.
                await client.write_gatt_char(status, b"\x01", response=True)
                await asyncio.sleep(self.discovery_window)
                if not client.is_connected or self._key is None or len(self._candidates) != 1:
                    _LOGGER.warning("Briloner address validation failed: candidates=%d; rejected_notifications=%d; notify_mode=%s",
                                    len(self._candidates), self.rejected_packets, self.notify_mode)
                    raise AddressUnconfirmed("Expected exactly one valid online mesh address")
                address, online = next(iter(self._candidates.items()))
                if self.expected_id is not None and address != self.expected_id:
                    raise AddressUnconfirmed("Reported mesh address changed")
                self.mesh_id, self.online = address, online
                self._on_update()
                # Directed status query only after the individual address is known.
                await self.refresh()
        except BaseException:
            await self.close()
            raise

    async def _subscribe(self, client: Any, status: Any) -> None:
        try:
            await client.start_notify(status, lambda _sender, data: self._notify(client, data))
            self.notify_mode = "standard"
        except Exception as err:
            if any(d.uuid.lower() == "00002902-0000-1000-8000-00805f9b34fb" for d in status.descriptors):
                raise NotificationUnavailable("Standard notification subscription failed") from err
            # ESPHome missing-CCCD workaround, as in the inherited AwoX driver.
            # Only use the private API if cleanup registration is available.
            backend = getattr(client, "_backend", None)
            api = getattr(backend, "_client", None)
            address = getattr(backend, "_address_as_int", None)
            cancels = getattr(backend, "_notify_cancels", None)
            if api is None or address is None or not isinstance(cancels, dict) or not hasattr(api, "bluetooth_gatt_start_notify"):
                raise NotificationUnavailable("No supported notification path") from err
            cancels[status.handle] = await api.bluetooth_gatt_start_notify(
                address, status.handle, lambda _h, data: self._notify(client, data), 10.0
            )
            self.notify_mode = "esphome-raw"

    async def send(self, command: int, data: bytes) -> None:
        client, key, address = self.client, self._key, self.mesh_id
        if not self.connected or client is None or key is None or address is None:
            raise AddressUnconfirmed("No validated connection or destination")
        if len(self._candidates) != 1 or address not in self._candidates:
            raise AddressUnconfirmed("Mesh address no longer unambiguous")
        packet = briloner.command_packet(key, self.mac, address, command, data)
        async with asyncio.timeout(10):
            await client.write_gatt_char(telink.COMMAND_CHAR_UUID, packet, response=True)

    async def refresh(self) -> None:
        self._detail_event.clear()
        # Retain the last received detail while waiting, avoiding a spurious RGB
        # mode during the read. Clear it if the read cannot confirm fresh state.
        self._pending_detail = True
        try:
            await self.send(*briloner.status_query())
            try:
                async with asyncio.timeout(self.detail_window):
                    await self._detail_event.wait()
            except TimeoutError:
                # A missing detail report is not a fabricated state update.
                self.detail = None
                self._on_update()
        except Exception:
            self.detail = None
            self._on_update()
            raise
        finally:
            self._pending_detail = False

    async def close(self) -> None:
        client = self.client
        self._closing = True
        self._key = None
        self.mesh_id = None
        self.online = None
        self.detail = None
        self._candidates.clear()
        self.notify_mode = "none"
        if client is None:
            self._closing = False
            return
        try:
            async with asyncio.timeout(10):
                await client.disconnect()
                if client.is_connected:
                    raise ProbeCleanupError("Client still connected")
        except BaseException as err:
            # Keep the client reference until explicit cleanup succeeds.
            self._close_failed = True
            raise ProbeCleanupError("Disconnection could not be confirmed") from err
        else:
            self.client = None
            self._close_failed = False
        finally:
            self._closing = False
            self._on_update()
