#!/usr/bin/env node
/* ============================================================
   weekly-social — contact-sheet.mjs
   ------------------------------------------------------------
   Writes <week-dir>/review.html: one self-contained page for the human
   review gate. Grouped by brand, then strictly by publishing time. Each brand
   opens with an agenda (one line per piece, linked to its card); the cards
   follow under one heading per day. A card title says when the piece goes out
   ("Lunes 14 · 10:00", "Hoy, ..."), what it is and where ("Reel · Instagram y
   Facebook"), then the destination account, media, copy, goal, hypothesis,
   real fact and the QA result in plain words.

   Usage: contact-sheet.mjs <week-dir> [--brands-dir <dir>]

   Language and time zone come from <workspace>/config.json (`language`,
   `timezone`); defaults: Spanish and America/Argentina/Buenos_Aires.
   Images and videos are relative links, nothing is fetched from the network,
   and all text is HTML-escaped. It runs the same checks as qa.mjs but changes
   no piece.
   ============================================================ */

import fs from 'node:fs';
import path from 'node:path';
import { CliError, usageError, parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { workspaceDir } from './lib/env.mjs';
import { resolveBrandsDir, writeFileAtomic } from './lib/piece.mjs';
import { runChecks } from './lib/qa-checks.mjs';
import { esc } from './lib/html.mjs';
import { parseInstant } from './lib/time.mjs';
import { resolveMedia } from './lib/media.mjs';
import {
  LABELS, DEFAULT_LANG, DEFAULT_TIME_ZONE, normalizeLang, isValidTimeZone, readReviewSettings,
  describeSlot, formatDayHeading, formatRange, formatGenerated, zoneName, zoneOffsetMinutes, offsetLabel,
  formatWord, channelName, channelList, statusWord, statusTone, goalWord,
} from './lib/review-format.mjs';

// The workspace that holds config.json. Which env variable names it is one of the
// few lines that differ between the social-ops and weekly-social copies.
const workspaceOf = (env) => workspaceDir(env);

const CSS = `
*{box-sizing:border-box}
body{font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;margin:0;background:#f5f5f4;color:#1c1917}
.wrap{max-width:1000px;margin:0 auto;padding:0 20px 40px}
.top{padding:28px 0 8px}
h1{font-size:28px;line-height:1.25;margin:0 0 6px}
.summary{font-size:18px;margin:0 0 4px}
.meta{color:#57534e;font-size:14px;margin:0}
.brand{margin-top:28px}
h2{font-size:24px;margin:0 0 12px;padding-bottom:6px;border-bottom:2px solid #1c1917;display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline}
h2 .slug,h2 .n{font-size:15px;font-weight:500;color:#57534e}
ul.notes{margin:8px 0;padding-left:20px}
.agenda{background:#fff;border:1px solid #d6d3d1;border-radius:10px;padding:12px 16px;margin:12px 0 20px}
.agenda h3{font-size:16px;margin:0 0 6px}
.agenda ol{list-style:none;margin:0;padding:0}
.agenda li{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:4px 10px;padding:5px 0;border-top:1px solid #f5f5f4}
.agenda .ag-pills{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:6px}
.agenda li.newday{border-top:1px solid #d6d3d1;margin-top:4px;padding-top:8px}
.agenda li:first-child{border-top:0;margin-top:0}
.agenda a{color:#1c1917;text-decoration:none;font-variant-numeric:tabular-nums}
.agenda a:hover .ag-when,.agenda a:focus .ag-when{text-decoration:underline}
.ag-when{font-weight:600}
.agenda li.story a{color:#44403c}
.agenda li.story .ag-when{font-weight:500}
.day{margin:0 0 8px}
.day-h{position:sticky;top:0;z-index:1;background:#f5f5f4;font-size:20px;margin:0;padding:14px 0 8px;display:flex;align-items:center;gap:10px;border-bottom:1px solid #d6d3d1}
.card{background:#fff;border:1px solid #d6d3d1;border-left:6px solid #d6d3d1;border-radius:10px;padding:18px 20px;margin:16px 0;scroll-margin-top:64px}
.card.problems{border-color:#fca5a5;border-left-color:#b91c1c}
.card.story{border-left-color:#7c3aed;padding:14px 18px}
.card.story.problems{border-left-color:#b91c1c}
.when{font-size:22px;font-weight:600;line-height:1.3;margin:0;font-variant-numeric:tabular-nums}
.card.story .when{font-size:20px}
.zone{font-size:14px;font-weight:400;color:#57534e;white-space:nowrap}
.what{font-size:18px;margin:2px 0 0}
.pid{font-size:13px;color:#78716c;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;margin:4px 0 0;overflow-wrap:anywhere}
.pills{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0}
.pill{display:inline-block;font-size:14px;font-weight:600;line-height:1.3;padding:3px 10px;border-radius:999px;border:1px solid transparent;white-space:nowrap}
.s-green{background:#dcfce7;color:#14532d;border-color:#86efac}
.s-red{background:#fee2e2;color:#7f1d1d;border-color:#fca5a5}
.s-amber{background:#fef3c7;color:#713f12;border-color:#fcd34d}
.s-blue{background:#dbeafe;color:#1e3a8a;border-color:#93c5fd}
.s-grey{background:#f5f5f4;color:#44403c;border-color:#d6d3d1}
.s-violet{background:#ede9fe;color:#4c1d95;border-color:#c4b5fd}
.s-tier{background:#ffedd5;color:#7c2d12;border-color:#fdba74}
.s-today{background:#1d4ed8;color:#fff}
.s-tomorrow{background:#dbeafe;color:#1e3a8a;border-color:#93c5fd}
.day-h .pill{font-size:13px;text-transform:uppercase;letter-spacing:.04em}
.findings{list-style:none;margin:12px 0 0;padding:10px 12px;border-radius:8px;background:#fef2f2;border:1px solid #fecaca}
.findings.warn-only{background:#fffbeb;border-color:#fde68a}
.findings li{margin:2px 0}
.fail-text{color:#991b1b}.warn-text{color:#854d0e}.pass-text{color:#166534}
.dest{margin:12px 0 0;font-size:15px}
.dest h4{margin:0;font-size:14px;color:#57534e;font-weight:600}
.dest ul{margin:2px 0 0;padding-left:20px}
.dest code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:14px;background:#f5f5f4;padding:0 4px;border-radius:4px;overflow-wrap:anywhere}
.body{display:grid;grid-template-columns:auto minmax(0,1fr);gap:20px;margin-top:14px;align-items:start}
.body.multi,.body.nomedia{grid-template-columns:minmax(0,1fr)}
.media{display:flex;gap:10px;overflow-x:auto;padding-bottom:4px}
.media img,.media video{display:block;height:auto;width:auto;max-height:420px;max-width:100%;border-radius:6px;background:#e7e5e4;border:1px solid #e7e5e4;flex:0 0 auto}
.body.multi .media img,.body.multi .media video{max-height:300px;max-width:none}
.card.story .media img,.card.story .media video{max-height:300px}
.text h4{font-size:14px;color:#57534e;margin:12px 0 4px;font-weight:600}
.text h4:first-child{margin-top:0}
pre{font:inherit;white-space:pre-wrap;overflow-wrap:anywhere;background:#fafaf9;border:1px solid #e7e5e4;padding:10px 12px;border-radius:6px;margin:0}
.empty{color:#78716c;font-style:italic;margin:0}
dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:4px 14px;margin:12px 0 0;font-size:15px}
dt{font-weight:600;color:#44403c}dd{margin:0;overflow-wrap:anywhere}
details.more{margin-top:10px;font-size:15px}
details.more summary,details.rules summary{cursor:pointer;font-weight:600;color:#44403c}
details.rules{background:#fff;border:1px solid #d6d3d1;border-radius:10px;padding:8px 14px;margin:12px 0}
a.file{overflow-wrap:anywhere}
@media (max-width:700px){
  .wrap{padding:0 12px 32px}
  h1{font-size:23px}
  .summary{font-size:16px}
  .card{padding:14px}
  .when{font-size:20px}
  .body{grid-template-columns:minmax(0,1fr)}
  .media img,.media video{max-height:380px}
  .body.multi .media img,.body.multi .media video{max-height:260px}
  dl{grid-template-columns:minmax(0,1fr)}
  dd{margin-bottom:6px}
  .agenda .ag-sep{display:none}
  .agenda .ag-what{display:block;font-size:15px}
}
`;

function mediaUrl(entry, rel) {
  // Relative to review.html, which sits in the week dir.
  const parts = ['pieces', entry.brand, entry.folder, ...String(rel).split('/')];
  return parts.map(encodeURIComponent).join('/');
}

function mediaHtml(entry, L) {
  const list = Array.isArray(entry.piece && entry.piece.media) ? entry.piece.media : [];
  return list
    .map((rel) => {
      // Only files that are really inside the piece folder are shown; a link or an escape is not.
      const resolved = resolveMedia(entry.dir, rel);
      if (!resolved.ok) return `<p class="fail-text">${esc(L.mediaNotShown)} ${esc(resolved.error)}</p>`;
      const url = esc(mediaUrl(entry, rel));
      const ext = path.extname(String(rel)).toLowerCase();
      if (['.mp4', '.mov'].includes(ext)) return `<video src="${url}" controls muted loop playsinline preload="metadata"></video>`;
      if (['.png', '.jpg', '.jpeg', '.webp', '.gif'].includes(ext)) return `<img src="${url}" alt="${esc(rel)}">`;
      return `<a class="file" href="${url}">${esc(rel)}</a>`;
    })
    .join('');
}

// Where each channel will really post: the handle and Postiz integration id from brand.json.
// The owner checks these against the account they expect before approving.
function destinationHtml(piece, brand, L) {
  const known = brand && brand.channels && typeof brand.channels === 'object' ? brand.channels : {};
  const channels = Array.isArray(piece.channels) ? piece.channels : [];
  const rows = channels.map((ch) => {
    const e = Object.hasOwn(known, ch) && known[ch] && typeof known[ch] === 'object' ? known[ch] : null;
    if (!e) return `<li><strong>${esc(channelName(ch))}</strong>: <span class="fail-text">${esc(L.notInBrand)}</span></li>`;
    const check = e.handle_check === false ? ` <span class="warn-text">(${esc(L.handleNotChecked)})</span>` : '';
    return `<li><strong>${esc(channelName(ch))}</strong>: ${esc(L.account)} <code>${esc(e.handle ?? L.none)}</code> · ${esc(L.postizId)} <code>${esc(e.postiz_integration_id ?? L.none)}</code>${check}</li>`;
  });
  return rows.length ? `<div class="dest"><h4>${esc(L.destination)}</h4><ul>${rows.join('')}</ul></div>` : '';
}

// The brand's `forbidden` prose, collapsed: it is for the human and agent review, not machine-checked.
function forbiddenHtml(brand, L) {
  if (!brand || !Array.isArray(brand.forbidden) || !brand.forbidden.length) return '';
  const terms = Array.isArray(brand.forbidden_terms) ? brand.forbidden_terms : [];
  return `<details class="rules"><summary>${esc(L.brandRules(brand.forbidden.length))}</summary>
<ul>${brand.forbidden.map((f) => `<li>${esc(f)}</li>`).join('')}</ul>
<p>${esc(L.checkedTerms)} ${terms.length ? terms.map((t) => `<code>${esc(t)}</code>`).join(' ') : esc(L.none)}</p></details>`;
}

function findingsHtml(errors, warnings, L) {
  const items = [
    ...errors.map((m) => `<li class="fail-text"><strong>${esc(L.problem)}</strong> ${esc(m)}</li>`),
    ...warnings.map((m) => `<li class="warn-text"><strong>${esc(L.warning)}</strong> ${esc(m)}</li>`),
  ].join('');
  return items ? `<ul class="findings${errors.length ? '' : ' warn-only'}">${items}</ul>` : '';
}

const obj = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : {});
const isStory = (p) => Boolean(p) && p.format === 'story';

// One malformed piece becomes an error card; it never takes the sheet down.
function pieceHtml(item, brand, opts) {
  try {
    return pieceCard(item, brand, opts);
  } catch (e) {
    return errorCard(item, `${opts.L.cannotShow} ${e.message}`, opts.L);
  }
}

function errorCard(item, message, L) {
  return `<article class="card problems" id="${item.anchor}"><p class="when">${esc(item.r.entry.folder)}</p>
<div class="pills"><span class="pill s-red">${esc(L.qaProblems(Math.max(1, item.r.errors.length)))}</span></div>
<p class="fail-text">${esc(message)}</p>${findingsHtml(item.r.errors, item.r.warnings, L)}</article>`;
}

function pieceCard(item, brand, opts) {
  const { r, slot } = item;
  const { L, lang } = opts;
  const { entry } = r;
  const p = entry.piece;
  if (!p) return errorCard(item, `${L.cannotShow} ${entry.error}`, L);
  const story = isStory(p);
  const problems = r.errors.length;

  const pills = [
    `<span class="pill s-${statusTone(p.status)}">${esc(statusWord(p.status, lang))}</span>`,
    problems ? `<span class="pill s-red">${esc(L.qaProblems(problems))}</span>` : `<span class="pill s-green">${esc(L.qaOk)}</span>`,
    r.warnings.length ? `<span class="pill s-amber">${esc(L.warnings(r.warnings.length))}</span>` : '',
    p.risk_tier === 'A' ? `<span class="pill s-tier">${esc(L.tierA)}</span>` : '',
    story ? `<span class="pill s-violet">${esc(L.storyChip)}</span>` : '',
  ].join('');

  // Stories carry no caption on Instagram: an empty story text is left out, not flagged.
  const copyEntries = Object.entries(obj(p.copy)).filter(([, t]) => !(story && !String(t ?? '').trim()));
  const copy = copyEntries
    .map(([ch, text]) => `<h4>${esc(L.copyFor(channelName(ch)))}</h4>${String(text ?? '').trim() ? `<pre>${esc(text)}</pre>` : `<p class="empty">${esc(L.emptyText)}</p>`}`)
    .join('');
  const first = Object.entries(obj(p.first_comment))
    .filter(([, t]) => t)
    .map(([ch, text]) => `<h4>${esc(L.firstComment(channelName(ch)))}</h4><pre>${esc(text)}</pre>`)
    .join('');
  const facts = `<dl><dt>${esc(L.goal)}</dt><dd>${esc(goalWord(p.goal, lang))}</dd><dt>${esc(L.pillar)}</dt><dd>${esc(p.pillar)}</dd><dt>${esc(L.hypothesis)}</dt><dd>${esc(p.hypothesis)}</dd><dt>${esc(L.realFact)}</dt><dd>${esc(p.real_fact)}</dd></dl>`;
  const text = `${copy}${first}${story ? `<details class="more"><summary>${esc(L.details)}</summary>${facts}</details>` : facts}`;

  const media = mediaHtml(entry, L);
  const count = Array.isArray(p.media) ? p.media.length : 0;
  const layout = !media ? 'nomedia' : count > 1 ? 'multi' : 'single';

  return `<article class="card${story ? ' story' : ''}${problems ? ' problems' : ''}" id="${item.anchor}">
<p class="when">${esc(slot.title)}${slot.note ? ` <span class="zone">${esc(slot.note)}</span>` : ''}</p>
<p class="what">${esc(formatWord(p.format, lang))} · ${esc(channelList(p.channels, lang))}</p>
<p class="pid">${esc(p.id)}</p>
<div class="pills">${pills}</div>
${findingsHtml(r.errors, r.warnings, L)}
${destinationHtml(p, brand, L)}
<div class="body ${layout}">${media ? `<div class="media">${media}</div>` : ''}<div class="text">${text}</div></div>
</article>`;
}

function agendaHtml(items, opts) {
  const { L, lang } = opts;
  let lastKey;
  const rows = items.map((item) => {
    const p = item.r.entry.piece;
    const newDay = lastKey !== undefined && item.slot.key !== lastKey;
    lastKey = item.slot.key;
    let when;
    let what;
    let pills = '';
    try {
      when = item.slot.date ? `${item.slot.short} · ${item.slot.time}` : L.noDate;
      what = p ? `${formatWord(p.format, lang)} · ${channelList(p.channels, lang, 'comma')}` : String(item.r.entry.folder);
      if (p) pills += `<span class="pill s-${statusTone(p.status)}">${esc(statusWord(p.status, lang))}</span>`;
    } catch {
      when = L.noDate;
      what = String(item.r.entry.folder);
    }
    if (item.r.errors.length || !p) pills += `<span class="pill s-red">${esc(L.qaProblems(Math.max(1, item.r.errors.length)))}</span>`;
    if (item.slot.rel) pills = `<span class="pill s-${item.slot.rel}">${esc(L[item.slot.rel])}</span>${pills}`;
    const cls = [newDay ? 'newday' : '', isStory(p) ? 'story' : ''].filter(Boolean).join(' ');
    return `<li${cls ? ` class="${cls}"` : ''}><a href="#${item.anchor}"><span class="ag-when">${esc(when)}</span><span class="ag-sep"> · </span><span class="ag-what">${esc(what)}</span></a><span class="ag-pills">${pills}</span></li>`;
  });
  return `<nav class="agenda" aria-label="${esc(L.agenda)}"><h3>${esc(L.agenda)}</h3><ol>${rows.join('')}</ol></nav>`;
}

function slotOf(r, opts) {
  const p = r.entry.piece;
  const iso = p && p.publish_at;
  try {
    return describeSlot(iso, typeof iso === 'string' ? parseInstant(iso) : null, opts);
  } catch {
    return describeSlot(iso, null, opts);
  }
}

function brandSection(slug, b, opts, counter) {
  const { L } = opts;
  const items = b.pieces.map((r) => ({ r, slot: slotOf(r, opts) }));
  // Strictly by time; pieces without a usable date go last; ties by id.
  items.sort((x, y) => {
    const a = x.slot.date ? x.slot.date.getTime() : Infinity;
    const c = y.slot.date ? y.slot.date.getTime() : Infinity;
    if (a !== c) return a < c ? -1 : 1;
    const ia = String(x.r.entry.piece?.id ?? x.r.entry.folder);
    const ib = String(y.r.entry.piece?.id ?? y.r.entry.folder);
    return ia < ib ? -1 : ia > ib ? 1 : 0;
  });
  for (const item of items) item.anchor = `p${++counter.n}`;

  const days = [];
  for (const item of items) {
    const last = days[days.length - 1];
    if (last && last.key === item.slot.key) last.items.push(item);
    else days.push({ key: item.slot.key, slot: item.slot, items: [item] });
  }
  const dayHtml = days
    .map((d) => {
      const heading = d.slot.date ? formatDayHeading(d.slot.date, opts.lang, opts.timeZone) : L.noDate;
      const pill = d.slot.rel === 'today' ? `<span class="pill s-today">${esc(L.today)}</span>` : d.slot.rel === 'tomorrow' ? `<span class="pill s-tomorrow">${esc(L.tomorrow)}</span>` : '';
      return `<div class="day"><h3 class="day-h">${esc(heading)}${pill}</h3>\n${d.items.map((item) => pieceHtml(item, b.brand, opts)).join('\n')}</div>`;
    })
    .join('\n');

  const notes = [
    ...b.notes.errors.map((m) => `<li class="fail-text"><strong>${esc(L.problem)}</strong> ${esc(m)}</li>`),
    ...b.notes.warnings.map((m) => `<li class="warn-text"><strong>${esc(L.warning)}</strong> ${esc(m)}</li>`),
  ].join('');
  const name = b.brand && typeof b.brand.name === 'string' && b.brand.name.trim() ? b.brand.name : slug;
  const slugNote = name !== slug ? ` <span class="slug">${esc(slug)}</span>` : '';
  return `<section class="brand"><h2>${esc(name)}${slugNote} <span class="n">${esc(L.piecesInBrand(items.length))}</span></h2>
${notes ? `<ul class="notes">${notes}</ul>` : ''}${forbiddenHtml(b.brand, L)}
${agendaHtml(items, opts)}
${dayHtml}</section>`;
}

/**
 * `options`: `{ lang: 'es' | 'en', timeZone, now }`. `now` decides "hoy" and "mañana";
 * without it no day is marked.
 */
export function renderSheet(result, options = {}) {
  const lang = normalizeLang(options.lang ?? DEFAULT_LANG);
  const timeZone = isValidTimeZone(options.timeZone) ? options.timeZone : DEFAULT_TIME_ZONE;
  const now = options.now instanceof Date && !Number.isNaN(options.now.getTime()) ? options.now : null;
  const L = LABELS[lang];
  const opts = { lang, timeZone, now, L };
  const counter = { n: 0 };

  const sections = Object.entries(result.brands)
    .map(([slug, b]) => brandSection(slug, b, opts, counter))
    .join('\n');

  // Header: week number, date range of the pieces, counts.
  const weekNo = /W(\d{1,2})$/.exec(String(result.week ?? ''));
  const dates = result.pieces
    .map((r) => (r.entry.piece && typeof r.entry.piece.publish_at === 'string' ? parseInstant(r.entry.piece.publish_at) : null))
    .filter(Boolean)
    .sort((a, b) => a - b);
  let title = weekNo ? L.title(Number(weekNo[1])) : L.titleRaw(String(result.week ?? ''));
  if (dates.length) title += ` · ${formatRange(dates[0], dates[dates.length - 1], lang, timeZone)}`;
  const total = result.pieces.length;
  const stories = result.pieces.filter((r) => isStory(r.entry.piece)).length;
  const posts = total - stories;
  const withProblems = result.pieces.filter((r) => r.errors.length || !r.entry.piece).length;
  let summary = L.pieces(total);
  if (posts && stories) summary += `: ${L.posts(posts)} ${L.and} ${L.stories(stories)}`;
  else if (stories) summary += `: ${L.stories(stories)}`;
  summary += ` · ${withProblems ? L.withProblems(withProblems) : L.allPass}`;
  const brandProblems = Object.values(result.brands).reduce((n, b) => n + b.notes.errors.length, 0);
  if (brandProblems) summary += ` · ${L.brandProblems(brandProblems)}`;
  const ref = now || dates[0] || new Date(0);
  const meta = [L.timesIn(zoneName(ref, lang, timeZone), offsetLabel(zoneOffsetMinutes(ref, timeZone))), now ? L.generated(formatGenerated(now, lang, timeZone)) : ''].filter(Boolean).join(' ');

  return `<!doctype html>
<html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title><style>${CSS}</style></head>
<body><div class="wrap"><header class="top"><h1>${esc(title)}</h1><p class="summary">${esc(summary)}</p><p class="meta">${esc(meta)}</p></header>
${sections}
</div></body></html>
`;
}

export async function main(argv, io) {
  const args = parseArgs(argv, ['brands-dir']);
  if (args._.length !== 1) throw usageError('usage: contact-sheet.mjs <week-dir> [--brands-dir <dir>]');
  const weekDir = path.resolve(args._[0]);
  if (!fs.existsSync(weekDir) || !fs.statSync(weekDir).isDirectory()) throw usageError(`week dir not found: ${weekDir}`);
  const brandsDir = resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home });
  if (!fs.existsSync(brandsDir)) throw usageError(`brands dir not found: ${brandsDir}`);
  const now = io.now();
  const result = runChecks({ weekDir, brandsDir, now });
  if (!result.pieces.length) throw new CliError(`no pieces under ${path.join(weekDir, 'pieces')}`, 1);
  const settings = readReviewSettings(workspaceOf(io.env), (m) => io.err(`warning: ${m}\n`));
  const out = path.join(weekDir, 'review.html');
  writeFileAtomic(out, renderSheet(result, { ...settings, now }));
  io.out(`${out}\n`);
  return 0;
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
