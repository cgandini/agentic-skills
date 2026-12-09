import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { main } from '../postiz.mjs';
import { runMain } from '../lib/cli.mjs';
import { createClient, PostizError } from '../lib/postiz-client.mjs';
import { buildSettings, instagramVideoOffHost } from '../lib/publish.mjs';
import { KEY, NOW, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

const SCRIPTS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FUTURE = '2026-11-09T12:30:00-03:00'; // 2026-11-09T15:30:00Z

let mock;
let world;
beforeEach(async () => {
  mock = await startMock();
});
afterEach(async () => {
  await mock.close();
  world?.cleanup();
});

// Runs main() the way the CLI does: returns { code, out, err }.
async function run(argv, io) {
  const code = await runMain((a, i) => main(a, i), argv, io, () => [KEY]);
  return { code, out: io.outText, err: io.errText };
}

test('schedule on a piece that is not approved makes no request at all', async () => {
  for (const status of ['draft', 'qa-passed', 'qa-failed', 'rejected', 'published']) {
    world = makeWorld({ piece: { status } });
    const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, status);
    assert.match(r.err, /approved/);
    world.cleanup();
  }
  assert.equal(mock.requests.length, 0);
});

test('draft needs status approved: draft, qa-failed and qa-passed make no request', async () => {
  for (const status of ['draft', 'qa-failed', 'qa-passed']) {
    world = makeWorld({ piece: { status } });
    const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, status);
    world.cleanup();
  }
  assert.equal(mock.requests.length, 0);
});

test('local refusals exit 1 even when the environment is not configured', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock, env: { POSTIZ_API_URL: '', POSTIZ_API_KEY: '' } }));
  assert.equal(r.code, 1);
});

test('schedule compares instants, not strings: an offset date in the past is refused', async () => {
  // 17:00+01:00 is 16:00Z, before NOW (16:30Z). As a string it sorts after 16:30.
  world = makeWorld({ piece: { publish_at: '2026-11-04T17:00:00+01:00' } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /minutes in the future/);
  assert.equal(mock.requests.length, 0);
});

test('schedule: uploads media first, sends a UTC date and the exact payload shape, saves the id, marks scheduled', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  const order = mock.requests.filter((x) => x.method === 'POST').map((x) => x.path);
  assert.deepEqual(order, ['/upload', '/posts']);
  const body = mock.creates()[0].body;
  assert.equal(body.type, 'schedule');
  assert.equal(body.date, '2026-11-09T15:30:00.000Z');
  assert.equal(body.shortLink, false);
  assert.deepEqual(body.tags, []);
  const post = body.posts[0];
  assert.deepEqual(post.integration, { id: 'int-ig' });
  assert.equal(post.value[0].content, world.read().copy.instagram);
  assert.equal(post.value[0].image.length, 1);
  assert.match(post.value[0].image[0].id, /^media-/);
  assert.equal(post.value[0].image[0].path, 'http://uploads.test/post.png');
  assert.equal(post.settings.__type, 'instagram');
  assert.equal(post.settings.post_type, 'post');
  // Authorization is the bare key, no Bearer prefix.
  assert.equal(mock.creates()[0].headers.authorization, KEY);
  const saved = world.read();
  assert.equal(saved.status, 'scheduled');
  assert.deepEqual(saved.postiz.post_ids, { instagram: 'post-1' });
});

test('rerun skips a channel that already has a post id and creates nothing', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const first = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(first.code, 0, first.err);
  assert.equal(mock.creates().length, 1);
  const second = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(second.code, 0);
  assert.equal(mock.creates().length, 1, 'no second create');
  assert.equal(JSON.parse(second.out).results[0].outcome, 'skipped');
  assert.equal(mock.count('POST', '/upload'), 1, 'no second upload either');
});

test('a failure on one channel leaves the finished one recorded and exits 1; rerun only does the missing one', async () => {
  world = makeWorld({ piece: { channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo. Esto es una prueba de copy.', linkedin: 'Texto de LinkedIn de prueba.' }, publish_at: FUTURE } });
  let creates = 0;
  mock.hook = (rec, req, res, st, send) => {
    if (rec.method === 'POST' && rec.path === '/posts' && ++creates === 2) return send(400, { message: 'rejected' }) || true;
    return false;
  };
  const first = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(first.code, 1);
  const results = JSON.parse(first.out).results;
  assert.deepEqual(results.map((r) => r.outcome), ['created', 'failed']);
  assert.deepEqual(world.read().postiz.post_ids, { instagram: 'post-1' });
  assert.equal(world.read().postiz.intent, undefined, 'a definite rejection leaves no unresolved intent');
  assert.equal(world.read().status, 'approved', 'not marked scheduled while a channel is missing');

  mock.hook = null;
  const second = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(second.code, 0, second.err);
  assert.deepEqual(JSON.parse(second.out).results.map((r) => r.outcome), ['skipped', 'created']);
  const targets = mock.creates().map((c) => c.body.posts[0].integration.id);
  assert.deepEqual(targets, ['int-ig', 'int-li', 'int-li'], 'instagram was created exactly once');
  assert.deepEqual(world.read().postiz.post_ids, { instagram: 'post-1', linkedin: 'post-2' });
  assert.equal(world.read().status, 'scheduled');
});

test('a real crash between channels (process killed) never re-posts the finished channel', async () => {
  // The child runs on the real clock, so its publish_at must stay in the future whenever the suite runs.
  world = makeWorld({ piece: { channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo. Esto es una prueba de copy.', linkedin: 'Texto de LinkedIn de prueba.' }, publish_at: '2099-01-15T12:30:00-03:00' } });
  let child;
  let creates = 0;
  mock.hook = (rec, req, res, st, send) => {
    if (rec.method === 'POST' && rec.path === '/posts' && ++creates === 2) {
      // The server accepts the second post, then the client process dies before it sees the answer.
      st.posts.push({ id: 'post-crashed', publishDate: rec.body.date, state: 'QUEUE', integration: { id: rec.body.posts[0].integration.id } });
      child.kill('SIGKILL');
      res.destroy();
      return true;
    }
    return false;
  };
  child = spawn(process.execPath, [path.join(SCRIPTS, 'postiz.mjs'), 'schedule', world.pieceFile], {
    env: { PATH: process.env.PATH, HOME: world.home, POSTIZ_API_URL: mock.url, POSTIZ_API_KEY: KEY, WEEKLY_SOCIAL_HOME: world.redes },
    stdio: 'ignore',
  });
  await new Promise((r) => child.on('exit', r));
  assert.deepEqual(world.read().postiz.post_ids, { instagram: 'post-1' }, 'first channel was saved before the crash');
  assert.equal(world.read().postiz.intent.linkedin.channel, 'linkedin', 'the in-flight create left an intent');

  mock.hook = null;
  const rerun = await run(['schedule', world.pieceFile], makeIo({ world, mock, now: new Date('2026-11-04T16:31:00Z') }));
  assert.equal(rerun.code, 0, rerun.err);
  assert.equal(mock.creates().length, 2, 'no third create: the crashed post is adopted from Postiz');
  assert.deepEqual(world.read().postiz.post_ids, { instagram: 'post-1', linkedin: 'post-crashed' });
  assert.equal(world.read().postiz.intent, undefined);
  assert.deepEqual(JSON.parse(rerun.out).results.map((r) => r.outcome), ['skipped', 'skipped']);
});

test('duplicate guard: a post on the same integration at the same instant is refused', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.posts.push({ id: 'existing-1', publishDate: '2026-11-09T15:30:00.000Z', state: 'QUEUE', integration: { id: 'int-ig' } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /existing-1/);
  assert.equal(mock.creates().length, 0);
  assert.equal(mock.count('POST', '/upload'), 0, 'nothing uploaded either');
  assert.deepEqual(world.read().postiz.post_ids, {});
});

test('a different integration at the same time is not a duplicate', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.posts.push({ id: 'other', publishDate: '2026-11-09T15:30:00.000Z', state: 'QUEUE', integration: { id: 'int-li' } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
});

test('channels that are not connected, or have no integration id, are refused before any request', async () => {
  const cases = [
    { instagram: { handle: '@x', postiz_integration_id: 'int-ig', status: 'pending' } },
    { instagram: { handle: '@x', postiz_integration_id: 'int-ig', status: 'planned' } },
    { instagram: { handle: '@x', postiz_integration_id: null, status: 'connected' } },
    { instagram: { handle: '@x', postiz_integration_id: '  ', status: 'connected' } },
  ];
  for (const channels of cases) {
    world = makeWorld({ brand: { channels }, piece: { publish_at: FUTURE } });
    const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1);
    assert.match(r.err, /instagram/);
    world.cleanup();
  }
  assert.equal(mock.requests.length, 0);
});

test('an id that Postiz resolves to another network, or to a disabled channel, is refused', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.integrations = [{ id: 'int-ig', identifier: 'linkedin', disabled: false }];
  let r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /mis-mapped/);
  mock.integrations = [{ id: 'int-ig', identifier: 'instagram', disabled: true }];
  r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /disabled/);
  mock.integrations = [];
  r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.equal(mock.creates().length, 0);
});

test('one bad channel stops the whole piece before any write', async () => {
  world = makeWorld({ piece: { channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo hoy.', linkedin: 'Texto LinkedIn.' }, publish_at: FUTURE } });
  mock.integrations = mock.integrations.filter((i) => i.id !== 'int-li');
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.equal(mock.creates().length, 0);
  assert.equal(mock.count('POST', '/upload'), 0);
});

test('no code path sends the publish-immediately type', async () => {
  // 1. The acceptance grep, as a test.
  for (const file of ['postiz.mjs', ...fs.readdirSync(path.join(SCRIPTS, 'lib')).map((f) => `lib/${f}`)]) {
    const src = fs.readFileSync(path.join(SCRIPTS, file), 'utf8');
    assert.doesNotMatch(src, /"now"|type: *.now/, file);
  }
  // 2. The client refuses it at the door, with no request.
  const client = createClient({ baseUrl: mock.url, apiKey: KEY });
  for (const type of ['now', 'NOW', '', undefined, 'publish']) {
    await assert.rejects(() => client.createPost({ type, date: 'x', posts: [] }), PostizError);
  }
  assert.equal(mock.requests.length, 0);
  // 3. Pieces carrying hostile fields cannot change the type that goes out.
  world = makeWorld({ piece: { publish_at: FUTURE, type: 'now', mode: 'now', postiz: { post_ids: {}, state: null, type: 'now' } } });
  await run(['draft', world.pieceFile], makeIo({ world, mock }));
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), postiz: { post_ids: {}, state: null } }));
  mock.posts.length = 0;
  await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  const types = mock.creates().map((c) => c.body.type);
  assert.deepEqual(types, ['draft', 'schedule']);
  // 4. And there is no command that could.
  const bad = await run(['now', world.pieceFile], makeIo({ world, mock }));
  assert.equal(bad.code, 2);
  const bad2 = await run(['publish', world.pieceFile], makeIo({ world, mock }));
  assert.equal(bad2.code, 2);
});

test('the key never appears in output or errors, even when the server echoes it', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.hook = (rec, req, res) => {
    if (rec.method === 'POST' && rec.path === '/posts') {
      res.writeHead(500, { 'Content-Type': 'text/plain' });
      res.end(`internal error, request had Authorization: ${req.headers.authorization}`);
      return true;
    }
    return false;
  };
  const io = makeIo({ world, mock });
  const r = await run(['schedule', world.pieceFile], io);
  assert.equal(r.code, 1);
  assert.ok(!r.out.includes(KEY) && !r.err.includes(KEY), 'no key in stdout or stderr');
  assert.match(r.err + r.out, /\[redacted\]/);

  // Thrown errors from the client carry no key either.
  const client = createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async () => {} });
  const e1 = await client.createPost({ type: 'draft', date: 'x', posts: [] }).catch((e) => e);
  assert.ok(e1 instanceof PostizError);
  assert.ok(!e1.message.includes(KEY) && !String(e1.stack).includes(KEY));
  // Connection refused.
  const dead = createClient({ baseUrl: 'http://127.0.0.1:1/public/v1', apiKey: KEY, sleep: async () => {} });
  const e2 = await dead.listIntegrations().catch((e) => e);
  assert.ok(!e2.message.includes(KEY) && !JSON.stringify(e2, Object.getOwnPropertyNames(e2)).includes(KEY));
  // And the CLI path for that.
  const io3 = makeIo({ world, mock: null, env: { POSTIZ_API_URL: 'http://127.0.0.1:1/public/v1' } });
  io3.sleep = async () => {};
  const r3 = await run(['channels'], io3);
  assert.equal(r3.code, 1);
  assert.ok(!r3.err.includes(KEY));
});

test('the key is not echoed when the env file warns about its mode', async () => {
  world = makeWorld();
  const dir = path.join(world.home, '.config', 'weekly-social');
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, 'postiz.env');
  fs.writeFileSync(file, `POSTIZ_API_URL=${mock.url}\nPOSTIZ_API_KEY="${KEY}"\n`, { mode: 0o644 });
  fs.chmodSync(file, 0o644);
  const io = makeIo({ world, mock, env: { POSTIZ_API_URL: '', POSTIZ_API_KEY: '' } });
  const r = await run(['channels'], io);
  assert.equal(r.code, 0, r.err);
  assert.match(r.err, /chmod 600/);
  assert.ok(!r.err.includes(KEY) && !r.out.includes(KEY));
  // Process env wins over the file.
  const io2 = makeIo({ world, mock, env: { POSTIZ_API_KEY: 'wrong-key-123456' } });
  const r2 = await run(['channels'], io2);
  assert.equal(r2.code, 1, 'process env key took precedence over the file');
  assert.ok(!r2.err.includes('wrong-key-123456'));
});

test('429: honors Retry-After and stops after 3 tries', async () => {
  world = makeWorld();
  let n = 0;
  mock.hook = (rec, req, res, st, send) => {
    if (rec.path === '/integrations' && ++n <= 2) {
      res.writeHead(429, { 'Retry-After': '3' });
      res.end('{}');
      return true;
    }
    return false;
  };
  const io = makeIo({ world, mock });
  const ok = await run(['channels'], io);
  assert.equal(ok.code, 0, ok.err);
  assert.deepEqual(io.sleeps, [3000, 3000]);

  n = -100;
  mock.requests.length = 0;
  mock.hook = (rec, req, res) => {
    res.writeHead(429, { 'Retry-After': '1' });
    res.end('{}');
    return true;
  };
  const io2 = makeIo({ world, mock });
  const r = await run(['channels'], io2);
  assert.equal(r.code, 1);
  assert.match(r.err, /rate limited/);
  assert.equal(mock.requests.length, 3);

  mock.requests.length = 0;
  mock.hook = (rec, req, res) => {
    res.writeHead(429, { 'Retry-After': '3600' });
    res.end('{}');
    return true;
  };
  const io3 = makeIo({ world, mock });
  assert.equal((await run(['channels'], io3)).code, 1);
  assert.equal(mock.requests.length, 1, 'does not sleep for an hour');
});

test('POST is never retried on a server error; GET is', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.hook = (rec, req, res, st, send) => (rec.method === 'POST' && rec.path === '/posts' ? send(503, { m: 'down' }) || true : false);
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.equal(mock.creates().length, 1);

  let gets = 0;
  mock.hook = (rec, req, res, st, send) => (rec.path === '/integrations' && ++gets < 3 ? send(502, { m: 'bad gateway' }) || true : false);
  const g = await run(['channels'], makeIo({ world, mock }));
  assert.equal(g.code, 0, g.err);
  assert.equal(gets, 3);
});

test('a request that times out is reported as outcome unknown and not retried (POST)', async () => {
  const hang = await startMock();
  try {
    hang.hook = () => new Promise(() => {}); // never answers
    const client = createClient({ baseUrl: hang.url, apiKey: KEY, timeoutMs: 100, sleep: async () => {} });
    const e = await client.createPost({ type: 'draft', date: 'x', posts: [] }).catch((x) => x);
    assert.match(e.message, /timed out/);
    assert.match(e.message, /outcome unknown/);
    assert.equal(hang.requests.length, 1);
  } finally {
    await hang.close();
  }
});

test('a 200 without a postId is not treated as success', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.hook = (rec, req, res, st, send) => (rec.method === 'POST' && rec.path === '/posts' ? send(200, []) || true : false);
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.deepEqual(world.read().postiz.post_ids, {});
  assert.equal(world.read().status, 'approved');
});

test('channels with no environment exits 2 with a clear message and no stack trace', () => {
  const r = spawnSync(process.execPath, [path.join(SCRIPTS, 'postiz.mjs'), 'channels'], { env: { PATH: process.env.PATH, HOME: '/nonexistent-home' }, encoding: 'utf8' });
  assert.equal(r.status, 2);
  assert.match(r.stderr, /POSTIZ_API_URL and POSTIZ_API_KEY not set/);
  assert.doesNotMatch(r.stderr, /\n\s+at /);
  assert.equal(r.stdout, '');
});

test('usage errors exit 2', async () => {
  world = makeWorld();
  for (const argv of [[], ['bogus'], ['draft'], ['list'], ['analytics', 'x'], ['analytics', 'x', '--days', '0'], ['channels', '--nope']]) {
    const r = await run(argv, makeIo({ world, mock }));
    assert.equal(r.code, 2, JSON.stringify(argv));
  }
  assert.equal(mock.requests.length, 0);
});

test('a 404 on channels says the base URL is probably wrong', async () => {
  world = makeWorld();
  const io = makeIo({ world, mock, env: { POSTIZ_API_URL: `${mock.url}/wrong` } });
  const r = await run(['channels'], io);
  assert.equal(r.code, 1);
  assert.match(r.err, /POSTIZ_API_URL is probably wrong/);
});

test('draft then schedule promotes the existing draft instead of creating a second post', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  assert.equal((await run(['draft', world.pieceFile], makeIo({ world, mock }))).code, 0);
  assert.equal(mock.posts[0].state, 'DRAFT');
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(mock.creates().length, 1, 'still one create');
  assert.equal(mock.count('PUT', '/posts/post-1/status'), 1);
  assert.deepEqual(mock.requests.find((x) => x.method === 'PUT').body, { status: 'schedule' });
  assert.equal(mock.posts[0].state, 'QUEUE');
  assert.equal(world.read().status, 'scheduled');
});

test('promotion is refused when the stored draft is for a different time', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  await run(['draft', world.pieceFile], makeIo({ world, mock }));
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), publish_at: '2026-11-10T12:30:00-03:00' }));
  world.approve(); // a re-approved piece with a new time: the old draft is for the old time
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.equal(mock.count('PUT', '/posts/post-1/status'), 0);
});

test('first_comment on linkedin goes as the second value of the post (a Postiz comment)', async () => {
  world = makeWorld({ piece: { channels: ['linkedin'], format: 'linkedin-text', copy: { linkedin: 'Texto de LinkedIn.' }, first_comment: { linkedin: 'El link va aca.' }, media: [], publish_at: FUTURE } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.doesNotMatch(r.err, /first_comment\.linkedin was NOT sent/);
  assert.equal(JSON.parse(r.out).warnings.length, 0);
  const body = mock.creates()[0].body;
  assert.equal(body.posts[0].value.length, 2);
  assert.equal(body.posts[0].value[0].content, 'Texto de LinkedIn.');
  assert.deepEqual(body.posts[0].value[1], { content: 'El link va aca.', image: [] });
  assert.equal(body.posts[0].settings.__type, 'linkedin-page');
  assert.equal(mock.count('POST', '/upload'), 0, 'no media, no upload');
});

test('a linkedin piece without first_comment sends a single value', async () => {
  world = makeWorld({ piece: { channels: ['linkedin'], format: 'linkedin-text', copy: { linkedin: 'Texto de LinkedIn.' }, media: [], publish_at: FUTURE } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(mock.creates()[0].body.posts[0].value.length, 1);
});

test('youtube gets a title from the first line of the copy', async () => {
  world = makeWorld({ piece: { channels: ['youtube'], format: 'reel', copy: { youtube: `${'T'.repeat(120)}\nDescripcion` }, media: [], publish_at: FUTURE } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  const s = mock.creates()[0].body.posts[0].settings;
  assert.equal(s.__type, 'youtube');
  assert.equal(s.title.length, 100);
  assert.equal(s.type, 'public');
});

test('upload, list, analytics and post-analytics send the documented requests', async () => {
  world = makeWorld();
  const io = makeIo({ world, mock });
  const up = await run(['upload', path.join(path.dirname(world.pieceFile), 'post.png')], io);
  assert.equal(up.code, 0, up.err);
  assert.equal(JSON.parse(up.out).path, 'http://uploads.test/post.png');
  const up1 = mock.requests.find((x) => x.path === '/upload');
  assert.match(up1.headers['content-type'], /^multipart\/form-data/);
  assert.match(up1.raw, /name="file"; filename="post.png"/);

  const list = await run(['list', '--from', '2026-11-09', '--to', '2026-11-10'], makeIo({ world, mock }));
  assert.equal(list.code, 0);
  const l = mock.requests.find((x) => x.path === '/posts' && x.method === 'GET');
  assert.equal(l.query.startDate, '2026-11-09T00:00:00.000Z');
  assert.equal(l.query.endDate, '2026-11-10T23:59:59.999Z');

  assert.equal((await run(['analytics', 'int-ig', '--days', '7'], makeIo({ world, mock }))).code, 0);
  assert.deepEqual(mock.requests.find((x) => x.path === '/analytics/int-ig').query, { date: '7' });
  assert.equal((await run(['post-analytics', 'post-9'], makeIo({ world, mock }))).code, 0);
  assert.deepEqual(mock.requests.find((x) => x.path === '/analytics/post/post-9').query, { date: '7' });
});

function worldWithReel(brand) {
  const w = makeWorld({ piece: { publish_at: FUTURE, media: ['reel.mp4'] }, brand });
  fs.writeFileSync(path.join(path.dirname(w.pieceFile), 'reel.mp4'), Buffer.from('not really a video'));
  w.approve();
  return w;
}

test('media_host: an Instagram video served from another host creates no post', async () => {
  world = worldWithReel({ media_host: 'media.example.test' });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.notEqual(r.code, 0);
  assert.equal(mock.count('POST', '/upload'), 1);
  assert.equal(mock.count('POST', '/posts'), 0, 'nothing created');
  assert.match(`${r.out}${r.err}`, /uploads\.test, not media\.example\.test/);
});

test('media_host: the check accepts the right host and skips what it does not cover', () => {
  const targets = [{ channel: 'instagram' }];
  const files = [{ name: 'reel.mp4' }];
  const good = [{ path: 'https://media.example.test/2026/11/05/reel.mp4' }];
  const bad = [{ path: 'https://redes.example.test/uploads/reel.mp4' }];
  const mediaHost = 'media.example.test';
  assert.equal(instagramVideoOffHost({ targets, files, uploads: good, mediaHost }), null);
  assert.deepEqual(instagramVideoOffHost({ targets, files, uploads: bad, mediaHost }), { name: 'reel.mp4', host: 'redes.example.test' });
  assert.equal(instagramVideoOffHost({ targets, files, uploads: [{ path: 'nope' }], mediaHost }).host, 'an unreadable address');
  assert.equal(instagramVideoOffHost({ targets, files: [{ name: 'post.png' }], uploads: bad, mediaHost }), null, 'images are not checked');
  assert.equal(instagramVideoOffHost({ targets: [{ channel: 'linkedin' }], files, uploads: bad, mediaHost }), null, 'other channels are not checked');
  assert.equal(instagramVideoOffHost({ targets, files, uploads: bad, mediaHost: null }), null, 'no media_host, no check');
});

// ---- story format ----
function storyWorld(over = {}) {
  const w = makeWorld({ piece: { format: 'story', media: ['story.mp4'], copy: {}, publish_at: FUTURE, ...over } });
  fs.writeFileSync(path.join(path.dirname(w.pieceFile), 'story.mp4'), Buffer.from('not really a video'));
  w.approve();
  return w;
}

test('buildSettings: post_type is story for a story and post for every other format', () => {
  for (const identifier of ['instagram', 'instagram-standalone']) {
    assert.equal(buildSettings({ identifier, piece: { format: 'story' }, text: '', mediaCount: 1 }).post_type, 'story');
    for (const format of ['reel', 'static', 'carousel']) {
      assert.equal(buildSettings({ identifier, piece: { format }, text: 'x', mediaCount: 1 }).post_type, 'post');
    }
  }
  assert.equal(buildSettings({ identifier: 'linkedin', piece: { format: 'story' }, text: '', mediaCount: 1 }).post_type, undefined, 'only Instagram settings carry post_type');
});

test('story: draft with empty copy sends post_type story and empty content', async () => {
  world = storyWorld();
  const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  const post = mock.creates()[0].body.posts[0];
  assert.equal(post.settings.post_type, 'story');
  assert.equal(post.value[0].content, '');
  assert.equal(post.value[0].image.length, 1);
});

test('story: a missing copy.instagram key is accepted too', async () => {
  world = storyWorld({ copy: undefined });
  const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(mock.creates()[0].body.posts[0].value[0].content, '');
});

test('story: schedule works through the same flow; a reel still sends post_type post', async () => {
  world = storyWorld();
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(mock.creates()[0].body.type, 'schedule');
  assert.equal(mock.creates()[0].body.posts[0].settings.post_type, 'story');
  const w2 = makeWorld({ piece: { format: 'reel', media: ['reel.mp4'], publish_at: '2026-11-10T12:30:00-03:00' } });
  fs.writeFileSync(path.join(path.dirname(w2.pieceFile), 'reel.mp4'), Buffer.from('x'));
  w2.approve();
  const io2 = makeIo({ world: w2, mock });
  const r2 = await run(['draft', w2.pieceFile], io2);
  assert.equal(r2.code, 0, r2.err);
  assert.equal(mock.creates().at(-1).body.posts[0].settings.post_type, 'post');
  w2.cleanup();
});

test('story: a linkedin channel is refused and nothing is sent', async () => {
  world = storyWorld({ channels: ['instagram', 'linkedin'], copy: { linkedin: 'Texto.' } });
  const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.notEqual(r.code, 0);
  assert.match(`${r.out}${r.err}`, /format story only goes to instagram, not linkedin/);
  assert.equal(mock.count('POST', '/posts'), 0);
  assert.equal(mock.count('POST', '/upload'), 0);
});

test('non-story formats still refuse an empty caption', async () => {
  world = makeWorld({ piece: { copy: { instagram: '  ' }, publish_at: FUTURE } });
  const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.notEqual(r.code, 0);
  assert.match(`${r.out}${r.err}`, /copy\.instagram is empty/);
});

test('media_host: every video slide of an instagram carousel is checked, images are skipped', () => {
  const targets = [{ channel: 'instagram' }];
  const files = [{ name: 's1.png' }, { name: 'v2.mp4' }, { name: 'v3.mp4' }];
  const mediaHost = 'media.example.test';
  const up = (h) => ({ path: `https://${h}/x` });
  assert.equal(instagramVideoOffHost({ targets, files, uploads: [up('redes.example.test'), up(mediaHost), up(mediaHost)], mediaHost }), null);
  assert.deepEqual(instagramVideoOffHost({ targets, files, uploads: [up(mediaHost), up(mediaHost), up('redes.example.test')], mediaHost }), { name: 'v3.mp4', host: 'redes.example.test' });
});
