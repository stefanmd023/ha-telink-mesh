"""Synthetic protocol fixtures for the experimental Briloner profile."""
import importlib
from pathlib import Path
import sys
from types import ModuleType

import pytest

pkg = ModuleType("_briloner_tests")
pkg.__path__ = [str(Path(__file__).parents[1] / "custom_components/telink_mesh")]
sys.modules[pkg.__name__] = pkg
p = importlib.import_module("_briloner_tests.briloner")
t = importlib.import_module("_briloner_tests.telink")

KEY = bytes.fromhex("886ab80ea30c27f04ca42d1b4b449e73")
MAC = "A4:C1:38:00:11:22"


def encrypted_report(header, payload):
    nonce = t._reversed_mac(MAC)[:3] + header
    return header + t._checksum(KEY, nonce, payload)[:2] + t._crypt(KEY, nonce, payload)


def test_online_and_checksum():
    frame = encrypted_report(bytes.fromhex("0102030000"), bytes.fromhex("dc110207013240000000000000"))
    result = p.decode_report(KEY, MAC, frame)
    assert result == p.OnlineReport(7, True, 50)
    corrupt = bytearray(frame)
    corrupt[12] ^= 0x80
    assert p.decode_report(KEY, MAC, bytes(corrupt)) is None
    assert p.decode_report(KEY, MAC, frame[:-1]) is None


def test_detail():
    frame = encrypted_report(bytes.fromhex("0102030700"), bytes.fromhex("eb110240321122330044ff0000"))
    assert p.decode_report(KEY, MAC, frame) == p.DetailReport(7, 50, (17, 34, 51, 68), 0, 4, 255)


def test_wrong_vendor():
    frame = encrypted_report(bytes.fromhex("0102030000"), bytes.fromhex("dc600107013240000000000000"))
    assert p.decode_report(KEY, MAC, frame) is None


@pytest.mark.parametrize("dest", [0, 256, 0x8001, 0xffff, -1])
def test_no_unsafe_destination(dest):
    with pytest.raises(ValueError):
        p.command_packet(KEY, MAC, dest, *p.power(True))


def test_vendor_and_command_payload():
    seq = bytes.fromhex("0a0b0c")
    packet = p.command_packet(KEY, MAC, 7, *p.color(50, (1, 2, 3, 0)), seq=seq)
    nonce = t._reversed_mac(MAC)[:4] + b"\x01" + seq
    clear = t._crypt(KEY, nonce, packet[5:])
    assert clear == bytes.fromhex("0700f1110232010203000000000000")
    assert packet[3:5] == t._checksum(KEY, nonce, clear)[:2]
    assert p.power(True) == (0xf0, b"\x01\x00\x00")
    assert p.brightness(50) == (0xf1, bytes((50, 0, 0, 0, 0, 0, 0, 1)))


def test_disallowed_command():
    with pytest.raises(ValueError):
        p.command_packet(KEY, MAC, 7, 0xe0, b"\xff\xff")


def test_unknown_power_state():
    frame = encrypted_report(bytes.fromhex("0102030000"), bytes.fromhex("dc11020701327f000000000000"))
    assert p.decode_report(KEY, MAC, frame) is None


def test_separate_white():
    assert p.white(50) == (0xf1, bytes((50, 0, 0, 0, 0, 255, 0, 0)))
    assert p.status_query() == (0xea, b"\x10")
    frame = encrypted_report(bytes.fromhex("0102030700"), bytes.fromhex("eb110240640000001affff0000"))
    detail = p.decode_report(KEY, MAC, frame)
    assert detail.white_mode and detail.white_level == 255 and detail.yellow == 26
    assert detail.white_brightness == 255


def test_white_brightness_combines_master_and_channel():
    detail = p.DetailReport(7, 50, (0, 0, 0, 128), 0, 4, 255)
    assert detail.white_mode and detail.white_brightness == 64


def test_mixed_color_rejected():
    with pytest.raises(ValueError):
        p.color(100, (255, 0, 0, 255))
    with pytest.raises(ValueError):
        p.command_packet(KEY, MAC, 7, p.ATTRIBUTES, bytes((100, 255, 0, 0, 0, 255, 0, 0)))


@pytest.mark.parametrize("payload", ["db110232112233004400000000", "eb110240321122330044ff0002", "eb110240ff1122330044ff0000"])
def test_wrong_detail_layout_or_subtype(payload):
    frame = encrypted_report(bytes.fromhex("0102030700"), bytes.fromhex(payload))
    assert p.decode_report(KEY, MAC, frame) is None
