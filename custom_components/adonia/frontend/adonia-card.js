const PAGE = 60;

const PINK = "#e6087f";
const FAV_ONLY = "__favorites";
const ICON_URL = "/adonia_static/icon.png";

const STYLE = `
  :host { display: block; }
  ha-card { overflow: hidden; }
  .head { padding: 16px; background: color-mix(in srgb, ${PINK} 10%, var(--card-background-color, #fff));
    border-bottom: 4px solid ${PINK}; }
  .top { display: flex; align-items: flex-start; gap: 16px; }
  .top .bar { flex: 1; margin: 0; }
  .logo { width: 72px; height: 72px; flex: none; }
  .bar { display: flex; flex-wrap: wrap; gap: 8px; }
  .tabs { margin-top: 12px; }
  button, select, input { font: inherit; font-size: 18px; min-height: 48px; border-radius: 24px;
    border: 1px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff);
    color: var(--primary-text-color, #222); padding: 0 18px; }
  button { cursor: pointer; }
  .tabs button.on { background: ${PINK}; border-color: ${PINK}; color: #fff; }
  .body { padding: 16px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 16px; }
  .tile { position: relative; }
  .play { width: 100%; height: 100%; padding: 0; overflow: hidden; display: flex; flex-direction: column;
    border-radius: 16px; box-shadow: 0 2px 8px rgba(0, 0, 0, .12); }
  .play img { width: 100%; aspect-ratio: 1; object-fit: cover; }
  .play span { padding: 8px; font-size: 15px; }
  .heart { position: absolute; top: 8px; right: 8px; width: 44px; min-height: 44px; padding: 0;
    border: 0; border-radius: 50%; font-size: 24px; color: ${PINK}; }
  .field { display: flex; align-items: center; gap: 8px; padding-left: 14px; border-radius: 24px;
    border: 1px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff); }
  .field ha-icon { color: ${PINK}; }
  .field select, .field input { border: 0; background: transparent; padding-left: 0; }
  button ha-icon { margin-right: 6px; vertical-align: middle; }
  .heart ha-icon { margin: 0; }
  .now { display: flex; align-items: center; gap: 14px; margin-top: 12px; padding: 10px;
    border-radius: 16px; background: var(--card-background-color, #fff); }
  .now[hidden] { display: none; }
  .now img { width: 88px; height: 88px; border-radius: 10px; object-fit: cover; flex: none; }
  .now small { display: block; color: ${PINK}; font-weight: 600; }
  .now strong { display: block; font-size: 20px; }
  .msg { padding-top: 12px; }
  .msg:empty { display: none; }
  .more { margin-top: 16px; }
`;

const GROUP_ICONS = {
  "Hörbibel": "mdi:book-cross", "Hörspiele": "mdi:drama-masks",
  "Musik": "mdi:music", "Musicals": "mdi:microphone-variant",
};

const icon = (name) => { const node = document.createElement("ha-icon"); node.setAttribute("icon", name); return node; };

/* Adonia stream links contain the album number as a path segment. */
function nowPlaying(state, albums) {
  if (!state || !["playing", "paused", "buffering"].includes(state.state)) return null;
  let parts;
  try { parts = new URL(state.attributes.media_content_id).pathname.split("/").map(decodeURIComponent); }
  catch (e) { return null; }
  const album = albums.find((a) => parts.includes(a.number));
  return album && { album, track: parts[parts.length - 1].replace(/\.mp3$/i, ""), paused: state.state === "paused" };
}

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

class AdoniaCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._view = "fav";
    this._limit = PAGE;
    this._search = "";
    if (this._speaker && this._hass) this._fillPlayers();
    if (this._albums) { this._view = "all"; this._render(); }
  }

  _favoritesOnly() { return Boolean(this._config.categories?.includes(FAV_ONLY)); }

  _categories() { return (this._config.categories || []).filter((c) => c !== FAV_ONLY); }

  /* Parental filter: applies to every tab, favourites included. */
  _allowed(album) {
    const { ages, hidden } = this._config;
    const categories = this._categories();
    if (this._favoritesOnly() && !this._favorites.has(album.number)) return false;
    if (hidden?.includes(album.number)) return false;
    if (categories?.length && !album.groups.some((g) => categories.includes(g))) return false;
    // Albums without an age label stay visible.
    if (ages?.length && album.ages?.length && !album.ages.some((a) => ages.includes(a))) return false;
    return true;
  }

  static getConfigElement() { return document.createElement("adonia-card-editor"); }

  _fillPlayers() {
    const ids = [...this._players()];
    const preset = this._config.default_player;
    if (preset && !ids.includes(preset)) ids.unshift(preset);
    this._speaker.replaceChildren(...ids.map((id) =>
      el("option", { value: id }, this._hass.states[id]?.attributes.friendly_name || id)));
    let saved;
    try { saved = localStorage.getItem("adonia-speaker"); } catch (e) { /* storage not available */ }
    const choice = preset || saved;
    if (choice && ids.includes(choice)) this._speaker.value = choice;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.shadowRoot) this._build();
    else this._updateNow();
  }

  _updateNow() {
    if (!this._now || !this._albums) return;
    const playing = nowPlaying(this._hass.states[this._speaker.value], this._albums);
    const key = playing ? `${playing.album.number}|${playing.track}|${playing.paused}` : "";
    if (key === this._nowKey) return;
    this._nowKey = key;
    this._now.hidden = !playing;
    if (!playing) { this._now.replaceChildren(); return; }
    this._msg.textContent = "";
    this._now.replaceChildren(
      el("img", { src: playing.album.cover || "", alt: "" }),
      el("div", {},
        el("small", {}, playing.paused ? "Pausiert" : "Läuft gerade"),
        el("strong", {}, playing.album.title),
        el("span", {}, playing.track)));
  }

  getCardSize() { return 12; }

  static getStubConfig() { return {}; }

  _players() {
    if (this._config.players?.length) return this._config.players;
    return Object.keys(this._hass.states).filter(
      (id) => id.startsWith("media_player.") && this._hass.entities?.[id]?.platform === "sonos");
  }

  async _build() {
    const root = this.attachShadow({ mode: "open" });
    this._speaker = el("select", { ariaLabel: "Lautsprecher" });
    this._fillPlayers();
    this._speaker.onchange = () => {
      this._updateNow();
      try { localStorage.setItem("adonia-speaker", this._speaker.value); } catch (e) { /* ignore */ }
    };
    this._tabs = el("div", { className: "bar tabs" });
    const search = el("input", { type: "search", placeholder: "Suchen…", ariaLabel: "Suchen" });
    search.oninput = () => { this._search = search.value.toLowerCase(); this._limit = PAGE; this._render(); };
    const pause = el("button", {}, icon("mdi:play-pause"), "Pause / Weiter");
    pause.onclick = () => this._call("media_player", "media_play_pause", { entity_id: this._speaker.value });
    this._msg = el("div", { className: "msg", textContent: "Lade…" });
    this._now = el("div", { className: "now", hidden: true });
    this._grid = el("div", { className: "grid" });
    this._more = el("button", { className: "more", textContent: "Mehr anzeigen", hidden: true });
    this._more.onclick = () => { this._limit += PAGE; this._render(); };
    root.append(el("style", { textContent: STYLE }), el("ha-card", {},
      el("div", { className: "head" },
        el("div", { className: "top" },
          el("div", { className: "bar" },
            el("label", { className: "field" }, icon("mdi:speaker"), this._speaker),
            pause,
            el("label", { className: "field" }, icon("mdi:magnify"), search)),
          el("img", { className: "logo", src: ICON_URL, alt: "Adonia" })),
        this._now, this._tabs, this._msg),
      el("div", { className: "body" }, this._grid, this._more)));

    try {
      const data = await this._hass.callWS({ type: "adonia/library" });
      this._albums = data.albums.sort((a, b) => a.title.localeCompare(b.title, "de"));
      this._favorites = new Set(data.favorites);
      if (!this._favorites.size) this._view = "all";
      this._msg.textContent = "";
      this._render();
      this._updateNow();
    } catch (err) {
      this._msg.textContent = `Fehler: ${err.message}`;
    }
  }

  async _call(domain, service, data) {
    if (!data.entity_id) { this._msg.textContent = "Kein Lautsprecher gefunden."; return false; }
    try {
      await this._hass.callService(domain, service, data);
      return true;
    } catch (err) {
      this._msg.textContent = `Fehler: ${err.message}`;
      return false;
    }
  }

  async _play(album) {
    if (this._busy) return;
    this._busy = true;
    this._msg.textContent = `Starte «${album.title}»…`;
    if (await this._call("adonia", "play_album", { entity_id: this._speaker.value, album: album.number })) {
      this._msg.textContent = "";
    }
    this._busy = false;
  }

  async _toggle(album) {
    try {
      const result = await this._hass.callWS(
        { type: "adonia/favorite", number: album.number, favorite: !this._favorites.has(album.number) });
      this._favorites = new Set(result.favorites);
      this._render();
    } catch (err) {
      this._msg.textContent = `Fehler: ${err.message}`;
    }
  }

  _render() {
    if (!this._albums) return;
    const allowed = this._albums.filter((a) => this._allowed(a));
    const groups = [...new Set(allowed.flatMap((a) => a.groups))]
      .filter((g) => !this._categories().length || this._categories().includes(g));
    const favoritesOnly = this._favoritesOnly();
    if (favoritesOnly && this._view === "fav") this._view = "all";
    const tabs = [...(favoritesOnly ? [] : [["fav", "Favoriten", "mdi:heart"]]), ["all", "Alle", "mdi:view-grid"],
      ...groups.map((g) => [g, g, GROUP_ICONS[g] || "mdi:album"])];
    this._tabs.replaceChildren(...tabs.map(([key, label, symbol]) => {
      const button = el("button", { className: this._view === key ? "on" : "" }, icon(symbol), label);
      button.onclick = () => { this._view = key; this._limit = PAGE; this._render(); };
      return button;
    }));
    const list = allowed.filter((a) =>
      (this._view === "all" || (this._view === "fav" ? this._favorites.has(a.number) : a.groups.includes(this._view)))
      && a.title.toLowerCase().includes(this._search));
    this._grid.replaceChildren(...list.slice(0, this._limit).map((album) => {
      const play = el("button", { className: "play" },
        el("img", { src: album.cover || "", alt: "", loading: "lazy" }), el("span", {}, album.title));
      play.onclick = () => this._play(album);
      const fav = this._favorites.has(album.number);
      const heart = el("button", { className: "heart", ariaLabel: "Favorit" },
        icon(fav ? "mdi:heart" : "mdi:heart-outline"));
      heart.onclick = () => this._toggle(album);
      // With "favourites only" the kids must not be able to remove them.
      return el("div", { className: "tile" }, play, ...(favoritesOnly ? [] : [heart]));
    }));
    this._more.hidden = list.length <= this._limit;
  }
}

class AdoniaCardEditor extends HTMLElement {
  setConfig(config) { this._config = config; this._render(); }

  set hass(hass) {
    this._hass = hass;
    if (!this._library) this._load();
    this._render();
  }

  async _load() {
    this._library = [];
    try {
      this._library = (await this._hass.callWS({ type: "adonia/library" })).albums;
      this._schemaReady = false;
      this._render();
    } catch (e) { /* editor still works for the speakers */ }
  }

  _select(values, labels = (v) => v) {
    return { select: { multiple: true, mode: "dropdown",
      options: values.map((v) => ({ value: v, label: labels(v) })) } };
  }

  _schema(speaker) {
    const albums = this._library || [];
    const unique = (key) => [...new Set(albums.flatMap((a) => a[key] || []))]
      .sort((a, b) => a.localeCompare(b, "de", { numeric: true }));
    const titles = new Map(albums.map((a) => [a.number, a.title]));
    return [
      { name: "default_player", selector: { entity: speaker } },
      { name: "players", selector: { entity: { ...speaker, multiple: true } } },
      { name: "categories", selector: this._select([FAV_ONLY, ...unique("groups")],
        (v) => (v === FAV_ONLY ? "♥ Nur Favoriten" : v)) },
      { name: "ages", selector: this._select(unique("ages")) },
      { name: "hidden", selector: this._select(
        [...titles.keys()].sort((a, b) => titles.get(a).localeCompare(titles.get(b), "de")),
        (n) => titles.get(n)) },
    ];
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      const labels = {
        default_player: "Standard-Lautsprecher",
        players: "Wählbare Lautsprecher (leer = alle Sonos)",
        categories: "Erlaubte Rubriken (leer = alle)",
        ages: "Erlaubte Altersstufen (leer = alle)",
        hidden: "Ausgeblendete Alben",
      };
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (field) => labels[field.name];
      this._form.addEventListener("value-changed", (event) => this.dispatchEvent(new CustomEvent(
        "config-changed", { detail: { config: event.detail.value }, bubbles: true, composed: true })));
      this.append(this._form);
    }
    if (!this._schemaReady) {
      this._form.schema = this._schema({ filter: { domain: "media_player", integration: "sonos" } });
      this._schemaReady = true;
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
  }
}

if (!customElements.get("adonia-card")) {
  customElements.define("adonia-card-editor", AdoniaCardEditor);
  customElements.define("adonia-card", AdoniaCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "adonia-card", name: "Adonia", description: "Adonia-Alben mit Favoriten" });
}
