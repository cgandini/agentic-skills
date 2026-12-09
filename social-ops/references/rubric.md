# The rubric

Load when writing, editing or checking any piece (stages 3 and 5), or when the owner questions why a piece was rejected. Adapted from the research doc and from hook-writer's scoring method (see `ATTRIBUTION.md`).

The rubric is the house standard. Only the length rules rest on measured data; the rest is judgment. Every item carries its evidence tag: **[M]** measured with a stated sample, **[P]** confirmed by the platform, **[O]** opinion or house criterion. Do not present an [O] item as a finding.

**A single "no" rejects the draft.** Rewrite and re-score, at most 3 rounds. If it still fails, mark the piece weak in the review, or kill it. Record the answer to each item with a quoted line from the piece, so the check is visible.

## The 8 items

| # | Question | Evidence |
|---|---|---|
| 1 | Does the first line contain something concrete plus a number or a claim? | [O] |
| 2 | Does it include a real fact that only this brand has (`real_fact`, sourced)? | [O] |
| 3 | Does it go for one signal, with one CTA? | [O] |
| 4 | Does it respect the length of the format? | [M] |
| 5 | Does it avoid the AI structures listed below? | [O], informed by a vendor summary (Pangram, secondary) and Wikipedia's guide |
| 6 | Does the format match the goal? | [M] for saves and shares, [O] otherwise |
| 7 | Does the register match the brand (`brand.json`), with no English calques? | [O] |
| 8 | Does the angle and the opening differ from the account's last 5 posts? | [O] |

### Notes per item

1. "Concrete" means a thing, a place, a person's action or a figure, not a category. "We cut the monthly bill from 180 to 90" is concrete; "we help you save" is not. On Instagram the caption is cut after its first lines: the point has to stand on its own in about the first 125 characters [O, cut-off not yet confirmed in the app].
2. The fact is in `real_fact` with its source. A fact the owner has not supplied is a blocker, not a gap to fill with a likely figure.
3. One signal means one thing the post asks of the reader: save, send, comment, click or DM. Two CTAs fail.
4. Length by format (`brand.json` overrides when stricter):
   - Instagram carousel caption: **under 60 words**. Any Instagram caption over 90 words did worst in every format (28.6 M posts) [M]. This rule is for Instagram only. **It does not apply to LinkedIn.**
   - Reel: aim for 45 to 60 seconds when the idea sustains it; under 30 seconds had the lowest median views (9.77 M reels, Jan to Jun 2026) [M, vendor, correlation]. Never pad. `brand.json` `reel.min_seconds` and `reel.max_seconds` are the hard limits.
   - Carousel: up to 10 slides, one idea per slide, never padded. 8 to 10 slides did best in the one source we have [M, weak; snippet only; [O] for the one-idea rule], but only when there are that many real ideas. Fewer than 4 real ideas is a static [O].
   - Static: up to 15 words, readable as a thumbnail [O]. Statics are the weakest Instagram format [M]; use them for one number, one line or an announcement.
   - LinkedIn text: 1,000 to 2,000 characters had a median of 544 views against 187 under 200 characters (203,087 posts) [M, vendor].
5. See the structure list below.
6. Format by goal: saves go to the **carousel** [M]; sends and comments go to the **reel** [M]; reach to non-followers is a reel or a carousel (data conflict); authority on LinkedIn comes from the **personal profile** post [M]; DMs and sales have no measured guidance [O].
7. Register comes from `brand.json` (`register`, `language`, `emoji_policy`, `forbidden`). Do not mix voseo and tuteo inside a piece. Calques to catch: literal English phrasing in Spanish copy. Example copy of calques: "hacer sentido" (make sense), "aplicar para un puesto" (apply for a job), "en el día de hoy" (as of today).
8. Compare against the last 5 published posts of that account, from `postiz.mjs list` and earlier weeks' pieces. Same hook type plus same first word pattern counts as the same opening.

## Hook gates (from hook-writer)

Score each candidate hook 0 to 2 on: **Gap** (does it open something a stranger needs closed), **Specificity**, **Truth**, **Fit** (inside the format's cutoff; for video, works muted with on-screen text), **Voice**, **Pull**.

- **Truth is a pass/fail gate.** Does the content pay off the hook, and does every claim trace to `real_fact`? A hook that overpromises is disqualified no matter its score.
- **Pull is a pass/fail gate.** Read cold, would a stranger need the next beat? If not, it is not a hook yet.
- Write 5 to 10 candidates on different mechanisms (curiosity gap, contrarian opinion, stakes, specificity, identity, first-person story, mistake, transformation, question, timeliness). Keep the best 1 to 2. Most should die.
- Hook by goal [O]: number or result for saves; opposing opinion for comments; "send it to someone who..." for sends; first-person story for LinkedIn.
- Only measured thing about hooks: high-arousal emotion drives sharing (Berger and Milkman, 2012, one newspaper, snippet) [M, weak]. There is no rigorous data on hook wording, CTA type, or what generates DMs and sales, and none measured in Spanish. Say so if the owner asks for proof.

## AI structures to ban (Spanish and general)

Ban **structures**, not words. Word lists age with each model release, and English lists (such as "delve") do not apply to Spanish. Check for:

- **Contrast reveal:** "not just X but Y", "it is not X, it is Y". Example copy: "No solo ordenamos tu agenda, sino tu semana." State Y directly.
- **Triads:** forced lists of three, three parallel clauses, three adjectives. One list of three at most per piece, and only if the three things are real.
- **Em dashes** in post copy. Use a period or a line break. (The long dash is also a typographic tell in Spanish.)
- **Vague attribution:** "experts say", "many agree", "studies show" with no source. Example copy: "Los expertos coinciden". Name the source or cut.
- **Inflated significance:** claiming something matters, transforms or changes everything without a stated consequence. Replace with the consequence in numbers or a concrete result.
- **Self-answered questions and colon reveals:** a question the post answers in the next sentence; "The result? ...".
- **Trailing pile-on:** a complete claim followed by comma-separated restatements.
- **Staccato stacks and one-word lines:** three or more very short sentences in a row, or a single word on its own line for drama. Example copy: "Sin vueltas. Sin Excel. Simple." Join them into one sentence that says the thing.
- **Throat-clearing openers:** scene-setting generalities before the point, greetings, "today I want to talk about".
- **Bullets where prose belongs**, markdown symbols (`**`, `#`, `-`) left in captions, emoji as bullets (also check `emoji_policy`).
- **Engagement bait:** "agree?", "thoughts?", "read that again", unless it is a real question the brand wants answered.
- **Manufactured vulnerability or invented anecdote.** Never invent a personal experience, feeling or failure for the owner.

No single marker proves a text is machine-written, and detector scores are not a target. The real test is substance: does the piece say something only this brand could say?

## Myths: do not use

Search results and older skills repeat these. They have no platform source or are outdated.

- Myth, do not use: any best time to post rule. Even the scheduling tool vendor treats posting time as a minor factor. Set times from `brand.json`, consistently.
- Myth, do not use: hashtags as a reach tactic. Instagram's head says they classify content, they do not push it [P]. Follow `brand.json` hashtag min and max, and treat them as labels.
- Myth, do not use: the 3-second rule stated as a fact. It has no platform source. What is true is narrower: the opening has to work muted, with image and on-screen text, and Instagram predicts whether people watch to the end or send the reel [P]. Note that the `social` skill's section on it is a heuristic, not a finding.
- Myth, do not use: "shares are worth 3 to 5 times a like", "LinkedIn cuts AI posts by 80%", "a 3-second hook gives 2.4 times more For You". Unsourced.
- Myth, do not use: "scheduling through the official API reduces reach". No serious evidence found.
