import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { main } from '../postiz.mjs';
import { runMain } from '../lib/cli.mjs';
import { judgePost } from '../lib/verify.mjs';
import { KEY, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

let mock;
let world;
beforeEach(async () => {
  mock = await startMock();
});
afterEach(async () => {
  await mock.close();
  world?.cleanup();
});

const run = async (argv, io) => ({ code: await runMain((a, i) => main(a, i), argv, io, () => [KEY]), out: io.outText, err: io.errText });

// publish_at 12:30 -03:00 = 15:30Z
function scheduled(over = {}) {
  return { status: 'scheduled', publish_at: '2026-11-09T12:30:00-03:00', postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' }, ...over };
}
const post = (state, extra = {}) => ({ id: 'p1', publishDate: '2026-11-09T15:30:00.000Z', state, integration: { id: 'int-ig' }, ...extra });
const at = (iso) => new Date(iso);

test('a post still QUEUE 15 minutes past publish_at is late: exit 1, logged, piece stays scheduled and is rechecked', async () => {
  world = makeWorld({ piece: scheduled() });
  mock.posts.push(post('QUEUE'));
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:46:00Z') }));
  assert.equal(r.code, 1);
  assert.equal(world.read().status, 'scheduled', 'late is not failed: Postiz may still send it');
  const log = JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8'));
  assert.equal(log.summary.late, 1);
  assert.equal(log.summary.failed, 0);
  assert.equal(log.entries[0].result, 'late');
  assert.match(log.entries[0].detail, /15 minutes/);
  assert.match(r.err, /LATE/);
  // Still queued next run: still late. Once it publishes, the same piece becomes published.
  mock.posts[0].state = 'PUBLISHED';
  mock.posts[0].releaseURL = 'https://x/1';
  const again = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:30:00Z') }));
  assert.equal(again.code, 0);
  assert.equal(world.read().status, 'published');
});

test('a queued post inside the 15 minute grace stays pending: the piece remains scheduled, exit 0', async () => {
  world = makeWorld({ piece: scheduled() });
  mock.posts.push(post('QUEUE'));
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:44:00Z') }));
  assert.equal(r.code, 0);
  assert.equal(world.read().status, 'scheduled');
  assert.equal(JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8')).summary.pending, 1);
});

test('PUBLISHED marks the piece published; ERROR marks it failed with the platform message', async () => {
  world = makeWorld({ piece: scheduled() });
  mock.posts.push(post('PUBLISHED', { releaseURL: 'https://instagram.test/p/1' }));
  let r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 0);
  assert.equal(world.read().status, 'published');
  assert.equal(JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8')).entries[0].release_url, 'https://instagram.test/p/1');

  world.cleanup();
  world = makeWorld({ piece: scheduled() });
  mock.posts.length = 0;
  mock.posts.push(post('ERROR', { error: 'Account banned from posting' }));
  r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:31:00Z') }));
  assert.equal(r.code, 1);
  assert.equal(world.read().status, 'failed');
  assert.match(r.err, /Account banned/);
});

test('a post Postiz does not list, or a draft where a scheduled post should be, is failed', async () => {
  world = makeWorld({ piece: scheduled() });
  let r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:31:00Z') }));
  assert.equal(r.code, 1);
  assert.equal(world.read().status, 'failed');

  world.cleanup();
  world = makeWorld({ piece: scheduled() });
  mock.posts.push(post('DRAFT'));
  r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:31:00Z') }));
  assert.equal(r.code, 1);
});

test('a piece with several channels fails if any channel failed, and publishes only when all did', async () => {
  world = makeWorld({ piece: scheduled({ channels: ['instagram', 'linkedin'], postiz: { post_ids: { instagram: 'p1', linkedin: 'p2' }, state: 'scheduled' } }) });
  mock.posts.push(post('PUBLISHED'), { ...post('QUEUE'), id: 'p2', integration: { id: 'int-li' } });
  let r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:40:00Z') }));
  assert.equal(r.code, 0);
  assert.equal(world.read().status, 'scheduled', 'one channel still pending');
  r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 1);
  assert.equal(world.read().status, 'scheduled', 'one published, one late: still being watched');
  const log = JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8'));
  assert.deepEqual(log.entries.map((e) => [e.channel, e.postiz_state, e.result]), [['instagram', 'PUBLISHED', 'published'], ['linkedin', 'QUEUE', 'late']]);
  assert.deepEqual(world.read().postiz.states, { instagram: 'PUBLISHED', linkedin: 'QUEUE' });
  mock.posts[1].state = 'ERROR';
  await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:01:00Z') }));
  assert.equal(world.read().status, 'failed', 'a real ERROR is failed');
});

test('the 15 minutes are measured between instants, whatever offset publish_at is written in', async () => {
  // 00:30+09:00 on the 10th is 15:30Z on the 9th.
  const p = scheduled({ publish_at: '2026-11-10T00:30:00+09:00' });
  assert.equal(judgePost(post('QUEUE'), new Date(p.publish_at), at('2026-11-09T15:44:59Z')).result, 'pending');
  assert.equal(judgePost(post('QUEUE'), new Date(p.publish_at), at('2026-11-09T15:45:01Z')).result, 'late');
});

test('a successful HTTP response alone is not enough: no post in the list means failed', async () => {
  world = makeWorld({ piece: scheduled() });
  // The server answers 200 with an empty list.
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:31:00Z') }));
  assert.equal(r.code, 1);
  assert.match(r.err, /does not list/);
});

test('verify with nothing to verify exits 1, and a missing dir exits 2', async () => {
  world = makeWorld({ piece: { status: 'approved' } });
  assert.equal((await run(['verify', world.weekDir], makeIo({ world, mock }))).code, 1);
  assert.equal((await run(['verify', path.join(world.root, 'nope')], makeIo({ world, mock }))).code, 2);
});

test('already published pieces are not re-fetched but stay in the log', async () => {
  world = makeWorld({ piece: scheduled({ status: 'published' }) });
  const r = await run(['verify', world.weekDir], makeIo({ world, mock }));
  assert.equal(r.code, 0);
  assert.equal(mock.requests.length, 0);
  assert.equal(JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8')).entries[0].checked, false);
});
