"""Browse Adonia in the Home Assistant media browser."""
from __future__ import annotations

from homeassistant.components.media_player import BrowseError, MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource, MediaSource, MediaSourceItem, PlayMedia, Unresolvable,
)
from homeassistant.core import HomeAssistant

from .api import AdoniaError
from .const import DOMAIN


async def async_get_media_source(hass: HomeAssistant) -> MediaSource:
    return AdoniaMediaSource(hass)


def _node(identifier, title, *, play=False, thumbnail=None, children=None):
    return BrowseMediaSource(
        domain=DOMAIN, identifier=identifier, title=title,
        media_class=MediaClass.TRACK if play else MediaClass.DIRECTORY,
        media_content_type="audio/mpeg" if play else MediaType.MUSIC,
        can_play=play, can_expand=not play, thumbnail=thumbnail, children=children,
    )


class AdoniaMediaSource(MediaSource):
    name = "Adonia"

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(DOMAIN)
        self.hass = hass

    def _client(self):
        return self.hass.data.get(DOMAIN)

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        try:
            _, number, index = item.identifier.split("/")
            tracks = await self._client().tracks(number)
            return PlayMedia(tracks[int(index)]["url"], "audio/mpeg")
        except (AttributeError, ValueError, IndexError, AdoniaError) as err:
            raise Unresolvable("Titel nicht verfügbar") from err

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        client = self._client()
        if client is None:
            raise BrowseError("Adonia ist nicht eingerichtet")
        kind, _, value = (item.identifier or "").partition("/")
        try:
            if kind == "album":
                tracks = await client.tracks(value)
                children = [_node(f"track/{value}/{i}", t["title"], play=True)
                            for i, t in enumerate(tracks)]
                return _node(item.identifier, "Titel", children=children)
            albums = await client.albums()
        except AdoniaError as err:
            raise BrowseError(f"Adonia: {err}") from err

        parent = int(value) if kind == "cat" else None
        categories, shown = {}, []
        for album in albums:
            ids = {c["id"] for c in album.get("categories", [])}
            for cat in album.get("categories", []):
                if cat["parent"] == parent:
                    categories[cat["id"]] = cat
            if parent in ids:
                shown.append(album)
        if categories:
            children = [_node(f"cat/{c['id']}", c["name"])
                        for c in sorted(categories.values(), key=lambda c: c["ordering"])]
        else:
            children = [_node(f"album/{a['number']}", a["title"], thumbnail=a.get("cover"))
                        for a in sorted(shown, key=lambda a: a["title"].casefold())]
        return _node(item.identifier or "", "Adonia", children=children)
