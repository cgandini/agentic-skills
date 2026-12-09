// Loads POSTIZ_API_URL and POSTIZ_API_KEY: process env first, then
// ~/.config/weekly-social/postiz.env. The key is never printed from here.

import fs from 'node:fs';
import path from 'node:path';
import { usageError } from './cli.mjs';

export function parseEnvFile(text) {
  const out = {};
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    const m = /^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$/.exec(line);
    if (!m) continue;
    let value = m[2].trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
      value = value.slice(1, -1);
    }
    out[m[1]] = value;
  }
  return out;
}

/** The workspace folder: WEEKLY_SOCIAL_HOME, or the old name SOCIAL_OPS_HOME as an alias (the new one wins). */
export function workspaceDir(env) {
  return env.WEEKLY_SOCIAL_HOME || env.SOCIAL_OPS_HOME || '';
}

export function envFilePath(home) {
  return path.join(home, '.config', 'weekly-social', 'postiz.env');
}

/** Returns `{ apiUrl, apiKey }` or throws a usage error (exit 2). `warn` gets one-line notices. */
export function loadConfig({ env, home, warn = () => {} }) {
  const file = envFilePath(home);
  let fromFile = {};
  if (fs.existsSync(file)) {
    const mode = fs.statSync(file).mode & 0o777;
    if (mode & 0o177) {
      warn(`warning: ${file} has mode ${mode.toString(8)}; it holds an API key, run: chmod 600 ${file}\n`);
    }
    fromFile = parseEnvFile(fs.readFileSync(file, 'utf8'));
  }
  const apiUrl = (env.POSTIZ_API_URL || fromFile.POSTIZ_API_URL || '').trim();
  const apiKey = (env.POSTIZ_API_KEY || fromFile.POSTIZ_API_KEY || '').trim();
  const missing = [];
  if (!apiUrl) missing.push('POSTIZ_API_URL');
  if (!apiKey) missing.push('POSTIZ_API_KEY');
  if (missing.length) {
    throw usageError(`${missing.join(' and ')} not set. Put them in the environment or in ${file} (one KEY=value per line, chmod 600).`);
  }
  let url;
  try {
    url = new URL(apiUrl);
  } catch {
    throw usageError('POSTIZ_API_URL is not a valid URL. It must be the API base including the version path, e.g. https://<host>/api/public/v1');
  }
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname);
  if (url.protocol !== 'https:' && !(url.protocol === 'http:' && local)) {
    throw usageError('POSTIZ_API_URL must use https://. Plain http:// is only accepted for localhost, 127.0.0.1 and [::1], because the key travels in a header.');
  }
  if (url.username || url.password) throw usageError('POSTIZ_API_URL must not contain credentials');
  // Header values must be plain printable ASCII; this also keeps odd characters from reaching error paths.
  if (!/^[\x21-\x7e]+$/.test(apiKey)) throw usageError('POSTIZ_API_KEY must be printable ASCII with no spaces');
  return { apiUrl: apiUrl.replace(/\/+$/, ''), apiKey };
}
