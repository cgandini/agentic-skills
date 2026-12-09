#!/usr/bin/env node
/* ============================================================
   weekly-social — outliers.mjs
   ------------------------------------------------------------
   Which posts did unusually well for their own account and format?

   Usage: outliers.mjs <posts.json> [--min-baseline 8] [--as-of <date>]

   Input: an array of { id, account, format, date, metric, paid }.

   For each organic post:
     baseline = median metric of up to 20 earlier posts of the same account
                and format that are at least 7 days old (as of --as-of, default
                now), excluding the post itself and paid posts
     outlier  = metric / baseline
     z        = (ln m - median ln m) / (1.4826 * MAD of ln m), over the baseline
     flagged  = outlier >= 3 and z >= 2
   Fewer than --min-baseline posts: status "insufficient", no score.
   MAD of 0 (a baseline with no spread): z is null, the post is not flagged,
   and the note says why. Output is JSON on stdout.
   ============================================================ */

import fs from 'node:fs';
import path from 'node:path';
import { CliError, usageError, parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { median, robustZ } from './lib/stats.mjs';
import { parseLooseDate } from './lib/time.mjs';

const MAX_BASELINE = 20;
const MIN_AGE_DAYS = 7;
const OUTLIER_AT = 3;
const Z_AT = 2;
const DAY_MS = 86_400_000;

function normalize(raw) {
  const date = typeof raw.date === 'string' ? parseLooseDate(raw.date) || new Date(raw.date) : null;
  const ok = date && !Number.isNaN(date.getTime());
  return { ...raw, _t: ok ? date.getTime() : null, paid: raw.paid === true };
}

export function scoreAll(posts, { minBaseline = 8, asOf = new Date() } = {}) {
  const all = posts.map(normalize);
  const cutoff = asOf.getTime() - MIN_AGE_DAYS * DAY_MS;
  return all.map((p) => {
    const head = { id: p.id, account: p.account, format: p.format };
    if (p._t === null || typeof p.id === 'undefined') return { ...head, status: 'invalid', note: 'missing id or unreadable date' };
    if (p.paid) return { ...head, status: 'paid', note: 'paid posts are not scored' };
    if (!Number.isFinite(p.metric) || p.metric <= 0) return { ...head, status: 'invalid', note: 'metric must be a number above 0' };

    const baseline = all
      .filter((q) => q !== p && q.id !== p.id && q.account === p.account && q.format === p.format && !q.paid)
      .filter((q) => q._t !== null && q._t < p._t && q._t <= cutoff && Number.isFinite(q.metric) && q.metric > 0)
      .sort((a, b) => b._t - a._t)
      .slice(0, MAX_BASELINE);

    if (baseline.length < minBaseline) {
      return { ...head, status: 'insufficient', baseline_n: baseline.length, min_baseline: minBaseline, note: `needs ${minBaseline} earlier posts, has ${baseline.length}` };
    }
    const metrics = baseline.map((q) => q.metric);
    const base = median(metrics);
    const logs = metrics.map(Math.log);
    const outlier = p.metric / base;
    const z = robustZ(Math.log(p.metric), logs);
    const out = { ...head, status: 'scored', baseline_n: baseline.length, baseline: base, outlier: round(outlier), z: z === null ? null : round(z), flagged: false };
    if (z === null) out.note = 'MAD is 0: the baseline has no spread, z is undefined, not flagged';
    else out.flagged = outlier >= OUTLIER_AT && z >= Z_AT;
    return out;
  });
}

const round = (n) => Math.round(n * 1000) / 1000;

export async function main(argv, io) {
  const args = parseArgs(argv, ['min-baseline', 'as-of']);
  const file = args._[0];
  if (!file || args._.length > 1) throw usageError('usage: outliers.mjs <posts.json> [--min-baseline 8] [--as-of <date>]');
  const minRaw = args.opts['min-baseline'] ?? '8';
  if (!/^\d+$/.test(minRaw) || Number(minRaw) < 2) throw usageError('--min-baseline must be a whole number of 2 or more');
  const asOf = args.opts['as-of'] ? parseLooseDate(args.opts['as-of']) : io.now();
  if (!asOf) throw usageError('--as-of must be a date or an ISO date-time with an offset');

  let posts;
  try {
    posts = JSON.parse(fs.readFileSync(path.resolve(file), 'utf8'));
  } catch (e) {
    throw new CliError(`cannot read ${file}: ${e.message}`, 2);
  }
  if (!Array.isArray(posts)) throw new CliError(`${file} must contain an array of posts`, 2);

  const results = scoreAll(posts, { minBaseline: Number(minRaw), asOf });
  io.out(`${JSON.stringify({ as_of: asOf.toISOString(), min_baseline: Number(minRaw), flagged: results.filter((r) => r.flagged).map((r) => r.id), results }, null, 2)}\n`);
  return 0;
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
