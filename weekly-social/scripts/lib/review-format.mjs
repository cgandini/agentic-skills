// Words, dates and times for review.html. Pure functions: no file or network access
// except readReviewSettings, which reads <workspace>/config.json.
// Every date shown to the owner goes through Intl.DateTimeFormat with the owner's
// time zone; there is no manual offset arithmetic here.

import fs from 'node:fs';
import path from 'node:path';

export const DEFAULT_LANG = 'es';
export const DEFAULT_TIME_ZONE = 'America/Argentina/Buenos_Aires';

const LOCALES = { es: 'es-AR', en: 'en-US' };

const FORMATS = {
  es: { reel: 'Reel', carousel: 'Carrusel', static: 'Post', story: 'Historia', video: 'Video', 'linkedin-text': 'Post de texto', 'linkedin-pdf': 'Documento PDF' },
  en: { reel: 'Reel', carousel: 'Carousel', static: 'Post', story: 'Story', video: 'Video', 'linkedin-text': 'Text post', 'linkedin-pdf': 'PDF document' },
};

const CHANNELS = { instagram: 'Instagram', facebook: 'Facebook', linkedin: 'LinkedIn', 'linkedin-page': 'LinkedIn', youtube: 'YouTube', tiktok: 'TikTok', threads: 'Threads', x: 'X', twitter: 'X', pinterest: 'Pinterest', bluesky: 'Bluesky' };

const STATUSES = {
  es: { draft: 'Borrador', 'qa-failed': 'No pasó el control', 'qa-passed': 'Lista para aprobar', approved: 'Aprobada', rejected: 'Rechazada', queued: 'En cola', scheduled: 'Programada', published: 'Publicada', failed: 'Falló al publicar', cancelled: 'Cancelada' },
  en: { draft: 'Draft', 'qa-failed': 'Failed the check', 'qa-passed': 'Ready to approve', approved: 'Approved', rejected: 'Rejected', queued: 'Queued', scheduled: 'Scheduled', published: 'Published', failed: 'Failed to publish', cancelled: 'Cancelled' },
};

// Color family of each status pill (CSS classes s-<tone>).
const STATUS_TONE = { draft: 'grey', 'qa-failed': 'red', 'qa-passed': 'blue', approved: 'green', rejected: 'grey', queued: 'blue', scheduled: 'green', published: 'green', failed: 'red', cancelled: 'grey' };

const GOALS = {
  es: { reach: 'Alcance', saves: 'Guardados', sends: 'Envíos', comments: 'Comentarios', dms: 'Mensajes directos' },
  en: { reach: 'Reach', saves: 'Saves', sends: 'Sends', comments: 'Comments', dms: 'Direct messages' },
};

export const LABELS = {
  es: {
    title: (n) => `Revisión de la semana ${n}`,
    titleRaw: (w) => `Revisión de ${w}`,
    range: (a, b) => `${a} al ${b}`,
    pieces: (n) => `${n} ${n === 1 ? 'pieza' : 'piezas'}`,
    posts: (n) => `${n} ${n === 1 ? 'post' : 'posts'}`,
    stories: (n) => `${n} ${n === 1 ? 'historia' : 'historias'}`,
    and: 'y',
    withProblems: (n) => `${n} con problemas`,
    allPass: 'todas pasan el control',
    brandProblems: (n) => `${n} ${n === 1 ? 'problema general de la marca' : 'problemas generales de la marca'}`,
    timesIn: (zone, offset) => `Horarios en ${zone} (${offset}).`,
    generated: (when) => `Generada el ${when}.`,
    at: 'a las',
    agenda: 'Agenda',
    today: 'hoy',
    tomorrow: 'mañana',
    todayTitle: 'Hoy',
    tomorrowTitle: 'Mañana',
    noDate: 'Sin fecha',
    noDateTitle: 'Sin fecha de publicación',
    inItsZone: (time, offset) => `(${time} en su zona, ${offset})`,
    tierA: 'Revisar con cuidado',
    qaOk: 'Control OK',
    qaProblems: (n) => `Tiene problemas (${n})`,
    warnings: (n) => `${n} ${n === 1 ? 'aviso' : 'avisos'}`,
    problem: 'Problema:',
    warning: 'Aviso:',
    goal: 'Objetivo',
    pillar: 'Pilar',
    hypothesis: 'Hipótesis',
    realFact: 'Dato real',
    details: 'Objetivo, pilar, hipótesis y dato real',
    copyFor: (ch) => `Texto para ${ch}`,
    firstComment: (ch) => `Primer comentario en ${ch}`,
    emptyText: '(sin texto)',
    destination: 'Destino (cuenta y id de Postiz)',
    account: 'cuenta',
    postizId: 'id de Postiz',
    none: 'ninguno',
    notInBrand: 'no está en brand.json',
    handleNotChecked: 'cuenta no verificada contra Postiz',
    brandRules: (n) => `Reglas de la marca: lo prohibido (${n})`,
    checkedTerms: 'Palabras que se revisan solas (forbidden_terms):',
    mediaNotShown: 'Archivo no mostrado:',
    cannotShow: 'No se puede mostrar:',
    storyChip: 'Historia',
    piecesInBrand: (n) => `${n} ${n === 1 ? 'pieza' : 'piezas'}`,
  },
  en: {
    title: (n) => `Week ${n} review`,
    titleRaw: (w) => `Review of ${w}`,
    range: (a, b) => `${a} to ${b}`,
    pieces: (n) => `${n} ${n === 1 ? 'piece' : 'pieces'}`,
    posts: (n) => `${n} ${n === 1 ? 'post' : 'posts'}`,
    stories: (n) => `${n} ${n === 1 ? 'story' : 'stories'}`,
    and: 'and',
    withProblems: (n) => `${n} with problems`,
    allPass: 'all pass the check',
    brandProblems: (n) => `${n} brand-level ${n === 1 ? 'problem' : 'problems'}`,
    timesIn: (zone, offset) => `Times in ${zone} (${offset}).`,
    generated: (when) => `Generated on ${when}.`,
    at: 'at',
    agenda: 'Schedule',
    today: 'today',
    tomorrow: 'tomorrow',
    todayTitle: 'Today',
    tomorrowTitle: 'Tomorrow',
    noDate: 'No date',
    noDateTitle: 'No publishing date',
    inItsZone: (time, offset) => `(${time} in its zone, ${offset})`,
    tierA: 'Review carefully',
    qaOk: 'Check OK',
    qaProblems: (n) => `Has problems (${n})`,
    warnings: (n) => `${n} ${n === 1 ? 'warning' : 'warnings'}`,
    problem: 'Problem:',
    warning: 'Warning:',
    goal: 'Goal',
    pillar: 'Pillar',
    hypothesis: 'Hypothesis',
    realFact: 'Real fact',
    details: 'Goal, pillar, hypothesis and real fact',
    copyFor: (ch) => `Text for ${ch}`,
    firstComment: (ch) => `First comment on ${ch}`,
    emptyText: '(no text)',
    destination: 'Destination (account and Postiz id)',
    account: 'account',
    postizId: 'Postiz id',
    none: 'none',
    notInBrand: 'not in brand.json',
    handleNotChecked: 'account not checked against Postiz',
    brandRules: (n) => `Brand rules: forbidden (${n})`,
    checkedTerms: 'Machine-checked terms (forbidden_terms):',
    mediaNotShown: 'File not shown:',
    cannotShow: 'Cannot be shown:',
    storyChip: 'Story',
    piecesInBrand: (n) => `${n} ${n === 1 ? 'piece' : 'pieces'}`,
  },
};

/** "es-AR", "es" -> es; any other language -> en; missing -> es (same rule as the brand-pack templates). */
export function normalizeLang(value) {
  if (typeof value !== 'string' || !value.trim()) return DEFAULT_LANG;
  return value.trim().toLowerCase().startsWith('es') ? 'es' : 'en';
}

export function isValidTimeZone(tz) {
  if (typeof tz !== 'string' || !tz) return false;
  try {
    new Intl.DateTimeFormat('en-US', { timeZone: tz });
    return true;
  } catch {
    return false;
  }
}

/**
 * `{ lang, timeZone }` from <workspace>/config.json (`language`, `timezone`).
 * A missing or unreadable file, or a bad value, falls back to the defaults with a
 * one-line notice through `warn`; the review page is never blocked by it.
 */
export function readReviewSettings(workspace, warn = () => {}) {
  const settings = { lang: DEFAULT_LANG, timeZone: DEFAULT_TIME_ZONE };
  if (!workspace) return settings;
  const file = path.join(path.resolve(workspace), 'config.json');
  if (!fs.existsSync(file)) return settings;
  let cfg;
  try {
    cfg = JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) {
    warn(`config.json could not be read (${e.message}); review.html uses ${DEFAULT_LANG} and ${DEFAULT_TIME_ZONE}`);
    return settings;
  }
  if (!cfg || typeof cfg !== 'object') return settings;
  settings.lang = normalizeLang(cfg.language);
  if (cfg.timezone !== undefined && cfg.timezone !== null) {
    if (isValidTimeZone(cfg.timezone)) settings.timeZone = cfg.timezone;
    else warn(`config.json timezone "${cfg.timezone}" is not a valid time zone; review.html uses ${DEFAULT_TIME_ZONE}`);
  }
  return settings;
}

const cap = (s) => (s ? s.charAt(0).toLocaleUpperCase() + s.slice(1) : s);
const stripDot = (s) => String(s).replace(/\.$/, '');

function parts(date, lang, timeZone, options) {
  const out = {};
  for (const p of new Intl.DateTimeFormat(LOCALES[lang], { timeZone, ...options }).formatToParts(date)) out[p.type] = p.value;
  return out;
}

/** Calendar day in the time zone, as "YYYY-MM-DD" (a sort and grouping key). */
export function dayKey(date, timeZone) {
  const p = {};
  for (const x of new Intl.DateTimeFormat('en-US', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(date)) p[x.type] = x.value;
  return `${p.year}-${p.month}-${p.day}`;
}

function nextDayKey(key) {
  const [y, m, d] = key.split('-').map(Number);
  const next = new Date(Date.UTC(y, m - 1, d + 1));
  return `${next.getUTCFullYear()}-${String(next.getUTCMonth() + 1).padStart(2, '0')}-${String(next.getUTCDate()).padStart(2, '0')}`;
}

/** "today", "tomorrow" or null, comparing calendar days in the owner's time zone. */
export function relativeDay(date, now, timeZone) {
  if (!date || !now) return null;
  const today = dayKey(now, timeZone);
  const key = dayKey(date, timeZone);
  if (key === today) return 'today';
  if (key === nextDayKey(today)) return 'tomorrow';
  return null;
}

export function formatTime(date, lang, timeZone) {
  const p = parts(date, lang, timeZone, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  return `${p.hour}:${p.minute}`;
}

/** "Lunes 14" / "Monday 14". */
export function formatWeekdayDay(date, lang, timeZone) {
  const p = parts(date, lang, timeZone, { weekday: 'long', day: 'numeric' });
  return `${cap(p.weekday)} ${p.day}`;
}

/** "Lun 14" / "Mon 14". */
export function formatShortDay(date, lang, timeZone) {
  const p = parts(date, lang, timeZone, { weekday: 'short', day: 'numeric' });
  return `${cap(stripDot(p.weekday))} ${p.day}`;
}

/** Day heading: "Lunes 14 de diciembre" / "Monday, December 14". */
export function formatDayHeading(date, lang, timeZone) {
  const p = parts(date, lang, timeZone, { weekday: 'long', day: 'numeric', month: 'long' });
  return lang === 'es' ? `${cap(p.weekday)} ${p.day} de ${p.month}` : `${cap(p.weekday)}, ${cap(p.month)} ${p.day}`;
}

/** "14 de diciembre" / "December 14", with the year when `withYear`. */
function formatDayMonth(date, lang, timeZone, withYear = false) {
  const p = parts(date, lang, timeZone, { day: 'numeric', month: 'long', year: 'numeric' });
  if (lang === 'es') return `${p.day} de ${p.month}${withYear ? ` de ${p.year}` : ''}`;
  return `${cap(p.month)} ${p.day}${withYear ? `, ${p.year}` : ''}`;
}

/** Range of the week's dates: "14 al 20 de diciembre", "28 de diciembre al 3 de enero". */
export function formatRange(first, last, lang, timeZone) {
  const L = LABELS[lang];
  const a = parts(first, lang, timeZone, { day: 'numeric', month: 'long', year: 'numeric' });
  const b = parts(last, lang, timeZone, { day: 'numeric', month: 'long', year: 'numeric' });
  if (dayKey(first, timeZone) === dayKey(last, timeZone)) return formatDayMonth(first, lang, timeZone);
  const sameYear = a.year === b.year;
  if (sameYear && a.month === b.month) return lang === 'es' ? L.range(a.day, `${b.day} de ${b.month}`) : L.range(`${cap(a.month)} ${a.day}`, b.day);
  return L.range(formatDayMonth(first, lang, timeZone, !sameYear), formatDayMonth(last, lang, timeZone, !sameYear));
}

/** "miércoles 9 de diciembre a las 14:30" (when the sheet was made). */
export function formatGenerated(date, lang, timeZone) {
  return `${formatDayHeading(date, lang, timeZone).replace(/^./, (c) => (lang === 'es' ? c.toLocaleLowerCase() : c))} ${LABELS[lang].at} ${formatTime(date, lang, timeZone)}`;
}

/** Offset written in an ISO string, in minutes east of UTC, or null. */
export function writtenOffsetMinutes(iso) {
  const m = /(Z|([+-])(\d{2}):(\d{2}))$/.exec(String(iso));
  if (!m) return null;
  if (m[1] === 'Z') return 0;
  return (m[2] === '-' ? -1 : 1) * (Number(m[3]) * 60 + Number(m[4]));
}

/** Offset of the time zone at that instant, in minutes, read from Intl ("GMT-03:00"). */
export function zoneOffsetMinutes(date, timeZone) {
  const name = new Intl.DateTimeFormat('en-US', { timeZone, timeZoneName: 'longOffset' }).formatToParts(date).find((p) => p.type === 'timeZoneName')?.value || 'GMT';
  const m = /GMT([+-])(\d{2}):(\d{2})/.exec(name);
  if (!m) return 0;
  return (m[1] === '-' ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3]));
}

/** "UTC−5", "UTC+5:30", "UTC". Uses the real minus sign. */
export function offsetLabel(minutes) {
  if (!minutes) return 'UTC';
  const sign = minutes < 0 ? '−' : '+';
  const abs = Math.abs(minutes);
  const h = Math.floor(abs / 60);
  const mm = abs % 60;
  return `UTC${sign}${h}${mm ? `:${String(mm).padStart(2, '0')}` : ''}`;
}

/** Long name of the owner's zone: "hora estándar de Argentina" / "Argentina Standard Time". */
export function zoneName(date, lang, timeZone) {
  return new Intl.DateTimeFormat(LOCALES[lang], { timeZone, timeZoneName: 'longGeneric' }).formatToParts(date).find((p) => p.type === 'timeZoneName')?.value || timeZone;
}

/**
 * Everything the card title needs for one publish_at. `date` is the parsed instant.
 * `note` is set when the string was written with an offset other than the owner's.
 */
export function describeSlot(iso, date, { lang, timeZone, now }) {
  const L = LABELS[lang];
  if (!date) return { date: null, key: null, rel: null, title: L.noDateTitle, short: L.noDate, time: '', note: '' };
  const rel = relativeDay(date, now, timeZone);
  const day = formatWeekdayDay(date, lang, timeZone);
  const time = formatTime(date, lang, timeZone);
  const lowerDay = lang === 'es' ? day.charAt(0).toLocaleLowerCase() + day.slice(1) : day;
  let title = `${day} · ${time}`;
  if (rel === 'today') title = `${L.todayTitle}, ${lowerDay} · ${time}`;
  if (rel === 'tomorrow') title = `${L.tomorrowTitle}, ${lowerDay} · ${time}`;
  let note = '';
  const written = writtenOffsetMinutes(iso);
  if (written !== null && written !== zoneOffsetMinutes(date, timeZone)) {
    const m = /T(\d{2}):(\d{2})/.exec(String(iso));
    if (m) note = L.inItsZone(`${m[1]}:${m[2]}`, offsetLabel(written));
  }
  return { date, key: dayKey(date, timeZone), rel, title, short: formatShortDay(date, lang, timeZone), time, note };
}

export function formatWord(format, lang) {
  return Object.hasOwn(FORMATS[lang], format) ? FORMATS[lang][format] : String(format ?? '');
}

export function channelName(ch) {
  const key = String(ch ?? '');
  if (Object.hasOwn(CHANNELS, key.toLowerCase())) return CHANNELS[key.toLowerCase()];
  return key ? key.charAt(0).toLocaleUpperCase() + key.slice(1) : key;
}

/** "Instagram y Facebook" / "Instagram and Facebook". */
export function channelList(channels, lang, type = 'conjunction') {
  const names = (Array.isArray(channels) ? channels : channels ? [channels] : []).map(channelName);
  if (type === 'comma') return names.join(', ');
  return new Intl.ListFormat(LOCALES[lang], { type: 'conjunction' }).format(names);
}

export function statusWord(status, lang) {
  return Object.hasOwn(STATUSES[lang], status) ? STATUSES[lang][status] : String(status ?? '');
}

export function statusTone(status) {
  return Object.hasOwn(STATUS_TONE, status) ? STATUS_TONE[status] : 'grey';
}

export function goalWord(goal, lang) {
  return Object.hasOwn(GOALS[lang], goal) ? GOALS[lang][goal] : String(goal ?? '');
}
