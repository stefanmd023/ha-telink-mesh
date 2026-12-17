"""Opt-in Briloner/Telink mesh authentication diagnostic; no lighting control."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from . import telink
from .gatt_probe import ProbeCleanupError, ProbeError, ProbeNotFound, normalize_address


class AuthProfileError(ProbeError):
    """Selected device does not expose the expected legacy mesh service."""


class AuthRejected(ProbeError):
    """Device explicitly rejected the mesh credentials."""


class AuthReplyError(ProbeError):
    """Device did not return a validly framed acceptance reply."""


def credential_bytes(value: str) -> bytes:
    """Telink credential fields occupy at most 16 encoded bytes."""
    encoded = value.encode("utf-8")
    if not 1 <= len(encoded) <= 16 or b"\x00" in encoded:
        raise ValueError("Invalid mesh credential length or NUL character")
    return encoded


async def probe_authentication(
    address: str,
    mesh_name: str,
    mesh_password: str,
    resolve_device: Callable[[str], Any],
    make_client: Callable[[Any], Any],
    *,
    timeout: float = 25.0,
    disconnect_timeout: float = 10.0,
    reply_delay: float = 0.3,
) -> dict[str, str]:
    """Attempt a single session login and discard the key before disconnecting.

    The caller must explicitly select a device advertising manufacturer 0x0211.
    We additionally require the expected service and pairing characteristic.
    Only the pairing characteristic is written/read. An acceptance opcode and
    eight challenge bytes allow local key derivation but are not proof that
    encrypted lighting commands will work.
    """
    mac = normalize_address(address)
    name = credential_bytes(mesh_name)
    password = credential_bytes(mesh_password)
    device = resolve_device(mac)
    if device is None:
        raise ProbeNotFound("No connectable Bluetooth device")

    client = make_client(device)
    try:
        async with asyncio.timeout(timeout):
            await client.connect()
            if not client.is_connected:
                raise ProbeError("Client did not connect")
            service = client.services.get_service(telink.SERVICE_UUID)
            if service is None:
                raise AuthProfileError("Expected legacy Telink service not found")
            pair_char = service.get_characteristic(telink.PAIR_CHAR_UUID)
            if pair_char is None or not {"read", "write"}.issubset(pair_char.properties):
                raise AuthProfileError("Expected readable/writable pairing characteristic not found")

            random = telink.new_session_random()
            await client.write_gatt_char(
                pair_char,
                telink.make_pair_packet(name, password, random),
                response=True,
            )
            # Allow the peripheral to prepare its reply; no retry or polling.
            await asyncio.sleep(reply_delay)
            reply = bytes(await client.read_gatt_char(pair_char))
            if reply[:1] == bytes([telink.PAIR_FAILED]):
                raise AuthRejected("Mesh credentials rejected")
            if not 9 <= len(reply) <= 20 or reply[0] != telink.PAIR_OK:
                raise AuthReplyError("Unexpected or truncated pairing reply")
            # Exercise the existing session-key derivation; never retain or log
            # credentials, challenges, pairing frames or session material.
            telink.make_session_key(name, password, random, reply[1:9])
            backend = getattr(client, "_backend", None)
            result = {"backend": type(backend).__name__ if backend is not None else "unknown"}
    finally:
        try:
            async with asyncio.timeout(disconnect_timeout):
                await client.disconnect()
                if client.is_connected:
                    raise ProbeCleanupError("Client still connected")
        except Exception as err:
            raise ProbeCleanupError("Disconnection could not be confirmed") from err
    return result
