# The bait shop (2026-12-25): the user's picture ref/shop2.webp (a low-poly, late-90s room drawn to
# the cabin's camera), its loose furniture cut out, sized to the fisher and set on the walk's 32 px
# tiles, then sampled down to the room as the cabin was. Run from anywhere; needs numpy and Pillow.
#   python3 tools/art/shop_room.py            writes js/gfx/shop_art.js (rows, keys, bulbs, cuts) and
#                                             the ps* keys in js/gfx/sprites.js
#   python3 tools/art/shop_room.py out.png    also saves a preview at 3x
import os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
W, H = 528, 352; Q = 1536 / W                                  # room px -> picture px
src = Image.open(os.path.join(HERE, 'ref', 'shop2.webp')).convert('RGB'); A = np.array(src).astype(float)
SIZE = src.size; yy, xx = np.mgrid[0:SIZE[1], 0:SIZE[0]]

def feather(size, box, f):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rectangle(box, fill=255); return m.filter(ImageFilter.GaussianBlur(f))
def poly(pts, x0, y0, x1, y1, w, h):
    m = Image.new('L', ((x1 - x0) * 4, (y1 - y0) * 4), 0)
    ImageDraw.Draw(m).polygon([((x - x0) * 4, (y - y0) * 4) for x, y in pts], fill=255); return m.resize((w, h), Image.LANCZOS)

# ---- a bare floor where the loose things stood
pf = A[872:936, 400:660]; tile = np.vstack([pf, pf[::-1]]); tile = np.hstack([tile, tile[:, ::-1]])
floor = Image.fromarray(np.tile(tile, (9, 4, 1))[:1024, :1536].astype(np.uint8)); out = src.copy()
for b in ((60, 295, 1475, 870),): out.paste(floor, (0, 0), feather(SIZE, b, 8))

PROPS = []                                                     # (id, mask at picture size, foot in room px)
def cut(name, pts, k, cx, foot, prop=True, legs=235, shadow=0.6, parts=None):
    """A thing off the picture by its outline (picture px), scaled by k, its middle and foot in room px.
    parts: outlines of what it is made of, each its own cut (so Rusty shows between the till and the lamp)."""
    allp = [p for q in (parts or {}).values() for p in q] + pts
    x0, x1 = min(p[0] for p in allp) - 2, max(p[0] for p in allp) + 2; y0, y1 = min(p[1] for p in allp) - 2, max(p[1] for p in allp) + 2
    w, h = round((x1 - x0) * k), round((y1 - y0) * k); X, Y = round(cx * Q - w / 2), round(foot * Q - h)
    c = src.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS); ms = {name: pts}; ms.update(parts or {})
    m = Image.new('L', (w, h), 0)
    for n, q in ms.items():
        o = poly(q, x0, y0, x1, y1, w, h); m = Image.fromarray(np.maximum(np.array(m), np.array(o)))
        if prop:
            f = Image.new('L', SIZE, 0); f.paste(o, (X, Y)); PROPS.append((n, f, foot))
    s = Image.new('L', SIZE, 0); s.paste(m, (X, Y + 9)); s = np.array(s.filter(ImageFilter.GaussianBlur(9))) * shadow
    d = Image.new('L', SIZE, 0); ImageDraw.Draw(d).rectangle((X + w * 0.14, Y + h - 16 * k, X + w * 0.88, Y + h - 2), fill=legs); d = np.array(d.filter(ImageFilter.GaussianBlur(3)))
    out.paste((16, 9, 15), (0, 0), Image.fromarray(np.maximum(s, d).astype(np.uint8))); out.paste(c, (X, Y), m)
def light(cx, cy, rx, ry, c):
    global out
    g = np.array(out).astype(float); l = np.exp(-(((xx - cx * Q) / (rx * Q)) ** 2 + ((yy - cy * Q) / (ry * Q)) ** 2))[..., None]
    out = Image.fromarray((g * (1 + l * np.array(c)) + l * np.array(c) * 10).clip(0, 255).astype(np.uint8))
def flat(img, x, y, w, h):                                     # a rug or a mat, in room px, with a thin shadow
    s = feather(SIZE, ((x + 1) * Q, (y + 2) * Q, (x + w) * Q, (y + h + 1) * Q), 4); out.paste((20, 11, 17), (0, 0), s.point(lambda v: int(v * .6)))
    out.paste(img.resize((round(w * Q), round(h * Q)), Image.LANCZOS), (round(x * Q), round(y * Q)))
MAT = src.crop((1115, 511, 1419, 550))
def mat(x, y, w, h):
    m = np.array(MAT); m = np.vstack([m[:20], np.vstack([m[8:28], m[8:28][::-1]]).repeat(1, 0), m[-12:]])
    iw, ih = min(304, round(w * Q)), min(m.shape[0], round(h * Q)); m = np.vstack([m[:ih - 6], m[-6:]])
    flat(Image.fromarray(np.hstack([m[:, :iw - 6], m[:, -6:]])), x, y, w, h)

# ---- light on the floor, the rug (its sofas' marks filled from its bare middle), the mats
light(164, 168, 42, 26, [.75, .85, 0]); light(228, 196, 44, 16, [1.1, 1.25, 0])
r = A[606:822, 412:1006].copy(); b1 = A[606:740, 530:614]; b2 = A[606:740, 806:890]
r[:134, 28:133] = np.hstack([b1[:, ::-1], b1])[:, :105]; r[:134, 478:584] = np.hstack([b2, b2[:, ::-1]])[:, -106:]
r[134:140, 28:584] = r[128:134, 28:584]; s = A[712:822, 528:598]; r[106:, 186:404] = np.hstack([s, s[:, ::-1], s, s[:, ::-1]])[:, :218]
flat(Image.fromarray(r.astype(np.uint8)), 94, 195, 268, 96); light(228, 200, 62, 24, [.45, .5, .05])
mat(376, 175, 124, 15); mat(368, 283, 100, 24); mat(54, 293, 74, 28)

# ---- the west wall: the worms' cooler, the crickets' crate, the minnow tank, the freezer and the cat
cut('worms', [(83, 320), (145, 320), (150, 328), (151, 372), (147, 391), (81, 391), (76, 360), (80, 328)], 1.22, 44, 122)
cut('crickets', [(80, 422), (154, 422), (161, 452), (160, 478), (87, 478), (81, 452)], 1.22, 44, 152)
cut('tank', [(80, 492), (169, 492), (174, 512), (175, 588), (167, 588), (167, 570), (89, 570), (89, 588), (80, 588), (77, 562), (77, 544), (79, 542)], 1.22, 44, 202, prop=False)
cut('freezer', [(79, 609), (100, 609), (118, 606), (138, 612), (150, 612), (151, 609), (170, 609), (181, 640), (178, 698), (83, 698), (76, 660)], 1.22, 44, 248)
# ---- the fire and what watches it
cut('lamp', [(467, 415), (477, 412), (486, 412), (495, 416), (512, 455), (505, 460), (493, 464), (483, 465), (484, 531), (494, 532), (496, 542), (490, 549), (473, 549), (467, 542), (469, 533), (477, 531), (477, 465), (467, 464), (457, 460), (450, 455)], 1.25, 164, 178, legs=0)
cut('fire', [(667, 329), (675, 328), (707, 329), (712, 350), (733, 420), (757, 435), (757, 498), (768, 502), (768, 536), (752, 549), (620, 549), (605, 538), (607, 502), (616, 498), (616, 435), (640, 420), (661, 350)], 1.22, 228, 191, legs=90)
cut('bear', [(851, 363), (856, 362), (861, 367), (874, 369), (878, 367), (879, 375), (898, 400), (902, 416), (913, 443), (911, 497), (922, 497), (921, 534), (843, 534), (847, 497), (858, 497), (852, 475), (858, 453), (855, 432), (840, 437), (832, 439), (828, 434), (828, 424), (850, 401), (848, 396), (842, 390), (843, 384), (850, 376)], 1.35, 322, 178, legs=60)
cut('sofa_w', [(448, 595), (467, 592), (476, 607), (500, 606), (516, 610), (521, 628), (522, 660), (519, 723), (517, 735), (506, 735), (506, 724), (469, 724), (469, 735), (457, 735), (455, 724), (439, 672), (439, 650), (441, 636), (443, 619), (446, 612)], 1.5, 130, 249)
cut('sofa_e', [(957, 593), (974, 595), (979, 619), (985, 653), (987, 672), (984, 690), (973, 724), (969, 735), (959, 735), (959, 724), (919, 724), (919, 735), (908, 735), (908, 724), (901, 670), (901, 632), (907, 610), (950, 608), (952, 600)], 1.5, 326, 249)
cut('sofa_s', [(632, 724), (651, 724), (655, 739), (765, 739), (768, 723), (786, 724), (795, 765), (792, 806), (785, 806), (785, 818), (773, 818), (773, 806), (646, 806), (646, 818), (635, 818), (635, 806), (628, 806), (624, 765)], 1.6, 228, 284)
# ---- the armchair and its table
cut('chair', [(196, 748), (210, 742), (212, 739), (256, 738), (264, 749), (265, 773), (283, 799), (283, 836), (280, 850), (270, 850), (266, 839), (227, 846), (227, 857), (216, 857), (213, 844), (200, 828), (200, 790), (198, 760)], 1.45, 78, 314)
cut('sidetable', [(296, 790), (300, 790), (297, 782), (303, 775), (318, 774), (320, 790), (330, 787), (344, 793), (344, 850), (334, 850), (334, 836), (307, 836), (307, 850), (297, 850)], 1.35, 112, 313)
# ---- Rusty's counter, and the reels, the nets and the monstera
cut('counter', [(1096, 413), (1440, 413), (1442, 453), (1439, 504), (1429, 504), (1429, 500), (1106, 500), (1106, 504), (1097, 504), (1095, 453)], 1.16, 436, 170, legs=120, parts={
    'till': [(1126, 380), (1163, 380), (1163, 398), (1168, 402), (1170, 440), (1120, 440), (1120, 401), (1126, 398)],
    'desklamp': [(1294, 371), (1302, 370), (1329, 378), (1335, 390), (1332, 398), (1317, 396), (1317, 420), (1330, 426), (1326, 436), (1306, 436), (1301, 424), (1311, 420), (1311, 396), (1288, 389)],
    'cards': [(1391, 368), (1406, 366), (1424, 374), (1422, 440), (1386, 436), (1385, 424), (1387, 372)]})
cut('reels', [(1118, 781), (1128, 778), (1137, 766), (1156, 766), (1158, 775), (1170, 777), (1178, 766), (1196, 766), (1200, 778), (1209, 777), (1220, 766), (1236, 766), (1241, 780), (1251, 781), (1253, 832), (1252, 858), (1243, 858), (1243, 839), (1129, 839), (1129, 858), (1120, 858), (1117, 832)], 1.3, 404, 302)
cut('nets', [(1274, 721), (1280, 704), (1290, 700), (1300, 699), (1312, 709), (1323, 705), (1332, 707), (1341, 722), (1325, 748), (1322, 770), (1335, 779), (1339, 810), (1332, 848), (1318, 856), (1306, 856), (1291, 846), (1285, 815), (1288, 779), (1300, 772), (1295, 748), (1290, 740)], 1.3, 451, 302, legs=0)
cut('palm', [(1378, 758), (1380, 732), (1390, 718), (1405, 710), (1420, 712), (1432, 726), (1428, 733), (1442, 736), (1458, 765), (1456, 788), (1444, 786), (1446, 796), (1436, 797), (1434, 818), (1424, 818), (1434, 827), (1430, 862), (1418, 867), (1404, 866), (1398, 860), (1394, 827), (1408, 818), (1396, 800), (1371, 805), (1376, 786), (1392, 766)], 1.22, 484, 302, legs=0)
cut('plant', [(78, 796), (90, 788), (103, 784), (114, 788), (120, 782), (130, 795), (138, 797), (146, 812), (132, 815), (138, 826), (124, 829), (127, 838), (123, 860), (114, 864), (102, 862), (97, 838), (100, 830), (84, 832), (90, 818), (76, 818), (86, 806)], 1.15, 38, 302, legs=0)

# ---- down to the room (the median of each cell), and 64 keys of its own (k-means)
big = np.array(out.resize((W * 3, H * 3), Image.LANCZOS)).astype(float)
room = np.median(big.reshape(H, 3, W, 3, 3).transpose(0, 2, 1, 3, 4).reshape(H, W, 9, 3), axis=2)
u, inv, n = np.unique((room.reshape(-1, 3) // 4).astype(int), axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
U = u * 4 + 2.0; w = n ** 0.5; rng = np.random.default_rng(3); K = [U[np.argmax(n)]]
for _ in range(63):
    d = np.min(((U[:, None] - np.array(K)[None]) ** 2).sum(2), 1) * w; K.append(U[rng.choice(len(U), p=d / d.sum())])
K = np.array(K)
for _ in range(30):
    l = ((U[:, None] - K[None]) ** 2).sum(2).argmin(1)
    for j in range(64):
        if (l == j).any(): K[j] = (U[l == j] * w[l == j, None]).sum(0) / w[l == j].sum()
idx = ((U[:, None] - K[None]) ** 2).sum(2).argmin(1)[inv].reshape(H, W); K = K.round().astype(int)

# ---- out
CH = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+/'
cuts = []
for name, m, foot in PROPS:
    m = np.array(m.resize((W, H), Image.BOX)) > 110; ys, xs = np.nonzero(m); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; sp = []
    for y in range(y0, y1):
        q = np.nonzero(m[y, x0:x1])[0]; sp += [int(q[0]), int(q[-1]) + 1] if len(q) else [0, 0]
    cuts.append("    { id: '%s', x: %d, y: %d, w: %d, h: %d, foot: %d, spans: [%s] }" % (name, x0, y0, x1 - x0, y1 - y0, foot, ', '.join(map(str, sp))))
BULBS = [[421, 32], [432, 35], [452, 35], [459, 33], [468, 31]]
js = """var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The bait shop (2026-12-25, the user: a low-poly room of the late 90s, seen as the cabin is): the
// user's picture (tools/art/ref/shop2.webp), its furniture sized to the fisher and set on the
// walk's tiles, sampled to the room's 528x352 and held to 64 keys of its own (js/gfx/sprites.js
// ps0-ps63), made with tools/art/shop_room.py. Each row a string, a character per pixel: the index
// of its key. bulbs: the string lights' globes (room px), for their glow at night. cuts: the
// furniture the fisher can pass behind: {id, x, y, w, h (room px), foot (the y it stands on), spans
// (per row of the rectangle, the first and one past the last pixel of the thing itself)}.
G.gfx = G.gfx || {};
G.gfx.shopArt = {
"""
js += "  keys: [%s],\n  bulbs: %s,\n  cuts: [\n%s\n  ],\n  rows: [\n%s\n  ]\n};\n" % (', '.join("'ps%d'" % i for i in range(64)), BULBS, ',\n'.join(cuts), ',\n'.join("    '" + ''.join(CH[v] for v in q) + "'" for q in idx))
open(os.path.join(ROOT, 'js/gfx/shop_art.js'), 'w', newline='\n').write(js)
p = os.path.join(ROOT, 'js/gfx/sprites.js'); s = open(p, newline='').read()
block = "    // The bait shop's 64 keys (js/gfx/shop_art.js, written by tools/art/shop_room.py). Interior keys only.\n"
for i in range(0, 64, 8): block += '    ' + ' '.join("ps%d: '#%02x%02x%02x'," % ((j,) + tuple(K[j])) for j in range(i, i + 8)) + '\n'
s = re.sub(r"    // The bait shop's 64 keys.*?\n(    ps\d+: .*\n)+", '', s)
at = s.index("    // Phase 128 (the cabin as the user drew it"); s = s[:at] + block + s[at:]
if " ps63" not in s[s.index('INTERIOR'):]: s = s.replace(" pv63')", " pv63 " + ' '.join('ps%d' % i for i in range(64)) + "')", 1)
open(p, 'w', newline='').write(s)
if len(sys.argv) > 1: Image.fromarray(K[idx].astype(np.uint8)).resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[1])
print('cuts', len(cuts))
