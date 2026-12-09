// __KEY__ (__BRAND__): qué grabar / what to record. Run with `node record.cjs __BRAND__ <week> __KEY__` after `. env.sh`.
// Helpers on h:  h.tap(selector|locator, {closest:true})   click the centre (of the <label> with closest) + log it for the click sound and the ripple
//                h.wait(ms)   h.mark('start'|'end')   bound the clip: do ALL setup before 'start'
//                h.paidOn()/h.paidOff()   the paid pill shows between them (only for brands with labels, only for options that are really paid)
//                h.scroll(h.p | h.frame(0), y, ms)   eased scroll of the page or of a child frame (e.g. a live phone preview)
module.exports = {
  query: '',                                  // appended to the source url, e.g. '?rubro=belleza'
  vh: undefined,                              // viewport height override (default: the source's viewport.h)
  crop: { x: 0, y: 0, w: 1110, h: 1040 },     // CSS px of the screencast to keep (the editor AND the preview); shorter than 1040/1110 of the width leaves room under the safe zone
  async run(h) {
    const { p } = h;
    // setup (open the right tab) here, then:
    h.mark('start');
    await h.wait(500);
    // ... taps, scrolls, waits: something should change every 2-3 s
    h.mark('end');
  },
};
