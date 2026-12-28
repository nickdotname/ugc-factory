"""Video 2, scenes 2 to 10: shared pieces. The window (what you see) and the sheet (back of the brain) are computed, not drawn by hand:
s = ln(distance), th = angle clockwise from the top; the sheet is flat in (s, th), so whatever is drawn on one is exactly what the map makes of the other."""
import v2s1 as V2
from v2s1 import *
from tl3 import S3
from scene7 import bighand
from scene8 import stage
from scene2 import flame

NT_=1024; WIN,SHEET,MISC,MISC2,MISC3,MISC4=9,10,11,12,13,14
_blank=np.zeros((NT_,NT_,4),'u1')+255
if not hasattr(tex,'_all1'): tex._all1=tex.all_tex; tex.all_tex=lambda: tex._all1()+[_blank]*6
class Film3(Film2):
    """layers can be repainted every frame"""
    def paint(s,layer,im):
        im=np.asarray(im); 
        if im.shape[2]==3: im=np.dstack([im,np.full(im.shape[:2],255,'u1')])
        if im.shape[0]!=NT_: im=np.array(Image.fromarray(im).resize((NT_,NT_),Image.BILINEAR))
        s.R.tex.write(np.ascontiguousarray(np.flipud(im)).tobytes(),viewport=(0,0,layer,NT_,NT_,1)); s.dirty=True
    def go(s,*a,**k):
        if getattr(s,'dirty',False): s.R.tex.build_mipmaps(); s.dirty=False
        return Film2.go(s,*a,**k)
INK_=np.array((.10,.03,.12)); PLUM=np.array(hexc('#3a1240')); PLUM2=np.array(hexc('#2a0d33')); PEACH=np.array(hexc('#f6c09a'))
def u8(a): return (np.clip(a,0,1)*255).astype('u1')
def aa(f,w): return np.clip(f/w+.5,0,1)
# ---- the map
LS=4.2                                                        # the sheet covers ln r from -LS to 0
_y,_x=np.mgrid[0:NT_,0:NT_]; WX=(_x+.5)/NT_*2-1; WY=1-(_y+.5)/NT_*2; WR=np.hypot(WX,WY)+1e-6; WS=np.log(WR); WT=np.mod(np.arctan2(WX,WY),2*np.pi)
SU=(_x+.5)/NT_; SV=1-(_y+.5)/NT_; SS=(SU-1)*LS; ST=SV*2*np.pi; SPX=2*np.pi/NT_
def wpx(): return np.maximum(2./NT_/WR,1e-3)                   # one window pixel, in sheet units
def stripes_f(s,th,A,m): 
    """A waves per unit of s, m arms (any number: between whole numbers the lines join up differently, never a seam)"""
    k=math.floor(m); w=m-k; w=w*w*(3-2*w); f=lambda q:np.cos(A*s+q*th); return (1-w)*f(k)+w*f(k+1) if w>0 else f(k)
def hexd(s,th,m=6):
    """0 in the middle of a six sided tile, 1 at its edge; m tiles round"""
    a=2*np.pi/m; x=th/a; y=s/(a*math.sqrt(3)/2); x=np.asarray(x); r=np.floor(y); best=np.full(np.shape(x),9.); sec=best.copy()
    for dr in(-1,0,1,2):
        q=r+dr; off=.5*np.mod(q,2); cx=np.round(x-off)
        for dc in(-1,0,1): dx=(x-off-cx-dc)*a; dy=(y-q)*a*math.sqrt(3)/2; d=np.hypot(dx,dy)/a; lo=np.minimum(best,d); sec=np.where(d<best,best,np.minimum(sec,d)); best=lo
    return 1-(sec-best)      # 1 on the edge
def two_tone(f,w,c1=PK,c0=PL): k=aa(f,w)[...,None]; return np.asarray(c1)*k+np.asarray(c0)*(1-k)
def pat(kind,s,th,px,ph=0.,A=9.,m=0.,c1=PK,c0=PL,**k):
    """color of a pattern at (s, th). kinds: stripes, hex, web, check"""
    if kind=='stripes': return two_tone(stripes_f(s-ph,th,A,m),px*max(A,abs(m),1)*1.3,c1,c0)
    if kind=='hex': e=hexd(s-ph,th,k.get('n',10)); return two_tone(.80-e,px*k.get('n',10)/6.28*2.2,c1,c0)
    if kind=='web': n=k.get('n',14); a=2*np.pi/n; f=np.minimum(np.abs(np.mod(th/a+.5,1)-.5),np.abs(np.mod((s-ph)/a+.5,1)-.5)-.0); return two_tone(.075-f,px/a*1.2,c1,c0)
    if kind=='check': n=k.get('n',18); a=2*np.pi/n; f=np.sin(np.pi*th/a*1.)*np.sin(np.pi*(s-ph)/a); return two_tone(f,px*n/2*1.2,c1,c0)
def win_img(col,dim=1.,hole=True):
    """finish a window picture: the very middle goes dark, since the sheet ends there"""
    c=np.array(col,float)*dim
    if hole: k=np.clip((WR-.012)/.035,0,1)[...,None]; c=c*k+PLUM2*dim*(1-k)
    return u8(c)
def both(F,kind,dim=1.,sdim=1.,**k):
    """the same activity on the sheet and in the window"""
    F.paint(SHEET,u8(pat(kind,SS,ST,SPX,**k)*sdim)); F.paint(WIN,win_img(pat(kind,WS,WT,wpx(),**k),dim))
def lines(im,fs,col,w,px):
    """lines where any of the fields is within w of 0"""
    for f in fs: k=aa(w-np.abs(f),px)[...,None]; im=im*(1-k)+np.asarray(col)*k
    return im
K8=.86
def target(F,ks,hand=None,spokes=0.,spiral=0.,dots=(),wbase=PLUM,sbase=PLUM,yel=Yl,hot=None,sk=None):
    """a target in the window, stripes on the sheet; ks = how far each ring (1,2,4,8 inches, 8 is the rim) has been drawn, sk the same for the stripes"""
    w=np.ones((NT_,NT_,3))*wbase; h=np.ones((NT_,NT_,3))*sbase; sk=ks if sk is None else sk
    for i,(k,j) in enumerate(zip(ks,sk)):
        s0=math.log((1,2,4,8)[i]/8*K8); c=np.array(yel) if hot is None or hot==i else np.array(yel)*.62; 
        if k>0: q=aa(.017-np.abs(WR-math.exp(s0)),2./NT_)*(WT<=k*6.2832); w=w*(1-q[...,None])+c*q[...,None]
        if j>0: q=aa(.055-np.abs(SS-s0),SPX)*(SV>=1-j); h=h*(1-q[...,None])+c*q[...,None]
    if spokes>0:
        n=8; a=2*np.pi/n
        for i in range(n):
            u=np.clip(spokes*n-i,0,1); a0=i*a
            if u<=0: continue
            d=np.abs(np.mod(WT-a0+np.pi,2*np.pi)-np.pi)*WR; q=aa(.016-d,2./NT_)*(WR<u)*(np.abs(np.mod(WT-a0+np.pi,2*np.pi)-np.pi)<1.); w=w*(1-q[...,None])+np.array(yel)*q[...,None]; d=np.abs(ST-(a0 if i else .055)); q=aa(.055-d,SPX)*(SU<u); h=h*(1-q[...,None])+np.array(yel)*q[...,None]
    if spiral>0:
        # one turn of the spiral is one straight slanted line
        s_of=lambda th: -LS*.60*(1-th/6.2832)-.02; u=spiral*6.2832; d=np.abs(WS-s_of(WT))*WR; q=aa(.024-d*.93,2./NT_)*(WT<=u); w=w*(1-q[...,None])+np.array(yel)*q[...,None]; d=np.abs(SS-s_of(ST))*.93; q=aa(.075-d,SPX)*(ST<=u); h=h*(1-q[...,None])+np.array(yel)*q[...,None]
    if hand is not None:
        d=np.abs(np.mod(WT-hand+np.pi,2*np.pi)-np.pi); q=aa(.018-d*WR,2./NT_)*(d<1.)*(WR<.97); w=w*(1-q[...,None])+np.array((1,.98,.92))*q[...,None]; q=aa(.045-np.abs(ST-hand),SPX); h=h*(1-q[...,None])+np.array((1,.98,.92))*q[...,None]
    for x,y,c,k in dots:
        r=math.hypot(x,y); s0,t0=math.log(r),math.atan2(x,y)%(2*np.pi); q=aa(.045*k-np.hypot(WX-x,WY-y),2./NT_); w=w*(1-q[...,None])+np.array(c)*q[...,None]; q=aa(.16*k-np.hypot(SS-s0,ST-t0),SPX); h=h*(1-q[...,None])+np.array(c)*q[...,None]
    F.paint(WIN,win_img(w)); F.paint(SHEET,u8(h))
def warp_pic(F,im,k=1.):
    """any picture: in the window as it is, on the sheet as the map bends it"""
    P=np.asarray(im)[...,:3]; F.paint(WIN,P); r=np.exp(SS); x=((r*np.sin(ST)+1)/2*(NT_-1)).astype(int); y=((1-r*np.cos(ST))/2*(NT_-1)).astype(int); F.paint(SHEET,P[y.clip(0,NT_-1),x.clip(0,NT_-1)])
# ---- the two things to hang it on
def window(m,c,r,layer=WIN,R_=None,rim='#a85f3e',wd=.10):
    """a round window in a wooden frame, facing +z"""
    R_=np.eye(3) if R_ is None else R_; n=72; a=np.linspace(0,2*np.pi,n+1); P=np.r_[[(0,0,0)],np.c_[np.cos(a),np.sin(a),0*a]]*r; uv=np.r_[[(.5,.5)],np.c_[.5+.5*np.cos(a)*.999,.5+.5*np.sin(a)*.999]]; T=mat(c,R_)
    m.add(P,[(0,i,i+1) for i in range(1,n+1)],n=np.tile([0,0,1.],(n+2,1)),uv=uv,col=(1,1,1),layer=layer,emis=2,T=T)
    q=np.c_[np.cos(a),np.sin(a),0*a]*(r+wd*.55); P,F,N=tube(q,wd*.62,10,False); m.add(P,F,N,col=hexc(rim),T=T,layer=FLAT) if rim else None; m.add(*tube(np.c_[np.cos(a),np.sin(a),0*a+wd*.3]*np.array((r+.02,r+.02,1)),wd*.22,8,False)[:2],col=np.array(hexc(rim))*.62,T=T,layer=FLAT) if rim else None
def sheetm(m,c,h,layer=SHEET,R_=None,t=0.,wav=.03,w=None,rail=True,edge=PEACH,uv=(0,1),clips=True):
    """the sheet, hanging: h tall, h*LS/2pi wide"""
    R_=np.eye(3) if R_ is None else R_; w=w or h*LS/(2*np.pi); f=lambda u,v:((u-.5)*w,(v-.5)*h,wav*np.sin(u*9+t*1.3)*(1.15-v)+wav*.6*np.sin(v*7-t+u*3)*(1.1-v)); P,F,U=grid(f,22,22); T=mat(c,R_)
    tq=trimesh.Trimesh(P,F,process=False); m.add(P,F,n=np.asarray(tq.vertex_normals),uv=np.c_[uv[0]+(uv[1]-uv[0])*U[:,0],U[:,1]],col=(1,1,1),layer=layer,emis=2,T=T)
    n=24; E=[f(u,0*u) for u in [np.linspace(0,1,n)]]; u=np.linspace(0,1,n); o=np.ones(n); L=np.concatenate([np.c_[f(u,0*u)],np.c_[f(o,u)],np.c_[f(u[::-1],o)],np.c_[f(0*u,u[::-1])]]); P,F,N=tube(L,.045*h/4,8,False); m.add(P,F,N,col=edge,T=T,layer=FLAT)
    if rail:
        y=h/2+.16*h/4; cyl_(m,T,(-w/2-.3,y,0),(w/2+.3,y,0),.045*h/4,hexc('#5d3230')); [bx(m,T[:3,:3]@V((i-1.5)*w*.29,y-.08*h/4,0)+T[:3,3],(.10*h/4,.26*h/4,.12*h/4),hexc('#ffd670'),.01,R=R_,layer=FLAT) for i in range(4)] if clips else None
    return w
def cyl_(m,T,a,b_,r,c): q=Mesh(); cyl(q,a,b_,r,r,c,12,layer=FLAT); m.merge(q,T)
def txt(m,s,p,z,col=Yl,k=1.,R_=None,depth=None,emis=2,center=True):
    if k<.03: return
    q=Mesh(); addtext(q,s,(0,-z*.35,0),z,col,depth=depth or z*.12,emis=emis,center=center); m.merge(q,mat(p,R_,k))
pop=lambda t,t0,d=.28: float(back((t-t0)/d)) if t>t0 else 0.
def specks(d,t,n=60,seed=3,box=(13,7,-13,-5),col=PK2,k=.55,r=.035):
    r_=np.random.default_rng(seed)
    for i in range(n): p=V(r_.uniform(-box[0],box[0]),r_.uniform(-box[1],box[1]),r_.uniform(box[2],box[3])); p[1]+=.25*math.sin(t*.8+i); ico(d,p,r*(.8+.8*r_.random()),np.array(col)*k,1,emis=2)
def voidw(F,**k): w=World(F.R); w.kw={**VOID,**k}; w.light=dict(L=(-.2,.6,.8),center=(0,0,0),size=16); return w
def backdrop(d,z=-9.,layer=None,w=40,h=24,col=(1,1,1),c=(0,0)): P,F,U=grid(lambda u,v:(c[0]+(u-.5)*w,c[1]+(v-.5)*h,z+0*u),1,1); d.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=col,layer=-2 if layer is None else layer,emis=2)
SITK=dict(hip=(0,.60,-.02),chest=(0,.98,.02),headp=(0,1.305,.05),feet=((-.11,0,.40),(.11,0,.40)),sit=1,wr=((-.20,.74,.30),(.20,.74,.30)),hands=(((.1,-.1,1),(0,-1,0)),((-.1,-.1,1),(0,-1,0))))
def P3(m,p,yaw,sc=1.,**k): m.merge(hum(**k),mat(p,rot((0,1,0),yaw),sc)); return m
def S3_(m,p,yaw,sc=1.,**k): m.merge(hum(**{**SITK,**k}),mat(p,rot((0,1,0),yaw),sc)); return m
rd=lambda x,n=2: round(float(x),n)
class R3(Reel):
    def __init__(s,n,shots,lab=(),notes=()): s.n=n; s.dur=S3(n).dur; s.shots=sorted(shots,key=lambda q:q[0]); s.lab=list(lab); s.notes=notes
WK=dict(fit='tee',col='#ffc93c',col2='#3a4a78',hair='short',haircol='#3a2620',skin='b')      # the tiny worker in the brain
# ---- inside a head, seen from the side: a room with one small eye window at the left and the sheet at the back
HP=[(-3.05,-3.9),(-3.0,-2.95),(-3.55,-2.75),(-4.15,-2.35),(-4.05,-1.9),(-4.25,-1.65),(-4.10,-1.35),(-4.30,-1.10),(-4.25,-.75),(-4.95,-.45),(-4.85,-.15),(-4.35,.55),(-4.30,1.0),(-4.45,1.5),(-4.35,2.3),(-3.8,3.35),(-2.7,4.2),(-1.1,4.75),(.8,4.8),(2.6,4.35),(4.0,3.3),(4.75,1.9),(4.85,.4),(4.45,-1.1),(3.65,-2.2),(3.25,-3.0),(3.35,-3.9)]
@world
def world_inside(R):
    w=World(R); m=Mesh(); P=curve([(x,y,0) for x,y in HP],150)[:,:2]; hd_=Polygon(np.r_[P,[(3.6,-6.),(-3.2,-6.)]]).buffer(0); sk=hexc('#c98258')
    a=np.linspace(0,2*np.pi,90); rm=Polygon(np.c_[.42+3.62*np.sign(np.cos(a))*np.abs(np.cos(a))**.72,1.18+2.62*np.sign(np.sin(a))*np.abs(np.sin(a))**.80]).buffer(0); rm=rm.difference(shapely.geometry.box(-9,-9,9,-1.05)); w.rm=rm
    # the head: skin outside, bone, and the cut face
    def slab(pg,z0,z1,col,**k): t=trimesh.creation.extrude_polygon(pg,z1-z0); t.apply_translation((0,0,z0)); m.tm(t,col=col,angle=40,layer=FLAT,**k)
    slab(hd_.difference(rm.buffer(.52)),-3.2,.0,sk); slab(rm.buffer(.54).difference(rm.buffer(.30)),-3.2,.03,(1.,.95,.84)); slab(rm.buffer(.31).difference(rm),-3.2,.0,hexc('#e8876a'))
    hair=hd_.buffer(.16).intersection(Polygon([(-4.4,2.6),(-3.2,2.9),(-1.6,3.3),(.6,3.2),(2.4,2.2),(3.0,.4),(3.2,-1.6),(6,-1.8),(7,6),(-5,6.4)])).difference(rm.buffer(.52)); slab(hair,-3.25,.07,hexc('#3a2620'))
    b_=rm.buffer(.05); P_,F_=trimesh.creation.triangulate_polygon(b_,engine='earcut'); m.add(np.c_[P_,0*P_[:,0]-3.15],F_,n=np.tile([0,0,1.],(len(P_),1)),uv=np.zeros((len(P_),2)),col=hexc('#8a4a78'),layer=FLAT)
    r=np.random.default_rng(3)
    for i in range(11): y=-.6+.40*i; L=[(x,y+.10*math.sin(x*2.2+i*1.7),-3.10) for x in np.linspace(-3,4,40) if rm.buffer(-.15).contains(shapely.geometry.Point(x,y+.10*math.sin(x*2.2+i*1.7)))]; [m.add(*tube(L,.030,5)[:2],col=hexc('#733a66'),layer=FLAT)] if len(L)>4 else None
    bx(m,(.42,-1.13,-1.62),(6.6,.20,3.1),hexc('#c06a7a'),.02,layer=FLAT)
    # the eye, in its socket
    lat(m,[(0,0),(.10,.01)],(-4.35,.10,.1),(1,1,1),8) if False else None; ico(m,(-3.88,.18,-.16),(.56,.56,.56),(1,.98,.95),4,layer=FLAT); g_=norm(V(-1,0,.42)); ico(m,V(-3.88,.18,-.16)+g_*.40,(.24,.27,.24),hexc('#4a8fb0'),3,layer=FLAT); ico(m,V(-3.88,.18,-.16)+g_*.555,(.10,.13,.10),(.08,.05,.08),3,layer=FLAT); P,F,N=tube(curve([(-4.62,.58,.12),(-4.2,.80,.34),(-3.7,.72,.36),(-3.35,.45,.25)],16),.055,7); m.add(P,F,N,col=np.array(sk)*.75,layer=FLAT); P,F,N=tube(curve([(-4.75,1.02,.10),(-4.3,1.22,.12),(-3.75,1.08,.10)],12),.085,7); m.add(P,F,N,col=hexc('#3a2620'),layer=FLAT)
    w.add(m); w.wire=curve([(-3.42,.20,-.40),(-2.9,.55,-.55),(-2.0,1.95,-.9),(-.4,2.95,-1.2),(1.4,3.00,-1.25),(2.55,2.45,-1.3),(2.9,2.05,-1.35)],80)
    w.kw={**DAY,'ambLo':(.34,.26,.46),'ambHi':(.54,.42,.62),'sunC':(.98,.90,.86),'ds':9.,'bgA':hexc('#23305c'),'bgB':hexc('#3a4a86'),'fade':60.}; w.light=dict(L=(-.35,.62,.95),center=(0,1,0),size=16); return w
def wire(d,w,t,lev=1.,n=9,col=Yl):
    """the cable from the eye, with light running along it; lev 0..1 how much gets sent"""
    P,F,N=tube(w.wire,.085,9); d.add(P,F,N,col=hexc('#5a4a86'),layer=FLAT); L=len(w.wire)
    for i in range(n):
        if (i*.618)%1>lev: continue
        u=(t*.32+i/n)%1; k=int(u*(L-1)); ico(d,w.wire[k],.15,np.array(col)*(1. if lev>.5 else .75),2,emis=2)
IS=(2.55,.72,-1.45); IY=-.62      # where the sheet hangs in there, and which way it's turned
def insheet(d,t,h=2.9,**k): return sheetm(d,IS,h,R_=rot((0,1,0),IY),t=t,wav=.02,w=2.35,**k)

KID=dict(fit='tee',col='#3f7fd0',col2='#d8402f',hair='bun',haircol='#7a3f2c',skin='d',shoe='#fff4de')

_l26=WORLDS['lab26']
def lab26b(R):
    """the 1920s lab with its right hand wall, and a little more light"""
    w=_l26(R); m=Mesh(); P,F,U=grid(lambda u,v:(3.6+0*u,3.8*v,3.4-6.0*u),1,1); m.add(P,F,n=np.tile([-1.,0,0],(4,1)),uv=U,col=np.array(hexc('#5f7a5a'))*.92); bx(m,(3.56,.6,.4),(.06,1.2,6.),hexc('#6a4030'),.0); bx(m,(3.54,1.22,.4),(.12,.08,6.),hexc('#5a3428'),.0); [bx(m,(3.52,.6,-2.1+.8*i),(.03,.9,.62),hexc('#7a4a38'),.01) for i in range(7)]; w.add(m); w.kw={**w.kw,'ambLo':(.32,.30,.46),'ambHi':(.50,.47,.58)}; return w
WORLDS['lab26']=lab26b
def flat_txt(m,s,p,z,col,k=1.,R_=None):
    """printed letters, no thickness"""
    if k<.03: return
    ms,w_=text3d(s,z,.01); q=Mesh(); o=newid()
    for t in ms:
        n=t.face_normals[:,2]>.5; f=trimesh.Trimesh(t.vertices,t.faces[n],process=True); f.apply_translation((-w_/2,-z*.35,-.01)); q.tm(f,col=col,oid=o,emis=2)
    m.merge(q,mat(p,R_,k))
