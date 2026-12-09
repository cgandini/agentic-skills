# Stages 7 and 8: Schedule and verify

Load when running stage 7 or 8, or when a post is late, missing or in the wrong state. About 5 human minutes for scheduling and 15 for verification and replies. Read `safety.md` first.

**Goal:** approved pieces reach Postiz as drafts, then scheduled posts, and the agent proves what actually happened.

**Tool:** `scripts/postiz.mjs`. The Postiz MCP is not used: it has no analytics, cannot upload local files, and skips the script guards. Credentials come from `POSTIZ_API_URL` and `POSTIZ_API_KEY`, in the environment or in `~/.config/weekly-social/postiz.env`. Never print them. Exit code 0 = ok, 1 = a check failed, 2 = bad usage or configuration; on 2, tell the owner what is missing and stop.

```
postiz.mjs channels
postiz.mjs upload <file>
postiz.mjs draft <piece.json>
postiz.mjs schedule <piece.json>
postiz.mjs list --from <date> --to <date>
postiz.mjs analytics <integration-id> --days <n>
postiz.mjs post-analytics <post-id>
postiz.mjs verify <week-dir>
postiz.mjs cancel <piece.json> [--channel <name>] [--yes] --reason "<text>"
```

## Stage 7: Schedule

1. **Select** pieces with `status: approved` only. Nothing else is sent, whatever the folder contains. Reserved slots have no piece and nothing is created for them.
2. **Preflight, per piece:**
   - `approved` is still valid: the piece has not changed since the owner's ok in the chat (`decisions.md`). `postiz.mjs` only checks `status: approved`; if the piece changed, revoke it and get a new ok first.
   - `postiz.mjs channels` returns the channel, and its id matches `brand.json` `postiz_integration_id`. If the id is null, the channel is `pending` or `planned`, or Postiz does not list it, skip the piece, report it, and do not guess an id.
   - `publish_at` is in the future and has a timezone offset. If it is past, stop and ask the owner for a new time; do not shift it yourself.
   - Media files exist at the paths in `media`, relative to the piece folder.
   - No piece uses an immediate (`now`) mode. There is no such option in this workflow.
   - A comment-to-DM or "comment X" CTA has a logged decision in `decisions.md` (`safety.md` rule 9).
3. **Draft first.** `postiz.mjs draft <piece.json>` for every selected piece (it uploads media). Check that the drafts exist with `postiz.mjs list`. Hourly API limits are low (check `config.postiz.calls_per_hour` and `config.postiz.reads_per_day`; stock Postiz defaults are about 30 calls per hour): plan the number of calls and stop on a limit error; never loop retries.
4. **Then schedule.** `postiz.mjs schedule <piece.json>` for the pieces whose drafts check out. The script refuses anything that is not `approved` or whose date is not in the future, and records the Postiz post ids in `piece.json`. A success response means "accepted", not "published".
5. **Status.** The script moves a piece to `scheduled` after a successful call. The agent does not hand-edit `status` or `postiz` fields to make a run look clean, and never sets `approved`. Read the result back from `piece.json` and record the call in `schedule-log.json` if the script did not.
6. **Report** to the owner: pieces scheduled by brand, day and time; pieces skipped and why; reserved slots left empty; the next verification point.

## Media hosting

- **Instagram videos must be fetchable by Meta.** If your Postiz stores uploads on a different public domain than the one the API answers on (for example a CDN or object-storage domain), put that hostname in `brand.json` `media_host`. `draft` and `schedule` then upload first and refuse to create anything if an Instagram video came back on another host. Leave it `null` if you are unsure: with `null` the check is off.
- If that refusal fires, the public upload is not writing to the expected host. Stop and tell the owner; do not work around it in this workflow, and do not touch the Postiz server from here.
- Check the first Facebook reel at stage 8: some setups send Facebook only the cover image.
- Final states: `QUEUE` while waiting, `PUBLISHED` with a `releaseURL` once out.
- **`/upload` can answer before the file is reachable on the public host.** Leave at least 15 minutes between `draft` and `publish_at`, and for a same-day post `curl -I` the file first, or download it and `cmp` it with the local copy.
- **Do not re-encode approved media to fit, and do not retry in a loop.** One retry is fine: small files sometimes fail once and pass on the next try. If uploads above about 1 MB keep ending in HTTP 504, 520 or 524 and no post is created, the problem is in the Postiz server or its proxy: report it to whoever runs it.

## Practical notes

- Run the script by the path where the skill is installed (`node <this skill>/scripts/postiz.mjs ...`). A symlinked skill folder works too.
- API key, stock Postiz: Settings, then Public API. Copy the key into `~/.config/weekly-social/postiz.env` yourself, never into the chat. If your panel does not show the section, your Postiz version or plan may not expose the public API.
- `postiz.mjs list` shows state, date, content and `releaseURL`, not media. Confirm media in the Postiz calendar, or at stage 8.
- `publish_at` in `list` is UTC; convert to `config.timezone` before talking to the owner.
- "Publish now" from the owner means a `publish_at` about 30 minutes ahead, never `now`.
- A date change on an approved piece with no Postiz post: `approve.mjs --revoke`, edit, `qa.mjs`, `contact-sheet.mjs`, a new ok from the owner in the chat, `approve.mjs --note`. Crossing an ISO week means moving the folder and renaming the id.
- QA refuses two pieces of one brand in the same slot. To send one carousel to two networks at once, give the second piece a slot 15 minutes later.
- A channel cannot be added to a piece once its draft exists, because `--revoke` is refused while `post_ids` has an entry. Make a separate piece with the same media and copy.
- `carousel` on LinkedIn goes out with `post_as_images_carousel: true`.

## Stage 8: Verify and reply

**A green API response does not prove publication.** Postiz has documented silent failures: posts stuck in QUEUE (Temporal worker problems), "added successfully" with a real error behind it, and channel tokens that expire (Meta roughly every 59 days; YouTube tokens) without the API exposing a dead channel. So verification checks each piece's **final state**.

1. **When:** after each `publish_at` has passed, and once more at the end of the week. Not before: a future QUEUE is normal.
2. **Run** `node scripts/postiz.mjs verify <week-dir>` (it fetches each post and decides from its state, not from the creation response), and cross-check with `postiz.mjs list --from <Mon> --to <Sun>`.
3. **Classify each piece by its final state:**
   - PUBLISHED: the script sets `status: published` and keeps the release URL if Postiz gives one. A PUBLISHED post with no release URL is reported as "published, no link".
   - **QUEUE past its `publish_at` (the script allows a short grace of about 15 minutes): failure.** Same for ERROR, DRAFT, a post missing from the list, or a state the script does not recognise. The script sets `status: failed` and writes the state and check time to `schedule-log.json`. Read that file; do not summarise from memory.
   - Future QUEUE inside the grace: stays `scheduled`.
4. **Report failures first**, per piece, with: brand, channel, scheduled time, observed state, and the likely cause if the evidence points to one (stuck queue, expired token, rejected media). Ask the owner to check the platform before any retry, because **a retry can double-post** if the first attempt actually went out. A retry (`schedule` again) needs the owner's yes.
5. **Channel health:** if any piece on a channel failed, or a channel has had no successful publish in its expected cadence, flag the channel and ask the owner to reconnect it. Do not retry in a loop. Note token age if known.
6. **Replies.** The agent drafts replies to comments the owner pastes or exports and writes them in `weeks/<W>/replies.md`, in the brand's register, one per comment. The owner posts them. The agent never comments, likes, follows or sends a DM. Flag unanswered questions (such as price) as audience signals for the next stage 1.
7. **Close the week:** every piece is `published`, `failed` with a reason and an owner decision, or `rejected`. Stage 0 of the next week measures the results.

## Done when

- Stage 7: every approved piece is `scheduled` with a Postiz id logged, or skipped with a reason; no non-approved piece was sent.
- Stage 8: every scheduled piece whose time has passed has a verified final state; failures are reported with the state observed; replies are drafted but not posted.

## Stories

`format: "story"` pieces go to Instagram only and are sent with `post_type: "story"` (Postiz Instagram settings accept `post` or `story`). One 1080x1920 mp4 (or one 9:16 image), at most 60 s. Same draft, schedule and verify flow as any other piece.

- Stories are scheduled through Postiz like any other piece. **Only a story that needs an interactive sticker (link, poll, question) is posted by hand**, because Postiz cannot add stickers: a story scheduled this way goes out without them.
- **No caption.** Instagram shows none on a story. `copy.instagram` may be empty or missing; if filled, QA warns and Postiz still receives it as `content`.
- The Instagram video host rule (`media_host` in brand.json) applies to stories the same way.
- Postiz rejects audio settings on stories. Do not add them.

## Known limits of the public API

- **First comments: LinkedIn yes, others no.** `postiz.mjs` sends `first_comment.linkedin` as the post's second `value`, which Postiz publishes as a comment right after the post (it shows in the panel when the draft is made). Other channels still warn and go by hand; list those in `replies.md` with the post URL. After the first live LinkedIn post with a comment, check at stage 8 that the comment is on the post.
- **Base URL.** The OpenAPI spec lists self-hosted as `https://<domain>/api/public/v1`. Test it with `postiz.mjs channels` first. A 404 means the base URL is wrong.
- **Publish times need at least 5 minutes of lead time.** Anything closer is refused.
- **`late`** means a post is still queued more than 15 minutes after `publish_at`. It is rechecked on every `verify` run and exits 1. Never recreate a `late` post: tell the owner, and check Postiz and its Temporal worker first, because it can still publish.
- **Cancelling a `scheduled` piece:** only on the owner's explicit order in chat naming the pieces (`safety.md` rule 5). First `postiz.mjs cancel <piece.json> --reason "<the owner's words>"` (add `--channel <name>` for one channel only): it deletes nothing and prints the plan, with channel, post id, date, state and group. Show that to the owner, then run the same command with `--yes`. It only deletes posts recorded in the piece that are `QUEUE`, on the brand.json account and alone in their Postiz group (a delete removes the whole group); otherwise it refuses and deletes nothing. It reads Postiz back after the delete and only then clears the post id, records `postiz.cancelled.<channel>` and, once no channel is left, sets `status: cancelled`. Exit 1 after `--yes` means some post may still be in Postiz: read the output, check with `postiz.mjs list` and report; do not hand-edit `piece.json`. A cancelled piece is not sent again: to publish it later, make a new piece. A published or failed post is not cancelled this way. Before running `approve.mjs --revoke` on a piece with an unknown outcome, check Postiz by hand.
