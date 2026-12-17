"""Experimental Briloner light; state reflects only received reports."""
from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ATTR_RGB_COLOR, ATTR_RGBW_COLOR, ColorMode, LightEntity
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo

from . import briloner
from .briloner_device import BrilonerLamp
from .const import DOMAIN


class BrilonerLight(LightEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False

    def __init__(self, lamp: BrilonerLamp, title: str) -> None:
        self._lamp = lamp
        self._attr_unique_id = f"{lamp.mac}_light"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, lamp.mac)},
            connections={(CONNECTION_BLUETOOTH, lamp.mac)},
            name=title, manufacturer="Briloner / LIVARNO",
            model="Legacy Telink (experimental)",
        )
        self._attr_color_mode = ColorMode.RGBW if lamp.rgbw else ColorMode.RGB
        self._attr_supported_color_modes = {self._attr_color_mode}

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._lamp.add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return self._lamp.connected and self._lamp.online is not None

    @property
    def is_on(self) -> bool | None:
        report = self._lamp.online
        return report.on if report else None

    @property
    def brightness(self) -> int | None:
        report = self._lamp.online
        return round(report.brightness * 255 / 100) if report else None

    @property
    def rgb_color(self) -> tuple[int, int, int] | None:
        report = self._lamp.detail
        return report.rgbw[:3] if report and not self._lamp.rgbw else None

    @property
    def rgbw_color(self) -> tuple[int, int, int, int] | None:
        report = self._lamp.detail
        return report.rgbw if report and self._lamp.rgbw else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"connected": self._lamp.connected, "via": self._lamp.via,
                "mesh_id": self._lamp.mesh_id, "notify_mode": self._lamp.notify_mode,
                "detail_received": self._lamp.detail is not None, "experimental": True}

    async def async_turn_on(self, **kwargs: Any) -> None:
        commands = []
        if not self.is_on:
            commands.append(briloner.power(True))
        value = kwargs.get(ATTR_BRIGHTNESS, self.brightness)
        percent = max(1, min(100, round(value * 100 / 255))) if value is not None else 100
        if self._lamp.rgbw and ATTR_RGBW_COLOR in kwargs:
            commands.append(briloner.color(percent, tuple(kwargs[ATTR_RGBW_COLOR])))
        elif ATTR_RGB_COLOR in kwargs:
            commands.append(briloner.color(percent, (*kwargs[ATTR_RGB_COLOR], 0)))
        elif ATTR_BRIGHTNESS in kwargs:
            commands.append(briloner.brightness(percent))
        if commands:
            await self._lamp.async_commands(commands)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._lamp.async_commands([briloner.power(False)])
