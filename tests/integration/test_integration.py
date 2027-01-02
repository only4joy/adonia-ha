import json
from pathlib import Path

import pytest
from homeassistant.components.media_source import MediaSourceItem
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.adonia import media_source
from custom_components.adonia.api import AdoniaClient, AdoniaError
from custom_components.adonia.const import VERSION

ROOT = Path(__file__).parents[2] / "custom_components" / "adonia"


def record(hass, *services):
    calls = []

    async def handler(call):
        calls.append((f"{call.domain}.{call.service}", dict(call.data)))

    for name in services:
        hass.services.async_register(*name.split("."), handler)
    return calls


async def test_anmeldung_ueber_die_oberflaeche(hass, backend):
    result = await hass.config_entries.flow.async_init("adonia", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"username": "a@b.test", "password": "pw"})
    assert result["type"] == "create_entry"


async def test_falsches_passwort(hass, monkeypatch):
    async def rejected(self, method, query, body=None):
        return {}

    monkeypatch.setattr(AdoniaClient, "_json", rejected)
    result = await hass.config_entries.flow.async_init("adonia", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"username": "a@b.test", "password": "falsch"})
    assert result["errors"] == {"base": "invalid_auth"}


async def test_sonos_spielt_ueber_die_warteschlange(hass, adonia):
    """Sonst funktionieren Weiter und Zurück nicht."""
    speaker = er.async_get(hass).async_get_or_create(
        "media_player", "sonos", "1", suggested_object_id="buro").entity_id
    calls = record(hass, "media_player.clear_playlist", "media_player.play_media", "sonos.play_queue")
    await hass.services.async_call(
        "adonia", "play_album", {"entity_id": speaker, "album": "daniel"}, blocking=True)
    assert [c[0] for c in calls] == [
        "media_player.clear_playlist", "media_player.play_media", "sonos.play_queue",
        "media_player.play_media", "media_player.play_media"]
    assert [c[1]["enqueue"] for c in calls if "enqueue" in c[1]] == ["add"] * 3


async def test_andere_lautsprecher(hass, adonia):
    calls = record(hass, "media_player.play_media")
    await hass.services.async_call(
        "adonia", "play_album", {"entity_id": "media_player.x", "album": "A100"}, blocking=True)
    assert [c[1]["enqueue"] for c in calls] == ["replace", "add", "add"]


async def test_bibliothek_und_favoriten(hass, adonia, hass_ws_client, hass_storage):
    client = await hass_ws_client(hass)

    async def ask(**message):
        await client.send_json_auto_id(message)
        answer = await client.receive_json()
        assert answer["success"], answer
        return answer["result"]

    library = await ask(type="adonia/library")
    assert [a["title"] for a in library["albums"]] == ["Daniel", "Kater Mats"]  # ohne 18+
    assert library["albums"][0]["groups"] == ["Musicals"]
    assert library["albums"][0]["ages"] == ["ab 6 J."]
    assert (await ask(type="adonia/favorite", number="A200", favorite=True))["favorites"] == ["A200"]
    assert (await ask(type="adonia/favorites"))["favorites"] == ["A200"]
    assert hass_storage["adonia.favorites"]["data"] == {"albums": ["A200"]}
    assert (await ask(type="adonia/favorite", number="A200", favorite=False))["favorites"] == []


async def test_medienbrowser_zeigt_titel_auf_sonos(hass, adonia):
    """Sonos blendet alles aus, was nicht mit audio/ beginnt."""
    source = await media_source.async_get_media_source(hass)
    album = await source.async_browse_media(MediaSourceItem(hass, "adonia", "album/A100", None))
    assert len(album.children) == 3
    assert all(c.media_content_type.startswith("audio/") for c in album.children)
    played = await source.async_resolve_media(
        MediaSourceItem(hass, "adonia", "track/A100/1", None))
    assert played.url.endswith("/2.mp3")


async def test_fehlermeldungen_ohne_token():
    class Broken:
        def request(self, method, url, **kwargs):
            raise ValueError(url)

    client = AdoniaClient(Broken(), "a", "b")
    client._token = ("1", "geheim")
    with pytest.raises(AdoniaError) as err:
        await client._json("GET", "shop&tokenKey=geheim")
    assert "geheim" not in str(err.value)


def test_version_und_icons():
    assert json.loads((ROOT / "manifest.json").read_text())["version"] == VERSION
    assert (ROOT / "brand" / "icon.png").is_file()
    assert (ROOT / "brand" / "icon@2x.png").is_file()


async def test_sonos_ab_einem_bestimmten_titel(hass, adonia):
    """Die ganze Liste kommt in die Warteschlange, damit auch Zurück geht."""
    speaker = er.async_get(hass).async_get_or_create("media_player", "sonos", "1").entity_id
    calls = record(hass, "media_player.clear_playlist", "media_player.play_media", "sonos.play_queue")
    await hass.services.async_call(
        "adonia", "play_album", {"entity_id": speaker, "album": "A100", "track": 3}, blocking=True)
    assert [c[0].split(".")[1] for c in calls] == [
        "clear_playlist", "play_media", "play_media", "play_media", "play_queue"]
    assert calls[-1][1]["queue_position"] == 2


async def test_andere_lautsprecher_ab_titel(hass, adonia):
    calls = record(hass, "media_player.play_media")
    await hass.services.async_call(
        "adonia", "play_album", {"entity_id": "media_player.x", "album": "A100", "track": 2},
        blocking=True)
    assert [c[1]["media_content_id"][-5:] for c in calls] == ["2.mp3", "3.mp3"]


async def test_titel_gibt_es_nicht(hass, adonia):
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "adonia", "play_album", {"entity_id": "media_player.x", "album": "A100", "track": 9},
            blocking=True)


async def test_titelliste_ohne_links(hass, adonia, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "adonia/tracks", "number": "A100"})
    answer = await client.receive_json()
    assert answer["result"] == {"tracks": ["Titel 1", "Titel 2", "Titel 3"], "files": ["1", "2", "3"]}
    assert "http" not in json.dumps(answer)  # keine signierten Links
    await client.send_json_auto_id({"type": "adonia/tracks", "number": "A900"})  # 18+
    assert not (await client.receive_json())["success"]
