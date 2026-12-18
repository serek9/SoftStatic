var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The bait shop as a room (Phase 36, PLAN_SHOP.md): a little room seen from above at a
// three-quarter angle, floating in black in the middle of the 640×360 view. The fisher walks it
// tile by tile (a tap turns, a hold walks), the dog follows a tile behind, and what he faces is
// what Space talks to. This file is the room; js/ui/room.js has the walk and the people,
// js/ui/room_kit.js the parts, js/ui/shop.js the scene.
// 2026-12-18 (the user: "make it bigger with more details and same proportions like the cabin so
// it feels like its the same game with a consistent style"; then: as a pixel artist would, the
// cabin's level of detail): the room is the cabin's size and make (js/gfx/shop_art.js,
// tools/art/shop_room.py): 528×352, the cabin's frame, wall, floor and window, the shop's things
// painted at 4x and sampled down as the cabin was, every pixel one of the cabin's 64 keys, the walk a 15×9 grid from (GX, GY) as the
// cabin's. Against the back wall: the rod rack, the gear bench with the lava lamp, the lure wall
// over its glass case, a fern under the plaque, the guitar under the clock, the radio table, the
// stock shelves behind Rusty, the drinks cooler. On the floor: Rusty's counter, the worms, the
// crickets, the minnow tank and the freezer with the cat along the west wall, the floor lamp, the
// rug, an armchair by a side table, the bait table, the tackle display, a barrel of nets, the monstera. The things
// on the floor are cut from the picture (its cuts) and drawn in order of their feet with the
// people, so the fisher passes before and behind them. Live over it, as before: Rusty behind his
// counter, the windows by the hour, the clock, the lava lamp, the tank, the cooler's tube, the
// radio, the cat, the string lights, the lamps' glow, dust in the lamplight, the steam off his
// mug, someone on the far shore now and then, and the dark at night in fine warm steps.
G.ui = G.ui || {};
G.ui.shopRoom = (function () {
  var A = G.gfx.paint, P = G.gfx.sprites.PALETTE, S = G.gfx.sprites, K = G.ui.roomKit, R = G.ui.room, X = G.gfx.pix, tone = X.tone;
  // The picture's size and place, and the walk's tiles (T) from (GX, GY) in it: row 0 is the back
  // wall and what stands against it, rows 1-8 the floor, the mat (m) inside the front door.
  // OX, OY: the walk's origin on the screen; TOP: its offset in the picture (dbg reads them).
  var T = 32, COLS = 15, ROWS = 9, W = 528, RH = 352, GX = 20, GY = 50, PX = (640 - W) >> 1, PY = (360 - RH) >> 1, OX = PX + GX, OY = PY + GY, TOP = GY;
  var STEP = R.STEP;

  // The map: w the back wall and what is built into it (row 0), r the rug, m the mat (the way
  // out, down through the door), . the floor.
  var MAP = [
    'wwwwwwwwwwwwwww',
    '...............',
    '...............',
    '....rrr........',
    '....rrr........',
    '....rrr........',
    '...............',
    '...............',
    '.......m.......'
  ];
  // Objects: their tiles (c, r, w, h), whether they block, and what Space does facing them.
  var OBJECTS = [
    { id: 'rack', c: 0, r: 0, w: 2, h: 1, block: true, talk: 'rack' },         // rods, reels and lines
    { id: 'gear', c: 2, r: 0, w: 2, h: 1, block: true, talk: 'gear' },         // the bench under the window, the lava lamp
    { id: 'case', c: 4, r: 0, w: 2, h: 1, block: true, talk: 'lures' },        // the lure wall and its glass case (Phase 43)
    { id: 'fern', c: 6, r: 0, w: 1, h: 1, block: true, talk: '' },
    { id: 'guitar', c: 7, r: 0, w: 1, h: 1, block: true, talk: 'guitar' },
    { id: 'radio', c: 8, r: 0, w: 2, h: 1, block: true, talk: '' },
    { id: 'stock', c: 10, r: 0, w: 4, h: 1, block: true, talk: '' },          // the shelves behind the counter
    { id: 'cooler', c: 14, r: 0, w: 1, h: 1, block: true, talk: 'cooler' },   // the drinks cooler
    { id: 'behind', c: 10, r: 1, w: 4, h: 1, block: true, talk: '' },         // Rusty's side of the counter
    { id: 'counter', c: 10, r: 2, w: 4, h: 1, block: true, talk: 'rusty' },
    { id: 'worms', c: 0, r: 2, w: 1, h: 1, block: true, talk: 'worms' },
    { id: 'crickets', c: 0, r: 3, w: 1, h: 1, block: true, talk: 'crickets' },
    { id: 'tank', c: 0, r: 4, w: 1, h: 1, block: true, talk: 'tank' },
    { id: 'freezer', c: 0, r: 5, w: 1, h: 2, block: true, talk: 'cat' },
    { id: 'lamp', c: 3, r: 3, w: 1, h: 1, block: true, talk: '' },
    { id: 'chair', c: 2, r: 6, w: 1, h: 1, block: true, talk: '' },
    { id: 'sidetable', c: 3, r: 6, w: 1, h: 1, block: true, talk: '' },       // a newspaper and a mug by the armchair
    { id: 'island', c: 8, r: 5, w: 2, h: 1, block: true, talk: '' },          // the bait table: a minnow bucket, crates, a net
    { id: 'display', c: 11, r: 6, w: 3, h: 1, block: true, talk: '' },        // reels and boxes on a low table
    { id: 'barrel', c: 14, r: 5, w: 1, h: 1, block: true, talk: '' },
    { id: 'palm', c: 14, r: 7, w: 1, h: 1, block: true, talk: '' },
    { id: 'plant', c: 0, r: 8, w: 1, h: 1, block: true, talk: '' }
  ];
  var DOOR = [7, 9], MAT = [7, 8], RUSTY = [11, 1];
  var WK = R.walker(MAP, OBJECTS, MAT);

  var FY = GY + 2 * T;                                        // where Rusty's feet are (behind the counter)
  // Places in the picture (room px), from tools/art/shop_room.py.
  var LAMP = [132, 130], DESK = [422, 100], LAVA = [135, 46], TANK = [37, 188], MUG = [444, 104];
  var WIN2 = [291, 28, 35, 30];                               // the east window's glass, for the figure on the far shore
  var RUSTY_X = GX + RUSTY[0] * T + (T >> 1), RUSTY_TOP = 68;  // his head and shoulders over the counter

  // ---- The picture --------------------------------------------------------------------------
  var CH = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+/';
  // Paints the picture's rectangle (x0, y0, w, h) at the canvas' origin; spans (optional): per row,
  // the first and one past the last pixel to paint (as the cabin's).
  function paintArt(c, x0, y0, w, h, spans) {
    var art = G.gfx.shopArt, rows = art.rows, keys = art.keys;
    for (var y = y0; y < y0 + h; y++) {
      var row = rows[y], a = spans ? x0 + spans[(y - y0) * 2] : x0, b = spans ? x0 + spans[(y - y0) * 2 + 1] : x0 + w, run = -1, rx = a;
      for (var x = a; x <= b; x++) {
        var k = x < b ? CH.indexOf(row[x]) : -1;
        if (k !== run) { if (run >= 0) { c.fillStyle = P[keys[run]]; c.fillRect(rx - x0, y - y0, x - rx, 1); } run = k; rx = x; }
      }
    }
  }

  var base = null, props = null, bakeMs = 0;
  function bake() {
    if (!base) {
      var t0 = typeof performance !== 'undefined' ? performance.now() : 0, cuts = G.gfx.shopArt.cuts;
      base = G.gfx.bake.cached('shop:art1218b', function () { return G.gfx.bake.layer(W, RH, function (c) { paintArt(c, 0, 0, W, RH, null); }); });
      props = [];
      for (var i = 0; i < cuts.length; i++) (function (q) {
        props.push({ img: G.gfx.bake.cached('shop:cut1218b:' + q.id, function () { return G.gfx.bake.layer(q.w, q.h, function (c) { paintArt(c, q.x, q.y, q.w, q.h, q.spans); }); }), x: q.x, y: q.y, foot: q.foot });
      })(cuts[i]);
      if (t0) bakeMs = performance.now() - t0;
    }
    return base;
  }

  // What the shelves hold (Phase 38): the picture shows the rack, the tank and the crate as they
  // are; the counts are kept for dbg.
  var shown = { rods: 0, minnows: 0, crickets: 0 };
  function count(stock) {
    var n = 0, rods = G.data.gear.rods;
    for (var i = 1; i < rods.length; i++) if (!((stock.rods && stock.rods.indexOf(i) >= 0) || rods[i].ice)) n++;
    shown.rods = n; shown.minnows = stock.minnows; shown.crickets = stock.crickets;
  }

  // ---- Light, life and the strange ----------------------------------------------------------
  var mask = null;
  function softMask(w, h, pools) {
    return G.gfx.bake.layer(w, h, function (c) {
      c.fillStyle = P.cedar_deep;                                                                // a warm dark, never a cold one
      for (var y = 0; y < h; y += 2) for (var x = 0; x < w; x += 2) {
        var best = 9;
        for (var i = 0; i < pools.length; i++) { var p = pools[i], dx = (x - p.x) / (p.sx || 1.2), dy = y - p.y; best = Math.min(best, Math.sqrt(dx * dx + dy * dy) / p.r); }
        var a = Math.round(Math.max(0, Math.min(1, (best - 0.3) / 0.9)) * 10) / 10 * 0.6;
        if (!a) continue;
        c.globalAlpha = a; c.fillRect(x, y, 2, 2);
      }
      c.globalAlpha = 1;
    });
  }
  function drawLight(ctx, env, t, rusty, ox, oy) {
    var i, n = env.night;
    if (!mask) mask = softMask(W, RH, [{ x: LAMP[0], y: LAMP[1] + 36, r: 120, sx: 1.4 }, { x: DESK[0], y: DESK[1] + 10, r: 80 }, { x: 404, y: 30, r: 40, sx: 3 },
      { x: 490, y: 58, r: 40 }, { x: TANK[0], y: TANK[1], r: 40 }, { x: W >> 1, y: 220, r: 110, sx: 1.6 }, { x: LAVA[0], y: LAVA[1], r: 34 }]);
    ctx.globalAlpha = 0.12 + 0.5 * n; ctx.drawImage(mask, ox, oy); ctx.globalAlpha = 1;
    if (env.grey > 0.02) { ctx.globalAlpha = 0.06 * env.grey; ctx.fillStyle = P.fog_mid; ctx.fillRect(ox + 18, oy + 20, W - 36, RH - 52); ctx.globalAlpha = 1; }
    var bulbs = G.gfx.shopArt.bulbs, WB = ['lamp_glow', 'mustard_lit', 'signal_amber'], dp = dip(t);
    for (i = 0; i < bulbs.length; i++) {
      var b = bulbs[i], o = (0.65 + 0.35 * Math.sin(t * (0.5 + (i % 5) * 0.13) + i * 1.7)) * (1 - dp);
      ctx.fillStyle = P[WB[i % 3]]; ctx.globalAlpha = (0.06 + 0.16 * n) * o;
      ctx.fillRect(ox + b[0] - 4, oy + b[1] - 3, 9, 7); ctx.fillRect(ox + b[0] - 2, oy + b[1] - 5, 5, 11);
      ctx.globalAlpha = 0.5 * o; ctx.fillStyle = P.cream; ctx.fillRect(ox + b[0], oy + b[1], 1, 1);           // the filament
    }
    ctx.globalAlpha = 1;
    if (dp > 0) { ctx.globalAlpha = 0.25 * dp; ctx.fillStyle = P.ink; ctx.fillRect(ox, oy, W, RH); ctx.globalAlpha = 1; }   // every light dips for a breath
    K.glow(ctx, ox + LAMP[0], oy + LAMP[1], 26, 'lamp_glow', 0.04 + 0.08 * n);
    K.glow(ctx, ox + LAMP[0], oy + LAMP[1] + 44, 40, 'signal_amber', 0.02 + 0.05 * n);
    K.glow(ctx, ox + DESK[0], oy + DESK[1], 20, 'lamp_glow', 0.03 + 0.06 * n);
    K.glow(ctx, ox + LAVA[0], oy + LAVA[1], 12, 'orange_lit', 0.03 + 0.05 * n + 0.01 * Math.sin(t * 0.8));
    K.glow(ctx, ox + TANK[0], oy + TANK[1], 22, 'crt_glow', 0.02 + 0.04 * n);
    if (n > 0.3) {                                                                                 // dust in the lamplight
      ctx.fillStyle = P.fog_light; ctx.globalAlpha = 0.4 * n;
      for (i = 0; i < 11; i++) { var a = t * (0.05 + i * 0.011) + i * 2.1, r = 10 + (i * 7) % 34; ctx.fillRect(Math.round(ox + LAMP[0] + 20 + Math.cos(a) * r * 1.1), Math.round(oy + LAMP[1] + 20 + Math.sin(a * 1.3) * r * 0.8), 1, 1); }
      ctx.globalAlpha = 1;
    }
    if (!rusty || rusty.fr !== 2) {                                                                // steam off his mug
      ctx.fillStyle = P.fog_light;
      for (i = 0; i < 3; i++) { var v = (t * 0.6 + i / 3) % 1; ctx.globalAlpha = 0.45 * (1 - v); ctx.fillRect(ox + MUG[0] + Math.round(Math.sin(v * 6 + i)), oy + MUG[1] - 2 - Math.floor(v * 12), 1, 1); }
      ctx.globalAlpha = 1;
    }
  }
  // ---- Phase 126: the picture alive ---------------------------------------------------------
  // Over the picture, from the scene's time only: the windows go with the hour (lighter by
  // day, deep blue by night with stars, rain running down them, a lightning flash, a cabin's
  // light across the lake at night), the clock keeps the game's hour (and runs back when the
  // strange says so), the lava lamp's wax rises and falls, minnows turn in the tank under a
  // shimmer and its bubbles, the drinks fridge's tube flickers now and then, the radio's dial
  // breathes and a note drifts up from it, the cat lets out a z in its sleep, and now and then
  // every light in the room dips for a breath, then comes back.
  var GLASS = [[97, 28, 35, 30], [291, 28, 35, 30]], CLOCK = [261, 32], LAVAG = [131, 37, 11, 15], TANKW = [23, 179, 28, 16], FRIDGE = [475, 33, 30, 48], DIAL = [305, 50, 11, 5], CATZ = [50, 226];
  function artKey(x, y) { var a = G.gfx.shopArt; return a.keys[CH.indexOf(a.rows[y][x])]; }
  var faceKey = '';
  function dip(t) { var u = t % 41; return u > 40.6 ? 1 - Math.abs(u - 40.8) * 5 : 0; }     // a breath of the lights going down, every 41 s
  function alive(ctx, env, t, ox, oy) {
    var i, n = env.night, hr = ((env.hour % 24) + 24) % 24, day = hr > 8 && hr < 17 ? Math.min(1, Math.min(hr - 8, 17 - hr)) : 0;
    // The windows.
    for (i = 0; i < GLASS.length; i++) {
      var gl = GLASS[i], gx = ox + gl[0], gy = oy + gl[1];
      var sky = Math.round(gl[3] * 0.6);
      if (day > 0) { ctx.globalAlpha = 0.22 * day; ctx.fillStyle = P.fog_light; ctx.fillRect(gx, gy, gl[2], sky); ctx.globalAlpha = 0.12 * day; ctx.fillRect(gx, gy + sky, gl[2], gl[3] - sky); }
      if (n > 0.05) { ctx.globalAlpha = 0.5 * n; ctx.fillStyle = P.night_blue; ctx.fillRect(gx, gy, gl[2], gl[3]); ctx.globalAlpha = 1;
        ctx.fillStyle = P.fog_light;
        for (var k = 0; k < 6; k++) { var tw = Math.sin(t * (0.7 + k * 0.31) + k * 2 + i) > 0.3; if (tw) ctx.fillRect(gx + 3 + ((k * 17 + i * 9) % (gl[2] - 6)), gy + 2 + ((k * 7) % (sky - 4)), 1, 1); }
        if (i === 1 && n > 0.4) { ctx.fillStyle = P[Math.sin(t * 0.37) > -0.7 ? 'lamp_glow' : 'signal_amber']; ctx.fillRect(gx + 9, gy + sky + 2, 1, 1); } // a cabin's light across the lake
      }
      if (env.rain > 0.05) {
        ctx.fillStyle = P.fog_light; ctx.globalAlpha = 0.4;
        var nr = Math.round(env.rain * 9);
        for (k = 0; k < nr; k++) { var v = (t * (0.45 + (k % 4) * 0.1) + k * 0.37) % 1; ctx.fillRect(gx + 2 + ((k * 11 + i * 5) % (gl[2] - 4)), gy + Math.floor(v * (gl[3] - 4)), 1, 3); }
      }
      if (env.flash > 0) { ctx.globalAlpha = 0.55 * env.flash; ctx.fillStyle = P.fog_light; ctx.fillRect(gx, gy, gl[2], gl[3]); }
      ctx.globalAlpha = 1;
    }
    // The clock's hands at the game's hour (39.3 runs them back).
    if (!faceKey) faceKey = artKey(CLOCK[0] + 4, CLOCK[1] + 3);
    var cx = ox + CLOCK[0], cy = oy + CLOCK[1], back = env.strange === 'clock' ? env.st * 4 * Math.PI : 0;
    ctx.fillStyle = P[faceKey];
    ctx.fillRect(cx - 6, cy - 4, 13, 9); ctx.fillRect(cx - 4, cy - 6, 9, 13);
    var ha = (hr % 12) / 12 * 2 * Math.PI - back * 0.08, ma = (hr % 1) * 2 * Math.PI - back;
    ctx.fillStyle = P.outline;
    for (i = 1; i <= 6; i++) ctx.fillRect(Math.round(cx + Math.sin(ma) * i), Math.round(cy - Math.cos(ma) * i), 1, 1);
    for (i = 1; i <= 4; i++) { ctx.fillRect(Math.round(cx + Math.sin(ha) * i), Math.round(cy - Math.cos(ha) * i), 1, 1); ctx.fillRect(Math.round(cx + Math.sin(ha) * i) + 1, Math.round(cy - Math.cos(ha) * i), 1, 1); }
    ctx.fillStyle = P.neon_red; ctx.fillRect(cx, cy, 1, 1);
    // The lava lamp's wax.
    var lx = ox + LAVAG[0], ly = oy + LAVAG[1];
    for (i = 0; i < 3; i++) {
      var u = 0.5 - 0.5 * Math.cos(((t / (17 + i * 6) + i * 0.33) % 1) * 2 * Math.PI), bx = lx + 4 + Math.round(Math.sin(t * 0.3 + i * 2) * 1.5), by = ly + 15 - Math.round(u * 12);
      ctx.fillStyle = P[i === 1 ? 'orange_lit' : 'signal_amber']; ctx.fillRect(bx, by, 3, 2); ctx.fillRect(bx + 1, by - 1, 1, 4);
      ctx.fillStyle = P.lamp_glow; ctx.fillRect(bx + 1, by, 1, 1);
    }
    // The tank: a shimmer, minnows, bubbles.
    var tx0 = ox + TANKW[0], ty0 = oy + TANKW[1];
    ctx.fillStyle = P.crt_glow; ctx.globalAlpha = 0.35;
    for (i = 0; i < 3; i++) ctx.fillRect(tx0 + Math.round(((t * 6 + i * 13) % TANKW[2])), ty0 + 1 + i, 4, 1);
    ctx.globalAlpha = 1;
    for (i = 0; i < 4; i++) {
      var ph = t * (0.3 + i * 0.07) + i * 1.9, fx = tx0 + 3 + Math.round((Math.sin(ph) + 1) / 2 * (TANKW[2] - 9)), fy = ty0 + 5 + ((i * 5) % 11) + Math.round(Math.sin(t * 0.8 + i));
      ctx.fillStyle = P[i % 2 ? 'chrome_lit' : 'orange_hi']; ctx.fillRect(fx, fy, 3, 1); ctx.fillStyle = P.outline; ctx.fillRect(Math.cos(ph) > 0 ? fx + 2 : fx, fy, 1, 1);
    }
    ctx.fillStyle = P.water_foam;
    for (i = 0; i < 4; i++) { var bu = (t * 0.45 + i / 4) % 1; ctx.fillRect(tx0 + TANKW[2] - 6 + (i % 2), ty0 + TANKW[3] - 4 - Math.floor(bu * (TANKW[3] - 5)), 1, 1); }
    // The fridge's tube, now and then faltering.
    var fl = ((t * 0.5) % 23) < 0.25 && (Math.floor(t * 30) & 1);
    if (fl) { ctx.globalAlpha = 0.45; ctx.fillStyle = P.crt_dark; ctx.fillRect(ox + FRIDGE[0], oy + FRIDGE[1], FRIDGE[2], FRIDGE[3]); ctx.globalAlpha = 1; }
    else K.glow(ctx, ox + FRIDGE[0] + 14, oy + FRIDGE[1] + 22, 20, 'crt_glow', 0.03 + 0.04 * n);
    // The radio: its dial breathing, a note drifting up.
    ctx.globalAlpha = 0.18 + 0.12 * Math.sin(t * 2.1); ctx.fillStyle = P.lamp_glow; ctx.fillRect(ox + DIAL[0], oy + DIAL[1], DIAL[2], DIAL[3]); ctx.globalAlpha = 1;
    for (i = 0; i < 2; i++) {
      var nu = (t * 0.22 + i * 0.5) % 1;
      if (nu > 0.75) continue;
      var nx = ox + DIAL[0] + 6 + i * 6 + Math.round(Math.sin(nu * 9 + i) * 2), ny = oy + DIAL[1] - 4 - Math.floor(nu * 22);
      ctx.globalAlpha = Math.min(1, (0.75 - nu) * 3) * 0.8; ctx.fillStyle = P.mustard_lit;
      ctx.fillRect(nx, ny, 2, 2); ctx.fillRect(nx + 1, ny - 4, 1, 4); ctx.fillRect(nx + 2, ny - 4, 1, 1);
    }
    ctx.globalAlpha = 1;
    // The cat asleep: a z now and then.
    var zu = (t * 0.18) % 1;
    if (zu < 0.6) { ctx.globalAlpha = Math.min(1, (0.6 - zu) * 3) * 0.75; G.gfx.sprites.drawText(ctx, 'z', ox + CATZ[0] + Math.round(zu * 8), oy + CATZ[1] - 6 - Math.floor(zu * 14), 'bone'); ctx.globalAlpha = 1; }
  }

  function sk(gl) { return Math.round(gl[3] * 0.6) - 2; }               // the far shore in a pane
  function drawStrange(ctx, env, ox, oy) {
    if (env.strange !== 'figure') return;                                                          // someone on the far shore (Phase 39)
    var a = Math.min(1, Math.min(env.st, 1 - env.st) * 4);
    if (a <= 0) return;
    ctx.globalAlpha = a * 0.8; ctx.fillStyle = P.fog_mid;
    var fx = ox + WIN2[0] + 23, fy = oy + WIN2[1] + sk(WIN2);
    ctx.fillRect(fx, fy, 2, 2); ctx.fillRect(fx - 1, fy + 2, 4, 6); ctx.globalAlpha = 1;
  }

  // Draws the room, Rusty behind his counter, the props, the dog and the fisher in order of
  // their feet. rusty: {face, fr} (Phase 37); stock: what the shelves hold (38); env: the hour,
  // the light and the strange (39).
  var order = [];
  function draw(ctx, st, t, hour, rusty, stock, env) {
    var ox = PX, oy = PY, i;
    ctx.fillStyle = P.black; ctx.fillRect(0, 0, 640, 360);
    ctx.drawImage(bake(), ox, oy);
    if (stock) count(stock);
    if (env) { alive(ctx, env, t, ox, oy); drawStrange(ctx, env, ox, oy); }
    var f = R.walkers(st, T, ox + GX, oy + GY), fr = R.frames(st);
    order.length = 0;
    for (i = 0; i < props.length; i++) order.push(props[i].foot, i);
    if (rusty) order.push(FY, 100);
    order.push(f[3] - oy, 101, f[1] - oy + 0.5, 102);
    for (var pass = 0; pass < order.length / 2; pass++) {                              // a small sort, no allocation
      var bi = -1, by = 1e9;
      for (i = 0; i < order.length; i += 2) if (order[i] < by) { by = order[i]; bi = i; }
      var id = order[bi + 1]; order[bi] = 1e9 + 1;
      if (id < 100) ctx.drawImage(props[id].img, ox + props[id].x, oy + props[id].y);
      else if (id === 100) { var rs = R.sprite('rusty', rusty.face, rusty.fr); ctx.drawImage(rs, ox + RUSTY_X - (rs.width >> 1), oy + RUSTY_TOP); }
      else if (id === 101) R.drawFigure(ctx, 'dog', st.dog.face, fr[1], f[2], f[3]);
      else R.drawFigure(ctx, 'fisher', st.face, fr[0], f[0], f[1]);
    }
    if (env) drawLight(ctx, env, t, rusty, ox, oy);
  }

  function sprite(kind, dir, fr, lk) { return R.sprite(kind, dir, fr, lk); }

  return { T: T, COLS: COLS, ROWS: ROWS, OX: OX, OY: OY, TOP: TOP, STEP: STEP, MAP: MAP, OBJECTS: OBJECTS, DOOR: DOOR, MAT: MAT, RUSTY: RUSTY,
    create: WK.create, step: WK.step, facing: WK.facing, isBlocked: WK.isBlocked, draw: draw, bake: bake, sprite: sprite, prebake: R.prebake,
    bakeMs: function () { return bakeMs; }, blocked: WK.blocked, shown: function () { return shown; },
    // Phase 64 (dbg.roomLife): the live things in the room.
    life: function () { return { room: 'shop', live: 11, things: ['rusty', 'windows by the hour', 'clock', 'lava lamp', 'tank', 'fridge tube', 'radio', 'cat', 'bulbs', 'steam', 'dust', 'the far shore'] }; } };
})();
