"""Rules for children: what is allowed, and how loud. No Home Assistant in here."""
from __future__ import annotations

from datetime import time

from .const import DEFAULTS


def groups_of(album: dict) -> list[str]:
    return [c["name"] for c in album.get("categories", []) if c.get("parent") is None]


def ages_of(album: dict) -> list[str]:
    return [c["name"] for c in album.get("categories", [])
            if c.get("parent") is not None and c["name"].startswith("ab ")]


def allowed(album: dict, child: dict) -> bool:
    if album.get("isAgeRestricted") or album["number"] in child.get("hidden", []):
        return False
    if child.get("categories") and not set(groups_of(album)) & set(child["categories"]):
        return False
    ages = ages_of(album)
    # Albums without an age label stay visible.
    return not (child.get("ages") and ages and not set(ages) & set(child["ages"]))


def _in_window(now: time, start: str, end: str) -> bool:
    first, last = time.fromisoformat(start), time.fromisoformat(end)
    if first <= last:
        return first <= now < last
    return now >= first or now < last  # over midnight


def quiet(child: dict, options: dict, now: time) -> dict | None:
    """The quiet time in force right now, or None. The child's own setting wins."""
    mode = child.get("quiet_mode", "global")
    if mode == "off":
        return None
    if mode == "own":
        source = child
    else:
        source = {**DEFAULTS, **options}
        if not source["quiet_enabled"]:
            return None
    merged = {**DEFAULTS, **source}
    if not _in_window(now, merged["quiet_start"], merged["quiet_end"]):
        return None
    return {key: merged[key] for key in ("quiet_action", "quiet_volume", "quiet_end")}


def volume_cap(child: dict, options: dict, now: time) -> int:
    """Highest volume in percent for this child at this moment."""
    cap = int(child.get("max_volume", 100))
    current = quiet(child, options, now)
    if current and current["quiet_action"] == "volume":
        cap = min(cap, int(current["quiet_volume"]))
    return cap
