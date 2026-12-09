#!/usr/bin/env node
/* ============================================================
   weekly-social — approve.mjs
   ------------------------------------------------------------
   The human gate, as a command. The owner's "ok" in the chat is the approval;
   this records it on the piece.

   Usage: approve.mjs <piece.json> --note "<the owner's words>" [--brands-dir <dir>]
          approve.mjs --revoke <piece.json>

   This command:
     - needs status qa-passed and no unresolved postiz.intent
     - runs the QA checks on the piece and refuses on any error
     - needs --note: the owner's words from the chat (also logged in decisions.md)
   Then it writes status approved, approved_at, approval_note and
   approved_content_hash: the hash of exactly what was approved (copy, time,
   channels, destination accounts, every media byte).
   --hash is accepted and ignored (older instructions still pass it).
   postiz.mjs draft and schedule need status approved AND a content hash equal
   to approved_content_hash, so any change after the "ok" is refused until the
   owner says "ok" again in the chat: --revoke, edit, qa.mjs, approve.mjs again.
   --revoke is the way back for an approved piece that must be edited: it
   moves approved to draft and clears approved_at, approval_note and
   approved_content_hash. It is refused
   while postiz.post_ids has anything in it (delete the post in Postiz first).
   Exit: 0 approved or revoked, 1 refused, 2 bad usage.
   ============================================================ */

import path from 'node:path';
import { CliError, usageError, parseArgs, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { acquireLock } from './lib/lock.mjs';
import { loadBrand, readJson, resolveBrandsDir, updatePiece } from './lib/piece.mjs';
import { hashContent, loadMediaBytes } from './lib/approval.mjs';
import { runChecks } from './lib/qa-checks.mjs';

export async function main(argv, io) {
  const args = parseArgs(argv, ['hash', 'note', 'brands-dir'], ['revoke']);
  const usage = 'usage: approve.mjs <piece.json> --note "<the owner\'s words in the chat>" [--brands-dir <dir>]\n       approve.mjs --revoke <piece.json>';
  if (args._.length !== 1) throw usageError(usage);
  const file = path.resolve(args._[0]);
  const pieceDir = path.dirname(file);
  if (args.opts.revoke) {
    if (args.opts.hash !== undefined || args.opts.note !== undefined || args.opts['brands-dir'] !== undefined) throw usageError(`--revoke takes only the piece\n${usage}`);
    return revoke(file, pieceDir, io);
  }
  // --hash is ignored on purpose: the owner's "ok" in the chat is the approval.
  const note = typeof args.opts.note === 'string' ? args.opts.note.trim() : '';
  if (!note) throw usageError(`--note is required: the owner's words approving this piece in the chat\n${usage}`);
  const brandsDir = resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home });
  const release = acquireLock(path.join(pieceDir, '.publish.lock'));
  try {
    const piece = readJson(file, 'piece.json');
    if (piece.status !== 'qa-passed') throw new CliError(`${piece.id || file}: only a qa-passed piece can be approved, this one is "${piece.status}". Run qa.mjs first.`, 1);
    const unresolved = Object.keys((piece.postiz && piece.postiz.intent) || {});
    if (unresolved.length) {
      throw new CliError(`${piece.id}: has an unresolved Postiz create intent for ${unresolved.join(', ')} (an earlier create whose result was never seen). Resolve it first: run postiz.mjs schedule (it adopts the post if Postiz has it), or check Postiz and use --retry-unknown <channel>, or delete the stray post and remove postiz.intent from piece.json.`, 1);
    }

    // QA on this piece, now. The week is the folder three levels up: <week>/pieces/<brand>/<id>/piece.json.
    const weekDir = path.dirname(path.dirname(path.dirname(pieceDir)));
    const result = runChecks({ weekDir, brandsDir, now: io.now() });
    const mine = result.pieces.find((r) => r.entry.file === file);
    if (!mine) throw new CliError(`${file}: not found under ${path.join(weekDir, 'pieces')}; keep pieces in <week>/pieces/<brand>/<id>/piece.json`, 1);
    if (mine.errors.length) throw new CliError(`${piece.id}: QA finds problems, not approving:\n  - ${mine.errors.join('\n  - ')}`, 1);

    // The approval is tied to this exact content: postiz.mjs refuses anything that differs from it.
    const brand = loadBrand(brandsDir, piece.brand);
    const media = loadMediaBytes(file, piece);
    const approvedHash = hashContent({ piece, brand, media });

    const at = io.now().toISOString();
    const written = updatePiece(file, (p) => {
      if (p.status !== 'qa-passed') return false; // changed since we read it
      if (hashContent({ piece: p, brand, media }) !== approvedHash) return false; // edited while approving
      p.status = 'approved';
      p.approved_at = at;
      p.approval_note = note;
      p.approved_content_hash = approvedHash;
      delete p.approved_hash; // left over from the old hash approval
    });
    if (!written) throw new CliError(`${piece.id}: the piece changed while approving; nothing written`, 1);
    io.out(`${JSON.stringify({ id: piece.id, status: 'approved', approved_at: at, approval_note: note, approved_content_hash: approvedHash }, null, 2)}\n`);
    return 0;
  } finally {
    release();
  }
}

/** approved -> draft, approved_at and approval_note cleared. Refused once Postiz holds a post for the piece. */
function revoke(file, pieceDir, io) {
  const release = acquireLock(path.join(pieceDir, '.publish.lock'));
  try {
    const piece = readJson(file, 'piece.json');
    if (piece.status !== 'approved') throw new CliError(`${piece.id || file}: only an approved piece can be revoked, this one is "${piece.status}"`, 1);
    const held = (p) => Object.keys((p.postiz && p.postiz.post_ids) || {});
    const refuse = (p) => new CliError(`${p.id}: Postiz holds a post for ${held(p).join(', ')} (postiz.post_ids), so the approval cannot be revoked. Delete the post in Postiz first, then remove it from postiz.post_ids (and postiz.content_hashes) in piece.json, and run --revoke again.`, 1);
    if (held(piece).length) throw refuse(piece);
    const written = updatePiece(file, (p) => {
      if (p.status !== 'approved' || held(p).length) return false; // changed since we read it
      p.status = 'draft';
      delete p.approved_hash;
      delete p.approved_content_hash;
      delete p.approved_at;
      delete p.approval_note;
    });
    if (!written) throw new CliError(`${piece.id}: the piece changed while revoking; nothing written`, 1);
    io.out(`${JSON.stringify({ id: piece.id, status: 'draft', revoked: true }, null, 2)}\nRun qa.mjs, then approve.mjs, to approve it again.\n`);
    return 0;
  } finally {
    release();
  }
}

if (isMain(import.meta.url)) {
  process.exitCode = await runMain(main, process.argv.slice(2), defaultIo());
}
