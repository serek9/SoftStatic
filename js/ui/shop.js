var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The bait shop (9.4, V9, V10.7), drawn at 640×360, a scene reached from the map. Since
// Phase 36 (PLAN_SHOP.md) it is a small room you walk into (js/ui/shop_room.js), as a
// building is in a retro Pokémon game: the fisher walks it tile by tile, the dog follows, and
// what he faces is what Space talks to. Phase 37: Rusty, behind his counter, talks in a text
// box along the bottom (one line per visit, data/dialogue.js), then offers Buy, Talk or
// Leave; Buy opens the item window: the shelf as a list, the chosen item's name, effect and
// price in the box, Space to buy (or to put a bait on the hook). Time passes here and unease
// drains (V10.1). Esc or M goes back out, or the door.
G.ui = G.ui || {};
G.ui.shop = (function () {
  var S = G.gfx.sprites, P = S.PALETTE, F = S.fine, M = G.ui.menu, E = G.sim.economy, A = G.gfx.paint;
  var px = A.px, box = A.box, blob = A.blob, limb = A.limb, tone = A.tone, line = A.line, slab = A.slab;

  // Shelves (the panel's tabs). kind: a gear kind for economy.buy, or 'bait' with an id.
  // Phase 43: the rack holds every rod (kind 'rod' with its index: buy it, or take one you own
  // in hand), and a case holds the lures (sold like the baits).
  var SHELVES = [
    [{ kind: 'rod', id: 0, icon: 'rod' }, { kind: 'rod', id: 5, icon: 'rod' }, { kind: 'rod', id: 1, icon: 'rod' }, { kind: 'rod', id: 2, icon: 'rod' },
     { kind: 'rod', id: 3, icon: 'rod' }, { kind: 'rod', id: 4, icon: 'rod' }, { kind: 'reel', icon: 'reel' }, { kind: 'line', icon: 'line' },
     { kind: 'lineType', id: 'mono', icon: 'line' }, { kind: 'lineType', id: 'fluoro', icon: 'line' }, { kind: 'lineType', id: 'braid', icon: 'line' }, // Phase 53: the spools
     { kind: 'snow', icon: 'sled' }, { kind: 'rod', id: 6, icon: 'rod' }, { kind: 'rod', id: 7, icon: 'rod' }], // Phase 80: the Snow Machine and the ice rods
    [{ kind: 'bait', id: 'worm', icon: 'worm' }, { kind: 'bait', id: 'cricket', icon: 'cricket' },
     { kind: 'bait', id: 'minnow', icon: 'minnow' }, { kind: 'bait', id: 'unlabelled', icon: 'jar' }],
    [] // Phase 69: the case holds data/gear.js's 23 lures, filled below
  ];
  (function () {
    var l = G.data.gear.lures;
    for (var i = 0; i < l.length; i++) SHELVES[2].push({ kind: 'bait', id: l[i].id, icon: 'lure' }); // Phase 73: its own art (G.gfx.luregen)
  })();
  var SWIM_SAYS = { mid: 'Spins in mid water as you reel.', dive: 'Floats, and dives when reeled.',
    top: 'Stays on top. Tap to make it pop.', lift: 'Sinks fast; jig it up and down.',
    float: 'A worm hung under a float. Watch the float: it dips when they take.', flutter: 'Falls fluttering and flashing; wobbles low as you reel.',
    dropshot: 'A weight on the bottom, a worm hanging over it. Twitch it in place.', wacky: 'A worm hooked in the middle. Sinks slow and level, both ends wiggling.',
    glide: 'Swings side to side in wide slow glides as you reel.', rattle: 'A thin blade. Lift it sharp and it shivers; let it drop.',
    kick: 'A soft fish with a paddle tail that kicks as you reel.' };
  // Phase 53: what Rusty says of each kind of line.
  var LINE_SAYS = {
    mono: 'Stretches, so it forgives a lunge. Fish can see it.',
    fluoro: 'Near invisible under water, and it sinks. Shy fish will not see it. Stiffer: less forgiving.',
    braid: 'No stretch: you feel every touch and the hook sets hard. Strong, but a head shake throws hooks. Fish see it.'
  };
  var TYPE = 48; // characters of speech typed a second

  // Ramps, dark to light.
  var WOOD = ['wood_deep', 'wood_dark', 'wood', 'wood_mid', 'wood_hi', 'wood_lit'];
  var CANVAS = ['reed', 'reed_hi', 'paper_dark', 'paper', 'bone'];
  var STONE = ['ink', 'stone_dark', 'stone', 'stone_hi', 'stone_lit'];
  var ENAMEL = ['moss_dark', 'moss', 'moss_hi', 'moss_lit'];
  var CUP = ['paper_dark', 'paper', 'bone', 'cream'];
  var RUST = ['rust_dark', 'rust', 'rust_hi', 'flame'];
  var GLOW = ['signal_amber', 'lamp_glow', 'cream'];
  var LINE = ['water_mid', 'water_hi', 'water_foam', 'fog_light'];
  var WORM = ['flesh_dark', 'skin_shadow', 'flesh', 'skin_hi'];
  var BRASS = ['rust', 'leaf_gold', 'brass_hi'];

  // ---- Item icons ---------------------------------------------------------------------------
  // Each is painted for a 32×32 cell scaled by s (1 on the tiles and tabs, 2 in the detail
  // box), so both sizes are painted at their own resolution. Lit from the top left.
  var ICONS = {
    rod: function (c, s) {
      limb(c, 7 * s, 26 * s, 28 * s, 4 * s, 0.7 * s, WOOD, 0.1);
      limb(c, 3 * s, 30 * s, 9 * s, 24 * s, 1.9 * s, CANVAS, 0.1);                 // the cork grip
      box(c, 'stone_hi', 10 * s, 22 * s, 2 * s, 2 * s);                             // reel seat
      blob(c, 13 * s, 25.5 * s, 2.4 * s, 2.4 * s, STONE);
      line(c, 'ink', 13 * s, 25 * s, 16 * s, 26 * s);
      for (var g = 0; g < 3; g++) px(c, 'stone_lit', ((12 + g * 5) * s) | 0, ((20 - g * 4.3) * s) | 0);
      line(c, 'fog_light', 28 * s, 4 * s, 29 * s, 5 * s); line(c, 'fog_light', 29 * s, 5 * s, 29 * s, 19 * s);
      line(c, 'stone_lit', 29 * s, 19 * s, 29 * s, 23 * s); line(c, 'stone_lit', 29 * s, 23 * s, 27 * s, 23 * s); line(c, 'stone_lit', 27 * s, 23 * s, 26 * s, 21 * s);
    },
    reel: function (c, s) {
      box(c, 'stone', 8 * s, 3 * s, 11 * s, 2 * s); box(c, 'stone_lit', 8 * s, 3 * s, 11 * s, 1);
      limb(c, 13 * s, 5 * s, 13 * s, 9 * s, 1.3 * s, STONE);
      blob(c, 13 * s, 17 * s, 9 * s, 8.5 * s, STONE, { rim: 0.3 });
      blob(c, 13 * s, 17 * s, 6.5 * s, 6 * s, LINE, { rim: 0.2 });
      for (var r = 0; r < 4; r++) line(c, 'water_hi', 8 * s, (13 + r * 2.5) * s, 18 * s, (13 + r * 2.5) * s);
      blob(c, 13 * s, 17 * s, 2.4 * s, 2.4 * s, STONE, { bias: 0.1 });
      limb(c, 15 * s, 17 * s, 26 * s, 17 * s, 0.9 * s, STONE, 0.1);
      blob(c, 27 * s, 17 * s, 2.6 * s, 2.6 * s, WOOD, { bias: 0.15 });
    },
    line: function (c, s) {
      blob(c, 16 * s, 25 * s, 12 * s, 3.5 * s, WOOD);
      for (var y = 7 * s; y < 25 * s; y++) for (var x = 7 * s; x < 25 * s; x++) {
        var v = 0.75 - (x - 7 * s) / (18 * s) * 0.6 + (((y / s) | 0) % 2 ? 0.08 : -0.08);
        px(c, tone(LINE, v, x, y), x, y);
      }
      A.box(c, 'paper', 9 * s, 13 * s, 14 * s, 6 * s); box(c, 'cream', 9 * s, 13 * s, 14 * s, 1); box(c, 'paper_dark', 9 * s, 19 * s - 1, 14 * s, 1);
      box(c, 'crimson', 10 * s, 14 * s + 1, 4 * s, 3 * s); box(c, 'wood_dark', 15 * s, 15 * s, 7 * s, 1); box(c, 'wood_dark', 15 * s, 17 * s, 5 * s, 1);
      blob(c, 16 * s, 7 * s, 12 * s, 3.5 * s, WOOD, { bias: 0.15 });
      blob(c, 16 * s, 7 * s, 3 * s, 1.2 * s, STONE);
    },
    worm: function (c, s) {
      for (var y = 13 * s; y < 29 * s; y++) {
        var hw = (11 - (y / s - 13) * 0.22) * s;
        for (var x = -hw; x <= hw; x++) px(c, tone(CUP, 0.85 - (x / hw + 1) * 0.4 + (y / s > 27 ? -0.3 : 0), 16 * s + x, y), (16 * s + x) | 0, y);
      }
      box(c, 'crimson', 8 * s, 19 * s, 16 * s, 3 * s); box(c, 'rust_hi', 8 * s, 19 * s, 16 * s, 1);
      blob(c, 16 * s, 13 * s, 11 * s, 2.6 * s, ['wood_deep', 'wood_dark', 'wood'], { bias: -0.1 });
      limb(c, 9 * s, 12 * s, 12 * s, 6 * s, 1.2 * s, WORM, 0.1); limb(c, 12 * s, 6 * s, 15 * s, 9 * s, 1.2 * s, WORM, 0.1);
      limb(c, 19 * s, 13 * s, 21 * s, 5 * s, 1.2 * s, WORM, 0.1); limb(c, 21 * s, 5 * s, 24 * s, 7 * s, 1.2 * s, WORM, 0.1);
    },
    cricket: function (c, s) {
      box(c, 'ink', 6 * s, 9 * s, 20 * s, 16 * s);
      blob(c, 15 * s, 18 * s, 5 * s, 2.6 * s, ENAMEL, { bias: 0.1 }); blob(c, 20 * s, 17 * s, 2 * s, 2 * s, ENAMEL);
      line(c, 'moss_hi', 11 * s, 18 * s, 8 * s, 22 * s); line(c, 'moss_hi', 14 * s, 19 * s, 12 * s, 23 * s); line(c, 'moss_hi', 21 * s, 16 * s, 25 * s, 12 * s);
      for (var y = 9 * s; y < 25 * s; y++) for (var x = 6 * s; x < 26 * s; x++) if ((x + y) % (2 * s) === 0 || (x - y + 64) % (2 * s) === 0) px(c, (x + y) % (4 * s) ? 'stone' : 'stone_hi', x, y);
      slab(c, 4 * s, 7 * s, 24 * s, 3 * s, WOOD); slab(c, 4 * s, 24 * s, 24 * s, 3 * s, WOOD);
    },
    minnow: function (c, s) {
      for (var a = 0; a <= 16; a++) { var t = a / 16 * Math.PI; px(c, 'stone_hi', (16 * s + Math.cos(t) * 11 * s) | 0, (10 * s - Math.sin(t) * 7 * s) | 0); }
      for (var y = 10 * s; y < 28 * s; y++) {
        var hw = (12 - (y / s - 10) * 0.18) * s;
        for (var x = -hw; x <= hw; x++) px(c, tone(STONE, 0.9 - (x / hw + 1) * 0.42 + ((((y / s) | 0) === 15 || ((y / s) | 0) === 23) ? -0.2 : 0), 16 * s + x, y), (16 * s + x) | 0, y);
      }
      blob(c, 16 * s, 10 * s, 12 * s, 2.6 * s, LINE, { bias: 0.1, rim: 0 });
      blob(c, 13 * s, 10 * s, 3.5 * s, 1.2 * s, ['stone_hi', 'fog_light', 'cream'], { bias: 0.2 }); px(c, 'ink', (11 * s) | 0, (10 * s) | 0);
      line(c, 'fog_light', 16 * s, 10 * s, 18 * s, 9 * s); line(c, 'fog_light', 16 * s, 10 * s, 18 * s, 11 * s);
    },
    // Phase 80: the Snow Machine: a red cowl and windscreen over a ski, the track behind.
    sled: function (c, s) {
      slab(c, 4 * s, 22 * s, 22 * s, 4 * s, STONE);                                   // the track
      for (var k = 0; k < 5; k++) box(c, 'ink', (6 + k * 4) * s, 25 * s, s, s);
      blob(c, 17 * s, 18 * s, 10 * s, 4.5 * s, RUST, { bias: 0.15 });                 // the cowl
      box(c, 'wood_dark', 8 * s, 15 * s, 9 * s, 2 * s); box(c, 'wood', 8 * s, 15 * s, 9 * s, 1);    // the seat
      line(c, 'fog_light', 23 * s, 11 * s, 26 * s, 15 * s); line(c, 'ice_hi', 22 * s, 12 * s, 25 * s, 16 * s); // the windscreen
      line(c, 'stone_lit', 22 * s, 27 * s, 30 * s, 27 * s); line(c, 'stone_lit', 30 * s, 27 * s, 31 * s, 25 * s); // the ski
      limb(c, 25 * s, 21 * s, 25 * s, 27 * s, 0.8 * s, STONE);
    },
    jar: function (c, s) {
      for (var y = 9 * s; y < 29 * s; y++) for (var x = 6 * s; x < 26 * s; x++) {
        var nx = (x - 16 * s) / (10 * s), edge = Math.abs(nx) > 0.86 || y > 28 * s - 2;
        if ((y < 10 * s || y > 28 * s - 1) && Math.abs(nx) > 0.8) continue;
        px(c, edge ? 'fog_mid' : tone(['blood', 'crimson'], 0.55 - nx * 0.4 - (y - 9 * s) / (40 * s), x, y), x, y);
      }
      box(c, 'fog_light', 9 * s, 12 * s, 1 * s, 13 * s); box(c, 'cream', 9 * s, 13 * s, 1, 4 * s);
      slab(c, 7 * s, 4 * s, 18 * s, 5 * s, STONE);
      for (var r = 0; r < 3; r++) box(c, 'stone_dark', 8 * s, (5.5 + r * 1.3) * s, 16 * s, 1);
      blob(c, 19 * s, 18 * s, 1.8 * s, 1.6 * s, ['paper_dark', 'bone', 'cream'], { bias: 0.2 }); px(c, 'ink', (19 * s) | 0, (18 * s) | 0);
    }
  };
  var iconCache = {}, coin = null;
  // The coin beside the balance: brass, a lit edge, a stamped centre (8×8).
  function paintCoin(c) { A.reset(); blob(c, 4, 4, 3.6, 3.6, BRASS, { bias: 0.1, rim: 0 }); box(c, 'rust', 3, 3, 2, 2); px(c, 'brass_hi', 2, 2); }
  // An item's icon. Phase 73: a lure's is its own art (G.gfx.luregen), painted at the list's
  // size (LURE_ROW) rather than scaled; the item panel shows it at its native size.
  var LURE_ROW = [16, 14];
  function icon(it, s) {
    if (it.icon === 'lure') return G.gfx.luregen.iconImg(it.id, LURE_ROW[0] * s, LURE_ROW[1] * s);
    var key = it.icon + s;
    if (!iconCache[key]) iconCache[key] = G.gfx.bake.layer(32 * s, 32 * s, function (c) { A.reset(); ICONS[it.icon](c, s); });
    return iconCache[key];
  }

  // ---- Dialogue (pure: no DOM) ------------------------------------------------------------

  // One line for this visit. Counts the visit and marks a special line as said. Returns a
  // line from D.special, or {id: '', kind: 'small', text} for small talk.
  function pickLine(save, D, hour) {
    var f = save.flags, v = ++f.shopVisits, last = 0, id, i;
    for (id in f.lines) if (f.lines[id] > last) last = f.lines[id];
    if (v - last >= D.gap) {
      for (i = 0; i < D.special.length; i++) {
        var s = D.special[i];
        if (f.lines[s.id] || v < s.after || (s.night && G.sim.clock.isGrey(hour))) continue;
        f.lines[s.id] = v; // the visit it was said on
        return s;
      }
    }
    return { id: '', kind: 'small', text: D.small[(v * 4) % D.small.length] };
  }

  // What the keeper actually says: reversed lines run backwards, repeated lines twice.
  function spoken(line) {
    if (line.kind === 'reverse') return [line.text.split('').reverse().join('')];
    if (line.kind === 'repeat') return [line.text, line.text];
    return [line.text];
  }

  // ---- Scene ----------------------------------------------------------------------------
  var row = 0, col = 0, t = 0, line_ = null;
  var R = G.ui.shopRoom, walk = null, faced = '';
  var RETRIEVE_OF = { dive: 'steady', mid: 'steady', glide: 'steady', lift: 'stopgo', flutter: 'stopgo', top: 'top', dropshot: 'slow', wacky: 'slow' }; // Phase 88.4: how each is worked
  var txt = { name: [], icon: '', price: '', desc: [], status: [], msg: [], msgKey: 'fog_light', coins: '', pos: '', posSel: -1, posLen: -1 }, lastCoins = -1;
  var uneaseIn = { loc: 'fog', still: true, atShop: true };
  // Phase 37: what is open over the room: '' (walking), 'box' (Rusty talking), 'choice'
  // (Buy, Talk, Leave) or 'items' (the item window); the list it shows and the choice.
  var open = '', pages = [], page = 0, typed = 0, crimson = false, choice = 0, list = [], sel = 0, from = '';
  var CHOICES = ['BUY', 'TALK', 'LEAVE'];
  var BOX = { x: 24, y: 290, w: 592, h: 62 }, CH = { x: 488, y: 196, w: 128, h: 88 };
  // Phase 46: the item window's two panels at the top right (the list, the chosen item), and
  // the list's title for each shelf.
  var LIST = { x: 392, y: 8, w: 240, h: 140, rowH: 16, rows: 6 }, ITEM = { x: 392, y: 154, w: 240, h: 110 }; // Phase 148: room for two lines of its state
  // 8.4 #38: the panels open now, for the on-screen ESC key to keep off (with their tabs).
  var BOX_R = [BOX.x, BOX.y - 13, BOX.w, BOX.h + 13], CH_R = [CH.x, CH.y - 13, CH.w, CH.h - 1];
  var LIST_R = [LIST.x, LIST.y, LIST.w, LIST.h], ITEM_R = [ITEM.x, ITEM.y, ITEM.w, ITEM.h];
  var R_NONE = [], R_BOX = [BOX_R], R_CHOICE = [BOX_R, CH_R], R_ITEMS = [LIST_R, ITEM_R];
  // Phase 90: on the UI layer the box, the choice and the item window are laid out on the
  // picture there (a PC at the normal text size keeps the numbers above); rows grow for a thumb.
  var lv = -1, CH_ROW = 22, FOOT = 16, DESC = 4; // Phase 148: DESC, the description's lines in the item panel
  function lay() {
    var U = G.ui.panel;
    if (lv === U.ver()) return;
    lv = U.ver();
    if (U.on()) {
      var p = U.pic(), rh = Math.max(16, U.rowH());
      BOX.w = p[2] - 32; BOX.x = p[0] + 16; BOX.h = 62; BOX.y = p[1] + p[3] - 8 - BOX.h;
      CH_ROW = Math.max(22, U.rowH() + 2); CH.w = 128; CH.h = 3 * CH_ROW + 18; CH.x = BOX.x + BOX.w - CH.w; CH.y = BOX.y - U.TAB - 8 - CH.h + 14; // Phase 148: the body holds the three rows (it was short by a row's part on a phone)
      // Phase 147 (PLAN_UX.md round 7): the list's foot (it pages, or turns the shelf) is a
      // thumb's height on a phone; on a screen too short for the list over the item (a
      // foldable's cover, large text) the item stands beside the list, both on the screen.
      FOOT = U.touch() ? Math.max(16, U.fromCss(26)) : 16;
      var VH = U.VH(), VW = U.VW(), insL = U.layer.insL, insR = U.layer.insR;
      LIST.w = 240; LIST.x = Math.min(p[0] + p[2] - 8, VW - insR - 4) - LIST.w; LIST.y = p[1] + 8; LIST.rowH = rh;
      // Phase 148 (PLAN_UX.md round 8): the item beside the list when there is room for it (at
      // least 200 UI px) and that shows more rows than the item under the list; the list then
      // runs the screen's height, up to 10 rows.
      var fixed = U.TAB + U.PAD + FOOT, stacked = Math.floor((Math.min(p[3], VH - p[1]) - 16 - 110 - 6 - fixed) / rh);
      var right = LIST.x + LIST.w, room = right - 6 - (insL + 4);
      if (room < 480 && room >= 416) { LIST.w = Math.max(216, room - 200); LIST.x = right - LIST.w; } // a little narrower, so the item fits beside it
      var sideW = Math.min(240, LIST.x - 6 - (insL + 4)), sideY = Math.max(4, p[1] + 4), side = Math.floor((VH - sideY - 4 - fixed) / rh);
      ITEM.h = 110; DESC = 4;
      if (sideW >= 200 && side > Math.min(8, stacked) && side >= 2) {
        LIST.y = sideY; LIST.rows = Math.min(10, side); LIST.h = fixed + LIST.rows * rh;
        ITEM.w = sideW; ITEM.x = LIST.x - 6 - ITEM.w; ITEM.y = LIST.y; DESC = Math.max(4, Math.min(6, Math.floor((VH - ITEM.y - 4 - 62) / U.ROW))); ITEM.h = 62 + DESC * U.ROW;
      } else if (stacked >= 3) {
        LIST.w = 240; LIST.x = right - 240; LIST.rows = Math.min(8, stacked); ITEM.x = LIST.x; ITEM.w = 240;
        LIST.h = fixed + LIST.rows * rh; ITEM.y = LIST.y + LIST.h + 6;
      } else {
        LIST.w = 240; LIST.x = right - 240; LIST.y = sideY; ITEM.w = 240; ITEM.x = LIST.x; LIST.rows = Math.max(1, Math.min(2, Math.floor((VH - LIST.y - 8 - ITEM.h - fixed) / rh))); LIST.h = fixed + LIST.rows * rh; ITEM.y = LIST.y + LIST.h + 4;
      }
    } else {
      BOX.x = 24; BOX.y = 290; BOX.w = 592; BOX.h = 62; CH.x = 488; CH.y = 196; CH.w = 128; CH.h = 3 * 22 + 18; CH_ROW = 22;
      FOOT = 16; LIST.x = 392; LIST.y = 8; LIST.w = 240; LIST.h = 140; LIST.rowH = 16; LIST.rows = 6; ITEM.x = 392; ITEM.y = 154; ITEM.w = 240; ITEM.h = 110;
    }
    BOX_R[0] = BOX.x; BOX_R[1] = BOX.y - 13; BOX_R[2] = BOX.w; BOX_R[3] = BOX.h + 13;
    CH_R[0] = CH.x; CH_R[1] = CH.y - 13; CH_R[2] = CH.w; CH_R[3] = CH.h - 1;
    LIST_R[0] = LIST.x; LIST_R[1] = LIST.y; LIST_R[2] = LIST.w; LIST_R[3] = LIST.h;
    ITEM_R[0] = ITEM.x; ITEM_R[1] = ITEM.y; ITEM_R[2] = ITEM.w; ITEM_R[3] = ITEM.h;
    if (open === 'items' && list.length) describe();                                // Phase 148: the words wrapped again for the new width
  }
  var TITLES = { rusty: 'BUY', rack: 'THE RACK', gear: 'GEAR', worms: 'WORMS', crickets: 'CRICKETS', tank: 'THE TANK', jar: 'THE JAR', lures: 'LURES' };
  var rusty = { face: 'down', fr: 3 };
  // Phase 38: the shelves he can face, and their items ([shelf, item] in SHELVES); what they
  // show: the gear he has, and the minnows and crickets left after what he bought this visit
  // (the shop's stock is endless in the sim; the tank and the crate are full again next visit).
  var SHELF_ITEMS = { rack: [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4], [0, 5], [0, 6], [0, 7], [0, 8], [0, 9], [0, 10], [0, 11], [0, 12], [0, 13]], worms: [[1, 0]], crickets: [[1, 1]], tank: [[1, 2]], jar: [[1, 3]],
    lures: [] };
  (function () { for (var i = 0; i < SHELVES[2].length; i++) SHELF_ITEMS.lures.push([2, i]); })(); // Phase 69: all 23
  var ALL = []; (function () { for (var r = 0; r < SHELVES.length; r++) for (var c = 0; c < SHELVES[r].length; c++) ALL.push([r, c]); })();
  // Phase 96.3: a 'Buy 5' row under each lure in a list (a shelf of its own, never in a room's
  // shelves): five packs at once.
  var FIVE = 5, FIVE_ROW = SHELVES.length;
  SHELVES.push(SHELVES[2].map(function (l) { return { kind: 'five', id: l.id, icon: 'lure' }; }));
  function withFives(entries) {
    var out = [];
    for (var i = 0; i < entries.length; i++) { out.push(entries[i]); if (entries[i][0] === 2) out.push([FIVE_ROW, entries[i][1]]); }
    return out;
  }
  // Phase 133 (PLAN_UX.md): Rusty's Buy as shelves by kind instead of one list of 64; A/D (or
  // a tap on the list's foot) turns the shelf. The shelf last looked at is kept for the visit.
  var TABS = [
    { n: 'RODS', e: [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4], [0, 5], [0, 12], [0, 13]] },
    { n: 'REEL & LINE', e: [[0, 6], [0, 7], [0, 8], [0, 9], [0, 10]] },
    { n: 'LURES', e: SHELF_ITEMS.lures },
    { n: 'BAIT', e: [[1, 0], [1, 1], [1, 2], [1, 3]] },
    { n: 'GEAR', e: [[0, 11]] }
  ], tab = 0;
  function showTab(d) { tab = (tab + (d || 0) + TABS.length) % TABS.length; showItems(TABS[tab].e, 'rusty'); G.ui.panel.kick(); }
  var stock = { rod: 0, minnows: 7, crickets: 6 }, packs = { minnow: 0, cricket: 0 };
  // Phase 39: the hour and the light for the room (the lake's: Fogbound's drizzle and fog),
  // and the strange: at Fogbound's unease 0.4 or more, now and then and one at a time, the
  // clock running back for 3 s or a figure on the far shore in the window for 6 s; at 0.6 or
  // more, half the time, Rusty facing the wall when you come in, until you speak to him.
  // Quiet, short, never in the way (§0.14). G.vrng: presentation only.
  var env = { hour: 0, night: 0, grey: 0, rain: 0, fog: 0, strange: '', st: 0, flash: 0 };
  var odd = { kind: '', t: 0, len: 0, cool: 20, wall: false, seen: { clock: 0, figure: 0, wall: 0 } };
  var ODD_LEN = { clock: 3, figure: 6 };
  function shopUnease() { return G.sim.unease.get(G.state.save, 'fog'); }
  function envStep(dt) {
    var save = G.state.save, sc = G.scene.sailing, L = sc.light(G.sim.clock.wrap(save.clock));
    env.hour = save.clock; env.night = L.night; env.grey = L.grey;
    sc.stormTick(dt);                                    // Phase 55: the storm goes on outside, its thunder heard in here
    env.rain = sc.rain(); env.fog = sc.fogAlpha(); env.flash = sc.flash();
    var u = shopUnease();
    if (odd.kind) {
      odd.t += dt;
      if (odd.t >= odd.len) { odd.kind = ''; odd.cool = 40 + 40 * G.vrng.next(); }
    } else if (u >= 0.4) {
      odd.cool -= dt;
      if (odd.cool <= 0) { odd.kind = G.vrng.next() < 0.5 ? 'clock' : 'figure'; odd.t = 0; odd.len = ODD_LEN[odd.kind]; odd.seen[odd.kind]++; }
    }
    env.strange = odd.kind; env.st = odd.kind ? odd.t / odd.len : 0;
  }

  function stockStep() {
    var g = G.state.save.gear;
    stock.rods = g.rods;
    stock.minnows = Math.max(1, 7 - 2 * packs.minnow); stock.crickets = Math.max(1, 6 - 2 * packs.cricket);
  }

  function item() { return SHELVES[row][col]; }

  function pct(r) { return Math.round((r - 1) * 100); }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  var ACTION = ['slow', 'moderate', 'moderate fast', 'fast', 'extra fast'];

  // Fills txt for the selected item: what it is, what it costs, what it does, and its state.
  function describe() {
    var it = item(), save = G.state.save, g = G.data.gear, desc = '', next, cur, name = '', status = '';
    txt.price = '';
    if (it.kind === 'five') { // Phase 96.3: five packs of the lure above
      var fb = E.baitById(it.id, G.data);
      name = fb.name + ', five packs'; txt.price = FIVE * fb.pack * fb.cost + 'c';
      desc = FIVE * fb.pack + ' ' + fb.name + (FIVE * fb.pack === 1 ? '' : 's') + ' in one go, for when the line snaps.';
      status = 'You have ' + (save.baits[fb.id] || 0) + '.';
    } else if (it.kind === 'snow') { // Phase 80: the Snow Machine
      var sn = g.snow;
      name = sn.name;
      desc = 'Fast over the ice, with a box sled for the dog. Comes with an Ice Rod. Takes you out on Tamarack Lake.';
      if (!save.gear.snow) txt.price = sn.cost + 'c';
      status = save.gear.snow ? 'Yours. It waits by the ice.' : (save.flags.seaSeen ? 'The ice is open to you.' : 'The ice opens once you have been out to sea.');
    } else if (it.kind === 'rod') { // Phase 43: one rod of the rack
      var rd = g.rods[it.id], hand = rd.ice ? save.gear.iceRod : save.gear.rod, inHand = g.rods[hand], own = E.ownsRod(save, it.id);
      name = rd.name;
      desc = cap(rd.power) + ', ' + ACTION[rd.action] + ' action. Holds fish up to ' + rd.maxMass + ' kg' +
        (rd.ice ? ', sizes ' + rd.sizes[0] + '-' + rd.sizes[rd.sizes.length - 1] + '. Jigs through the ice; works only there.' :
        (rd.smallBoost > 1 ? '; small fish come to it.' : (rd.smallHook < 0.9 ? '; small mouths tear free of it.' : '.')));
      if (!own && !rd.grant) txt.price = rd.cost + 'c';
      if (rd.grant && !own) status = 'Comes with the Snow Machine.';
      else if (rd.need === 'iceAll' && !own && !E.iceAll(save, G.data)) status = 'For someone who has caught every fish under the ice.';
      else status = hand === it.id ? (rd.ice ? 'Yours, for the ice.' : 'In your hands.') : (own ? 'Yours. Space to take it.' : (inHand ? 'In hand: ' + inHand.name + '.' : ''));
    } else if (it.kind === 'lineType') { // Phase 53: a spool of a line type
      var lt = E.lineTypeById(it.id, G.data), ownL = E.ownsLineType(save, it.id);
      name = lt.name;
      desc = LINE_SAYS[lt.id];
      if (!ownL) txt.price = lt.cost + 'c';
      status = save.gear.lineType === it.id ? 'On your reel.' : (ownL ? 'Yours. Space to spool it on.' : 'On your reel: ' + E.lineTypeById(save.gear.lineType, G.data).name + '.');
    } else if (it.kind === 'reel' || it.kind === 'line') {
      var tiers = g[E.TIERED[it.kind]];
      cur = tiers[save.gear[it.kind]]; next = E.nextItem(save, it.kind, G.data);
      if (!next) { name = cur.name; status = 'In use. Nothing finer on the shelf.'; }
      else {
        name = next.name; txt.price = next.cost + 'c';
        if (it.kind === 'rod') desc = 'Casts ' + pct(next.castMax / cur.castMax) + '% farther and holds fish up to ' + next.maxMass + ' kg (yours: ' + cur.maxMass + ' kg).';
        if (it.kind === 'reel') desc = 'Reels a tired fish in ' + pct(next.speed / cur.speed) + '% faster.';
        if (it.kind === 'line') desc = 'A stronger test, any kind of line. Tension builds ' + Math.round((1 - cur.strength / next.strength) * 100) + '% slower while a fish pulls.';
        status = 'In use: ' + cur.name + '.';
      }
    } else {
      var b = E.baitById(it.id, G.data), have = save.baits[b.id] || 0, on = E.baitInUse(save, G.data).id === b.id;
      name = b.label === false ? '(no label)' : b.name;
      if (b.unlimited) desc = 'Free, and they never run out. Most fish take them.';
      else if (b.swim) { // Phase 43: a lure
        txt.price = b.pack + ' for ' + b.pack * b.cost + 'c';
        desc = SWIM_SAYS[b.vary || b.swim] + ' ' + (G.ui.tips && RETRIEVE_OF[b.swim] ? G.ui.tips.RETRIEVE[RETRIEVE_OF[b.swim]] + ' ' : '') + (b.sizes.length > 1 ? 'Sizes ' + b.sizes[0] + '-' + b.sizes[b.sizes.length - 1] : 'Size ' + b.sizes[0]) + '. Lost if the line snaps.'; // Phase 69: its action and the fish sizes it is made for
      } else {
        txt.price = b.pack + ' for ' + b.pack * b.cost + 'c';
        if (b.label === false) desc = 'No label. The jar is warm.';
        else desc = 'Fish turn up ' + pct(b.attract) + '% sooner.';
      }
      status = (b.unlimited ? '' : 'You have ' + have + '. ') + (on ? 'On the hook.' : '');
    }
    var room = ITEM.w - 2 * G.ui.panel.PAD - F.measureBold(txt.price || '') - 36;     // Phase 148: the title tab beside the price's
    if (it.kind === 'five' && F.measureBold(name) > room) name = name.replace(', five packs', ' x5');
    txt.name = F.measureBold(name) > room ? F.wrap(name, room) : [name];
    txt.icon = it.icon === 'lure' ? it.id : ''; // Phase 73: the lure at its native size, the text beside it
    txt.desc = F.wrap(desc, ITEM.w - 2 * G.ui.panel.PAD - (txt.icon ? G.gfx.luregen.iconImg(txt.icon).width + 6 : 0));
    txt.status = F.wrap(status, ITEM.w - 2 * G.ui.panel.PAD);
  }

  // One row of the item window: the item's name, its price (or its state) and a mark.
  var lab = { name: '', price: '', mark: '' };
  function label(it) {
    var save = G.state.save, g = G.data.gear;
    lab.mark = '';
    if (it.kind === 'five') { var b5 = E.baitById(it.id, G.data); lab.name = '  Buy 5 packs'; lab.price = FIVE * b5.pack * b5.cost + 'c'; return lab; } // Phase 96.3
    if (it.kind === 'snow') { // Phase 80
      lab.name = g.snow.name; lab.price = save.gear.snow ? 'OWNED' : g.snow.cost + 'c';
    } else if (it.kind === 'rod') {
      var rd = g.rods[it.id], own = E.ownsRod(save, it.id);
      lab.name = rd.name; lab.price = own ? 'OWNED' : (rd.grant ? 'WITH SLED' : (rd.need === 'iceAll' && !E.iceAll(save, G.data) ? 'LATER' : rd.cost + 'c'));
      if ((rd.ice ? save.gear.iceRod : save.gear.rod) === it.id) lab.mark = 'ON';
    } else if (it.kind === 'lineType') {
      var lt = E.lineTypeById(it.id, G.data), ownL = E.ownsLineType(save, it.id);
      lab.name = lt.name; lab.price = ownL ? 'OWNED' : lt.cost + 'c';
      if (save.gear.lineType === it.id) lab.mark = 'ON';
    } else if (it.kind === 'reel' || it.kind === 'line') {
      var next = E.nextItem(save, it.kind, G.data);
      if (next) { lab.name = next.name; lab.price = next.cost + 'c'; }
      else { lab.name = g[E.TIERED[it.kind]][save.gear[it.kind]].name; lab.price = 'BEST'; }
    } else {
      var b = E.baitById(it.id, G.data);
      lab.name = b.label === false ? '(no label)' : b.name;
      lab.price = b.unlimited ? 'FREE' : b.pack * b.cost + 'c';
      if (!b.unlimited && save.baits[b.id] > 0) lab.mark = 'x' + save.baits[b.id];
      if (E.baitInUse(save, G.data).id === b.id) lab.mark = 'ON';
    }
    return lab;
  }

  function say(s, key) { txt.msg = s ? F.wrap(s, ITEM.w - 2 * G.ui.panel.PAD) : []; txt.msgKey = key || 'fog_light'; }

  function act() {
    var it = item(), save = G.state.save, r;
    if (it.kind === 'five') { // Phase 96.3: five packs in one action; it goes on the hook
      var b5 = E.baitById(it.id, G.data);
      r = E.buyBait(save, b5.id, FIVE * b5.pack, G.data);
      if (r === E.OK) save.gear.bait = b5.id;
    } else if (it.kind === 'bait') {
      var b = E.baitById(it.id, G.data);
      if (b.unlimited || (save.gear.bait !== b.id && save.baits[b.id] > 0)) { save.gear.bait = b.id; describe(); say('On the hook next cast.'); return; }
      r = E.buyBait(save, b.id, b.pack, G.data);
      if (r === E.OK) { save.gear.bait = b.id; if (packs[b.id] !== undefined) packs[b.id]++; }
    } else if (it.kind === 'rod') { // Phase 43: buy it, or take it in hand if it is yours
      if (E.ownsRod(save, it.id)) { E.useRod(save, it.id, G.data); describe(); G.core.save.autosave('rod'); say('In your hands now.'); return; }
      r = E.buyRod(save, it.id, G.data);
    } else if (it.kind === 'snow') { // Phase 80
      r = E.buySnow(save, G.data);
      if (r === E.MAXED) { describe(); say('It is yours already, out by the ice.'); return; }
    } else if (it.kind === 'lineType') { // Phase 53: buy the spool, or spool on one you own
      if (E.ownsLineType(save, it.id)) { E.useLineType(save, it.id); describe(); G.core.save.autosave('line'); say('Spooled on.'); return; }
      r = E.buyLineType(save, it.id, G.data);
    } else r = E.buy(save, it.kind, G.data);
    describe();
    if (r === E.OK) { G.core.save.autosave('purchase'); say('Thank you kindly.', 'moss_lit'); }
    else if (r === E.POOR) say('Not enough coins.', 'rust_hi');
    else if (r === E.MAXED) say('Nothing finer on the shelf.');
    else if (r === E.LOCKED) say(G.data.gear.rods[it.id] && G.data.gear.rods[it.id].grant ? 'That one comes with the Snow Machine.' : 'Not yet. Catch every fish under the ice first.', 'rust_hi');
  }

  // The visit's line as pages of the text box: up to two lines each; a repeated line is said
  // twice, on its own pages; a reversed one runs backwards in crimson.
  function talk() {
    lay();
    pages.length = 0;
    var said = spoken(line_);
    for (var i = 0; i < said.length; i++) {
      var ls = F.wrap(said[i], BOX.w - 32);
      for (var k = 0; k < ls.length; k += 2) pages.push(ls.slice(k, k + 2));
    }
    crimson = line_.kind === 'reverse';
    page = 0; typed = 0; open = 'box';
  }
  // Phase 64: a line about a thing in the room (the cooler, the cat), in the same box.
  var REMARKS = { cooler: ['Pop, root beer, and one bottle with no label at the back. The compressor knocks twice and settles.', 'The cooler hums a note just under hearing.'],
    cat: ['The cat is asleep on the freezer. It has been asleep on the freezer since you can remember.', 'One ear turns toward you. The rest of the cat does not.'],
    gear: ['Boxes of hooks, a coil of rope, a box of fuses. Nothing for sale on this shelf now.', 'A lava lamp, and dust where something used to stand.'], // Phase 79b: the lantern and the finder are gone
    // 2026-12-25: the fire, the grizzly and the mounted heads.
    fire: ['The fire is low and steady. Nobody has put wood on it while you were here.', 'Warm on your face. The stones tick as they heat, or cool.'],
    bear: ['A grizzly, standing, stuffed a long time ago. The plate gives a year and no place.', 'Its glass eyes hold the fire. You are fairly sure it faced the window before.'],
    heads: ['A deer, a fox, a wolf. Somebody dusts them. They look past you, at the door.', 'You count the heads on the wall. You count them again.'] };
  function remark(id) {
    lay();
    var r = REMARKS[id], ls = F.wrap(r[remarkN++ % r.length], BOX.w - 32);
    pages.length = 0;
    for (var k = 0; k < ls.length; k += 2) pages.push(ls.slice(k, k + 2));
    crimson = false; page = 0; typed = 0; open = 'box'; from = 'thing';
  }
  var remarkN = 0;
  function pageLen() { var n = 0, p = pages[page]; for (var i = 0; i < p.length; i++) n += p[i].length; return n; }

  // Phase 148 (PLAN_UX.md round 8): the list's first shown row is its own (ltop): keys and taps
  // keep the chosen row in view (one row of what follows showing, the Buy 5 row under a lure),
  // a dragging finger or the mouse wheel moves the view and leaves the choice where it is.
  var ltop = 0, ltopSel = -1;
  function view() {
    var rows = LIST.rows, n = list.length;
    if (sel !== ltopSel) {
      var ahead = rows > 2 ? 1 : 0;
      if (sel < ltop) ltop = sel; else if (sel > ltop + rows - 1 - ahead) ltop = sel - rows + 1 + ahead;
      ltopSel = sel;
    }
    ltop = Math.max(0, Math.min(ltop, n - rows));
    return ltop;
  }
  function scrollBy(d) { ltop += d; view(); }
  // The item window over the room, for every shelf (Rusty's Buy) or one shelf (Phase 38).
  function showItems(entries, src) {
    ltop = 0; ltopSel = -1;
    list.length = 0;
    entries = withFives(entries);                                                    // Phase 96.3
    for (var i = 0; i < entries.length; i++) list.push(entries[i]);
    sel = 0; from = src; open = 'items';
    row = list[0][0]; col = list[0][1]; describe(); say('');
  }

  function enter() {
    var save = G.state.save;
    if (!coin) coin = G.gfx.bake.layer(8, 8, paintCoin);
    row = 0; col = 0; t = 0;
    walk = R.create(); faced = ''; open = ''; R.bake();
    G.ui.room.prebake('fisher'); G.ui.room.prebake('dog');                             // Phase 56: so no step bakes a frame
    for (var rf = 0; rf < 4; rf++) { G.ui.room.sprite('rusty', 'down', rf); G.ui.room.sprite('rusty', 'left', rf); }
    packs.minnow = 0; packs.cricket = 0;
    odd.kind = ''; odd.cool = 20 + 20 * G.vrng.next();
    odd.wall = shopUnease() >= 0.6 && G.vrng.next() < 0.5; // 39.3: he has his back to you
    if (odd.wall) odd.seen.wall++;
    line_ = pickLine(save, G.data.dialogue, save.clock);
    describe();
    say('');
    if (G.state.run.dog) G.scene.dog.request(G.state.run.dog, 'bell'); // Phase 42: the door's bell
  }

  function exit() {}

  var voiceIn = { on: true, block: false };
  function update(dt) {
    var save = G.state.save;
    t += dt;
    G.sim.clock.step(save, null, dt, G.rng, G.data);
    uneaseIn.loc = G.state.run.loc;
    G.sim.unease.step(save, uneaseIn, dt, G.rng, G.data);
    var steps0 = walk.steps;
    if (open) openStep(dt); else roomStep(dt);
    voiceIn.on = save.settings.dogBark !== false;                                     // Phase 42: the dog in the shop
    if (G.state.run.dog && G.scene.dog.voice(G.state.run.dog, dt, voiceIn, G.vrng)) G.audio.engine.cue('bark', G.state.run.boat ? G.state.run.boat.x : 0, G.scene.dog.barkPitch());
    rustyStep();
    stockStep();
    envStep(dt);
    if (walk.steps !== steps0) { // 39.4: a footstep; the third board from the door hums
      G.audio.engine.cue('step');
      if (walk.tc === R.MAT[0] && walk.tr === R.MAT[1] - 2) G.audio.engine.cue('creak');
    }
  }

  // Rusty reads his paper; every 11 s a sip from his cup; a blink every 4.3 s. Spoken to, he
  // looks up at whoever is at the counter (down, or left at its side).
  function rustyStep() {
    var serving = open !== '' && from === 'rusty';
    if (serving) odd.wall = false;                                                   // spoken to, he turns round
    rusty.face = odd.wall ? 'up' : (serving && walk.c < R.RUSTY[0] - 1 ? 'left' : 'down');
    if (serving) rusty.fr = (t % 4.3) > 4.12 ? 1 : 0;
    else rusty.fr = (t % 11) > 9.4 ? 2 : 3;
  }

  // The text box, the choice and the item window. Esc closes the window back to the choice
  // (from Rusty) or everything; M closes everything; nothing else moves while one is open.
  function openStep(dt) {
    var inp = G.core.input;
    if (inp.pressed('map')) { open = ''; return; }
    if (open === 'box') {
      typed += TYPE * dt;
      if (inp.pressed('back')) { open = ''; return; }
      if (inp.pressed('action')) {
        if (typed < pageLen()) typed = pageLen();                                    // Space finishes the page
        else if (++page < pages.length) typed = 0;
        else if (from === 'thing') open = '';                                           // Phase 64: a remark on a thing in the room
        else { open = 'choice'; choice = 0; }
      }
    } else if (open === 'choice') {
      if (inp.pressed('back')) { open = ''; return; }
      var ud = M.axis('up', 'down');
      if (ud) choice = (choice + ud + CHOICES.length) % CHOICES.length;
      if (inp.pressed('action')) {
        if (CHOICES[choice] === 'BUY') showTab(0);
        else if (CHOICES[choice] === 'TALK') talk();
        else open = '';
      }
    } else if (open === 'items') {
      if (inp.pressed('back')) { if (from === 'rusty') open = 'choice'; else open = ''; return; }
      var d = M.axis('up', 'down'), pg = M.axis('left', 'right');
      if (d && G.core.input.dragged()) scrollBy(d);                                  // Phase 148: a finger or the wheel moves the view
      else if (d) { sel = (sel + d + list.length) % list.length; row = list[sel][0]; col = list[sel][1]; describe(); say(''); }
      if (pg) { if (from === 'rusty') showTab(pg); else pageBy(pg); }                 // Phase 69: A/D turn a page; Phase 133: at Rusty's, the shelf
      if (inp.pressed('action')) act();
    }
  }

  // Phase 69: the list a page (LIST.rows) up or down, stopping at its ends (the lure case
  // holds 23, the whole shop 40).
  function pageBy(n) {
    var to = Math.max(0, Math.min(list.length - 1, sel + n * LIST.rows));
    if (to === sel) return;
    sel = to; row = list[sel][0]; col = list[sel][1]; describe(); say('');
  }

  // Phase 36: walking the room. The last direction pressed and still held leads; Space talks
  // to what he faces; Esc, M or the door leave.
  var DIRK = ['up', 'down', 'left', 'right'], held = [];
  function roomStep(dt) {
    var inp = G.core.input, dir = '', tapped = '', i;
    if (inp.pressed('back') || inp.pressed('map')) { G.core.state.change('sailing'); return; }
    for (i = 0; i < DIRK.length; i++) {
      var k = DIRK[i], at = held.indexOf(k);
      if (inp.pressed(k)) { if (at >= 0) held.splice(at, 1); held.push(k); tapped = k; }
      else if (!inp.held(k) && at >= 0) held.splice(at, 1);
    }
    if (held.length) dir = held[held.length - 1];
    R.step(walk, dt, dir, tapped === dir ? tapped : '');
    if (walk.exit) { G.core.state.change('sailing'); return; }
    faced = R.facing(walk);
    if (inp.pressed('action') && faced === 'rusty') { from = 'rusty'; talk(); }
    else if (inp.pressed('action') && REMARKS[faced]) remark(faced);
    else if (inp.pressed('action') && SHELF_ITEMS[faced]) showItems(SHELF_ITEMS[faced], faced); // Phase 38: a shelf's own items
    else if (inp.pressed('action') && faced === 'guitar') G.audio.engine.cue('strum', 0, Math.floor(t * 7) % 4); // Phase 56: a chord on the old guitar
  }

  // Phase 59.2: a touch while a box or window is open. Rusty's box: a tap on it is Space (the
  // rest of the page, the next page, then the choice). Buy, Talk, Leave and the item window's
  // rows by the row rule (a tap selects, a tap on the selected row chooses or buys); the item
  // panel's SPACE hint chooses and its ESC hint goes back. Anywhere else, nothing.
  function tap(gx0, gy0) {
    var U = G.ui.panel, i, gx = U.ux(gx0), gy = U.uy(gy0);                         // Phase 90: UI px
    lay();
    if (open === 'box') return gx >= BOX.x && gx < BOX.x + BOX.w && gy >= BOX.y - U.TAB && gy < BOX.y + BOX.h ? 'action' : 'none';
    if (open === 'choice') {
      for (i = 0; i < CHOICES.length; i++) {
        var cb = CH.y + 2 + i * CH_ROW;
        if (gx >= CH.x && gx < CH.x + CH.w && gy >= cb && gy < cb + CH_ROW) {
          if (i !== choice) { choice = i; return 'none'; }
          return 'action';
        }
      }
      return 'none';
    }
    if (open === 'items') {
      var rows = LIST.rows, top = view();
      for (i = top; i < list.length && i < top + rows; i++) {
        var ry = U.top(LIST.y) + (i - top) * LIST.rowH;
        if (gx >= LIST.x && gx < LIST.x + LIST.w && gy >= ry - 1 && gy < ry - 1 + LIST.rowH) {
          if (i !== sel) { sel = i; ltopSel = i; row = list[i][0]; col = list[i][1]; describe(); say(''); return 'none'; } // Phase 148: the view stays put under the finger
          return 'action';
        }
      }
      if ((from === 'rusty' || list.length > rows) && gx >= LIST.x && gx < LIST.x + LIST.w && gy >= LIST.y + LIST.h - FOOT && gy < LIST.y + LIST.h) { // Phase 148: at Rusty's a short shelf turns too // Phase 69: the foot of the list pages it (left half up, right half down)
        if (from === 'rusty') showTab(gx < LIST.x + (LIST.w >> 1) ? -1 : 1); else pageBy(gx < LIST.x + (LIST.w >> 1) ? -1 : 1); return 'none';
      }
      var hx = U.left(ITEM.x), hy = ITEM.y + ITEM.h - U.PAD - U.KEY_H;
      if (gy >= hy - 2 && gy < hy + U.KEY_H + 2) {
        var w = U.hintW('SPACE', 'choose');
        if (gx >= hx && gx < hx + w) return 'action';
        hx += w + U.hintW('W/S', 'move');
        if (gx >= hx && gx < hx + U.hintW('ESC', 'back')) return 'back';
      }
      return 'none';
    }
    return '';
  }

  // ---- Drawing --------------------------------------------------------------------------
  function lines(ctx, ls, x, y, max, key) { for (var i = 0; i < ls.length && i < max; i++) F.drawText(ctx, ls[i], x, y + i * F.LINE_H, key); }
  // A small arrow: down (more to read) or right (the choice).
  function arrow(ctx, x, y, right) {
    ctx.fillStyle = P.signal_amber;
    for (var i = 0; i < 4; i++) { if (right) ctx.fillRect(x + i, y + i, 1, 7 - i * 2); else ctx.fillRect(x + i, y + i, 7 - i * 2, 1); }
  }

  function draw(ctx0) {
    var save = G.state.save, i;
    R.draw(ctx0, walk, t, save.clock, rusty, stock, env);
    if (env.flash > 0) { ctx0.globalAlpha = 0.1 * env.flash; ctx0.fillStyle = P.fog_light; ctx0.fillRect(0, 0, 640, 360); ctx0.globalAlpha = 1; } // Phase 55: lightning through the windows
    if (!open) return;
    lay();
    var ctx = G.ui.panel.begin(ctx0);                                              // Phase 90: the boxes on the UI layer
    if (open === 'box' || open === 'choice') {
      // Phase 54: the text box in the shared panel style, Rusty's name on its tab.
      G.ui.panel.frame(ctx, BOX.x, BOX.y - G.ui.panel.TAB, BOX.w, BOX.h + G.ui.panel.TAB, 'RUSTY');
      var left = Math.floor(open === 'box' ? typed : 1e9), pg = pages[Math.min(page, pages.length - 1)], key = crimson ? 'neon_red' : 'bone';
      for (i = 0; i < pg.length && left > 0; i++) { F.drawText(ctx, pg[i].substring(0, left), BOX.x + 14, BOX.y + 12 + i * (F.LINE_H + 6), key); left -= pg[i].length; }
      if (open === 'box' && typed >= pageLen() && ((t * 2) | 0) % 2) arrow(ctx, BOX.x + BOX.w - 20, BOX.y + BOX.h - 14, false);
    }
    if (open === 'choice') {
      // Phase 54: Buy, Talk, Leave as a list in a small panel, the chosen row on the list's bar.
      var U = G.ui.panel;
      U.frame(ctx, CH.x, CH.y - U.TAB, CH.w, CH.h + U.TAB - 14, '');
      for (i = 0; i < CHOICES.length; i++) {                                         // Phase 148: each row a band CH_ROW tall, its word centred in it
        var cb = CH.y + 2 + i * CH_ROW, cy = cb + ((CH_ROW - F.FONT_H) >> 1);
        if (i === choice) { ctx.fillStyle = P.rust_dark; ctx.fillRect(CH.x + 3, cb, CH.w - 6, CH_ROW - 1); ctx.fillStyle = P.signal_amber; ctx.fillRect(CH.x + 3, cb, 2, CH_ROW - 1); }
        F.bold(ctx, CHOICES[i], CH.x + 16, cy, i === choice ? 'signal_amber' : 'bone');
      }
    }
    if (open === 'items') {
      // Phase 46: the item window in two small panels (G.ui.panel) at the top right, the room
      // showing round them: the list (its shelf on the tab, the coins beside it), and the
      // chosen item (its name and price, what it does, its state or the last word, the keys).
      var U = G.ui.panel, x = LIST.x, y = LIST.y;
      if (save.coins !== lastCoins) { lastCoins = save.coins; txt.coins = '' + save.coins; }
      U.frame(ctx, x, y, LIST.w, LIST.h, from === 'rusty' ? TABS[tab].n : (TITLES[from] || 'BUY'), '  ' + txt.coins, 'bone'); // room for the coin
      ctx.drawImage(coin, U.asideX(x, LIST.w, '  ' + txt.coins), y + 4);
      var rows = LIST.rows, top = view(); // Phase 43: the list scrolls
      if (top < 0) top = 0;
      ctx.imageSmoothingEnabled = false;
      for (i = top; i < list.length && i < top + rows; i++) {
        var it = SHELVES[list[i][0]][list[i][1]], ry = U.top(y) + (i - top) * LIST.rowH, l = label(it), on = i === sel;
        if (on) { ctx.fillStyle = P.rust_dark; ctx.fillRect(x + 3, ry - 1, LIST.w - 6, LIST.rowH); ctx.fillStyle = P.signal_amber; ctx.fillRect(x + 3, ry - 1, 2, LIST.rowH); }
        var ic = icon(it, 1);
        if (it.kind === 'five') { /* Phase 96.3: no icon of its own; the lure is the row above */ }
        else if (it.icon === 'lure') ctx.drawImage(ic, x + U.PAD + 2 + ((LURE_ROW[0] - ic.width) >> 1), ry + ((LIST.rowH - 16) >> 1) + ((LURE_ROW[1] - ic.height) >> 1)); // Phase 73: at its own size
        else ctx.drawImage(ic, x + U.PAD + 2, ry + ((LIST.rowH - 16) >> 1), 14, 14);
        F.drawText(ctx, l.name, x + U.PAD + 20, ry + 3 + ((LIST.rowH - 16) >> 1), on ? 'signal_amber' : 'bone');
        var pw = F.measure(l.price);
        F.drawText(ctx, l.price, x + LIST.w - U.PAD - pw, ry + 3 + ((LIST.rowH - 16) >> 1), l.price === 'OWNED' || l.price === 'BEST' ? 'fog_mid' : 'rust_hi');
        if (l.mark) F.drawText(ctx, l.mark, x + LIST.w - U.PAD - 8 - pw - F.measure(l.mark), ry + 3 + ((LIST.rowH - 16) >> 1), l.mark === 'ON' ? 'moss_lit' : 'fog_light');
      }
      // Phase 148 (PLAN_UX.md round 8): a scrollbar beside the rows (where the view is, how much
      // there is), and a foot with < and > at its ends: the shelf at Rusty's (its marks between),
      // a page elsewhere (where in the list between). On a phone the ends are buttons a thumb takes.
      if (list.length > rows) {
        var ty0 = U.top(y) - 1, th = rows * LIST.rowH, kh = Math.max(4, Math.round(th * rows / list.length)), ky = ty0 + Math.round((th - kh) * top / Math.max(1, list.length - rows));
        ctx.fillStyle = P.night_deep; ctx.fillRect(x + LIST.w - 4, ty0, 2, th);
        ctx.fillStyle = P.fog_mid; ctx.fillRect(x + LIST.w - 4, ky, 2, kh);
      }
      var touchFoot = G.core.device.touch(), fy = y + LIST.h - FOOT, fh = FOOT - 3, aw = touchFoot ? Math.max(18, fh + 6) : 10, mid = x + (LIST.w >> 1);
      var turns = from === 'rusty' || list.length > rows;
      if (turns && touchFoot) { U.button(ctx, '<', x + 4, fy, aw, fh, 0); U.button(ctx, '>', x + LIST.w - 4 - aw, fy, aw, fh, 0); }
      else if (turns) { F.drawText(ctx, '<', x + U.PAD + 2, fy + ((FOOT - F.FONT_H) >> 1) - 1, 'fog_mid'); F.drawText(ctx, '>', x + LIST.w - U.PAD - 4, fy + ((FOOT - F.FONT_H) >> 1) - 1, 'fog_mid'); }
      var my = fy + ((FOOT - 5) >> 1) - 1;
      if (from === 'rusty') { // Phase 133: the shelves as marks, the one shown lit
        var mx = mid - ((TABS.length * 8 - 3) >> 1);
        for (var tb = 0; tb < TABS.length; tb++) { ctx.fillStyle = P[tb === tab ? 'signal_amber' : 'fog_dark']; ctx.fillRect(mx + tb * 8, my, 5, 5); }
        if (!touchFoot) F.drawText(ctx, 'A/D', x + U.PAD + 12, my - 1, 'fog_mid');
      } else if (list.length > rows) { // Phase 69: where in the list
        if (txt.posSel !== sel || txt.posLen !== list.length) { txt.posSel = sel; txt.posLen = list.length; txt.pos = (sel + 1) + '/' + list.length; }
        F.drawText(ctx, txt.pos, mid - (F.measure(txt.pos) >> 1), my - 1, 'fog_mid');
        if (!touchFoot) F.drawText(ctx, 'A/D', x + U.PAD + 12, my - 1, 'fog_mid');
      }
      x = ITEM.x; y = ITEM.y;
      U.frame(ctx, x, y, ITEM.w, ITEM.h, txt.name[0] || '', txt.price, 'signal_amber');
      lines(ctx, txt.desc, U.left(x), U.top(y), DESC, 'fog_light');
      if (txt.icon) { var li = G.gfx.luregen.iconImg(txt.icon); ctx.drawImage(li, x + ITEM.w - U.PAD - li.width, U.top(y) - 2 + Math.max(0, (4 * F.LINE_H - li.height) >> 1)); }
      if (txt.msg.length) lines(ctx, txt.msg, U.left(x), U.top(y) + DESC * U.ROW + 2, 2, txt.msgKey); // Phase 148: two lines, under DESC of the description
      else lines(ctx, txt.status, U.left(x), U.top(y) + DESC * U.ROW + 2, 2, 'fog_mid');
      var hx = U.left(x), hy = y + ITEM.h - U.PAD - U.KEY_H;
      hx += U.hint(ctx, 'SPACE', 'choose', hx, hy);
      hx += U.hint(ctx, 'W/S', 'move', hx, hy);
      U.hint(ctx, 'ESC', 'back', hx, hy);
    }
  }

  return {
    native: true,
    enter: enter, exit: exit, update: update, draw: draw, pickLine: pickLine, spoken: spoken,
    line: function () { return line_; },
    // Phase 58: a text box or window is open over the room (the touch pad hides), and the word
    // on the touch action button for what he faces.
    busy: function () { return open !== ''; }, tap: tap,
    scrolls: function () { return open === 'items'; },
    // Phase 148 (tools/fit.js): Rusty's box with his line typed out, or his BUY/TALK/LEAVE choice.
    tabTest: function (i, k) { lay(); tab = i; showItems(TABS[i].e, 'rusty'); sel = Math.min(k || 0, list.length - 1); row = list[sel][0]; col = list[sel][1]; describe(); return list.length; }, // Phase 148: Rusty's shelf i, row k
    tabs: function () { return TABS.length; },
    talkTest: function (what) { talk(); typed = 999; if (what === 'choice') { open = 'choice'; choice = 0; } return open; }, // Phase 147: a finger drags the item list
    // Phase 147 (tools/touch.js): the list's and the item's bounds, its rows and foot, in UI px.
    probe: function () { lay(); var rows = LIST.rows, top = view(); return { open: open, list: LIST_R.slice(), item: ITEM_R.slice(), rows: rows, rowH: LIST.rowH, top: top, sel: sel, cut: txt.status.length > 2 || txt.msg.length > 2 || txt.desc.length > DESC || txt.name.length > 1, n: list.length, foot: FOOT, rowY0: G.ui.panel.top(LIST.y) - 1, tab: tab }; },
    rects: function () { lay(); return open === 'box' ? R_BOX : open === 'choice' ? R_CHOICE : open === 'items' ? R_ITEMS : R_NONE; },
    word: function () { return open !== '' || !walk ? '' : faced === 'rusty' ? 'TALK' : SHELF_ITEMS[faced] ? 'LOOK' : faced === 'guitar' ? 'PLAY' : REMARKS[faced] ? 'LOOK' : ''; },
    // Tests: choose an item (shelf r, item c) in the window, as if the cursor were on it, and buy.
    select: function (r, c) { row = r; col = c; describe(); return txt.name.join(' '); },
    act: function () { act(); return txt.msg.join(' '); },
    // Tests (Phase 73): open a shelf's item window (SHELF_ITEMS: 'lures', 'rack', ...) with row i chosen.
    shelf: function (name, i) { showItems(SHELF_ITEMS[name], name); sel = Math.min(i || 0, list.length - 1); row = list[sel][0]; col = list[sel][1]; describe(); return txt.name.join(' '); },
    text: function () { return txt; },
    // dbg.shop(): where he stands and faces, the dog, what he faces, what is open over the room.
    info: function () { return walk ? { c: walk.c, r: walk.r, face: walk.face, moving: walk.moving, steps: walk.steps, dog: [walk.dog.c, walk.dog.r, walk.dog.sit], faced: faced, open: open, page: page, pages: pages.length, choice: CHOICES[choice], items: list.length, sel: sel, from: from, rusty: [rusty.face, rusty.fr], shown: R.shown(), strange: odd.kind, oddSeen: odd.seen, env: env, bakeMs: +R.bakeMs().toFixed(1), room: [R.OX, R.OY, R.COLS * R.T, R.ROWS * R.T], blocked: R.blocked().length } : null; },
    walk: function () { return walk; },
    // dbg.shopWalk(path) (Phase 40): walks him by U, D, L and R, a tile each, through the walk's
    // own rules (turning, collisions); returns where he ended and how many steps were blocked.
    walkPath: function (path) {
      var DIR = { U: 'up', D: 'down', L: 'left', R: 'right' }, blocked = 0;
      for (var i = 0; i < path.length; i++) {
        var d = DIR[path[i].toUpperCase()];
        if (!d) continue;
        var n0 = walk.steps;
        for (var k = 0; k < 90; k++) {                                              // held until the step starts, then let go
          R.step(walk, 1 / 60, walk.steps > n0 ? '' : d, '');
          if (walk.steps > n0 && !walk.moving) break;
        }
        if (walk.steps === n0) blocked++;
      }
      R.step(walk, 1 / 60, '', '');
      faced = R.facing(walk);
      return { c: walk.c, r: walk.r, face: walk.face, faced: faced, blocked: blocked };
    },
    icon: icon
  };
})();

if (G.core.debug) G.core.debug.addLine(function () {
  var f = G.state.save && G.state.save.flags, l = G.ui.shop.line();
  if (!f) return 'shop: -';
  return 'shop visits ' + f.shopVisits + '  special said ' + Object.keys(f.lines).join(',') + (l && G.core.state.sceneName() === 'shop' ? '  now ' + (l.id || 'small') : '');
});
