// Text checks for qa.mjs. Spanish copy shows up both with accents ("garantía")
// and without ("garantia"), so every comparison folds accents and case first.

/** Lowercase, accents removed. "Garantía" and "GARANTIA" both become "garantia". */
export function fold(s) {
  return String(s).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
}

const HASHTAG_RE = /#[\p{L}\p{N}_]+/gu;
const URL_RE = /\bhttps?:\/\/\S+|\bwww\.\S+/giu;

export function hashtags(text) {
  return String(text).match(HASHTAG_RE) || [];
}

/** Words that are not hashtags. */
export function wordCount(text) {
  const plain = String(text).replace(HASHTAG_RE, ' ');
  return (plain.match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) || []).length;
}

export function hasUrl(text) {
  return new RegExp(URL_RE.source, 'iu').test(String(text));
}

export function emojiCount(text) {
  const s = String(text);
  return (s.match(/\p{Emoji_Presentation}|\p{Extended_Pictographic}️/gu) || []).length;
}

/**
 * Forbidden terms found in the text (whole words or phrases, case and accent insensitive).
 * `terms` is brand.json `forbidden_terms`: literal strings only. Anything that is not an array
 * of strings matches nothing here; qa-checks reports it as a brand error.
 */
export function forbiddenHits(text, terms) {
  const hay = fold(text);
  const hits = [];
  for (const term of Array.isArray(terms) ? terms : []) {
    if (typeof term !== 'string') continue;
    const t = fold(term).trim();
    if (!t) continue;
    const re = new RegExp(`(?<![\\p{L}\\p{N}])${t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{N}])`, 'u');
    if (re.test(hay)) hits.push(term);
  }
  return hits;
}

/**
 * Structures that read as machine-written Spanish.
 * `fail`: "no solo ... sino", the em dash. `warn`: a three-item comma series.
 */
export function aiStructures(text) {
  const fail = [];
  const warn = [];
  const folded = fold(text);
  if (/\bno (?:solo|solamente)\b[^.!?\n]{0,200}?\bsino\b/u.test(folded)) fail.push('"no solo ... sino" structure');
  if (text.includes('—')) fail.push('em dash');
  const item = '[^\\s,;:.!?]+(?: [^\\s,;:.!?]+){0,2}';
  const withConjunction = new RegExp(`(?<![,\\p{L}])${item}, ${item},? (?:y|e|o|u) ${item}`, 'u');
  const commasOnly = new RegExp(`(?<![,\\p{L}])${item}, ${item}, ${item}(?=[.!?]|$)`, 'mu');
  if (withConjunction.test(folded) || commasOnly.test(folded)) warn.push('three-item comma series');
  return { fail, warn };
}

/** First `n` words, folded and stripped of punctuation, hashtags and emoji. */
export function opening(text, n = 8) {
  const words = fold(String(text).replace(HASHTAG_RE, ' ')).match(/[\p{L}\p{N}]+/gu) || [];
  return words.slice(0, n);
}

/** True when two openings are the same or share most of their words. */
export function similarOpenings(a, b) {
  if (a.length < 4 || b.length < 4) return false;
  if (a.join(' ') === b.join(' ')) return true;
  const sa = new Set(a);
  const sb = new Set(b);
  const shared = [...sa].filter((w) => sb.has(w)).length;
  return shared / new Set([...sa, ...sb]).size >= 0.75;
}
