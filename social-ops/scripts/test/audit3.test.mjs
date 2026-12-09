// Tests for the third audit. Each one fails if its fix is removed.
import { test, beforeEach, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { main as postiz } from '../postiz.mjs';
import { main as approveMain } from '../approve.mjs';
import { main as qaMain } from '../qa.mjs';
import { main as contactSheet } from '../contact-sheet.mjs';
import { runMain } from '../lib/cli.mjs';
import { acquireLock } from '../lib/lock.mjs';
import { runChecks } from '../lib/qa-checks.mjs';
import { publishPiece } from '../lib/publish.mjs';
import { createClient } from '../lib/postiz-client.mjs';
import { baseBrand, KEY, NOW, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

const FUTURE = '2026-11-09T12:30:00-03:00'; // 2026-11-09T15:30:00Z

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
const lockFile = () => path.join(dirOf(), '.publish.lock');
const readJ = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const brandFile = () => path.join(world.brandsDir, 'marca-ejemplo', 'brand.json');
const withProfile = (profile) => { mock.integrations = mock.integrations.map((i) => ({ ...i, profile })); };
const channels = (instagram) => ({ ...baseBrand().channels, instagram: { ...baseBrand().channels.instagram, ...instagram } });
const approve = async (extra) => {
  const io = makeIo({ world, mock: null });
  const code = await runMain((a, i) => approveMain(a, i), extra, io);
  return { code, out: io.outText, err: io.errText };
};
const qa = async () => {
  const io = makeIo({ world, mock: null });
  const code = await runMain((a, i) => qaMain(a, i), [world.weekDir], io);
  return { code, out: io.outText, err: io.errText };
};
const deadPid = () => spawnSync(process.execPath, ['-e', '0']).pid;
const plantLock = (pid) => fs.writeFileSync(lockFile(), JSON.stringify({ pid, time: new Date().toISOString(), token: 'planted' }));

// ---------------------------------------------------------------- 1. destination
test('D1 a profile that is not the brand handle is refused before any request that writes', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  withProfile('someone_else');
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /someone_else/);
  assert.match(r.err, /@x/, 'names both values');
  assert.equal(mock.count('POST', '/posts'), 0);
  assert.equal(mock.count('POST', '/upload'), 0);
  assert.equal(world.read().status, 'approved');
});

test('D1 handles compare without @ and without case', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE }, brand: { channels: channels({ handle: '@Foo.Bar' }) } });
  world.approve();
  withProfile('foo.bar');
  assert.equal((await run(['schedule', world.pieceFile], makeIo({ world, mock }))).code, 0);
  assert.equal(mock.creates().length, 1);
});

test('D1 no profile, or no handle, is refused naming both values; handle_check false is the only way around', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  withProfile(undefined);
  let r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /Postiz profile is absent and brand\.json handle is "@x"/);
  assert.equal(mock.creates().length, 0);
  world.cleanup();

  // handle null in brand.json, profile present
  world = makeWorld({ piece: { publish_at: FUTURE }, brand: { channels: channels({ handle: null }) } });
  world.approve();
  withProfile('anyone');
  r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 1);
  assert.match(r.err, /Postiz profile is "anyone" and brand\.json handle is null/);
  assert.equal(mock.creates().length, 0);

  // handle_check: false on that channel lets it through
  const b = readJ(brandFile());
  b.channels.instagram.handle_check = false;
  fs.writeFileSync(brandFile(), JSON.stringify(b));
  world.approve();
  r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.equal(mock.creates().length, 1);
});

test('D1 handle_check false lets a mismatched profile through, but only after the owner re-approves', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  withProfile('someone_else');
  const b = readJ(brandFile());
  b.channels.instagram.handle_check = false;
  fs.writeFileSync(brandFile(), JSON.stringify(b));
  const refused = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(refused.code, 1, 'switching the destination check off after the ok changes what was approved');
  assert.match(refused.err, /changed after the owner approved it/);
  assert.equal(mock.creates().length, 0);
  world.approve(); // a new "ok" in the chat
  const r = await run(['schedule', world.pieceFile], makeIo({ world, mock }));
  assert.equal(r.code, 0, r.err);
  assert.doesNotMatch(r.err, /changed after approval/);
  assert.equal(mock.creates().length, 1);
});

test('D1 contact sheet shows the handle and integration id of every channel on the card', async () => {
  world = makeWorld({ brand: { channels: channels({ handle: '@panaderia.ejemplo', postiz_integration_id: 'int-ig-123' }) } });
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io), 0);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.match(html, /instagram<\/strong>: handle <code>@panaderia\.ejemplo<\/code>, integration id <code>int-ig-123<\/code>/);
});

// ---------------------------------------------------------------- 2. forbidden terms
const check = (w) => runChecks({ weekDir: w.weekDir, brandsDir: w.brandsDir, now: NOW });

test('F1 forbidden_terms are machine-checked; the prose `forbidden` is not', () => {
  const copy = { instagram: 'Todo GRATIS esta semana. #a #b #c' };
  world = makeWorld({ brand: { forbidden: ['gratis'], forbidden_terms: [] }, piece: { copy, status: 'draft' } });
  assert.deepEqual(check(world).pieces[0].errors, [], 'prose alone matches nothing');
  world.cleanup();
  world = makeWorld({ brand: { forbidden: [], forbidden_terms: ['gratis'] }, piece: { copy, status: 'draft' } });
  assert.match(check(world).pieces[0].errors.join('\n'), /uses forbidden: gratis/);
});

test('F1 a brand without forbidden_terms gets a warning; a malformed one fails its pieces', () => {
  world = makeWorld({ brand: { forbidden_terms: undefined }, piece: { status: 'draft' } });
  let r = check(world);
  assert.match(r.brands['marca-ejemplo'].notes.warnings.join('\n'), /no forbidden_terms/);
  assert.deepEqual(r.pieces[0].errors, []);
  world.cleanup();
  world = makeWorld({ brand: { forbidden_terms: 'gratis' }, piece: { status: 'draft' } });
  r = check(world);
  assert.match(r.pieces[0].errors.join('\n'), /forbidden_terms must be an array/);
});

test('F1 the review sheet shows each brand\'s forbidden prose in a collapsed block', async () => {
  world = makeWorld({ brand: { forbidden: ['claims: cero costos <b>x</b>'], forbidden_terms: ['cero costos'] } });
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io), 0);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.match(html, /<details class="rules">/);
  assert.doesNotMatch(html, /<details class="rules" open/);
  assert.match(html, /claims: cero costos &lt;b&gt;x&lt;\/b&gt;/);
  assert.match(html, /<code>cero costos<\/code>/);
});

// ---------------------------------------------------------------- 3. re-approval
test('R1 --revoke moves approved to draft, clears the approval, and the piece can be approved again', async () => {
  world = makeWorld({ piece: { approved_at: '2026-11-03T10:00:00.000Z', approval_note: 'ok', approved_hash: 'f'.repeat(64) } });
  const r = await approve(['--revoke', world.pieceFile]);
  assert.equal(r.code, 0, r.err);
  const p = world.read();
  assert.equal(p.status, 'draft');
  assert.ok(!('approved_hash' in p) && !('approved_at' in p) && !('approval_note' in p) && !('approved_content_hash' in p));
  assert.ok(!fs.existsSync(lockFile()), 'lock released');

  // edit, then the normal road back: a new ok in the chat
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...p, copy: { instagram: 'Otra versión del texto. #a #b #c' } }));
  assert.equal((await qa()).code, 0);
  assert.equal(world.read().status, 'qa-passed');
  const a = await approve([world.pieceFile, '--note', 'ok, la nueva versión', '--brands-dir', world.brandsDir]);
  assert.equal(a.code, 0, a.err);
  assert.equal(world.read().status, 'approved');
  assert.equal(world.read().approval_note, 'ok, la nueva versión');
});

test('R1 --revoke is refused while Postiz holds a post, and for a piece that is not approved', async () => {
  world = makeWorld();
  const p = world.read();
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...p, postiz: { post_ids: { instagram: 'post-9' }, state: 'draft' } }));
  let r = await approve(['--revoke', world.pieceFile]);
  assert.equal(r.code, 1);
  assert.match(r.err, /delete the post in Postiz first/i);
  assert.equal(world.read().status, 'approved');

  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...p, status: 'qa-passed' }));
  r = await approve(['--revoke', world.pieceFile]);
  assert.equal(r.code, 1);
  assert.match(r.err, /only an approved piece/);
});

test('R1 --revoke usage: it takes the piece and nothing else', async () => {
  world = makeWorld();
  assert.equal((await approve(['--revoke'])).code, 2);
  assert.equal((await approve(['--revoke', world.pieceFile, '--hash', 'abcdefabcdef'])).code, 2);
  assert.equal((await approve(['--revoke', world.pieceFile, '--note', 'x'])).code, 2);
  assert.equal(world.read().status, 'approved');
});

test('R1 qa no longer fails an approved piece edited after approval: status stays approved', async () => {
  world = makeWorld();
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), copy: { instagram: 'Texto cambiado después de aprobar. #a #b #c' } }));
  const r = await qa();
  assert.equal(r.code, 0, r.err);
  assert.equal(world.read().status, 'approved');
  assert.doesNotMatch(fs.readFileSync(path.join(world.weekDir, 'qa-report.md'), 'utf8'), /hash drift/);
});

// ---------------------------------------------------------------- 4. locks
const scheduledWorld = (over = {}) => {
  world = makeWorld();
  const p = world.read();
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...p, status: 'scheduled', postiz: { post_ids: { instagram: 'p1' }, state: 'scheduled' }, ...over }));
  mock.posts.push({ id: 'p1', publishDate: new Date(p.publish_at).toISOString(), state: 'QUEUE', integration: { id: 'int-ig' } });
};
const verify = (now = NOW) => run(['verify', world.weekDir], makeIo({ world, mock, now }));
const logOf = () => readJ(path.join(world.weekDir, 'schedule-log.json'));

test('L1 verify skips a piece locked by a live run: reported as skipped, not an error, nothing touched', async () => {
  scheduledWorld();
  plantLock(process.pid);
  const before = fs.readFileSync(world.pieceFile, 'utf8');
  const r = await verify();
  assert.equal(r.code, 0, r.err);
  assert.match(r.err, /SKIPPED/);
  const log = logOf();
  assert.equal(log.summary.skipped, 1);
  assert.equal(log.entries[0].result, 'skipped');
  assert.equal(fs.readFileSync(world.pieceFile, 'utf8'), before);
  assert.equal(mock.count('GET', '/posts'), 0);
  assert.equal(readJ(lockFile()).token, 'planted', 'the other run\'s lock is untouched');
});

test('L1 verify follows the lock rules: a dead pid is taken over and the lock is released', async () => {
  scheduledWorld();
  plantLock(deadPid());
  const r = await verify();
  assert.equal(r.code, 0, r.err);
  assert.equal(logOf().summary.pending, 1);
  assert.ok(!fs.existsSync(lockFile()));
});

test('L1 verify and a running publish do not deadlock: publish holds the lock, verify skips, publish finishes', async () => {
  world = makeWorld({ piece: { publish_at: FUTURE } });
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), postiz: { post_ids: {}, state: 'partial' } })); // verify looks at partial pieces
  mock.delays['/posts'] = 200;
  const client = () => createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async () => {} });
  const publishing = publishPiece({ pieceFile: world.pieceFile, mode: 'schedule', brandsDir: world.brandsDir, getClient: client, now: NOW });
  await new Promise((r) => setTimeout(r, 80));
  assert.ok(fs.existsSync(lockFile()), 'publish is holding the lock');
  const r = await verify();
  assert.equal(r.code, 0, r.err);
  assert.equal(logOf().entries[0].result, 'skipped');
  const out = await publishing;
  assert.equal(out.ok, true);
  assert.ok(!fs.existsSync(lockFile()));
});

test('L1 verify no longer warns `drift`: a scheduled or published piece edited later is not compared with any hash', async () => {
  scheduledWorld();
  fs.writeFileSync(world.pieceFile, JSON.stringify({ ...world.read(), copy: { instagram: 'Cambiado cuando ya estaba programado. #a #b #c' } }));
  const r = await verify();
  assert.equal(r.code, 0, r.err);
  assert.deepEqual(logOf().warnings, []);
  assert.doesNotMatch(r.err, /drift/);
  assert.equal(world.read().status, 'scheduled');
});

test('L2 qa skips a piece locked by a live run: status unchanged, reported as skipped, exit 0', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  plantLock(process.pid);
  const r = await qa();
  assert.equal(r.code, 0, r.err);
  assert.equal(world.read().status, 'draft');
  assert.match(fs.readFileSync(path.join(world.weekDir, 'qa-report.md'), 'utf8'), /skipped: another publish is running/);
  assert.match(r.out, /1 skipped/);
  assert.equal(readJ(lockFile()).token, 'planted');
});

test('L2 qa moves a piece whose lock holder is dead, and releases the lock', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  plantLock(deadPid());
  assert.equal((await qa()).code, 0);
  assert.equal(world.read().status, 'qa-passed');
  assert.ok(!fs.existsSync(lockFile()));
});

test('L2 qa writes its report before it moves any status', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  fs.chmodSync(dirOf(), 0o555); // the status move cannot write here
  try {
    const r = await qa();
    assert.notEqual(r.code, 0);
    assert.ok(fs.existsSync(path.join(world.weekDir, 'qa-report.md')), 'report exists although the move failed');
  } finally {
    fs.chmodSync(dirOf(), 0o755);
  }
  assert.equal(world.read().status, 'draft');
});

// ---------------------------------------------------------------- 5. lead across 429 waits
test('B1 a 429 wait that eats the 5-minute lead stops the retry: the post is not sent late, and no intent is left', async () => {
  const at = new Date(NOW.getTime() + 6 * 60_000).toISOString();
  world = makeWorld({ piece: { publish_at: at } });
  let slept = 0;
  mock.on('POST', /^\/posts$/, ({ res }) => { res.writeHead(429, { 'Retry-After': '90' }); res.end('{}'); return true; });
  const out = await publishPiece({
    pieceFile: world.pieceFile,
    mode: 'schedule',
    brandsDir: world.brandsDir,
    getClient: () => createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async (ms) => { slept += ms; } }),
    now: () => new Date(NOW.getTime() + slept),
  });
  assert.equal(out.ok, false);
  assert.match(out.results[0].detail, /no longer more than 5 minutes ahead/);
  assert.equal(mock.creates().length, 1, 'only the first attempt (the 429) reached the server');
  assert.deepEqual(world.read().postiz.intent || {}, {}, 'a refusal before sending leaves no unresolved intent');
  assert.equal(world.read().status, 'approved');
});

test('B1 the beforeSend callback runs before every attempt of a write, and never for a GET', async () => {
  let n = 0;
  mock.on('POST', /^\/posts$/, ({ res }) => { res.writeHead(429, { 'Retry-After': '1' }); res.end('{}'); return true; }, { times: 2 });
  const c = createClient({ baseUrl: mock.url, apiKey: KEY, sleep: async () => {} });
  await c.createPost({ type: 'draft', date: FUTURE, posts: [] }, { beforeSend: () => { n++; } }).catch(() => {});
  assert.equal(n, 3, 'attempt 1, the retry after the 429, and the one after that');
  await c.listIntegrations();
  assert.equal(n, 3);
});

// ---------------------------------------------------------------- redirects
test('X1 redirects are refused: fetch gets redirect:"error" and a 302 is not followed', async () => {
  const seen = [];
  const spy = (url, init) => { seen.push(init.redirect); return globalThis.fetch(url, init); };
  mock.on('GET', /^\/integrations$/, ({ res }) => { res.writeHead(302, { Location: '/public/v1/elsewhere' }); res.end(); return true; });
  const c = createClient({ baseUrl: mock.url, apiKey: KEY, fetchImpl: spy, sleep: async () => {} });
  await assert.rejects(() => c.listIntegrations());
  assert.ok(seen.length >= 1 && seen.every((x) => x === 'error'));
  assert.equal(mock.requests.filter((r) => r.path === '/elsewhere').length, 0, 'the Authorization header never followed a redirect');
});
