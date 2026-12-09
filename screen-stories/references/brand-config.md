# stories.json (per brand)

Path: `$WEEKLY_SOCIAL_HOME/brands/<slug>/stories.json`. Start from `stories.example.json` in the skill folder (every key below is in it). Scripts read every brand value from here; none is hardcoded. Any placeholder value that still says COMPLETAR / FILL IN stops the scripts. Unknown extra keys (for example `owner_needs`) are ignored by the scripts.

| key | meaning |
|---|---|
| `brand` | slug; must match the folder and `story.json.brand` |
| `language` | on-screen copy language (for example es-AR or en-US); also the `lang` of the composition |
| `status` | `ready`, or `needs-owner: <what is missing>`. Scripts refuse to run unless it starts with `ready` (set it to `ready` once the file is complete) |
| `canvas` | `width`, `height` (1080x1920) and `fps` (30). Set before the first render (viewport meta, root data-width/height, hyperframes.json are all generated from it) |
| `safe` | `top` / `bottom` px that Stories covers with its UI (250 / 280). The composition places logo, text and frame from these; build.py warns if the frame crosses the bottom zone |
| `duration` | `default`, `min`, `max` seconds; build.py refuses a clip outside min..max |
| `theme.bg` / `ink` / `accent` | canvas background, text colour, accent (the `free: true` text colour and the `chip` text background) |
| `theme.pill` | `bg` / `ink` of the paid pill (top right of the frame) |
| `theme.frame` | `bg`, `radius`, optional `border`; the rounded frame around the recording. Optional `to_bottom` (`false` by default; set `true` if you want it): the frame runs down to the bottom edge of the canvas and is cut flat there (rounded top corners only, no bottom border); the footnote then moves to the logo row, right-aligned (see `composition.md`, "Frame to the bottom") |
| `theme.fonts.title` / `.body` | `family`, `file` (ABSOLUTE path to a font you have the licence to use; build.py copies it into the build folder), `weight`. woff2/woff/ttf/otf. Both roles may use the same file with different weights |
| `theme.logo` | absolute path to a logo that reads on `theme.bg` (SVG/PNG), shown top left; or `null` |
| `theme.logo_text` | used when `logo` is null: a string, or `{ text, cursor, cursor_color, font: "title"|"body", weight, letter_spacing_em }` (the cursor is drawn after the text in `cursor_color`). Drawn in the chosen font, 44 px, at the logo position |
| `labels` | `{ free, paid }` strings (e.g. "Gratis.", "PRO"), or `null` for brands without plans (then no pill is drawn and `paid` windows are ignored) |
| `claims` | how a plan/feature claim is verified: files or "ask the brand's owner". Read it before putting any free/paid wording on screen |
| `audio` | `music_volume`, `click_volume`, `target_mean_volume_db` (finish.sh matches the final mix to it) |
| `sources[]` | `id`, `url`, `auth`, `saves_data` (true / false / "unknown"), `viewport {w,h}`, `hide_selectors[]`, `notes` (what it shows, what must never be clicked) |

`sources` may be empty when `status` is `needs-owner`. Reading a source: record.cjs opens `url` + `story.query`, waits for network idle plus 2.5 s, hides `hide_selectors`, then hands control to `story.cjs`.
