"""Synthetic GATT session tests; no HA, BLE hardware or real credentials."""
import asyncio
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

pkg = ModuleType("_briloner_session_tests")
pkg.__path__ = [str(Path(__file__).parents[1] / "custom_components/telink_mesh")]
sys.modules[pkg.__name__] = pkg
s = importlib.import_module("_briloner_session_tests.briloner_session")
p = importlib.import_module("_briloner_session_tests.briloner")
t = importlib.import_module("_briloner_session_tests.telink")
g = importlib.import_module("_briloner_session_tests.gatt_probe")
a = importlib.import_module("_briloner_session_tests.auth_probe")

MAC = "A4:C1:38:00:11:22"
NAME = "TestMesh"
PASS = "secret12"
REPLY = bytes.fromhex("0d1112131415161718")


class Client:
    def __init__(self, nodes=(7,), corrupt=False, raw=False, rejection=False):
        self.is_connected = False
        self.nodes = nodes
        self.corrupt = corrupt
        self.raw = raw
        self.rejection = rejection
        self.key = None
        self.callback = None
        self.writes = []
        self.disconnect = AsyncMock(side_effect=self._disconnect)
        self.chars = {
            uuid: SimpleNamespace(uuid=uuid, handle=handle, properties=props, descriptors=[])
            for uuid, handle, props in [
                (t.PAIR_CHAR_UUID, 17, ["read", "write"]),
                (t.STATUS_CHAR_UUID, 11, ["notify", "write"]),
                (t.COMMAND_CHAR_UUID, 13, ["write", "write-without-response"]),
            ]
        }
        service = SimpleNamespace(get_characteristic=self.chars.get)
        self.services = SimpleNamespace(get_service=lambda uuid: service if uuid == t.SERVICE_UUID else None)
        self._backend = SimpleNamespace(
            _client=SimpleNamespace(bluetooth_gatt_start_notify=AsyncMock(side_effect=self._raw_notify)),
            _address_as_int=123,
            _notify_cancels={},
        )

    async def connect(self):
        self.is_connected = True

    async def _disconnect(self):
        self.is_connected = False

    async def read_gatt_char(self, char):
        return b"\x0e" if self.rejection else REPLY

    async def start_notify(self, char, callback):
        if self.raw:
            raise ValueError("Missing CCCD")
        self.callback = callback

    async def _raw_notify(self, address, handle, callback, timeout):
        self.callback = callback
        return lambda: None

    def emit(self, address):
        header = bytes.fromhex("0102030000")
        payload = bytes((0xdc, 0x11, 0x02, address, 1, 50, 0x40)) + bytes(6)
        nonce = t._reversed_mac(MAC)[:3] + header
        frame = bytearray(header + t._checksum(self.key, nonce, payload)[:2] + t._crypt(self.key, nonce, payload))
        if self.corrupt:
            frame[12] ^= 0x80
        self.callback(11, frame)

    def emit_detail(self, address):
        header = bytes((1, 2, 3, address, 0))
        payload = bytes((0xeb, 0x11, 0x02, 0x40, 50, 10, 20, 30, 0, 40, 0xff)) + bytes(2)
        nonce = t._reversed_mac(MAC)[:3] + header
        self.callback(11, bytearray(header + t._checksum(self.key, nonce, payload)[:2] + t._crypt(self.key, nonce, payload)))

    async def write_gatt_char(self, char, data, *, response):
        uuid = char if isinstance(char, str) else char.uuid
        assert response
        self.writes.append((uuid, bytes(data)))
        if uuid == t.PAIR_CHAR_UUID:
            self.key = t.make_session_key(NAME.encode(), PASS.encode(), data[1:9], REPLY[1:9])
        elif uuid == t.STATUS_CHAR_UUID:
            assert data == b"\x01"
            for node in self.nodes:
                self.emit(node)
        elif uuid == t.COMMAND_CHAR_UUID:
            nonce = t._reversed_mac(MAC)[:4] + b"\x01" + data[:3]
            clear = t._crypt(self.key, nonce, data[5:])
            assert clear[:2] == b"\x07\x00"
            assert clear[3:5] == b"\x11\x02"
            if clear[2] == 0xea:
                self.emit_detail(7)


def session(expected=None):
    return s.BrilonerSession(MAC, NAME, PASS, expected, Mock(), Mock(),
                              discovery_window=0, detail_window=0.01)


@pytest.mark.parametrize("raw", [False, True])
def test_setup_and_directed_commands(raw):
    async def scenario():
        client = Client(raw=raw)
        link = session()
        await link.open(lambda callback: client)
        assert link.connected and link.mesh_id == 7
        assert link.online.on and link.detail.rgbw == (10, 20, 30, 40)
        assert link.notify_mode == ("esphome-raw" if raw else "standard")
        if raw:
            assert 11 in client._backend._notify_cancels
        assert [x[0] for x in client.writes] == [t.PAIR_CHAR_UUID, t.STATUS_CHAR_UUID, t.COMMAND_CHAR_UUID]
        await link.send(*p.power(False))
        await link.send(*p.color(50, (1, 2, 3, 0)))
        await link.close()
        assert not link.connected and link._key is None
        client.disconnect.assert_awaited_once()
    asyncio.run(scenario())


@pytest.mark.parametrize("nodes, corrupt, expected", [((), False, None), ((7, 8), False, None),
                         ((7,), True, None), ((7,), False, 8)])
def test_bad_address_no_command(nodes, corrupt, expected):
    async def scenario():
        client = Client(nodes, corrupt)
        link = session(expected)
        with pytest.raises(s.AddressUnconfirmed):
            await link.open(lambda callback: client)
        assert all(uuid != t.COMMAND_CHAR_UUID for uuid, _ in client.writes)
        assert not link.connected
        client.disconnect.assert_awaited_once()
    asyncio.run(scenario())


def test_auth_rejected_no_status_or_command():
    async def scenario():
        client = Client(rejection=True)
        link = session()
        with pytest.raises(a.AuthRejected):
            await link.open(lambda callback: client)
        assert [x[0] for x in client.writes] == [t.PAIR_CHAR_UUID]
        client.disconnect.assert_awaited_once()
    asyncio.run(scenario())


def test_new_node_blocks_commands():
    async def scenario():
        client = Client()
        link = session()
        await link.open(lambda callback: client)
        client.emit(8)
        assert not link.connected
        count = len(client.writes)
        with pytest.raises(s.AddressUnconfirmed):
            await link.send(*p.power(True))
        assert len(client.writes) == count
        await link.close()
    asyncio.run(scenario())


def test_cleanup_failure():
    async def scenario():
        client = Client()
        link = session()
        await link.open(lambda callback: client)
        client.disconnect.side_effect = RuntimeError("fail")
        with pytest.raises(g.ProbeCleanupError):
            await link.close()
        assert not link.connected
        with pytest.raises(g.ProbeCleanupError):
            await link.open(lambda callback: client)
    asyncio.run(scenario())


def test_failed_cleanup_retains_client_and_allows_explicit_retry():
    async def scenario():
        client = Client()
        link = session()
        await link.open(lambda callback: client)
        client.disconnect.side_effect = RuntimeError("fail")
        with pytest.raises(g.ProbeCleanupError):
            await link.close()
        assert link.client is client and not link.connected
        client.disconnect.side_effect = client._disconnect
        await link.close()
        assert link.client is None and not client.is_connected
        await link.open(lambda callback: client)
        await link.close()
    asyncio.run(scenario())


def test_intentional_disconnect_ignores_callback():
    async def scenario():
        client = Client()
        link = session()
        await link.open(lambda callback: client)
        async def close():
            client.is_connected = False
            link.disconnected(client)
        client.disconnect.side_effect = close
        await link.close()
        link._on_disconnect.assert_not_called()
    asyncio.run(scenario())
