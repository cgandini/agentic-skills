import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { main } from '../postiz.mjs';
import { runMain } from '../lib/cli.mjs';
import { createClient, PostizError } from '../lib/postiz-client.mjs';
import { runChecks } from '../lib/qa-checks.mjs';
import { DEFAULT_INTEGRATIONS, KEY, NOW, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

const FUTURE = '2026-11-09T12:30:00-03:00';
const TWO = { channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo. Esto es una prueba de copy.', linkedin: 'Texto de LinkedIn de prueba.' }, publish_at: FUTURE };

let mock;
let world;
beforeEach(async () => {
  mock = await startMock();
});
afterEach(async () => {
  await mock.close();
  world?.cleanup();
});

async function run(argv, io) {
  const code = await runMain((a, i) => main(a, i), argv, io, () => [KEY]);
  return { code, out: io.outText, err: io.errText };
}

/** A piece scheduled through the mock, so its post ids, hashes and groups are real. */
async function scheduled(piece = { publish_at: FUTURE }) {
  world = makeWorld({ piece });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(world.read().status, 'scheduled');
  return world.read();
}

const deletes = () => mock.requests.filter((r) => r.method === 'DELETE');
const cancel = (...extra) => run(['cancel', world.pieceFile, ...extra], makeIo({ world, mock }));

test('cancel without --yes prints the plan and deletes nothing', async () => {
  const before = await scheduled();
  const r = await cancel('--reason', 'Juan pidió sacarla');
  assert.equal(r.code, 0, r.err);
  const out = JSON.parse(r.out);
  assert.equal(out.dry_run, true);
  assert.deepEqual(out.plan.map((p) => [p.channel, p.post_id, p.state, p.group]), [['instagram', 'post-1', 'QUEUE', 'group-1']]);
  assert.equal(out.plan[0].publish_date, '2026-11-09T15:30:00.000Z');
  assert.match(r.err, /nothing deleted/);
  assert.equal(deletes().length, 0);
  assert.deepEqual(world.read(), before);
  assert.equal(mock.posts.length, 1);
});

test('cancel --yes deletes the post, confirms it is gone and clears piece.json', async () => {
  const before = await scheduled();
  const r = await cancel('--yes', '--reason', 'Juan pidió sacarla');
  assert.equal(r.code, 0, r.err);
  assert.deepEqual(deletes().map((d) => d.path), ['/posts/post-1']);
  assert.equal(mock.posts.length, 0);
  const after = world.read();
  assert.deepEqual(after.postiz.post_ids, {});
  assert.equal(after.postiz.content_hashes.instagram, undefined);
  assert.deepEqual(after.postiz.cancelled.instagram, { post_id: 'post-1', at: '2026-11-04T16:30:00.000Z', reason: 'Juan pidió sacarla' });
  assert.equal(after.status, 'cancelled');
  assert.equal(after.postiz.state, 'cancelled');
  assert.equal(after.approved_hash, before.approved_hash, 'the approval is left alone');
  assert.equal(after.approved_at, before.approved_at);
  // The last GET /posts comes after the DELETE: the result is read back, not trusted.
  const lastGet = mock.requests.map((x, i) => [x, i]).filter(([x]) => x.method === 'GET' && x.path === '/posts').pop()[1];
  assert.ok(lastGet > mock.requests.indexOf(deletes()[0]));
  // A cancelled piece is not sent again.
  const again = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(again.code, 1);
  assert.equal(mock.creates().length, 1);
});

test('cancel --channel cancels one channel; the piece stays scheduled and verify does not expect it', async () => {
  await scheduled(TWO);
  const r = await cancel('--channel', 'linkedin', '--yes', '--reason', 'solo Instagram');
  assert.equal(r.code, 0, r.err);
  assert.deepEqual(deletes().map((d) => d.path), ['/posts/post-2']);
  const after = world.read();
  assert.deepEqual(after.postiz.post_ids, { instagram: 'post-1' });
  assert.ok(after.postiz.content_hashes.instagram);
  assert.equal(after.postiz.cancelled.linkedin.post_id, 'post-2');
  assert.equal(after.status, 'scheduled');
  const v = await run(['verify', world.weekDir], makeIo({ world, mock }));
  assert.equal(v.code, 0, v.err);
  const out = JSON.parse(v.out);
  assert.deepEqual(out.channels.map((c) => [c.channel, c.result]), [['instagram', 'pending'], ['linkedin', 'cancelled']]);
  assert.equal(world.read().status, 'scheduled');
});

test('cancel refuses a post that is PUBLISHED or ERROR in Postiz', async () => {
  for (const state of ['PUBLISHED', 'ERROR', 'DRAFT']) {
    const before = await scheduled();
    mock.posts[0].state = state;
    const r = await cancel('--yes', '--reason', 'x');
    assert.equal(r.code, 1, state);
    assert.match(r.err, new RegExp(`state ${state}`));
    assert.match(r.err, /nothing deleted/);
    assert.deepEqual(world.read(), before);
    world.cleanup();
    mock.posts = [];
  }
  assert.equal(deletes().length, 0);
});

test('cancel refuses when another post shares the group', async () => {
  const before = await scheduled();
  mock.posts.push({ id: 'post-other', publishDate: mock.posts[0].publishDate, state: 'QUEUE', integration: { id: 'int-fb' }, group: 'group-1' });
  const r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /shares its group with post-other/);
  assert.equal(deletes().length, 0);
  assert.deepEqual(world.read(), before);
});

test('cancel refuses when a post has no group, its own or another', async () => {
  const before = await scheduled();
  delete mock.posts[0].group;
  let r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /does not report a group/);
  mock.posts[0].group = 'group-1';
  mock.posts.push({ id: 'post-other', publishDate: mock.posts[0].publishDate, state: 'QUEUE', integration: { id: 'int-fb' } });
  r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /have no group/);
  assert.equal(deletes().length, 0);
  assert.deepEqual(world.read(), before);
});

test('cancel refuses a truncated post list', async () => {
  const before = await scheduled();
  mock.on('GET', /^\/posts$/, ({ send, state }) => send(200, { posts: state.posts, total: 40 }) || true);
  const r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /truncated/);
  assert.equal(deletes().length, 0);
  assert.deepEqual(world.read(), before);
});

test('cancel refuses a post on another integration, or an integration on another account', async () => {
  let before = await scheduled();
  mock.posts[0].integration.id = 'int-other';
  let r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /belongs to integration int-other/);
  assert.deepEqual(world.read(), before);
  world.cleanup();

  mock.posts = [];
  before = await scheduled();
  mock.integrations = DEFAULT_INTEGRATIONS.map((i) => (i.id === 'int-ig' ? { ...i, profile: 'otra.cuenta' } : i));
  r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /points at another account/);
  assert.deepEqual(world.read(), before);
  assert.equal(deletes().length, 0);
});

test('one channel failing a check means no channel is deleted', async () => {
  const before = await scheduled(TWO);
  mock.posts.find((p) => p.id === 'post-2').state = 'ERROR';
  const r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  assert.match(r.err, /linkedin: post post-2 is in state ERROR/);
  assert.equal(deletes().length, 0);
  assert.equal(mock.posts.length, 2);
  assert.deepEqual(world.read(), before);
});

test('a post still listed after the delete is an error and piece.json is not cleared', async () => {
  const before = await scheduled();
  mock.on('DELETE', /^\/posts\//, ({ send, rec }) => send(200, { id: rec.path.split('/').pop() }) || true);
  const r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 1);
  const out = JSON.parse(r.out);
  assert.equal(out.results[0].outcome, 'failed');
  assert.match(out.results[0].detail, /still lists/);
  assert.equal(deletes().length, 1);
  assert.deepEqual(world.read(), before);
});

test('a doubtful delete answer is settled by the re-read: gone means cancelled', async () => {
  await scheduled();
  mock.on('DELETE', /^\/posts\//, ({ send, state }) => {
    state.posts = [];
    return send(502, { message: 'bad gateway' }) || true;
  });
  const r = await cancel('--yes', '--reason', 'x');
  assert.equal(r.code, 0, r.err);
  assert.equal(deletes().length, 1, 'never retried');
  assert.equal(world.read().status, 'cancelled');
});

test('--reason is required: missing, empty or blank is a usage error with no request', async () => {
  await scheduled();
  const sent = mock.requests.length;
  for (const extra of [[], ['--reason'], ['--reason', '   '], ['--reason=']]) {
    const r = await cancel('--yes', ...extra);
    assert.equal(r.code, 2, JSON.stringify(extra));
  }
  assert.equal(mock.requests.length, sent);
});

test('cancel takes no loose id and its flags are refused on other commands', async () => {
  await scheduled();
  const sent = mock.requests.length;
  let r = await run(['cancel', 'post-1', '--reason', 'x'], makeIo({ world, mock }));
  assert.equal(r.code, 1, 'a post id is not a piece.json');
  r = await run(['schedule', world.pieceFile, '--yes'], makeIo({ world, mock }));
  assert.equal(r.code, 2);
  r = await cancel('--channel', 'tiktok', '--reason', 'x');
  assert.equal(r.code, 2);
  r = await cancel('--channel', 'facebook', '--reason', 'x');
  assert.equal(r.code, 1, 'not a channel of this piece');
  assert.equal(mock.requests.length, sent);
});

test('deletePost sends one DELETE and never retries, not even after a 429', async () => {
  let calls = 0;
  const fetchImpl = async () => {
    calls++;
    return new Response('{}', { status: 429, headers: { 'retry-after': '1' } });
  };
  const client = createClient({ baseUrl: 'http://127.0.0.1:1/public/v1', apiKey: KEY, fetchImpl, sleep: async () => {} });
  await assert.rejects(client.deletePost('post-1'), (e) => e instanceof PostizError && e.status === 429);
  assert.equal(calls, 1);
  const unclear = createClient({ baseUrl: 'http://127.0.0.1:1/public/v1', apiKey: KEY, fetchImpl: async () => new Response('{"id":"other"}', { status: 200 }) });
  await assert.rejects(unclear.deletePost('post-1'), (e) => e instanceof PostizError && e.outcomeUnknown === true);
});

test('QA knows the cancelled status, and a cancelled piece does not take a slot', async () => {
  world = makeWorld({ piece: { status: 'cancelled' }, extraPieces: [{ id: '2026-W46-marca-ejemplo-02', status: 'draft' }] });
  const result = runChecks({ weekDir: world.weekDir, brandsDir: world.brandsDir, now: NOW });
  const errs = result.pieces.flatMap((p) => p.errors);
  assert.ok(!errs.some((e) => /not a known status/.test(e)), errs.join('; '));
  assert.ok(!errs.some((e) => /same slot/.test(e)), errs.join('; '));
});
