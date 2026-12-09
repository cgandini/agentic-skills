---
name: plan-runner
description: Outer loop that executes a multi-phase development plan end to end. Use when the user provides a master plan to implement, asks to "execute the plan", "continue until the plan is finished" ("ejecutá el plan", "seguí hasta terminar el plan"), or wants a large feature built phase by phase with isolated git worktrees and a quality gate between phases. Creates or validates the master plan, generates a mini-plan per phase, runs each phase as a delegate brief inside its own worktree, verifies at runtime, merges each phase into a plan branch, and lands main once at the end, following `delegate`'s `AUTO_LAND` setting (with `AUTO_LAND: false` it stops and asks before landing on main). Absorbs the git worktree lifecycle rules.
---

# Plan Runner

Executes development plans by splitting the work into sequential phases. For each phase: create a mini-plan, run an isolated git worktree, brief coding and auditing per `delegate`, verify the app at runtime, then merge and clean up.

## Execution Modes

**Interactive (default).** Pause between phases to report what was built and confirm the *direction* of the next one. The pause is for steering — it is **not** a permission gate for landing: a phase that passed its gate merges into `plan/<plan>` before you pause, and a finished plan lands on `main` before you report when `delegate`'s `AUTO_LAND` is `true`. With `AUTO_LAND: false`, phases still merge into the local `plan/<plan>`, but nothing is pushed, no remote branch is deleted, and landing on `main` waits for the user's yes (see "Pushing and `AUTO_LAND`" below).

**Autonomous.** Triggered only when the user explicitly says "continue until the plan is finished" or equivalent. Then:

1. **No confirmations between phases.** Do not stop to ask.
2. **Resolve ambiguity yourself.** At a technical fork, decide based on the Core Focus pillars below. Do not ask.
3. **Log significant decisions** in the plan folder's `YYYY-MM-DD-<topic>-decisions.md`, appended as they happen.
4. The one place autonomous mode still changes course is the anti-loop failsafe at the bottom — and even there it re-plans rather than asking.

---

## Planning Stage

Evaluate what the user gave you.

### The user already provided a master plan

1. **Enforce the storage convention** from `delegate` § Plans on disk: the plan lives at `documents/plans/YYYY-MM-DD-<topic>/plan.md`. Move or save it there if it is not already, and commit it on `main`.
2. Proceed immediately to Step 0 for Phase 1.

### The user did not provide a master plan

1. Create `documents/plans/YYYY-MM-DD-<topic>/` per the convention above.
2. **Software plan:** use the `feature-planner` skill (optional, third-party) to write the implementation plan, structured into clear sequential phases. If you do not have it, write the plan by hand with the same sections: goal, phases in order, per phase its scope and acceptance commands, and the risks.
3. **Design plan:** if the work has UI, use the `layered-design-system` skill (optional, third-party) for the design plan. If you do not have it, skip the layered design check and note in the plan that design was not checked against a layered system.
4. **One file:** save both plans in `plan.md` inside that folder, ordered logically, and commit it on `main`.

### The integration branch — both scenarios

Every plan runs on its own branch. Phases merge into it; `main` moves once, at the end.

```bash
git checkout main && git pull
git add documents/plans/YYYY-MM-DD-<plan>/ && git commit -m "plan: <plan>"   # the plan exists on main before any code does
git push                             # AUTO_LAND: true only
git checkout -b plan/<plan>          # e.g. plan/rate-limit — the root checkout stays here for the whole run
git push -u origin plan/<plan>       # AUTO_LAND: true only
```

### Pushing and `AUTO_LAND`

Every `git push` and every remote branch deletion in this skill (`git push origin --delete ...`) runs **only when `delegate`'s `AUTO_LAND` is `true`**. With `AUTO_LAND: false` (the default):

- Commits and merges happen locally as written: the plan commit on `main`, each phase merged into the local `plan/<plan>`, worktrees and local `unit/*` branches cleaned up.
- Nothing is pushed and no remote branch is deleted, at any phase.
- When the plan is verified (Plan Closure), report the state once: the local branches, the commits waiting to go out, and the exact commands that would push and land. Ask once; on the user's yes, run them all. Without a yes, stop there.

`<plan>` is the kebab-case slug of the plan name. Naming and the `plan/` prefix follow `delegate` § Worktrees.

---

## Core Focus

Every autonomous decision and all written code prioritizes:

1. **Clean architecture** — modular, SOLID, high cohesion, low coupling
2. **Database efficiency** — optimized queries, indexes used, no N+1
3. **Modern UI/UX** — responsive, clear feedback, contemporary aesthetics
4. **Integrated security** — SQL injection, XSS, CSRF prevention, input sanitization
5. **Runtime quality** — the app runs with zero console errors and zero critical warnings

---

## Git Worktree Lifecycle

### Setup — once per repo, before the first worktree

```bash
mkdir -p .worktrees
git check-ignore -q .worktrees || { echo ".worktrees/" >> .gitignore; git add .gitignore && git commit -m "chore: ignore .worktrees"; }
```

**Never skip the gitignore check.** Without it, `git status` fills with the worktree contents and it eventually gets committed.

### Create

```bash
git worktree add .worktrees/<plan>--<phase> -b unit/<plan>/<phase> plan/<plan>
```

Naming follows `delegate` § Worktrees: directory `<plan>--<phase>`, branch `unit/<plan>/<phase>`. `ls .worktrees/` then sorts every phase under its plan, and the `unit/` prefix avoids git's rule that a ref cannot be both `rate-limit` and `rate-limit/x`.

### Bootstrap — mandatory, this is where the workflow usually breaks

A fresh worktree has **no `node_modules` and none of the gitignored environment files**. The dev server will fail until you fix both:

```bash
cd .worktrees/<plan>--<phase>
cp ../../.env* .                      # or symlink; adapt to the project's env files
npm ci                                # or pnpm i --frozen-lockfile / yarn / bundle / pip
```

Check what else is gitignored but required — `.env.local`, service-account JSON, `google-services.json`, local certs. Copy anything the app reads at boot.

### Isolation

- **Never `git checkout` or `git switch`** inside the worktree. You are confined to its branch.
- All development, self-checks, and audits happen inside the worktree directory.
- Check for a `task.md` inside the worktree before starting.

### Merge & cleanup — mandatory

```bash
# inside the worktree
git add -A && git commit -m "<phase>: <summary>"

cd <project-root>                                     # root checkout is on plan/<plan>
git merge unit/<plan>/<phase>
git push                                              # AUTO_LAND: true only — the plan branch is the backup; push it every phase

git worktree remove .worktrees/<plan>--<phase> --force   # --force: build artifacts are untracked
git worktree prune                                    # clears stale metadata
git branch -d unit/<plan>/<phase>
```

Phases land on `plan/<plan>`, never on `main` directly. That is what makes a whole plan revertible with one command, and what keeps `main` green while a plan is half done.

`git worktree remove` without `--force` fails whenever untracked files exist — and after a build, they always do. `prune` is what prevents the "infinite folders" problem when a worktree directory is removed outside git.

---

## Runtime Verification

For any app with UI, before considering a phase finished:

1. **Start the dev server** (`npm run dev`, etc.) from inside the worktree, after bootstrap.
2. **Verify visually** — layout on desktop and mobile viewports, contrast, empty states, loading states.
3. **Inspect console and logs** — zero errors, zero critical warnings.

---

## The Phase Loop

For each phase of the master plan:

```
[0. Mini-plan] → [1. Worktree + delegate brief] → [2. Merge, cleanup, close]
```

### Step 0 — Mini-plan

Create a mini-plan specific to the phase, in the plan folder, named `YYYY-MM-DD-<topic>-phase-<n>-<name>.md` — the date is the day the phase starts. Flat, no subfolders.

Example: plan at `documents/plans/2026-08-12-people-module/` → phase 3 mini-plan at `documents/plans/2026-08-12-people-module/2026-08-13-people-module-phase-3-person-screen.md`. The audit history that Step 1 appends goes into this same file.

### Step 1 — Execution

1. Create and bootstrap the worktree per the lifecycle above.
2. Write the phase as a brief per `delegate` — Goal, Context, Decisions, Scope, Mirror, Traps, Acceptance, Return — and **assign its audit tier per phase**, not per plan: a schema phase and a copy-change phase are not held to the same bar. Then dispatch it: writer subagent on the brief, auditor subagent at the assigned tier.
3. The audit runs per `delegate` § Audit tiers — a fresh subagent on `audit.md`, never the writer. Complete the fix loop inside the worktree.
4. **The pass bar is the one defined in `delegate` § Audit tiers.** Do not restate or override it here — a second number in a second file is how the loop gets ambiguous instructions.
5. **Audit documentation.** Instruct the phase developer explicitly:

   > *CRITICAL: append the FULL text of the FIRST audit report — even if it fails — to the bottom of the mini-plan file, then document your fixes below it, then append the full text of each re-audit until you pass. Do this iteratively; do NOT wait until the end to write the history.*

### Step 2 — Closure

1. Generate or update the relevant tests.
2. Merge into `plan/<plan>`, push (only with `AUTO_LAND: true`), and run the full cleanup sequence above. **Do not ask for permission to merge locally** — a phase that passed its gate is authorized to land on the plan branch; see Plan Closure for what "passed" means. With `AUTO_LAND: false` the push waits for the single question at Plan Closure.
3. Update the master plan document marking the phase complete, and commit that too.
4. Start Step 0 of the next phase.

---

## Plan Closure — landing on main

When the last phase has closed:

```bash
# on plan/<plan>, at the root
<full test suite> && <build>          # on the merged plan branch, not on the last phase's worktree
git checkout main && git pull
git merge --no-ff plan/<plan>         # one merge commit per plan: revertible as a unit
git push                              # AUTO_LAND: true, or after the user's yes
git branch -d plan/<plan> && git push origin --delete plan/<plan>   # remote delete: same condition
```

**Landing follows `delegate`'s `AUTO_LAND` setting.** With `AUTO_LAND: true`, no permission is needed when the plan is verified; with `AUTO_LAND: false`, report the verified state and ask once before landing on `main` and before any push or remote branch deletion (see "Pushing and `AUTO_LAND`"). Verified is defined in `delegate` § Integration and Reporting and means, for a plan: every phase passed its tier's audit at the `delegate` pass bar, the full suite and build pass on the merged plan branch, and no phase's untouchable files moved. If any of that is not literally true, stop and report — do not land a state you cannot vouch for.

Guardrails that the authorization does not cover: never `--force` to `main`; never push with a failing suite; never land a plan whose tier-2 audit was skipped, because tier 2 cannot be waived.

## Anti-Loop Failsafe

If a phase fails its audit **three consecutive times**:

1. Stop applying surface patches. The design assumption is probably wrong.
2. Re-approach the architecture or the visual approach from scratch.
3. Log the strategy change in the plan's `-decisions.md` with what failed and what you are trying instead.
4. Reset the loop counter and continue.

In interactive mode you may surface this to the user first. In autonomous mode you re-plan and keep going — the log is the record.

## Related Skills

- **delegate** — briefs each phase; owns the audit tiers and the pass bar
- **feature-planner** — optional, third-party: writes the master plan when the user did not provide one (plan by hand if missing)
- **layered-design-system** — optional, third-party: the design plan and its enforcement (skip that check if missing)
- **system-architect** — for ADR structure when logging autonomous decisions
