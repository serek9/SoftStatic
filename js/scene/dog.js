var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The dog in the bow (V3.8): points at interested fish, looks down when a too-heavy fish
// is about (7.6) and stares once per location at a real hidden spot (10.3; Phase 68: the
// bark toward a legendary's spot went with the legendary fish). Never harmed, never threatened.
G.scene = G.scene || {};
G.scene.dog = (function () {
  var S = G.gfx.sprites;
  // Phase 18: the dog, drawn in the 640×360 view's pixels (24×20, HI per world
  // pixel) and drawn at 1/HI size in the old 12×10 world box, sitting in the bow facing the
  // way the boat does. One image per pose and frame, made on first use.
  var A = G.gfx.paint, HI = 2, W = 24, H = 20;
  var POSES = ['idle', 'alert', 'point', 'look_down', 'stare', 'bark', 'pet', 'sleep'];
  var FRAMES = { bark: 2, pet: 2, sleep: 2 };
  var SPRITE = {};
  for (var i = 0; i < POSES.length; i++) SPRITE[POSES[i]] = 'dog_' + POSES[i];
  // 2026-12-26 (the user: the whole game in the rooms' low-poly 90s style): each breed's poses are
  // its model of the rooms seen from the side (js/gfx/boat_art.js, tools/art/people3d.py). The
  // boat's hull and the box sled's side hide the lower rows.
  var ART_CH = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJ';
  function paint(c, B, pose, f) {
    var D = G.gfx.boatArt.dogs, fr = (D[B.id] || D[G.data.looks.dogs[0].id])[pose], rows = fr[f] || fr[0], K = G.gfx.boatArt.keysD;
    for (var y = 0; y < rows.length; y++) for (var x = 0; x < rows[y].length; x++) if (rows[y][x] !== '.') A.px(c, K[ART_CH.indexOf(rows[y][x])], x, y);
  }
  // Paintings per breed (arts[look id]), each pose and frame on first use.
  var arts = {};
  function breed(lk) { return typeof lk === 'object' && lk ? lk : G.data.lookOf(G.data.looks.dogs, lk || (G.state.save && G.state.save.look ? G.state.save.look.dog : '')); }
  function img(pose, f, flip, B) {
    var art = arts[B.id] || (arts[B.id] = {}), key = pose + f + (flip ? '<' : '');
    if (art[key]) return art[key];
    if (flip) return (art[key] = G.gfx.bake.flipped(img(pose, f, false, B), 'x'));
    return (art[key] = G.gfx.bake.layer(W, H, function (c) { A.reset(); paint(c, B, pose, f); A.reset(); }));
  }
  // Phase 47: paints every pose and frame of a breed, both ways. Returns the ms it took.
  function prebake(lk) {
    var t0 = typeof performance !== 'undefined' ? performance.now() : 0, B = breed(lk);
    for (var i = 0; i < POSES.length; i++) for (var f = 0; f < (FRAMES[POSES[i]] || 1); f++) { img(POSES[i], f, false, B); img(POSES[i], f, true, B); }
    return typeof performance !== 'undefined' ? performance.now() - t0 : 0;
  }

  var T = { alert: 0.5, point: 0.7 }, HOLD = 0.6;

  // 10.3: px from the boat at which the dog notices its hidden spot, and how long it stares (s).
  var CUE = { stareR: 110, stare: 4 };

  function create() { return { pose: 'idle', t: 0, hold: 0, manual: 0, cue: '', petT: 0,
    voiceT: 0, since: 999, woofs: 0, woofT: 0, want: '', wantT: 0, bouts: 0, said: 0, last: '' }; }

  // Phase 42 (PLAN_TACKLE.md): the dog's voice. Now and then, by itself, a bout of 1-3 soft
  // woofs (VOICE.gap0..gap1 s apart); and as a reaction to something (request(): a fish
  // jumping near the boat, a big catch landed, the shop's bell; birds in Phase 49), but not
  // within VOICE.react s of the last bout. Never while a fish bites or is being hooked (the
  // scene says when: ctx.block), never while it sleeps or is being petted, and not at all
  // with settings.dogBark off (ctx.on false).
  // G.vrng only: the voice is presentation.
  var VOICE = { gap0: 180, gap1: 480, react: 90, delay: 0.4, woof0: 0.35, woof1: 0.55, retry: 45 };
  var REACT = { jump: 1, catch: 1, bell: 1, bird: 1, cue: 1 };

  // Asks for a bout: why (a REACT key). The cue's bark always answers; the rest only after a quiet spell.
  function request(d, why) {
    if (!REACT[why] || d.woofs > 0 || d.want) return false;
    if (why !== 'cue' && d.since < VOICE.react) return false;
    d.want = why; d.wantT = VOICE.delay;
    return true;
  }

  function startBout(d, n, why, rng, pose) {
    d.woofs = n; d.woofT = 0; d.since = 0; d.bouts++; d.last = why;
    if (pose && !(d.manual > 0 && (d.pose === 'stare' || d.pose === 'pet'))) setPose(d, 'bark', n * VOICE.woof1 + 0.4);
  }

  // Steps the voice; returns how many woofs to play this step (0 or 1).
  // ctx: {on: the setting, block: a bite or the hook-set under way}.
  function voice(d, dt, ctx, rng) {
    d.since += dt;
    if (d.voiceT <= 0) d.voiceT = VOICE.gap0 + (VOICE.gap1 - VOICE.gap0) * rng.next();
    var quiet = !ctx.on || ctx.block || d.pose === 'sleep' || d.pose === 'pet';
    if (d.want) {
      d.wantT -= dt;
      if (quiet && d.want !== 'cue') d.want = '';
      else if (d.wantT <= 0) {
        if (ctx.on && !ctx.block) startBout(d, d.want === 'cue' ? 2 : 1 + Math.floor(rng.next() * 2), d.want, rng, d.want !== 'cue');
        d.want = '';
      }
    }
    if (d.woofs === 0) {
      d.voiceT -= dt;
      if (d.voiceT <= 0) {
        if (quiet) d.voiceT = VOICE.retry;                  // not now: try again in a while
        else if (d.since < VOICE.react) d.voiceT = VOICE.react - d.since; // a bout just now: not on its heels
        else { startBout(d, 1 + Math.floor(rng.next() * 3), 'idle', rng, true); d.voiceT = 0; }
      }
      return 0;
    }
    if (ctx.block || !ctx.on) { d.woofs = 0; return 0; }  // a bite cuts a bout short
    d.woofT -= dt;
    if (d.woofT > 0) return 0;
    d.woofs--; d.said++;
    d.woofT = VOICE.woof0 + (VOICE.woof1 - VOICE.woof0) * rng.next();
    return 1;
  }

  // Returns false for an unknown pose. manual (s) keeps the pose against step() (debug).
  function setPose(d, pose, manual) {
    if (!SPRITE[pose]) return false;
    if (d.pose !== pose) { d.pose = pose; d.t = 0; }
    if (manual) d.manual = manual;
    return true;
  }

  // Audit P1-6: petting holds the 'pet' pose for PET.hold s, at most once every PET.again s,
  // and never cuts into the stare or the bark. Returns true when the dog was petted.
  var PET = { hold: 2, again: 3 };
  function pet(d) {
    if (d.petT > 0 || (d.manual > 0 && (d.pose === 'stare' || d.pose === 'bark'))) return false;
    setPose(d, 'pet', PET.hold);
    d.petT = PET.again;
    return true;
  }

  // 10.3: the stare (once per location, saved in flags.dogStare). Returns the spot id that
  // set off a cue this step, or ''. Phase 68: the bark at a legendary spot went with the
  // legendary fish; the dog still barks now and then on its own (Phase 42).
  function cues(d, save, loc, boatX, data) {
    var spots = loc.spots || [], i, s;
    for (i = 0; i < spots.length; i++) {
      s = spots[i];
      var dist = Math.abs(boatX - s.x);
      if (s.kind === 'hidden' && !save.flags.dogStare[loc.id] && dist <= CUE.stareR) {
        save.flags.dogStare[loc.id] = true;
        setPose(d, 'stare', CUE.stare); d.cue = s.id;
        return s.id;
      }
    }
    return '';
  }

  // info: {interest 0..1, tooHeavyNear}.
  function want(info) {
    if (!info) return 'idle';
    if (info.tooHeavyNear) return 'look_down';
    if (info.interest >= T.point) return 'point';
    if (info.interest >= T.alert) return 'alert';
    return info.sleep ? 'sleep' : 'idle';
  }

  function step(d, dt, info) {
    d.t += dt;
    d.hold -= dt;
    if (d.petT > 0) d.petT -= dt;
    if (d.manual > 0) { d.manual -= dt; return; }
    var w = want(info);
    if (w !== d.pose && d.hold <= 0) { setPose(d, w); d.hold = HOLD; }
  }

  // Phase 24: where each sitting pose's head is (view px in the painting), for the ears that
  // stream back in the wind of a moving boat; the sleeping dog keeps its ears down.
  var HEAD = { idle: [18, 5], alert: [18, 4], point: [20, 8], look_down: [18, 9], stare: [17, 5], bark: [18, 5], pet: [18, 4] };

  // wind 0..1 (optional): how fast the boat moves; above 0.3 an ear flutters back (a husky's
  // stands). lk (optional, Phase 47): a breed's id or record instead of save.look's.
  function draw(ctx, d, x, y, flip, wind, lk) {
    var B = breed(lk), n = FRAMES[d.pose] || 1, f = Math.floor(d.t * (d.pose === 'pet' ? 7 : (d.pose === 'sleep' ? 0.7 : 5))) % n;
    ctx.drawImage(img(d.pose, f, flip, B), x, y, W / HI, H / HI);
    var h = HEAD[d.pose];
    if (!h || !(wind > 0.3) || B.ears === 'prick') return;
    var P = G.gfx.sprites.PALETTE, len = 2 + Math.round(2 * Math.min(1, wind)), flap = Math.round(Math.sin(d.t * 22)), q = 1 / HI;
    for (var i = 0; i < len; i++) {
      var ex = h[0] - 4 - i, ey = h[1] - 1 + (i > 0 ? flap : 0);
      ctx.fillStyle = P[i === len - 1 ? B.ear[2] : B.ear[1]];
      ctx.fillRect(x + (flip ? W - 1 - ex : ex) * q, y + ey * q, q, q);
    }
  }

  // Phase 47: the woof's playback rate for the breed on the boat.
  function barkPitch(lk) { return breed(lk).bark; }

  return { POSES: POSES, FRAMES: FRAMES, prebake: prebake, barkPitch: barkPitch, breed: breed, T: T, CUE: CUE, PET: PET, VOICE: VOICE, request: request, voice: voice, create: create, setPose: setPose, pet: pet, want: want, cues: cues, step: step, draw: draw };
})();
