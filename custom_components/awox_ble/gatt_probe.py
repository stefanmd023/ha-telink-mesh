"""Opt-in, read-only GATT transport probe. No mesh commands or subscriptions."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from typing import Any

_MAC = re.compile(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}")


class ProbeError(Exception):
    """Diagnostic failed without establishing a usable result."""


class ProbeNotFound(ProbeError):
    """No connectable device resolved."""


class ProbeCleanupError(ProbeError):
    """Disconnection could not be confirmed."""


def normalize_address(address: str) -> str:
    """Require an explicit Bluetooth MAC address."""
    address = address.strip()
    if not _MAC.fullmatch(address):
        raise ValueError("Invalid Bluetooth MAC address")
    return address.upper()


async def probe_gatt(
    address: str,
    resolve_device: Callable[[str], Any],
    make_client: Callable[[Any], Any],
    *,
    timeout: float = 25.0,
    disconnect_timeout: float = 10.0,
) -> dict[str, Any]:
    """Resolve, connect once, enumerate metadata and disconnect.

    Keep the client reference even if connect fails or is cancelled. Never
    pair, read characteristic values, write, subscribe or retry.
    """
    device = resolve_device(normalize_address(address))
    if device is None:
        raise ProbeNotFound("No connectable Bluetooth device")

    client = make_client(device)
    try:
        async with asyncio.timeout(timeout):
            await client.connect()
            if not client.is_connected:
                raise ProbeError("Client did not connect")
            services = [
                {
                    "uuid": service.uuid,
                    "characteristics": [
                        {
                            "uuid": char.uuid,
                            "handle": char.handle,
                            "properties": sorted(char.properties),
                            "descriptors": [
                                {"uuid": desc.uuid, "handle": desc.handle}
                                for desc in char.descriptors
                            ],
                        }
                        for char in service.characteristics
                    ],
                }
                for service in client.services
            ]
            if not services:
                raise ProbeError("No GATT services returned")
            # Backend type is diagnostic only; no dependency on its internals.
            backend = getattr(client, "_backend", None)
            result = {
                "backend": type(backend).__name__ if backend is not None else "unknown",
                "services": services,
            }
    finally:
        try:
            async with asyncio.timeout(disconnect_timeout):
                # Attempt even when connect raised or is_connected is false:
                # the backend may have partially allocated a connection.
                await client.disconnect()
                if client.is_connected:
                    raise ProbeCleanupError("Client still connected")
        except Exception as err:
            raise ProbeCleanupError("Disconnection could not be confirmed") from err
    return result
