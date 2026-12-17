"""Briloner legacy Telink profile; protocol facts independently implemented.

Reference: TelinkPP revision d238fdfdbbcbe3af82b227508b103f1ae9e0a2c6,
telink_light.h/.cxx and telink_mesh.h/.cxx (GPL-3.0; no code imported).
All command layouts require physical validation on the target RGBW controller.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import telink

VENDOR = 0x0211
POWER = 0xF0
ATTRIBUTES = 0xF1
STATUS_QUERY = 0xEA
DETAIL_REPORT = 0xEB


@dataclass(frozen=True)
class OnlineReport:
    mesh_id: int
    on: bool
    brightness: int


@dataclass(frozen=True)
class DetailReport:
    mesh_id: int
    brightness: int
    rgbw: tuple[int, int, int, int]
    yellow: int
    device_type: int
    mode: int

    @property
    def white_mode(self) -> bool:
        return not any(self.rgbw[:3]) and bool(self.rgbw[3] or self.yellow)

    @property
    def white_level(self) -> int:
        return self.rgbw[3]

    @property
    def white_brightness(self) -> int:
        return round(self.brightness * self.white_level / 100)


def valid_id(mesh_id: int) -> bool:
    # Reference implementation reports single-byte individual addresses.
    return 1 <= mesh_id <= 255


def decode_report(key: bytes, mac: str, encrypted: bytes) -> OnlineReport | DetailReport | None:
    if len(encrypted) != 20:
        return None
    packet, valid = telink.decrypt_packet(key, mac, encrypted)
    if not valid or packet[8:10] != VENDOR.to_bytes(2, "little"):
        return None
    if packet[7] == telink.C_ONLINE_STATUS_REPORT:
        address = packet[10]
        # Only known power flags; do not infer unknown status layouts.
        if not valid_id(address) or packet[12] > 100 or packet[13] not in (0x40, 0x41):
            return None
        return OnlineReport(address, packet[13] == 0x40, packet[12])
    if packet[7] == DETAIL_REPORT:
        # Briloner Control 1.84: 0xEB subtype 0 is device state.
        address = int.from_bytes(packet[3:5], "little")
        if (address != 0 and not valid_id(address)) or packet[19] != 0 or packet[11] > 100:
            return None
        return DetailReport(address, packet[11], (packet[12], packet[13], packet[14], packet[16]),
                            packet[15], packet[10] >> 4, packet[17])
    return None


def power(on: bool) -> tuple[int, bytes]:
    return POWER, bytes((int(on), 0, 0))


def brightness(value: int) -> tuple[int, bytes]:
    if not 0 <= value <= 100:
        raise ValueError("Brightness must be 0–100")
    return ATTRIBUTES, bytes((value, 0, 0, 0, 0, 0, 0, 1))


def color(value: int, rgbw: tuple[int, int, int, int]) -> tuple[int, bytes]:
    if not 0 <= value <= 100 or len(rgbw) != 4 or any(not 0 <= channel <= 255 for channel in rgbw):
        raise ValueError("Invalid color or brightness")
    r, g, b, w = rgbw
    if w and (r or g or b):
        raise ValueError("Simultaneous RGB and white is not supported by this profile")
    return ATTRIBUTES, bytes((value, r, g, b, 0, w, 0, 0))


def white(value: int) -> tuple[int, bytes]:
    # Full W channel, with intensity controlled by the master dimmer.
    return color(value, (0, 0, 0, 255))


def status_query() -> tuple[int, bytes]:
    return STATUS_QUERY, b"\x10"


def command_packet(key: bytes, mac: str, dest: int, command: int, data: bytes, seq: bytes | None = None) -> bytes:
    if not valid_id(dest):
        raise ValueError("Unverified individual mesh destination")
    if command == POWER:
        valid = data in (b"\x00\x00\x00", b"\x01\x00\x00")
    elif command == ATTRIBUTES:
        valid = len(data) == 8 and data[0] <= 100 and data[4] == 0 and data[6] == 0 and (
            (data[7] == 0 and not (data[5] and any(data[1:4])))
            or (data[7] == 1 and not any(data[1:7]))
        )
    else:
        valid = command == STATUS_QUERY and data == b"\x10"
    if not valid:
        raise ValueError("Unsupported Briloner command or payload")
    return telink.make_command_packet(key, mac, dest, command, data, seq=seq, vendor=VENDOR)
