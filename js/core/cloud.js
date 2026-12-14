var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// Phase 149: Google sign-in and cloud tapes. The save (the same SS1 string as export) is kept as
// a file in the player's own Google Drive, in the app's hidden folder (scope drive.appdata: the
// game sees only its own files, never the rest of the Drive). No library and no server:
//   - sign-in is OAuth 2.0's token flow by a full-page redirect to Google and back here, which
//     works the same on a PC, a phone and from the home screen (a popup does not);
//   - Drive is its plain REST API through fetch.
// The token lasts an hour and is kept in localStorage with its expiry; after that the player
// signs in again (one tap; Google remembers them). Nothing here touches the sim or the save's
// format: a cloud tape is exactly an exported string, loaded through the menu's importSave.
// The OAuth client id is the page's <meta name="google-client-id"> (HANDOFF.md says how to make
// one); without it the sign-in row says the game is not set up for it.
G.core = G.core || {};
G.core.cloud = (function () {
  var SCOPE = 'https://www.googleapis.com/auth/drive.appdata';
  var AUTH = 'https://accounts.google.com/o/oauth2/v2/auth';
  var API = 'https://www.googleapis.com/drive/v3/';
  var UPLOAD = 'https://www.googleapis.com/upload/drive/v3/';
  var KEY = 'softstatic_cloud', PEND = 'softstatic_cloud_pending', CLIENT = 'softstatic_cloud_client';
  var EXT = '.ss1', AUTO = 'Autosave', MAX_TAPES = 9, SYNC_GAP = 120000;

  // Hooks for tools/cloud.js (an in-memory Drive in Node) and the browser checks.
  var hooks = { fetch: null, now: null, reload: function () { acct = read(KEY) || {}; tapes = []; listed = false; bump(); } };
  function now() { return hooks.now ? hooks.now() : Date.now(); }
  function http(url, opt) { return (hooks.fetch || globalThis.fetch)(url, opt); }
  function store() { try { return globalThis.localStorage || null; } catch (e) { return null; } }
  function read(k) { var ls = store(); try { var v = ls && ls.getItem(k); return v ? JSON.parse(v) : null; } catch (e) { return null; } }
  function write(k, v) { var ls = store(); try { if (ls) { if (v === null) ls.removeItem(k); else ls.setItem(k, JSON.stringify(v)); } } catch (e) {} }

  // acct: {token, exp, email, name, sync}. sync (auto sync) is on unless turned off.
  var acct = read(KEY) || {}, tapes = [], listed = false, busy = 0, ver = 0, lastErr = '', lastPush = 0, dirty = false, timer = null, said = '';
  function bump() { ver++; }
  function keep() { write(KEY, acct); bump(); }

  function clientId() {
    var o = read(CLIENT);
    if (typeof o === 'string' && o) return o;
    return meta('google-client-id');
  }
  function meta(name) {
    if (typeof document === 'undefined' || !document.querySelector) return '';
    var m = document.querySelector('meta[name="' + name + '"]');
    return (m && m.getAttribute('content') || '').trim();
  }
  function configured() { return !!clientId(); }
  function signedIn() { return !!acct.token && acct.exp > now() + 30000; }
  // The account was signed in once on this browser, and its hour has run out.
  function expired() { return !!acct.email && !signedIn(); }
  // Where Google sends the player back: one address registered with the client id, exactly. The
  // page's folder (a trailing index.html dropped); and where the page is the address in
  // <meta name="google-redirect-uri"> but typed in another case (GitHub Pages serves
  // /softstatic/ as /SoftStatic/), that address as written, so one registration covers both.
  function redirectUri() {
    var own = location.origin + location.pathname.replace(/index\.html$/i, ''), fixed = meta('google-redirect-uri');
    return fixed && fixed.toLowerCase() === own.toLowerCase() ? fixed : own;
  }

  function rand() {
    var a = new Uint8Array(16), s = '';
    if (globalThis.crypto && crypto.getRandomValues) crypto.getRandomValues(a);
    else for (var i = 0; i < 16; i++) a[i] = (now() * (i + 7)) & 255; // never the case in a browser that has fetch
    for (var j = 0; j < 16; j++) s += ('0' + a[j].toString(16)).slice(-2);
    return s;
  }

  // Leaves for Google's sign-in page. The page's query (?debug, ?seed...) cannot ride along on
  // the redirect address (it must match the one registered exactly), so it is kept to restore.
  function signIn() {
    if (!configured()) return { ok: false, error: 'not set up for Google sign-in' };
    var st = rand();
    write(PEND, { state: st, search: location.search, at: now() });
    var q = 'client_id=' + encodeURIComponent(clientId()) +
      '&redirect_uri=' + encodeURIComponent(redirectUri()) +
      '&response_type=token&scope=' + encodeURIComponent(SCOPE) +
      '&include_granted_scopes=true&state=' + st +
      (acct.email ? '&login_hint=' + encodeURIComponent(acct.email) : '&prompt=select_account');
    location.assign(AUTH + '?' + q);
    return { ok: true };
  }

  function signOut() {
    var t = acct.token;
    acct = { sync: acct.sync };
    tapes = []; listed = false; dirty = false;
    keep();
    if (t) try { http('https://oauth2.googleapis.com/revoke?token=' + encodeURIComponent(t), { method: 'POST' }).catch(function () {}); } catch (e) {}
  }

  // Back from Google: the token (or the refusal) is in the address's #fragment. Taken only
  // when its state matches the one this browser sent, then wiped from the address bar.
  // Returns 'in', 'refused', 'reload' (the page's query is being put back) or ''.
  function handleRedirect() {
    if (typeof location === 'undefined' || !location.hash || !/(access_token|error)=/.test(location.hash)) return '';
    var h = {}, parts = location.hash.slice(1).split('&'), pend = read(PEND);
    for (var i = 0; i < parts.length; i++) { var kv = parts[i].split('='); h[decodeURIComponent(kv[0])] = decodeURIComponent((kv[1] || '').replace(/\+/g, ' ')); }
    write(PEND, null);
    var search = pend ? pend.search || '' : location.search, out = '';
    if (!pend || h.state !== pend.state) { lastErr = 'sign-in answer did not match; try again'; out = 'refused'; }
    else if (h.error) { lastErr = h.error === 'access_denied' ? 'sign-in cancelled' : 'sign-in failed (' + h.error + ')'; out = 'refused'; }
    else if (h.access_token) {
      acct.token = h.access_token;
      acct.exp = now() + (parseInt(h.expires_in, 10) || 3600) * 1000;
      if (acct.sync === undefined) acct.sync = true;
      keep(); said = 'in'; out = 'in';
    }
    if (search && search !== location.search) { location.replace(location.pathname + search); return 'reload'; }
    if (globalThis.history && history.replaceState) history.replaceState(null, '', location.pathname + location.search);
    return out;
  }

  // ---- Drive --------------------------------------------------------------------------------

  // fetch with the token. A 401 means the token is gone: the account shows as signed out.
  function call(method, url, body, type) {
    if (!signedIn()) return Promise.reject(new Error(expired() ? 'sign in again' : 'not signed in'));
    var head = { Authorization: 'Bearer ' + acct.token };
    if (type) head['Content-Type'] = type;
    busy++; bump();
    return http(url, { method: method, headers: head, body: body }).then(function (r) {
      if (r.status === 401) { acct.token = ''; acct.exp = 0; keep(); throw new Error('sign in again'); }
      if (!r.ok) return r.text().then(function (t) { throw new Error('Drive said ' + r.status + (t ? ': ' + shortErr(t) : '')); });
      return r.status === 204 ? '' : r.text();
    }).then(function (t) { busy--; bump(); return t; }, function (e) { busy--; lastErr = e.message || 'no connection'; bump(); throw e; });
  }
  function shortErr(t) { try { var j = JSON.parse(t); return (j.error && j.error.message) || t.slice(0, 60); } catch (e) { return t.slice(0, 60); } }

  // Who is signed in (shown on the CLOUD TAPE page).
  function account() {
    return call('GET', API + 'about?fields=user(displayName,emailAddress)').then(function (t) {
      var u = JSON.parse(t).user || {};
      acct.email = u.emailAddress || ''; acct.name = u.displayName || ''; keep();
      return acct;
    });
  }

  // What a tape's row shows without downloading it: the coins, the fish caught and the water.
  function summary(save) {
    var n = 0;
    for (var k in save.journal || {}) n += save.journal[k].caught || 0;
    return { coins: String(save.coins | 0), fish: String(n), loc: String(save.loc || ''), v: String(save.version | 0) };
  }

  function tapeOf(f) {
    var p = f.appProperties || {};
    return { id: f.id, name: f.name.slice(0, -EXT.length), time: Date.parse(f.modifiedTime) || 0, coins: +p.coins || 0, fish: +p.fish || 0, loc: p.loc || '' };
  }

  // The cloud tapes, newest first; the Autosave tape always on top.
  function list() {
    return call('GET', API + 'files?spaces=appDataFolder&pageSize=100&orderBy=modifiedTime%20desc&fields=' + encodeURIComponent('files(id,name,modifiedTime,appProperties)')).then(function (t) {
      var fs = JSON.parse(t).files || [], out = [];
      for (var i = 0; i < fs.length; i++) if (fs[i].name && fs[i].name.slice(-EXT.length) === EXT) out.push(tapeOf(fs[i]));
      out.sort(function (a, b) { return (b.name === AUTO) - (a.name === AUTO) || b.time - a.time; });
      tapes = out; listed = true; bump();
      return out;
    });
  }

  // Writes str (an SS1 string) to the tape called name: over the tape with id, or a new one.
  function put(name, str, props, id) {
    var B = 'softstatic' + rand(), meta = { appProperties: props };
    if (!id) { meta.name = name + EXT; meta.parents = ['appDataFolder']; }
    var body = '--' + B + '\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + JSON.stringify(meta) +
      '\r\n--' + B + '\r\nContent-Type: text/plain\r\n\r\n' + str + '\r\n--' + B + '--';
    var url = UPLOAD + 'files' + (id ? '/' + id : '') + '?uploadType=multipart&fields=id,name,modifiedTime,appProperties';
    return call(id ? 'PATCH' : 'POST', url, body, 'multipart/related; boundary=' + B).then(function (t) {
      var tp = tapeOf(JSON.parse(t));
      for (var i = 0; i < tapes.length; i++) if (tapes[i].id === tp.id) { tapes[i] = tp; bump(); return tp; }
      tapes.splice(tp.name === AUTO ? 0 : (tapes.length && tapes[0].name === AUTO ? 1 : 0), 0, tp); bump();
      return tp;
    });
  }

  function find(name) { for (var i = 0; i < tapes.length; i++) if (tapes[i].name === name) return tapes[i]; return null; }

  // The current game, saved first so the string is as it stands now.
  function current() {
    var save = G.state.save;
    G.core.save.persist(save);
    return { str: G.core.save.exportString(save), props: summary(save) };
  }

  // A new tape, Tape 1..9 (the first free number).
  function saveNew() {
    var c = current(), n = 1;
    if (tapes.length - (find(AUTO) ? 1 : 0) >= MAX_TAPES) return Promise.reject(new Error('9 tapes already; overwrite or delete one'));
    while (find('Tape ' + n)) n++;
    return put('Tape ' + n, c.str, c.props, null);
  }
  function overwrite(id) { var c = current(), t = byId(id); return put(t ? t.name : 'Tape', c.str, c.props, id); }
  function fetchTape(id) { return call('GET', API + 'files/' + encodeURIComponent(id) + '?alt=media'); }
  function remove(id) {
    return call('DELETE', API + 'files/' + encodeURIComponent(id)).then(function () {
      for (var i = 0; i < tapes.length; i++) if (tapes[i].id === id) { tapes.splice(i, 1); break; }
      bump();
    });
  }
  function byId(id) { for (var i = 0; i < tapes.length; i++) if (tapes[i].id === id) return tapes[i]; return null; }

  // ---- Auto sync ------------------------------------------------------------------------------
  // Every save written here (core/save.js persist) marks the cloud's Autosave tape as behind; it
  // is written at most every 2 minutes, and at once when the page is hidden. Quietly: a failure
  // only shows on the CLOUD TAPE page.
  function saved() {
    if (!acct.sync || !signedIn()) return;
    dirty = true;
    var wait = lastPush + SYNC_GAP - now();
    if (wait <= 0) push();
    else if (!timer && typeof setTimeout !== 'undefined') timer = setTimeout(function () { timer = null; if (dirty) push(); }, wait);
  }
  var pushing = null;
  function push() {
    if (!dirty || !signedIn() || !G.state || !G.state.save) return Promise.resolve(false);
    if (pushing) return pushing;
    dirty = false; lastPush = now();
    var save = G.state.save, str = G.core.save.exportString(save), props = summary(save);
    pushing = (listed ? Promise.resolve(tapes) : list()).then(function () {
      var a = find(AUTO);
      return put(AUTO, str, props, a ? a.id : null);
    }).then(function () { pushing = null; return true; }, function () { pushing = null; dirty = true; return false; });
    return pushing;
  }
  function setSync(on) { acct.sync = !!on; keep(); if (on) saved(); }

  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', function () { if (document.hidden && dirty) push(); });
  }

  // Called once at boot (index.html): back from Google, it says so and fetches who signed in.
  function start() {
    if (said === 'in') { if (G.ui && G.ui.hud) G.ui.hud.say('Signed in to Google.'); account().then(list).catch(function () {}); }
    else if (lastErr && G.ui && G.ui.hud) G.ui.hud.say('Google: ' + lastErr + '.');
    said = '';
  }

  var redirect = handleRedirect();

  if (typeof window !== 'undefined' && window.dbg) {
    // dbg.cloud() reads the cloud state; dbg.cloud.client(id) sets an OAuth client id on this
    // browser (over the page's meta); dbg.cloud.push() writes the Autosave tape now.
    window.dbg.cloud = function () {
      return { configured: configured(), signedIn: signedIn(), email: acct.email || '', minutesLeft: signedIn() ? Math.round((acct.exp - now()) / 60000) : 0, sync: !!acct.sync, tapes: tapes.map(function (t) { return t.name + ' ' + t.coins + 'c ' + t.fish + ' fish'; }), busy: busy, error: lastErr };
    };
    window.dbg.cloud.client = function (id) { write(CLIENT, id || null); bump(); return configured(); };
    window.dbg.cloud.push = function () { dirty = true; return push(); };
  }

  return {
    configured: configured, signedIn: signedIn, expired: expired, signIn: signIn, signOut: signOut,
    account: account, list: list, saveNew: saveNew, overwrite: overwrite, fetchTape: fetchTape, remove: remove,
    saved: saved, push: push, setSync: setSync, start: start, summary: summary,
    sync: function () { return !!acct.sync; }, email: function () { return acct.email || ''; },
    tapes: function () { return tapes; }, listed: function () { return listed; }, byId: byId,
    busy: function () { return busy > 0; }, ver: function () { return ver; },
    error: function () { return lastErr; }, clearError: function () { lastErr = ''; },
    redirect: function () { return redirect; }, AUTO: AUTO, MAX_TAPES: MAX_TAPES, SYNC_GAP: SYNC_GAP, hooks: hooks
  };
})();

if (G.core.debug) G.core.debug.addLine(function () {
  var C = G.core.cloud;
  return 'cloud ' + (!C.configured() ? 'not set up' : C.signedIn() ? 'in ' + (C.email() || '?') + (C.sync() ? ' sync' : '') + '  ' + C.tapes().length + ' tapes' + (C.busy() ? ' busy' : '') : (C.expired() ? 'expired' : 'out'));
});
