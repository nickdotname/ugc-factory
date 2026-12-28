"""The parts box: things worth reusing in any video. `from parts import *` gives you the whole engine too.
Coordinates: x right, y up, z toward the camera. People are about 1.7 tall and face +z. Every shot is a function shot(F,t,T,D):
F draws, t is seconds into the shot, T seconds into the scene, D how long the shot lasts. It returns F.go(world,eye,look_at,angle,[(mesh,casts_shadow),...])."""
from tkit import *
import film as fm
# ---- empty space, and small things that fill it
VOID=dict(DAY,bgA=(.030,.034,.085),bgB=(.012,.014,.04),vig=.35,ds=7.,ink=(.010,.012,.03),fade=80.)
def void(F,tint=None,L=(-.35,.55,.75)):
    w=World(F.R); w.kw=dict(VOID); w.light=dict(L=L,center=(0,1,0),size=9)
    if tint: w.kw.update(bgA=tint,bgB=tuple(np.array(tint)*.42))
    return w
def wire(m,f,x0=-9,x1=9,n=420,w=.040,z=0.,mir=.0,col=GR):
    x=np.linspace(x0,x1,n); y=f(x); P=np.c_[x,y,0*x+z]; line3(m,P,w,col)
    if mir: Q=P.copy(); Q[:,1]=-Q[:,1]-mir; line3(m,Q,w*1.2,np.array(col)*.13)
def dust(m,n=60,seed=2,t=0.,col=(.22,.34,.26),box=(9,4,-9,-2)):
    r=np.random.default_rng(seed)
    for i in range(n): ico(m,(r.uniform(-box[0],box[0]),r.uniform(-box[1],box[1])+.15*math.sin(t*.6+i),r.uniform(box[2],box[3])),.012+.018*r.random(),col,1,emis=2)
def poof(m,c,u,r=.9,n=20,col=(.96,.93,.88)):
    if not 0<=u<1: return
    q=np.random.default_rng(int(abs(c[0]*10))+3)
    for i in range(n): a=i*2.4; d=V(math.cos(a),math.sin(a)*.85,q.uniform(-.3,.5))*math.sqrt((i+.5)/n); ico(m,np.asarray(c)+d*r*(.45+.75*eo(u))+V(0,.25*u,0),(.34*(1-u)**.8+.01)*q.uniform(.6,1.25),col,2,layer=FLAT)
def splitf(F,a,b_,k=1.,sh=.05,cx=.25):
    """two pictures side by side, a leaning paper-coloured line between; k slides the line in"""
    H_,W_=a.shape[:2]; y=np.arange(H_)[:,None]; x=np.arange(W_)[None]; e=W_*.5+W_*sh*(.5-y/H_)*2; dx=int(W_*cx); A_=np.roll(a,-dx,1); B_=np.roll(b_,dx,1); o=np.where((x<e)[...,None],A_,B_); lw=W_*.0045*k; q=np.clip(lw-np.abs(x-e)+.5,0,1)[...,None]; return (o*(1-q)+np.array((255,247,232))*q).astype('u1')
# ---- hands, stages, fire, studio things
def bighand(m,p,fd,pn,sc,skin='d',curl=.3,sleeve='#5d3230',left=False,arm=3.2):
    """one hand at scale sc, palm centre at p, fingers along fd, palm facing pn; arm runs back out of frame"""
    from human import SKINS
    p,fd,pn=V(*p),norm(V(*fd)),V(*pn); pn=norm(pn-fd*(pn@fd)); x=np.cross(fd,pn)*(-1 if left else 1); sk=np.array(SKINS[skin]); g=handmesh(curl,.10); A_,F_=g.arr(); A_=A_.copy(); k=np.abs(A_[:,8:11]-np.array(SK)).max(1)<.02 if A_.shape[1]>11 else np.ones(len(A_),bool); A_[k,8:11]=sk; A_[~k,8:11]=np.clip(sk*1.22,0,1); R_=np.c_[x,fd,pn]; A_[:,:3]=A_[:,:3]@R_.T*sc+p; A_[:,3:6]=A_[:,3:6]@R_.T
    if left: F_=F_[:,::-1]
    m.v.append(A_.astype('f4')); m.f.append((F_+m.n).astype('u4')); m.n+=len(A_); b_=p-fd*.11*sc; P,F=loft([b_+fd*.02*sc,b_-fd*.05*sc],[.036*sc,.036*sc],[.030*sc,.030*sc],x,18); m.add(P,F,col=(1.,.95,.86),layer=FLAT); P,F=loft([b_-fd*.03*sc,b_-fd*.2*sc,b_-fd*arm*.3*sc],[.046*sc,.055*sc,.075*sc],[.040*sc,.05*sc,.07*sc],x,20); m.add(P,F,col=hexc(sleeve),layer=FLAT)
def dash(d,a,b_,r,t,n=None):
    a,b_=V(*a),V(*b_); L=np.linalg.norm(b_-a); n=n or max(3,int(L/.55)); o=(t*.5)%1
    for i in range(n+1):
        u0=(i-1+o)/n; u1=u0+.55/n; u0,u1=max(u0,0),min(u1,1)
        if u1>u0: P,F,N=tube([a+(b_-a)*u0,a+(b_-a)*u1],r,6); d.add(P,F,N,col=CY,emis=1)
def stage(R,c1,c2,fc,tr='#ffc93c'):
    """a plain striped stage"""
    w=World(R); m=Mesh(); m.add([(-14,0,-4),(14,0,-4),(14,0,9),(-14,0,9)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-14,-4),(14,-4),(14,9),(-14,9)])*.25,col=fc,layer=6)
    for i in range(24): bx(m,(-13.8+1.2*i,5,-4.05),(1.2,10,.1),hexc(c1) if i%2 else hexc(c2),.0,layer=FLAT)
    bx(m,(0,.12,-3.9),(28,.24,.12),hexc(tr),.0,layer=FLAT); w.add(m); w.kw={**DAY,'ambLo':(.34,.30,.56),'ambHi':(.54,.48,.70),'sunC':(1.1,.98,.92),'ds':8.,'bgA':(.2,.12,.3),'bgB':(.2,.12,.3),'TR':0.}; w.light=dict(L=(-.45,.75,.7),center=(0,1.5,0),size=24); return w
def flame(m,c,s,t):
    """a drawn flame: tongues that lick, hot in the middle"""
    for k,(q,col) in enumerate(((1.,(1.,.42,.10)),(.66,(1.,.70,.18)),(.36,(1.,.95,.62)))):
        for j,(dx,h) in enumerate(((0,1.),(-.16,.62),(.17,.70))):
            if k==2 and j: continue
            n=9; u=np.linspace(0,1,n); hh=h*(1+.14*math.sin(t*13+j*2)); y=u*s*1.15*q*hh; sw=(np.sin(t*11+u*4.5+j*2)*.13+dx*(1-.3*u))*s*u**.8; p=np.c_[sw,y,0*u]+np.asarray(c)+V(0,-.05*s,.16*k*s+.05*j*s); P,F,N=tube(p,s*q*(.30 if j==0 else .20)*np.sin(np.pi*np.clip(u*.84+.16,0,1))**.8+.002,10); m.add(P,F,N,col=col,emis=2,oid=77.+k)
def mic30(m,c,h=1.35,R0=.16):
    c=V(*c); cyl(m,c,c+V(0,h,0),.020,.018,(.25,.22,.28),10,layer=FLAT); lat(m,[(0,0),(.24,0),(.22,.04),(0,.06)],c,(.25,.22,.28),24,layer=FLAT); ring(m,c+V(0,h+R0,0),R0,.016,(0,0,1),hexc('#c9a24a'),32); lat(m,[(0,-.05),(R0*.62,-.05),(R0*.66,0),(R0*.62,.05),(0,.05)],c+V(0,h+R0,0),(.80,.80,.86),28,R=rot((1,0,0),np.pi/2),layer=FLAT); [m.add(*tube([c+V(0,h+R0,0)+V(math.cos(a),math.sin(a),0)*R0*.66,c+V(0,h+R0,0)+V(math.cos(a),math.sin(a),0)*R0],.004,4)[:2],col=(.8,.8,.86),layer=FLAT) for a in np.linspace(.4,6.7,9)[:-1]]
def knobm(d,c,r,a,R_=None,col='#4a3a50'):
    """a big knob, turned to angle a, with a scale around it"""
    R_=np.eye(3) if R_ is None else R_; c=V(*c); Rk=R_@rot((1,0,0),np.pi/2); lat(d,[(0,0),(r,0),(r,.12*r),(r*.86,.22*r),(r*.82,.80*r),(r*.72,.90*r),(0,.90*r)],c,hexc(col),44,R=Rk,layer=FLAT,gloss=.6)
    for i in range(28): b_=i*2*np.pi/28; bx(d,c+R_@V(.84*r*math.cos(b_),.84*r*math.sin(b_),.48*r),(.06*r,.06*r,.56*r),np.array(hexc(col))*.7,.0,R=R_@rot((0,0,1),b_),layer=FLAT)
    v=V(math.sin(a),math.cos(a),0); bx(d,c+R_@(v*.42*r+V(0,0,.91*r)),(.10*r,.56*r,.05*r),(1,.96,.86),.0,R=R_@rot((0,0,1),-a),layer=FLAT)
    for i in range(11): b_=-2.4+4.8*i/10; g=V(math.sin(b_),math.cos(b_),0); on=b_<=a+.05; bx(d,c+R_@(g*1.24*r),(.07*r,(.20 if i%5==0 else .12)*r,.05*r),CY if on else (.95,.90,.80),.0,R=R_@rot((0,0,1),-b_),layer=FLAT,emis=2 if on else 0)
def balloonm(d,c,r,col='#ee3b30'):
    t=np.linspace(0,np.pi,26); R_=np.sin(t)*(1-.10*np.cos(t))*r*.92; y=-np.cos(t)*r*1.05; y=np.where(y<0,y*1.12,y); lat(d,np.c_[R_,y],c,hexc(col),40,angle=80,layer=FLAT,gloss=.9); lat(d,[(0,-1.18*r),(.05*r,-1.17*r),(.12*r,-1.33*r),(0,-1.30*r)],c,np.array(hexc(col))*.8,14,layer=FLAT)
def glassbox(d,c,sz,col=hexc('#8fd8ee')):
    a=V(*sz)/2
    for i in (-1,1):
        for j in (-1,1): 
            for ax in range(3): o=[0,0,0]; k=[q for q in range(3) if q!=ax]; o[k[0]]=i*a[k[0]]; o[k[1]]=j*a[k[1]]; L=[.07]*3; L[ax]=sz[ax]+.07; bx(d,V(*c)+V(*o),L,col,.01,layer=FLAT)
# ---- shared parts of the synth video
rd=lambda x,n=2: round(float(x),n)
pop=lambda t,t0,d=.28: float(back((t-t0)/d)) if t>t0 else 0.
LG=(1,.98,.93); BRS=hexc('#e0a838'); RD=hexc('#d8402f'); NAVY=hexc('#2a3f66')
def txt(m,s,p,z,col=Yl,k=1.,R_=None,depth=None,emis=2,center=True):
    if k<.03: return
    q=Mesh(); addtext(q,s,(0,-z*.35,0),z,col,depth=depth or z*.12,emis=emis,center=center); m.merge(q,mat(p,R_,k))
def P3(m,p,yaw,sc=1.,**k): m.merge(hum(**k),mat(p,rot((0,1,0),yaw),sc)); return m
SITK=dict(hip=(0,.60,-.02),chest=(0,.98,.02),headp=(0,1.305,.05),feet=((-.11,0,.40),(.11,0,.40)),sit=1,wr=((-.20,.74,.30),(.20,.74,.30)),hands=(((.1,-.1,1),(0,-1,0)),((-.1,-.1,1),(0,-1,0))))
def loc(p,yaw,q): return tuple(np.round(rot((0,1,0),yaw).T@(V(*q)-V(*p)),2))      # a world point as a person at p facing yaw sees it
def gwire(m,P,w=.045,k=1.): Pt,F,N=tube(P,w,8); m.add(Pt,F,N,col=np.array(GR)*k,emis=2)
def pulses(m,P,t,n=5,v=.4,r=.09,col=(.93,1.,.80)):
    """beads of light running along a wire"""
    L=len(P)
    for i in range(n): u=(t*v+i/n)%1; ico(m,P[int(u*(L-1))],r,col,2,emis=2)
def jack(m,p,d,s=1.,col=GR):
    """a plug: metal tip pointing along d"""
    p,d=V(*p),norm(V(*d)); cyl(m,p-d*.34*s,p,.075*s,.075*s,(.16,.13,.20),12,layer=FLAT); cyl(m,p,p+d*.16*s,.040*s,.040*s,(.86,.88,.90),12,layer=FLAT); ico(m,p+d*.19*s,.044*s,(.86,.88,.90),2,layer=FLAT); ring(m,p-d*.05*s,.077*s,.012*s,d,col,20)
def bigknob(m,c,r,a,col='#2a2438',ticks=11,R_=None,scale=True):
    """a big dial, facing +z; a is the angle from straight up, clockwise"""
    R_=np.eye(3) if R_ is None else R_; c=V(*c); q=Mesh(); lat(q,[(0,0),(r,0),(r*.97,r*.38),(r*.80,r*.46),(0,r*.46)],(0,0,0),hexc(col),40,R=rot((1,0,0),np.pi/2),layer=FLAT)
    for i in range(24): b_=a+i*2*np.pi/24; bx(q,(r*.985*math.sin(b_),r*.985*math.cos(b_),r*.18),(r*.05,r*.05,r*.34),np.array(hexc(col))*1.35,.0,R=rot((0,0,1),-b_),layer=FLAT)
    d=V(math.sin(a),math.cos(a),0); bx(q,d*r*.50+V(0,0,r*.47),(r*.10,r*.60,.03*r),CRM,.0,R=rot((0,0,1),-a),layer=FLAT)
    if scale:
        for i in range(ticks): b_=-2.4+4.8*i/(ticks-1); bx(q,(r*1.28*math.sin(b_),r*1.28*math.cos(b_),.01),(r*.045,r*.17,.02*r),INKP,.0,R=rot((0,0,1),-b_),layer=FLAT)
    m.merge(q,mat(c,R_))
def oscbox(m,c,a,s=1.,yaw=0.,col='#7fa39a'):
    """a lab tone maker: one big knob, one little window"""
    q=Mesh(); bx(q,(0,.62,-.35),(1.5,1.24,.7),hexc(col),.04,layer=FLAT); bx(q,(0,.62,.005),(1.38,1.12,.03),(.93,.90,.80),.02,layer=FLAT); bigknob(q,(0,.50,.02),.27,a); bx(q,(0,1.02,.02),(.62,.18,.03),(.20,.16,.24),.0,layer=FLAT); bx(q,(-.25+.50*(a+2.4)/4.8,1.02,.04),(.02,.16,.02),(1.,.45,.3),.0,emis=2); [ico(q,(sx*.60,y,.02),(.035,.035,.02),(.5,.48,.5),1,layer=FLAT) for sx in(-1,1) for y in(.14,1.10)]; [bx(q,(sx*.55,.03,-.35),(.16,.08,.5),INKP,.0) for sx in(-1,1)]; m.merge(q,mat(c,rot((0,1,0),yaw),s))
def reelm(m,c,r,a,full=.8,col='#c9ccd0',R_=None):
    q=Mesh(); lat(q,[(0,0),(r,0),(r,.02),(0,.02)],(0,0,0),hexc(col),40,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(q,[(r*.25,.02),(r*full,.02),(r*full,.09),(r*.25,.09)],(0,0,0),hexc('#7a4326'),40,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(q,[(0,.02),(r*.27,.02),(r*.27,.11),(0,.11)],(0,0,0),hexc(col),30,R=rot((1,0,0),np.pi/2),layer=FLAT)
    for k in range(3): b_=a+k*2.0944; bx(q,(r*.62*math.cos(b_),r*.62*math.sin(b_),.10),(r*.72,r*.16,.02),np.array(hexc(col))*1.05,.0,R=rot((0,0,1),b_),layer=FLAT)
    ico(q,(0,0,.11),(r*.09,r*.09,.03),RD,2,layer=FLAT); m.merge(q,mat(c,R_))
def deck(m,c,t,s=1.,yaw=0.,v=1.,rec=True):
    """a tape recorder standing up"""
    q=Mesh(); bx(q,(0,.75,-.22),(1.9,1.5,.44),hexc('#5a6f7a'),.04,layer=FLAT); bx(q,(0,.75,.005),(1.78,1.38,.02),(.86,.86,.82),.02,layer=FLAT); reelm(q,(-.46,1.02,.02),.38,-t*1.7*v,.75); reelm(q,(.46,1.02,.02),.38,-t*2.4*v,.5); P=curve([(-.46-.28,1.02,.07),(-.50,.42,.07),(0,.36,.07),(.50,.42,.07),(.46+.19,1.02,.07)],10); Pt,F,N=tube(P,.014,5); q.add(Pt,F,N,col=hexc('#7a4326'),layer=FLAT); bx(q,(0,.40,.05),(.44,.18,.10),(.30,.28,.34),.02,layer=FLAT); [bx(q,(-.4+.2*i,.15,.03),(.13,.09,.05),RD if i==4 else (.25,.22,.28),.01,layer=FLAT) for i in range(5)]
    if rec: ico(q,(.70,.40,.03),(.05,.05,.03),(1,.25,.2),2,emis=2)
    m.merge(q,mat(c,rot((0,1,0),yaw),s))
def board3(m,s,c,z,col=LG,back='#2a2438',R_=None,pad=.35):
    """a number on a dark plate"""
    w=letters(s.replace(' ','i'),z)[1]+z*.9; q=Mesh(); bx(q,(0,0,-.05),(w,z*1.55,.08),hexc('#e0a838'),.02,layer=FLAT); bx(q,(0,0,-.01),(w-.10,z*1.55-.10,.04),hexc(back),.01,layer=FLAT); txt(q,s,(0,0,.03),z,col,depth=.03); m.merge(q,mat(c,R_))
WI=[0,2,4,5,7,9,11]
def keyx(k,octv=2,w=.082):
    """x of a key on kbd() from its number, and whether it's black"""
    nw=7*octv+1; o,r=divmod(k,12); b=r in(1,3,6,8,10); i=WI.index(r-1 if b else r)+7*o; return -nw*w/2+w*(i+.5)+(w/2 if b else 0),b
def upright(m,p,yaw=0.,s=1.,col='#6a3a26',press={}):
    """an upright piano seen from the player's side; keys stick out toward +z"""
    q=Mesh(); bx(q,(0,.62,-.22),(1.56,1.24,.46),hexc(col),.02,layer=6); bx(q,(0,1.26,-.22),(1.64,.05,.54),np.array(hexc(col))*1.15,.01,layer=6); bx(q,(0,.66,.16),(1.50,.09,.40),hexc(col),.01,layer=6); [bx(q,(sx*.72,.66,.18),(.10,.16,.42),np.array(hexc(col))*1.1,.01,layer=6) for sx in(-1,1)]; [bx(q,(sx*.72,.31,.30),(.08,.62,.08),np.array(hexc(col))*.9,.01,layer=6) for sx in(-1,1)]; bx(q,(0,.98,.03),(1.1,.38,.03),np.array(hexc(col))*1.2,.01,layer=6); kbd(q,mat((0,.715,.34)),2,press,w=.088,L=.26,body=False); [cyl(q,(sx*.08,.05,.02),(sx*.08,.04,.16),.02,.03,BRS,8,layer=FLAT) for sx in(-1,1)]; m.merge(q,mat(p,rot((0,1,0),yaw),s))
def bnote(m,c,r,k=1.,col=CY,el=1.): 
    if k>.03: ico(m,c,(r*k*el,r*k,r*k),col,3,emis=1)
# ---- plain rooms: F.world('teal') and so on
def _st(nm,a,b_,c,**kw):
    def f(R): w=stage(R,a,b_,c); w.kw.update(kw); return w
    WORLDS[nm]=f
_st('teal','#1f5f66','#246c73',(.50,.60,.62)); _st('brick','#9a3f38','#a84a40',(.62,.44,.42)); _st('mustard','#d99a34','#e2a542',(.72,.52,.44)); _st('indigo','#2c3a78','#334488',(.46,.46,.66)); _st('leaf','#3d6f4a','#477c54',(.56,.56,.46)); _st('rose','#8a3f62','#97496d',(.62,.44,.54))
# ---- a scene: shots start at the words they hang on and run until the next one
class Scene(Reel):
    """Scene(S(2),[(0,first_shot),(W('some words')-.14,second_shot)],lab=[(from,to,'big yellow word','small white line')])"""
    def __init__(s,clock,shots,lab=(),notes=()): s.n=clock.n; s.clock=clock; s.dur=clock.dur; s.shots=sorted(shots,key=lambda q:q[0]); s.lab=list(lab); s.notes=notes; assert s.shots[0][0]<=0,'the first shot has to start at 0'
