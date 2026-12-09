// Thin Postiz public API client. Zero dependencies, global fetch.
//
// Rules baked in here, because a retry or a leaked key is the expensive kind
// of mistake:
//   - Only draft and schedule can be sent. Creating a post of any other type
//     throws before a request is made.
//   - 429 is retried (the server did not process it), honoring Retry-After,
//     up to 3 tries. Other failures are retried for GET only: retrying a POST
//     can publish twice. DELETE is never retried, not even after a 429: a
//     doubtful delete is resolved by reading the post list again.
//   - Every request has a 30 s timeout. Redirects are refused (redirect: 'error').
//   - The API key goes only in the Authorization header (no Bearer prefix) and
//     is scrubbed from every error message.

import path from 'node:path';
import { redact } from './cli.mjs';
import { MIME } from './media.mjs';

export const REQUEST_TIMEOUT_MS = 30_000;
export const MAX_TRIES = 3;
export const UPLOAD_TIMEOUT_MS = 600_000; // 10 minutes: videos are big
const MAX_RETRY_AFTER_MS = 120_000; // longer waits are reported, not slept
const PAGINATION_KEY = /page|limit|total|cursor|next|more|offset|count|skip|take|size/i;
const SENDABLE_TYPES = new Set(['draft', 'schedule']);
const PROMOTABLE_STATUS = new Set(['schedule']);

export class PostizError extends Error {
  constructor(message, { status = null, outcomeUnknown = false } = {}) {
    super(message);
    this.name = 'PostizError';
    this.status = status;
    // True when a write may have reached the server even though we saw a failure.
    this.outcomeUnknown = outcomeUnknown;
  }
}

function retryAfterMs(res, attempt) {
  const h = res.headers.get('retry-after');
  if (h) {
    if (/^\d+$/.test(h.trim())) return Number(h) * 1000;
    const at = Date.parse(h);
    if (!Number.isNaN(at)) return Math.max(0, at - Date.now());
  }
  return 2000 * attempt;
}

function describeFetchError(e) {
  if (e && (e.name === 'TimeoutError' || e.name === 'AbortError')) return 'timed out';
  return (e && e.cause && (e.cause.code || e.cause.message)) || (e && e.message) || 'network error';
}

export function createClient({ baseUrl, apiKey, fetchImpl = globalThis.fetch, sleep, timeoutMs = REQUEST_TIMEOUT_MS, uploadTimeoutMs = UPLOAD_TIMEOUT_MS }) {
  const base = baseUrl.replace(/\/+$/, '');
  const secrets = [apiKey];
  const clean = (t) => redact(t, secrets);
  let serverTime = null; // the API's own clock, from the latest `Date` response header
  const wait = sleep || ((ms) => new Promise((r) => setTimeout(r, ms)));

  // `beforeSend({ attempt })` runs before EVERY attempt, including the retry after a 429 wait.
  // If it throws, nothing is sent for that attempt and the error goes to the caller as is.
  async function request(method, urlPath, { query, json, form, timeout = timeoutMs, beforeSend, retry = true } = {}) {
    const url = new URL(base + urlPath);
    for (const [k, v] of Object.entries(query || {})) url.searchParams.set(k, String(v));
    const isGet = method === 'GET';
    const headers = { Authorization: apiKey, Accept: 'application/json' };
    let body;
    if (json !== undefined) {
      headers['Content-Type'] = 'application/json';
      body = JSON.stringify(json);
    } else if (form) {
      body = form;
    }
    const label = `${method} ${urlPath}`;

    for (let attempt = 1; ; attempt++) {
      if (beforeSend) await beforeSend({ attempt });
      let res;
      try {
        // redirect: 'error' so a redirect never carries the Authorization header somewhere else.
        res = await fetchImpl(url, { method, headers, body, redirect: 'error', signal: AbortSignal.timeout(timeout) });
      } catch (e) {
        if (isGet && attempt < MAX_TRIES) {
          await wait(500 * attempt);
          continue;
        }
        const note = isGet ? '' : ' (outcome unknown: the server may have received it, check Postiz before retrying)';
        throw new PostizError(clean(`${label}: ${describeFetchError(e)}${note}`), { outcomeUnknown: !isGet });
      }

      if (res.status === 429) {
        const ms = retryAfterMs(res, attempt);
        if (retry && attempt < MAX_TRIES && ms <= MAX_RETRY_AFTER_MS) {
          await wait(ms);
          continue;
        }
        throw new PostizError(`${label}: rate limited (HTTP 429), retry after about ${Math.ceil(ms / 1000)} s`, { status: 429 });
      }

      const dateHeader = Date.parse(res.headers.get('date') || '');
      if (!Number.isNaN(dateHeader)) serverTime = dateHeader;
      const text = await res.text().catch(() => '');
      if (!res.ok) {
        if (isGet && res.status >= 500 && attempt < MAX_TRIES) {
          await wait(500 * attempt);
          continue;
        }
        const hint = res.status === 401 || res.status === 403 ? ' (the API key was rejected)' : '';
        // Scrub the whole body first, then cut: slicing first could leave half a key.
        const snippet = clean(text.replace(/\s+/g, ' ')).slice(0, 200);
        throw new PostizError(clean(`${label}: HTTP ${res.status}${hint}${snippet ? `: ${snippet}` : ''}`), {
          status: res.status,
          // 5xx, 408 (request timeout) and 499 (client closed request) can all follow a write that went through.
          outcomeUnknown: !isGet && (res.status >= 500 || res.status === 408 || res.status === 499),
        });
      }
      if (!text) return null;
      try {
        return JSON.parse(text);
      } catch {
        throw new PostizError(`${label}: HTTP ${res.status} but the body is not JSON`, { status: res.status, outcomeUnknown: !isGet });
      }
    }
  }

  return {
    /** The API server's clock (ms since epoch) from its latest `Date` header, or null if none was seen. */
    serverTimeMs: () => serverTime,

    /** GET /integrations. A 404 here almost always means the base URL is wrong. */
    async listIntegrations() {
      try {
        const data = await request('GET', '/integrations');
        if (!Array.isArray(data)) throw new PostizError('GET /integrations: unexpected response (not an array); the base URL is probably wrong');
        return data;
      } catch (e) {
        if (e instanceof PostizError && e.status === 404) {
          throw new PostizError(
            'GET /integrations: HTTP 404. POSTIZ_API_URL is probably wrong. It must be the API base including the version path ' +
              '(Postiz Cloud: https://api.postiz.com/public/v1; self-hosted per the OpenAPI spec: https://<your-domain>/api/public/v1, unverified here).',
            { status: 404 },
          );
        }
        throw e;
      }
    },

    /**
     * GET /posts?startDate&endDate, both Date objects, sent as UTC ISO.
     * Fails closed: the body must be an object with an array `posts`, and every
     * post must carry id, publishDate, state and integration.id. Returns
     * `{ posts, truncated }`; `truncated` is true when the body has any
     * pagination or limit field, meaning "not found" proves nothing.
     */
    async listPosts(start, end) {
      const data = await request('GET', '/posts', { query: { startDate: start.toISOString(), endDate: end.toISOString() } });
      const label = 'GET /posts';
      if (!data || typeof data !== 'object' || Array.isArray(data) || !Array.isArray(data.posts)) {
        throw new PostizError(`${label}: unexpected response shape (no posts array); refusing to guess`);
      }
      data.posts.forEach((p, i) => {
        const ok = p && typeof p === 'object' && typeof p.id === 'string' && p.id && typeof p.publishDate === 'string' && !Number.isNaN(Date.parse(p.publishDate)) &&
          typeof p.state === 'string' && p.state && p.integration && typeof p.integration.id === 'string' && p.integration.id;
        if (!ok) throw new PostizError(`${label}: post #${i} is missing id, publishDate, state or integration.id; refusing to guess`);
      });
      const truncated = Object.keys(data).some((k) => k !== 'posts' && PAGINATION_KEY.test(k));
      return { posts: data.posts, truncated };
    },

    /**
     * POST /posts. Returns the post id Postiz assigned; throws if the response has none.
     * `beforeSend` is called before every attempt (see request()).
     */
    async createPost(body, { beforeSend } = {}) {
      if (!body || !SENDABLE_TYPES.has(body.type)) {
        throw new PostizError(`refusing to create a post of type ${JSON.stringify(body && body.type)}; only draft and schedule can be sent`);
      }
      const data = await request('POST', '/posts', { json: body, beforeSend });
      const first = Array.isArray(data) ? data.find((x) => x && typeof x.postId === 'string' && x.postId) : null;
      if (!first) {
        throw new PostizError('POST /posts: HTTP 200 but no postId in the response; check Postiz before retrying', { outcomeUnknown: true });
      }
      return first.postId;
    },

    /** PUT /posts/{id}/status, draft to schedule only. */
    async promotePost(id, status, { beforeSend } = {}) {
      if (!PROMOTABLE_STATUS.has(status)) throw new PostizError(`refusing to set status ${JSON.stringify(status)}`);
      return request('PUT', `/posts/${encodeURIComponent(id)}/status`, { json: { status }, beforeSend });
    },

    /**
     * DELETE /posts/{id}. Postiz deletes EVERY post in the same group as this one,
     * so callers must first prove the post is alone in its group (lib/cancel.mjs).
     * One attempt only. A 200 answers `{id}`; anything else that is not a clear
     * rejection is outcomeUnknown, and the caller re-reads the list to decide.
     */
    async deletePost(id) {
      if (typeof id !== 'string' || !id) throw new PostizError('refusing to delete: no post id');
      const label = `DELETE /posts/${id}`;
      const data = await request('DELETE', `/posts/${encodeURIComponent(id)}`, { retry: false });
      if (!data || typeof data !== 'object' || data.id !== id) {
        throw new PostizError(`${label}: the response does not confirm this id; outcome unknown, check the post list`, { outcomeUnknown: true });
      }
      return data;
    },

    /** POST /upload, multipart field `file`. Takes the bytes and a file name. Returns `{id, path, ...}`. */
    async upload(bytes, filename) {
      const ext = path.extname(String(filename)).toLowerCase();
      if (!Object.hasOwn(MIME, ext)) throw new PostizError(`refusing to upload a ${ext || 'extensionless'} file; allowed: ${Object.keys(MIME).join(' ')}`);
      const form = new FormData();
      form.append('file', new Blob([bytes], { type: MIME[ext] }), path.basename(filename));
      const data = await request('POST', '/upload', { form, timeout: uploadTimeoutMs });
      if (!data || typeof data.id !== 'string' || typeof data.path !== 'string') {
        throw new PostizError('POST /upload: response has no id and path', { outcomeUnknown: true });
      }
      return data;
    },

    analytics(integrationId, days) {
      return request('GET', `/analytics/${encodeURIComponent(integrationId)}`, { query: { date: days } });
    },

    postAnalytics(postId, days) {
      return request('GET', `/analytics/post/${encodeURIComponent(postId)}`, { query: { date: days } });
    },
  };
}
