// Test helpers: a local Postiz mock (node:http) and a throwaway workspace.
// Nothing here contacts a real server.

import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { contentHash } from '../lib/approval.mjs';

export const KEY = 'clave-de-prueba';
export const NOW = new Date('2026-11-04T16:30:00Z');

export function fakePng(width, height) {
  const buf = Buffer.alloc(33);
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]).copy(buf, 0);
  buf.writeUInt32BE(13, 8);
  buf.write('IHDR', 12, 'latin1');
  buf.writeUInt32BE(width, 16);
  buf.writeUInt32BE(height, 20);
  buf[24] = 8;
  buf[25] = 2;
  return buf;
}

export const DEFAULT_INTEGRATIONS = [
  { id: 'int-ig', identifier: 'instagram', name: 'Marca Ejemplo IG', profile: 'x', disabled: false },
  { id: 'int-li', identifier: 'linkedin-page', name: 'Marca Ejemplo LinkedIn', profile: 'x', disabled: false },
  { id: 'int-fb', identifier: 'facebook', name: 'Marca Ejemplo FB', profile: 'x', disabled: false },
  { id: 'int-yt', identifier: 'youtube', name: 'Marca Ejemplo YT', profile: 'x', disabled: false },
];

/**
 * `state.hook(rec, req, res, state)` may take over a request by returning true.
 * `state.requests` records every request; `state.posts` holds created posts.
 */
export async function startMock({ integrations = DEFAULT_INTEGRATIONS } = {}) {
  const state = { requests: [], posts: [], integrations, hook: null, nextPost: 1, nextMedia: 1, server: null, overrides: [], delays: {}, serverNow: () => new Date() };
  // state.on(method, pathRegExp, fn, { times }) takes over matching requests:
  // fn({ rec, req, res, send, state }) returns true when it answered. Use it for
  // error-shaped 200s, shape drift (state.on('GET', /^\/posts$/, ({send}) => send(200, {...}))) and the like.
  state.on = (method, pathRe, fn, { times = Infinity } = {}) => state.overrides.push({ method, pathRe, fn, times });
  // state.delays['/upload'] = 200 makes that path answer 200 ms late.
  state.server = http.createServer(async (req, res) => {
    const chunks = [];
    for await (const c of req) chunks.push(c);
    const raw = Buffer.concat(chunks).toString('utf8');
    const url = new URL(req.url, 'http://x');
    let body = raw;
    if ((req.headers['content-type'] || '').includes('application/json') && raw) body = JSON.parse(raw);
    const rec = { method: req.method, path: url.pathname.replace(/^\/public\/v1/, ''), query: Object.fromEntries(url.searchParams), headers: req.headers, body, raw };
    state.requests.push(rec);
    const send = (status, value) => {
      // The API's clock, as a Date header. Tests with a fixed clock set state.serverNow to match it.
      res.writeHead(status, { 'Content-Type': 'application/json', Date: new Date(state.serverNow()).toUTCString() });
      res.end(JSON.stringify(value));
    };
    if (state.delays[rec.path]) await new Promise((r) => setTimeout(r, state.delays[rec.path]));
    for (const o of state.overrides) {
      if (o.times > 0 && o.method === rec.method && o.pathRe.test(rec.path)) {
        o.times--;
        const handled = await o.fn({ rec, req, res, send, state });
        if (handled || res.headersSent || res.writableEnded || res.destroyed) return;
      }
    }
    if (state.hook && (await state.hook(rec, req, res, state, send))) return;
    if (req.headers.authorization !== KEY) return send(401, { message: 'unauthorized' });

    if (rec.method === 'GET' && rec.path === '/integrations') return send(200, state.integrations);
    if (rec.method === 'GET' && rec.path === '/posts') {
      const a = Date.parse(rec.query.startDate);
      const b = Date.parse(rec.query.endDate);
      return send(200, { posts: state.posts.filter((p) => Date.parse(p.publishDate) >= a && Date.parse(p.publishDate) <= b) });
    }
    if (rec.method === 'POST' && rec.path === '/posts') {
      // Postiz puts every post of one create call in the same group.
      const group = `group-${state.nextPost}`;
      const created = rec.body.posts.map((p) => {
        const post = { id: `post-${state.nextPost++}`, publishDate: rec.body.date, state: rec.body.type === 'draft' ? 'DRAFT' : 'QUEUE', integration: { id: p.integration.id }, group };
        state.posts.push(post);
        return { postId: post.id, integration: p.integration.id };
      });
      return send(200, created);
    }
    const promote = /^\/posts\/([^/]+)\/status$/.exec(rec.path);
    if (rec.method === 'PUT' && promote) {
      const post = state.posts.find((p) => p.id === promote[1]);
      if (!post) return send(400, { message: 'not found' });
      post.state = 'QUEUE';
      return send(200, { id: post.id, state: 'QUEUE' });
    }
    // DELETE /posts/{id} removes every post in that post's group, as Postiz does.
    const del = /^\/posts\/([^/]+)$/.exec(rec.path);
    if (rec.method === 'DELETE' && del) {
      const post = state.posts.find((p) => p.id === del[1]);
      if (!post) return send(404, { message: 'not found' });
      state.posts = state.posts.filter((p) => p.group !== post.group);
      return send(200, { id: post.id });
    }
    if (rec.method === 'POST' && rec.path === '/upload') {
      const name = /filename="([^"]+)"/.exec(raw)?.[1] || 'file';
      return send(200, { id: `media-${state.nextMedia++}`, name, path: `http://uploads.test/${name}` });
    }
    if (rec.method === 'GET' && rec.path.startsWith('/analytics/')) return send(200, [{ label: 'Impressions', data: [], percentageChange: 0 }]);
    return send(404, { message: 'no route' });
  });
  await new Promise((r) => state.server.listen(0, '127.0.0.1', r));
  state.url = `http://127.0.0.1:${state.server.address().port}/public/v1`;
  state.close = () => new Promise((r) => { state.server.closeAllConnections?.(); state.server.close(r); });
  state.count = (method, p) => state.requests.filter((r) => r.method === method && r.path === p).length;
  state.creates = () => state.requests.filter((r) => r.method === 'POST' && r.path === '/posts');
  return state;
}

export function baseBrand(over = {}) {
  return {
    slug: 'marca-ejemplo',
    name: 'Marca Ejemplo',
    status: 'active',
    language: 'es-AR',
    register: 'voseo',
    emoji_policy: 'none',
    hashtags: { instagram: { min: 0, max: 5 }, linkedin: { min: 0, max: 3 } },
    cadence: { posts_per_week: 1, days: ['mon', 'tue', 'wed', 'thu', 'fri'], times: {} },
    reel: { width: 1080, height: 1350, min_seconds: 30, max_seconds: 60 },
    channels: {
      instagram: { handle: '@x', postiz_integration_id: 'int-ig', status: 'connected' },
      linkedin: { handle: 'x', postiz_integration_id: 'int-li', status: 'connected' },
      facebook: { handle: 'x', postiz_integration_id: 'int-fb', status: 'connected' },
      youtube: { handle: 'x', postiz_integration_id: 'int-yt', status: 'connected' },
    },
    forbidden: [],
    forbidden_terms: [],
    cta: { default: '', link: '' },
    open_items: [],
    ...over,
  };
}

export function basePiece(over = {}) {
  return {
    id: '2026-W46-marca-ejemplo-01',
    brand: 'marca-ejemplo',
    pillar: 'proof',
    format: 'static',
    channels: ['instagram'],
    goal: 'saves',
    hypothesis: 'A concrete number beats an adjective.',
    real_fact: 'The bakery baked 31 batches of bread last week.',
    risk_tier: 'B',
    publish_at: '2026-11-09T12:30:00-03:00',
    copy: { instagram: 'Horneamos 31 tandas de pan la semana pasada. Cada una tiene su historia. #pan #barrio #panaderia' },
    first_comment: {},
    media: ['post.png'],
    status: 'approved',
    postiz: { post_ids: {}, state: null },
    ...over,
  };
}

/** A throwaway workspace: HOME, brands dir, week dir and one piece on disk. */
export function makeWorld({ piece = {}, brand = {}, week = '2026-W46', extraPieces = [] } = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'weekly-social-test-'));
  const home = path.join(root, 'home');
  const redes = path.join(root, 'redes');
  const brandsDir = path.join(redes, 'brands');
  const weekDir = path.join(redes, 'weeks', week);
  fs.mkdirSync(home, { recursive: true });
  fs.mkdirSync(path.join(brandsDir, 'marca-ejemplo'), { recursive: true });
  fs.writeFileSync(path.join(brandsDir, 'marca-ejemplo', 'brand.json'), JSON.stringify(baseBrand(brand), null, 2));

  const world = { root, home, redes, brandsDir, weekDir };
  // The content hash a Postiz post made from this piece records (not an approval).
  world.hash = (file = world.pieceFile) => {
    const piece = JSON.parse(fs.readFileSync(file, 'utf8'));
    const brand = JSON.parse(fs.readFileSync(path.join(brandsDir, piece.brand, 'brand.json'), 'utf8'));
    return contentHash(file, piece, brand);
  };
  // Approval is status approved plus approved_content_hash, the hash approve.mjs stores when the
  // owner says "ok" in the chat. Tests that edit an approved piece call this to re-approve it.
  world.approve = (file = world.pieceFile) => {
    const h = world.hash(file);
    const p = JSON.parse(fs.readFileSync(file, 'utf8'));
    p.approved_content_hash = h;
    fs.writeFileSync(file, JSON.stringify(p, null, 2));
    return h;
  };
  world.addPiece = (over = {}, { png = fakePng(1080, 1350), weekName = week } = {}) => {
    const p = basePiece(over);
    const dir = path.join(redes, 'weeks', weekName, 'pieces', p.brand, p.id);
    fs.mkdirSync(dir, { recursive: true });
    for (const m of p.media) if (m.endsWith('.png')) fs.writeFileSync(path.join(dir, m), png);
    fs.writeFileSync(path.join(dir, 'piece.json'), JSON.stringify(p, null, 2));
    const file = path.join(dir, 'piece.json');
    // An approved piece carries the hash of what was approved, as approve.mjs writes it.
    if (p.status === 'approved' && !Object.hasOwn(over, 'approved_content_hash')) {
      try { world.approve(file); } catch { /* media the test made unreadable on purpose */ }
    }
    return file;
  };
  world.pieceFile = world.addPiece(piece);
  for (const e of extraPieces) world.addPiece(e);
  world.read = (file = world.pieceFile) => JSON.parse(fs.readFileSync(file, 'utf8'));
  world.cleanup = () => fs.rmSync(root, { recursive: true, force: true });
  return world;
}

/** An io object for in-process main(); `out`/`err` are collected in `io.outText` / `io.errText`. */
export function makeIo({ world, mock, env = {}, now = NOW, fetchImpl, sleeps = [] }) {
  if (mock) mock.serverNow = () => now; // the mock's Date header agrees with the test's clock
  const io = {
    env: { POSTIZ_API_URL: mock?.url, POSTIZ_API_KEY: KEY, WEEKLY_SOCIAL_HOME: world.redes, ...env },
    home: world.home,
    outText: '',
    errText: '',
    out(s) { io.outText += s; },
    err(s) { io.errText += s; },
    fetch: fetchImpl || globalThis.fetch,
    now: () => now,
    sleep: async (ms) => { sleeps.push(ms); },
    sleeps,
  };
  return io;
}
