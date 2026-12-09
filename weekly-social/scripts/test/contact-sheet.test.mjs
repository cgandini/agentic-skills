import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { main } from '../contact-sheet.mjs';
import { runMain } from '../lib/cli.mjs';
import { makeIo, makeWorld, basePiece } from '../support/helpers.mjs';
import {
  describeSlot, formatRange, offsetLabel, normalizeLang, readReviewSettings, statusWord, relativeDay,
} from '../lib/review-format.mjs';

let world;
afterEach(() => world?.cleanup());

const BRAND = basePiece().brand;
const ID = (n) => basePiece().id.replace(/-01$/, `-${n}`);
const AR = 'America/Argentina/Buenos_Aires';

async function sheet(w) {
  const io = makeIo({ world: w, mock: null });
  const code = await runMain((a, i) => main(a, i), [w.weekDir], io);
  return { code, html: code === 0 ? fs.readFileSync(path.join(w.weekDir, 'review.html'), 'utf8') : '', io };
}

// Plain text of the page, so assertions read like what the owner sees.
const text = (html) => html.replace(/<style>[\s\S]*?<\/style>/, '').replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&');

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
  assert.match(html, new RegExp(`<img src="pieces/${BRAND}/${ID('01')}/post\\.png"`));
  assert.doesNotMatch(html, /(src|href)="(https?:)?\/\//);
  assert.doesNotMatch(html, /<link|<script|@import|url\(/);
  assert.match(html, /Hola|Reservamos|Horneamos/);
});

test('grouped by brand, strictly chronological (tier A is a badge, not the order), Spanish labels', async () => {
  world = makeWorld({
    brand: { cadence: { posts_per_week: 2, days: [], times: {} } },
    piece: { id: ID('01'), risk_tier: 'B', publish_at: '2026-11-09T12:30:00-03:00' },
    extraPieces: [{ id: ID('02'), risk_tier: 'A', publish_at: '2026-11-10T12:30:00-03:00', real_fact: '', copy: { instagram: 'Otra apertura completamente distinta aqui. #a #b #c' } }],
  });
  const { html } = await sheet(world);
  const t = text(html);
  assert.ok(html.indexOf(`${ID('01')}<`) < html.indexOf(`${ID('02')}<`), 'earlier piece first, even though the later one is tier A');
  assert.match(html, /<section class="brand"><h2>/);
  assert.match(html, /<dt>Objetivo<\/dt><dd>Guardados<\/dd>/);
  assert.match(t, /Pilar/);
  assert.match(t, /Hipótesis/);
  assert.match(t, /Dato real/);
  assert.match(t, /Texto para Instagram/);
  assert.match(html, /<span class="pill s-tier">Revisar con cuidado<\/span>/);
  assert.equal((html.match(/Revisar con cuidado/g) || []).length, 1, 'only the tier A piece has the badge');
  assert.match(t, /Problema: real_fact is empty/);
  assert.match(html, /class="pill s-red">Tiene problemas \(1\)<\/span>/);
  assert.match(html, /class="pill s-green">Control OK<\/span>/);
  assert.match(html, /<html lang="es">/);
});

test('day and time in the owner time zone (Buenos Aires): title, day heading, agenda and header', async () => {
  world = makeWorld({
    brand: { cadence: { posts_per_week: 2, days: [], times: {} } },
    piece: { id: ID('01'), publish_at: '2026-11-09T12:30:00-03:00' },
    extraPieces: [{ id: ID('02'), format: 'story', media: ['story.png'], copy: { instagram: '' }, publish_at: '2026-11-10T21:00:00-03:00' }],
  });
  const { html } = await sheet(world);
  const t = text(html);
  assert.match(html, /<p class="when">Lunes 9 · 12:30<\/p>/);
  assert.match(html, /<p class="what">Post · Instagram<\/p>/);
  assert.match(html, /<h3 class="day-h">Lunes 9 de noviembre<\/h3>/);
  assert.match(html, /<h3 class="day-h">Martes 10 de noviembre<\/h3>/);
  assert.match(t, /Lun 9 · 12:30 · Post · Instagram/);
  assert.match(t, /Mar 10 · 21:00 · Historia · Instagram/);
  assert.match(html, /<h1>Revisión de la semana 46 · 9 al 10 de noviembre<\/h1>/);
  assert.match(t, /2 piezas: 1 post y 1 historia/);
  assert.doesNotMatch(t, /en su zona/, 'same offset as the owner: no note');
  // The agenda links to each card.
  const anchors = [...html.matchAll(/<a href="#(p\d+)">/g)].map((m) => m[1]);
  assert.equal(anchors.length, 2);
  for (const a of anchors) assert.match(html, new RegExp(`<article class="card[^"]*" id="${a}">`));
  // Stories look different: a chip and a story card.
  assert.match(html, /<article class="card story[^"]*" id="p2">/);
  assert.match(html, /<span class="pill s-violet">Historia<\/span>/);
});

test('a piece written in another offset (-05:00) shows the owner time plus a note with its own time', async () => {
  world = makeWorld({ piece: { publish_at: '2026-11-09T08:00:00-05:00' } });
  const { html } = await sheet(world);
  assert.match(html, /<p class="when">Lunes 9 · 10:00 <span class="zone">\(08:00 en su zona, UTC−5\)<\/span><\/p>/);
});

test('"hoy" and "mañana" are relative to now in the owner time zone', async () => {
  // NOW is 2026-11-04T16:30Z: Wednesday 4, 13:30 in Buenos Aires.
  world = makeWorld({
    brand: { cadence: { posts_per_week: 3, days: [], times: {} } },
    piece: { id: ID('01'), publish_at: '2026-11-04T20:00:00-03:00' },
    extraPieces: [
      // 01:30 UTC on the 5th is still the 4th in Buenos Aires.
      { id: ID('02'), publish_at: '2026-11-05T01:30:00Z', copy: { instagram: 'Segunda pieza distinta de la primera. #a #b #c' } },
      { id: ID('03'), publish_at: '2026-11-05T09:00:00-03:00', copy: { instagram: 'Tercera pieza tambien distinta. #a #b #c' } },
    ],
  });
  const { html } = await sheet(world);
  assert.match(html, /<p class="when">Hoy, miércoles 4 · 20:00<\/p>/);
  assert.match(html, /<p class="when">Hoy, miércoles 4 · 22:30 <span class="zone">\(01:30 en su zona, UTC\)<\/span><\/p>/);
  assert.match(html, /<p class="when">Mañana, jueves 5 · 09:00<\/p>/);
  assert.match(html, /<h3 class="day-h">Miércoles 4 de noviembre<span class="pill s-today">hoy<\/span><\/h3>/);
  assert.match(html, /<h3 class="day-h">Jueves 5 de noviembre<span class="pill s-tomorrow">mañana<\/span><\/h3>/);
  assert.equal(relativeDay(new Date('2026-11-06T12:00:00Z'), new Date('2026-11-04T16:30:00Z'), AR), null);
});

test('status in words with color; unknown values shown as they are', async () => {
  world = makeWorld({
    brand: { cadence: { posts_per_week: 4, days: [], times: {} } },
    piece: { id: ID('01'), status: 'draft', publish_at: '2026-11-09T12:30:00-03:00' },
    extraPieces: [
      { id: ID('02'), status: 'qa-passed', publish_at: '2026-11-10T12:30:00-03:00', copy: { instagram: 'Segunda pieza distinta de la primera. #a #b #c' } },
      { id: ID('03'), status: 'scheduled', publish_at: '2026-11-11T12:30:00-03:00', copy: { instagram: 'Tercera pieza tambien distinta. #a #b #c' } },
      { id: ID('04'), status: 'en-pausa', publish_at: '2026-11-12T12:30:00-03:00', copy: { instagram: 'Cuarta pieza otra apertura. #a #b #c' } },
    ],
  });
  const { html } = await sheet(world);
  assert.match(html, /class="pill s-grey">Borrador</);
  assert.match(html, /class="pill s-blue">Lista para aprobar</);
  assert.match(html, /class="pill s-green">Programada</);
  assert.match(html, /class="pill s-grey">en-pausa</);
  assert.equal(statusWord('approved', 'es'), 'Aprobada');
  assert.equal(statusWord('qa-passed', 'en'), 'Ready to approve');
});

test('English from config.json (language, timezone)', async () => {
  world = makeWorld({ piece: { status: 'qa-passed', publish_at: '2026-11-09T12:30:00-03:00' } });
  fs.writeFileSync(path.join(world.redes, 'config.json'), JSON.stringify({ language: 'en-US', timezone: 'America/New_York' }));
  const { html } = await sheet(world);
  const t = text(html);
  assert.match(html, /<html lang="en">/);
  assert.match(html, /<p class="when">Monday 9 · 10:30 <span class="zone">\(12:30 in its zone, UTC−3\)<\/span><\/p>/);
  assert.match(html, /<h3 class="day-h">Monday, November 9<\/h3>/);
  assert.match(html, /<h1>Week 46 review · November 9<\/h1>/);
  assert.match(t, /Mon 9 · 10:30 · Post · Instagram/);
  assert.match(t, /Ready to approve/);
  assert.match(t, /Check OK/);
  assert.match(t, /Destination \(account and Postiz id\)/);
  assert.match(t, /Text for Instagram/);
  assert.match(html, /<dt>Goal<\/dt><dd>Saves<\/dd>/);
  assert.match(t, /1 piece · all pass the check/);
  assert.doesNotMatch(t, /Objetivo|Destino|Borrador/);
});

test('English "today", and the Spanish default when config.json is broken', async () => {
  world = makeWorld({ piece: { publish_at: '2026-11-04T20:00:00-03:00' } });
  fs.writeFileSync(path.join(world.redes, 'config.json'), JSON.stringify({ language: 'en', timezone: AR }));
  const { html } = await sheet(world);
  assert.match(html, /<p class="when">Today, Wednesday 4 · 20:00<\/p>/);
  assert.match(html, /<span class="pill s-today">today<\/span>/);
  fs.writeFileSync(path.join(world.redes, 'config.json'), '{ roto');
  const r = await sheet(world);
  assert.equal(r.code, 0);
  assert.match(r.html, /<p class="when">Hoy, miércoles 4 · 20:00<\/p>/);
  assert.match(r.io.errText, /config\.json could not be read/);
});

test('a malformed piece renders an error card and the rest of the page still renders', async () => {
  world = makeWorld({
    brand: { cadence: { posts_per_week: 3, days: [], times: {} } },
    extraPieces: [{ id: ID('02'), channels: 5, copy: 'not an object', media: [], publish_at: 'el lunes' }],
  });
  const broken = path.join(world.weekDir, 'pieces', BRAND, 'roto');
  fs.mkdirSync(broken, { recursive: true });
  fs.writeFileSync(path.join(broken, 'piece.json'), '{ "id": ');
  const { code, html } = await sheet(world);
  const t = text(html);
  assert.equal(code, 0);
  assert.match(t, /No se puede mostrar: piece\.json is not valid JSON/);
  assert.match(html, /<p class="when">Sin fecha de publicación<\/p>/);
  assert.match(html, /<h3 class="day-h">Sin fecha<\/h3>/);
  assert.match(html, /<p class="when">Lunes 9 · 12:30<\/p>/, 'the good piece is still there');
  assert.match(t, /3 piezas/);
  assert.ok(html.trimEnd().endsWith('</html>'));
});

test('destination (account, Postiz id, unchecked handle, unknown channel) is on every card', async () => {
  world = makeWorld({
    brand: {
      cadence: { posts_per_week: 2, days: [], times: {} },
      channels: {
        instagram: { handle: '@cuenta.real', postiz_integration_id: 'int-ig', status: 'connected', handle_check: false },
        linkedin: { handle: 'pagina', postiz_integration_id: 'int-li', status: 'connected' },
      },
    },
    piece: { id: ID('01'), channels: ['instagram', 'linkedin'], copy: { instagram: 'Reservamos 31 canchas. #a #b #c', linkedin: 'Reservamos 31 canchas.' } },
    extraPieces: [{ id: ID('02'), channels: ['tiktok'], publish_at: '2026-11-10T12:30:00-03:00', copy: { tiktok: 'Otra cosa distinta.' } }],
  });
  const { html } = await sheet(world);
  const t = text(html);
  assert.equal((html.match(/Destino \(cuenta y id de Postiz\)/g) || []).length, 2);
  assert.match(t, /Instagram: cuenta @cuenta\.real · id de Postiz int-ig \(cuenta no verificada contra Postiz\)/);
  assert.match(t, /LinkedIn: cuenta pagina · id de Postiz int-li/);
  assert.match(t, /TikTok: no está en brand\.json/);
  assert.match(html, /<p class="what">Post · Instagram y LinkedIn<\/p>/);
});

test('format helpers: ranges across months and years, offsets, languages, settings', () => {
  const d = (s) => new Date(s);
  assert.equal(formatRange(d('2026-12-14T12:00:00-03:00'), d('2026-12-20T12:00:00-03:00'), 'es', AR), '14 al 20 de diciembre');
  assert.equal(formatRange(d('2026-11-30T12:00:00-03:00'), d('2026-12-06T12:00:00-03:00'), 'es', AR), '30 de noviembre al 6 de diciembre');
  assert.equal(formatRange(d('2026-12-28T12:00:00-03:00'), d('2027-01-03T12:00:00-03:00'), 'es', AR), '28 de diciembre de 2026 al 3 de enero de 2027');
  assert.equal(formatRange(d('2026-12-14T12:00:00-03:00'), d('2026-12-20T12:00:00-03:00'), 'en', AR), 'December 14 to 20');
  assert.equal(offsetLabel(-300), 'UTC−5');
  assert.equal(offsetLabel(330), 'UTC+5:30');
  assert.equal(offsetLabel(0), 'UTC');
  assert.equal(normalizeLang('es-AR'), 'es');
  assert.equal(normalizeLang('it'), 'en');
  assert.equal(normalizeLang(undefined), 'es');
  const slot = describeSlot('2026-12-14T08:00:00-05:00', d('2026-12-14T08:00:00-05:00'), { lang: 'es', timeZone: AR, now: d('2026-12-09T12:00:00-03:00') });
  assert.equal(slot.title, 'Lunes 14 · 10:00');
  assert.equal(slot.short, 'Lun 14');
  assert.equal(slot.note, '(08:00 en su zona, UTC−5)');
  assert.deepEqual(readReviewSettings(path.join(os.tmpdir(), 'no-such-workspace-for-review-test')), { lang: 'es', timeZone: AR });
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'review-cfg-'));
  const warnings = [];
  try {
    fs.writeFileSync(path.join(dir, 'config.json'), JSON.stringify({ language: 'en-GB', timezone: 'Marte/Olympus' }));
    assert.deepEqual(readReviewSettings(dir, (m) => warnings.push(m)), { lang: 'en', timeZone: AR });
    assert.match(warnings[0], /not a valid time zone/);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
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
