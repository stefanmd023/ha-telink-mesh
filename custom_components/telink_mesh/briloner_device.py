"""Home Assistant lifecycle for the Briloner profile."""
from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging

from bleak import BleakClient
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .auth_probe import AuthProfileError, AuthRejected
from .briloner_session import AddressUnconfirmed, BrilonerSession, NotificationUnavailable
from .const import PROFILE_BRILONER
from .discovery import profile_for
from .deferred_refresh import DeferredRefresh
from .gatt_probe import ProbeCleanupError, ProbeNotFound

_LOGGER = logging.getLogger(__name__)


class BrilonerLamp:
    def __init__(self, hass: HomeAssistant, mac: str, name: str, password: str,
                 mesh_id: int | None = None, rgbw: bool = False) -> None:
        self.hass = hass
        self.mac = mac
        self._name = name
        self._password = password
        self.mesh_id = mesh_id
        self.rgbw = rgbw
        self.via: str | None = None
        self._session: BrilonerSession | None = None
        self._lock = asyncio.Lock()
        self._task: asyncio.Task | None = None
        self._stopping = True
        self._blocked = False
        self._listeners: list[Callable[[], None]] = []
        self._refresh = DeferredRefresh(
            self._lock,
            lambda coro: self.hass.async_create_background_task(coro, "telink_mesh settled status"),
            self._update,
        )

    @property
    def connected(self) -> bool:
        return bool(self._session and self._session.connected)

    @property
    def online(self):
        return self._session.online if self.connected else None

    @property
    def detail(self):
        return self._session.detail if self.connected else None

    @property
    def notify_mode(self) -> str:
        return self._session.notify_mode if self._session else "none"

    @property
    def refresh_pending(self) -> bool:
        return self._refresh.pending

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _update(self) -> None:
        for listener in list(self._listeners):
            listener()

    def _disconnected(self) -> None:
        self._refresh.cancel()
        self._update()
        self._schedule()

    async def _open(self) -> None:
        info = bluetooth.async_last_service_info(self.hass, self.mac, connectable=True)
        device = bluetooth.async_ble_device_from_address(self.hass, self.mac, connectable=True)
        if info is None or device is None:
            raise ProbeNotFound("No connectable advertisement")
        if profile_for(info) != PROFILE_BRILONER:
            raise AuthProfileError("Manufacturer identifier changed")
        self.via = info.source
        self._refresh.cancel()
        if self._session is not None:
            await self._session.close()
        session = BrilonerSession(
            self.mac, self._name, self._password, self.mesh_id,
            self._update, self._disconnected,
        )
        self._session = session
        await session.open(lambda callback: BleakClient(device, disconnected_callback=callback))
        self.mesh_id = session.mesh_id
        _LOGGER.info("Briloner validated individual address; notification mode=%s; detail=%s",
                     session.notify_mode, session.detail is not None)
        self._update()

    async def async_probe(self) -> dict:
        try:
            async with self._lock:
                await self._open()
                return {"mesh_id": self.mesh_id, "notify_mode": self.notify_mode,
                        "detail": self.detail is not None}
        finally:
            await self.async_stop()

    async def async_start(self) -> None:
        self._stopping = False
        self._blocked = False
        self._schedule()

    def _schedule(self) -> None:
        if self._stopping or self._blocked or self.connected:
            return
        if self._task is not None and not self._task.done():
            return
        self._task = self.hass.async_create_background_task(self._reconnect(), "telink_mesh reconnect")

    async def _reconnect(self) -> None:
        delay = 2
        try:
            while not self._stopping and not self._blocked and not self.connected:
                try:
                    async with self._lock:
                        if not self._stopping and not self.connected:
                            await self._open()
                except (AuthRejected, AuthProfileError, ProbeCleanupError, AddressUnconfirmed, NotificationUnavailable) as err:
                    self._blocked = True
                    _LOGGER.warning("Briloner reconnect stopped: %s", type(err).__name__)
                    return
                except Exception as err:
                    _LOGGER.debug("Briloner reconnect failed: %s", type(err).__name__)
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 60)
        finally:
            self._task = None
            if not self._stopping and not self._blocked and not self.connected:
                self._schedule()

    async def async_commands(self, commands: list[tuple[int, bytes]]) -> None:
        async with self._lock:
            session = self._session
            if self._stopping or session is None or not session.connected:
                raise HomeAssistantError("No verified Briloner session")
            if not commands:
                return
            self._refresh.cancel()
            try:
                for command, data in commands:
                    await session.send(command, data)
            except Exception as err:
                # Do not automatically resend a lighting command after an uncertain write.
                raise HomeAssistantError(f"Briloner command failed: {type(err).__name__}") from err
            finally:
                # Even a partially completed batch may have changed the lamp. Read
                # its settled state once, without resending the lighting command.
                if not self._stopping and session.connected and self._session is session:
                    self._refresh.schedule(
                        session.refresh,
                        lambda: not self._stopping and self._session is session and session.connected,
                    )

    async def async_stop(self) -> None:
        self._stopping = True
        self._refresh.cancel()
        task, self._task = self._task, None
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, ProbeCleanupError):
                # Explicitly retry cleanup below if cancellation interrupted disconnect.
                pass
        async with self._lock:
            if self._session:
                await self._session.close()
                self._session = None
        self._update()
