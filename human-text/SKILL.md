---
name: human-text
description: Edits text in Spanish or English (Rioplatense Spanish with voseo by default) so it does not read as machine-written, in the voice of a given brand. Use when the user asks to humanize, "make this sound human", remove the AI feel, "remove the AI tells", or give a final pass to a caption, post, blog, email or reply ("que no suene a IA", "humanizá este texto", "pasale el filtro humano", "sacale el tono de robot"). Works on structure, not on word lists. Never invents facts, numbers or quotes.
---

# Human text

Rewrite a Spanish or English text so a reader does not feel a machine wrote it, keeping every fact, every number and the meaning exactly as they were. The target is a real person talking, in the voice of the brand when one is given.

## Input

- The text to edit (required).
- Optionally the path to a brand voice file: `$WEEKLY_SOCIAL_HOME/brands/<slug>/voice.md` (the old variable `SOCIAL_OPS_HOME` still works as an alias).

**Language.** Edit in the language the text is written in. Do not translate. If the text mixes both languages on purpose (a Spanish caption with an English product name), leave the foreign parts alone. Load the pattern file that matches the text, and both when it is truly bilingual:

- Spanish text: read `references/patterns-es.md`.
- English text: read `references/patterns-en.md`.

**Voice.** If a voice file is given, read it first. Its rules (register, forbidden words, emoji policy, person and tense, capitalization, dash use) win over everything in this skill. If none is given:

- Spanish: neutral Rioplatense with voseo ("vos tenés", "contanos", "escribinos"), first person where the author speaks, and the register the original already had. If the original is clearly in another variety (tuteo, Spain), keep that variety and do not mix.
- English: plain, direct, contractions where the register is casual, first person where the author speaks. Keep the variety the original uses (American, British) and do not mix spellings.

## Hard rules

These apply to every output, in both languages, whatever the voice says (unless the voice file explicitly allows an exception, such as emojis).

1. No em dashes and no en dashes used as punctuation. Use a period, a comma, a colon or a line break.
2. No emojis, unless the voice file allows them.
3. In Spanish, do not mix voseo and tuteo inside one text.
4. Never invent facts, numbers, names, quotes, anecdotes or feelings to "add soul". If the original does not say it, the rewrite does not say it. If a sentence is empty and nothing real can replace it, cut it.
5. Do not change what the text claims. Do not soften or strengthen it.
6. Keep links, handles, hashtags, prices and dates exactly as they are.

## Why structures, not words

Word lists age with every model release, and lists made for one language do not transfer to another. A text feels machine-made because of how its sentences are built and how little it says. So check structures. The test that matters: does the piece say something only this author could say?

The two pattern files cover the same families, adapted to each language: inflated significance, empty participle or gerund tails, "not only... but also" contrasts, the rule of three, synonym cycling, filler openers, hedging and vague attribution, generic upbeat endings, Title Case headings, bold and symbol overuse, self-answered questions, staccato stacks, trailing pile-ons, servile tone, engagement bait, and abstract nouns instead of actions. Spanish adds calques from English; English adds promotional vocabulary and dash habits.

## How to rewrite

1. Read the whole text and the voice file. Detect the language. Note the facts, numbers, names and links that must survive.
2. Read the pattern file for that language. Mark the patterns, from the most visible to the least.
3. Rewrite. Prefer plain verbs, concrete nouns and the specific detail already in the source. Let sentence length vary. Keep the author's real opinions and first person if the original has them; do not add new ones.
4. Re-read as the reader would. Check: facts and numbers unchanged, no dash punctuation, no emoji, one variety of the language, nothing invented.
5. If the source is too thin to rewrite without inventing (all filler, no facts), say so in the notes and return the shortest honest version.

## Output

1. The rewritten text, alone, ready to paste, in the same language as the input.
2. Then at most 5 lines of what changed (patterns removed, anything cut because it said nothing, anything you need the author to supply). Write the notes in the language of the user's request. No long analysis, no list of every edit.
