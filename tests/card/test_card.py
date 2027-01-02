"""Die Dashboard-Karte in einem echten Browser, mit nachgebautem Home Assistant."""
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

CARD = Path(__file__).parents[2] / "custom_components" / "adonia" / "frontend" / "adonia-card.js"

SETUP = """(opt) => {
  customElements.get("ha-icon") || customElements.define("ha-icon", class extends HTMLElement {
    connectedCallback() { this.style.cssText = "display:inline-block;width:18px;height:18px"; } });
  customElements.get("ha-form") || customElements.define("ha-form", class extends HTMLElement {});
  const album = (number, title, group, ages = []) => ({ number, title, cover: "", groups: [group], ages });
  window.favorites = opt.favorites;
  window.calls = [];
  window.hass = {
    user: { is_admin: opt.admin },
    entities: { "media_player.b": { platform: "sonos" } },
    states: { "media_player.b": { state: "idle", attributes: { friendly_name: "Büro" } } },
    callService: async (d, s, data) => { window.calls.push([d + "." + s, data]); },
    callWS: async (msg) => {
      if (msg.type === "adonia/tracks") return { tracks: ["Anfang", "Mitte", "Ende"],
        files: ["01 - Anfang", "02 - Mitte", "03 - Ende"] };
      if (msg.type === "adonia/favorite") {
        window.favorites = msg.favorite ? [...window.favorites, msg.number]
          : window.favorites.filter((n) => n !== msg.number);
      }
      return { favorites: [...window.favorites], albums: [
        album("A1", "Bibel", "Hörbibel", ["ab 8 J."]), album("A2", "Kater", "Hörspiele", ["ab 4 J."]),
        album("A3", "Lieder", "Musik"), album("A4", "Wal", "Hörspiele")] };
    },
  };
  window.card = document.createElement("adonia-card");
  card.setConfig(opt.config);
  document.body.append(card);
  card.hass = window.hass;
}"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        instance = p.chromium.launch()
        yield instance
        instance.close()


@pytest.fixture
def show(browser):
    pages = []

    def _show(config=None, favorites=("A2", "A3"), admin=False, width=1024):
        page = browser.new_page(viewport={"width": width, "height": 700})
        pages.append(page)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", lambda r: r.fulfill(body="<meta charset=utf-8>", content_type="text/html"))
        page.goto("http://ha.test/")
        page.add_script_tag(content=CARD.read_text())
        page.evaluate(SETUP, {"config": config or {}, "favorites": list(favorites), "admin": admin})
        page.locator(".tile").first.wait_for(timeout=3000) if favorites else page.wait_for_timeout(200)
        page.errors = errors
        return page

    yield _show
    for page in pages:
        assert not page.errors
        page.close()


def titles(page):
    return page.locator(".play span").all_inner_texts()


def tab(page, name):
    page.locator(".tabs button", has_text=name).click()


def state(page, value, track="01%20-%20Start"):
    page.evaluate("""([value, track]) => { card.hass = { ...hass, states: { "media_player.b": {
      state: value, attributes: { friendly_name: "Büro",
      media_content_id: `https://x.test/s/A2/${track}.mp3` } } } }; }""", [value, track])


# --- Grundfunktionen ---

def test_favoriten_sind_die_startansicht(show):
    page = show()
    assert titles(page) == ["Kater", "Lieder"]
    tab(page, "Alle")
    assert titles(page) == ["Bibel", "Kater", "Lieder", "Wal"]
    tab(page, "Hörspiele")
    assert titles(page) == ["Kater", "Wal"]


def test_suche(show):
    page = show(favorites=[])
    page.locator("input[type=search]").fill("ka")
    assert titles(page) == ["Kater"]


def test_album_starten(show):
    page = show()
    page.locator(".play").first.click()
    assert page.evaluate("calls") == [["adonia.play_album", {"entity_id": "media_player.b", "album": "A2"}]]


def test_steuerung(show):
    page = show()
    state(page, "playing")
    for label in ("Start / Pause", "Zurück", "Weiter", "Leiser", "Lauter"):
        page.get_by_role("button", name=label, exact=True).click()
    assert [c[0].split(".")[1] for c in page.evaluate("calls")] == [
        "media_play_pause", "media_previous_track", "media_next_track", "volume_down", "volume_up"]


# --- Nur Favoriten und Kinderschutz ---

@pytest.mark.parametrize("admin", [True, False])
def test_nur_favoriten(show, admin):
    page = show({"categories": ["__favorites"]}, admin=admin)
    assert titles(page) == ["Kater", "Lieder"]
    for button in page.locator(".tabs button").all():
        button.click()
        assert set(titles(page)) <= {"Kater", "Lieder"}


def test_nur_favoriten_ohne_favoriten_zeigt_nichts(show):
    assert titles(show({"categories": ["__favorites"]}, favorites=[])) == []


def test_nur_favoriten_nach_aenderung_im_editor(show):
    page = show()
    page.evaluate('card.setConfig({ categories: ["__favorites"] })')
    assert titles(page) == ["Kater", "Lieder"]


def test_rubrik_alter_und_ausgeblendet(show):
    page = show({"categories": ["Hörspiele", "Musik"], "ages": ["ab 4 J."], "hidden": ["A4"]})
    tab(page, "Alle")
    assert titles(page) == ["Kater", "Lieder"]


def test_kinder_koennen_keine_herzen_aendern(show):
    page = show()
    assert page.locator(".heart").count() == 0
    assert not page.locator(".edit").is_visible()


def test_admin_bearbeitet_und_es_sperrt_wieder(show):
    page = show(admin=True)
    page.clock.install()
    page.locator(".edit").click()
    page.locator(".heart").first.click()
    assert page.evaluate("favorites") == ["A3"]
    page.clock.run_for(2 * 60 * 1000 + 1000)
    assert page.locator(".heart").count() == 0


# --- Anzeige ---

def test_pause_behaelt_das_album(show):
    page = show()
    state(page, "playing")
    for value in ("paused", "idle"):
        state(page, value)
        assert page.locator(".info strong").inner_text() == "Kater"
        assert page.locator(".info small").inner_text() == "Pausiert"


def test_titelwechsel(show):
    page = show()
    state(page, "playing")
    state(page, "playing", "02%20-%20Weiter")
    assert page.locator(".info span").inner_text() == "02 - Weiter"


def test_lautsprechername_und_falsche_konfiguration(show):
    assert show().locator("select option").all_inner_texts() == ["Büro"]
    page = show({"default_player": "media_player.buro"})
    assert "gibt es nicht" in page.locator(".msg").inner_text()


@pytest.mark.parametrize("width", [360, 390])
@pytest.mark.parametrize("admin", [True, False])
def test_kopf_ist_auf_dem_handy_klein(show, width, admin):
    page = show(admin=admin, width=width)
    assert page.locator(".head").bounding_box()["height"] < 240
    assert page.evaluate("document.documentElement.scrollWidth") <= width


@pytest.mark.parametrize("width", [800, 1024])
def test_kopf_auf_tablet(show, width):
    page = show(admin=True, width=width)
    assert page.locator(".head").bounding_box()["height"] < 280
    assert page.locator(".logo").is_visible()


def test_editor_hat_alle_optionen(show):
    page = show()
    names = page.evaluate("""async () => { const e = document.createElement("adonia-card-editor");
      e.setConfig({}); document.body.append(e); e.hass = hass; await new Promise((r) => setTimeout(r, 50));
      return e.querySelector("ha-form").schema.map((s) => s.name); }""")
    assert names == ["default_player", "players", "categories", "ages", "everyone_edits", "hidden"]


def test_nur_favoriten_heisst_auch_so(show):
    """Bei «Nur Favoriten» standen oben «Alle» und «Hörspiele»."""
    page = show({"categories": ["__favorites"]}, favorites=["A2", "A4"])
    assert page.locator(".tabs button").all_inner_texts() == ["Favoriten"]


def test_nur_favoriten_mit_mehreren_rubriken(show):
    page = show({"categories": ["__favorites"]})
    assert page.locator(".tabs button").all_inner_texts() == ["Favoriten", "Hörspiele", "Musik"]


def test_nur_favoriten_rubrik_faellt_weg(show):
    page = show({"categories": ["__favorites"]}, admin=True)
    tab(page, "Musik")
    page.locator(".edit").click()
    tab(page, "Alle")
    page.locator(".tile", has_text="Lieder").locator(".heart").click()
    tab(page, "Musik")
    page.locator(".edit").click()
    assert titles(page) == ["Kater"]


# --- Titelliste ---

@pytest.mark.parametrize("config", [{}, {"categories": ["__favorites"]}])
def test_titelliste_startet_ab_titel(show, config):
    page = show(config)
    page.locator(".tile", has_text="Kater").get_by_role("button", name="Titel anzeigen").click()
    assert page.locator("dialog .track").all_inner_texts() == ["1\nAnfang", "2\nMitte", "3\nEnde"]
    assert page.evaluate("calls") == []  # Liste öffnen startet nichts
    page.locator("dialog .track", has_text="Mitte").click()
    assert page.evaluate("calls") == [
        ["adonia.play_album", {"entity_id": "media_player.b", "album": "A2", "track": 2}]]
    assert not page.locator("dialog").is_visible()


def test_titelliste_schliessen(show):
    page = show()
    page.locator(".list").first.click()
    page.locator("dialog").get_by_role("button", name="Schliessen").click()
    assert not page.locator("dialog").is_visible()
    assert page.evaluate("calls") == []


def test_titelliste_passt_aufs_handy(show):
    page = show(width=360)
    page.locator(".list").first.click()
    box = page.locator("dialog").bounding_box()
    assert box["width"] <= 360 and box["height"] <= 700


# --- Titelliste im Player ---

def player_list(page):
    return page.locator(".now .now-list")


def test_player_liste_nur_wenn_etwas_laeuft(show):
    page = show()
    assert player_list(page).is_disabled()
    state(page, "playing")
    assert player_list(page).is_enabled()


def test_player_liste_markiert_und_wechselt(show):
    page = show()
    state(page, "playing", "02%20-%20Mitte")
    player_list(page).click()
    assert page.locator("dialog .track.on").inner_text() == "2\nMitte"
    page.locator("dialog .track", has_text="Ende").click()
    assert page.evaluate("calls") == [
        ["adonia.play_album", {"entity_id": "media_player.b", "album": "A2", "track": 3}]]


def test_player_liste_nach_pause(show):
    page = show()
    state(page, "playing")
    state(page, "idle")
    assert player_list(page).is_enabled()


@pytest.mark.parametrize("width", [360, 390, 1024])
def test_player_liste_oben_rechts_ohne_ueberlappung(show, width):
    page = show(width=width)
    before = page.locator(".head").bounding_box()["height"]
    state(page, "playing", "02%20-%20Ein%20sehr%20langer%20Titel%20der%20nicht%20in%20eine%20Zeile%20passt")
    assert page.locator(".head").bounding_box()["height"] <= before + 24
    button, now = player_list(page).bounding_box(), page.locator(".now").bounding_box()
    assert now["x"] + now["width"] - (button["x"] + button["width"]) <= 10
    assert button["y"] - now["y"] <= 10
    for other in [page.locator(".info strong"), page.locator(".info span"), *page.locator(".controls button").all()]:
        box = other.bounding_box()
        text_end = box["x"] + box["width"]
        if other.evaluate("e => e.tagName") != "BUTTON":  # Text darf bis vor den Knopf reichen
            text_end -= other.evaluate("e => parseFloat(getComputedStyle(e).paddingRight)")
        assert (text_end <= button["x"] or box["x"] >= button["x"] + button["width"]
                or box["y"] >= button["y"] + button["height"] or box["y"] + box["height"] <= button["y"])


# --- Kinderprofile ---

def kid(ident, name, speaker, favorites, **more):
    return {"id": ident, "name": name, "symbol": "🦊", "color": "#6d28d9", "speaker": speaker,
            "picture": None, "categories": [], "ages": [], "hidden": [], "max_volume": 40,
            "quiet_until": None, "favorites": favorites, **more}


KIDS = [kid("k1", "Lena", "media_player.lena", ["A2"]), kid("k2", "Tim", "media_player.tim", ["A3"])]

WITH_KIDS = """(kids) => {
  const old = hass.callWS;
  window.messages = [];
  hass.callWS = async (msg) => {
    messages.push(msg);
    if (msg.type === "adonia/profiles") return { children: structuredClone(kids), sleep_options: [15, 30, 45], sleep: {} };
    if (msg.type === "adonia/sleep") return { sleep: msg.minutes ? { [msg.entity_id]: msg.minutes } : {} };
    if (msg.type === "adonia/favorite") return { favorites: msg.favorite ? ["A2", msg.number] : [] };
    return old(msg);
  };
  localStorage.clear();
  card.remove();
  window.card = document.createElement("adonia-card");
  card.setConfig({});
  document.body.append(card);
  card.hass = hass;
}"""


@pytest.fixture
def family(show):
    def _family(kids=KIDS, **kwargs):
        page = show(**kwargs)
        page.evaluate(WITH_KIDS, kids)
        page.locator(".kid").first.wait_for(timeout=3000)
        return page

    return _family


def playing(page, entity="media_player.lena", volume=0.2):
    page.evaluate("""([entity, volume]) => { hass.states = { ...hass.states, [entity]: { state: "playing",
      attributes: { volume_level: volume, media_content_id: "https://x.test/s/A2/01%20-%20Start.mp3" } } };
      card.hass = { ...hass }; }""", [entity, volume])


def test_kinderknoepfe_ersetzen_lautsprecher(family):
    page = family()
    assert page.locator(".kid b").all_inner_texts() == ["Lena", "Tim"]
    assert not page.locator("select").is_visible()
    assert not page.locator(".spk").is_visible()  # kein Admin
    assert titles(page) == ["Kater"]
    assert page.locator(".heading").inner_text() == "Favoriten von Lena"


def test_kind_wechseln_und_abspielen(family):
    page = family()
    page.locator(".kid", has_text="Tim").click()
    assert titles(page) == ["Lieder"]
    page.locator(".play").click()
    assert page.evaluate("calls") == [["adonia.play_album",
        {"entity_id": "media_player.tim", "album": "A3", "child": "k2"}]]


def test_inhalte_pro_kind(family):
    page = family([kid("k1", "Lena", "media_player.lena", ["A2"], categories=["Hörspiele"], hidden=["A4"])])
    tab(page, "Alle")
    assert titles(page) == ["Kater"]


def test_erwachsene_waehlen_jeden_lautsprecher(family):
    page = family(admin=True)
    page.locator(".spk").click()
    assert page.locator("select").is_visible()
    assert titles(page) == ["Kater", "Lieder"]  # gemeinsame Liste
    page.locator(".play").first.click()
    assert page.evaluate("calls")[0][1] == {"entity_id": "media_player.b", "album": "A2"}
    page.locator(".kid", has_text="Lena").click()
    assert not page.locator("select").is_visible()


def test_favorit_gilt_fuer_das_kind(family):
    page = family(admin=True)
    page.locator(".edit").click()
    tab(page, "Alle")
    page.locator(".tile", has_text="Lieder").locator(".heart").click()
    sent = [m for m in page.evaluate("messages") if m["type"] == "adonia/favorite"]
    assert sent == [{"type": "adonia/favorite", "number": "A3", "favorite": True, "child": "k1"}]


def test_maximum_sperrt_lauter(family):
    page = family()
    playing(page, volume=0.2)
    louder = page.get_by_role("button", name="Lauter", exact=True)
    assert louder.is_enabled()
    playing(page, volume=0.4)
    assert louder.is_disabled()
    assert page.locator(".kid", has_text="Lena").locator("i").inner_text() == "♪"


def test_einschlaftimer(family):
    page = family()
    playing(page)
    page.locator(".now-sleep").click()
    assert page.locator("dialog .track").all_inner_texts() == ["15 Minuten", "30 Minuten", "45 Minuten"]
    page.locator("dialog .track", has_text="30").click()
    assert page.locator(".now-sleep").inner_text() == "30′"
    assert {"type": "adonia/sleep", "entity_id": "media_player.lena", "minutes": 30} in page.evaluate("messages")


def test_ruhezeit_wird_angezeigt(family):
    page = family([kid("k1", "Lena", "media_player.lena", ["A2"], quiet_until="07:00")])
    assert page.locator(".kid i").inner_text() == "🌙"


@pytest.mark.parametrize("width,limit", [(360, 300), (390, 300), (1024, 240)])
@pytest.mark.parametrize("admin", [True, False])
def test_kopf_mit_kindern(family, width, limit, admin):
    page = family(width=width, admin=admin)
    playing(page)
    assert page.locator(".head").bounding_box()["height"] < limit
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    title, timer = page.locator(".info strong"), page.locator(".now-sleep").bounding_box()
    box = title.bounding_box()
    assert box["x"] + box["width"] - 90 <= timer["x"]


@pytest.mark.parametrize("width,limit", [(800, 260), (1024, 170)])
def test_kopf_mit_drei_kindern_auf_tablet(family, width, limit):
    page = family(KIDS + [kid("k3", "Mia", "media_player.mia", [])], width=width, admin=True)
    playing(page)
    assert page.locator(".head").bounding_box()["height"] < limit
    assert page.evaluate("document.documentElement.scrollWidth") <= width
