import { test, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { main } from '../doctor.mjs';
import { runMain } from '../lib/cli.mjs';

const SKILL = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', '..');
let root;
afterEach(() => root && fs.rmSync(root, { recursive: true, force: true }));

function setup({ withEnvFile = true } = {}) {
  root = fs.mkdtempSync(path.join(os.tmpdir(), 'doctor-test-'));
  const ws = path.join(root, 'redes');
  const home = path.join(root, 'home');
  fs.mkdirSync(path.join(ws, 'brands', 'marca-ejemplo'), { recursive: true });
  fs.mkdirSync(path.join(home, '.config', 'social-ops'), { recursive: true });
  fs.copyFileSync(path.join(SKILL, 'config.example.json'), path.join(ws, 'config.json'));
  const pack = path.join(SKILL, 'templates', 'brand-pack');
  for (const f of ['voice.md', 'pillars.md']) fs.copyFileSync(path.join(pack, f), path.join(ws, 'brands', 'marca-ejemplo', f));
  fs.copyFileSync(path.join(pack, 'brand.example.json'), path.join(ws, 'brands', 'marca-ejemplo', 'brand.json'));
  if (withEnvFile) fs.copyFileSync(path.join(SKILL, 'postiz.env.example'), path.join(home, '.config', 'social-ops', 'postiz.env'));
  return { ws, home };
}

async function doctor({ ws, home }, env = {}) {
  let out = '';
  const io = { env: { SOCIAL_OPS_HOME: ws, ...env }, home, out: (s) => { out += s; }, err: (s) => { out += s; } };
  const code = await runMain(main, [], io);
  return { code, out };
}

function fill({ ws, home }) {
  const cfg = path.join(ws, 'config.json');
  const c = JSON.parse(fs.readFileSync(cfg, 'utf8'));
  c.brands = ['marca-ejemplo'];
  fs.mkdirSync(path.join(home, 'node_modules', 'playwright'), { recursive: true });
  c.tools.node_path = path.join(home, 'node_modules');
  fs.writeFileSync(cfg, JSON.stringify(c));
  const bf = path.join(ws, 'brands', 'marca-ejemplo', 'brand.json');
  const b = JSON.parse(fs.readFileSync(bf, 'utf8'));
  b.slug = 'marca-ejemplo';
  b.name = 'Marca Ejemplo';
  b.language = 'es-AR';
  b.channels.instagram.handle = '@marca-ejemplo';
  b.channels.instagram.postiz_integration_id = 'int-1';
  fs.writeFileSync(bf, JSON.stringify(b));
  fs.writeFileSync(path.join(home, '.config', 'social-ops', 'postiz.env'), 'POSTIZ_API_URL=https://postiz.example.com/api/public/v1\nPOSTIZ_API_KEY=clave-de-prueba\n');
}

test('a fresh copy of the examples fails and lists every COMPLETAR field and the empty postiz.env', async () => {
  const w = setup();
  const r = await doctor(w);
  assert.equal(r.code, 1);
  assert.match(r.out, /config\.json: falta completar "brands\[0\]"/);
  assert.doesNotMatch(r.out, /brands\/marca-ejemplo\/brand\.json: no existe/, 'no brand is checked before brands is filled');
  assert.match(r.out, /brand\.json: falta completar "slug"/);
  assert.match(r.out, /brand\.json: falta completar "channels\.instagram\.handle"/);
  assert.match(r.out, /no define POSTIZ_API_URL/);
  assert.match(r.out, /no define POSTIZ_API_KEY/);
});

test('filled in with fake values: exit 0 and "Todo en orden"', async () => {
  const w = setup();
  fill(w);
  const r = await doctor(w);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /Todo en orden/);
});

test('never prints the value of the key', async () => {
  const w = setup();
  fill(w);
  fs.writeFileSync(path.join(w.ws, 'brands', 'marca-ejemplo', 'brand.json'), '{ roto');
  const r = await doctor(w);
  assert.equal(r.code, 1);
  assert.doesNotMatch(r.out, /clave-de-prueba/);
});

test('SOCIAL_OPS_HOME missing or pointing nowhere is reported in Spanish', async () => {
  const w = setup();
  let r = await doctor({ ...w, ws: '' }, {});
  assert.equal(r.code, 1);
  assert.match(r.out, /SOCIAL_OPS_HOME: no está definido/);
  r = await doctor({ ...w, ws: path.join(root, 'nada') });
  assert.match(r.out, /no existe/);
});

test('a brand listed in config.json without brand.json, and a missing config key, are reported', async () => {
  const w = setup();
  fill(w);
  const cfg = path.join(w.ws, 'config.json');
  const c = JSON.parse(fs.readFileSync(cfg, 'utf8'));
  c.brands.push('otra-marca');
  delete c.timezone;
  fs.writeFileSync(cfg, JSON.stringify(c));
  const r = await doctor(w);
  assert.equal(r.code, 1);
  assert.match(r.out, /brands\/otra-marca\/brand\.json: no existe/);
  assert.match(r.out, /config\.json: falta la clave "timezone"/);
});

test('any other json of a brand (owned by other skills) only gets the generic parse and COMPLETAR check', async () => {
  const w = setup();
  fill(w);
  const dir = path.join(w.ws, 'brands', 'marca-ejemplo');
  fs.writeFileSync(path.join(dir, 'stories.json'), JSON.stringify({ cualquier: { cosa: ['<' + 'COMPLETAR: algo>'] } }));
  fs.writeFileSync(path.join(dir, 'outreach.json'), '{ no es json');
  const r = await doctor(w);
  assert.equal(r.code, 1);
  assert.match(r.out, /stories\.json: falta completar "cualquier\.cosa\[0\]"/);
  assert.match(r.out, /outreach\.json: no es un JSON válido/);
});

test('media_host must be null or a hostname', async () => {
  const w = setup();
  fill(w);
  const bf = path.join(w.ws, 'brands', 'marca-ejemplo', 'brand.json');
  const b = JSON.parse(fs.readFileSync(bf, 'utf8'));
  b.media_host = 'https://medios.example.com/';
  fs.writeFileSync(bf, JSON.stringify(b));
  assert.match((await doctor(w)).out, /"media_host" tiene que ser null o un nombre de dominio/);
  b.media_host = 'medios.example.com';
  fs.writeFileSync(bf, JSON.stringify(b));
  assert.equal((await doctor(w)).code, 0);
});

test('the keys can come from the environment instead of postiz.env', async () => {
  const w = setup({ withEnvFile: false });
  fill(w);
  fs.rmSync(path.join(w.home, '.config', 'social-ops', 'postiz.env'));
  assert.match((await doctor(w)).out, /postiz\.env: no existe/);
  const r = await doctor(w, { POSTIZ_API_URL: 'https://x.example.com/api/public/v1', POSTIZ_API_KEY: 'clave-de-prueba' });
  assert.equal(r.code, 0, r.out);
});

test('a script runs when the skill folder is reached through a symlink (isMain uses real paths)', () => {
  const w = setup();
  fill(w);
  const link = path.join(root, 'skill-link');
  fs.symlinkSync(SKILL, link);
  const r = spawnSync(process.execPath, [path.join(link, 'scripts', 'doctor.mjs')], {
    env: { PATH: process.env.PATH, HOME: w.home, SOCIAL_OPS_HOME: w.ws },
    encoding: 'utf8',
  });
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /Todo en orden/);
});

test('postiz.mjs, approve.mjs and qa.mjs also execute through a symlinked skill folder (usage error proves they ran)', () => {
  const w = setup();
  const link = path.join(root, 'skill-link');
  fs.symlinkSync(SKILL, link);
  for (const [script, re] of [['postiz.mjs', /usage|unknown command|postiz/i], ['approve.mjs', /usage/i], ['qa.mjs', /usage/i]]) {
    const r = spawnSync(process.execPath, [path.join(link, 'scripts', script)], { env: { PATH: process.env.PATH, HOME: w.home, SOCIAL_OPS_HOME: w.ws }, encoding: 'utf8' });
    assert.notEqual(r.status, 0, script);
    assert.match(r.stderr + r.stdout, re, `${script} printed nothing: it did not run`);
  }
});

// ---------------------------------------------------------------- docs/primera-marca.md, replayed literally

const DOC = path.join(SKILL, '..', 'docs', 'primera-marca.md');

/** The ```bash blocks of the guide, in order. */
function docCommands() {
  const text = fs.readFileSync(DOC, 'utf8');
  return [...text.matchAll(/```bash\n([\s\S]*?)```/g)].map((m) => m[1].trim());
}

/** Step 4 of the guide: every COMPLETAR placeholder replaced; brands and slug get the folder's name. */
function fillPlaceholders(file, slug) {
  const fill = (v, key) => {
    if (typeof v === 'string' && v.includes('<' + 'COMPLETAR')) {
      if (key === 'brands' || key === 'slug') return slug;
      if (key === 'handle') return '@' + slug;
      if (key === 'language') return 'es-AR';
      return 'valor de prueba';
    }
    if (Array.isArray(v)) return v.map((x) => fill(x, key));
    if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, fill(x, k)]));
    return v;
  };
  fs.writeFileSync(file, JSON.stringify(fill(JSON.parse(fs.readFileSync(file, 'utf8')), ''), null, 2));
}

test('docs/primera-marca.md, followed literally from zero, ends with "Todo en orden"', () => {
  root = fs.mkdtempSync(path.join(os.tmpdir(), 'primera-marca-'));
  const home = path.join(root, 'home');
  fs.mkdirSync(path.join(home, '.claude', 'skills'), { recursive: true });
  fs.symlinkSync(SKILL, path.join(home, '.claude', 'skills', 'social-ops'));
  const env = { PATH: process.env.PATH, HOME: home };
  const sh = (cmd) => spawnSync('bash', ['-c', `export SOCIAL_OPS_HOME="$HOME/mis-marcas"\n${cmd}`], { env, encoding: 'utf8' });

  const blocks = docCommands();
  const doctorCmd = blocks.find((b) => b.includes('doctor.mjs'));
  assert.ok(doctorCmd, 'the guide runs the doctor');
  for (const b of blocks) {
    if (b === doctorCmd) continue;
    const r = sh(b);
    assert.equal(r.status, 0, `${b}\n${r.stderr}`);
  }
  const ws = path.join(home, 'mis-marcas');
  const brandDir = path.join(ws, 'brands', 'mi-marca');
  for (const f of ['brand.json', 'voice.md', 'pillars.md', 'corpus.md', 'competitors.json', 'learnings.md']) {
    assert.ok(fs.existsSync(path.join(brandDir, f)), `step 3 leaves ${f} in the brand folder`);
  }

  // Before step 4 the doctor fails and names what is missing, never a brand the person does not have.
  let r = sh(doctorCmd);
  assert.equal(r.status, 1);
  assert.match(r.stdout, /falta completar "brands\[0\]"/);
  assert.doesNotMatch(r.stdout, /marca-ejemplo/);

  // Step 4 and step 5, as the guide says.
  fillPlaceholders(path.join(ws, 'config.json'), 'mi-marca');
  fillPlaceholders(path.join(brandDir, 'brand.json'), 'mi-marca');
  fs.writeFileSync(path.join(home, '.config', 'social-ops', 'postiz.env'), 'POSTIZ_API_URL=https://postiz.example.com/api/public/v1\nPOSTIZ_API_KEY=clave-de-prueba\n');

  r = sh(doctorCmd);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /Todo en orden/);
  assert.match(r.stdout, /tools\.node_path" está vacío/, 'an empty node_path is a warning, not a failure');
});

test('a brand in config.json without its folder points at config.json too', async () => {
  const w = setup();
  fill(w);
  const cfg = path.join(w.ws, 'config.json');
  const c = JSON.parse(fs.readFileSync(cfg, 'utf8'));
  c.brands = ['otra'];
  fs.writeFileSync(cfg, JSON.stringify(c));
  const r = await doctor(w);
  assert.equal(r.code, 1);
  assert.match(r.out, /corregí "brands" en config\.json/);
});

test('tools.node_path: null or a folder without playwright only warns', async () => {
  const w = setup();
  fill(w);
  const cfg = path.join(w.ws, 'config.json');
  const c = JSON.parse(fs.readFileSync(cfg, 'utf8'));
  for (const v of [null, path.join(root, 'no-existe')]) {
    c.tools.node_path = v;
    fs.writeFileSync(cfg, JSON.stringify(c));
    const r = await doctor(w);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /Avisos/);
    assert.match(r.out, /tools\.node_path/);
  }
});

test('POSTIZ_API_URL must be https (http only for localhost) and carry no credentials', async () => {
  const w = setup();
  fill(w);
  const envFile = path.join(w.home, '.config', 'social-ops', 'postiz.env');
  for (const [url, ok] of [['http://postiz.example.com/api/public/v1', false], ['https://u:p@example.com/api/public/v1', false], ['no es una url', false], ['http://localhost:5000/api/public/v1', true]]) {
    fs.writeFileSync(envFile, `POSTIZ_API_URL=${url}\nPOSTIZ_API_KEY=clave-de-prueba\n`);
    const r = await doctor(w);
    assert.equal(r.code, ok ? 0 : 1, `${url}: ${r.out}`);
    if (!ok) assert.match(r.out, /POSTIZ_API_URL/);
  }
});

test('config.json that is JSON null is reported, not silently accepted', async () => {
  const w = setup();
  fill(w);
  fs.writeFileSync(path.join(w.ws, 'config.json'), 'null');
  const r = await doctor(w);
  assert.equal(r.code, 1);
  assert.match(r.out, /config\.json: tiene que ser un objeto JSON/);
});

test('the bible named in reunion.json must have no part left to fill in', async () => {
  const w = setup();
  fill(w);
  const dir = path.join(w.ws, 'brands', 'marca-ejemplo');
  fs.writeFileSync(path.join(dir, 'reunion.json'), JSON.stringify({ bible: 'brands/marca-ejemplo/biblia.md' }));
  fs.writeFileSync(path.join(dir, 'biblia.md'), '# Biblia\n\n[' + 'COMPLETAR: qué hace]\nok\n<' + 'COMPLETAR: precio>\n');
  let r = await doctor(w);
  assert.equal(r.code, 1);
  assert.match(r.out, /biblia\.md: la biblia todavía tiene 2 parte\(s\) para completar \(líneas 3, 5\)/);
  fs.writeFileSync(path.join(dir, 'biblia.md'), '# Biblia\n\nUna panadería de barrio.\n');
  r = await doctor(w);
  assert.equal(r.code, 0, r.out);
});
