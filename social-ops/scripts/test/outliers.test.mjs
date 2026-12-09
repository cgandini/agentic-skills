import { test } from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { scoreAll, main } from '../outliers.mjs';
import { mad, median, robustZ } from '../lib/stats.mjs';
import { runMain } from '../lib/cli.mjs';

const SCRIPTS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const AS_OF = new Date('2026-11-04T00:00:00Z');

let n = 0;
const post = (over) => ({ id: `p${++n}`, account: 'a', format: 'reel', date: '2026-08-01', metric: 1000, paid: false, ...over });
function series(values, over = {}) {
  return values.map((metric, i) => post({ metric, date: `2026-08-${String(i + 1).padStart(2, '0')}`, ...over }));
}
const BASE = [1200, 950, 1100, 1500, 1000, 1300, 900, 1250];

test('stats: median, MAD and robust z', () => {
  assert.equal(median([3, 1, 2]), 2);
  assert.equal(median([4, 1, 2, 3]), 2.5);
  assert.equal(mad([1, 2, 3, 4, 100]), 1);
  assert.ok(Math.abs(robustZ(10, [1, 2, 3, 4, 5]) - (10 - 3) / (1.4826 * 1)) < 1e-9);
});

test('flags a post that is 3x the baseline and robustly far from it', () => {
  const posts = [...series(BASE), post({ id: 'star', metric: 5000, date: '2026-09-20' }), post({ id: 'normal', metric: 1150, date: '2026-09-21' })];
  const r = scoreAll(posts, { asOf: AS_OF });
  const star = r.find((x) => x.id === 'star');
  assert.equal(star.status, 'scored');
  assert.equal(star.flagged, true);
  assert.ok(star.outlier >= 3 && star.z >= 2);
  assert.equal(r.find((x) => x.id === 'normal').flagged, false);
});

test('needs both conditions: 3x with a wide spread is not flagged; high z but under 3x is not flagged', () => {
  const noisy = series([100, 5000, 200, 4000, 300, 6000, 150, 3000]);
  const r1 = scoreAll([...noisy, post({ id: 'x', metric: 4500, date: '2026-09-20' })], { asOf: AS_OF }).find((x) => x.id === 'x');
  assert.equal(r1.flagged, false, 'z is small because the baseline is noisy');
  const tight = series([1000, 1010, 990, 1005, 995, 1002, 998, 1001]);
  const r2 = scoreAll([...tight, post({ id: 'y', metric: 1500, date: '2026-09-20' })], { asOf: AS_OF }).find((x) => x.id === 'y');
  assert.ok(r2.z >= 2 && r2.outlier < 3);
  assert.equal(r2.flagged, false);
});

test('fewer than min-baseline earlier posts gives "insufficient", with no score', () => {
  const posts = [...series(BASE.slice(0, 5)), post({ id: 'q', metric: 9000, date: '2026-09-20' })];
  const q = scoreAll(posts, { asOf: AS_OF }).find((x) => x.id === 'q');
  assert.equal(q.status, 'insufficient');
  assert.equal(q.baseline_n, 5);
  assert.ok(!('outlier' in q) && !('z' in q));
  const lowered = scoreAll(posts, { asOf: AS_OF, minBaseline: 5 }).find((x) => x.id === 'q');
  assert.equal(lowered.status, 'scored');
});

test('MAD = 0 does not divide by zero: z is null, not Infinity or NaN, and the output stays valid JSON', () => {
  const flat = series(Array(9).fill(1000));
  const r = scoreAll([...flat, post({ id: 'f', metric: 4000, date: '2026-09-20' })], { asOf: AS_OF }).find((x) => x.id === 'f');
  assert.equal(r.status, 'scored');
  assert.equal(r.z, null);
  assert.equal(r.flagged, false);
  assert.equal(r.outlier, 4);
  assert.match(r.note, /MAD is 0/);
  const text = JSON.stringify(r);
  assert.ok(!/Infinity|NaN/.test(text));
  assert.equal(robustZ(5, [2, 2, 2, 2]), null);
});

test('baseline excludes paid posts, the post itself, other formats and accounts, and posts under 7 days old', () => {
  const posts = [
    ...series(BASE),
    ...series([50000, 60000, 70000], { paid: true, date: '2026-08-20' }).map((p, i) => ({ ...p, date: `2026-08-2${i}` })),
    post({ metric: 1, format: 'static', date: '2026-08-15' }),
    post({ metric: 1, account: 'other', date: '2026-08-15' }),
    post({ id: 'recent', metric: 1, date: '2026-10-31' }),
    post({ id: 'target', metric: 1100, date: '2026-10-01' }),
  ];
  const t = scoreAll(posts, { asOf: AS_OF }).find((x) => x.id === 'target');
  assert.equal(t.baseline_n, 8);
  assert.equal(t.baseline, median(BASE));
  // A post with a later date is never part of an earlier post's baseline.
  const first = scoreAll(posts, { asOf: AS_OF }).find((x) => x.id === posts[0].id);
  assert.equal(first.status, 'insufficient');
});

test('baseline age is measured from --as-of: a post 6 days old is not in, one 7 days old is', () => {
  const posts = [...series(BASE.slice(0, 7)), post({ id: 'edge', metric: 1000, date: '2026-10-28' }), post({ id: 't', metric: 1000, date: '2026-10-30' })];
  assert.equal(scoreAll(posts, { asOf: new Date('2026-11-03T00:00:00Z') }).find((x) => x.id === 't').baseline_n, 7);
  assert.equal(scoreAll(posts, { asOf: new Date('2026-11-04T00:00:00Z') }).find((x) => x.id === 't').baseline_n, 8);
});

test('uses only the 20 most recent eligible posts', () => {
  const old = series(Array(10).fill(10), { account: 'z' });
  const recent = Array.from({ length: 20 }, (_, i) => post({ account: 'z', metric: 1000, date: `2026-09-${String(i + 1).padStart(2, '0')}` }));
  const t = post({ account: 'z', id: 'tt', metric: 1000, date: '2026-10-10' });
  const r = scoreAll([...old.map((p, i) => ({ ...p, date: `2026-07-${String(i + 1).padStart(2, '0')}` })), ...recent, t], { asOf: AS_OF }).find((x) => x.id === 'tt');
  assert.equal(r.baseline_n, 20);
  assert.equal(r.baseline, 1000);
});

test('paid and invalid posts are labelled, not scored', () => {
  const r = scoreAll([post({ id: 'pd', paid: true }), post({ id: 'bad', metric: 'lots' }), post({ id: 'zero', metric: 0 }), post({ id: 'nodate', date: 'soon' })], { asOf: AS_OF });
  assert.deepEqual(r.map((x) => x.status), ['paid', 'invalid', 'invalid', 'invalid']);
});

test('CLI: prints valid JSON for the fixture, and exits 2 on bad input', async () => {
  const ok = spawnSync(process.execPath, [path.join(SCRIPTS, 'outliers.mjs'), path.join(SCRIPTS, 'test/fixtures/posts.json')], { encoding: 'utf8' });
  assert.equal(ok.status, 0, ok.stderr);
  const out = JSON.parse(ok.stdout);
  assert.deepEqual(out.flagged, ['p13']);
  assert.ok(out.results.some((r) => r.status === 'insufficient'));
  assert.ok(out.results.some((r) => r.note && /MAD is 0/.test(r.note)));
  const bad = spawnSync(process.execPath, [path.join(SCRIPTS, 'outliers.mjs')], { encoding: 'utf8' });
  assert.equal(bad.status, 2);
  const badOpt = spawnSync(process.execPath, [path.join(SCRIPTS, 'outliers.mjs'), 'x.json', '--min-baseline', 'abc'], { encoding: 'utf8' });
  assert.equal(badOpt.status, 2);
  const io = { out() {}, err() {}, now: () => AS_OF };
  assert.equal(await runMain(main, ['/nonexistent/posts.json'], io), 2);
});
