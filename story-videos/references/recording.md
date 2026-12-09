# Recording: writing a story spec (story.cjs)

`new-story.sh <brand> <week> <key>` scaffolds `story.cjs` + `story.json` in `weeks/<week>/pieces/<brand>/_stories/<key>/`. `story.cjs` exports `{ query, vh, crop, async run(h) }`.

## Source rules
- Use only a source listed in the brand's `stories.json` (public, no login, or a test environment you were told to use). Read its `notes` for what must never be clicked.
- `saves_data`: `false` = interacting is safe (the demo saves nothing). `true` or `"unknown"` = treat as persistent: do not type, select or change anything; navigate, scroll and hover only; never click reset, submit, share, publish, upload, pay or delete.
- record.cjs opens a fresh cookie-less context (no storage, service workers blocked). Never use a browser you are logged in with.
- `hide_selectors` are hidden with `display:none` before the run: only demo banners/notices, never the product. Hiding a fixed banner shifts the layout (a fixed banner of about 50 px moves everything under it): measure the crop AFTER the hide.

## Probe first, then write the spec
Probe the source with a throwaway Playwright script in the scratchpad (never in the skill): load the page in the same viewport, list what you will tap (`page.locator(...)` ids, names, roles), screenshot, and find which element scrolls. Typical findings: some inputs are hidden and only their `<label>` is clickable (tap with `{closest:true}`); a panel may need the PAGE scrolled before a control is visible; a live preview is often a child frame (`about:srcdoc`) with its OWN window scroll, separate from the page scroll.

## Helpers on h
`h.tap(selector|locator, {closest, fx, fy, pre, post})` moves the mouse (6 steps), pauses 120 ms, logs the tap (click sound + ripple in the composition), presses. `h.wait(ms)`. `h.mark('start'|'end')` bounds the clip; all setup goes before `start`. `h.paidOn()/paidOff()` bounds the paid-pill window. `h.scroll(h.p, y, ms)` scrolls the page; `h.scroll(0, y, ms)` scrolls child frame 0 (an index is re-resolved every step).

Why each trick exists:
- CDP screencast (not video recording): delivers exact CSS-pixel JPEG frames with timestamps at DPR 1; clip.py turns them into a constant 30 fps clip (variable-rate source). On screen they show at about 0.83x so text stays sharp.
- Desktop viewport 1280 px, crop of editor + preview: at 390 px the editor shows the page in a ~70 px strip; at 1280 it is the real two-column editor with the live phone beside the panel.
- Tap log: every tap becomes a ripple (white circle) and a soft click at the same instant. Ripples are drawn in the composition because a headless cursor does not render.
- Scroll stepped from Node, not in-page: an in-page rAF/setTimeout promise never settles inside the srcdoc preview in headless Chromium and the recording runs forever (thousands of frames). Also the preview is re-created on every style change (scroll back to 0), so re-scroll after each change.
- `STORY_DEBUG=1 node record.cjs ...` prints each tap/scroll so a hang is visible.

## Crop
`crop {x,y,w,h}` in CSS px of the VIEWPORT, as you see it at scroll 0 (in sharp mode record.cjs adds the page's current scroll to the capture clip at every shot, so a scrolled page still captures the crop region; write no scroll arithmetic and no `_follow.cjs`-style workaround). Keep the whole editor panel AND the phone preview; aim at w:h about 1110:1040 so the frame ends above the bottom safe zone (build.py warns otherwise). Stop above rows you must not show (e.g. paid-only rows) if they are not part of the story.

## Pace in the spec
Something changes every 2-3 s; a tap every 1.5-2.5 s; leave 0.4-1 s after each tap for the result to be read; a slow scroll (2-3 s per screen) shows depth. About 22 s recorded = `duration.default`. Show variety: several backgrounds (flat and gradient), both cards and buttons, rather than stretching one change.

## Paid options
Wrap the time a paid option is visible in `h.paidOn()/paidOff()` only if `labels` is set and the claim is verified (see `claims`). Never change a paid control's value just to show it.

## Sharp capture and camera (optional)
- `dsf: 2` in story.cjs (default 1 = unchanged): the CDP screencast only delivers CSS pixels (verified in headless shell and full Chromium, DSF or `Emulation` scale ignored), so with `dsf > 1` record.cjs captures `Page.captureScreenshot` of the crop at `scale: dsf` instead (about 8 fps at 2x). `h.scroll(h.p, y, ms)` scrolls the page and `h.scroll(0, y, ms)` a child frame; both work with the crop unchanged. Scrolls (`h.scroll`) are therefore captured STOP-MOTION: one screenshot per 1/30 s of the scroll's own duration, timestamps on that grid, and the real time spent is removed from `h.now()`; waits and taps are captured at real pace. Recording takes about 4x the story length (about 100 s for 25 s). Page transitions during a scroll are not time-accurate (nothing the demo does there matters); do not use dsf for stories whose point is an animation that plays by itself.
- clip.py keeps the clip at device resolution (2220x2080 for the 1110x1040 crop) with no downscale; taps.json gets `dsf` and `preview` (the live phone preview box in crop px: the first VISIBLE iframe of the page, measured at `mark('start')` in viewport coordinates, so it works scrolled; re-measured at the end if missing).
- Camera (`story.json`): see `composition.md`. Leave about 2.3 s between taps and a slow scroll in the preview so each tap has its control view and its preview view. Sharp mode makes taps a bit slower (about 0.4 s extra per tap): measure the real duration from taps.json, not from the waits.
- Old specs that call `_follow.cjs` (`follow(p, story, base)`) still work: record.cjs snapshots `story.crop` at load and ignores later mutations of it. New specs should not use it.
