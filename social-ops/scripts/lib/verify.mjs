// verify <week-dir>: for every piece that should be in Postiz, fetch the post
// and decide from its STATE. An HTTP 200 on create never counts as success.
//   PUBLISHED                         -> published
//   ERROR                             -> failed
//   QUEUE, 15+ minutes past publish_at -> late (not failed: Postiz may still send it; rechecked every run)
//   QUEUE before that                 -> pending (piece stays scheduled)
//   DRAFT, or a state we do not know  -> late (needs a person; rechecked every run)
//   ERROR                             -> failed
//   not in a complete list            -> failed; in a list that may be truncated -> unverified
//   list call failed / wrong integration or time -> unverified; unreadable piece.json -> failed
// A `cancelled` piece is not looked at, and a channel recorded in postiz.cancelled (cancel ran on
// it) is listed as "cancelled", not checked, and does not count against the piece.
// "failed", "late" and "unverified" all make verify exit 1. Only failed changes a piece's status.
//
// Each piece that is not settled is handled under its .publish.lock (the same lock publish uses, with
// the same rules for dead pids): the piece is re-read once the lock is held. A piece locked by a live
// run is "skipped", which is not an error and does not change the exit code.

import path from 'node:path';
import { CliError, redact } from './cli.mjs';
import { parseInstant } from './time.mjs';
import { listPieces, loadBrand, readJson, updatePiece, writeJsonAtomic } from './piece.mjs';
import { LockBusyError, acquireLock } from './lock.mjs';
import { PostizError } from './postiz-client.mjs';

export const STALE_QUEUE_MS = 15 * 60_000;
const DAY_MS = 86_400_000;
const WATCHED = new Set(['scheduled', 'queued']);
const SETTLED = new Set(['published', 'failed']);

export function judgePost(post, publishAt, now, { truncated = false, integrationId = null } = {}) {
  if (!post) {
    if (truncated) return { result: 'unverified', state: 'NOT_FOUND', detail: 'not in the list, but the list looks truncated, so it may exist' };
    return { result: 'failed', state: 'NOT_FOUND', detail: 'Postiz does not list this post near publish_at' };
  }
  // The id must point at this piece's post: same channel account, same time.
  if (integrationId && post.integration && post.integration.id !== integrationId) {
    return { result: 'unverified', state: 'MISMATCH', detail: `the post belongs to integration ${post.integration.id}, not ${integrationId}` };
  }
  if (Math.abs(Date.parse(post.publishDate) - publishAt.getTime()) > 60_000) {
    return { result: 'unverified', state: 'MISMATCH', detail: `the post is stored for ${post.publishDate}, not for publish_at` };
  }
  if (post.state === 'PUBLISHED') {
    return { result: 'published', state: 'PUBLISHED', detail: post.releaseURL ? '' : 'published but Postiz has no release URL', release_url: post.releaseURL || null };
  }
  if (post.state === 'ERROR') return { result: 'failed', state: 'ERROR', detail: post.error || 'Postiz reports an error' };
  if (post.state === 'QUEUE') {
    if (now.getTime() > publishAt.getTime() + STALE_QUEUE_MS) {
      return { result: 'late', state: 'QUEUE', detail: 'still queued more than 15 minutes after publish_at' };
    }
    return { result: 'pending', state: 'QUEUE', detail: '' };
  }
  if (post.state === 'DRAFT') return { result: 'late', state: 'DRAFT', detail: 'is a draft in Postiz, not scheduled; it will not publish' };
  return { result: 'late', state: String(post.state), detail: 'unknown state' };
}

export async function verifyWeek({ weekDir, client, now, secrets = [], brandsDir = null }) {
  const entries = [];
  const all = listPieces(weekDir);
  const unreadable = all.filter((p) => !p.piece);
  const pieces = all.filter((p) => p.piece && (WATCHED.has(p.piece.status) || SETTLED.has(p.piece.status) || (p.piece.postiz && p.piece.postiz.state === 'partial')));
  if (!pieces.length && !unreadable.length) throw new CliError(`${weekDir}: no scheduled, published or failed pieces to verify`, 1);

  for (const u of unreadable) {
    entries.push({ piece_id: u.folder, brand: u.brand, channel: null, post_id: null, publish_at: null, postiz_state: 'UNREADABLE', result: 'failed', detail: u.error, checked: true });
  }

  // One list call per distinct UTC day of publish_at, with a day of margin each side.
  const cache = new Map();
  const postsAround = (publishAt) => {
    const day = Math.floor(publishAt.getTime() / DAY_MS);
    if (!cache.has(day)) {
      cache.set(day, client.listPosts(new Date((day - 1) * DAY_MS), new Date((day + 2) * DAY_MS)).then((v) => ({ ok: true, ...v }), (e) => {
        if (!(e instanceof PostizError)) throw e;
        return { ok: false, error: e.message };
      }));
    }
    return cache.get(day);
  };

  const brandCache = new Map();
  const brandOf = (slug) => {
    if (!brandCache.has(slug)) {
      let b = null;
      try { b = brandsDir ? loadBrand(brandsDir, slug) : null; } catch { b = null; }
      brandCache.set(slug, b);
    }
    return brandCache.get(slug);
  };
  const expectedIntegration = (slug, channel) => {
    const b = brandOf(slug);
    const c = b && b.channels && Object.hasOwn(b.channels, channel) ? b.channels[channel] : null;
    return c && typeof c.postiz_integration_id === 'string' ? c.postiz_integration_id : null;
  };

  const warnings = [];
  const settledEntries = (brand, file, piece) => {
    const ids = (piece.postiz && piece.postiz.post_ids) || {};
    for (const channel of Array.isArray(piece.channels) ? piece.channels : []) {
      entries.push({ piece_id: piece.id, brand, publish_at: piece.publish_at, channel, post_id: ids[channel] || null, postiz_state: piece.postiz && piece.postiz.state, result: piece.status, detail: 'not re-checked', checked: false });
    }
  };

  for (const { brand, file, piece: first } of pieces) {
    if (SETTLED.has(first.status)) {
      settledEntries(brand, file, first);
      continue;
    }

    let release;
    try {
      release = acquireLock(path.join(path.dirname(file), '.publish.lock'));
    } catch (e) {
      if (!(e instanceof LockBusyError)) throw e;
      for (const channel of Array.isArray(first.channels) ? first.channels : [null]) {
        entries.push({ piece_id: first.id, brand, publish_at: first.publish_at, channel, post_id: null, postiz_state: 'LOCKED', result: 'skipped', detail: `skipped, not checked: ${e.message}`, checked: false });
      }
      continue;
    }
    try {
      // Re-read with the lock held: a publish that just finished may have changed the piece.
      let piece;
      try {
        piece = readJson(file, 'piece.json');
      } catch (e) {
        if (!(e instanceof CliError)) throw e;
        entries.push({ piece_id: first.id, brand, channel: null, post_id: null, publish_at: null, postiz_state: 'UNREADABLE', result: 'failed', detail: e.message, checked: true });
        continue;
      }
      if (SETTLED.has(piece.status)) {
        settledEntries(brand, file, piece);
        continue;
      }
      if (!WATCHED.has(piece.status) && !(piece.postiz && piece.postiz.state === 'partial')) {
        entries.push({ piece_id: piece.id, brand, publish_at: piece.publish_at, channel: null, post_id: null, postiz_state: 'CHANGED', result: 'skipped', detail: `status is now "${piece.status}"; not checked`, checked: false });
        continue;
      }
      await verifyPiece({ brand, file, piece });
    } finally {
      release();
    }
  }

  async function verifyPiece({ brand, file, piece }) {
    const publishAt = parseInstant(piece.publish_at);
    const ids = (piece.postiz && piece.postiz.post_ids) || {};
    const base = { piece_id: piece.id, brand, publish_at: piece.publish_at };
    const channels = Array.isArray(piece.channels) ? piece.channels : [];

    const cancelled = (piece.postiz && piece.postiz.cancelled) || {};
    const results = [];
    for (const channel of channels) {
      const postId = ids[channel] || null;
      // A channel deleted with `postiz.mjs cancel` is not expected in Postiz any more.
      if (!postId && cancelled && typeof cancelled === 'object' && Object.hasOwn(cancelled, channel)) {
        entries.push({ ...base, channel, post_id: null, postiz_state: 'CANCELLED', result: 'cancelled', detail: 'cancelled with postiz.mjs cancel; not checked', checked: false });
        continue;
      }
      let judged;
      if (!postId) judged = { result: 'failed', state: 'NO_POST_ID', detail: 'no Postiz post id recorded for this channel' };
      else if (!publishAt) judged = { result: 'failed', state: 'BAD_PUBLISH_AT', detail: 'publish_at is not a valid date-time' };
      else {
        const listed = await postsAround(publishAt);
        judged = listed.ok
          ? judgePost(listed.posts.find((p) => p.id === postId), publishAt, now, { truncated: listed.truncated, integrationId: expectedIntegration(brand, channel) })
          : { result: 'unverified', state: 'LIST_FAILED', detail: listed.error };
      }
      results.push(judged.result);
      entries.push({ ...base, channel, post_id: postId, postiz_state: judged.state, result: judged.result, detail: judged.detail, release_url: judged.release_url || null, checked: true });
    }

    // Only pieces that are meant to be live have their status changed. A half-created
    // (partial) piece is reported but left alone so it can be finished with schedule.
    if (!WATCHED.has(piece.status)) return;
    // Each channel's state is recorded separately. The piece's own state is set only once it is final.
    const mine = entries.filter((e) => e.piece_id === piece.id && e.checked);
    const next = results.includes('failed') ? 'failed' : results.length && results.every((r) => r === 'published') ? 'published' : null;
    updatePiece(file, (p) => {
      p.postiz = { ...(p.postiz || {}), states: Object.fromEntries(mine.map((e) => [e.channel, e.postiz_state])) };
      if (next) {
        p.status = next;
        p.postiz.state = next === 'published' ? 'PUBLISHED' : 'failed';
      }
    });
  }

  const count = (r) => entries.filter((e) => e.result === r).length;
  const summary = { published: count('published'), failed: count('failed'), late: count('late'), pending: count('pending'), unverified: count('unverified'), skipped: count('skipped'), cancelled: count('cancelled') };
  const log = { week: path.basename(path.resolve(weekDir)), verified_at: now.toISOString(), summary, warnings, entries };
  // Anything Postiz said may echo the key; scrub the whole log before it touches disk.
  const clean = JSON.parse(redact(JSON.stringify(log), secrets));
  writeJsonAtomic(path.join(weekDir, 'schedule-log.json'), clean);
  return { ...clean, ok: summary.failed === 0 && summary.unverified === 0 && summary.late === 0 };
}
