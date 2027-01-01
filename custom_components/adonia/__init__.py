"""Adonia streaming for Home Assistant."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AdoniaAuthError, AdoniaClient, AdoniaError
from .const import DOMAIN
from .dashboard import async_setup_dashboard

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLAY_ALBUM = vol.Schema({
    vol.Required("entity_id"): cv.entity_id,
    vol.Required("album"): cv.string,
})


async def async_setup(hass: HomeAssistant, config) -> bool:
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
        for index, track in enumerate(tracks):
            await hass.services.async_call("media_player", "play_media", {
                "entity_id": call.data["entity_id"],
                "media_content_id": track["url"],
                "media_content_type": "music",
                "enqueue": "add" if index else "replace",
            }, blocking=True, context=call.context)

    hass.services.async_register(DOMAIN, "play_album", play_album, schema=PLAY_ALBUM)
    await async_setup_dashboard(hass)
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
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.pop(DOMAIN, None)
    return True
