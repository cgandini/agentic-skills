# What you change

No skill ships with anyone's names, accounts, paths or prices. Everything that is yours lives in three places, and never inside the skill.

The source of truth is each skill's `SKILL.md`: it has a "Configuration" table (what you change) with each key, the file it goes in, what it is for and an example. If this page and that table disagree, the table wins. The values you have to fill in say `COMPLETAR / FILL IN`. If you see a personal name, a path or someone else's account inside a skill, that is a mistake: let me know.

## Place 1: secrets

File `~/.config/weekly-social/postiz.env`, outside your workspace folder.

| Variable | What for |
|---|---|
| `POSTIZ_API_URL` | Address of your Postiz API |
| `POSTIZ_API_KEY` | Your API key |

## Place 2: `config.json` in your workspace folder (`$WEEKLY_SOCIAL_HOME`)

| Key | What for | Example |
|---|---|---|
| `owner_name` | How the reports refer to you | "Juan" |
| `language` | Language of the reports, the chat and the templates. If it starts with "es" the skill uses Spanish; otherwise English; if missing, Spanish | "es-AR", "en" |
| `timezone` | Time zone of the publishing times | "America/Argentina/Buenos_Aires" |
| `brands` | List of active brands. The example holds a `COMPLETAR / FILL IN`: replace it with your brand's slug, the same as its folder in `brands/` | ["my-brand"] |
| `shared_dir` | Folder shared by several brands, if you have more than one | "../shared" |
| `music.dir` | Folder with your music | "music/" |
| `music.log` | Log of which track you used | "music/music-log.csv" |
| `models.design`, `models.production`, `models.research`, `models.audit` | Which model each kind of agent uses | "opus", "sonnet", "sonnet", "opus" |
| `effort.design` | Effort level for design | "high" |
| `tools.node_path` | Where Playwright is. Leave it `null` if you installed it globally (`npm install -g playwright`) | null, or a path |
| `tools.chrome_bin` | Windowless browser used to record | a path |
| `postiz.calls_per_hour`, `postiz.reads_per_day` | Caps on Postiz calls | 30, 25 |
| `browser.lock_file`, `browser.lock_minutes` | Turn-taking on the browser shared between tasks | "outreach/.browser-lock", 60 |

## Place 3: each brand's folder, `brands/<slug>/`

| File | Who uses it | What it holds |
|---|---|---|
| `brand.json` | `weekly-social` and the others | `slug`, `name`, `status`, `language`, `register`, `emoji_policy`, `hashtags`, `cadence` (posts and stories per week, days, hours, reserved slots), `channels.<network>` (handle, Postiz integration id, status: `planned`, `pending` or `connected`, and `handle_check`), `reel`, `feed.cover_keep_clear` (corners covered by the Instagram grid, in px), `design_system`, `forbidden`, `forbidden_terms`, `cta`, `media_host` |
| `stories.json` | `screen-stories` | Fonts, colors and format of your stories. Details in `screen-stories/references/brand-config.md` |
| `outreach.json` | `daily-outreach` | Per network: account, daily cap, browser, and `send_mode` ("manual" by default, or "browser"); waits between messages, minimum followers, rules file, maximum batches per day |
| `meeting.json` | `weekly-meeting` | The brand's bible and voice, the week folder, whether there is a blog, meeting blocks (blog, social, ads, funding, web), agents, session title |
| `voice.md` and `pillars.md` | `weekly-social`, `weekly-meeting`, `human-text` | Your voice and your topics, in your own words |

## How to fill it in

1. Copy the skill's `*.example.json` to its place without the word `example`.
2. Replace each `<COMPLETAR / FILL IN: ...>` with your value. The text after the colon says what goes there. In the `.md` templates the marker uses square brackets: `[COMPLETAR / FILL IN: ...]`.
3. Run `node <weekly-social folder>/scripts/doctor.mjs`. If something is missing, it tells you what and where.

JSON does not allow comments, which is why each key's explanation lives in the `SKILL.md` table and on this page.

## About `daily-outreach`

By default `daily-outreach` builds the list and you send each message by hand (`send_mode: "manual"`). There is a `"browser"` mode that sends from the browser, but each network has its own terms of use and may forbid automation. Read each network's terms before turning it on. It is your account and your decision.

This guide is also available in Spanish: [`docs/es/configuration.md`](../es/configuration.md).
