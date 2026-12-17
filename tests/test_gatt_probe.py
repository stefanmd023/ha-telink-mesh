"""Offline transport tests; no HA installation or real Bluetooth required."""

import asyncio
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

_path = Path(__file__).parents[1] / "custom_components/telink_mesh/gatt_probe.py"
_spec = importlib.util.spec_from_file_location("gatt_probe", _path)
probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe)

MAC = "A4:C1:38:00:11:22"


class FakeClient:
    def __init__(self):
        self.is_connected = False
        self.connect = AsyncMock(side_effect=self._connect)
        self.disconnect = AsyncMock(side_effect=self._disconnect)
        self.write_gatt_char = AsyncMock()
        self.read_gatt_char = AsyncMock()
        self.start_notify = AsyncMock()
        self.pair = AsyncMock()
        self.services = [SimpleNamespace(
            uuid="service",
            characteristics=[SimpleNamespace(
                uuid="characteristic", handle=7, properties=["write", "read"],
                descriptors=[SimpleNamespace(uuid="descriptor", handle=8)],
            )],
        )]

    async def _connect(self):
        self.is_connected = True

    async def _disconnect(self):
        self.is_connected = False


def assert_no_io(client):
    client.write_gatt_char.assert_not_called()
    client.read_gatt_char.assert_not_called()
    client.start_notify.assert_not_called()
    client.pair.assert_not_called()


def test_success():
    client = FakeClient()
    device = object()
    resolver = Mock(return_value=device)
    factory = Mock(return_value=client)
    result = asyncio.run(probe.probe_gatt(MAC.lower(), resolver, factory))
    resolver.assert_called_once_with(MAC)
    factory.assert_called_once_with(device)
    assert result["services"][0]["characteristics"][0]["descriptors"] == [
        {"uuid": "descriptor", "handle": 8}
    ]
    assert result["services"][0]["characteristics"][0]["properties"] == ["read", "write"]
    client.connect.assert_awaited_once()
    client.disconnect.assert_awaited_once()
    assert not client.is_connected
    assert_no_io(client)


def test_not_found():
    factory = Mock()
    with pytest.raises(probe.ProbeNotFound):
        asyncio.run(probe.probe_gatt(MAC, lambda _: None, factory))
    factory.assert_not_called()


def test_invalid_mac():
    resolver = Mock()
    with pytest.raises(ValueError):
        asyncio.run(probe.probe_gatt("not-a-mac", resolver, Mock()))
    resolver.assert_not_called()


def test_connect_failure_still_disconnects():
    client = FakeClient()
    client.connect.side_effect = RuntimeError("connect failed")
    with pytest.raises(RuntimeError, match="connect failed"):
        asyncio.run(probe.probe_gatt(MAC, lambda _: object(), lambda _: client))
    client.disconnect.assert_awaited_once()
    assert_no_io(client)


def test_timeout():
    client = FakeClient()

    async def slow_connect():
        await asyncio.sleep(10)

    client.connect.side_effect = slow_connect
    with pytest.raises(TimeoutError):
        asyncio.run(probe.probe_gatt(MAC, lambda _: object(), lambda _: client, timeout=0.01))
    client.disconnect.assert_awaited_once()
    assert_no_io(client)


def test_cancelled_connect():
    async def scenario():
        client = FakeClient()
        started = asyncio.Event()

        async def slow_connect():
            started.set()
            await asyncio.sleep(10)

        client.connect.side_effect = slow_connect
        task = asyncio.create_task(probe.probe_gatt(MAC, lambda _: object(), lambda _: client))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        client.disconnect.assert_awaited_once()
        assert_no_io(client)

    asyncio.run(scenario())


def test_empty_services():
    client = FakeClient()
    client.services = []
    with pytest.raises(probe.ProbeError, match="No GATT services"):
        asyncio.run(probe.probe_gatt(MAC, lambda _: object(), lambda _: client))
    client.disconnect.assert_awaited_once()
    assert_no_io(client)


def test_failed_disconnect_is_not_success():
    client = FakeClient()
    client.disconnect.side_effect = RuntimeError("disconnect failed")
    with pytest.raises(probe.ProbeCleanupError):
        asyncio.run(probe.probe_gatt(MAC, lambda _: object(), lambda _: client))
    assert_no_io(client)
