"""Focused tests of inherited AwoX transport safeguards with interface stubs."""
import asyncio
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

MAC = "A4:C1:38:00:11:22"
KEY = bytes.fromhex("886ab80ea30c27f04ca42d1b4b449e73")
FRAME = bytes.fromhex("48154400004ee44a254fac3eefb7630b032fef76")


@pytest.fixture
def env(monkeypatch):
    def module(name, **attrs):
        mod = ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
        return mod

    package = "_awox_device_test"
    module(package, __path__=[str(Path(__file__).parents[1] / "custom_components" / "telink_mesh")])
    module("bleak", BleakClient=Mock())
    module("bleak.backends")
    module("bleak.backends.characteristic", BleakGATTCharacteristic=SimpleNamespace)
    module("bleak.exc", BleakError=type("BleakError", (Exception,), {}))
    module("bleak_retry_connector", BleakClientWithServiceCache=Mock(), establish_connection=AsyncMock())
    module("homeassistant")
    module("homeassistant.components", bluetooth=SimpleNamespace())
    module("homeassistant.core", HomeAssistant=SimpleNamespace, callback=lambda fn: fn)
    dev = importlib.import_module(package + ".device")
    lamp = dev.AwoxLamp(SimpleNamespace(), MAC, "TestMesh", "secret12", keep_connected=False)
    client = SimpleNamespace(
        is_connected=True, write_gatt_char=AsyncMock(), disconnect=AsyncMock(),
        services=SimpleNamespace(get_characteristic=Mock(return_value="characteristic")),
    )
    lamp._client, lamp._session_key = client, KEY
    yield SimpleNamespace(dev=dev, lamp=lamp, client=client)
    for name in list(sys.modules):
        if name.startswith(package + "."):
            sys.modules.pop(name)


def test_no_power_to_unknown_destination(env):
    async def scenario():
        with pytest.raises(env.dev.AwoxAddressUnconfirmed):
            await env.lamp._write_command(env.dev.telink.C_POWER, b"\x01\x00\x00")
        env.client.write_gatt_char.assert_not_awaited()
        await env.lamp._write_command(env.dev.telink.C_REQUEST_STATUS, b"\x10")
        env.client.write_gatt_char.assert_awaited_once()
    asyncio.run(scenario())


def test_notification_rejects_stale_client_and_corruption(env):
    env.lamp._on_notify(SimpleNamespace(), None, bytearray(FRAME))
    assert env.lamp.mesh_id is None
    corrupt = bytearray(FRAME)
    corrupt[10] ^= 0xff
    env.lamp._on_notify(env.client, None, corrupt)
    assert env.lamp.mesh_id is None
    env.lamp._on_notify(env.client, None, bytearray(FRAME))
    assert env.lamp.mesh_id == 18028


def test_stale_disconnect_cannot_clear_current_session(env):
    env.lamp._on_disconnected(SimpleNamespace())
    assert env.lamp.connected and env.lamp._client is env.client


def test_cleanup_retains_client_until_confirmed(env):
    async def scenario():
        with pytest.raises(env.dev.AwoxError):
            await env.lamp._disconnect()
        assert env.lamp._client is env.client
        assert env.lamp._cleanup_failed and not env.lamp.connected
        env.client.is_connected = False
        await env.lamp._disconnect()
        assert env.lamp._client is None and not env.lamp._cleanup_failed
    asyncio.run(scenario())


def test_truncated_pair_reply_rejected(env):
    async def scenario():
        env.client.read_gatt_char = AsyncMock(return_value=b"\x0d\x01")
        env.lamp._session_key = None
        with pytest.raises(env.dev.AwoxError):
            await env.lamp._pair(env.client)
        assert env.lamp._session_key is None
    asyncio.run(scenario())
