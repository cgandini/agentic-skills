#!/usr/bin/env node
// doctor.mjs: revisa que la carpeta de trabajo ($SOCIAL_OPS_HOME) esté completa
// antes de usar la skill. No publica nada y nunca imprime valores de claves.
//
// Revisa:
//   - SOCIAL_OPS_HOME definido y existente
//   - config.json válido y con sus claves obligatorias
//   - cada marca de config.brands tiene brands/<slug>/brand.json con sus claves obligatorias
//   - TODO *.json de config.json y de brands/*/ se puede leer y no tiene textos "COMPLETAR"
//     (los archivos de otras skills, como stories.json, outreach.json o reunion.json,
//     solo pasan por esta revisión genérica: su contenido lo revisa cada skill)
//   - ~/.config/social-ops/postiz.env existe y define POSTIZ_API_URL (https, o http solo
//     para localhost) y POSTIZ_API_KEY
//   - media_host de cada marca es null o un nombre de dominio
//   - si brands/<slug>/reunion.json nombra una biblia que existe, que no le queden partes
//     para completar (textos que dicen COMPLETAR, entre corchetes o entre ángulos)
//   - tools.node_path: si está vacío o no tiene Playwright, solo avisa (puede estar instalado global)
//
// Código de salida: 0 todo en orden (puede haber avisos), 1 hay algo para corregir.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { parseEnvFile, envFilePath } from './lib/env.mjs';
import { SLUG_RE } from './lib/piece.mjs';

const MARKER = 'COMPLETAR';
const CONFIG_REQUIRED = ['owner_name', 'language', 'timezone', 'brands'];
const BRAND_REQUIRED = ['slug', 'name', 'status', 'language', 'cadence', 'channels'];
const HOST_RE = /^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;

/** Rutas (a.b[2].c) de todos los textos que contienen el marcador. */
function placeholderPaths(value, here = '') {
  if (typeof value === 'string') return value.includes(MARKER) ? [here || '(raíz)'] : [];
  if (Array.isArray(value)) return value.flatMap((v, i) => placeholderPaths(v, `${here}[${i}]`));
  if (value && typeof value === 'object') {
    return Object.entries(value).flatMap(([k, v]) => placeholderPaths(v, here ? `${here}.${k}` : k));
  }
  return [];
}

function readJsonFile(file) {
  try {
    return { value: JSON.parse(fs.readFileSync(file, 'utf8')) };
  } catch (e) {
    return { error: e.message };
  }
}

/** Returns { problems, warnings }. Problems make the exit code 1; warnings do not. */
export function runDoctor({ env, home }) {
  const problems = [];
  const warnings = [];
  const add = (file, msg) => problems.push(`${file}: ${msg}`);
  const warn = (file, msg) => warnings.push(`${file}: ${msg}`);
  const done = () => ({ problems: [...new Set(problems)], warnings: [...new Set(warnings)] });

  const root = env.SOCIAL_OPS_HOME;
  if (!root) {
    add('SOCIAL_OPS_HOME', 'no está definido. Tiene que apuntar a tu carpeta de redes (la que tiene config.json y brands/). Ejemplo: SOCIAL_OPS_HOME=~/redes');
    return done();
  }
  const ws = path.resolve(root);
  if (!fs.existsSync(ws) || !fs.statSync(ws).isDirectory()) {
    add('SOCIAL_OPS_HOME', `la carpeta ${ws} no existe`);
    return done();
  }

  // Todos los JSON del espacio de trabajo: parseo genérico y marcador.
  const jsonFiles = [];
  const configFile = path.join(ws, 'config.json');
  if (fs.existsSync(configFile)) jsonFiles.push(configFile);
  const brandsDir = path.join(ws, 'brands');
  if (fs.existsSync(brandsDir) && fs.statSync(brandsDir).isDirectory()) {
    for (const d of fs.readdirSync(brandsDir, { withFileTypes: true })) {
      if (!d.isDirectory()) continue;
      for (const f of fs.readdirSync(path.join(brandsDir, d.name))) {
        if (f.endsWith('.json')) jsonFiles.push(path.join(brandsDir, d.name, f));
      }
    }
  }
  const parsed = new Map();
  for (const file of jsonFiles) {
    const rel = path.relative(ws, file);
    const r = readJsonFile(file);
    if (r.error) {
      add(rel, `no es un JSON válido (${r.error})`);
      continue;
    }
    parsed.set(file, r.value);
    for (const p of placeholderPaths(r.value)) add(rel, `falta completar "${p}" (todavía dice ${MARKER})`);
  }

  // config.json
  const config = parsed.get(configFile);
  if (!fs.existsSync(configFile)) {
    add('config.json', `no existe en ${ws}. Copiá config.example.json de la skill y completalo`);
  } else if (parsed.has(configFile)) {
    if (config === null || typeof config !== 'object' || Array.isArray(config)) {
      add('config.json', 'tiene que ser un objeto JSON');
    } else {
      for (const k of CONFIG_REQUIRED) {
        if (config[k] === undefined || config[k] === null || config[k] === '') add('config.json', `falta la clave "${k}"`);
      }
      if (config.timezone && typeof config.timezone === 'string' && !config.timezone.includes(MARKER)) {
        try {
          new Intl.DateTimeFormat('en', { timeZone: config.timezone });
        } catch {
          add('config.json', `"timezone" no es una zona horaria válida: ${config.timezone}`);
        }
      }
      if (Array.isArray(config.brands) && config.brands.some((b) => typeof b === 'string' && b.includes(MARKER))) {
        // ya se avisó como "falta completar": todavía no hay marca para revisar
      } else if (config.brands !== undefined && config.brands !== null) {
        if (!Array.isArray(config.brands) || !config.brands.length || config.brands.some((b) => typeof b !== 'string' || !SLUG_RE.test(b))) {
          add('config.json', '"brands" tiene que ser una lista de nombres de marca (minúsculas, números y guiones)');
        } else {
          for (const slug of config.brands) checkBrand(ws, slug, add);
        }
      }
      checkNodePath(ws, config, warn);
    }
  }

  // postiz.env (nunca se imprimen los valores)
  const envFile = envFilePath(home);
  let fromFile = {};
  if (fs.existsSync(envFile)) fromFile = parseEnvFile(fs.readFileSync(envFile, 'utf8'));
  for (const name of ['POSTIZ_API_URL', 'POSTIZ_API_KEY']) {
    if (!(fromFile[name] || '').trim() && !(env[name] || '').trim()) {
      add(envFile, fs.existsSync(envFile) ? `no define ${name}` : `no existe, o falta ${name}. Copiá postiz.env.example de la skill y completalo`);
    }
  }
  // Same precedence as the scripts: the environment first, then the file.
  const apiUrl = ((env.POSTIZ_API_URL || '').trim() || (fromFile.POSTIZ_API_URL || '').trim());
  if (apiUrl) {
    const where = (env.POSTIZ_API_URL || '').trim() ? 'POSTIZ_API_URL (variable de entorno)' : envFile;
    let url = null;
    try { url = new URL(apiUrl); } catch { add(where, 'POSTIZ_API_URL no es una dirección válida. Tiene que ser la de la API con la versión al final, por ejemplo https://postiz.midominio.com/api/public/v1'); }
    if (url) {
      const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
      if (url.protocol !== 'https:' && !(url.protocol === 'http:' && local)) {
        add(where, 'POSTIZ_API_URL tiene que empezar con https:// (http:// solo sirve para localhost), porque la clave viaja en cada pedido');
      }
      if (url.username || url.password) add(where, 'POSTIZ_API_URL no puede llevar usuario ni contraseña adentro');
    }
  }
  return done();
}

function expandHome(p) {
  return p === '~' || p.startsWith('~/') ? path.join(os.homedir(), p.slice(1)) : p;
}

/** tools.node_path is optional (Playwright may be installed globally): only warnings. */
function checkNodePath(ws, config, warn) {
  const tools = config.tools && typeof config.tools === 'object' ? config.tools : {};
  const v = tools.node_path;
  if (v === undefined || v === null || v === '') {
    warn('config.json', '"tools.node_path" está vacío. Está bien si instalaste Playwright de forma global (npm install -g playwright); si lo instalaste en una carpeta, poné ahí la ruta de su node_modules');
    return;
  }
  if (typeof v !== 'string' || v.includes(MARKER)) return; // el marcador ya se informó arriba
  const abs = path.resolve(ws, expandHome(v));
  if (!fs.existsSync(path.join(abs, 'playwright'))) {
    warn('config.json', `"tools.node_path" apunta a ${abs}, pero ahí no encuentro playwright. Revisá la ruta, o dejala en null si Playwright está instalado de forma global`);
  }
}

function checkBrand(ws, slug, add) {
  const dir = path.join(ws, 'brands', slug);
  const rel = path.join('brands', slug, 'brand.json');
  const file = path.join(dir, 'brand.json');
  if (!fs.existsSync(file)) {
    add(rel, `no existe (la marca "${slug}" está en config.json). Si el nombre de tu marca es otro, corregí "brands" en config.json; si es esta, copiá templates/brand-pack/ a brands/${slug}/ y renombrá brand.example.json a brand.json`);
    return;
  }
  const r = readJsonFile(file);
  if (r.error) return; // ya se informó arriba
  const b = r.value;
  if (!b || typeof b !== 'object' || Array.isArray(b)) {
    add(rel, 'tiene que ser un objeto JSON');
    return;
  }
  for (const k of BRAND_REQUIRED) {
    if (b[k] === undefined || b[k] === null || b[k] === '') add(rel, `falta la clave "${k}"`);
  }
  if (typeof b.slug === 'string' && !b.slug.includes(MARKER) && b.slug !== slug) {
    add(rel, `"slug" dice "${b.slug}" pero la carpeta se llama "${slug}"`);
  }
  if (b.media_host !== undefined && b.media_host !== null && !(typeof b.media_host === 'string' && (HOST_RE.test(b.media_host) || b.media_host.includes(MARKER)))) {
    add(rel, '"media_host" tiene que ser null o un nombre de dominio, sin https:// ni barras (por ejemplo medios.midominio.com)');
  }
  for (const f of ['voice.md', 'pillars.md']) {
    if (!fs.existsSync(path.join(dir, f))) add(path.join('brands', slug, f), 'no existe. Copiala de templates/brand-pack/');
  }
  checkBible(ws, slug, add);
}

/** If reunion.json names a bible that exists, no part of it may still be waiting to be filled in. */
function checkBible(ws, slug, add) {
  const file = path.join(ws, 'brands', slug, 'reunion.json');
  if (!fs.existsSync(file)) return;
  const r = readJsonFile(file);
  if (r.error || !r.value || typeof r.value.bible !== 'string' || !r.value.bible || r.value.bible.includes(MARKER)) return;
  const bible = path.resolve(ws, expandHome(r.value.bible));
  if (!fs.existsSync(bible) || !fs.statSync(bible).isFile()) return;
  const lines = fs.readFileSync(bible, 'utf8').split(/\r?\n/);
  const hits = lines.map((l, i) => (l.includes(`[${MARKER}`) || l.includes(`<${MARKER}`) ? i + 1 : 0)).filter(Boolean);
  if (hits.length) add(path.relative(ws, bible), `la biblia todavía tiene ${hits.length} parte(s) para completar (líneas ${hits.slice(0, 10).join(', ')}${hits.length > 10 ? ', …' : ''}). La reunión no arranca hasta completarlas`);
}

export async function main(argv, io) {
  parseArgs(argv);
  const { problems, warnings } = runDoctor({ env: io.env, home: io.home });
  const printWarnings = () => {
    if (!warnings.length) return;
    io.out(`Avisos (no frenan nada):\n`);
    for (const w of warnings) io.out(`- ${w}\n`);
  };
  if (!problems.length) {
    io.out('Todo en orden\n');
    printWarnings();
    return 0;
  }
  io.out(`Hay ${problems.length} cosa(s) para corregir:\n`);
  for (const p of problems) io.out(`- ${p}\n`);
  printWarnings();
  return 1;
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
