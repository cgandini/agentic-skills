// usage: node record.cjs <brand> <week> <key>   |   node record.cjs <story-folder>      (run `. env.sh` first; keep this file .cjs: ESM ignores NODE_PATH)
// Records the story's source (a public page / test env listed in the brand's stories.json) with a CDP screencast in a FRESH cookie-less context.
// Output: <story>/captures/frames/*.jpg + frames.json (frame times, marks, taps, paid windows, crop).
const fs = require('fs'), path = require('path');

const REDES = process.env.REDES || process.env.WEEKLY_SOCIAL_HOME || process.env.SOCIAL_OPS_HOME;   // SOCIAL_OPS_HOME: old name, accepted as alias
// Messages for the person: messages.json, in the language of config.language ("es*" -> es, else en; unreadable -> both languages on one line)
const MSG = JSON.parse(fs.readFileSync(path.join(__dirname, 'messages.json'), 'utf8'));
function lang() {
  if (!REDES) return 'both';
  try {
    const v = JSON.parse(fs.readFileSync(path.join(path.resolve(REDES.replace(/^~/, process.env.HOME || '~')), 'config.json'), 'utf8')).language;
    return typeof v === 'string' && v ? (v.toLowerCase().startsWith('es') ? 'es' : 'en') : 'both';
  } catch (e) { return 'both'; }
}
function msg(key, ...args) {
  const f = (t) => t.replace(/\{(\d+)\}/g, (_, i) => args[+i]);
  const m = MSG[key], l = lang();
  return l === 'both' ? f(m.es) + ' / ' + f(m.en) : f(m[l]);
}
function die(key, ...args) { console.error(msg(key, ...args)); process.exit(1); }
if (!REDES) die('home_missing');
const { chromium } = require('playwright');
function resolveStory(a) {
  if (a.length === 1) return path.resolve(a[0]);
  return path.join(REDES, 'weeks', a[1], 'pieces', a[0], '_stories', a[2]);
}
const dir = resolveStory(process.argv.slice(2));
if (!fs.existsSync(path.join(dir, 'story.json'))) die('story_missing', path.join(dir, 'story.json'));
const spec = JSON.parse(fs.readFileSync(path.join(dir, 'story.json'), 'utf8'));
const cfgFile = path.join(REDES, 'brands', spec.brand, 'stories.json');
if (!fs.existsSync(cfgFile)) die('brand_cfg_missing', cfgFile);
const cfgText = fs.readFileSync(cfgFile, 'utf8');
if (cfgText.includes('<COMPLE' + 'TAR')) die('placeholders', cfgFile);
const cfg = JSON.parse(cfgText);
if (!String(cfg.status).startsWith('ready')) die('status_not_ready', cfgFile, cfg.status);
const src = cfg.sources.find((s) => s.id === spec.source);
if (!src) die('source_missing', spec.source);
const story = require(path.join(dir, 'story.cjs'));
const CROP = { ...story.crop };   // snapshot: viewport-relative crop as written. Old specs mutate story.crop.y per frame (_follow.cjs workaround); that is ignored, the scroll is added in shot()
const OUT = path.join(dir, 'captures');
fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT + '/frames', { recursive: true });
const VW = src.viewport.w, VH = story.vh || src.viewport.h, DSF = story.dsf || 1;   // optional story.cjs `dsf` (e.g. 2) = sharp mode: the screencast is CSS-pixel only, so frames come from Page.captureScreenshot of the crop at scale DSF (device px); crop stays viewport-relative, the page scroll is added at each shot. Default 1 = screencast as before
const SHOTS = DSF > 1;

(async () => {
  const b = await chromium.launch(process.env.CHROME_BIN ? { executablePath: process.env.CHROME_BIN } : {});
  // fresh context: no cookies/storage, service workers blocked (nothing from your own browser, nothing saved)
  const c = await b.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: DSF, serviceWorkers: 'block' });
  const p = await c.newPage();
  await p.goto(src.url + (story.query || ''), { waitUntil: 'networkidle' });
  await p.waitForTimeout(2500);
  // chrome-only: hide the demo banners/notices listed in stories.json (never restyle the product)
  if ((src.hide_selectors || []).length) await p.addStyleTag({ content: src.hide_selectors.join(',') + '{display:none !important}' });

  const sleep = (ms) => p.waitForTimeout(ms);
  let stretch = 0, paused = false, running = true, cap = Promise.resolve();   // sharp mode state (see smoothShots)
  // Eased scroll of a Page or Frame, stepped FROM NODE (one short evaluate per step). Do not use an in-page promise driven by requestAnimationFrame or setTimeout:
  // in the srcdoc phone-preview iframe those never settle in headless Chromium, the story hangs and the screencast records forever (thousands of frames).
  // Eased scroll of the page (target = h.p) or of a child frame (target = its index, 0 = first, e.g. the live phone preview), stepped FROM NODE with one short evaluate per step.
  // - No in-page promise driven by requestAnimationFrame/setTimeout: in the srcdoc preview iframe those never settle in headless Chromium, the story hangs and the screencast records forever.
  // - A frame index is re-resolved at every step because the preview iframe is RE-CREATED on each style change (scroll resets to 0, old handle dies mid-scroll); failed steps are skipped.
  const resolveTarget = (t) => (typeof t === 'number' ? p.frames().filter((f) => f !== p.mainFrame())[t] : t);
  const smooth = async (target, y, ms) => {
    const get = () => resolveTarget(target).evaluate(() => window.scrollY).catch(() => 0);
    const y0 = await get(), t0 = Date.now();
    for (;;) {
      const k = Math.min(1, (Date.now() - t0) / ms), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      await resolveTarget(target).evaluate((v) => window.scrollTo(0, v), y0 + (y - y0) * e).catch(() => {});
      if (k >= 1) break;
      await sleep(16);
    }
  };
  // SHARP MODE (story.dsf > 1): screenshots of the crop at device pixels run at only ~8 fps, so scrolls are captured STOP-MOTION: one screenshot per 1/30 s of the scroll's own
  // (virtual) duration, timestamped on that grid; the real time they take is subtracted from h.now() (`stretch`). Waits and taps are captured by a background loop at real pace (static or slow changes).
  const shot = (ts) => (cap = cap.then(async () => {
    // `clip` is in DOCUMENT coordinates, story.crop is viewport-relative (as written in story.cjs): add the page's current scroll at every shot, so scrolled pages capture the right region
    const lm = await cdp.send('Page.getLayoutMetrics'), vp = lm.cssVisualViewport || lm.visualViewport;
    const r = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 90, clip: { x: CROP.x + (vp.pageX || 0), y: CROP.y + (vp.pageY || 0), width: CROP.w, height: CROP.h, scale: DSF } });
    const i = n++; const file = `frames/${String(i).padStart(5, '0')}.jpg`;
    frames.push({ t: ts, file }); fs.writeFileSync(path.join(OUT, file), Buffer.from(r.data, 'base64'));
  }));
  const smoothShots = async (target, y, ms) => {
    paused = true; await cap;
    const get = () => resolveTarget(target).evaluate(() => window.scrollY).catch(() => 0);
    const y0 = await get(), v0 = h.now(), N = Math.max(1, Math.round(ms / 1000 * 30));
    for (let k = 1; k <= N; k++) {
      const q = k / N, e = q < .5 ? 2 * q * q : 1 - Math.pow(-2 * q + 2, 2) / 2;
      await resolveTarget(target).evaluate((v) => window.scrollTo({ top: v, behavior: 'instant' }), y0 + (y - y0) * e).catch(() => {});
      await shot(v0 + k / 30);
    }
    stretch = Date.now() / 1000 - (v0 + N / 30); paused = false;
  };
  // box of the first visible iframe of the page (the live phone preview), viewport CSS px; retried briefly because the preview is re-created on style changes
  const measurePreview = async () => {
    for (let k = 0; k < 5; k++) {
      try {
        const r = await p.evaluate(() => { for (const f of document.querySelectorAll('iframe')) { const b = f.getBoundingClientRect(), cs = getComputedStyle(f); if (b.width > 0 && b.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden') return { x: b.x, y: b.y, width: b.width, height: b.height }; } return null; });
        if (r) return r;
      } catch (e) {}
      await sleep(200);
    }
    return null;
  };
  const dbg = (...a) => { if (process.env.STORY_DEBUG) console.log(...a); };   // STORY_DEBUG=1 prints each step: a hang is then visible
  const h = {
    p, taps: [], marks: {}, paid: [], _paid: null,
    now: () => Date.now() / 1000 - stretch,   // 'virtual' seconds: sharp-mode scrolls run stop-motion (slower than real time); `stretch` removes the excess
    mark(n) {
      this.marks[n] = this.now();
      // camera feature: remember where the live preview (first VISIBLE top-level iframe) sits at 'start', in viewport CSS px (null if there is none). Measured in the page, so it works while scrolled
      if (n === 'start') this._pv = measurePreview();
    },              // 'start' / 'end' bound the clip; do setup BEFORE 'start'
    wait: sleep,
    paidOn() { this._paid = this.now(); },                 // the paid pill shows between paidOn() and paidOff()
    paidOff() { if (this._paid != null) { this.paid.push([this._paid, this.now()]); this._paid = null; } },
    frame(i = 0) { return p.frames().filter((f) => f !== p.mainFrame())[i]; },   // child frame (e.g. a live phone preview); re-queried each call because previews can be re-created on a style change
    // eased scroll of a Page or Frame (see smooth above). Awaits until done.
    scroll: (target, y, ms = 1500) => { dbg('scroll', y, ms); return SHOTS ? smoothShots(target, y, ms) : smooth(target, y, ms); },
    async tap(target, opts = {}) {
      dbg('tap', typeof target === 'string' ? target : '(locator)');
      const loc = typeof target === 'string' ? p.locator(target).first() : target.first();
      await loc.scrollIntoViewIfNeeded();
      const box = await (opts.closest ? loc.locator('xpath=ancestor::label[1]') : loc).boundingBox();
      const x = box.x + box.width * (opts.fx ?? 0.5), y = box.y + box.height * (opts.fy ?? 0.5);
      await p.mouse.move(x, y, { steps: 6 });
      await sleep(opts.pre ?? 120);
      this.taps.push({ t: this.now(), x, y });             // logged for the click sound and the ripple
      await p.mouse.down(); await sleep(60); await p.mouse.up();
      await sleep(opts.post ?? 0);
    },
  };

  const cdp = await c.newCDPSession(p);
  const frames = []; let n = 0; let loop = null;
  if (SHOTS) {
    loop = (async () => { while (running) { if (paused) await new Promise((r) => setTimeout(r, 5)); else await shot(h.now()); } })();
  } else {
    cdp.on('Page.screencastFrame', async (f) => {
      const i = n++; const file = `frames/${String(i).padStart(5, '0')}.jpg`;
      frames.push({ t: f.metadata.timestamp, file });
      fs.writeFileSync(path.join(OUT, file), Buffer.from(f.data, 'base64'));
      cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
    });
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: VW * DSF, maxHeight: VH * DSF, everyNthFrame: 1 });
  }
  await sleep(600);
  await story.run(h);
  h.paidOff();
  await sleep(300);
  if (SHOTS) { running = false; await loop; await cap; } else await cdp.send('Page.stopScreencast');
  const preview = (h._pv ? await h._pv : null) || await measurePreview();   // fallback: measure again at the end (scroll position no longer matters)
  fs.writeFileSync(OUT + '/frames.json', JSON.stringify({ frames, marks: h.marks, taps: h.taps, paid: h.paid, vw: VW, vh: VH, dsf: DSF, cropped: SHOTS, crop: CROP, preview }));
  console.log(spec.brand, 'frames', frames.length, 'marks', h.marks, 'taps', h.taps.length, 'paid windows', h.paid.length);
  await b.close();
})();
