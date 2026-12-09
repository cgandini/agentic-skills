# Stages 5 and 6: QA and human review (human gate 2)

Load when running stage 5 or 6, when the owner gives review feedback, or when a piece changes after QA. About 30 to 40 human minutes for the whole week. Read `safety.md` rules 1 and 2 first.

**Goal:** the owner reviews only pieces that already pass every check a machine can run, in a form that is fast to scan, and decides each one. The agent never decides for them.

**Inputs:** all pieces of the week (`piece.json`, copy, media), `brand.json`, `voice.md`, the rubric.
**Outputs:** `weeks/<W>/qa-report.md`, `weeks/<W>/review.html`, updated piece statuses, `weeks/<W>/decisions.md` entries, rejection entries in `learnings.md`.

## Stage 5: QA

1. **Run the automatic check:** `node scripts/qa.mjs <week-dir>`. It covers data (required fields, `real_fact` present), Spanish and register checks, design tokens, duplicates, links, and format limits, writes `qa-report.md`, and moves each judged piece from `draft` to `qa-passed` or `qa-failed`. It never touches `approved`, `rejected` or later states. Exit 1 means at least one piece failed. Read the report.
2. **Agent read** (what a script cannot see), per piece, appended to `qa-report.md`:
   - Re-run the 8-item rubric from `rubric.md` on the final copy, not the draft. Quote the line for each answer.
   - **Real fact:** open the source named in `real_fact`; confirm every number, date, price and name in the copy matches it. For `risk_tier: A`, read **word by word** against the source file. A claim with no source fails.
   - **Read aloud** in the brand's register (the rhythm pass). Use `copy-editing` for a final tightening pass on long copy and `human-text` (if installed) for structural tells only.
   - **Media:** look at the actual images or frames (use `scripts/contact-sheet.mjs <week-dir>` output or open the files). Text legible at thumbnail size, nothing cut off, brand tokens and logo correct, aspect ratio and duration match `brand.json`, no placeholder text, no watermark, no mostly-text reel.
   - **Cross-piece:** no two pieces of the same brand share an opening or an angle; the week's pieces are distinct shapes of one idea.
   - **Channel fit:** copy length matches the channel (Instagram caption rule for Instagram only), first comment present where needed, `channels` match connected channels in `brand.json`. Copy adapted from another channel keeps nothing from it: no "link en bio" on LinkedIn or Facebook, no link in an Instagram caption, no thread numbers, no "first comment" mention where there is none.
3. **Set status.** `qa-passed` from the script is provisional until the agent read is done. If the agent read finds a failure, set the piece to `qa-failed` and add the reason to `qa-report.md` under an "Agent read" heading. The script's own findings are never edited.
4. **Fix loop:** fix `qa-failed` pieces and re-run stage 5 for them, at most 2 loops. A piece still failing is shown to the owner as "needs your call" with the reason, not hidden. Never fix by loosening the check or editing the report.
5. A fact that cannot be sourced is not fixed by rewording. Ask the owner or remove the claim.

## Stage 6: Review

1. **Build the review sheet:** `node scripts/contact-sheet.mjs <week-dir>` writes `review.html`, grouped by brand. Open it for the owner; do not make them hunt for files. Layout: the header names the week, its date range and the counts (pieces, posts and stories, how many have problems). Each brand opens with an agenda, one line per piece in time order ("Lun 14 · 10:00 · Reel · Instagram") linked to its card, then the cards under one heading per day, with a "hoy"/"mañana" ("today"/"tomorrow") pill when it applies. A card's title says when and what ("Lunes 14 · 10:00", then "Reel · Instagram y Facebook"); the piece id sits under it in small grey text. Times are in the owner's time zone; a piece written with another offset adds its own time ("(08:00 en su zona, UTC−5)"). Status and QA are pills in words ("Lista para aprobar", "Control OK" or "Tiene problemas (N)" with the findings listed), tier A shows a "Revisar con cuidado" badge, stories get a "Historia" chip and a compact card, and the destination (account, Postiz id, unchecked-handle warning) is on every card. Language and time zone come from `config.json` (`language`, `timezone`) in the workspace; without it the sheet is in Spanish with America/Argentina/Buenos_Aires.
2. **Present** per brand, in publishing order (the same order as the review page); name every tier A piece as "review carefully". For each piece the owner sees: hook, format, goal, the hypothesis it tests, `real_fact` with its source, QA result, and the media. Add a one-line summary of anything weak or flagged.
3. **The owner decides each piece:** approve, correct, or kill. Allow batch answers ("approve all of marca-ejemplo except 2 and 4").
4. **Record the decision.** Only after the owner says it in chat in this session:
   - **Approve:** the owner's "ok" in the chat is the approval. Run `node scripts/approve.mjs <piece.json> --note "<the owner's words>"`, never edit `status` by hand. It reruns QA and writes `status: approved`, `approved_at`, `approval_note` and `approved_content_hash` (the hash of exactly what was approved); no code is needed (`--hash` is ignored if passed). Before approving, the owner checks the handle and integration id shown on the card against the account they expect. Append a line to `decisions.md`: timestamp, piece id, the owner's words quoted.
   - **Edit after approval:** run `node scripts/approve.mjs --revoke <piece.json>`. It moves `approved` back to `draft` and clears `approved_at` and `approval_note`; it is refused while `postiz.post_ids` has anything (a queued post is removed with `postiz.mjs cancel`, see `schedule-verify.md`; a cancelled piece is not revoked, make a new one). Then apply the edit, rerun `qa.mjs`, rebuild the sheet, show it and approve again only after a new "ok" in the chat.
   - **Correct:** apply the correction, re-run stage 5 for that piece, show the changed piece again. It does not carry its earlier approval.
   - **Kill:** set `status: rejected`.
5. **Log rejections and corrections.** For each rejected or corrected piece, append an entry to the brand's `learnings.md` (type `rejection`) with the owner's reason in their words and a next-week rule. Rejections teach more than approvals. Look for repeats; three rejections for the same reason (off-voice, unsourced, wrong format) become a `confirmed` rule.
6. **Stop** after presenting. If the owner does not answer, the pieces stay `qa-passed`. Silence is never approval.

## Stories

A `story` piece is checked as 9:16 (1080x1920) and at most 60 s, one file, Instagram only; an empty caption is normal. Rubric and caption word checks do not apply. In the review sheet the story shows as a video player (first frame): watch the first seconds and check that nothing sits in the top and bottom safe areas. Link stickers and polls cannot be added through Postiz, so approve the story knowing it will go out without them.

## Guard rails

- **Stale approvals:** a piece changed after the owner's ok needs a new ok in the chat. No script catches it: run `approve.mjs --revoke <piece.json>` (not a hand edit of `status`), rerun QA, show it again and wait for the new ok.
- **The agent never edits an approved piece** without resetting its status.
- **Do not hide failures to shorten review.** Show the weak pieces; the owner's 30 to 40 minutes are better spent on three flagged items than on thirty clean-looking ones.
- A brand may be approved while another is still in review. Do not hold approved pieces for other brands.
- Time budget: if the sheet is too long to review in 40 minutes, say so and propose which pieces to look at first (tier A, then newest formats).

## Done when

- Every produced piece is `approved`, `rejected`, or `qa-failed` with an owner-visible reason; `decisions.md` has a quoted line for each approval; `learnings.md` has entries for each rejection and correction.

## Forbidden rules

`qa.mjs` matches `forbidden` entries as literal terms. Entries written as sentences, such as a rule against unsourced figures, never match. Check those in the agent read of each piece.

## Feed check

Before the review gate, mock up the Instagram grid with the new covers beside the latest posts, in publishing order, and show it to the owner. Check that each cover reads at thumbnail size, follows `feed.rhythm`, and keeps key content inside the 3:4 crop. Third-party guides put the grid at 3:4, so a 1080x1350 post loses about 34 px per side. Confirm in the app's cover preview before publishing.

On the Instagram profile grid the type icon covers the top-right corner and the view counter covers the bottom-left corner. Keep logos and key text out of those zones on covers; `brand.json` `feed.cover_keep_clear` (`top_right_px`, `bottom_left_px`) holds their sizes. If they are `null`, measure them on a real screenshot of the brand's grid and ask the owner to record them.

## Video slides in a carousel

A `carousel` may mix images and silent `.mp4` slides (2 to 10 items, each 4:5 1080x1350, each video 3 to 60 s) only when `channels` is exactly `["instagram"]`. Any other channel fails QA: make a separate image carousel for Facebook and LinkedIn. Postiz publishes each video as an Instagram carousel child; Facebook posts only the first video and drops the rest, and LinkedIn takes one video per post. Every video slide must also be on the brand's `media_host` at publish time. The contact sheet plays each slide (muted, looping).
