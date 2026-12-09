// Tests for the second audit. Each one fails if its fix is removed.
import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { main as postiz } from '../postiz.mjs';
import { main as qaMain } from '../qa.mjs';
import { main as contactSheet } from '../contact-sheet.mjs';
import { runMain } from '../lib/cli.mjs';
import { acquireLock } from '../lib/lock.mjs';
import { loadMediaBytes, MAX_MEDIA_BYTES } from '../lib/approval.mjs';
import { loadBrand } from '../lib/piece.mjs';
import { parseInstant } from '../lib/time.mjs';
import { judgePost } from '../lib/verify.mjs';
import { createClient } from '../lib/postiz-client.mjs';
import { baseBrand, KEY, NOW, fakePng, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

const FUTURE = '2026-11-09T12:30:00-03:00';

let mock;
let world;
beforeEach(async () => {
  mock = await startMock();
  mock.serverNow = () => NOW;
});
afterEach(async () => {
  await mock.close();
  world?.cleanup();
});

const run = async (argv, io) => ({ code: await runMain((a, i) => postiz(a, i), argv, io, () => [KEY]), out: io.outText, err: io.errText });
const dirOf = () => path.dirname(world.pieceFile);
const readJ = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));

// ---------------------------------------------------------------- H1
test('H1 the destination check still holds: re-pointing a channel in brand.json to another account is refused', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const file = path.join(world.brandsDir, 'marca-ejemplo', 'brand.json');
  for (const edit of [(b) => { b.channels.instagram.postiz_integration_id = 'int-li'; }, (b) => { b.channels.instagram.handle = '@someone_else'; }]) {
    const original = fs.readFileSync(file, 'utf8');
    const b = readJ(file);
    edit(b);
    fs.writeFileSync(file, JSON.stringify(b));
    const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1);
    assert.match(r.err, /mis-mapped|profile|handle|changed after the owner approved it/);
    fs.writeFileSync(file, original);
  }
  assert.equal(mock.creates().length, 0);
  assert.equal(mock.count('POST', '/upload'), 0);
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 0, 'unchanged destination still works');
});

test('H1 a piece must live in its own brand folder and its own id folder', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  fs.mkdirSync(path.join(world.brandsDir, 'otra-marca'));
  fs.writeFileSync(path.join(world.brandsDir, 'otra-marca', 'brand.json'), JSON.stringify(baseBrand({ slug: 'otra-marca' })));
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), brand: 'otra-marca' }));
  world.approve();
  let r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /does not match its folder/);
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), brand: 'marca-ejemplo', id: '2026-W46-marca-ejemplo-99' }));
  world.approve();
  r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.match(r.err, /does not match its folder name/);
  assert.equal(mock.requests.length, 0);
});

test('H1 brand slugs are validated before a path is built from them', () => {
  world = makeWorld();
  for (const slug of ['../etc', 'Marca-Ejemplo', 'a/b', '', 'a b', undefined, '..']) {
    assert.throws(() => loadBrand(world.brandsDir, slug), /not valid/, String(slug));
  }
  assert.equal(loadBrand(world.brandsDir, 'marca-ejemplo').slug, 'marca-ejemplo');
});

// ---------------------------------------------------------------- H3
test('H3 the bytes that were approved are the bytes that are uploaded, even if the file changes on disk meanwhile', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const png = path.join(dirOf(), 'post.png');
  fs.writeFileSync(png, Buffer.concat([fakePng(1080, 1350), Buffer.from('ORIGINAL-BYTES-MARKER')]));
  world.approve();
  // After preflight read the file (first request is GET /integrations), swap it on disk.
  mock.on('GET', /^\/integrations$/, () => {
    fs.writeFileSync(png, Buffer.concat([fakePng(1080, 1350), Buffer.from('SWAPPED-BYTES-MARKER')]));
    return false;
  }, { times: 1 });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  const up = mock.requests.find((x) => x.path === '/upload');
  assert.ok(up.raw.includes('ORIGINAL-BYTES-MARKER'));
  assert.ok(!up.raw.includes('SWAPPED-BYTES-MARKER'));
});

test('H3 a piece whose media is over 500 MB in total is refused before any byte is read', () => {
  world = makeWorld();
  const big = path.join(dirOf(), 'big.png');
  fs.writeFileSync(big, fakePng(1080, 1350));
  fs.truncateSync(big, MAX_MEDIA_BYTES + 1); // sparse: no real disk is used
  assert.throws(() => loadMediaBytes(world.pieceFile, { media: ['big.png'] }), /over 500 MB/);
});

// ---------------------------------------------------------------- H4
test('H4 --retry-unknown takes a channel, and only that channel is retried', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE, channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo hoy #a #b #c', linkedin: 'Hola LinkedIn' } } });
  mock.on('POST', /^\/posts$/, ({ res }) => { res.destroy(); return true; }, { times: 1 });
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 1);
  assert.ok(world.read().postiz.intent.instagram);
  const wrong = await run(['schedule', world.pieceFile, '--retry-unknown', 'linkedin'], makeIo({ world, mock }));
  assert.equal(wrong.code, 1, 'a different channel name does not release the intent');
  assert.match(wrong.err, /--retry-unknown instagram/);
  for (const bad of [['--retry-unknown'], ['--retry-unknown', 'tiktok']]) {
    assert.equal((await run(['schedule', world.pieceFile, ...bad], makeIo({ world, mock }))).code, 2);
  }
});

test('H4 --retry-unknown refuses a stale intent, naming it', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const stale = { channel: 'instagram', date: '2026-11-08T15:30:00.000Z', content_hash: 'a'.repeat(64), at: '2026-11-03T10:00:00.000Z' };
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), postiz: { post_ids: {}, state: null, intent: { instagram: stale } } }));
  const r = await run(['schedule', world.pieceFile, '--retry-unknown', 'instagram'], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /unresolved intent is stale \(started 2026-11-03T10:00:00.000Z for 2026-11-08T15:30:00.000Z/);
  assert.equal(mock.creates().length, 0);
  // Same date, other content: also stale.
  const sameDate = { ...stale, date: '2026-11-09T15:30:00.000Z' };
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), postiz: { post_ids: {}, state: null, intent: { instagram: sameDate } } }));
  assert.equal((await run(['schedule', world.pieceFile, '--retry-unknown', 'instagram'], makeIo({ world, mock }))).code, 1);
  assert.equal(mock.creates().length, 0);
});

test('H4 the search for a lost create also covers the date the intent was made for', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const old = { channel: 'instagram', date: '2026-11-08T15:30:00.000Z', content_hash: 'a'.repeat(64), at: 'x' };
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), postiz: { post_ids: {}, state: null, intent: { instagram: old } } }));
  mock.posts.push({ id: 'old-post', publishDate: '2026-11-08T15:30:00.000Z', state: 'QUEUE', integration: { id: 'int-ig' } });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /created from different content/, 'found, adopted, and refused because it is not this content');
  assert.equal(mock.creates().length, 0);
  assert.equal(world.read().postiz.post_ids.instagram, undefined, 'a refusal writes nothing');
});

// ---------------------------------------------------------------- M1
test('M1 the key is scrubbed from the whole error body before it is cut, so no half key survives', async () => {
  world = makeWorld();
  mock.on('GET', /^\/integrations$/, ({ res }) => {
    res.writeHead(400, { 'Content-Type': 'text/plain' });
    res.end(`${'x'.repeat(190)}${KEY}tail`);
    return true;
  });
  const c = createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async () => {} });
  const e = await c.listIntegrations().catch((x) => x);
  assert.ok(!e.message.includes('sk-test'), e.message);
});

// ---------------------------------------------------------------- M2
test('M2 lock: a takeover guard older than 10 minutes is expired; a live pid with a lock over an hour old is refused, naming the file', () => {
  world = makeWorld();
  const lock = path.join(dirOf(), '.publish.lock');
  fs.writeFileSync(lock, JSON.stringify({ pid: 2147483000, time: new Date().toISOString(), token: 'old' }));
  fs.writeFileSync(`${lock}.takeover`, '');
  const old = new Date(Date.now() - 11 * 60_000);
  fs.utimesSync(`${lock}.takeover`, old, old);
  const release = acquireLock(lock);
  release();
  assert.ok(!fs.existsSync(`${lock}.takeover`) && !fs.existsSync(lock));

  fs.writeFileSync(lock, JSON.stringify({ pid: process.pid, time: new Date(Date.now() - 2 * 3_600_000).toISOString(), token: 'x' }));
  assert.throws(() => acquireLock(lock), (e) => /over an hour old/.test(e.message) && e.message.includes(lock) && e.code === 1);
  assert.ok(fs.existsSync(lock), 'not taken over');
});

test('M2 lock: filesystem errors become a clean CliError', () => {
  assert.throws(() => acquireLock('/nonexistent-dir-xyz/.publish.lock'), (e) => e.name === 'CliError' && /cannot take the lock/.test(e.message));
});

// ---------------------------------------------------------------- M3 / M4
test('M3 qa-report.md and review.html are never written through a symlink', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  const victim = path.join(world.root, 'victim.txt');
  fs.writeFileSync(victim, 'PRECIOUS');
  fs.symlinkSync(victim, path.join(world.weekDir, 'qa-report.md'));
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => qaMain(a, i), [world.weekDir], io), 1);
  assert.match(io.errText, /symlink/);
  assert.equal(fs.readFileSync(victim, 'utf8'), 'PRECIOUS');

  fs.symlinkSync(victim, path.join(world.weekDir, 'review.html'));
  const io2 = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io2), 1);
  assert.equal(fs.readFileSync(victim, 'utf8'), 'PRECIOUS');
  assert.deepEqual(fs.readdirSync(world.weekDir).filter((f) => f.includes('.tmp-')), [], 'no temp files left behind');
});

test('M3 the report is written through a temp file and a rename', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => qaMain(a, i), [world.weekDir], io), 0);
  assert.ok(fs.existsSync(path.join(world.weekDir, 'qa-report.md')));
  assert.deepEqual(fs.readdirSync(world.weekDir).filter((f) => f.includes('.tmp-')), []);
});

test('M4 review.html shows only media that is really inside the piece folder', async () => {
  world = makeWorld({ piece: { status: 'qa-passed', media: ['post.png', 'link.png', '../outside.png'] } });
  const outside = path.join(world.root, 'secret.png');
  fs.writeFileSync(outside, fakePng(10, 10));
  fs.rmSync(path.join(dirOf(), 'link.png'));
  fs.symlinkSync(outside, path.join(dirOf(), 'link.png'));
  fs.writeFileSync(path.join(path.dirname(dirOf()), 'outside.png'), fakePng(10, 10));
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io), 0, io.errText);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.match(html, /<img src="pieces\/marca-ejemplo\/2026-W46-marca-ejemplo-01\/post\.png"/);
  assert.ok(!html.includes('link.png"') && !html.includes('outside.png"'), 'no link to the symlink or the escape');
  assert.match(html, /Archivo no mostrado: media must not be a symlink: link\.png/);
  assert.match(html, /Archivo no mostrado: media path must stay inside the piece folder/);
});

// ---------------------------------------------------------------- M5
test('M5 verify: a draft or unknown state is late, an ERROR or a post missing from a complete list is failed', () => {
  const at = new Date('2026-11-09T15:30:00Z');
  const now = new Date('2026-11-09T15:31:00Z');
  const post = (state) => ({ id: 'p', publishDate: '2026-11-09T15:30:00.000Z', state, integration: { id: 'int-ig' } });
  assert.equal(judgePost(post('DRAFT'), at, now).result, 'late');
  assert.equal(judgePost(post('SOMETHING'), at, now).result, 'late');
  assert.equal(judgePost(post('ERROR'), at, now).result, 'failed');
  assert.equal(judgePost(undefined, at, now).result, 'failed');
  assert.equal(judgePost(undefined, at, now, { truncated: true }).result, 'unverified');
});

// ---------------------------------------------------------------- lows
test('low: the id must point at this piece\'s post: another integration or another time is unverified', async () => {
  world = makeWorld({ piece: { status: 'scheduled', publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' } } });
  const logOf = () => readJ(path.join(world.weekDir, 'schedule-log.json'));
  mock.posts.push({ id: 'p1', publishDate: '2026-11-09T15:30:00.000Z', state: 'PUBLISHED', releaseURL: 'https://x', integration: { id: 'int-li' } });
  let r = await run(['verify', world.weekDir, '--brands-dir', world.brandsDir], makeIo({ world, mock, now: new Date('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 1);
  assert.equal(logOf().entries[0].result, 'unverified');
  assert.match(logOf().entries[0].detail, /integration int-li, not int-ig/);
  assert.equal(world.read().status, 'scheduled');
  mock.posts[0].integration.id = 'int-ig';
  mock.posts[0].publishDate = '2026-11-10T15:30:00.000Z';
  r = await run(['verify', world.weekDir, '--brands-dir', world.brandsDir], makeIo({ world, mock, now: new Date('2026-11-10T16:00:00Z') }));
  assert.equal(logOf().entries[0].result, 'unverified');
  assert.match(logOf().entries[0].detail, /not for publish_at/);
});

test('low: 408 and 499 on a write are outcome unknown (the intent is kept), 400 is not', async () => {
  const c = createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async () => {} });
  const body = { type: 'draft', date: 'x', posts: [] };
  for (const [status, unknown] of [[408, true], [499, true], [502, true], [400, false], [422, false]]) {
    mock.overrides.length = 0;
    mock.on('POST', /^\/posts$/, ({ send }) => send(status, { m: 'x' }));
    const e = await c.createPost(body).catch((x) => x);
    assert.equal(e.outcomeUnknown, unknown, String(status));
  }
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.overrides.length = 0;
  mock.on('POST', /^\/posts$/, ({ send }) => send(408, { m: 'x' }));
  await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.ok(world.read().postiz.intent.instagram, 'a 408 keeps the intent');
});

test('low: postiz.state is only set to its final value once the whole run succeeded', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE, channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo hoy #a #b #c', linkedin: 'Hola LinkedIn' } } });
  let n = 0;
  mock.on('POST', /^\/posts$/, ({ send }) => (++n === 2 ? send(400, { m: 'no' }) || true : false));
  await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(world.read().postiz.state, 'partial', 'one channel created, one failed: not scheduled');
  assert.equal(world.read().status, 'approved');
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 0);
  assert.equal(world.read().postiz.state, 'scheduled');
  assert.equal(world.read().status, 'scheduled');

  world.cleanup();
  mock.posts.length = 0;
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const d = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(d.code, 0, d.err);
  assert.equal(world.read().postiz.state, 'draft');
});

test('low: the Date header is compared with the local clock; over 2 minutes of skew refuses before any write', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const io = makeIo({ world, mock });
  mock.serverNow = () => new Date(NOW.getTime() + 5 * 60_000);
  const r = await run(['schedule', world.pieceFile], io);
  assert.equal(r.code, 1);
  assert.match(r.err, /clock differs from the Postiz server's by 300 s/);
  assert.equal(mock.creates().length, 0);
  assert.equal(mock.count('POST', '/upload'), 0);
  mock.serverNow = () => new Date(NOW.getTime() + 60_000);
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock, now: NOW }))).code, 0, '1 minute of skew is tolerated');
});

test('low: schedule on a piece that is already scheduled is a no-op with exit 0, unless it changed since', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 0);
  assert.equal(world.read().status, 'scheduled');
  mock.requests.length = 0;
  const again = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(again.code, 0, again.err);
  assert.equal(JSON.parse(again.out).noop, true);
  assert.equal(mock.requests.length, 0);
  const p = world.read();
  p.copy.instagram += ' cambio';
  fs.writeFileSync(world.pieceFile, JSON.stringify(p));
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 1, 'edited after scheduling: not a silent no-op');
});

test('low: parseInstant rejects impossible offsets', () => {
  for (const bad of ['2026-11-10T12:30:00+99:99', '2026-11-10T12:30:00+25:00', '2026-11-10T12:30:00+14:60']) assert.equal(parseInstant(bad), null, bad);
  assert.ok(parseInstant('2026-11-10T12:30:00-03:00'));
  assert.ok(parseInstant('2026-11-10T12:30:00+14:00'));
});
