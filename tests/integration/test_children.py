"""Kinderprofile: Erfassung, Favoriten, Lautstärke, Ruhezeit, Einschlaftimer."""
import io
import json
from contextlib import contextmanager
from datetime import time, timedelta

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.adonia import config_flow, rules

SPEAKER = "media_player.lena"
ADONIA_URL = "https://x.test/s/A100/1.mp3"


def child(**changes):
    return {"name": "Lena", "symbol": "🦊", "color": "#6d28d9", "speaker": SPEAKER,
            "start_volume": 20, "max_volume": 40, "enforce_max": True, **changes}


async def setup(hass, children=(child(),), options=None):
    entry = MockConfigEntry(
        domain="adonia", data={"username": "a@b.test", "password": "pw"}, options=options or {},
        subentries_data=[ConfigSubentryData(
            data=c, subentry_type="child", title=c["name"], unique_id=None) for c in children])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
def calls(hass):
    found = []

    async def handler(call):
        found.append((call.service, dict(call.data)))

    for service in ("volume_set", "media_pause", "play_media"):
        hass.services.async_register("media_player", service, handler)
    return found


async def speaker(hass, volume, url=ADONIA_URL, state="playing"):
    hass.states.async_set(SPEAKER, state, {"volume_level": volume, "media_content_id": url})
    await hass.async_block_till_done()


async def play(hass, **data):
    await hass.services.async_call(
        "adonia", "play_album", {"entity_id": SPEAKER, "album": "A100", **data}, blocking=True)


def volumes(calls):
    return [c[1]["volume_level"] for c in calls if c[0] == "volume_set"]


def quiet_now(action="block", **more):
    now = dt_util.now()
    return {"quiet_start": (now - timedelta(hours=1)).strftime("%H:%M:00"),
            "quiet_end": (now + timedelta(hours=1)).strftime("%H:%M:00"),
            "quiet_action": action, "quiet_volume": 10, **more}


def test_ruhezeit_kind_vor_global():
    night = {"quiet_enabled": True, "quiet_start": "20:00:00", "quiet_end": "07:00:00"}
    assert rules.quiet({}, night, time(23, 0))
    assert rules.quiet({}, night, time(6, 59))
    assert not rules.quiet({}, night, time(12, 0))
    assert not rules.quiet({}, {}, time(23, 0))  # global nicht eingeschaltet
    assert not rules.quiet({"quiet_mode": "off"}, night, time(23, 0))
    own = {"quiet_mode": "own", "quiet_start": "12:00:00", "quiet_end": "13:00:00"}
    assert rules.quiet(own, night, time(12, 30)) and not rules.quiet(own, night, time(23, 0))


async def test_startlautstaerke(hass, backend, calls):
    await setup(hass)
    await speaker(hass, 0.8, url="", state="idle")
    await play(hass, child="Lena")
    assert volumes(calls) == [0.2]


async def test_ohne_kind_keine_regeln(hass, backend, calls):
    await setup(hass, options=quiet_now(quiet_enabled=True))
    await speaker(hass, 0.8, url="", state="idle")
    await play(hass)
    await speaker(hass, 0.9)
    assert volumes(calls) == [] and not [c for c in calls if c[0] == "media_pause"]


async def test_maximum_wird_durchgesetzt(hass, backend, calls):
    await setup(hass)
    await speaker(hass, 0.7)
    assert volumes(calls) == [0.4]


@pytest.mark.parametrize("url,state", [
    ("x-sonos-spotify:abc", "playing"), (ADONIA_URL, "paused"), ("", "idle")])
async def test_nur_adonia_wird_geregelt(hass, backend, calls, url, state):
    await setup(hass, options=quiet_now(quiet_enabled=True))
    await speaker(hass, 0.9, url=url, state=state)
    assert calls == []


async def test_maximum_abschaltbar(hass, backend, calls):
    await setup(hass, [child(enforce_max=False)])
    await speaker(hass, 0.7)
    assert calls == []


async def test_ruhezeit_sperrt(hass, backend, calls):
    await setup(hass, options=quiet_now(quiet_enabled=True))
    with pytest.raises(HomeAssistantError, match="Ruhezeit"):
        await play(hass, child="Lena")
    await speaker(hass, 0.2)
    assert [c[0] for c in calls] == ["media_pause"]


async def test_ruhezeit_leise(hass, backend, calls):
    await setup(hass, [child(quiet_mode="own", **quiet_now("volume"))])
    await speaker(hass, 0.8, url="", state="idle")
    await play(hass, child="Lena")
    assert volumes(calls) == [0.1]


async def test_gesperrtes_album(hass, backend, calls):
    await setup(hass, [child(hidden=["A100"])])
    with pytest.raises(HomeAssistantError, match="nicht freigegeben"):
        await play(hass, child="Lena")


async def test_einschlaftimer(hass, backend, calls, hass_ws_client, freezer):
    await setup(hass)
    await speaker(hass, 0.2)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "adonia/sleep", "entity_id": SPEAKER, "minutes": 15})
    assert (await client.receive_json())["result"] == {"sleep": {SPEAKER: 15}}
    freezer.tick(timedelta(minutes=16))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert [c[0] for c in calls] == ["media_pause"]


async def test_favoriten_pro_kind(hass, backend, hass_ws_client, hass_storage):
    hass_storage["adonia.favorites"] = {"version": 1, "key": "adonia.favorites",
                                        "data": {"albums": ["A200"]}}
    await setup(hass, [child(), child(name="Tim")])
    client = await hass_ws_client(hass)

    async def ask(**message):
        await client.send_json_auto_id(message)
        return (await client.receive_json())["result"]

    profiles = await ask(type="adonia/profiles")
    lena, tim = profiles["children"]
    assert lena["favorites"] == ["A200"] == tim["favorites"]  # Startbestand
    assert profiles["sleep_options"] == [15, 30, 45]
    await ask(type="adonia/favorite", number="A100", favorite=True, child=lena["id"])
    assert (await ask(type="adonia/favorites", child=lena["id"]))["favorites"] == ["A200", "A100"]
    assert (await ask(type="adonia/favorites", child=tim["id"]))["favorites"] == ["A200"]
    assert (await ask(type="adonia/favorites"))["favorites"] == ["A200"]


async def test_kind_erfassen_mit_bild(hass, backend, monkeypatch, tmp_path):
    from PIL import Image

    photo = tmp_path / "foto.jpg"
    Image.new("RGB", (2000, 1500), "red").save(photo)

    @contextmanager
    def uploaded(hass, file_id):
        yield photo

    monkeypatch.setattr(config_flow, "process_uploaded_file", uploaded)
    entry = await setup(hass, children=())
    flow = hass.config_entries.subentries
    step = await flow.async_init((entry.entry_id, "child"), context={"source": "user"})
    step = await flow.async_configure(step["flow_id"], {
        "name": "Mia", "symbol": "🐼", "color": "#1d4ed8", "speaker": SPEAKER,
        "start_volume": 20, "max_volume": 40, "enforce_max": True,
        "upload": "0123456789abcdef0123456789abcdef"})
    assert step["step_id"] == "quiet", step
    done = await flow.async_configure(step["flow_id"], {"quiet_mode": "global"})
    assert done["type"] == "create_entry"
    (saved,) = entry.subentries.values()
    assert saved.title == "Mia"
    assert saved.data["picture"].startswith("data:image/jpeg;base64,")
    assert len(saved.data["picture"]) < 20000
    json.dumps(dict(saved.data))


async def test_globale_einstellungen(hass, backend):
    entry = await setup(hass, children=())
    step = await hass.config_entries.options.async_init(entry.entry_id)
    done = await hass.config_entries.options.async_configure(step["flow_id"], {
        "quiet_enabled": True, "quiet_start": "19:30:00", "quiet_end": "06:30:00",
        "quiet_action": "volume", "quiet_volume": 12, "sleep_1": 10, "sleep_2": 20, "sleep_3": 60})
    assert done["type"] == "create_entry"
    assert entry.options["sleep_3"] == 60


async def test_spaeter_erfasstes_kind_wird_ueberwacht_und_filter_lassen_sich_leeren(hass, backend, calls):
    entry = await setup(hass, children=())
    flow = hass.config_entries.subentries
    base = {"name": "Lena", "symbol": "🦊", "color": "#6d28d9", "speaker": SPEAKER,
            "start_volume": 20, "max_volume": 40, "enforce_max": True}
    step = await flow.async_init((entry.entry_id, "child"), context={"source": "user"})
    step = await flow.async_configure(step["flow_id"], {**base, "categories": ["Musicals"]})
    await flow.async_configure(step["flow_id"], {"quiet_mode": "global"})
    await hass.async_block_till_done()
    await speaker(hass, 0.7)
    assert volumes(calls) == [0.4]

    (ident, saved), = entry.subentries.items()
    assert saved.data["categories"] == ["Musicals"]
    step = await flow.async_init((entry.entry_id, "child"),
                                 context={"source": "reconfigure", "subentry_id": ident})
    step = await flow.async_configure(step["flow_id"], base)  # Rubriken geleert
    done = await flow.async_configure(step["flow_id"], {"quiet_mode": "global"})
    assert done["reason"] == "reconfigure_successful"
    assert entry.subentries[ident].data["categories"] == []
