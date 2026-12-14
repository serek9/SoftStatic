#!/usr/bin/env node
// Phase 149: Google sign-in and cloud tapes (js/core/cloud.js), against an in-memory Drive
// (tools/cloud_mock.js), in Node: no browser, no Google account, no network.
//   node tools/cloud.js
// The sign-in address, the way back (state checked, the page's query restored, the token kept),
// a refused or forged answer, tapes saved, listed, loaded identical, overwritten and deleted, the
// Autosave tape written at most every 2 minutes, the 9-tape cap, a lost token, the hour running
// out, and ?tour writing nothing. Exit 1 on any failure.
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const makeDrive = require('./cloud_mock.js');
const ROOT = path.join(__dirname, '..');
const CLIENT = 'test-client.apps.googleusercontent.com';

let fails = 0;
function check(ok, what) { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) fails++; }

function memStore(init) {
  const m = new Map(Object.entries(init || {}));
  return { getItem: k => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k), _m: m };
}

// A page load: save.js then cloud.js, with this address and this browser's storage.
function page(opts) {
  const loc = { origin: opts.origin || 'http://localhost:5517', pathname: opts.path || '/', search: opts.search || '', hash: opts.hash || '', assigned: '', replaced: '' };
  loc.assign = u => { loc.assigned = u; };
  loc.replace = u => { loc.replaced = u; };
  const hist = { url: '', replaceState: (a, b, u) => { hist.url = u; loc.hash = ''; } };
  const timers = [];
  const ctx = vm.createContext({
    TextEncoder, TextDecoder, btoa, atob, URL, crypto: require('crypto').webcrypto,
    localStorage: opts.store, location: loc, history: hist,
    document: opts.meta ? { addEventListener: () => {}, querySelector: q => { const k = /name="([^"]+)"/.exec(q)[1]; return k in opts.meta ? { getAttribute: () => opts.meta[k] } : null; } } : undefined,
    setTimeout: (fn, ms) => { timers.push({ fn, ms }); return timers.length; }
  });
  for (const f of ['js/core/rng.js', 'js/core/save.js', 'js/core/cloud.js']) vm.runInContext(fs.readFileSync(path.join(ROOT, f), 'utf8'), ctx, { filename: f });
  const G = ctx.G;
  G.state = { save: G.core.save.defaults() };
  return { G, C: G.core.cloud, loc, hist, timers, ctx };
}

(async () => {
  // ---- not set up ----------------------------------------------------------------------------
  let p = page({ store: memStore() });
  check(!p.C.configured() && !p.C.signIn().ok && !p.loc.assigned, 'no client id: sign-in refused, the page stays');

  // ---- sign-in address ---------------------------------------------------------------------
  const store = memStore({ softstatic_cloud_client: JSON.stringify(CLIENT) });
  p = page({ store, search: '?debug&seed=3' });
  check(p.C.configured() && !p.C.signedIn(), 'client id set: configured, not signed in');
  p.C.signIn();
  const a = new URL(p.loc.assigned || 'http://x/');
  const pend = JSON.parse(store.getItem('softstatic_cloud_pending') || '{}');
  check(a.origin + a.pathname === 'https://accounts.google.com/o/oauth2/v2/auth', 'sign-in goes to Google\'s OAuth page');
  check(a.searchParams.get('client_id') === CLIENT && a.searchParams.get('response_type') === 'token' && a.searchParams.get('redirect_uri') === 'http://localhost:5517/',
    'client id, token flow, and the bare page address to come back to (' + a.searchParams.get('redirect_uri') + ')');
  check(a.searchParams.get('scope') === 'https://www.googleapis.com/auth/drive.appdata', 'only the app\'s own Drive folder is asked for (drive.appdata)');
  check(/^[0-9a-f]{32}$/.test(pend.state || '') && a.searchParams.get('state') === pend.state && pend.search === '?debug&seed=3', 'a random state is sent and kept, with the page\'s query');

  // ---- the address on GitHub Pages ---------------------------------------------------------
  const GH = 'https://serek9.github.io', M = { 'google-client-id': CLIENT, 'google-redirect-uri': GH + '/SoftStatic/' };
  const back = (path, meta) => { const g = page({ store: memStore(), origin: GH, path, meta }); g.C.signIn(); return new URL(g.loc.assigned).searchParams.get('redirect_uri'); };
  check(back('/SoftStatic/', M) === GH + '/SoftStatic/' && back('/SoftStatic/index.html', M) === GH + '/SoftStatic/' && back('/softstatic/', M) === GH + '/SoftStatic/',
    'GitHub Pages: /SoftStatic/, /SoftStatic/index.html and /softstatic/ all come back to the one registered address');
  check(back('/', M) === GH + '/' && page({ store: memStore(), meta: M }).C.configured(), 'another address on the site keeps its own; the meta\'s client id is read');

  // ---- forged and refused answers ------------------------------------------------------------
  const s2 = memStore({ softstatic_cloud_client: JSON.stringify(CLIENT), softstatic_cloud_pending: JSON.stringify({ state: 'aaaa', search: '' }) });
  p = page({ store: s2, hash: '#state=bbbb&access_token=evil&expires_in=3599' });
  check(p.C.redirect() === 'refused' && !p.C.signedIn() && p.loc.hash === '', 'an answer with another state is refused and wiped from the address');
  const s3 = memStore({ softstatic_cloud_client: JSON.stringify(CLIENT), softstatic_cloud_pending: JSON.stringify({ state: 'cccc', search: '' }) });
  p = page({ store: s3, hash: '#error=access_denied&state=cccc' });
  check(p.C.redirect() === 'refused' && !p.C.signedIn() && p.C.error() === 'sign-in cancelled', 'cancelled at Google: not signed in, "' + p.C.error() + '"');

  // ---- the way back ----------------------------------------------------------------------------
  let t = Date.now();
  p = page({ store, hash: '#state=' + pend.state + '&access_token=tok1&token_type=Bearer&expires_in=3599&scope=x' });
  check(p.C.redirect() === 'reload' && p.loc.replaced === '/?debug&seed=3', 'back from Google: the page\'s query is put back (' + p.loc.replaced + ')');
  check(p.C.signedIn() && !store.getItem('softstatic_cloud_pending'), 'the token is kept and the pending state is used up');
  // The reload: a plain page with the token in storage.
  p = page({ store, search: '?debug&seed=3' });
  const drive = makeDrive('tok1', { now: () => t });
  p.C.hooks.fetch = drive.fetch;
  check(p.C.signedIn() && p.C.sync(), 'after the reload: still signed in, auto sync on');
  await p.C.account();
  check(p.C.email() === 'fisher@example.com', 'the account: ' + p.C.email());

  // ---- tapes ---------------------------------------------------------------------------------
  const G = p.G, S = G.core.save;
  p.C.setSync(false);
  await p.C.list();
  check(p.C.tapes().length === 0 && p.C.listed(), 'a new account has no tapes');
  G.state.save.coins = 321; G.state.save.journal = { perch: { caught: 4 }, pike: { caught: 1 } }; G.state.save.loc = 'pines';
  const t1 = await p.C.saveNew();
  const want = S.exportString(G.state.save);
  const t2 = await p.C.saveNew();
  check(t1.name === 'Tape 1' && t2.name === 'Tape 2' && p.C.tapes().length === 2, 'Save new tape twice: Tape 1, Tape 2');
  check(t1.coins === 321 && t1.fish === 5 && t1.loc === 'pines', 'a tape\'s row knows its coins, fish and water without a download (' + t1.coins + 'c ' + t1.fish + ' fish ' + t1.loc + ')');
  let str = await p.C.fetchTape(t1.id);
  let r = S.importString(str);
  check(str === want && r.ok && r.save.coins === 321, 'Tape 1 comes back the same string, and loads');
  check(JSON.parse(store.getItem('softstatic_save_v1') ? '1' : '0') === 1, 'the game was saved to this browser before it went up');
  G.state.save.coins = 999;
  await p.C.overwrite(t1.id);
  r = S.importString(await p.C.fetchTape(t1.id));
  check(r.ok && r.save.coins === 999 && p.C.tapes().length === 2, 'Overwrite: Tape 1 now holds 999c, still 2 tapes');
  await p.C.remove(t2.id);
  check(p.C.tapes().length === 1 && Object.keys(drive.files).length === 1, 'Delete: Tape 2 gone from the list and the Drive');
  const fresh = page({ store }); fresh.C.hooks.fetch = drive.fetch;
  await fresh.C.list();
  check(fresh.C.tapes().length === 1 && fresh.C.tapes()[0].name === 'Tape 1' && fresh.C.tapes()[0].coins === 999, 'another device lists the same tape');
  r = S.importString('SS1.' + Buffer.from('{"version":1}').toString('base64') + '.00000000');
  check(!r.ok, 'a damaged tape is refused by the save\'s checksum (' + r.error + ')');

  // ---- auto sync ------------------------------------------------------------------------------
  p.C.hooks.now = () => t;
  p.C.setSync(true);                                   // turning it on marks the game as behind
  await new Promise(res => setImmediate(res)); await new Promise(res => setImmediate(res));
  const auto = () => p.C.tapes().find(x => x.name === 'Autosave');
  for (let i = 0; i < 20; i++) await Promise.resolve();
  check(!!auto() && p.C.tapes()[0].name === 'Autosave', 'auto sync on: an Autosave tape, at the top of the list');
  const pushes = () => drive.calls.filter(c => /^(POST|PATCH) \/upload/.test(c)).length;
  const n0 = pushes();
  G.state.save.coins = 1500; S.persist(G.state.save); t += 10000;
  G.state.save.coins = 1600; S.persist(G.state.save); t += 10000;
  for (let i = 0; i < 20; i++) await Promise.resolve();
  check(pushes() === n0 && p.timers.length === 1, 'two saves inside 2 minutes: nothing written yet, one timer');
  t += p.C.SYNC_GAP; p.timers.shift().fn();
  for (let i = 0; i < 20; i++) await Promise.resolve();
  r = S.importString(await p.C.fetchTape(auto().id));
  check(pushes() === n0 + 1 && r.ok && r.save.coins === 1600, 'then one write, with the newest save (' + r.save.coins + 'c)');
  p.C.setSync(false);
  t += p.C.SYNC_GAP * 2; S.persist(G.state.save);
  for (let i = 0; i < 20; i++) await Promise.resolve();
  check(pushes() === n0 + 1, 'auto sync off: a save writes nothing to the cloud');

  // ---- the cap --------------------------------------------------------------------------------
  for (let i = 0; i < 8; i++) await p.C.saveNew();
  let err = '';
  await p.C.saveNew().catch(e => { err = e.message; });
  check(p.C.tapes().length === 10 && /^9 tapes/.test(err), '9 tapes and the Autosave: a 10th is refused ("' + err + '")');

  // ---- losing the token ----------------------------------------------------------------------
  t += 3500 * 1000;
  check(!p.C.signedIn() && p.C.expired(), 'after the hour: signed out, "sign in again" (email kept: ' + p.C.email() + ')');
  err = ''; await p.C.list().catch(e => { err = e.message; });
  check(err === 'sign in again', 'a call after the hour asks to sign in again');
  const s4 = memStore({ softstatic_cloud: JSON.stringify({ token: 'old', exp: Date.now() + 3e6, sync: true }) });
  const q = page({ store: s4 }); q.C.hooks.fetch = drive.fetch;
  err = ''; await q.C.list().catch(e => { err = e.message; });
  check(err === 'sign in again' && !q.C.signedIn(), 'a token Google no longer takes (401): signed out');
  q.C.signOut();
  check(!JSON.parse(s4.getItem('softstatic_cloud')).token, 'Sign out forgets the token');

  // ---- ?tour ----------------------------------------------------------------------------------
  const s5 = memStore({ softstatic_cloud: JSON.stringify({ token: 'tok1', exp: Date.now() + 3e6, sync: true }) });
  const tr = page({ store: s5, search: '?tour' }); const d5 = makeDrive('tok1'); tr.C.hooks.fetch = d5.fetch;
  tr.G.core.save.persist(tr.G.state.save);
  for (let i = 0; i < 20; i++) await Promise.resolve();
  check(d5.calls.length === 0, '?tour: nothing saved, nothing sent to the cloud');

  console.log(fails ? fails + ' check(s) FAILED' : 'cloud: PASS');
  process.exit(fails ? 1 : 0);
})().catch(e => { console.log('FAIL ' + e.stack); process.exit(1); });
