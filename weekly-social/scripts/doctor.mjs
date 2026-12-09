#!/usr/bin/env node
// doctor.mjs: checks that your workspace folder ($WEEKLY_SOCIAL_HOME) is complete
// before you use the skill. It publishes nothing and never prints key values.
// Output language follows config.json "language" ("es..." means Spanish, anything else
// English). If config.json is missing or unreadable, each line shows Spanish / English.
//
// Checks:
//   - WEEKLY_SOCIAL_HOME (or its old alias SOCIAL_OPS_HOME) is set and the folder exists
//   - config.json is valid and has its required keys
//   - every brand in config.brands has brands/<slug>/brand.json with its required keys
//   - EVERY *.json in config.json and brands/*/ can be read and has no "COMPLETAR" text
//     (files of other skills, such as stories.json, outreach.json or meeting.json, only get
//     this generic check: each skill checks its own content)
//   - ~/.config/weekly-social/postiz.env exists and defines POSTIZ_API_URL (https, or http only
//     for localhost) and POSTIZ_API_KEY
//   - media_host of each brand is null or a domain name
//   - if brands/<slug>/meeting.json names a bible that exists, it has no parts left to fill in
//     (text that says COMPLETAR, in square or angle brackets)
//   - tools.node_path: if empty or without Playwright, only warns (it may be installed globally)
//
// Exit code: 0 all good (warnings allowed), 1 something to fix.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { parseEnvFile, envFilePath, workspaceDir } from './lib/env.mjs';
import { SLUG_RE } from './lib/piece.mjs';

const MARKER = 'COMPLETAR';
const CONFIG_REQUIRED = ['owner_name', 'language', 'timezone', 'brands'];
const BRAND_REQUIRED = ['slug', 'name', 'status', 'language', 'cadence', 'channels'];
const HOST_RE = /^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i;

// One table, one code path: every message the person reads has a Spanish and an English
// version. `lang` is 'es', 'en' or 'both' (Spanish / English on one line, when config.json
// cannot tell us the person's language).
const M = {
  noHome: { es: () => 'no está definido. Tiene que apuntar a tu carpeta de trabajo (la que tiene config.json y brands/). Ejemplo: WEEKLY_SOCIAL_HOME=~/mis-marcas', en: () => 'is not set. It must point to your workspace folder (the one with config.json and brands/). Example: WEEKLY_SOCIAL_HOME=~/my-brands' },
  noFolder: { es: (ws) => `la carpeta ${ws} no existe`, en: (ws) => `the folder ${ws} does not exist` },
  invalidJson: { es: (e) => `no es un JSON válido (${e})`, en: (e) => `is not valid JSON (${e})` },
  fillIn: { es: (p) => `falta completar "${p}" (todavía dice ${MARKER})`, en: (p) => `"${p}" still needs filling in (it still says ${MARKER})` },
  root: { es: () => '(raíz)', en: () => '(root)' },
  noConfig: { es: (ws) => `no existe en ${ws}. Copiá config.example.json de la skill y completalo`, en: (ws) => `does not exist in ${ws}. Copy config.example.json from the skill and fill it in` },
  mustBeObject: { es: () => 'tiene que ser un objeto JSON', en: () => 'must be a JSON object' },
  missingKey: { es: (k) => `falta la clave "${k}"`, en: (k) => `the key "${k}" is missing` },
  badTimezone: { es: (z) => `"timezone" no es una zona horaria válida: ${z}`, en: (z) => `"timezone" is not a valid time zone: ${z}` },
  badBrands: { es: () => '"brands" tiene que ser una lista de nombres de marca (minúsculas, números y guiones)', en: () => '"brands" must be a list of brand names (lowercase letters, digits and hyphens)' },
  envMissing: { es: (n) => `no existe, o falta ${n}. Copiá postiz.env.example de la skill y completalo`, en: (n) => `does not exist, or ${n} is missing. Copy postiz.env.example from the skill and fill it in` },
  envNoDefine: { es: (n) => `no define ${n}`, en: (n) => `does not define ${n}` },
  envVar: { es: () => 'POSTIZ_API_URL (variable de entorno)', en: () => 'POSTIZ_API_URL (environment variable)' },
  badUrl: { es: () => 'POSTIZ_API_URL no es una dirección válida. Tiene que ser la de la API con la versión al final, por ejemplo https://postiz.midominio.com/api/public/v1', en: () => 'POSTIZ_API_URL is not a valid address. It must be the API base with the version at the end, for example https://postiz.mydomain.com/api/public/v1' },
  needHttps: { es: () => 'POSTIZ_API_URL tiene que empezar con https:// (http:// solo sirve para localhost), porque la clave viaja en cada pedido', en: () => 'POSTIZ_API_URL must start with https:// (http:// only works for localhost), because the key travels in every request' },
  urlCreds: { es: () => 'POSTIZ_API_URL no puede llevar usuario ni contraseña adentro', en: () => 'POSTIZ_API_URL must not contain a user name or password' },
  nodePathEmpty: { es: () => '"tools.node_path" está vacío. Está bien si instalaste Playwright de forma global (npm install -g playwright); si lo instalaste en una carpeta, poné ahí la ruta de su node_modules', en: () => '"tools.node_path" is empty. That is fine if you installed Playwright globally (npm install -g playwright); if you installed it in a folder, put the path of its node_modules here' },
  nodePathBad: { es: (abs) => `"tools.node_path" apunta a ${abs}, pero ahí no encuentro playwright. Revisá la ruta, o dejala en null si Playwright está instalado de forma global`, en: (abs) => `"tools.node_path" points to ${abs}, but I cannot find playwright there. Check the path, or leave it as null if Playwright is installed globally` },
  noBrand: { es: (slug) => `no existe (la marca "${slug}" está en config.json). Si el nombre de tu marca es otro, corregí "brands" en config.json; si es esta, copiá templates/brand-pack/ a brands/${slug}/ (la carpeta es/ o en/ según tu idioma, más brand.example.json y competitors.json) y renombrá brand.example.json a brand.json`, en: (slug) => `does not exist (the brand "${slug}" is listed in config.json). If your brand has another name, fix "brands" in config.json; if it is this one, copy templates/brand-pack/ into brands/${slug}/ (the es/ or en/ folder for your language, plus brand.example.json and competitors.json) and rename brand.example.json to brand.json` },
  slugMismatch: { es: (s, slug) => `"slug" dice "${s}" pero la carpeta se llama "${slug}"`, en: (s, slug) => `"slug" says "${s}" but the folder is named "${slug}"` },
  badHost: { es: () => '"media_host" tiene que ser null o un nombre de dominio, sin https:// ni barras (por ejemplo medios.midominio.com)', en: () => '"media_host" must be null or a domain name, without https:// or slashes (for example media.mydomain.com)' },
  copyFromPack: { es: () => 'no existe. Copiala de templates/brand-pack/es/ (o en/)', en: () => 'does not exist. Copy it from templates/brand-pack/en/ (or es/)' },
  bibleOpen: { es: (n, lines, more) => `la biblia todavía tiene ${n} parte(s) para completar (líneas ${lines}${more ? ', …' : ''}). La reunión no arranca hasta completarlas`, en: (n, lines, more) => `the bible still has ${n} part(s) to fill in (lines ${lines}${more ? ', …' : ''}). The meeting does not start until they are filled in` },
  allGood: { es: () => 'Todo en orden', en: () => 'All good' },
  warnHead: { es: () => 'Avisos (no frenan nada):', en: () => 'Warnings (they stop nothing):' },
  problemsHead: { es: (n) => `Hay ${n} cosa(s) para corregir:`, en: (n) => `There are ${n} thing(s) to fix:` },
};

/** Language of the messages: 'es' if config.language starts with "es", 'en' for any other
 *  language, 'both' when config.json is missing, unreadable or has no usable language. */
export function messageLang(configValue) {
  const l = configValue && typeof configValue === 'object' && !Array.isArray(configValue) ? configValue.language : null;
  if (typeof l !== 'string' || !l.trim()) return 'both';
  return l.trim().toLowerCase().startsWith('es') ? 'es' : 'en';
}

function makeMsg(lang) {
  return (key, ...args) => {
    const m = M[key];
    return lang === 'both' ? `${m.es(...args)} / ${m.en(...args)}` : m[lang](...args);
  };
}

/** Rutas (a.b[2].c) de todos los textos que contienen el marcador. */
function placeholderPaths(value, here, rootLabel) {
  if (typeof value === 'string') return value.includes(MARKER) ? [here || rootLabel] : [];
  if (Array.isArray(value)) return value.flatMap((v, i) => placeholderPaths(v, `${here}[${i}]`, rootLabel));
  if (value && typeof value === 'object') {
    return Object.entries(value).flatMap(([k, v]) => placeholderPaths(v, here ? `${here}.${k}` : k, rootLabel));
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

/** Returns { problems, warnings, lang }. Problems make the exit code 1; warnings do not. */
export function runDoctor({ env, home }) {
  const problems = [];
  const warnings = [];
  const done = (lang) => ({ problems: [...new Set(problems)], warnings: [...new Set(warnings)], lang });

  const root = workspaceDir(env);
  if (!root) {
    const m = makeMsg('both');
    problems.push(`WEEKLY_SOCIAL_HOME: ${m('noHome')}`);
    return done('both');
  }
  const ws = path.resolve(root);
  if (!fs.existsSync(ws) || !fs.statSync(ws).isDirectory()) {
    problems.push(`WEEKLY_SOCIAL_HOME: ${makeMsg('both')('noFolder', ws)}`);
    return done('both');
  }

  // The language comes from config.json, so read it before saying anything else.
  const configFile = path.join(ws, 'config.json');
  const configRead = fs.existsSync(configFile) ? readJsonFile(configFile) : { error: 'missing' };
  const lang = messageLang(configRead.error ? null : configRead.value);
  const m = makeMsg(lang);
  const add = (file, key, ...args) => problems.push(`${file}: ${m(key, ...args)}`);
  const warn = (file, key, ...args) => warnings.push(`${file}: ${m(key, ...args)}`);

  // Todos los JSON del espacio de trabajo: parseo genérico y marcador.
  const jsonFiles = [];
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
    const r = file === configFile ? configRead : readJsonFile(file);
    if (r.error) {
      add(rel, 'invalidJson', r.error);
      continue;
    }
    parsed.set(file, r.value);
    for (const p of placeholderPaths(r.value, '', m('root'))) add(rel, 'fillIn', p);
  }

  // config.json
  const config = parsed.get(configFile);
  if (!fs.existsSync(configFile)) {
    add('config.json', 'noConfig', ws);
  } else if (parsed.has(configFile)) {
    if (config === null || typeof config !== 'object' || Array.isArray(config)) {
      add('config.json', 'mustBeObject');
    } else {
      for (const k of CONFIG_REQUIRED) {
        if (config[k] === undefined || config[k] === null || config[k] === '') add('config.json', 'missingKey', k);
      }
      if (config.timezone && typeof config.timezone === 'string' && !config.timezone.includes(MARKER)) {
        try {
          new Intl.DateTimeFormat('en', { timeZone: config.timezone });
        } catch {
          add('config.json', 'badTimezone', config.timezone);
        }
      }
      if (Array.isArray(config.brands) && config.brands.some((b) => typeof b === 'string' && b.includes(MARKER))) {
        // already reported as "still needs filling in": there is no brand to check yet
      } else if (config.brands !== undefined && config.brands !== null) {
        if (!Array.isArray(config.brands) || !config.brands.length || config.brands.some((b) => typeof b !== 'string' || !SLUG_RE.test(b))) {
          add('config.json', 'badBrands');
        } else {
          for (const slug of config.brands) checkBrand(ws, slug, add);
        }
      }
      checkNodePath(ws, config, warn);
    }
  }

  // postiz.env (values are never printed)
  const envFile = envFilePath(home);
  let fromFile = {};
  if (fs.existsSync(envFile)) fromFile = parseEnvFile(fs.readFileSync(envFile, 'utf8'));
  for (const name of ['POSTIZ_API_URL', 'POSTIZ_API_KEY']) {
    if (!(fromFile[name] || '').trim() && !(env[name] || '').trim()) {
      add(envFile, fs.existsSync(envFile) ? 'envNoDefine' : 'envMissing', name);
    }
  }
  // Same precedence as the scripts: the environment first, then the file.
  const apiUrl = ((env.POSTIZ_API_URL || '').trim() || (fromFile.POSTIZ_API_URL || '').trim());
  if (apiUrl) {
    const where = (env.POSTIZ_API_URL || '').trim() ? m('envVar') : envFile;
    let url = null;
    try { url = new URL(apiUrl); } catch { add(where, 'badUrl'); }
    if (url) {
      const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
      if (url.protocol !== 'https:' && !(url.protocol === 'http:' && local)) add(where, 'needHttps');
      if (url.username || url.password) add(where, 'urlCreds');
    }
  }
  return done(lang);
}

function expandHome(p) {
  return p === '~' || p.startsWith('~/') ? path.join(os.homedir(), p.slice(1)) : p;
}

/** tools.node_path is optional (Playwright may be installed globally): only warnings. */
function checkNodePath(ws, config, warn) {
  const tools = config.tools && typeof config.tools === 'object' ? config.tools : {};
  const v = tools.node_path;
  if (v === undefined || v === null || v === '') {
    warn('config.json', 'nodePathEmpty');
    return;
  }
  if (typeof v !== 'string' || v.includes(MARKER)) return; // already reported as a placeholder
  const abs = path.resolve(ws, expandHome(v));
  if (!fs.existsSync(path.join(abs, 'playwright'))) warn('config.json', 'nodePathBad', abs);
}

function checkBrand(ws, slug, add) {
  const dir = path.join(ws, 'brands', slug);
  const rel = path.join('brands', slug, 'brand.json');
  const file = path.join(dir, 'brand.json');
  if (!fs.existsSync(file)) {
    add(rel, 'noBrand', slug);
    return;
  }
  const r = readJsonFile(file);
  if (r.error) return; // already reported above
  const b = r.value;
  if (!b || typeof b !== 'object' || Array.isArray(b)) {
    add(rel, 'mustBeObject');
    return;
  }
  for (const k of BRAND_REQUIRED) {
    if (b[k] === undefined || b[k] === null || b[k] === '') add(rel, 'missingKey', k);
  }
  if (typeof b.slug === 'string' && !b.slug.includes(MARKER) && b.slug !== slug) add(rel, 'slugMismatch', b.slug, slug);
  if (b.media_host !== undefined && b.media_host !== null && !(typeof b.media_host === 'string' && (HOST_RE.test(b.media_host) || b.media_host.includes(MARKER)))) {
    add(rel, 'badHost');
  }
  for (const f of ['voice.md', 'pillars.md']) {
    if (!fs.existsSync(path.join(dir, f))) add(path.join('brands', slug, f), 'copyFromPack');
  }
  checkBible(ws, slug, add);
}

/** If meeting.json names a bible that exists, no part of it may still be waiting to be filled in. */
function checkBible(ws, slug, add) {
  const file = path.join(ws, 'brands', slug, 'meeting.json');
  if (!fs.existsSync(file)) return;
  const r = readJsonFile(file);
  if (r.error || !r.value || typeof r.value.bible !== 'string' || !r.value.bible || r.value.bible.includes(MARKER)) return;
  const bible = path.resolve(ws, expandHome(r.value.bible));
  if (!fs.existsSync(bible) || !fs.statSync(bible).isFile()) return;
  const lines = fs.readFileSync(bible, 'utf8').split(/\r?\n/);
  const hits = lines.map((l, i) => (l.includes(`[${MARKER}`) || l.includes(`<${MARKER}`) ? i + 1 : 0)).filter(Boolean);
  if (hits.length) add(path.relative(ws, bible), 'bibleOpen', hits.length, hits.slice(0, 10).join(', '), hits.length > 10);
}

export async function main(argv, io) {
  parseArgs(argv);
  const { problems, warnings, lang } = runDoctor({ env: io.env, home: io.home });
  const m = makeMsg(lang);
  const printWarnings = () => {
    if (!warnings.length) return;
    io.out(`${m('warnHead')}\n`);
    for (const w of warnings) io.out(`- ${w}\n`);
  };
  if (!problems.length) {
    io.out(`${m('allGood')}\n`);
    printWarnings();
    return 0;
  }
  io.out(`${m('problemsHead', problems.length)}\n`);
  for (const p of problems) io.out(`- ${p}\n`);
  printWarnings();
  return 1;
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
