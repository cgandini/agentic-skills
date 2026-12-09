#!/usr/bin/env node
/* ============================================================
   weekly-social — qa.mjs
   ------------------------------------------------------------
   Checks every piece of a week against its brand.json and writes
   <week-dir>/qa-report.md.

   Usage: qa.mjs <week-dir> [--brands-dir <dir>]

   A pass moves draft to qa-passed; a fail moves it to qa-failed. A piece that
   is already qa-passed or qa-failed is re-judged. approved, rejected and
   everything after are checked and reported but never touched.
   The report is written BEFORE any status is moved. Each move takes the piece's
   .publish.lock; a piece locked by a live run is reported as skipped.
   Exit: 0 all clear (warnings allowed), 1 any failure, 2 bad usage.
   The checks themselves are in lib/qa-checks.mjs.
   ============================================================ */

import fs from 'node:fs';
import path from 'node:path';
import { CliError, usageError, parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { resolveBrandsDir, updatePiece, writeFileAtomic } from './lib/piece.mjs';
import { LockBusyError, acquireLock } from './lib/lock.mjs';
import { runChecks } from './lib/qa-checks.mjs';

const JUDGED = new Set(['draft', 'qa-failed', 'qa-passed']);

/** The moves the checks call for, without writing anything. Map(file -> {from, to}). */
export function planStatusMoves(result) {
  const moves = new Map();
  for (const r of result.pieces) {
    if (!r.entry.piece || !JUDGED.has(r.status)) continue;
    const to = r.errors.length ? 'qa-failed' : 'qa-passed';
    if (to !== r.status) moves.set(r.entry.file, { from: r.status, to });
  }
  return moves;
}

/**
 * Moves draft / qa-failed / qa-passed pieces to qa-passed or qa-failed. Each
 * piece is locked (the same .publish.lock publish and approve use) and re-read
 * at write time: if it is no longer one of those (a human approved it while the
 * checks ran), it is left alone. A piece whose lock is held by a live run is
 * skipped, not failed. Returns Map(file -> {from, to}); the files that were
 * skipped for a lock are in `moves.skipped`, Map(file -> reason).
 */
export function applyStatusMoves(result) {
  const moves = new Map();
  moves.skipped = new Map();
  for (const [file, { from, to }] of planStatusMoves(result)) {
    let release;
    try {
      release = acquireLock(path.join(path.dirname(file), '.publish.lock'));
    } catch (e) {
      if (!(e instanceof LockBusyError)) throw e;
      moves.skipped.set(file, e.message);
      continue;
    }
    try {
      const written = updatePiece(file, (p) => {
        if (!JUDGED.has(p.status)) return false;
        p.status = to;
      });
      if (written) moves.set(file, { from, to });
    } finally {
      release();
    }
  }
  return moves;
}

export function renderReport(result, moves, now) {
  const lines = [`# QA report ${result.week}`, '', `Generated ${now.toISOString()}. ${result.ok ? 'All clear.' : 'There are failures.'}`, ''];
  for (const [slug, brand] of Object.entries(result.brands)) {
    lines.push(`## ${slug}`, '');
    for (const m of brand.notes.errors) lines.push(`- FAIL (brand): ${m}`);
    for (const m of brand.notes.warnings) lines.push(`- WARN (brand): ${m}`);
    for (const r of brand.pieces) {
      const id = (r.entry.piece && r.entry.piece.id) || r.entry.folder;
      const verdict = r.errors.length ? 'FAIL' : 'PASS';
      const move = moves.get(r.entry.file);
      const skipped = moves.skipped && moves.skipped.get(r.entry.file);
      lines.push('', `### ${id}: ${verdict}${move ? ` (${move.from} -> ${move.to})` : skipped ? ` (status ${r.status}, skipped: ${skipped})` : ` (status ${r.status}, not changed)`}`, '');
      for (const m of r.errors) lines.push(`- FAIL: ${m}`);
      for (const m of r.warnings) lines.push(`- WARN: ${m}`);
      if (!r.errors.length && !r.warnings.length) lines.push('- no findings');
    }
    lines.push('');
  }
  if (!Object.keys(result.brands).length) lines.push('No pieces found.', '');
  return `${lines.join('\n')}\n`;
}

export async function main(argv, io) {
  const args = parseArgs(argv, ['brands-dir']);
  if (args._.length !== 1) throw usageError('usage: qa.mjs <week-dir> [--brands-dir <dir>]');
  const weekDir = path.resolve(args._[0]);
  if (!fs.existsSync(weekDir) || !fs.statSync(weekDir).isDirectory()) throw usageError(`week dir not found: ${weekDir}`);
  const brandsDir = resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home });
  if (!fs.existsSync(brandsDir)) throw usageError(`brands dir not found: ${brandsDir}`);

  const now = io.now();
  const result = runChecks({ weekDir, brandsDir, now });
  if (!result.pieces.length) throw new CliError(`no pieces under ${path.join(weekDir, 'pieces')}`, 1);

  // The report goes first, so a failure while moving statuses never leaves a week with no report.
  const reportFile = path.join(weekDir, 'qa-report.md');
  const planned = planStatusMoves(result);
  writeFileAtomic(reportFile, renderReport(result, planned, now));
  const moves = applyStatusMoves(result);
  // Rewrite only if what happened differs from the plan (a piece was skipped or changed under us).
  const same = moves.size === planned.size && [...planned].every(([f, m]) => moves.get(f)?.to === m.to) && !moves.skipped.size;
  if (!same) writeFileAtomic(reportFile, renderReport(result, moves, now));
  const failed = result.pieces.filter((r) => r.errors.length).length;
  io.out(`${result.pieces.length} pieces checked, ${failed} failed${moves.skipped.size ? `, ${moves.skipped.size} skipped (locked by a running publish)` : ''}. Report: ${reportFile}\n`);
  return result.ok ? 0 : 1;
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
