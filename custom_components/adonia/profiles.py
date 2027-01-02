"""Children's profiles at runtime: favourites, volume limits, quiet time, sleep timer."""
from __future__ import annotations

import logging
import time
from datetime import timedelta
from urllib.parse import unquote, urlparse

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_call_later, async_track_state_change_event, async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import AdoniaError
from .const import CHILD, DEFAULTS, DOMAIN
from .rules import quiet, volume_cap

_LOGGER = logging.getLogger(__name__)
PARENT_HOURS = 6


class Profiles:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store = Store(hass, 1, f"{DOMAIN}.favorites")
        self._data: dict = {"albums": [], "children": {}}
        self._owner: dict[str, str] = {}      # speaker -> child who started last
        self._parent: dict[str, float] = {}   # speaker -> until when rules are off
        self._sleep: dict[str, tuple] = {}    # speaker -> (cancel, end time)
        self._unsub: list = []

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        self._data = {"albums": stored.get("albums", []), "children": stored.get("children", {})}

    # --- configuration -------------------------------------------------

    def _entry(self):
        entries = self.hass.config_entries.async_entries(DOMAIN)
        return entries[0] if entries else None

    def options(self) -> dict:
        entry = self._entry()
        return {**DEFAULTS, **(entry.options if entry else {})}

    def children(self) -> dict[str, dict]:
        entry = self._entry()
        if entry is None:
            return {}
        return {key: dict(sub.data) for key, sub in entry.subentries.items()
                if sub.subentry_type == CHILD}

    def child(self, ident: str) -> tuple[str, dict]:
        """Find a child by id or name."""
        for key, data in self.children().items():
            if ident in (key, data["name"]):
                return key, data
        raise HomeAssistantError(f"Kein Kinderprofil: {ident}")

    # --- favourites ----------------------------------------------------

    def favorites(self, child: str | None = None) -> list[str]:
        if child is None:
            return self._data["albums"]
        # A new child starts with a copy of the shared list.
        return self._data["children"].setdefault(child, list(self._data["albums"]))

    async def set_favorite(self, number: str, on: bool, child: str | None = None) -> list[str]:
        favorites = self.favorites(child)
        if on and number not in favorites:
            favorites.append(number)
        elif not on and number in favorites:
            favorites.remove(number)
        # Without children the file looks as before.
        await self._store.async_save(
            {k: v for k, v in self._data.items() if k == "albums" or v})
        return favorites

    # --- playback ------------------------------------------------------

    async def is_adonia(self, state) -> bool:
        """Is this speaker playing an Adonia album right now?"""
        if state is None or state.state != "playing":
            return False
        url = state.attributes.get("media_content_id")
        client = self.hass.data.get(DOMAIN)
        if not isinstance(url, str) or client is None:
            return False
        parts = set(unquote(urlparse(url).path).split("/"))
        try:
            return any(a["number"] in parts for a in await client.albums())
        except AdoniaError:
            return False

    async def _set_volume(self, speaker: str, percent: int) -> None:
        await self.hass.services.async_call(
            "media_player", "volume_set",
            {"entity_id": speaker, "volume_level": percent / 100}, blocking=True)

    async def _pause(self, speaker: str) -> None:
        await self.hass.services.async_call(
            "media_player", "media_pause", {"entity_id": speaker}, blocking=True)

    async def prepare(self, speaker: str, child: str | None) -> None:
        """Before an album starts: check quiet time and set the volume."""
        if child is None:
            self._parent[speaker] = time.monotonic() + PARENT_HOURS * 3600
            self._owner.pop(speaker, None)
            return
        key, data = self.child(child)
        options, now = self.options(), dt_util.now().time()
        current = quiet(data, options, now)
        if current and current["quiet_action"] == "block":
            raise HomeAssistantError(f"Ruhezeit bis {current['quiet_end'][:5]} Uhr")
        self._parent.pop(speaker, None)
        self._owner[speaker] = key
        state = self.hass.states.get(speaker)
        cap = volume_cap(data, options, now)
        level = state.attributes.get("volume_level") if state else None
        if await self.is_adonia(state):
            # Already listening: keep the volume, only respect the limit.
            if level is not None and round(level * 100) > cap:
                await self._set_volume(speaker, cap)
        elif data.get("start_volume") is not None:
            await self._set_volume(speaker, min(int(data["start_volume"]), cap))

    def _rules_for(self, speaker: str) -> list[dict]:
        if self._parent.get(speaker, 0) > time.monotonic():
            return []
        children = self.children()
        if (owner := children.get(self._owner.get(speaker))) and owner["speaker"] == speaker:
            return [owner]
        return [c for c in children.values() if c["speaker"] == speaker]

    async def check(self, speaker: str) -> None:
        """Enforce quiet time and volume limit, for Adonia playback only."""
        rules = self._rules_for(speaker)
        state = self.hass.states.get(speaker)
        if not rules or not await self.is_adonia(state):
            return
        options, now = self.options(), dt_util.now().time()
        # Two children sharing a speaker without a known listener: the strictest wins.
        if any((q := quiet(c, options, now)) and q["quiet_action"] == "block" for c in rules):
            await self._pause(speaker)
            return
        enforced = [volume_cap(c, options, now) for c in rules if c.get("enforce_max", True)]
        level = state.attributes.get("volume_level")
        if enforced and level is not None and round(level * 100) > min(enforced):
            await self._set_volume(speaker, min(enforced))

    @callback
    def watch(self) -> None:
        """(Re)start watching the children's speakers."""
        self.unwatch()
        speakers = sorted({c["speaker"] for c in self.children().values()})
        if not speakers:
            return

        async def changed(event: Event) -> None:
            await self.check(event.data["entity_id"])

        async def tick(_now) -> None:
            for speaker in speakers:
                await self.check(speaker)

        self._unsub = [
            async_track_state_change_event(self.hass, speakers, changed),
            async_track_time_interval(self.hass, tick, timedelta(minutes=1)),
        ]

    @callback
    def unwatch(self) -> None:
        while self._unsub:
            self._unsub.pop()()

    # --- sleep timer ---------------------------------------------------

    @callback
    def set_sleep(self, speaker: str, minutes: int) -> None:
        if old := self._sleep.pop(speaker, None):
            old[0]()
        if not minutes:
            return

        async def expired(_now) -> None:
            self._sleep.pop(speaker, None)
            if await self.is_adonia(self.hass.states.get(speaker)):
                await self._pause(speaker)

        self._sleep[speaker] = (
            async_call_later(self.hass, minutes * 60, expired), time.time() + minutes * 60)

    def sleeping(self) -> dict[str, int]:
        """Minutes left, rounded up."""
        return {speaker: max(1, int((end - time.time() + 59) // 60))
                for speaker, (_, end) in self._sleep.items()}

    def stop(self) -> None:
        self.unwatch()
        for speaker in list(self._sleep):
            self.set_sleep(speaker, 0)
