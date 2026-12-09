import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { main } from '../qa.mjs';
import { main as contactSheet } from '../contact-sheet.mjs';
import { main as postiz } from '../postiz.mjs';
import { runMain } from '../lib/cli.mjs';
import { runChecks } from '../lib/qa-checks.mjs';
import { aiStructures, forbiddenHits, fold, opening, similarOpenings, wordCount } from '../lib/text.mjs';
import { pngSize } from '../lib/media.mjs';
import { NOW, fakePng, makeIo, makeWorld, startMock } from '../support/helpers.mjs';

let world;
afterEach(() => world?.cleanup());

const GOOD_IG = 'Horneamos 31 tandas de pan la semana pasada. Cada una tiene su historia. #pan #barrio #panaderia';

async function qa(w, extra = []) {
  const io = makeIo({ world: w, mock: null });
  const code = await runMain((a, i) => main(a, i), [w.weekDir, ...extra], io);
  return { code, io };
}
function check(w, probe) {
  return runChecks({ weekDir: w.weekDir, brandsDir: w.brandsDir, now: NOW, probe: probe || (() => null), ffprobeAvailable: !!probe });
}
const findings = (w) => check(w).pieces[0];
const has = (list, re) => list.some((m) => re.test(m));

test('a clean piece passes: draft becomes qa-passed and the report is written', async () => {
  world = makeWorld({ piece: { status: 'draft' } });
  const { code } = await qa(world);
  assert.equal(code, 0);
  assert.equal(world.read().status, 'qa-passed');
  assert.match(fs.readFileSync(path.join(world.weekDir, 'qa-report.md'), 'utf8'), /2026-W46-marca-ejemplo-01: PASS \(draft -> qa-passed\)/);
});

test('a failing piece becomes qa-failed, exit 1; approved and later are never touched', async () => {
  world = makeWorld({ piece: { status: 'draft', real_fact: '' }, brand: { cadence: { posts_per_week: 2, days: [], times: {} } }, extraPieces: [{ id: '2026-W46-marca-ejemplo-02', status: 'approved', real_fact: '', publish_at: '2026-11-10T12:30:00-03:00', copy: { instagram: 'Otra apertura distinta por completo hoy. #pan #barrio #x' } }] });
  const { code } = await qa(world);
  assert.equal(code, 1);
  assert.equal(world.read().status, 'qa-failed');
  const approved = world.read(path.join(world.redes, 'weeks', '2026-W46', 'pieces', 'marca-ejemplo', '2026-W46-marca-ejemplo-02', 'piece.json'));
  assert.equal(approved.status, 'approved', 'approved untouched even though it fails');
  assert.match(fs.readFileSync(path.join(world.weekDir, 'qa-report.md'), 'utf8'), /02: FAIL \(status approved, not changed\)/);
});

test('qa-failed returns to qa-passed once fixed', async () => {
  world = makeWorld({ piece: { status: 'qa-failed' } });
  await qa(world);
  assert.equal(world.read().status, 'qa-passed');
});

test('empty real_fact fails', () => {
  world = makeWorld({ piece: { real_fact: '   ' } });
  assert.ok(has(findings(world).errors, /real_fact is empty/));
});

test('forbidden terms: case-insensitive, with and without accents', () => {
  assert.deepEqual(forbiddenHits('Tenés GARANTIA total', ['garantía']), ['garantía']);
  assert.deepEqual(forbiddenHits('Tenés garantía total', ['GARANTIA']), ['GARANTIA']);
  assert.deepEqual(forbiddenHits('Sin Revolución acá', ['revolucion']), ['revolucion']);
  assert.deepEqual(forbiddenHits('Es gratisimo', ['gratis']), [], 'whole words only');
  assert.deepEqual(forbiddenHits('Todo GRATIS hoy', ['gratis']), ['gratis']);
  world = makeWorld({ brand: { forbidden_terms: ['garantía'] }, piece: { copy: { instagram: 'Hay GARANTIA en todo. #a #b #c' } } });
  assert.ok(has(findings(world).errors, /forbidden: garantía/));
});

test('"no solo ... sino" is caught with and without accents; em dash fails; a three-item series only warns', () => {
  for (const t of ['No solo horneás, sino que también vendés', 'NO SÓLO ganás sino aprendés', 'no solamente pan, sino también barrio', 'No solo es pan. Sino comunidad.'.replace('. Sino', ', sino')]) {
    assert.ok(aiStructures(t).fail.some((m) => /no solo/.test(m)), t);
  }
  assert.deepEqual(aiStructures('No solo eso. Sino otra cosa distinta.').fail, [], 'a period between them is not the structure');
  assert.ok(aiStructures('Pan — barrio').fail.includes('em dash'));
  const series = aiStructures('Reservás, jugás y repetís.');
  assert.deepEqual(series.fail, []);
  assert.deepEqual(series.warn, ['three-item comma series']);
  assert.deepEqual(aiStructures('Jugás hoy. Mañana también.').warn, []);
  world = makeWorld({ piece: { copy: { instagram: 'No solo reservás sino que jugás — siempre. #a #b #c' } } });
  const f = findings(world);
  assert.ok(has(f.errors, /no solo/) && has(f.errors, /em dash/));
});

test('fold treats ascii and accented Spanish the same', () => {
  assert.equal(fold('Garantía Ñandú ÁÉÍÓÚ'), fold('garantia nandu aeiou'));
  assert.deepEqual(opening('¡Qué lindo día para salir a correr con amigos hoy!'), opening('Que lindo dia para salir a correr con amigos hoy'));
  assert.ok(similarOpenings(opening('Horneamos 31 tandas de pan la semana pasada en total'), opening('horneamos 31 tandas de pan la semana pasada, en total.')));
  assert.ok(!similarOpenings(opening('Horneamos 31 tandas de pan la semana pasada en total'), opening('Hoy abrimos un local nuevo para todo el barrio')));
});

test('Instagram caption length: warn over 60 words, fail over 90, hashtags not counted', () => {
  const words = (n) => Array.from({ length: n }, (_, i) => `palabra${i}`).join(' ');
  assert.equal(wordCount(`${words(10)} #uno #dos`), 10);
  world = makeWorld({ piece: { copy: { instagram: `${words(61)} #a #b #c` } } });
  let f = findings(world);
  assert.ok(has(f.warnings, /61 words/) && !has(f.errors, /words/));
  world.cleanup();
  world = makeWorld({ piece: { copy: { instagram: `${words(91)} #a #b #c` } } });
  assert.ok(has(findings(world).errors, /91 words/));
});

test('hashtag and emoji policy', () => {
  world = makeWorld({ brand: { hashtags: { instagram: { min: 3, max: 5 } } }, piece: { copy: { instagram: 'Hola equipo hoy #a #b' } } });
  assert.ok(has(findings(world).errors, /2 hashtags, needs at least 3/));
  world.cleanup();
  world = makeWorld({ brand: { hashtags: { instagram: { min: 3, max: 5 } } }, piece: { copy: { instagram: 'Hola #a #b #c #d #e #f' } } });
  assert.ok(has(findings(world).errors, /6 hashtags, allowed at most 5/));
  world.cleanup();
  world = makeWorld({ piece: { copy: { instagram: 'Hola equipo \u{1F525} #a #b #c' } } });
  assert.ok(has(findings(world).errors, /1 emoji; this brand uses none/));
  world.cleanup();
  world = makeWorld({ brand: { emoji_policy: 'free' }, piece: { copy: { instagram: 'Hola equipo \u{1F525} #a #b #c' } } });
  assert.ok(!has(findings(world).errors, /emoji/));
});

test('format must fit the channel; unconnected channels fail', () => {
  world = makeWorld({ piece: { format: 'linkedin-text', channels: ['instagram'], media: [] } });
  assert.ok(has(findings(world).errors, /does not fit channel instagram/));
  world.cleanup();
  world = makeWorld({ brand: { channels: { instagram: { handle: '@x', postiz_integration_id: null, status: 'planned' } } } });
  assert.ok(has(findings(world).errors, /not connected/));
});

test('LinkedIn: length outside 1000-2000 chars warns; a link in the body warns; first_comment does not warn (it is sent)', () => {
  world = makeWorld({ piece: { format: 'linkedin-text', channels: ['linkedin'], media: [], copy: { linkedin: 'Texto corto con https://example.com adentro.' }, first_comment: { linkedin: 'link' } } });
  const f = findings(world);
  assert.ok(has(f.warnings, /characters, outside 1000-2000/));
  assert.ok(has(f.warnings, /contains a link/));
  assert.ok(!has(f.warnings, /first_comment\.linkedin cannot be sent/));
  assert.deepEqual(f.errors, []);
});

test('first_comment on instagram still warns that it goes by hand', () => {
  world = makeWorld({ piece: { first_comment: { instagram: 'link' } } });
  const f = findings(world);
  assert.ok(has(f.warnings, /first_comment\.instagram cannot be sent/));
});

test('opening too similar to one of the brand\'s previous pieces fails', () => {
  world = makeWorld({ piece: { id: '2026-W46-marca-ejemplo-01', copy: { instagram: 'Horneamos 31 tandas de pan la semana pasada en el barrio. #a #b #c' } } });
  world.addPiece({ id: '2026-W43-marca-ejemplo-05', copy: { instagram: 'Horneamos 31 tandas de pan la semana pasada en el barrio, y mas. #a #b #c' }, publish_at: '2026-11-06T12:30:00-03:00', status: 'published' }, { weekName: '2026-W43' });
  const f = findings(world);
  assert.ok(has(f.errors, /too similar to 2026-W43-marca-ejemplo-05/));
});

test('only the last 5 pieces count for opening similarity', () => {
  world = makeWorld({ piece: { copy: { instagram: 'Horneamos 31 tandas de pan la semana pasada en el barrio. #a #b #c' } } });
  world.addPiece({ id: '2026-W42-marca-ejemplo-01', copy: { instagram: 'Horneamos 31 tandas de pan la semana pasada en el barrio. #a #b #c' }, publish_at: '2026-10-26T12:30:00-03:00', status: 'published' }, { weekName: '2026-W42' });
  for (let i = 1; i <= 5; i++) {
    world.addPiece({ id: `2026-W43-marca-ejemplo-0${i}`, copy: { instagram: `Apertura numero ${i} totalmente distinta de las demas siempre. #a #b #c` }, publish_at: `2026-11-0${i}T12:30:00-03:00`, status: 'published' }, { weekName: '2026-W43' });
  }
  assert.ok(!has(findings(world).errors, /too similar/));
});

test('two pieces of a brand on the same slot both fail; cadence count is checked per brand', () => {
  world = makeWorld({ brand: { cadence: { posts_per_week: 2, days: [], times: {} } }, extraPieces: [{ id: '2026-W46-marca-ejemplo-02', copy: { instagram: 'Una apertura completamente diferente de la otra. #a #b #c' } }] });
  const r = check(world);
  assert.equal(r.pieces.length, 2);
  for (const p of r.pieces) assert.ok(has(p.errors, /same slot as/));
  world.cleanup();
  world = makeWorld({ brand: { cadence: { posts_per_week: 5, days: [], times: {} } } });
  const c = check(world);
  assert.ok(has(c.brands['marca-ejemplo'].notes.errors, /1 pieces this week, cadence allows 4 to 5/));
  assert.equal(c.ok, false);
});

test('same slot is decided by instant, not by the written offset', () => {
  world = makeWorld({ brand: { cadence: { posts_per_week: 2, days: [], times: {} } }, extraPieces: [{ id: '2026-W46-marca-ejemplo-02', publish_at: '2026-11-09T15:30:00Z', copy: { instagram: 'Una apertura completamente diferente de la otra. #a #b #c' } }] });
  assert.ok(has(check(world).pieces[0].errors, /same slot/));
});

test('publish_at must be valid, carry an offset and fall in the week of the folder', () => {
  for (const bad of ['2026-11-09T12:30:00', '2026-02-31T10:00:00Z', 'mañana', '']) {
    world = makeWorld({ piece: { publish_at: bad } });
    assert.ok(has(findings(world).errors, /publish_at must be/), bad);
    world.cleanup();
  }
  world = makeWorld({ piece: { publish_at: '2026-11-16T12:30:00-03:00' } });
  assert.ok(has(findings(world).errors, /is in 2026-W47, not 2026-W46/));
});

test('media: missing file, wrong dimensions read from the PNG header, wrong count', () => {
  world = makeWorld({ piece: { media: ['gone.png'] } });
  fs.rmSync(path.join(path.dirname(world.pieceFile), 'gone.png'));
  assert.ok(has(findings(world).errors, /media file not found: gone.png/));
  world.cleanup();

  world = makeWorld();
  const file = world.addPiece({ id: '2026-W46-marca-ejemplo-09', media: ['wide.png'] }, { png: fakePng(3000, 1000) });
  assert.deepEqual(pngSize(path.join(path.dirname(file), 'wide.png')), { width: 3000, height: 1000 });
  const r = check(world).pieces.find((p) => p.entry.folder === '2026-W46-marca-ejemplo-09');
  assert.ok(has(r.errors, /3000x1000; Instagram needs a ratio/));
  world.cleanup();

  world = makeWorld({}, {});
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 'post.png'), Buffer.from('not a png at all, just text'));
  assert.ok(has(findings(world).errors, /not a valid PNG/));
  world.cleanup();

  world = makeWorld({ piece: { media: ['post.png', 'post.png'] } });
  assert.ok(has(findings(world).errors, /exactly one media file/));
});

test('mp4: duration and size through ffprobe; without ffprobe it warns', () => {
  // draft, not approved: the mp4 is written after the world is built, so it could not be hashed for an approval
  const reel = { format: 'reel', media: ['reel.mp4'], status: 'draft' };
  world = makeWorld({ piece: reel });
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 'reel.mp4'), Buffer.alloc(1000));
  let f = check(world, () => ({ duration: 12, width: 1080, height: 1350 })).pieces[0];
  assert.ok(has(f.errors, /lasts 12.0 s, under the 30 s minimum/));
  f = check(world, () => ({ duration: 45, width: 1080, height: 1350 })).pieces[0];
  assert.deepEqual(f.errors, []);
  f = check(world, () => ({ duration: 90, width: 1080, height: 1350 })).pieces[0];
  assert.ok(has(f.errors, /over the 60 s maximum/));
  f = check(world, () => ({ duration: 45, width: 720, height: 1280 })).pieces[0];
  assert.ok(has(f.errors, /720x1280, the brand reel format is 1080x1350/));
  f = check(world, () => null).pieces[0];
  assert.ok(has(f.warnings, /could not read/));
  f = check(world).pieces[0];
  assert.ok(has(f.warnings, /ffprobe is not installed/));
  assert.deepEqual(f.errors, []);
});

test('piece.json that is not valid JSON is reported, not thrown', async () => {
  world = makeWorld({ brand: { cadence: { posts_per_week: 1, days: [], times: {} } } });
  fs.writeFileSync(world.pieceFile, '{ nope');
  const { code } = await qa(world);
  assert.equal(code, 1);
  assert.match(fs.readFileSync(path.join(world.weekDir, 'qa-report.md'), 'utf8'), /not valid JSON/);
});

test('usage: missing week dir exits 2', async () => {
  world = makeWorld();
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => main(a, i), [path.join(world.root, 'none')], io), 2);
  assert.equal(await runMain((a, i) => main(a, i), [], io), 2);
});

test('cadence with reserved slots: at 5 per week, 4 or 5 pieces pass; 3 or 6 fail at brand level', () => {
  const cadence = { posts_per_week: 5, days: [], times: {} };
  const results = {};
  for (const n of [3, 4, 5, 6]) {
    world = makeWorld({ brand: { cadence }, piece: { id: '2026-W46-marca-ejemplo-01', publish_at: '2026-11-09T12:30:00-03:00', copy: { instagram: 'Apertura uno completamente distinta aqui. #a #b #c' } } });
    const words = ['alfa', 'beta', 'gamma', 'delta', 'epsilon', 'zeta'];
    for (let i = 2; i <= n; i++) {
      world.addPiece({ id: `2026-W46-marca-ejemplo-0${i}`, publish_at: `2026-11-${String(8 + i).padStart(2, '0')}T12:30:00-03:00`, copy: { instagram: `${words[i - 1]} ${words[i - 1]} tema propio numero ${i} sin parecido ninguno. #a #b #c` } });
    }
    results[n] = check(world);
    world.cleanup();
  }
  assert.equal(results[3].ok, false);
  assert.match(results[3].brands['marca-ejemplo'].notes.errors[0], /3 pieces this week, cadence allows 4 to 5/);
  assert.equal(results[4].ok, true, JSON.stringify(results[4].brands['marca-ejemplo'].notes));
  assert.equal(results[5].ok, true);
  assert.equal(results[6].ok, false);
  assert.match(results[6].brands['marca-ejemplo'].notes.errors[0], /6 pieces/);
});

test('cadence.reserved_slots is read from brand.json: 0 requires the full count, 2 allows one fewer', () => {
  world = makeWorld({ brand: { cadence: { posts_per_week: 2, reserved_slots: 0, days: [], times: {} } } });
  assert.equal(check(world).ok, false, '1 of 2 with no reserved slot');
  world.cleanup();
  world = makeWorld({ brand: { cadence: { posts_per_week: 3, reserved_slots: 2, days: [], times: {} } } });
  assert.equal(check(world).ok, true, '1 of 3 with 2 reserved');
});

test('cadence.stories_per_week: stories are counted apart from posts_per_week; without it they count as posts', () => {
  const add = (w, n) => {
    for (let i = 0; i < n; i++) w.addPiece({ id: `2026-W46-marca-ejemplo-s${i}`, format: 'story', media: [], copy: {}, publish_at: `2026-11-${String(9 + (i % 5)).padStart(2, '0')}T1${i % 10}:05:00-03:00` });
  };
  world = makeWorld({ brand: { cadence: { posts_per_week: 1, stories_per_week: 2, days: [], times: {} } } });
  add(world, 2);
  let notes = check(world).brands['marca-ejemplo'].notes;
  assert.deepEqual(notes.errors, [], 'one feed piece and two stories fit 1 + 2');
  assert.deepEqual(notes.warnings.filter((m) => /stories/.test(m)), []);
  world.cleanup();
  world = makeWorld({ brand: { cadence: { posts_per_week: 1, stories_per_week: 2, days: [], times: {} } } });
  add(world, 3);
  notes = check(world).brands['marca-ejemplo'].notes;
  assert.ok(has(notes.errors, /3 stories this week, cadence allows at most 2/));
  world.cleanup();
  world = makeWorld({ brand: { cadence: { posts_per_week: 1, stories_per_week: 2, days: [], times: {} } } });
  add(world, 1);
  notes = check(world).brands['marca-ejemplo'].notes;
  assert.deepEqual(notes.errors, []);
  assert.ok(has(notes.warnings, /1 stories this week, cadence asks for 2/));
  world.cleanup();
  world = makeWorld({ brand: { cadence: { posts_per_week: 1, days: [], times: {} } } });
  add(world, 2);
  assert.ok(has(check(world).brands['marca-ejemplo'].notes.errors, /3 pieces this week, cadence allows 0 to 1/), 'old behaviour without stories_per_week');
});

test('_work folders, research/, decisions.md, replies.md and copy-notes.md are never scanned or published', async () => {
  world = makeWorld({ piece: { status: 'approved', publish_at: '2026-11-09T12:30:00-03:00' } });
  const pieceDir = path.dirname(world.pieceFile);
  // Work files inside the piece, including ones that look like real media and a stray piece.json.
  fs.mkdirSync(path.join(pieceDir, '_work', 'frames'), { recursive: true });
  fs.writeFileSync(path.join(pieceDir, '_work', 'oops.png'), 'not a png');
  fs.writeFileSync(path.join(pieceDir, '_work', 'take1.mp4'), 'not a video');
  fs.writeFileSync(path.join(pieceDir, '_work', 'piece.json'), '{ broken');
  fs.writeFileSync(path.join(pieceDir, 'copy-notes.md'), '# notes');
  fs.writeFileSync(path.join(pieceDir, 'replies.md'), '# replies');
  fs.writeFileSync(path.join(pieceDir, 'decisions.md'), '# decisions');
  fs.mkdirSync(path.join(pieceDir, 'research'), { recursive: true });
  fs.writeFileSync(path.join(pieceDir, 'research', 'x.json'), '{ broken');
  // Same kind of files around the piece: brand folder, pieces/, and the week dir.
  fs.mkdirSync(path.join(world.weekDir, '..', '2026-W46', 'pieces', 'marca-ejemplo', '_work'), { recursive: true });
  fs.writeFileSync(path.join(world.weekDir, 'pieces', 'marca-ejemplo', 'replies.md'), '# x');
  fs.writeFileSync(path.join(world.weekDir, 'pieces', 'decisions.md'), '# x');
  fs.mkdirSync(path.join(world.weekDir, 'research'), { recursive: true });
  fs.writeFileSync(path.join(world.weekDir, 'research', 'competitors.json'), '{ broken');
  fs.writeFileSync(path.join(world.weekDir, 'decisions.md'), '# x');

  const result = check(world);
  assert.equal(result.pieces.length, 1);
  assert.deepEqual(result.pieces[0].errors, []);
  assert.deepEqual(result.pieces[0].warnings, []);

  // contact-sheet: only the listed media shows up.
  const sheetIo = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], sheetIo), 0);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.doesNotMatch(html, /_work|oops|take1/);
  assert.match(html, /post\.png/);

  // postiz: uploads exactly the file in `media`, nothing from _work.
  const mock = await startMock();
  try {
    const io = makeIo({ world, mock, now: new Date('2026-11-04T16:30:00Z') });
    const code = await runMain((a, i) => postiz(a, i), ['schedule', world.pieceFile], io);
    assert.equal(code, 0, io.errText);
    const uploads = mock.requests.filter((r) => r.path === '/upload');
    assert.equal(uploads.length, 1);
    assert.match(uploads[0].raw, /filename="post\.png"/);
    assert.doesNotMatch(uploads[0].raw, /oops|take1/);
    // verify walks the same tree and ignores the same files.
    const vio = makeIo({ world, mock, now: new Date('2026-11-09T15:31:00Z') });
    await runMain((a, i) => postiz(a, i), ['verify', world.weekDir], vio);
    assert.ok(!/SyntaxError|not valid JSON/.test(vio.errText), vio.errText);
  } finally {
    await mock.close();
  }
});

// ---- story format ----
function storyWorld(over = {}, brand = {}) {
  const w = makeWorld({ piece: { format: 'story', media: ['story.mp4'], copy: {}, hashtags: undefined, status: 'draft', ...over }, brand });
  fs.writeFileSync(path.join(path.dirname(w.pieceFile), 'story.mp4'), Buffer.alloc(1000));
  return w;
}

test('story: a 1080x1920 mp4 of 25 s with empty copy passes', () => {
  world = storyWorld();
  const f = check(world, () => ({ duration: 25, width: 1080, height: 1920 })).pieces[0];
  assert.deepEqual(f.errors, []);
  assert.deepEqual(f.warnings.filter((m) => /story|caption/.test(m)), []);
});

test('story: a 4:5 video marked story fails; other ratios still pass for reels', () => {
  world = storyWorld();
  const f = check(world, () => ({ duration: 25, width: 1080, height: 1350 })).pieces[0];
  assert.ok(has(f.errors, /1080x1350; a story needs 9:16/));
});

test('story: duration over 60 s fails; 60 s passes; a 9:16 of another size only warns', () => {
  world = storyWorld();
  assert.ok(has(check(world, () => ({ duration: 61, width: 1080, height: 1920 })).pieces[0].errors, /over the 60 s story maximum/));
  assert.deepEqual(check(world, () => ({ duration: 60, width: 1080, height: 1920 })).pieces[0].errors, []);
  const f = check(world, () => ({ duration: 20, width: 720, height: 1280 })).pieces[0];
  assert.deepEqual(f.errors, []);
  assert.ok(has(f.warnings, /a story is 1080x1920/));
});

test('story: a missing or filled caption does not fail; a filled one warns and skips word checks', () => {
  world = storyWorld({ copy: { instagram: `${'palabra '.repeat(120)}` } });
  const f = check(world, () => ({ duration: 25, width: 1080, height: 1920 })).pieces[0];
  assert.deepEqual(f.errors, []);
  assert.ok(has(f.warnings, /story caption; Instagram does not show it/));
});

test('story: any channel but instagram fails', () => {
  world = storyWorld({ channels: ['instagram', 'linkedin'], copy: { linkedin: 'Texto de LinkedIn para la historia.' } });
  const f = check(world, () => ({ duration: 25, width: 1080, height: 1920 })).pieces[0];
  assert.ok(has(f.errors, /format story does not fit channel linkedin/));
});

test('story: exactly one media file, mp4 or image, PNG must be 9:16', () => {
  world = storyWorld({ media: ['story.mp4', 'b.mp4'] });
  assert.ok(has(findings(world).errors, /story takes exactly one media file, found 2/));
  world = makeWorld({ piece: { format: 'story', media: ['post.png'], copy: {}, status: 'draft' } });
  assert.ok(has(findings(world).errors, /1080x1350; a story needs 9:16/));
  world = makeWorld({ piece: { format: 'story', media: ['s.png'], copy: {}, status: 'draft' } });
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 's.png'), fakePng(1080, 1920));
  assert.deepEqual(findings(world).errors, []);
  world = storyWorld({ media: ['story.pdf'] });
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 'story.pdf'), 'x');
  assert.ok(has(findings(world).errors, /story needs an .mp4 or an image/));
});

test('non-story ratio rule is unchanged: a 9:16 PNG static still fails on Instagram', () => {
  world = makeWorld({ piece: { media: ['t.png'] } });
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 't.png'), fakePng(1080, 1920));
  assert.ok(has(findings(world).errors, /ratio between 4:5 and 1.91:1/));
});

test('story: the review sheet renders a story piece with a video player and no caption', async () => {
  world = storyWorld();
  const io = makeIo({ world, mock: null });
  assert.equal(await runMain((a, i) => contactSheet(a, i), [world.weekDir], io), 0, io.errText);
  const html = fs.readFileSync(path.join(world.weekDir, 'review.html'), 'utf8');
  assert.match(html, /<p class="what">Historia · Instagram<\/p>/);
  assert.match(html, /<video src="[^"]*story\.mp4"/);
});

// ---- video slides in a carousel ----
function videoJuanusel(over = {}, n = 3) {
  const media = ['s1.png', ...Array.from({ length: n - 1 }, (_, i) => `v${i + 2}.mp4`)];
  const w = makeWorld({ piece: { format: 'carousel', channels: ['instagram'], media, status: 'draft', ...over } });
  for (const m of media) if (m.endsWith('.mp4')) fs.writeFileSync(path.join(path.dirname(w.pieceFile), m), Buffer.alloc(1000));
  return w;
}
const okVideo = () => ({ duration: 6, width: 1080, height: 1350 });

test('carousel with mp4 slides: instagram only, mixed with images, passes', () => {
  world = videoJuanusel();
  const f = check(world, okVideo).pieces[0];
  assert.ok(!has(f.errors, /carousel|video|slide/i), f.errors.join('|'));
});

test('carousel with mp4 slides on any other channel fails with the clear message', () => {
  for (const channels of [['instagram', 'facebook'], ['instagram', 'linkedin'], ['facebook'], []]) {
    world?.cleanup();
    world = videoJuanusel({ channels, copy: { instagram: GOOD_IG, facebook: 'Hola equipo', linkedin: 'Hola equipo' } });
    assert.ok(has(check(world, okVideo).pieces[0].errors, /video slides only go to Instagram; make a separate image carousel for facebook\/linkedin/), JSON.stringify(channels));
  }
});

test('video carousel: 2 to 10 items, no .mov', () => {
  world = videoJuanusel({}, 11);
  assert.ok(has(check(world, okVideo).pieces[0].errors, /2 to 10 items, found 11/));
  world.cleanup();
  world = makeWorld({ piece: { format: 'carousel', channels: ['instagram'], media: ['v1.mp4'], status: 'draft' } });
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 'v1.mp4'), Buffer.alloc(1000));
  assert.ok(has(check(world, okVideo).pieces[0].errors, /2 to 10 items, found 1/));
  world.cleanup();
  world = videoJuanusel({ media: ['s1.png', 'v2.mp4', 'v3.mov'] });
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 'v3.mov'), Buffer.alloc(1000));
  assert.ok(has(check(world, okVideo).pieces[0].errors, /images or \.mp4, got v3\.mov/));
});

test('video carousel: each video 3 to 60 s and 1080x1350; images must be 4:5', () => {
  world = videoJuanusel();
  assert.ok(has(check(world, () => ({ duration: 2, width: 1080, height: 1350 })).pieces[0].errors, /needs 3 to 60 s/));
  assert.ok(has(check(world, () => ({ duration: 61, width: 1080, height: 1350 })).pieces[0].errors, /needs 3 to 60 s/));
  assert.ok(has(check(world, () => ({ duration: 6, width: 1080, height: 1920 })).pieces[0].errors, /1080x1920; every slide of a video carousel needs 4:5/));
  world.cleanup();
  world = videoJuanusel();
  fs.writeFileSync(path.join(path.dirname(world.pieceFile), 's1.png'), fakePng(1080, 1080));
  assert.ok(has(check(world, okVideo).pieces[0].errors, /s1\.png is 1080x1080; every slide of a video carousel needs 4:5/));
});

test('video carousel without ffprobe warns, and an image-only carousel is unchanged', () => {
  world = videoJuanusel();
  const f = check(world).pieces[0];
  assert.ok(has(f.warnings, /ffprobe is not installed/));
  world.cleanup();
  world = makeWorld({ piece: { format: 'carousel', channels: ['instagram', 'linkedin'], media: ['1.png', '2.png'], copy: { instagram: GOOD_IG, linkedin: 'Hola equipo' }, status: 'draft' } });
  assert.ok(!has(check(world).pieces[0].errors, /video slides|carousel/));
  world.cleanup();
  world = makeWorld({ piece: { format: 'carousel', channels: ['instagram'], media: ['1.png'], status: 'draft' } });
  assert.ok(has(check(world).pieces[0].errors, /carousel needs 2 to 20 images, found 1/));
});
