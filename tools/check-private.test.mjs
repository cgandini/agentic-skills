import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { scan, phoneHits } from './check-private.mjs';

const SCRIPT = path.join(path.dirname(fileURLToPath(import.meta.url)), 'check-private.mjs');

function fixture(files, terms = ['caro', 'Marca Secreta']) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'cp-'));
  for (const [rel, content] of Object.entries(files)) {
    const abs = path.join(root, rel);
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    fs.writeFileSync(abs, content);
  }
  const termsPath = path.join(root, '..', `terms-${path.basename(root)}.txt`);
  fs.writeFileSync(termsPath, ['# comentario', '', ...terms].join('\n'));
  return { root, termsPath };
}

function run(files, terms) {
  const { root, termsPath } = fixture(files, terms);
  return scan({ root, termsPath, useGit: false });
}
const msgs = (r) => r.findings.map((f) => `${f.file}:${f.line}: ${f.msg}`).join('\n');

test('repo limpio da código 0', () => {
  const r = run({ 'a/SKILL.md': 'Hola, soy Juan Pérez y uso 127.0.0.1 y 0.0.0.0.\nContacto: hola@example.com, noreply@x.org' });
  assert.equal(r.code, 0, msgs(r));
});

test('término privado como palabra entera, sin importar mayúsculas', () => {
  const r = run({ 'a/x.md': 'Escribe CARO hoy\nuna Marca secreta aquí' });
  assert.equal(r.code, 1);
  assert.equal(r.findings.length, 2);
  assert.equal(r.findings[0].line, 1);
});

test('"carousel" y "caroteno" no coinciden con "caro"', () => {
  const r = run({ 'a/x.md': 'carousel, carousels y caroteno; un Carrusel' });
  assert.equal(r.code, 0, msgs(r));
});

test('README raíz, LICENSE y delegate/README.md quedan exentos de términos', () => {
  const r = run({ 'README.md': 'Caro', LICENSE: 'Caro', 'delegate/README.md': 'Caro', 'otra/README.md': 'Caro' });
  assert.deepEqual(r.findings.map((f) => f.file), ['otra/README.md']);
});

test('rutas personales', () => {
  const r = run({ 'a.md': 'ver /Users/alguien/x y /home/pepe/y' });
  assert.equal(r.findings.length, 1);
  assert.match(r.findings[0].msg, /ruta/);
});

test('correos: permite noreply y example, marca el resto', () => {
  const r = run({ 'a.md': 'a@example.org noreply@algo.com real@gmail.com' });
  assert.equal(r.findings.length, 1);
  assert.match(r.findings[0].msg, /correo/);
  assert.match(r.findings[0].msg, /email/);
});

test('teléfonos: marca separados y con +, ignora fechas, hex, versiones e ids', () => {
  assert.equal(phoneHits('llamá al +54 9 11 5555 1234').length, 1);
  assert.equal(phoneHits('tel 11-5555-1234').length, 1);
  assert.equal(phoneHits('+5491155551234').length, 1);
  assert.equal(phoneHits('fecha 2026-12-08 y 2026-12-08T10:00:00').length, 0);
  assert.equal(phoneHits('color #12345678 y v1.2.3').length, 0);
  assert.equal(phoneHits('id 1765201234567 en el fixture').length, 0);
  assert.equal(phoneHits('paso 1 - 2 - 3').length, 0);
});

test('IPv4: permite 127.0.0.1 y 0.0.0.0, marca otras, ignora versiones', () => {
  const r = run({ 'a.md': 'host 192.168.1.20 y 127.0.0.1 y 0.0.0.0 y v1.2.3.4' });
  assert.equal(r.findings.length, 1);
  assert.match(r.findings[0].msg, /192\.168\.1\.20/);
});

test('claves: sk-, ghp_, xox y corridas de 32+; ignora lockfiles', () => {
  const run32 = 'a1b2c3d4e5f60718293a4b5c6d7e8f90';
  const r = run({
    'a.md': 'sk-abcdefghijklmnopqrstuv',
    'b.md': 'ghp_abcdefghijklmnopqrstuvwxyz',
    'c.md': 'xoxb-1234567890-abcdef',
    'd.md': `hash ${run32}`,
    'e.md': 'palabra_larga_pero_sin_numeros_ni_nada_mas_aqui y solamenteletrassolamenteletrassolamente',
    'package-lock.json': `{"integrity":"${run32}"}`,
  });
  assert.deepEqual(r.findings.map((f) => f.file).sort(), ['a.md', 'b.md', 'c.md', 'd.md']);
});

test('<COMPLETAR: permitido en *.example.json y docs/, prohibido fuera', () => {
  const r = run({
    'x/config.example.json': '{"a":"<COMPLETAR: algo>"}',
    'docs/uno.md': 'completá <COMPLETAR',
    'x/SKILL.md': 'queda <COMPLETAR',
    'x/config.json': '"<COMPLETAR"',
  });
  assert.deepEqual(r.findings.map((f) => f.file).sort(), ['x/SKILL.md', 'x/config.json']);
});

test('archivos prohibidos: .bak, gsap.min.js, audio sin fuente', () => {
  const r = run({
    'a/SKILL.md.bak-2': 'x',
    'b/template/gsap.min.js': '//',
    'c/click.mp3': 'x',
    'd/musica.wav': 'x',
    'e/ok.mp3': 'x',
    'e/ok-SOURCE.md': 'Generado con ffmpeg',
    'f/otro.mp3': 'x',
    'f/ok-SOURCE.md': 'la fuente de otro archivo no alcanza',
  });
  assert.deepEqual(r.findings.map((f) => f.file).sort(), ['a/SKILL.md.bak-2', 'b/template/gsap.min.js', 'c/click.mp3', 'd/musica.wav', 'f/otro.mp3']);
});

test('términos privados en nombres de archivo y de carpeta, también en los exentos por contenido', () => {
  const r = run({ 'caro/notas.md': 'nada', 'x/marca-secreta-ejemplo.json': '{}', 'x/carousel.md': 'ok', 'README.md': 'Caro' });
  const files = r.findings.filter((f) => /nombre del archivo/.test(f.msg)).map((f) => f.file).sort();
  assert.deepEqual(files, ['caro/notas.md']);
});

test('se saltan documents/ y node_modules/', () => {
  const r = run({ 'documents/plan.md': '/Users/x/y Caro', 'node_modules/m/i.js': 'Caro' });
  assert.equal(r.code, 0, msgs(r));
});

test('sin lista privada: código 2 y mensaje', () => {
  const { root } = fixture({ 'a.md': 'x' });
  const res = spawnSync('node', [SCRIPT, root], { env: { ...process.env, PRIVATE_TERMS: path.join(root, 'no-existe.txt') }, encoding: 'utf8' });
  assert.equal(res.status, 2);
  assert.match(res.stderr, /lista privada/);
  assert.match(res.stderr, /private terms list/);
});

test('CLI: código 1 e informe archivo:línea, en castellano e inglés', () => {
  const { root, termsPath } = fixture({ 'a.md': 'ok\nescribí a juan@gmail.com' });
  const res = spawnSync('node', [SCRIPT, root], { env: { ...process.env, PRIVATE_TERMS: termsPath }, encoding: 'utf8' });
  assert.equal(res.status, 1);
  assert.match(res.stdout, /a\.md:2: dirección de correo \/ email address/);
  assert.match(res.stdout, /hallazgo\(s\) \/ finding\(s\)/);
});

test('CLI limpio: mensaje en los dos idiomas', () => {
  const { root, termsPath } = fixture({ 'a.md': 'todo bien' });
  const res = spawnSync('node', [SCRIPT, root], { env: { ...process.env, PRIVATE_TERMS: termsPath }, encoding: 'utf8' });
  assert.equal(res.status, 0);
  assert.match(res.stdout, /Sin hallazgos.*No findings/);
});
