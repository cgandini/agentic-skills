// The checks behind qa.mjs. Pure: reads files, writes nothing, so
// contact-sheet.mjs can show the same result without touching any piece.

import fs from 'node:fs';
import path from 'node:path';
import { FORMATS, GOALS, STATUSES, TIERS, listPieces, loadBrand } from './piece.mjs';

// Pieces that will not go out: they do not count toward cadence, slots or recent openings.
const INACTIVE = new Set(['rejected', 'cancelled']);
import { isoWeekLabel, localWeekday, parseInstant } from './time.mjs';
import { aiStructures, emojiCount, forbiddenHits, hasUrl, hashtags, opening, similarOpenings, wordCount } from './text.mjs';
import { hasFfprobe, pngSize, probeVideo, resolveMedia } from './media.mjs';

export const IG_WORDS_WARN = 60;
export const IG_WORDS_FAIL = 90;
export const LINKEDIN_MIN_CHARS = 1000;
export const LINKEDIN_MAX_CHARS = 2000;
export const MAX_VIDEO_BYTES = 500 * 1024 * 1024;
const IG_RATIO_MIN = 0.8; // 4:5
const IG_RATIO_MAX = 1.91;
export const STORY_MAX_SECONDS = 60;
export const CAROUSEL_VIDEO_MIN_SECONDS = 3;
export const CAROUSEL_VIDEO_MAX_SECONDS = 60;
export const CAROUSEL_VIDEO_MAX_ITEMS = 10;
const STORY_RATIO = 1080 / 1920; // 9:16
const STORY_RATIO_TOLERANCE = 0.01;
const isStoryRatio = (w, h) => Math.abs(w / h - STORY_RATIO) <= STORY_RATIO_TOLERANCE;
const HISTORY = 5;
const WEEK_RE = /^\d{4}-W\d{2}$/;

// Which channels each format can go to.
export const FORMAT_CHANNELS = {
  reel: ['instagram', 'facebook', 'youtube', 'linkedin'],
  carousel: ['instagram', 'facebook', 'linkedin'],
  static: ['instagram', 'facebook', 'linkedin'],
  'linkedin-text': ['linkedin'],
  'linkedin-pdf': ['linkedin'],
  story: ['instagram'],
};

const IMAGE_EXT = new Set(['.png', '.jpg', '.jpeg', '.webp']);

function isText(v) {
  return typeof v === 'string' && v.trim() !== '';
}

function mediaChecks({ piece, dir, brand, fail, warn, probe, ffprobeAvailable }) {
  const list = piece.media;
  const format = piece.format;
  if (format !== 'linkedin-text' && list.length === 0) fail('no media listed');
  const wantOne = Object.hasOwn({ reel: 1, static: 1, 'linkedin-pdf': 1 }, format) ? { reel: '.mp4', static: 'image', 'linkedin-pdf': '.pdf' }[format] : undefined;
  if (format === 'story' && list.length > 1) fail(`story takes exactly one media file, found ${list.length}`);
  if (wantOne && list.length > 1) fail(`${format} takes exactly one media file, found ${list.length}`);
  // A carousel with any .mp4 slide is a video carousel: Instagram only, up to 10 slides, every slide 4:5.
  const videoCarousel = format === 'carousel' && list.some((r) => typeof r === 'string' && path.extname(r).toLowerCase() === '.mp4');
  if (videoCarousel) {
    const channels = Array.isArray(piece.channels) ? piece.channels : [];
    if (channels.length !== 1 || channels[0] !== 'instagram') fail('video slides only go to Instagram; make a separate image carousel for facebook/linkedin');
    if (list.length < 2 || list.length > CAROUSEL_VIDEO_MAX_ITEMS) fail(`a carousel with video slides needs 2 to ${CAROUSEL_VIDEO_MAX_ITEMS} items, found ${list.length}`);
  } else if (format === 'carousel' && list.length && (list.length < 2 || list.length > 20)) fail(`carousel needs 2 to 20 images, found ${list.length}`);

  const sizes = [];
  for (const rel of list) {
    if (typeof rel !== 'string' || !rel) {
      fail('media entry is not a path');
      continue;
    }
    const resolved = resolveMedia(dir, rel);
    if (!resolved.ok) {
      fail(resolved.error);
      continue;
    }
    const abs = resolved.abs;
    const ext = path.extname(rel).toLowerCase();
    const kind = IMAGE_EXT.has(ext) ? 'image' : ext;
    if (wantOne && wantOne !== kind) fail(`${format} needs ${wantOne === 'image' ? 'an image' : wantOne}, got ${rel}`);
    if (format === 'story' && kind !== '.mp4' && kind !== 'image') fail(`story needs an .mp4 or an image, got ${rel}`);
    if (format === 'carousel' && kind !== 'image' && !(videoCarousel && kind === '.mp4')) fail(`carousel media must be images${videoCarousel ? ' or .mp4' : ''}, got ${rel}`);

    if (ext === '.png') {
      const size = pngSize(abs);
      if (!size) fail(`${rel} is not a valid PNG`);
      else {
        sizes.push(size);
        if (format === 'story') {
          if (!isStoryRatio(size.width, size.height)) fail(`${rel} is ${size.width}x${size.height}; a story needs 9:16 (1080x1920)`);
        } else if (videoCarousel) {
          if (Math.abs(size.width / size.height - 0.8) > 0.005) fail(`${rel} is ${size.width}x${size.height}; every slide of a video carousel needs 4:5 (1080x1350)`);
        } else if (piece.channels.includes('instagram')) {
          const ratio = size.width / size.height;
          if (ratio < IG_RATIO_MIN || ratio > IG_RATIO_MAX) fail(`${rel} is ${size.width}x${size.height}; Instagram needs a ratio between 4:5 and 1.91:1`);
        }
        if (size.width < 1080) warn(`${rel} is ${size.width}px wide, under 1080`);
      }
    } else if (kind === 'image') {
      warn(`${rel}: dimensions are only checked for PNG`);
    } else if (ext === '.mp4') {
      const bytes = fs.statSync(abs).size;
      if (bytes > MAX_VIDEO_BYTES) fail(`${rel} is ${Math.round(bytes / 1048576)} MB, over ${MAX_VIDEO_BYTES / 1048576} MB`);
      if (!ffprobeAvailable) {
        warn(`${rel}: ffprobe is not installed, duration and dimensions not checked`);
        continue;
      }
      const info = probe(abs);
      if (!info) {
        warn(`${rel}: ffprobe could not read the video`);
        continue;
      }
      if (format === 'story') {
        if (info.duration !== null && info.duration > STORY_MAX_SECONDS) fail(`${rel} lasts ${info.duration.toFixed(1)} s, over the ${STORY_MAX_SECONDS} s story maximum`);
        if (info.width && info.height) {
          if (!isStoryRatio(info.width, info.height)) fail(`${rel} is ${info.width}x${info.height}; a story needs 9:16 (1080x1920)`);
          else if (info.width !== 1080 || info.height !== 1920) warn(`${rel} is ${info.width}x${info.height}, a story is 1080x1920`);
        }
        continue;
      }
      if (videoCarousel) {
        if (info.duration !== null && (info.duration < CAROUSEL_VIDEO_MIN_SECONDS || info.duration > CAROUSEL_VIDEO_MAX_SECONDS)) {
          fail(`${rel} lasts ${info.duration.toFixed(1)} s; a carousel video slide needs ${CAROUSEL_VIDEO_MIN_SECONDS} to ${CAROUSEL_VIDEO_MAX_SECONDS} s`);
        }
        if (info.width && info.height && (info.width !== 1080 || info.height !== 1350)) fail(`${rel} is ${info.width}x${info.height}; every slide of a video carousel needs 4:5 (1080x1350)`);
        continue;
      }
      const spec = format === 'reel' ? brand.reel : null;
      if (spec && info.duration !== null) {
        if (Number.isFinite(spec.min_seconds) && info.duration < spec.min_seconds) fail(`${rel} lasts ${info.duration.toFixed(1)} s, under the ${spec.min_seconds} s minimum`);
        if (Number.isFinite(spec.max_seconds) && info.duration > spec.max_seconds) fail(`${rel} lasts ${info.duration.toFixed(1)} s, over the ${spec.max_seconds} s maximum`);
      }
      if (spec && Number.isFinite(spec.width) && Number.isFinite(spec.height) && info.width && (info.width !== spec.width || info.height !== spec.height)) {
        fail(`${rel} is ${info.width}x${info.height}, the brand reel format is ${spec.width}x${spec.height}`);
      }
    }
  }
  if (format === 'carousel' && sizes.length > 1 && sizes.some((s) => s.width !== sizes[0].width || s.height !== sizes[0].height)) {
    warn('carousel images do not all have the same dimensions');
  }
}

function checkPiece({ entry, brand, weekLabel, history, now, probe, ffprobeAvailable }) {
  const errors = [];
  const warnings = [];
  const fail = (m) => errors.push(m);
  const warn = (m) => warnings.push(m);
  const piece = entry.piece;

  if (entry.error) {
    fail(entry.error);
    return { errors, warnings };
  }

  // schema
  if (!isText(piece.id)) fail('id is missing');
  else if (piece.id !== entry.folder) fail(`id "${piece.id}" does not match its folder "${entry.folder}"`);
  if (piece.brand !== entry.brand) fail(`brand "${piece.brand}" does not match its folder "${entry.brand}"`);
  if (!FORMATS.includes(piece.format)) fail(`format must be one of ${FORMATS.join(', ')}`);
  if (!GOALS.includes(piece.goal)) fail(`goal must be one of ${GOALS.join(', ')}`);
  if (!TIERS.includes(piece.risk_tier)) fail('risk_tier must be A or B');
  if (!STATUSES.includes(piece.status)) fail(`status "${piece.status}" is not a known status`);
  if (!Array.isArray(piece.channels) || !piece.channels.length) fail('channels must be a non-empty list');
  if (!piece.copy || typeof piece.copy !== 'object' || Array.isArray(piece.copy)) fail('copy must be an object');
  if (!Array.isArray(piece.media)) fail('media must be a list');
  if (!piece.postiz || typeof piece.postiz !== 'object' || !piece.postiz.post_ids || typeof piece.postiz.post_ids !== 'object') fail('postiz.post_ids must be an object');
  if (typeof piece.pillar !== 'string' || !piece.pillar.trim()) warn('pillar is empty');
  if (typeof piece.hypothesis !== 'string' || !piece.hypothesis.trim()) warn('hypothesis is empty');
  if (!isText(piece.real_fact)) fail('real_fact is empty');
  if (errors.length && (!Array.isArray(piece.channels) || !piece.copy || !Array.isArray(piece.media))) return { errors, warnings };

  const channels = piece.channels;
  const copy = piece.copy;

  // format fits channel, channel is usable
  for (const ch of channels) {
    if (Object.hasOwn(FORMAT_CHANNELS, piece.format) && !FORMAT_CHANNELS[piece.format].includes(ch)) fail(`format ${piece.format} does not fit channel ${ch}`);
    const c = brand.channels && Object.hasOwn(brand.channels, ch) ? brand.channels[ch] : null;
    if (!c) fail(`channel ${ch} is not in brand.json`);
    else if (c.status !== 'connected') fail(`channel ${ch} is "${c.status}" in brand.json, not connected`);
    if (piece.format === 'story') {
      // Instagram does not show a caption on a story: an empty copy is fine, a filled one is not published.
      if (Object.hasOwn(copy, ch) && isText(copy[ch])) warn(`copy.${ch} is a story caption; Instagram does not show it, it is not published`);
    } else if (!Object.hasOwn(copy, ch) || !isText(copy[ch])) fail(`copy.${ch} is empty`);
  }
  for (const ch of Object.keys(copy)) if (!channels.includes(ch)) warn(`copy.${ch} is not used: ${ch} is not in channels`);

  // length, links, hashtags, emoji
  for (const ch of channels) {
    const text = Object.hasOwn(copy, ch) ? copy[ch] : null;
    if (!isText(text)) continue;
    if (ch === 'instagram' && piece.format !== 'story') {
      const words = wordCount(text);
      if (words > IG_WORDS_FAIL) fail(`Instagram caption has ${words} words, over ${IG_WORDS_FAIL}`);
      else if (words > IG_WORDS_WARN) warn(`Instagram caption has ${words} words, over ${IG_WORDS_WARN}`);
    }
    if (ch === 'linkedin') {
      if (piece.format === 'linkedin-text') {
        const chars = Array.from(text).length;
        if (chars < LINKEDIN_MIN_CHARS || chars > LINKEDIN_MAX_CHARS) warn(`LinkedIn text has ${chars} characters, outside ${LINKEDIN_MIN_CHARS}-${LINKEDIN_MAX_CHARS}`);
      }
      if (hasUrl(text)) warn('LinkedIn body contains a link');
    }
    const policy = brand.hashtags && Object.hasOwn(brand.hashtags, ch) ? brand.hashtags[ch] : null;
    if (policy) {
      const n = hashtags(text).length;
      if (Number.isFinite(policy.min) && n < policy.min) fail(`${ch} has ${n} hashtags, needs at least ${policy.min}`);
      if (Number.isFinite(policy.max) && n > policy.max) fail(`${ch} has ${n} hashtags, allowed at most ${policy.max}`);
    }
    const emojis = emojiCount(text);
    if (brand.emoji_policy === 'none' && emojis > 0) fail(`${ch} copy has ${emojis} emoji; this brand uses none`);
    else if ((brand.emoji_policy === 'light' || brand.emoji_policy === 'minimal') && emojis > 3) fail(`${ch} copy has ${emojis} emoji, over 3`);
  }

  // forbidden terms and machine-sounding structures, across all text of the piece
  if (brand.forbidden_terms !== undefined && (!Array.isArray(brand.forbidden_terms) || brand.forbidden_terms.some((t) => typeof t !== 'string' || !t.trim()))) {
    fail('brand.json forbidden_terms must be an array of non-empty strings; the forbidden check cannot run');
  }
  const texts = [...channels.map((ch) => [`copy.${ch}`, copy[ch]]), ...Object.entries(piece.first_comment || {}).map(([ch, t]) => [`first_comment.${ch}`, t])];
  for (const [where, text] of texts) {
    if (!isText(text)) continue;
    // Only the machine list is checked here; `forbidden` is prose for the human and agent review.
    const hits = forbiddenHits(text, brand.forbidden_terms);
    if (hits.length) fail(`${where} uses forbidden: ${hits.join(', ')}`);
    const ai = aiStructures(text);
    for (const m of ai.fail) fail(`${where}: ${m}`);
    for (const m of ai.warn) warn(`${where}: ${m}`);
  }
  for (const [ch, text] of Object.entries(piece.first_comment || {})) {
    if (isText(text) && ch !== 'linkedin') warn(`first_comment.${ch} cannot be sent through Postiz (only linkedin is); it must be posted by hand`);
  }

  // opening too close to the brand's last pieces
  for (const ch of channels) {
    if (!isText(copy[ch])) continue;
    const mine = opening(copy[ch]);
    const twin = history.find((h) => h.piece.copy && isText(h.piece.copy[ch]) && similarOpenings(mine, opening(h.piece.copy[ch])));
    if (twin) fail(`${ch} opening is too similar to ${twin.piece.id}: "${mine.join(' ')}"`);
  }

  // publish_at
  const at = parseInstant(piece.publish_at);
  if (!at) fail('publish_at must be an ISO date-time with an offset, e.g. 2026-11-09T12:30:00-03:00');
  else {
    if (WEEK_RE.test(weekLabel) && isoWeekLabel(piece.publish_at) !== weekLabel) fail(`publish_at ${piece.publish_at} is in ${isoWeekLabel(piece.publish_at)}, not ${weekLabel}`);
    const days = brand.cadence && brand.cadence.days;
    if (Array.isArray(days) && days.length && !days.includes(localWeekday(piece.publish_at))) warn(`publish_at falls on ${localWeekday(piece.publish_at)}, outside the brand days (${days.join(', ')})`);
    if (['draft', 'qa-failed', 'qa-passed', 'approved'].includes(piece.status) && at.getTime() <= now.getTime()) warn('publish_at is already in the past');
  }

  mediaChecks({ piece, dir: entry.dir, brand, fail, warn, probe, ffprobeAvailable });

  return { errors, warnings };
}

/**
 * Checks every piece of a week. Returns
 * `{ week, brands: {slug: {notes: [..], pieces: [..]}}, pieces: [..], ok }`
 * where each piece is `{ entry, brand, status, errors, warnings }`.
 */
export function runChecks({ weekDir, brandsDir, now, probe = probeVideo, ffprobeAvailable = hasFfprobe() }) {
  const week = path.basename(path.resolve(weekDir));
  const entries = listPieces(weekDir);
  const byBrand = new Map();
  for (const e of entries) {
    if (!byBrand.has(e.brand)) byBrand.set(e.brand, []);
    byBrand.get(e.brand).push(e);
  }

  const results = [];
  const brands = {};
  for (const [slug, list] of byBrand) {
    const notes = { errors: [], warnings: [] };
    let brand;
    try {
      brand = loadBrand(brandsDir, slug);
    } catch (e) {
      notes.errors.push(e.message);
      for (const entry of list) results.push({ entry, brand: slug, status: entry.piece && entry.piece.status, errors: ['no brand.json to check against'], warnings: [] });
      brands[slug] = { notes, brand: null, pieces: results.filter((r) => r.brand === slug) };
      continue;
    }
    if (brand.status && brand.status !== 'active') notes.warnings.push(`brand status is "${brand.status}"`);
    if (brand.forbidden_terms === undefined) {
      notes.warnings.push('brand.json has no forbidden_terms, so no forbidden word is machine-checked (`forbidden` is prose and is not checked); add literal terms to forbidden_terms');
    }

    // Earlier pieces of this brand: previous week dirs plus earlier ones this week.
    const past = [];
    const weeksRoot = path.dirname(path.resolve(weekDir));
    if (fs.existsSync(weeksRoot)) {
      for (const w of fs.readdirSync(weeksRoot)) {
        if (WEEK_RE.test(w) && w < week) past.push(...listPieces(path.join(weeksRoot, w)).filter((x) => x.brand === slug && x.piece));
      }
    }
    const atOf = (x) => (parseInstant(x.piece.publish_at) || new Date(0)).getTime();
    const live = list.filter((e) => e.piece && !INACTIVE.has(e.piece.status));

    const posts = live.filter((e) => parseInstant(e.piece.publish_at));
    const slots = new Map();
    for (const e of posts) {
      const k = parseInstant(e.piece.publish_at).getTime();
      slots.set(k, [...(slots.get(k) || []), e.piece.id]);
    }

    // cadence.reserved_slots (default 1) are slots left empty for a timely piece.
    // cadence.stories_per_week (optional): stories are counted on their own and left out of posts_per_week.
    // Without it, every piece counts toward posts_per_week, as before.
    const storyTarget = brand.cadence && brand.cadence.stories_per_week;
    const splitStories = Number.isFinite(storyTarget);
    const feed = splitStories ? live.filter((e) => e.piece.format !== 'story') : live;
    const target = brand.cadence && brand.cadence.posts_per_week;
    if (Number.isFinite(target)) {
      const reserved = Number.isInteger(brand.cadence.reserved_slots) && brand.cadence.reserved_slots >= 0 ? brand.cadence.reserved_slots : 1;
      const min = Math.max(0, target - reserved);
      if (feed.length < min || feed.length > target) {
        notes.errors.push(`${feed.length} ${splitStories ? 'feed pieces' : 'pieces'} this week, cadence allows ${min === target ? target : `${min} to ${target}`} (${target} per week, ${reserved} reserved)`);
      }
    }
    if (splitStories) {
      const n = live.length - feed.length;
      if (n > storyTarget) notes.errors.push(`${n} stories this week, cadence allows at most ${storyTarget}`);
      else if (n < storyTarget) notes.warnings.push(`${n} stories this week, cadence asks for ${storyTarget}`);
    }

    for (const entry of list) {
      const earlierThisWeek = entry.piece ? live.filter((o) => o !== entry && atOf(o) < atOf(entry)) : [];
      const history = [...past, ...earlierThisWeek]
        .filter((h) => !INACTIVE.has(h.piece.status))
        .sort((a, b) => atOf(a) - atOf(b))
        .slice(-HISTORY);
      let r;
      try {
        r = checkPiece({ entry, brand, weekLabel: week, history, now, probe, ffprobeAvailable });
      } catch (e) {
        // One malformed piece must not take the whole run down.
        r = { errors: [`could not be checked: ${e.message}`], warnings: [] };
      }
      if (entry.piece && !INACTIVE.has(entry.piece.status)) {
        const at = parseInstant(entry.piece.publish_at);
        const same = at ? slots.get(at.getTime()) || [] : [];
        if (same.length > 1) r.errors.push(`same slot as ${same.filter((id) => id !== entry.piece.id).join(', ')} (${entry.piece.publish_at})`);
      }
      results.push({ entry, brand: slug, status: entry.piece && entry.piece.status, ...r });
    }
    brands[slug] = { notes, brand, pieces: results.filter((x) => x.brand === slug) };
  }

  const ok = results.every((r) => r.errors.length === 0) && Object.values(brands).every((b) => b.notes.errors.length === 0);
  return { week, brands, pieces: results, ok };
}
