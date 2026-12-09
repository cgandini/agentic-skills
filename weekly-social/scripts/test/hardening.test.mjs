// Tests for the audit findings. Each one fails if its fix is removed.
import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { main as postiz } from '../postiz.mjs';
import { main as approveMain } from '../approve.mjs';
import { main as contactSheet } from '../contact-sheet.mjs';
import { applyStatusMoves } from '../qa.mjs';
import { runMain, parseArgs } from '../lib/cli.mjs';
import { acquireLock } from '../lib/lock.mjs';
import { loadConfig } from '../lib/env.mjs';
import { contentHash } from '../lib/approval.mjs';
import { resolveMedia } from '../lib/media.mjs';
import { listPieces } from '../lib/piece.mjs';
import { runChecks } from '../lib/qa-checks.mjs';
import { publishPiece, MIN_LEAD_MS } from '../lib/publish.mjs';
import { createClient, PostizError } from '../lib/postiz-client.mjs';
import { KEY, NOW, fakePng, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

const FUTURE = '2026-11-09T12:30:00-03:00'; // 2026-11-09T15:30:00Z

let mock;
let world;
beforeEach(async () => {
  mock = await startMock();
  mock.serverNow = () => NOW; // the mock's Date header agrees with the fixed test clock
});
afterEach(async () => {
  await mock.close();
  world?.cleanup();
});

const run = async (argv, io) => ({ code: await runMain((a, i) => postiz(a, i), argv, io, () => [KEY]), out: io.outText, err: io.errText });
const client = () => createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async () => {} });
const args = (mode, extra = {}) => ({ pieceFile: world.pieceFile, mode, brandsDir: world.brandsDir, getClient: client, now: NOW, ...extra });
const dirOf = () => path.dirname(world.pieceFile);

// ---------------------------------------------------------------- C1
test('C1 lock: two concurrent publishes of one piece create exactly one post', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.delays['/posts'] = 80; // keeps the first publisher busy while the second starts
  const r = await Promise.allSettled([publishPiece(args('schedule')), publishPiece(args('schedule'))]);
  assert.equal(mock.creates().length, 1);
  assert.deepEqual(r.map((x) => x.status).sort(), ['fulfilled', 'rejected']);
  assert.match(r.find((x) => x.status === 'rejected').reason.message, /another publish is running/);
  assert.ok(!fs.existsSync(path.join(dirOf(), '.publish.lock')), 'lock released');
});

test('C1 lock: released after a refusal and after a failure', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  await assert.rejects(() => publishPiece(args('schedule')));
  assert.ok(!fs.existsSync(path.join(dirOf(), '.publish.lock')));
});

test('C1 lock: a dead pid is taken over; a live pid, or an unreadable lock, is not', () => {
  world = makeWorld();
  const lock = path.join(dirOf(), '.publish.lock');
  const dead = spawnSync(process.execPath, ['-e', '0']).pid;
  fs.writeFileSync(lock, JSON.stringify({ pid: dead, time: 'x', token: 'old' }));
  const release = acquireLock(lock);
  assert.equal(JSON.parse(fs.readFileSync(lock, 'utf8')).pid, process.pid, 'taken over');
  release();
  assert.ok(!fs.existsSync(lock));

  fs.writeFileSync(lock, JSON.stringify({ pid: process.pid, time: new Date().toISOString(), token: 'live' }));
  assert.throws(() => acquireLock(lock), /another publish is running for this piece.*lock file/);
  fs.writeFileSync(lock, '');
  assert.throws(() => acquireLock(lock), /cannot read the lock/);
  fs.writeFileSync(lock, JSON.stringify({ pid: dead, time: 'x', token: 'old' }));
  fs.writeFileSync(`${lock}.takeover`, '');
  assert.throws(() => acquireLock(lock), /takeover is in progress.*guard file .*\.takeover/, 'a takeover already in progress is respected, and the guard file is named');
});

test('C1 lock: a release never removes a lock somebody else took', () => {
  world = makeWorld();
  const lock = path.join(dirOf(), '.publish.lock');
  const release = acquireLock(lock);
  fs.writeFileSync(lock, JSON.stringify({ pid: process.pid, time: 'x', token: 'someone-else' }));
  release();
  assert.ok(fs.existsSync(lock));
});

test('C1 intent: a create whose answer was lost and which Postiz does not list is refused as unknown; --retry-unknown creates it', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.on('POST', /^\/posts$/, ({ res }) => { res.destroy(); return true; }, { times: 1 }); // dropped before it was stored
  const first = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(first.code, 1);
  assert.match(first.err, /outcome unknown/);
  assert.equal(world.read().postiz.intent.instagram.content_hash, world.hash());
  assert.deepEqual(world.read().postiz.post_ids, {});

  const second = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(second.code, 1);
  assert.match(second.err, /unknown outcome/);
  assert.equal(mock.creates().length, 1, 'no second POST while the intent is unresolved');

  const third = await run(['schedule', world.pieceFile, '--retry-unknown', 'instagram'], makeIo({ world, mock }));
  assert.equal(third.code, 0, third.err);
  assert.equal(mock.creates().length, 2);
  assert.equal(world.read().postiz.intent, undefined, 'no empty intent object left behind');
  assert.equal(world.read().postiz.post_ids.instagram, 'post-1');
});

test('C1 intent: when the lost create did reach Postiz, the post is adopted, not re-sent', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.on('POST', /^\/posts$/, ({ rec, res, state }) => {
    state.posts.push({ id: 'stored-1', publishDate: rec.body.date, state: 'QUEUE', integration: { id: 'int-ig' } });
    res.destroy(); // stored, but the answer never arrives
    return true;
  }, { times: 1 });
  const first = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(first.code, 1);
  const second = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(second.code, 0, second.err);
  assert.equal(mock.creates().length, 1);
  assert.equal(world.read().postiz.post_ids.instagram, 'stored-1');
  assert.equal(world.read().status, 'scheduled');
});

// ---------------------------------------------------------------- H1
test('H1 a list body of the wrong shape fails closed: no duplicate check by guessing, nothing created', async () => {
  const bodies = [{ statusCode: 500, message: 'internal' }, [], { posts: 'none' }, { posts: [{ id: 'x' }] }, { posts: [{ id: 'a', publishDate: 'soon', state: 'QUEUE', integration: { id: 'int-ig' } }] }];
  for (const body of bodies) {
    world = makeWorld({ piece: { publish_at: FUTURE } });
    mock.overrides.length = 0;
    mock.on('GET', /^\/posts$/, ({ send }) => send(200, body));
    const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, JSON.stringify(body));
    world.cleanup();
  }
  assert.equal(mock.creates().length, 0);
  assert.equal(mock.count('POST', '/upload'), 0);
});

test('H1 a list that carries pagination fields cannot prove there is no duplicate', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  mock.on('GET', /^\/posts$/, ({ send }) => send(200, { posts: [], nextPage: 2 }));
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /truncated/);
  assert.equal(mock.creates().length, 0);
});

// ---------------------------------------------------------------- H2
test('H2 the clock is re-read at send time: a publish_at that slipped inside the lead time is not created', async () => {
  const at = new Date(NOW.getTime() + 10 * 60_000).toISOString();
  world = makeWorld({ piece: { publish_at: at } });
  // Preflight sees 10 minutes ahead; after the upload, 6 minutes have passed.
  const clock = () => new Date(NOW.getTime() + (mock.count('POST', '/upload') ? 6 * 60_000 : 0));
  const out = await publishPiece(args('schedule', { now: clock }));
  assert.equal(out.ok, false);
  assert.match(out.results[0].detail, /no longer more than 5 minutes ahead/);
  assert.equal(mock.creates().length, 0);
  assert.deepEqual(world.read().postiz.intent || {}, {}, 'nothing was started');
});

test('H2 the same margin applies at preflight and to promote', async () => {
  world = makeWorld({ piece: { publish_at: new Date(NOW.getTime() + MIN_LEAD_MS).toISOString() } });
  await assert.rejects(() => publishPiece(args('schedule')), /minutes in the future/);

  world.cleanup();
  const at = new Date(NOW.getTime() + 10 * 60_000).toISOString();
  world = makeWorld({ piece: { publish_at: at } });
  assert.equal((await publishPiece(args('draft'))).ok, true);
  const listsBefore = mock.count('GET', '/posts');
  const clock = () => new Date(NOW.getTime() + (mock.count('GET', '/posts') > listsBefore ? 6 * 60_000 : 0));
  const out = await publishPiece(args('schedule', { now: clock }));
  assert.equal(out.ok, false);
  assert.equal(mock.count('PUT', '/posts/post-1/status'), 0, 'not promoted');
});

// ---------------------------------------------------------------- H3
test('H3 one failed upload stops creating on every channel', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE, format: 'carousel', channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo #a #b #c', linkedin: 'Hola equipo' }, media: ['1.png', '2.png', '3.png', '4.png'] } });
  for (const f of ['1.png', '2.png', '3.png', '4.png']) fs.writeFileSync(path.join(dirOf(), f), fakePng(1080, 1350));
  world.approve();
  let n = 0;
  mock.on('POST', /^\/upload$/, ({ send }) => (++n === 3 ? send(400, { m: 'bad file' }) || true : false));
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.equal(mock.creates().length, 0, 'no channel was created with a partial media list');
  assert.deepEqual(JSON.parse(r.out).results.map((x) => x.outcome), ['failed', 'failed']);
  assert.equal(world.read().status, 'approved');
});

// ---------------------------------------------------------------- H4
const approveIo = () => makeIo({ world, mock: null });
const approve = (extra = []) => {
  const io = approveIo();
  return runMain((a, i) => approveMain(a, i), [world.pieceFile, '--brands-dir', world.brandsDir, ...extra], io).then((code) => ({ code, io }));
};

const NOTE = ['--note', 'Juan en el chat: ok, va'];

test('H4 approve.mjs: needs qa-passed, writes status approved, approved_at, approval_note and the content hash', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  assert.equal((await approve(NOTE)).code, 1, 'a draft cannot be approved');
  for (const status of ['qa-failed', 'approved', 'scheduled']) {
    fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), status }));
    assert.equal((await approve(NOTE)).code, 1, status);
  }
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), status: 'qa-passed' }));
  const { code, io } = await approve(NOTE);
  assert.equal(code, 0, io.errText);
  const p = world.read();
  assert.equal(p.status, 'approved');
  assert.equal(p.approved_at, NOW.toISOString());
  assert.equal(p.approval_note, 'Juan en el chat: ok, va');
  assert.ok(!('approved_hash' in p), 'no old-style approval hash is stored');
  assert.equal(p.approved_content_hash, contentHash(world.pieceFile, p, JSON.parse(fs.readFileSync(path.join(world.brandsDir, 'marca-ejemplo', 'brand.json'), 'utf8'))), 'the hash of exactly what was approved');
  assert.equal(await runMain((a, x) => approveMain(a, x), [], approveIo()), 2);
});

test('approve.mjs without --hash works: the owner\'s words are enough', async () => {
  world = makeWorld({ piece: { status: 'qa-passed' } });
  const { code, io } = await approve(NOTE);
  assert.equal(code, 0, io.errText);
  assert.equal(world.read().status, 'approved');
});

test('approve.mjs: --note is required and cannot be blank; a refused call writes nothing', async () => {
  world = makeWorld({ piece: { status: 'qa-passed' } });
  for (const extra of [[], ['--note', '   ']]) {
    assert.equal((await approve(extra)).code, 2, JSON.stringify(extra));
    assert.equal(world.read().status, 'qa-passed');
  }
});

test('approve.mjs: --hash is accepted and ignored, whatever it says', async () => {
  world = makeWorld({ piece: { status: 'qa-passed' } });
  const { code, io } = await approve([...NOTE, '--hash', 'not-a-real-hash']);
  assert.equal(code, 0, io.errText);
  const p = world.read();
  assert.equal(p.status, 'approved');
  assert.ok(!('approved_hash' in p));
});

test('approve.mjs: an old approved_hash left on a qa-passed piece is removed on approval', async () => {
  world = makeWorld({ piece: { status: 'qa-passed', approved_hash: 'f'.repeat(64) } });
  assert.equal((await approve(NOTE)).code, 0);
  assert.ok(!('approved_hash' in world.read()));
});

test('H2 approve.mjs: refuses when QA finds any error', async () => {
  world = makeWorld({ piece: { status: 'qa-passed', real_fact: '' } });
  const { code, io } = await approve(NOTE);
  assert.equal(code, 1);
  assert.match(io.errText, /QA finds problems/);
  assert.match(io.errText, /real_fact is empty/);
  assert.equal(world.read().status, 'qa-passed');
});

test('contact-sheet no longer prints an approval hash', async () => {
  world = makeWorld({ piece: { status: 'qa-passed' } });
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir, '--brands-dir', world.brandsDir], io), 0);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.ok(!/approval hash/.test(html));
  assert.ok(!html.includes(world.hash().slice(0, 12)));
});

test('H4 approve.mjs: refuses while an unresolved create intent exists, and says how to resolve it', async () => {
  world = makeWorld({ piece: { status: 'qa-passed', postiz: { post_ids: {}, state: null, intent: { instagram: { channel: 'instagram', date: 'x', content_hash: 'y' } } } } });
  const { code, io } = await approve(NOTE);
  assert.equal(code, 1);
  assert.match(io.errText, /unresolved Postiz create intent for instagram/);
  assert.match(io.errText, /--retry-unknown <channel>/);
});

test('H4 the content hash (for Postiz posts and intents) covers copy, first_comment, publish_at, channels and media bytes', () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  const brandJson = () => JSON.parse(fs.readFileSync(path.join(world.brandsDir, 'marca-ejemplo', 'brand.json'), 'utf8'));
  const base = contentHash(world.pieceFile, world.read(), brandJson());
  const changed = (edit) => contentHash(world.pieceFile, edit(structuredClone(world.read())), brandJson());
  assert.notEqual(changed((p) => { p.copy.instagram += '!'; return p; }), base);
  assert.notEqual(changed((p) => { p.first_comment = { instagram: 'x' }; return p; }), base);
  assert.notEqual(changed((p) => { p.publish_at = '2026-11-09T12:31:00-03:00'; return p; }), base);
  assert.notEqual(changed((p) => { p.channels = ['instagram', 'linkedin']; return p; }), base);
  assert.equal(changed((p) => { p.status = 'x'; p.goal = 'reach'; p.postiz = { post_ids: { a: 'b' } }; return p; }), base, 'unrelated fields do not matter');
  fs.appendFileSync(path.join(dirOf(), 'post.png'), 'x');
  assert.notEqual(contentHash(world.pieceFile, world.read(), brandJson()), base, 'one media byte');
});

test('postiz refuses an approved piece edited after the ok, for draft and schedule, and sends nothing', async () => {
  for (const mode of ['schedule', 'draft']) {
    world = makeWorld({ piece: { publish_at: FUTURE } });
    const p = world.read();
    p.copy.instagram = 'Otro texto distinto #a #b #c';
    fs.writeFileSync(world.pieceFile, JSON.stringify(p));
    const r = await run([mode, world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, mode);
    assert.match(r.err, /changed after the owner approved it/);
    assert.match(r.err, /new "ok" in the chat/);
    assert.equal(mock.creates().length, 0);
    assert.equal(mock.count('POST', '/upload'), 0);
    world.cleanup();
  }
});

test('postiz refuses an approved piece with no approved_content_hash (approved before the hash existed)', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE, approved_content_hash: undefined } });
  const p = world.read();
  delete p.approved_content_hash;
  p.approved_hash = 'a'.repeat(64); // an old-style hash does not count
  fs.writeFileSync(world.pieceFile, JSON.stringify(p));
  const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /no approved_content_hash/);
  assert.equal(mock.creates().length, 0);
});

test('postiz refuses a media byte or a destination changed after the ok, and sends once re-approved', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  fs.appendFileSync(path.join(path.dirname(world.pieceFile), 'post.png'), 'x');
  let r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /changed after the owner approved it/);
  world.approve(); // the owner said "ok" again in the chat
  r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(mock.creates().length, 1);
});

test('postiz still needs status approved', async () => {
  for (const status of ['draft', 'qa-passed', 'qa-failed', 'rejected']) {
    world = makeWorld({ piece: { publish_at: FUTURE, status } });
    for (const mode of ['schedule', 'draft']) {
      const r = await run([mode, world.pieceFile], makeIo({ world, mock }));
      assert.equal(r.code, 1, `${status} ${mode}`);
    }
    world.cleanup();
  }
  assert.equal(mock.requests.length, 0);
});

test('H4 an existing draft made from other content is not promoted or skipped', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  assert.equal((await run(['draft', world.pieceFile], makeIo({ world, mock }))).code, 0);
  assert.equal(world.read().postiz.content_hashes.instagram, world.hash());
  const p = world.read();
  p.copy.instagram = 'COMPLETELY DIFFERENT COPY #a #b #c';
  fs.writeFileSync(world.pieceFile, JSON.stringify(p));
  world.approve(); // the operator re-approves the new text
  for (const mode of ['schedule', 'draft']) {
    const r = await run([mode, world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, mode);
    assert.match(r.err, /delete that draft in Postiz and clear postiz.post_ids.instagram/);
  }
  assert.equal(mock.count('PUT', '/posts/post-1/status'), 0);
  assert.equal(mock.creates().length, 1);
});

test('H4 an existing id with no recorded content hash is refused too', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE, postiz: { post_ids: { instagram: 'old-1' }, state: 'draft' } } });
  const r = await run(['draft', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /no content hash for it \(postiz\.content_hashes\.instagram\)/);
  assert.equal(mock.requests.length, 0);
});

// ---------------------------------------------------------------- H5
test('H5 a symlink in media fails in publish and in QA, and its target is never uploaded', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE, media: ['leak.jpg'] } });
  const secret = path.join(world.root, 'secret.txt');
  fs.writeFileSync(secret, 'TOP-SECRET-CONTENT');
  fs.symlinkSync(secret, path.join(dirOf(), 'leak.jpg'));
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /must not be a symlink/);
  assert.equal(mock.requests.length, 0);
  const q = runChecks({ weekDir: world.weekDir, brandsDir: world.brandsDir, now: NOW });
  assert.ok(q.pieces[0].errors.some((m) => /must not be a symlink/.test(m)));
  assert.throws(() => contentHash(world.pieceFile, world.read(), null), /symlink/);
});

test('H5 media inside a symlinked folder, absolute paths, .. and unknown types are refused; a file named ..cover.png is fine', () => {
  world = makeWorld();
  const dir = dirOf();
  const outside = path.join(world.root, 'outside');
  fs.mkdirSync(outside);
  fs.writeFileSync(path.join(outside, 'a.png'), fakePng(1080, 1350));
  fs.symlinkSync(outside, path.join(dir, 'linked'));
  assert.match(resolveMedia(dir, 'linked/a.png').error, /inside the piece folder/);
  assert.match(resolveMedia(dir, path.join(outside, 'a.png')).error, /relative/);
  assert.match(resolveMedia(dir, '../a.png').error, /inside the piece folder/);
  assert.match(resolveMedia(dir, 'x/../../a.png').error, /inside the piece folder/);
  fs.writeFileSync(path.join(dir, 'notes.txt'), 'x');
  assert.match(resolveMedia(dir, 'notes.txt').error, /type not allowed/);
  fs.writeFileSync(path.join(dir, 'run.sh'), 'x');
  assert.match(resolveMedia(dir, 'run.sh').error, /type not allowed/);
  fs.writeFileSync(path.join(dir, '..cover.png'), fakePng(1080, 1350));
  assert.equal(resolveMedia(dir, '..cover.png').ok, true, 'a name that merely starts with two dots');
  assert.equal(resolveMedia(dir, 'post.png').ok, true);
  assert.match(resolveMedia(dir, 'gone.png').error, /not found/);
});

test('H5 the client itself refuses to upload a type outside the map', async () => {
  world = makeWorld();
  await assert.rejects(() => client().upload(Buffer.from('x'), 'x.exe'), PostizError);
  assert.equal(mock.requests.length, 0);
});

test('H5 listPieces skips symlinked brand and piece folders and piece.json, and tolerates dangling entries', () => {
  world = makeWorld();
  const pieces = path.join(world.weekDir, 'pieces');
  fs.symlinkSync('/nonexistent/zzz', path.join(pieces, 'dangling'));
  fs.symlinkSync(path.join(pieces, 'marca-ejemplo'), path.join(pieces, 'aliasbrand'));
  fs.symlinkSync(dirOf(), path.join(pieces, 'marca-ejemplo', 'aliaspiece'));
  fs.symlinkSync('/nonexistent/piece.json', path.join(pieces, 'marca-ejemplo', 'broken-piece-json'));
  fs.mkdirSync(path.join(pieces, 'marca-ejemplo', 'linked-json'));
  fs.symlinkSync(world.pieceFile, path.join(pieces, 'marca-ejemplo', 'linked-json', 'piece.json'));
  const found = listPieces(world.weekDir);
  assert.deepEqual(found.map((e) => e.folder), ['2026-W46-marca-ejemplo-01']);
});

test('H5 contact-sheet survives a dangling symlink, and a malformed piece becomes an error card', async () => {
  world = makeWorld({ piece: { channels: 'instagram' }, brand: { cadence: { posts_per_week: 2, days: [], times: {} } }, extraPieces: [{ id: '2026-W46-marca-ejemplo-02', publish_at: '2026-11-10T12:30:00-03:00', copy: { instagram: 'Otra apertura muy distinta aqui. #a #b #c' } }] });
  fs.symlinkSync('/nonexistent/zzz', path.join(world.weekDir, 'pieces', 'dangling'));
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io), 0, io.errText);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.match(html, /2026-W46-marca-ejemplo-02/);
  assert.match(html, /2026-W46-marca-ejemplo-01/);

  // Things that used to throw while rendering.
  for (const bad of [{ copy: null, first_comment: 'x', media: 'post.png' }, { channels: { a: 1 }, copy: [] }, { media: [null, 5], channels: null }]) {
    fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), ...bad }));
    const io2 = makeIo({ world, mock: null });
    assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io2), 0, JSON.stringify(bad) + io2.errText);
  }
});

test('H5 qa reports a piece with non-array channels instead of crashing', () => {
  world = makeWorld({ piece: { channels: 'instagram' } });
  const r = runChecks({ weekDir: world.weekDir, brandsDir: world.brandsDir, now: NOW });
  assert.ok(r.pieces[0].errors.length > 0);
});

// ---------------------------------------------------------------- H6
test('H6 promote: a 200 with an error-shaped body is not success', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  await run(['draft', world.pieceFile], makeIo({ world, mock }));
  mock.on('PUT', /status$/, ({ send }) => send(200, { message: 'Post not found', statusCode: 400 }));
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /outcome unknown/);
  assert.equal(world.read().status, 'approved');
  assert.equal(mock.posts[0].state, 'DRAFT');
});

test('H6 promote: a body for another id, or with the wrong state, is not trusted either', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  await run(['draft', world.pieceFile], makeIo({ world, mock }));
  mock.on('PUT', /status$/, ({ send }) => send(200, { id: 'some-other-post', state: 'QUEUE' }), { times: 1 });
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 1);
  mock.on('PUT', /status$/, ({ send }) => send(200, { id: 'post-1', state: 'DRAFT' }), { times: 1 });
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 1);
});

test('H6 promote: a body that cannot prove it is confirmed by reading the post back', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  await run(['draft', world.pieceFile], makeIo({ world, mock }));
  mock.on('PUT', /status$/, ({ send, rec, state }) => {
    state.posts.find((p) => p.id === 'post-1').state = 'QUEUE';
    return send(200, {});
  });
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(world.read().status, 'scheduled');
});

// ---------------------------------------------------------------- skip branch
function seeded(state, over = {}) {
  world = makeWorld({ piece: { publish_at: FUTURE, ...over } });
  const hash = world.hash();
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), postiz: { post_ids: { instagram: 'seed-1' }, content_hashes: { instagram: hash }, state: 'draft' } }));
  mock.posts.push({ id: 'seed-1', publishDate: '2026-11-09T15:30:00.000Z', state, integration: { id: 'int-ig' } });
}

test('skip branch: only QUEUE counts as scheduled; PUBLISHED is recorded as published; anything else refuses', async () => {
  seeded('QUEUE');
  let r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(world.read().status, 'scheduled');
  world.cleanup();

  mock.posts.length = 0;
  seeded('PUBLISHED');
  r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(JSON.parse(r.out).results[0].outcome, 'published');
  assert.equal(world.read().status, 'published');
  world.cleanup();

  for (const state of ['ERROR', 'ARCHIVED', 'WEIRD']) {
    mock.posts.length = 0;
    seeded(state);
    r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, state);
    assert.equal(world.read().status, 'approved');
    world.cleanup();
  }
  assert.equal(mock.creates().length, 0);
});

// ---------------------------------------------------------------- QA race
test('QA never overwrites an approval that landed while the checks ran', () => {
  world = makeWorld({ piece: { status: 'qa-failed' } });
  const result = runChecks({ weekDir: world.weekDir, brandsDir: world.brandsDir, now: NOW });
  assert.equal(result.pieces[0].errors.length, 0);
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), status: 'approved', approval_note: 'h' }));
  const moves = applyStatusMoves(result);
  assert.equal(moves.size, 0);
  assert.equal(world.read().status, 'approved');
  assert.equal(world.read().approval_note, 'h');
});

// ---------------------------------------------------------------- env
test('env: http is only accepted for localhost, 127.0.0.1 and [::1]; the key must be plain ASCII', () => {
  const cfg = (url, key = 'abcdefgh') => () => loadConfig({ env: { POSTIZ_API_URL: url, POSTIZ_API_KEY: key }, home: '/nonexistent' });
  assert.throws(cfg('http://redes.example.com/api/public/v1'), /https/);
  assert.throws(cfg('http://127.0.0.1.evil.com/api'), /https/);
  assert.throws(cfg('ftp://localhost/x'), /https/);
  assert.equal(cfg('https://redes.example.com/api/public/v1')().apiUrl, 'https://redes.example.com/api/public/v1');
  for (const u of ['http://localhost:5000/api/public/v1', 'http://127.0.0.1:5000/x', 'http://[::1]:5000/x']) assert.ok(cfg(u)().apiKey, u);
  assert.throws(cfg('https://x.example.com', 'sk-abcdefgh—ijkl'), (e) => e.code === 2 && !e.message.includes('abcdefgh'));
  assert.throws(cfg('https://x.example.com', 'has space'), /printable ASCII/);
});

test('env: the chmod warning ends with a newline', () => {
  world = makeWorld();
  const dir = path.join(world.home, '.config', 'weekly-social');
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'postiz.env'), `POSTIZ_API_URL=${mock.url}\nPOSTIZ_API_KEY=${KEY}\n`);
  fs.chmodSync(path.join(dir, 'postiz.env'), 0o644);
  const lines = [];
  loadConfig({ env: {}, home: world.home, warn: (l) => lines.push(l) });
  assert.equal(lines.length, 1);
  assert.ok(lines[0].endsWith('\n'));
});

// ---------------------------------------------------------------- redaction
test('the key is scrubbed from list output and from verify output and schedule-log.json', async () => {
  world = makeWorld();
  mock.posts.push({ id: 'p1', publishDate: '2026-11-09T15:30:00.000Z', state: 'ERROR', error: `auth failed for ${KEY} (${JSON.stringify(KEY).slice(1, -1)})`, integration: { id: 'int-ig' } });
  const listed = await run(['list', '--from', '2026-11-01', '--to', '2026-11-30'], makeIo({ world, mock }));
  assert.equal(listed.code, 0);
  assert.ok(!listed.out.includes(KEY));
  assert.match(listed.out, /\[redacted\]/);

  world.cleanup();
  world = makeWorld({ piece: { status: 'scheduled', publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' } } });
  const v = await run(['verify', world.weekDir], makeIo({ world, mock, now: new Date('2026-11-09T15:31:00Z') }));
  assert.equal(v.code, 1);
  const logText = fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8');
  assert.ok(!logText.includes(KEY) && !v.err.includes(KEY) && !v.out.includes(KEY));
  assert.match(logText, /\[redacted\]/);
});

test('a non-ASCII key is a configuration error that does not echo the key', async () => {
  world = makeWorld();
  const io = makeIo({ world, mock, env: { POSTIZ_API_KEY: 'sk-abcdefgh—ijkl' } });
  const r = await run(['channels'], io);
  assert.equal(r.code, 2);
  assert.ok(!r.err.includes('abcdefgh'));
});

// ---------------------------------------------------------------- verify
const at = (iso) => new Date(iso);

test('verify: an unparseable piece is logged as failed and exits 1', async () => {
  world = makeWorld({ piece: { status: 'scheduled', publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' } } });
  mock.posts.push({ id: 'p1', publishDate: '2026-11-09T15:30:00.000Z', state: 'PUBLISHED', releaseURL: 'https://x/1', integration: { id: 'int-ig' } });
  const broken = path.join(world.weekDir, 'pieces', 'marca-ejemplo', '2026-W46-marca-ejemplo-02');
  fs.mkdirSync(broken, { recursive: true });
  fs.writeFileSync(path.join(broken, 'piece.json'), '{ nope');
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 1);
  const log = JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8'));
  assert.ok(log.entries.some((e) => e.postiz_state === 'UNREADABLE' && e.result === 'failed'));
});

test('verify: a failed list call leaves the pieces unverified, writes the log and exits 1', async () => {
  world = makeWorld({ piece: { status: 'scheduled', publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' } } });
  mock.on('GET', /^\/posts$/, ({ send }) => send(500, { m: 'down' }));
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 1);
  const log = JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8'));
  assert.equal(log.summary.unverified, 1);
  assert.equal(log.entries[0].result, 'unverified');
  assert.equal(world.read().status, 'scheduled', 'status untouched when nothing was verified');
});

test('verify: a truncated-looking list never turns "not found" into "failed"', async () => {
  world = makeWorld({ piece: { status: 'scheduled', publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' } } });
  mock.on('GET', /^\/posts$/, ({ send }) => send(200, { posts: [], hasMore: true }));
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 1);
  assert.equal(JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8')).entries[0].result, 'unverified');
  assert.equal(world.read().status, 'scheduled');
});

test('verify: a half-created piece (postiz.state partial) is watched and reported, without changing its status', async () => {
  world = makeWorld({ piece: { status: 'approved', channels: ['instagram', 'linkedin'], copy: { instagram: 'Hola equipo hoy', linkedin: 'Hola equipo' }, publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'partial' } } });
  mock.posts.push({ id: 'p1', publishDate: '2026-11-09T15:30:00.000Z', state: 'QUEUE', integration: { id: 'int-ig' } });
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T15:00:00Z') }));
  assert.equal(r.code, 1);
  const log = JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8'));
  assert.ok(log.entries.some((e) => e.channel === 'linkedin' && e.result === 'failed' && e.postiz_state === 'NO_POST_ID'));
  assert.equal(world.read().status, 'approved');
});

// ---------------------------------------------------------------- client lows
test('upload has its own 10 minute timeout, separate from the 30 second one', async () => {
  world = makeWorld();
  mock.delays['/upload'] = 300;
  mock.delays['/integrations'] = 300;
  const c = createClient({ baseUrl: mock.url, apiKey: KEY, timeoutMs: 100, sleep: async () => {} });
  const up = await c.upload(fs.readFileSync(path.join(dirOf(), 'post.png')), 'post.png');
  assert.match(up.id, /^media-/);
  await assert.rejects(() => c.listIntegrations(), /timed out/);
});

test('the public client does not expose raw request()', () => {
  assert.equal('request' in client(), false);
});

test('channel names that are Object.prototype keys are refused, not looked up', async () => {
  for (const name of ['constructor', '__proto__', 'toString', 'hasOwnProperty']) {
    world = makeWorld({ piece: { channels: [name], copy: { [name]: 'Hola equipo' }, publish_at: FUTURE } });
    const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
    assert.equal(r.code, 1, name);
    world.cleanup();
  }
  assert.equal(mock.requests.length, 0);
});

test('parseArgs: boolean flags take no value', () => {
  assert.deepEqual(parseArgs(['a', '--retry-unknown', 'b'], [], ['retry-unknown']), { _: ['a', 'b'], opts: { 'retry-unknown': true } });
  assert.throws(() => parseArgs(['--retry-unknown'], [], []), /unknown option/);
});

test('verify: a list body of the wrong shape marks the pieces unverified instead of crashing', async () => {
  world = makeWorld({ piece: { status: 'scheduled', publish_at: FUTURE, postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' } } });
  mock.on('GET', /^\/posts$/, ({ send }) => send(200, { statusCode: 500, message: 'internal' }));
  const r = await run(['verify', world.weekDir], makeIo({ world, mock, now: at('2026-11-09T16:00:00Z') }));
  assert.equal(r.code, 1);
  assert.match(r.err, /UNVERIFIED/);
  assert.equal(JSON.parse(fs.readFileSync(path.join(world.weekDir, 'schedule-log.json'), 'utf8')).entries[0].result, 'unverified');
});
