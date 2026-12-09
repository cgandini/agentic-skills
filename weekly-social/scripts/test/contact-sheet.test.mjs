import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { main } from '../contact-sheet.mjs';
import { runMain } from '../lib/cli.mjs';
import { makeIo, makeWorld } from '../support/helpers.mjs';

let world;
afterEach(() => world?.cleanup());

async function sheet(w) {
  const io = makeIo({ world: w, mock: null });
  const code = await runMain((a, i) => main(a, i), [w.weekDir], io);
  return { code, html: code === 0 ? fs.readFileSync(path.join(w.weekDir, 'review.html'), 'utf8') : '', io };
}

test('escapes all text as HTML', async () => {
  world = makeWorld({
    piece: {
      copy: { instagram: 'Hola <script>alert(1)</script> & "comillas" #a #b #c' },
      hypothesis: '<img src=x onerror=alert(2)>',
      real_fact: "O'Brien <b>bold</b>",
      pillar: '</h3><h1>x',
    },
  });
  const { html } = await sheet(world);
  assert.ok(!html.includes('<script>alert(1)'));
  assert.ok(!html.includes('<img src=x'));
  assert.ok(!html.includes('<b>bold</b>'));
  assert.match(html, /&lt;script&gt;alert\(1\)&lt;\/script&gt; &amp; &quot;comillas&quot;/);
  assert.match(html, /O&#39;Brien &lt;b&gt;bold&lt;\/b&gt;/);
});

test('self-contained: relative media links, no external requests', async () => {
  world = makeWorld();
  const { html } = await sheet(world);
  assert.match(html, /<img src="pieces\/marca-ejemplo\/2026-W46-marca-ejemplo-01\/post\.png"/);
  assert.doesNotMatch(html, /(src|href)="(https?:)?\/\//);
  assert.doesNotMatch(html, /<link|<script|@import|url\(/);
  assert.match(html, /Hola|Horneamos/);
});

test('grouped by brand, tier A first inside each, with goal, hypothesis, real fact and QA result', async () => {
  world = makeWorld({
    brand: { cadence: { posts_per_week: 2, days: [], times: {} } },
    piece: { id: '2026-W46-marca-ejemplo-01', risk_tier: 'B', publish_at: '2026-11-09T12:30:00-03:00' },
    extraPieces: [{ id: '2026-W46-marca-ejemplo-02', risk_tier: 'A', publish_at: '2026-11-10T12:30:00-03:00', real_fact: '', copy: { instagram: 'Otra apertura completamente distinta aqui. #a #b #c' } }],
  });
  const { html } = await sheet(world);
  assert.ok(html.indexOf('marca-ejemplo-02') < html.indexOf('marca-ejemplo-01 '), 'tier A before tier B');
  assert.match(html, /<h2>marca-ejemplo<\/h2>/);
  assert.match(html, /<dt>Goal<\/dt><dd>saves<\/dd>/);
  assert.match(html, /Hypothesis/);
  assert.match(html, /The bakery baked 31 batches/);
  assert.match(html, /FAIL: real_fact is empty/);
  assert.match(html, /class="fail-text">FAIL<\/strong>/);
});

test('does not change any piece', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  const before = fs.readFileSync(world.pieceFile, 'utf8');
  await sheet(world);
  assert.equal(fs.readFileSync(world.pieceFile, 'utf8'), before);
});

test('usage: missing dir exits 2', async () => {
  world = makeWorld();
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => main(a, i), [path.join(world.root, 'nope')], io), 2);
});
