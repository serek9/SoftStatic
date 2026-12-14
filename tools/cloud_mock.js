// Phase 149: an in-memory Google Drive (the appDataFolder only) and its about and revoke calls,
// as a fetch. tools/cloud.js uses it in Node; the browser checks put it in the page
// (G.core.cloud.hooks.fetch = SoftStaticDrive(token).fetch) so no Google account is needed.
// Not part of the game: index.html never loads it.
(function (root) {
  function makeDrive(token, opts) {
    opts = opts || {};
    var files = {}, n = 0, calls = [], clock = opts.now || function () { return Date.now(); };
    function res(status, body) {
      var text = body === undefined ? '' : (typeof body === 'string' ? body : JSON.stringify(body));
      return Promise.resolve({ status: status, ok: status >= 200 && status < 300, text: function () { return Promise.resolve(text); } });
    }
    function meta(f) { return { id: f.id, name: f.name, modifiedTime: new Date(f.t).toISOString(), appProperties: f.props }; }
    function parts(body, type) {
      var b = /boundary=([^;]+)/.exec(type)[1], seg = body.split('--' + b), out = [];
      for (var i = 1; i < seg.length; i++) {
        if (seg[i].indexOf('--') === 0) break;
        var s = seg[i].replace(/^\r\n/, ''), k = s.indexOf('\r\n\r\n');
        out.push(s.slice(k + 4).replace(/\r\n$/, ''));
      }
      return out;
    }
    function fetch(url, o) {
      o = o || {};
      var m = o.method || 'GET', h = o.headers || {}, u = new URL(url);
      calls.push(m + ' ' + u.pathname);
      if (u.hostname === 'oauth2.googleapis.com') return res(200, {});
      if (opts.offline) return Promise.reject(new TypeError('Failed to fetch'));
      if (h.Authorization !== 'Bearer ' + token) return res(401, { error: { message: 'Invalid Credentials' } });
      var p = u.pathname, id = (/\/files\/([^/]+)$/.exec(p) || [])[1];
      if (p === '/drive/v3/about') return res(200, { user: { displayName: 'Test Fisher', emailAddress: 'fisher@example.com' } });
      if (p === '/drive/v3/files' && m === 'GET') {
        if (u.searchParams.get('spaces') !== 'appDataFolder') return res(403, { error: { message: 'only appDataFolder' } });
        var l = Object.keys(files).map(function (k) { return files[k]; }).sort(function (a, b) { return b.t - a.t; });
        return res(200, { files: l.map(meta) });
      }
      if (p.indexOf('/upload/drive/v3/files') === 0) {
        if (u.searchParams.get('uploadType') !== 'multipart') return res(400, { error: { message: 'uploadType' } });
        var pr = parts(o.body, h['Content-Type']), md = JSON.parse(pr[0]), f;
        if (m === 'POST') {
          if (!md.parents || md.parents[0] !== 'appDataFolder') return res(403, { error: { message: 'not in appDataFolder' } });
          f = files['f' + (++n)] = { id: 'f' + n, name: md.name, props: {}, body: '' };
        } else if (m === 'PATCH') { f = files[id]; if (!f) return res(404, { error: { message: 'File not found' } }); }
        else return res(405);
        f.body = pr[1]; f.t = Math.max(clock(), (f.t || 0) + 1);
        for (var k in md.appProperties || {}) f.props[k] = String(md.appProperties[k]);
        return res(200, meta(f));
      }
      if (id && m === 'GET' && u.searchParams.get('alt') === 'media') return files[id] ? res(200, files[id].body) : res(404, { error: { message: 'File not found' } });
      if (id && m === 'DELETE') { if (!files[id]) return res(404); delete files[id]; return res(204); }
      return res(400, { error: { message: 'mock: ' + m + ' ' + p } });
    }
    return { fetch: fetch, files: files, calls: calls, setOffline: function (v) { opts.offline = v; } };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = makeDrive;
  else root.SoftStaticDrive = makeDrive;
})(typeof globalThis !== 'undefined' ? globalThis : this);
