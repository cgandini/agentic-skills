// Media inspection for qa.mjs: PNG size from the IHDR header, mp4 size and
// duration through ffprobe (optional).

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

// The only file types that are ever uploaded, with the MIME type sent.
export const MIME = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.mp4': 'video/mp4',
  '.mov': 'video/quicktime',
  '.pdf': 'application/pdf',
};

/**
 * Resolves one `media` entry of a piece to a real file inside the piece folder.
 * Returns `{ ok: true, abs }` or `{ ok: false, error }`. Refuses absolute paths,
 * `..` escapes, symlinks (the file itself or any folder on the way) and types
 * that are not in MIME. A file literally named `..cover.png` is fine.
 */
export function resolveMedia(dir, rel) {
  const bad = (error) => ({ ok: false, error });
  if (typeof rel !== 'string' || !rel) return bad('media entry is not a path');
  if (path.isAbsolute(rel)) return bad(`media path must be relative to the piece folder: ${rel}`);
  const abs = path.resolve(dir, rel);
  const lexical = path.relative(dir, abs);
  if (!lexical || lexical === '..' || lexical.startsWith(`..${path.sep}`) || path.isAbsolute(lexical)) {
    return bad(`media path must stay inside the piece folder: ${rel}`);
  }
  let st;
  try {
    st = fs.lstatSync(abs);
  } catch {
    return bad(`media file not found: ${rel}`);
  }
  if (st.isSymbolicLink()) return bad(`media must not be a symlink: ${rel}`);
  if (!st.isFile()) return bad(`media file not found: ${rel}`);
  const realDir = fs.realpathSync(dir);
  const real = fs.realpathSync(abs);
  if (!real.startsWith(realDir + path.sep)) return bad(`media path must stay inside the piece folder: ${rel}`);
  const ext = path.extname(rel).toLowerCase();
  if (!Object.hasOwn(MIME, ext)) return bad(`media type not allowed (${ext || 'no extension'}): ${rel}`);
  return { ok: true, abs };
}

const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

/** Reads width and height from the PNG IHDR chunk. Returns null if it is not a PNG. */
export function pngSize(file) {
  const fd = fs.openSync(file, 'r');
  try {
    const buf = Buffer.alloc(24);
    const read = fs.readSync(fd, buf, 0, 24, 0);
    if (read < 24 || !buf.subarray(0, 8).equals(PNG_SIGNATURE) || buf.toString('latin1', 12, 16) !== 'IHDR') return null;
    return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
  } finally {
    fs.closeSync(fd);
  }
}

let ffprobeChecked = null;
export function hasFfprobe() {
  if (ffprobeChecked === null) {
    ffprobeChecked = spawnSync('ffprobe', ['-version'], { stdio: 'ignore' }).status === 0;
  }
  return ffprobeChecked;
}

/** `{ duration, width, height }` through ffprobe, or null when ffprobe is missing or fails. */
export function probeVideo(file) {
  if (!hasFfprobe()) return null;
  const r = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height:format=duration', '-of', 'json', file], { encoding: 'utf8' });
  if (r.status !== 0) return null;
  try {
    const j = JSON.parse(r.stdout);
    const s = (j.streams && j.streams[0]) || {};
    const duration = Number(j.format && j.format.duration);
    return { duration: Number.isFinite(duration) ? duration : null, width: s.width ?? null, height: s.height ?? null };
  } catch {
    return null;
  }
}
