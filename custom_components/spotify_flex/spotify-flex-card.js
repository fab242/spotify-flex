/* Spotify Flex card 1.0.0 – light neumorphic Spotify remote + library browser.
 * Data comes only from the spotify_flex WebSocket API and the real
 * media_player entity. No fake devices, no fake playback.
 */
const CARD_VERSION = "1.0.0";
const LOAD_TIMEOUT = 30000;
const TABS = [
  { node: "playlists", label: "Playlists", icon: "mdi:playlist-music" },
  { node: "liked", label: "Lieblingssongs", icon: "mdi:heart" },
  { node: "albums", label: "Alben", icon: "mdi:album" },
  { node: "root", label: "Mehr", icon: "mdi:dots-horizontal" },
];

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (s) => {
  if (!Number.isFinite(s) || s < 0) return "0:00";
  s = Math.floor(s);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};
const withTimeout = (promise, ms = LOAD_TIMEOUT) =>
  Promise.race([promise, new Promise((_, rej) => setTimeout(() => rej(new Error("Spotify antwortet nicht (Zeitüberschreitung).")), ms))]);

const STYLE = `
:host {
  --sf-surface: var(--spotify-flex-surface, #E4E8EE);
  --sf-hi: var(--spotify-flex-light, #FFFFFF);
  --sf-lo: var(--spotify-flex-dark, #B9C1CD);
  --sf-ink: var(--spotify-flex-ink, #2B3340);
  --sf-muted: var(--spotify-flex-muted, #6B7686);
  --sf-accent: var(--spotify-flex-accent, #1E9E55);
  --sf-warn: #B4532A;
  --sf-raise: 6px 6px 12px var(--sf-lo), -6px -6px 12px var(--sf-hi);
  --sf-raise-s: 3px 3px 6px var(--sf-lo), -3px -3px 6px var(--sf-hi);
  --sf-inset: inset 3px 3px 6px var(--sf-lo), inset -3px -3px 6px var(--sf-hi);
  display: block;
}
ha-card {
  background: var(--sf-surface); color: var(--sf-ink); border: none; border-radius: 24px;
  box-shadow: var(--sf-raise); padding: 16px; overflow: hidden; font-family: var(--ha-font-family-body, inherit);
}
button { font: inherit; color: inherit; border: none; background: var(--sf-surface); cursor: pointer; -webkit-tap-highlight-color: transparent; }
button:focus-visible, input:focus-visible { outline: 2px solid var(--sf-accent); outline-offset: 2px; }
button[disabled] { opacity: .45; cursor: default; }
ha-icon { --mdc-icon-size: 20px; display: flex; }

.now { display: grid; grid-template-columns: 88px 1fr; gap: 14px; align-items: center; }
.well { position: relative; width: 88px; height: 88px; border-radius: 20px; box-shadow: var(--sf-inset); padding: 6px; box-sizing: border-box; }
.well img, .well .ph { width: 100%; height: 100%; border-radius: 15px; object-fit: cover; display: block; }
.well .ph { display: flex; align-items: center; justify-content: center; color: var(--sf-muted); }
.well .ph ha-icon { --mdc-icon-size: 34px; }
.meta { min-width: 0; }
.title { font-size: 1.05rem; font-weight: 600; line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.artist { font-size: .88rem; color: var(--sf-muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.chip { margin-top: 8px; display: inline-flex; align-items: center; gap: 6px; max-width: 100%; padding: 5px 10px 5px 8px;
  border-radius: 999px; box-shadow: var(--sf-raise-s); font-size: .8rem; }
.chip span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.chip ha-icon { --mdc-icon-size: 16px; color: var(--sf-accent); }
.chip.none ha-icon { color: var(--sf-warn); }

.groove { height: 8px; border-radius: 8px; box-shadow: var(--sf-inset); position: relative; margin: 16px 2px 4px; cursor: pointer; }
.groove .fill { position: absolute; inset: 2px auto 2px 2px; border-radius: 6px; background: var(--sf-accent); max-width: calc(100% - 4px); }
.times { display: flex; justify-content: space-between; font-size: .72rem; color: var(--sf-muted); font-variant-numeric: tabular-nums; }

.controls { display: flex; align-items: center; justify-content: space-between; margin: 10px 0 4px; }
.ctl { width: 40px; height: 40px; border-radius: 50%; box-shadow: var(--sf-raise-s); display: flex; align-items: center; justify-content: center; color: var(--sf-muted); }
.ctl.on { color: var(--sf-accent); box-shadow: var(--sf-inset); }
.ctl:active { box-shadow: var(--sf-inset); }
.play { width: 60px; height: 60px; box-shadow: var(--sf-raise); color: var(--sf-accent); }
.play ha-icon { --mdc-icon-size: 30px; }
.vol { display: flex; align-items: center; gap: 10px; margin-top: 10px; color: var(--sf-muted); }
.vol input { flex: 1; -webkit-appearance: none; appearance: none; height: 8px; border-radius: 8px; box-shadow: var(--sf-inset); background: transparent; }
.vol input::-webkit-slider-thumb { -webkit-appearance: none; width: 20px; height: 20px; border-radius: 50%; background: var(--sf-surface); box-shadow: var(--sf-raise-s); }
.vol input::-moz-range-thumb { width: 20px; height: 20px; border-radius: 50%; border: none; background: var(--sf-surface); box-shadow: var(--sf-raise-s); }

.devices { margin-top: 12px; border-radius: 16px; box-shadow: var(--sf-inset); padding: 8px; }
.dev { display: flex; align-items: center; gap: 10px; width: 100%; padding: 8px; border-radius: 12px; text-align: left; background: transparent; }
.dev.active { color: var(--sf-accent); font-weight: 600; }
.dev small { color: var(--sf-muted); font-weight: 400; margin-left: auto; }
.hint { font-size: .82rem; color: var(--sf-muted); padding: 6px 8px; line-height: 1.4; }
.linkbtn { display: inline-flex; gap: 6px; align-items: center; padding: 6px 10px; border-radius: 10px; box-shadow: var(--sf-raise-s); font-size: .8rem; margin: 4px 8px 4px; }

.tabs { display: grid; grid-template-columns: repeat(4, 1fr) 44px; gap: 6px; margin-top: 16px; padding: 5px; border-radius: 16px; box-shadow: var(--sf-inset); }
.tab { border-radius: 12px; padding: 8px 4px; font-size: .78rem; display: flex; flex-direction: column; align-items: center; gap: 2px; background: transparent; color: var(--sf-muted); min-width: 0; }
.tab span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.tab.sel { background: var(--sf-surface); box-shadow: var(--sf-raise-s); color: var(--sf-ink); }
.tab.sel ha-icon { color: var(--sf-accent); }
.search { display: flex; gap: 8px; margin-top: 12px; }
.search input { flex: 1; min-width: 0; border: none; background: var(--sf-surface); color: var(--sf-ink); box-shadow: var(--sf-inset); border-radius: 12px; padding: 10px 12px; font: inherit; }

.head { display: flex; align-items: center; gap: 8px; margin: 14px 0 6px; min-height: 36px; }
.head .h { font-weight: 600; flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.list { max-height: var(--spotify-flex-list-height, 420px); overflow-y: auto; margin: 0 -4px; padding: 2px 4px 4px; overscroll-behavior: contain; }
.row { display: grid; grid-template-columns: 44px 1fr auto; gap: 10px; align-items: center; width: 100%; padding: 6px; border-radius: 14px; background: transparent; text-align: left; }
.row:hover { box-shadow: var(--sf-raise-s); }
.row.current .n { color: var(--sf-accent); }
.row img, .row .ic { width: 44px; height: 44px; border-radius: 10px; object-fit: cover; }
.row .ic { display: flex; align-items: center; justify-content: center; box-shadow: var(--sf-inset); color: var(--sf-muted); }
.row .ic.round, .row img.round { border-radius: 50%; }
.row .n { font-size: .92rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.row .s { font-size: .78rem; color: var(--sf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.row .t { min-width: 0; }
.row .tail { color: var(--sf-muted); font-size: .75rem; font-variant-numeric: tabular-nums; }
.row[disabled] .n { color: var(--sf-muted); }
.more { width: 100%; padding: 10px; border-radius: 12px; box-shadow: var(--sf-raise-s); margin-top: 8px; font-size: .85rem; }
.msg { padding: 14px 8px; font-size: .86rem; color: var(--sf-muted); line-height: 1.45; }
.msg.err { color: var(--sf-warn); }
.toast { margin-top: 10px; font-size: .8rem; padding: 8px 10px; border-radius: 10px; box-shadow: var(--sf-inset); }
.toast.err { color: var(--sf-warn); }
.spin { animation: sf-rot 1s linear infinite; }
@keyframes sf-rot { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .spin { animation: none; } }
@media (max-width: 420px) {
  ha-card { padding: 12px; border-radius: 20px; }
  .now { grid-template-columns: 72px 1fr; }
  .well { width: 72px; height: 72px; }
  .tab span { font-size: .7rem; }
}
`;

class SpotifyFlexCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._stack = [];
    this._page = null;
    this._loading = false;
    this._error = null;
    this._tab = "playlists";
    this._busy = new Set();
    this._showDevices = false;
    this._devices = null;
    this._toast = null;
    this._query = "";
    this._built = false;
    this._sig = "";
  }

  static getStubConfig(hass) {
    const entity = Object.keys(hass?.states || {}).find((e) => e.startsWith("media_player.spotify_flex_"));
    return { entity: entity || "media_player.spotify_flex" };
  }

  static async getConfigElement() { return undefined; }

  setConfig(config) {
    if (!config || !config.entity || !String(config.entity).startsWith("media_player.")) {
      throw new Error("Bitte 'entity' mit der Spotify-Flex-Player-Entität angeben (media_player.…).");
    }
    this._config = { ...config };
    this._tab = config.start || "playlists";
  }

  getCardSize() { return 9; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  set hass(hass) {
    this._hass = hass;
    if (!this._built) {
      this._build();
      this._open(this._tab, true);
    }
    const st = hass.states[this._config.entity];
    const a = st?.attributes || {};
    const sig = [st?.state, a.media_title, a.media_artist, a.entity_picture, a.media_position, a.media_position_updated_at,
      a.volume_level, a.shuffle, a.repeat, a.source, a.media_content_id, (a.devices || []).length, a.device_error, a.player_error].join("|");
    if (sig !== this._sig) {
      this._sig = sig;
      this._renderNow();
    }
  }

  get _entry() {
    const st = this._hass?.states[this._config.entity];
    return this._config.entry_id || st?.attributes?.config_entry_id || undefined;
  }

  disconnectedCallback() { clearInterval(this._tick); this._tick = null; }
  connectedCallback() { if (this._built) this._startTick(); }

  // ------------------------------------------------------------- build
  _build() {
    this._built = true;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>
      <ha-card>
        <section class="nowwrap" aria-live="polite"></section>
        <section class="devwrap"></section>
        <div class="tabs" role="tablist"></div>
        <form class="search" hidden><input type="search" placeholder="Titel, Künstler, Album suchen" aria-label="Spotify durchsuchen"><button class="ctl" type="submit" aria-label="Suchen"><ha-icon icon="mdi:magnify"></ha-icon></button></form>
        <section class="browser"></section>
        <div class="toastwrap"></div>
      </ha-card>`;
    const tabs = this.shadowRoot.querySelector(".tabs");
    tabs.innerHTML = TABS.map((t) => `<button class="tab" role="tab" data-node="${t.node}"><ha-icon icon="${t.icon}"></ha-icon><span>${t.label}</span></button>`).join("")
      + `<button class="tab" role="tab" data-node="search" aria-label="Suche"><ha-icon icon="mdi:magnify"></ha-icon></button>`;
    tabs.addEventListener("click", (ev) => {
      const b = ev.target.closest(".tab");
      if (!b) return;
      if (b.dataset.node === "search") {
        this._tab = "search";
        this._stack = [];
        this._page = null;
        this._error = null;
        this._renderTabs();
        this._renderBrowser();
        const f = this.shadowRoot.querySelector(".search");
        f.hidden = false;
        f.querySelector("input").focus();
        return;
      }
      this._open(b.dataset.node, true);
    });
    this.shadowRoot.querySelector(".search").addEventListener("submit", (ev) => {
      ev.preventDefault();
      const q = ev.target.querySelector("input").value.trim();
      if (q) this._search(q);
    });
    this.shadowRoot.querySelector(".nowwrap").addEventListener("click", (ev) => this._onNowClick(ev));
    this.shadowRoot.querySelector(".nowwrap").addEventListener("change", (ev) => {
      if (ev.target.matches(".vol input")) this._svc("volume_set", { volume_level: Number(ev.target.value) / 100 });
    });
    this.shadowRoot.querySelector(".devwrap").addEventListener("click", (ev) => this._onDevClick(ev));
    this.shadowRoot.querySelector(".browser").addEventListener("click", (ev) => this._onBrowserClick(ev));
    this._startTick();
  }

  _startTick() {
    clearInterval(this._tick);
    this._tick = setInterval(() => this._updateProgress(), 1000);
  }

  // --------------------------------------------------------- now playing
  _position(a, st) {
    let pos = Number(a.media_position);
    if (!Number.isFinite(pos)) return null;
    if (st.state === "playing" && a.media_position_updated_at) {
      pos += (Date.now() - new Date(a.media_position_updated_at).getTime()) / 1000;
    }
    const dur = Number(a.media_duration);
    return Number.isFinite(dur) && dur > 0 ? Math.min(pos, dur) : pos;
  }

  _renderNow() {
    const wrap = this.shadowRoot.querySelector(".nowwrap");
    if (!wrap) return;
    const st = this._hass.states[this._config.entity];
    if (!st) {
      wrap.innerHTML = `<div class="msg err">Entität ${esc(this._config.entity)} nicht gefunden.</div>`;
      return;
    }
    const a = st.attributes;
    const playing = st.state === "playing";
    const hasItem = Boolean(a.media_title);
    const devices = a.devices || [];
    const device = a.source;
    const img = a.entity_picture;
    const vol = Math.round((a.volume_level ?? 0) * 100);
    const repeatIcon = a.repeat === "one" ? "mdi:repeat-once" : a.repeat === "all" ? "mdi:repeat" : "mdi:repeat-off";
    const noDev = !device && devices.length === 0;
    wrap.innerHTML = `
      <div class="now">
        <div class="well">${img ? `<img src="${esc(img)}" alt="">` : `<div class="ph"><ha-icon icon="mdi:spotify"></ha-icon></div>`}</div>
        <div class="meta">
          <div class="title">${esc(hasItem ? a.media_title : "Nichts läuft gerade")}</div>
          <div class="artist">${esc(hasItem ? (a.media_artist || "") : "Wähle unten etwas aus deiner Bibliothek")}</div>
          <button class="chip ${noDev ? "none" : ""}" data-act="devices" aria-expanded="${this._showDevices}">
            <ha-icon icon="${noDev ? "mdi:speaker-off" : "mdi:speaker-wireless"}"></ha-icon>
            <span>${esc(device || (devices.length ? "Gerät wählen" : "Kein Gerät gemeldet"))}</span>
          </button>
        </div>
      </div>
      ${hasItem ? `<div class="groove" data-act="seek" role="slider" aria-label="Position"><div class="fill"></div></div>
      <div class="times"><span class="pos">0:00</span><span>${fmt(Number(a.media_duration))}</span></div>` : ""}
      <div class="controls">
        <button class="ctl ${a.shuffle ? "on" : ""}" data-act="shuffle" aria-label="Zufallswiedergabe" aria-pressed="${!!a.shuffle}"><ha-icon icon="mdi:shuffle-variant"></ha-icon></button>
        <button class="ctl" data-act="prev" aria-label="Zurück"><ha-icon icon="mdi:skip-previous"></ha-icon></button>
        <button class="ctl play" data-act="playpause" aria-label="${playing ? "Pause" : "Abspielen"}"><ha-icon icon="${playing ? "mdi:pause" : "mdi:play"}"></ha-icon></button>
        <button class="ctl" data-act="next" aria-label="Weiter"><ha-icon icon="mdi:skip-next"></ha-icon></button>
        <button class="ctl ${a.repeat && a.repeat !== "off" ? "on" : ""}" data-act="repeat" aria-label="Wiederholen"><ha-icon icon="${repeatIcon}"></ha-icon></button>
      </div>
      ${a.volume_level !== undefined && a.volume_level !== null ? `<div class="vol"><ha-icon icon="mdi:volume-low"></ha-icon><input type="range" min="0" max="100" step="1" value="${vol}" aria-label="Lautstärke"><ha-icon icon="mdi:volume-high"></ha-icon></div>` : ""}`;
    this._updateProgress();
    if (this._showDevices) this._renderDevices();
  }

  _updateProgress() {
    const st = this._hass?.states[this._config?.entity];
    const fill = this.shadowRoot.querySelector(".groove .fill");
    if (!st || !fill) return;
    const pos = this._position(st.attributes, st);
    const dur = Number(st.attributes.media_duration);
    const pct = pos !== null && dur > 0 ? Math.max(0, Math.min(100, (pos / dur) * 100)) : 0;
    fill.style.width = `${pct}%`;
    const el = this.shadowRoot.querySelector(".times .pos");
    if (el) el.textContent = fmt(pos ?? 0);
  }

  _onNowClick(ev) {
    const el = ev.target.closest("[data-act]");
    if (!el) return;
    const st = this._hass.states[this._config.entity];
    const a = st?.attributes || {};
    switch (el.dataset.act) {
      case "playpause": return this._svc(st.state === "playing" ? "media_pause" : "media_play");
      case "prev": return this._svc("media_previous_track");
      case "next": return this._svc("media_next_track");
      case "shuffle": return this._svc("shuffle_set", { shuffle: !a.shuffle });
      case "repeat": return this._svc("repeat_set", { repeat: a.repeat === "off" ? "all" : a.repeat === "all" ? "one" : "off" });
      case "devices":
        this._showDevices = !this._showDevices;
        el.setAttribute("aria-expanded", String(this._showDevices));
        if (this._showDevices) this._loadDevices(false); else this._renderDevices();
        return;
      case "seek": {
        const dur = Number(a.media_duration);
        if (!(dur > 0)) return;
        const r = el.getBoundingClientRect();
        const ratio = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width));
        return this._svc("media_seek", { seek_position: Math.round(ratio * dur) });
      }
    }
  }

  async _svc(service, data = {}) {
    const key = "svc:" + service;
    if (this._busy.has(key)) return;
    this._busy.add(key);
    try {
      await withTimeout(this._hass.callService("media_player", service, { entity_id: this._config.entity, ...data }), 15000);
    } catch (err) {
      this._showToast(err?.message || String(err), true);
    } finally {
      this._busy.delete(key);
    }
  }

  // ------------------------------------------------------------- devices
  async _loadDevices(refresh) {
    this._devices = { loading: true, list: this._devices?.list || [] };
    this._renderDevices();
    try {
      const res = await withTimeout(this._hass.callWS({ type: "spotify_flex/devices", entry_id: this._entry, refresh }));
      this._devices = { list: res.devices || [], selected: res.selected, error: res.error };
    } catch (err) {
      this._devices = { list: [], error: err?.message || String(err) };
    }
    this._renderDevices();
  }

  _renderDevices() {
    const wrap = this.shadowRoot.querySelector(".devwrap");
    if (!this._showDevices) { wrap.innerHTML = ""; return; }
    const d = this._devices || { list: [] };
    const icon = (t) => ({ Computer: "mdi:laptop", Smartphone: "mdi:cellphone", Speaker: "mdi:speaker", TV: "mdi:television", CastAudio: "mdi:cast-audio", CastVideo: "mdi:cast", AVR: "mdi:audio-video", Tablet: "mdi:tablet" }[t] || "mdi:speaker-wireless");
    const rows = d.list.map((x) => `
      <button class="dev ${x.is_active || x.id === d.selected ? "active" : ""}" data-dev="${esc(x.id)}" ${x.is_restricted ? "disabled" : ""}>
        <ha-icon icon="${icon(x.type)}"></ha-icon>${esc(x.name)}<small>${x.is_active ? "aktiv" : x.is_restricted ? "gesperrt" : ""}</small>
      </button>`).join("");
    wrap.innerHTML = `<div class="devices">
      ${d.loading ? `<div class="hint"><ha-icon class="spin" icon="mdi:loading"></ha-icon></div>` : ""}
      ${rows}
      ${!d.loading && !d.list.length ? `<div class="hint">Spotify meldet gerade kein Gerät. Öffne Spotify auf dem Gerät, auf dem es spielen soll, starte kurz einen Titel und aktualisiere dann.</div>` : ""}
      ${d.error && d.list.length ? `<div class="hint">${esc(d.error)}</div>` : ""}
      <button class="linkbtn" data-act="refresh-devices"><ha-icon icon="mdi:refresh"></ha-icon>Geräte aktualisieren</button>
    </div>`;
  }

  async _onDevClick(ev) {
    if (ev.target.closest('[data-act="refresh-devices"]')) return this._loadDevices(true);
    const b = ev.target.closest("[data-dev]");
    if (!b || this._busy.has("transfer")) return;
    this._busy.add("transfer");
    try {
      await withTimeout(this._hass.callWS({ type: "spotify_flex/transfer", entry_id: this._entry, device_id: b.dataset.dev, play: this._hass.states[this._config.entity]?.state === "playing" }));
      this._devices.selected = b.dataset.dev;
      this._showToast(`Wiedergabe auf ${b.textContent.trim().split("\n")[0]} übertragen.`);
      this._showDevices = false;
      this._renderDevices();
    } catch (err) {
      this._showToast(err?.message || String(err), true);
    } finally {
      this._busy.delete("transfer");
    }
  }

  // ------------------------------------------------------------- browser
  _renderTabs() {
    this.shadowRoot.querySelectorAll(".tab").forEach((b) => {
      const sel = b.dataset.node === this._tab;
      b.classList.toggle("sel", sel);
      b.setAttribute("aria-selected", String(sel));
    });
    if (this._tab !== "search") this.shadowRoot.querySelector(".search").hidden = true;
  }

  async _open(node, reset = false, title = null) {
    if (reset) {
      this._tab = TABS.some((t) => t.node === node) ? node : this._tab;
      this._stack = [];
      this._renderTabs();
    }
    this._stack.push({ node, title });
    await this._load(node, 0, false);
  }

  async _load(node, offset, append) {
    const token = Symbol("load");
    this._loadToken = token;
    this._loading = true;
    this._error = null;
    if (!append) this._page = null;
    this._renderBrowser();
    try {
      const res = await withTimeout(this._hass.callWS({ type: "spotify_flex/browse", entry_id: this._entry, node, offset }));
      if (this._loadToken !== token) return;
      if (append && this._page) {
        this._page = { ...res, items: [...this._page.items, ...res.items] };
      } else {
        this._page = res;
      }
    } catch (err) {
      if (this._loadToken !== token) return;
      this._error = err?.message || String(err);
    }
    this._loading = false;
    this._renderBrowser();
  }

  async _search(q) {
    this._query = q;
    this._stack = [{ node: "search", title: `Suche: ${q}` }];
    const token = Symbol("search");
    this._loadToken = token;
    this._loading = true;
    this._error = null;
    this._page = null;
    this._renderBrowser();
    try {
      const res = await withTimeout(this._hass.callWS({ type: "spotify_flex/search", entry_id: this._entry, query: q, types: ["track", "album", "artist", "playlist"] }));
      if (this._loadToken !== token) return;
      const items = [];
      for (const key of ["tracks", "playlists", "albums", "artists"]) items.push(...(res[key]?.items || []));
      this._page = { node: "search", title: `Suche: ${q}`, items, next_offset: null, context_uri: null };
    } catch (err) {
      if (this._loadToken !== token) return;
      this._error = err?.message || String(err);
    }
    this._loading = false;
    this._renderBrowser();
  }

  _renderBrowser() {
    const wrap = this.shadowRoot.querySelector(".browser");
    if (!wrap) return;
    const p = this._page;
    const canBack = this._stack.length > 1;
    const current = this._hass.states[this._config.entity]?.attributes?.media_content_id;
    if (this._tab === "search" && !p && !this._loading && !this._error) {
      wrap.innerHTML = `<div class="msg">Suche nach Titeln, Künstlern, Alben oder Playlists.</div>`;
      return;
    }
    const title = p?.title || this._stack[this._stack.length - 1]?.title || "";
    const head = `<div class="head">
        ${canBack ? `<button class="ctl" data-act="back" aria-label="Zurück"><ha-icon icon="mdi:chevron-left"></ha-icon></button>` : ""}
        <div class="h">${esc(title)}</div>
        ${p?.context_uri ? `<button class="ctl" data-act="play-all" aria-label="Alles abspielen"><ha-icon icon="mdi:play"></ha-icon></button>` : ""}
      </div>`;
    let body = "";
    if (this._error) {
      body = `<div class="msg err">${esc(this._error)}</div><button class="more" data-act="retry">Erneut laden</button>`;
    } else if (!p && this._loading) {
      body = `<div class="msg"><ha-icon class="spin" icon="mdi:loading"></ha-icon></div>`;
    } else if (p && !p.items.length) {
      body = `<div class="msg">${p.node === "playlists" ? "Du hast noch keine Playlists." : "Hier ist noch nichts gespeichert."}</div>`;
    } else if (p) {
      body = `<div class="list" role="list">${p.items.map((it, i) => this._row(it, i, current)).join("")}</div>
        ${p.next_offset !== null && p.next_offset !== undefined ? `<button class="more" data-act="more" ${this._loading ? "disabled" : ""}>${this._loading ? "Lädt …" : "Weitere laden"}</button>` : ""}`;
    }
    wrap.innerHTML = head + body;
  }

  _row(it, i, current) {
    const round = it.type === "artist" ? "round" : "";
    const fallback = { category: it.icon, playlist: "mdi:playlist-music", album: "mdi:album", artist: "mdi:account-music", show: "mdi:podcast", episode: "mdi:microphone", audiobook: "mdi:book-music" }[it.type] || "mdi:music-note";
    const pic = it.image ? `<img class="${round}" src="${esc(it.image)}" alt="" loading="lazy">` : `<div class="ic ${round}"><ha-icon icon="${esc(fallback)}"></ha-icon></div>`;
    const tail = it.node ? `<ha-icon icon="mdi:chevron-right"></ha-icon>` : it.duration_ms ? fmt(it.duration_ms / 1000) : "";
    const disabled = !it.node && !it.playable;
    return `<button class="row ${current && it.uri === current ? "current" : ""}" role="listitem" data-i="${i}" ${disabled ? "disabled" : ""}>
      ${pic}<div class="t"><div class="n">${esc(it.name)}</div>${it.subtitle ? `<div class="s">${esc(it.subtitle)}</div>` : ""}</div><div class="tail">${tail}</div></button>`;
  }

  async _onBrowserClick(ev) {
    const act = ev.target.closest("[data-act]")?.dataset.act;
    if (act === "back") {
      this._stack.pop();
      const prev = this._stack.pop();
      if (prev.node === "search") return this._search(this._query);
      return this._open(prev.node, false, prev.title);
    }
    if (act === "more") return this._load(this._page.node, this._page.next_offset, true);
    if (act === "retry") {
      const cur = this._stack[this._stack.length - 1];
      if (cur?.node === "search") return this._search(this._query);
      return this._load(cur?.node || this._tab, 0, false);
    }
    if (act === "play-all") return this._play(this._page.context_uri, null);
    const row = ev.target.closest(".row");
    if (!row || !this._page) return;
    const it = this._page.items[Number(row.dataset.i)];
    if (!it) return;
    if (it.node) return this._open(it.node, false, it.name);
    if (it.playable && it.uri) return this._play(it.uri, it.context_uri || null, it.name);
  }

  async _play(uri, context, name) {
    if (this._busy.has("play")) return;
    this._busy.add("play");
    this._showToast("Starte Wiedergabe …");
    try {
      const res = await withTimeout(this._hass.callWS({ type: "spotify_flex/play", entry_id: this._entry, uri, context_uri: context }));
      this._showToast(`${name ? `„${name}“` : "Wiedergabe"} läuft auf ${res.device || "deinem Spotify-Gerät"}.`);
    } catch (err) {
      this._showToast(err?.message || String(err), true);
      if (/Gerät/.test(err?.message || "")) { this._showDevices = true; this._loadDevices(true); }
    } finally {
      this._busy.delete("play");
    }
  }

  _showToast(text, isErr = false) {
    const wrap = this.shadowRoot.querySelector(".toastwrap");
    clearTimeout(this._toastTimer);
    wrap.innerHTML = `<div class="toast ${isErr ? "err" : ""}" role="status">${esc(text)}</div>`;
    this._toastTimer = setTimeout(() => { wrap.innerHTML = ""; }, isErr ? 9000 : 4000);
  }
}

if (!customElements.get("spotify-flex-card")) {
  customElements.define("spotify-flex-card", SpotifyFlexCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "spotify-flex-card", name: "Spotify Flex", description: "Spotify-Bibliothek, Geräte und Wiedergabe", preview: false });
  console.info(`%c SPOTIFY-FLEX-CARD %c ${CARD_VERSION} `, "background:#1E9E55;color:#fff", "background:#E4E8EE;color:#2B3340");
}
