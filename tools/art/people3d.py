# The rooms' people as low-poly models of the late 90s (2026-12-26, the user: "keep that low poly
# 90s aesthetic so the whole game keeps the same style"): the four fishers, the four dogs and Rusty,
# each a few hundred flat-shaded faces, posed, lit as the rooms are (warm from above and the left, a
# plum dark) and drawn from the rooms' own high camera, then sampled down to their size.
#   python3 tools/art/people3d.py                       writes js/gfx/people_art.js, js/gfx/boat_art.js and
#                                                       their keys in js/gfx/sprites.js
#   python3 tools/art/people3d.py rooms.png             only a preview of the rooms' set, at 4x
#   python3 tools/art/people3d.py x boat.png            only a preview of the boat's set, at 8x
# Units are room pixels: x to the figure's left hand side as seen from the front, y up, z forward.
import math, os, re, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
SS = 6; PITCH = math.radians(22); JIT = .9
LIGHT = np.array([-.5, .72, .48]); LIGHT /= np.linalg.norm(LIGHT)
AMB = np.array([.50, .43, .50]); SUN = np.array([.68, .62, .50]); INK = (20, 11, 16)

# ---- meshes: a list of faces, each (points in place, points at rest, colour or a function of the rest points)
def rot(ax, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def ring(y, w, d, ch=.3, cx=0, cz=0):
    """A chamfered rectangle: half width w, half depth d, its corners cut by ch of the shorter."""
    c = min(w, d) * ch
    return [(cx + x, y, cz + z) for x, z in ((-w + c, d), (w - c, d), (w, d - c), (w, -d + c), (w - c, -d), (-w + c, -d), (-w, -d + c), (-w, d - c))]
def loft(rings, col, caps=True):
    """Skins rings together, bottom up. col: a colour, a function, or one per band."""
    R = [np.array(ring(*r), float) for r in rings]; F = []
    if JIT:
        for q in R:
            h = np.sin(q @ np.array([[12.9, 39.3, 71.7], [78.2, 11.1, 27.3], [37.7, 93.9, 53.1]])) * 437.5; q += (h - np.floor(h) - .5) * [JIT, JIT * .5, JIT]
    for i in range(len(R) - 1):
        c = col[i] if isinstance(col, list) else col
        for k in range(8):
            q = np.array([R[i][k], R[i][(k + 1) % 8], R[i + 1][(k + 1) % 8], R[i + 1][k]]); F.append((q, q.copy(), c))
    if caps:
        a, b = (col[0], col[-1]) if isinstance(col, list) else (col, col)
        F.append((R[0][::-1].copy(), R[0][::-1].copy(), a)); F.append((R[-1].copy(), R[-1].copy(), b))
    return F
def box(x, y, z, w, h, d, col, ch=.12): return loft([(y, w / 2, d / 2, ch, x, z), (y + h, w / 2, d / 2, ch, x, z)], col)
def quad(pts, col): q = np.array(pts, float); return [(q, q.copy(), col)]
def turn(F, ax, a, piv=(0, 0, 0)):
    M = rot(ax, a); p = np.array(piv, float); return [((q - p) @ M.T + p, r, c) for q, r, c in F]
def move(F, x=0, y=0, z=0): v = np.array([x, y, z], float); return [(q + v, r, c) for q, r, c in F]
def scale(F, k): return [(q * k, r, c) for q, r, c in F]
def flipx(F): return [((q * [-1, 1, 1])[::-1], (r * [-1, 1, 1])[::-1], c) for q, r, c in F]

# ---- the renderer: orthographic from above, a z-buffer, one shade a face, a worn texture in the grain of a 64-pixel map
def render(F, face, W, H, foot, pitch=math.degrees(PITCH), line=True, cx=None, lit=None):
    lit = LIGHT if lit is None else lit
    yaw = {'down': 0, 'right': 90, 'up': 180, 'left': 270}.get(face, face); M = rot('y', yaw); P = rot('x', pitch); cx = W / 2 if cx is None else cx
    C = np.zeros((H * SS, W * SS, 3)); Z = np.full((H * SS, W * SS), -1e9); A = np.zeros((H * SS, W * SS), bool)
    for q, r, col in F:
        w = q @ M.T; v = w @ P.T
        sx = (v[:, 0] + cx) * SS; sy = (foot - v[:, 1]) * SS
        for t in range(1, len(q) - 1):
            i = (0, t, t + 1); n = np.cross(v[t] - v[0], v[t + 1] - v[0]); ln = np.linalg.norm(n)
            if ln < 1e-9: continue
            n = n / ln; n = n if n[2] > 0 else -n; nw = P.T @ n                  # back to the room, where the light is
            sh = AMB + SUN * max(0, float(nw @ lit)) + .10 * max(0, nw[1]); X, Y, z = sx[list(i)], sy[list(i)], v[list(i), 2]; R = r[list(i)]
            x0, x1 = max(0, int(X.min())), min(W * SS, int(X.max()) + 2); y0, y1 = max(0, int(Y.min())), min(H * SS, int(Y.max()) + 2)
            if x1 <= x0 or y1 <= y0: continue
            D = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(D) < 1e-9: continue
            gy, gx = np.mgrid[y0:y1, x0:x1] + .5
            a = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / D; b = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / D; c = 1 - a - b
            zz = a * z[0] + b * z[1] + c * z[2]; m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (zz > Z[y0:y1, x0:x1])
            if not m.any(): continue
            rp = a[m][:, None] * R[0] + b[m][:, None] * R[1] + c[m][:, None] * R[2]
            base = np.asarray(col(rp) if callable(col) else col, float)
            h = np.sin(np.floor(rp[:, 0] / 1.3) * 12.99 + np.floor(rp[:, 1] / 1.3) * 78.2 + np.floor(rp[:, 2] / 1.3) * 37.7) * 43758.5; h = h - np.floor(h)
            wy = (a * w[i[0], 1] + b * w[i[1], 1] + c * w[i[2], 1])[m]
            C[y0:y1, x0:x1][m] = base * sh * (.955 + .09 * h[:, None]) * (.86 + .14 * np.clip(wy / 26, 0, 1))[:, None]
            Z[y0:y1, x0:x1][m] = zz[m]; A[y0:y1, x0:x1] |= m
    k = A.reshape(H, SS, W, SS).mean((1, 3)); s = (C * A[..., None]).reshape(H, SS, W, SS, 3).sum((1, 3)) / np.maximum(1, A.reshape(H, SS, W, SS).sum((1, 3)))[..., None]
    on = k >= .45; o = np.zeros_like(on); o[1:] |= on[:-1]; o[:-1] |= on[1:]; o[:, 1:] |= on[:, :-1]; o[:, :-1] |= on[:, 1:]; o &= ~on
    s = s.clip(0, 255)
    if not line: return s, on
    s[o] = INK; return s, on | o

# ---- colours, muted to the rooms
SKIN = (222, 158, 116); TAN = (168, 106, 72); BOOT = (112, 60, 36); DARK = (34, 22, 26); CREAM = (222, 202, 170); DENIM = (72, 76, 106)
def sh(c, k): return tuple(min(255, v * k) for v in c)
def plaid(a, b, s=3.4):
    a, b = np.array(a, float), np.array(b, float)
    def f(p):
        u = (np.floor((p[:, 0] + p[:, 2]) / s * 2) % 2) + (np.floor(p[:, 1] / s * 2) % 2); return a + (b - a) * (u / 2)[:, None]
    return f

# ---- a person. Facing +z, 48 or so tall; st: 0 standing, 1 and 2 the two strides
def person(L, st=0, armr=None, arml=None, extra=None, lids=False):
    sw = {0: 0, 1: 1, 2: -1}[st]; F = []; coat, wide, deep = L['coat'], L.get('wide', 1), L.get('deep', 1.2); hem = L.get('hem', 13)
    arm = L.get('sleeve', coat); up = 14 if hem >= 13 else hem + 1
    for s in (-1, 1):                                                # legs
        a = -27 * sw * s; g = loft([(3, 2.8, 3.4, .3), (8, 3.0, 3.6, .3), (15, 3.6, 4.5, .3)], L['trousers'])
        g += loft([(0, 3.1, 4.3, .3, 0, 1.0), (2.1, 3.1, 4.2, .35, 0, .9), (3.2, 3.0, 3.1, .35, 0, 0), (5.2, 3.1, 3.2, .3)], L.get('boots', BOOT))
        g = turn(g, 'x', a, (0, 14, 0)); F += move(g, x=s * 3.7 * wide, y=max(0, abs(sw) * .5))
    belly = L.get('belly', 0)
    F += loft([(hem - 1, 7.1 * wide, 4.9 * deep, .4), (hem + 1.5, 7.4 * wide, 5.2 * deep + belly * .7, .4, 0, belly * .35), (21, 7.4 * wide, 5.7 * deep + belly, .4, 0, belly * .5), (25.6, 7.5 * wide, 5.3 * deep, .4), (28.6, 5.4, 4.2, .45), (30.4, 3.2, 3.0, .4)], coat)
    if L.get('zip'): F += quad([(-.55, hem, 5.6), (.55, hem, 5.6), (.55, 27, 5.2), (-.55, 27, 5.2)], L['zip'])
    if L.get('pockets'):
        for s in (-1, 1): F += box(s * 4.1, hem + 2.2, 4.9 * deep, 3.9, 3.6, 1.1, L['pockets'])
    if L.get('collar'): F += loft([(27.2, 6.4, 5.4, .4), (30.2, 5.9, 5.0, .4)], L['collar'])
    if L.get('hood'): F += loft([(25.5, 6.6, 3.2, .4, 0, -3.6), (30.5, 6.0, 3.0, .4, 0, -4.0), (31.6, 4, 1.6, .4, 0, -4.2)], L['hood'])
    for s in (-1, 1):                                                # arms, hung from the shoulder
        g = loft([(15.6, 2.5, 3.0, .35), (21, 2.7, 3.3, .35), (25.6, 2.8, 3.5, .38), (27.8, 1.5, 2.4, .45)], arm) + loft([(12.4, 1.7, 2.0, .35), (15.8, 2.0, 2.2, .35)], L['skin'])
        ov = armr if s < 0 else arml
        g = turn(g, 'z', s * 11, (0, 27, 0)); g = turn(g, 'x', (24 * sw * s) if ov is None else ov, (0, 27, 0))
        if ov is not None: g = turn(g, 'y', -s * 24, (0, 27, 0))
        F += move(g, x=s * 8.1 * wide)
    H = head(L, lids); F += move(turn(scale(H, 1.12), 'x', -10, (0, 3, 0)), y=28.6)
    if extra: F += extra
    return move(F, y=-.7 * abs(sw)) if sw else F
def head(L, lids=False, both=True):                              # both: the eyes in front too, or 'side' only
    s, hair, F = L['skin'], L['hair'], []
    F += loft([(0, 4.2, 4.2, .4, 0, .3), (2.2, 6.4, 6.0, .38, 0, .2), (6, 7.3, 6.7, .36), (11, 7.4, 6.9, .36), (15, 6.2, 5.8, .4)], s)
    F += box(0, 4.7, 7.2, 2.1, 2.3, 1.8, sh(s, .96), .3)                                          # the nose
    for k in (-1, 1): F += box(k * 7.6, 4.8, -.4, 1.7, 3.4, 2.5, sh(s, .92), .3)                      # the ears
    if L.get('smile') or lids:
        for k in (-1, 1): F += quad([(k * 3.2 - 1.5, 7.2, 7.5), (k * 3.2 + 1.5, 7.2, 7.5), (k * 3.2 + 1.5, 8.3, 7.5), (k * 3.2 - 1.5, 8.3, 7.5)], DARK)
    elif both != 'side':
        for k in (-1, 1): F += quad([(k * 3.3 - .95, 6.4, 7.5), (k * 3.3 + .95, 6.4, 7.5), (k * 3.3 + .95, 9.1, 7.5), (k * 3.3 - .95, 9.1, 7.5)], DARK)
    if not (L.get('smile') or lids):                               # the same eyes seen from the side
        for k in (-1, 1): F += quad([(k * 7.95, 6.4, 3.3), (k * 7.95, 6.4, 5.2), (k * 7.95, 9.1, 5.2), (k * 7.95, 9.1, 3.3)], DARK)
    if L.get('brow'):
        for k in (-1, 1): F += box(k * 3.4, 9.9, 6.9, 3.1, 1.1, 1.0, L['brow'], .1)
    if hair:                                                       # the hair round the back and the temples, a fringe
        F += loft([(3.2, 7.5, 4.6, .4, 0, -3.0), (9, 8.0, 5.4, .4, 0, -2.4), (13, 7.9, 6.6, .4, 0, -1)], hair)
        if L.get('fringe', True): F += box(0, 11.0, 5.6, 12.8, 2.6, 3.6, hair, .3)
    if L.get('beard'):
        b = L['beard']; n = L.get('beardlen', 0)
        F += loft([(-1.2 - n, 3.6 + n * .5, 2.6, .4, 0, 2.6 + n * .2), (1.4, 6.7 + n * .25, 5.6 + n * .15, .36, 0, 1.0), (4.0, 7.5, 5.7, .36, 0, 1.2), (6.6, 7.6, 3.2, .36, 0, 0)], b)
        F += box(0, 3.3, 7.2, 6.4 + n * .5, 1.5, 1.5, sh(b, 1.06), .3)                                   # the moustache
    else: F += quad([(-1.4, 2.5, 6.45), (1.4, 2.5, 6.45), (1.4, 3.2, 6.6), (-1.4, 3.2, 6.6)], sh(s, .62))
    F += move(HATS[L['hat']](L), y=1.5, z=-.5); return F
def rib(c): return lambda p: np.array(c, float) * (1 - .16 * (np.floor((np.arctan2(p[:, 0], p[:, 2]) * 5.1)) % 2))[:, None]
def hat_knit(L):
    c = L['hatc']; r = rib(c)
    return loft([(10.4, 8.7, 8.2, .4), (14.2, 8.9, 8.4, .4)], rib(sh(c, .82))) + loft([(14.0, 8.3, 7.8, .4, 0, -.1), (17.6, 7.9, 7.5, .42, 0, -.4), (20.4, 5.4, 5.2, .42, 0, -.9), (21.6, 2.2, 2.2, .4, 0, -1.2)], r)
def hat_slouch(L):
    c = L['hatc']
    return loft([(10.6, 8.9, 8.4, .4), (14.0, 9.2, 8.7, .4)], sh(c, .74)) + loft([(13.8, 8.7, 8.2, .4), (17.4, 9.0, 8.4, .42, 0, -.6), (20.6, 6.6, 6.4, .42, 0, -1.7), (22.2, 2.8, 2.8, .4, 0, -2.6)], c)
def hat_lamp(L):
    return hat_knit(L) + loft([(11.4, 9.0, 8.5, .4), (13.2, 9.1, 8.6, .4)], (46, 38, 44)) + box(0, 10.8, 9.0, 4.4, 3.8, 1.9, (92, 86, 92), .3) + quad([(-1.5, 11.4, 10.1), (1.5, 11.4, 10.1), (1.5, 14.0, 10.1), (-1.5, 14.0, 10.1)], (400, 372, 280))
def hat_bucket(L):
    c = L['hatc']
    return loft([(9.7, 12.0, 11.4, .42), (10.4, 12.0, 11.4, .42), (12.6, 8.7, 8.2, .42)], [sh(c, .7), c]) + loft([(12.4, 8.6, 8.1, .42), (17.6, 7.6, 7.2, .42), (19.4, 5.4, 5.0, .42)], [c, sh(c, 1.05)]) + loft([(12.5, 8.8, 8.3, .42), (13.8, 8.6, 8.1, .42)], sh(c, .72))
def hat_trucker(L):
    c = L['hatc']; F = loft([(10.8, 8.5, 8.0, .4), (15.4, 8.3, 7.8, .42), (18.8, 6.4, 6.0, .42, 0, -.3), (20.2, 2.8, 2.6, .4, 0, -.5)], c)
    F += loft([(11.3, 5.9, 3.0, .3, 0, 5.4), (15.4, 5.6, 2.9, .3, 0, 5.3), (18.2, 4.3, 2.2, .35, 0, 4.0)], CREAM)      # the pale front, and a fish on it
    F += quad([(-3.0, 14.0, 8.5), (1.4, 12.9, 8.5), (1.4, 15.2, 8.3), (-3.0, 14.4, 8.4)], (92, 104, 50)) + quad([(1.2, 14.0, 8.5), (3.3, 12.8, 8.5), (3.3, 15.3, 8.3), (1.2, 14.2, 8.4)], (92, 104, 50))
    return F + loft([(11.2, 6.8, 4.4, .5, 0, 9.2), (12.1, 6.4, 4.0, .5, 0, 8.8)], sh(c, .86))
HATS = {'knit': hat_knit, 'slouch': hat_slouch, 'lamp': hat_lamp, 'bucket': hat_bucket, 'trucker': hat_trucker}

PEOPLE = {
    'red_cap': dict(coat=(98, 112, 58), zip=(60, 68, 38), pockets=(84, 98, 50), collar=(112, 126, 68), trousers=(64, 62, 86), skin=SKIN, hair=(74, 42, 30), hat='slouch', hatc=(162, 72, 46)),
    'knit_hat': dict(coat=(142, 88, 54), zip=(92, 56, 36), collar=CREAM, trousers=(88, 60, 46), skin=SKIN, hair=(188, 146, 96), brow=(170, 132, 90), beard=(184, 160, 128), hat='knit', hatc=(66, 116, 116)),
    'rain_hat': dict(coat=(218, 160, 48), zip=(150, 104, 34), pockets=(196, 140, 42), hood=(202, 146, 44), hem=9, trousers=(58, 62, 88), skin=TAN, hair=(48, 32, 30), hat='bucket', hatc=(226, 170, 56)),
    'headlamp': dict(coat=plaid((168, 58, 46), (104, 34, 38)), zip=(82, 28, 32), collar=(150, 52, 42), trousers=DENIM, skin=SKIN, hair=(80, 50, 38), brow=(70, 44, 34), beard=(104, 66, 46), hat='lamp', hatc=(96, 86, 96)),
}
_sh, _pl = plaid((172, 60, 46), (118, 38, 38)), np.array((66, 70, 98), float)
def bib(p):                                                        # Rusty's overalls over his check shirt
    c = _sh(p); y, x, z = p[:, 1], np.abs(p[:, 0]), p[:, 2]
    m = (y < 19.5) | ((z > 0) & (x < 5.2) & (y < 25)) | ((x > 3.2) & (x < 5.6)); c = np.where(m[:, None], _pl, c); b = (z > 0) & (np.abs(x - 4.4) < .9) & (np.abs(y - 24.2) < .9)
    return np.where(b[:, None], np.array((214, 160, 74.)), c)
RUSTY = dict(coat=bib, sleeve=_sh, trousers=(66, 70, 98), wide=1.2, deep=1.2, belly=2.2, skin=(226, 156, 118), hair=(216, 204, 188), fringe=False, brow=(226, 216, 200), beard=(232, 222, 206), beardlen=3.2, smile=True, hat='trucker', hatc=(104, 114, 56))

# ---- a dog: standing (0), trotting (1, 2) or sitting (3)
def dog(B, st, ht=-9, hw=0, hy_=0, hz_=0, tl=0, wag=0, paw=False, shut=False, bark=False):
    c, w = B['coat'], B.get('white', B['coat']); chest, leg = B.get('chest', w), B.get('leg', w); n = B.get('fluff', 1); F = []; far = B.get('body', c)
    if st == 3:
        g = loft([(-1, 6.6 * n, 6.2, .42), (4, 7.4 * n, 7.0, .42), (11, 6.5 * n, 6.0, .42), (17, 4.7 * n, 4.7, .42)], B.get('sit', far)); F += move(turn(g, 'x', 24), y=2.4, z=-5.4)
        F += loft([(6, 3.6 * n, 2.6, .4, 0, 3.6), (12, 4.6 * n, 3.2, .4, 0, 3.6), (18, 3.6 * n, 2.6, .4, 0, 3.4)], chest)
        for s in (-1, 1):
            g = loft([(0, 1.9, 2.8, .35, s * 3.3, 5.8), (2, 1.9, 2.5, .35, s * 3.3, 5.4), (3, 1.7, 1.8, .35, s * 3.3, 4.9), (11, 2.2, 2.3, .35, s * 3.2, 3.6)], leg)
            F += turn(g, 'x', -62, (0, 11, 4)) if paw and s > 0 else g                                                    # the forelegs, one lifted to point
            F += loft([(0, 2.7, 4.9, .4, s * 6.4, -2.2), (3, 3.1, 5.0, .4, s * 6.3, -3.0), (8, 2.4, 3.6, .4, s * 5.8, -4.0)], c) + loft([(0, 2.1, 2.7, .4, s * 6.6, 2.4), (2.2, 1.9, 2.3, .4, s * 6.6, 2.1)], leg)
        hy, hz = 17.2, 3.0; T = tail(B, None); F += move(turn(turn(T, 'x', -12 + tl), 'y', wag), y=3.0 + tl * .03, z=-9.6)
    else:
        k = (0, 1, -1)[st]; g = loft([(-9.5, 4.7 * n, 4.6 * n, .42), (-6, 5.6 * n, 5.3 * n, .42), (4, 5.7 * n, 5.7 * n, .42), (9, 4.4 * n, 4.7 * n, .42)], far); F += move(turn(g, 'x', 90), y=14.2)
        F += loft([(10, 3.7 * n, 2.4, .4, 0, 7.6), (15, 4.4 * n, 3.0, .4, 0, 8.0), (20, 3.4 * n, 2.8, .4, 0, 7.6)], chest)
        F += move(turn(loft([(0, 4.2 * n, 4.2 * n, .42), (8, 3.8 * n, 3.9, .42)], c), 'x', 32), y=15.5, z=5.0)                                        # the neck
        for s in (-1, 1):
            for z, d in ((6.6, 1), (-6.8, -1)):
                g = loft([(0, 1.9, 2.6, .35, 0, .7), (1.8, 1.8, 2.2, .35, 0, .5), (3, 1.6, 1.7, .35), (8, 2.0, 2.3, .35), (13, 2.7, 3.1, .35)], leg if d > 0 or B.get('leg') else c)
                F += move(turn(g, 'x', 25 * k * s * d, (0, 13, 0)), x=s * 3.6, z=z)
        hy, hz = 18.6, 10.6; T = tail(B, k); F += move(T, y=17.0, z=-9.0)
    F += move(turn(turn(doghead(B, shut, bark), 'x', ht), 'y', hw), y=hy + hy_, z=hz + hz_); return scale(F, B.get('size', 1))
def tail(B, k):
    c, t = B['coat'], B['tail']; q = k; k = k or 0
    if t == 'curl': return turn(loft([(0, 1.8, 1.8, .4), (5, 2.5, 2.5, .4, 0, .4), (9, 2.6, 2.4, .4, 0, 2.6)], c) + loft([(8.6, 2.4, 2.2, .4, 0, 4.0), (5.0, 1.7, 1.6, .4, 0, 5.6)], B['white']), 'z', 8 * k)
    if t == 'low': return turn(loft([(0, 1.7, 1.7, .4), (6, 2.1, 2.0, .4), (11, .9, .9, .4)], [c, B['white']]), 'x', -118 if q is not None else -78)
    return turn(turn(loft([(0, 1.7, 1.7, .4), (5, 2.8, 2.4, .4), (10, 2.6, 2.2, .4), (14, .8, .8, .4)], c), 'x', -76), 'y', 16 * k)
def dogsleep(B, br):                                               # curled down on the boards, its chin on its paws; br: the breath
    c, w = B['coat'], B.get('white', B['coat']); n = B.get('fluff', 1); F = []
    F += move(turn(loft([(-13, 4.4 * n, 3.6 + br, .42), (-8, 6.4 * n, 5.0 + br, .42), (3, 6.2 * n, 5.0 + br, .42), (10, 4.4 * n, 3.8, .42)], B.get('body', c)), 'x', 90), y=5.0 + br, z=-2)
    for s in (-1, 1): F += box(s * 3.6, 0, 12, 3.2, 2.6, 8, B.get('leg', w), .3)
    F += move(turn(turn(tail(B, 0), 'x', -30 if B['tail'] != 'low' else 0), 'y', 24), y=4, z=-13); F += move(turn(doghead(B, True), 'x', 12), y=2.2 + br * .4, z=11.5); return scale(F, B.get('size', 1))
def doghead(B, shut=False, bark=False):
    c = B['coat']; w = B.get('muzzle', B.get('white', c)); f = B.get('fluff', 1); face = B.get('face', c)
    F = loft([(0, 4.8, 4.6, .4), (3, 6.4 * f, 5.8, .4), (8, 6.6 * f, 6.0, .4), (11.6, 5.0 * f, 4.7, .42), (13, 2.8, 2.8, .4)], face)
    F += loft([(.6, 2.9, 3.6, .35, 0, 6.6), (3.0, 3.4, 4.2, .35, 0, 6.6), (5.4, 2.7, 3.7, .35, 0, 6.0)], w) + box(0, 4.0, 10.4, 2.7, 1.9, 1.5, DARK, .3)                      # the muzzle and nose
    F += quad([(-1.1, -.9, 9.3), (1.1, -.9, 9.3), (1.1, 1.5, 10.0), (-1.1, 1.5, 10.0)], (206, 98, 92))
    if bark: F += box(0, -2.6, 7.4, 4.6, 1.6, 6.2, w, .3) + box(0, -1.1, 7.6, 4.0, 1.9, 5.4, (150, 44, 46), .3)                                                                        # the tongue
    for s in (-1, 1):
        F += quad([(s * 3.4 - 1.05, 6.0, 6.7), (s * 3.4 + 1.05, 6.0, 6.7), (s * 3.4 + 1.05, 7.0 if shut else 8.5, 6.6), (s * 3.4 - 1.05, 7.0 if shut else 8.5, 6.6)], DARK)
        e = 7.1 * f; F += quad([(s * e, 6.0, 2.9), (s * e, 6.0, 4.9), (s * e, 7.0 if shut else 8.4, 4.9), (s * e, 7.0 if shut else 8.4, 2.9)], DARK)
        if B['ears'] == 'prick': g = loft([(9, 2.7, 1.8, .3, 4.2, -.4), (13.4, 1.8, 1.2, .3, 4.9, -.6), (17.2, .4, .4, .3, 5.2, -.7)], B['ear']) + quad([(3.1, 10.5, 1.6), (5.6, 10.5, 1.6), (5.1, 15.2, .8)], sh(B['white'], .84))
        else:
            z = {'drop': (1.5, 3.1), 'heavy': (.2, 3.5), 'pom': (-.6, 4.0)}[B['ears']]; g = turn(loft([(z[0], 1.3, z[1] - .7, .4, 7.4 * f, -.6), (z[0] + 3, 1.6, z[1], .4, 7.4 * f, -.6), (10.6, 1.4, 2.4, .4, 6.4 * f, -.6)], B['ear']), 'z', 5, (6, 10, 0))
        F += g if s > 0 else flipx(g)
    return F
def blaze(c, w, k=1.7):
    c, w = np.array(c, float), np.array(w, float); return lambda p: np.where(((np.abs(p[:, 0]) < k) & (p[:, 2] > 0))[:, None], w, c)
def mask(c, w): c, w = np.array(c, float), np.array(w, float); return lambda p: np.where(((p[:, 1] < 9.2) & ~((np.abs(p[:, 0]) < 1.2) & (p[:, 1] > 5)) & (p[:, 2] > 0))[:, None], w, c)
def saddle(c, w): c, w = np.array(c, float), np.array(w, float); return lambda p: np.where(((np.abs(p[:, 0]) < 9) & (p[:, 1] > -7) & (p[:, 1] < 3.4) & (p[:, 2] < 3.4))[:, None], c, w)
def curl(c): c = np.array(c, float); return lambda p: c * (.86 + .22 * ((np.floor(p[:, 0] / 1.5) + np.floor(p[:, 1] / 1.5) + np.floor(p[:, 2] / 1.5)) % 2))[:, None]
GOLD, GREY, RUST, BROWN, PALE = (222, 154, 74), (102, 96, 108), (172, 92, 50), (112, 72, 50), (228, 212, 188)
DOGS = {
    'golden': dict(coat=GOLD, ear=(186, 118, 54), chest=(236, 180, 104), leg=(230, 168, 90), muzzle=(238, 184, 112), ears='drop', tail='feather'),
    'husky': dict(coat=GREY, ear=(80, 74, 86), white=PALE, face=mask(GREY, PALE), ears='prick', tail='curl', fluff=1.1),
    'saint': dict(coat=RUST, ear=(110, 58, 38), white=PALE, body=saddle(RUST, PALE), sit=[RUST, RUST, PALE], face=blaze(RUST, PALE), ears='heavy', tail='low', fluff=1.08, size=1.05),
    'poodle': dict(coat=curl(BROWN), ear=curl((88, 56, 42)), white=PALE, chest=curl(PALE), leg=curl((206, 186, 158)), face=curl(BROWN), muzzle=PALE, ears='pom', tail='feather', fluff=1.06, size=.96),
}

# ---- every figure's frames: {id: (kind, W, H, foot y, {dir: [frames]})}
MUG = box(-1.4, 31.6, 11.4, 4.6, 4.8, 4.4, CREAM, .3) + quad([(-3.2, 36.5, 9.7), (.4, 36.5, 9.7), (.4, 36.5, 13.1), (-3.2, 36.5, 13.1)], (74, 44, 34))
def news(p): return np.where(((np.floor(p[:, 1] / 1.25) % 2 == 0) & (np.abs(p[:, 0]) > 1) & (np.abs(p[:, 0]) < 8))[:, None], np.array((150, 138, 124.)), np.array((214, 200, 172.)))
PAPER = quad([(-9.2, 15.5, 12.2), (0, 15.5, 13.4), (0, 27, 13.0), (-9.2, 27, 11.8)], news) + quad([(0, 15.5, 13.4), (9.2, 15.5, 12.2), (9.2, 27, 11.8), (0, 27, 13.0)], news)
DIRS = ('down', 'right', 'up', 'left'); FIG = {}
for k, L in PEOPLE.items(): FIG[k] = ('fisher', 44, 66, 60, {d: [person(L, s) for s in (0, 1, 2)] for d in DIRS})
for k, B in DOGS.items(): FIG[k] = ('dog', 52, 50, 42, {d: [dog(B, s) for s in (0, 1, 2, 3)] for d in DIRS})
FIG['rusty'] = ('rusty', 50, 68, 62, {d: ([person(RUSTY), person(RUSTY, lids=True), person(RUSTY, armr=-128, extra=MUG), person(RUSTY, armr=-58, arml=-58, extra=PAPER)] if d == 'down' else [person(RUSTY)]) for d in DIRS})
# ---- the boat's figures (js/scene/fisher.js, js/scene/dog.js), in the view's half pixels, seen from
# the side with a little of the front: the fisher's body and head (ahead, down, back) in 20x26, his
# arms drawn by the game on their joints; the dog's poses in 24x20.
SIDE, LOW = 62, 7; DAY = np.array([-.18, .72, .67])
def boatman(L):
    c = L['coat']; B = loft([(0, 6.6, 5.6, .4), (3, 6.9, 6.0, .4), (8.5, 6.5, 5.8, .4), (12.2, 5.6, 4.8, .42), (14.2, 3.4, 3.2, .45)], c)
    if L.get('collar'): B += loft([(12.2, 4.8, 4.3, .4), (14.8, 4.4, 4.0, .4)], L['collar'])
    if L.get('hood'): B += loft([(9, 4.6, 2.6, .4, 0, -3.6), (14.4, 4.2, 2.3, .4, 0, -3.6)], L['hood'])
    H = scale(head(L, both='side'), .575); out = [render(B, SIDE, 20, 26, 26.6, LOW, False, 9, DAY)]
    for t in (-4, 13, -22): out.append(render(move(turn(H, 'x', t, (0, 1.5, 0)), y=11.8, z=.6), SIDE, 20, 26, 26, LOW, False, 9.2, DAY))
    return out
DP = {'idle': [{}], 'alert': [dict(ht=-20, hy_=1.6, tl=26)], 'point': [dict(ht=4, hy_=-2.5, hz_=3.4, paw=True, tl=6)], 'look_down': [dict(ht=38, hy_=-1.5, hz_=2.6)],
      'stare': [dict(ht=-6, hw=95)], 'bark': [dict(ht=-14, bark=True, tl=14), dict(ht=-24, hy_=1.4, tl=26)], 'pet': [dict(ht=-22, shut=True, wag=24, tl=20), dict(ht=-18, shut=True, wag=-24, tl=8)]}
def boatdog(B):
    k = .55; out = {p: [render(scale(dog(B, 3, **q), k), SIDE + 12, 24, 20, 19.6, LOW, False, 12.4, DAY) for q in v] for p, v in DP.items()}
    out['sleep'] = [render(scale(dogsleep(B, b), k), SIDE + 12, 24, 20, 19.4, LOW, False, 11, DAY) for b in (0, .9)]; return out

if __name__ == '__main__':
    BM = {k: boatman(L) for k, L in PEOPLE.items()}; BD = {k: boatdog(B) for k, B in DOGS.items()}
    if len(sys.argv) > 2:                                          # a preview of the boat's set
        S = 8; sheet = Image.new('RGB', (26 * 11 * S, (4 * 28 + 4 * 21) * S), (74, 58, 96)); y = 0
        def lay(c, a, x, y): sheet.paste(Image.fromarray(c.astype(np.uint8)).resize((c.shape[1] * S, c.shape[0] * S), 0), (x * S, y * S), Image.fromarray((a * 255).astype(np.uint8)).resize((c.shape[1] * S, c.shape[0] * S), 0))
        for v in BM.values():
            for h in range(3): lay(*v[0], h * 26, y); lay(*v[1 + h], h * 26, y)
            y += 28
        for v in BD.values():
            x = 0
            for q in v.values():
                for c, a in q: lay(c, a, x, y); x += 26
            y += 21
        sheet.save(sys.argv[2]); sys.exit()
    IMG = {k: {d: [render(f, d, v[1], v[2], v[3]) for f in v[4][d]] for d in DIRS} for k, v in FIG.items()}
    if len(sys.argv) > 1:
        S = 4; sheet = Image.new('RGB', (16 * 52 * S, sum(v[2] for v in FIG.values()) * S), (62, 32, 44)); y = 0
        for k, v in FIG.items():
            x = 0
            for d in DIRS:
                for c, a in IMG[k][d]:
                    im = Image.fromarray(c.astype(np.uint8)).resize((v[1] * S, v[2] * S), 0); sheet.paste(im, (x * S, y * S), Image.fromarray((a * 255).astype(np.uint8)).resize(im.size, 0)); x += v[1]
            y += v[2]
        sheet.save(sys.argv[1]); sys.exit()
    # ---- out: each figure held to 30 keys of its own (k-means), its frames trimmed
    CH = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJ'; N = 30
    PRE = dict(red_cap='pf', knit_hat='pk', rain_hat='py', headlamp='ph', golden='pd', husky='pu', saint='pb', poodle='pc', rusty='pr'); art, pal = [], []
    for k, v in FIG.items():
        X = np.concatenate([c[a] for d in DIRS for c, a in IMG[k][d]]); X = X[~(X == INK).all(1)]; u, n = np.unique(X.round() // 3, axis=0, return_counts=True); u = u * 3 + 1; w = n ** .5
        rng = np.random.default_rng(5); K = [u[np.argmax(n)]]
        for _ in range(N - 2):
            d2 = np.min(((u[:, None] - np.array(K)[None]) ** 2).sum(2), 1) * w; K.append(u[rng.choice(len(u), p=d2 / d2.sum())])
        K = np.array(K, float)
        for _ in range(25):
            l = ((u[:, None] - K[None]) ** 2).sum(2).argmin(1)
            for j in range(N - 1):
                if (l == j).any(): K[j] = (u[l == j] * w[l == j, None]).sum(0) / w[l == j].sum()
        K = np.vstack([[INK], K]).round().clip(0, 255).astype(int); pre = PRE[k]; dirs = []
        pal.append('    ' + ' '.join("%s%d: '#%02x%02x%02x'," % ((pre, j) + tuple(K[j])) for j in range(N)))
        for d in DIRS:
            fr = []
            for c, a in IMG[k][d]:
                ys, xs = np.nonzero(a); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; q = ((c[y0:y1, x0:x1, None] - K[None, None]) ** 2).sum(3).argmin(2)
                rows = [''.join(CH[q[y, x]] if a[y0 + y, x0 + x] else '.' for x in range(x1 - x0)) for y in range(y1 - y0)]
                fr.append("{ x: %d, y: %d, rows: [\n%s] }" % (x0, y0, ',\n'.join("'%s'" % t for t in rows)))
            dirs.append("    %s: [%s]" % (d, ', '.join(fr)))
        art.append("  %s: { kind: '%s', w: %d, h: %d, ax: %d, ay: %d,\n    keys: [%s],\n%s }" % (k, v[0], v[1], v[2], v[1] // 2, v[3], ', '.join("'%s%d'" % (pre, j) for j in range(N)), ',\n'.join(dirs)))
    js = """var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The people of the walk-in rooms (2026-12-26): low-poly models of the late 90s, posed, lit and
// drawn down to their size by tools/art/people3d.py: the four fishers and the four dogs of
// data/looks.js by their ids, and Rusty. Each: its canvas (w, h), its feet in it (ax, ay), keys
// (js/gfx/sprites.js), and for each facing its frames, trimmed: {x, y, rows}, a character a pixel,
// '.' clear, any other the index of a key. A fisher's frames: standing, the two strides. A dog's:
// standing, trotting (two), sitting. Rusty's: standing, a blink, his mug raised, his paper.
G.gfx = G.gfx || {};
G.gfx.peopleArt = {
""" + ',\n'.join(art) + "\n};\n"
    open(os.path.join(ROOT, 'js/gfx/people_art.js'), 'w', newline='\n').write(js)
    p = os.path.join(ROOT, 'js/gfx/sprites.js'); s = open(p, newline='').read(); L = s.split('\n'); fam = r'p[fkyhdubcr]\d+'
    MARK = "    // The rooms' people (js/gfx/people_art.js, written by tools/art/people3d.py), 30 keys each. Interior keys only."
    at = next(i for i, t in enumerate(L) if re.match(r'\s+' + fam + ':', t)); keep = [t for t in L[:at] if t != MARK]; rest = [t for t in L[at:] if not re.match(r'\s+' + fam + ':', t)]
    s = '\n'.join(keep + [MARK] + pal + rest); i = s.index('INTERIOR'); tail_ = re.sub(r' ' + fam + r"(?=[ '])", '', s[i:]); names = ' '.join('%s%d' % (q, j) for q in PRE.values() for j in range(N))
    s = s[:i] + tail_.replace(" pv63 ", " pv63 " + names + ' ', 1); open(p, 'w', newline='').write(s); print('written')
    # ---- the boat's set: 46 keys the fishers share, 46 the dogs; the arms' coat and skin off the drawings
    def means(X, N, seed):
        u, n = np.unique(X.round() // 3, axis=0, return_counts=True); u = u * 3 + 1; w = n ** .5; rng = np.random.default_rng(seed); K = [u[np.argmax(n)]]
        for _ in range(N - 1): d2 = np.min(((u[:, None] - np.array(K)[None]) ** 2).sum(2), 1) * w; K.append(u[rng.choice(len(u), p=d2 / d2.sum())])
        K = np.array(K, float)
        for _ in range(25):
            l = ((u[:, None] - K[None]) ** 2).sum(2).argmin(1)
            for j in range(N):
                if (l == j).any(): K[j] = (u[l == j] * w[l == j, None]).sum(0) / w[l == j].sum()
        return K.round().clip(0, 255).astype(int)
    PF = means(np.concatenate([c[a] for v in BM.values() for c, a in v]), 46, 3); PD = means(np.concatenate([c[a] for v in BD.values() for q in v.values() for c, a in q]), 46, 3)
    def text(c, a, K): q = ((c[:, :, None] - K[None, None]) ** 2).sum(3).argmin(2); return '[' + ', '.join("'%s'" % ''.join(CH[q[y, x]] if a[y, x] else '.' for x in range(c.shape[1])) for y in range(c.shape[0])) + ']'
    def ramp(X, K, pre):                                          # dark to light, four keys of what X is painted in
        lum = X @ [.3, .59, .11]; return '[' + ', '.join("'%s%d'" % (pre, ((K - X[np.abs(lum - np.quantile(lum, t)).argmin()]) ** 2).sum(1).argmin()) for t in (.04, .32, .6, .8)) + ']'
    fs, ds = [], []
    for k, v in BM.items():
        body = v[0][0][v[0][1]]; h, a = v[1]; m = a & (np.mgrid[0:26, 0:20][0] > 7); sk = h[m]; sk = sk[(np.abs(sk / sk.max(1, keepdims=True) - np.array(PEOPLE[k]['skin']) / max(PEOPLE[k]['skin'])).sum(1) < .3)]
        fs.append("    %s: { coat: %s, skin: %s,\n      body: %s,\n      head: [%s] }" % (k, ramp(body, PF, 'bf'), ramp(sk, PF, 'bf'), text(*v[0], PF), ',\n        '.join(text(*q, PF) for q in v[1:])))
    for k, v in BD.items(): ds.append("    %s: {\n%s }" % (k, ',\n'.join("      %s: [%s]" % (n, ',\n        '.join(text(*q, PD) for q in fr)) for n, fr in v.items())))
    js = """var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The boat's fisher and dog (2026-12-26): the same low-poly models as the rooms' people, seen from
// the side, drawn by tools/art/people3d.py in the view's half pixels. Rows as js/gfx/people_art.js.
// A fisher: his body and his head (ahead, down, back) in 20x26, and the keys, dark to light, that
// js/scene/fisher.js paints his arms in. A dog: each pose's frames in 24x20 (js/scene/dog.js).
G.gfx = G.gfx || {};
G.gfx.boatArt = {
  keysF: [%s],
  keysD: [%s],
  fishers: {
%s
  },
  dogs: {
%s
  }
};
""" % (', '.join("'bf%d'" % j for j in range(46)), ', '.join("'bd%d'" % j for j in range(46)), ',\n'.join(fs), ',\n'.join(ds))
    open(os.path.join(ROOT, 'js/gfx/boat_art.js'), 'w', newline='\n').write(js)
    M2 = "    // The boat's fisher and dog (js/gfx/boat_art.js, written by tools/art/people3d.py). Their own keys only."
    L = [t for t in open(p, newline='').read().split('\n') if t != M2 and not re.match(r'\s+b[fd]\d+:', t)]; at = L.index(MARK)
    L[at:at] = [M2] + ['    ' + ' '.join("%s%d: '#%02x%02x%02x'," % ((q, j) + tuple(K[j])) for j in range(i, min(46, i + 12))) for q, K in (('bf', PF), ('bd', PD)) for i in range(0, 46, 12)]
    s = '\n'.join(L); i = s.index('INTERIOR'); s = s[:i] + re.sub(r" b[fd]\d+(?=[ '])", '', s[i:]).replace(" pv63 ", " pv63 " + ' '.join('%s%d' % (q, j) for q in ('bf', 'bd') for j in range(46)) + ' ', 1); open(p, 'w', newline='').write(s)
