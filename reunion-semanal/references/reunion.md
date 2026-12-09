# The meeting, step by step

The owner is present. The team proposes and does; the owner chooses between proposals and gives the yes. Talk to the owner in `config.language`, plainly, with jargon defined the first time.

Paths: `$SOCIAL_OPS_HOME` is the working folder. The brand folder is `$SOCIAL_OPS_HOME/brands/<slug>/` (it holds `reunion.json`, `brand.json`, `voice.md`, `pillars.md`, `learnings.md` and `HOY.md`). `<week_dir>` is `reunion.week_dir` with `{semana}` replaced by `date +%G-W%V` and `{slug}` by the slug. The social pieces live in the `social-ops` week folder of the week they publish in, which is usually the next one.

If a `CLAUDE.md` (or the equivalent project instructions file) sits in the working folder or the brand folder, read it first: its rules win over this file.

## 1. Read and set up

1. Resolve the brand: the argument (`/reunion-semanal <slug>`), else the only entry in `config.brands`, else ask once.
2. `SOCIAL_OPS_HOME` must be set. Load `config.json`, `brand.json` and `reunion.json`. If `reunion.json` is missing or any value holds a `COMPLETAR:` placeholder, run "First run" in `SKILL.md` and come back.
3. Read `bible`, `voice`, `pillars` and `learnings.md`. If any of `reunion.json`, bible, voice or pillars is missing, stop and say which. Nothing about the brand is said unless the bible supports it.
4. **Session title.** Build it from `session_title` (`{marca}` = `brand.name`, `{semana}` = the ISO week). If the app has a tool to set the session title, use it now: daily notices during the week find this session by that title, and it stays the brand's session for the whole week. If there is no such tool, continue.
5. **What the research left.** Before the meeting, the research run (`references/investigacion.md`) leaves in `<week_dir>`: `investigacion.md`, `numeros.md`, `propuestas.md`, `agenda.md`, plus `inventario-blog.md` if `has_blog` and `financiacion.md` if `"financiacion"` is in `blocks`. If something is missing, say it in one line and continue with what there is. Do not redo the whole research inside the meeting; if nothing at all exists, run `references/investigacion.md` first with `agents.research` and tell the owner how long it will take.
6. **Extra steps.** If `extra_steps_file` is set, read it now. Its headings name the step each part attaches to (`## Repaso`, `## Propuestas`, `## Producción`, `## Revisión`, `## Programar`, `## Cierre`); a part without a matching heading runs in the review. Those steps follow every rule in `SKILL.md`: an extra step never sends, publishes or spends without the owner's yes in the chat. Brand-specific checks, such as app store status or a product admin panel, belong there, not here.

## 2. Review (about five minutes)

At most 8 lines:
- How last week went, with numbers and their source (`numeros.md`). "No data" is never zero.
- What is urgent: deadlines in 7 days or less, dates from the previous `agenda.md` plan.
- Progress against the goals in the bible.
- What `propuestas.md` brings, in one line per block.

Then ask if the owner wants to add a topic.

**Numbers read in the shared browser (optional).** If some figures only exist inside an app where the owner is signed in (for example, Instagram insights, because Postiz may not return them), read them in the shared browser, following the browser rule in `SKILL.md`: take the lock, only read, leave the account that was open as you found it, release the lock. If the open account is not the one you need, do not switch and do not sign in: ask the owner, or write "sin datos" with the reason.

## 3. Proposals and critic

Launch the critic now, in the background, with `agents.critic` on `config.models.audit`: give it `propuestas.md`, `investigacion.md`, `numeros.md`, `learnings.md` and the bible. One round: for each proposal, the strongest reason it will not work, with evidence. If a critique sinks a proposal, replace it with the next option and say why.

Proposal headlines and texts pass `texto-humano` (if installed) with `voice.md` before the owner sees them.

Show the owner, numbered, one decision per block, only for the blocks in `reunion.blocks`, 2 or 3 options each with the recommendation first:

1. **blog** (only if `has_blog`): the article of the week.
2. **redes**: for each active channel in `brand.channels`, `cadence.posts_per_week` feed pieces (reels or carousels) and `cadence.stories_per_week` stories for next week, Monday to Sunday, plus any empty day left this week. Each piece: day, network and account, format, one-line idea, and what material it uses. Check the `social-ops` week folders so nothing repeats.
3. **pauta**: which post from last week to promote, why (numbers), and a suggested amount. The owner sets it up and pays; nobody on the team spends.
4. **financiacion**: which application (grant, program, call) to work on this week.
5. **web**: 1 to 3 concrete improvements to the brand's site.

Never ask the owner to invent topics.

## 4. Wait for the yes

Wait for the answers. Only a clear yes in the chat approves, and only what was shown. Record each decision in `<week_dir>/decisions.md` (`templates/decisions.md`) with the owner's words quoted. For the social piece list, the yes is the `social-ops` scope gate (gate 1) for this brand: record it in that week's `scope.md` as `social-ops` describes, so its pipeline does not ask again.

## 5. Production

Every production brief carries: the bible, `voice.md`, the brand's production notes if it has them, the rules in `SKILL.md`, the delivery path, and the instruction to pass owner-voice text through `texto-humano` when installed.

Launch in the order of `reunion.blocks`, in the background, at most what the machine and the caps allow:

- **blog**: the article as a draft in `<week_dir>/blog/<slug>.md`, with markers where captures go (`agents.production`). Then the captures and videos for the article, by a design agent on `config.models.design` at `config.effort.design`. Publishing the article is a separate yes.
- **financiacion**: the chosen application as a draft in `<week_dir>/financiacion/`. Nobody submits it.
- **web**: a design agent on `config.models.design` works on its own branch in its own copy of the site repository, never in the owner's working folder, with tests, and leaves the change ready for the owner to see. Push, merge and deploy only with the owner's yes in the chat. Anything that needs signing into an account (search console, provider dashboards) goes to `HOY.md` for the owner. Large product changes go as a written request to whoever builds the product.
- **pauta**: nothing to produce; the decision and amount go to `HOY.md` for the owner to set up.
- **redes**: only once the article and its media exist (if `has_blog`). Social is fed by the article, its images, captures and videos; without a blog, by the research and what the brand did that week. Never produce social before or alongside the week's article. Follow `social-ops` stages 3 to 5 (write, produce, QA) in its week folder, with the brand's design system and templates, by a design agent on `config.models.design` at `config.effort.design`. Stories follow `story-videos` if installed. Do not invent formats: use what `social-ops` and the brand's production notes say.

Before the review, the feed has to fit: build a mockup of the grid with the new covers next to the latest published ones, and fix anything that clashes before the owner sees it.

## 6. Owner review

Show all the pieces together on the `social-ops` review page (stage 6). The owner approves, corrects or discards each one. `approved` is set only from the owner's words in the chat, with `social-ops`'s approve step, and the words are recorded. A piece edited after its yes needs a new yes. What the owner cannot review today stays waiting; this same session schedules it during the week when the owner approves it.

## 7. Schedule

Schedule in Postiz only what was approved, with `social-ops` stage 7: draft first, then schedule, no retries.

- **Caps.** Count calls before starting. A full week of pieces can need more calls than `config.postiz.calls_per_hour` allows in one hour, and the cap is shared by every session and brand. Work in batches: all drafts first. If Postiz stops you (rate-limit error), write what is left in `HOY.md` and continue after the limit, in this session, when the owner asks or a daily notice arrives (`references/durante-la-semana.md`). Never create a scheduled task to schedule posts, and never retry on the spot.
- **Changing a piece already scheduled.** Cancel it with `social-ops` (preview the plan first), keep the old version in a cancelled folder beside the piece, redo it, run QA, and get a new yes in the chat. A cancelled piece is never sent again: the new one starts with an empty Postiz state and goes through the approve step again.
- Stories go through Postiz too when the brand's setup allows it. Only stories that need something Postiz cannot do (link stickers, polls) are uploaded by hand by the owner.

## 8. Close

1. **Plan of the week** at the end of `<week_dir>/agenda.md`, under `## Plan de la semana`: what was not finished today, by role, each with an owner. This session keeps working from it during the week.
2. **`HOY.md`** in the brand folder (`templates/HOY.md` if it does not exist): what is left and what waits on the owner, under "Urgente" and "Necesita tu OK".
3. **Commit** only if `reunion.commit_at_close` is true: a local commit in the repository that holds `$SOCIAL_OPS_HOME`, adding explicit paths (the week folder, the brand files touched this meeting), never `add -A`, never push. Message: `<slug>: reunión <semana>`. Videos and large media stay out of git if the repository ignores them.
4. Final message to the owner in three lines: what was decided, what was produced and scheduled, what waits on them.
