# Composition

Fixed layout (1080x1920): logo (or `logo_text`) at `safe.top + 12`, text zone from `safe.top + 95` (330 px high), rounded frame with the recording from `safe.top + 450`, paid pill top-right inside the frame. Nothing sits in the top `safe.top` or bottom `safe.bottom` px (Stories UI). build.py computes these from `stories.json` and warns if the frame crosses the bottom zone.

## story.json
```json
{ "brand": "marca-ejemplo", "source": "demo",
  "texts": [ { "txt": "Hook.", "at": 0.3, "fin": 4.2, "size": 112 },
             { "txt": "One sentence.", "at": 4.2, "fin": 18.9, "size": 84 },
             { "txt": "Gratis.", "last": 3.6, "free": true, "size": 168 } ],
  "music": { "track": "mi-pista", "start": 12 }, "poster_s": 2.5 }
```
- `at`/`fin` seconds of the final video; `last: N` puts the text at `duration - N` and keeps it to the end; `free: true` colours it with `theme.accent`; `chip: true` draws it as a small accent pill (26 px, short label, one line) in its OWN slot: the logo row, right-aligned, so it never overlaps the texts (it can stay visible the whole clip with `at: 0`, no `fin`); `top: N` (optional, any text) moves that text N px down from the text-zone top; `size` px (hook 112, sentence 84, closer 168). `\n` is a line break.
- `paid: [[a,b]]` overrides the paid windows recorded with `h.paidOn()/paidOff()`.
- Copy stays in the brand's language. One idea per text; hook settled by 2.5 s.

## Timing
Reading floor about 0.3 s per word, at least 1.2 s per sentence; a text leaves 0.15 s before the next enters. The long middle sentence may stay as long as the screen keeps changing (the brand wants 20-25 s total). The closer holds 3-3.6 s.

## Labels and pills
The paid pill (`labels.paid`) shows exactly while a paid option is visible, never otherwise; the free closer (`labels.free`) is a text with `free: true`, written only after the claim is verified (`claims`). `labels: null` = no pill and no plan wording.

## Poster
finish.sh bakes `out/<key>-poster.jpg` (frame at `poster_s`, default 2.5 s, where the hook is settled) into frame 0 of the MP4, so the feed and preview show a designed frame, not a blank first frame. Pick `poster_s` where text and screen are both readable.

## Hyperframes traps
Assets are copied INSIDE `build/` and referenced with relative paths (absolute paths fail silently). 1080x1920 is set in the viewport meta, root `data-width/height` and hyperframes.json before the first render. Do not pass `--format` or `--resolution` to `hyperframes render`. Fonts given as absolute paths in stories.json are copied by build.py into `build/fonts/`. `.cjs` for Playwright scripts (ESM ignores NODE_PATH).

## Camera (optional, story.json `camera`)
Without `camera` nothing changes (frame height from the crop aspect, static recording). With it, the recording (the crop, CSS px) lives in a crop-sized layer inside the frame and GSAP pans/zooms it (transform, frame-accurate on the seeked timeline); tap ripples ride in the layer and keep a 76 px on-screen size. The frame then runs from its top down to the bottom safe zone (about 916x920 inner at 1080x1920 with the default text zone), so the screen is as large as the canvas allows under the texts. The view never leaves the crop.
- `"camera": "auto"`: taps closer than `cluster_gap` (1.6 s) whose boxes fit one view are one group. Group -> zoom to a box around the taps (about `zoom` 2.1x the overview, 1.5-2.4x); between groups (gap >= `via_preview_gap` 2.3 s) and after the last tap -> the live preview (the first child frame, measured by record.cjs at `mark('start')`), `preview_pad` 1.0x its width so it fills the frame width; otherwise straight to the next group. A move is `move` 0.5 s (`power2.inOut`), starts `lead` 0.6 s before the tap, leaves `hold_after` 0.55 s after it.
- Options: `{"mode":"auto","zoom":2.1,"max_zoom":2.4,"min_zoom":1.5,"margin":90,"move":0.5,"lead":0.6,"hold_after":0.55,"cluster_gap":1.6,"via_preview_gap":2.3,"preview_pad":1.0,"ease":"power2.inOut"}`.
- Manual: `"camera": [{"t":0,"rect":"full"},{"t":2.1,"rect":{"x":290,"y":0,"w":420,"h":420},"dur":0.5,"ease":"power2.inOut"},{"t":4,"rect":"preview"}]` (or `{"mode":"auto","keyframes":[...]}`; keyframes win). `t` = when the move starts, `rect` = a region of the crop in CSS px that must be contained (`"full"` / `"preview"` are named); a keyframe at t=0 is the starting view. build.py prints the planned keyframes (zoom, x, y).
- Pace rules still apply: moves 0.4-0.7 s, hold each view about 0.7 s or more; leave the story.cjs waits long enough for tap -> control -> preview (about 2.3 s between taps). The poster frame sees the camera too: check it.

## Footnote (optional, story.json `footnote`)
`"footnote": "text"` (whole clip) or `{ "text": "...", "from": 0, "to": 22 }` (seconds; `to` defaults to the end) draws one small line (42 px, body font, theme ink at 80 %), centred, with its bottom exactly on the bottom safe-zone line. The frame's bottom shrinks just enough to clear it (frame bottom = footnote top - 18 px), in both static and camera layouts; the recording is cropped or the camera view shortened accordingly. Use it for a standing fact such as a price; the text is the brand's, never hard-coded in scripts. Without `footnote` the build is byte-identical to before.

## Frame to the bottom (optional, stories.json `theme.frame.to_bottom: true`; default `false`)
This is an option, off by default: some brands want the frame to bleed off the bottom, others keep it inside the safe zone. The frame starts where it always did (`safe.top + 450`) and runs down to the bottom edge of the canvas, cut flat there: rounded corners only at the top, no bottom border and no bottom corners. The inner box is 916 x (H - frame top - 10) px (916 x 1210 at 1080x1920 with the default safe zones). The texts and the logo stay where they are.
- Static (no `camera`): the recording fills the box with `object-fit: cover`, top-aligned, so it is cropped, never stretched or squashed. Record it at the box aspect (916:1210, about 0.757; for example a 430 x 568 CSS viewport) so nothing is cut at the sides; build.py warns when the crop is wider than the box. A narrower viewport makes the screen larger: 430 px wide is a real phone width and reads well.
- Camera: the view is the same taller box.
- The bottom `safe.bottom` px are still covered by the Stories UI: keep what must be read above that line (scroll positions, camera rects).
- `footnote` moves to the logo row, right-aligned, 32 px, ink at 80 %. It cannot share that row with a `chip` (build.py stops).
- Without `to_bottom` the build is exactly as before.
