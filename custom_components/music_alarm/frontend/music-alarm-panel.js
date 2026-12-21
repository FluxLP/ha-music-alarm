// Music Alarm panel – plain web component, no build step required.

const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const clone = (o) => JSON.parse(JSON.stringify(o));

const TEXT = {
  de: {
    title: "Wecker", add: "Neuer Wecker", edit: "Wecker bearbeiten", none: "Noch keine Wecker – lege den ersten an.",
    next: "Nächster Wecker", nextRing: "Nächstes Klingeln", noNext: "kein Termin in Sicht", off: "aus",
    skipped: "Übersprungen", skipNext: "Nächsten überspringen", unskip: "Überspringen aufheben", test: "Testen",
    stop: "Stopp", snooze: "Snooze", ringing: "Klingelt", snoozedUntil: "Snooze bis", once: "einmalig",
    name: "Name", time: "Uhrzeit", days: "Wochentage", weekdays: "Mo–Fr", weekend: "Wochenende", daily: "Täglich",
    onceHint: "Keine Wochentage gewählt: Der Wecker klingelt einmal und schaltet sich dann aus.",
    speakers: "Lautsprecher", onlyMA: "Nur Music Assistant", satellite: "Sprachassistent",
    satHint: "Sprachassistenten verstehen beim Klingeln „Wecker aus“, „Schlummern“ oder „Schlummern für 5 Minuten“.", search: "Suchen…", noSpeakers: "Keine Lautsprecher gefunden.",
    groupHint: "Mehrere Räume gleichzeitig: am besten eine Music-Assistant-Gruppe wählen, dann laufen sie synchron.",
    sound: "Weckton", preview: "Antippen zum Anhören (auf diesem Gerät)", music: "Statt Ton: Musik aus Music Assistant",
    musicHint: "z. B. library://playlist/12, eine Tidal-/Spotify-URL oder ein Radiosender. Leer = Weckton.",
    volume: "Lautstärke", fade: "Einblenden (Sekunden)", snoozeMin: "Snooze (Minuten)", maxMin: "Automatisch beenden nach (Minuten, 0 = nie)",
    calendar: "Kalender-Regel", modeOff: "Kalender nicht beachten", modeSkip: "Nicht klingeln an Tagen mit passendem Termin",
    modeOnly: "Nur an Tagen mit passendem Termin klingeln", calendars: "Kalender", keywords: "Stichwörter",
    keywordsHint: "Kommagetrennt, z. B. Urlaub, Zeitausgleich, frei. Leer = jeder Termin.", noCalendars: "Keine Kalender gefunden.",
    enabled: "Aktiv", save: "Speichern", cancel: "Abbrechen", delete: "Löschen", confirmDelete: "Wirklich löschen?", duplicate: "Duplizieren", duplicateTitle: "Wecker duplizieren", copySuffix: "Kopie",
    needSpeaker: "Bitte mindestens einen Lautsprecher wählen.", needName: "Bitte einen Namen eingeben.",
    advanced: "Weitere Einstellungen", saved: "Gespeichert", deleted: "Gelöscht", tested: "Test gestartet",
    notMA: "Nicht über Music Assistant – für zuverlässiges Wecken lieber den Music-Assistant-Player wählen", calUnavailable: "Kalender nicht erreichbar",
    calCheck: "Kalender prüfen", calRule: "Kalender", ruleSkip: "nicht klingeln bei", ruleOnly: "nur klingeln bei", anyEvent: "jedem Termin",
    calTitle: "Kalender der nächsten Tage", calNoEvents: "keine Termine", calRings: "klingelt", calSkips: "klingelt nicht", calNotScheduled: "kein Wecktag",
    calHint: "Hier stehen die Termine, die Home Assistant aus den gewählten Kalendern sieht. Fehlt ein Termin, liegt er in einem Kalender, den Home Assistant nicht kennt – oder Home Assistant hat ihn noch nicht abgeholt (Google: alle 15 Minuten).",
    close: "Schließen",
    tabTone: "Weckton", tabMA: "Music Assistant", maSearch: "Playlist, Radiosender, Album oder Song suchen…",
    maLibrary: "Deine Playlists und Radiosender", maNone: "Nichts gefunden.", maOff: "Music Assistant ist in Home Assistant nicht eingerichtet.",
    maManual: "Link von Hand eingeben", maSelected: "Ausgewählt", types: { playlist: "Playlist", radio: "Radio", album: "Album", track: "Song", artist: "Interpret" },
    dayNames: ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"],
    ramp: "Lautstärke-Rampe (Sekunden)", rampHint: "Wird in dieser Zeit von 0 bis zur gewählten Lautstärke lauter. 0 = sofort volle Lautstärke.",
    addGroup: "Neue Gruppe", editGroup: "Gruppe bearbeiten", groupLabel: "Gruppe", noGroup: "Keine Gruppe", ungrouped: "Ohne Gruppe",
    groupOff: "Gruppe aus", groupMembers: "Wecker in dieser Gruppe", groupNoAlarms: "Noch keine Wecker angelegt.",
    groupOverride: "Terminregeln für alle Wecker dieser Gruppe festlegen",
    groupOverrideHint: "Die Kalender-Regel der Gruppe ersetzt die Regeln der einzelnen Wecker.",
    groupRulesFrom: "Die Terminregeln kommen aus der Gruppe", groupHasAlarms: "Wecker", groupDeleteHint: "Die Wecker bleiben erhalten, nur die Gruppe wird gelöscht.",
    groupSwitchHint: "Schaltet alle Wecker der Gruppe gemeinsam ein oder aus. Die Schalter der einzelnen Wecker bleiben dabei erhalten.",
    collapse: "Einklappen", expand: "Ausklappen", deleteAgain: "Nochmal tippen zum Löschen",
  },
  en: {
    title: "Alarms", add: "New alarm", edit: "Edit alarm", none: "No alarms yet – create the first one.",
    next: "Next alarm", nextRing: "Next ring", noNext: "nothing scheduled", off: "off",
    skipped: "Skipped", skipNext: "Skip next", unskip: "Don't skip", test: "Test",
    stop: "Stop", snooze: "Snooze", ringing: "Ringing", snoozedUntil: "Snoozed until", once: "once",
    name: "Name", time: "Time", days: "Weekdays", weekdays: "Mon–Fri", weekend: "Weekend", daily: "Daily",
    onceHint: "No weekdays selected: the alarm rings once and then turns itself off.",
    speakers: "Speakers", onlyMA: "Music Assistant only", satellite: "Voice assistant",
    satHint: "While ringing, voice assistants understand “stop the alarm”, “snooze” or “snooze for 5 minutes”.", search: "Search…", noSpeakers: "No speakers found.",
    groupHint: "Several rooms at once: pick a Music Assistant group so they play in sync.",
    sound: "Alarm sound", preview: "Tap to listen (on this device)", music: "Instead of a tone: music from Music Assistant",
    musicHint: "e.g. library://playlist/12, a Tidal/Spotify URL or a radio station. Empty = alarm sound.",
    volume: "Volume", fade: "Fade in (seconds)", snoozeMin: "Snooze (minutes)", maxMin: "Stop automatically after (minutes, 0 = never)",
    calendar: "Calendar rule", modeOff: "Ignore calendars", modeSkip: "Don't ring on days with a matching event",
    modeOnly: "Only ring on days with a matching event", calendars: "Calendars", keywords: "Keywords",
    keywordsHint: "Comma separated, e.g. Vacation, Day off, Holiday. Empty = any event.", noCalendars: "No calendars found.",
    enabled: "Enabled", save: "Save", cancel: "Cancel", delete: "Delete", confirmDelete: "Really delete?", duplicate: "Duplicate", duplicateTitle: "Duplicate alarm", copySuffix: "copy",
    needSpeaker: "Please pick at least one speaker.", needName: "Please enter a name.",
    advanced: "More settings", saved: "Saved", deleted: "Deleted", tested: "Test started",
    notMA: "Not a Music Assistant player – pick the Music Assistant player for reliable alarms", calUnavailable: "Calendar unavailable",
    calCheck: "Check calendar", calRule: "Calendar", ruleSkip: "don't ring on", ruleOnly: "only ring on", anyEvent: "any event",
    calTitle: "Calendar for the coming days", calNoEvents: "no events", calRings: "rings", calSkips: "doesn't ring", calNotScheduled: "not an alarm day",
    calHint: "These are the events Home Assistant sees in the selected calendars. If one is missing, it is in a calendar Home Assistant doesn't know – or Home Assistant hasn't fetched it yet (Google: every 15 minutes).",
    close: "Close",
    tabTone: "Alarm tone", tabMA: "Music Assistant", maSearch: "Search a playlist, radio station, album or song…",
    maLibrary: "Your playlists and radio stations", maNone: "Nothing found.", maOff: "Music Assistant is not set up in Home Assistant.",
    maManual: "Enter a link manually", maSelected: "Selected", types: { playlist: "Playlist", radio: "Radio", album: "Album", track: "Song", artist: "Artist" },
    dayNames: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    ramp: "Volume ramp (seconds)", rampHint: "Gets louder from 0 to the chosen volume over this time. 0 = full volume right away.",
    addGroup: "New group", editGroup: "Edit group", groupLabel: "Group", noGroup: "No group", ungrouped: "Not grouped",
    groupOff: "group off", groupMembers: "Alarms in this group", groupNoAlarms: "No alarms yet.",
    groupOverride: "Set the calendar rules for all alarms of this group",
    groupOverrideHint: "The group's calendar rule replaces the rules of its alarms.",
    groupRulesFrom: "Calendar rules come from the group", groupHasAlarms: "alarms", groupDeleteHint: "The alarms are kept, only the group is deleted.",
    groupSwitchHint: "Turns all alarms of the group on or off together. Each alarm keeps its own switch.",
    collapse: "Collapse", expand: "Expand", deleteAgain: "Tap again to delete",
  },
};

const PLATFORMS = { music_assistant: "Music Assistant", alexa_media: "Alexa Media", apple_tv: "Apple TV / HomePod", cast: "Chromecast",
  sonos: "Sonos", squeezebox: "Squeezebox", dlna_dmr: "DLNA", webostv: "LG TV", samsungtv: "Samsung TV", spotify: "Spotify" };

const ICON = {
  play: "M8 5v14l11-7z",
  stop: "M6 6h12v12H6z",
  edit: "M20.71 7.04c.39-.39.39-1.04 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.84 1.83 3.75 3.75zM3 17.25V21h3.75L17.81 9.93l-3.75-3.75z",
  // arc jumping over the middle (hollow = skipped) day
  skip: `<path fill="currentColor" d="M2.4 12.6C4.5 5.3 13.3 3.1 18.7 7.6L16.2 9.7C12 6.4 6.4 7.9 4.8 13.3z"/><path fill="currentColor" d="M21.5 4.5v7.5H14z"/><path fill="currentColor" fill-rule="evenodd" d="M3.6 15h2.8A1.6 1.6 0 0 1 8 16.6v2.8A1.6 1.6 0 0 1 6.4 21H3.6A1.6 1.6 0 0 1 2 19.4v-2.8A1.6 1.6 0 0 1 3.6 15zM10.6 15h2.8a1.6 1.6 0 0 1 1.6 1.6v2.8a1.6 1.6 0 0 1-1.6 1.6h-2.8A1.6 1.6 0 0 1 9 19.4v-2.8a1.6 1.6 0 0 1 1.6-1.6zM11 17h2v2h-2zM17.6 15h2.8a1.6 1.6 0 0 1 1.6 1.6v2.8a1.6 1.6 0 0 1-1.6 1.6h-2.8a1.6 1.6 0 0 1-1.6-1.6v-2.8a1.6 1.6 0 0 1 1.6-1.6z"/>`,
  copy: "M19 21H8V7h11zm0-16H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2m-3-4H4a2 2 0 0 0-2 2v14h2V3h12z",
  trash: "M19 4h-3.5l-1-1h-5l-1 1H5v2h14zM6 19a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V7H6z",
  chevron: "M8.59 16.58 13.17 12 8.59 7.41 10 6l6 6-6 6z",
  group: "M3 5h8v2H3zm0 4h8v2H3zm0 4h8v2H3zm11-8h7v14h-7z",
};
const svg = (d, size = 18) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}">${d.startsWith("<") ? d : `<path fill="currentColor" d="${d}"/>`}</svg>`;

class MusicAlarmPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._alarms = [];
    this._groups = [];
    this._sounds = [];
    this._defaults = {};
    this._edit = null; // alarm being edited in the dialog
    this._audio = null;
    this._playing = null;
    this._filter = { speakers: "", onlyMA: true };
    try { this._collapsed = new Set(JSON.parse(localStorage.getItem("music_alarm_collapsed") || "[]")); } catch (e) { this._collapsed = new Set(); }
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._load();
  }

  set narrow(narrow) {
    if (this._narrow === narrow) return;
    this._narrow = narrow;
    if (this._loaded) this._render();
  }

  get t() {
    return (this._hass?.language || "en").startsWith("de") ? TEXT.de : TEXT.en;
  }

  disconnectedCallback() {
    this._unsub?.then((u) => u()).catch(() => {});
    this._unsub = null;
    this._stopPreview();
  }

  connectedCallback() {
    if (this._hass && this._loaded && !this._unsub) this._subscribe();
  }

  async _load() {
    try {
      const s = await this._hass.callWS({ type: "music_alarm/state" });
      this._alarms = s.alarms;
      this._groups = s.groups || [];
      this._sounds = s.sounds;
      this._defaults = s.defaults;
      this._groupDefaults = s.group_defaults || {};
      this._error = null;
    } catch (e) {
      this._error = e.message || String(e);
    }
    this._loaded = true;
    this._render();
    this._subscribe();
  }

  _subscribe() {
    if (this._unsub || !this._hass) return;
    this._unsub = this._hass.connection.subscribeMessage((msg) => {
      this._apply(msg);
      if (!this._edit && !this._gedit) this._renderList();
    }, { type: "music_alarm/subscribe" });
  }

  // ------------------------------------------------------------ helpers

  _apply(r) {
    if (r?.alarms) this._alarms = r.alarms;
    if (r?.groups) this._groups = r.groups;
  }

  _group(id) {
    return this._groups.find((g) => g.id === id);
  }

  _fmtDay(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    const lang = this._hass.language || "en";
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const diff = Math.round((new Date(d).setHours(0, 0, 0, 0) - today) / 86400000);
    const time = d.toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" });
    const de = lang.startsWith("de");
    if (diff === 0) return `${de ? "heute" : "today"} ${time}`;
    if (diff === 1) return `${de ? "morgen" : "tomorrow"} ${time}`;
    return `${d.toLocaleDateString(lang, { weekday: "short", day: "2-digit", month: "2-digit" })} ${time}`;
  }

  _speakers() {
    const reg = this._hass.entities || {};
    return Object.keys(this._hass.states)
      .filter((e) => e.startsWith("media_player.") || e.startsWith("assist_satellite."))
      .map((e) => ({
        id: e,
        name: this._hass.states[e].attributes.friendly_name || e,
        ma: reg[e]?.platform === "music_assistant",
        sat: e.startsWith("assist_satellite."),
        platform: reg[e]?.platform || "",
        group: (this._hass.states[e].attributes.group_members || []).length > 1,
      }))
      .sort((a, b) => Number(b.ma) - Number(a.ma) || Number(b.sat) - Number(a.sat) || Number(b.group) - Number(a.group) || a.name.localeCompare(b.name));
  }

  _calendars() {
    return Object.keys(this._hass.states)
      .filter((e) => e.startsWith("calendar."))
      .map((e) => ({ id: e, name: this._hass.states[e].attributes.friendly_name || e }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  _soundLabel(value) {
    return this._sounds.find((s) => s.value === value)?.label || value.replace(/^(builtin|file):/, "").replace(/\.\w+$/, "");
  }

  _toast(text) {
    const el = this.shadowRoot.querySelector(".toast");
    if (!el) return;
    el.textContent = text;
    el.classList.add("show");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => el.classList.remove("show"), 2500);
  }

  // ------------------------------------------------------------ preview

  _preview(value) {
    const sound = this._sounds.find((s) => s.value === value);
    if (!sound) return;
    if (this._playing === value) return this._stopPreview();
    this._stopPreview();
    this._audio = new Audio(sound.url);
    this._audio.volume = Math.min(1, (this._edit?.volume ?? 50) / 100 + 0.2);
    this._audio.play().catch(() => {});
    this._playing = value;
    this._audio.onended = () => { this._playing = null; this._markPlaying(); };
    this._markPlaying();
  }

  _stopPreview() {
    if (this._audio) { this._audio.pause(); this._audio = null; }
    this._playing = null;
    this._markPlaying();
  }

  _markPlaying() {
    this.shadowRoot.querySelectorAll(".sound").forEach((el) => {
      const on = el.dataset.value === this._playing;
      el.classList.toggle("playing", on);
      const icon = el.querySelector(".pv");
      if (icon) icon.innerHTML = svg(on ? ICON.stop : ICON.play, 16);
    });
  }

  // ------------------------------------------------------------ rendering

  _render() {
    const t = this.t;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>
      <div class="toolbar">
        ${this._narrow ? `<button class="icon menu" title="Menu"><svg viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/></svg></button>` : ""}
        <div class="title">${esc(t.title)}</div>
        <button class="primary" id="add-group">${svg("M3 5h8v2H3zm0 4h8v2H3zm0 4h8v2H3zm11-8h2v4h4v2h-4v4h-2v-4h-4V9h4z")} ${esc(t.addGroup)}</button>
        <button class="primary" id="add">${svg("M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z")} ${esc(t.add)}</button>
      </div>
      <div class="content">
        ${this._error ? `<div class="error">${esc(this._error)}</div>` : ""}
        <div id="summary"></div>
        <div id="list" class="list"></div>
      </div>
      <div id="dialog"></div>
      <div class="toast"></div>`;
    this.shadowRoot.querySelector(".menu")?.addEventListener("click", () =>
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })));
    this.shadowRoot.getElementById("add").onclick = () => this._open(null);
    this.shadowRoot.getElementById("add-group").onclick = () => this._openGroup(null);
    this._renderList();
  }

  _renderList() {
    const t = this.t;
    const list = this.shadowRoot.getElementById("list");
    if (!list) return;
    const upcoming = this._alarms
      .map((a) => ({ a, at: [a.snoozed_until, a.next_ring].filter(Boolean).sort()[0] }))
      .filter((x) => x.at && x.a.enabled)
      .sort((x, y) => x.at.localeCompare(y.at))[0];
    this.shadowRoot.getElementById("summary").innerHTML = upcoming
      ? `<div class="summary">${svg("M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16m0-18a10 10 0 1 1 0 20 10 10 0 0 1 0-20m.5 5v5.25l4.5 2.67-.75 1.23L11 13V7z", 22)}
          <div><div class="muted">${esc(t.next)}</div><b>${esc(this._fmtDay(upcoming.at))}</b> · ${esc(upcoming.a.name)}</div></div>`
      : "";
    if (!this._alarms.length) {
      list.innerHTML = `<div class="empty">${esc(t.none)}</div>`;
      return;
    }
    const card = (a) => {
      const days = a.days.length === 7 ? t.daily : a.days.length ? t.dayNames.filter((_, i) => a.days.includes(i)).join(" ") : t.once;
      const active = a.active ?? a.enabled;
      const groupOff = a.enabled && !active;
      const state = a.ringing ? `<span class="badge ring">${esc(t.ringing)}</span>`
        : a.snoozed_until ? `<span class="badge">${esc(t.snoozedUntil)} ${esc(this._fmtDay(a.snoozed_until))}</span>` : "";
      return `<div class="card ${active ? "" : "disabled"}" data-id="${esc(a.id)}">
        <div class="time">${esc(a.time)}</div>
        <div class="info"><div class="name">${esc(a.name)}</div><div class="muted">${esc(days)} · ${esc(a.media ? (a.media_label || "Music Assistant") : this._soundLabel(a.sound))}</div></div>
        <div class="next">${groupOff ? esc(t.groupOff) : a.enabled
          ? `${esc(t.nextRing)}: <b>${a.next_ring ? esc(this._fmtDay(a.next_ring)) : esc(t.noNext)}</b>${a.skip_next ? ` <span class="badge warn">${esc(t.skipNext)}</span>` : ""}`
          : esc(t.off)} ${state}</div>
        <div class="actions">
          ${a.ringing || a.snoozed_until ? `<button data-act="stop" class="primary">${esc(t.stop)}</button>` : ""}
          ${a.ringing ? `<button data-act="snooze">${esc(t.snooze)}</button>` : ""}
          ${active ? `<button class="ib ${a.skip_next ? "on" : ""}" data-act="skip" title="${esc(a.skip_next ? t.unskip : t.skipNext)}" aria-label="${esc(a.skip_next ? t.unskip : t.skipNext)}">${svg(ICON.skip)}</button>` : ""}
          <button class="ib" data-act="edit" title="${esc(t.edit)}" aria-label="${esc(t.edit)}">${svg(ICON.edit)}</button>
          <button class="ib" data-act="duplicate" title="${esc(t.duplicate)}" aria-label="${esc(t.duplicate)}">${svg(ICON.copy)}</button>
          <button class="ib del ${this._armDelete === a.id ? "armed" : ""}" data-act="delete" title="${esc(this._armDelete === a.id ? t.deleteAgain : t.delete)}" aria-label="${esc(t.delete)}">${svg(ICON.trash)}</button>
        </div>
        <label class="switch"><input type="checkbox" data-act="toggle" ${a.enabled ? "checked" : ""}><span></span></label>
        ${active && a.skip_reason ? `<div class="reason">${esc(t.skipped)} – ${esc(a.skip_reason)}</div>` : ""}
      </div>`;
    };
    const sections = this._groups.map((g) => {
      const members = this._alarms.filter((a) => a.group === g.id);
      const closed = this._collapsed.has(g.id);
      const nextAt = members.filter((a) => a.active ?? a.enabled).map((a) => [a.snoozed_until, a.next_ring].filter(Boolean).sort()[0]).filter(Boolean).sort()[0];
      const ringing = members.some((a) => a.ringing);
      return `<div class="group ${g.enabled ? "" : "off"} ${closed ? "closed" : ""}" data-group="${esc(g.id)}">
        <div class="ghead">
          <button class="ib fold" data-gact="fold" title="${esc(closed ? t.expand : t.collapse)}" aria-expanded="${!closed}">${svg(ICON.chevron, 20)}</button>
          <div class="gname" data-gact="fold">${esc(g.name)}</div>
          <span class="muted" data-gact="fold">${members.length} ${esc(t.groupHasAlarms)}${g.enabled ? (nextAt ? ` · ${esc(t.nextRing)}: <b>${esc(this._fmtDay(nextAt))}</b>` : "") : ` · ${esc(t.off)}`}${ringing ? ` <span class="badge ring">${esc(t.ringing)}</span>` : ""}${!closed && g.calendar_override && g.calendar_mode !== "off" ? ` · ${esc(t.calRule)}: ${esc(g.calendar_mode === "skip" ? t.ruleSkip : t.ruleOnly)} ${esc(g.keywords || t.anyEvent)}` : ""}</span>
          <span class="spacer" data-gact="fold"></span>
          <button class="ib" data-gact="edit" title="${esc(t.editGroup)}" aria-label="${esc(t.editGroup)}">${svg(ICON.edit)}</button>
          <label class="switch" title="${esc(t.groupSwitchHint)}"><input type="checkbox" data-gact="toggle" ${g.enabled ? "checked" : ""}><span></span></label>
        </div>
        <div class="gbody" ${closed ? "hidden" : ""}>${members.map(card).join("") || `<div class="hint" style="padding:4px 2px">${esc(t.groupNoAlarms)}</div>`}</div>
      </div>`;
    });
    const loose = this._alarms.filter((a) => !this._group(a.group));
    if (loose.length) {
      sections.push(this._groups.length
        ? `<div class="group plain"><div class="ghead"><div class="gname muted">${esc(t.ungrouped)}</div></div><div class="gbody">${loose.map(card).join("")}</div></div>`
        : loose.map(card).join(""));
    }
    list.innerHTML = sections.join("");
    list.querySelectorAll("[data-gact]").forEach((el) => {
      const gid = el.closest(".group").dataset.group;
      if (el.dataset.gact === "edit") el.onclick = () => this._openGroup(this._group(gid));
      else if (el.dataset.gact === "fold") el.onclick = () => {
        this._collapsed.has(gid) ? this._collapsed.delete(gid) : this._collapsed.add(gid);
        try { localStorage.setItem("music_alarm_collapsed", JSON.stringify([...this._collapsed])); } catch (e) { /* private mode */ }
        this._renderList();
      };
      else el.onchange = async () => {
        try {
          this._apply(await this._hass.callWS({ type: "music_alarm/group_toggle", group_id: gid, enabled: el.checked }));
        } catch (e) { this._toast(e.message || String(e)); }
        this._renderList();
      };
    });
    list.querySelectorAll("[data-act]").forEach((el) => {
      const id = el.closest(".card").dataset.id;
      const act = el.dataset.act;
      el.addEventListener(act === "toggle" ? "change" : "click", async () => {
        if (act === "edit") return this._open(this._alarms.find((a) => a.id === id));
        if (act === "duplicate") return this._duplicate(this._alarms.find((a) => a.id === id));
        if (act === "calcheck") return this._calendarCheck(id);
        if (act === "delete") {
          if (this._armDelete !== id) {
            this._armDelete = id;
            clearTimeout(this._armTimer);
            this._armTimer = setTimeout(() => { this._armDelete = null; if (!this._edit && !this._gedit) this._renderList(); }, 3000);
            this._toast(t.deleteAgain);
            return this._renderList();
          }
          this._armDelete = null;
          try { this._apply(await this._hass.callWS({ type: "music_alarm/delete", alarm_id: id })); this._toast(t.deleted); }
          catch (e) { this._toast(e.message || String(e)); }
          return this._renderList();
        }
        try {
          const r = await this._hass.callWS({ type: "music_alarm/action", alarm_id: id, action: act });
          this._apply(r);
        } catch (e) {
          this._toast(e.message || String(e));
        }
        this._renderList();
      });
    });
  }

  // ------------------------------------------------------------ calendar check

  async _calendarCheck(id, backToEdit) {
    const t = this.t;
    const dlg = this.shadowRoot.getElementById("dialog");
    const alarm = this._alarms.find((a) => a.id === id);
    dlg.innerHTML = `<div class="backdrop"><div class="dialog"><h2>${esc(t.calTitle)} – ${esc(alarm.name)}</h2><div id="cal-body">…</div>
      <div class="footer"><span class="spacer"></span><button id="cal-close">${esc(t.close)}</button></div></div></div>`;
    const close = () => { dlg.innerHTML = ""; if (backToEdit && this._edit) this._renderDialog(); else this._renderList(); };
    dlg.querySelector("#cal-close").onclick = close;
    dlg.querySelector(".backdrop").addEventListener("click", (e) => { if (e.target.classList.contains("backdrop")) close(); });
    try {
      const r = await this._hass.callWS({ type: "music_alarm/calendar_check", alarm_id: id });
      this._apply(r);
      const lang = this._hass.language || "en";
      dlg.querySelector("#cal-body").innerHTML = `<div class="hint" style="margin-bottom:10px">${esc(t.calHint)}</div>
        <div class="calcheck">${r.days.map((d) => {
          const date = new Date(d.date + "T12:00:00").toLocaleDateString(lang, { weekday: "short", day: "2-digit", month: "2-digit" });
          const verdict = !d.scheduled ? `<span class="badge">${esc(t.calNotScheduled)}</span>`
            : d.rings ? `<span class="badge ok">${esc(t.calRings)}</span>` : `<span class="badge ring">${esc(t.calSkips)}</span>`;
          const events = d.unavailable ? `<span class="warntext">${esc(t.calUnavailable)}</span>`
            : d.events.length ? d.events.map((e) => `<span class="${e === d.match ? "hit" : ""}">${esc(e)}</span>`).join(", ") : `<span class="muted">${esc(t.calNoEvents)}</span>`;
          return `<div class="calrow"><b>${esc(date)}</b><div>${events}</div>${verdict}</div>`;
        }).join("")}</div>`;
    } catch (e) {
      dlg.querySelector("#cal-body").innerHTML = `<div class="error">${esc(e.message || e)}</div>`;
    }
  }

  // ------------------------------------------------------------ dialog

  _open(alarm) {
    const base = alarm ? clone(alarm) : { ...clone(this._defaults), name: "", players: [] };
    if (!alarm && this._sounds.length && !this._sounds.some((s) => s.value === base.sound)) base.sound = this._sounds[0].value;
    this._edit = base;
    this._isNew = !alarm;
    this._isCopy = false;
    this._confirmDelete = false;
    this._showAdvanced = !!(alarm && alarm.calendar_mode !== "off");
    this._soundTab = base.media ? "ma" : "tone";
    this._maQuery = "";
    this._maItems = null;
    this._renderDialog();
  }

  /** New alarm with all settings of an existing one, opened in the dialog before saving. */
  _duplicate(alarm) {
    this._open(alarm);
    const a = this._edit;
    for (const k of ["id", "ringing", "snoozed_until", "next_ring", "skip_next", "skip_reason", "active"]) delete a[k];
    a.name = `${a.name} (${this.t.copySuffix})`.slice(0, 60);
    this._isNew = true;
    this._isCopy = true;
    this._renderDialog();
  }

  _close() {
    this._stopPreview();
    this._edit = null;
    this.shadowRoot.getElementById("dialog").innerHTML = "";
    this._renderList();
  }

  _renderDialog() {
    const t = this.t, a = this._edit;
    const speakers = this._speakers().filter((s) =>
      (!this._filter.onlyMA || s.ma || s.sat || a.players.includes(s.id)) &&
      (!this._filter.speakers || s.name.toLowerCase().includes(this._filter.speakers.toLowerCase())));
    const calendars = this._calendars();
    const hasMA = this._speakers().some((s) => s.ma);
    const dlg = this.shadowRoot.getElementById("dialog");
    dlg.innerHTML = `<div class="backdrop"><div class="dialog" role="dialog">
      <h2>${esc(this._isCopy ? t.duplicateTitle : this._isNew ? t.add : t.edit)}</h2>
      <div class="grid2">
        <label class="field"><span>${esc(t.name)}</span><input id="f-name" value="${esc(a.name)}" placeholder="${this.t === TEXT.de ? "z. B. Arbeit" : "e.g. Work"}"></label>
        <label class="field"><span>${esc(t.time)}</span><input id="f-time" type="time" value="${esc(a.time)}"></label>
      </div>

      <div class="field"><span>${esc(t.days)}</span>
        <div class="days">${t.dayNames.map((d, i) => `<button class="chip ${a.days.includes(i) ? "on" : ""}" data-day="${i}">${esc(d)}</button>`).join("")}</div>
        <div class="quick"><button class="link" data-preset="wd">${esc(t.weekdays)}</button><button class="link" data-preset="we">${esc(t.weekend)}</button><button class="link" data-preset="all">${esc(t.daily)}</button></div>
        ${a.days.length ? "" : `<div class="hint">${esc(t.onceHint)}</div>`}
      </div>

      <div class="field"><span>${esc(t.speakers)}</span>
        <div class="filterrow"><input id="f-spk-search" placeholder="${esc(t.search)}" value="${esc(this._filter.speakers)}">
          ${hasMA ? `<label class="check"><input type="checkbox" id="f-onlyma" ${this._filter.onlyMA ? "checked" : ""}> ${esc(t.onlyMA)}</label>` : ""}</div>
        <div class="pick">${speakers.length ? speakers.map((s) => `<label class="opt"><input type="checkbox" data-player="${esc(s.id)}" ${a.players.includes(s.id) ? "checked" : ""}>
          <span>${esc(s.name)}${s.group ? ` <span class="badge">${this.t === TEXT.de ? "Gruppe" : "Group"}</span>` : ""}${s.sat ? ` <span class="badge">${esc(t.satellite)}</span>` : ""}</span><small>${esc(PLATFORMS[s.platform] || s.platform)} · ${esc(s.id)}</small></label>`).join("") : `<div class="hint">${esc(t.noSpeakers)}</div>`}</div>
        ${(() => { const bad = this._speakers().filter((s) => a.players.includes(s.id) && !s.ma && !s.sat); return bad.length && hasMA ? `<div class="warnbox">${esc(t.notMA)}: ${esc(bad.map((s) => s.name).join(", "))}</div>` : ""; })()}
        <div class="hint">${esc(t.groupHint)}</div>
        ${this._speakers().some((s) => s.sat) ? `<div class="hint">${esc(t.satHint)}</div>` : ""}
      </div>

      <div class="field"><span>${esc(t.sound)}</span>
        <div class="tabs"><button class="tab ${this._soundTab === "tone" ? "on" : ""}" data-tab="tone">${esc(t.tabTone)}</button><button class="tab ${this._soundTab === "ma" ? "on" : ""}" data-tab="ma">${esc(t.tabMA)}</button></div>
        ${this._soundTab === "tone" ? `<div class="hint">${esc(t.preview)}</div>
        <div class="sounds">${this._sounds.map((s) => `<div class="sound ${s.value === a.sound && !a.media ? "sel" : ""} ${s.value === this._playing ? "playing" : ""}" data-value="${esc(s.value)}">
          <button class="pv icon" title="${esc(t.preview)}">${svg(s.value === this._playing ? ICON.stop : ICON.play, 16)}</button><span>${esc(s.label)}</span></div>`).join("")}</div>`
        : `${a.media ? `<div class="selected"><span class="muted">${esc(t.maSelected)}:</span> <b>${esc(a.media_label || a.media)}</b> <button class="icon" id="ma-clear" title="×">✕</button></div>` : ""}
        <input id="ma-q" placeholder="${esc(t.maSearch)}" value="${esc(this._maQuery)}">
        <div class="hint" id="ma-head">${this._maQuery ? "" : esc(t.maLibrary)}</div>
        <div class="pick ma" id="ma-results"><div class="hint" style="padding:10px">…</div></div>
        <details><summary class="hint">${esc(t.maManual)}</summary><input id="f-media" value="${esc(a.media || "")}" placeholder="library://playlist/…" style="margin-top:6px"><div class="hint">${esc(t.musicHint)}</div></details>`}
      </div>

      <div class="grid2 volrow">
        <div class="field"><span>${esc(t.volume)}: <b id="vol-val">${a.volume}%</b></span>
          <input id="f-volume" type="range" min="1" max="100" value="${a.volume}"></div>
        <label class="field"><span>${esc(t.ramp)}</span><input id="f-fade" type="number" min="0" max="600" value="${a.fade_in}"></label>
      </div>
      <div class="hint" style="margin:-8px 0 14px">${esc(t.rampHint)}</div>

      ${this._groups.length ? `<label class="field"><span>${esc(t.groupLabel)}</span>
        <select id="f-group"><option value="">${esc(t.noGroup)}</option>${this._groups.map((g) => `<option value="${esc(g.id)}" ${a.group === g.id ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></label>` : ""}

      <button class="link more" id="toggle-adv">${this._showAdvanced ? "▾" : "▸"} ${esc(t.advanced)}</button>
      <div class="advanced" ${this._showAdvanced ? "" : "hidden"}>
        <div class="grid2 even">
          <label class="field"><span>${esc(t.snoozeMin)}</span><input id="f-snooze" type="number" min="1" max="60" value="${a.snooze}"></label>
          <label class="field"><span>${esc(t.maxMin)}</span><input id="f-max" type="number" min="0" max="120" value="${a.max_minutes}"></label>
        </div>

        ${(() => { const g = this._group(a.group); return g && g.calendar_override ? `<div class="field"><span>${esc(t.calendar)}</span><div class="hint">${esc(t.groupRulesFrom)} „${esc(g.name)}“: ${esc(g.calendar_mode === "off" ? t.modeOff : `${g.calendar_mode === "skip" ? t.ruleSkip : t.ruleOnly} ${g.keywords || t.anyEvent}`)}</div></div>` : ""; })()}
        <div ${this._group(a.group)?.calendar_override ? "hidden" : ""}>
        <div class="field"><span>${esc(t.calendar)}</span>
          <select id="f-mode">${[["off", t.modeOff], ["skip", t.modeSkip], ["only", t.modeOnly]].map(([v, l]) => `<option value="${v}" ${a.calendar_mode === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>
        </div>
        <div class="calendar" ${a.calendar_mode === "off" ? "hidden" : ""}>
          <div class="field"><span>${esc(t.calendars)}</span>
            <div class="pick small">${calendars.length ? calendars.map((c) => `<label class="opt"><input type="checkbox" data-cal="${esc(c.id)}" ${a.calendars.includes(c.id) ? "checked" : ""}><span>${esc(c.name)}</span><small>${esc(c.id)}</small></label>`).join("") : `<div class="hint">${esc(t.noCalendars)}</div>`}</div>
          </div>
          <label class="field"><span>${esc(t.keywords)}</span><input id="f-keywords" value="${esc(a.keywords || "")}" placeholder="${this.t === TEXT.de ? "Urlaub, Zeitausgleich, frei" : "Vacation, Day off, Holiday"}"><div class="hint">${esc(t.keywordsHint)}</div></label>
        </div>
        </div>
      </div>

      <label class="check enabled"><input type="checkbox" id="f-enabled" ${a.enabled ? "checked" : ""}> ${esc(t.enabled)}</label>
      <div class="error" id="err" hidden></div>
      <div class="footer">
        ${this._isNew ? "" : `<button class="danger" id="delete">${esc(this._confirmDelete ? t.confirmDelete : t.delete)}</button>
        <button id="duplicate">${esc(t.duplicate)}</button>
        <button id="dlg-test">${svg(ICON.play, 16)} ${esc(t.test)}</button>
        ${(() => { const g = this._group(a.group); const r = g && g.calendar_override ? g : a; return r.calendar_mode !== "off" && r.calendars.length; })() ? `<button id="dlg-calcheck">${esc(t.calCheck)}</button>` : ""}`}
        <span class="spacer"></span>
        <button id="cancel">${esc(t.cancel)}</button>
        <button class="primary" id="save">${esc(t.save)}</button>
      </div>
    </div></div>`;
    this._bindDialog();
  }

  _collect() {
    const $ = (id) => this.shadowRoot.getElementById(id);
    const a = this._edit;
    a.name = $("f-name").value.trim();
    a.time = $("f-time").value || a.time;
    a.volume = +$("f-volume").value;
    a.fade_in = +$("f-fade").value || 0;
    if ($("f-group")) a.group = $("f-group").value;
    if ($("f-snooze")) {
      a.snooze = +$("f-snooze").value || 9;
      a.max_minutes = +$("f-max").value || 0;
      a.calendar_mode = $("f-mode").value;
      a.keywords = $("f-keywords")?.value.trim() || "";
    }
    if ($("f-media") && $("f-media").value.trim() !== (a.media || "")) {
      a.media = $("f-media").value.trim();
      a.media_label = "";
    }
    a.enabled = $("f-enabled").checked;
  }

  _bindDialog() {
    const root = this.shadowRoot;
    const a = this._edit;
    const rerender = () => { this._collect(); this._renderDialog(); };
    root.querySelector(".backdrop").addEventListener("click", (e) => { if (e.target.classList.contains("backdrop")) this._close(); });
    root.getElementById("cancel").onclick = () => this._close();
    root.querySelectorAll("[data-day]").forEach((b) => (b.onclick = () => {
      const d = +b.dataset.day;
      a.days = a.days.includes(d) ? a.days.filter((x) => x !== d) : [...a.days, d].sort();
      rerender();
    }));
    root.querySelectorAll("[data-preset]").forEach((b) => (b.onclick = () => {
      a.days = { wd: [0, 1, 2, 3, 4], we: [5, 6], all: [0, 1, 2, 3, 4, 5, 6] }[b.dataset.preset];
      rerender();
    }));
    root.querySelectorAll("[data-player]").forEach((c) => (c.onchange = () => {
      a.players = c.checked ? [...new Set([...a.players, c.dataset.player])] : a.players.filter((p) => p !== c.dataset.player);
    }));
    root.querySelectorAll("[data-cal]").forEach((c) => (c.onchange = () => {
      a.calendars = c.checked ? [...new Set([...a.calendars, c.dataset.cal])] : a.calendars.filter((p) => p !== c.dataset.cal);
    }));
    const search = root.getElementById("f-spk-search");
    search.oninput = () => { this._filter.speakers = search.value; rerender(); const s = this.shadowRoot.getElementById("f-spk-search"); s.focus(); s.setSelectionRange(s.value.length, s.value.length); };
    root.getElementById("f-onlyma")?.addEventListener("change", (e) => { this._filter.onlyMA = e.target.checked; rerender(); });
    root.querySelectorAll(".sound").forEach((el) => {
      el.onclick = (e) => {
        if (e.target.closest(".pv")) return this._preview(el.dataset.value);
        a.sound = el.dataset.value;
        root.querySelectorAll(".sound").forEach((x) => x.classList.toggle("sel", x === el));
        this._preview(el.dataset.value); // selecting a tone plays it, too
      };
    });
    root.querySelectorAll("[data-tab]").forEach((b) => (b.onclick = () => {
      this._collect();
      this._soundTab = b.dataset.tab;
      if (this._soundTab === "tone") { a.media = ""; a.media_label = ""; }
      this._stopPreview();
      this._renderDialog();
    }));
    if (this._soundTab === "ma") {
      const q = root.getElementById("ma-q");
      q.oninput = () => { this._maQuery = q.value; clearTimeout(this._maTimer); this._maTimer = setTimeout(() => this._maSearch(), 400); };
      root.getElementById("ma-clear")?.addEventListener("click", () => { this._collect(); a.media = ""; a.media_label = ""; this._renderDialog(); });
      this._maSearch(true);
    }
    const vol = root.getElementById("f-volume");
    vol.oninput = () => { root.getElementById("vol-val").textContent = `${vol.value}%`; if (this._audio) this._audio.volume = Math.min(1, vol.value / 100 + 0.2); };
    root.getElementById("toggle-adv").onclick = () => { this._showAdvanced = !this._showAdvanced; rerender(); };
    root.getElementById("f-mode")?.addEventListener("change", rerender);
    root.getElementById("f-group")?.addEventListener("change", rerender);
    root.getElementById("duplicate")?.addEventListener("click", () => {
      this._collect();
      this._duplicate(clone(this._edit));
    });
    root.getElementById("dlg-test")?.addEventListener("click", async () => {
      try {
        const r = await this._hass.callWS({ type: "music_alarm/action", alarm_id: a.id, action: "test" });
        this._apply(r);
        this._toast(this.t.tested);
      } catch (e) {
        this._toast(e.message || String(e));
      }
    });
    root.getElementById("dlg-calcheck")?.addEventListener("click", () => {
      this._collect();
      this._calendarCheck(a.id, true);
    });
    root.getElementById("delete")?.addEventListener("click", async () => {
      if (!this._confirmDelete) { this._confirmDelete = true; return rerender(); }
      const s = await this._hass.callWS({ type: "music_alarm/delete", alarm_id: a.id });
      this._apply(s);
      this._toast(this.t.deleted);
      this._close();
    });
    root.getElementById("save").onclick = () => this._save();
    root.querySelector(".dialog").addEventListener("keydown", (e) => {
      if (e.key === "Escape") this._close();
      if (e.key === "Enter" && e.target.tagName === "INPUT" && e.target.type !== "checkbox") this._save();
    });
  }

  // ------------------------------------------------------------ group dialog

  _openGroup(group) {
    this._edit = null;
    this._gedit = group ? clone(group) : { ...clone(this._groupDefaults), name: "", members: [] };
    if (!group) this._gedit.calendars = [];
    this._gIsNew = !group;
    this._confirmDelete = false;
    this._renderGroupDialog();
  }

  _closeGroup() {
    this._gedit = null;
    this.shadowRoot.getElementById("dialog").innerHTML = "";
    this._renderList();
  }

  _collectGroup() {
    const $ = (id) => this.shadowRoot.getElementById(id);
    const g = this._gedit;
    g.name = $("g-name").value.trim();
    g.enabled = $("g-enabled").checked;
    g.calendar_override = $("g-override").checked;
    if ($("g-mode")) g.calendar_mode = $("g-mode").value;
    if ($("g-keywords")) g.keywords = $("g-keywords").value.trim();
  }

  _renderGroupDialog() {
    const t = this.t, g = this._gedit;
    const calendars = this._calendars();
    const dlg = this.shadowRoot.getElementById("dialog");
    dlg.innerHTML = `<div class="backdrop"><div class="dialog" role="dialog">
      <h2>${esc(this._gIsNew ? t.addGroup : t.editGroup)}</h2>
      <label class="field"><span>${esc(t.name)}</span><input id="g-name" value="${esc(g.name)}" placeholder="${this.t === TEXT.de ? "z. B. Arbeitstage" : "e.g. Workdays"}"></label>
      <div class="field"><span>${esc(t.groupMembers)}</span>
        <div class="pick">${this._alarms.length ? this._alarms.map((a) => {
          const other = a.group && a.group !== g.id ? this._group(a.group) : null;
          return `<label class="opt"><input type="checkbox" data-member="${esc(a.id)}" ${g.members.includes(a.id) ? "checked" : ""}>
            <span><b>${esc(a.time)}</b> ${esc(a.name)}</span>${other ? `<small>${esc(t.groupLabel)}: ${esc(other.name)}</small>` : ""}</label>`;
        }).join("") : `<div class="hint" style="padding:8px">${esc(t.groupNoAlarms)}</div>`}</div>
      </div>
      <label class="check" style="margin-bottom:6px"><input type="checkbox" id="g-override" ${g.calendar_override ? "checked" : ""}> ${esc(t.groupOverride)}</label>
      <div class="hint" style="margin-bottom:12px">${esc(t.groupOverrideHint)}</div>
      <div ${g.calendar_override ? "" : "hidden"}>
        <div class="field"><span>${esc(t.calendar)}</span>
          <select id="g-mode">${[["off", t.modeOff], ["skip", t.modeSkip], ["only", t.modeOnly]].map(([v, l]) => `<option value="${v}" ${g.calendar_mode === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>
        </div>
        <div ${g.calendar_mode === "off" ? "hidden" : ""}>
          <div class="field"><span>${esc(t.calendars)}</span>
            <div class="pick small">${calendars.length ? calendars.map((c) => `<label class="opt"><input type="checkbox" data-gcal="${esc(c.id)}" ${g.calendars.includes(c.id) ? "checked" : ""}><span>${esc(c.name)}</span><small>${esc(c.id)}</small></label>`).join("") : `<div class="hint">${esc(t.noCalendars)}</div>`}</div>
          </div>
          <label class="field"><span>${esc(t.keywords)}</span><input id="g-keywords" value="${esc(g.keywords || "")}" placeholder="${this.t === TEXT.de ? "Urlaub, Zeitausgleich, frei" : "Vacation, Day off, Holiday"}"><div class="hint">${esc(t.keywordsHint)}</div></label>
        </div>
      </div>
      <label class="check enabled"><input type="checkbox" id="g-enabled" ${g.enabled ? "checked" : ""}> ${esc(t.enabled)}</label>
      <div class="hint">${esc(t.groupSwitchHint)}</div>
      <div class="error" id="gerr" hidden></div>
      <div class="footer">
        ${this._gIsNew ? "" : `<button class="danger" id="g-delete" title="${esc(t.groupDeleteHint)}">${esc(this._confirmDelete ? t.confirmDelete : t.delete)}</button>`}
        <span class="spacer"></span>
        <button id="g-cancel">${esc(t.cancel)}</button>
        <button class="primary" id="g-save">${esc(t.save)}</button>
      </div>
    </div></div>`;
    const root = this.shadowRoot;
    const rerender = () => { this._collectGroup(); this._renderGroupDialog(); };
    root.querySelector(".backdrop").addEventListener("click", (e) => { if (e.target.classList.contains("backdrop")) this._closeGroup(); });
    root.getElementById("g-cancel").onclick = () => this._closeGroup();
    root.querySelectorAll("[data-member]").forEach((c) => (c.onchange = () => {
      g.members = c.checked ? [...new Set([...g.members, c.dataset.member])] : g.members.filter((x) => x !== c.dataset.member);
    }));
    root.querySelectorAll("[data-gcal]").forEach((c) => (c.onchange = () => {
      g.calendars = c.checked ? [...new Set([...g.calendars, c.dataset.gcal])] : g.calendars.filter((x) => x !== c.dataset.gcal);
    }));
    root.getElementById("g-override").onchange = rerender;
    root.getElementById("g-mode")?.addEventListener("change", rerender);
    root.getElementById("g-delete")?.addEventListener("click", async () => {
      if (!this._confirmDelete) { this._confirmDelete = true; return rerender(); }
      this._apply(await this._hass.callWS({ type: "music_alarm/group_delete", group_id: g.id }));
      this._toast(t.deleted);
      this._closeGroup();
    });
    const save = async () => {
      this._collectGroup();
      const err = root.getElementById("gerr");
      if (!g.name) { err.textContent = t.needName; err.hidden = false; return; }
      const { members, ringing, ...group } = g;
      try {
        this._apply(await this._hass.callWS({ type: "music_alarm/group_save", group, members }));
        this._toast(t.saved);
        this._closeGroup();
      } catch (e) { err.textContent = e.message || String(e); err.hidden = false; }
    };
    root.getElementById("g-save").onclick = save;
    root.querySelector(".dialog").addEventListener("keydown", (e) => {
      if (e.key === "Escape") this._closeGroup();
      if (e.key === "Enter" && e.target.tagName === "INPUT" && e.target.type !== "checkbox") save();
    });
  }

  async _maSearch(useCache) {
    const t = this.t, a = this._edit;
    const box = this.shadowRoot.getElementById("ma-results");
    if (!box) return;
    if (!(useCache && this._maItems && this._maItemsFor === this._maQuery)) {
      box.innerHTML = `<div class="hint" style="padding:10px">…</div>`;
      try {
        const r = await this._hass.callWS({ type: "music_alarm/ma_search", query: this._maQuery });
        if (!r.available) { box.innerHTML = `<div class="hint" style="padding:10px">${esc(t.maOff)}</div>`; return; }
        this._maItems = r.items; this._maItemsFor = this._maQuery;
      } catch (e) { box.innerHTML = `<div class="error" style="padding:10px">${esc(e.message || e)}</div>`; return; }
    }
    const head = this.shadowRoot.getElementById("ma-head");
    if (head) head.textContent = this._maQuery ? "" : t.maLibrary;
    box.innerHTML = this._maItems.length ? this._maItems.map((x, i) => `<div class="maitem ${x.uri === a.media ? "sel" : ""}" data-i="${i}">
        <div class="cover" ${x.image ? `style="background-image:url('${esc(x.image)}')"` : ""}></div>
        <div><div>${esc(x.name)}</div><small>${esc(t.types[x.type] || x.type)}${x.subtitle ? " · " + esc(x.subtitle) : ""}</small></div></div>`).join("")
      : `<div class="hint" style="padding:10px">${esc(t.maNone)}</div>`;
    box.querySelectorAll(".maitem").forEach((el) => (el.onclick = () => {
      const x = this._maItems[+el.dataset.i];
      this._collect();
      a.media = x.uri; a.media_label = x.name;
      this._renderDialog();
    }));
  }

  async _save() {
    this._collect();
    const a = this._edit, t = this.t;
    const err = this.shadowRoot.getElementById("err");
    const fail = (m) => { err.textContent = m; err.hidden = false; };
    if (!a.name) return fail(t.needName);
    if (!a.players.length) return fail(t.needSpeaker);
    try {
      const s = await this._hass.callWS({ type: "music_alarm/save", alarm: a });
      this._apply(s);
      this._toast(t.saved);
      this._close();
    } catch (e) {
      fail(e.message || String(e));
    }
  }
}

const STYLE = `
  :host { display: block; background: var(--primary-background-color); min-height: 100vh; color: var(--primary-text-color);
          font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
  button { font: inherit; cursor: pointer; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color);
           color: var(--primary-text-color); padding: 7px 14px; display: inline-flex; align-items: center; gap: 6px; }
  button:hover { border-color: var(--primary-color); }
  button.primary { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  button.danger { color: var(--error-color, #db4437); }
  button.icon { border: 0; background: none; padding: 6px; color: inherit; }
  button.link { border: 0; background: none; padding: 2px 4px; color: var(--primary-color); }
  input, select { font: inherit; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color);
                  border-radius: 8px; padding: 8px 10px; width: 100%; box-sizing: border-box; }
  input:focus, select:focus { outline: none; border-color: var(--primary-color); }
  input[type=checkbox] { width: 18px; height: 18px; accent-color: var(--primary-color); margin: 0; flex: none; }
  input[type=range] { accent-color: var(--primary-color); padding: 0; border: 0; background: none; }
  .toolbar { display: flex; align-items: center; gap: 12px; height: 56px; padding: 0 16px; background: var(--app-header-background-color, var(--primary-color));
             color: var(--app-header-text-color, #fff); position: sticky; top: 0; z-index: 2; }
  .toolbar .title { flex: 1; font-size: 20px; }
  .toolbar button.primary { background: rgba(255,255,255,.18); border-color: transparent; color: inherit; }
  .content { max-width: 920px; margin: 0 auto; padding: 16px; }
  .summary { display: flex; gap: 12px; align-items: center; background: var(--card-background-color); border-radius: 12px; padding: 12px 16px; margin-bottom: 16px;
             box-shadow: var(--ha-card-box-shadow, none); color: var(--primary-color); }
  .summary > div { color: var(--primary-text-color); }
  .list { display: flex; flex-direction: column; gap: 8px; }
  .card { background: var(--card-background-color); border-radius: 12px; padding: 8px 14px; box-shadow: var(--ha-card-box-shadow, none);
          border: 1px solid var(--divider-color); display: flex; flex-direction: row; align-items: center; flex-wrap: wrap; column-gap: 16px; row-gap: 6px; }
  .card.disabled { opacity: .6; }
  .time { font-size: 26px; font-weight: 300; letter-spacing: -1px; font-variant-numeric: tabular-nums; line-height: 1.1; }
  .info { flex: 1 1 160px; min-width: 0; }
  .name { font-weight: 500; font-size: 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .muted, small { color: var(--secondary-text-color); font-size: 13px; }
  .next { font-size: 13px; text-align: right; white-space: nowrap; }
  .reason { font-size: 13px; color: var(--warning-color, #f4b400); flex-basis: 100%; }
  .actions { display: flex; flex-wrap: wrap; gap: 6px; }
  .actions button { padding: 5px 10px; font-size: 13px; }
  .badge { font-size: 11px; padding: 1px 8px; border-radius: 10px; background: var(--secondary-background-color); color: var(--secondary-text-color); white-space: nowrap; }
  .badge.ring { background: var(--error-color, #db4437); color: #fff; }
  .badge.warn { background: var(--warning-color, #f4b400); color: #000; }
  .badge.ok { background: var(--success-color, #43a047); color: #fff; }
  .rule { font-size: 12px; }
  .calcheck { display: flex; flex-direction: column; border: 1px solid var(--divider-color); border-radius: 8px; }
  .calrow { display: grid; grid-template-columns: 90px 1fr auto; gap: 10px; align-items: center; padding: 8px 10px; border-bottom: 1px solid var(--divider-color); font-size: 14px; }
  .calrow:last-child { border-bottom: 0; }
  .calrow .hit { color: var(--primary-color); font-weight: 600; }
  .warnbox { font-size: 13px; padding: 8px 10px; border-radius: 8px; background: color-mix(in srgb, var(--warning-color, #f4b400) 18%, transparent); }
  .warntext { color: var(--warning-color, #f4b400); }
  .ib { padding: 6px; border-radius: 50%; border-color: transparent; background: none; color: var(--secondary-text-color); }
  .ib:hover { color: var(--primary-color); border-color: transparent; background: var(--secondary-background-color); }
  .ib.on { color: var(--warning-color, #f4b400); background: color-mix(in srgb, var(--warning-color, #f4b400) 16%, transparent); }
  .ib.del:hover, .ib.del.armed { color: var(--error-color, #db4437); }
  .ib.del.armed { background: color-mix(in srgb, var(--error-color, #db4437) 16%, transparent); }
  .actions .ib { padding: 6px; }
  .fold svg { transition: transform .15s; transform: rotate(90deg); }
  .group.closed .fold svg { transform: rotate(0deg); }
  .ghead [data-gact="fold"] { cursor: pointer; }
  .group.closed { margin-bottom: 2px; }
  .group { display: flex; flex-direction: column; gap: 8px; margin-bottom: 10px; }
  .ghead { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 4px 2px 0; color: var(--primary-color); }
  .ghead .gname { font-weight: 600; font-size: 16px; color: var(--primary-text-color); }
  .ghead .muted { font-size: 13px; }
  .ghead button { padding: 4px 10px; font-size: 13px; }
  .gbody { display: flex; flex-direction: column; gap: 8px; padding-left: 12px; border-left: 3px solid color-mix(in srgb, var(--primary-color) 45%, transparent); }
  .group.off .gbody { border-left-color: var(--divider-color); }
  .group.plain .gbody { border-left-color: transparent; padding-left: 0; }
  .grid2.even { grid-template-columns: 1fr 1fr; }
  .volrow { align-items: end; }
  .empty { text-align: center; color: var(--secondary-text-color); padding: 48px 16px; border: 1px dashed var(--divider-color); border-radius: 12px; }
  .error { color: var(--error-color, #db4437); margin: 8px 0; }
  .switch { position: relative; width: 42px; height: 24px; flex: none; }
  .switch input { opacity: 0; width: 0; height: 0; position: absolute; }
  .switch span { position: absolute; inset: 0; background: var(--disabled-color, #bdbdbd); border-radius: 12px; transition: .2s; cursor: pointer; }
  .switch span::before { content: ""; position: absolute; width: 18px; height: 18px; left: 3px; top: 3px; background: #fff; border-radius: 50%; transition: .2s; }
  .switch input:checked + span { background: var(--primary-color); }
  .switch input:checked + span::before { transform: translateX(18px); }

  .backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.5); z-index: 10; display: flex; align-items: center; justify-content: center; padding: 16px; }
  .dialog { background: var(--card-background-color); border-radius: 16px; width: min(640px, 100%); max-height: calc(100vh - 32px); overflow: auto;
            padding: 20px 22px; box-sizing: border-box; box-shadow: 0 10px 40px rgba(0,0,0,.4); }
  .dialog h2 { margin: 0 0 14px; font-weight: 500; font-size: 20px; }
  .field { display: flex; flex-direction: column; gap: 6px; margin-bottom: 14px; }
  .field > span { font-size: 13px; color: var(--secondary-text-color); font-weight: 500; }
  .grid2 { display: grid; grid-template-columns: 1fr 160px; gap: 12px; }
  .grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
  .days { display: flex; gap: 6px; flex-wrap: wrap; }
  .chip { border-radius: 18px; padding: 6px 12px; min-width: 46px; justify-content: center; }
  .chip.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .quick { display: flex; gap: 6px; }
  .hint { font-size: 12px; color: var(--secondary-text-color); }
  .filterrow { display: flex; gap: 10px; align-items: center; }
  .filterrow input { flex: 1; }
  .check { display: inline-flex; align-items: center; gap: 8px; font-size: 14px; white-space: nowrap; cursor: pointer; }
  .pick { max-height: 190px; overflow: auto; border: 1px solid var(--divider-color); border-radius: 8px; }
  .pick.small { max-height: 150px; }
  .opt { display: grid; grid-template-columns: 22px 1fr; column-gap: 8px; padding: 7px 10px; border-bottom: 1px solid var(--divider-color); cursor: pointer; align-items: center; }
  .opt:last-child { border-bottom: 0; }
  .opt small { grid-column: 2; font-size: 11px; }
  .opt:hover { background: var(--secondary-background-color); }
  .sounds { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 6px; max-height: 220px; overflow: auto; }
  .sound { display: flex; align-items: center; gap: 4px; border: 1px solid var(--divider-color); border-radius: 8px; padding: 2px 8px 2px 2px; cursor: pointer; font-size: 14px; }
  .sound:hover { border-color: var(--primary-color); }
  .sound.sel { border-color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 14%, transparent); font-weight: 500; }
  .sound.playing .pv { color: var(--primary-color); }
  .more { margin: 0 0 12px; font-weight: 500; }
  .tabs { display: flex; gap: 6px; }
  .tab { border-radius: 18px; padding: 5px 14px; }
  .tab.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .selected { display: flex; align-items: center; gap: 6px; font-size: 14px; }
  .pick.ma { max-height: 240px; }
  .maitem { display: grid; grid-template-columns: 40px 1fr; gap: 10px; align-items: center; padding: 6px 10px; border-bottom: 1px solid var(--divider-color); cursor: pointer; }
  .maitem:last-child { border-bottom: 0; }
  .maitem:hover { background: var(--secondary-background-color); }
  .maitem.sel { background: color-mix(in srgb, var(--primary-color) 14%, transparent); }
  .maitem .cover { width: 40px; height: 40px; border-radius: 6px; background: var(--secondary-background-color) center/cover; }
  details summary { cursor: pointer; }
  [hidden] { display: none !important; }
  .enabled { margin: 4px 0 10px; }
  .footer { display: flex; gap: 8px; align-items: center; margin-top: 8px; }
  .spacer { flex: 1; }
  .toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%) translateY(80px); background: var(--primary-text-color); color: var(--primary-background-color);
           padding: 10px 18px; border-radius: 8px; transition: transform .25s; z-index: 20; }
  .toast.show { transform: translateX(-50%) translateY(0); }
  @media (max-width: 600px) {
    .content { padding: 12px; }
    .list { grid-template-columns: 1fr; }
    .grid2 { grid-template-columns: 1fr 120px; }
    .grid3, .grid2.even { grid-template-columns: 1fr; }
    .toolbar button.primary { padding: 7px 10px; font-size: 13px; }
    .backdrop { padding: 0; align-items: flex-end; }
    .dialog { border-radius: 16px 16px 0 0; max-height: 92vh; padding: 18px 16px calc(16px + env(safe-area-inset-bottom)); }
    .toolbar button.primary span { display: none; }
  }
`;

customElements.define("music-alarm-panel", MusicAlarmPanel);
