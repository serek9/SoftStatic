// tools/touch.js (Phase 147, PLAN_UX.md round 7): every menu by finger, on many phones, in the
// real game (headless Chromium, Playwright, real touch events through the DevTools protocol).
// On each screen it taps every stop on the chart (and checks none is hidden under the place
// card or the ESC key, and that GO travels), every row of the MENU and SETTINGS pages (dragging
// the list to reach the ones out of view), drags the milestones and the controls, taps the
// journal's tiles, the tackle panel's three columns and the shop's item list (rows, foot,
// drag), and checks every panel lies on the screen, clear of the ESC key, with rows a thumb
// can take. Needs the game served:
//   python3 -m http.server 5517 --bind 127.0.0.1
//   node tools/touch.js [device,device,...]          (exit 1 on a FAIL)
const { chromium } = require('playwright');
const M = (w, h, d) => ({ viewport: { width: w, height: h }, deviceScaleFactor: d, isMobile: true, hasTouch: true });
const DEV = {
  'iphone-se': M(667, 375, 2), 'small-android': M(568, 320, 2), 'iphone-13': M(844, 390, 3), 'galaxy-s8': M(740, 360, 3),
  'pixel-7': M(915, 412, 2.6), 'pro-max': M(932, 430, 3), 'fold-cover': M(653, 280, 2.6), 'ipad': M(1024, 768, 2),
  'iphone-13-upright': M(390, 844, 3), 'iphone-se-large': M(667, 375, 2), 'small-android-large': M(568, 320, 2),
  'pc-mouse': { viewport: { width: 1280, height: 720 } }                      // Phase 148: the mouse picks rows and its wheel scrolls
};
const URL = 'http://127.0.0.1:5517/?debug&seed=7&tour';
const ROW_CSS = 26; // the least height of a tapped row (28 asked; a 1 px rounding each side)

(async () => {
  const names = process.argv[2] ? process.argv[2].split(',') : Object.keys(DEV);
  const b = await chromium.launch();
  let fails = 0;
  for (const name of names) {
    const ctx = await b.newContext(DEV[name]); const p = await ctx.newPage();
    const errs = []; p.on('pageerror', e => errs.push(String(e)));
    const cdp = await ctx.newCDPSession(p);
    const out = [];
    const check = (ok, what) => { if (!ok) fails++; out.push((ok ? 'PASS ' : 'FAIL ') + what); };
    const wait = ms => p.waitForTimeout(ms);
    const pt = (ux, uy) => p.evaluate(([x, y]) => { const c = G.ui.panel.css(), o = [0, 0]; G.core.device.toClient(x * c, y * c, o); return o; }, [ux, uy]);
    const touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 1 }] });
    async function tap(ux, uy) { const [x, y] = await pt(ux, uy); await touch('touchStart', x, y); await wait(40); await touch('touchEnd', x, y); await wait(120); }
    async function drag(ux, uy, duy) {                                        // a finger dragged duy UI px down (negative: up)
      let [x, y] = await pt(ux, uy); await touch('touchStart', x, y);
      const n = 12;
      for (let i = 1; i <= n; i++) { [x, y] = await pt(ux, uy + duy * i / n); await touch('touchMove', x, y); await wait(16); }
      await touch('touchEnd', x, y); await wait(150);
    }
    const ev = (f, a) => p.evaluate(f, a);
    async function fresh(large) {
      await p.goto(URL); await wait(1500);
      await ev(large => { dbg.caught(3); const st = G.state.save.settings; st.tips = false; st.reduceMotion = true; if (large) { st.textSize = 'large'; G.core.device.fit(); } }, large);
      const [x, y] = await pt(4, 4); await touch('touchStart', x, y); await touch('touchEnd', x, y); await wait(100); // the first touch only wakes the page
    }
    const large = name.endsWith('-large');
    if (name === 'pc-mouse') {                                               // ---- the PC: clicks and the wheel -----------
      const gp = (gx, gy) => ev(([x, y]) => { const r = document.querySelector('canvas').getBoundingClientRect(); return [r.left + x / 640 * r.width, r.top + y / 360 * r.height]; }, [gx, gy]);
      const click = async (gx, gy) => { const [x, y] = await gp(gx, gy); await p.mouse.click(x, y); await wait(120); };
      const wheel = async (gx, gy, dy) => { const [x, y] = await gp(gx, gy); await p.mouse.move(x, y); await p.mouse.wheel(0, dy); await wait(150); };
      await p.goto(URL); await wait(1500);
      await ev(() => { dbg.caught(3); G.state.save.settings.tips = false; G.ui.menu.open('pause'); }); await wait(300);
      let pr = await ev(() => G.ui.menu.probe());
      await click(pr.rect[0] + 30, pr.y0 + 3 * pr.rh + pr.rh / 2);
      check((await ev(() => G.ui.menu.probe().sel)) === 3, 'MENU: a click on a row chooses it');
      await click(pr.rect[0] + 30, pr.y0 + 3 * pr.rh + pr.rh / 2);
      check((await ev(() => G.ui.menu.current())) === 'milestones', 'MENU: a second click does it (Milestones opens)');
      let mi = await ev(() => G.ui.milestones.probe());
      await wheel(mi.rect[0] + 40, mi.rect[1] + 40, 200);
      const mt = (await ev(() => G.ui.milestones.probe())).top;
      check(mt > mi.top || mi.show >= mi.n, `MILESTONES: the wheel scrolls (${mi.top} -> ${mt})`);
      await ev(() => G.ui.menu.open('map')); await wait(300);
      const st = await ev(() => G.ui.map.STOPS.find(s => s.id === 'harts'));
      await click(st.x, st.y);
      check((await ev(() => G.ui.map.probe().sel)) === 'harts', 'CHART: a click on a stop chooses it');
      await p.goto(URL); await wait(1500);
      await ev(() => { dbg.caught(3); G.state.save.settings.tips = false; dbg.ui('shop'); }); await wait(700);
      await ev(() => G.ui.shop.tabTest(2, 0)); await wait(200);
      let sh = await ev(() => G.ui.shop.probe());
      await wheel(sh.list[0] + 40, sh.list[1] + 40, 120);
      let s2 = await ev(() => G.ui.shop.probe());
      check(s2.top >= sh.top + 2 && s2.sel === sh.sel, `SHOP: the wheel scrolls the list, the choice kept (view ${sh.top} -> ${s2.top})`);
      await click(sh.list[0] + 40, s2.rowY0 + s2.rowH * 1.5);
      const s3 = await ev(() => G.ui.shop.probe());
      check(s3.sel === s2.top + 1, `SHOP: a click on a row chooses it (row ${s2.top + 1} -> ${s3.sel})`);
      await click(sh.list[0] + sh.list[2] - 14, sh.list[1] + sh.list[3] - sh.foot / 2);
      check((await ev(() => G.ui.shop.probe().tab)) === 3, 'SHOP: a click on the foot\'s > turns the shelf');
      check(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
      console.log(`\n${name} 1280x720 mouse`); for (const l of out) console.log('  ' + l);
      await ctx.close(); continue;
    }
    const geo = () => ev(() => { const U = G.ui.panel, L = G.core.input.layout(), e = L.buttons[4]; return { VW: U.VW(), VH: U.VH(), css: U.css(), esc: e.on ? [e.x, e.y, e.w, e.h] : null }; });
    const meets = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
    async function onScreen(label, rects) {
      const g = await geo();
      const off = rects.filter(r => r[0] < 0 || r[1] < 0 || r[0] + r[2] > g.VW + 0.5 || r[1] + r[3] > g.VH + 0.5);
      check(!off.length, `${label}: on the screen (${g.VW}x${g.VH} UI px)` + (off.length ? ' off: ' + JSON.stringify(off) : ''));
      if (g.esc) check(!rects.some(r => meets(r, g.esc)), `${label}: the ESC key clear of it`);
      return g;
    }

    // ---- the chart --------------------------------------------------------------------
    await fresh(large);
    await ev(() => G.ui.menu.open('map')); await wait(300);
    let g = await geo(), mp = await ev(() => G.ui.map.probe());
    check(!mp.hidden.length, 'chart: no stop under the place card' + (mp.hidden.length ? ' (' + mp.hidden + ')' : ''));
    if (g.esc) { const under = mp.stops.filter(s => meets(s.r, g.esc)).map(s => s.id); check(!under.length, 'chart: no stop under the ESC key' + (under.length ? ' (' + under + ')' : '')); }
    else check(!!mp.shut, 'chart: a CLOSE button when there is no ESC key');
    let missed = [];
    for (const s of mp.stops) {
      if (s.id === mp.sel) continue;
      await tap(s.x, s.y);
      const now = await ev(() => G.ui.map.probe());
      if (now.sel !== s.id) missed.push(s.id + '->' + now.sel);
      if (now.hidden.length) missed.push(s.id + ' hides ' + now.hidden);
      const g2 = await geo(); if (g2.esc && now.stops.some(t => meets(t.r, g2.esc))) missed.push(s.id + ' esc over a stop');
    }
    check(!missed.length, `chart: each of ${mp.stops.length} stops chosen by a tap on it, none hidden after` + (missed.length ? ' ' + missed.join(', ') : ''));
    const near = await ev(() => { const s = G.ui.map.probe().stops.find(t => t.id === 'harts'), c = G.ui.panel.css(); return [s.x + 12 / c, s.y + 10 / c]; }); // a thumb a little off the mark
    await tap(near[0], near[1]); check((await ev(() => G.ui.map.probe().sel)) === 'harts', 'chart: a tap 16 CSS px off a mark still takes it');
    mp = await ev(() => G.ui.map.probe());
    check(!!mp.go && mp.go[3] * g.css >= 40, 'chart: the GO button is a thumb\'s size' + (mp.go ? ` (${(mp.go[3] * g.css).toFixed(0)} CSS px)` : ''));
    await onScreen('chart card', [mp.card]);
    if (mp.go) { await tap(mp.go[0] + mp.go[2] / 2, mp.go[1] + mp.go[3] / 2); check(await ev(() => G.ui.map.busy()), 'chart: GO travels'); }
    await wait(1200);
    await ev(() => G.ui.menu.open('map')); await wait(300);
    mp = await ev(() => G.ui.map.probe());
    const pin = mp.stops.find(s => s.id === 'pines');
    await tap(pin.x, pin.y); await tap(pin.x, pin.y);
    check(await ev(() => G.ui.map.busy() || G.state.run.loc === 'pines'), 'chart: a second tap on the chosen stop travels');
    await wait(1200);

    // ---- the MENU and SETTINGS pages ------------------------------------------------------
    for (const pg of ['menu', 'settings']) {
      await fresh(large);
      await ev(pg => G.ui.menu.open('pause', pg === 'settings' ? '@settings' : undefined), pg); await wait(300);
      let pr = await ev(() => G.ui.menu.probe()); const items = await ev(() => G.ui.menu.items());
      await onScreen(pg.toUpperCase(), [pr.rect]);
      g = await geo();
      check(pr.rh * g.css >= ROW_CSS, `${pg.toUpperCase()}: rows ${(pr.rh * (await geo()).css).toFixed(0)} CSS px tall`);
      missed = [];
      for (let i = 0; i < items.length; i++) {
        if (items[i].charAt(0) === '#') continue;
        for (let k = 0; k < 30; k++) {                                         // drag the list until the row shows
          pr = await ev(() => G.ui.menu.probe());
          if (i >= pr.top && i < pr.top + pr.show) break;
          const mid = pr.rect[0] + pr.rect[2] / 2, y = pr.y0 + pr.rh * (pr.show >> 1);
          await drag(mid, y, i < pr.top ? pr.rh * 1.3 : -pr.rh * 1.3);
        }
        pr = await ev(() => G.ui.menu.probe());
        if (i < pr.top || i >= pr.top + pr.show) { missed.push(items[i] + ' (never shown)'); continue; }
        if (pr.sel === i) continue;                                            // chosen already: a tap would do it
        await tap(pr.rect[0] + 30, pr.y0 + (i - pr.top) * pr.rh + pr.rh / 2);
        pr = await ev(() => G.ui.menu.probe());
        if (pr.sel !== i || pr.page !== pg) missed.push(items[i] + '->' + pr.item);
      }
      check(!missed.length, `${pg.toUpperCase()}: each of ${items.filter(r => r[0] !== '#').length} rows reached and chosen by finger (${pr.show} shown)` + (missed.length ? ' ' + missed.join(', ') : ''));
      if (pg === 'menu') {                                                     // a second tap does it
        pr = await ev(() => G.ui.menu.probe());
        const iM = items.indexOf('Milestones');
        for (let k = 0; k < 10 && (iM < pr.top || iM >= pr.top + pr.show); k++) { await drag(pr.rect[0] + 30, pr.y0 + pr.rh, pr.rh * 1.3); pr = await ev(() => G.ui.menu.probe()); }
        const yM = pr.y0 + (iM - pr.top) * pr.rh + pr.rh / 2;
        await tap(pr.rect[0] + 30, yM); await tap(pr.rect[0] + 30, yM);
        check((await ev(() => G.ui.menu.current())) === 'milestones', 'MENU: a second tap on Milestones opens it');
        let mi = await ev(() => G.ui.milestones.probe());
        await onScreen('MILESTONES', [mi.rect]);
        const t0 = mi.top;
        await drag(mi.rect[0] + 40, mi.rect[1] + mi.rect[3] * 0.7, -mi.rect[3] * 0.4);
        mi = await ev(() => G.ui.milestones.probe());
        check(mi.top > t0 || mi.top + mi.show >= mi.n, `MILESTONES: a drag up scrolls (${t0} -> ${mi.top})`);
      }
    }

    // ---- controls, journal, tackle ---------------------------------------------------------
    await fresh(large);
    await ev(() => G.ui.menu.open('controls')); await wait(300);
    let co = await ev(() => G.ui.controls.probe());
    await onScreen('CONTROLS', [co.rect]);
    if (co.show < co.n) { await drag(co.rect[0] + 40, co.rect[1] + co.rect[3] * 0.7, -co.rect[3] * 0.4); const t1 = (await ev(() => G.ui.controls.probe())).top; check(t1 > 0, `CONTROLS: a drag up scrolls (0 -> ${t1})`); }
    await ev(() => G.ui.menu.open('journal')); await wait(400);
    let jo = await ev(() => G.ui.journal.probe());
    await onScreen('JOURNAL', jo.rects);
    check(jo.tiles.every(t => t[2] + t[4] <= jo.hintY), 'JOURNAL: no tile under the hint row');
    if (jo.tiles.length > 1) { const t = jo.tiles[1]; await tap(t[1] + t[3] / 2, t[2] + t[4] / 2); check((await ev(() => G.ui.journal.probe().sel)) === t[0], 'JOURNAL: a tap on a tile chooses it'); }
    await fresh(large);
    await ev(() => { G.state.save.gear.rods = [0, 1, 2]; G.state.save.baits.minnow = 3; G.ui.setup.open(); }); await wait(300);
    let su = await ev(() => G.ui.setup.info());
    await onScreen('TACKLE', [su.rect]);
    const rh = await ev(() => G.ui.panel.rowH()), y1 = su.rect[1] + 13 + 6 + 12 - 2 + rh / 2;           // the first row
    missed = [];
    const xs = await ev(() => { const r = G.ui.setup.info().rect; return [r[0] + 20, r[0] + r[2] * 0.5, r[0] + r[2] - 20]; });
    for (let c = 0; c < 3; c++) { await tap(xs[c], y1); const i = await ev(() => G.ui.setup.info()); if (i.col !== c) missed.push('col ' + c + '->' + i.col); }
    check(!missed.length, 'TACKLE: a tap takes each of its three columns' + (missed.length ? ' ' + missed.join(', ') : ''));

    // ---- the shop's item list --------------------------------------------------------------
    await fresh(large);
    await ev(() => dbg.ui('shop')); await wait(800);
    await ev(() => G.ui.shop.shelf('lures', 0)); await wait(300);
    let sh = await ev(() => G.ui.shop.probe());
    await onScreen('SHOP', [sh.list, sh.item]);
    check(sh.rowH * (await geo()).css >= ROW_CSS && sh.foot * (await geo()).css >= 24, `SHOP: rows ${(sh.rowH * (await geo()).css).toFixed(0)} and foot ${(sh.foot * (await geo()).css).toFixed(0)} CSS px`);
    missed = [];
    for (let r = 0; r < sh.rows && sh.top + r < sh.n; r++) {
      sh = await ev(() => G.ui.shop.probe());
      const want = sh.top + r;
      await tap(sh.list[0] + 40, sh.rowY0 + r * sh.rowH + sh.rowH / 2);
      const now = await ev(() => G.ui.shop.probe());
      if (now.sel !== want) missed.push(want + '->' + now.sel);
    }
    check(!missed.length, `SHOP: a tap on each of ${sh.rows} rows shown chooses it` + (missed.length ? ' ' + missed.join(', ') : ''));
    const s0 = (await ev(() => G.ui.shop.probe())).sel;
    await tap(sh.list[0] + sh.list[2] * 0.75, sh.list[1] + sh.list[3] - sh.foot / 2);
    const s1 = (await ev(() => G.ui.shop.probe())).sel;
    check(s1 > s0, `SHOP: the foot's right half pages on (${s0} -> ${s1})`);
    const v0 = await ev(() => G.ui.shop.probe());
    await drag(sh.list[0] + 40, sh.rowY0 + sh.rowH * (v0.rows - 0.5), -sh.rowH * 2.3);
    const v1 = await ev(() => G.ui.shop.probe());
    check(v1.top >= Math.min(v0.top + 2, v0.n - v0.rows) && v1.sel === v0.sel, `SHOP: a drag up scrolls the list under the finger, the choice kept (view ${v0.top} -> ${v1.top}, chosen ${v0.sel} -> ${v1.sel})`);
    await drag(sh.list[0] + 40, sh.rowY0 + sh.rowH / 2, sh.rowH * 1.3);
    const v2 = await ev(() => G.ui.shop.probe());
    check(v2.top === Math.max(0, v1.top - 1), `SHOP: a drag down scrolls back (view ${v1.top} -> ${v2.top})`);
    const want = v2.top + v2.rows - 1;                                         // the last row shown: two taps buy it, the view holding still between
    await tap(sh.list[0] + 40, sh.rowY0 + (v2.rows - 1) * sh.rowH + sh.rowH / 2);
    const v3 = await ev(() => G.ui.shop.probe());
    check(v3.sel === want && v3.top === v2.top, `SHOP: a tap on the last row shown chooses it and the list holds still (row ${want}, view ${v2.top} -> ${v3.top})`);
    // Rusty's shelves: the foot turns them, even a short shelf
    const nt = await ev(() => G.ui.shop.tabs());
    missed = [];
    await ev(() => G.ui.shop.tabTest(0, 0)); await wait(150);
    for (let k = 1; k <= nt; k++) {
      const q = await ev(() => G.ui.shop.probe());
      await tap(q.list[0] + q.list[2] - 14, q.list[1] + q.list[3] - q.foot / 2);
      const t = (await ev(() => G.ui.shop.probe())).tab;
      if (t !== k % nt) missed.push(`${q.tab}->${t}`);
    }
    check(!missed.length, `SHOP: the foot's > turns every one of Rusty's ${nt} shelves, short ones too` + (missed.length ? ' ' + missed.join(', ') : ''));
    sh = await ev(() => G.ui.shop.probe());
    await onScreen('SHOP (Rusty)', [sh.list, sh.item]);

    check(!errs.length, 'no page errors' + (errs.length ? ': ' + errs.join(' | ') : ''));
    const d = DEV[name].viewport;
    console.log(`\n${name} ${d.width}x${d.height} @${DEV[name].deviceScaleFactor}${large ? ' large text' : ''}`);
    for (const l of out) console.log('  ' + l);
    await ctx.close();
  }
  await b.close();
  console.log(fails ? `\nFAIL: ${fails} check(s)` : '\nPASS: every menu by finger on ' + names.length + ' screen(s)');
  process.exit(fails ? 1 : 0);
})();
