"""Backend for the kids' dashboard card: websocket commands and favourites."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .api import AdoniaError
from .const import DOMAIN, VERSION

CARD_URL = "/adonia_static/adonia-card.js"


async def async_setup_dashboard(hass: HomeAssistant) -> None:
    store: Store = Store(hass, 1, f"{DOMAIN}.favorites")
    favorites: list[str] = (await store.async_load() or {}).get("albums", [])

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
            "favorites": favorites,
            "albums": [{
                "number": a["number"],
                "title": a["title"],
                "cover": a.get("cover"),
                "groups": [c["name"] for c in a.get("categories", []) if c.get("parent") is None],
                "ages": [c["name"] for c in a.get("categories", [])
                         if c.get("parent") is not None and c["name"].startswith("ab ")],
            } for a in albums if not a.get("isAgeRestricted")],
        })

    @websocket_api.websocket_command({vol.Required("type"): "adonia/favorites"})
    @websocket_api.async_response
    async def list_favorites(hass, connection, msg):
        connection.send_result(msg["id"], {"favorites": favorites})

    @websocket_api.websocket_command({
        vol.Required("type"): "adonia/favorite",
        vol.Required("number"): str,
        vol.Required("favorite"): bool,
    })
    @websocket_api.async_response
    async def favorite(hass, connection, msg):
        number = msg["number"]
        if msg["favorite"] and number not in favorites:
            favorites.append(number)
        elif not msg["favorite"] and number in favorites:
            favorites.remove(number)
        await store.async_save({"albums": favorites})
        connection.send_result(msg["id"], {"favorites": favorites})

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
    await hass.http.async_register_static_paths([
        StaticPathConfig(CARD_URL, str(Path(__file__).parent / "frontend" / "adonia-card.js"), False),
        StaticPathConfig("/adonia_static/icon.png",
                         str(Path(__file__).parent / "brand" / "icon@2x.png"), False),
    ])
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
