// cancel <piece.json>: deletes the piece's own queued posts from Postiz. Order matters:
//   0. take the piece lock (the same .publish.lock publish and verify use)
//   1. local checks: only post ids recorded in piece.json, channels the piece has, brand.json
//      integration ids. No network.
//   2. read-only checks against Postiz, for EVERY post before any delete: the post is listed,
//      is QUEUE, belongs to the integration and account brand.json names, and no other listed
//      post shares its group (DELETE /posts/{id} removes the whole group). A truncated list,
//      a post with no group, or any other doubt refuses the whole piece.
//   3. without `yes`, return the plan and stop. With it, delete one post at a time (stop at the
//      first failure), then read the list again: only an id that is gone is cleared from piece.json.

import path from 'node:path';
import { CliError } from './cli.mjs';
import { parseInstant } from './time.mjs';
import { loadBrand, readJson, recordCancelled } from './piece.mjs';
import { PostizError } from './postiz-client.mjs';
import { acquireLock } from './lock.mjs';
import { CHANNEL_IDENTIFIERS, destinationProblem } from './publish.mjs';

const DAY_MS = 86_400_000;
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

/** Local checks only. Returns `{ piece, publishAt, targets }` or throws CliError(1) listing every problem. */
function preflight({ pieceFile, brandsDir, channel }) {
  const piece = readJson(pieceFile, 'piece.json');
  if (!isObject(piece)) throw new CliError(`${pieceFile}: piece.json must contain an object`, 1);
  const errors = [];
  const bad = (m) => errors.push(m);
  if (typeof piece.id !== 'string' || !piece.id) bad('piece.id is missing');
  if (typeof piece.brand !== 'string' || !piece.brand) bad('piece.brand is missing');
  const pieceDirAbs = path.dirname(path.resolve(pieceFile));
  if (typeof piece.brand === 'string' && path.basename(path.dirname(pieceDirAbs)) !== piece.brand) bad(`piece.brand "${piece.brand}" does not match its folder`);
  if (typeof piece.id === 'string' && path.basename(pieceDirAbs) !== piece.id) bad(`piece.id "${piece.id}" does not match its folder name`);
  const channels = Array.isArray(piece.channels) ? piece.channels.filter((c) => typeof c === 'string') : [];
  const publishAt = parseInstant(piece.publish_at);
  if (!publishAt) bad('publish_at must be an ISO date-time with an offset');
  const z = piece.postiz;
  if (z !== undefined && !isObject(z)) bad('piece.postiz must be an object');
  const postIds = isObject(z) && isObject(z.post_ids) ? z.post_ids : {};
  if (isObject(z) && z.post_ids !== undefined && !isObject(z.post_ids)) bad('piece.postiz.post_ids must be an object');

  let wanted;
  if (channel !== null) {
    if (!channels.includes(channel)) bad(`channel "${channel}" is not one of this piece's channels (${channels.join(', ') || 'none'})`);
    else if (!postIds[channel]) bad(`${channel}: no Postiz post id recorded in postiz.post_ids.${channel}; nothing to cancel there`);
    wanted = [channel];
  } else {
    wanted = channels.filter((c) => postIds[c]);
    if (!wanted.length && !errors.length) bad('no channel of this piece has a Postiz post id recorded; nothing to cancel');
  }

  const brand = typeof piece.brand === 'string' && piece.brand ? loadBrand(brandsDir, piece.brand) : null;
  const targets = [];
  for (const c of wanted) {
    if (!postIds[c]) continue;
    if (typeof postIds[c] !== 'string') {
      bad(`${c}: postiz.post_ids.${c} is not a text id`);
      continue;
    }
    if (!Object.hasOwn(CHANNEL_IDENTIFIERS, c)) {
      bad(`channel "${c}" is not supported`);
      continue;
    }
    const entry = brand && isObject(brand.channels) && Object.hasOwn(brand.channels, c) ? brand.channels[c] : null;
    if (!entry || typeof entry.postiz_integration_id !== 'string' || !entry.postiz_integration_id.trim()) {
      bad(`${c}: brand.json has no postiz_integration_id for this channel, so the post's destination cannot be confirmed`);
      continue;
    }
    targets.push({
      channel: c,
      postId: postIds[c],
      integrationId: entry.postiz_integration_id.trim(),
      handle: typeof entry.handle === 'string' ? entry.handle : null,
      handleCheck: entry.handle_check !== false,
    });
  }
  if (errors.length) throw new CliError(`${piece.id || pieceFile}: refused, nothing deleted:\n  - ${errors.join('\n  - ')}`, 1);
  return { piece, publishAt, targets };
}

/**
 * Runs cancel for one piece. `now` is a Date or a function returning one.
 * Returns `{ piece, dry_run, ok, plan | results }`.
 */
export async function cancelPiece({ pieceFile, brandsDir, getClient, now, channel = null, yes = false, reason, log = () => {} }) {
  if (typeof reason !== 'string' || !reason.trim()) throw new CliError('cancel needs --reason', 2);
  const clock = typeof now === 'function' ? now : () => now;
  const release = acquireLock(path.join(path.dirname(path.resolve(pieceFile)), '.publish.lock'));
  try {
    return await run({ pieceFile, brandsDir, getClient, clock, channel, yes, reason: reason.trim(), log });
  } finally {
    release();
  }
}

async function run({ pieceFile, brandsDir, getClient, clock, channel, yes, reason, log }) {
  const { piece, publishAt, targets } = preflight({ pieceFile, brandsDir, channel });
  const client = getClient(); // loads config; exit 2 here if it is missing

  const integrations = await client.listIntegrations();
  const window = [new Date(publishAt.getTime() - DAY_MS), new Date(publishAt.getTime() + DAY_MS)];
  const listed = await client.listPosts(...window);
  const refusals = [];
  if (listed.truncated) refusals.push('the Postiz post list looks truncated, so it cannot be shown that each post is alone in its group (DELETE removes the whole group)');
  const ungrouped = listed.posts.filter((p) => typeof p.group !== 'string' || !p.group);

  const plan = [];
  for (const t of targets) {
    const post = listed.posts.find((p) => p.id === t.postId);
    if (!post) {
      refusals.push(`${t.channel}: post ${t.postId} is not listed by Postiz near publish_at; cannot confirm its state`);
      continue;
    }
    if (post.state !== 'QUEUE') {
      refusals.push(`${t.channel}: post ${t.postId} is in state ${post.state} in Postiz, not QUEUE; only a queued post can be cancelled here`);
      continue;
    }
    if (post.integration.id !== t.integrationId) {
      refusals.push(`${t.channel}: post ${t.postId} belongs to integration ${post.integration.id}, but brand.json says ${t.integrationId}`);
      continue;
    }
    const integration = integrations.find((i) => i && i.id === t.integrationId);
    if (!integration) {
      refusals.push(`${t.channel}: integration ${t.integrationId} is not in Postiz, so the post's account cannot be confirmed`);
      continue;
    }
    const wrongPlace = destinationProblem({ channel: t.channel, integration, integrationId: t.integrationId, handle: t.handle, handleCheck: t.handleCheck });
    if (wrongPlace) {
      refusals.push(wrongPlace);
      continue;
    }
    if (typeof post.group !== 'string' || !post.group) {
      refusals.push(`${t.channel}: Postiz does not report a group for post ${t.postId}, so it cannot be shown to be alone in it`);
      continue;
    }
    if (ungrouped.some((p) => p.id !== t.postId)) {
      refusals.push(`${t.channel}: other posts in the list have no group, so it cannot be shown that none shares post ${t.postId}'s group`);
      continue;
    }
    const siblings = listed.posts.filter((p) => p.id !== t.postId && p.group === post.group);
    if (siblings.length) {
      refusals.push(`${t.channel}: post ${t.postId} shares its group with ${siblings.map((p) => p.id).join(', ')}; deleting it would delete those too`);
      continue;
    }
    plan.push({ channel: t.channel, post_id: t.postId, publish_date: post.publishDate, state: post.state, group: post.group, integration: t.integrationId });
  }
  if (refusals.length) throw new CliError(`${piece.id}: refused, nothing deleted:\n  - ${refusals.join('\n  - ')}`, 1);

  if (!yes) return { piece: piece.id, dry_run: true, ok: true, reason, plan, note: 'nothing deleted; run again with --yes to delete these posts' };

  // Step 3: deletes. Stop at the first failure; the re-read below decides what happened.
  const attempted = [];
  const failures = new Map();
  for (const step of plan) {
    attempted.push(step);
    try {
      await client.deletePost(step.post_id);
    } catch (e) {
      if (!(e instanceof PostizError)) throw e;
      failures.set(step.channel, e.message);
      log(`${step.channel}: ${e.message}`);
      break;
    }
  }

  // Confirm from the list, not from the answer.
  let after = null;
  let afterError = null;
  try {
    after = await client.listPosts(...window);
  } catch (e) {
    if (!(e instanceof PostizError)) throw e;
    afterError = e.message;
  }
  const at = clock().toISOString();
  const results = [];
  for (const step of plan) {
    const base = { channel: step.channel, post_id: step.post_id };
    if (!attempted.includes(step)) {
      results.push({ ...base, outcome: 'not-attempted', detail: 'an earlier delete failed; not sent' });
      continue;
    }
    const sent = failures.has(step.channel) ? ` (the delete reported: ${failures.get(step.channel)})` : '';
    if (!after) {
      results.push({ ...base, outcome: 'unknown', detail: `cannot re-read the post list (${afterError})${sent}; piece.json not changed, check Postiz` });
    } else if (after.posts.some((p) => p.id === step.post_id)) {
      results.push({ ...base, outcome: 'failed', detail: `Postiz still lists the post after the delete${sent}; piece.json not changed` });
    } else if (after.truncated) {
      results.push({ ...base, outcome: 'unknown', detail: `the post list looks truncated, so its absence proves nothing${sent}; piece.json not changed, check Postiz` });
    } else {
      let written;
      try {
        written = recordCancelled(pieceFile, step.channel, { postId: step.post_id, at, reason });
      } catch (e) {
        throw new CliError(`${step.channel}: post ${step.post_id} is deleted in Postiz but ${pieceFile} could not be updated (${e.message}). Remove postiz.post_ids.${step.channel} and postiz.content_hashes.${step.channel} by hand. Stopped.`, 1);
      }
      if (!written) {
        results.push({ ...base, outcome: 'unknown', detail: `deleted in Postiz, but postiz.post_ids.${step.channel} changed meanwhile; piece.json not changed, check it by hand` });
        continue;
      }
      results.push({ ...base, outcome: 'cancelled' });
    }
  }
  const final = readJson(pieceFile, 'piece.json');
  return { piece: piece.id, dry_run: false, ok: results.every((r) => r.outcome === 'cancelled'), reason, status: final.status, results };
}
