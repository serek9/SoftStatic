var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The pier (Phase 67, PLAN_PLACES.md): Fogbound's pier stands at the lake's west end, under
// the shore where the bait shop and the cabin are. Steer the boat to it and stop beside it,
// with the line in, and a small panel (G.ui.panel) asks where to go: the Bait Shop, the Cabin,
// or stay on the water. It opens once each time the boat comes to the pier (W or the up
// arrow opens it again while he is there); the world goes on behind it, and staying, Esc, or
// sailing off closes it. Choosing a place fades to black and walks him up (the scene changes,
// as the map's travel does); leaving the shop or the cabin brings him back to the boat at the
// pier. The water's `dock` ({x, reach} in world px) says where. Presentation and input only.
// Phase 76 (PLAN_WATERS.md 4.3): every water has its pier (no signposts since the user's fixes, 2026-11-03). The panel offers
// the Bait Shop and staying everywhere, The Cabin only where the dock says `cabin` (Fogbound);
// the shop leaves the run as it was, so he comes back to the boat at the pier he left from.
G.ui = G.ui || {};
G.ui.dock = (function () {
  var S = G.gfx.sprites, P = S.PALETTE, F = S.fine;
  // Phase 93.1: every pier has 'Wait on the pier', which opens WAIT: until dawn, day, dusk or night.
  var WAIT_SAYS = 'Tie up and wait for another light.';
  var WITH = { rows: ['Bait Shop', 'The Cabin', 'Wait on the pier', 'Stay on the water'], dest: ['shop', 'cabin', 'wait', ''], says: ['Rusty has the coffee on.', '', WAIT_SAYS, 'The boat knocks against the posts.'] };
  var PLAIN = { rows: ['Bait Shop', 'Wait on the pier', 'Stay on the water'], dest: ['shop', 'wait', ''], says: ['Rusty has the coffee on.', WAIT_SAYS, 'The boat knocks against the posts.'] };
  // Phase 83: the Back Pond's dock: up the steps to the cabin's back door, or stay.
  var POND = { rows: ['The Cabin', 'Wait on the pier', 'Stay on the water'], dest: ['cabin', 'wait', ''], says: ['', WAIT_SAYS, 'The boat bumps the dock.'] };
  var WAIT = { title: 'WAIT', rows: ['Until dawn', 'Until day', 'Until dusk', 'Until night', 'Back'], dest: ['rest:dawn', 'rest:day', 'rest:dusk', 'rest:night', 'back'], says: ['', '', '', '', ''] };
  // Phase 84: at the Back Pond's stream (its lip, while the jam is in it): pay to clear the jam.
  var STREAM = { title: 'THE STREAM', rows: ['Clear the jam', 'Leave it'], dest: ['clear', ''], says: ['', 'Brown water lies still behind it.'] }, STREAM_R = 50;
  var where = 'pier', msg = '', waitSay = '';
  var M = WITH, ROWS = M.rows, DEST = M.dest, SAYS = M.says; // the open panel's rows (Phase 76)
  function menuOf(loc) { return loc && loc.pond ? POND : (loc && loc.dock && loc.dock.cabin ? WITH : PLAIN); }
  var on = false, sel = 0, armed = false, phase = '', t = 0, dest = '', FADE = 0.35, near = false;
  var R = [0, 0, 0, 0], RECTS = [R], RH = 12, lv = -1, openT = 0, HINT_R = [0, 0, 0, 0]; // Phase 90: row height, layout version, fade, the shut panel's hint

  // True when the boat sits by the pier of water loc (stopped or not).
  function at(run, loc) {
    var d = loc && loc.dock;
    return !!(d && run && run.boat && Math.abs(run.boat.x - d.x) <= d.reach);
  }

  var sayWas = null, sayLines = [];
  function layout() {
    sayWas = null;
    var U = G.ui.panel, w = 0, i;
    for (i = 0; i < ROWS.length; i++) w = Math.max(w, F.measure(ROWS[i]));
    w = Math.max(w + 2 * U.PAD + 16, U.hintW('SPACE', 'go') + U.hintW('ESC', 'stay') + 2 * U.PAD + 8, 170);
    RH = U.rowH();
    var h = U.TAB + U.PAD + ROWS.length * RH + 4 + 2 * U.ROW + (U.touch() ? U.PAD : U.KEY_H + U.PAD);
    U.place(w, h, 'top', R); R[1] += 34;
    R[2] = w; R[3] = h;
    lv = U.ver();
  }
  function open(loc) { M = where === 'stream' ? STREAM : menuOf(loc); msg = ''; ROWS = M.rows; DEST = M.dest; SAYS = M.says; layout(); on = true; sel = 0; armed = false; openT = G.ui.panel.now(); G.ui.panel.kick(); }
  function close() { on = false; }

  // One step from the sailing scene, before it casts or sails. Returns true while the dock has
  // the keys (the panel open, or the fade out to a place).
  function step(run, loc, dt) {
    var inp = G.core.input;
    if (G.ui.cabin.restStep(dt)) return true;                                       // Phase 93.1: the wait's fade has the keys
    if (phase === 'out') {
      t += dt;
      if (t >= FADE) { phase = ''; on = false; G.core.state.change(dest); }
      return true;
    }
    var wh = at(run, loc) ? 'pier' : (atStream(run, loc) ? 'stream' : '');            // Phase 84: or the stream's lip
    if (wh && wh !== where && on) close();
    if (wh) where = wh;
    near = !!wh;
    if (!near) { armed = true; if (on) close(); return false; }
    if (on) {
      if (run.fsm !== 'sailing') { close(); return false; }
      if (inp.pressed('back')) { close(); return true; }
      var d = (inp.pressed('down') ? 1 : 0) - (inp.pressed('up') ? 1 : 0);
      if (d) sel = (sel + d + ROWS.length) % ROWS.length;
      if (inp.pressed('action')) choose(sel);
      return true;
    }
    if (run.fsm === 'sailing' && run.boat.stopped && (armed || inp.pressed('up'))) { open(loc); return true; }
    return false;
  }
  // Phase 84: by the stream's lip with the jam still in it.
  function atStream(run, loc) {
    var p = G.state.save.pond;
    return !!(loc && loc.pond && p && !p.stream && run && run.boat && Math.abs(run.boat.x - loc.pond.stream) <= STREAM_R);
  }
  function setMenu(m) { M = m; msg = ''; ROWS = M.rows; DEST = M.dest; SAYS = M.says; layout(); sel = 0; }
  function choose(i) {
    if (!DEST[i]) { close(); return; }
    if (DEST[i] === 'wait') { setMenu(WAIT); var pn = G.ui.cabin.PARTS.indexOf(G.ui.cabin.partNow(G.state.save.clock)); sel = (pn + 1) % 4; return; } // Phase 93.1
    if (DEST[i] === 'back') { var r0 = G.state.run; setMenu(menuOf(r0 && r0.loc ? G.data.locations[r0.loc] : null)); sel = DEST.indexOf('wait'); return; }
    if (DEST[i].indexOf('rest:') === 0) { if (G.ui.cabin.restUntil(DEST[i].slice(5))) close(); return; }
    if (DEST[i] === 'clear') {                                                     // Phase 84: pay to clear the jam
      var r = G.sim.pond.clearStream(G.state.save, G.data);
      if (r === G.sim.pond.OK) { close(); G.core.save.autosave('purchase'); G.ui.hud.say('The jam drags free. The stream runs into the pond.'); G.audio.engine.cue('plop', G.state.run.boat.x); }
      else msg = r === G.sim.pond.POOR ? 'Not enough coins.' : 'It runs already.';
      return;
    }
    dest = DEST[i]; phase = 'out'; t = 0;
    G.core.save.autosave('travel');
  }

  // The shut panel's hint ("W the pier"), centred over the picture a little under the top.
  function hintRect() {
    var U = G.ui.panel, p = U.pic(), lab = G.core.device && G.core.device.touch && G.core.device.touch() ? 'TAP' : 'W', w = U.hintW(lab, where === 'stream' ? 'the stream' : 'the pier');
    HINT_R[0] = p[0] + ((p[2] - w) >> 1); HINT_R[1] = p[1] + 66 + (G.ui.milestones && G.ui.milestones.lineOn() ? U.KEY_H + 10 : 0); HINT_R[2] = w; HINT_R[3] = U.KEY_H; // Phase 147: under a milestone's line, not over it
    return lab;
  }

  function draw(ctx0) {
    var U = G.ui.panel, run = G.state.run, i;
    if (!on && phase !== 'out' && !near && !G.ui.cabin.restAlpha()) return;
    var ctx = U.begin(ctx0);                                                        // the panel draws on the UI layer (Phase 90)
    if (phase === 'out') { G.core.view.begin(ctx0, true); G.ui.menu.dim(ctx0, t / FADE); }
    var ra = G.ui.cabin.restAlpha();
    if (ra > 0) { G.core.view.begin(ctx0, true); G.ui.menu.dim(ctx0, ra); return; }  // Phase 93.1: the wait's fade
    if (!on) {
      // At the pier with the panel shut: a quiet hint where to step off.
      if (near && run && run.fsm === 'sailing' && run.boat.stopped && !G.ui.setup.isOpen() && !G.ui.menu.current()) { var lab = hintRect(); U.hint(ctx, lab, where === 'stream' ? 'the stream' : 'the pier', HINT_R[0], HINT_R[1]); }
      return;
    }
    if (lv !== U.ver()) layout();
    var a = U.fadeIn(openT), x = R[0], y = R[1] + Math.round((1 - a) * 4), off = (RH - U.ROW) >> 1;
    ctx.globalAlpha = a;
    U.frame(ctx, x, y, R[2], R[3], M.title || 'THE PIER');
    for (i = 0; i < ROWS.length; i++) {
      var ry = U.top(y) + i * RH + off, here = i === sel;
      if (here) U.row(ctx, x + 3, ry + 1, R[2] - 6, RH, true);
      F.drawText(ctx, ROWS[i], U.left(x) + 6, ry + 1, here ? 'signal_amber' : 'bone');
      if (M === WAIT && i < 4) G.ui.cabin.partIcon(ctx, G.ui.cabin.PARTS[i], x + R[2] - U.PAD - 10, ry + 1); // Phase 93: its mark
    }
    var rs = DEST[sel].indexOf('rest:') === 0 ? DEST[sel].slice(5) : '';
    if (rs) { var hh = G.ui.cabin.partStart(rs); waitSay = (rs === G.ui.cabin.partNow(G.state.save.clock) ? 'It is ' + rs + ' now. ' : '') + 'The clock to ' + (hh < 10 ? '0' : '') + hh + ':00.'; }
    var say = msg || (rs ? waitSay : '') || (DEST[sel] === 'clear' ? G.data.pond.streamCost + 'c. You have ' + G.state.save.coins + '.' : '') || (DEST[sel] === 'cabin' ? (M === POND ? 'Up the steps to the back door.' : 'Yours, up the path. The stove is lit.') : SAYS[sel]);
    if (say !== sayWas) { sayWas = say; sayLines = F.wrap(say, R[2] - 2 * U.PAD); } // Phase 133: wrapped, not cut off (wrapped only when it changes)
    for (i = 0; i < sayLines.length && i < 2; i++) F.drawText(ctx, sayLines[i], U.left(x), U.top(y) + ROWS.length * RH + 4 + i * U.ROW, 'fog_mid');
    if (!U.touch()) {
      var hx = U.left(x), hy = y + R[3] - U.PAD - U.KEY_H;
      hx += U.hint(ctx, 'SPACE', 'go', hx, hy);
      U.hint(ctx, 'ESC', 'stay', hx, hy);
    }
    ctx.globalAlpha = 1;
  }

  // A touch: a row by the row rule (the first tap selects, a tap on the selected row goes);
  // the hint "the pier" opens it; anything else, nothing.
  function tap(gx0, gy0) {
    var U = G.ui.panel, gx = U.ux(gx0), gy = U.uy(gy0); // Phase 90: UI px
    if (!on) {
      hintRect();
      if (near && gx >= HINT_R[0] - 6 && gx < HINT_R[0] + HINT_R[2] + 6 && gy >= HINT_R[1] - 8 && gy < HINT_R[1] + HINT_R[3] + 8) { var r = G.state.run; open(r && r.loc ? G.data.locations[r.loc] : null); return 'none'; }
      return '';
    }
    if (lv !== U.ver()) layout();
    if (gx < R[0] || gx >= R[0] + R[2] || gy < R[1] || gy >= R[1] + R[3]) return '';
    var i = Math.floor((gy - U.top(R[1]) + 1) / RH);
    if (i < 0 || i >= ROWS.length) return 'none';
    if (i !== sel) { sel = i; return 'none'; }
    return 'action';
  }

  return {
    step: step, draw: draw, tap: tap, at: at,
    isOpen: function () { return on; },
    busy: function () { return on || phase === 'out' || !!G.ui.cabin.restAlpha(); },
    rects: function () { return on ? RECTS : null; },
    // The map's trips to the shop and the cabin start from the pier too (Phase 67): no panel
    // until the boat leaves the pier and comes back.
    disarm: function () { armed = false; on = false; },
    // dbg.dock(): where the pier is, which shore it runs out from, its rows (Phase 76), and
    // whether the boat is at it.
    info: function () {
      var run = G.state.run, loc = run && run.loc ? G.data.locations[run.loc] : null, k, from = '';
      for (k = 0; loc && k < loc.landmarks.length; k++) if (loc.landmarks[k].kind === 'pier') from = loc.landmarks[k].from || '';
      return { stop: where, loc: run ? run.loc : '', pier: loc && loc.dock ? loc.dock.x : null, from: from, rows: (where === 'stream' && loc && loc.pond ? STREAM : menuOf(loc)).rows.slice(), boat: run && run.boat ? +run.boat.x.toFixed(1) : null, at: at(run, loc), open: on, row: on ? ROWS[sel] : '', armed: armed };
    },
    choose: function (i) { if (!on) return false; choose(i); return true; }
  };
})();
