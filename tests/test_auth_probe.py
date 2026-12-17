"""Offline authentication-probe tests. No real Bluetooth or HA required."""

import asyncio
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

# Load the pure helper modules without importing the Home Assistant component.
pkg = ModuleType("_auth_probe_test")
pkg.__path__ = [str(Path(__file__).parents[1] / "custom_components/telink_mesh")]
sys.modules[pkg.__name__] = pkg
probe = importlib.import_module("_auth_probe_test.auth_probe")
telink = importlib.import_module("_auth_probe_test.telink")
gatt = importlib.import_module("_auth_probe_test.gatt_probe")

MAC = "A4:C1:38:00:11:22"
NAME = "TestMesh"
PASSWORD = "secret12"
SUCCESS = bytes.fromhex("0d1112131415161718")


class FakeClient:
    def __init__(self):
        self.is_connected = False
        self.connect = AsyncMock(side_effect=self._connect)
        self.disconnect = AsyncMock(side_effect=self._disconnect)
        self.write_gatt_char = AsyncMock()
        self.read_gatt_char = AsyncMock(return_value=SUCCESS)
        self.start_notify = AsyncMock()
        self.pair = AsyncMock()
        self.char = SimpleNamespace(uuid=telink.PAIR_CHAR_UUID, properties=["read", "write"])
        self.service = SimpleNamespace(get_characteristic=Mock(return_value=self.char))
        self.services = SimpleNamespace(get_service=Mock(return_value=self.service))
        self._backend = SimpleNamespace()

    async def _connect(self):
        self.is_connected = True

    async def _disconnect(self):
        self.is_connected = False


def run(client, **kwargs):
    return asyncio.run(probe.probe_authentication(
        MAC, NAME, PASSWORD, lambda _: object(), lambda _: client,
        reply_delay=0, **kwargs,
    ))


def no_control(client):
    client.start_notify.assert_not_called()
    client.pair.assert_not_called()
    for call in client.write_gatt_char.await_args_list:
        assert call.args[0] is client.char
        assert call.args[1][0] == 0x0C
        assert len(call.args[1]) == 17
        assert call.kwargs == {"response": True}


def test_acceptance(monkeypatch):
    client = FakeClient()
    challenge = bytes.fromhex("0102030405060708")
    monkeypatch.setattr(telink, "new_session_random", lambda: challenge)
    result = run(client)
    assert result == {"backend": "SimpleNamespace"}
    client.services.get_service.assert_called_once_with(telink.SERVICE_UUID)
    client.service.get_characteristic.assert_called_once_with(telink.PAIR_CHAR_UUID)
    client.write_gatt_char.assert_awaited_once_with(
        client.char, bytes.fromhex("0c0102030405060708227dd77afdb4fc31"), response=True
    )
    client.read_gatt_char.assert_awaited_once_with(client.char)
    client.disconnect.assert_awaited_once()
    assert not client.is_connected
    no_control(client)


@pytest.mark.parametrize("reply", [SUCCESS + bytes(8), SUCCESS + bytes(11)])
def test_padded_reply(reply):
    client = FakeClient()
    client.read_gatt_char.return_value = reply
    assert run(client)["backend"] == "SimpleNamespace"
    no_control(client)


def test_rejection_no_retry():
    client = FakeClient()
    client.read_gatt_char.return_value = b"\x0e"
    with pytest.raises(probe.AuthRejected):
        run(client)
    client.write_gatt_char.assert_awaited_once()
    client.read_gatt_char.assert_awaited_once()
    client.disconnect.assert_awaited_once()
    no_control(client)


@pytest.mark.parametrize("reply", [b"", b"\x0d", b"\x0d" + bytes(7), b"\x09" + bytes(8), SUCCESS + bytes(12)])
def test_invalid_reply(reply):
    client = FakeClient()
    client.read_gatt_char.return_value = reply
    with pytest.raises(probe.AuthReplyError):
        run(client)
    client.disconnect.assert_awaited_once()
    no_control(client)


@pytest.mark.parametrize("bad", ["", "a" * 17, "é" * 9, "a\x00b"])
def test_invalid_credentials(bad):
    resolver = Mock()
    factory = Mock()
    with pytest.raises(ValueError):
        asyncio.run(probe.probe_authentication(MAC, bad, PASSWORD, resolver, factory))
    resolver.assert_not_called()
    factory.assert_not_called()


def test_not_found():
    factory = Mock()
    with pytest.raises(gatt.ProbeNotFound):
        asyncio.run(probe.probe_authentication(MAC, NAME, PASSWORD, lambda _: None, factory))
    factory.assert_not_called()


@pytest.mark.parametrize("missing", ["service", "characteristic", "properties"])
def test_wrong_profile_never_writes(missing):
    client = FakeClient()
    if missing == "service":
        client.services.get_service.return_value = None
    elif missing == "characteristic":
        client.service.get_characteristic.return_value = None
    else:
        client.char.properties = ["read", "write-without-response"]
    with pytest.raises(probe.AuthProfileError):
        run(client)
    client.write_gatt_char.assert_not_called()
    client.read_gatt_char.assert_not_called()
    client.disconnect.assert_awaited_once()


def test_timeout():
    client = FakeClient()

    async def slow_read(*args):
        await asyncio.sleep(10)

    client.read_gatt_char.side_effect = slow_read
    with pytest.raises(TimeoutError):
        run(client, timeout=0.01)
    client.disconnect.assert_awaited_once()
    no_control(client)


def test_connect_failure():
    client = FakeClient()
    client.connect.side_effect = RuntimeError("connect failed")
    with pytest.raises(RuntimeError):
        run(client)
    client.write_gatt_char.assert_not_called()
    client.disconnect.assert_awaited_once()


def test_cancelled_read():
    async def scenario():
        client = FakeClient()
        started = asyncio.Event()

        async def slow_read(*args):
            started.set()
            await asyncio.sleep(10)

        client.read_gatt_char.side_effect = slow_read
        task = asyncio.create_task(probe.probe_authentication(
            MAC, NAME, PASSWORD, lambda _: object(), lambda _: client, reply_delay=0
        ))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        client.disconnect.assert_awaited_once()
        no_control(client)

    asyncio.run(scenario())


def test_cleanup_failure():
    client = FakeClient()
    client.disconnect.side_effect = RuntimeError("disconnect failed")
    with pytest.raises(gatt.ProbeCleanupError):
        run(client)
    no_control(client)
