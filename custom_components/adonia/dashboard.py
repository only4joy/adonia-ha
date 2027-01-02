"""Backend for the kids' dashboard card: websocket commands and favourites."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .api import AdoniaError
from .const import DOMAIN, VERSION
from .rules import ages_of, groups_of, quiet, volume_cap

CARD_URL = "/adonia_static/adonia-card.js"


async def async_setup_dashboard(hass: HomeAssistant, profiles) -> None:
    @websocket_api.websocket_command({vol.Required("type"): "adonia/library"})
    @websocket_api.async_response
    async def library(hass, connection, msg):
        client = hass.data.get(DOMAIN)
        if client is None:
            connection.send_error(msg["id"], "not_ready", "Adonia ist nicht eingerichtet")
            return
        try:
            albums = await client.albums()
        except AdoniaError as err:
            connection.send_error(msg["id"], "failed", str(err))
            return
        connection.send_result(msg["id"], {
            "favorites": profiles.favorites(),
            "albums": [{
                "number": a["number"],
                "title": a["title"],
                "cover": a.get("cover"),
                "groups": groups_of(a),
                "ages": ages_of(a),
            } for a in albums if not a.get("isAgeRestricted")],
        })

    def known(child):
        return child if child in profiles.children() else None

    @websocket_api.websocket_command({
        vol.Required("type"): "adonia/favorites", vol.Optional("child"): str,
    })
    @websocket_api.async_response
    async def list_favorites(hass, connection, msg):
        connection.send_result(msg["id"], {"favorites": profiles.favorites(known(msg.get("child")))})

    @websocket_api.websocket_command({
        vol.Required("type"): "adonia/favorite",
        vol.Required("number"): str,
        vol.Required("favorite"): bool,
        vol.Optional("child"): str,
    })
    @websocket_api.async_response
    async def favorite(hass, connection, msg):
        if "child" in msg and known(msg["child"]) is None:
            connection.send_error(msg["id"], "not_found", "Kinderprofil nicht gefunden")
            return
        result = await profiles.set_favorite(msg["number"], msg["favorite"], msg.get("child"))
        connection.send_result(msg["id"], {"favorites": result})

    @websocket_api.websocket_command({vol.Required("type"): "adonia/profiles"})
    @websocket_api.async_response
    async def list_profiles(hass, connection, msg):
        """Children, their current limits, and running sleep timers."""
        options, now = profiles.options(), dt_util.now().time()
        children = []
        for key, data in profiles.children().items():
            current = quiet(data, options, now)
            children.append({
                "id": key,
                **{k: data.get(k) for k in ("name", "symbol", "color", "speaker", "picture")},
                "categories": data.get("categories", []),
                "ages": data.get("ages", []),
                "hidden": data.get("hidden", []),
                "max_volume": volume_cap(data, options, now),
                "quiet_until": current["quiet_end"][:5]
                if current and current["quiet_action"] == "block" else None,
                "favorites": profiles.favorites(key),
            })
        connection.send_result(msg["id"], {
            "children": children,
            "sleep_options": [options[k] for k in ("sleep_1", "sleep_2", "sleep_3")],
            "sleep": profiles.sleeping(),
        })

    @websocket_api.websocket_command({
        vol.Required("type"): "adonia/sleep",
        vol.Required("entity_id"): str,
        vol.Required("minutes"): vol.All(int, vol.Range(min=0, max=240)),
    })
    @websocket_api.async_response
    async def sleep(hass, connection, msg):
        if not msg["entity_id"].startswith("media_player."):
            connection.send_error(msg["id"], "invalid", "Kein Lautsprecher")
            return
        profiles.set_sleep(msg["entity_id"], msg["minutes"])
        connection.send_result(msg["id"], {"sleep": profiles.sleeping()})

    @websocket_api.websocket_command({
        vol.Required("type"): "adonia/tracks", vol.Required("number"): str,
    })
    @websocket_api.async_response
    async def list_tracks(hass, connection, msg):
        """Titles and file names only: the signed links stay on the server."""
        client = hass.data.get(DOMAIN)
        if client is None:
            connection.send_error(msg["id"], "not_ready", "Adonia ist nicht eingerichtet")
            return
        try:
            if not any(a["number"] == msg["number"] and not a.get("isAgeRestricted")
                       for a in await client.albums()):
                connection.send_error(msg["id"], "not_found", "Album nicht verfügbar")
                return
            tracks = await client.tracks(msg["number"])
        except AdoniaError as err:
            connection.send_error(msg["id"], "failed", str(err))
            return
        connection.send_result(msg["id"], {
            "tracks": [t["title"] for t in tracks],
            # The card recognises the running track by its file name.
            "files": [PurePosixPath(unquote(urlparse(t["url"]).path)).stem for t in tracks],
        })

    websocket_api.async_register_command(hass, list_tracks)
    websocket_api.async_register_command(hass, library)
    websocket_api.async_register_command(hass, favorite)
    websocket_api.async_register_command(hass, list_favorites)
    websocket_api.async_register_command(hass, list_profiles)
    websocket_api.async_register_command(hass, sleep)
    await hass.http.async_register_static_paths([
        StaticPathConfig(CARD_URL, str(Path(__file__).parent / "frontend" / "adonia-card.js"), False),
        StaticPathConfig("/adonia_static/icon.png",
                         str(Path(__file__).parent / "brand" / "icon@2x.png"), False),
    ])
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
