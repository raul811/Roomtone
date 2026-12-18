/* Roomtone cards:
 *   custom:roomtone-card            night mode, schedules (with next/last run, alarm snooze) and quiet hours
 *   custom:roomtone-shortcuts-card  one tap tile per schedule that runs it right now
 */
const esc = (x) => String(x ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const DAY_LABELS = { mon: "M", tue: "T", wed: "W", thu: "T", fri: "F", sat: "S", sun: "S" };
const ALL_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const ICONS = { volume: "mdi:volume-high", play: "mdi:play-circle", alarm: "mdi:alarm", stop: "mdi:stop-circle" };

function fmtWhen(iso) {
  if (!iso) return "never";
  const d = new Date(iso);
  if (isNaN(d)) return "never";
  const time = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const today = new Date();
  const days = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(today.getFullYear(), today.getMonth(), today.getDate())) / 86400000);
  if (days === 0) return `today ${time}`;
  if (days === 1) return `tomorrow ${time}`;
  if (days === -1) return `yesterday ${time}`;
  return `${d.toLocaleDateString([], { weekday: "short" })} ${time}`;
}

function roomtoneItems(hass) {
  if (!hass) return [];
  return Object.values(hass.states).filter(
    (s) => s.entity_id.startsWith("switch.") && s.attributes && s.attributes.roomtone_type
  );
}

function playerNames(hass, ids) {
  if (!ids || !ids.length) return "all players";
  return ids.map((id) => (hass.states[id] && hass.states[id].attributes.friendly_name) || id).join(", ");
}

function whatText(a) {
  const vol = a.volume !== undefined ? `${Math.round(a.volume)}%` : "";
  const ids = a.media_ids || (a.media_id ? [a.media_id] : []);
  const kind = a.media_type && a.media_type !== "auto" ? `${a.media_type}: ` : "";
  const media = ids.length > 1 ? (a.random_pick ? `random of ${ids.length}` : `${ids.length} items`) : `${kind}${ids[0] || ""}`;
  if (a.action === "alarm") {
    const ramp = a.fade_in ? ` \u{b7} rises to ${vol} over ${Math.round(a.fade_in / 60 * 10) / 10 || a.fade_in} ${a.fade_in >= 60 ? "min" : "s"}` : ` \u{b7} ${vol}`;
    return `\u{23f0} ${media}${ramp}`;
  }
  if (a.action === "play") {
    let t = media;
    if (a.fade_in) t += ` \u{b7} fade in ${a.fade_in}s`;
    if (a.stop_after) t += ` \u{b7} ${a.stop_after} min`;
    return `\u{266a} ${t}${vol ? " \u{b7} " + vol : ""}`;
  }
  if (a.action === "stop") return "\u{25a0} Stop playback";
  return `${vol}${a.fade ? ` \u{b7} fade ${a.fade}s` : ""}`;
}

const BASE_STYLE = `
  .header { padding: 16px 16px 4px; font-size: 20px; font-weight: 500; }
  .section { padding: 12px 16px 2px; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--secondary-text-color); }
  .empty { padding: 16px; color: var(--secondary-text-color); }
`;

/* ---------------------------------------------------------------- main card */
const SECTION_TITLES = { volume: "Volume", play: "Media", alarm: "Alarms", stop: "Stop" };
const SECTION_ORDER = ["volume", "play", "alarm", "stop"];

class RoomtoneCard extends HTMLElement {
  setConfig(config) {
    this._config = {
      title: "Roomtone", group_by_type: true, collapsible: true, types: ["volume", "play", "alarm", "stop"],
      show_details: true, show_days: true, show_history: true, show_run_button: true,
      show_quiet_hours: true, show_night_mode: true, ...config,
    };
    this._collapsed = this._collapsed || new Set();
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
      this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    }
    this._sig = null;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const sig = JSON.stringify(roomtoneItems(hass).map((s) => [s.entity_id, s.state, s.attributes]));
    if (sig !== this._sig) {
      this._sig = sig;
      this._render();
    }
  }

  getCardSize() { return 2 + roomtoneItems(this._hass).length; }
  static getStubConfig() { return { type: "custom:roomtone-card" }; }
  static getConfigElement() { return document.createElement("roomtone-card-editor"); }
  getGridOptions() { return { columns: 12, min_columns: 6 }; }

  _switch(s) {
    return `<ha-switch data-entity="${s.entity_id}" ${s.state === "on" ? "checked" : ""} ${s.state === "unavailable" ? "disabled" : ""}></ha-switch>`;
  }

  _row(s) {
    const cfg = this._config;
    const a = s.attributes;
    const details = cfg.show_details;
    const days = a.days && a.days.length ? a.days : ALL_DAYS;
    const chips = details && cfg.show_days
      ? `<div class="days">${ALL_DAYS.map((d) => `<span class="day ${days.includes(d) ? "on" : ""}">${DAY_LABELS[d]}</span>`).join("")}</div>` : "";
    const meta = details ? `<div class="meta">${esc(whatText(a))} \u{b7} ${esc(playerNames(this._hass, a.entities))}</div>` : "";
    const history = details && cfg.show_history
      ? `<div class="meta">Next: ${esc(s.state === "on" ? fmtWhen(a.next_run) : "off")} \u{b7} Last: ${esc(fmtWhen(a.last_run))}</div>` : "";
    let alarm = "";
    if (a.alarm_state === "ringing") {
      alarm = `<div class="alarm"><b>\u{23f0} Ringing</b>
        <button class="act" data-svc="snooze_alarm" data-name="${esc(a.name)}">Snooze</button>
        <button class="act" data-svc="dismiss_alarm" data-name="${esc(a.name)}">Dismiss</button></div>`;
    } else if (a.alarm_state === "snoozed") {
      alarm = `<div class="alarm"><b>\u{1f4a4} Snoozed until ${esc(fmtWhen(a.snooze_until))}</b>
        <button class="act" data-svc="dismiss_alarm" data-name="${esc(a.name)}">Dismiss</button></div>`;
    }
    return `
      <div class="row ${s.state === "on" ? "" : "off"}">
        <div class="time">${esc(String(a.time).slice(0, 5))}</div>
        <div class="info">
          <div class="name">${esc(a.name)}</div>
          ${meta}${history}${chips}${alarm}
        </div>
        ${cfg.show_run_button ? `<button class="run" data-name="${esc(a.name)}" title="Run now">\u{25b6}</button>` : ""}
        ${this._switch(s)}
      </div>`;
  }

  _section(key, title, count, rowsHtml) {
    if (!rowsHtml) return "";
    const collapsed = this._config.collapsible && this._collapsed.has(key);
    const head = this._config.collapsible
      ? `<div class="section clickable" data-section="${key}"><span>${esc(title)} <span class="count">${count}</span></span><span class="chev">${collapsed ? "\u{25b8}" : "\u{25be}"}</span></div>`
      : `<div class="section"><span>${esc(title)} <span class="count">${count}</span></span></div>`;
    return head + (collapsed ? "" : rowsHtml);
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const cfg = this._config;
    const items = roomtoneItems(this._hass);
    const night = items.find((s) => s.attributes.roomtone_type === "night");
    const byTime = (a, b) => String(a.attributes.time).localeCompare(String(b.attributes.time));
    const schedules = items
      .filter((s) => s.attributes.roomtone_type === "schedule" && cfg.types.includes(s.attributes.action || "volume"))
      .sort(byTime);
    const caps = items.filter((s) => s.attributes.roomtone_type === "cap")
      .sort((a, b) => String(a.attributes.start).localeCompare(String(b.attributes.start)));

    const nightRow = night && cfg.show_night_mode ? `
      <div class="row night ${night.state === "on" ? "" : "off"}">
        <div class="time">\u{263e}</div>
        <div class="info"><div class="name">Night mode</div>
          ${cfg.show_details ? `<div class="meta">Lowers ${esc(playerNames(this._hass, night.attributes.entities))} to ${Math.round(night.attributes.volume)}%</div>` : ""}</div>
        ${this._switch(night)}
      </div>` : "";

    let scheduleHtml = "";
    if (cfg.group_by_type) {
      for (const type of SECTION_ORDER) {
        const list = schedules.filter((s) => (s.attributes.action || "volume") === type);
        scheduleHtml += this._section(type, SECTION_TITLES[type], list.length, list.map((s) => this._row(s)).join(""));
      }
    } else {
      scheduleHtml = this._section("all", "Schedules", schedules.length, schedules.map((s) => this._row(s)).join(""));
    }

    const capRows = cfg.show_quiet_hours ? caps.map((s) => {
      const a = s.attributes;
      return `
      <div class="row ${s.state === "on" ? "" : "off"}">
        <div class="time small">${esc(String(a.start).slice(0, 5))}\u{2013}${esc(String(a.end).slice(0, 5))}</div>
        <div class="info"><div class="name">${esc(a.name)}</div>
          ${cfg.show_details ? `<div class="meta">Max ${Math.round(a.max_volume)}% \u{b7} ${esc(playerNames(this._hass, a.entities))}</div>` : ""}</div>
        ${this._switch(s)}
      </div>`;
    }).join("") : "";

    this.shadowRoot.innerHTML = `
      <style>
        ${BASE_STYLE}
        .section { display: flex; justify-content: space-between; align-items: center; }
        .section.clickable { cursor: pointer; -webkit-tap-highlight-color: transparent; }
        .count { opacity: .6; margin-left: 4px; }
        .chev { font-size: 14px; }
        .row { display: flex; align-items: center; gap: 12px; padding: 10px 16px; border-top: 1px solid var(--divider-color); }
        .row.off .time, .row.off .name { opacity: .45; }
        .time { font-size: 22px; font-weight: 500; min-width: 58px; }
        .time.small { font-size: 14px; min-width: 76px; }
        .info { flex: 1; min-width: 0; }
        .name { font-weight: 500; }
        .meta { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .days { display: flex; gap: 3px; margin-top: 4px; }
        .day { width: 18px; height: 18px; border-radius: 50%; font-size: 10px; display: flex; align-items: center;
               justify-content: center; background: var(--divider-color); color: var(--secondary-text-color); }
        .day.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
        .run { border: none; background: none; cursor: pointer; font-size: 16px; color: var(--secondary-text-color); padding: 6px; }
        .alarm { margin-top: 6px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; }
        .act { border: 1px solid var(--primary-color); background: none; color: var(--primary-color); border-radius: 14px;
               padding: 4px 12px; cursor: pointer; font-size: 13px; }
      </style>
      <ha-card>
        ${cfg.title ? `<div class="header">${esc(cfg.title)}</div>` : ""}
        ${nightRow}
        ${scheduleHtml || `<div class="empty">No schedules to show. Add them under Settings \u{2192} Devices &amp; services \u{2192} Roomtone \u{2192} Configure.</div>`}
        ${capRows ? this._section("caps", "Quiet hours", caps.length, capRows) : ""}
      </ha-card>`;
  }

  _onChange(e) {
    const el = e.target.closest("ha-switch");
    if (el) this._hass.callService("switch", el.checked ? "turn_on" : "turn_off", { entity_id: el.dataset.entity });
  }

  _onClick(e) {
    const act = e.target.closest(".act");
    if (act) return this._hass.callService("roomtone", act.dataset.svc, { name: act.dataset.name });
    const head = e.target.closest(".section.clickable");
    if (head) {
      const key = head.dataset.section;
      if (this._collapsed.has(key)) this._collapsed.delete(key); else this._collapsed.add(key);
      return this._render();
    }
    const btn = e.target.closest(".run");
    if (btn) this._hass.callService("roomtone", "run_schedule", { name: btn.dataset.name });
  }
}

/* ------------------------------------------------------------ shortcuts card */
const TYPE_COLORS = { volume: "#03a9f4", play: "#4caf50", alarm: "#ff9800", stop: "#f44336" };

class RoomtoneShortcutsCard extends HTMLElement {
  setConfig(config) {
    this._config = {
      title: "Roomtone shortcuts", columns: 2, style: "button", types: ["volume", "play", "alarm", "stop"],
      group_by_type: true, collapsible: true, sort: "name", show_meta: true, color_by_type: true, ...config,
    };
    this._config.columns = Math.max(1, Math.min(8, Number(this._config.columns) || 2));
    this._collapsed = this._collapsed || new Set();
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    }
    this._sig = null;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const sig = JSON.stringify(this._schedules().map((s) => [s.entity_id, s.state, s.attributes]));
    if (sig !== this._sig) {
      this._sig = sig;
      this._render();
    }
  }

  getCardSize() {
    const n = this._schedules().length;
    const cols = this._config ? this._config.columns : 2;
    return 1 + Math.ceil(n / cols) + (this._config && this._config.group_by_type ? 2 : 0);
  }
  getGridOptions() { return { columns: 12, min_columns: 3 }; }
  static getStubConfig() { return { type: "custom:roomtone-shortcuts-card", columns: 2, style: "button" }; }
  static getConfigElement() { return document.createElement("roomtone-shortcuts-card-editor"); }

  _schedules() {
    const cfg = this._config || {};
    const types = cfg.types || [];
    const key = cfg.sort === "time"
      ? (a, b) => String(a.attributes.time).localeCompare(String(b.attributes.time))
      : (a, b) => String(a.attributes.name).localeCompare(String(b.attributes.name));
    return roomtoneItems(this._hass)
      .filter((s) => s.attributes.roomtone_type === "schedule" && types.includes(s.attributes.action || "volume"))
      .sort(key);
  }

  _color(action) {
    if (!this._config.color_by_type) return "var(--primary-color)";
    return (this._config.colors && this._config.colors[action]) || TYPE_COLORS[action] || "var(--primary-color)";
  }

  _tile(s) {
    const cfg = this._config;
    const a = s.attributes;
    const action = a.action || "volume";
    let extra = "";
    if (a.alarm_state === "ringing") {
      extra = `<div class="mini"><button class="act" data-svc="snooze_alarm" data-name="${esc(a.name)}">Snooze</button>
               <button class="act" data-svc="dismiss_alarm" data-name="${esc(a.name)}">Dismiss</button></div>`;
    } else if (a.alarm_state === "snoozed") {
      extra = `<div class="mini"><button class="act" data-svc="dismiss_alarm" data-name="${esc(a.name)}">Dismiss</button></div>`;
    }
    const meta = cfg.show_meta && cfg.style !== "compact" ? `<div class="tmeta">${esc(whatText(a))}</div>` : "";
    return `
      <div class="tile ${s.state === "on" ? "" : "paused"} ${a.alarm_state ? "ringing" : ""}" style="--accent:${this._color(action)}">
        <div class="tap" data-name="${esc(a.name)}">
          <div class="bubble"><ha-icon icon="${ICONS[action] || ICONS.volume}"></ha-icon></div>
          <div class="text"><div class="tname">${esc(a.name)}</div>${meta}</div>
        </div>
        ${extra}
      </div>`;
  }

  _group(key, title, list) {
    if (!list.length) return "";
    const cfg = this._config;
    const collapsed = cfg.collapsible && this._collapsed.has(key);
    const head = title
      ? `<div class="section ${cfg.collapsible ? "clickable" : ""}" data-section="${key}"><span>${esc(title)} <span class="count">${list.length}</span></span>${cfg.collapsible ? `<span class="chev">${collapsed ? "\u{25b8}" : "\u{25be}"}</span>` : ""}</div>`
      : "";
    const grid = collapsed ? "" : `<div class="grid style-${esc(cfg.style)}">${list.map((s) => this._tile(s)).join("")}</div>`;
    return head + grid;
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const cfg = this._config;
    const all = this._schedules();
    let body = "";
    if (cfg.group_by_type) {
      for (const type of SECTION_ORDER) {
        body += this._group(type, SECTION_TITLES[type], all.filter((s) => (s.attributes.action || "volume") === type));
      }
    } else {
      body = this._group("all", "", all);
    }

    this.shadowRoot.innerHTML = `
      <style>
        ${BASE_STYLE}
        .section { display: flex; justify-content: space-between; align-items: center; }
        .section.clickable { cursor: pointer; -webkit-tap-highlight-color: transparent; }
        .count { opacity: .6; margin-left: 4px; }
        .chev { font-size: 14px; }
        .grid { display: grid; grid-template-columns: repeat(${cfg.columns}, minmax(0, 1fr)); gap: 10px; padding: 8px 16px 12px; }
        .tile { --accent: var(--primary-color); border-radius: 18px; overflow: hidden; transition: transform .15s, background .3s, box-shadow .3s;
                background: var(--secondary-background-color);
                background: color-mix(in srgb, var(--accent) 14%, var(--secondary-background-color)); }
        .tile.paused { opacity: .6; }
        .tile.ringing { box-shadow: 0 0 0 2px var(--accent); opacity: 1; }
        .tile.done { background: var(--accent); transform: scale(.96); }
        .tile.done .tname, .tile.done .tmeta { color: #fff; }
        .tap { cursor: pointer; display: flex; padding: 14px 10px; gap: 8px; -webkit-tap-highlight-color: transparent; }
        .bubble { flex: none; width: 46px; height: 46px; border-radius: 50%; background: var(--accent); color: #fff;
                  display: flex; align-items: center; justify-content: center; }
        ha-icon { --mdc-icon-size: 26px; }
        .tname { font-weight: 600; line-height: 1.2; }
        .tmeta { font-size: 12px; color: var(--secondary-text-color); margin-top: 2px; display: -webkit-box;
                 -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
        .style-button .tap { flex-direction: column; align-items: center; text-align: center; padding: 16px 8px 14px; }
        .style-button .bubble { width: 54px; height: 54px; }
        .style-button ha-icon { --mdc-icon-size: 30px; }
        .style-tile .tap { flex-direction: row; align-items: center; text-align: left; }
        .style-tile .text { min-width: 0; }
        .style-compact .tap { flex-direction: row; align-items: center; padding: 8px 10px; }
        .style-compact .bubble { width: 32px; height: 32px; }
        .style-compact ha-icon { --mdc-icon-size: 18px; }
        .mini { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; padding: 0 10px 12px; }
        .act { border: 1px solid var(--accent); background: none; color: var(--primary-text-color); border-radius: 14px;
               padding: 4px 12px; cursor: pointer; font-size: 13px; }
        ha-card { padding-bottom: 4px; }
      </style>
      <ha-card>
        ${cfg.title ? `<div class="header">${esc(cfg.title)}</div>` : ""}
        ${body || `<div class="empty">No schedules to show. Add them under Settings \u{2192} Devices &amp; services \u{2192} Roomtone \u{2192} Configure.</div>`}
      </ha-card>`;
  }

  _onClick(e) {
    const act = e.target.closest(".act");
    if (act) return this._hass.callService("roomtone", act.dataset.svc, { name: act.dataset.name });
    const head = e.target.closest(".section.clickable");
    if (head) {
      const key = head.dataset.section;
      if (this._collapsed.has(key)) this._collapsed.delete(key); else this._collapsed.add(key);
      return this._render();
    }
    const tap = e.target.closest(".tap");
    if (!tap) return;
    this._hass.callService("roomtone", "run_schedule", { name: tap.dataset.name });
    const tile = tap.closest(".tile");
    tile.classList.add("done");
    setTimeout(() => tile.classList.remove("done"), 900);
  }
}

/* ------------------------------------------------------------ visual editors */
function makeEditor(schema, labels) {
  return class extends HTMLElement {
    setConfig(config) { this._config = config; this._render(); }
    set hass(hass) { this._hass = hass; if (this._form) this._form.hass = hass; }
    _render() {
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.computeLabel = (item) => labels[item.name] || item.name;
        this._form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          this._config = { ...this._config, ...ev.detail.value };
          this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
        });
        this.appendChild(this._form);
      }
      this._form.hass = this._hass;
      this._form.schema = schema;
      this._form.data = this._config;
    }
  };
}

const typeOptions = [
  { value: "volume", label: "Volume" }, { value: "play", label: "Media (music)" },
  { value: "alarm", label: "Alarm clock" }, { value: "stop", label: "Stop" },
];

customElements.define("roomtone-card", RoomtoneCard);
customElements.define("roomtone-shortcuts-card", RoomtoneShortcutsCard);
customElements.define("roomtone-shortcuts-card-editor", makeEditor(
  [
    { name: "title", selector: { text: {} } },
    { name: "columns", selector: { number: { min: 1, max: 8, step: 1, mode: "slider" } } },
    { name: "style", selector: { select: { mode: "dropdown", options: [
      { value: "button", label: "Button (icon on top)" }, { value: "tile", label: "Tile (icon on the left)" }, { value: "compact", label: "Compact (small)" } ] } } },
    { name: "group_by_type", selector: { boolean: {} } },
    { name: "collapsible", selector: { boolean: {} } },
    { name: "sort", selector: { select: { mode: "dropdown", options: [
      { value: "name", label: "By name" }, { value: "time", label: "By time of day" } ] } } },
    { name: "types", selector: { select: { multiple: true, mode: "list", options: typeOptions } } },
    { name: "show_meta", selector: { boolean: {} } },
    { name: "color_by_type", selector: { boolean: {} } },
  ],
  { title: "Title (empty = none)", columns: "Columns (buttons per row)", style: "Button style",
    group_by_type: "Separate sections for Volume, Media, Alarms and Stop", collapsible: "Tap a section title to collapse it",
    sort: "Order of the buttons", types: "Show these kinds of schedule",
    show_meta: "Show details under the name", color_by_type: "Colour by type (blue, green, orange, red)" }
));
customElements.define("roomtone-card-editor", makeEditor(
  [
    { name: "title", selector: { text: {} } },
    { name: "group_by_type", selector: { boolean: {} } },
    { name: "collapsible", selector: { boolean: {} } },
    { name: "types", selector: { select: { multiple: true, mode: "list", options: typeOptions } } },
    { name: "show_details", selector: { boolean: {} } },
    { name: "show_days", selector: { boolean: {} } },
    { name: "show_history", selector: { boolean: {} } },
    { name: "show_run_button", selector: { boolean: {} } },
    { name: "show_night_mode", selector: { boolean: {} } },
    { name: "show_quiet_hours", selector: { boolean: {} } },
  ],
  { title: "Title (empty = none)", group_by_type: "Separate sections for Volume, Media, Alarms and Stop",
    collapsible: "Tap a section title to collapse it", types: "Show these kinds of schedule",
    show_details: "Show details (players, volume, media)", show_days: "Show the days (needs details)",
    show_history: "Show next and last run (needs details)", show_run_button: "Show the run button on each schedule",
    show_night_mode: "Show night mode", show_quiet_hours: "Show quiet hours" }
));

window.customCards = window.customCards || [];
window.customCards.push(
  { type: "roomtone-card", name: "Roomtone Card", preview: true, description: "Night mode, schedules with history and quiet hours, with toggles" },
  { type: "roomtone-shortcuts-card", name: "Roomtone Shortcuts Card", preview: true, description: "Button-style shortcuts that run your Roomtone schedules right now" }
);
