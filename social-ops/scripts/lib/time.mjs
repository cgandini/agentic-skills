// Instants and calendar dates. publish_at carries an offset, so everything
// that compares times compares Date instants, never strings.

const ISO_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/;

/** Parses an ISO date-time WITH an explicit offset. Returns a Date, or null. */
export function parseInstant(value) {
  if (typeof value !== 'string') return null;
  const m = ISO_RE.exec(value);
  if (!m) return null;
  const [, y, mo, d, h, mi, s] = m.map((x, i) => (i >= 1 && i <= 6 && x !== undefined ? Number(x) : x));
  if (mo < 1 || mo > 12 || h > 23 || mi > 59 || (s !== undefined && s > 59)) return null;
  // Date.UTC rolls 31 Feb into March; reject that instead of accepting it.
  const probe = new Date(Date.UTC(y, mo - 1, d));
  if (probe.getUTCMonth() !== mo - 1 || probe.getUTCDate() !== d) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
}

/** Calendar date written in the string itself (its own offset): `{y, m, d}`. */
export function localDateParts(value) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value));
  return m ? { y: Number(m[1]), m: Number(m[2]), d: Number(m[3]) } : null;
}

const DAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];

/** Weekday ("mon".."sun") of the date as written in the string. */
export function localWeekday(value) {
  const p = localDateParts(value);
  return p ? DAYS[new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay()] : null;
}

/** ISO week label "YYYY-Www" of the date as written in the string. */
export function isoWeekLabel(value) {
  const p = localDateParts(value);
  if (!p) return null;
  const date = new Date(Date.UTC(p.y, p.m - 1, p.d));
  const dayNum = date.getUTCDay() || 7; // Mon=1..Sun=7
  date.setUTCDate(date.getUTCDate() + 4 - dayNum); // Thursday of this week
  const year = date.getUTCFullYear();
  const week = Math.ceil(((date - Date.UTC(year, 0, 1)) / 86400000 + 1) / 7);
  return `${year}-W${String(week).padStart(2, '0')}`;
}

/** Date-only strings count as UTC. With `endOfDay`, a date-only value means the end of that day. */
export function parseLooseDate(value, { endOfDay = false } = {}) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const base = parseInstant(`${value}T00:00:00Z`);
    if (!base) return null;
    return endOfDay ? new Date(base.getTime() + 86400000 - 1) : base;
  }
  return parseInstant(value);
}
