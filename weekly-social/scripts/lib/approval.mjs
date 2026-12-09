// A content hash over the piece AND its destination (copy, time, channels, any
// media byte, which account a channel points at). It is not an approval: the
// owner's "ok" in the chat is (status approved). postiz.mjs uses it to tie each
// Postiz post and create intent to the exact content it was made from.
//
// Media is read ONCE into memory: the same bytes are hashed and later uploaded,
// so a file swapped on disk in between cannot change what gets published.

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { CliError } from './cli.mjs';
import { resolveMedia } from './media.mjs';

export const MAX_MEDIA_BYTES = 500 * 1024 * 1024; // all media of one piece together
export const SHORT_HASH_LENGTH = 12;

const sha256 = (buf) => crypto.createHash('sha256').update(buf).digest('hex');

function canonical(v) {
  if (Array.isArray(v)) return v.map(canonical);
  if (v && typeof v === 'object') return Object.fromEntries(Object.keys(v).sort().map((k) => [k, canonical(v[k])]));
  return v;
}

function readRegularFile(abs, rel) {
  // O_NOFOLLOW: if the path became a symlink after resolveMedia looked, opening it fails.
  let fd;
  try {
    fd = fs.openSync(abs, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
  } catch {
    throw new CliError(`media file cannot be opened (symlink or missing): ${rel}`, 1);
  }
  try {
    const st = fs.fstatSync(fd);
    if (!st.isFile()) throw new CliError(`media is not a regular file: ${rel}`, 1);
    return { size: st.size, bytes: () => fs.readFileSync(fd), close: () => fs.closeSync(fd) };
  } catch (e) {
    fs.closeSync(fd);
    throw e;
  }
}

/** Reads every media file of the piece once. Returns [{ path, name, bytes }]. Throws CliError(1). */
export function loadMediaBytes(pieceFile, piece) {
  const dir = path.dirname(path.resolve(pieceFile));
  const out = [];
  let total = 0;
  for (const rel of Array.isArray(piece.media) ? piece.media : []) {
    const r = resolveMedia(dir, rel);
    if (!r.ok) throw new CliError(r.error, 1);
    const file = readRegularFile(r.abs, rel);
    // Size is checked on the open file before its bytes are read into memory.
    total += file.size;
    if (total > MAX_MEDIA_BYTES) {
      file.close();
      throw new CliError(`the media of this piece is over ${MAX_MEDIA_BYTES / 1048576} MB in total`, 1);
    }
    out.push({ path: rel, name: path.basename(rel), bytes: file.bytes() });
    file.close();
  }
  return out;
}

/**
 * The destination of each channel, from brand.json: [channel, integration id, account handle,
 * handle_check]. handle_check is true unless brand.json sets it to false, so switching the
 * destination check off after approval invalidates the approval.
 */
export function destinations(piece, brand) {
  const channels = [...(Array.isArray(piece.channels) ? piece.channels : [])].sort();
  const known = brand && brand.channels && typeof brand.channels === 'object' ? brand.channels : {};
  return channels.map((ch) => {
    const e = Object.hasOwn(known, ch) ? known[ch] : null;
    return [ch, e ? e.postiz_integration_id ?? null : null, e ? e.handle ?? null : null, !(e && e.handle_check === false)];
  });
}

/**
 * sha256 over brand, id, format, destinations, copy, first_comment, publish_at,
 * channels and the sha256 of every media file's bytes.
 */
export function hashContent({ piece, brand, media }) {
  const doc = canonical({
    brand: piece.brand,
    id: piece.id,
    format: piece.format,
    destinations: destinations(piece, brand),
    copy: piece.copy || {},
    first_comment: piece.first_comment || {},
    publish_at: piece.publish_at,
    channels: [...(Array.isArray(piece.channels) ? piece.channels : [])].sort(),
    media: media.map((m) => ({ path: m.path, sha256: sha256(m.bytes) })),
  });
  return sha256(JSON.stringify(doc));
}

export function contentHash(pieceFile, piece, brand) {
  return hashContent({ piece, brand, media: loadMediaBytes(pieceFile, piece) });
}

export const shortHash = (hash) => hash.slice(0, SHORT_HASH_LENGTH);
