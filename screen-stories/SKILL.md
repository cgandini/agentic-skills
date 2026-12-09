---
name: screen-stories
description: Builds Instagram Story videos (1080x1920, 20-25 s) from REAL screen recordings of a public page or demo, composed in Hyperframes with big on-screen text, a brand frame, tap ripples, soft clicks and a music bed, delivered as MP4 + poster. Works for any brand that has a stories.json in $WEEKLY_SOCIAL_HOME/brands/<brand>/. Use when asked for an "Instagram story from a screen recording", stories from a demo/product/web recording, or a screen-recorded vertical clip for a brand; also "historia de Instagram con grabación de pantalla", "historias desde una demo". Mac only in v1.
---

# screen-stories

**Mac only in v1** (bash scripts, Homebrew-style tools). Windows and Linux are not supported yet.

Method: record the real source with headless Playwright (CDP screencast) -> crop and resample to a 30 fps clip -> compose in Hyperframes (brand theme from `stories.json`) -> render -> loudness-match and bake the poster -> contact-sheet QA. A new story is a small spec (`story.cjs` + `story.json`) in the week folder, not a new pipeline. "The owner" below means the person who runs the brand (you, or your client).

## Language

People read two languages: Rioplatense Spanish and English. Everything you say to the owner in chat, and every script message, is in the language of `config.language` in `$WEEKLY_SOCIAL_HOME/config.json` (`es*` = Spanish, anything else = English). Script messages live in `scripts/messages.json` (one entry per message, `es` and `en`); if the language cannot be read, scripts print both on one line ("castellano / English"). `language` in `stories.json` is a different thing: the language of the on-screen copy of that brand. `new-story.sh` picks the sample texts (`template/story.json` Spanish, `template/story.en.json` English) from it. `SOCIAL_OPS_HOME` still works as an alias of `WEEKLY_SOCIAL_HOME`.

## Configuration — what you change

| Key | File | What for | Example |
|---|---|---|---|
| `language` | `$WEEKLY_SOCIAL_HOME/config.json` | Language of messages to you (`es*` or `en`) | `"en"` |
| `tools.node_path` | `$WEEKLY_SOCIAL_HOME/config.json` | Folder `node_modules` where Playwright is installed (optional if it is installed globally) | `"~/project/node_modules"` |
| `tools.chrome_bin` | `config.json` | Headless browser to record with (optional; empty = Playwright's own Chromium) | `""` |
| `music.dir` | `config.json` | Folder with YOUR music (no music ships with the skill) | `"music/"` |
| `music.log` | `config.json` | CSV that records which track each story used | `"music/music-log.csv"` |
| `brand`, `language`, `status` | `$WEEKLY_SOCIAL_HOME/brands/<slug>/stories.json` | Brand slug, language of the on-screen copy, `ready` when the file is complete | `"example-brand"`, `"en-US"`, `"ready"` |
| `canvas`, `safe`, `duration` | `stories.json` | Video size and fps, px covered by the Stories UI, allowed length in seconds | `1080x1920`, `250/280`, `15-25` |
| `theme.bg`, `ink`, `accent`, `pill`, `frame` | `stories.json` | Colours and frame; `frame.to_bottom` (true/false) makes the frame bleed to the bottom edge | `"#F5F5F0"`, `"#1F2933"`, `"#2F6FED"` |
| `theme.fonts.title/body.file` | `stories.json` | Path to a font file you may use (woff2, woff, ttf, otf) | `"~/fonts/Inter-Bold.ttf"` |
| `theme.logo` / `theme.logo_text` | `stories.json` | Logo file (SVG/PNG) or text drawn as logo | `null`, `{ "text": "example-brand" }` |
| `labels`, `claims` | `stories.json` | Free/paid wording (or `null` for no plans) and how to verify a plan claim | `{ "free": "Free.", "paid": "PRO" }` |
| `audio.*` | `stories.json` | Music and click volume, target loudness | `0.35`, `0.5`, `-27` |
| `sources[]` | `stories.json` | Public page or test environment you record: `url`, `viewport`, `hide_selectors`, `saves_data`, `notes` | `"https://example.com/demo"` |
| `story.json`: `texts`, `music`, `camera`, `footnote` | `<week>/pieces/<brand>/_stories/<key>/` | The copy on screen, which track from `music.dir`, optional camera and footnote | see `references/composition.md` |

Nothing else in this skill names a person, brand, path or account; if you find one, it is a bug.

## First run

Do this when `$WEEKLY_SOCIAL_HOME/brands/<slug>/stories.json` is missing, or a value still says COMPLETAR / FILL IN. Ask at most 8 questions, in the language of `config.language` in `$WEEKLY_SOCIAL_HOME/config.json` (Rioplatense Spanish with voseo if it starts with "es", English otherwise; if it is missing, Spanish), and fill the file yourself from the answers:
1. What is the brand slug and the language of the on-screen copy?
2. Which public page or test environment do we record (URL)? Does it save data when you type in it?
3. Where is the font file (title and body)? Is its licence OK for this use?
4. Colours: background, text, accent (hex)? Logo file, or text as logo?
5. Does the brand sell paid plans that must be labelled on screen (`labels`)? How do we verify a plan claim?
6. Which folder holds your music (`music.dir`)? Do you have the right to use it?
7. Where is Playwright installed (`tools.node_path`)? Leave empty if it is installed globally.
8. Should the frame bleed to the bottom (`theme.frame.to_bottom`)?

Then:
1. `cp <skill>/stories.example.json $WEEKLY_SOCIAL_HOME/brands/<slug>/stories.json` and edit it (set `status` to `ready` at the end).
2. Run `<skill>/scripts/setup.sh` once. It downloads GSAP from npm into `scripts/template/` (not shipped here; it is free to use under the GSAP Standard License, https://gsap.com/standard-license).
3. If `weekly-social` is installed, run `node <weekly-social>/scripts/doctor.mjs`; otherwise check by hand that no value in `stories.json` still says COMPLETAR / FILL IN (`grep -c 'FILL IN' stories.json` must print 0).
4. Build one test story with the commands below to confirm the whole chain works.

## Requirements
Mac, Python 3 (with Pillow for `sheet.py`: `pip3 install pillow`), Node.js + npm, ffmpeg (`brew install ffmpeg`), Playwright (`npm i playwright && npx playwright install chromium`), and Hyperframes, which runs through `npx -y hyperframes@0.10.25` (Apache-2.0, nothing to install by hand; the version is pinned in `scripts/render.sh`).

## When to use
Any brand story built from a real screen (demo editor, public web page, product UI). Not for reels made from templates, not for static posts, not for voice-over.

## Files
- Workspace config: `$WEEKLY_SOCIAL_HOME/config.json`. Brand config: `$WEEKLY_SOCIAL_HOME/brands/<brand>/stories.json` (schema: `references/brand-config.md`; example: `stories.example.json`). If `status` is not `ready`, stop and ask the owner for what it says.
- Story spec and outputs: `$WEEKLY_SOCIAL_HOME/weeks/<YYYY-Www>/pieces/<brand>/_stories/<key>/` (`story.cjs`, `story.json`, then `captures/`, `build/`, `out/`).
- References: `brand-config.md`, `recording.md` (writing story.cjs), `composition.md` (texts, timing, safe zones, pills, poster), `audio.md` (your music, rotation, levels, loudness).

## Hard rules (owner + weekly-social safety)
1. Real screens only. Record the real product/demo; never invent or mock UI. Test data that could be mistaken for real customers is labelled as test data.
2. Sources are public pages needing no login, or a test environment the owner names. Never log in to a production account, never create accounts, never click publish/upload/pay/delete/share/reset/submit. Never use a browser you are logged in with: headless Playwright with a fresh cookie-less context only (record.cjs does this).
3. Never touch the owner's local servers or any `.env` / secrets file.
4. Hiding demo chrome is allowed only for the banners/notices in the source's `hide_selectors`; never restyle the product.
5. A free/paid label on screen only after the claim is verified per the brand's `claims` field; paid options visible on screen get the paid pill. No comparative claims ("more than any competitor") unless verified and approved; never name competitors on screen.
6. Pace: something changes on screen every 2-3 s; default 20-25 s; hook settled by 2.5 s; text inside the safe zones; reading floor about 0.3 s per word and at least 1.2 s per sentence.
7. Music: only tracks you have the right to use, from `music.dir`; follow the rotation and log in `references/audio.md`. No voice by default; voice is the owner's decision per series.
8. Delivery: stories are scheduled through Postiz as `weekly-social` describes (MP4 + poster). Only a story that needs an interactive sticker (link, poll) is posted by hand from the phone. Approval stays with the owner (weekly-social gate 2): this skill never marks anything approved.
9. `saves_data` "unknown" or true on a source: do not type or change anything persistent; navigate, scroll and hover only (see `references/recording.md`).

## Commands (reproduce a story from a clean `out/`)
```bash
S=<skill folder>/scripts                      # where this skill is installed
export WEEKLY_SOCIAL_HOME=<your workspace>       # the folder with config.json and brands/
. $S/env.sh                                   # NODE_PATH (Playwright) + CHROME_BIN (optional); source it in EVERY shell call
$S/new-story.sh <brand> <week> <key>          # scaffold story.cjs + story.json (skip if they exist); then edit them
node $S/record.cjs  <brand> <week> <key>      # captures/frames + frames.json (about 1.3x the clip length; run once, never two at a time)
python3 $S/clip.py  <brand> <week> <key>      # captures/clip.mp4 + taps.json (taps, paid windows)
$S/render.sh        <brand> <week> <key> delivery   # build.py + hyperframes render under ${TMPDIR:-/tmp}/screen-stories-render.lock -> out/<key>.raw.mp4
$S/finish.sh        <brand> <week> <key>      # loudness match, poster in frame 0 -> out/<key>.mp4 + out/<key>-poster.jpg, music-log row (status pilot)
python3 $S/sheet.py <brand> <week> <key>      # out/<key>-sheet.png, safe-zone lines in red
```
Every script also accepts the story folder path instead of `<brand> <week> <key>`. `render.sh` can take minutes: run it in the background and wait for the notification. Stale lock after a crash: see the header of `render.sh`.

## Own QA before showing the owner
1. `ffprobe`: 1080x1920, 30 fps, H.264 + AAC, duration 20-25 s (or the brand's range).
2. `ffmpeg ... volumedetect`: mean_volume within +-1 dB of `audio.target_mean_volume_db`.
3. Read the contact sheet: real screens, exact texts, nothing stretched, text between the red lines, paid pill exactly while a paid option is visible.
4. Open one full-size frame (poster) and check sharpness.
Then deliver MP4 + poster + the sheet path; remind the owner that the music licence is theirs to check; never write "approved".
