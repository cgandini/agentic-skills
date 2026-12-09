# Brand packs and voice building

Load when a brand's `voice.md` or `corpus.md` is missing, thin or flagged low-confidence; when setting up a new brand; or when the owner says content sounds off. Adapted from voice-builder and brand-profile (see `ATTRIBUTION.md`).

**Goal:** a brand pack that lets a writer who has never met the owner produce an on-voice post, built from real writing rather than adjectives.

## The pack

```
brands/<slug>/
  brand.json        slug, channels, register, hashtags, cadence, design system, forbidden, CTA, open_items
  voice.md          the fingerprint, the "never" list, tone map, rewrites, anchors
  corpus.md         10 to 20 real posts, verbatim
  pillars.md        3 to 5 content pillars with a mix and proof sources
  competitors.json  the competitor set and its review date
  learnings.md      active next-week rules, then the log
  templates/        carousel and static HTML, only if the brand needs new ones
```

Empty versions are in `templates/brand-pack/`. Instructions and field names are in English; **quotes, samples and published copy stay in the brand's language**. Each brand has its own pack. Never blend voices: the personal voice and the company voices are different packs, and a company founder's voice is not the company's.

`brand.json` fields (unknown values stay `null` and get an entry in `open_items`; nothing is guessed): `slug`, `name`, `status` (`active` skips otherwise), `language`, `register` (`voseo`, `tuteo`, `usted`), `emoji_policy`, `hashtags` (min and max per channel), `cadence` (`posts_per_week`, `days`, `times`), `reel` (`width`, `height`, `min_seconds`, `max_seconds`), `channels` (per channel: `handle`, `postiz_integration_id`, `status` of `connected`, `pending` or `planned`), `design_system` (`path`, `tokens`, `fonts`, `logos`, `social_templates`), `forbidden`, `cta` (`default`, `link`), `open_items`.

## Building `voice.md` from samples

**Principle:** voice is extracted from evidence, not described in adjectives. "Punchy and authentic" tells a writer nothing. "Opens with a one-line provocation, uses short sentences with one long one for contrast, never uses exclamation marks" can be reproduced.

### Step 1: Gather samples
- 5 to 10 substantial samples; **3 is the floor** (below that, mark the voice low-confidence). Aim for 10 to 20 posts in `corpus.md`.
- They must be **written by the owner**, in their natural register, in the brand's language. Spoken transcripts (a voice memo, a call, a podcast) are the best source because they have not been flattened by editing. Ask for one: "three things you wrote that felt most like you", plus a 5-minute voice memo on why the brand exists.
- **Exclude:** ghostwritten text, committee copy, legal text, AI-generated drafts, one-off outliers, old material from a voice that has since changed. Say why you excluded each.
- If there are no usable samples, **do not invent a voice**. Run a short interview (what do we sound like, what do we never sound like; a brand you would love to sound like and one you would hate), write a draft marked `confidence: low`, and add "collect real samples" to `open_items`.
- Samples that disagree (formal here, loose there): do not average them. Ask which one is the target and record the other as a channel difference. If the owner wants to sound different from today, keep **current** and **target** separate and label borrowed samples as aspirational.

### Step 2: Analyse in six layers, with evidence
For every pattern you name, **quote the sample**. A pattern with no quote is a guess.
1. **Lexicon:** register, signature words, how they name the product and the customer, concreteness, hedges, jargon, slang.
2. **Syntax:** sentence-length pattern, openers, fragments, active or passive, punctuation as rhythm.
3. **Rhetoric:** questions, direct address, repetition, analogy domain, humor and what it never targets, how a point lands.
4. **Structure:** how posts open, build and close; paragraphing; formatting.
5. **Stance:** distance, authority posture (peer, mentor, expert, provocateur), confidence, emotional temperature, what they are for and against.
6. **Negative space:** what they never do. Often the most defining layer.

Analyse per language. A voice rarely maps one to one across languages.

### Step 3: Distil
Choose the **5 to 7 signatures** that make the writing recognisable. Test each: "if a post broke this, would it feel off?" If yes, it stays. If it is true but generic ("writes clearly"), cut it. Pair them with the "never" list.

### Step 4: Write `voice.md` from the template
Operational rules, not an essay. Include a tone map (how the voice flexes for LinkedIn, reels, replies, bad news, celebration), 3 to 5 generic-to-in-voice rewrites, and 2 to 4 real calibration anchors. State `confidence` and `based on: n samples`.

### Step 5: Voice test (do not skip)
1. Using **only** `voice.md`, write a new post on a topic the owner has not written about, same format and length as the samples.
2. Place it next to a real sample. Show the pair to the owner without saying which is which, if possible, and ask which one they wrote and what is off. Their reaction is the ground truth.
3. Score it against each signature and the "never" list: hit or miss, and note the feel separately.
4. Fix each miss with the rule that would have prevented it. Repeat on another new topic. **Two clean passes are the bar.** If it will not converge, the samples are the limit: say so and ask for better ones rather than over-tuning.
5. Show the owner the test post, the scorecard and what changed in `voice.md`.

## `pillars.md`
3 to 5 pillars, each with: what the brand says, what it will not say, the audience question it answers, the proof sources it can draw on (real facts available), and its share of the week's posts. Pillars are reviewed quarterly with the competitor set.

## `corpus.md`
Each entry: date, channel, URL or source, the text verbatim in its language, metric if known (and its definition), and one line on why it represents the voice. Add the best-performing own posts as they appear. Do not edit the text.

## Rules
- The agent drafts `voice.md`, `corpus.md` and `pillars.md`. The owner reads and approves them before they are used as the voice of record. Apply `safety.md` rule 6: brand-pack edits are proposed, not made silently.
- Never invent the owner's experiences, feelings or credentials to enrich a voice.
- Revisit `voice.md` when the voice test fails twice in a row, when the learnings log shows repeated "off-voice" rejections, or each quarter.
