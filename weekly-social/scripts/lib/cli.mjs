// Small CLI helpers shared by the four scripts: argument parsing, exit codes,
// secret redaction and the default I/O object.
//
// Exit codes: 0 ok, 1 a check failed, 2 bad usage or configuration.

import fs from 'node:fs';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

export class CliError extends Error {
  constructor(message, code = 1) {
    super(message);
    this.name = 'CliError';
    this.code = code;
  }
}

export const usageError = (message) => new CliError(message, 2);

/**
 * `valueFlags`: names (without `--`) that take a value. Anything else that
 * starts with `--` is a usage error, so a typo never gets silently ignored.
 */
export function parseArgs(argv, valueFlags = [], boolFlags = []) {
  const known = new Set(valueFlags);
  const bools = new Set(boolFlags);
  const out = { _: [], opts: {} };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) {
      out._.push(a);
      continue;
    }
    const eq = a.indexOf('=');
    const name = eq === -1 ? a.slice(2) : a.slice(2, eq);
    if (bools.has(name) && eq === -1) {
      out.opts[name] = true;
      continue;
    }
    if (!known.has(name)) throw usageError(`unknown option --${name}`);
    let value;
    if (eq !== -1) value = a.slice(eq + 1);
    else {
      value = argv[i + 1];
      i++;
    }
    if (value === undefined || value === '') throw usageError(`option --${name} needs a value`);
    out.opts[name] = value;
  }
  return out;
}

/** Replaces every occurrence of each secret (and its URL-encoded and JSON-escaped forms) with [redacted]. */
export function redact(text, secrets = []) {
  let out = String(text);
  for (const s of secrets) {
    if (!s || s.length < 4) continue;
    out = out.split(s).join('[redacted]');
    for (const variant of [encodeURIComponent(s), JSON.stringify(s).slice(1, -1)]) {
      if (variant !== s) out = out.split(variant).join('[redacted]');
    }
  }
  return out;
}

export function defaultIo() {
  return {
    env: process.env,
    home: os.homedir(),
    out: (s) => process.stdout.write(s),
    err: (s) => process.stderr.write(s),
    fetch: globalThis.fetch,
    now: () => new Date(),
    sleep: (ms) => new Promise((r) => setTimeout(r, ms)),
  };
}

/**
 * Runs `main(argv, io)` and turns the result into an exit code. A CliError
 * prints one line. Anything else prints one line too: no stack trace, since a
 * stack can carry request details and nobody can act on it anyway.
 */
export async function runMain(main, argv, io = defaultIo(), secretsOf = () => []) {
  try {
    const code = await main(argv, io);
    return typeof code === 'number' ? code : 0;
  } catch (e) {
    const msg = redact((e && e.message) || String(e), secretsOf());
    io.err(`error: ${msg}\n`);
    return e instanceof CliError ? e.code : 1;
  }
}

/**
 * True when the module at `importMetaUrl` is the script node was started with.
 * Compares real paths, so it still works when the skill folder is a symlink
 * (for example `~/.claude/skills/weekly-social` pointing somewhere else).
 */
export function isMain(importMetaUrl, argv1 = process.argv[1]) {
  if (!argv1) return false;
  try {
    return fs.realpathSync(fileURLToPath(importMetaUrl)) === fs.realpathSync(argv1);
  } catch {
    return false;
  }
}
