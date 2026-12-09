#!/usr/bin/env node
// Revisa el repositorio antes de publicar. Sin dependencias.
// Checks the repository before publishing. No dependencies.
// La salida está en castellano y en inglés / Output is in Spanish and English: "archivo:línea: motivo / reason".
//
// Uso / Usage:   node tools/check-private.mjs [carpeta / folder]
// Env:   PRIVATE_TERMS=ruta   lista privada / private list (por defecto / default ~/.config/agentic-skills/private-terms.txt)
// Salida / Exit: 0 sin hallazgos / clean, 1 con hallazgos / findings, 2 si falta la lista privada / private list missing.
//
// Heurísticas (pensadas para pocos falsos positivos):
//  1. Términos privados: palabra entera, sin importar mayúsculas, con bordes Unicode
//     (que "carousel" no coincida con "caro"). No se aplica a README.md raíz, LICENSE ni delegate/README.md.
//  2. Rutas /Users/<algo> y /home/<algo>.
//  3. Correos, salvo noreply@ y @example.com / @example.org.
//  4. Teléfonos: 8 o más dígitos con espacios o guiones, o con + delante. Se ignoran las fechas ISO,
//     los colores hex, las versiones con puntos y los números largos pegados sin separador (ids, marcas de tiempo).
//  5. IPv4, salvo 127.0.0.1 y 0.0.0.0.
//  6. Claves: sk-..., ghp_..., xox?-..., y corridas de 32+ caracteres base64/hex que mezclen letras y números
//     (se parten en "/" y no se revisan los lockfiles).
//  7. <COMPLETAR fuera de *.example.json, docs/ y carpetas templates/.
//  8. Archivos prohibidos: *.bak*, gsap.min.js, y cada .mp3/.wav sin su <nombre>-SOURCE.md al lado
//     (click.mp3 necesita click-SOURCE.md).
//  9. Nombres de archivo y de carpeta: los términos privados tampoco pueden estar en la ruta
//     (esto vale también para README.md, LICENSE y este script).
// Este script y su prueba no se revisan en las reglas de contenido (nombran los patrones a propósito).

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SKIP_DIRS = new Set(['.git', 'node_modules', 'documents']);
const TERMS_EXEMPT = new Set(['README.md', 'LICENSE', 'delegate/README.md']);
const SELF_FILES = new Set(['tools/check-private.mjs', 'tools/check-private.test.mjs']);
const LOCKFILES = new Set(['package-lock.json', 'yarn.lock', 'pnpm-lock.yaml']);
const MAX_BYTES = 2 * 1024 * 1024;

export function defaultTermsPath() {
  return process.env.PRIVATE_TERMS || path.join(os.homedir(), '.config', 'agentic-skills', 'private-terms.txt');
}

export function loadTerms(file) {
  return fs.readFileSync(file, 'utf8').split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith('#'));
}

function escapeRe(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function termRegex(term) {
  return new RegExp(`(?<![\\p{L}\\p{N}_])${escapeRe(term)}(?![\\p{L}\\p{N}_])`, 'iu');
}

function listFiles(root, useGit) {
  let rels = null;
  if (useGit) {
    try {
      const out = execFileSync('git', ['ls-files', '-co', '--exclude-standard', '-z'], {
        cwd: root, stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 64 * 1024 * 1024,
      }).toString('utf8');
      rels = out.split('\0').filter(Boolean).filter((r) => fs.existsSync(path.join(root, r)));
    } catch { rels = null; }
  }
  if (!rels) {
    rels = [];
    const walk = (dir) => {
      for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
        if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) walk(path.join(dir, e.name)); }
        else if (e.isFile()) rels.push(path.relative(root, path.join(dir, e.name)));
      }
    };
    walk(root);
  }
  return rels
    .map((r) => r.split(path.sep).join('/'))
    .filter((r) => !r.split('/').some((p) => SKIP_DIRS.has(p)))
    .sort();
}

const RE_USERS = /\/Users\/[^\s/'"`)]+|\/home\/[A-Za-z0-9._-]+/;
const RE_EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g;
const RE_IPV4 = /(?<![\d.\w])((?:\d{1,3}\.){3}\d{1,3})(?![\d\w]|\.\d)/g;
const RE_DATE = /\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?/g;
const RE_HEXCOLOR = /#[0-9a-fA-F]{3,8}\b/g;
const RE_PHONE = /(?<![\w.#\/])(\+?\d(?:[\d]|[ -](?=\d)){6,}\d)(?![\w.])/g;
const RE_KEYS = [/\bsk-[A-Za-z0-9_-]{16,}/, /\bghp_[A-Za-z0-9]{20,}/, /\bxox[abprs]-[A-Za-z0-9-]{10,}/];
const RE_RUN = /[A-Za-z0-9+]{32,}={0,2}/g;

export function phoneHits(line) {
  const clean = line.replace(RE_DATE, ' ').replace(RE_HEXCOLOR, ' ');
  const hits = [];
  for (const m of clean.matchAll(RE_PHONE)) {
    const tok = m[1];
    const digits = tok.replace(/\D/g, '').length;
    if (digits < 8) continue;
    const separated = /[ -]/.test(tok) || tok.startsWith('+');
    if (!separated) continue; // número largo pegado: id o marca de tiempo
    const parts = tok.split(/[ -]+/).filter(Boolean);
    if (!tok.startsWith('+') && parts.length === 2 && Number(parts[1]) > Number(parts[0])) continue; // rango numérico, ej. 1000-2000
    hits.push(tok);
  }
  return hits;
}

// Si se escanea una subcarpeta de un repositorio git, las reglas por ruta (docs/, tools/, README.md raíz)
// se aplican sobre la ruta desde la raíz del repositorio / path rules use the repo-relative path.
function repoPrefix(root, useGit) {
  if (!useGit) return '';
  try {
    const top = execFileSync('git', ['rev-parse', '--show-toplevel'], { cwd: root, stdio: ['ignore', 'pipe', 'ignore'] }).toString('utf8').trim();
    const rel = path.relative(fs.realpathSync(top), fs.realpathSync(root)).split(path.sep).join('/');
    return rel && !rel.startsWith('..') ? `${rel}/` : '';
  } catch { return ''; }
}

export function scan({ root, termsPath, useGit = true } = {}) {
  root = path.resolve(root);
  const findings = [];
  const add = (file, line, msg) => findings.push({ file, line, msg });

  if (!termsPath || !fs.existsSync(termsPath)) {
    return { code: 2, findings, error: `No encuentro la lista privada de términos: ${termsPath || '(sin ruta)'}. Creala (un término por línea, # para comentarios) o indicá otra ruta con PRIVATE_TERMS.\nCannot find the private terms list: ${termsPath || '(no path)'}. Create it (one term per line, # for comments) or point to another file with PRIVATE_TERMS.` };
  }
  const terms = loadTerms(termsPath).map((t) => ({ t, re: termRegex(t) }));
  const files = listFiles(root, useGit);
  const prefix = repoPrefix(root, useGit);

  for (const relLocal of files) {
    const rel = prefix + relLocal; // ruta desde la raíz del repo / repo-relative path
    const base = path.posix.basename(rel);
    const dir = path.posix.dirname(rel);
    // 8. archivos prohibidos
    if (/\.bak/i.test(base)) add(rel, 0, 'archivo de respaldo (.bak) que no debe publicarse / backup file (.bak) that must not be published');
    if (base === 'gsap.min.js') add(rel, 0, 'gsap.min.js no se redistribuye: lo baja screen-stories/scripts/setup.sh / gsap.min.js is not redistributed: screen-stories/scripts/setup.sh downloads it');
    if (/\.(mp3|wav)$/i.test(base)) {
      const stem = base.replace(/\.[^.]+$/, '');
      const siblings = fs.readdirSync(path.join(root, path.posix.dirname(relLocal) === '.' ? '' : path.posix.dirname(relLocal)));
      if (!siblings.includes(`${stem}-SOURCE.md`)) add(rel, 0, `audio sin ${stem}-SOURCE.md al lado que diga de dónde sale y con qué licencia / audio without ${stem}-SOURCE.md next to it saying where it comes from and its license`);
    }
    // 9. términos privados en el nombre del archivo o de una carpeta
    for (const { t, re } of terms) if (re.test(rel)) add(rel, 0, `término privado "${t}" en el nombre del archivo o de una carpeta / private term "${t}" in a file or folder name`);

    if (SELF_FILES.has(rel)) continue;
    const abs = path.join(root, relLocal);
    let buf;
    try { if (fs.statSync(abs).size > MAX_BYTES) continue; buf = fs.readFileSync(abs); } catch { continue; }
    if (buf.subarray(0, 8000).includes(0)) continue;
    const lines = buf.toString('utf8').split(/\r?\n/);
    const checkTerms = !TERMS_EXEMPT.has(rel);
    const completarOk = base.endsWith('.example.json') || rel.startsWith('docs/') || /(^|\/)templates\//.test(rel);
    const isLock = LOCKFILES.has(base);

    lines.forEach((line, i) => {
      const n = i + 1;
      if (checkTerms) for (const { t, re } of terms) if (re.test(line)) add(rel, n, `término privado "${t}" / private term "${t}"`);
      if (RE_USERS.test(line)) add(rel, n, 'ruta personal (/Users/ o /home/) / personal path (/Users/ or /home/)');
      for (const m of line.matchAll(RE_EMAIL)) {
        const [local, domain] = [m[0].slice(0, m[0].lastIndexOf('@')), m[0].slice(m[0].lastIndexOf('@') + 1).toLowerCase()];
        if (local.toLowerCase() === 'noreply' || domain === 'example.com' || domain === 'example.org') continue;
        add(rel, n, 'dirección de correo / email address');
      }
      if (phoneHits(line).length) add(rel, n, 'número que parece un teléfono / number that looks like a phone number');
      for (const m of line.matchAll(RE_IPV4)) {
        const ip = m[1];
        if (ip === '127.0.0.1' || ip === '0.0.0.0') continue;
        if (ip.split('.').every((o) => Number(o) <= 255)) add(rel, n, `dirección IPv4 / IPv4 address ${ip}`);
      }
      if (!isLock) {
        if (RE_KEYS.some((r) => r.test(line))) add(rel, n, 'cadena con forma de clave (sk-, ghp_, xox) / string shaped like a key (sk-, ghp_, xox)');
        for (const m of line.matchAll(RE_RUN)) {
          if (/[A-Za-z]/.test(m[0]) && /\d/.test(m[0])) { add(rel, n, 'cadena larga que parece una clave o un hash / long string that looks like a key or a hash'); break; }
        }
      }
      if (!completarOk && line.includes('<COMPLETAR')) add(rel, n, '<COMPLETAR fuera de un *.example.json, de docs/ o de templates/ / <COMPLETAR outside a *.example.json, docs/ or templates/');
    });
  }
  return { code: findings.length ? 1 : 0, findings };
}

function main() {
  const root = process.argv[2] || path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const res = scan({ root, termsPath: defaultTermsPath() });
  if (res.code === 2) { console.error(res.error); process.exit(2); }
  if (!res.findings.length) { console.log('Sin hallazgos: el repositorio está limpio. / No findings: the repository is clean.'); return; }
  for (const f of res.findings) console.log(`${f.file}:${f.line}: ${f.msg}`);
  console.log(`\n${res.findings.length} hallazgo(s) / finding(s). No publiques hasta resolverlos. / Do not publish until they are resolved.`);
  process.exit(1);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main();
