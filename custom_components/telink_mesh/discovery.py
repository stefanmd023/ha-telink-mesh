"""Profile identification and legacy-entry conflict checks."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .const import BRILONER_MANUFACTURER_ID, PROFILE_BRILONER, TELINK_MANUFACTURER_ID


def profile_for(info: Any) -> str | None:
    if (info.name or "").lower() == "unpaired":
        return None
    ids = info.manufacturer_data
    awox, briloner = TELINK_MANUFACTURER_ID in ids, BRILONER_MANUFACTURER_ID in ids
    if awox == briloner:
        return None
    return PROFILE_BRILONER if briloner else "awox"


def has_legacy_entry(entries: Iterable[Any], address: str) -> bool:
    address = address.upper()
    return any(
        entry.source != "ignore"
        and any(isinstance(value, str) and value.upper() == address
                for value in (entry.unique_id, entry.data.get("address")))
        for entry in entries
    )
