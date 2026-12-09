# Production (stage 4)

**Goal:** turn the written copy of one piece into finished media (reel, carousel, static or LinkedIn PDF), on the design system of the piece's brand, ready for QA (stage 5).
**Inputs:** the piece's `piece.json` and the writer's slide or scene text, `brand.json` (`slug`, `name`, `language`, `register`, `emoji_policy`, `reel`, `design_system`, `forbidden`, `open_items`), the brand's `voice.md`, and the design-system files that `design_system` points to.
**Output:** the final files in the piece folder, listed in `piece.json` `media`. Nothing else in `piece.json` changes.

**Tools.** Static posts, carousels and LinkedIn PDFs need only Node, Playwright (section 6 has the install step), `ffprobe` (ships with ffmpeg), `pdfinfo` and `pdftoppm` (poppler) and `jq`. Reels also need Hyperframes (`npx -y hyperframes@0.10.25`; the first run downloads it, so it needs network) and ffmpeg. For reels with music, install `brag` (optional): without it, produce statics, carousels and PDFs, or build the reel straight with Hyperframes following 2.5 to 2.10 and skip the brag-specific steps. Music comes from the folder you set in `config.music.dir`.

## 0. Rules for every format

1. **The brand is the piece's brand, never the current directory.** Tokens, fonts and logos come only from `brand.json` `design_system`. Do not infer colors or fonts from any project CSS, and do not borrow another brand's look. `brand.json` overrides every default in this file.
2. **Preconditions. If one fails, stop and report; do not produce.**
   - `piece.json` has `format`, `channels` and a non-empty `copy` for each channel, and the per-slide or per-scene text exists (`writing.md`: in `copy` or in `copy-notes.md`). Production does not write new copy.
   - `design_system.path` and `design_system.tokens` are non-empty and the files exist. If `design_system` is empty or has no `social_templates` where the format needs one (carousel, static, LinkedIn PDF), report it as an open item. Never produce off-brand media to fill the gap.
   - For a reel: `reel.width`, `reel.height`, `reel.min_seconds`, `reel.max_seconds` are all set.
3. **Read `forbidden` and `emoji_policy` from `brand.json`; never hardcode them here.** Treat each `forbidden` entry as a rule. Plain words or phrases get searched in every source file of the media (see 0.5). Prose rules ("no X in Y") are applied by reading and are recorded in the production log. `emoji_policy: none` means no emoji in any on-screen text.
4. **No text inside AI-generated images or video. Ever.** Text, badges, prices, buttons, logos and UI are HTML/CSS on top. `gpt-image-2` is used only for backgrounds (section 7). Look at every generated image; if any letter, number or mock UI appears, regenerate it.
5. **Check sources before rendering.** From the folder that holds the HTML (the `composition/` folder of a reel, or `$PIECE/_work/` for slides):
   ```bash
   jq -r '.forbidden[]' "$BRAND/brand.json" | while IFS= read -r term; do grep -rniF --include='*.html' -- "$term" . && echo "HIT: $term"; done
   ```
   Any `HIT` is fixed (or reported, if the offending text came from approved copy) before the render.
6. **On-screen text must be traceable.** Every sentence, number, price or name on screen is in the approved copy, in `real_fact`, or is a neutral label (slide counter, section tag) in the brand's language and register. For `risk_tier: A`, every figure on screen appears verbatim in `real_fact` or its named source. If the piece shows a third party's name, page or content, any disclaimer the copy or `real_fact` calls for is on screen for the whole scene or slide, verbatim.
7. **Logos are the files in `design_system.logos`.** Place them; do not redraw or recolor them. Fonts are the files or families in `design_system.fonts`: load them with `@font-face` from local files (copy them into the work folder). A named family without an `@font-face` falls back silently and Hyperframes lint fires `font_family_without_font_face`.
8. **Tokens are transcribed, not paraphrased.** Read the tokens file at `design_system.tokens`, copy the values into `:root` CSS variables with exact hex and sizes. If the tokens define themes (for example `color.themes`), use the brand's default theme from `voice.md` or the design-system README; if none is stated, use the first listed and record it in the production log.
9. **Contrast and legibility.** Text over any photo, video or gradient gets a scrim or a solid surface behind it (WCAG AA, 4.5:1 for body text). Mobile minimums for text the viewer must read: headline 64 px or more, supporting line 26 px or more, text inside cards 30 px or more, mono tags and labels 20 px or more. Margins for text and logos: 80 px or more from the left and right edges, 150 px or more from the top and 90 px or more from the bottom of a reel, 80 px or more all round on carousels, statics and PDF pages. These are working defaults; a brand pack may override them.
10. **One production at a time, draft first.** Heavy renders (Hyperframes) run one piece at a time on the whole machine. Never start a second render while one is running. Every reel gets a `--quality draft` render and a visual check before the final render. Slides render in one Playwright browser at a time.
11. **Where files go.** Final deliverables sit at the top of the piece folder (`$PIECE`). Everything else (briefs, compositions, intermediate PNGs, backgrounds, prompts, drafts, the production log) goes under `$PIECE/_work/`. `media` lists only the final upload files, in posting order, as paths relative to `$PIECE`.
    ```
    PIECE=<WEEKLY_SOCIAL_HOME>/weeks/<YYYY-Www>/pieces/<brand>/<piece-id>
    BRAND=<WEEKLY_SOCIAL_HOME>/brands/<slug>
    ```
    `WEEKLY_SOCIAL_HOME` is your workspace folder, the one that holds `config.json` and `brands/` (required; there is no default).
12. **Production never touches status.** It leaves `status: draft` and never writes `qa-failed` or `qa-passed`; only `qa.mjs` (stage 5) moves a piece to `qa-*`. After producing, set only `media`:
    ```bash
    jq '.media = ["reel.mp4"]' "$PIECE/piece.json" > "$PIECE/piece.json.tmp" && mv "$PIECE/piece.json.tmp" "$PIECE/piece.json"
    ```
13. **Production log.** Write `$PIECE/_work/production-log.md` (10 lines at most): format, canvas, theme used, audio choice and why, background sources, `forbidden` result, checks run with results, anything that deviated from this file. QA and the owner read it.
14. **Read-only on sources.** Never edit `brag`, the design-system folders or any other source folder you did not create for this workflow. Copy what is needed into `_work/`.

## 1. Format to procedure

| `piece.json` `format` | Procedure | Final file(s) in `media` |
|---|---|---|
| `reel` | section 2 (brag with overrides, Hyperframes) | `reel.mp4` |
| `carousel` | section 3 (HTML template, Playwright PNG at 2x) | `slide-01.png` ... `slide-NN.png` |
| `static` | section 4 (same as a carousel with one slide) | `static.png` |
| `linkedin-pdf` | section 5 (PNG at 2x, wrapper, PDF) | `carousel.pdf` |
| `linkedin-text` | no media. Set `media: []`. Write the production log line "no media". | none |

## 2. Reel: `brag` with overrides (optional dependency)

This section needs the `brag` skill (para reels con música instalá `brag`; it is optional and nothing else in this skill depends on it). Stock `brag` makes one 15 to 25 second launch video of the current project, in landscape, vertical or square, with an identity inferred from the project CSS. A reel for this workflow differs on purpose. Do not edit `brag`; apply every override below through (a) the working directory, (b) `composition-brief.md` and (c) the plain-language direction.

### 2.1 What is overridden

| Stock `brag` | Override | Where it comes from |
|---|---|---|
| Reads the current project (Step 1 scan, 9-question rubric from code) | There is no app project. Source is the piece and the brand pack. Answer the 9 questions from them (2.3) | `piece.json`, `brand.json`, `voice.md` |
| `--format landscape\|vertical\|square` (1920x1080, 1080x1920, 1080x1080) | Custom canvas `reel.width` x `reel.height` (default 1080x1350, 4:5). Do not pass `--format` | `brand.json` `reel` |
| 15 to 25 s, gates in Step 2 and Step 3 self-review, creative law "Short" | `reel.min_seconds` to `reel.max_seconds` (default 30 to 60 s) | `brand.json` `reel` |
| Identity inferred from the project's CSS and fonts (Step 1, "Visual identity") | Tokens, fonts and logos from the brand's design system, written into the brief's "Visual Identity" | `brand.json` `design_system` |
| Writes to `brag-output/` of the current project | Working directory is `$PIECE/_work/run-NN/`; output stays inside it; the final file is copied to `$PIECE/reel.mp4` | 2.2 |
| Opus 5.5 is dispatched to `brag-slim`, which has no composition brief | Always run the full workflow: put `--full` in the invocation | 2.4 |
| Preview and wait for the user before rendering | No per-piece human preview. Render a draft, check it yourself, render the final. The human gate is stage 6 | 2.7 |
| Music and SFX picked per project | Decision made once per piece in the brief's "Audio" section, from `voice.md` (2.6) | brief |
| `share-copy.txt` written at the end | Not produced. The caption is `piece.json` `copy` | `piece.json` |
| Voice-over | Off. Never pass `--voice` | |

Kept from stock `brag` without change: the reading-time floor (short label about 0.8 s settled, sentence about 0.3 s per word and at least 1.2 s, fast in then hold), "show the thing", "no generic SaaS language", "the hook is everything" (first 2 seconds), the Hyperframes domain skills, `hyperframes check` as the single pre-render gate, the poster baked as frame 0.

### 2.2 Prepare the run

```bash
RUN=$PIECE/_work/run-01          # run-02 for a redo; never reuse a run folder
mkdir -p "$RUN" "$PIECE/_work/inputs"
cd "$RUN"                        # brag reads and writes relative to this directory
```
- `brag` writes `brag-output/` in the current directory, so it ends up at `$RUN/brag-output/`. A redo uses a new `run-NN`, so the "timestamp if `brag-output/` exists" rule never fires.
- Put everything the video needs in `$PIECE/_work/inputs/`: screen captures, product photos, logos copied from `design_system.logos`, font files copied from `design_system.fonts`. Visual sources, in this order: (1) real captures of the product or work, and photos and assets from the brand's design system; (2) UI rebuilt in HTML from the design-system components; (3) `gpt-image-2` stills as backgrounds (section 7), with a slow push or pan; (4) AI-generated video clips only if the owner already placed them in `_work/inputs/`. Production does not wait for clips to be made. If the idea cannot be shown with 1 to 3, report it.
- Hyperframes needs everything inside the composition folder with relative paths. Copy the files you use into `composition/assets/` (`fonts/`, `img/`, `video/`, `music/`, `sfx/`). Absolute paths silently fail in the renderer.

### 2.3 Answer brag's Step 1 rubric from the piece (gate)

| Rubric question | Answer from |
|---|---|
| 1 What is it | what the piece is about, from `real_fact` and `copy` |
| 2 Strongest claim | the hook line chosen in `copy-notes.md`, verbatim |
| 3 Visual hook | the brand's own visual: a token moment, a component, a product capture |
| 4 What to show | the files in `_work/inputs/` |
| 5 Shortest satisfying video | at least `reel.min_seconds`. If the copy cannot fill the minimum without filler, do not stretch: report it |
| 6 Tone | `voice.md` and `brand.json` `register`; map to the nearest brag preset for pacing only (`polished`, `default`, `app-store`, `deadpan`, ...) and keep the brand's own direction in the plan |
| 7 Audio | decided in 2.6 |
| 8 Share caption | `piece.json` `copy`. Do not write a new one |
| 9 User flow | `real_fact` and the shot list in the writer's script. If there is no flow, write "none" and use question 3 |

Never carry secrets, tokens, internal URLs, real customer names or personal data into the plan, the brief or the video (brag Step 1 rule). Customer material needs the permission recorded in `real_fact`.

### 2.4 Invocation

Load the `brag` skill (Skill tool, skill `brag`) with these args, or, if following its `SKILL.md` by hand, treat the same text as the user's direction. Fill every `<...>` from the files named above.

```
--full
Use the full brag workflow, not brag-slim.
There is no app project in this directory; do not scan it. The source material is the piece
and the brand pack listed in composition-brief.md. Files to use are in <PIECE>/_work/inputs/.
Canvas: <W>x<H> at 30 fps. This is a custom size; the stock --format presets do not apply.
Duration: <N> seconds (allowed range <min> to <max>). This replaces the 15-25 s rule everywhere
in brag, including the Step 2 and Step 3 gates.
Visual identity: only the tokens, fonts and logos in the Visual Identity section of the brief.
Do not infer colors or fonts from any CSS.
Language: <language>, register <register>. Emoji policy: <emoji_policy>. Forbidden: <each forbidden entry>.
On-screen text: only the lines under "Copy that must appear verbatim" plus neutral labels.
Audio: <the decision from 2.6>.
No voice-over. Write all output to <RUN>/brag-output/ and nowhere else.
Do not start a preview server; a draft render is checked before the final.
```

### 2.5 Composition brief: the exact fields

Write `$RUN/brag-output/composition-brief.md` with brag's own headings (from `references/step-3-compose.md`), filled like this. Fields not listed keep brag's stock text.

| Brief field | Value |
|---|---|
| Title line | `Hyperframes Composition Brief: <piece-id> (<brand name>)` |
| Objective | one sentence: what the piece shows and the `goal` it serves (`piece.json`) |
| Output: Composition directory | `$RUN/brag-output/composition/` |
| Output: Rendered video | `$RUN/brag-output/brag.mp4` |
| Output: Format | `custom <W>x<H> (<aspect>)` from `brand.json` `reel`. State "stock format presets do not apply" |
| Output: Duration | `<N>` seconds, inside `reel.min_seconds` to `reel.max_seconds` |
| Source Material: Project root | `$PIECE` (not an app project; Step 1 scan skipped) |
| Source Material: Primary files read | `piece.json`, `copy-notes.md`, `brand.json`, `voice.md`, `<design_system.tokens>`, the files in `_work/inputs/` |
| Source Material: Product name | the thing the piece is about (`real_fact`), else `brand.json` `name` |
| Source Material: Tagline / strongest claim | the approved hook, verbatim |
| Source Material: Key UI or visual moment | the capture or component named in the shot list |
| Source Material: Copy that must appear verbatim | every on-screen line from the script, in order, plus any required disclaimer. Nothing outside this list appears on screen, except neutral labels |
| Creative Direction: Tone preset / direction / interpretation | per rubric 6 |
| Creative Direction: Avoid | stock list, plus each `forbidden` entry, plus "text inside generated imagery", plus "any color or font outside the Visual Identity section" |
| Visual Identity: Background, Text, Accent | exact values from the tokens file (with the theme used) |
| Visual Identity: Display font, Body font | family names exactly as in `design_system.fonts`, with the local file path under `composition/assets/fonts/` |
| Visual Identity: Logo | file in `design_system.logos` and where it appears (last scene, and footer if the design system uses one) |
| Visual Identity: Visual references | design-system components to rebuild, and the path of the README or components folder |
| Storyboard | scene list with durations that sum to `<N>`; each scene meets the reading floor (2.7) |
| Audio | 2.6 |
| Hyperframes Instructions | stock text, plus: "Canvas is `data-width="<W>" data-height="<H>"` on the root and in `hyperframes.json`; do not use `--resolution` or an `init --resolution` preset (none is 4:5). Load every font with `@font-face` from `assets/fonts/`. No external image or font requests. Closing line holds at least 2 s." |

Also copy the brand's own design spec into the composition folder only if the design system already has one named `frame.md`, `design.md` or `DESIGN.md` (Hyperframes resolves those in that order and treats the first as brand truth). Do not write one from scratch.

### 2.6 Audio decision (where music and SFX are chosen)

The decision is made in the brief's `Audio` section and repeated in the invocation. It is made by the production agent, per piece, from the brand pack; there is no audio field in `brand.json`.
- Read `voice.md` (register and "never" list). If it says anything about sound (no music, calm, no sound effects), that wins. Use `--no-music` or `--no-sfx` semantics in the brief ("Music: none, intentional silence").
- Otherwise brag's default posture applies: one music bed plus a few sparse SFX that match real motion (see `brag`'s own `references/audio.md`). Choose restraint for sober brands, more rhythm for playful ones.
- Starting levels: music volume 0.3, SFX 0.4 to 0.55.
- **Music comes only from `config.music.dir`**, your own folder of tracks whose license lets you publish them. If the folder is empty or unset, the reel goes out in intentional silence, or you stop and ask the owner for a track. Never take music from anywhere else. Pick a track at least as long as the reel, then trim to the exact duration with a fade in and out and use the trimmed file:
  ```bash
  ffmpeg -y -i "<config.music.dir>/<track>.mp3" \
    -t <N> -af "afade=t=in:st=0:d=0.5,afade=t=out:st=<N-4>:d=4" -c:a libmp3lame -q:a 2 "$RUN/brag-output/composition/assets/music/music-<N>.mp3"
  ```
- Do not reuse the same track as the brand's previous reel this week when another fits.
- The production log records the track, the volume and why. The owner can veto it at review.
- Rotate tracks. Before picking one, read `config.music.log` (a CSV shared by all brands, if you have more than one) and add the new row. Two reels in a row of a brand never share a track, and neither do two reels of any brand on the same day, when the library allows it. Vary the start point when a track repeats. To change the track of a finished reel, replace the audio with ffmpeg and copy the video stream.
- Record the source and license of each track in the music log. Production does not decide licensing: the owner does, before publishing.

### 2.7 Storyboard and timing

- Total = the brief's `<N>`. Scene count = roughly `N / 6.5`. Scene length comes from the reading budget, not from a fixed number: about 0.3 s per word of text the viewer must read, at least 1.2 s per sentence, plus about 0.5 s in and 0.4 s out. Keep each scene between 5 s and 9 s and about 20 words of reading text or less. Never speed a scene up to fit more text; cut text or split the scene.
- Scene 1 shows the hook fully settled by about 2.5 s. The poster is taken from that settled frame.
- A sequence of text lines is revealed fast and then held, not one line per beat.
- Keep text and logos inside the margins in rule 0.9.

### 2.8 How 4:5 is set in Hyperframes (verified)

The canvas is whatever the root element says. In `index.html`:
```html
<meta name="viewport" content="width=1080, height=1350" />
...
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1350" data-duration="<N>">
```
and, matching it, `composition/hyperframes.json`: `{"width":1080,"height":1350,"fps":30,"duration":<N>}`. `data-width` and `data-height` are read once at compile time (`hyperframes-core/references/data-attributes.md`: "Pixel frame size"), so set them before the first render. Do not pass `--resolution`: its presets are landscape, portrait (1080x1920), square and their 4k variants, and the aspect must match the composition. Check the result with `ffprobe` (see 2.10).

### 2.9 Build, check, draft, final

Run from `$RUN/brag-output/composition/` (brag's folder names; Hyperframes skills `hyperframes-core`, `-animation`, `-creative`, `-keyframes`, `-cli` build the composition).

```bash
cd "$RUN/brag-output/composition"
npx -y hyperframes@0.10.25 check                              # gate: 0 errors (includes WCAG contrast)
npx -y hyperframes@0.10.25 render --quality draft --output ../brag-draft.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate:format=duration -of default=nw=1 ../brag-draft.mp4
npx -y hyperframes@0.10.25 snapshot --at 1.5,<mid of each scene>,<N-1> --output ../snaps   # PNG frames plus contact-sheet.jpg
```
- Fix every `check` error (including contrast: apply the suggested color within the palette). Warnings: fix those about readability (`line_unread`, overflow). `first_frame_empty` is resolved by the baked poster below and may stay.
- Open the draft stills with the Read tool and look: text legible, nothing cut, inside margins, logo correct, no forbidden word, no text in generated imagery, hook readable by 2.5 s.
- When the draft is clean, render the final (one at a time):
  ```bash
  npx -y hyperframes@0.10.25 render --quality delivery --output ../brag.mp4
  ```
- Poster: pick the settled frame of scene 1 (about 2.5 s; use the `snapshot` that shows the full hook), extract it and bake it into frame 0, as brag Step 4 does:
  ```bash
  ffmpeg -y -ss 2.5 -i ../brag.mp4 -frames:v 1 -q:v 2 ../brag.jpg
  ffmpeg -y -i ../brag.mp4 -i ../brag.jpg -filter_complex "[0:v][1:v]overlay=0:0:enable='eq(n,0)'[v]" -map "[v]" -map 0:a? -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -c:a copy -movflags +faststart ../brag.poster.mp4 && mv ../brag.poster.mp4 ../brag.mp4
  ```
- Deliver: `cp "$RUN/brag-output/brag.mp4" "$PIECE/reel.mp4"`, then set `media` (rule 0.12). `brag.jpg`, the brief, the plan and the composition stay in `_work`.

### 2.10 Reel checklist (all must be true)

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,pix_fmt,width,height,r_frame_rate:format=duration,size -of default=nw=1 "$PIECE/reel.mp4"
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=nw=1 "$PIECE/reel.mp4"
ffprobe -v trace -i "$PIECE/reel.mp4" 2>&1 | grep -m2 -E "type:'(moov|mdat)'"     # moov first = faststart
```
- [ ] width x height = `brand.json` `reel.width` x `reel.height` (default 1080 x 1350)
- [ ] 30 fps, `h264`, `yuv420p`, an audio stream (`aac`) unless the brief says intentional silence
- [ ] duration inside `reel.min_seconds` to `reel.max_seconds`
- [ ] `moov` appears before `mdat` (faststart); frame 0 is the poster
- [ ] `hyperframes check` had 0 errors; the `forbidden` grep (rule 0.5) had no hits
- [ ] every on-screen line traceable to copy (rule 0.6); closing line held 2 s or more
- [ ] text and logos inside the margins; brand fonts and logo from `design_system` only
- [ ] `media` is `["reel.mp4"]`, `status` is still `draft`

### 2.11 Showing a website

A website is always shown as video of the mobile version, in use: scrolling, tapping, typing, with a visible touch indicator. Never as a static capture, and never the desktop version unless the owner asks.

- Capture with headless Playwright: viewport 390x844, `deviceScaleFactor` 3, `isMobile`, `hasTouch`. Do not use `recordVideo`, which records at CSS resolution and looks blurry. Step the page, screenshot each frame at 30 fps, then encode with ffmpeg (`-g 15` so Hyperframes can seek).
- On a client's live site, never submit a form, write in a chat or tap a WhatsApp or phone link. Each one reaches the client as a real lead. Confirm that any calculator is client-side before recording.
- Sample values on screen need a plate that says they are examples, in the brand's language.

### 2.12 Animated plates

When a brand asks for it, a plate ships as a 10 s reel built with `brag` and Hyperframes, not as a still. Set `format: reel`, `media: ["reel.mp4"]`, and keep the still as `post.png`. The brand's `reel.min_seconds` must allow it.

- Postiz cannot set an Instagram cover, so the first frame is the grid thumbnail. Frame 0 is the finished plate, and the last frame matches it so the loop is seamless. The mean pixel difference against `post.png` stays under 3 of 255.
- Structure: hold about 0.5 s, reset and rebuild in about 2.5 s, then hold with small living motion. Text stays readable for at least 5 s.
- Motion follows the content: an odometer on a number, typing on an address or message, toggles flipping, rows sliding in. No bounces, spins or blur. A counter never holds a number that could read as real.

### 2.13 Sample-page reels

- The cover word is a broad category, so more people see themselves (for example "Tiendas" or "Profesionales"), never a single trade.
- The background follows what the page reads as to the eye, not its CSS background variable. Sample the capture, and ask if in doubt.
- Sample pages and figures always say so on screen ("Página de ejemplo", "Cifras de ejemplo", in the brand's language). Check sample dates against the publish date.
- Never use a page that belongs to a real person or business as a sample without their permission.

## 3. Carousel (Instagram and other feed carousels)

1. **Slides.** The slide count and text are the writer's (writing.md asks for 8 to 10 slides, one idea each). Do not add, merge or reword slides.
2. **Template.** In order: a file listed in `design_system.social_templates`; a template in `$BRAND/templates/`; otherwise write a new one in `$BRAND/templates/` from the design-system components and tokens (the only file production writes inside a brand pack). Report any new template in the production log so the owner reviews it.
3. **Build `$PIECE/_work/slides.html`:** one file, one `<section class="slide" id="sNN">` per slide, each exactly 1080 x 1350 CSS px with `overflow: hidden`. Tokens as `:root` variables (rule 0.8), `@font-face` from local copies of the brand fonts, logo from `design_system.logos`, slide text from the approved copy. Archetypes (title-led cover, split before/after, list, centered closing) are layouts the design system or template defines; do not impose one the brand does not use.
4. **Backgrounds** only through section 7, only where the template has a background slot.
5. **Render** with the script in section 6, at 2x, to the piece folder:
   ```bash
   export NODE_PATH="<config.tools.node_path>"   # see section 6
   FONTS="<family 1>,<family 2>" node "$PIECE/_work/render-slides.cjs" "$PIECE/_work/slides.html" "$PIECE"
   ```
   The script writes `slide-01.png` ... in order, stops on overflow, and stops if a listed brand font did not load.
6. **Look at every PNG** with the Read tool: nothing cut, contrast, forbidden words, logo, a thumbnail still reads. Then check dimensions:
   ```bash
   for f in "$PIECE"/slide-*.png; do echo "$(basename "$f") $(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$f")"; done
   ```
7. Set `media` to every slide file in order (rule 0.12 command), for example `.media = ["slide-01.png", "slide-02.png", ...]`.

Checklist: [ ] every PNG is 2160 x 2700 px (a 1080 x 1350 canvas at 2x) [ ] count = the writer's slide count [ ] names sort in posting order [ ] 80 px margins [ ] `forbidden` grep clean on `slides.html` [ ] brand fonts loaded (script passed) [ ] no text in generated backgrounds.

## 4. Static

Same as section 3 with one `<section class="slide" id="s01">`, copy up to what the writer gave (writing.md: one number, one line or one announcement, legible as a thumbnail). Output `$PIECE/static.png`: rename after rendering with `mv "$PIECE/slide-01.png" "$PIECE/static.png"`, then set `.media = ["static.png"]` (rule 0.12).

Checklist: [ ] `static.png` is 2160 x 2700 px [ ] readable at thumbnail size (view it at 25%) [ ] same rules as section 3.

## 4b. Instagram Stories from real screens

Use the `screen-stories` skill. It records a real public source (demo editor, web page, local review page) with headless Playwright, composes it at 1080x1920 on the brand theme in `brands/<slug>/stories.json`, and delivers MP4 + poster. Default length 20 to 25 s. Stories are scheduled through Postiz like any other piece (`format: "story"`, see `schedule-verify.md`). Only a story that needs an interactive sticker (link, poll, question) is posted by hand. Gate 2 still applies: show the MP4 and the contact sheet, never mark approved.

## 5. LinkedIn PDF carousel (PDF from PNG)

Technique: render each slide to a 2x PNG, then wrap the PNGs in a bare HTML page, one full-bleed `<img>` per page, and print that page to PDF. Never print the live slide HTML with `page.pdf()`: Chromium's PDF engine turns gradient text into solid boxes and puts grey patches around shadowed cards when the PDF is opened in Apple PDFKit (Preview, QuickLook, iOS). LinkedIn turns every PDF page into a bitmap anyway, so nothing is lost by shipping images, and the PDF looks the same everywhere. (If you need selectable text, for example a proposal or a report, that is a different job: use plain, effect-free CSS and `page.pdf()`.)

1. Build and render the slides exactly as in section 3 (steps 1 to 6), but render into `$PIECE/_work/png/` instead of `$PIECE` (`mkdir -p "$PIECE/_work/png"`). The slides are written for reading on a feed (writing.md).
2. Wrap the PNGs and print the PDF (script in section 6):
   ```bash
   export NODE_PATH="<config.tools.node_path>"   # see section 6
   node "$PIECE/_work/pdf-from-pngs.cjs" "$PIECE/carousel.pdf" "$PIECE"/_work/png/slide-*.png
   ```
3. Check it with Apple's renderer and with `pdfinfo`:
   ```bash
   pdfinfo "$PIECE/carousel.pdf" | grep -E "Pages|Page size"
   pdftoppm -png -r 60 -f 1 -l 1 "$PIECE/carousel.pdf" "$PIECE/_work/pdf-check"
   ```
   Open the PNG with the Read tool (on a Mac, `sips -s format png "$PIECE/carousel.pdf" --out "$PIECE/_work/pdfkit-check.png"` renders it through Apple PDFKit, which is the stricter test): no colored box over a headline, no grey patch around a card, text sharp. Look at the last page too: `pdftoppm -png -r 40 -f <last> -l <last> "$PIECE/carousel.pdf" "$PIECE/_work/lastpage"`. Every page has the same construction (a bare image), so page 1 plus the last page is enough.
4. Set `.media = ["carousel.pdf"]` (rule 0.12). `first_comment.linkedin` stays in `piece.json`; links never go in the PDF caption.

Checklist: [ ] `Pages` = the writer's slide count [ ] `Page size` = 810 x 1013.04 pts (1080 x 1350 CSS px) [ ] the check render has no artifacts [ ] every page is a full-bleed image of a 2x PNG [ ] file is `carousel.pdf` in `media`.

## 6. Scripts the agent writes

Playwright must be installed once, in a folder of your choice, for example:

```bash
mkdir -p ~/herramientas/playwright && cd ~/herramientas/playwright && npm init -y && npm install playwright && npx playwright install chromium
```

Then set `config.tools.node_path` to that folder's `node_modules` (for example `~/herramientas/playwright/node_modules`, written as a full path). The scripts are CommonJS because `NODE_PATH` is ignored by ES module `import`. Verify before use: `NODE_PATH="<config.tools.node_path>" node -e "require('playwright')"`. If it fails, stop and report.

Write to `$PIECE/_work/render-slides.cjs`:
```js
// usage: node render-slides.cjs <slides.html> <out-dir> [W=1080] [H=1350]   env FONTS="Family A,Family B"
const { chromium } = require('playwright');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const [html, outDir, w = '1080', h = '1350'] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 2 });
  await page.goto(pathToFileURL(path.resolve(html)).href, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  const loaded = await page.evaluate(() => [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replace(/["']/g, '')));
  const missing = (process.env.FONTS || '').split(',').map((s) => s.trim()).filter(Boolean).filter((f) => !loaded.includes(f));
  if (missing.length) throw new Error(`brand font(s) not loaded: ${missing.join(', ')} (loaded: ${loaded.join(', ') || 'none'})`);
  const ids = await page.$$eval('section.slide', (els) => els.map((e) => e.id));
  if (!ids.length) throw new Error('no <section class="slide" id="..."> found');
  for (const [i, id] of ids.entries()) {
    const o = await page.$eval('#' + id, (e) => ({ sh: e.scrollHeight, ch: e.clientHeight, sw: e.scrollWidth, cw: e.clientWidth }));
    if (o.sh > o.ch || o.sw > o.cw) throw new Error(`overflow in #${id}: ${JSON.stringify(o)}`);
    const file = path.join(outDir, `slide-${String(i + 1).padStart(2, '0')}.png`);
    await (await page.$('#' + id)).screenshot({ path: file });
    console.log(file);
  }
  await browser.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
```
Write to `$PIECE/_work/pdf-from-pngs.cjs`:
```js
// usage: node pdf-from-pngs.cjs <out.pdf> <slide-01.png> <slide-02.png> ...
const { chromium } = require('playwright');
const path = require('node:path');
const fs = require('node:fs');
const { pathToFileURL } = require('node:url');
const [out, ...pngs] = process.argv.slice(2);
(async () => {
  const wrapper = path.join(path.dirname(path.resolve(out)), '.pdf-wrapper.html');
  const pages = pngs.map((p) => `<div class="p"><img src="${pathToFileURL(path.resolve(p)).href}"></div>`).join('');
  fs.writeFileSync(wrapper, `<!doctype html><meta charset="utf-8"><style>@page{size:1080px 1350px;margin:0}html,body{margin:0;background:#000}.p{width:1080px;height:1350px;overflow:hidden;break-after:page}.p:last-child{break-after:auto}img{display:block;width:1080px;height:1350px}</style>${pages}`);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(pathToFileURL(wrapper).href, { waitUntil: 'networkidle' });
  await page.pdf({ path: out, width: '1080px', height: '1350px', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  await browser.close();
  fs.unlinkSync(wrapper);
})().catch((e) => { console.error(e); process.exit(1); });
```
Run them from anywhere with `NODE_PATH` exported to `config.tools.node_path`; they write only where told.

## 7. Backgrounds with `gpt-image-2`

For carousels, statics, PDF pages and reel stills, and only where the template or storyboard has a background slot. Use the `gpt-image-2` skill (check its run mode first; it needs an image tool or an API key). Every prompt ends with:

> clean photographic composition, full-frame with shallow depth of field filling the entire frame, absolutely no text, no letters, no words, no numbers, no mock UI, no watermark.

Never ask for "negative space" (models paint an empty black area). Describe a real scene that fits the brand (people, places, objects of the brand's world), not abstract shapes. Save each image in `$PIECE/_work/bg/<name>.png` with its prompt in `<name>.prompt.txt`, reference it by relative path from the HTML, and place it with `object-fit: cover`. Read the image with the Read tool; if any glyph, number or UI appears, regenerate. Put a scrim or solid surface under text. If the generated image shows a recognizable real person or place, the brand's `forbidden` list and `real_fact` decide whether it can be used; if in doubt, do not use it.

## 8. Failure and stop conditions

Stop, leave `status` untouched, and report to the orchestrator (what, where, the file) if:
- a precondition in rule 0.2 fails, or `design_system` is empty or points to missing files;
- the brand fonts or logos are missing (do not substitute);
- `reel` has no width, height or limits;
- the writer's script cannot reach `reel.min_seconds` without filler, or cannot fit `reel.max_seconds` at the reading floor;
- `hyperframes check` still has errors after two fix rounds, or the final render fails twice;
- Playwright does not resolve (section 6);
- a `forbidden` hit comes from approved copy: the copy needs a rewrite by the writer, not a quiet edit here.

Do not retry a failed heavy render in a loop. One redo in a new `run-NN`, then report.

## Animated carousel (Instagram only)

For a swipe carousel where each slide is a short animated video: one silent `.mp4` per slide, 1080x1350, 3 to 60 s, listed in `media` in swipe order (images may be mixed in). Set `channels: ["instagram"]`; produce a separate image carousel for Facebook and LinkedIn. See `qa-review.md`, "Video slides in a carousel".
