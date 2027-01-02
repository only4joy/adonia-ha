"""Adonia streaming for Home Assistant."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AdoniaAuthError, AdoniaClient, AdoniaError
from .const import DOMAIN
from .dashboard import async_setup_dashboard
from .profiles import Profiles
from .rules import allowed

PROFILES = f"{DOMAIN}_profiles"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLAY_ALBUM = vol.Schema({
    vol.Required("entity_id"): cv.entity_id,
    vol.Required("album"): cv.string,
    vol.Optional("track", default=1): cv.positive_int,
    vol.Optional("child"): cv.string,
})


async def async_setup(hass: HomeAssistant, config) -> bool:
    profiles = hass.data[PROFILES] = Profiles(hass)
    await profiles.async_load()

    async def play_album(call: ServiceCall) -> None:
        client = hass.data.get(DOMAIN)
        if client is None:
            raise HomeAssistantError("Adonia ist nicht eingerichtet")
        try:
            album = await client.find_album(call.data["album"])
            if album is None:
                raise HomeAssistantError(f"Kein Album gefunden: {call.data['album']}")
            tracks = await client.tracks(album["number"])
        except AdoniaError as err:
            raise HomeAssistantError(f"Adonia: {err}") from err
        if not tracks:
            raise HomeAssistantError("Album enthält keine abspielbaren Titel")
        entity_id = call.data["entity_id"]
        child = call.data.get("child")
        if child is not None and not allowed(album, profiles.child(child)[1]):
            raise HomeAssistantError("Dieses Album ist für das Kind nicht freigegeben")
        start = call.data["track"] - 1
        if not 0 <= start < len(tracks):
            raise HomeAssistantError(f"Titel {start + 1} gibt es nicht (1 bis {len(tracks)})")

        await profiles.prepare(entity_id, child)

        async def action(domain: str, service: str, **data) -> None:
            await hass.services.async_call(
                domain, service, {"entity_id": entity_id, **data},
                blocking=True, context=call.context)

        async def play(track, enqueue: str) -> None:
            await action("media_player", "play_media", media_content_id=track["url"],
                         media_content_type="music", enqueue=enqueue)

        entry = er.async_get(hass).async_get(entity_id)
        if entry is None or entry.platform != "sonos":
            for index, track in enumerate(tracks[start:]):
                await play(track, "add" if index else "replace")
            return
        # Sonos plays "replace" directly, outside its queue, so next/previous and
        # the following tracks would not work. Fill the queue and start that.
        await action("media_player", "clear_playlist")
        # Earlier tracks are queued too, so that "previous" works.
        for track in tracks[:start + 1]:
            await play(track, "add")
        await action("sonos", "play_queue", queue_position=start)
        for track in tracks[start + 1:]:
            await play(track, "add")

    hass.services.async_register(DOMAIN, "play_album", play_album, schema=PLAY_ALBUM)
    await async_setup_dashboard(hass, profiles)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = AdoniaClient(
        async_get_clientsession(hass), entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD]
    )
    try:
        await client.login()
    except AdoniaAuthError:
        return False
    except AdoniaError as err:
        raise ConfigEntryNotReady(str(err)) from err
    hass.data[DOMAIN] = client
    profiles = hass.data[PROFILES]
    profiles.watch()
    # Children or settings changed: watch the right speakers.
    entry.async_on_unload(entry.add_update_listener(_updated))
    return True


async def _updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    hass.data[PROFILES].watch()


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.pop(DOMAIN, None)
    hass.data[PROFILES].stop()
    return True
