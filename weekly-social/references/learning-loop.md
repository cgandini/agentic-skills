# The learning loop

Load when writing or reading a `learnings.md` entry (stages 0, 1, 2 and 6), when promoting or retiring a learning, or when the owner asks what the system has learned.

**Goal:** each week's evidence changes what the next week does, without treating noise as knowledge. The loop is: stage 0 writes the verdict, stage 1 reads it, stage 2 applies it through the next-week rule.

## The rule for what counts

- Weekly results are **directional, never statistically significant**. With 2 to 4 posts per brand per week, one post can decide the result.
- **A learning counts only if it repeats in 3 posts across 2 to 3 weeks** (working heuristic, [O]). Concretely: three posts that test the same variable (same hook type, format, angle or CTA), each pointing the same way against the brand's median of its last 8 posts, falling in a window of at most 3 consecutive weeks and covering at least 2 distinct weeks. Direction uses ratios >= 1.5 (supports) or <= 0.67 (contradicts) unless the scope set another threshold.
- Otherwise it is logged **`inconclusive`** and **not acted on** (no changing pillars, formats or voice because of it). Its next-week rule may still say "repeat to see", but never "stop" or "always".
- Compare each post against the brand's own median of its last 8 posts, same channel and metric family. Never compare across brands or across metric definitions.
- A single outlier does not make a learning. If the verdict depends on one post, say so and keep it `candidate`.

## Entry format (`templates/learnings-row.md`)

One entry per brand per week and finding. Required fields: `week`, `brand`, `type` (`result`, `rejection`, `competitor-pattern`), `status`, `hypothesis` (or the rejected idea), `evidence` (piece or post ids, the metric and its definition, value, baseline median and n), `verdict`, `repeats` (how many of the 3 so far, and in which weeks), `confidence` (`low` or `medium`; never `high` from weekly data), and **`next-week rule`** (required, never empty).

The **next-week rule** is one instruction the scope stage can apply or consciously decline, with the condition under which it stops applying. Good: "Test a number-first hook in a carousel again; stop if it is below baseline twice." Bad: "Do better hooks." For an `inconclusive` entry the rule is "repeat in another shape", "no change", or "drop after N more posts".

## Status

| Status | Meaning | Acts on scope? |
|---|---|---|
| `candidate` | One or two supporting or contradicting posts so far | Only as a repeat test |
| `confirmed` | Passed the 3-posts-across-2-to-3-weeks test | Yes, as a default; mark it in `learnings applied` |
| `inconclusive` | Window closed without 3 consistent posts, or a verdict that depends on one post | No |
| `retired` | Superseded, or contradicted twice after being confirmed | No |

Promote, demote or close an entry whenever stage 0 adds evidence: update `repeats` and `status` in place, and add a line with the date. Do not rewrite history; add a new line.

## Where each stage touches it

- **Stage 0** appends the verdict for last week's hypothesis, updates `repeats` on candidates, and writes the next-week rule.
- **Stage 1** must read `learnings.md` for the brand before researching: the active rules at the top, then the last 8 weeks of log. The digest states which rules shaped its opportunities. Competitor patterns discovered in stage 1 are logged here with `type: competitor-pattern`, using the stricter rule from `research-competitors.md` (3 or more posts, in 3 or more weeks within 8, 2 or more accounts for a market claim).
- **Stage 2** lists each active next-week rule under "learnings applied" and says how it was used or why not.
- **Stage 6** appends a `rejection` entry for every rejected or corrected piece, with the owner's reason in their words. Three rejections for the same reason become a `confirmed` rule ("always source the figure", "no register mixing").

## `learnings.md` layout

1. **Active next-week rules** at the top: one line per `confirmed` or live `candidate` rule, with its entry date. Stage 1 reads this first.
2. **Log**, newest first, one entry per finding.

Monthly, in stage 1 of the first week of the month: merge duplicates, retire stale rules, move entries older than 12 weeks to `learnings-archive.md` in the same folder. The owner approves the cleanup (`safety.md` rule 6).

## Honesty checks before writing any entry

- Does the evidence name post ids and a baseline with n?
- Is a missing metric written as "not available" and not as zero?
- Does the entry claim more than the data allows? Cut it back to "directional" if so.
- Does the next-week rule follow from the evidence, and not from what we hoped?
