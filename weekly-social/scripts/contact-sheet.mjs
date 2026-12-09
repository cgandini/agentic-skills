#!/usr/bin/env node
/* ============================================================
   weekly-social — contact-sheet.mjs
   ------------------------------------------------------------
   Writes <week-dir>/review.html: one self-contained page for the human
   review gate. Grouped by brand, tier A first; each piece shows its media,
   its copy, goal, hypothesis, real fact and QA result.

   Usage: contact-sheet.mjs <week-dir> [--brands-dir <dir>]

   Images and videos are relative links, nothing is fetched from the network,
   and all text is HTML-escaped. It runs the same checks as qa.mjs but changes
   no piece.
   ============================================================ */

import fs from 'node:fs';
import path from 'node:path';
import { CliError, usageError, parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { resolveBrandsDir, writeFileAtomic } from './lib/piece.mjs';
import { runChecks } from './lib/qa-checks.mjs';
import { esc } from './lib/html.mjs';
import { parseInstant } from './lib/time.mjs';
import { resolveMedia } from './lib/media.mjs';

const CSS = `
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f5f5f4;color:#1c1917}
header,section{max-width:1100px;margin:0 auto;padding:16px}
h1{margin:0}h2{border-bottom:2px solid #1c1917;padding-bottom:4px;margin-top:32px}
.piece{background:#fff;border:1px solid #d6d3d1;border-radius:8px;padding:12px;margin:16px 0}
.piece.fail{border-color:#b91c1c}
.tier{display:inline-block;font-weight:700;padding:0 8px;border-radius:4px;background:#e7e5e4}
.tier.A{background:#fde68a}
.media{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.media img,.media video{max-height:320px;max-width:100%;border-radius:4px;background:#e7e5e4}
pre{white-space:pre-wrap;background:#fafaf9;border:1px solid #e7e5e4;padding:8px;border-radius:4px;margin:4px 0}
details.rules{background:#fff;border:1px solid #d6d3d1;border-radius:8px;padding:6px 12px;margin:12px 0}
details.rules summary{cursor:pointer;font-weight:600}
.dest{font-family:ui-monospace,monospace;font-size:13px}
dl{display:grid;grid-template-columns:max-content 1fr;gap:2px 12px;margin:8px 0}dt{font-weight:600}dd{margin:0}
.fail-text{color:#b91c1c}.warn-text{color:#a16207}.pass-text{color:#15803d}
`;

function mediaUrl(entry, rel) {
  // Relative to review.html, which sits in the week dir.
  const parts = ['pieces', entry.brand, entry.folder, ...String(rel).split('/')];
  return parts.map(encodeURIComponent).join('/');
}

function mediaHtml(entry) {
  const list = Array.isArray(entry.piece && entry.piece.media) ? entry.piece.media : [];
  return list
    .map((rel) => {
      // Only files that are really inside the piece folder are shown; a link or an escape is not.
      const resolved = resolveMedia(entry.dir, rel);
      if (!resolved.ok) return `<p class="fail-text">media not shown: ${esc(resolved.error)}</p>`;
      const url = esc(mediaUrl(entry, rel));
      const ext = path.extname(String(rel)).toLowerCase();
      if (['.mp4', '.mov'].includes(ext)) return `<video src="${url}" controls muted loop playsinline preload="metadata"></video>`;
      if (['.png', '.jpg', '.jpeg', '.webp', '.gif'].includes(ext)) return `<img src="${url}" alt="${esc(rel)}">`;
      return `<a href="${url}">${esc(rel)}</a>`;
    })
    .join('');
}

// Where each channel will really post: the handle and Postiz integration id from brand.json.
// The owner checks these against the account they expect before approving.
function destinationHtml(piece, brand) {
  const known = brand && brand.channels && typeof brand.channels === 'object' ? brand.channels : {};
  const channels = Array.isArray(piece.channels) ? piece.channels : [];
  const rows = channels.map((ch) => {
    const e = Object.hasOwn(known, ch) && known[ch] && typeof known[ch] === 'object' ? known[ch] : null;
    if (!e) return `<li><strong>${esc(ch)}</strong>: not in brand.json</li>`;
    const check = e.handle_check === false ? ' <span class="warn-text">(handle not checked against Postiz)</span>' : '';
    return `<li><strong>${esc(ch)}</strong>: handle <code>${esc(e.handle ?? 'none')}</code>, integration id <code>${esc(e.postiz_integration_id ?? 'none')}</code>${check}</li>`;
  });
  return rows.length ? `<ul class="dest">${rows.join('')}</ul>` : '';
}

// The brand's `forbidden` prose, collapsed: it is for the human and agent review, not machine-checked.
function forbiddenHtml(brand) {
  if (!brand || !Array.isArray(brand.forbidden) || !brand.forbidden.length) return '';
  const terms = Array.isArray(brand.forbidden_terms) ? brand.forbidden_terms : [];
  return `<details class="rules"><summary>Brand rules: forbidden (${brand.forbidden.length})</summary>
<ul>${brand.forbidden.map((f) => `<li>${esc(f)}</li>`).join('')}</ul>
<p>Machine-checked terms (forbidden_terms): ${terms.length ? terms.map((t) => `<code>${esc(t)}</code>`).join(' ') : 'none'}</p></details>`;
}

// One malformed piece becomes an error card; it never takes the sheet down.
function pieceHtml(r, brand) {
  try {
    return pieceCard(r, brand);
  } catch (e) {
    return `<article class="piece fail"><h3>${esc(r.entry.folder)}</h3><p class="fail-text">cannot be shown: ${esc(e.message)}</p></article>`;
  }
}

function pieceCard(r, brand) {
  const { entry } = r;
  const p = entry.piece;
  if (!p) return `<article class="piece fail"><h3>${esc(entry.folder)}</h3><p class="fail-text">${esc(entry.error)}</p></article>`;
  const obj = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : {});
  const copy = Object.entries(obj(p.copy)).map(([ch, text]) => `<h4>${esc(ch)}</h4><pre>${esc(text)}</pre>`).join('');
  const first = Object.entries(obj(p.first_comment)).filter(([, t]) => t).map(([ch, text]) => `<h4>first comment, ${esc(ch)}</h4><pre>${esc(text)}</pre>`).join('');
  const findings = [...r.errors.map((m) => `<li class="fail-text">FAIL: ${esc(m)}</li>`), ...r.warnings.map((m) => `<li class="warn-text">WARN: ${esc(m)}</li>`)].join('');
  return `<article class="piece${r.errors.length ? ' fail' : ''}">
<h3>${esc(p.id)} <span class="tier ${esc(p.risk_tier)}">tier ${esc(p.risk_tier)}</span> ${esc(p.format)} on ${esc(Array.isArray(p.channels) ? p.channels.join(', ') : p.channels)}</h3>
<div>${esc(p.publish_at)} | status ${esc(p.status)} | QA <strong class="${r.errors.length ? 'fail-text' : 'pass-text'}">${r.errors.length ? 'FAIL' : 'PASS'}</strong></div>
${destinationHtml(p, brand)}
<div class="media">${mediaHtml(entry)}</div>
${copy}${first}
<dl><dt>Goal</dt><dd>${esc(p.goal)}</dd><dt>Pillar</dt><dd>${esc(p.pillar)}</dd><dt>Hypothesis</dt><dd>${esc(p.hypothesis)}</dd><dt>Real fact</dt><dd>${esc(p.real_fact)}</dd></dl>
${findings ? `<ul>${findings}</ul>` : '<p class="pass-text">No QA findings.</p>'}
</article>`;
}

export function renderSheet(result) {
  const tierRank = (r) => (r.entry.piece && r.entry.piece.risk_tier === 'A' ? 0 : 1);
  const at = (r) => (r.entry.piece && parseInstant(r.entry.piece.publish_at)?.getTime()) || 0;
  const sections = Object.entries(result.brands)
    .map(([slug, brand]) => {
      const pieces = [...brand.pieces].sort((a, b) => tierRank(a) - tierRank(b) || at(a) - at(b));
      const notes = [...brand.notes.errors.map((m) => `<li class="fail-text">FAIL: ${esc(m)}</li>`), ...brand.notes.warnings.map((m) => `<li class="warn-text">WARN: ${esc(m)}</li>`)].join('');
      return `<section><h2>${esc(slug)}</h2>${notes ? `<ul>${notes}</ul>` : ''}${forbiddenHtml(brand.brand)}${pieces.map((r) => pieceHtml(r, brand.brand)).join('\n')}</section>`;
    })
    .join('\n');
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Review ${esc(result.week)}</title><style>${CSS}</style></head>
<body><header><h1>Review ${esc(result.week)}</h1><p>${result.pieces.length} pieces. Tier A first inside each brand.</p></header>
${sections}
</body></html>
`;
}

export async function main(argv, io) {
  const args = parseArgs(argv, ['brands-dir']);
  if (args._.length !== 1) throw usageError('usage: contact-sheet.mjs <week-dir> [--brands-dir <dir>]');
  const weekDir = path.resolve(args._[0]);
  if (!fs.existsSync(weekDir) || !fs.statSync(weekDir).isDirectory()) throw usageError(`week dir not found: ${weekDir}`);
  const brandsDir = resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home });
  if (!fs.existsSync(brandsDir)) throw usageError(`brands dir not found: ${brandsDir}`);
  const result = runChecks({ weekDir, brandsDir, now: io.now() });
  if (!result.pieces.length) throw new CliError(`no pieces under ${path.join(weekDir, 'pieces')}`, 1);
  const out = path.join(weekDir, 'review.html');
  writeFileAtomic(out, renderSheet(result));
  io.out(`${out}\n`);
  return 0;
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
