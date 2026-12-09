/* Roomtone Card: night mode, all schedules and quiet hours with toggles */
const esc = (x) => String(x ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const DAY_LABELS = { mon: "M", tue: "T", wed: "W", thu: "T", fri: "F", sat: "S", sun: "S" };
const ALL_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];

class RoomtoneCard extends HTMLElement {
  setConfig(config) {
    this._config = { title: "Roomtone", show_run_button: true, show_quiet_hours: true, show_night_mode: true, ...config };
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
    const sig = JSON.stringify(this._items().map((s) => [s.entity_id, s.state, s.attributes]));
    if (sig !== this._sig) {
      this._sig = sig;
      this._render();
    }
  }

  getCardSize() { return 2 + this._items().length; }
  static getStubConfig() { return { type: "custom:roomtone-card" }; }

  _items() {
    if (!this._hass) return [];
    return Object.values(this._hass.states).filter(
      (s) => s.entity_id.startsWith("switch.") && s.attributes && s.attributes.roomtone_type
    );
  }

  _names(ids) {
    if (!ids || !ids.length) return "all players";
    return ids.map((id) => (this._hass.states[id] && this._hass.states[id].attributes.friendly_name) || id).join(", ");
  }

  _what(a) {
    const vol = a.volume !== undefined ? `${Math.round(a.volume)}%` : "";
    if (a.action === "play") {
      const ids = a.media_ids || (a.media_id ? [a.media_id] : []);
      const kind = a.media_type && a.media_type !== "auto" ? `${a.media_type}: ` : "";
      let what = ids.length > 1 ? (a.random_pick ? `random of ${ids.length}` : `${ids.length} items`) : `${kind}${ids[0] || ""}`;
      if (a.stop_after) what += ` · ${a.stop_after} min`;
      return `♪ ${what}${vol ? " · " + vol : ""}`;
    }
    if (a.action === "stop") return "■ Stop playback";
    return `${vol}${a.fade ? ` · fade ${a.fade}s` : ""}`;
  }

  _switch(s) {
    return `<ha-switch data-entity="${s.entity_id}" ${s.state === "on" ? "checked" : ""} ${s.state === "unavailable" ? "disabled" : ""}></ha-switch>`;
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const items = this._items();
    const night = items.find((s) => s.attributes.roomtone_type === "night");
    const schedules = items.filter((s) => s.attributes.roomtone_type === "schedule")
      .sort((a, b) => String(a.attributes.time).localeCompare(String(b.attributes.time)));
    const caps = items.filter((s) => s.attributes.roomtone_type === "cap")
      .sort((a, b) => String(a.attributes.start).localeCompare(String(b.attributes.start)));

    const nightRow = night && this._config.show_night_mode ? `
      <div class="row night ${night.state === "on" ? "" : "off"}">
        <div class="time">☾</div>
        <div class="info"><div class="name">Night mode</div>
          <div class="meta">Lowers ${esc(this._names(night.attributes.entities))} to ${Math.round(night.attributes.volume)}%</div></div>
        ${this._switch(night)}
      </div>` : "";

    const scheduleRows = schedules.map((s) => {
      const a = s.attributes;
      const days = a.days && a.days.length ? a.days : ALL_DAYS;
      const chips = ALL_DAYS.map((d) => `<span class="day ${days.includes(d) ? "on" : ""}">${DAY_LABELS[d]}</span>`).join("");
      return `
      <div class="row ${s.state === "on" ? "" : "off"}">
        <div class="time">${esc(String(a.time).slice(0, 5))}</div>
        <div class="info">
          <div class="name">${esc(a.name)}</div>
          <div class="meta">${esc(this._what(a))} · ${esc(this._names(a.entities))}</div>
          <div class="days">${chips}</div>
        </div>
        ${this._config.show_run_button ? `<button class="run" data-name="${esc(a.name)}" title="Run now">▶</button>` : ""}
        ${this._switch(s)}
      </div>`;
    }).join("");

    const capRows = this._config.show_quiet_hours ? caps.map((s) => {
      const a = s.attributes;
      return `
      <div class="row ${s.state === "on" ? "" : "off"}">
        <div class="time small">${esc(String(a.start).slice(0, 5))}–${esc(String(a.end).slice(0, 5))}</div>
        <div class="info"><div class="name">${esc(a.name)}</div>
          <div class="meta">Max ${Math.round(a.max_volume)}% · ${esc(this._names(a.entities))}</div></div>
        ${this._switch(s)}
      </div>`;
    }).join("") : "";

    this.shadowRoot.innerHTML = `
      <style>
        .header { padding: 16px 16px 4px; font-size: 20px; font-weight: 500; }
        .section { padding: 12px 16px 2px; font-size: 12px; text-transform: uppercase; letter-spacing: .06em;
                   color: var(--secondary-text-color); }
        .empty { padding: 16px; color: var(--secondary-text-color); }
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
      </style>
      <ha-card>
        <div class="header">${esc(this._config.title)}</div>
        ${nightRow}
        <div class="section">Schedules</div>
        ${scheduleRows || `<div class="empty">No schedules yet. Add them under Settings → Devices &amp; services → Roomtone → Configure.</div>`}
        ${capRows ? `<div class="section">Quiet hours</div>${capRows}` : ""}
      </ha-card>`;
  }

  _onChange(e) {
    const el = e.target.closest("ha-switch");
    if (el) this._hass.callService("switch", el.checked ? "turn_on" : "turn_off", { entity_id: el.dataset.entity });
  }

  _onClick(e) {
    const btn = e.target.closest(".run");
    if (btn) this._hass.callService("roomtone", "run_schedule", { name: btn.dataset.name });
  }
}

customElements.define("roomtone-card", RoomtoneCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "roomtone-card",
  name: "Roomtone Card",
  description: "Night mode, schedules and quiet hours with on/off switches",
});
