# Wave sessions — big projects, one session per wave

Load this when the project has three or more waves, will take more than a day, or the user asks for "a session per wave".
Origin: a one-wave pilot (a hosted web app, wave 1, ~90 min, ~1.08 M subagent tokens). What the pilot showed is marked **(pilot)**; what is
only a judgment is marked **(judgment)**. One wave is a small sample — treat the rules as defaults, not laws, and keep measuring.

## The three roles

| Role | Model | Does | Never does |
|---|---|---|---|
| **Planning chat** | `TIER_JUDGMENT` | Plan, contracts, briefs as files, escalation rules, resolving escalations, accepting each wave | Type code, run the wave |
| **Wave session** (orchestrator) | `TIER_WORKER` is enough | Loads `delegate`, creates worktrees, fires writers, runs the acceptance commands itself, fires auditors, merges, writes the report | Redesign, change a contract, lower an audit tier, waive tier 2, merge to `main`, edit the skill |
| **Writers / auditors** | per `delegate` (writers `TIER_WORKER`; tier-2 auditors `TIER_JUDGMENT`) | As briefed | — |

**(pilot)** A `TIER_WORKER` orchestrator was excellent at execution, verification by commands and following escalation rules. It found no
defect the writers had not already reported; the serious findings all came from fresh auditors. Design and security judgment went back to the planning chat.

## Before the wave: review the briefs cold

The pilot's two escalations (two rules in a brief that could not both hold; an account-linking rule that allowed takeover) were defects in the
**plan's own briefs and contracts**, written by the same session that judged them. The author is the biased reviewer.

Before launching a wave, fire **one fresh `TIER_JUDGMENT` subagent**, adversarial, with: the contracts, the briefs, the design sections they cite — and **not** the planner's reasoning. Ask:

1. Which two rules in the same brief (or across briefs) cannot both be satisfied?
2. Which decision is missing that a writer will have to invent? (Each one is a future escalation.)
3. Attack it as a user would: account takeover, enumeration, replay, abuse of limits, data of one user reaching another. Anything that touches login, money, permissions or PII gets this pass.
4. Which acceptance command cannot actually fail?

One round, then fix the briefs. Do not loop. It is cheaper than a wave that escalates twice.

## Files the planning chat writes before the wave

- `ola-N-orquestacion.md` — the orchestrator's instructions (template below).
- One brief per unit — full `delegate` template, mirrored from the plan, ready to paste. The orchestrator pastes them; it does not rewrite or summarize them.
- Notes from the previous wave: debts, decisions accepted, contracts that moved.

### Orchestration file — sections

1. **Who you are** — loads `delegate`, which models run what, which auditor model for which tier.
2. **What to read** — in order, nothing else (the file, the briefs, the cited design sections, the repo's decisions file).
3. **Environment** — repo, integration branch and its expected hash, worktree commands, things not to touch, local gotchas.
4. **Steps** — prepare (verify the starting hash), fire writers in one turn in the background, verify each result by running every acceptance command, tier audit with a fresh agent that is **not** given the brief's decisions, fix loop (max 2 per unit in the wave; the third is an escalation), merge only if tests + audit + acceptance pass, record decisions, write the report, **stop**.
5. **When to escalate** — see below.
6. **Forbidden** — push, merge to `main`, real services, editing design/contracts/briefs, changing decisions, killing processes it did not start, editing the skill or global settings.
7. **Measurement** — the table at the end of this file.

## Escalation protocol

Escalate = **stop, write a file, end the turn with it in the first line.** Do not improvise through it. Escalate when:

- The starting state is not what the file says.
- A writer stops on one of its own stop conditions, or returns a decision that changes a contract or collides with the design.
- A writer touched a forbidden path.
- An audit finds a critical, or a high that has no trivial recipe, or the same high comes back after one fix.
- Anything about login security, money or permissions that cannot be verified with a command (it depends on how Google, the payment provider, Cloudflare or a mail service behaves in production).
- A change to a schema or constraint, a contract, or a decision marked as made.
- Tests can only be made to pass by weakening the schema or the harness.
- A command with no output for 10 minutes; an agent hung for 40.
- The urge to "fix something small" in files owned and audited by an earlier wave. Record it as an adjacent finding and leave it.

The escalation file has: what happened · evidence (commands and output) · the options you see · which you recommend and why. The planning chat resolves it **in a file**, and that resolution is part of the record (`DECISIONES`).
**(pilot)** Each escalation cost 1–2 minutes of waiting, plus the rework the resolution caused.

## Audit model rule

- Tier-2 audits (auth, sessions, permissions, money, PII, deletion, public contracts), and any confirmation of a critical or high finding, run at `TIER_JUDGMENT` **whatever model the orchestrator is**. The orchestrator can not downgrade this to save tokens.
- Tier-1 audits may run at `TIER_WORKER`; the orchestrator escalates a tier-1 audit to `TIER_JUDGMENT` when a critical or high appears.
- **(pilot)** Verification by commands proves "what was asked is done"; it cannot see a flawed design or a security hole. Only a fresh auditor sees those.

## After the wave

The orchestrator writes `ola-N-informe.md`: result per unit with commit hashes, real test counts before/after, what it ran itself vs what the writers claimed, each audit's findings and how each closed, accepted decisions, debt, and the measurement. The planning chat **checks the report in a clean worktree** (run the suite, the export/guards, the forbidden-path diff, secrets, the base branch untouched) before accepting the wave. **(judgment)** The orchestrator's report is a claim, not proof.

## Measurement — fill in every wave, with real numbers

| What | How |
|---|---|
| Wall-clock total and per stage | timestamps |
| Subagents launched by role, tokens per agent | the system's report (cumulative per agent if resumed) |
| Escalations, and near-escalations | count + cause |
| Defects found by the orchestrator's verification that writers had not reported | count |
| Defects found by auditors that verification missed | count + severity |
| Decisions the orchestrator took that the brief did not cover | list; escalated or not |
| Rounds in the fix loop | per unit; score per round |

Not measurable without a counterfactual (so do not claim it): how much cheaper this is than doing the same wave all at `TIER_JUDGMENT`.
**(judgment)** It spends more tokens in total, at a lower price per token, and its main value is process: independent audits, tests as contract, decisions on disk, a branch per unit.
