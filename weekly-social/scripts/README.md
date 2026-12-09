# weekly-social scripts

Small Node scripts (plus `doctor.mjs`, the setup check). ESM, no dependencies, tests with `node --test`.

**Requires Node >= 20 (tested with 26).** Reason: the scripts use the global `fetch` (Node 18+), top-level `await` in ES modules, and the tests use `node:test` with `beforeEach`/`afterEach` hooks and `server.closeAllConnections()` (stable from Node 20; Node 18 is end of life). Only Node 26 was run here, so 20 is the floor the APIs allow, not a tested result.
They are the only code that can publish to real brand accounts, so the guards matter more than the features.

Exit codes for all of them: `0` ok, `1` a check failed, `2` bad usage or configuration.

```
postiz.mjs channels
postiz.mjs upload <file>
postiz.mjs draft <piece.json> [--retry-unknown <channel>]
postiz.mjs schedule <piece.json> [--retry-unknown <channel>]
postiz.mjs list --from <date> --to <date>
postiz.mjs analytics <integration-id> --days <n>
postiz.mjs post-analytics <post-id> [--days <n>]
postiz.mjs verify <week-dir>
postiz.mjs cancel <piece.json> [--channel <name>] [--yes] --reason "<text>"
approve.mjs <piece.json> --note "<the owner's words>" [--brands-dir <dir>]
approve.mjs --revoke <piece.json>
outliers.mjs <posts.json> [--min-baseline 8] [--as-of <date>]
doctor.mjs                      (checks your workspace and postiz.env; exit 0 ok, 1 something to fix)
qa.mjs <week-dir> [--brands-dir <dir>]
contact-sheet.mjs <week-dir> [--brands-dir <dir>]
```

`draft`, `schedule`, `verify` and `cancel` also accept `--brands-dir`. Brand files are read from `--brands-dir`, else `$WEEKLY_SOCIAL_HOME/brands` (required: your workspace folder, the one with `config.json` and `brands/`; the old name `SOCIAL_OPS_HOME` still works as an alias).

## Configuration

`POSTIZ_API_URL` is the API base including the version path. `POSTIZ_API_KEY` is the key.
Both come from the process environment first, then from `~/.config/weekly-social/postiz.env` (`KEY=value` per line).
Keep that file at mode 600; the script warns if it is wider. The key is sent only as `Authorization: <key>` (no `Bearer`) and is scrubbed from every message.

The base URL for Postiz Cloud is `https://api.postiz.com/public/v1`. The OpenAPI spec lists self-hosted as `https://<domain>/api/public/v1`; that is not verified against our server. A 404 on `channels` means the URL is probably wrong. `http://` is accepted only for localhost, 127.0.0.1 and [::1]; the key must be plain printable ASCII.

## The approval gate

`qa.mjs` moves a clean piece to `qa-passed`. `contact-sheet.mjs` writes `review.html` for the owner. The owner's "ok" in the chat is the approval; the agent then runs `approve.mjs <piece.json> --note "<the owner's words>"`. It needs status `qa-passed` and no unresolved `postiz.intent`, runs the QA checks on that piece and refuses on any error, and needs a non-empty `--note`. Then it writes `status: approved`, `approved_at`, `approval_note` and `approved_content_hash`: the content hash (below) of exactly what the owner approved. `--hash` is accepted and ignored (older instructions still pass it).

**Editing an approved piece.** `approve.mjs --revoke <piece.json>` is the way back: it moves `approved` to `draft` and clears `approved_at`, `approval_note` and `approved_content_hash` (and an old `approved_hash`, if any). It takes the piece's lock and is refused while `postiz.post_ids` has anything in it: delete the post in Postiz first, remove it from `postiz.post_ids` (and `content_hashes`), then revoke. After a revoke the piece goes through `qa.mjs`, the review sheet and a new ok in the chat. An edit after the ok without that road back is caught: `draft` and `schedule` refuse it.

`draft` and `schedule` need status `approved` and a content hash equal to `approved_content_hash`. The content hash is a sha256 over brand, id, format, channel destinations (integration id, handle, `handle_check`), copy, first_comment, publish_at, channels and media bytes. Any change after the ok (one media byte, a new time, another account) is refused with "changed after the owner approved it"; a piece approved before this field existed is refused with "no approved_content_hash". Both need a new ok in the chat and `approve.mjs` again. The same hash also ties each Postiz post and create intent to the content it was made from. The piece must also sit in `pieces/<brand>/<id>/` matching its own `brand` and `id`.

## postiz.mjs guards

- There is no way to publish immediately. Only `draft` and `schedule` exist, and the client refuses any other post type before a request is made.
- Both modes need status `approved` (above). `schedule` also needs `publish_at` more than 5 minutes ahead, compared as instants. The clock is read again right before each create and each promote, so a slow upload cannot push a post into the past. Local refusals make no network call.
- One publisher per piece: `.publish.lock` in the piece folder is created exclusively and holds the pid and time. A second publisher is refused. A lock whose pid is dead is taken over (through a `.takeover` guard file; a guard older than 10 minutes was left by a crash and is removed). A live pid, an unreadable lock, or a lock over an hour old (the pid may have been reused) is never taken over; the message names the file so a person can decide.
- The whole piece is checked before anything is written: every channel must be `connected` in brand.json with an integration id, exist and be enabled in Postiz, and be the right network (an Instagram id that Postiz says is LinkedIn is refused).
- **Destination check.** The integration's Postiz `profile` (the account handle, per the OpenAPI spec) must equal the channel's `handle` in brand.json, compared without a leading `@` and without case. This catches an integration id mistyped into another real channel of the same network. If `profile` is absent or `handle` is null the piece is refused, with a message naming both values, unless that channel sets `"handle_check": false` in brand.json (for a LinkedIn profile whose Postiz `profile` is not a handle). `contact-sheet.mjs` shows each channel's handle and integration id on the card. Then, per channel, Postiz is asked for the posts near `publish_at`. Any problem stops the piece with nothing sent. A list response of the wrong shape, with a malformed post, or with pagination fields, is treated as "cannot tell" and refuses.
- Media is resolved inside the piece folder (no absolute paths, `..`, or symlinks) and only png, jpg, jpeg, gif, webp, mp4, mov and pdf are uploaded. Each file is read once, into memory, in the preflight: those bytes are what gets hashed and what gets uploaded, so a file changed on disk afterwards cannot change what is published. A piece with more than 500 MB of media is refused. All files are uploaded first; if one fails nothing is created on any channel.
- The local clock is compared with the API's `Date` header; more than 2 minutes of difference refuses before any write.
- One create per channel. Before each create an `intent` (channel, date, content hash) is saved in `postiz.intent`; after it, the post id and the content hash replace the intent (both written to piece.json by temp file and rename). A channel that already has an id is not created again, and its recorded content hash must match the piece.
- A create whose answer was lost (timeout, dropped connection, 5xx, 408, 499) leaves its intent. On the next run Postiz is searched around `publish_at` and around the date the intent was made for: a post with that integration and time is adopted (and refused if it was made from different content); no match is refused as "outcome unknown, check Postiz". After checking Postiz yourself, `--retry-unknown <channel>` creates that one channel again, but only if the intent matches the piece as it is now (same content hash and date); a stale intent is refused and named. A definite rejection (other 4xx) clears its intent. `approve.mjs` refuses while an intent is unresolved.
- `schedule` on a channel that has a draft promotes it (`PUT /posts/{id}/status`) and trusts the answer only if it says `QUEUE` for that id; otherwise the post is read back, and if it is not `QUEUE` the channel fails with "outcome unknown". An existing post in `QUEUE` counts as already scheduled, `PUBLISHED` is recorded as published, any other state refuses. A stored time that differs from `publish_at`, or content that differs from the recorded hash, refuses: delete the draft in Postiz and clear that post id.
- A fully scheduled piece becomes `scheduled`. `draft` leaves the status alone. `postiz.state` is `partial` while channels are being done and gets its final value (`scheduled`, `draft`) only once the run succeeded. Running `schedule` again on a `scheduled` piece is a no-op with exit 0 (unless the piece changed since its posts were made, by the recorded content hash, which refuses).
- 429: waits `Retry-After` (up to 2 minutes), 3 tries. POST is otherwise never retried; GET is. For create and promote, the 5-minute lead is checked before every attempt (`beforeSend`), including the retry after a wait; if the wait used it up, the channel fails with nothing sent and no intent left behind. Every fetch uses `redirect: "error"`, so a redirect is never followed (the key would go with it). Timeout 30 s, 10 minutes for `/upload`. A timeout on a write is reported as "outcome unknown".
- `first_comment` is not sent: the public API spec has no such field. It is printed as a warning on every run.
- Everything printed, and `schedule-log.json`, passes through key redaction.
- `verify <week-dir>` looks at every `scheduled` or `queued` piece, and at pieces whose `postiz.state` is `partial`. Each channel is reported on its own, and the per-channel states are saved in `postiz.states`. A channel is:
  - `published` when Postiz says `PUBLISHED`;
  - `pending` when it is still `QUEUE` and `publish_at` is under 15 minutes ago;
  - `late` when it is still `QUEUE` more than 15 minutes after `publish_at`, or is a `DRAFT` or in a state we do not know. `late` is not `failed`: Postiz may still send it, so the piece stays `scheduled` and is checked again on the next run, and the run exits 1 until it clears;
  - `failed` only for a real `ERROR`, a post missing from a complete list, an unreadable `piece.json`, or a missing post id;
  - `unverified` when the list call failed, the list may be truncated, or the post belongs to another integration or another time than the piece.
  It writes `schedule-log.json` and exits 1 if anything is failed, late or unverified. Only `published` and `failed` change a piece's status.
  - Each unsettled piece is handled under its `.publish.lock`, with the same rules as `lib/lock.mjs` (a dead pid is taken over; a live one, an unreadable lock or one over an hour old is not), and the piece is re-read once the lock is held. A piece locked by a live run is `skipped`: listed in the log and on stderr, counted in `summary.skipped`, and not an error (it does not change the exit code).

- `cancel <piece.json> [--channel <name>] [--yes] --reason "<text>"` deletes the piece's own queued posts from Postiz. It never takes a bare post id: it cancels only the ids in `postiz.post_ids` (one channel with `--channel`, else every channel that has one), under the piece's `.publish.lock`. Before any delete it lists the posts within a day of `publish_at` and, for every post, requires: listed, state `QUEUE` (published, error, draft or anything else refuses), on the integration brand.json names and on its account (the same network and handle check as `schedule`), and alone in its Postiz `group`. `DELETE /posts/{id}` removes every post in the group, so a sibling in the list, a post without a `group`, or a list that looks truncated refuses. One channel failing any check deletes nothing on any channel. Without `--yes` it prints the plan (channel, id, date, state, group) and exits 0. With `--yes` it sends one `DELETE` per post (never retried, not even after a 429; it stops at the first failure), then reads the list again: only a post that is gone is cleared from piece.json (`postiz.post_ids` and `postiz.content_hashes` for that channel), and `postiz.cancelled.<channel>` records `{ post_id, at, reason }`. A post still listed, or a re-read that fails or looks truncated, exits 1 and changes nothing. Once no post id and no intent are left the piece becomes `cancelled` (`postiz.state: cancelled`); `approved_at` and `approval_note` are left as they were. `draft` and `schedule` refuse a cancelled piece and never recreate a cancelled channel. `verify` skips `cancelled` pieces and lists a cancelled channel as `cancelled` (not checked, not an error). `qa.mjs` treats a cancelled piece like a rejected one for cadence, slots and openings. `--reason` is required (exit 2 without it).

What the scripts do not do: they cannot see whether Postiz actually delivers a post to the network later (only `verify` shows that afterwards), and the lock and the intent protect one machine, not two machines sharing a synced folder.

## qa.mjs

Checks, per piece, against its brand.json. Failures move `draft`, `qa-passed` and `qa-failed` pieces (re-read at write time, so a piece approved in the meantime is left alone) to `qa-failed`; a clean piece moves to `qa-passed`. `approved` and later are checked and reported but never changed.

`qa-report.md` is written before any status is moved (and rewritten only if a move ended up different from the plan). Each move takes the piece's `.publish.lock`; a piece held by a live run is reported as `skipped` in the report and the summary line, not as an error.

`forbidden` in brand.json is prose, for the human and agent review (the review sheet shows it in a collapsed block per brand). The machine check uses `forbidden_terms`: an array of literal words or phrases, matched as whole words, case and accent insensitive. A brand without `forbidden_terms` gets a brand-level warning; a `forbidden_terms` that is not an array of non-empty strings fails every piece of that brand.

Fail: schema, format fits channel, channel connected, Instagram caption over 90 words, hashtag range, emoji policy (`none` forbids all; `light`/`minimal` allow 3), `forbidden_terms` (case and accent insensitive), `no solo ... sino`, em dash, empty `real_fact`, opening too similar to the brand's last 5 pieces, missing media, media that is a symlink or outside the piece folder, wrong media kind or count, story not 9:16 or over 60 s, PNG ratio outside 4:5 to 1.91:1 on Instagram, reel duration or size outside `brand.reel`, mp4 over 500 MB, invalid `publish_at`, `publish_at` outside the folder's ISO week, two pieces of a brand at the same instant, piece count outside `cadence.posts_per_week - reserved_slots` to `posts_per_week` (`reserved_slots` defaults to 1). If `cadence.stories_per_week` is set, stories are left out of that count and checked on their own: more than `stories_per_week` fails, fewer warns; without it every piece counts as before.
Warn: Instagram caption over 60 words, LinkedIn text outside 1000 to 2000 characters, link in a LinkedIn body, three-item comma series, `first_comment` present, ffprobe missing or failing, images that are not PNG, `publish_at` on a day outside `cadence.days` or in the past.

### Stories

`format: "story"` is Instagram only, one `.mp4` or image, 9:16 (1080x1920 expected), video at most 60 s, caption optional (a filled caption warns: Instagram does not show it). `postiz.mjs` sends `post_type: "story"` for it and `post` for every other format. Link stickers and polls cannot be added through Postiz.

## outliers.mjs

Input is an array of `{id, account, format, date, metric, paid}`. Baseline is the median of up to 20 earlier organic posts of the same account and format that are at least 7 days old as of `--as-of` (default now). Outlier is `metric / baseline`; robust z uses the natural log of the baseline metrics. A post is flagged when outlier >= 3 and z >= 2. Fewer than `--min-baseline` posts gives `insufficient`. A baseline with no spread (MAD 0) gives `z: null` and no flag.

## Tests

`cd scripts && node --test`. Postiz is a local `node:http` mock; nothing contacts a real server.
