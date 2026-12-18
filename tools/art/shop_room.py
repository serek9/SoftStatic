# The bait shop in the cabin's look (2026-12-18, the user: "make it bigger with more details and
# same proportions like the cabin so it feels like its the same game with a consistent style").
# Run from anywhere: python3 tools/art/shop_room.py. Needs numpy and Pillow.
#
# The room is built at the cabin's size (528x352) from the cabin picture itself (js/gfx/cabin_art.js):
#  - the shell: the cabin's frame, plaster wall, wall rail, grained floor and door gap, its window
#    pane and curtains, and three of its plants, copied pixel for pixel;
#  - the shop's things painted here in the cabin's three-quarter view and colours: the rod rack, the
#    gear bench and lava lamp, the lure wall and its glass case, the plaque, the clock, the guitar,
#    the radio table, the stock shelves with a string of lights, the drinks cooler, the counter with
#    the till, the worms' cooler, the crickets' crate, the minnow tank, the freezer with the cat, the
#    floor lamp, the braided rug, the armchair, the bait table, the tackle display, a barrel of nets;
#  - every pixel then held to the cabin's own 64 keys (pv0-pv63, nearest in Lab), so the two rooms
#    share one palette.
# Writes js/gfx/shop_art.js: rows, keys (the pv keys), bulbs and cuts (the props drawn in order of
# their feet with the walkers, as in the cabin). The places js/ui/shop_room.js animates (windows,
# clock, lava lamp, tank, cooler, radio, lamps, mug, cat) are printed at the end.

# shared: the cabin picture (indices into pv keys) and painting helpers on an RGB float canvas
import re, numpy as np, colorsys
from PIL import Image
import os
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


# ======== painting helpers
rs=np.random.RandomState(5)
def dil(m):
    o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; return o
class Layer:
    """A thing drawn on its own: colour and mask over the whole room; put() lays it on the room."""
    def __init__(s): s.c=np.zeros((H,W,3)); s.m=np.zeros((H,W),bool)
    def px(s,x,y,col):
        if 0<=x<W and 0<=y<H: s.c[y,x]=col; s.m[y,x]=True
    def rect(s,x,y,w,h,col,amp=2.5):
        x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
        if x1<=x0 or y1<=y0: return
        s.c[y0:y1,x0:x1]=np.asarray(col,float)+rs.normal(0,amp,(y1-y0,x1-x0,1)); s.m[y0:y1,x0:x1]=True
    def vgrad(s,x,y,w,h,c0,c1,amp=2.5):
        for r in range(h): s.rect(x,y+r,w,1,np.asarray(c0)*(1-r/max(1,h-1))+np.asarray(c1)*(r/max(1,h-1)),amp)
    def hline(s,x,y,w,col,amp=3.0): s.rect(x,y,w,1,col,amp)
    def vline(s,x,y,h,col,amp=3.0): s.rect(x,y,1,h,col,amp)
    def ell(s,cx,cy,rx,ry,col,amp=2.5):
        yy,xx=np.mgrid[0:H,0:W]; m=((xx-cx+0.5)/rx)**2+((yy-cy+0.5)/ry)**2<=1
        s.c[m]=np.asarray(col,float)+rs.normal(0,amp,(m.sum(),1)); s.m|=m; return m
    def box(s,x,y,w,d,h,top,front,edge=None,amp=2.5):
        """3/4 view: the top (x,y,w,d) and the front below it (h tall), the front darker toward its foot."""
        s.vgrad(x,y,w,d,np.asarray(top)*0.92,top,amp)
        s.vgrad(x,y+d,w,h,front,np.asarray(front)*0.8,amp)
        s.hline(x,y+d,w,edge if edge is not None else np.asarray(top)*1.12)
    def blit(s,src,x,y,mask=None):
        h,w=src.shape[:2]; m=np.ones((h,w),bool) if mask is None else mask
        sub=s.c[y:y+h,x:x+w]; sub[m]=src[m]; s.m[y:y+h,x:x+w]|=m
PROPS={}
def put(img,L,rim='pv9',shadow=0.62,sh_dy=3,rim_k=0.55,prop=None,foot=None):
    """The thing on the room: a soft dark rim, its shadow on what is below, then the thing."""
    m=L.m
    if shadow:
        sm=np.zeros_like(m)
        for d in range(1,sh_dy+1): sm[d:]|=m[:-d]
        sm[:,1:]|=sm[:,:-1]
        sm&=~m; img[sm]*=shadow
    if rim:
        r=dil(m)&~m; img[r]=img[r]*(1-rim_k)+C(rim)*rim_k
    img[m]=L.c[m]
    if prop:
        pm=dil(m) if rim else m.copy()
        if prop in PROPS: PROPS[prop]=(PROPS[prop][0]|pm,foot)
        else: PROPS[prop]=(pm,foot)
def cut(y0,y1,x0,x1,bg_keys):
    """A thing cut from the cabin: its rectangle, less the wall and floor keys around it (flood from the edges)."""
    idx=CI[y0:y1,x0:x1]; bgset=[KEYS.index(k) for k in bg_keys]
    bg=np.isin(idx,bgset); seen=np.zeros_like(bg)
    seen[0,:]=bg[0,:]; seen[-1,:]=bg[-1,:]; seen[:,0]|=bg[:,0]; seen[:,-1]|=bg[:,-1]
    while True:
        n=dil(seen)&bg
        if (n==seen).all(): break
        seen=n
    return CABIN[y0:y1,x0:x1].copy(), ~seen


# ======== the shell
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
rs.seed(5)
P=C
INFO={}
# ---- windows: the cabin's pane and curtains, its frame and sill
PANE=CABIN[26:56,92:127]                       # 30 x 35
CURT=CABIN[19:45,82:92]                        # the left curtain (26 x 10)
def window(x,y,mirror=False,name='win'):
    L=Layer(); pw=35; ph=30
    L.rect(x+9,y-2,pw+4,ph+4,P('pv63'),1)                             # the frame's dark
    L.rect(x+10,y-1,pw+2,ph+2,P('pv36'),2)
    pane=PANE[:,::-1] if mirror else PANE
    L.blit(pane,x+11,y)
    L.vline(x+11+pw//2,y,ph,P('pv42'))                                  # the mullion
    L.hline(x+11,y+ph//2-2,pw,P('pv42'))
    L.rect(x+8,y+ph,pw+6,3,P('pv51'),3); L.hline(x+8,y+ph,pw+6,P('pv14')) # the sill
    L.rect(x+8,y+ph+3,pw+6,1,P('pv36'),2)
    for cx,src in ((x,CURT),(x+11+pw-1,CURT[:,::-1])):
        c=np.vstack([src,np.repeat(src[-1:],ph+6-src.shape[0]+4,0)])[:ph+8]
        L.blit(c,cx,y-6)
    L.hline(x-1,y-7,pw+24,P('pv36')); L.hline(x-1,y-8,pw+24,P('pv16'))   # the rod
    put(img,L,shadow=0.8,sh_dy=1,rim_k=0.35)
    INFO[name]=[x+11,y,pw,ph]
window(86,28,False,'glassA'); window(280,28,True,'glassB')
# ---- the rod rack (c0-1): a bar on the wall, seven rods, the stand on the floor
L=Layer()
L.rect(24,30,58,3,P('pv52'),3); L.hline(24,30,58,P('pv18')); L.hline(24,33,58,P('pv36'))
rodcols=['pv49','pv37','pv56','pv49','pv11','pv37','pv49']
for n,rx in enumerate(range(29,80,8)):
    L.vline(rx,24+(n%2)*3,52-(n%2)*3,P(rodcols[n])); L.vline(rx+1,26+(n%2)*3,48-(n%2)*3,P('pv63'),1)
    L.rect(rx-1,31,3,2,P('pv16'),1)                                     # its peg
    L.rect(rx,60,2,14,P('pv41'),4); L.vline(rx,60,14,P('pv12'),3)      # the cork
    L.rect(rx-2,56,3,3,P('pv49'),3); L.px(rx-2,57,P('pv37'))           # the reel
    for k in range(3): L.px(rx,34+k*7,P('pv49'))                        # the guides
L.box(23,72,60,5,12,P('pv52'),P('pv32'))
for n,rx in enumerate(range(29,80,8)): L.rect(rx-1,73,3,2,P('pv9'),1)
put(img,L)
# ---- the gear bench under window A: two doors, tackle boxes and the lava lamp
L=Layer()
L.box(84,62,64,8,18,P('pv52'),P('pv29'))
L.vline(116,71,16,P('pv36')); L.rect(112,77,2,2,P('pv12'),2); L.rect(119,77,2,2,P('pv12'),2)
L.hline(86,86,60,P('pv36'))
L.box(90,54,14,4,6,P('pv13'),P('pv11')); L.hline(95,53,4,P('pv49')); L.rect(95,60,4,1,P('pv49'),1)   # a teal tackle box
L.box(106,57,11,3,5,P('pv40'),P('pv62')); L.rect(110,60,3,1,P('pv12'),1)                              # a red one
L.box(119,58,7,3,4,P('pv12'),P('pv14'))                                                               # a tin
LAVA=[131,39,11,16]
L.ell(135,60,7,2,P('pv36'),1); L.rect(130,55,11,5,P('pv49'),2); L.hline(130,55,11,P('pv56')); L.vline(131,56,4,P('pv56'))   # its base
for r in range(16):
    w=5+int(4*np.sin(np.pi*(r+2)/19)); L.rect(135-w//2,39+r,w,1,P('pv40') if r%5 else P('pv62'),2)
L.ell(134,44,2,2,P('pv18'),2); L.ell(136,50,2,3,P('pv52'),2)
L.rect(132,36,7,3,P('pv49'),2); L.hline(132,36,7,P('pv56'))                                                                    # its cap
put(img,L); INFO['lava']=LAVA
# ---- the lure wall (c4-5): a pegboard of lures over a glass case
L=Layer()
L.rect(152,22,60,38,P('pv42'),2); L.rect(154,24,56,34,P('pv8'),4)
for yy in range(26,58,4):
    for xx in range(156,210,4): L.px(xx,yy,P('pv22'))
lc=['pv6','pv13','pv12','pv7','pv10','pv18','pv47','pv12','pv13','pv40','pv44','pv7']
for n in range(12):
    lx=158+(n%4)*13; ly=27+(n//4)*10; col=P(lc[n])
    L.px(lx+2,ly,P('pv49')); L.px(lx+2,ly+1,P('pv49'))
    L.rect(lx,ly+2,6,2,col,6); L.px(lx,ly+2,col*1.25); L.px(lx+5,ly+3,P('pv9'))
    L.px(lx+1,ly+4,P('pv49')); L.px(lx+4,ly+4,P('pv49')); L.px(lx+4,ly+5,P('pv56'))
L.box(150,62,64,9,17,P('pv31'),P('pv32'),edge=P('pv49'))
for n in range(9): L.rect(154+n*6,64+(n%2)*2,4,1,P(lc[n]),5)
L.rect(150,61,64,1,P('pv42'),2); L.vline(182,72,15,P('pv36')); L.hline(152,86,60,P('pv36'))
put(img,L)
# ---- the plaque (c6) and the clock (c7)
L=Layer()
L.ell(229,34,14,7,P('pv32')); L.ell(229,33,12,5,P('pv52'))
L.rect(219,32,16,4,P('pv44'),6); L.hline(220,35,14,P('pv12')); L.rect(235,31,4,6,P('pv44'),4); L.px(221,33,P('pv9'))
L.hline(220,32,14,P('pv53'))
put(img,L,shadow=0.75,sh_dy=2)
L=Layer(); L.ell(261,32,11,11,P('pv36')); L.ell(261,32,10,10,P('pv16')); L.ell(261,32,9,9,P('pv12'),2)
for a in range(12):
    import math; L.px(int(round(261+7.6*math.sin(a*math.pi/6))),int(round(32-7.6*math.cos(a*math.pi/6))),P('pv58'))
put(img,L,shadow=0.75,sh_dy=2); INFO["clock"]=[261,32]
# ---- the guitar on its stand (c7)
L=Layer()
L.rect(259,52,3,14,P("pv36"),2); L.vline(260,52,14,P("pv16")); L.rect(258,48,5,5,P("pv42"),2)
L.ell(260,72,7,6,P('pv29')); L.ell(260,82,9,6,P('pv29')); L.ell(260,72,6,5,P('pv52')); L.ell(260,82,8,5,P('pv52'))
L.ell(260,75,2,2,P('pv9'),1); L.rect(256,84,9,2,P('pv36'),1); L.vline(260,53,19,P("pv49"),2)
L.rect(253,86,15,2,P('pv36'),1)
put(img,L)
# ---- the side table with the radio under window B
L=Layer()
L.box(282,64,52,6,4,P('pv52'),P('pv29')); L.rect(284,74,3,14,P('pv32'),2); L.rect(329,74,3,14,P('pv32'),2)
L.box(290,50,28,4,10,P('pv37'),P('pv11'),edge=P('pv49'))
L.rect(293,56,10,6,P('pv49'),4)
for k in range(5): L.vline(294+2*k,56,6,P('pv37'))
L.rect(305,55,10,4,P('pv12'),3); L.vline(309,55,4,P('pv6'))
L.rect(306,60,2,2,P('pv56'),2); L.rect(311,60,2,2,P('pv56'),2); L.vline(316,40,10,P('pv49'),2)
L.box(322,58,9,3,6,P('pv41'),P('pv17'))
put(img,L); INFO['dial']=[305,55,10,4]
# ---- the shelves behind the counter (c10-13), with the string of lights over them
L=Layer()
L.rect(344,24,122,64,P('pv36'),3); L.rect(346,26,118,60,P('pv42'),4)
for sy in (40,56,72): L.rect(344,sy,122,3,P('pv32'),3); L.hline(344,sy,122,P('pv52'))
L.vline(405,26,60,P('pv36')); L.vline(406,26,60,P('pv16'))
items=[]
def jar(x,y,col):
    L.rect(x,y-9,6,9,P('pv3'),4); L.rect(x+1,y-6,4,5,P(col),5); L.rect(x,y-11,6,2,P('pv12'),3)
def can(x,y,col):
    L.rect(x,y-7,5,7,P(col),5); L.hline(x,y-7,5,P('pv49')); L.vline(x+4,y-6,6,np.asarray(P(col))*0.7)
def box_(x,y,w,h,col):
    L.rect(x,y-h,w,h,P(col),4); L.hline(x,y-h,w,np.asarray(P(col))*1.2); L.vline(x+w-1,y-h+1,h-1,np.asarray(P(col))*0.7)
x=349
for f in [lambda x:jar(x,40,'pv44'),lambda x:jar(x,40,'pv62'),lambda x:jar(x,40,'pv10'),lambda x:can(x,40,'pv6'),lambda x:can(x,40,'pv6'),lambda x:can(x,40,'pv13'),lambda x:box_(x,40,10,8,'pv12'),lambda x:jar(x,40,'pv44')]:
    f(x); x+=7 if x<399 else 0
x=409
for col in ['pv13','pv40','pv12','pv7','pv13','pv41']: box_(x,40,8,7+(x%3),col); x+=9
x=349
for col in ['pv12','pv12','pv14','pv12']: box_(x,56,12,9,col); L.rect(x+3,56-6,6,2,P('pv6'),3); x+=13
x=409
for k in range(8): can(x,56,['pv6','pv13','pv10','pv6','pv40','pv13','pv6','pv44'][k]); x+=7
x=349
for col in ['pv31','pv13','pv31','pv13','pv31','pv13','pv31']: box_(x,72,7,10,col); x+=8
x=409
for k in range(6): jar(x,72,['pv62','pv44','pv10','pv62','pv44','pv10'][k]); x+=9
L.rect(349,74,110,12,P('pv32'),4); L.vline(375,74,12,P('pv36')); L.vline(405,74,12,P('pv36')); L.vline(435,74,12,P('pv36'))
for kx in (370,380,400,410,430,440): L.rect(kx,79,2,2,P('pv49'),2)
put(img,L)
# the string of lights
bulbs=[]
pts=[(342,22),(404,22),(468,22)]
for (x0,y0),(x1,y1) in zip(pts[:-1],pts[1:]):
    for xx in range(x0,x1+1):
        u=(xx-x0)/(x1-x0); yy=int(round(y0+4*4*u*(1-u))); img[yy,xx]=C('pv9')
    for k in range(1,6):
        u=k/6; bx=int(round(x0+(x1-x0)*u)); by=int(round(y0+16*u*(1-u)))+1
        img[by,bx]=C('pv12'); img[by+1,bx]=C('pv18'); img[by,bx-1]=C('pv52')*0.8; bulbs.append([bx,by])
INFO['bulbs']=bulbs
# ---- the drinks cooler (c14)
L=Layer()
L.rect(470,24,40,64,P('pv62'),4); L.rect(471,25,38,4,P('pv40'),4); L.hline(471,25,38,P('pv6'))
L.rect(474,31,32,52,P('pv63'),2); L.rect(475,32,30,50,P('pv25'),3)
for sy in (44,57,70):
    L.hline(475,sy+1,30,P('pv49'))
    for k in range(6):
        col=['pv6','pv13','pv12','pv10','pv6','pv41'][(k+sy)%6]
        L.rect(477+k*5,sy-7,3,7,P(col),6); L.px(478+k*5,sy-8,P('pv49'))
L.vline(503,40,30,P('pv49')); L.vline(504,40,30,P('pv56'))
L.rect(472,84,36,4,P('pv24'),2)
put(img,L); INFO['fridge']=[475,32,30,50]



# ======== the floor
rs.seed(5)
P=C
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
def plant(name,y0,y1,x0,x1,at_x,foot_y,prop=None,foot=None):
    c,m=cut(y0,y1,x0,x1,BG); m=biggest(m); L=Layer(); L.blit(c,at_x,foot_y-c.shape[0],m); put(img,L,shadow=0.7,sh_dy=2,rim_k=0.3,prop=prop,foot=foot)
# ---- mats first (flat): before the counter, the door's mat, a runner by the coolers
def mat(x,y,w,h,col='pv22'):
    L=Layer(); L.rect(x,y,w,h,P(col),1.5); L.rect(x+1,y+1,w-2,h-2,np.asarray(P(col))*1.12,1.5); put(img,L,rim='pv19',shadow=0,rim_k=0.5)
mat(338,148,132,26)
mat(240,306,40,12,'pv33')
# ---- the braided rug (c4-6, r3-5)
L=Layer(); cx,cy=196,195
rings=['pv38','pv3','pv51','pv58','pv44','pv14','pv26','pv41','pv53','pv3','pv38','pv14']
yy,xx=np.mgrid[0:H,0:W]; ang=np.arctan2(yy-cy,(xx-cx)*0.9)
for k,col in enumerate(rings):
    m=L.ell(cx,cy,46-k*3.7,40-k*3.25,P(col),1.5)
    braid=m&(np.mod(np.floor(ang*(14+k*0.0)/np.pi*4)+k,2)==0)
    L.c[braid]*=0.86
put(img,L,rim='pv19',shadow=0.85,sh_dy=1,rim_k=0.5)
# ---- the counter (c10-13, r2): top, front, the till, the bell, the lamp, papers and his mug
L=Layer()
L.box(340,104,130,18,22,P('pv52'),P('pv29'))
L.hline(340,104,130,P('pv18')); L.hline(340,121,130,P('pv18'))
for gy in (108,113,117): 
    for gx in range(342,468,9): L.hline(gx,gy+(gx//9)%2,5,P('pv29'),1)
for px_ in range(344,468,31):
    L.rect(px_,126,27,14,P('pv32'),1.5); L.rect(px_+2,128,23,10,P('pv29'),2); L.hline(px_+2,128,23,P('pv52'))
L.hline(340,143,130,P('pv36'))
L.box(348,94,24,8,12,P('pv37'),P('pv11'),edge=P('pv49'))      # the till
L.rect(351,96,18,4,P('pv49'),3); L.rect(353,97,4,1,P('pv12'),2); L.rect(359,97,8,1,P('pv13'),2)
L.rect(350,106,20,3,P('pv14'),3)
L.ell(382,110,3,2,P('pv49'),3); L.px(382,107,P('pv49'))          # the bell
L.rect(392,108,14,9,P('pv12'),3); L.hline(394,110,10,P('pv3')); L.hline(394,112,8,P('pv3'))   # the paper
L.rect(418,108,9,3,P('pv36'),2); L.vline(422,100,8,P('pv56')); L.rect(416,96,13,5,P('pv44'),4); L.hline(416,96,13,P('pv10'))  # the lamp
L.rect(442,106,6,6,P('pv12'),3); L.vline(448,107,3,P('pv12')); L.rect(443,106,4,1,P('pv36'),1)   # the mug
L.rect(456,104,8,8,P('pv3'),4); L.rect(457,102,6,2,P('pv12'),2); L.rect(457,106,6,4,P('pv6'),5) # a jar of lures
put(img,L,prop='counter',foot=146); INFO['desk']=[422,100]; INFO['mug']=[445,104]
# ---- the left wall: worms, crickets, the tank, the freezer with the cat
L=Layer()
L.box(22,104,30,12,24,P('pv12'),P('pv41'))                       # the worms' cooler
L.hline(22,110,30,P('pv14')); L.rect(26,122,22,5,P('pv6'),5); L.rect(30,123,14,1,P('pv12'),2); L.rect(33,133,8,2,P('pv49'),2)
put(img,L,prop='worms',foot=146); L=Layer()
L.box(22,140,30,10,24,P('pv32'),P('pv29'))                       # the crickets' crate, its lid a screen
for k in range(24,50,3): L.vline(k,141,8,P('pv49'),3)
for k in range(142,149,3): L.hline(23,k,28,P('pv49'),3)
for k in range(154,172,5): L.hline(22,k,30,P('pv36'))
L.rect(30,158,14,6,P('pv12'),3); L.rect(32,160,10,1,P('pv44'),2)
put(img,L,prop='crickets',foot=178); L=Layer()
L.box(21,174,32,6,22,P('pv49'),P('pv13'),edge=P('pv12'))          # the minnow tank
L.vgrad(23,181,28,18,P('pv13'),P('pv31'),5)
for k in range(24,50,4): L.rect(k,197,3,2,P('pv41'),6)
L.vline(26,186,11,P('pv44'),3); L.vline(28,190,7,P('pv10'),3); L.vline(46,188,9,P('pv44'),3)
L.box(20,202,34,3,8,P('pv32'),P('pv42'))
put(img,L,prop='tank',foot=210); INFO['tank']=[23,181,28,18]
L=Layer()
L.box(21,218,32,26,30,P('pv12'),P('pv41'))                        # the freezer
L.hline(21,231,32,P('pv14')); L.rect(33,246,8,2,P('pv49'),2); L.hline(21,273,32,P('pv36'))
# the cat asleep on it
L.ell(36,226,9,6,P('pv29'),3); L.ell(36,225,8,5,P('pv18'),6); L.ell(31,222,4,4,P('pv52'),5)
L.px(28,218,P('pv29')); L.px(29,217,P('pv29')); L.px(33,218,P('pv29')); L.px(34,217,P('pv29'))
L.hline(29,223,2,P('pv9')); L.hline(32,223,2,P('pv9')); L.rect(38,224,7,1,P('pv32'),3)
L.ell(41,229,5,2,P('pv52'),5)
put(img,L,prop='freezer',foot=274); INFO['catz']=[38,214]
# ---- the floor lamp (c3, r3)
L=Layer()
L.ell(132,175,7,3,P('pv36'),2); L.ell(132,174,5,2,P('pv16'),2)
L.vline(132,136,38,P('pv36')); L.vline(133,136,38,P('pv16'))
for r in range(14):
    w=10+r; L.rect(132-w//2,122+r,w,1,P('pv12') if r<11 else P('pv41'),4)
L.hline(126,122,13,P('pv14'))
put(img,L,prop='lamp',foot=178); INFO['lamp']=[132,130]
# ---- the armchair (c2, r6)
L=Layer()
L.rect(86,232,30,14,P('pv31'),4); L.hline(86,232,30,P('pv11'))
L.box(86,244,30,12,8,P('pv13'),P('pv31'))
L.box(84,240,5,14,8,P('pv31'),P('pv25')); L.box(113,240,5,14,8,P('pv31'),P('pv25'))
L.rect(87,264,2,6,P('pv36'),1); L.rect(113,264,2,6,P('pv36'),1)
L.rect(92,246,14,8,P('pv40'),5); L.hline(92,246,14,P('pv6'))      # a cushion
put(img,L,prop='chair',foot=274)
# ---- the bait island (c8-9, r5): a low table, a minnow bucket, a net, a stack of crates
L=Layer()
L.box(278,212,60,14,10,P('pv52'),P('pv29'))
L.rect(281,236,3,6,P('pv32'),1); L.rect(332,236,3,6,P('pv32'),1)
L.ell(292,212,7,3,P('pv49'),3); L.rect(285,212,15,9,P('pv49'),4); L.ell(292,212,6,2,P('pv13'),4); L.vline(299,213,8,P('pv37'))
L.box(306,204,14,6,8,P('pv41'),P('pv17')); L.box(307,198,12,5,6,P('pv12'),P('pv14'))
L.rect(324,202,10,10,P('pv8'),5); L.hline(324,202,10,P('pv56')); L.rect(326,204,6,6,P('pv22'),4)
put(img,L,prop='island',foot=242)
L=Layer(); L.vline(330,190,36,P('pv36')); L.vline(331,190,36,P('pv16'))
L.ell(330,188,6,6,P('pv49'),3); L.ell(330,188,5,5,P('pv22'),4)
for k in range(-4,5,2): L.vline(330+k,184,9,P('pv49'),3)
put(img,L,prop='island',foot=242)
# ---- the tackle display (c11-13, r6): a long low table on a mat, reels, boxes, a net bin, a stool
mat(364,236,110,52,'pv22')
L=Layer()
L.box(372,236,90,16,14,P('pv52'),P('pv29'))
for px_ in range(376,460,22): L.rect(px_,254,18,8,P('pv32'),1.5)
L.rect(374,266,3,6,P('pv32'),1); L.rect(457,266,3,6,P('pv32'),1)
for k in range(4):
    rx=378+k*12; L.ell(rx,240,4,4,P('pv37'),1.5); L.ell(rx,240,2,2,P('pv49'),1.5); L.rect(rx+3,239,3,1,P('pv56'),1)     # reels
L.box(428,234,14,6,6,P('pv13'),P('pv11')); L.box(444,236,12,5,5,P('pv40'),P('pv62'))
L.rect(426,246,30,4,P('pv12'),1.5); L.hline(428,247,26,P('pv3'))
put(img,L,prop='display',foot=274)
L=Layer()
L.box(476,206,24,8,26,P('pv36'),P('pv32')); L.ell(488,206,11,4,P('pv16'),1.5)     # a barrel of nets
L.ell(488,199,11,8,P('pv22'),1.5)
for k in range(479,499,2): L.vline(k,193,12,P('pv33') if k%4 else P('pv8'),1.5)
for k in range(479,499,4): L.vline(k,190,16,P('pv56'),1.5)
L.ell(484,190,6,3,P('pv49'),1.5); L.ell(494,188,5,3,P('pv49'),1.5)
L.hline(476,220,24,P('pv49')); L.hline(476,228,24,P('pv49'))
put(img,L,prop='barrel',foot=242)
# ---- plants from the cabin
plant('monstera',148,206,100,130,470,306,'palm',306)
plant('small',240,275,22,44,24,338,'plant',338)
plant('bedplant',118,152,482,504,218,88)
plant('wallplant',60,88,404,424,330,62)
save(img,'room_rgb.png')


# ======== the cabin's keys
def lab(rgb):
    c=np.clip(rgb,0,255)/255; c=np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
    M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]]); X=(c@M.T)/np.array([0.95047,1,1.08883])
    f=np.where(X>0.008856,np.cbrt(X),7.787*X+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def nearest(img):
    L=lab(img.reshape(-1,3)); P=lab(LUT)
    d=((L[:,None,:]-P[None])**2).sum(-1); return d.argmin(1).reshape(img.shape[:2])


# ======== out
idx=nearest(img); save(LUT[idx],'room.png')
def pieces(m):
    # the connected pieces of a mask (8-neighbours), so no cut paints the floor between them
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
cuts=[]
m,foot=PROPS['counter']; m=m.copy(); m[:104]=False; PROPS['counter']=(m,foot)   # its top only: Rusty stands behind the till and the lamp
for name,(mm,foot) in PROPS.items():
  for k,m in enumerate(sorted(pieces(mm),key=lambda q:-q.sum())):
    if m.sum()<6: continue
    if k: name_=name+'_'+str(k)
    else: name_=name
    ys,xs=np.nonzero(m); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    spans=[]
    for y in range(y0,y1):
        r=np.nonzero(m[y,x0:x1])[0]
        spans+= [int(r[0]),int(r[-1])+1] if len(r) else [0,0]
    cuts.append("    { id: '%s', x: %d, y: %d, w: %d, h: %d, foot: %d, spans: [%s] }"%(name_,x0,y0,x1-x0,y1-y0,foot,', '.join(map(str,spans))))
head="""var G = (typeof G !== 'undefined') ? G : (globalThis.G = {});

// The bait shop in the cabin's look (2026-12-18, the user: "the same proportions like the cabin so
// it feels like its the same game with a consistent style"): the room at the cabin's 528x352, its
// shell, window and plants copied from the cabin picture, the shop's things painted in the cabin's
// three-quarter view, every pixel one of the cabin's own 64 keys (js/gfx/sprites.js pv0-pv63).
// Made with tools/art/shop_room.py. Each row a string, a character per pixel: the index of its key.
// bulbs: the string lights' globes (room px), for their glow at night. cuts: the things the fisher
// can pass behind: {id, x, y, w, h (room px), foot (the y it stands on), spans (per row of the
// rectangle, the first and one past the last pixel of the thing itself)}.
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
