// One publisher per piece. `.publish.lock` is created with `wx` (fails if it
// exists) and holds the pid and start time. A lock whose pid is dead is stale
// and may be taken over. A live one, one we cannot read, or one that is over an
// hour old (the pid may have been reused by something unrelated) is never
// touched: it is reported with its file name so a person can decide.

import fs from 'node:fs';
import crypto from 'node:crypto';
import { CliError } from './cli.mjs';

export const GUARD_EXPIRY_MS = 10 * 60_000; // a takeover guard older than this was left by a crash
export const LOCK_TRUST_MS = 60 * 60_000; // a live pid with an older lock is not trusted either

function pidAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (e) {
    return e.code === 'EPERM'; // exists, owned by someone else
  }
}

function readHolder(file) {
  try {
    const h = JSON.parse(fs.readFileSync(file, 'utf8'));
    return h && typeof h === 'object' ? h : null;
  } catch {
    return null;
  }
}

function create(file, token) {
  const fd = fs.openSync(file, 'wx');
  try {
    fs.writeFileSync(fd, JSON.stringify({ pid: process.pid, time: new Date().toISOString(), token }));
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
}

/** The lock is held (or cannot be judged safe to take): the caller may skip this piece instead of failing. */
export class LockBusyError extends CliError {}

const busy = (file, holder) =>
  new LockBusyError(
    holder
      ? `another publish is running for this piece (pid ${holder.pid} since ${holder.time}); lock file ${file}`
      : `cannot read the lock file ${file}; if no publish is running, delete it by hand`,
    1,
  );

const guardBusy = (file, guard) =>
  new LockBusyError(`a lock takeover is in progress for ${file}; guard file ${guard}. If no publish is running, delete the guard file by hand`, 1);

/** Any filesystem error while locking becomes a clean CliError, never a stack. */
function wrap(file, fn) {
  try {
    return fn();
  } catch (e) {
    if (e instanceof CliError) throw e;
    if (e.code === 'EEXIST') throw new LockBusyError(`another publish just took the lock ${file}; try again`, 1);
    throw new CliError(`cannot take the lock ${file}: ${e.code || e.message}`, 1);
  }
}

/** Returns a release function. Throws CliError(1) if another live process holds the lock. */
export function acquireLock(file, { now = () => Date.now() } = {}) {
  const token = crypto.randomBytes(8).toString('hex');
  wrap(file, () => {
    try {
      create(file, token);
      return;
    } catch (e) {
      if (e.code !== 'EEXIST') throw e;
    }
    const holder = readHolder(file);
    if (!holder) throw busy(file, null);
    if (pidAlive(holder.pid)) {
      const age = now() - Date.parse(holder.time);
      if (!(age < LOCK_TRUST_MS)) {
        throw new LockBusyError(`the lock file ${file} is over an hour old and pid ${holder.pid} is alive but may be unrelated (pid reuse); not taking it over. If no publish is running, delete the lock file by hand`, 1);
      }
      throw busy(file, holder);
    }
    // Stale: the owner is dead. Taking over is itself exclusive, so two
    // takers cannot both remove the lock and both create one.
    const guard = `${file}.takeover`;
    let gfd;
    for (let attempt = 0; attempt < 2 && gfd === undefined; attempt++) {
      try {
        gfd = fs.openSync(guard, 'wx');
      } catch (e) {
        if (e.code !== 'EEXIST') throw e;
        let age = 0;
        try {
          age = now() - fs.statSync(guard).mtimeMs;
        } catch { /* it vanished: loop and try again */ }
        if (age <= GUARD_EXPIRY_MS) throw guardBusy(file, guard);
        fs.rmSync(guard, { force: true }); // left behind by a crashed taker
      }
    }
    if (gfd === undefined) throw guardBusy(file, guard);
    try {
      const again = readHolder(file);
      if (!again || again.token !== holder.token || pidAlive(again.pid)) throw busy(file, again);
      fs.unlinkSync(file);
      create(file, token);
    } finally {
      fs.closeSync(gfd);
      fs.rmSync(guard, { force: true });
    }
  });
  return () => {
    const h = readHolder(file);
    if (h && h.token === token) fs.rmSync(file, { force: true });
  };
}
