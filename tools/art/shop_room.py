# The bait shop in the cabin's style (2026-12-18, the user: the shop must look like the same game as
# the cabin, as a pixel artist would make it, keeping every thing and every animation).
# Run from anywhere: python3 tools/art/shop_room.py. Needs numpy and Pillow.
#
# How it is made, as the cabin was (a painting sampled down to the room):
#  - the shell is the cabin picture's own: its frame, plaster wall and rail, grained floor, door
#    gap, a window pane and curtains, and four of its plants, copied pixel for pixel;
#  - every thing of the shop is painted at 4x (Obj): soft gradients, wood grain along the boards,
#    lit front edges, glints, labels, then reduced to 1x by area, with a soft shadow under it;
#  - every pixel is then held to the cabin's 64 keys (pv0-pv63, nearest in Lab).
# Writes js/gfx/shop_art.js (rows, keys, bulbs, cuts in the cabin's format) and prints the places
# js/ui/shop_room.js animates (windows, clock, lava lamp, tank, cooler, radio, lamps, mug, cat).
import os, json, math

# shared: the cabin picture (indices into pv keys) and painting helpers on an RGB float canvas
import re, numpy as np, colorsys
from PIL import Image
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))+'/'
CH='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+/'
src=open(ROOT+'js/gfx/sprites.js').read()
PAL=dict(re.findall(r"\b(pv\d+): '(#[0-9a-f]{6})'",src))
t=open(ROOT+'js/gfx/cabin_art.js').read()
KEYS=re.findall(r"'(\w+)'",re.search(r"keys: \[([^\]]*)\]",t).group(1))
CI=np.array([[CH.index(c) for c in r] for r in re.findall(r"^\s*'([^']{100,})'",t,re.M)])
LUT=np.array([[int(PAL[k][j:j+2],16) for j in (1,3,5)] for k in KEYS],float)
CABIN=LUT[CI]
def C(k): return LUT[KEYS.index(k)].copy()
W,H=528,352
def save(a,fn,s=2):
    os.makedirs(os.path.join(os.path.dirname(__file__),'out_shop'),exist_ok=True); fn=os.path.join(os.path.dirname(__file__),'out_shop',fn)
    Image.fromarray(np.clip(a,0,255).astype(np.uint8)).resize((a.shape[1]*s,a.shape[0]*s),Image.NEAREST).save(fn)


# ======== the cabin's keys, nearest in Lab
def lab(rgb):
    c=np.clip(rgb,0,255)/255; c=np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
    M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]]); X=(c@M.T)/np.array([0.95047,1,1.08883])
    f=np.where(X>0.008856,np.cbrt(X),7.787*X+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def nearest(img):
    L=lab(img.reshape(-1,3)); P=lab(LUT)
    d=((L[:,None,:]-P[None])**2).sum(-1); return d.argmin(1).reshape(img.shape[:2])


# ======== the painter at 4x
# a painter at 4x: each thing in its own box, premultiplied colour and coverage, reduced to 1x
S=4
RS=np.random.RandomState(9)
def col(k): return C(k) if isinstance(k,str) else np.asarray(k,float)
def mix(a,b,t): a,b=col(a),col(b); return a*(1-t)+b*t
class Obj:
    def __init__(s,x0,y0,w,h):
        s.x0,s.y0,s.w,s.h=x0,y0,w,h
        s.P=np.zeros((h*S,w*S,3)); s.A=np.zeros((h*S,w*S))
        yy,xx=np.mgrid[0:h*S,0:w*S]; s.X=x0+(xx+0.5)/S; s.Y=y0+(yy+0.5)/S
    # shapes (1x coordinates, sub-pixel allowed)
    def R(s,x,y,w,h): return (s.X>=x)&(s.X<x+w)&(s.Y>=y)&(s.Y<y+h)
    def RR(s,x,y,w,h,r):
        m=s.R(x,y,w,h); cx=np.clip(s.X,x+r,x+w-r); cy=np.clip(s.Y,y+r,y+h-r)
        return m&(((s.X-cx)**2+(s.Y-cy)**2)<=r*r)
    def E(s,cx,cy,rx,ry): return ((s.X-cx)/rx)**2+((s.Y-cy)/ry)**2<=1
    def L(s,x0,y0,x1,y1,wd):
        dx,dy=x1-x0,y1-y0; t=np.clip(((s.X-x0)*dx+(s.Y-y0)*dy)/max(1e-9,dx*dx+dy*dy),0,1)
        return (s.X-(x0+t*dx))**2+(s.Y-(y0+t*dy))**2<=(wd/2)**2
    def POLY(s,pts):
        m=np.zeros(s.X.shape,bool); n=len(pts)
        for i in range(n):
            (x1,y1),(x2,y2)=pts[i],pts[(i+1)%n]
            c=((y1>s.Y)!=(y2>s.Y))&(s.X<(x2-x1)*(s.Y-y1)/((y2-y1)+1e-12)+x1); m^=c
        return m
    # fields
    def nz(s,scale=2.0,seed=None,sy=None):
        r=np.random.RandomState(seed if seed is not None else RS.randint(1<<30))
        sx=scale; sy=scale if sy is None else sy
        gw=int(s.w/sx)+3; gh=int(s.h/sy)+3; g=r.uniform(-1,1,(gh,gw))
        u=(s.X-s.x0)/sx; v=(s.Y-s.y0)/sy; i=np.floor(u).astype(int); j=np.floor(v).astype(int); fu=u-i; fv=v-j
        fu=fu*fu*(3-2*fu); fv=fv*fv*(3-2*fv)
        return (g[j,i]*(1-fu)*(1-fv)+g[j,i+1]*fu*(1-fv)+g[j+1,i]*(1-fu)*fv+g[j+1,i+1]*fu*fv)
    def vt(s,y0,y1): return np.clip((s.Y-y0)/max(1e-9,y1-y0),0,1)
    def ht(s,x0,x1): return np.clip((s.X-x0)/max(1e-9,x1-x0),0,1)
    # paint: m a mask (bool or 0..1), c a colour (3,) or a field (H,W,3), a the opacity
    def paint(s,m,c,a=1.0):
        k=(m.astype(float)*a)[...,None]; c=np.asarray(c,float)
        if c.ndim==1: c=np.broadcast_to(c,s.P.shape)
        s.P=c*k+s.P*(1-k); s.A=k[...,0]+s.A*(1-k[...,0])
    def shade(s,m,f,a=1.0):
        """darken (f<1) or lighten (f>1) what is painted under m"""
        k=(m.astype(float)*a)[...,None]; s.P=s.P*(1-k)+s.P*f*k
    def grad(s,c0,c1,t): t=t[...,None]; return col(c0)*(1-t)+col(c1)*t
    def wood(s,base,along='x',amp=0.10,freq=0.9,seed=None):
        # grain: streaks along the board (noise stretched along it), a slow wave across it
        if along=='x': n=s.nz(9.0,seed,1.2); n2=s.nz(5.0,None,0.6); q=s.Y
        else: n=s.nz(1.2,seed,9.0); n2=s.nz(0.6,None,5.0); q=s.X
        g=np.sin((q*freq+n*1.6)*np.pi)
        return col(base)[None,None,:]*(1+amp*g[...,None]+0.05*n2[...,None])
    def tex(s,base,amp=0.06,scale=1.0,sy=None):
        return col(base)[None,None,:]*(1+amp*s.nz(scale,None,sy)[...,None])
    def down(s):
        h,w=s.h,s.w
        P=s.P.reshape(h,S,w,S,3).mean((1,3)); A=s.A.reshape(h,S,w,S).mean((1,3))
        return P,A
def compose(img,o,shadow=0.5,sdy=2,sblur=2,rim=0.0):
    """o on the room: a soft shadow below it, then the thing (premultiplied, 1x)"""
    P,A=o.down(); x0,y0,w,h=o.x0,o.y0,o.w,o.h
    if shadow:
        pad=sblur+sdy+2
        sh=np.zeros((h+2*pad,w+2*pad)); sh[pad+sdy:pad+sdy+h,pad:pad+w]=A
        for _ in range(sblur):
            t=sh.copy(); sh[1:-1,1:-1]=(t[:-2,1:-1]+t[2:,1:-1]+t[1:-1,:-2]+t[1:-1,2:]+t[1:-1,1:-1]*2)/6
        Y0,X0=y0-pad,x0-pad
        ys=slice(max(0,Y0),min(H,Y0+sh.shape[0])); xs=slice(max(0,X0),min(W,X0+sh.shape[1]))
        sub=sh[ys.start-Y0:ys.stop-Y0, xs.start-X0:xs.stop-X0]
        img[ys,xs]*=(1-shadow*np.clip(sub,0,1))[...,None]
    if rim:
        r=np.zeros_like(A); r[1:]=np.maximum(r[1:],A[:-1]); r[:-1]=np.maximum(r[:-1],A[1:]); r[:,1:]=np.maximum(r[:,1:],A[:,:-1]); r[:,:-1]=np.maximum(r[:,:-1],A[:,1:])
        r=np.clip(r-A,0,1)*rim
        img[y0:y0+h,x0:x0+w]*=(1-0.55*r)[...,None]
    img[y0:y0+h,x0:x0+w]=img[y0:y0+h,x0:x0+w]*(1-A[...,None])+P
    return A


# ======== furniture parts
# shared furniture parts, in the cabin's way: wood a dusty tan, fronts darker, a lit front edge
WOOD_T=mix('pv14','pv52',0.45); WOOD_F=mix('pv29','pv32',0.4); WOOD_D='pv36'
def box(o,x,y,w,d,h,top=None,front=None,grain='x',lit=0.5,edge=True):
    top=WOOD_T if top is None else col(top); front=WOOD_F if front is None else col(front)
    o.paint(o.R(x,y,w,d),o.wood(top,grain,0.06,0.8)*(0.93+0.07*o.vt(y,y+d))[...,None])
    o.paint(o.R(x,y+d,w,h),o.wood(front,'x',0.045,0.7)*(1-0.28*o.vt(y+d,y+d+h))[...,None])
    if edge: o.paint(o.R(x,y+d-0.6,w,1.0),C('pv12'),lit*0.9)
    o.paint(o.R(x,y,1,d+h),C('pv12'),0.12); o.paint(o.R(x+w-1,y,1,d+h),C('pv9'),0.35)
def panel(o,x,y,w,h,base=None):
    base=WOOD_F if base is None else col(base)
    o.paint(o.R(x,y,w,h),base*0.78); o.paint(o.R(x+1,y+1,w-2,h-2),o.wood(base,'x',0.04,0.6)*(1-0.12*o.vt(y,y+h))[...,None])
    o.paint(o.R(x,y,w,0.8),C('pv36'),0.7); o.paint(o.R(x+1,y+h-1.2,w-2,0.8),C('pv12'),0.25)
def knob(o,x,y,c='pv18'):
    o.paint(o.E(x,y,1.1,1.1),C(c)); o.paint(o.E(x-0.3,y-0.3,0.45,0.45),C('pv12'),0.8)
def legs(o,xs,y,h,w=2.2,c='pv32'):
    for x in xs: o.paint(o.R(x,y,w,h),o.grad(c,'pv42',o.vt(y,y+h)))


# ======== the shell, from the cabin
rsf=np.random.RandomState(11)
img=np.zeros((H,W,3)); img[:]=C('pv20')
# the wall: cabin columns 316..334, rows 0..80 (frame, plaster, rail), mirrored alternately
tile=CABIN[0:81,316:334]
x=0
while x<W:
    tt=tile if (x//18)%2==0 else tile[:,::-1]; n=min(18,W-x); img[0:81,x:x+n]=tt[:,:n]; x+=n
# the floor: strips of the cabin's bare floor
FP=[CABIN[104:124,20:420],CABIN[294:316,20:420]]
y=81
while y<322:
    src=FP[rsf.randint(2)]; src=src if rsf.rand()<0.5 else src[:,::-1]
    n=min(322-y,rsf.randint(7,13)); r0=rsf.randint(0,src.shape[0]-n); x0=rsf.randint(0,400-1-(W-40)//2)
    row=np.hstack([src[r0:r0+n],src[r0:r0+n,::-1]])
    img[y:y+n,0:W]=row[:,x0:x0+W] if row.shape[1]>=x0+W else row[:,:W]; y+=n
# the floor's first rows: the cabin's shadow under the rail (its rows 79..86 at x 320)
img[79:87,:]=CABIN[79:87,320:321]*0.5+img[79:87,:]*0.5
# the bottom strip with the door gap and its mat, the side frames and corners: the cabin's own
img[318:352,:]=CABIN[318:352,:]
img[:,0:18]=CABIN[200:201,0:18]; img[:,W-18:W]=CABIN[200:201,W-18:W]
img[0:90,0:18]=CABIN[0:90,0:18]; img[0:90,W-18:W]=CABIN[0:90,W-18:W]
img[318:352,0:18]=CABIN[318:352,0:18]; img[318:352,W-18:W]=CABIN[318:352,W-18:W]



# ======== the back wall
INFO={}
# ===== windows: the cabin's pane and curtains, a frame and sill in the cabin's colours
PANE=CABIN[26:56,92:127]; CURT=CABIN[19:45,82:92]
def window(x,y,mirror,name):
    o=Obj(x-4,y-10,62,48); pw,ph=35,30
    o.paint(o.R(x+8.5,y-2,pw+5,ph+4),C('pv63')); o.paint(o.R(x+9.5,y-1,pw+3,ph+2),o.wood('pv42','x',0.05))
    compose(img,o,shadow=0.3,sdy=1,sblur=1)
    pane=PANE[:,::-1] if mirror else PANE
    img[y:y+ph,x+11:x+11+pw]=pane
    o=Obj(x-4,y-10,62,48)
    o.paint(o.R(x+11+pw/2-0.7,y,1.6,ph),o.grad('pv32','pv42',o.ht(x+11+pw/2-0.7,x+11+pw/2+0.9)))
    o.paint(o.R(x+11,y+ph/2-1.5,pw,1.4),C('pv42'))
    o.paint(o.R(x+7,y+ph,pw+8,3.2),o.wood(WOOD_T,'x',0.05)); o.paint(o.R(x+7,y+ph,pw+8,0.8),C('pv12'),0.6); o.paint(o.R(x+7,y+ph+3.2,pw+8,1),C('pv36'),0.8)
    compose(img,o,shadow=0.4,sdy=1,sblur=1)
    for cx,src in ((x,CURT),(x+11+pw-1,CURT[:,::-1])):
        c=np.vstack([src,np.repeat(src[-1:],12,0)])[:ph+8]
        img[y-6:y-6+c.shape[0],cx:cx+10]=c
    o=Obj(x-4,y-10,62,6); o.paint(o.R(x-2,y-8,pw+26,1.4),o.grad('pv52','pv36',o.vt(y-8,y-6.6)))
    o.paint(o.E(x-2,y-7.3,1.4,1.4),C('pv18')); o.paint(o.E(x+pw+24,y-7.3,1.4,1.4),C('pv18'))
    compose(img,o,shadow=0.3,sdy=1,sblur=1)
    INFO[name]=[x+11,y,pw,ph]
window(86,28,False,'glassA'); window(280,28,True,'glassB')
# ===== the rod rack (c0-1)
o=Obj(20,18,66,74)
o.paint(o.RR(23,29,60,4,1),o.wood(WOOD_T,'x',0.06)); o.paint(o.R(23,29,60,0.8),C('pv12'),0.6); o.paint(o.R(23,32.4,60,0.8),C('pv36'))
for k in (25,80): o.paint(o.E(k,31,1.2,1.2),C('pv49'))
RODS=[('pv37','pv63'),('pv23','pv57'),('pv48','pv24'),('pv11','pv25'),('pv39','pv57'),('pv37','pv63'),('pv13','pv25')]
for n,(c1,c2) in enumerate(RODS):
    rx=28.5+n*7.9; top=22+(n%3)*2.5
    o.paint(o.L(rx+0.6,top,rx,74,1.15),o.grad(c1,c2,o.ht(rx-0.5,rx+1.2)))
    o.paint(o.L(rx+0.9,top,rx+0.4,58,0.4),C('pv49'),0.5)                          # the glint
    for gy in (36,45,52): o.paint(o.E(rx+0.3,gy,1.0,0.5),C('pv56'),0.9)             # the guides
    o.paint(o.RR(rx-1.2,30.6,3.6,2.6,0.6),C('pv16'))                                # its peg
    o.paint(o.RR(rx-0.9,61,2.4,12,1.0),o.grad('pv12','pv3',o.ht(rx-0.9,rx+1.5)))   # the cork grip
    for gy in (63,66,69): o.paint(o.R(rx-0.9,gy,2.4,0.5),C('pv58'),0.6)
    o.paint(o.RR(rx-0.9,58.5,2.4,1.6,0.4),C('pv37'))                                # the reel seat
    o.paint(o.E(rx-2.6,59.5,2.2,2.0),o.grad('pv49','pv11',o.vt(57.5,61.5))); o.paint(o.E(rx-3.0,59,0.9,0.7),C('pv12'),0.7)   # the reel
    o.paint(o.R(rx-2.6,61.2,0.8,1.6),C('pv37'))
box(o,22,73,62,5,11)
for n in range(7): o.paint(o.E(28.8+n*7.9,75.4,1.6,1.0),C('pv9'),0.9)
o.paint(o.R(22,88.2,62,0.8),C('pv9'),0.4)
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.7)
# ===== the gear bench under window A, a tackle box, a coil of rope, a tin, the lava lamp
o=Obj(80,30,72,62)
box(o,84,62,64,8,18)
panel(o,87,71.5,28,14); panel(o,117,71.5,28,14); knob(o,113,78.5); knob(o,119.5,78.5)
o.paint(o.R(84,87.2,64,1),C('pv9'),0.5)
# tackle box (teal, a handle and latches)
o.paint(o.RR(89,54,15,6,1),o.grad('pv13','pv11',o.vt(54,60))); o.paint(o.R(89,54,15,1),C('pv12'),0.35)
o.paint(o.R(89,58.6,15,1.8),C('pv31')); o.paint(o.R(92,59,1.4,1.2),C('pv49')); o.paint(o.R(99.5,59,1.4,1.2),C('pv49'))
o.paint(o.L(94,53.2,99,53.2,1.0),C('pv49')); o.paint(o.L(94,53.2,94,54.5,0.8),C('pv49')); o.paint(o.L(99,53.2,99,54.5,0.8),C('pv49'))
# rope coil
for r,c in ((3.6,'pv3'),(2.6,'pv17'),(1.6,'pv3')): o.paint(o.E(110,59.4,r,r*0.62),C(c))
o.paint(o.E(110,59.4,0.8,0.5),C('pv42'))
# a tin of hooks
o.paint(o.RR(116,56.5,6,5.5,0.8),o.grad('pv49','pv37',o.ht(116,122))); o.paint(o.E(119,56.6,3,0.9),C('pv56')); o.paint(o.R(116.5,58.5,5,1.4),C('pv6'),0.8)
# the lava lamp: a metal base and cap, a tapered glass, wax
o.paint(o.POLY([(129,61.5),(141,61.5),(138.5,53),(131.5,53)]),o.grad('pv56','pv37',o.ht(129,141)))
o.paint(o.R(129,61,12,1.2),C('pv37'))
glass=o.POLY([(131.7,53.5),(138.3,53.5),(139.6,46),(137.6,39.5),(132.4,39.5),(130.4,46)])
o.paint(glass,o.grad(mix('pv62','pv40',0.3),'pv62',o.vt(39,54)))
o.paint(glass&o.E(135,52,4,3),C('pv52'),0.9)
o.paint(glass&o.R(131,39,2.2,15),C('pv6'),0.25)
o.paint(o.POLY([(132.4,39.8),(137.6,39.8),(136.4,36),(133.6,36)]),o.grad('pv56','pv37',o.ht(132,138)))
o.paint(o.E(135,36,1.4,0.6),C('pv49'))
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.7)
INFO['lava']=[131,39,11,15]
# ===== the lure wall: a pegboard in a frame, lures of every kind, a price card; a glass case under it
o=Obj(148,18,68,74)
o.paint(o.R(151.5,21.5,61,38),o.wood('pv42','x',0.05)); o.paint(o.R(151.5,21.5,61,0.8),C('pv52'),0.6)
peg=o.R(153.5,23.5,57,34); o.paint(peg,o.tex(mix('pv8','pv3',0.25),0.05,2.0)*(1-0.12*o.vt(23,58))[...,None])
for yy in np.arange(25.5,57,3.0):
    for xx in np.arange(155.5,210,3.0): o.paint(o.E(xx,yy,0.45,0.45),C('pv22'),0.9)
def crank(x,y,c1,c2):
    o.paint(o.L(x+1,y-2,x+1,y,0.5),C('pv49'))
    body=o.E(x+3,y+1.6,3.4,1.5); o.paint(body,o.grad(c1,c2,o.vt(y,y+3.2))); o.paint(o.E(x+2.2,y+0.9,1.4,0.4),C('pv12'),0.7)
    o.paint(o.E(x+0.6,y+1.4,0.6,0.6),C('pv9')); o.paint(o.POLY([(x+6.2,y+0.6),(x+7.8,y+0.2),(x+7.8,y+3),(x+6.2,y+2.4)]),C(c2))
    for hx in (x+2,x+4.6): o.paint(o.L(hx,y+3,hx,y+4.6,0.5),C('pv56')); o.paint(o.E(hx,y+4.8,0.8,0.5)&(o.Y>y+4.8),C('pv56'))
def spoon(x,y,c):
    o.paint(o.L(x+1.5,y-2,x+1.5,y,0.5),C('pv49'))
    o.paint(o.E(x+1.5,y+3,1.6,3),o.grad(mix(c,'pv12',0.4),c,o.ht(x,x+3))); o.paint(o.E(x+1,y+2,0.5,1.2),C('pv12'),0.8)
    o.paint(o.L(x+1.5,y+6,x+1.5,y+7.5,0.5),C('pv56'))
def worm(x,y,c):
    o.paint(o.L(x+1,y-2,x+1,y,0.5),C('pv49'))
    for k in range(5): o.paint(o.E(x+1+math.sin(k*1.2)*0.9,y+k*1.4,0.9,0.9),C(c))
def jig(x,y,c):
    o.paint(o.L(x+1.5,y-2,x+1.5,y,0.5),C('pv49'))
    o.paint(o.E(x+1.5,y+1,1.3,1.3),C('pv56')); o.paint(o.E(x+1.2,y+0.7,0.4,0.4),C('pv12'))
    for k in range(5): o.paint(o.L(x+1.5,y+2,x-0.5+k,y+6,0.55),C(c))
items=[(crank,('pv6','pv40')),(spoon,('pv56',)),(crank,('pv12','pv3')),(worm,('pv7',)),(crank,('pv10','pv44')),
       (jig,('pv13',)),(spoon,('pv18',)),(crank,('pv13','pv31')),(worm,('pv6',)),(crank,('pv18','pv29')),
       (spoon,('pv12',)),(jig,('pv47',)),(crank,('pv7','pv34')),(worm,('pv10',)),(crank,('pv47','pv40'))]
for n,(f,a) in enumerate(items):
    f(156+(n%5)*11, 26+(n//5)*10.5, *a)
o.paint(o.RR(201,47,8,7,0.6),C('pv12')); o.paint(o.R(202,49,6,0.7),C('pv3')); o.paint(o.R(202,51,4,0.7),C('pv3'))   # a price card
compose(img,o,shadow=0.4,sdy=1,sblur=1)
o=Obj(146,56,72,36)
box(o,150,61,64,9,17)
glass=o.R(151.5,62,61,6.6); o.paint(glass,o.grad('pv31','pv25',o.vt(62,69)))
for n in range(8):
    c=['pv6','pv12','pv13','pv7','pv18','pv10','pv47','pv56'][n]; lx=154+n*7.3; ly=63.5+(n%2)*1.8
    o.paint(o.E(lx+2,ly+1,2.4,1.0),C(c)); o.paint(o.E(lx+1.4,ly+0.6,0.8,0.3),C('pv12'),0.7)
o.paint(o.POLY([(156,62),(161,62),(156,68.6),(151.5,68.6)]),C('pv12'),0.13); o.paint(o.POLY([(178,62),(180,62),(174,68.6),(172,68.6)]),C('pv12'),0.1)
o.paint(o.R(150,61,64,1),C('pv49'),0.9); o.paint(o.R(150,68.6,64,0.8),C('pv12'),0.6)
panel(o,153,72,28,13); panel(o,183,72,28,13); knob(o,179,78.5,'pv49'); knob(o,185,78.5,'pv49')
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.7)
# ===== the plaque: a bass on an oval board
o=Obj(212,22,34,20)
o.paint(o.E(229,32.5,14,7.5),o.wood('pv32','x',0.05)); o.paint(o.E(229,32,12.6,6.3),o.wood(WOOD_T,'x',0.06)); o.paint(o.E(227,29,8,2),C('pv12'),0.18)
fish=o.E(227,32.2,8.5,3.0)
o.paint(fish,o.grad('pv44','pv12',o.vt(29.5,35.2))); o.paint(fish&(o.Y<31.2),C('pv23'),0.8)
o.paint(o.L(220,32.3,234,32.3,0.5),C('pv53'),0.7)
o.paint(o.POLY([(235,32),(239.5,28.6),(238.6,32.2),(239.5,35.8)]),C('pv44'))
o.paint(o.POLY([(225,29.4),(229,27.6),(231,29.6)]),C('pv53'))
o.paint(o.E(220.3,31.6,0.8,0.8),C('pv9')); o.paint(o.L(218.7,33,221.5,33.3,0.5),C('pv42'))
compose(img,o,shadow=0.5,sdy=1,sblur=1,rim=0.5)
# ===== the clock
o=Obj(248,19,26,26)
o.paint(o.E(261,32,11,11),o.grad('pv52','pv32',o.vt(21,43))); o.paint(o.E(261,32,9.6,9.6),C('pv36'))
o.paint(o.E(261,32,9,9),o.grad('pv12',mix('pv12','pv41',0.5),o.vt(23,41)))
for a in range(12):
    r0=7.0 if a%3 else 5.8
    o.paint(o.L(261+r0*math.sin(a*math.pi/6),32-r0*math.cos(a*math.pi/6),261+8.4*math.sin(a*math.pi/6),32-8.4*math.cos(a*math.pi/6),1.0 if a%3 else 1.3),C('pv42'))
o.paint(o.E(258,28,4,2),C('pv12'),0.25)
compose(img,o,shadow=0.5,sdy=1,sblur=1,rim=0.5)
INFO['clock']=[261,32]
# ===== the guitar on its stand
o=Obj(248,44,26,48)
o.paint(o.L(252,88,260,78,1.0),C('pv36')); o.paint(o.L(268,88,260,78,1.0),C('pv36')); o.paint(o.L(260,78,260,66,1.0),C('pv36'))
o.paint(o.RR(258.2,47,4,6,1),o.grad('pv32','pv42',o.ht(258,262)))
for k in range(3): o.paint(o.E(257.6,48.5+k*1.7,0.7,0.6),C('pv56')); o.paint(o.E(262.8,48.5+k*1.7,0.7,0.6),C('pv56'))
o.paint(o.R(259,53,2.4,16),o.grad('pv42','pv36',o.ht(259,261.4)))
for k in range(6): o.paint(o.R(259,55+k*2.2,2.4,0.4),C('pv56'),0.8)
body=o.E(260.2,71.5,6.3,5.6)|o.E(260.2,81.5,8.3,6.6)|o.R(255.5,72,9.4,10)
o.paint(body,o.wood(mix('pv52','pv18',0.4),'x',0.06)*(1.05-0.25*o.ht(252,268))[...,None])
o.paint(body&~(o.E(260.2,71.5,5.4,4.7)|o.E(260.2,81.5,7.4,5.7)|o.R(256.4,72,7.6,10)),C('pv42'))
o.paint(o.E(260.2,75.2,2.2,2.2),C('pv9')); o.paint(o.E(260.2,75.2,2.9,2.9)&~o.E(260.2,75.2,2.2,2.2),C('pv3'),0.8)
o.paint(o.RR(257,82,6.4,1.6,0.5),C('pv42'))
for k in range(4): o.paint(o.L(259.4+k*0.55,53,259.4+k*0.55,82.6,0.22),C('pv12'),0.55)
o.paint(o.E(257,79,2,4),C('pv12'),0.15)
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.6)
# ===== the radio table under window B: a wooden radio, a plant, magazines
o=Obj(278,42,60,50)
box(o,282,64,52,6,4)
legs(o,[284,329.8],74,14); o.paint(o.R(284,82,48,1.2),C('pv42'),0.7)
r=o.RR(289,47,30,15,3.5)
o.paint(r,o.wood(mix('pv32','pv52',0.35),'x',0.06)*(1.05-0.2*o.vt(47,62))[...,None]); o.paint(o.RR(289,47,30,3,2),C('pv12'),0.18)
o.paint(o.RR(291.5,51,12,9,1),o.tex('pv3',0.12,0.5)); 
for k in range(6): o.paint(o.R(292,52+k*1.4,11,0.5),C('pv58'),0.8)
o.paint(o.RR(305,50.5,11,5,0.8),o.grad('pv12','pv41',o.vt(50,56)))
for k in range(5): o.paint(o.R(306.5+k*2,51.4,0.4,1.2),C('pv58'))
o.paint(o.R(309.3,50.8,0.7,4.4),C('pv6'))
for kx in (307.5,313.5): o.paint(o.E(kx,58.3,1.7,1.7),C('pv36')); o.paint(o.E(kx-0.4,57.9,0.6,0.6),C('pv56'))
o.paint(o.L(316,47,321,38,0.5),C('pv49'))
o.paint(o.R(322,61,10,1.5),C('pv6'),0.9); o.paint(o.R(322.5,59.5,9,1.5),C('pv13'),0.9); o.paint(o.R(322,58.2,10,1.3),C('pv12'),0.9)
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.7)
INFO['dial']=[305,50,11,5]
# ===== the stock shelves behind the counter, the string of lights
o=Obj(340,20,130,72)
o.paint(o.R(343,23,124,65),o.wood('pv42','x',0.05)); o.paint(o.R(345,25,120,61),o.wood(mix('pv16','pv42',0.4),'y',0.05)*(0.85+0.15*o.vt(25,86))[...,None])
o.paint(o.R(404.5,23,2.5,65),o.wood(WOOD_T,'y',0.05)); o.paint(o.R(343,23,2,65),o.wood(WOOD_T,'y',0.05)); o.paint(o.R(465,23,2,65),o.wood(WOOD_F,'y',0.05))
o.paint(o.R(343,23,124,2),o.wood(WOOD_T,'x',0.05))
def jar(x,y,cin,cl='pv12'):
    o.paint(o.RR(x,y-9,6,9,1),o.grad('pv3','pv58',o.ht(x,x+6))); o.paint(o.R(x+0.8,y-6,4.4,5.2),o.tex(cin,0.2,0.5))
    o.paint(o.RR(x-0.3,y-10.4,6.6,2,0.6),C('pv49') if cl=='m' else C(cl)); o.paint(o.R(x+1,y-8,0.7,6),C('pv12'),0.55)
def can(x,y,c,lab='pv12'):
    o.paint(o.R(x,y-7,5,7),o.grad(mix(c,'pv12',0.15),mix(c,'pv9',0.35),o.ht(x,x+5))); o.paint(o.E(x+2.5,y-7,2.5,0.7),C('pv56'))
    o.paint(o.R(x,y-5,5,2.2),C(lab),0.75)
def bx(x,y,w,h,c,mark='pv6'):
    o.paint(o.R(x,y-h,w,h),o.grad(mix(c,'pv12',0.12),mix(c,'pv9',0.3),o.ht(x,x+w))); o.paint(o.R(x,y-h,w,0.8),C('pv12'),0.35)
    o.paint(o.R(x+1.2,y-h+2,w-2.4,min(2.5,h-3)),C(mark),0.8)
def spool(x,y,c):
    o.paint(o.RR(x,y-6,4.5,6,0.6),C('pv37')); o.paint(o.R(x+0.6,y-5,3.3,4),o.tex(c,0.18,0.4)); o.paint(o.R(x+0.9,y-5,0.6,4),C('pv12'),0.5)
def bobbers(x,y):
    o.paint(o.RR(x,y-9,8,9,1.5),C('pv3'),0.55)
    for k in range(5): bxx=x+1.6+(k%3)*2.4; byy=y-2.5-(k//3)*3; o.paint(o.E(bxx,byy,1.2,1.2),C('pv6')); o.paint(o.E(bxx,byy,1.2,1.2)&(o.Y>byy),C('pv12'))
    o.paint(o.RR(x-0.3,y-10.2,8.6,1.8,0.6),C('pv49'))
for sy in (40,56,72):
    o.paint(o.R(345,sy,120,2.6),o.wood(WOOD_T,'x',0.05)); o.paint(o.R(345,sy,120,0.7),C('pv12'),0.55); o.paint(o.R(345,sy+2.6,120,1.2),C('pv9'),0.45)
x=348
for f in [lambda x:jar(x,40,'pv44'),lambda x:jar(x,40,'pv62','pv6'),lambda x:jar(x,40,'pv10'),lambda x:can(x,40,'pv6'),lambda x:can(x,40,'pv6'),lambda x:can(x,40,'pv13'),lambda x:bobbers(x,40),lambda x:jar(x,40,'pv44')]:
    f(x); x+=7 if x<395 else 0
x=409
for c,mk,w in (('pv13','pv12',8),('pv40','pv12',9),('pv12','pv6',8),('pv7','pv12',8),('pv13','pv6',9),('pv41','pv13',8)): bx(x,40,w,7+(x%4),c,mk); x+=w+1
x=348
for c in ('pv12','pv12','pv14','pv12'): bx(x,56,12,10,c,'pv6'); o.paint(o.R(x+2,48.5,8,1),C('pv44'),0.8); x+=13.3
x=409
for c in ('pv6','pv13','pv10','pv6','pv40','pv13','pv6','pv44'): spool(x,56,c); x+=7
x=348
for c,mk in (('pv31','pv13'),('pv13','pv12'),('pv31','pv6'),('pv13','pv12'),('pv31','pv13'),('pv13','pv6'),('pv31','pv12')): bx(x,72,7,11,c,mk); x+=8
x=409
for c in ('pv62','pv44','pv10','pv62','pv44','pv10'): jar(x,72,c,'m'); x+=9.2
o.paint(o.R(345,74,120,12),o.wood(WOOD_F,'x',0.05)*(1-0.2*o.vt(74,86))[...,None])
for k in range(4): panel(o,346.5+k*29.8,75.2,28,10); knob(o,346.5+k*29.8+(25 if k%2==0 else 3),80,'pv49')
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.7)
bulbs=[]
o=Obj(338,16,134,16)
pts=[(341,22),(404,22.5),(469,22)]
for (x0,y0),(x1,y1) in zip(pts[:-1],pts[1:]):
    prev=None
    for k in range(41):
        u=k/40; px=x0+(x1-x0)*u; py=y0+(y1-y0)*u+4.5*4*u*(1-u)
        if prev: o.paint(o.L(prev[0],prev[1],px,py,0.6),C('pv9'))
        prev=(px,py)
    for k in range(1,6):
        u=k/6; bxp=x0+(x1-x0)*u; byp=y0+(y1-y0)*u+4.5*4*u*(1-u)+1.6
        o.paint(o.R(bxp-0.5,byp-1.6,1,1),C('pv36')); o.paint(o.E(bxp,byp+0.4,1.1,1.4),o.grad('pv12','pv18',o.vt(byp-1,byp+1.8)))
        bulbs.append([int(round(bxp)),int(round(byp))])
compose(img,o,shadow=0,rim=0)
INFO['bulbs']=bulbs
# ===== the drinks cooler (from the test)
# ---- the drinks cooler (vintage, red, a glass door)
o=Obj(468,20,44,70)
body=o.RR(470,24,40,64,3)
o.paint(body,o.grad('pv40','pv62',o.vt(24,88))*(1+0.05*o.nz(2)[...,None]))
o.paint(o.RR(470,24,40,6,3),o.grad('pv6','pv40',o.vt(24,30)))                   # the top, lit
o.paint(o.R(470,24,1.5,64)&body,C('pv6'),0.6)                                     # the lit edge
o.paint(o.R(508.5,24,1.5,64)&body,C('pv43'),0.8)                                  # the dark edge
o.paint(o.RR(474,26,32,4,1),C('pv12')); o.paint(o.RR(475,26.8,30,2.4,1),C('pv41'),0.5)   # the sign band
for k in range(6): o.paint(o.R(477+k*4.6,27,2.4,2),C('pv6'),0.8)
o.paint(o.RR(473,31,34,52,1.5),o.grad('pv49','pv37',o.vt(31,83)))                  # the chrome frame
glass=o.R(475,33,30,48)
o.paint(glass,o.grad('pv31','pv25',o.vt(33,81)))
o.paint(o.R(475,33,30,3),C('pv12'),0.35)                                          # the light inside, at the top
for sy in (45,58,71,81):
    o.paint(o.R(475,sy,30,0.8),C('pv49'),0.9)
    if sy==81: break
    for k in range(7):
        bx=476.5+k*4.1; c=['pv6','pv13','pv12','pv10','pv47','pv41','pv13'][(k+sy)%7]
        b=o.RR(bx,sy-9,2.8,9,1.0)|o.R(bx+0.9,sy-11,1.0,2.5)
        o.paint(b,o.grad(mix(c,'pv12',0.3),mix(c,'pv9',0.4),o.ht(bx,bx+2.8)))
        o.paint(o.R(bx,sy-6,2.8,2.5),C('pv12'),0.55)                                # the label
        o.paint(o.R(bx+0.3,sy-8.5,0.6,6),C('pv12'),0.5)                            # the glint
o.paint(o.POLY([(477,33),(483,33),(475,45),(475,39)]),C('pv12'),0.12)              # light across the glass
o.paint(o.POLY([(490,33),(493,33),(479,81),(476,81)]),C('pv12'),0.08)
o.paint(o.RR(503,44,2,24,1),o.grad('pv56','pv37',o.ht(503,505)))                   # the handle
o.paint(o.R(472,84,36,3),C('pv24')); 
for k in range(8): o.paint(o.R(474+k*4.2,84.8,2.4,1.2),C('pv9'))                   # the vent
compose(img,o,shadow=0.55,sdy=2,sblur=2,rim=0.8)

np.save('back2.npy',img); json.dump(INFO,open('info2.json','w'))
save(LUT[nearest(img[10:96,:])],'back2.png',3)


# ======== the floor
RS.seed(9)
PROPS={}
def put(o,name=None,foot=None,**k):
    A=compose(img,o,**k)
    if name:
        m=np.zeros((H,W),bool); m[o.y0:o.y0+o.h,o.x0:o.x0+o.w]=A>0.35
        PROPS[name]=(PROPS[name][0]|m,foot) if name in PROPS else (m,foot)
BG=['pv30','pv5','pv0','pv15','pv61','pv45','pv50','pv33','pv1','pv21','pv35']
def biggest(m):
    lab=np.zeros(m.shape,int); best=None; n=0
    for y in range(m.shape[0]):
        for x in range(m.shape[1]):
            if m[y,x] and not lab[y,x]:
                n+=1; st=[(y,x)]; lab[y,x]=n; cnt=0
                while st:
                    a,b=st.pop(); cnt+=1
                    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        p,q=a+dy,b+dx
                        if 0<=p<m.shape[0] and 0<=q<m.shape[1] and m[p,q] and not lab[p,q]: lab[p,q]=n; st.append((p,q))
                if best is None or cnt>best[1]: best=(n,cnt)
    return lab==best[0]
def dil(m):
    o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; return o
def cut(y0,y1,x0,x1):
    idx=CI[y0:y1,x0:x1]; bg=np.isin(idx,[KEYS.index(k) for k in BG]); seen=np.zeros_like(bg)
    seen[0,:]=bg[0,:]; seen[-1,:]=bg[-1,:]; seen[:,0]|=bg[:,0]; seen[:,-1]|=bg[:,-1]
    while True:
        n=dil(seen)&bg
        if (n==seen).all(): break
        seen=n
    return CABIN[y0:y1,x0:x1].copy(), biggest(~seen)
def plant(y0,y1,x0,x1,at_x,foot_y,name=None,foot=None):
    c,m=cut(y0,y1,x0,x1); h,w=m.shape; y=foot_y-h
    # its shadow, soft, then the plant
    sh=np.zeros((H,W)); sh[y+2:y+2+h,at_x:at_x+w]=m
    for _ in range(2): t=sh.copy(); sh[1:-1,1:-1]=(t[:-2,1:-1]+t[2:,1:-1]+t[1:-1,:-2]+t[1:-1,2:]+2*t[1:-1,1:-1])/6
    img[:]*=(1-0.45*sh)[...,None]
    sub=img[y:y+h,at_x:at_x+w]; sub[m]=c[m]
    if name:
        mm=np.zeros((H,W),bool); mm[y:y+h,at_x:at_x+w]=dil(m); PROPS[name]=(mm,foot)
def mat(x,y,w,h,c='pv22'):
    o=Obj(x-1,y-1,w+2,h+2); o.paint(o.RR(x,y,w,h,1),o.tex(mix(c,'pv8',0.3),0.06,4.0,0.5)*(1+0.035*np.sin(o.X*np.pi*1.5)*np.sin(o.Y*np.pi*1.5))[...,None]); o.paint(o.RR(x,y,w,h,1)&~o.RR(x+1,y+1,w-2,h-2,1),C('pv8'),0.6); o.paint(o.RR(x+1.5,y+1.5,w-3,h-3,1)&~o.RR(x+2.5,y+2.5,w-5,h-5,1),C('pv33'),0.35)
    compose(img,o,shadow=0.25,sdy=0,sblur=1)
# ---- mats, the rug
mat(337,148,134,26); mat(362,234,114,54); mat(239,305,42,12,'pv33')
o=Obj(146,150,102,92); cx,cy=196,195
ang=np.arctan2(o.Y-cy,(o.X-cx)*0.88); rr=np.sqrt(((o.X-cx)/46)**2+((o.Y-cy)/40)**2)
RING=['pv38','pv58','pv51','pv3','pv53','pv14','pv55','pv41','pv53','pv58','pv38','pv14','pv3']
k=np.clip((rr*13).astype(int),0,12)
base=np.stack([C(RING[i]) for i in range(13)])[k]
braid=np.sin(ang*48+rr*13*np.pi*2.0)                                   # the braid's stitches
f=1+0.10*braid*np.abs(np.sin(rr*13*np.pi))
o.paint(rr<=1,base*f[...,None]*(1-0.06*o.nz(3.0)[...,None]))
o.paint((rr<=1)&(np.abs(np.sin(rr*13*np.pi))<0.18),C('pv42'),0.35)
compose(img,o,shadow=0.3,sdy=1,sblur=1)
# ---- the counter (from the test)
o=Obj(336,86,140,64)
box(o,340,104,130,18,22)
for gy in (108.5,113,117.5): o.paint(o.R(340,gy,130,0.8),C('pv29'),0.45)
for k in range(5):
    px_=342.5+k*25.3
    if k in (1,3):                                                     # a glass front: lures on a shelf behind it
        o.paint(o.R(px_,125,23,15),C('pv36')); o.paint(o.R(px_+1.2,126.2,20.6,12.6),o.grad('pv31','pv25',o.vt(126,139)))
        o.paint(o.R(px_+1.2,132.2,20.6,0.8),C('pv49'),0.8)
        for j in range(4):
            c_=['pv6','pv12','pv13','pv18','pv7','pv47','pv10','pv56'][(j+k*2)%8]
            o.paint(o.E(px_+4+j*4.6,129.6,1.8,0.8),C(c_)); o.paint(o.E(px_+4+j*4.6,135.6,1.8,0.8),C(['pv13','pv18','pv6','pv12'][j]))
        o.paint(o.POLY([(px_+3,126.2),(px_+7,126.2),(px_+2,138.8),(px_+1.2,138.8),(px_+1.2,131)]),C('pv12'),0.12)
        o.paint(o.R(px_,125,23,0.8),C('pv49'),0.9)
    else: panel(o,px_,125,23,15)
o.paint(o.R(340,141.6,130,2.4),o.grad('pv42','pv36',o.vt(141.6,144)))
# the till: a grey body, its paper roll, keys, a drawer
o.paint(o.RR(347,91,26,16,1.5),o.grad('pv49','pv37',o.vt(91,107))); o.paint(o.R(347.5,91.5,25,0.8),C('pv12'),0.3)
o.paint(o.RR(349,93,22,4.5,0.6),C('pv11')); o.paint(o.R(350,94,8,2.4),o.grad('pv13','pv11',o.vt(94,96.4))); o.paint(o.R(360,94.2,6,2),C('pv12'),0.6)
for r in range(2):
    for k in range(6): o.paint(o.RR(349.6+k*3.6,99.3+r*2.8,2.7,2.0,0.5),C('pv6') if (k==5 and r==0) else C('pv12'),0.9); o.paint(o.R(349.6+k*3.6,100.9+r*2.8,2.7,0.5),C('pv58'),0.7)
o.paint(o.R(347,105.4,26,3.2),o.grad('pv37','pv11',o.vt(105,108.6))); o.paint(o.R(357,106.4,6,1),C('pv56'))
o.paint(o.E(372,92,2,1.2),C('pv12'))
# the bell
o.paint(o.E(382,111.6,3.6,1.3),C('pv36'),0.6); o.paint(o.E(382,110,3.1,2.4)&(o.Y<111),o.grad('pv18',mix('pv29','pv36',0.5),o.ht(379,385))); o.paint(o.E(381,108.8,1.1,0.8),C('pv12'),0.85); o.paint(o.R(381.6,106.4,0.9,1.8),C('pv49'))
# the receipts book and a pencil
o.paint(o.R(390.5,106.8,16,10.5),C('pv41')); o.paint(o.R(391,106.5,15,10),C('pv12')); o.paint(o.R(398.2,106.5,0.8,10),C('pv3'),0.8)
for k in range(4): o.paint(o.R(392,108.5+k*2,5,0.5),C('pv3'),0.8); o.paint(o.R(400,108.5+k*2,4.5,0.5),C('pv3'),0.8)
o.paint(o.L(402,113,409,110,0.8),C('pv18')); o.paint(o.L(408.4,110.3,409.4,109.8,0.8),C('pv12'))
# the banker's lamp: a brass foot and stem, a green glass shade
o.paint(o.E(422,112,5,1.6),C('pv36'),0.6); o.paint(o.RR(418.5,109.4,7,2.6,1),o.grad('pv18','pv32',o.vt(109,112)))
o.paint(o.R(421.5,101,1.2,9),o.grad('pv18','pv32',o.ht(421.5,422.7)))
sh_=o.POLY([(414.5,102.2),(429.5,102.2),(427.5,97.6),(416.5,97.6)]); o.paint(sh_,o.grad(mix('pv44','pv10',0.3),'pv23',o.vt(97.5,102.3)))
o.paint(o.R(416.5,97.6,11,0.9),C('pv10'),0.8); o.paint(o.R(414.5,101.6,15,0.9),C('pv12'),0.75)
# the mug, a jar of lures, a folded paper
o.paint(o.RR(441,104.5,6,7,1),o.grad('pv12','pv41',o.ht(441,447))); o.paint(o.E(444,105,2.6,0.9),C('pv42')); o.paint(o.R(447,106,1.6,3.6)&~o.R(447,107,0.8,1.6),C('pv41'))
o.paint(o.RR(455,100.5,8,11,1.5),o.grad('pv3','pv58',o.ht(455,463)),0.9); o.paint(o.R(456,104.5,6,6),o.tex('pv6',0.3,0.5)); o.paint(o.E(458,105,1,0.6),C('pv13')); o.paint(o.E(460,108,1,0.6),C('pv10'))
o.paint(o.RR(454.6,99,8.8,2,0.7),C('pv49')); o.paint(o.R(456,102,0.7,8),C('pv12'),0.6)
o.paint(o.R(431,95,7,14),o.wood('pv36','y',0.05)); o.paint(o.R(431.4,95.4,6.2,0.8),C('pv52'),0.6)   # a postcard rack
for j,c_ in enumerate(('pv13','pv41','pv7')): o.paint(o.R(432,96.6+j*4,5,3.2),C(c_)); o.paint(o.R(432.5,97.3+j*4,4,1.2),C('pv12'),0.35)
o.paint(o.POLY([(428,114),(438,112.5),(439.5,118),(429.5,119.5)]),C('pv3')); o.paint(o.L(430,115.5,437,114.3,0.5)|o.L(430.5,117.3,437.5,116,0.5),C('pv58'),0.8)
put(o,'counter',146,shadow=0.6,sdy=3,sblur=2,rim=0.8)
INFO['desk']=[422,100]; INFO['mug']=[444,104]
# ---- the worms' cooler: cream, a red lid, handles, a sticker
o=Obj(18,98,38,48)
o.paint(o.RR(22,104,30,13,1.5),o.grad(mix('pv6','pv40',0.4),'pv40',o.vt(104,117))); o.paint(o.R(22.5,104.5,29,1),C('pv12'),0.35)
o.paint(o.RR(24,107,26,7,1),C('pv62'),0.35)
o.paint(o.RR(22,116.5,30,24,1.5),o.grad('pv12','pv41',o.vt(117,141))*(1-0.12*o.ht(22,52))[...,None])
o.paint(o.R(22,116.5,30,1),C('pv40'),0.8)
o.paint(o.RR(27,123,20,9,1),C('pv12')); o.paint(o.R(28.5,124.5,17,2.5),C('pv6')); o.paint(o.R(29,128.5,12,0.8),C('pv3')); o.paint(o.R(29,130,9,0.8),C('pv3'))
for hx in (21,51.5): o.paint(o.RR(hx,120,2,6,0.8),C('pv37'))
for j in range(3): o.paint(o.POLY([(41,112-j*1.8),(48,112-j*1.8),(47.3,115-j*1.8),(41.7,115-j*1.8)]),o.grad('pv12','pv41',o.ht(41,48))); o.paint(o.E(44.5,112-j*1.8,3.5,0.7),C('pv3'))
o.paint(o.RR(25,110.6,10,3,0.6),C('pv12'),0.9); o.paint(o.R(26,111.5,6,0.6),C('pv3'))
o.paint(o.R(22,139.5,30,1.2),C('pv58'))
put(o,'worms',146,shadow=0.55,sdy=2,sblur=2,rim=0.8)
# ---- the crickets' crate: slatted wood, a screen lid
o=Obj(18,134,38,44)
o.paint(o.R(22,140,30,10),o.wood(WOOD_T,'x',0.05)); o.paint(o.R(24,141.5,26,7),C('pv37'))
for k in np.arange(24.5,50,1.6): o.paint(o.R(k,141.5,0.5,7),C('pv49'),0.8)
for k in np.arange(142.3,148.5,1.6): o.paint(o.R(24,k,26,0.5),C('pv49'),0.8)
for (cxx,cyy) in ((29,144),(36,146),(43,143),(46,146.5)): o.paint(o.E(cxx,cyy,1.0,0.5),C('pv57'))
o.paint(o.R(22,149.4,30,0.8),C('pv12'),0.5)
for k in range(4): o.paint(o.R(22,150+k*6,30,5.2),o.wood(WOOD_F,'x',0.06)*(1-0.06*k)); o.paint(o.R(22,155.2+k*6,30,0.8),C('pv36'),0.8)
o.paint(o.RR(29,157,16,7,0.8),C('pv12')); o.paint(o.R(30.5,158.5,13,1.6),C('pv44')); o.paint(o.R(30.5,161.3,8,0.7),C('pv3'))
for k in (22.5,50.5): o.paint(o.R(k,150,1,24),C('pv36'),0.7)
put(o,'crickets',178,shadow=0.55,sdy=2,sblur=2,rim=0.8)
# ---- the minnow tank on its stand
o=Obj(17,166,40,46)
o.paint(o.R(21,172,32,5),o.grad('pv37','pv11',o.vt(172,177))); o.paint(o.R(21,172,32,1),C('pv49')); o.paint(o.R(24,173.5,26,2),C('pv12'),0.25)   # the hood
o.paint(o.R(21,177,32,23),C('pv37'))
w_=o.R(22.5,178,29,21); o.paint(w_,o.grad(mix('pv13','pv12',0.1),'pv31',o.vt(178,199)))
o.paint(o.R(22.5,196,29,3),o.tex('pv41',0.25,0.5)); 
for (px,ph,c) in ((25,8,'pv44'),(27,12,'pv10'),(46,10,'pv44'),(48.5,6,'pv53')):
    for k in range(ph): o.paint(o.E(px+math.sin(k*0.8)*0.8,196-k,0.6,0.7),C(c))
o.paint(o.RR(38,193,4,3,0.5),C('pv49')); o.paint(o.R(22.5,178,1,21),C('pv12'),0.35); o.paint(o.R(22.5,178,29,0.8),C('pv12'),0.4)
o.paint(o.POLY([(30,178),(34,178),(27,199),(23,199)]),C('pv12'),0.08)
o.paint(o.R(21,199.5,32,1.5),C('pv37'))
box(o,20,201,34,3,8); panel(o,22,205,15,5.5); panel(o,37,205,15,5.5)
put(o,None,shadow=0.55,sdy=2,sblur=2,rim=0.8)            # not a cut: its fish swim over it, and no one stands behind it
INFO['tank']=[23,179,28,16]
# ---- the chest freezer and the cat asleep on it
o=Obj(17,210,40,68)
o.paint(o.RR(21,217,32,26,2),o.grad('pv12',mix('pv12','pv41',0.5),o.vt(217,243))); o.paint(o.R(22,217.5,30,1),C('pv12'),0.6)
o.paint(o.R(21,229.6,32,0.8),C('pv41'),0.7)
o.paint(o.RR(21,242.5,32,30,1.5),o.grad('pv41','pv17',o.vt(243,272))*(1-0.1*o.ht(21,53))[...,None]); o.paint(o.R(21,242.5,32,1),C('pv12'),0.7)
o.paint(o.RR(31,246,12,2.4,1),o.grad('pv56','pv37',o.vt(246,248.4)))
o.paint(o.RR(25,252,9,5,0.6),C('pv49'),0.8); o.paint(o.R(26,253.5,7,1),C('pv6'))
for k in range(5): o.paint(o.R(38+k*2,262,1,6),C('pv58'),0.7)
o.paint(o.R(25.5,259,7,8),C('pv12')); o.paint(o.R(25.5,259,7,1.4),C('pv13'),0.8)
for j in range(3): o.paint(o.R(26.5,261.6+j*1.6,5,0.5),C('pv3'))
o.paint(o.E(44,252,1.4,1.4),C('pv6')); o.paint(o.E(48,253.5,1.2,1.2),C('pv13')); o.paint(o.E(46,250.6,1.1,1.1),C('pv10'))
o.paint(o.R(21,271,32,1.5),C('pv36'))
# the cat: a curled orange tabby
catb=o.E(37,227,9.5,6.2)
o.paint(catb,o.grad(mix('pv18','pv12',0.25),'pv29',o.vt(221,233)))
for k in range(5): o.paint(catb&o.L(30+k*3.6,221,32+k*3.6,233,0.9),C('pv32'),0.55)
head=o.E(30.5,224,4.6,4); o.paint(head,o.grad(mix('pv18','pv12',0.3),'pv29',o.vt(220,228)))
o.paint(o.POLY([(27,221.5),(27.8,217.6),(30,220.6)]),C('pv29')); o.paint(o.POLY([(31,220.4),(33.4,217.4),(34,221.4)]),C('pv29'))
o.paint(o.POLY([(27.8,220.8),(28.2,218.8),(29.4,220.6)]),C('pv14'))
o.paint(o.L(28.4,224.6,30,224.4,0.5),C('pv42')); o.paint(o.L(31.2,224.4,32.8,224.6,0.5),C('pv42')); o.paint(o.E(30.6,226.2,0.6,0.4),C('pv38'))
o.paint(o.E(29,226.8,1.6,1.0),C('pv12'),0.6)
tail=o.L(44,231,38,233.5,2.0)|o.L(38,233.5,31,232,2.0); o.paint(tail,C('pv29')); o.paint(o.L(32,232.2,30.5,231.6,2.0),C('pv12'),0.6)
put(o,'freezer',274,shadow=0.55,sdy=2,sblur=2,rim=0.8)
INFO['catz']=[36,214]
# ---- the floor lamp
o=Obj(120,116,26,64)
o.paint(o.E(132,175,7,2.6),o.grad('pv36','pv9',o.vt(172,178))); o.paint(o.E(132,174,6,1.8),o.grad('pv52','pv32',o.ht(126,138))); o.paint(o.E(130,173.6,2,0.6),C('pv12'),0.6)
o.paint(o.R(131.2,135,1.8,39),o.grad('pv18','pv32',o.ht(131,133))); o.paint(o.R(131.2,135,0.6,39),C('pv12'),0.4)
for k in (150,160): o.paint(o.E(132.1,k,1.6,0.8),C('pv52'))
shade=o.POLY([(126.5,121),(137.5,121),(141,135.5),(123,135.5)])
o.paint(shade,o.grad('pv12',mix('pv12','pv41',0.4),o.ht(123,141)))
for k in np.arange(124.5,141,2.2): o.paint(shade&o.L(k+(132-k)*0.25,121,k,135.5,0.5),C('pv41'),0.5)
o.paint(o.POLY([(123,134.5),(141,134.5),(141,136),(123,136)]),C('pv52'),0.8)
o.paint(o.E(132,121,5.5,1.1),C('pv14')); o.paint(o.E(132,121,4,0.6),C('pv12'))
put(o,'lamp',178,shadow=0.5,sdy=2,sblur=2,rim=0.7)
INFO['lamp']=[132,130]
# ---- the waiting corner: a mat under the armchair and a side table
mat(78,228,74,48,'pv22')
o=Obj(116,236,34,40)
box(o,120,248,26,9,9); legs(o,[121.5,142],266,6)
o.paint(o.R(120,265.6,26,1),C('pv9'),0.4)
o.paint(o.POLY([(123,251),(134,249.5),(135.5,255.5),(124.5,257)]),C('pv12')); o.paint(o.POLY([(123,251),(134,249.5),(135.5,255.5),(124.5,257)])&(o.X>130),C('pv41'),0.5)
for k in range(3): o.paint(o.L(124.5,252.5+k*1.4,129.5,251.8+k*1.4,0.5),C('pv58'),0.8)
o.paint(o.R(125,250.8,4,2.2),C('pv3'))
o.paint(o.RR(137,249,5,6,1),o.grad(mix('pv13','pv12',0.2),'pv11',o.ht(137,142))); o.paint(o.E(139.5,249.4,2.2,0.8),C('pv42')); o.paint(o.R(142,250.5,1.3,3)&~o.R(142,251.3,0.6,1.4),C('pv11'))
put(o,'sidetable',274,shadow=0.6,sdy=2,sblur=2,rim=0.8)
o=Obj(80,226,42,48)
o.paint(o.RR(86,230,30,16,3),o.grad(mix('pv31','pv13',0.35),'pv31',o.vt(230,246))); o.paint(o.RR(86,230,30,2,2),C('pv13'),0.5)
for k in (95,107): o.paint(o.R(k,233,0.8,11),C('pv25'),0.6)
o.paint(o.RR(87,244,28,14,2),o.grad(mix('pv31','pv13',0.5),'pv31',o.vt(244,258)))
o.paint(o.RR(87,256,28,9,1.5),o.grad('pv31','pv25',o.vt(256,265)))
for ax in (82.5,114.5):
    o.paint(o.RR(ax,239,6,25,2.5),o.grad(mix('pv31','pv13',0.4),'pv25',o.vt(239,264))); o.paint(o.RR(ax+0.5,239.5,5,2,1.5),C('pv13'),0.5)
o.paint(o.POLY([(92,243),(108,241),(111,256),(95,258)]),o.grad('pv40','pv62',o.vt(241,258)))
o.paint(o.POLY([(92,243),(108,241),(111,256),(95,258)])&(o.X>104),C('pv62'),0.5)
for k in range(4): o.paint(o.L(93+k*0.8,245+k*3.5,109+k*0.6,243+k*3.5,0.5),C('pv6'),0.6)
o.paint(o.POLY([(95,258),(111,256),(110,262),(97,263)]),o.grad('pv62','pv48',o.vt(256,263)))
for k in range(5): o.paint(o.L(97+k*3,258,97.5+k*3,263,0.6),C('pv40'),0.7)
for lx in (86,113.5): o.paint(o.R(lx,264.5,2,5),C('pv42'))
put(o,'chair',274,shadow=0.6,sdy=2,sblur=2,rim=0.8)
# ---- the bait table: a minnow bucket, foam cups, a crate, a net
o=Obj(272,180,72,66)
box(o,278,212,60,13,10); legs(o,[280,334],235,7)
o.paint(o.R(278,234.6,60,1.2),C('pv9'),0.4)
bk=o.POLY([(285,208),(299,208),(298,222),(286,222)]); o.paint(bk,o.grad('pv49','pv37',o.ht(285,299)))
for k in (211,215,219): o.paint(o.R(285,k,14,0.7),C('pv56'),0.8)
o.paint(o.E(292,208,7,2.2),C('pv37')); o.paint(o.E(292,208.2,6,1.6),o.grad(mix('pv13','pv12',0.15),'pv31',o.vt(207,210)))
o.paint(o.E(290,208,1.2,0.4),C('pv12'),0.8); o.paint(o.L(285,208,292,201,0.6)|o.L(292,201,299,208,0.6),C('pv56'))
for k in range(3):
    cx_=304+k*0.3; cy_=214-k*3.2
    o.paint(o.POLY([(cx_,cy_),(cx_+7,cy_),(cx_+6.3,cy_+3.8),(cx_+0.7,cy_+3.8)]),o.grad('pv12','pv41',o.ht(cx_,cx_+7)))
    o.paint(o.E(cx_+3.5,cy_,3.5,0.8),C('pv3'))
o.paint(o.R(313,206,11,9),o.wood(WOOD_F,'x',0.05)); 
for k in range(3): o.paint(o.R(313,206+k*3,11,0.6),C('pv36'))
o.paint(o.R(313,204,11,2),o.wood(WOOD_T,'x',0.05)); o.paint(o.R(314.5,204.4,8,1.2),C('pv44'),0.6)
o.paint(o.L(331,236,331,190,1.0),o.grad('pv52','pv32',o.ht(330,332)))
net=o.E(331,188,6,6.5); o.paint(net&~o.E(331,188,5.2,5.7),C('pv49'))
for k in np.arange(-5,6,1.7): o.paint(net&o.L(331+k,182,331+k,194,0.35),C('pv56'),0.7); o.paint(net&o.L(325,188+k,337,188+k,0.35),C('pv56'),0.7)
put(o,'island',242,shadow=0.55,sdy=2,sblur=2,rim=0.8)
# ---- the tackle display: reels, an open tackle box, spools, a price card
o=Obj(366,222,100,52)
box(o,372,236,90,16,14)
for k in range(4): panel(o,374+k*21.8,253.5,20.5,8)
legs(o,[374,457.5],266,6)
for k in range(4):
    rx=380+k*11
    o.paint(o.E(rx,241.5,4,3.4),o.grad('pv49','pv11',o.vt(238,245))); o.paint(o.E(rx,241.5,2.4,2.0),o.grad('pv56','pv37',o.vt(239.5,243.5)))
    o.paint(o.E(rx-1,240.6,0.8,0.6),C('pv12'),0.9); o.paint(o.L(rx+3.2,241,rx+6,239,0.7),C('pv37')); o.paint(o.E(rx+6,239,0.8,0.8),C('pv12'),0.8)
    o.paint(o.R(rx-3,245.2,6.5,1.4),C('pv49'),0.5)
o.paint(o.R(426,236.5,20,10),o.grad('pv13','pv11',o.vt(236,246))); o.paint(o.R(426,236.5,20,1),C('pv12'),0.35)
for gx in range(3):
    for gy in range(2):
        cx_=427.4+gx*6.2; cy_=238.6+gy*3.9; o.paint(o.R(cx_,cy_,5.2,3.2),C('pv31'))
        o.paint(o.E(cx_+2.6,cy_+1.6,1.6,0.9),C(['pv6','pv12','pv18','pv10','pv7','pv47'][gx+gy*3]))
o.paint(o.R(448,238,9,7),o.grad('pv40','pv62',o.vt(238,245))); o.paint(o.R(448,238,9,1),C('pv6'),0.6)
o.paint(o.RR(429,247.5,22,4,0.6),C('pv12')); o.paint(o.R(431,248.6,10,0.7),C('pv3')); o.paint(o.R(443,248.6,6,1.6),C('pv6'))
put(o,'display',274,shadow=0.6,sdy=2,sblur=2,rim=0.8)
# ---- the barrel of nets
o=Obj(472,180,32,64)
st=o.POLY([(476.5,206),(499.5,206),(500.6,220),(499.5,235),(476.5,235),(475.4,220)])
o.paint(st,o.wood(mix(WOOD_F,'pv32',0.3),'y',0.07)*(1.08-0.3*o.ht(475,501))[...,None])
for k in np.arange(479,500,3.3): o.paint(st&o.R(k,206,0.6,30),C('pv36'),0.7)
for hy in (210,227): o.paint(st&o.R(470,hy,40,1.8),o.grad('pv49','pv11',o.vt(hy,hy+1.8)))
o.paint(o.E(488,206,11.6,3.6),C('pv36')); o.paint(o.E(488,206,10.4,2.8),C('pv42'))
for k,(nx,ny,c) in enumerate(((482,189,'pv49'),(492,186,'pv56'),(487,192,'pv49'))):
    o.paint(o.L(nx+2,206,nx,ny+5,1.0),o.grad('pv52','pv32',o.ht(nx-1,nx+3)))
    o.paint(o.E(nx,ny,4.6,5.2)&~o.E(nx,ny,3.8,4.4),C(c))
    for d in np.arange(-4,5,1.6): o.paint(o.E(nx,ny,4.0,4.6)&(o.L(nx+d,ny-5,nx+d,ny+5,0.3)|o.L(nx-5,ny+d,nx+5,ny+d,0.3)),C('pv56'),0.7)
o.paint(o.E(488,203.4,9,3),C('pv22'),0.85)
put(o,'barrel',242,shadow=0.6,sdy=2,sblur=2,rim=0.8)
# ---- plants from the cabin
plant(148,206,100,130,470,306,'palm',306)
plant(240,275,22,44,24,338,'plant',338)
plant(118,152,482,504,218,88)
plant(60,88,404,424,330,62)


# ======== out
idx=nearest(img); save(LUT[idx],'room.png')
def pieces(m):
    lab=np.zeros(m.shape,int); n=0; out=[]
    for y,x in zip(*np.nonzero(m)):
        if lab[y,x]: continue
        n+=1; st=[(y,x)]; lab[y,x]=n; pc=np.zeros_like(m)
        while st:
            a_,b_=st.pop(); pc[a_,b_]=True
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    p_,q_=a_+dy,b_+dx
                    if 0<=p_<H and 0<=q_<W and m[p_,q_] and not lab[p_,q_]: lab[p_,q_]=n; st.append((p_,q_))
        out.append(pc)
    return out
m,foot=PROPS['counter']; m=m.copy(); m[:104]=False; PROPS['counter']=(m,foot)   # its top only: Rusty stands behind the till and the lamp
cuts=[]
for name,(mm,foot) in PROPS.items():
    for k,m in enumerate(sorted(pieces(mm),key=lambda q:-q.sum())):
        if m.sum()<6: continue
        nm=name if not k else name+'_'+str(k)
        ys,xs=np.nonzero(m); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
        spans=[]
        for y in range(y0,y1):
            r=np.nonzero(m[y,x0:x1])[0]; spans+=[int(r[0]),int(r[-1])+1] if len(r) else [0,0]
        cuts.append("    { id: '%s', x: %d, y: %d, w: %d, h: %d, foot: %d, spans: [%s] }"%(nm,x0,y0,x1-x0,y1-y0,foot,', '.join(map(str,spans))))
head="""var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The bait shop in the cabin's style (2026-12-18): the room at the cabin's 528x352, its shell,
// window and plants copied from the cabin picture, the shop's things painted at 4x in the cabin's
// three-quarter view and sampled down as the cabin was, every pixel one of the cabin's own 64 keys
// (js/gfx/sprites.js pv0-pv63). Made with tools/art/shop_room.py. Each row a string, a character
// per pixel: the index of its key. bulbs: the string lights' globes (room px), for their glow at
// night. cuts: the things the fisher can pass behind: {id, x, y, w, h (room px), foot (the y it
// stands on), spans (per row of the rectangle, the first and one past the last pixel of the thing)}.
G.gfx = G.gfx || {};
G.gfx.shopArt = {
"""
out=head+"  keys: [%s],\n"%', '.join("'%s'"%k for k in KEYS)
out+="  bulbs: [%s],\n"%', '.join('[%d, %d]'%tuple(b) for b in INFO['bulbs'])
out+="  cuts: [\n"+',\n'.join(cuts)+"\n  ],\n"
out+="  rows: [\n"+',\n'.join("    '"+''.join(CH[v] for v in r)+"'" for r in idx)+"\n  ]\n};\n"
open(ROOT+'js/gfx/shop_art.js','w').write(out)
print('places', {k:v for k,v in INFO.items() if k!='bulbs'})
print('bulbs', INFO['bulbs'])
