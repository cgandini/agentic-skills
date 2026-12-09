#!/usr/bin/env node
/* ============================================================
   weekly-social — postiz.mjs
   ------------------------------------------------------------
   The only script that talks to Postiz (the self-hosted publishing layer).

   Usage:
     postiz.mjs channels
     postiz.mjs upload <file>
     postiz.mjs draft <piece.json> [--retry-unknown <channel>]
     postiz.mjs schedule <piece.json> [--retry-unknown <channel>]
     postiz.mjs list --from <date> --to <date>
     postiz.mjs analytics <integration-id> --days <n>
     postiz.mjs post-analytics <post-id> [--days <n>]
     postiz.mjs verify <week-dir>
     postiz.mjs cancel <piece.json> [--channel <name>] [--yes] --reason "<text>"

   Environment: POSTIZ_API_URL (base, including the version path) and
   POSTIZ_API_KEY, from the process environment or
   ~/.config/weekly-social/postiz.env. WEEKLY_SOCIAL_HOME must point at your workspace folder (the one with config.json and brands/).

   Guards (see lib/publish.mjs, lib/postiz-client.mjs):
     - each channel's Postiz account (profile) must match the handle in brand.json
       (handle_check: false switches that off for one channel, e.g. a LinkedIn profile)
     - there is no way to publish immediately; only draft and schedule exist
     - both need status approved (approve.mjs, after the owner's "ok" in the chat) and
       content that still hashes to approved_content_hash (any edit after the ok is refused);
       schedule also needs publish_at more than 5 minutes ahead, re-checked at send time
     - one publisher per piece (.publish.lock); an "intent" is saved before each create,
       so a lost answer is resolved from Postiz, or refused, never blindly re-sent
     - a channel that already has a post id is never created again
     - cancel deletes only the post ids recorded in piece.json, and only posts that are
       QUEUE, on the brand.json account, and alone in their Postiz group (a delete removes
       the whole group); any doubt on any channel deletes nothing. Without --yes it only
       prints the plan. piece.json is cleared only once Postiz no longer lists the post
     - the key is scrubbed from everything printed
   Exit: 0 ok, 1 a check failed, 2 bad usage or configuration.
   ============================================================ */

import fs from 'node:fs';
import path from 'node:path';
import { CliError, usageError, parseArgs, redact, runMain, defaultIo, isMain } from './lib/cli.mjs';
import { loadConfig } from './lib/env.mjs';
import { createClient } from './lib/postiz-client.mjs';
import { resolveBrandsDir } from './lib/piece.mjs';
import { publishPiece, CHANNEL_IDENTIFIERS } from './lib/publish.mjs';
import { verifyWeek } from './lib/verify.mjs';
import { cancelPiece } from './lib/cancel.mjs';
import { parseLooseDate } from './lib/time.mjs';

const USAGE = `usage: postiz.mjs <command>
  channels
  upload <file>
  draft <piece.json> [--retry-unknown <channel>]
  schedule <piece.json> [--retry-unknown <channel>]
  list --from <date> --to <date>
  analytics <integration-id> --days <n>
  post-analytics <post-id> [--days <n>]
  verify <week-dir>
  cancel <piece.json> [--channel <name>] [--yes] --reason "<text>"`;


function positiveInt(value, name) {
  if (!/^\d+$/.test(String(value)) || Number(value) < 1) throw usageError(`--${name} must be a whole number of 1 or more`);
  return Number(value);
}

export async function main(argv, io, hooks = {}) {
  // Everything printed goes through redact(), once the key is known.
  const say = (fn) => (text) => fn(redact(text, hooks.secrets || []));
  const out = say(io.out);
  const err = say(io.err);
  const json = (value) => out(`${JSON.stringify(value, null, 2)}\n`);

  const args = parseArgs(argv, ['from', 'to', 'days', 'brands-dir', 'retry-unknown', 'channel', 'reason'], ['yes']);
  const [command, target, ...extra] = args._;
  if (!command || command === 'help') {
    err(`${USAGE}\n`);
    return command ? 0 : 2;
  }
  if (extra.length) throw usageError(`unexpected argument "${extra[0]}"\n${USAGE}`);
  if (command !== 'cancel') {
    const stray = ['channel', 'reason', 'yes'].find((k) => args.opts[k] !== undefined);
    if (stray) throw usageError(`--${stray} is only for cancel\n${USAGE}`);
  }

  // Config is loaded lazily: local checks (status gates, files) run first and
  // must work, and fail with exit 1, even when the environment is not set up.
  let client = null;
  const getClient = () => {
    if (!client) {
      const { apiUrl, apiKey } = loadConfig({ env: io.env, home: io.home, warn: err });
      hooks.secrets = [apiKey];
      client = createClient({ baseUrl: apiUrl, apiKey, fetchImpl: io.fetch, sleep: io.sleep });
    }
    return client;
  };
  const needTarget = (what) => {
    if (!target) throw usageError(`${command} needs ${what}\n${USAGE}`);
    return target;
  };

  switch (command) {
    case 'channels': {
      const list = await getClient().listIntegrations();
      json(list.map((i) => ({ id: i.id, name: i.name, identifier: i.identifier, profile: i.profile, disabled: i.disabled, customer: i.customer && i.customer.name })));
      return 0;
    }
    case 'upload': {
      const file = path.resolve(needTarget('a file'));
      if (!fs.existsSync(file) || !fs.statSync(file).isFile()) throw new CliError(`file not found: ${file}`, 1);
      const r = await getClient().upload(fs.readFileSync(file), path.basename(file));
      json({ id: r.id, path: r.path, name: r.name });
      return 0;
    }
    case 'draft':
    case 'schedule': {
      const retryChannel = args.opts['retry-unknown'] || null;
      if (retryChannel !== null && !Object.hasOwn(CHANNEL_IDENTIFIERS, retryChannel)) {
        throw usageError(`--retry-unknown needs a channel name (${Object.keys(CHANNEL_IDENTIFIERS).join(', ')})`);
      }
      const result = await publishPiece({
        pieceFile: path.resolve(needTarget('a piece.json path')),
        mode: command,
        brandsDir: resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home }),
        getClient,
        now: io.now,
        log: (line) => err(`${line}\n`),
        retryUnknown: retryChannel,
      });
      for (const w of result.warnings) err(`warning: ${w}\n`);
      json(result);
      return result.ok ? 0 : 1;
    }
    case 'list': {
      const from = parseLooseDate(args.opts.from || '');
      const to = parseLooseDate(args.opts.to || '', { endOfDay: true });
      if (!from || !to) throw usageError('list needs --from and --to as dates (2026-11-09) or date-times with an offset');
      if (to < from) throw usageError('--to is before --from');
      json(await getClient().listPosts(from, to));
      return 0;
    }
    case 'analytics': {
      const days = positiveInt(args.opts.days, 'days');
      json(await getClient().analytics(needTarget('an integration id'), days));
      return 0;
    }
    case 'post-analytics': {
      // The API requires `date` (days back) here too; the CLI contract has no
      // flag for it, so it is optional with a default of 7.
      const days = args.opts.days ? positiveInt(args.opts.days, 'days') : 7;
      json(await getClient().postAnalytics(needTarget('a post id'), days));
      return 0;
    }
    case 'verify': {
      const weekDir = path.resolve(needTarget('a week dir'));
      if (!fs.existsSync(weekDir)) throw new CliError(`week dir not found: ${weekDir}`, 2);
      const log = await verifyWeek({ weekDir, client: getClient(), now: io.now(), secrets: hooks.secrets || [], brandsDir: resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home }) });
      for (const e of log.entries.filter((x) => x.result !== 'published' && x.result !== 'pending' && x.checked)) err(`${e.result.toUpperCase()} ${e.piece_id} ${e.channel}: ${e.detail}\n`);
      for (const e of log.entries.filter((x) => x.result === 'skipped')) err(`SKIPPED ${e.piece_id}${e.channel ? ` ${e.channel}` : ''}: ${e.detail}\n`);
      for (const w of log.warnings) err(`warning: ${w.type} ${w.piece_id}: ${w.detail}\n`);
      json({ week: log.week, summary: log.summary, warnings: log.warnings, channels: log.entries.map((e) => ({ piece: e.piece_id, channel: e.channel, state: e.postiz_state, result: e.result })) });
      return log.ok ? 0 : 1;
    }
    case 'cancel': {
      const pieceFile = path.resolve(needTarget('a piece.json path'));
      const channel = args.opts.channel || null;
      if (channel !== null && !Object.hasOwn(CHANNEL_IDENTIFIERS, channel)) {
        throw usageError(`--channel needs a channel name (${Object.keys(CHANNEL_IDENTIFIERS).join(', ')})`);
      }
      const reason = typeof args.opts.reason === 'string' ? args.opts.reason.trim() : '';
      if (!reason) throw usageError(`cancel needs --reason "<why>", the owner's reason, recorded in piece.json\n${USAGE}`);
      const result = await cancelPiece({
        pieceFile,
        brandsDir: resolveBrandsDir({ opt: args.opts['brands-dir'], env: io.env, home: io.home }),
        getClient,
        now: io.now,
        channel,
        yes: args.opts.yes === true,
        reason,
        log: (line) => err(`${line}\n`),
      });
      if (result.dry_run) err('dry run: nothing deleted. Run again with --yes to delete the posts listed.\n');
      json(result);
      return result.ok ? 0 : 1;
    }
    default:
      throw usageError(`unknown command "${command}"\n${USAGE}`);
  }
}

if (isMain(import.meta.url)) {
  const hooks = {};
  const io = defaultIo();
  process.exitCode = await runMain((argv, i) => main(argv, i, hooks), process.argv.slice(2), io, () => hooks.secrets || []);
}
