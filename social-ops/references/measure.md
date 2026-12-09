# Stage 0: Measure last week

Load when running stage 0, or when the owner asks how last week did. About 5 human minutes (reading the report).

**Goal:** a verdict on each brand's last hypothesis and a row in that brand's `learnings.md`, so stage 1 starts from what happened rather than what was hoped.

**Inputs:** the previous week's `scope.md`, `pieces/*/*/piece.json`, `schedule-log.json`; Postiz analytics via `scripts/postiz.mjs`; each brand's `learnings.md`.
**Outputs:** `weeks/<W>/report.md` (from `templates/report.md`, covering week W-1) and appended entries in each brand's `learnings.md` (from `templates/learnings-row.md`).

## Steps

1. **Find the week to measure.** It is the most recent earlier week folder that has a `scope.md`. If none exists (first run), write a `report.md` that says so, state that this run only starts collecting baselines, and go to stage 1. Do not invent a verdict.
2. **List what was published.** `postiz.mjs list --from <Mon> --to <Sun>` for the measured week. Match each Postiz post to a `piece.json` by `postiz.post_ids`. A piece with no Postiz post or a failed one is a result too: record it as not published and why (from `schedule-log.json`).
3. **Pull metrics.** For each published piece, `postiz.mjs post-analytics <post-id>`. For each connected channel, `postiz.mjs analytics <integration-id> --days 14`. Respect the hourly API limit: pull only the posts of the measured week plus the baseline posts you still lack; if you would exceed it, stop and continue in the next run.
4. **Skip immature posts.** Only measure posts at least 72 hours old (working heuristic, [O]). Younger posts are listed as `pending` and measured on the next run. A hypothesis whose test posts are still pending gets verdict `pending`.
5. **Compute the primary metric per post.**
   - Instagram, Facebook and YouTube: **views for video** (reel, video); **likes + 3 x comments** for everything else (carousel, static).
   - LinkedIn: impressions if the API returns them; otherwise reactions + 3 x comments. Use one choice per brand and channel and record it in the report. Never mix definitions inside one baseline.
   - Do **not** divide by followers. Within one account the denominator is constant, so it cancels out.
   - A field the API does not return is **missing data, not zero**. Write "not available" and say which field.
6. **Baseline.** For each brand, channel and metric family (video views vs likes + 3 x comments): the **median of the last 8 published posts** before the measured week, excluding boosted or paid posts. If fewer than 8 exist, there is no baseline: report raw numbers, mark the verdict `inconclusive`, and say how many more posts are needed. Posts that predate this skill count; use `postiz.mjs list` for history, or ask the owner for an export.
7. **Ratio.** `ratio = metric / baseline median`. Direction rule (working heuristic, [O]): **supports** at ratio >= 1.5, **contradicts** at ratio <= 0.67, otherwise **no difference**. A scope may fix a different threshold up front; use the one written in `scope.md`.
8. **Goal metric.** Each piece has a `goal` (reach, saves, sends, comments, dms). Report the goal metric next to the primary one when the API returns it (saves, shares). If it is not returned, say so; do not swap in a different metric silently.
9. **Verdict per hypothesis.** One of `supported`, `contradicted`, `inconclusive`, `pending`, using the test pieces named in `scope.md` and the direction rule. One week is a direction, never a statistically significant result. Say "directional" in the report. With 3 to 4 posts per brand, a single outlier can decide the week; name it and say whether the verdict survives without it.
10. **Write the learning entry** for each brand (rules in `learning-loop.md`). Every entry has a **next-week rule**, including `inconclusive` ones ("repeat in another shape", "no change"). Entries start as `candidate`; they become `confirmed` only through the 3-posts-across-2-to-3-weeks test in `learning-loop.md`.
11. **Write `report.md`** with `templates/report.md`: outcomes first, then why, what underperformed, missing data, and exactly **3 recommendations**, each tied to a next-week rule that now sits in `learnings.md`.

## Rules

- Cite the source of every number (`postiz.mjs` command and date). No source, no number.
- Report what underperformed with the same weight as what did well. No cherry-picking.
- Correlation is not cause. Do not write that a hook or format "caused" a result.
- Posts in the measured week that the owner edited or reposted by hand are flagged; their numbers may not match the piece.
- Do not compare across brands. Each brand is judged against its own baseline.

## Done when

- `report.md` exists, every measured brand has a verdict (or `pending`/`inconclusive` with the reason), `learnings.md` has a new entry per brand with a next-week rule, and the report states what was missing.
