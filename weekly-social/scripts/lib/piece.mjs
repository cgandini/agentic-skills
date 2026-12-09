// piece.json and brand.json: reading, locating and writing them.
// State lives in the files. Writes are atomic (temp file, then rename), so a
// crash never leaves half a file.

import fs from 'node:fs';
import path from 'node:path';
import { CliError } from './cli.mjs';
import { workspaceDir } from './env.mjs';

export const STATUSES = ['draft', 'qa-failed', 'qa-passed', 'approved', 'rejected', 'queued', 'scheduled', 'published', 'failed', 'cancelled'];
export const FORMATS = ['reel', 'carousel', 'static', 'linkedin-text', 'linkedin-pdf', 'story'];
export const GOALS = ['reach', 'saves', 'sends', 'comments', 'dms'];
export const TIERS = ['A', 'B'];

/**
 * Writes `text` to `file` through a temp file and a rename. Refuses if `file` is a
 * symlink (a planted link must not redirect the write). The temp file is created
 * with `wx`, so it never follows a link either.
 */
export function writeFileAtomic(file, text) {
  try {
    if (fs.lstatSync(file).isSymbolicLink()) throw new CliError(`refusing to write through a symlink: ${file}`, 1);
  } catch (e) {
    if (e instanceof CliError) throw e;
    if (e.code !== 'ENOENT') throw e;
  }
  const tmp = `${file}.tmp-${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  const fd = fs.openSync(tmp, 'wx');
  try {
    fs.writeFileSync(fd, text);
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
  fs.renameSync(tmp, file);
}

export function writeJsonAtomic(file, value) {
  writeFileAtomic(file, `${JSON.stringify(value, null, 2)}\n`);
}

export function readJson(file, what = 'file') {
  let text;
  try {
    text = fs.readFileSync(file, 'utf8');
  } catch {
    throw new CliError(`cannot read ${what}: ${file}`, 1);
  }
  try {
    return JSON.parse(text);
  } catch (e) {
    throw new CliError(`${what} is not valid JSON: ${file} (${e.message})`, 1);
  }
}

/** --brands-dir, else $WEEKLY_SOCIAL_HOME/brands. There is no default to guess: the
 *  workspace is whatever folder the person chose for their social media work. */
export function resolveBrandsDir({ opt, env }) {
  if (opt) return path.resolve(opt);
  const home = workspaceDir(env);
  if (!home) {
    // Runs before any config is read, so the person gets both languages on one line.
    throw new CliError('WEEKLY_SOCIAL_HOME no está definido: tiene que apuntar a tu carpeta de trabajo (la que tiene config.json y brands/). Ejemplo: WEEKLY_SOCIAL_HOME=~/mis-marcas / WEEKLY_SOCIAL_HOME is not set: it must point to your workspace folder (the one with config.json and brands/). Example: WEEKLY_SOCIAL_HOME=~/my-brands', 1);
  }
  return path.join(path.resolve(home), 'brands');
}

export const SLUG_RE = /^[a-z0-9-]+$/;

export function loadBrand(brandsDir, slug) {
  if (typeof slug !== 'string' || !SLUG_RE.test(slug)) throw new CliError(`brand slug "${slug}" is not valid (lowercase letters, digits and hyphens only)`, 1);
  const file = path.join(brandsDir, slug, 'brand.json');
  if (!fs.existsSync(file)) throw new CliError(`no brand.json for "${slug}" at ${file}`, 1);
  return readJson(file, 'brand.json');
}

/**
 * Every pieces/<brand>/<id>/piece.json under a week dir, sorted by path.
 * A piece that does not parse is returned with `error` instead of throwing, so
 * one bad file does not hide the rest.
 */
export function listPieces(weekDir) {
  const root = path.join(weekDir, 'pieces');
  const out = [];
  // lstat, so a symlink never counts as a folder or a file here, and a
  // dangling entry is skipped instead of throwing.
  const kind = (p) => {
    try {
      const st = fs.lstatSync(p);
      return st.isSymbolicLink() ? 'link' : st.isDirectory() ? 'dir' : st.isFile() ? 'file' : 'other';
    } catch {
      return 'none';
    }
  };
  if (kind(root) !== 'dir') return out;
  for (const brand of fs.readdirSync(root).sort()) {
    if (brand.startsWith('_') || brand.startsWith('.')) continue;
    const brandDir = path.join(root, brand);
    if (kind(brandDir) !== 'dir') continue;
    for (const id of fs.readdirSync(brandDir).sort()) {
      if (id.startsWith('_') || id.startsWith('.')) continue; // _work and friends are never pieces
      const dir = path.join(brandDir, id);
      const file = path.join(dir, 'piece.json');
      if (kind(dir) !== 'dir' || kind(file) !== 'file') continue;
      const entry = { brand, folder: id, dir, file, piece: null, error: null };
      try {
        const parsed = JSON.parse(fs.readFileSync(file, 'utf8'));
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) entry.error = 'piece.json must contain an object';
        else entry.piece = parsed;
      } catch (e) {
        entry.error = `piece.json is not valid JSON (${e.message})`;
      }
      out.push(entry);
    }
  }
  return out;
}

/**
 * Re-reads piece.json, applies `change(piece)`, writes it back atomically.
 * If `change` returns false nothing is written and null is returned.
 */
export function updatePiece(file, change) {
  const piece = readJson(file, 'piece.json');
  if (change(piece) === false) return null;
  writeJsonAtomic(file, piece);
  return piece;
}

function postizOf(piece) {
  piece.postiz = piece.postiz && typeof piece.postiz === 'object' ? piece.postiz : {};
  piece.postiz.post_ids = piece.postiz.post_ids && typeof piece.postiz.post_ids === 'object' ? piece.postiz.post_ids : {};
  return piece.postiz;
}

/** Written BEFORE a create is sent. If the process dies mid-request, this is what remembers it. */
export function recordIntent(file, channel, intent) {
  return updatePiece(file, (piece) => {
    const z = postizOf(piece);
    z.intent = { ...(z.intent || {}), [channel]: intent };
  });
}

export function clearIntent(file, channel) {
  return updatePiece(file, (piece) => {
    const z = postizOf(piece);
    if (!z.intent || !(channel in z.intent)) return false;
    delete z.intent[channel];
    if (!Object.keys(z.intent).length) delete z.intent;
  });
}

/** Records one channel's Postiz post id and the content hash it was created from, and clears its intent. */
export function recordPostId(file, channel, postId, { hash, state } = {}) {
  return updatePiece(file, (piece) => {
    const z = postizOf(piece);
    z.post_ids = { ...z.post_ids, [channel]: postId };
    if (hash) z.content_hashes = { ...(z.content_hashes || {}), [channel]: hash };
    if (z.intent && channel in z.intent) delete z.intent[channel];
    if (z.intent && !Object.keys(z.intent).length) delete z.intent;
    if (state) z.state = state;
  });
}

/**
 * After a confirmed delete: forgets the channel's post id and content hash, records
 * `postiz.cancelled.<channel>`, and, once no post id and no intent are left, moves the
 * piece to `cancelled`. Leaves approved_at and approval_note alone.
 */
export function recordCancelled(file, channel, { postId, at, reason }) {
  return updatePiece(file, (piece) => {
    const z = postizOf(piece);
    if (z.post_ids[channel] !== postId) return false; // changed since it was read
    delete z.post_ids[channel];
    if (z.content_hashes && typeof z.content_hashes === 'object') delete z.content_hashes[channel];
    z.cancelled = { ...(z.cancelled && typeof z.cancelled === 'object' ? z.cancelled : {}), [channel]: { post_id: postId, at, reason } };
    const intents = z.intent && typeof z.intent === 'object' ? Object.keys(z.intent) : [];
    if (!Object.keys(z.post_ids).length && !intents.length) {
      piece.status = 'cancelled';
      z.state = 'cancelled';
    }
  });
}
