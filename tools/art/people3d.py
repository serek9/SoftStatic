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
AMB = np.array([.41, .35, .45]); SUN = np.array([.78, .69, .53]); INK = (20, 11, 16)

# ---- meshes: a list of faces, each (points in place, points at rest, colour or a function of the rest points)
def rot(ax, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def ring(y, w, d, ch=.3, cx=0, cz=0):
    """A chamfered rectangle: half width w, half depth d, its corners cut by ch of the shorter."""
    c = min(w, d) * ch
    return [(cx + x, y, cz + z) for x, z in ((-w + c, d), (w - c, d), (w, d - c), (w, -d + c), (w - c, -d), (-w + c, -d), (-w, -d + c), (-w, d - c))]
def loft(rings, col, caps=True, j=1):
    """Skins rings together, bottom up. col: a colour, a function, or one per band."""
    R = [np.array(ring(*r), float) for r in rings]; F = []
    if j:
        for q in R:
            h = np.sin(q @ np.array([[12.9, 39.3, 71.7], [78.2, 11.1, 27.3], [37.7, 93.9, 53.1]])) * 437.5; q += (h - np.floor(h) - .5) * [JIT * j, JIT * j * .5, JIT * j]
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
    dusk = lit is not None; lit = lit if dusk else LIGHT; amb, sun = (DUSK_A, DUSK_S) if dusk else (AMB, SUN)
    yaw = {'down': 0, 'right': 90, 'up': 180, 'left': 270}.get(face, face); M = rot('y', yaw); P = rot('x', pitch); cx = W / 2 if cx is None else cx
    C = np.zeros((H * SS, W * SS, 3)); Z = np.full((H * SS, W * SS), -1e9); A = np.zeros((H * SS, W * SS), bool)
    for q, r, col in F:
        w = q @ M.T; v = w @ P.T
        sx = (v[:, 0] + cx) * SS; sy = (foot - v[:, 1]) * SS
        for t in range(1, len(q) - 1):
            i = (0, t, t + 1); n = np.cross(v[t] - v[0], v[t + 1] - v[0]); ln = np.linalg.norm(n)
            if ln < 1e-9: continue
            n = n / ln; n = n if n[2] > 0 else -n; nw = P.T @ n                  # back to the room, where the light is
            sh = amb + sun * (round(max(0, float(nw @ lit)) * 4) / 4 if dusk else max(0, float(nw @ lit))) + .10 * max(0, nw[1]); X, Y, z = sx[list(i)], sy[list(i)], v[list(i), 2]; R = r[list(i)]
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
            C[y0:y1, x0:x1][m] = base * sh * (1 if dusk else .955 + .09 * h[:, None]) * (.86 + .14 * np.clip(wy / 26, 0, 1))[:, None]
            Z[y0:y1, x0:x1][m] = zz[m]; A[y0:y1, x0:x1] |= m
    k = A.reshape(H, SS, W, SS).mean((1, 3)); s = (C * A[..., None]).reshape(H, SS, W, SS, 3).sum((1, 3)) / np.maximum(1, A.reshape(H, SS, W, SS).sum((1, 3)))[..., None]
    if dusk:                                                      # out on the water: each pixel one of its own colours, never a blend
        X = C.reshape(H, SS, W, SS, 3).transpose(0, 2, 1, 3, 4).reshape(H, W, -1, 3); M = A.reshape(H, SS, W, SS).transpose(0, 2, 1, 3).reshape(H, W, -1)
        for y in range(H):
            for x in range(W):
                if M[y, x].any(): q = X[y, x][M[y, x]]; s[y, x] = q[((q - np.median(q, 0)) ** 2).sum(1).argmin()]
        g = s @ [.3, .59, .11]; s = (g[..., None] + (s - g[..., None]) * .88)                     # quieter, as the shore's own colours are
    on = k >= .45; o = np.zeros_like(on); o[1:] |= on[:-1]; o[:-1] |= on[1:]; o[:, 1:] |= on[:, :-1]; o[:, :-1] |= on[:, 1:]; o &= ~on
    if dusk: return s.clip(0, 255), on
    w9 = on.astype(float); q = s * w9[..., None]; b = q.copy(); c9 = w9.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): b += np.roll(q, (dy, dx), (0, 1)); c9 += np.roll(w9, (dy, dx), (0, 1))
    s = (s + .55 * (s - b / np.maximum(1, c9)[..., None])).clip(0, 255)                            # the small things kept sharp
    if not line: return s, on
    s[o] = INK; return s, on | o

# ---- colours, muted to the rooms
SKIN = (214, 162, 128); TAN = (160, 106, 78); BOOT = (90, 54, 38); DARK = (34, 22, 26); CREAM = (222, 202, 170); DENIM = (72, 76, 106)
def sh(c, k): return tuple(min(255, v * k) for v in c)
def plaid(a, b, s=3.4):
    a, b = np.array(a, float), np.array(b, float)
    def f(p):
        u = (np.floor((p[:, 0] + p[:, 2]) / s * 2) % 2) + (np.floor(p[:, 1] / s * 2) % 2); return a + (b - a) * (u / 2)[:, None]
    return f

# ---- a person, about 51 tall and a little under three heads high: long in the coat and the arm, the
# shoulders low, the head carried forward. Facing +z; st: 0 standing, 1 and 2 the two strides
def cloth(L):
    base, st, cut = L['coat'], L.get('strap'), L.get('hem', 14.5)
    def f(p):
        c = base(p) if callable(base) else np.broadcast_to(np.array(base, float), p.shape).copy(); x, y, z = p.T
        k = np.where(y < cut + .1, .72, 1.0) * np.where(np.abs(y - 26.2 - .25 * np.abs(x)) < .45, .74, 1) * np.where((np.abs(np.abs(x) - 5.0) < .4) & (y < 26), .84, 1)
        if L.get('knit'): k = k * (1 - .12 * (np.floor(y / 1.1) % 2))
        if L.get('quilt'): k = k * np.where(np.abs((y - cut) % 3.6 - .3) < .45, .76, 1)
        c = c * k[:, None]
        if st is not None: m = np.abs(x * .78 + (y - 23.0) * np.where(z > 0, .62, .62)) < 1.0; c = np.where(m[:, None], np.array(st, float), c)
        return c
    return f
def person(L, st=0, armr=None, arml=None, extra=None, lids=False):
    sw = {0: 0, 1: 1, 2: -1}[st]; F = []; coat, wide, deep = L['coat'], L.get('wide', 1), L.get('deep', 1); hem = L.get('hem', 14.5)
    arm = L.get('sleeve', coat); belly = L.get('belly', 0)
    for s in (-1, 1):                                                # the legs, boots to the shin
        g = loft([(4, 2.3, 2.7, .4), (9.5, 2.6, 3.0, .4), (17.0, 2.9, 3.4, .45)], L['trousers'])
        bt = L.get('boots', BOOT); g += loft([(0, 2.85, 4.5, .4, 0, 1.3), (.9, 2.85, 4.5, .4, 0, 1.3)], sh(bt, .42), j=.3)
        g += loft([(.9, 2.7, 4.3, .4, 0, 1.3), (2.0, 2.7, 4.0, .45, 0, 1.1), (3.3, 2.5, 2.8, .4, 0, .1), (5.5, 2.7, 3.0, .4)], lambda p, b=bt: np.array(b, float) * np.where((p[:, 2] > 4.0) & (p[:, 1] < 2.6), 1.28, np.where((np.abs(p[:, 0]) < .8) & (p[:, 2] > 1.5) & (np.floor(p[:, 1] / .8) % 2 == 0), 1.7, 1))[:, None])
        g += loft([(5.3, 3.0, 3.3, .4), (6.7, 3.0, 3.3, .4)], sh(bt, 1.3), j=.3)
        F += move(turn(g, 'x', -25 * sw * s, (0, 16.5, 0)), x=s * 3.3 * wide)
    F += loft([(hem - 1.5, 7.3 * wide, 6.1 * deep, .38), (hem + 1.5, 6.9 * wide, 5.7 * deep + belly * .7, .45, 0, belly * .35), (21.5, 6.3 * wide, 4.9 * deep + belly, .45, 0, belly * .5), (27, 6.9 * wide, 5.0 * deep, .45, 0, .3), (30.2, 5.6 * wide, 4.2 * deep, .5, 0, .6), (32.2, 2.9, 2.9, .5, 0, 1.0)], coat if L.get('plain') else cloth(L))
    F += loft([(31, 2.5, 2.6, .5, 0, 1.0), (34.5, 2.4, 2.5, .5, 0, 1.4)], sh(L['skin'], .7))                          # the neck, in the head's shadow
    if L.get('zip'): F += quad([(-.5, hem, 5.9 * deep), (.5, hem, 5.9 * deep), (.5, 29, 5.6 * deep), (-.5, 29, 5.6 * deep)], L['zip'])
    for y in L.get('buttons', ()): F += quad([(-.15, y, 6.1 * deep), (1.15, y, 6.1 * deep), (1.15, y + 1.2, 6.05 * deep), (-.15, y + 1.2, 6.05 * deep)], L.get('button', (206, 176, 120)))
    if L.get('pockets'):
        for s in (-1, 1): F += box(s * 3.9, hem + 1.6, 5.0 * deep, 3.7, 3.3, 1.0, L['pockets'], .1) + box(s * 3.9, hem + 4.3, 5.1 * deep, 4.1, 1.3, 1.2, sh(L['pockets'], 1.28), .1)
    if L.get('chest'): F += box(3.0, 22.4, 4.9 * deep, 2.9, 2.6, .9, L['chest'], .1) + box(3.0, 24.4, 5.0 * deep, 3.2, 1.0, 1.0, sh(L['chest'], 1.3), .1)
    if L.get('bag'): F += box(-8.6 * wide, hem - .5, -1.6, 2.6, 5.6, 6.6, L['bag'], .25) + box(-8.9 * wide, hem + 2.9, -1.6, 2.7, 2.6, 7.0, sh(L['bag'], 1.28), .2) + box(-10.2 * wide, hem + 2.4, -1.6, .5, 1.2, 1.2, (206, 176, 120), .1)
    if L.get('pack'): F += loft([(16.5, 5.0, 2.6, .4, 0, -7.0), (21, 5.3, 3.1, .4, 0, -7.4), (26.5, 4.9, 2.6, .45, 0, -7.0), (28.5, 3.8, 1.6, .45, 0, -6.4)], L['pack'], j=.6) + box(0, 17.2, -10.2, 5.6, 4.0, 1.2, sh(L['pack'], 1.25), .2) + box(0, 28.0, -6.6, 11.6, 3.0, 3.0, L.get('roll', (150, 128, 96)), .45)
    if L.get('scarf'): F += loft([(29.6, 5.0, 4.6, .5, 0, .8), (31.4, 5.3, 4.9, .5, 0, 1.0), (33.2, 4.4, 4.2, .5, 0, 1.2)], lambda p, c=np.array(L['scarf'], float): c * (1 - .2 * (np.floor((p[:, 1] + p[:, 0] * .5) / 1.2) % 2))[:, None], j=.5) + box(-2.6, 23.4, 6.0, 2.6, 7.4, 1.0, lambda p, c=np.array(L['scarf'], float): c * np.where(np.floor(p[:, 1] / 1.6) % 2 == 0, .72, 1)[:, None], .1)
    if L.get('collar'): F += loft([(29.2, 5.5, 4.7, .5, 0, .5), (31.4, 4.9, 4.4, .5, 0, .8), (33.0, 4.2, 3.9, .5, 0, 1.0)], L['collar'])
    if L.get('hood'): F += loft([(26.5, 5.4, 2.8, .5, 0, -3.8), (31.5, 5.2, 2.9, .5, 0, -3.8), (33.2, 3.6, 1.6, .5, 0, -3.6)], L['hood'])
    for s in (-1, 1):                                                # the arms, hung from low shoulders, the hands past the hem
        g = loft([(15.4, 2.2, 2.5, .45), (21.5, 2.3, 2.7, .45), (27.0, 2.6, 3.0, .45), (29.8, 1.6, 2.1, .5)], arm) + loft([(14.7, 2.35, 2.7, .45), (16.6, 2.4, 2.75, .45)], L.get('cuff', sh(arm, .74) if not callable(arm) else lambda p: arm(p) * .7), j=.3)
        g += loft([(11.4, 1.2, 1.8, .45), (13.2, 1.7, 2.2, .45), (15.0, 1.6, 1.9, .45)], lambda p, k=np.array(L['skin'], float): k * np.where((p[:, 1] < 12.9) & (np.abs(p[:, 2]) < .35), .6, 1)[:, None], j=.3) + box(-s * 1.0, 12.4, 1.9, 1.0, 1.9, 1.0, L['skin'], .3)
        ov = armr if s < 0 else arml
        g = turn(turn(g, 'z', s * 9, (0, 29, 0)), 'x', (22 * sw * s) if ov is None else ov, (0, 29, 0))
        if ov is not None: g = turn(g, 'y', -s * 24, (0, 29, 0))
        F += move(g, x=s * 6.7 * wide, z=.4)
    F += move(turn(head(L, lids), 'x', -9, (0, 3, 0)), y=32.6, z=1.5)
    if extra: F += extra
    return move(F, y=-.7 * abs(sw)) if sw else F
def skin(c):                                                       # paler on the cheeks, dark under the hat
    c = np.array(c, float); return lambda p: c * np.where(p[:, 1] > 9.6, .66, np.where(p[:, 1] < 3.0, .86, 1))[:, None]
def head(L, lids=False, both=True):                              # both: the eyes in front too, or 'side' only
    s, hair, F = L['skin'], L['hair'], []
    F += loft([(0, 2.3, 2.2, .5, 0, 2.6), (1.7, 4.1, 3.9, .5, 0, 1.7), (4.6, 5.6, 5.6, .5, 0, .7), (7.6, 6.5, 6.6, .5, 0, .2), (11.2, 6.7, 7.0, .5, 0, -.2), (14.3, 5.4, 5.9, .5, 0, -.5), (16.2, 2.8, 3.2, .5, 0, -.7)], skin(s), j=.35)
    F += loft([(3.9, 1.0, .8, .3, 0, 6.4), (4.7, 1.2, 1.2, .3, 0, 6.7), (8.0, .65, .5, .3, 0, 6.5)], s, j=0)                      # the nose
    for k in (-1, 1): F += loft([(5.0, .5, 1.0, .4, k * 6.5, -.6), (8.4, .7, 1.4, .4, k * 7.0, -.8)], sh(s, .84), j=0)               # the ears
    tired = sh(s, .7)
    if L.get('smile') or lids:
        for k in (-1, 1): F += quad([(k * 2.7 - 1.35, 7.3, 6.95), (k * 2.7 + 1.35, 7.3, 6.95), (k * 2.7 + 1.35, 8.3, 7.0), (k * 2.7 - 1.35, 8.3, 7.0)], DARK)
    else:
        for k in (-1, 1):
            if both != 'side':                                       # small dark eyes, deep set, a shadow under them
                F += quad([(k * 2.8 - 1.2, 6.0, 6.8), (k * 2.8 + 1.2, 6.0, 6.8), (k * 2.8 + 1.2, 9.6, 7.05), (k * 2.8 - 1.2, 9.6, 7.05)], tired)
                F += quad([(k * 2.8 - .9, 7.1, 7.1), (k * 2.8 + .9, 7.1, 7.1), (k * 2.8 + .9, 9.1, 7.15), (k * 2.8 - .9, 9.1, 7.15)], DARK)
                F += quad([(k * 2.8 - .75, 8.3, 7.2), (k * 2.8 + .1, 8.3, 7.2), (k * 2.8 + .1, 9.1, 7.2), (k * 2.8 - .75, 9.1, 7.2)], L.get('glint', (206, 190, 196)))
            F += quad([(k * 6.45, 6.2, 3.0), (k * 6.1, 6.2, 5.0), (k * 6.15, 9.4, 5.0), (k * 6.5, 9.4, 3.0)], tired) + quad([(k * 6.6, 7.1, 3.3), (k * 6.25, 7.1, 5.0), (k * 6.25, 9.0, 5.0), (k * 6.6, 9.0, 3.3)], DARK)
    for k in (-1, 1): F += turn(box(k * 2.9, 9.4, 6.7, 2.9, .9, .9, L.get('brow') or sh(hair, .8), .1), 'z', -k * 7, (k * 2.9, 9.8, 0))
    for k in (-1, 1): F += quad([(k * 3.6 - .8, 4.6, 6.5), (k * 3.6 + .8, 4.6, 6.3), (k * 3.6 + .8, 5.7, 6.5), (k * 3.6 - .8, 5.7, 6.7)], tuple(np.array(s) * [1.02, .78, .76]))
    if hair:                                                       # the hair down the back and before the ears, a fringe
        F += loft([(3.4, 5.4, 3.0, .5, 0, -3.0), (7.5, 7.0, 4.8, .5, 0, -2.6), (11, 7.0, 6.0, .5, 0, -1.3)], hair, j=.4)
        if L.get('fringe', True): F += loft([(9.5, 4.6, 1.5, .5, .5, 5.7), (11.0, 5.6, 2.2, .5, 0, 4.8)], hair, j=.3)
    if L.get('beard'):
        b = L['beard']; n = L.get('beardlen', 0)
        F += loft([(-1.3 - n * 1.5, 1.7 + n * .1, 1.5, .5, 0, 3.4 + n * .2), (1.2 - n * .4, 4.3 + n * .3, 4.0, .5, 0, 2.2), (3.6, 6.0 + n * .1, 5.6, .5, 0, 1.0), (6.2, 6.7, 3.0, .5, 0, .2)], b, j=.7)
        F += loft([(2.9, 3.0 + n * .1, .9, .4, 0, 6.6), (4.7, 1.6, .8, .4, 0, 6.8)], sh(b, 1.08), j=.4)                       # the moustache
    else: F += quad([(-1.3, 2.7, 6.2), (1.3, 2.7, 6.2), (1.3, 3.3, 6.35), (-1.3, 3.3, 6.35)], sh(s, .46)) + quad([(-1.0, 1.9, 6.0), (1.0, 1.9, 6.0), (1.0, 2.5, 6.2), (-1.0, 2.5, 6.2)], sh(s, 1.06))
    F += HATS[L['hat']](L); return F
def rib(c): return lambda p: np.array(c, float) * (1 - .18 * (np.floor((np.arctan2(p[:, 0], p[:, 2]) * 5.1)) % 2))[:, None]
def hat_knit(L):
    c = L['hatc']
    return loft([(10.2, 7.5, 7.7, .5, 0, -.2), (13.2, 7.7, 7.9, .5, 0, -.3)], rib(sh(c, .74)), j=.4) + loft([(13.0, 7.1, 7.4, .5, 0, -.3), (15.8, 6.2, 6.5, .5, 0, -.6), (18.0, 3.9, 4.2, .5, 0, -1.0), (19.0, 1.4, 1.5, .5, 0, -1.2)], rib(c), j=.6) + (loft([(18.6, 1.5, 1.5, .5, 0, -1.2), (20.0, 2.2, 2.2, .5, 0, -1.3), (21.6, 1.3, 1.3, .5, 0, -1.3)], sh(CREAM, .86)) if L.get('bobble') else [])
def hat_slouch(L):
    c = L['hatc']
    return loft([(10.3, 7.6, 7.8, .5, 0, -.2), (12.8, 7.8, 8.0, .5, 0, -.3)], lambda p, k=np.array(c, float): k * np.where(np.abs(p[:, 1] - 11.6) < .4, .46, .68)[:, None], j=.4) + box(5.2, 10.7, 6.2, 2.0, 1.7, 1.4, CREAM, .1) + loft([(12.6, 7.3, 7.6, .5, 0, -.3), (15.2, 7.2, 7.5, .5, 0, -1.0), (17.6, 5.4, 5.7, .5, 0, -2.4), (18.6, 2.6, 2.9, .5, .3, -3.8)], c)
def hat_lamp(L):
    return hat_knit(L) + loft([(11.0, 7.8, 8.0, .5, 0, -.3), (12.5, 7.9, 8.1, .5, 0, -.3)], (40, 32, 40), j=0) + box(0, 10.4, 7.9, 3.6, 3.2, 1.6, (88, 82, 90), .3) + quad([(-1.25, 10.8, 8.9), (1.25, 10.8, 8.9), (1.25, 13.1, 8.9), (-1.25, 13.1, 8.9)], (430, 396, 290))
def hat_bucket(L):
    c = L['hatc']                                                    # a sou'wester: the brim turned down, longer behind
    return loft([(9.4, 10.3, 10.6, .5, 0, -1.0), (10.1, 10.2, 10.5, .5, 0, -1.0), (12.6, 7.4, 7.6, .5, 0, -.3)], [sh(c, .62), c], j=.15) + loft([(12.4, 7.2, 7.4, .5, 0, -.3), (16.2, 6.1, 6.3, .5, 0, -.5), (18.2, 3.7, 3.9, .5, 0, -.7)], lambda p, k=np.array(c, float): k * np.where(np.abs(np.abs(p[:, 0]) - 2.6) < .35, .72, np.where(p[:, 1] < 13.4, .66, 1.02))[:, None], j=.5) + loft([(1.6, .5, .6, .3, -5.6, .6), (10, .5, .6, .3, -6.6, .4)], (70, 48, 40), j=0) + loft([(1.6, .5, .6, .3, 5.6, .6), (10, .5, .6, .3, 6.6, .4)], (70, 48, 40), j=0)
def hat_trucker(L):
    c = L['hatc']; F = loft([(10.4, 7.4, 7.6, .5, 0, -.2), (14.2, 7.1, 7.2, .5, 0, -.4), (17.0, 5.0, 5.2, .5, 0, -.7), (18.2, 2.0, 2.2, .5, 0, -.9)], c, j=.4)
    F += loft([(10.8, 4.2, 2.0, .4, 0, 5.9), (14.0, 4.0, 1.9, .4, 0, 5.5), (16.4, 3.0, 1.6, .4, 0, 4.0)], sh(CREAM, .92), j=0)       # the pale front, and a fish on it
    F += quad([(-2.6, 13.2, 7.95), (1.0, 12.2, 8.0), (1.0, 14.2, 7.7), (-2.6, 13.6, 7.85)], (86, 98, 48)) + quad([(.8, 13.2, 7.95), (2.7, 12.1, 8.0), (2.7, 14.4, 7.7), (.8, 13.4, 7.9)], (86, 98, 48))
    return F + loft([(10.0, 5.2, 3.6, .6, 0, 9.0), (10.9, 5.4, 3.7, .6, 0, 8.7)], sh(c, .8), j=0)
HATS = {'knit': hat_knit, 'slouch': hat_slouch, 'lamp': hat_lamp, 'bucket': hat_bucket, 'trucker': hat_trucker}

PEOPLE = {
    'red_cap': dict(coat=(92, 102, 64), zip=(60, 68, 38), pockets=(84, 98, 50), collar=(118, 128, 78), chest=(84, 94, 56), strap=(88, 58, 42), bag=(122, 86, 58), buttons=(17.4, 20.6, 23.8, 27.0), cuff=(64, 72, 44), trousers=(64, 62, 86), skin=SKIN, hair=(74, 42, 30), hat='slouch', hatc=(150, 68, 50)),
    'knit_hat': dict(coat=(130, 86, 60), quilt=True, zip=(84, 52, 38), buttons=(16.8, 20.4, 24.0), button=(228, 206, 168), collar=CREAM, cuff=CREAM, bobble=True, scarf=(128, 58, 54), trousers=(88, 60, 46), skin=SKIN, hair=(188, 146, 96), brow=(170, 132, 90), beard=(184, 160, 128), hat='knit', hatc=(64, 104, 108)),
    'rain_hat': dict(coat=(200, 150, 62), zip=(150, 104, 34), pockets=(196, 140, 42), hood=(184, 136, 56), buttons=(13.6, 17.6, 21.6, 25.6), button=(74, 58, 50), strap=(70, 60, 58), bag=(74, 88, 92), hem=9.5, trousers=(58, 62, 88), skin=TAN, hair=(48, 32, 30), hat='bucket', hatc=(208, 158, 66)),
    'headlamp': dict(coat=plaid((152, 56, 50), (92, 34, 42)), zip=(82, 28, 32), collar=(140, 52, 46), chest=(124, 46, 44), buttons=(17.2, 20.8, 24.4), button=(222, 206, 180), pack=(74, 82, 62), trousers=DENIM, skin=SKIN, hair=(80, 50, 38), brow=(70, 44, 34), beard=(104, 66, 46), hat='lamp', hatc=(96, 86, 96)),
}
_sh, _pl = plaid((172, 60, 46), (118, 38, 38)), np.array((66, 70, 98), float)
def bib(p):                                                        # Rusty's overalls over his check shirt
    c = _sh(p); y, x, z = p[:, 1], np.abs(p[:, 0]), p[:, 2]
    m = (y < 20.5) | ((z > 0) & (x < 4.6) & (y < 26.5)) | ((x > 2.8) & (x < 5.0)); c = np.where(m[:, None], _pl, c); b = (z > 0) & (np.abs(x - 3.9) < .9) & (np.abs(y - 25.8) < .9)
    c = np.where(b[:, None], np.array((214, 160, 74.)), c); q = (z > 0) & (x < 2.6) & (y > 21.4) & (y < 25); c = np.where(q[:, None], c * np.where((x > 2.0) | (y < 22) | (np.abs(y - 24.3) < .4), .62, 1.12)[:, None], c)
    e = (z > 0) & (np.abs(p[:, 0] - 1.0) < .45) & (y > 23.6) & (y < 26.4); return np.where(e[:, None], np.array((206, 92, 60.)), c)
RUSTY = dict(plain=True, cuff=(196, 84, 66), coat=bib, sleeve=_sh, trousers=(66, 70, 98), wide=1.16, deep=1.08, belly=2.0, skin=(226, 156, 118), hair=(216, 204, 188), fringe=False, brow=(226, 216, 200), beard=(232, 222, 206), beardlen=2.6, smile=True, hat='trucker', hatc=(104, 114, 56))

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
        hy, hz = 18.2, 3.4; T = tail(B, None); F += move(turn(turn(T, 'x', -12 + tl), 'y', wag), y=3.0 + tl * .03, z=-9.6)
    else:
        k = (0, 1, -1)[st]; g = loft([(-9.5, 4.7 * n, 4.6 * n, .42), (-6, 5.6 * n, 5.3 * n, .42), (4, 5.7 * n, 5.7 * n, .42), (9, 4.4 * n, 4.7 * n, .42)], far); F += move(turn(g, 'x', 90), y=14.2)
        F += loft([(10, 3.7 * n, 2.4, .4, 0, 7.6), (15, 4.4 * n, 3.0, .4, 0, 8.0), (20, 3.4 * n, 2.8, .4, 0, 7.6)], chest)
        F += move(turn(loft([(0, 4.2 * n, 4.2 * n, .42), (8, 3.8 * n, 3.9, .42)], c), 'x', 32), y=15.5, z=5.0)                                        # the neck
        for s in (-1, 1):
            for z, d in ((6.6, 1), (-6.8, -1)):
                g = loft([(0, 1.9, 2.6, .35, 0, .7), (1.8, 1.8, 2.2, .35, 0, .5), (3, 1.6, 1.7, .35), (8, 2.0, 2.3, .35), (13, 2.7, 3.1, .35)], leg if d > 0 or B.get('leg') else c)
                F += move(turn(g, 'x', 25 * k * s * d, (0, 13, 0)), x=s * 3.6, z=z)
        hy, hz = 18.6, 10.4; T = tail(B, k); F += move(T, y=17.0, z=-9.0)
    F += move(turn(turn(doghead(B, shut, bark), 'x', ht), 'y', hw), y=hy + hy_, z=hz + hz_)
    cz = (hz + .2, hy - .6) if st == 3 else (hz - 1.2, hy - .6); q = loft([(-1.0, 4.9, 4.4, .5), (.8, 4.9, 4.5, .5)], B.get('collar', (150, 54, 48)), j=.2) + box(0, -2.9, 4.6, 1.8, 1.9, .8, (222, 184, 96), .4)
    if B.get('keg'): q += move(turn(loft([(-3.1, 1.7, 1.7, .5), (-1.6, 2.2, 2.2, .5), (1.6, 2.2, 2.2, .5), (3.1, 1.7, 1.7, .5)], [(196, 164, 96), (124, 78, 50), (196, 164, 96)], j=.2), 'z', 90), y=-3.4, z=6.0)
    F += move(turn(q, 'x', 14), y=cz[1], z=cz[0]); return scale(F, B.get('size', 1))
def tail(B, k):
    c, t = B['coat'], B['tail']; q = k; k = k or 0
    if t == 'curl': return turn(loft([(0, 1.8, 1.8, .4), (5, 2.5, 2.5, .4, 0, .4), (9, 2.6, 2.4, .4, 0, 2.6)], c) + loft([(8.6, 2.4, 2.2, .4, 0, 4.0), (5.0, 1.7, 1.6, .4, 0, 5.6)], B['white']), 'z', 8 * k)
    if t == 'low': return turn(loft([(0, 1.7, 1.7, .4), (6, 2.1, 2.0, .4), (11, .9, .9, .4)], [c, B['white']]), 'x', -118 if q is not None else -78)
    return turn(turn(loft([(0, 1.7, 1.7, .4), (5, 2.8, 2.4, .4), (10, 2.6, 2.2, .4), (14, .8, .8, .4)], c), 'x', -98), 'y', 16 * k)
def dogsleep(B, br):                                               # curled down on the boards, its chin on its paws; br: the breath
    c, w = B['coat'], B.get('white', B['coat']); n = B.get('fluff', 1); F = []
    F += move(turn(loft([(-13, 4.4 * n, 3.6 + br, .42), (-8, 6.4 * n, 5.0 + br, .42), (3, 6.2 * n, 5.0 + br, .42), (10, 4.4 * n, 3.8, .42)], B.get('body', c)), 'x', 90), y=5.0 + br, z=-2)
    for s in (-1, 1): F += box(s * 3.6, 0, 12, 3.2, 2.6, 8, B.get('leg', w), .3)
    F += move(turn(turn(tail(B, 0), 'x', -30 if B['tail'] != 'low' else 0), 'y', 24), y=4, z=-13); F += move(turn(doghead(B, True), 'x', 12), y=2.2 + br * .4, z=11.5); return scale(F, B.get('size', 1))
def doghead(B, shut=False, bark=False):
    c = B['coat']; w = B.get('muzzle', B.get('white', c)); f = B.get('fluff', 1); face = B.get('face', c)
    F = loft([(0, 3.3, 3.4, .5, 0, .6), (2.6, 5.0 * f, 4.9, .5, 0, .2), (6.4, 5.6 * f, 5.4, .5), (9.4, 4.7 * f, 4.7, .5, 0, -.3), (11.2, 2.4, 2.8, .5, 0, -.6)], face, j=.4)
    F += loft([(.3, 1.9, 3.4, .45, 0, 6.6), (2.2, 2.5, 4.3, .45, 0, 6.8), (4.7, 1.8, 3.6, .45, 0, 6.0)], w, j=.3) + loft([(3.0, 1.2, .8, .4, 0, 11.0), (4.6, 1.0, .8, .4, 0, 10.6)], DARK, j=0) + quad([(-.7, 4.1, 11.85), (.1, 4.1, 11.85), (.1, 4.6, 11.6), (-.7, 4.6, 11.6)], (150, 134, 140)) + quad([(-.3, 1.0, 11.3), (.3, 1.0, 11.3), (.3, 3.0, 11.75), (-.3, 3.0, 11.75)], (60, 34, 34))                      # the muzzle and nose
    if bark: F += box(0, -2.4, 7.4, 3.6, 1.4, 6.0, w, .4) + box(0, -1.1, 7.6, 3.0, 1.7, 5.2, (140, 42, 46), .4)
    for s in (-1, 1):
        y1 = 6.3 if shut else 7.3
        F += quad([(s * 2.7 - .85, 5.5, 5.75), (s * 2.7 + .85, 5.5, 5.75), (s * 2.7 + .85, y1, 5.8), (s * 2.7 - .85, y1, 5.8)], B.get('eye', DARK) if not shut else DARK)
        if not shut: F += quad([(s * 2.7 - .35, 5.6, 5.9), (s * 2.7 + .35, 5.6, 5.9), (s * 2.7 + .35, 6.6, 5.9), (s * 2.7 - .35, 6.6, 5.9)], DARK) if B.get('eye') else quad([(s * 2.7 - .7, 6.6, 5.9), (s * 2.7, 6.6, 5.9), (s * 2.7, 7.3, 5.9), (s * 2.7 - .7, 7.3, 5.9)], (190, 174, 170))
        F += quad([(s * 2.6 - .9, 8.0, 5.55), (s * 2.6 + .9, 8.0, 5.5), (s * 2.6 + .7, 8.9, 5.2), (s * 2.6 - .7, 8.9, 5.25)], B.get('brows', B.get('muzzle', PALE)))
        F += quad([(s * 5.55 * f, 5.5, 2.4), (s * 5.05 * f, 5.5, 4.1), (s * 5.05 * f, y1, 4.1), (s * 5.55 * f, y1, 2.4)], DARK)
        if B['ears'] == 'prick': g = loft([(7.6, 2.2, 1.5, .4, 3.4, -.6), (11.4, 1.5, 1.0, .4, 4.0, -.8), (14.6, .35, .35, .4, 4.3, -.9)], B['ear'], j=.4) + quad([(2.7, 9, 1.0), (4.6, 9, 1.0), (4.3, 13, .2)], sh(B['white'], .8))
        else:
            z = {'drop': (.6, 2.5), 'heavy': (-1.0, 2.9), 'pom': (-1.6, 3.2)}[B['ears']]; g = turn(loft([(z[0], .9, z[1] - .8, .45, 6.0 * f, -.7), (z[0] + 2.8, 1.2, z[1], .45, 6.1 * f, -.7), (8.8, 1.1, 2.0, .45, 5.0 * f, -.7)], B['ear'], j=.4), 'z', 7, (5, 8.5, 0))
        F += g if s > 0 else flipx(g)
    return F
def blaze(c, w, k=1.7):
    c, w = np.array(c, float), np.array(w, float); return lambda p: np.where(((np.abs(p[:, 0]) < k) & (p[:, 2] > 0))[:, None], w, c)
def mask(c, w): c, w = np.array(c, float), np.array(w, float); return lambda p: np.where(((p[:, 1] < 7.6) & ~((np.abs(p[:, 0]) < 1.1) & (p[:, 1] > 4.6)) & (p[:, 2] > 0))[:, None], w, c)
def saddle(c, w): c, w = np.array(c, float), np.array(w, float); return lambda p: np.where(((np.abs(p[:, 0]) < 9) & (p[:, 1] > -7) & (p[:, 1] < 3.4) & (p[:, 2] < 3.4))[:, None], c, w)
def curl(c): c = np.array(c, float); return lambda p: c * (.86 + .22 * ((np.floor(p[:, 0] / 1.5) + np.floor(p[:, 1] / 1.5) + np.floor(p[:, 2] / 1.5)) % 2))[:, None]
GOLD, GREY, RUST, BROWN, PALE = (204, 148, 82), (98, 94, 108), (154, 86, 54), (112, 72, 50), (228, 212, 188)
DOGS = {
    'golden': dict(coat=GOLD, ear=(186, 118, 54), chest=(236, 180, 104), leg=(230, 168, 90), muzzle=(226, 178, 116), ears='drop', tail='feather', collar=(142, 52, 48)),
    'husky': dict(coat=GREY, ear=(80, 74, 86), white=PALE, face=mask(GREY, PALE), ears='prick', tail='curl', fluff=1.1, eye=(146, 196, 214), collar=(58, 96, 104)),
    'saint': dict(coat=RUST, ear=(110, 58, 38), white=PALE, body=saddle(RUST, PALE), sit=[RUST, RUST, PALE], face=blaze(RUST, PALE), ears='heavy', tail='low', keg=True, collar=(86, 54, 42), fluff=1.08, size=1.05),
    'poodle': dict(coat=curl(BROWN), ear=curl((88, 56, 42)), white=PALE, chest=curl(PALE), leg=curl((206, 186, 158)), face=curl(BROWN), muzzle=PALE, ears='pom', tail='feather', collar=(196, 150, 70), fluff=1.06, size=.96),
}

# ---- every figure's frames: {id: (kind, W, H, foot y, {dir: [frames]})}
MUG = box(-1.4, 32.6, 11.0, 4.6, 4.8, 4.4, CREAM, .3) + quad([(-3.2, 37.5, 9.3), (.4, 37.5, 9.3), (.4, 37.5, 12.7), (-3.2, 37.5, 12.7)], (74, 44, 34))
def news(p): return np.where(((np.floor(p[:, 1] / 1.25) % 2 == 0) & (np.abs(p[:, 0]) > 1) & (np.abs(p[:, 0]) < 8))[:, None], np.array((150, 138, 124.)), np.array((214, 200, 172.)))
PAPER = quad([(-9.2, 17.5, 14.6), (0, 17.5, 15.8), (0, 28.5, 15.4), (-9.2, 28.5, 14.2)], news) + quad([(0, 17.5, 15.8), (9.2, 17.5, 14.6), (9.2, 28.5, 14.2), (0, 28.5, 15.4)], news)
DIRS = ('down', 'right', 'up', 'left'); FIG = {}
for k, L in PEOPLE.items(): FIG[k] = ('fisher', 44, 66, 60, {d: [person(L, s) for s in (0, 1, 2)] for d in DIRS})
for k, B in DOGS.items(): FIG[k] = ('dog', 52, 50, 42, {d: [dog(B, s) for s in (0, 1, 2, 3)] for d in DIRS})
FIG['rusty'] = ('rusty', 50, 68, 62, {d: ([person(RUSTY), person(RUSTY, lids=True), person(RUSTY, armr=-128, extra=MUG), person(RUSTY, armr=-58, arml=-58, extra=PAPER)] if d == 'down' else [person(RUSTY)]) for d in DIRS})
# ---- the boat's figures (js/scene/fisher.js, js/scene/dog.js), in the view's half pixels, seen from
# the side with a little of the front: the fisher's body and head (ahead, down, back) in 20x26, his
# arms drawn by the game on their joints; the dog's poses in 24x20.
DUSK_A, DUSK_S = np.array([.40, .36, .52]), np.array([.66, .56, .45])      # the water's dusk: a violet shade, a low warm light, in steps
SIDE, LOW = 62, 7; DAY = np.array([-.18, .72, .67])
def boatman(L):
    c = L['coat']; B = loft([(0, 6.6, 5.6, .4), (3, 6.9, 6.0, .4), (8.5, 6.5, 5.8, .4), (12.2, 5.6, 4.8, .42), (14.2, 3.4, 3.2, .45)], c)
    if L.get('collar'): B += loft([(12.2, 4.8, 4.3, .4), (14.8, 4.4, 4.0, .4)], L['collar'])
    if L.get('hood'): B += loft([(9, 4.6, 2.6, .4, 0, -3.6), (14.4, 4.2, 2.3, .4, 0, -3.6)], L['hood'])
    H = scale(head(L, both='side'), .68); out = [render(B, SIDE, 20, 26, 26.6, LOW, False, 9, DAY)]
    for t in (-4, 13, -22): out.append(render(move(turn(H, 'x', t, (0, 1.5, 0)), y=11.6, z=1.0), SIDE, 20, 26, 26, LOW, False, 9.2, DAY))
    return out
DP = {'idle': [{}], 'alert': [dict(ht=-20, hy_=1.6, tl=26)], 'point': [dict(ht=4, hy_=-2.5, hz_=3.4, paw=True, tl=6)], 'look_down': [dict(ht=38, hy_=-1.5, hz_=2.6)],
      'stare': [dict(ht=-6, hw=95)], 'bark': [dict(ht=-14, bark=True, tl=14), dict(ht=-24, hy_=1.4, tl=26)], 'pet': [dict(ht=-22, shut=True, wag=24, tl=20), dict(ht=-18, shut=True, wag=-24, tl=8)]}
def boatdog(B):
    B = {k: v for k, v in B.items() if k != 'eye'}                 # a pale eye is a stray pixel at this size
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
    # ---- out: each figure held to 44 keys of its own (k-means), its frames trimmed
    CH = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJ'; N = 44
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
    MARK = "    // The rooms' people (js/gfx/people_art.js, written by tools/art/people3d.py), 44 keys each. Interior keys only."
    at = next(i for i, t in enumerate(L) if re.match(r'\s+' + fam + ':', t)); keep = [t for t in L[:at] if t != MARK]; rest = [t for t in L[at:] if not re.match(r'\s+' + fam + ':', t)]
    s = '\n'.join(keep + [MARK] + pal + rest); i = s.index('INTERIOR'); tail_ = re.sub(r' ' + fam + r"(?=[ '])", '', s[i:]); names = ' '.join('%s%d' % (q, j) for q in PRE.values() for j in range(N))
    s = s[:i] + tail_.replace(" pv63 ", " pv63 " + names + ' ', 1); open(p, 'w', newline='').write(s); print('written')
    # ---- the boat's set: 34 keys the fishers share, 30 the dogs; the arms' coat and skin off the drawings
    def means(X, N, seed):
        u, n = np.unique(X.round() // 3, axis=0, return_counts=True); u = u * 3 + 1; w = n ** .5; rng = np.random.default_rng(seed); K = [u[np.argmax(n)]]
        for _ in range(N - 1): d2 = np.min(((u[:, None] - np.array(K)[None]) ** 2).sum(2), 1) * w; K.append(u[rng.choice(len(u), p=d2 / d2.sum())])
        K = np.array(K, float)
        for _ in range(25):
            l = ((u[:, None] - K[None]) ** 2).sum(2).argmin(1)
            for j in range(N):
                if (l == j).any(): K[j] = (u[l == j] * w[l == j, None]).sum(0) / w[l == j].sum()
        return K.round().clip(0, 255).astype(int)
    PF = means(np.concatenate([c[a] for v in BM.values() for c, a in v]), 34, 3); PD = means(np.concatenate([c[a] for v in BD.values() for q in v.values() for c, a in q]), 30, 3)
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
""" % (', '.join("'bf%d'" % j for j in range(34)), ', '.join("'bd%d'" % j for j in range(30)), ',\n'.join(fs), ',\n'.join(ds))
    open(os.path.join(ROOT, 'js/gfx/boat_art.js'), 'w', newline='\n').write(js)
    M2 = "    // The boat's fisher and dog (js/gfx/boat_art.js, written by tools/art/people3d.py). Their own keys only."
    L = [t for t in open(p, newline='').read().split('\n') if t != M2 and not re.match(r'\s+b[fd]\d+:', t)]; at = L.index(MARK)
    L[at:at] = [M2] + ['    ' + ' '.join("%s%d: '#%02x%02x%02x'," % ((q, j) + tuple(K[j])) for j in range(i, min(len(K), i + 12))) for q, K in (('bf', PF), ('bd', PD)) for i in range(0, len(K), 12)]
    s = '\n'.join(L); i = s.index('INTERIOR'); s = s[:i] + re.sub(r" b[fd]\d+(?=[ '])", '', s[i:]).replace(" pv63 ", " pv63 " + ' '.join('%s%d' % (q, j) for q, m in (('bf', 34), ('bd', 30)) for j in range(m)) + ' ', 1); open(p, 'w', newline='').write(s)
