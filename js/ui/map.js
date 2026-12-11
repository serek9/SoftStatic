var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The map (9.5): an overlay opened with M from the boat when no line is out. A baked paper
// chart with every water (open, for sale, or locked by a condition), the
// bait shop and the cabin. Choosing one fades to black, does the switch while the screen
// is dark (a location bakes all it draws in sailing.load, the first time only), then fades
// in. Opening a location spends its cost (economy.unlock) and autosaves (§0.12).
// Phase 18: drawn in the 640×360 view's pixels: a folded paper chart with the waters as
// painted lakes (shallows, a shore line), pines and peaks around them, a dotted route, a
// compass, the shop and the cabin as little houses and the boat where you are.
// Phase 54: in the shared panel style (G.ui.panel), as every menu: the chart is a panel titled
// THE WATERS over the world (nothing dimmed), drawn in the panel's night colours: a faint grid
// for the folds, the lakes in water keys inside a pale shore, the route and the compass in fog,
// the names in bone and the chosen one in amber on the list's bar.
G.ui = G.ui || {};
G.ui.map = (function () {
  var S = G.gfx.sprites, P = S.PALETTE, M = G.ui.menu, E = G.sim.economy, F = S.fine, A = G.gfx.paint;
  var FX = 8, FY = 8, FW = 624, FH = 344;
  var MAP_RECTS = [[FX, FY, FW, FH]];                               // the panel (Phase 54)
  var CX = 16, CY = 16 + 6, CW = 608, CH = 322, FADE = 0.35;           // the chart inside it

  // Where each stop sits on the chart (presentation only), in map order. Phase 74: nine
  // waters: the inland lakes and rivers on the left, the coast and its two seas on the right
  // (sea: drawn as bays of the sea, deeper blue). Rivers are long and narrow (a small ry).
  var STOPS = [
    { id: 'fog', kind: 'loc', x: 168, y: 192, rx: 58, ry: 26 },
    { id: 'creek', kind: 'loc', x: 190, y: 92, rx: 52, ry: 12 },
    { id: 'copper', kind: 'loc', x: 330, y: 300, rx: 60, ry: 10 },
    { id: 'pines', kind: 'loc', x: 334, y: 214, rx: 44, ry: 22 },
    { id: 'harts', kind: 'loc', x: 338, y: 122, rx: 44, ry: 22 },
    { id: 'stone', kind: 'loc', x: 466, y: 84, rx: 44, ry: 10 },
    { id: 'russet', kind: 'loc', x: 468, y: 196, rx: 44, ry: 22 },
    { id: 'sound', kind: 'loc', x: 580, y: 110, rx: 30, ry: 26, sea: true },
    { id: 'wreck', kind: 'loc', x: 580, y: 252, rx: 30, ry: 26, sea: true },
    // Phase 80: Tamarack Lake, frozen, up past the coast's north end (ice: drawn white).
    { id: 'tamarack', kind: 'loc', x: 572, y: 46, rx: 36, ry: 13, ice: true },
    // Phase 66: the shop and the cabin stand on Fogbound's west shore by the pier (Phase 67).
    { id: 'shop', kind: 'shop', x: 70, y: 226 },
    { id: 'cabin', kind: 'cabin', x: 56, y: 150 }
  ];
  // Phase 74: the coast, in view px: x of the shoreline at view row y (the sea lies east of it).
  // Phase 80: at its north end (above view row 78) the coast bends away east, leaving land for the ice.
  function coastX(y) { return 532 + Math.round(8 * Math.sin(y * 0.05) + 5 * Math.sin(y * 0.13 + 1)) + (y < 78 ? Math.round((78 - y) * (78 - y) * 0.6) : 0); }
  // Phase 74: the dotted routes between the waters (pairs of stop ids).
  var ROUTE = [['fog', 'creek'], ['fog', 'copper'], ['fog', 'pines'], ['creek', 'harts'], ['harts', 'pines'], ['harts', 'stone'], ['pines', 'russet'], ['stone', 'sound'], ['russet', 'wreck'], ['sound', 'wreck'], ['stone', 'tamarack'], ['sound', 'tamarack']];
  var PIER = [98, 190];                                             // where the pier runs out into Fogbound
  var KM = 0.022;                                                    // km a chart pixel
  // Phase 66: more on the chart: rivers between the waters, the shore road and its bridge,
  // soundings in each lake (its deepest, in metres) and the names of things.
  // Phase 74: rivers join the waters, the coast's two run out to the sea; the road runs along
  // the south with its bridge over the river down to Copperbend.
  var RIVERS = [[[146, 102], [138, 130], [150, 156], [160, 166]], [[242, 94], [270, 102], [296, 116]], [[422, 86], [396, 98], [380, 108]],
    [[510, 84], [530, 92], [548, 100]], [[338, 144], [344, 170], [336, 192]], [[378, 212], [400, 206], [424, 200]], [[506, 206], [528, 226], [550, 246]],
    [[198, 214], [230, 250], [272, 294]], [[390, 298], [430, 270], [456, 216]]];
  var ROAD = [[60, 250], [140, 262], [240, 262], [330, 252], [420, 262], [508, 250]];
  var BRIDGE = [224, 256];

  function stopById(id) { for (var i = 0; i < STOPS.length; i++) if (STOPS[i].id === id) return STOPS[i]; return null; }

  // The chart, baked once: paper with fold creases, the route, the lakes, trees and peaks,
  // the compass and the title.
  function paintChart(ctx) {
    var rng = new G.core.rng.Rng(7717), i, x, y;
    A.reset();
    A.area(ctx, 0, 0, CW, CH, function (xx, yy) {
      var fx = xx % (CW / 4), fy = yy % (CH / 2);
      if ((fx === 0 || fy === 0) && (xx + yy) % 3 === 0) return 'fog_dark';             // the folds, a faint grid
      return 'night_ink';
    });
    // Peaks along the top and pines scattered over the land.
    for (i = 0; i < 9; i++) {
      var mx = 30 + i * 66 + rng.int(-10, 10), my = 46 + rng.int(-6, 8), mh = rng.int(14, 22);
      if (mx + CX > coastX(my + CY) - 30 || mx < 130 || Math.abs(mx + CX - 572) < 70) continue; // Phase 74: no peaks at sea or over the legend; Phase 80: or the ice
      for (y = 0; y < mh; y++) { A.box(ctx, 'fog_dark', mx - y, my - mh + y, y + 1, 1); A.box(ctx, 'night_blue', mx + 1, my - mh + y, y, 1); }
      A.box(ctx, 'fog_mid', mx - 2, my - mh + 2, 3, 2);
    }
    for (i = 0; i < 70; i++) {
      var tx = rng.int(20, CW - 20), ty = rng.int(64, CH - 30), near = false;
      for (var k = 0; k < STOPS.length; k++) { var st = STOPS[k]; if (st.kind === 'loc' && Math.abs(tx - st.x + CX) < st.rx + 10 && Math.abs(ty - st.y + CY) < st.ry + 12) near = true; }
      if (tx < 126 && ty < 84) near = true;                               // Phase 66: the legend (Phase 74: top left; the place card has the bottom left)
      if (tx + CX > coastX(ty + CY) - 8) near = true;                     // Phase 74: the sea
      if (Math.abs(tx - 60) < 30 && ty > 120 && ty < 230) near = true;   // the shop, the cabin and their paths
      if (near) continue;
      for (y = 0; y < 7; y++) A.box(ctx, y % 3 === 2 ? 'pine_dark' : 'moss_dark', tx - (y >> 1), ty + y, (y >> 1) * 2 + 1, 1);
      A.px(ctx, 'wood_dark', tx, ty + 7);
    }
    // Phase 74: the sea east of the coast: a pale shore line, shallows, then deep water.
    for (y = 0; y < CH; y++) {
      var c0 = coastX(y + CY) - CX;
      A.px(ctx, 'fog_light', c0, y);
      for (x = c0 + 1; x < CW; x++) A.px(ctx, x - c0 < 5 ? 'water_hi' : ((x * 7 + y * 13) % 41 === 0 ? 'water_mid' : 'water_dark'), x, y);
    }
    // The routes between the waters, dotted.
    for (i = 0; i < ROUTE.length; i++) {
      var a = stopById(ROUTE[i][0]), b = stopById(ROUTE[i][1]);
      for (var u = 0; u <= 1; u += 0.006) {
        if ((u * 160 | 0) % 3) continue;
        A.box(ctx, 'fog_mid', Math.round(a.x - CX + (b.x - a.x) * u), Math.round(a.y - CY + (b.y - a.y) * u + Math.sin(u * 3.14) * 12), 2, 2);
      }
    }
    // Each water as a lake: a pale shore, a band of shallows, deeper water inside.
    for (i = 0; i < STOPS.length; i++) {
      var s = STOPS[i];
      if (s.kind !== 'loc') continue;
      var sea = !!s.sea, wob = [rng.range(0, 6.28), rng.range(0, 6.28)];
      for (y = -s.ry - 2; y <= s.ry + 2; y++) for (x = -s.rx - 3; x <= s.rx + 3; x++) {
        var ang = Math.atan2(y / s.ry, x / s.rx), r = 1 + 0.08 * Math.sin(ang * 3 + wob[0]) + 0.05 * Math.sin(ang * 5 + wob[1]);
        var e = Math.sqrt((x * x) / (s.rx * s.rx) + (y * y) / (s.ry * s.ry)) / r;
        if (e > 1.06) continue;
        if (sea && e > 1) continue;                                       // a bay of the sea has no shore of its own
        var key = e > 1 ? 'fog_light' : (e > 0.82 ? 'water_mid' : (sea ? 'water_deep' : 'water_mid'));
        if (e <= 0.82 && e > 0.55 && (x + y * 3) % 23 === 0) key = 'water_hi';
        if (s.ice) key = e > 1 ? 'snow_dark' : ((x * 5 + y * 11) % 29 === 0 ? 'ice_hi' : (e > 0.8 ? 'snow' : 'snow_hi')); // Phase 80: the ice, snow lying on it
        A.px(ctx, key, s.x - CX + x, s.y - CY + y);
      }
    }
    // Phase 66: relief: hachures down the peaks' flanks and a contour ring round every lake.
    var rr = new G.core.rng.Rng(7718);
    for (i = 0; i < 9; i++) {
      var hx0 = 30 + i * 66 + rr.int(-10, 10);
      if (hx0 + CX > coastX(70) - 30 || hx0 < 130 || Math.abs(hx0 + CX - 572) < 70) continue; // Phase 74: none at sea or over the legend; Phase 80: or the ice
      for (var hk = 0; hk < 6; hk++) A.line(ctx, 'fog_dark', hx0 - 4 - hk * 3, 48 + hk, hx0 - 6 - hk * 3, 52 + hk);
    }
    for (i = 0; i < STOPS.length; i++) {
      var sl = STOPS[i];
      if (sl.kind !== 'loc') continue;
      for (var ang2 = 0; ang2 < 6.283; ang2 += 0.05) {
        if (((ang2 * 20) | 0) % 3 === 0) continue;
        A.px(ctx, 'fog_dark', Math.round(sl.x - CX + Math.cos(ang2) * (sl.rx + 9)), Math.round(sl.y - CY + Math.sin(ang2) * (sl.ry + 7)));
        A.px(ctx, sl.sea ? 'water_mid' : 'water_mid', Math.round(sl.x - CX + Math.cos(ang2) * sl.rx * 0.42), Math.round(sl.y - CY + Math.sin(ang2) * sl.ry * 0.42)); // a depth contour
      }
      var L = G.data.locations[sl.id];
      if (L) F.drawText(ctx, '' + Math.round(L.maxDepth * 0.25), sl.x - CX + 10, sl.y - CY + (sl.ry < 14 ? -3 : 2), 'water_hi'); // the sounding
    }
    // Rivers: a winding line two pixels wide, lighter on its upper bank.
    for (i = 0; i < RIVERS.length; i++) poly(ctx, RIVERS[i], function (x, y, k) { A.box(ctx, 'water_mid', x, y, 2, 2); A.px(ctx, 'water_hi', x, y); }, 0.5);
    // The shore road, dashed, and its bridge over the creek's outflow.
    poly(ctx, ROAD, function (x, y, k) { if ((k >> 2) % 2 === 0) A.box(ctx, 'wood_mid', x, y, 2, 1); }, 1);
    A.slab(ctx, BRIDGE[0] - CX, BRIDGE[1] - CY, 13, 6, ['wood_dark', 'wood', 'wood_mid']); A.box(ctx, 'wood_hi', BRIDGE[0] - CX, BRIDGE[1] - CY, 13, 1);
    // The pier into Fogbound's west shore, and the path up to the shop and the cabin.
    A.slab(ctx, PIER[0] - CX, PIER[1] - CY - 1, 16, 3, ['wood_dark', 'wood', 'wood_hi']);
    for (i = 0; i < 4; i++) A.px(ctx, 'wood_dark', PIER[0] - CX + 2 + i * 4, PIER[1] - CY + 2);
    poly(ctx, [[PIER[0], PIER[1]], [80, 200], [70, 220]], function (x, y, k) { if (k % 3 === 0) A.px(ctx, 'paper_dark', x, y); }, 1);
    poly(ctx, [[PIER[0], PIER[1]], [74, 172], [56, 154]], function (x, y, k) { if (k % 3 === 0) A.px(ctx, 'paper_dark', x, y); }, 1);
    F.drawText(ctx, 'PIER', PIER[0] - CX + 2, PIER[1] - CY - 12, 'wood_hi');
    // A legend at the top right and a scale bar.
    var lgx = 12, lgy = 12;                                             // Phase 74: top left (the coast took the right, the place card the bottom left)
    A.box(ctx, 'night_deep', lgx - 6, lgy - 6, 112, 70); A.box(ctx, 'fog_dark', lgx - 6, lgy - 6, 112, 1); A.box(ctx, 'fog_dark', lgx - 6, lgy + 63, 112, 1);
    A.box(ctx, 'fog_dark', lgx - 6, lgy - 6, 1, 70); A.box(ctx, 'fog_dark', lgx + 105, lgy - 6, 1, 70);
    for (i = 0; i < 4; i++) A.box(ctx, 'fog_mid', lgx + i * 4, lgy + 4, 2, 2);
    F.drawText(ctx, 'by water', lgx + 22, lgy, 'fog_light');
    for (i = 0; i < 8; i++) A.box(ctx, i % 2 ? 'water_hi' : 'water_mid', lgx + i * 2, lgy + 16 + ((i >> 1) % 2), 2, 2);
    F.drawText(ctx, 'river', lgx + 22, lgy + 14, 'fog_light');
    for (i = 0; i < 3; i++) A.box(ctx, 'wood_mid', lgx + i * 6, lgy + 31, 4, 1);
    F.drawText(ctx, 'road', lgx + 22, lgy + 28, 'fog_light');
    A.box(ctx, 'water_hi', lgx + 2, lgy + 44, 10, 1); F.drawText(ctx, '24', lgx, lgy + 38, 'water_hi');
    F.drawText(ctx, 'deepest, m', lgx + 22, lgy + 42, 'fog_light');
    var sbx = 400, sby = CH - 10;
    for (i = 0; i < 4; i++) A.box(ctx, i % 2 ? 'fog_dark' : 'fog_mid', sbx + i * 23, sby, 23, 3);
    F.drawText(ctx, '0', sbx - 2, sby - 12, 'fog_mid'); F.drawText(ctx, Math.round(92 * KM) + ' km', sbx + 80, sby - 12, 'fog_mid');
    // The paper's border with tick marks.
    for (x = 0; x < CW; x++) { A.px(ctx, 'fog_dark', x, 0); A.px(ctx, 'fog_dark', x, CH - 1); if (x % 16 === 0) { A.box(ctx, 'fog_mid', x, 1, 1, 3); A.box(ctx, 'fog_mid', x, CH - 4, 1, 3); } }
    for (y = 0; y < CH; y++) { A.px(ctx, 'fog_dark', 0, y); A.px(ctx, 'fog_dark', CW - 1, y); if (y % 16 === 0) { A.box(ctx, 'fog_mid', 1, y, 3, 1); A.box(ctx, 'fog_mid', CW - 4, y, 3, 1); } }
    // A compass rose in the corner.
    var cxr = 470, cyr = 128;                                           // Phase 74: on land, west of the coast
    for (i = -14; i <= 14; i++) { A.px(ctx, 'fog_mid', cxr + i, cyr); A.px(ctx, 'fog_mid', cxr, cyr + i); }
    for (i = 0; i < 6; i++) { A.box(ctx, 'signal_amber', cxr - (5 - i) / 2 | 0, cyr - 14 + i * 2, 6 - i, 2); }
    F.bold(ctx, 'N', cxr - 2, cyr - 26, 'fog_light');
    A.reset();
  }

  // Walks a polyline in chart coordinates (view px), calling fn(x, y, k) on its pixels (k counts
  // them, for dashes); wob bends each leg a little so a river winds.
  function poly(ctx, pts, fn, wob) {
    var k = 0;
    for (var i = 0; i + 1 < pts.length; i++) {
      var a = pts[i], b = pts[i + 1], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]));
      for (var j = 0; j < n; j++) { var u = j / n, w = Math.sin(u * Math.PI * 2 + i) * 3 * wob; fn(Math.round(a[0] - CX + (b[0] - a[0]) * u - (b[1] - a[1]) / n * w), Math.round(a[1] - CY + (b[1] - a[1]) * u + (b[0] - a[0]) / n * w), k++); }
    }
  }

  // Little painted marks for the chart: a house (shop, cabin) and the boat.
  var marks = {};
  function mark(kind) {
    if (marks[kind]) return marks[kind];
    return (marks[kind] = G.gfx.bake.layer(14, 14, function (c) {
      A.reset();
      if (kind === 'house') {
        for (var y = 0; y < 6; y++) A.box(c, y < 2 ? 'rust_hi' : 'rust', 6 - y, y, y * 2 + 2, 1);
        A.slab(c, 2, 6, 10, 7, ['wood_dark', 'wood', 'wood_mid']); A.box(c, 'ink', 6, 9, 2, 4); A.box(c, 'lamp_glow', 3, 8, 2, 2);
      } else {
        A.box(c, 'ink', 6, 1, 1, 7); A.box(c, 'cream', 7, 2, 4, 4);
        for (var x = 0; x < 12; x++) A.box(c, x === 0 || x === 11 ? 'wood_dark' : 'wood', 1 + x, 9, 1, x > 1 && x < 10 ? 3 : 2);
      }
      A.reset();
    }));
  }

  var chart = null, sel = 0, phase = 'map', t = 0, dest = null, lastMs = 0, lastDest = '';
  var cur = { x: 0, y: 0 };                                          // Phase 66: the selection's brackets, sliding to the chosen stop
  var info = { name: '', status: '', key: 'wood', hint: '', lines: [], small: false, shown: 0 }; // hint: what Space does here
  // Phase 46: the place card, a small panel (G.ui.panel) at the bottom left, over the chart.
  var CARD = G.ui.panel.place(240, 74, 'bl', [0, 0, 240, 74]);
  CARD[0] += 10; CARD[1] -= 10; // Phase 54: inside the chart's panel
  // Phase 90: the card on the UI layer (at the picture's bottom left), laid out again when the
  // layer changes; on a phone its two actions are buttons a thumb can take (GO_B, SHUT_B).
  var lv = -1, KH = 11, GO_B = [0, 0, 0, 0], SHUT_B = [0, 0, 0, 0], CARD_RECTS = [CARD];
  // Phase 147 (PLAN_UX.md round 7): on the UI layer the card goes where it hides the fewest
  // stops (never the chosen one) and leaves a corner free for the ESC key; on a phone it is
  // narrower, its text beside one GO button (ESC closes, so CLOSE shows only when no corner is
  // free). SR holds each stop's mark and name as a UI-px rect, for that and for rects().
  var SR = [], SR_N = 0, RECTS = [CARD], escFree = true, NX = 25, NY = 9;
  for (var q = 0; q < STOPS.length; q++) SR.push([0, 0, 0, 0]);
  function stopRects() {
    var U = G.ui.panel;
    for (var i = 0; i < STOPS.length; i++) {
      if (!nameW[i]) { names[i] = stopName(STOPS[i]); nameW[i] = F.measureBold(names[i]); }
      var s = STOPS[i], lx = labelX(i), ly = s.y + (s.ry || 8) + 6, r = SR[i];
      var x0 = Math.min(s.x - 8, lx - 4), x1 = Math.max(s.x + 8, lx + nameW[i] + 4), y0 = s.y - (s.id === hereId() ? 18 : (s.kind === 'loc' ? 6 : 11)), y1 = ly + 11;
      r[0] = U.ux(x0); r[1] = U.uy(y0); r[2] = U.ux(x1) - r[0]; r[3] = U.uy(y1) - r[1];
    }
    SR_N = STOPS.length;
  }
  function meets(a, x, y, w, h) { return x < a[0] + a[2] && a[0] < x + w && y < a[1] + a[3] && a[1] < y + h; }
  // True when some screen corner has room for the ESC key clear of the card at x, y and every stop.
  function cornerFree(x, y, w, h) {
    var U = G.ui.panel, L = U.layer, bs = U.fromCss(44, 20), E = 6, k, i;
    for (k = 0; k < 4; k++) {
      var cx = (k & 1) ? U.VW() - L.insR - E - bs : L.insL + E, cy = (k & 2) ? U.VH() - E - bs : E;
      if (meets([x, y, w, h], cx, cy, bs, bs)) continue;
      for (i = 0; i < SR_N; i++) if (meets(SR[i], cx, cy, bs, bs)) break;
      if (i === SR_N) return true;
    }
    return false;
  }
  // Where a w × h card hides least: [x, y, score]. The candidates: the bottom edge, the top edge,
  // then rows between (on the screen, the margins beside the picture too); a stop
  // hidden scores 100, the chosen one 10000, no corner left for the ESC key 1000.
  var SPOT = [0, 0, 0];
  function spot(w, h) {
    var U = G.ui.panel, touch = U.touch(), p = U.pic(), L = U.layer, x0 = L.insL + 4, x1 = U.VW() - L.insR - 4 - w, yT = Math.max(4, p[1] + 8), yB = Math.min(U.VH() - 4, p[1] + p[3] - 8) - h;
    var k, i, n = 0; SPOT[2] = 1e9;
    for (k = 0; k < NX * NY; k++) {                                                // rows from the bottom edge up, then the top edge
      var cx = x0 + Math.round((x1 - x0) * (k % NX) / (NX - 1)), r = Math.floor(k / NX);
      var cy = r === 0 ? yB : (r === 1 ? yT : yB - Math.round((yB - yT) * (r - 1) / (NY - 1)));
      if (x1 < x0) cx = Math.max(0, (U.VW() - w) >> 1);
      var sc = n++ * 0.01;                                                           // the order breaks ties: bottom left first
      for (i = 0; i < SR_N; i++) if (meets(SR[i], cx, cy, w, h)) sc += i === sel ? 10000 : 100;
      if (touch && !cornerFree(cx, cy, w, h)) sc += 1000;
      if (sc < SPOT[2]) { SPOT[0] = cx; SPOT[1] = cy; SPOT[2] = sc; }
    }
    return SPOT;
  }
  function lay() {
    var U = G.ui.panel, touch = U.touch();
    if (lv === U.ver() + 1000 * sel) return;
    lv = U.ver() + 1000 * sel; KH = U.btnH();
    if (!U.on()) {
      U.place(240, 74, 'bl', CARD); CARD[0] += 10; CARD[1] -= 10; CARD[2] = 240; CARD[3] = 74;
      if (info.status) info.lines = F.wrap(info.status, CARD[2] - 2 * U.PAD);
      return;
    }
    stopRects();
    // the full card (the text beside the GO button on a phone), then, when that cannot help
    // hiding some stop, a small one: the name on its tab over the button (or one line)
    var goW = touch && info.hint ? Math.max(64, U.buttonW(goWord())) : 0, tabW = F.measureBold(info.name) + 18 + 2 * U.PAD;
    var w = touch ? Math.min(240, U.VW() - 16) : 240;
    info.lines = info.status ? F.wrap(info.status, w - 2 * U.PAD - (goW ? goW + 6 : 0)) : [];
    var nl = Math.min(touch ? 4 : 3, info.lines.length), h = touch ? U.TAB + 2 * U.PAD + Math.max(nl * U.ROW, goW ? KH : 0) : 74;
    var pick = spot(w, h), px = pick[0], py = pick[1], ps = pick[2];
    info.small = false;
    if (touch && ps >= 100) {
      var w2 = Math.max(tabW, goW ? goW + 2 * U.PAD : Math.min(w, F.measure(info.lines[0] || '') + 2 * U.PAD)), h2 = U.TAB + 2 * U.PAD + (goW ? KH : U.ROW);
      var pick2 = spot(w2, h2);
      if (pick2[2] < ps) { px = pick2[0]; py = pick2[1]; ps = pick2[2]; w = w2; h = h2; info.small = true; nl = goW ? 0 : 1; }
      if (ps >= 100) {                                                               // the least: the GO button alone, or a line (the name is lit on the chart)
        var w3 = goW ? goW + 2 * U.PAD : Math.min(w, F.measure(info.lines[0] || '') + 2 * U.PAD), h3 = (goW ? KH : U.ROW) + 2 * U.PAD, pick3 = spot(w3, h3);
        if (pick3[2] < ps) { px = pick3[0]; py = pick3[1]; w = w3; h = h3; info.small = 'bare'; nl = goW ? 0 : 1; }
      }
    }
    var bx = px, by = py;
    escFree = !touch || cornerFree(bx, by, w, h);
    if (touch && !escFree) h += KH + 4;
    CARD[0] = bx; CARD[1] = Math.min(by, U.VH() - h); CARD[2] = w; CARD[3] = h;
    if (touch) {
      GO_B[0] = info.small ? CARD[0] + ((w - goW) >> 1) : CARD[0] + w - U.PAD - goW; GO_B[1] = info.small === 'bare' ? CARD[1] + U.PAD : CARD[1] + U.TAB + ((h - U.TAB - (escFree ? 0 : KH + 4) - KH) >> 1); GO_B[2] = goW; GO_B[3] = KH;
      info.shown = nl;
      SHUT_B[0] = CARD[0] + w - U.PAD - 64; SHUT_B[1] = CARD[1] + h - U.PAD - KH; SHUT_B[2] = escFree ? 0 : 64; SHUT_B[3] = KH;
    } else {
      var yb = CARD[1] + CARD[3] - U.PAD - KH;
      SHUT_B[0] = CARD[0] + CARD[2] - U.PAD - 64; SHUT_B[1] = yb; SHUT_B[2] = 64; SHUT_B[3] = KH;
      GO_B[0] = SHUT_B[0] - 6 - 92; GO_B[1] = yb; GO_B[2] = 92; GO_B[3] = KH;
    }
    RECTS.length = 1;
    for (i = 0; i < SR_N; i++) RECTS.push(SR[i]);
  }

  function stopName(s) {
    if (s.kind === 'shop') return 'Bait Shop';
    if (s.kind === 'cabin') return 'The Cabin';
    return G.data.locations[s.id].name;
  }

  // True when some species lives in water id. A water without fish is not sold yet, so nobody
  // pays for an empty lake (audit P0-2); one already bought stays open.
  function stocked(id) {
    var fish = G.data.fish;
    for (var i = 0; i < fish.length; i++) if (fish[i].locations.indexOf(id) >= 0) return true;
    return false;
  }

  // Phase 83: the Back Pond is not on the chart: from there you are at the cabin.
  function hereId() { var l = G.state.run.loc; return l && G.data.locations[l] && G.data.locations[l].pond ? 'cabin' : l; }

  // What choosing stop s does now: 'here', 'travel', 'buy', or '' (nothing yet).
  function verdict(s) {
    if (s.kind !== 'loc') return 'travel';
    if (s.id === G.state.run.loc) return 'here';
    if (G.core.save.tour()) return 'travel'; // ?tour: every water open
    if (G.data.locations[s.id].ice && !G.state.save.gear.snow) return ''; // Phase 80: nothing to cross the ice on yet
    if (G.state.save.unlocks[s.id]) return 'travel';
    if (!stocked(s.id)) return '';
    return E.canUnlock(G.state.save, s.id, G.data) === E.OK ? 'buy' : '';
  }

  function describe() {
    describeStop();
    lv = -1; lay();
  }
  function describeStop() {
    var s = STOPS[sel], save = G.state.save, v = verdict(s), L = G.data.locations[s.id];
    info.name = stopName(s); info.key = 'wood'; info.hint = '';
    var far = away(s);
    if (s.kind === 'shop') { info.status = 'Up the path from the Fogbound pier. Coffee is on the house.' + far; info.hint = 'go in'; return; }
    if (s.kind === 'cabin') { info.status = 'Yours, up the path from the pier.' + far; info.hint = 'go in'; return; }
    if (v === 'here') { info.status = 'You are here. ' + Math.round(L.maxDepth * 0.25) + ' m at its deepest.'; return; }
    if (v === 'travel') { info.status = (G.core.save.tour() && !save.unlocks[s.id] ? 'Open for the tour (nothing is saved), ' : 'Open water, ') + Math.round(L.maxDepth * 0.25) + ' m at its deepest.' + far; info.hint = 'travel'; return; }
    if (!stocked(s.id)) { info.status = 'The water is still settling. Nothing lives here yet.'; info.key = 'rust'; return; }
    var r = E.canUnlock(save, s.id, G.data);
    if (L.ice && !save.gear.snow && r !== E.LOCKED) { info.status = 'Frozen hard, ' + Math.round(L.maxDepth * 0.25) + ' m under the ice. You\'ll need something to cross the ice.' + far; info.key = 'rust'; return; } // Phase 80
    if (L.ice && r === E.OK) { info.status = 'Frozen hard, free to fish. ' + Math.round(L.maxDepth * 0.25) + ' m under the ice.' + far; info.hint = 'travel'; return; }
    if (r === E.LOCKED) { info.status = (L.need && L.need.text) || 'It opens to someone who has fished while the owl calls.'; info.key = 'rust'; return; }
    info.status = 'Opens for ' + L.cost + 'c.';
    if (r === E.OK) info.hint = 'pay and travel'; else info.key = 'rust';
  }

  // Phase 66: how far a stop is from the water you are on, along the chart.
  function away(s) {
    var h = null;
    for (var i = 0; i < STOPS.length; i++) if (STOPS[i].id === hereId()) h = STOPS[i];
    if (!h || h === s) return '';
    var d = Math.hypot(s.x - h.x, s.y - h.y) * KM;
    return ' ' + (d < 1 ? Math.round(d * 10) * 100 + ' m' : d.toFixed(1) + ' km') + ' from here.';
  }
  // Phase 66: the arrows go to the nearest stop that way: ahead of the chosen one along the
  // arrow (within about 60 degrees of it), the nearest by distance along it plus twice the
  // distance across. -1 if there is none that way.
  function toward(from, ax, ay) {
    var a = STOPS[from], best = -1, bs = 1e9;
    for (var j = 0; j < STOPS.length; j++) {
      if (j === from) continue;
      var dx = STOPS[j].x - a.x, dy = STOPS[j].y - a.y, p = dx * ax + dy * ay, q = Math.abs(dx * ay - dy * ax);
      if (p <= 0 || q > p * 1.75) continue;
      if (p + 2 * q < bs) { bs = p + 2 * q; best = j; }
    }
    return best;
  }

  var names = [], nameW = [];
  // Phase 74: where stop i's name sits (view px), kept inside the chart (Coldharbor Sound's
  // and Wreckhollow Bay's names are wider than the sea east of them).
  function labelX(i) { var s = STOPS[i]; return Math.max(CX + 4, Math.min(CX + CW - 4 - nameW[i], s.x - (nameW[i] >> 1))); }
  function open() {
    if (!chart) chart = G.gfx.bake.cached('map:chart640night', function () { return G.gfx.bake.layer(CW, CH, paintChart); });
    for (var k = 0; k < STOPS.length; k++) { names[k] = stopName(STOPS[k]); nameW[k] = F.measureBold(names[k]); }
    sel = 0;
    for (var i = 0; i < STOPS.length; i++) if (STOPS[i].id === hereId()) sel = i;
    phase = 'map'; t = 0; dest = null;
    cur.x = STOPS[sel].x; cur.y = STOPS[sel].y;
    describe();
  }

  // The switch itself, at full black. Timed for the dbg check (one frame is ~16.7 ms).
  function arrive() {
    var t0 = performance.now();
    if (dest.kind === 'loc') {
      G.scene.sailing.load(dest.id);
      G.core.save.autosave('travel');
    } else {
      // Phase 67: the shop and the cabin are up the path from Fogbound's pier, so the trip
      // ends with the boat tied up there, and that is where he comes back to.
      if (G.state.run.loc !== 'fog') G.scene.sailing.load('fog');
      G.scene.sailing.tp(G.data.locations.fog.dock.x + 30);
      G.ui.dock.disarm();
      G.core.save.autosave('travel');
      G.core.state.change(dest.kind);
    }
    lastMs = performance.now() - t0;
    lastDest = dest.id;
  }

  function go(s) {
    var v = verdict(s);
    if (v === 'buy') {
      if (E.unlock(G.state.save, s.id, G.data) !== E.OK) return false;
      G.core.save.autosave('purchase');
      v = 'travel';
    }
    if (v !== 'travel') return false;
    dest = s; phase = 'out'; t = 0;
    G.audio.engine.play('ff'); // Phase 139: the tape winds on
    return true;
  }

  function update(dt) {
    var inp = G.core.input;
    if (phase === 'out') {
      t += dt;
      if (t >= FADE) { arrive(); phase = 'in'; t = 0; }
      return true;
    }
    if (phase === 'in') { t += dt; return t < FADE; }
    if (inp.pressed('map') || inp.pressed('back')) return false;
    var ax = M.axis('left', 'right'), ay = M.axis('up', 'down');
    if (ax || ay) { var n = toward(sel, ax, ay); if (n >= 0) { sel = n; describe(); } }
    var k = Math.min(1, 14 * dt);
    cur.x += (STOPS[sel].x - cur.x) * k; cur.y += (STOPS[sel].y - cur.y) * k;
    if (inp.pressed('action')) go(STOPS[sel]);
    return true;
  }

  // Phase 137 (PLAN_UX.md): travel as a VCR fast-forward over the fade: rolling static lines,
  // FF and the tape counter in the corners, and on the way in the new water as a channel card.
  // a: how dark the fade is (0..1). Nothing under Reduce motion (the plain fade). View pixels.
  var chTxt = '', chFor = '';
  function ff(ctx, a, arriving) {
    var st = G.state.save && G.state.save.settings;
    if ((st && st.reduceMotion) || a <= 0.05) return;
    var U = G.ui.panel, now = U.now(), i, P2 = P;
    ctx.globalAlpha = 0.3 * a; ctx.fillStyle = P2.fog_mid;
    for (i = 0; i < 7; i++) { var ly = (S.hash(i, Math.floor(now * 24)) % 360); ctx.fillRect(0, ly, 640, 1 + (i & 1)); }
    ctx.globalAlpha = a;
    U.play(ctx, 28, 25, 'fog_light'); U.play(ctx, 33, 25, 'fog_light');
    F.bold(ctx, 'FF', 42, 24, 'fog_light');
    var sec = Math.floor(now * 9) % 3600, cnt = 'SP  0:' + (sec < 600 ? '0' : '') + Math.floor(sec / 60) + ':' + (sec % 60 < 10 ? '0' : '') + (sec % 60);
    F.drawText(ctx, cnt, 612 - F.measure(cnt), 26, 'fog_light');
    if (arriving && dest) {
      var key = dest.kind + ':' + (dest.id || '');
      if (chFor !== key) { // a water is a channel; the shop and the cabin are the deck's AV input
        chFor = key; var n = 0, k = 0;
        if (dest.kind === 'loc') for (var id in G.data.locations) { k++; if (id === dest.id) n = k; }
        chTxt = (dest.kind === 'loc' ? 'CH ' + (n < 10 ? '0' : '') + n : 'AV') + '   ' + (stopName(dest) || '').toUpperCase();
      }
      var w = F.measureBold(chTxt);
      F.bold(ctx, chTxt, 320 - (w >> 1) + 1, 172 + 1, 'ink'); F.bold(ctx, chTxt, 320 - (w >> 1), 172, 'signal_amber');
    }
    ctx.globalAlpha = 1;
  }

  function draw(ctx) {
    if (phase === 'in') { M.dim(ctx, 1 - t / FADE); ff(ctx, 1 - t / FADE, true); return; }
    var U = G.ui.panel;
    U.frame(ctx, FX, FY, FW, FH, 'THE WATERS', G.state.save.coins + 'c', 'signal_amber');
    ctx.drawImage(chart, CX, CY);
    for (var i = 0; i < STOPS.length; i++) {
      var s = STOPS[i], on = i === sel;
      var open = s.kind !== 'loc' || !!G.state.save.unlocks[s.id];
      if (s.kind === 'loc') {
        ctx.fillStyle = P[open ? 'bone' : 'fog_mid']; ctx.fillRect(s.x - 2, s.y - 2, 5, 5);
        if (open) { ctx.fillStyle = P.night_ink; ctx.fillRect(s.x - 1, s.y - 1, 3, 3); }
      } else ctx.drawImage(mark('house'), s.x - 7, s.y - 10);
      if (s.id === hereId()) ctx.drawImage(mark('boat'), s.x - 6, s.y - 18);
      var name = names[i], lx = labelX(i), ly = s.y + (s.ry || 8) + 6;
      if (on) { ctx.fillStyle = P.rust_dark; ctx.fillRect(lx - 4, ly - 2, nameW[i] + 8, 13); ctx.fillStyle = P.signal_amber; ctx.fillRect(lx - 4, ly - 2, 1, 13); }
      else { ctx.globalAlpha = 0.8; ctx.fillStyle = P.night_ink; ctx.fillRect(lx - 3, ly - 2, nameW[i] + 6, 13); ctx.globalAlpha = 1; } // Phase 133: a plate, so a name over a lake's outline stays readable
      F.bold(ctx, name, lx, ly, on ? 'signal_amber' : (open ? 'bone' : 'fog_mid'));
    }
    // Phase 66: the brackets slide to the chosen stop.
    var bx = Math.round(cur.x), by = Math.round(cur.y);
    ctx.fillStyle = P.signal_amber;
    ctx.fillRect(bx - 10, by - 10, 6, 2); ctx.fillRect(bx + 5, by - 10, 6, 2); ctx.fillRect(bx - 10, by - 10, 2, 5); ctx.fillRect(bx + 9, by - 10, 2, 5);
    ctx.fillRect(bx - 10, by + 9, 6, 2); ctx.fillRect(bx + 5, by + 9, 6, 2); ctx.fillRect(bx - 10, by + 6, 2, 5); ctx.fillRect(bx + 9, by + 6, 2, 5);
    lay();
    var c = U.begin(ctx), x = CARD[0], y = CARD[1];                                  // Phase 90: the card on the UI layer
    if (info.small === 'bare') { U.frame(c, x, y - U.TAB, CARD[2], CARD[3] + U.TAB, ''); }   // Phase 147: no tab; the frame's body is the card
    else U.frame(c, x, y, CARD[2], CARD[3], info.name);
    var nl = U.touch() ? info.shown : 3;
    var ty = info.small === 'bare' ? y + U.PAD + 1 : U.top(y);
    for (i = 0; i < info.lines.length && i < nl; i++) F.drawText(c, info.lines[i], U.left(x), ty + i * U.ROW, info.key === 'rust' ? 'rust_hi' : 'fog_light');
    if (U.touch()) {                                                                  // a thumb's button: go (or buy); the ESC key closes
      if (info.hint) U.button(c, goWord(), GO_B[0], GO_B[1], GO_B[2], GO_B[3], G.core.input.held('action') ? 2 : 1);
      if (SHUT_B[2]) U.button(c, 'CLOSE', SHUT_B[0], SHUT_B[1], SHUT_B[2], SHUT_B[3], 0);
    } else {
      var hx = U.left(x), hy = y + CARD[3] - U.PAD - U.KEY_H;
      if (info.hint) hx += U.hint(c, 'SPACE', info.hint, hx, hy);
      U.hint(c, 'M', 'close', hx, hy);
    }
    G.core.view.begin(ctx, true);
    if (phase === 'out') { M.dim(ctx, t / FADE); ff(ctx, t / FADE, false); }
  }
  // Phase 147: on a phone the buy button names the price (the small card has no room for the line that does).
  var goTxt = '', goFor = '';
  function goWord() {
    if (info.hint !== 'pay and travel') return GO_WORDS[info.hint] || 'GO';
    var id = STOPS[sel].id;
    if (goFor !== id) { goFor = id; goTxt = 'PAY ' + G.data.locations[id].cost + 'c'; }
    return goTxt;
  }
  var GO_WORDS = { 'go in': 'GO IN', travel: 'TRAVEL', 'pay and travel': 'BUY & GO' };

  // Phase 59.2: a touch on the map. A stop (its mark or its name) by the row rule: the first
  // tap selects it, a tap on the selected stop goes; the card's SPACE hint goes too, its M
  // hint closes. Anywhere else (and while travelling), nothing.
  // Phase 147: on the UI layer the card comes first (a tap on it never reaches a stop under
  // it); on a phone a tap picks the nearest stop within a thumb's reach (STOP_CSS), its mark
  // or its name.
  var STOP_CSS = 26;
  function tap(gx, gy) {
    if (phase !== 'map') return 'none';
    var U = G.ui.panel, i;
    lay();
    var ux = U.ux(gx), uy = U.uy(gy);                                              // Phase 90: the card is in UI px
    if (U.on() && U.inside(CARD, ux, uy)) {
      if (U.touch()) {
        if (info.hint && U.inside(GO_B, ux, uy)) return 'action';
        if (SHUT_B[2] && U.inside(SHUT_B, ux, uy)) return 'back';
        return 'none';
      }
      var hx = U.left(CARD[0]), hy = CARD[1] + CARD[3] - U.PAD - U.KEY_H;
      if (uy >= hy - 2 && uy < hy + U.KEY_H + 2) {
        if (info.hint) { var w = U.hintW('SPACE', info.hint); if (ux >= hx && ux < hx + w) return 'action'; hx += w; }
        if (ux >= hx && ux < hx + U.hintW('M', 'close')) return 'back';
      }
      return 'none';
    }
    var best = -1, bd = 1e9, reach = U.touch() ? STOP_CSS / U.layer.gameCss : 0;
    for (i = 0; i < STOPS.length; i++) {
      var s = STOPS[i], lx = labelX(i), ly = s.y + (s.ry || 8) + 6;
      var dm = Math.max(0, Math.abs(gx - s.x) - 10, Math.abs(gy - s.y) - 11) + 0.01 * Math.hypot(gx - s.x, gy - s.y);
      var dn = Math.max(0, lx - 4 - gx, gx - (lx + nameW[i] + 4), ly - 2 - gy, gy - (ly + 11));
      var d = Math.min(dm, dn);
      if (d <= reach && d < bd) { bd = d; best = i; }
    }
    if (best >= 0) {
      if (best !== sel) { sel = best; describe(); return 'none'; }
      return 'action';
    }
    if (!U.on()) {
      var hx2 = U.left(CARD[0]), hy2 = CARD[1] + CARD[3] - U.PAD - U.KEY_H;
      if (gy >= hy2 - 2 && gy < hy2 + U.KEY_H + 2) {
        if (info.hint) { var w2 = U.hintW('SPACE', info.hint); if (gx >= hx2 && gx < hx2 + w2) return 'action'; hx2 += w2; }
        if (gx >= hx2 && gx < hx2 + U.hintW('M', 'close')) return 'back';
      }
    }
    return 'none';
  }
  // Phase 147 (tools/touch.js): the stops as UI-px rects, the card and its buttons, and the
  // stops the card hides (none should be).
  function probe() {
    lay();
    var hid = [];
    for (var i = 0; i < SR_N; i++) if (G.ui.panel.on() && meets(SR[i], CARD[0], CARD[1], CARD[2], CARD[3])) hid.push(STOPS[i].id);
    return { sel: STOPS[sel].id, card: CARD.slice(), go: info.hint ? GO_B.slice() : null, shut: SHUT_B[2] ? SHUT_B.slice() : null, escFree: escFree, hidden: hid,
      stops: STOPS.map(function (s, k) { return { id: s.id, x: G.ui.panel.ux(s.x), y: G.ui.panel.uy(s.y), r: SR_N ? SR[k].slice() : null }; }) };
  }

  return {
    native: true, CARD: CARD, tap: tap, probe: probe,
    // The on-screen ESC key keeps off what is open (8.4 #38): the chart's panel.
    rects: function () { lay(); return G.ui.panel.on() ? RECTS : MAP_RECTS; },
    open: open, update: update, draw: draw, STOPS: STOPS, verdict: verdict, stocked: stocked,
    // dbg: travel to a stop id through the same path as the menu (fade included).
    travel: function (id) {
      for (var i = 0; i < STOPS.length; i++) if (STOPS[i].id === id) { sel = i; describe(); return go(STOPS[i]); }
      return false;
    },
    info: function () { return info; },
    // Phase 66 (dbg.mapNav): every stop reached from every other by the arrows, and every
    // arrow press landing on a stop that lies that way.
    nav: function () {
      var D = [[1, 0], [-1, 0], [0, 1], [0, -1]], bad = [], reach = 0, i, j;
      for (i = 0; i < STOPS.length; i++) {
        var seen = {}, q = [i]; seen[i] = 1;
        while (q.length) { var a = q.shift(); for (j = 0; j < 4; j++) { var n = toward(a, D[j][0], D[j][1]); if (n >= 0) { if ((STOPS[n].x - STOPS[a].x) * D[j][0] + (STOPS[n].y - STOPS[a].y) * D[j][1] <= 0) bad.push(STOPS[a].id + '>' + STOPS[n].id); if (!seen[n]) { seen[n] = 1; q.push(n); } } } }
        if (Object.keys(seen).length === STOPS.length) reach++;
      }
      return { stops: STOPS.length, reachAll: reach === STOPS.length, wrongWay: bad, ok: reach === STOPS.length && !bad.length };
    },
    last: function () { return { dest: lastDest, ms: lastMs }; },
    busy: function () { return phase !== 'map'; }
  };
})();

if (G.core.debug) G.core.debug.addLine(function () {
  var l = G.ui.map.last();
  return 'map last travel ' + (l.dest || '-') + (l.dest ? ' ' + l.ms.toFixed(1) + ' ms' : '');
});
