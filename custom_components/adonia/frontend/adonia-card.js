const PAGE = 60;
const LOCK_AFTER_MS = 2 * 60 * 1000;
const REFRESH_MS = 30 * 1000;

const PINK = "#e6087f";
const FAV_ONLY = "__favorites";
const ICON_URL = "/adonia_static/icon.png";

const STYLE = `
  :host { display: block; }
  ha-card { display: block; overflow: hidden; container-type: inline-size; }
  .head { display: flex; flex-wrap: wrap; align-items: center; gap: 12px 16px; padding: 12px 16px;
    background: color-mix(in srgb, ${PINK} 10%, var(--card-background-color, #fff));
    border-bottom: 4px solid ${PINK}; }
  .now { position: relative; box-sizing: border-box; flex: 0 1 330px; display: flex; align-items: center; gap: 10px; padding: 8px; min-width: 0;
    border-radius: 16px; background: var(--card-background-color, #fff); }
  .cover { width: 84px; height: 84px; border-radius: 10px; flex: none; display: flex; align-items: center;
    justify-content: center; color: ${PINK}; background: color-mix(in srgb, ${PINK} 12%, transparent); }
  img.cover { object-fit: cover; }
  .info { flex: 1; min-width: 0; }
  .info small, .info strong, .info span { display: block; white-space: nowrap; overflow: hidden;
    text-overflow: ellipsis; }
  .info small { color: ${PINK}; font-weight: 600; }
  .info span { font-size: 13px; }
  .info small, .info strong, .info span { padding-right: 90px; }
  /* With children's buttons there is less room: icons only, tabs in one scrolling row. */
  .with-kids .edit span, .with-kids .spk span { display: none; }
  .with-kids .edit ha-icon, .with-kids .spk ha-icon { margin: 0; }
  .with-kids .bar { flex-wrap: nowrap; }
  .with-kids .field { flex: 1 1 0; min-width: 0; }
  .with-kids .field select, .with-kids .field input { width: 100%; min-width: 0; }
  .with-kids .tabs { overflow-x: auto; scrollbar-width: none; }
  .with-kids .tabs button { flex: none; white-space: nowrap; }
  .now .now-sleep { position: absolute; top: 8px; right: 54px; width: 40px; padding: 0; font-size: 13px;
    font-weight: 700; color: ${PINK}; }
  .now-sleep ha-icon { margin: 0; }
  .kids { display: flex; flex-wrap: wrap; gap: 8px; }
  .kids:empty { display: none; }
  .kid { position: relative; width: 76px; height: 88px; padding: 0; border-radius: 18px; border: 4px solid transparent;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; }
  .kid img { width: 44px; height: 44px; border-radius: 50%; object-fit: cover; }
  .kid .symbol { font-size: 34px; line-height: 44px; }
  .kid b { font-size: 14px; max-width: 100%; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
  .kid i { position: absolute; top: 0; right: 4px; font-style: normal; font-size: 13px; }
  .field[hidden], .spk[hidden] { display: none; }
  .spk.on { background: ${PINK}; border-color: ${PINK}; color: #fff; }
  .heading { margin: 0 0 12px; font-size: 20px; }
  .heading:empty { display: none; }
  .choices { display: flex; flex-direction: column; gap: 8px; padding: 12px; }
  .now .now-list { position: absolute; top: 8px; right: 8px; width: 40px; padding: 0;
    background: ${PINK}; border-color: ${PINK}; color: #fff; }
  .now-list ha-icon { margin: 0; }
  .track.on { border-color: ${PINK}; font-weight: 700;
    background: color-mix(in srgb, ${PINK} 12%, var(--card-background-color, #fff)); }
  .controls { display: flex; gap: 4px; margin-top: 4px; }
  .controls button { width: 40px; padding: 0; }
  .controls button ha-icon { margin: 0; }
  .middle { flex: 1 1 260px; min-width: 0; }
  .logo { width: 64px; height: 64px; flex: none; margin-left: auto; }
  .bar { display: flex; flex-wrap: wrap; gap: 6px; }
  .tabs { margin-top: 8px; }
  button, select, input { font: inherit; font-size: 16px; min-height: 40px; border-radius: 20px;
    border: 1px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff);
    color: var(--primary-text-color, #222); padding: 0 14px; }
  button { cursor: pointer; }
  button:disabled { opacity: .4; cursor: default; }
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
  .field { display: flex; align-items: center; gap: 6px; padding-left: 12px; border-radius: 20px;
    border: 1px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff); }
  .field ha-icon { color: ${PINK}; }
  .field select, .field input { border: 0; background: transparent; padding-left: 0; }
  button ha-icon { margin-right: 6px; vertical-align: middle; }
  .heart ha-icon { margin: 0; }
  .mark { position: absolute; top: 8px; right: 8px; width: 36px; height: 36px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center; pointer-events: none; color: ${PINK};
    background: var(--card-background-color, #fff); }
  .list { position: absolute; top: 8px; left: 8px; width: 44px; min-height: 44px; padding: 0;
    border: 0; border-radius: 50%; color: ${PINK}; box-shadow: 0 1px 4px rgba(0, 0, 0, .25); }
  .list ha-icon { margin: 0; }
  dialog { box-sizing: border-box; width: min(460px, calc(100vw - 24px)); max-height: 85vh; padding: 0;
    border: 0; border-radius: 20px; background: var(--card-background-color, #fff);
    color: var(--primary-text-color, #222); }
  dialog::backdrop { background: rgba(0, 0, 0, .5); }
  .dialog-head { position: sticky; top: 0; display: flex; align-items: center; gap: 12px; padding: 12px;
    background: var(--card-background-color, #fff); border-bottom: 4px solid ${PINK}; }
  .dialog-head img { width: 64px; height: 64px; border-radius: 10px; object-fit: cover; }
  .dialog-head strong { flex: 1; min-width: 0; }
  .close { flex: none; width: 44px; min-height: 44px; padding: 0; }
  .close ha-icon { margin: 0; }
  .tracks { display: flex; flex-direction: column; gap: 6px; padding: 12px; }
  .track { display: flex; gap: 12px; align-items: center; min-height: 48px; padding: 8px 16px;
    text-align: left; }
  .track b { color: ${PINK}; min-width: 1.5em; }
  .edit.on { background: ${PINK}; border-color: ${PINK}; color: #fff; }
  .edit[hidden] { display: none; }
  .msg { padding: 12px 16px 0; }
  .msg:empty { display: none; }
  .more { margin-top: 16px; }
  /* Phone or narrow column: keep the header small so that albums stay visible. */
  @container (max-width: 600px) {
    .head { gap: 8px; padding: 8px; }
    .now { flex: 1 1 100%; padding: 6px; gap: 8px; }
    .cover { width: 72px; height: 72px; }
    .info small, .logo, .edit span { display: none; }
    .info strong { font-size: 14px; }
    .info span { font-size: 12px; }
    .controls { margin-top: 2px; }
    .controls button, .now .now-list, .now .now-sleep { min-height: 34px; }
    .now .now-list { top: 6px; right: 6px; }
    .now .now-sleep { top: 6px; right: 52px; }
    .kids { flex: 1 1 100%; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
    .kid { flex: none; width: 72px; height: 68px; gap: 0; }
    .kid img { width: 34px; height: 34px; }
    .kid .symbol { font-size: 26px; line-height: 34px; }
    .kid b { font-size: 13px; }
    .spk span { display: none; }
    .spk { flex: none; padding: 0 10px; }
    .spk ha-icon { margin: 0; }
    .middle { flex-basis: 100%; }
    .bar { flex-wrap: nowrap; }
    button, select, input { min-height: 36px; }
    .field { flex: 1 1 0; min-width: 0; padding-left: 10px; }
    .field select, .field input { width: 100%; min-width: 0; padding-right: 8px; }
    .edit { flex: none; padding: 0 10px; }
    .edit ha-icon { margin: 0; }
    .tabs { margin-top: 6px; overflow-x: auto; scrollbar-width: none; }
    .tabs button { flex: none; white-space: nowrap; padding: 0 12px; }
    .body { padding: 12px; }
    .grid { gap: 12px; }
  }
`;

const GROUP_ICONS = {
  "Hörbibel": "mdi:book-cross", "Hörspiele": "mdi:drama-masks",
  "Musik": "mdi:music", "Musicals": "mdi:microphone-variant",
};

const icon = (name) => { const node = document.createElement("ha-icon"); node.setAttribute("icon", name); return node; };

/* Adonia stream links contain the album number as a path segment. */
function nowPlaying(state, albums) {
  if (!state || !["playing", "paused", "buffering", "idle"].includes(state.state)) return null;
  let parts;
  try { parts = new URL(state.attributes.media_content_id).pathname.split("/").map(decodeURIComponent); }
  catch (e) { return null; }
  const album = albums.find((a) => parts.includes(a.number));
  return album && { album, track: parts[parts.length - 1].replace(/\.mp3$/i, ""), paused: ["paused", "idle"].includes(state.state) };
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
    if (this._albums) { this._applyProfiles({ children: this._kids, sleep_options: this._sleepOptions, sleep: this._sleep }); this._view = "all"; this._render(); }
  }

  _favoritesOnly() { return Boolean(this._config.categories?.includes(FAV_ONLY)); }

  _categories() { return (this._config.categories || []).filter((c) => c !== FAV_ONLY); }

  /* The child whose profile is shown; none for adults or without profiles. */
  _kid() { return this._kids?.find((k) => k.id === this._child) || null; }

  _visibleKids() {
    const wanted = this._config.children;
    return (this._kids || []).filter((k) => !wanted?.length || wanted.includes(k.id));
  }

  _target() { return this._kid()?.speaker || this._speaker.value; }

  _applyProfiles(data) {
    this._kids = data?.children || [];
    this._sleepOptions = data?.sleep_options || [15, 30, 45];
    this._sleep = data?.sleep || {};
    const kids = this._visibleKids();
    const admin = Boolean(this._hass.user?.is_admin);
    if (!admin) this._adult = false;
    if (this._adult || !kids.length) this._child = null;
    else if (!kids.some((k) => k.id === this._child)) {
      let saved;
      try { saved = localStorage.getItem("adonia-child"); } catch (e) { /* storage not available */ }
      this._child = kids.some((k) => k.id === saved) ? saved : kids[0].id;
    }
    const kid = this._kid();
    this._favorites = new Set(kid ? kid.favorites : this._shared);
  }

  _choose(id) {
    this._child = id;
    this._adult = !id;
    if (id) { try { localStorage.setItem("adonia-child", id); } catch (e) { /* ignore */ } }
    const kid = this._kid();
    this._favorites = new Set(kid ? kid.favorites : this._shared);
    this._view = this._favorites.size ? "fav" : "all";
    this._limit = PAGE;
    this._msg.textContent = "";
    this._render();
    this._nowKey = null;
    this._updateNow();
  }

  _renderKids() {
    if (!this._kidsBar) return;
    const kids = this._visibleKids();
    const playing = (kid) => {
      const state = this._hass.states[kid.speaker];
      return state?.state === "playing" && nowPlaying(state, this._albums || []);
    };
    const key = JSON.stringify(kids.map((k) =>
      [k.id, k.name, k.symbol, k.color, k.picture?.length, k.quiet_until, Boolean(playing(k)), k.id === this._child]));
    if (key !== this._kidsKey) {
      this._kidsKey = key;
      this._kidsBar.replaceChildren(...kids.map((kid) => {
        const button = el("button", { className: "kid", title: kid.name },
          kid.picture ? el("img", { src: kid.picture, alt: "" }) : el("span", { className: "symbol" }, kid.symbol),
          el("b", {}, kid.name));
        const mark = kid.quiet_until ? "🌙" : playing(kid) ? "♪" : "";
        if (mark) button.append(el("i", {}, mark));
        button.ariaPressed = String(kid.id === this._child);
        if (kid.id === this._child) {
          button.style.borderColor = kid.color;
          button.style.background = `color-mix(in srgb, ${kid.color} 14%, var(--card-background-color, #fff))`;
        }
        button.onclick = () => this._choose(kid.id);
        return button;
      }));
    }
    const admin = Boolean(this._hass.user?.is_admin);
    this._head.className = kids.length ? "head with-kids" : "head";
    // With profiles the speaker follows the child; adults can open the choice.
    this._speakerField.hidden = kids.length > 0 && !this._adult;
    this._speakerButton.hidden = !(kids.length && admin);
    this._speakerButton.className = this._adult ? "spk on" : "spk";
    const kid = this._kid();
    this._head.style.background = kid
      ? `color-mix(in srgb, ${kid.color} 12%, var(--card-background-color, #fff))` : "";
    this._head.style.borderBottomColor = kid ? kid.color : "";
  }

  _showSleep() {
    const speaker = this._target();
    const close = el("button", { className: "close", ariaLabel: "Schliessen" }, icon("mdi:close"));
    close.onclick = () => this._dialog.close();
    const choice = (minutes, label) => {
      const button = el("button", { className: "track" }, icon(minutes ? "mdi:power-sleep" : "mdi:timer-off"), label);
      button.onclick = async () => {
        this._dialog.close();
        try {
          this._sleep = (await this._hass.callWS({ type: "adonia/sleep", entity_id: speaker, minutes })).sleep;
          this._nowKey = null;
          this._updateNow();
        } catch (err) { this._msg.textContent = `Fehler: ${err.message}`; }
      };
      return button;
    };
    const choices = this._sleepOptions.map((m) => choice(m, `${m} Minuten`));
    if (this._sleep[speaker]) choices.push(choice(0, `Timer ausschalten (noch ${this._sleep[speaker]} Min.)`));
    this._dialog.replaceChildren(el("div", { className: "dialog-head" },
      el("strong", {}, "Einschlaftimer"), close), el("div", { className: "choices" }, ...choices));
    this._dialog.showModal();
  }

  /* Parental filter: applies to every tab, favourites included. */
  _allowed(album) {
    const kid = this._kid();
    if (kid) {
      if (kid.hidden.includes(album.number)) return false;
      if (kid.categories.length && !album.groups.some((g) => kid.categories.includes(g))) return false;
      if (kid.ages.length && album.ages?.length && !album.ages.some((a) => kid.ages.includes(a))) return false;
    }
    const { ages, hidden } = this._config;
    const categories = this._categories();
    // While editing, every permitted album is listed so that favourites can be added.
    if (this._favoritesOnly() && !this._editing && !this._favorites.has(album.number)) return false;
    if (hidden?.includes(album.number)) return false;
    if (categories?.length && !album.groups.some((g) => categories.includes(g))) return false;
    // Albums without an age label stay visible.
    if (ages?.length && album.ages?.length && !album.ages.some((a) => ages.includes(a))) return false;
    return true;
  }

  static getConfigElement() { return document.createElement("adonia-card-editor"); }

  _fillPlayers() {
    // Only speakers that exist; a typo in the configuration is reported instead.
    const ids = this._players().filter((id) => this._hass.states[id]);
    const preset = this._config.default_player;
    this._missing = preset && !this._hass.states[preset] ? preset : null;
    if (preset && !this._missing && !ids.includes(preset)) ids.unshift(preset);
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
    else { this._updateNow(); this._updateEdit(); }
  }

  /* Pick up favourites that were changed on another device. */
  connectedCallback() {
    this._refresh = setInterval(() => this._loadFavorites(), REFRESH_MS);
    this._loadFavorites();
  }

  disconnectedCallback() {
    clearInterval(this._refresh);
    clearTimeout(this._lockTimer);
    this._setEditing(false);
    this._dialog?.close();
  }

  async _loadFavorites() {
    if (!this._albums) return;
    try {
      const profiles = await this._hass.callWS({ type: "adonia/profiles" });
      this._shared = (await this._hass.callWS({ type: "adonia/favorites" })).favorites;
      const before = JSON.stringify([this._child, [...this._favorites].sort(), this._kids, this._sleep]);
      this._applyProfiles(profiles);
      if (before === JSON.stringify([this._child, [...this._favorites].sort(), this._kids, this._sleep])) return;
      this._render();
      this._nowKey = null;
      this._updateNow();
    } catch (e) { /* try again next time */ }
  }

  _mayEdit() { return Boolean(this._config.everyone_edits || this._hass.user?.is_admin); }

  _updateEdit() {
    if (!this._edit) return;
    this._edit.hidden = !this._mayEdit();
    if (this._edit.hidden && this._editing) this._setEditing(false);
  }

  _setEditing(on) {
    clearTimeout(this._lockTimer);
    if (on) this._lockTimer = setTimeout(() => this._setEditing(false), LOCK_AFTER_MS);
    if (Boolean(this._editing) === on || !this._edit) return;
    this._editing = on;
    this._edit.className = on ? "edit on" : "edit";
    this._edit.replaceChildren(icon(on ? "mdi:lock-open-variant" : "mdi:lock"),
      el("span", {}, on ? "Fertig" : "Favoriten bearbeiten"));
    this._edit.title = this._edit.ariaLabel = on ? "Fertig" : "Favoriten bearbeiten";
    this._render();
  }

  _updateNow() {
    if (!this._now) return;
    const id = this._target();
    const state = this._hass.states[id];
    const kid = this._kid();
    this._last = this._last || {};
    let playing = nowPlaying(state, this._albums || []);
    const running = ["playing", "paused", "buffering"].includes(state?.state);
    // Something else is playing: forget what we remembered for this speaker.
    if (running && !playing) delete this._last[id];
    if (playing) this._last[id] = playing;
    else if (state?.state === "idle") playing = this._last[id] && { ...this._last[id], paused: true };
    const active = running || Boolean(playing);
    const paused = state?.state === "paused" || Boolean(playing?.paused);
    this._renderKids();
    const level = Math.round((state?.attributes.volume_level ?? 0) * 100);
    const key = [id, kid?.id, state?.state, playing?.album.number, playing?.track, level, this._sleep?.[id]].join("|");
    if (key === this._nowKey) return;
    this._nowKey = key;
    const title = playing?.album.title || (active && state.attributes.media_title) || "Nichts läuft";
    const cover = playing?.album.cover
      ? el("img", { className: "cover", src: playing.album.cover, alt: "" })
      : el("div", { className: "cover" }, icon("mdi:music-note"));
    this._cover.replaceWith(cover);
    this._cover = cover;
    const label = !active ? "Bereit" : paused ? "Pausiert" : "Läuft gerade";
    this._label.textContent = kid ? (paused && active ? `${kid.name} · Pause` : `Bei ${kid.name}`) : label;
    this._title.textContent = this._title.title = title;
    this._track.textContent = playing?.track || "";
    this._toggleButton.replaceChildren(icon(active && !paused ? "mdi:pause" : "mdi:play"));
    for (const button of this._controls) button.disabled = !active;
    if (kid && level >= kid.max_volume) this._louder.disabled = true;
    this._sleepButton.disabled = !active && !this._sleep?.[id];
    this._sleepButton.replaceChildren(this._sleep?.[id] ? `${this._sleep[id]}′` : icon("mdi:power-sleep"));
    this._current = playing;
    this._listButton.disabled = !playing;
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
    this._edit = el("button", { className: "edit", title: "Favoriten bearbeiten", ariaLabel: "Favoriten bearbeiten" },
      icon("mdi:lock"), el("span", {}, "Favoriten bearbeiten"));
    this._edit.onclick = () => this._setEditing(!this._editing);
    this._updateEdit();
    const search = el("input", { type: "search", placeholder: "Suchen…", ariaLabel: "Suchen" });
    search.oninput = () => { this._search = search.value.toLowerCase(); this._limit = PAGE; this._render(); };
    const control = (symbol, label, service) => {
      const button = el("button", { ariaLabel: label, title: label, disabled: true }, icon(symbol));
      button.onclick = () => this._call("media_player", service, { entity_id: this._target() });
      return button;
    };
    this._toggleButton = control("mdi:play", "Start / Pause", "media_play_pause");
    this._controls = [
      control("mdi:skip-previous", "Zurück", "media_previous_track"),
      this._toggleButton,
      control("mdi:skip-next", "Weiter", "media_next_track"),
      control("mdi:volume-minus", "Leiser", "volume_down"),
      control("mdi:volume-plus", "Lauter", "volume_up"),
    ];
    this._louder = this._controls[4];
    this._kidsBar = el("div", { className: "kids" });
    this._speakerField = el("label", { className: "field" }, icon("mdi:speaker"), this._speaker);
    this._speakerButton = el("button", { className: "spk", hidden: true, title: "Alle Lautsprecher", ariaLabel: "Alle Lautsprecher" },
      icon("mdi:speaker"), el("span", {}, "Lautsprecher"));
    this._speakerButton.onclick = () => this._choose(this._adult ? this._visibleKids()[0].id : null);
    this._sleepButton = el("button", { className: "now-sleep", ariaLabel: "Einschlaftimer", title: "Einschlaftimer",
      disabled: true }, icon("mdi:power-sleep"));
    this._sleepButton.onclick = () => this._showSleep();
    this._heading = el("h2", { className: "heading" });
    this._listButton = el("button", { className: "now-list", ariaLabel: "Titel des laufenden Albums",
      title: "Titel des laufenden Albums", disabled: true }, icon("mdi:format-list-bulleted"));
    this._listButton.onclick = () => this._showTracks(this._current.album, this._current.track);
    this._cover = el("div", { className: "cover" }, icon("mdi:music-note"));
    this._label = el("small", {}, "Bereit");
    this._title = el("strong", {}, "Nichts läuft");
    this._track = el("span");
    this._msg = el("div", { className: "msg", textContent: "Lade…" });
    this._now = el("div", { className: "now" }, this._cover,
      el("div", { className: "info" }, this._label, this._title, this._track,
        el("div", { className: "controls" }, ...this._controls)),
      this._sleepButton, this._listButton);
    this._grid = el("div", { className: "grid" });
    this._more = el("button", { className: "more", textContent: "Mehr anzeigen", hidden: true });
    this._more.onclick = () => { this._limit += PAGE; this._render(); };
    this._dialog = el("dialog");
    // A tap next to the list closes it.
    this._dialog.onclick = (event) => { if (event.target === this._dialog) this._dialog.close(); };
    root.append(el("style", { textContent: STYLE }), this._dialog, el("ha-card", {},
      this._head = el("div", { className: "head" },
        this._now,
        this._kidsBar,
        el("div", { className: "middle" },
          el("div", { className: "bar" },
            this._speakerField,
            el("label", { className: "field" }, icon("mdi:magnify"), search),
            this._speakerButton, this._edit),
          this._tabs),
        el("img", { className: "logo", src: ICON_URL, alt: "Adonia" })),
      this._msg,
      el("div", { className: "body" }, this._heading, this._grid, this._more)));

    try {
      const data = await this._hass.callWS({ type: "adonia/library" });
      this._albums = data.albums.sort((a, b) => a.title.localeCompare(b.title, "de"));
      this._shared = data.favorites;
      let profiles;
      try { profiles = await this._hass.callWS({ type: "adonia/profiles" }); } catch (e) { /* no profiles */ }
      this._applyProfiles(profiles);
      if (!this._favorites.size) this._view = "all";
      this._msg.textContent = this._missing
        ? `Lautsprecher «${this._missing}» gibt es nicht. Bitte im Karten-Editor neu wählen.` : "";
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

  async _showTracks(album, current) {
    const close = el("button", { className: "close", ariaLabel: "Schliessen" }, icon("mdi:close"));
    close.onclick = () => this._dialog.close();
    const list = el("div", { className: "tracks", textContent: "Lade…" });
    this._dialog.replaceChildren(el("div", { className: "dialog-head" },
      el("img", { src: album.cover || "", alt: "" }), el("strong", {}, album.title), close), list);
    this._dialog.showModal();
    try {
      const { tracks, files } = await this._hass.callWS({ type: "adonia/tracks", number: album.number });
      // If another album was opened meanwhile, this list is no longer shown.
      list.replaceChildren(...tracks.map((title, index) => {
        const button = el("button", { className: current && files[index] === current ? "track on" : "track" }, el("b", {}, String(index + 1)), el("span", {}, title));
        button.onclick = () => { this._dialog.close(); this._play(album, index + 1); };
        return button;
      }));
      list.querySelector(".on")?.scrollIntoView({ block: "center" });
    } catch (err) {
      list.textContent = `Fehler: ${err.message}`;
    }
  }

  async _play(album, track) {
    if (this._busy) return;
    this._busy = true;
    this._msg.textContent = `Starte «${album.title}»…`;
    if (await this._call("adonia", "play_album", {
      entity_id: this._target(), album: album.number, ...(track && { track }), ...(this._child && { child: this._child }) })) {
      this._msg.textContent = "";
    }
    this._busy = false;
  }

  async _toggle(album) {
    if (!this._editing) return;
    this._setEditing(true); // restart the auto-lock timer
    try {
      const result = await this._hass.callWS(
        { type: "adonia/favorite", number: album.number, favorite: !this._favorites.has(album.number),
          ...(this._child && { child: this._child }) });
      this._favorites = new Set(result.favorites);
      const kid = this._kid();
      if (kid) kid.favorites = result.favorites;
      else this._shared = result.favorites;
      this._render();
    } catch (err) {
      this._msg.textContent = `Fehler: ${err.message}`;
    }
  }

  _render() {
    if (!this._albums) return;
    const allowed = this._albums.filter((a) => this._allowed(a));
    let groups = [...new Set(allowed.flatMap((a) => a.groups))]
      .filter((g) => !this._categories().length || this._categories().includes(g));
    const favoritesOnly = this._favoritesOnly() && !this._editing;
    // Favourites only: the first tab is called that, and a single category adds nothing.
    if (favoritesOnly && groups.length < 2) groups = [];
    const first = favoritesOnly ? [["all", "Favoriten", "mdi:heart"]]
      : [["fav", "Favoriten", "mdi:heart"], ["all", "Alle", "mdi:view-grid"]];
    const tabs = [...first, ...groups.map((g) => [g, g, GROUP_ICONS[g] || "mdi:album"])];
    // The selected tab can disappear, for example after removing a favourite.
    if (!tabs.some(([key]) => key === this._view)) this._view = "all";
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
      // Hearts can only be changed while editing is unlocked.
      const extra = this._editing ? [heart]
        : fav && !favoritesOnly ? [el("div", { className: "mark" }, icon("mdi:heart"))] : [];
      const list = el("button", { className: "list", ariaLabel: "Titel anzeigen", title: "Titel anzeigen" },
        icon("mdi:format-list-bulleted"));
      list.onclick = () => this._showTracks(album);
      return el("div", { className: "tile" }, play, list, ...extra);
    }));
    this._more.hidden = list.length <= this._limit;
    const kid = this._kid();
    this._heading.textContent = kid && this._view === "fav" ? `Favoriten von ${kid.name}` : "";
    this._renderKids();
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
      try { this._kids = (await this._hass.callWS({ type: "adonia/profiles" })).children || []; } catch (e) { /* none */ }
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
    const kids = this._kids || [];
    return [
      ...(kids.length ? [{ name: "children", selector: this._select(kids.map((k) => k.id),
        (id) => kids.find((k) => k.id === id).name) }] : []),
      { name: "default_player", selector: { entity: speaker } },
      { name: "players", selector: { entity: { ...speaker, multiple: true } } },
      { name: "categories", selector: this._select([FAV_ONLY, ...unique("groups")],
        (v) => (v === FAV_ONLY ? "♥ Nur Favoriten" : v)) },
      { name: "ages", selector: this._select(unique("ages")) },
      { name: "everyone_edits", selector: { boolean: {} } },
      { name: "hidden", selector: this._select(
        [...titles.keys()].sort((a, b) => titles.get(a).localeCompare(titles.get(b), "de")),
        (n) => titles.get(n)) },
    ];
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this._form) {
      const labels = {
        children: "Angezeigte Kinder (leer = alle)",
        default_player: "Standard-Lautsprecher",
        players: "Wählbare Lautsprecher (leer = alle Sonos)",
        categories: "Erlaubte Rubriken (leer = alle)",
        ages: "Erlaubte Altersstufen (leer = alle)",
        hidden: "Ausgeblendete Alben",
        everyone_edits: "Favoriten dürfen alle bearbeiten (sonst nur Admins)",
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
