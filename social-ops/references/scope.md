# Stage 2: Scope (human gate 1)

Load when running stage 2, when the owner rejects or edits a scope, or when a piece idea changes mid-week. About 10 human minutes.

**Goal:** per brand, decide one idea, one falsifiable hypothesis and the pieces that carry them, before anything is produced. Killing an idea costs minutes now and much more after production. [O]

**Inputs:** `weeks/<W>/digest.md`, `weeks/<W>/report.md`, each brand's `learnings.md` (including the next-week rules), `backlog.md` if the brand has one, `pillars.md`, `brand.json`, the last 5 posts of each account.
**Output:** `weeks/<W>/scope.md` from `templates/scope.md`. Nothing is written, designed or rendered for a brand until that brand's scope has status `approved`.

## What a brand's scope contains

1. **One core idea**, in one sentence, tied to a pillar. Chosen from the digest's opportunities, an owner-supplied topic or a next-week rule that says "repeat".
2. **One hypothesis**, written so a result can contradict it:
   `If we <change one thing>, then <primary metric> on <these pieces> will be <direction and ratio> the brand's median of its last 8 posts.`
   Name the variable (hook type, format, angle, CTA), the test pieces, and the threshold. Default threshold: ratio >= 1.5 supports, <= 0.67 contradicts (working heuristic). Weekly results are directional only; the hypothesis says what will be counted as a repeat toward the 3-post rule in `learning-loop.md`.
   **Never one hypothesis across brands.** Each brand has its own, measured against its own baseline.
3. **Pieces**: one idea becomes **3 to 4 distinct shapes**, each with its own hook angle and its own job. Distinct means different format or different angle or different opening, not the same post resized. The number of produced pieces is the brand's `cadence.posts_per_week` minus the reserved slot (so 4 for a company with 5 a week; 2 for `personal` with 3, which means 2 shapes). Each piece line has: id, day and time, format, channels, goal, hook angle, CTA (one only), `real_fact` status, `risk_tier`.
4. **One reserved slot per brand**, with a day and time, **left empty** for timely content. Nothing is produced for it, nothing goes to Postiz. To fill it later, the owner states the idea, and stages 3 to 8 run for that single piece with the same gates.
5. **Learnings applied.** List every next-week rule from the brand's `learnings.md` that is active and say how this scope applies it, or why it does not. A scope that ignores an active rule without a reason is incomplete.
6. **Facts needed.** Every piece needs one real fact in `real_fact`: a number, a customer (with a source), a date, a screenshot. If the brand pack or the owner has not supplied it, list the exact question for the owner. **Never invent one**, and never fill the field with a plausible-sounding figure.

## Rules for choosing

- Pick the format for the goal using the table in `writing.md`. A format that does not match the goal fails rubric item 6 later; catch it here.
- Do not reuse the angle and opening of the last 5 posts on that account (rubric item 8); check them now.
- `risk_tier` A if the piece has claims, numbers, prices or customers; otherwise B. Tier A pieces get the word-by-word read in QA.
- Times come from `brand.json` `cadence.times`. If empty, propose one consistent slot per weekday for the brand and ask the owner to confirm; do not pick times by reading clock-time folklore. All times carry the brand's timezone offset.
- If `brand.json` has `feed.rhythm`, each piece takes the next slot after `feed.last_slot`, and its cover follows that archetype. Read the real feed order before assigning, because skipped or deleted posts shift it.
- Skip a channel whose status in `brand.json` is `pending` or `planned`, or whose `postiz_integration_id` is null. Say so in the scope instead of creating a piece that cannot ship.
- Skip a brand whose `status` is not `active`.
- Fit the load: the owner has roughly 10 minutes for this gate. Show a compact table per brand, not the full copy.

## The gate procedure

1. Write `scope.md` with each brand at `status: pending`.
2. Present, per brand: the idea, the hypothesis, the piece table, the reserved slot, and **one batched list of questions** (missing facts, times, any choice you could not make). Ask nothing twice.
3. **Stop.** Do not start stage 3 for any brand with `pending` or `rejected` status.
4. The owner answers in chat. For each brand they approve, edit or reject.
   - **Approved:** the agent sets `status: approved` and records the owner's words in `approval_note`, and appends a line to `weeks/<W>/decisions.md`. Only after the owner has said it in chat in this session.
   - **Edited:** apply the edit, show the changed lines, and ask for approval of the result.
   - **Rejected:** set `status: rejected` with `rejection_reason` in the owner's words. Append the reason to the brand's `learnings.md` as a `rejection` entry (it teaches what the owner will not accept). Then revise **only that brand**, at most two rounds; after that, stop and ask what they want instead.
5. Facts supplied in chat are copied into the pieces' `real_fact` with the source recorded as "owner, scope gate, <date>".
6. Brands approve independently. An approved brand moves on while another waits.

## Done when

- Every active brand is `approved`, `rejected` with a reason, or explicitly skipped by the owner.
- Each approved brand has one idea, one hypothesis with a threshold, the piece lines with all fields, a reserved slot, a learnings-applied section, and no piece with a missing `real_fact` still unasked.
