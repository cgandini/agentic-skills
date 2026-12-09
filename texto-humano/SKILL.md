---
name: texto-humano
description: Edits Spanish text (Rioplatense with voseo by default) so it does not read as machine-written, in the voice of a given brand. Use when the user asks to humanize, "make it sound human", remove the AI feel, or give a final pass to a caption, post, blog, email or reply written in Spanish ("que no suene a IA", "humanizá este texto", "pasale el filtro humano"). Works on structure, not on word lists. Never invents facts, numbers or quotes.
---

# Texto humano

Rewrite a Spanish text so a reader does not feel a machine wrote it, keeping every fact, every number and the meaning exactly as they were. The target is a real person talking, in the voice of the brand when one is given.

## Input

- The text to edit (required).
- Optionally the path to a brand voice file: `$SOCIAL_OPS_HOME/brands/<slug>/voice.md`.

**Voice.** If a voice file is given, read it first. Its rules (register, forbidden words, emoji policy, person and tense) win over everything in this skill. If none is given, use neutral Rioplatense Spanish with voseo ("vos tenés", "contanos", "escribinos"), first person where the author speaks, and keep the register the original already had. If the original is clearly in another variety (tuteo, Spain), keep that variety and do not mix.

## Hard rules

These apply to every output, whatever the voice says (unless the voice file explicitly allows an exception, such as emojis).

1. No em dashes and no en dashes used as punctuation. Use a period, a comma, a colon or a line break.
2. No emojis, unless the voice file allows them.
3. Do not mix voseo and tuteo inside one text.
4. Never invent facts, numbers, names, quotes, anecdotes or feelings to "add soul". If the original does not say it, the rewrite does not say it. If a sentence is empty and nothing real can replace it, cut it.
5. Do not change what the text claims. Do not soften or strengthen it.
6. Keep links, handles, hashtags, prices and dates exactly as they are.

## Why structures, not words

Word lists age with every model release, and lists made for English do not transfer to Spanish. A text feels machine-made because of how its sentences are built and how little it says. So check structures. The test that matters: does the piece say something only this author could say?

## Patterns to fix

Each pattern shows a bad line and a fix. Examples are illustrative; the same structures appear with other words.

**1. Inflated significance.** Claims that something matters, transforms or marks a milestone, with no consequence stated.
- Before: "Este nuevo horno representa un hito fundamental en la evolución de nuestra panadería."
- After: "Con el horno nuevo, la primera tanda de pan sale a las seis y no a las siete."
- Fix: say the concrete consequence. If there is none in the source, cut the line.

**2. Empty gerund tails.** A finished claim followed by "destacando", "garantizando", "reflejando", "consolidando", "permitiendo" plus an abstract noun.
- Before: "El café renovó su carta, destacando su compromiso con la calidad y garantizando una experiencia única."
- After: "El café renovó su carta. Ahora todo el pan se hace en el local."
- Fix: end the sentence at the claim, or replace the tail with a fact.

**3. Contrast reveal ("no solo... sino también").** Also "no es X, es Y".
- Before: "No solo atendemos tu consulta, sino que también cuidamos tu sonrisa."
- After: "Atendemos tu consulta y te explicamos cada paso del tratamiento."
- Fix: state the second half directly, as a real fact.

**4. Rule of three.** Three parallel adjectives, clauses or benefits because three sounds complete.
- Before: "Rápido, simple y confiable."
- After: "Se instala en una tarde."
- Fix: keep one item, the one that is true and specific. One real triple per text at most.

**5. Synonym cycling.** Calling the same thing by a different name each time to avoid repeating a word.
- Before: "El local... el establecimiento... el espacio gastronómico... el lugar."
- After: "El local... el local... acá."
- Fix: repeat the plain word. Repetition reads as human, rotation reads as a thesaurus.

**6. Filler openers and connectors.** "Es importante destacar que", "cabe mencionar", "en el mundo actual", "hoy en día", "en conclusión", "sin lugar a dudas", "a lo largo del tiempo".
- Before: "Es importante destacar que el pedido se puede cambiar hasta el día anterior."
- After: "El pedido se puede cambiar hasta el día anterior."
- Fix: delete the filler and start at the point. Also cut greetings and scene-setting before the point.

**7. Hedging and vague attribution.** "Podría decirse que", "en cierto modo", "suele considerarse", "los expertos coinciden", "muchos estudios demuestran".
- Before: "Los expertos coinciden en que el cepillado frecuente podría ayudar."
- After: "Cepillate después de cada comida." (or name the real source)
- Fix: commit to what the source supports, name the source, or cut. One hedge only where the uncertainty is real.

**8. Generic upbeat endings.** Closing lines that promise a bright future or invite nothing in particular.
- Before: "El futuro es prometedor y juntos vamos a seguir creciendo."
- After: "Hacé tu pedido por WhatsApp."
- Fix: end on the last real thing, or on a concrete next step the brand actually wants.

**9. Title Case and shouting structure.** Every Word Capitalized In A Heading; headings that read like a slide deck.
- Before: "Nuestros Servicios Más Destacados"
- After: "Qué hacemos"
- Fix: sentence case, short, in plain words. Spanish capitalizes only the first word and proper nouns.

**10. Bold and symbol overuse.** Bold on random phrases, markdown symbols (`**`, `#`, `-`) left inside captions or emails, emoji or arrows as bullets, "Inline Header: sentence" lists.
- Fix: remove the bold, keep at most one emphasis if the channel supports it, turn forced lists into prose when the items are connected.

**11. Self-answered questions and colon reveals.** "¿El resultado? Más pedidos." "¿Sabés qué pasó?"
- Fix: state the result as a sentence. Keep a question only if it is real and the reader is meant to answer it.

**12. Staccato stacks and one-word lines.** Three or more very short sentences in a row, or a single word alone for drama. "Sin vueltas. Sin Excel. Simple."
- Fix: join them into one sentence that says the thing. Vary sentence length on purpose, with a short one only where it earns its place.

**13. Trailing pile-on.** A complete claim followed by comma-separated restatements.
- Before: "Abrimos los sábados, pensando en vos, para que tengas más tiempo, sin apuros."
- After: "Abrimos los sábados para que vengas sin apuro."
- Fix: stop at the complete claim.

**14. Servile or assistant tone.** "¡Excelente pregunta!", "Espero que esto te ayude", "No dudes en contactarnos", "Quedo a tu disposición para cualquier consulta".
- Fix: answer directly. One plain offer to help at most ("Si te falta algo, escribime").

**15. Engagement bait.** "¿Estás de acuerdo?", "Leelo de nuevo", "Contanos qué pensás en los comentarios", unless the brand really wants that answer.
- Fix: delete, or replace with a specific question the author wants answered.

**16. Calques from English.** "Hacer sentido" (make sense), "aplicar para un puesto" (apply for a job), "en el día de hoy" (as of today), "a nivel de", "estar excitado por" (be excited about).
- Fix: use the native phrase: "tener sentido", "postularse a", "hoy", "estar entusiasmado con".

**17. Abstract nouns for actions.** "La realización de la reserva", "la implementación de una solución".
- Fix: use the verb and a person: "Reservás", "armamos una solución".

## How to rewrite

1. Read the whole text and the voice file. Note the facts, numbers, names and links that must survive.
2. Mark the patterns above, from the most visible to the least.
3. Rewrite. Prefer plain verbs, concrete nouns and the specific detail already in the source. Let sentence length vary. Keep the author's real opinions and first person if the original has them; do not add new ones.
4. Re-read as the reader would. Check: facts and numbers unchanged, no dash punctuation, no emoji, one variety of Spanish, nothing invented.
5. If the source is too thin to rewrite without inventing (all filler, no facts), say so in the notes and return the shortest honest version.

## Output

1. The rewritten text, alone, ready to paste.
2. Then at most 5 lines of what changed (patterns removed, anything cut because it said nothing, anything you need the author to supply). No long analysis, no list of every edit.
