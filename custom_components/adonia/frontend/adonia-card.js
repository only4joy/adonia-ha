const PAGE = 60;

const STYLE = `
  ha-card { padding: 16px; }
  .bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
  button, select, input { font: inherit; font-size: 18px; min-height: 48px; border-radius: 12px;
    border: 1px solid var(--divider-color); background: var(--card-background-color);
    color: var(--primary-text-color); padding: 0 16px; }
  button { cursor: pointer; }
  button.on { background: var(--primary-color); color: var(--text-primary-color); }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 12px; }
  .tile { position: relative; }
  .play { width: 100%; height: 100%; padding: 0; overflow: hidden; display: flex; flex-direction: column; }
  .play img { width: 100%; aspect-ratio: 1; object-fit: cover; }
  .play span { padding: 8px; font-size: 15px; }
  .heart { position: absolute; top: 6px; right: 6px; width: 48px; padding: 0; font-size: 26px; color: #e5097f; }
  .msg { padding: 8px 0; min-height: 1.4em; }
`;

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

  /* Parental filter: applies to every tab, favourites included. */
  _allowed(album) {
    const { categories, ages, hidden } = this._config;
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
      try { localStorage.setItem("adonia-speaker", this._speaker.value); } catch (e) { /* ignore */ }
    };
    this._tabs = el("div", { className: "bar" });
    const search = el("input", { type: "search", placeholder: "Suchen…" });
    search.oninput = () => { this._search = search.value.toLowerCase(); this._limit = PAGE; this._render(); };
    const pause = el("button", { textContent: "⏯ Pause / Weiter" });
    pause.onclick = () => this._call("media_player", "media_play_pause", { entity_id: this._speaker.value });
    this._msg = el("div", { className: "msg", textContent: "Lade…" });
    this._grid = el("div", { className: "grid" });
    this._more = el("button", { textContent: "Mehr anzeigen", hidden: true });
    this._more.onclick = () => { this._limit += PAGE; this._render(); };
    root.append(el("style", { textContent: STYLE }), el("ha-card", {},
      el("div", { className: "bar" }, this._speaker, pause, search),
      this._tabs, this._msg, this._grid, this._more));

    try {
      const data = await this._hass.callWS({ type: "adonia/library" });
      this._albums = data.albums.sort((a, b) => a.title.localeCompare(b.title, "de"));
      this._favorites = new Set(data.favorites);
      if (!this._favorites.size) this._view = "all";
      this._msg.textContent = "";
      this._render();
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
      this._msg.textContent = `Läuft: ${album.title}`;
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
      .filter((g) => !this._config.categories?.length || this._config.categories.includes(g));
    const tabs = [["fav", "♥ Favoriten"], ["all", "Alle"], ...groups.map((g) => [g, g])];
    this._tabs.replaceChildren(...tabs.map(([key, label]) => {
      const button = el("button", { textContent: label, className: this._view === key ? "on" : "" });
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
      const heart = el("button", { className: "heart", textContent: fav ? "♥" : "♡", ariaLabel: "Favorit" });
      heart.onclick = () => this._toggle(album);
      return el("div", { className: "tile" }, play, heart);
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
      { name: "categories", selector: this._select(unique("groups")) },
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
