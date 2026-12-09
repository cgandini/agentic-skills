// draft / schedule for one piece. Order matters:
//   0. take the piece lock (one publisher per piece at a time)
//   1. local checks (status approved, publish_at, brand channels, files): no network
//   2. read-only checks against Postiz (channel exists and is the account brand.json names,
//      existing or duplicate posts)
//   3. upload media once, then writes one channel at a time. Before each create an
//      "intent" is saved; right after it, the post id replaces the intent.
// Any problem in 1 or 2 stops the whole piece before a single write.

import fs from 'node:fs';
import path from 'node:path';
import { CliError } from './cli.mjs';
import { parseInstant } from './time.mjs';
import { clearIntent, loadBrand, readJson, recordIntent, recordPostId, updatePiece } from './piece.mjs';
import { PostizError } from './postiz-client.mjs';
import { acquireLock } from './lock.mjs';
import { hashContent, loadMediaBytes } from './approval.mjs';

export const DEDUPE_TOLERANCE_MS = 60_000;
export const MAX_CLOCK_SKEW_MS = 2 * 60_000;
export const MIN_LEAD_MS = 5 * 60_000; // schedule and promote need publish_at this far ahead, checked again at send time
const HOUR_MS = 3_600_000;
const DAY_MS = 24 * HOUR_MS;

// brand.json channel key -> Postiz identifiers allowed for it. A channel id
// that resolves to some other network is a mis-mapped id, so it is refused.
export const CHANNEL_IDENTIFIERS = {
  instagram: ['instagram', 'instagram-standalone'],
  facebook: ['facebook'],
  linkedin: ['linkedin', 'linkedin-page'],
  youtube: ['youtube'],
};

/** Account names compared without a leading @ and without case: "@Foo.Bar" and "foo.bar" are the same account. */
export const normalizeHandle = (h) => (typeof h === 'string' ? h.trim().replace(/^@+/, '').toLowerCase() : '');

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

/**
 * The integration must be the right network and, unless handle_check is false, the account
 * brand.json names. Returns a refusal line, or null when the destination checks out.
 * Shared by publish and cancel.
 */
export function destinationProblem({ channel, integration, integrationId, handle, handleCheck }) {
  if (!CHANNEL_IDENTIFIERS[channel].includes(integration.identifier)) {
    return `${channel}: integration ${integrationId} is a "${integration.identifier}" channel in Postiz; the id in brand.json looks mis-mapped`;
  }
  // The id must point at the account brand.json says it does: a mistyped id that happens to
  // be another real channel of the same network would otherwise post to the wrong account.
  if (handleCheck) {
    const wantHandle = normalizeHandle(handle);
    const gotProfile = normalizeHandle(integration.profile);
    if (!wantHandle || !gotProfile) {
      return `${channel}: cannot confirm the destination: Postiz profile is ${integration.profile == null || gotProfile === '' ? 'absent' : JSON.stringify(integration.profile)} and brand.json handle is ${wantHandle ? JSON.stringify(handle) : 'null'} (integration ${integrationId}). Fix the handle in brand.json, or set "handle_check": false on this channel only if its Postiz profile is not an account handle`;
    }
    if (wantHandle !== gotProfile) {
      return `${channel}: integration ${integrationId} is the Postiz account ${JSON.stringify(integration.profile)}, but brand.json says the handle is ${JSON.stringify(handle)}; the id in brand.json points at another account`;
    }
  }
  return null;
}

/** Thrown for a refusal decided at send time. Not an API failure, never retried. */
class Refused extends Error {}

/** Local checks only. Returns what the later steps need, or throws CliError(1) listing every problem. */
export function preflight({ pieceFile, mode, brandsDir, now }) {
  const piece = readJson(pieceFile, 'piece.json');
  const errors = [];
  const bad = (m) => errors.push(m);

  if (!isObject(piece)) throw new CliError(`${pieceFile}: piece.json must contain an object`, 1);
  if (typeof piece.id !== 'string' || !piece.id) bad('piece.id is missing');
  if (typeof piece.brand !== 'string' || !piece.brand) bad('piece.brand is missing');
  const channels = Array.isArray(piece.channels) ? piece.channels : [];
  if (!channels.length || channels.some((c) => typeof c !== 'string') || new Set(channels).size !== channels.length) {
    bad('piece.channels must be a non-empty list of distinct names');
  }

  // draft and schedule both need an approved piece whose content still hashes to
  // approved_content_hash (checked below, once the hash is computed).
  // A schedule rerun on a piece that is already scheduled is accepted here and ends as a no-op.
  const rerun = mode === 'schedule' && piece.status === 'scheduled';
  if (piece.status !== 'approved' && !rerun) bad(`${mode} needs status approved (run approve.mjs after QA), this piece is "${piece.status}"`);

  // The piece must live where it says it does: pieces/<brand>/<id>/piece.json.
  const pieceDirAbs = path.dirname(path.resolve(pieceFile));
  if (typeof piece.brand === 'string' && path.basename(path.dirname(pieceDirAbs)) !== piece.brand) {
    bad(`piece.brand "${piece.brand}" does not match its folder (${path.basename(path.dirname(pieceDirAbs))}); the piece is in the wrong brand's folder`);
  }
  if (typeof piece.id === 'string' && path.basename(pieceDirAbs) !== piece.id) bad(`piece.id "${piece.id}" does not match its folder name "${path.basename(pieceDirAbs)}"`);

  const publishAt = parseInstant(piece.publish_at);
  if (!publishAt) bad('publish_at must be an ISO date-time with an offset, e.g. 2026-11-09T12:30:00-03:00');
  else if (mode === 'schedule' && publishAt.getTime() <= now.getTime() + MIN_LEAD_MS) {
    bad(`publish_at ${piece.publish_at} is not more than ${MIN_LEAD_MS / 60_000} minutes in the future`);
  }

  const post = piece.postiz;
  if (post !== undefined && !isObject(post)) bad('piece.postiz must be an object');
  for (const key of ['post_ids', 'intent', 'content_hashes']) {
    if (isObject(post) && post[key] !== undefined && !isObject(post[key])) bad(`piece.postiz.${key} must be an object`);
  }

  if (!Array.isArray(piece.media)) bad('piece.media must be a list');

  let brand = null;
  if (typeof piece.brand === 'string' && piece.brand) brand = loadBrand(brandsDir, piece.brand);
  const targets = [];
  for (const channel of channels) {
    if (typeof channel !== 'string') continue;
    if (!Object.hasOwn(CHANNEL_IDENTIFIERS, channel)) {
      bad(`channel "${channel}" is not supported (supported: ${Object.keys(CHANNEL_IDENTIFIERS).join(', ')})`);
      continue;
    }
    const entry = brand && isObject(brand.channels) && Object.hasOwn(brand.channels, channel) ? brand.channels[channel] : null;
    if (!entry) bad(`channel "${channel}" is not in brand.json for ${piece.brand}`);
    else if (entry.status !== 'connected') bad(`channel "${channel}" has status "${entry.status}" in brand.json; only connected channels can be posted to`);
    else if (typeof entry.postiz_integration_id !== 'string' || !entry.postiz_integration_id.trim()) {
      bad(`channel "${channel}" has no postiz_integration_id in brand.json`);
    } else {
      targets.push({
        channel,
        integrationId: entry.postiz_integration_id.trim(),
        handle: typeof entry.handle === 'string' ? entry.handle : null,
        handleCheck: entry.handle_check !== false, // only an explicit false switches the destination check off
      });
    }
    const text = isObject(piece.copy) && Object.hasOwn(piece.copy, channel) ? piece.copy[channel] : null;
    if (piece.format === 'story') {
      // A story shows no caption. Only Instagram can carry one, and its copy may be empty or missing.
      if (channel !== 'instagram') bad(`format story only goes to instagram, not ${channel}`);
      else if (text !== null && text !== undefined && typeof text !== 'string') bad(`copy.${channel} must be text`);
    } else if (typeof text !== 'string' || !text.trim()) bad(`copy.${channel} is empty`);
  }

  // Media is read once here: these same bytes are hashed and, later, uploaded.
  let hash = null;
  let media = [];
  if (!errors.length) {
    try {
      media = loadMediaBytes(pieceFile, piece);
    } catch (e) {
      if (!(e instanceof CliError)) throw e;
      bad(e.message);
    }
  }
  if (!errors.length) {
    // The approval check below compares it with approved_content_hash; it also ties each Postiz post
    // and create intent to the exact content it was made from.
    hash = hashContent({ piece, brand, media });
    if (!rerun) {
      if (typeof piece.approved_content_hash !== 'string' || !piece.approved_content_hash) {
        bad('this piece has no approved_content_hash (it was approved before approvals were tied to the content). Show it to the owner again and, only after a new "ok" in the chat, run approve.mjs --revoke, qa.mjs and approve.mjs');
      } else if (piece.approved_content_hash !== hash) {
        bad('the piece changed after the owner approved it (copy, time, channels, destination account or media differ from what was approved). Show it to the owner again and, only after a new "ok" in the chat, run approve.mjs --revoke, qa.mjs and approve.mjs');
      }
    }
  }

  if (errors.length) throw new CliError(`${piece.id || pieceFile}: refused, nothing sent:\n  - ${errors.join('\n  - ')}`, 1);
  return { piece, publishAt, targets, media, hash, mediaHost: brand && typeof brand.media_host === 'string' ? brand.media_host : null };
}

/** Title for YouTube: first non-empty line of the copy, at most 100 characters. */
/** The first uploaded video bound for Instagram that is not on the brand's `media_host`, or null. No `media_host`: no check. */
export function instagramVideoOffHost({ targets, files, uploads, mediaHost }) {
  if (!mediaHost || !targets.some((t) => t.channel === 'instagram')) return null;
  for (let i = 0; i < files.length; i += 1) {
    if (!/\.(mp4|mov)$/i.test(files[i].name)) continue;
    let host = null;
    try { host = new URL(uploads[i].path).hostname; } catch { /* an unreadable path is off host */ }
    if (host !== mediaHost) return { name: files[i].name, host: host ?? 'an unreadable address' };
  }
  return null;
}

export function youtubeTitle(text) {
  const line = String(text).split('\n').map((l) => l.trim()).find(Boolean) || '';
  const title = Array.from(line).slice(0, 100).join('').trim();
  if (Array.from(title).length < 2) throw new CliError('cannot derive a YouTube title (2-100 characters) from the copy');
  return title;
}

export function buildSettings({ identifier, piece, text, mediaCount }) {
  switch (identifier) {
    case 'instagram':
    case 'instagram-standalone':
      return { __type: identifier, post_type: piece.format === 'story' ? 'story' : 'post', is_trial_reel: false, collaborators: [] };
    case 'linkedin':
    case 'linkedin-page':
      return { __type: identifier, post_as_images_carousel: piece.format === 'carousel' && mediaCount > 1 };
    case 'facebook':
      return { __type: 'facebook' };
    case 'youtube':
      return { __type: 'youtube', title: youtubeTitle(text), type: 'public', selfDeclaredMadeForKids: 'no', tags: [] };
    default:
      throw new CliError(`no settings known for Postiz identifier "${identifier}"`);
  }
}

/** The create-post body. `date` is always the UTC instant of publish_at. */
export function buildPayload({ mode, publishAt, integrationId, text, media, settings, comment = '' }) {
  const value = [{ content: text, image: media }];
  // Postiz publishes every value after the first as a comment on the post (a thread).
  // Checked on the owner's server on 2026-11-16: a LinkedIn draft with two values showed the comment.
  if (typeof comment === 'string' && comment.trim()) value.push({ content: comment, image: [] });
  return {
    type: mode, // 'draft' or 'schedule'; createPost rejects anything else
    date: publishAt.toISOString(),
    shortLink: false,
    tags: [],
    posts: [{ integration: { id: integrationId }, value, settings }],
  };
}

/** Channels whose first_comment is sent to Postiz as the second value (checked on the owner's server). */
export const FIRST_COMMENT_CHANNELS = new Set(['linkedin']);

function within(post, publishAt) {
  const t = Date.parse(post.publishDate);
  return !Number.isNaN(t) && Math.abs(t - publishAt.getTime()) <= DEDUPE_TOLERANCE_MS;
}

const staleDraftMsg = (channel, postId) =>
  `${channel}: post ${postId} was created from different content than this piece has now; delete that draft in Postiz and clear postiz.post_ids.${channel} (and content_hashes.${channel}), then run again`;

/**
 * Runs draft or schedule for one piece. `now` is a Date or a function returning
 * one; the function form is re-read at send time. `log(line)` gets human notices.
 * Returns `{ piece, mode, ok, results, warnings }`.
 */
export async function publishPiece({ pieceFile, mode, brandsDir, getClient, now, log = () => {}, retryUnknown = null }) {
  const clock = typeof now === 'function' ? now : () => now;
  const release = acquireLock(path.join(path.dirname(path.resolve(pieceFile)), '.publish.lock'));
  try {
    return await run({ pieceFile, mode, brandsDir, getClient, clock, log, retryUnknown });
  } finally {
    release();
  }
}

async function run({ pieceFile, mode, brandsDir, getClient, clock, log, retryUnknown }) {
  const { piece, publishAt, targets, media: mediaFiles, hash, mediaHost } = preflight({ pieceFile, mode, brandsDir, now: clock() });
  if (mode === 'schedule' && piece.status === 'scheduled') {
    // Postiz holds the posts made from the recorded content. An edit since then is not a silent no-op.
    const made = (piece.postiz && piece.postiz.content_hashes) || {};
    const changed = Object.keys(made).filter((ch) => made[ch] !== hash);
    if (changed.length) {
      throw new CliError(`${piece.id}: refused, nothing sent: the piece changed after it was scheduled (${changed.join(', ')}); Postiz still holds the old version. Cancel it with postiz.mjs cancel, then make a new piece and get a new ok in the chat`, 1);
    }
    return { piece: piece.id, mode, ok: true, noop: true, results: [], warnings: [`already scheduled; nothing to do. Run postiz.mjs verify to check it.`] };
  }
  const warnings = [];
  const postIds = { ...((piece.postiz && piece.postiz.post_ids) || {}) };
  const hashes = (piece.postiz && piece.postiz.content_hashes) || {};
  const intents = (piece.postiz && piece.postiz.intent) || {};

  // first_comment goes as the post's second value on the channels where that was
  // checked (FIRST_COMMENT_CHANNELS). Elsewhere, say it was not sent.
  for (const [channel, text] of Object.entries(piece.first_comment || {})) {
    if (typeof text === 'string' && text.trim() && piece.channels.includes(channel) && !FIRST_COMMENT_CHANNELS.has(channel)) {
      warnings.push(`first_comment.${channel} was NOT sent: only ${[...FIRST_COMMENT_CHANNELS].join(', ')} sends it to Postiz. Post it by hand.`);
    }
  }

  // An id we already hold must come from this exact content. Local check, no network.
  const refusals = [];
  for (const { channel } of targets) {
    if (!postIds[channel]) continue;
    if (!hashes[channel]) {
      refusals.push(`${channel}: post ${postIds[channel]} is recorded in postiz.post_ids.${channel} but there is no content hash for it (postiz.content_hashes.${channel}), so it cannot be shown to match this piece; delete that post in Postiz and clear postiz.post_ids.${channel}, then run again`);
    } else if (hashes[channel] !== hash) refusals.push(staleDraftMsg(channel, postIds[channel]));
  }
  const cancelled = (piece.postiz && piece.postiz.cancelled) || {};
  for (const { channel } of targets) {
    if (Object.hasOwn(cancelled, channel) && !postIds[channel]) {
      refusals.push(`${channel}: was cancelled with postiz.mjs cancel (postiz.cancelled.${channel}); it is not created again. Make a new piece to send it`);
    }
  }
  if (refusals.length) throw new CliError(`${piece.id}: refused, nothing sent:\n  - ${refusals.join('\n  - ')}`, 1);

  const client = getClient(); // loads config; exit 2 here if it is missing

  // Step 2: read-only checks for every channel, before any write.
  const integrations = await client.listIntegrations();
  const serverTime = client.serverTimeMs();
  if (serverTime !== null && Math.abs(serverTime - clock().getTime()) > MAX_CLOCK_SKEW_MS) {
    throw new CliError(`${piece.id}: this machine's clock differs from the Postiz server's by ${Math.round(Math.abs(serverTime - clock().getTime()) / 1000)} s (limit ${MAX_CLOCK_SKEW_MS / 1000} s); fix the clock first, nothing sent`, 1);
  }
  const plan = [];
  for (const { channel, integrationId, handle, handleCheck } of targets) {
    const text = isObject(piece.copy) && typeof piece.copy[channel] === 'string' ? piece.copy[channel] : '';
    const existingId = postIds[channel];

    if (existingId && mode === 'draft') {
      plan.push({ channel, action: 'skip', postId: existingId, detail: 'already has a Postiz post id' });
      continue;
    }

    const integration = integrations.find((i) => i && i.id === integrationId);
    if (!integration) {
      refusals.push(`${channel}: integration ${integrationId} is not in Postiz (wrong id, or the channel was disconnected)`);
      continue;
    }
    if (integration.disabled === true || integration.refreshNeeded === true || integration.inBetweenSteps === true) {
      refusals.push(`${channel}: Postiz reports the channel as disabled or needing reconnection`);
      continue;
    }
    const wrongPlace = destinationProblem({ channel, integration, integrationId, handle, handleCheck });
    if (wrongPlace) {
      refusals.push(wrongPlace);
      continue;
    }

    // What does Postiz hold for this channel?
    let found = null;
    let adopt = null;
    if (existingId) {
      const listed = await client.listPosts(new Date(publishAt.getTime() - DAY_MS), new Date(publishAt.getTime() + DAY_MS));
      found = listed.posts.find((p) => p.id === existingId) || null;
      if (!found) {
        refusals.push(`${channel}: post ${existingId} is recorded in piece.json but Postiz does not list it near publish_at${listed.truncated ? ' (the list looks truncated)' : ''}; cannot confirm its state`);
        continue;
      }
    } else {
      const intent = intents[channel];
      // Look around publish_at and, if an earlier create was started for another date, around that date too.
      const centers = [publishAt];
      const intentAt = intent && typeof intent.date === 'string' ? parseInstant(intent.date) : null;
      if (intentAt && intentAt.getTime() !== publishAt.getTime()) centers.push(intentAt);
      const posts = [];
      let truncated = false;
      for (const c of centers) {
        const listed = await client.listPosts(new Date(c.getTime() - HOUR_MS), new Date(c.getTime() + HOUR_MS));
        posts.push(...listed.posts);
        truncated = truncated || listed.truncated;
      }
      const dup = posts.find((p) => p.integration.id === integrationId && centers.some((c) => within(p, c)));
      if (dup && intent) {
        // We started this create earlier and never saw the answer; the post is ours.
        found = dup;
        adopt = { id: dup.id, hash: typeof intent.content_hash === 'string' ? intent.content_hash : null };
      } else if (dup) {
        refusals.push(`${channel}: Postiz already has post ${dup.id} (${dup.state}) on this channel at this time and this piece has no record of creating it; if it is a leftover of this piece, delete it in Postiz and run again`);
        continue;
      } else if (truncated) {
        refusals.push(`${channel}: the Postiz post list looks truncated, so a duplicate cannot be ruled out`);
        continue;
      } else if (intent && retryUnknown !== channel) {
        refusals.push(`${channel}: an earlier create for this channel has an unknown outcome and Postiz does not list it; check Postiz (it may still appear), then run again with --retry-unknown ${channel} to create it again`);
        continue;
      } else if (intent && (intent.content_hash !== hash || intent.date !== publishAt.toISOString())) {
        refusals.push(`${channel}: the unresolved intent is stale (started ${intent.at || 'at an unknown time'} for ${intent.date}, content ${String(intent.content_hash).slice(0, 12)}; this piece is now ${publishAt.toISOString()}, content ${hash.slice(0, 12)}), so --retry-unknown does not apply. Check Postiz for a post from it, delete it if found, then remove postiz.intent.${channel} from piece.json`);
        continue;
      }
    }

    if (found) {
      if (adopt && adopt.hash !== hash) {
        // Recorded as adopted, but made from other content: same stale-draft rule.
        refusals.push(staleDraftMsg(channel, adopt.id));
        continue;
      }
      if (found.state === 'QUEUE') plan.push({ channel, adopt, action: 'skip', postId: found.id, detail: 'already scheduled in Postiz (QUEUE)' });
      else if (found.state === 'PUBLISHED') plan.push({ channel, adopt, action: 'published', postId: found.id });
      else if (found.state === 'DRAFT' && mode === 'draft') plan.push({ channel, adopt, action: 'skip', postId: found.id, detail: 'already a draft in Postiz' });
      else if (found.state === 'DRAFT') {
        if (!within(found, publishAt)) {
          refusals.push(`${channel}: draft ${found.id} is stored for ${found.publishDate}, not for publish_at; delete it in Postiz and clear postiz.post_ids.${channel}`);
        } else plan.push({ channel, adopt, action: 'promote', postId: found.id });
      } else {
        refusals.push(`${channel}: post ${found.id} is in state ${found.state} in Postiz${found.error ? ` (${found.error})` : ''}; fix it there`);
      }
      continue;
    }

    let settings;
    try {
      settings = buildSettings({ identifier: integration.identifier, piece, text, mediaCount: mediaFiles.length });
    } catch (e) {
      refusals.push(`${channel}: ${e.message}`);
      continue;
    }
    const firstComment = FIRST_COMMENT_CHANNELS.has(channel) && isObject(piece.first_comment) && typeof piece.first_comment[channel] === 'string' ? piece.first_comment[channel] : '';
    plan.push({ channel, action: 'create', integrationId, text, settings, comment: firstComment });
  }
  if (refusals.length) {
    throw new CliError(`${piece.id}: refused, nothing sent:\n  - ${refusals.join('\n  - ')}`, 1);
  }

  // Step 3: writes.
  const results = [];
  // While channels are still being done the piece is 'partial'. The final state is set once, at the end.
  const stateFor = () => 'partial';
  const fatalRecord = (channel, postId, e) =>
    new CliError(`${channel}: post ${postId} exists in Postiz but could not be written to ${pieceFile} (${e.message}). Record it by hand in postiz.post_ids.${channel}. Stopped.`, 1);

  // Upload once, all or nothing. If any file fails nothing is created on any channel.
  let media = null;
  let uploadFailure = null;
  if (plan.some((s) => s.action === 'create')) {
    const uploads = [];
    try {
      for (const file of mediaFiles) {
        const r = await client.upload(file.bytes, file.name); // the very bytes that were hashed
        uploads.push({ id: r.id, path: r.path });
      }
      const offHost = instagramVideoOffHost({ targets, files: mediaFiles, uploads, mediaHost });
      if (offHost) throw new PostizError(`${offHost.name} is served from ${offHost.host}, not ${mediaHost}; Meta fails to fetch Instagram videos from there`);
      media = uploads;
    } catch (e) {
      if (!(e instanceof PostizError)) throw e;
      uploadFailure = e.message;
      log(`upload: ${e.message}`);
    }
  }

  // Re-read the clock at the moment of sending: uploads and earlier channels take time.
  const assertLead = () => {
    if (mode === 'schedule' && publishAt.getTime() <= clock().getTime() + MIN_LEAD_MS) {
      throw new Refused(`publish_at is no longer more than ${MIN_LEAD_MS / 60_000} minutes ahead; not sent`);
    }
  };

  for (const step of plan) {
    try {
      if (step.adopt) {
        postIds[step.channel] = step.adopt.id;
        try {
          recordPostId(pieceFile, step.channel, step.adopt.id, { hash: step.adopt.hash, state: stateFor(postIds) });
        } catch (e) {
          throw fatalRecord(step.channel, step.adopt.id, e);
        }
      }
      if (step.action === 'skip') {
        results.push({ channel: step.channel, outcome: 'skipped', post_id: step.postId, detail: step.detail });
      } else if (step.action === 'published') {
        results.push({ channel: step.channel, outcome: 'published', post_id: step.postId });
      } else if (step.action === 'promote') {
        assertLead();
        const body = await client.promotePost(step.postId, 'schedule', { beforeSend: assertLead });
        await confirmQueued({ client, body, postId: step.postId, publishAt });
        results.push({ channel: step.channel, outcome: 'promoted', post_id: step.postId });
      } else if (step.action === 'create') {
        if (uploadFailure) {
          results.push({ channel: step.channel, outcome: 'failed', detail: `not created: media upload failed (${uploadFailure})` });
          continue;
        }
        assertLead();
        const intent = { channel: step.channel, date: publishAt.toISOString(), content_hash: hash, mode, at: clock().toISOString() };
        recordIntent(pieceFile, step.channel, intent); // a write failure here throws before any POST
        let postId;
        try {
          // assertLead runs before every attempt, so a 429 wait cannot carry the send inside the lead.
          postId = await client.createPost(buildPayload({ mode, publishAt, integrationId: step.integrationId, text: step.text, media, settings: step.settings, comment: step.comment }), { beforeSend: assertLead });
        } catch (e) {
          // A definite rejection created nothing, and neither did a refusal before an attempt
          // (an earlier attempt was a 429, which the server did not process), so the intent is dropped.
          // Anything unclear keeps it.
          if ((e instanceof PostizError && !e.outcomeUnknown) || e instanceof Refused) clearIntent(pieceFile, step.channel);
          throw e;
        }
        postIds[step.channel] = postId;
        try {
          recordPostId(pieceFile, step.channel, postId, { hash, state: stateFor(postIds) });
        } catch (e) {
          // The post exists but we cannot remember it. Stop: continuing could post more with no record.
          throw fatalRecord(step.channel, postId, e);
        }
        results.push({ channel: step.channel, outcome: 'created', post_id: postId });
      }
    } catch (e) {
      if (!(e instanceof PostizError) && !(e instanceof Refused)) throw e;
      results.push({ channel: step.channel, outcome: 'failed', detail: e.message });
      log(`${step.channel}: ${e.message}`);
    }
  }

  const ok = results.every((r) => r.outcome !== 'failed');
  if (ok && mode === 'draft') {
    updatePiece(pieceFile, (p) => {
      p.postiz = { ...(p.postiz || {}), state: targets.every((t) => (p.postiz.post_ids || {})[t.channel]) ? 'draft' : 'partial' };
    });
  }
  if (ok && mode === 'schedule') {
    const allPublished = results.length > 0 && results.every((r) => r.outcome === 'published');
    updatePiece(pieceFile, (p) => {
      p.status = allPublished ? 'published' : 'scheduled';
      p.postiz = { ...(p.postiz || {}), post_ids: { ...postIds }, state: allPublished ? 'PUBLISHED' : 'scheduled' };
    });
  }
  return { piece: piece.id, mode, ok, results, warnings };
}

/**
 * PUT /posts/{id}/status answers {id, state} per the OpenAPI spec. Trust it only
 * when it says QUEUE for this id; otherwise read the post back. If that cannot
 * show QUEUE either, the outcome is unknown.
 */
async function confirmQueued({ client, body, postId, publishAt }) {
  if (body && typeof body === 'object' && body.state === 'QUEUE' && (body.id === undefined || body.id === postId)) return;
  const listed = await client.listPosts(new Date(publishAt.getTime() - DAY_MS), new Date(publishAt.getTime() + DAY_MS));
  const now = listed.posts.find((p) => p.id === postId);
  if (now && now.state === 'QUEUE') return;
  throw new PostizError(`PUT /posts/${postId}/status: the response did not show the post as QUEUE and Postiz lists it as ${now ? now.state : 'missing'}; outcome unknown, check Postiz`, { outcomeUnknown: true });
}
