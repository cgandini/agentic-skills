# Stages 3 and 4: Write (and hand off to production)

Load when running stage 3, editing a piece, or filling the reserved slot. Stage 4 (production) is in `production.md`; this file ends where that one begins. Load `rubric.md` with this file.

**Goal:** copy and scripts for each approved piece that pass the rubric, sound like the brand and contain one real fact.

**Inputs:** the brand's approved scope, `voice.md`, `corpus.md`, `pillars.md`, `brand.json`, `learnings.md`, the last 5 posts of each account, the piece lines with their `real_fact`.
**Output:** `weeks/<W>/pieces/<brand>/<piece-id>/piece.json` with `copy` (and `first_comment` for LinkedIn) filled, status `draft`, plus `copy-notes.md` in the same folder (hook candidates with scores, the rubric answers, and the production text: `## Slides` with one numbered entry per slide, or `## Script` with one entry per scene). Then production (stage 4).

Use one writer per brand. Brand-level work can run in parallel, but a writer reads only its own brand's pack (`safety.md` rule 22).

## Per piece

1. **Load the inputs above.** Read `voice.md` fingerprint and "never" list, and `brand.json` (`language`, `register`, `emoji_policy`, `hashtags`, `forbidden`, `cta`). `brand.json` overrides every general rule in this skill and in `social`: hashtags, emojis, register, forbidden terms.
2. **Check the fact.** `real_fact` must be filled and sourced. If it is empty, stop and ask the owner. Do not write around a missing fact.
3. **Check the last 5 posts** of that account so the angle and opening differ (rubric item 8). If you cannot read them, say so; do not assume.
4. **Hooks.** Write 5 to 10 candidates on different mechanisms, score them (Gap, Specificity, Truth, Fit, Voice, Pull) per `rubric.md`, keep 1 or 2. Truth and Pull are gates. Save the candidates and scores in `copy-notes.md`.
5. **Draft by format** (below). Write directly in the brand's language and register; do not translate from English.
6. **Edit in four passes** (adapted from writing-style-and-tone):
   1. **Substance:** mark every sentence anyone could have written; replace or cut; make sure the `real_fact` is in there.
   2. **Weight:** delete filler sentences whole, cut openers that clear the throat, prefer verbs over adjectives, put the point first.
   3. **Rhythm:** change sentence length only where a paragraph reads flat, never by chopping sentences for effect (see staccato stacks in `rubric.md`); read the copy aloud in the brand's register; every stumble is an edit. Two reads at most.
   4. **Structures:** sweep for the banned AI structures in `rubric.md`, with judgment. A banned structure is rewritten, not hidden.
7. **Run the rubric.** Answer all 8 items with a quoted line each in `copy-notes.md`. Any "no" sends you back to step 4 or 5.
8. **Write `piece.json`.** Fill the fields below. Leave `status: draft`. Do not set `qa-passed` or `approved`; those come from stage 5 and the owner.

## Format guidance

Format by goal (the table behind rubric item 6):

| Goal | Format | Evidence |
|---|---|---|
| saves | carousel | [M] median 37 saves vs 35 for reels and 10 for images (21.3 M posts, vendor) |
| sends, comments | reel | [M] |
| reach to non-followers | reel or carousel | data in conflict |
| authority on LinkedIn | personal profile post | [M] personal profiles get 63% more engagement than company pages (673,658 posts, vendor) |
| dms, sales | no measured guidance | [O] |

- **Reel (script):** the opening works muted: the image and the on-screen text carry it. Aim for 45 to 60 seconds if the idea needs it, within `brand.json` limits. Close by saying who to send it to [O]. Shot list or script goes in `copy`/notes for production; captions on screen are part of the script.
- **Carousel:** slide 1 promises the result and is the hook. Up to 10 slides, one idea per slide, and only as many as there are real ideas: never pad. Fewer than 4 real ideas is a static, not a carousel. Put the best idea on slide 2 or 3, not last [O]. Pick a slide-by-slide architecture from the `social` skill's `references/carousel-frameworks.md`, then write slide copy in the brand voice. Caption under 60 words (Instagram).
- **Static:** one number, one line or one announcement, up to 15 words, legible as a thumbnail.
- **LinkedIn text:** 1,000 to 2,000 characters, first-person story or sharp opinion with a real fact. Plain text, no markdown symbols. The 60-word Instagram caption rule does not apply here. Put any link in `first_comment.linkedin`, not in the post body [O]. Prefer the personal profile for authority [M].
- **LinkedIn PDF carousel:** same architecture as the Instagram carousel, written for reading on a feed, with a caption of a few lines. The caption is not subject to the Instagram 60-word rule either.
- **Hashtags:** only as `brand.json` allows (min and max per channel). Treat them as labels, never as a reach tactic.
- **Emoji:** `brand.json` `emoji_policy`. If it says none, none.

## Client cases and websites

A piece about a website or a project for a client is a story, not a feature tour. Open on who the client is and what they were missing. Then show what was built. A single feature, such as a calculator, is at most one scene.

Every story fact about a named client needs a source: an internal record, the client, or the owner in chat. Story framing is free; facts about a real person are not. If a detail would make the story better and has no source, ask the owner at gate 1 or leave it out.

## Spanish-language rules (any brand written in Spanish)

- **Register** comes from `brand.json` (`voseo`, `tuteo` or `usted`) and is used consistently, including in CTAs and on-screen text.
- **No invented statistics, results, prices or dates.** Every figure in the copy appears in `real_fact` or a named source file.
- **No customer names** unless a source file allows it. Without permission write "a customer" and describe the situation.
- Use the brand's own terms (see `voice.md` lexicon) and avoid English calques and English AI-vocabulary reflexes. Currency, dates and units follow the market in `brand.json` `language`.
- Ban structures, not words (see `rubric.md`).

## `piece.json` fields the writer fills

`id` (`<YYYY-Www>-<brand>-<nn>`), `brand`, `pillar`, `format` (`reel`, `carousel`, `static`, `linkedin-text`, `linkedin-pdf`), `channels`, `goal` (`reach`, `saves`, `sends`, `comments`, `dms`), `hypothesis` (the brand's, copied from the scope), `real_fact` (with source in parentheses), `risk_tier` (`A` or `B`), `publish_at` (ISO with offset), `copy` (per channel), `first_comment` (per channel, LinkedIn), `media` (paths relative to the piece folder, filled by production), `status: draft`, `postiz: { "post_ids": {}, "state": null }`.

## Handing off to production

Stage 4 reads `piece.json`, `brand.json` `design_system` and `reel`, and runs per `production.md`. The writer never renders media itself and never invents design tokens. Production fills `media`. If a brand has no design system or social templates yet, stop and report it as an open item instead of producing off-brand media.

## Other skills

- `copy-editing`: use for the weight and rhythm passes on longer copy.
- `texto-humano` (if installed): use as a second reader for structural tells only. Its English vocabulary lists do not apply to Spanish copy.
- `social` and its `references/`: hook formulas, carousel architectures and post templates are useful. Do not take its default emoji and hashtag counts, its engagement routine (comments and DMs are forbidden here) or its short-form rules that state the 3-second claim as fact. `brand.json` wins.

## Done when

- Each approved piece has `copy`, a sourced `real_fact`, a `copy-notes.md` with 5 to 10 hooks scored and 8 rubric answers, and no unresolved question for the owner.
