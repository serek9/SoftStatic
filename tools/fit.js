// tools/fit.js (Phase 148, PLAN_UX.md round 8): no letter outside its panel. In the real game
// (headless Chromium, Playwright) on PC and phone screens, every menu and window is opened and
// one frame's drawing is watched: each panel the frame draws (G.ui.panel.frame) and each run of
// text (the fine font's drawText and bold), both turned into the canvas's own pixels. A text that
// starts inside a panel must end inside it (and above its bottom rim). FAIL lists each one with
// its words, the screen and the page. Needs the game served:
//   python3 -m http.server 5517 --bind 127.0.0.1
//   node tools/fit.js [screen,screen,...] [page,page,...]      (exit 1 on a FAIL)
const { chromium } = require('playwright');
const M = (w, h, d) => ({ viewport: { width: w, height: h }, deviceScaleFactor: d, isMobile: true, hasTouch: true });
const SCREENS = {
  'pc': { viewport: { width: 1280, height: 720 } }, 'pc-large': { viewport: { width: 1280, height: 720 } }, 'pc-small': { viewport: { width: 800, height: 450 } },
  'iphone-se': M(667, 375, 2), 'small-android': M(568, 320, 2), 'iphone-13': M(844, 390, 3), 'android-bar': M(762, 371, 2.625),
  'pixel-7': M(915, 412, 2.6), 'fold-cover': M(653, 280, 2.6), 'ipad': M(1024, 768, 2), 'iphone-13-upright': M(390, 844, 3), 'iphone-se-large': M(667, 375, 2)
};
const URL = 'http://127.0.0.1:5517/?debug&seed=7&tour';
// Each page: a list of steps run in the page, with a wait between (ms).
const CLOUD_IN = `(function () { var x = new XMLHttpRequest(); x.open('GET', 'tools/cloud_mock.js', false); x.send(); (0, eval)(x.responseText);
  localStorage.setItem('softstatic_cloud', JSON.stringify({ token: 't', exp: Date.now() + 3e6, email: 'a.rather.long.address.for.fishing@example.com', sync: false }));
  G.core.cloud.hooks.reload(); G.core.cloud.hooks.fetch = SoftStaticDrive('t').fetch; })()`;
const SHELVES = ['rack', 'worms', 'crickets', 'tank', 'jar', 'lures'];
const PAGES = {
  menu: [`G.ui.menu.open('pause')`],
  settings: [`G.ui.menu.open('pause', '@settings')`, `for (var i = 0; i < 30; i++) { G.core.input.inject('down', true); G.core.input.inject('down', false); }`],
  save: [`G.ui.menu.open('pause', 'Export save')`],
  chart: [`G.ui.menu.open('map')`, `G.ui.map.travel ? 0 : 0`],
  chartstops: [`G.ui.menu.open('map')`],                                       // every stop chosen in turn (see below)
  journal: [`G.ui.menu.open('journal')`],
  journalpage: [`G.ui.menu.open('journal')`, `G.core.input.inject('action', true)`, `G.core.input.inject('action', false)`],
  tackle: [`G.state.save.gear.rods = [0, 1, 2, 3]; G.state.save.baits.minnow = 3; G.state.save.baits.heavy_blade = 2; G.ui.setup.open()`],
  look: [`G.ui.menu.open('look', 'pause')`],
  milestones: [`G.ui.menu.open('milestones', 'pause')`],
  controls: [`G.ui.menu.open('controls')`],
  card: [`dbg.cast(0.3)`, `0`, `0`, `0`, `0`, `dbg.give('yellow_perch', true)`, `0`, `0`, `0`],
  pier: [`dbg.tp(G.data.locations.fog.dock.x + 30)`, `0`, `0`, `G.core.input.inject('up', true)`, `G.core.input.inject('up', false)`],
  shopbox: [`dbg.ui('shop')`, `G.ui.shop.say ? 0 : 0`],
  shop: [`dbg.ui('shop')`],                                                     // every shelf and item (see below)
  cabin: [`dbg.ui('cabin')`],
  // Phase 149: the CLOUD TAPE page signed in (a long address, three tapes, a tape chosen), a tape's
  // page with its warning, and signed out; against the in-memory Drive (tools/cloud_mock.js).
  cloud: [CLOUD_IN, `G.core.cloud.saveNew()`, `G.core.cloud.saveNew()`, `G.core.cloud.setSync(true)`, `G.ui.menu.open('pause', '@cloud')`, `for (var i = 0; i < 2; i++) { G.core.input.inject('down', true); G.core.input.inject('down', false); }`],
  cloudtape: [CLOUD_IN, `G.core.cloud.saveNew()`, `G.ui.menu.open('pause', '@cloud')`, `G.core.input.inject('down', true); G.core.input.inject('down', false)`, `G.core.input.inject('action', true); G.core.input.inject('action', false)`, `G.core.input.inject('down', true); G.core.input.inject('down', false)`, `G.core.input.inject('down', true); G.core.input.inject('down', false)`, `G.core.input.inject('action', true); G.core.input.inject('action', false)`],
  cloudout: [`localStorage.removeItem('softstatic_cloud'); G.core.cloud.hooks.reload(); G.ui.menu.open('pause', '@cloud')`]
};
(async () => {
  const names = process.argv[2] ? process.argv[2].split(',') : Object.keys(SCREENS);
  const pages = process.argv[3] ? process.argv[3].split(',') : Object.keys(PAGES);
  const b = await chromium.launch();
  let fails = 0, total = 0;
  for (const name of names) {
    const ctx = await b.newContext(SCREENS[name]); const p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(String(e)));
    const wait = ms => p.waitForTimeout(ms);
    const lines = [];
    async function fresh() {
      await p.goto(URL); await wait(1400);
      await p.evaluate(large => {
        dbg.caught(3); const st = G.state.save.settings; st.tips = false; st.reduceMotion = true;
        if (large) { st.textSize = 'large'; G.core.device.fit(); }
        // The watch: panels and texts of the last whole frame, in canvas px.
        const U = G.ui.panel, F = G.gfx.sprites.fine, W = window.__fit = { panels: [], texts: [], last: null, n: 0 };
        const box = (c, x, y, w, h) => { const m = c.getTransform(); return [m.a * x + m.e, m.d * y + m.f, m.a * w, m.d * h]; };
        const fs = U.frameStart; U.frameStart = function () { W.last = { panels: W.panels, texts: W.texts }; W.panels = []; W.texts = []; return fs.apply(this, arguments); };
        const fr = U.frame; U.frame = function (c, x, y, w, h, title) { W.panels.push({ c: c.canvas, r: box(c, x, y + U.TAB, w, h - U.TAB), title: title || '', n: W.n++ }); return fr.apply(this, arguments); };
        const t = (fn, bold) => function (c, s, x, y) { if (c && c.canvas && s) W.texts.push({ c: c.canvas, s: String(s), r: box(c, x, y, bold ? F.measureBold(String(s)) : F.measure(String(s)), F.FONT_H), n: W.n++ }); return fn.apply(this, arguments); };
        F.drawText = t(F.drawText, false); F.bold = t(F.bold, true);
        const [x, y] = [3, 3]; // nothing: the waking touch is sent from outside
      }, name.endsWith('-large'));
      if (SCREENS[name].hasTouch) { await p.touchscreen.tap(3, 3); await wait(100); }
    }
    // The texts of the last frame that start in a panel and leave it.
    const look = (what) => p.evaluate(what => {
      const L = window.__fit.last, bad = [];
      for (const t of L.texts) {
        const [x, y, w, h] = t.r, cx = x + 0.5, cy = y + 0.5;
        const P = L.panels.filter(q => q.c === t.c && q.n < t.n && cx >= q.r[0] && cx < q.r[0] + q.r[2] && cy >= q.r[1] && cy < q.r[1] + q.r[3]);
        if (!P.length) continue;
        const ok = P.some(q => x >= q.r[0] - 0.5 && x + w <= q.r[0] + q.r[2] + 0.5 && y + h <= q.r[1] + q.r[3] + 0.5);
        if (!ok) { const q = P[0]; bad.push(`"${t.s}" ${what} (text ${t.r.map(v => Math.round(v))} panel ${q.title ? '"' + q.title + '" ' : ''}${q.r.map(v => Math.round(v))})`); }
      }
      return { bad: [...new Set(bad)], panels: L.panels.length, texts: L.texts.length };
    }, what);
    for (const pg of pages) {
      await fresh();
      const steps = PAGES[pg];
      for (const s of steps) { await p.evaluate(s => { try { eval(s); } catch (e) { console.log(e); } }, s); await wait(450); }
      const found = [];
      if (pg === 'chartstops') {
        const n = await p.evaluate(() => G.ui.map.STOPS.length);
        for (let i = 0; i < n; i++) {
          await p.evaluate(i => { const s = G.ui.map.STOPS[i], U = G.ui.panel; if (G.ui.map.probe().sel !== s.id) G.ui.map.tap(s.x, s.y); }, i); await wait(200);
          const r = await look('at ' + (await p.evaluate(i => G.ui.map.STOPS[i].id, i))); found.push(...r.bad); total++;
        }
      } else if (pg === 'shop') {
        const nt = await p.evaluate(() => G.ui.shop.tabs());
        for (let tb = 0; tb < nt; tb++) {                                      // Rusty's BUY, shelf by shelf, item by item
          const n = await p.evaluate(tb => G.ui.shop.tabTest(tb, 0), tb); await wait(250);
          for (let i = 0; i < n; i++) {
            await p.evaluate(([tb, i]) => G.ui.shop.tabTest(tb, i), [tb, i]); await wait(110);
            const nm = await p.evaluate(() => G.ui.shop.text().name.join(' '));
            const r = await look(`in BUY shelf ${tb} #${i} ${nm}`); found.push(...r.bad); total++;
            const pr = await p.evaluate(() => { const t = G.ui.shop.text(); return { cut: G.ui.shop.probe().cut, d: t.desc.length, s: t.status.join(' | ') }; });
            if (pr.cut) found.push(`"${nm}" cut short in its window (${pr.d} lines of text, state "${pr.s}")`);
          }
        }
        for (const sh of SHELVES) {                                            // the room's shelves, their first item
          await p.evaluate(sh => G.ui.shop.shelf(sh, 0), sh); await wait(150);
          const r = await look(`in ${sh}`); found.push(...r.bad); total++;
        }
      } else if (pg === 'shopbox') {
        await p.evaluate(() => G.ui.shop.talkTest && G.ui.shop.talkTest('box')); await wait(500);
        let r = await look('in the box'); found.push(...r.bad);
        await p.evaluate(() => G.ui.shop.talkTest && G.ui.shop.talkTest('choice')); await wait(500);
        r = await look('in the choice'); found.push(...r.bad); total += 2;
      } else {
        const r = await look('on ' + pg); found.push(...r.bad); total++;
        if (!r.panels) found.push(`no panel drawn on ${pg}`);
      }
      const uniq = [...new Set(found)];
      fails += uniq.length;
      lines.push((uniq.length ? 'FAIL ' : 'PASS ') + pg + (uniq.length ? '\n      ' + uniq.slice(0, 12).join('\n      ') + (uniq.length > 12 ? `\n      ... ${uniq.length - 12} more` : '') : ''));
    }
    if (errs.length) { fails++; lines.push('FAIL page errors: ' + errs.join(' | ')); }
    const d = SCREENS[name].viewport;
    console.log(`\n${name} ${d.width}x${d.height}${SCREENS[name].deviceScaleFactor ? ' @' + SCREENS[name].deviceScaleFactor : ''}`);
    for (const l of lines) console.log('  ' + l);
    await ctx.close();
  }
  await b.close();
  console.log(fails ? `\nFAIL: ${fails} text(s) out of their panel` : `\nPASS: no text out of its panel (${total} views on ${names.length} screen(s))`);
  process.exit(fails ? 1 : 0);
})();
