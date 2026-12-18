# The bait shop restyled in the cabin's look (2026-12-18, the user: "the same style of look and
# pixels like the cabin interior"). Run from the repository root: python3 tools/art/shop_cabin.py
#
# Input: the shop picture as it stood before (js/gfx/shop_art.js and its ps* keys at commit 24096cd,
# read with git) and the cabin picture (js/gfx/cabin_art.js, pv* keys). Every thing in the room
# keeps its place, so the walk, the cut props, the bulbs, the windows and the clock need no change.
#  1. The floor: hand masks of what stands on it (the left column, the lamp, the rug, the counter,
#     the fridge, the palm), grown 4 px through the plank keys; the rest is bare floor.
#  2. The cabin's plaster wall and grained floor fill the room; the shop's own things are pasted
#     back: the floor's things through the mask (opened, to drop plank slivers), the back wall's
#     things by hand rectangles and ellipses. A soft shadow at each foot.
#  3. The cabin's trim rails, corners and door gap in place of the log beams; the string lights'
#     wire sagging from bulb to bulb.
#  4. 64 keys by weighted k-means in Lab; writes js/gfx/shop_art.js and the ps* keys in sprites.js.
# Needs numpy and Pillow.
import os, subprocess
ROOT_=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))+'/'
BASE='24096cd'
def git_show(path): return subprocess.check_output(['git','-C',ROOT_,'show',BASE+':'+path]).decode()
import re,numpy as np
from PIL import Image
CH='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+/'
ROOT=ROOT_
src=git_show('js/gfx/sprites.js')
pal=dict(re.findall(r"\b(p[sv]\d+): '(#[0-9a-f]{6})'",src))
def load(fn):
    t=git_show(fn) if 'shop' in fn else open(ROOT+fn).read()
    keys=re.findall(r"'(\w+)'",re.search(r"keys: \[([^\]]*)\]",t).group(1))
    rows=re.findall(r"^\s*'([^']{100,})'",t,re.M)
    idx=np.array([[CH.index(c) for c in r] for r in rows])
    lut=np.array([[int(pal[k][i:i+2],16) for i in (1,3,5)] for k in keys],np.uint8)
    return keys,idx,lut
def save(a,fn,s=2):   # previews, 2x, beside this script (out_shop/)
    os.makedirs(os.path.join(os.path.dirname(__file__),'out_shop'),exist_ok=True)
    Image.fromarray(a.astype(np.uint8)).resize((a.shape[1]*s,a.shape[0]*s),Image.NEAREST).save(os.path.join(os.path.dirname(__file__),'out_shop',fn))
def dilate(m):
    o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; return o

# ---- 1. the floor mask

k,i,l=load('js/gfx/shop_art.js'); a=l[i]
H,W=i.shape
yy,xx=np.mgrid[0:H,0:W]
# hand-drawn object masks (art px) for the things standing on the floor
obj=np.zeros((H,W),bool)
def rect(x0,y0,x1,y1): obj[y0:y1,x0:x1]=True
rect(24,146,72,306)          # the left column: worms, crickets, tank, freezer with the cat
rect(248,140,370,214)        # the counter
rect(316,194,368,266)        # the drinks fridge
rect(128,182,238,254)        # the rug
lamp=((yy<186)&(abs(xx-105)<7+(yy-154)*0.38)&(yy>=154))|((yy>=186)&(yy<230)&(abs(xx-105)<4))|((((xx-105)/14.0)**2+((yy-229)/8.0)**2)<=1)
palm=(((xx-335)/32.0)**2+((yy-270)/20.0)**2<=1)|((yy>=280)&(yy<313)&(xx>=318)&(xx<=352))
obj|=lamp|palm
floorreg=(yy>=146)&(yy<306)&(xx>=18)&(xx<368)
LIGHT=set([11,40,18,46,63,3,43,7,29,49])
isf=np.isin(i,list(LIGHT|{20,24,62,17}))
bare=floorreg&~obj
# grow into object boxes through light floor keys connected to bare floor, at most 4 px
g=bare.copy()
for _ in range(4):
    g=g|(dilate(g)&np.isin(i,list(LIGHT))&floorreg)
FLOORMASK=g

# ---- 2-3. the room
k,i,l=load('js/gfx/shop_art.js'); S=l[i].astype(float)          # the shop as it is (graded)
ck,ci,cl=load('js/gfx/cabin_art.js'); C=cl[ci].astype(float)     # the cabin
H,W=i.shape; yy,xx=np.mgrid[0:H,0:W]
out=np.zeros_like(S); out[:]=C[0,0]                                # the black around the room
rs=np.random.RandomState(7)
# ---- textures from the cabin
FP=np.vstack([C[104:124,20:420],C[294:316,20:420]])               # floor grain (42 x 400)
def floor_tex(h,w):
    t=np.zeros((h,w,3)); y=0
    while y<h:
        src=FP if rs.rand()<0.5 else FP[:,::-1]; r0=rs.randint(0,FP.shape[0]-10); n=min(h-y,rs.randint(8,14)); x0=rs.randint(0,400-w) if w<400 else 0
        strip=src[r0:r0+n]
        while strip.shape[1]<w: strip=np.hstack([strip,strip[:,::-1]])
        t[y:y+n]=strip[:,x0:x0+w] if strip.shape[1]>=x0+w else strip[:,:w]; y+=n
    return t
WP=C[55:72,215:330]                                                 # plain wall (17 x 115)
def wall_tex(h,w):
    t=np.zeros((h,w,3))
    for y in range(0,h,17):
        for x in range(0,w,115):
            p=WP if ((x//115+y//17)%2==0) else WP[:,::-1]
            t[y:y+17,x:x+115]=p[:min(17,h-y),:min(115,w-x)]
    return t
# ---- the room's inside: wall above, floor below
FY=146
out[14:FY,14:W-14]=wall_tex(FY-14,W-28)
out[FY:H,14:W-14]=floor_tex(H-FY,W-28)
# shadow under the top rail, as the cabin has (its rows 17..25 over its wall)
sh=C[17:26,200:201].mean(1)/C[30:40,200].mean(0)
for r in range(9): out[14+r,14:W-14]*=np.clip(sh[r],0.3,1)
# ---- the frame: the cabin's rails, corners and the door gap
TOPC=C[0:24,150]; LEFTC=C[200,0:17]; BOTC=C[322:352,150]
out[0:24,17:W-17]=TOPC[:,None]
out[0:H,0:17]=LEFTC[None,:]; out[0:H,W-17:W]=LEFTC[None,::-1]
out[H-30:H,17:W-17]=BOTC[:,None]
out[0:24,0:24]=C[0:24,0:24]; out[0:24,W-24:W]=C[0:24,528-24:528]
out[H-30:H,0:24]=C[322:352,0:24]; out[H-30:H,W-24:W]=C[322:352,528-24:528]
# back over the inside: the floor up to the bottom rail
out[FY:H-30,17:W-17]=out[FY:H-30,17:W-17]  # (floor already there)
dx0=182; out[H-30:H,dx0:dx0+12]=C[322:352,228:240]; out[H-30:H,dx0+12:dx0+40]=C[322:352,244:272]; out[H-30:H,dx0+40:dx0+52]=C[322:352,278:290]
# ---- what stands on the floor, from the shop (the mask made in masks.py, inverted)
fm=FLOORMASK
floorzone=(yy>=FY)&(yy<306)&(xx>=17)&(xx<W-17)
keep=floorzone&~fm
def erode(m):
    o=m.copy(); o[1:]&=m[:-1]; o[:-1]&=m[1:]; o[:,1:]&=m[:,:-1]; o[:,:-1]&=m[:,1:]; return o
keep=keep&dilate(erode(keep))
out[keep]=S[keep]
# contact shadows: floor pixels near kept things, and under the back furniture's foot
d1=dilate(keep)&~keep&floorzone; out[d1]*=0.7
low=np.zeros_like(keep); low[2:]=keep[:-2]; low[3:]|=keep[:-3]; low=low&~keep&~d1&floorzone; out[low]*=0.8
out[FY:FY+3,17:W-17]*=np.array([0.6,0.75,0.9])[:,None,None]
# ---- the back wall's things, pasted back
def R(x0,y0,x1,y1): m=(xx>=x0)&(xx<x1)&(yy>=y0)&(yy<y1); return m
def E(cx,cy,rx,ry): return ((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
paste=np.zeros((H,W),bool)
for m in [E(60,49,28,14), R(22,63,90,118), R(20,118,258,FY), R(88,98,128,120), E(174,108,19,14), R(162,114,188,132), R(128,114,160,FY),
          R(88,26,158,88), R(86,86,160,96), R(118,14,138,30), R(160,34,195,76), R(186,44,232,FY), R(156,74,258,84),
          E(233,46,17,17), R(222,58,246,78), R(252,32,286,76), R(236,88,258,FY), R(254,84,270,104), R(268,92,330,120),
          R(286,24,356,90), R(284,86,330,96), E(346,80,22,16), R(328,82,364,100), R(256,112,368,FY), R(324,94,368,FY), R(302,14,324,30)]:
    paste|=m
out[paste]=S[paste]
# the string lights: a sagging wire between the bulbs, then the bulbs themselves
bulbs=sorted([[91,18],[268,20],[159,22],[203,22],[43,25],[80,24],[97,24],[258,25],[276,25],[317,24],[170,28],[54,28],[70,29],[187,30],[250,30]])
dark=C[18,200]
for (x0,y0),(x1,y1) in zip(bulbs[:-1],bulbs[1:]):
    for x in range(x0,x1+1):
        u=(x-x0)/max(1,x1-x0); y=int(round(y0+(y1-y0)*u+3*4*u*(1-u)))-2
        if 14<=y<H and not paste[y,x]: out[y,x]=dark
for (bx,by) in bulbs: out[by-3:by+3,bx-2:bx+3]=S[by-3:by+3,bx-2:bx+3]
COMPOSITE=out
save(out,'composite.png',2)

# ---- 4. 64 keys
o=COMPOSITE; o=np.clip(np.round(o),0,255).astype(np.int64)
H,W,_=o.shape
flat=o.reshape(-1,3); code=flat[:,0]*65536+flat[:,1]*256+flat[:,2]
u,inv,cnt=np.unique(code,return_inverse=True,return_counts=True)
U=np.stack([u//65536,(u//256)%256,u%256],1).astype(float)/255
def tolin(c): return np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]]); Wt=np.array([0.95047,1,1.08883])
def f(t): return np.where(t>0.008856,np.cbrt(t),7.787*t+16/116)
X=(tolin(U)@M.T)/Wt; fx,fy,fz=f(X[:,0]),f(X[:,1]),f(X[:,2]); LAB=np.stack([116*fy-16,500*(fx-fy),200*(fy-fz)],1)
w=cnt**0.6
print('unique',len(u))
rs=np.random.RandomState(3); K=64
# k-means++ init
c=[LAB[np.argmax(w)]]
for _ in range(K-1):
    d=np.min(((LAB[:,None]-np.array(c)[None])**2).sum(2),1)*w; c.append(LAB[rs.choice(len(LAB),p=d/d.sum())])
c=np.array(c)
for it in range(60):
    a=np.argmin(((LAB[:,None]-c[None])**2).sum(2),1)
    for j in range(K):
        m=a==j
        if m.any(): c[j]=(LAB[m]*w[m,None]).sum(0)/w[m].sum()
a=np.argmin(((LAB[:,None]-c[None])**2).sum(2),1)
err=np.sqrt(((LAB-c[a])**2).sum(1)); print('max dE',err.max(),'mean px dE',(err*cnt).sum()/cnt.sum())
# centre colour: the weighted mean in RGB of its members (exact sRGB)
pal=np.zeros((K,3))
for j in range(K):
    m=a==j; pal[j]=(U[m]*w[m,None]).sum(0)/w[m].sum()
pal=np.round(pal*255).astype(int)
# order keys by use
use=np.bincount(a[inv],minlength=K); order=np.argsort(-use); remap=np.zeros(K,int); remap[order]=np.arange(K)
pal=pal[order]; idx=remap[a[inv]].reshape(H,W)

save(pal[idx],'quant.png',2)

# ---- out
p=ROOT+'js/gfx/shop_art.js'; s=open(p).read()
head=s[:s.index('  rows: [')]
head=head.replace("""// The bait shop as the user's reference shows it (Phase 124, 2026-11-17: "practically the same"):
// the picture sampled cell by cell to the room's 384×340 and held to 64 keys of its own
// (js/gfx/sprites.js ps0-ps63), with the boy, the dog and Rusty painted out (the walk draws
// them). Each row a string, a character per pixel: the index of its key. bulbs: the string
// lights' globes (room px), for their glow at night.""",
"""// The bait shop as the user's reference shows it (Phase 124, 2026-11-17: "practically the same"):
// the picture sampled cell by cell to the room's 384×340 and held to 64 keys of its own
// (js/gfx/sprites.js ps0-ps63), with the boy, the dog and Rusty painted out (the walk draws
// them). Restyled 2026-12-18 in the cabin's look (the user: "the same style of look and pixels
// like the cabin interior"): the cabin's plain plaster wall and grained floor (taken from
// js/gfx/cabin_art.js) in place of the plank wall and the plank floor, the cabin's thin trim,
// corners and door gap in place of the log beams, a soft shadow at each thing's foot, and every
// thing in the room where it was; made with tools/art/shop_cabin.py. Each row a string, a
// character per pixel: the index of its key. bulbs: the string lights' globes (room px), for
// their glow at night.""")
assert 'Restyled' in head
rows=["    '"+''.join(CH[v] for v in r)+"'" for r in idx]
open(p,'w').write(head+'  rows: [\n'+',\n'.join(rows)+'\n  ]\n};\n')
sp=ROOT+'js/gfx/sprites.js'; t=open(sp).read()
t,n=re.subn(r"\b(ps(\d+)): '#[0-9a-f]{6}'",lambda m:"%s: '#%02x%02x%02x'"%((m.group(1),)+tuple(pal[int(m.group(2))])),t)
assert n==64
t=t.replace("""    // Regraded 2026-12-18 (the user: the shop's colours more like the cabin's): each key moved in Lab so
    // the picture's mean and spread match the cabin's (pv*), a touch cooler: muted plum and maroon.
""","""    // Remade 2026-12-18 with the shop's restyle in the cabin's look (tools/art/shop_cabin.py): muted
    // plum and maroon, the cabin's own wall and floor colours among them.
""")
open(sp,'w').write(t)
