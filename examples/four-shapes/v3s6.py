"""Scene 6: Why stripes?"""
from v3 import *
from v3s4 import rig,CWN,CSH
from v3s5 import dimk,helper
from scipy.ndimage import gaussian_filter
s=S3(6); W=s.w
def why(F,t,T,D):
    """stripes on the sheet, and nobody in there knows why"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); wire(d,w,t,0.,0); g=pat('stripes',SS,ST,SPX,A=9.,ph=.25*t); F.paint(SHEET,u8(g)); insheet(d,t); k=ss(W('STRIPES')-.4-(T-t),W('STRIPES')+.1-(T-t),q); P3(m,(.55,-1.02,-.9),1.05,1.25,**WK,wr=((-.26,.92,.12),tuple(rd(v) for v in lerp((.26,.92,.12),(.16,1.74+.02*math.sin(q*12),-.02),k))),hands=(None,((-.6,.6,-.2),(0,-.5,-1))) if k>.5 else None,elb=((-.8,-.7,-.35),(1.,.2,-.1)),hd=(rd(.15*math.sin(q*1.2)),-.18),mouth=.2,wide=.4); e=lerp((-.9,.9,9.8),(.9,.75,6.6),eo(t/D)); im=F.go(w,e,lerp((.2,.7,-.5),(1.3,.55,-1),eo(t/D)),42,[(m,True),(d,False)]); return im
TUR=dict(fit='suit',col='#5a6a5a',col2='#4a4638',hair='short',haircol='#2a1c1a',skin='d',tie='#8a3f2f',shirt='#f4f0e4')
@world
def world_office(R):
    """a plain study, 1952"""
    w=World(R); m=Mesh(); m.add([(-6,0,-3.4),(6,0,-3.4),(6,0,5),(-6,0,5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-6,-3.4),(6,-3.4),(6,5),(-6,5)])*.35,col=(.74,.56,.46),layer=6)
    for i in range(30): bx(m,(-5.8+.4*i,2.1,-3.43),(.4,4.2,.06),hexc('#c8b070') if i%2 else hexc('#d2ba7c'),.0,layer=FLAT)
    bx(m,(0,.14,-3.38),(12,.28,.06),hexc('#8a5a3a'),.0); x=1.7; bx(m,(x,2.15,-3.42),(1.8,1.7,.08),hexc('#a8d8e8'),.0,emis=2); ico(m,(x-.35,1.62,-3.36),(.50,.32,.03),hexc('#7fae6a'),2,emis=2); ico(m,(x+.42,1.60,-3.36),(.46,.42,.03),hexc('#6f9e60'),2,emis=2); fr=(1,.97,.9); [bx(m,a,b_,fr,.01) for a,b_ in(((x,1.27,-3.30),(2.05,.10,.24)),((x,3.03,-3.34),(1.95,.10,.12)),((x-.92,2.15,-3.34),(.10,1.8,.12)),((x+.92,2.15,-3.34),(.10,1.8,.12)),((x,2.15,-3.35),(.06,1.7,.06)),((x,2.15,-3.35),(1.8,.06,.06)))]
    # shelf with books, a coat, a calendar page
    r=np.random.default_rng(5); C=['#a8504a','#4a6a8a','#6a8a5a','#c89a4a','#6a4a6a','#e0d0a8']
    for y in(1.15,1.75,2.35,2.95):
        bx(m,(-3.0,y,-3.2),(2.4,.06,.40),hexc('#7a4a30'),.0); x0=-4.1
        while x0<-1.95: b_=r.uniform(.07,.15); h=r.uniform(.30,.46); bx(m,(x0+b_/2,y+.03+h/2,-3.18),(b_*.92,h,.28),hexc(C[r.integers(6)]),.0,layer=FLAT); x0+=b_+(.12 if r.random()<.08 else 0)
    [bx(m,(a,1.9,-3.2),(.07,2.6,.42),hexc('#7a4a30'),.0) for a in(-4.22,-1.78)]; bx(m,(-.55,2.35,-3.38),(1.35,1.0,.05),hexc('#8a5a3a'),.01); bx(m,(-.55,2.35,-3.35),(1.23,.88,.04),hexc('#2f4a44'),.0,layer=FLAT); [ring(m,(-.90+.34*i,2.35+.10*(-1)**i,-3.32),.12,.008,(0,0,1),(.86,.92,.88),26) for i in range(3)]; [m.add(*tube([(-.98+.0+.05*i+.34*2,2.27,-3.32),(-.98+.05*i+.34*2,2.42,-3.32)],.007,4)[:2],col=(.86,.92,.88),emis=2) for i in range(4)]
    bx(m,(0,.76,.35),(3.0,.08,1.15),hexc('#9a6040'),.01,layer=6); [bx(m,(a,.37,.35),(.5,.74,1.0),hexc('#7a4a30'),.02) for a in(-1.2,1.2)]; bx(m,(-.05,.81,.45),(.42,.02,.56),(1,.98,.9),.0,R=rot((0,1,0),.1),layer=FLAT); bx(m,(.48,.81,.35),(.40,.02,.54),(1,.98,.9),.0,R=rot((0,1,0),-.2),layer=FLAT); lat(m,[(0,0),(.11,0),(.09,.02),(.02,.03),(.02,.34),(0,.34)],(-1.05,.80,.05),hexc('#c9a24a'),18); lat(m,[(.17,.28),(.09,.42),(.03,.44)],(-1.05,.80,.05),hexc('#2f8f6a'),24); CUPB(m,(1.05,.80,.25))
    bx(m,(-.15,.44,1.50),(.52,.06,.50),hexc('#7a4a30'),.01); [bx(m,(-.15+a*.22,.21,1.5+b_*.2),(.05,.42,.05),hexc('#7a4a30'),.0) for a in(-1,1) for b_ in(-1,1)]; [bx(m,(-.15+a*.22,.78,1.73),(.05,.62,.05),hexc('#7a4a30'),.0) for a in(-1,1)]; [bx(m,(-.15,y,1.73),(.46,.07,.035),hexc('#7a4a30'),.0) for y in(.78,1.02)]
    w.add(m); w.zb=w.add(zebra_body()); w.kw={**DAY,'ambLo':(.38,.34,.48),'ambHi':(.60,.54,.60),'sunC':(1.10,1.0,.84),'ds':6.,'bgA':(.5,.4,.3),'bgB':(.5,.4,.3)}; w.light=dict(L=(.45,.72,.60),center=(0,1,0),size=15); return w
def CUPB(m,p): lat(m,[(0,0),(.04,0),(.055,.09),(.05,.09),(.036,.01),(0,.01)],p,(1,.98,.92),18,layer=FLAT); m.add(*tube(curve([V(*p)+V(.05,.075,0),V(*p)+V(.088,.06,0),V(*p)+V(.045,.025,0)],8),.008,6)[:2],col=(1,.98,.92),layer=FLAT)
def zebra_at(w,m,x,q,turn=0.,z=-1.55,sc=1.15,walk=1.):
    """walks to the left; behind the desk nobody sees that the legs barely move"""
    bob_=.03*abs(math.sin(q*5))*walk; R_=rot((0,1,0),math.pi); w.zb.M=mat((x,bob_,z),R_,sc); hp=V(x,bob_,z)+R_@V(.93,1.71+.02*math.sin(q*5),0)*sc; m.merge(zebra_head(mouth=q+.01 if walk<.5 else 0.,ear=.5*math.sin(q*4)),mat(hp,rot((0,1,0),-math.pi/2+turn*1.45)@rot((1,0,0),.10),1.12*sc)); a=V(x,bob_,z)+R_@V(-.78,1.12,0)*sc; P,F_,N=tube(curve([a,a+V(.2,-.28,.05),a+V(.18+.10*math.sin(q*5),-.6,.08)],10),.022,6); m.add(P,F_,N,col=(.98,.95,.9),layer=FLAT); ico(m,a+V(.18+.10*math.sin(q*5),-.65,.08),(.04,.12,.04),(.13,.10,.15),2,layer=FLAT)
def enters(F,t,T,D):
    """That's where the zebra comes in"""
    w=F.world('office'); q=two(t); m=Mesh(); x=lerp(5.2,2.1,ss(-.2,D+.2,t)).item(); zebra_at(w,m,x,q,.0); S3_(m,(-.15,.02,1.45),math.pi,**TUR,wr=((-.20,.86,.52),(.20,.86,.52)),hd=(rd(-.1),.22)); e=lerp((2.0,1.75,5.2),(1.3,1.7,4.7),t/D); return F.go(w,e,(.8,1.35,-.5),46,[(m,True)])
def watches(F,t,T,D):
    """he watches it go past"""
    w=F.world('office'); q=two(t); m=Mesh(); u=t/D; x=lerp(2.2,-2.0,u).item(); zebra_at(w,m,x,q,.0 if q<2.2 or q>3.4 else 1.,walk=1. if q<2.1 or q>3.5 else 0.); a=math.atan2(x-.0,3.0); S3_(m,(-.15,.02,1.45),math.pi,**TUR,wr=((-.20,.86,.52),(.20,.86,.52)),hd=(rd(-a*1.2),rd(-.02))); e=lerp((-.9,1.75,4.4),(-1.3,1.7,3.9),u); return F.go(w,e,lerp((.2,1.4,-.5),(-.4,1.4,-.6),u),46,[(m,True)])
def cellpat():
    """a real reaction of the go and stop kind, run on the skin of a ball"""
    n=2600; i=np.arange(n)+.5; y=1-2*i/n; a=i*2.399963; r=np.sqrt(1-y*y); P=np.c_[r*np.cos(a),y,r*np.sin(a)]; D_=np.arccos(np.clip(P@P.T,-1,1)); s1,s2=.082,.164; K=np.exp(-(D_/s1)**2/2); K/=K.sum(1)[:,None]; K2=np.exp(-(D_/s2)**2/2); K2/=K2.sum(1)[:,None]; M=K-K2; u=np.random.default_rng(3).normal(size=n)*.02+.02*np.sin(P[:,0]*14+3*P[:,1]); H_=[u.copy()]
    for k in range(60): u=np.clip(u+.9*(np.tanh(9*(M@u)*1.)-u*.55),-1,1); H_.append(u.copy())
    return P,H_
def ball(F,t,T,D):
    """a plain ball of cells gets stripes"""
    if not hasattr(F,'cells'): F.cells=cellpat()
    P,H_=F.cells; w=F.world('ochre'); q=two(t); d=Mesh(); T0=T-t; k=W('could end up')-T0-.35; f=np.clip((t-k)/1.5,0,1)*59; i=int(f); u=H_[i]*(1-(f-i))+H_[min(i+1,60)]*(f-i); pl=np.array((1.,.93,.80)); b_=np.array((.16,.10,.16)); g=(.5+.5*np.tanh(u*5))*min(1,f/12); pop_=1+.05*math.exp(-max(0,t-k)*3)*math.sin(t*20)*(t>k)
    ic=trimesh.creation.icosphere(1); V0,F0=ic.vertices,ic.faces; nv=len(V0); R_=rot((0,1,0),t*.45)@rot((1,0,0),.35); C=(P@R_.T); vis=C[:,2]>-.35; idx=np.flatnonzero(vis); a=np.zeros((len(idx)*nv,15),'f4'); c=C[idx]*1.42*pop_; a[:,:3]=(c[:,None]+V0[None]*.072).reshape(-1,3)+V(0,2.0,0); a[:,3:6]=np.tile(V0,(len(idx),1)); col=pl*(1-g[idx])[:,None]+b_*g[idx][:,None]; a[:,8:11]=np.repeat(col*(.94+.06*((idx*7)%5)/4)[:,None],nv,0); a[:,11]=np.repeat(idx+6000,nv); a[:,12]=-2; d.v=[a]; d.f=[(F0[None]+np.arange(len(idx))[:,None,None]*nv).reshape(-1,3).astype('u4')]; d.n=len(a); ico(d,(0,2.0,0),1.40*pop_,(.8,.70,.6),3,layer=FLAT)
    lat(d,[(0,0),(.7,0),(.55,.14),(.34,.45),(.42,.55),(0,.55)],(0,0,0),hexc('#7a4a34'),32,layer=FLAT); e=lerp((.5,2.15,6.0),(0,2.1,5.2),t/D); return F.go(w,e,(0,1.85,0),40,[(d,True)],ds=6.)
def rivals(F,t,T,D):
    """two of them, and they don't get along"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; h=W('FIGHTING')-T0-.05; u=ss(.35,1.1,t)-.0; pu=math.sin(max(0,t-h)*7.)*.16*(t>h); G,R_=hexc('#58b86a'),hexc('#e0523a')
    for sg,c,r_,nm in((-1,G,.72,'GO'),(1,R_,.92,'STOP')):
        x=sg*(lerp(4.6,1.28 if sg<0 else 1.40,back(np.clip((t-.1-.25*(sg>0))/.7,0,1))).item()-(.42*ss(h-.18,h,t)))+pu; y=r_+.02+.10*abs(math.sin(q*6))*(t<h); sq=1-.10*ss(h-.05,h+.1,t); c0=V(x,y,.3); ico(m,c0,(r_*sq,r_*(2-sq),r_),c,4,layer=FLAT); f=-sg
        for e_ in(-1,1): p=c0+V(f*.34*r_+e_*.20*r_,.22*r_,.88*r_); ico(m,p,(.13*r_,.17*r_,.07),(1,1,1),2,layer=FLAT); ico(m,p+V(f*.05*r_,-.01,.055),(.06*r_,.08*r_,.03),(.1,.06,.1),2,layer=FLAT); P,F_,N=tube([p+V(-.17*r_,(.20+.09*e_*f)*r_,.02),p+V(.17*r_,(.20-.09*e_*f)*r_,.02)],.035*r_,6); m.add(P,F_,N,col=np.array(c)*.45,layer=FLAT)
        P,F_,N=tube(curve([c0+V(f*.34*r_-.16*r_,-.20*r_,.93*r_),c0+V(f*.34*r_,-.12*r_,.96*r_),c0+V(f*.34*r_+.16*r_,-.20*r_,.93*r_)],8),.03*r_,6); m.add(P,F_,N,col=(.15,.06,.1),layer=FLAT); flat_txt(m,nm,c0+V(f*.10*r_,-.52*r_,.93*r_+.02),.34*r_,(1,1,1))
        for i in range(5): a=np.pi*.5+sg*(.15+.35*i); 
    if t>h: 
        for i in range(8): a=i*.785+.3; u=((t-h)*1.6+i*.13)%1; dart(d,[V(.05+pu+math.cos(a)*(.15+.5*u),1.35+math.sin(a)*(.15+.8*u),1.2),V(.05+pu+math.cos(a)*(.3+.7*u),1.35+math.sin(a)*(.3+1.0*u),1.2)],0,9,.035*(1-u),Yl)
    e=lerp((-.4,1.6,6.6),(.2,1.5,5.6),t/D); return F.go(w,e,(0,1.15,0),42,[(m,True),(d,False)],ds=5.)
def fight(F,t,T,D):
    """GO spreads a little, STOP spreads further"""
    w=F.world('night6'); q=two(t); d=Mesh(); m=Mesh(); T0=T-t; g=W('says go')-T0-.05; s_=W('says stop')-T0+.10; fu=W('spread further')-T0; G,R_=np.array(hexc('#7fe08a')),np.array(hexc('#ff6a4a'))
    rg=.95*float(back(np.clip((t-g)/.4,0,1)))*(1+.04*math.sin(t*5)); rs=(1.75*float(back(np.clip((t-s_)/.4,0,1)))+1.35*float(eo((t-fu)/.7)))*(1+.03*math.sin(t*5+2))
    def disc(r,z,c): a=np.linspace(0,6.283,57)[:-1]; quad(d,[(r*math.cos(b_),r*math.sin(b_)+2.3,z) for b_ in a],c); ring(d,(0,2.3,z+.02),r,.05,(0,0,1),np.minimum(1,c*1.25),56)
    if rs>.05: disc(rs,-.4,R_*.52)
    for i in range(12):
        a=i*.5236+.1; 
        if rs>.05: ph=(t*.7+i*.37)%1; dart(d,[(math.cos(a)*r_,2.3+math.sin(a)*r_,-.2) for r_ in(.9,rs)],0,9,.0001,R_) if False else ico(d,(math.cos(a)*(rg+(rs-rg)*ph),2.3+math.sin(a)*(rg+(rs-rg)*ph),-.25),.055*(1-ph*.5),R_,1,emis=2)
    if rg>.05: disc(rg,-.1,G*.62)
    k=1+.04*math.sin(t*6); ico(d,(0,2.3,.1),.26*k,(1,.95,.75),3,emis=2); txt(d,'GO',(0,2.3-.62,.35),.40,(1,1,1),pop(t,g)); txt(d,'STOP',(0,2.3+max(1.35,(rg+rs)/2+.12),.35),.50,(1,1,1),pop(t,s_)); e=lerp((0,2.35,7.6),(0,2.35,8.6),ss(0,D,t)); return F.go(w,e,(0,2.35,0),44,[(d,False)])
NX_,NZ_=72,44; SPC=.62
@world
def world_night6(R):
    w=World(R); w.kw=dict(DAY,bgA=(.06,.05,.16),bgB=(.03,.03,.10),vig=.4,ds=8.,fade=80.,ambLo=(.16,.16,.34),ambHi=(.26,.26,.48),sunC=(.36,.40,.66)); w.light=dict(L=(-.3,.7,.5),center=(0,1,0),size=30); return w
@world
def world_lamps(R):
    """thousands of small people in a field at night, each with a lamp"""
    w=World(R); r=np.random.default_rng(3); gm=Mesh(); X,Z=(NX_+8)*SPC/2,(NZ_+8)*SPC/2; gm.add([(-X,0,-Z),(X,0,-Z),(X,0,Z),(-X,0,Z)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=[(0,1),(1,1),(1,0),(0,0)],col=(1,1,1),layer=MISC,emis=2); gm.add([(-90,-.03,-90),(90,-.03,-90),(90,-.03,60),(-90,-.03,60)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=(.085,.13,.15),layer=FLAT,emis=2); w.add(gm,cast=False)
    m=Mesh(); C=['#6a5a9a','#3f6f8a','#8a5a6a','#4a7a6a','#8a7a4a']; from human import SKINS; SK=[np.array(SKINS[k]) for k in 'abcd']; b_=Mesh(); lat(b_,[(0,0),(.10,0),(.12,.10),(.085,.34),(.04,.40),(0,.40)],(0,0,0),(1,1,1),8,layer=FLAT); h=Mesh(); ico(h,(0,.48,0),.095,(1,1,1),1,layer=FLAT); ha=Mesh(); ico(ha,(0,.515,-.02),(.10,.075,.10),(1,1,1),1,layer=FLAT); w.pos=np.zeros((NZ_,NX_,3)); A=[];Fc=[];n=0
    parts=[(q.arr()) for q in(b_,h,ha)]
    for j in range(NZ_):
        for i in range(NX_):
            x=(i-NX_/2+.5)*SPC+r.normal()*.05; z=(j-NZ_/2+.5)*SPC+r.normal()*.05; w.pos[j,i]=(x+.16,.42,z+.10); c=[np.array(hexc(C[r.integers(5)])),SK[r.integers(4)],np.array(hexc(['#3a2620','#d8d4cc','#1a1218','#a8703f'][r.integers(4)]))]
            for (a,f),cc in zip(parts,c): a=a.copy(); a[:,0]+=x; a[:,2]+=z; a[:,8:11]=cc*.62; a[:,11]=n%30000+10; n+=1; A.append(a); Fc.append(f)
    k=0; 
    for a,f in zip(A,Fc): m.v.append(a); m.f.append((f+k).astype('u4')); k+=len(a)
    m.n=k; w.add(m,cast=False); w.kw=dict(DAY,bgA=(.05,.06,.17),bgB=(.03,.03,.11),vig=.45,ds=8.,fade=60.,ambLo=(.20,.20,.40),ambHi=(.34,.34,.58),sunC=(.30,.34,.55)); w.light=dict(L=(-.3,.8,.4),center=(0,1,0),size=50); return w
def lampsim():
    """each lamp: close neighbors push it on, far ones push it off. Start at random, repeat"""
    r=np.random.default_rng(11); u=(r.random((NZ_,NX_))<.30).astype(float); H_=[u.copy()]; x=np.arange(-9,10); X_,Y_=np.meshgrid(x,x); R_=np.hypot(X_,Y_*.92); k=np.where(R_<=2.2,1.,0.)/np.sum(R_<=2.2)-np.where((R_>2.2)&(R_<=5.2),1.,0.)/np.sum((R_>2.2)&(R_<=5.2)); from scipy.signal import fftconvolve; v=u.copy()
    for i in range(14): P=np.pad(v,9,mode='wrap'); f=fftconvolve(P,k,mode='valid'); v=(f>0.).astype(float); H_.append(v.copy())
    return H_
def lampdraw(F,w,d,L,tint=None):
    """L: brightness of each lamp, 0..1"""
    ic=trimesh.creation.icosphere(0); V0,F0=ic.vertices,ic.faces; nv=len(V0); P=w.pos.reshape(-1,3); l=L.reshape(-1); n=len(P); a=np.zeros((n*nv,15),'f4'); a[:,:3]=(P[:,None]+V0[None]*(.075+.055*l)[:,None,None]).reshape(-1,3); a[:,3:6]=np.tile(V0,(n,1)); on,off=np.array((1.,.88,.45)),np.array((.15,.15,.24)); a[:,8:11]=np.repeat(off+(on-off)*l[:,None],nv,0); a[:,11]=np.repeat(np.arange(n)+40000,nv); a[:,12]=-1; a[:,14]=2; d.v.append(a); d.f.append(((F0[None]+np.arange(n)[:,None,None]*nv).reshape(-1,3)+d.n).astype('u4')); d.n+=len(a)
    g=np.zeros((NZ_+8,NX_+8)); g[4:-4,4:-4]=L; g=np.array(Image.fromarray((g*255).astype('u1')).resize((512,512),Image.NEAREST)).astype(float)/255; g=gaussian_filter(g,(5.5,3.4)); c=np.array((.10,.15,.17))+g[...,None]*np.array((.92,.66,.26))*1.0
    if tint is not None: c=tint(c)
    F.paint(MISC,u8(c))
CI,CJ=NX_//2,NZ_//2
def crowdwide(F,t,T,D):
    """a field full of people holding lamps"""
    w=F.world('lamps'); d=Mesh(); r=np.random.default_rng(5).random((NZ_,NX_)); L=np.clip((t-.1-r*1.7)/.5,0,1)*(.80+.20*np.sin(t*1.2+r*30)); lampdraw(F,w,d,L); e=lerp((-3.5,1.5,14.6),(1.0,4.6,16.8),ss(-.2,D+.2,t)); return F.go(w,e,lerp((-1.5,.9,4),(0,.2,1),ss(-.2,D+.2,t)),46,[(d,False)])
def neighbors(F,t,T,D):
    """from above: one lamp, its close neighbors, and the ones a little further out"""
    w=F.world('lamps'); d=Mesh(); T0=T-t; a=W('lamp is on')-T0+.1; b_=W('turn theirs on')-T0; c=W('turn theirs OFF')-T0; jj,ii=np.mgrid[0:NZ_,0:NX_]; R_=np.hypot(ii-CI,(jj-CJ)); r=np.random.default_rng(8).random((NZ_,NX_)); base=((r<.34)&(R_>2.4)).astype(float)*.85; L=base*np.where(R_<=5.6,1-ss(c+.10*(R_-2.4),c+.35+.10*(R_-2.4),t),1.); L=np.where(R_<=2.3,ss(b_+.10*R_,b_+.3+.10*R_,t),L); L[CJ,CI]=ss(a,a+.3,t)
    def tint(col):
        n=512; y,x=np.mgrid[0:n,0:n]; X_=(x/n*(NX_+8)-4-.5-CI); Z_=(y/n*(NZ_+8)-4-.5-CJ); rr=np.hypot(X_-.25,Z_-.15); k=(np.clip(2.75-rr,0,.25)*4*ss(b_-.5,b_,t))[...,None]; q=(np.clip(6.0-rr,0,.25)*4*np.clip(rr-2.75,0,.25)*4*ss(W('but the people')-T0,c,t))[...,None]; col=col*(1-.34*k)+np.array(hexc('#4fb06a'))*.34*k; return col*(1-.42*q)+np.array(hexc('#b8402f'))*.42*q
    lampdraw(F,w,d,L,tint); c0=w.pos[CJ,CI]; [ico(d,V(c0[0],1.05+.06*math.sin(t*4),c0[2]),.0001,Yl,1)]; dn=pop(t,a-.5); 
    if dn>.03: p=V(c0[0]-.1,1.0+.08*math.sin(t*4),c0[2]-.05); cyl(d,p,p+V(0,.45,-.12),.0,.16*dn,Yl,12,emis=2)
    e=lerp((c0[0]+.2,7.6,c0[2]+4.4),(c0[0],8.6,c0[2]+4.0),t/D); return F.go(w,e,(c0[0],.2,c0[2]-.1),44,[(d,False)],vig=.3)
def settle(F,t,T,D):
    """the rule runs over the whole field"""
    if not hasattr(F,'lsim'): F.lsim=lampsim()
    H_=F.lsim; w=F.world('lamps'); d=Mesh(); T0=T-t; k=W('settles')-T0-.1; f=np.clip((t-k)/3.6,0,1)*13; i=int(f); u=f-i; u=u*u*(3-2*u); L=H_[i]*(1-u)+H_[min(i+1,14)]*u; L=L*ss(0,.5,t); lampdraw(F,w,d,L); n0=W('NOBODY')-T0; e=lerp((0,14.5,17.5),(0,23.5,18.),ss(k-1.2,k+3.,t)); e=lerp(e,(0,27.,13.),ss(n0-.5,D,t)); at=lerp((0,0,1.5),(0,0,.3),ss(k-1.2,k+3.,t)); im=F.go(w,e,at,46,[(d,False)],vig=.3); 
    g=ss(W('Start with')-T0+.3,W('Start with')-T0+.7,t)*(1-ss(n0-.3,n0,t)); return eqline(im,[('your lamp',(255,214,61)),(' = ',(255,250,240)),('close neighbors',(127,224,138)),(' − ',(255,250,240)),('far neighbors',(255,122,90))],float(g)) if g>.02 else im
def eqline(im,parts,k,y=.905,sz=66):
    H_,W_=im.shape[:2]; q=H_/1080; f=font('700',int(sz*q)); L=Image.fromarray(im).convert('RGBA'); O=Image.new('RGBA',L.size,(0,0,0,0)); d=ImageDraw.Draw(O); w=[f.getlength(a) for a,_ in parts]; x=(W_-sum(w))/2; d.rounded_rectangle((x-36*q,H_*y-58*q,x+sum(w)+36*q,H_*y+58*q),26*q,fill=(24,14,40,int(215*k)))
    for (a,c),u in zip(parts,w): d.text((x,H_*y),a,font=f,fill=(*c,int(255*k)),anchor='lm'); x+=u
    L.alpha_composite(O); return np.array(L.convert('RGB'))
def calmtex(t,amp=1.,seed=4,n=64):
    """small, weak, everywhere: activity that never adds up to anything"""
    r=np.random.default_rng(seed); a=r.random((96,n)); ph=r.random((96,n))*6.28; v=(.5+.5*np.sin(t*1.6*(.6+a)+ph))*(a>.55); I=np.zeros((NT_,NT_,3))+PLUM; y,x=np.mgrid[0:NT_,0:NT_]; cy,cx=y*96//NT_,x*n//NT_; dy,dx=(y*96/NT_)%1-.5,(x*n/NT_)%1-.5; k=np.clip((.40-np.hypot(dx,dy))/.12,0,1)*v[cy,cx]*amp; return I*(1-k[...,None]*.6)+PK*k[...,None]*.6
def calm(F,t,T,D):
    """the field is the sheet in the back of someone's head, and it's quiet"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); wire(d,w,t,.5); T0=T-t; F.paint(SHEET,u8(calmtex(t))); insheet(d,t); u=ss(.2,W('it all balances')-T0,t); P3(m,(.75,-1.02,-.8),1.1,1.2,**WK,wr=((-.18,1.0,.24),(.18,1.0,.24)),hd=(rd(.12*math.sin(q)),-.15),blink=1. if (q%2.4)<.14 else .15,smile=.6); e=lerp((1.95,.75,1.55),(-.2,1.0,11.6),u); return F.go(w,e,lerp((2.35,.72,-1.4),(0,.7,-.4),u),42,[(m,True),(d,False)])
ERM=dict(fit='shirt',col='#e8d8b0',col2='#5a4a3a',hair='afro',haircol='#7a4a2c',skin='d',glasses=True); COW=dict(fit='suit',col='#6a5a7a',col2='#3a3246',hair='bald',haircol='#c8c0b0',skin='a')
@world
def world_board(R):
    w=stage(R,'#8a5a3a','#94623f',(.62,.52,.46),'#e8d8b0'); m=Mesh(); bx(m,(0,2.35,-3.85),(6.6,2.75,.10),hexc('#a8744a'),.02,layer=FLAT); bx(m,(0,2.35,-3.80),(6.3,2.45,.08),hexc('#2f4f48'),.01,layer=FLAT); bx(m,(0,.98,-3.62),(6.3,.07,.24),hexc('#a8744a'),.01,layer=FLAT); [cyl(m,(-1.2+.4*i,1.04,-3.6),(-1.05+.4*i,1.04,-3.58),.022,.022,[(1,1,.95),hexc('#ffd63d'),hexc('#ff9ac2')][i%3],8) for i in range(5)]; w.add(m); return w
CH=(.88,.94,.90)
def board79(F,t,T,D):
    """two men at a blackboard, from behind"""
    w=F.world('board'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; z=-3.74; k=W('gets too')-T0
    # the sheet, drawn in chalk, and a gauge that creeps up
    P=[(-2.9,1.45),(-1.4,1.45),(-1.4,3.2),(-2.9,3.2),(-2.9,1.45)]; m.add(*tube([V(a,b_,z) for a,b_ in P],.016,5)[:2],col=CH,emis=2); g=ss(k,D,t)
    for i in range(6): x=-2.75+.24*i; a=.5+.5*g; [m.add(*tube([V(x,1.52+.2*j,z),V(x+.02*math.sin(j+q*8)*(1+3*g),1.66+.2*j,z)],.014+.010*g,4)[:2],col=np.array(CH)*(1-g)+PK*g,emis=2) for j in range(8)]
    c=V(.0,2.05,z); a=np.linspace(np.pi*.95,np.pi*.05,30); m.add(*tube(np.c_[c[0]+.72*np.cos(a),c[1]+.72*np.sin(a),0*a+z],.018,5)[:2],col=CH,emis=2); b_=np.pi*(.85-.62*g)+.03*math.sin(q*15)*g; m.add(*tube([c,c+V(.62*math.cos(b_),.62*math.sin(b_),0)],.022,5)[:2],col=np.array(Yl),emis=2); txt(m,'excited',(0,1.62,z),.28,CH,1.,depth=.01); 
    for i,sx in enumerate((1.55,2.55)): [ring(m,(sx,2.75,z),.16+.13*j,.010,(0,0,1),CH,28) for j in range(3)] if i==0 else [m.add(*tube([V(sx-.35+.14*j,2.40,z),V(sx-.35+.14*j,3.1,z)],.012,4)[:2],col=CH,emis=2) for j in range(6)]
    m.add(*tube([V(1.98,2.75,z),V(2.14,2.75,z)],.012,4)[:2],col=CH,emis=2); [m.add(*tube([V(1.2,1.95-.17*j,z),V(2.4+.5*math.sin(j*2),1.95-.17*j,z)],.010,4)[:2],col=np.array(CH)*.8,emis=2) for j in range(4)]
    wv=.06*math.sin(q*6); P3(m,(-1.0,0,-2.75),math.pi+.25,**ERM,wr=((-.26,.90,.12),(rd(.22+wv),rd(1.62+wv*.6),.40)),hands=(None,((-.1,.5,1),(0,-1,.3))),curl=(.3,.8),hd=(rd(.1),-.12)); P3(m,(.95,0,-2.35),math.pi-.30,**COW,wr=((-.16,1.16,.24),(rd(.10),1.42,.20)),hands=(((.8,.1,.3),(0,-.3,-1)),((-.3,.9,.2),(0,0,-1))),elb=((-.9,-.6,.1),(.7,-.8,.2)),hd=(rd(-.25+.12*math.sin(q*.9)),-.08)); e=lerp((1.0,1.85,2.9),(.3,1.95,1.6),t/D); return F.go(w,e,lerp((.1,1.95,-3.5),(-.1,2.05,-3.5),t/D),48,[(m,True),(d,False)],ds=6.)
def breaks(F,t,T,D):
    """the calm shivers, and snaps into stripes, then tiles"""
    w=F.world('navy'); m=Mesh(); d=Mesh(); T0=T-t; a=W('falls apart')-T0-.1; b_=W('what you get')-T0+.2; c=W('or tiles')-T0-.1; ph=.35*t
    r=np.random.default_rng(2); 
    if not hasattr(F,'nz6'): F.nz6=[gaussian_filter(np.random.default_rng(i).normal(size=(256,256)),5,mode='wrap') for i in range(3)]; F.nz6=[n/n.std() for n in F.nz6]
    def nz(sv,th): i=((sv/LS+1)*255).astype(int)%256; j=(th/(2*np.pi)*255).astype(int)%256; return F.nz6[0][j,i]*math.cos(t*1.3)+F.nz6[1][j,i]*math.sin(t*1.3)
    k=ss(b_,b_+1.1,t).item(); g=ss(c,c+.5,t).item(); am=.35+.65*ss(a,a+.7,t).item()
    def fld(sv,th,px):
        f=(1-k)*nz(sv,th)*.9+k*np.cos(9*(sv-ph)); q=two_tone(f-(1-k)*(1.35-1.0*am),np.maximum(px*9,.10*(1-k)+1e-3)); 
        if g>0: h=pat('hex',sv,th,px,ph=ph); q=q*(1-g)+h*g
        return q
    F.paint(SHEET,u8(fld(SS,ST,SPX))); F.paint(WIN,win_img(fld(WS,WT,wpx()))); sh=.035*ss(a,a+.3,t)*(1-ss(b_,b_+.6,t)); jx=sh*math.sin(t*31); window(m,CWN,1.95); sheetm(m,V(*CSH)+V(jx,0,0),3.9,t=t,wav=.03+.5*sh); e=lerp((.9,2.7,7.6),(0,2.7,8.4),ss(b_-.5,c+.5,t)); return F.go(w,e,lerp((.9,2.55,0),(0,2.55,0),ss(b_-.5,c+.5,t)),40,[(m,True),(d,False)],ds=8.,vig=.4,**dimk(1.))
def pushes(F,t,T,D):
    """three hands on the same dial"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; K=[W('flickering light')-T0+.05,W('a drug')-T0+.05,W('drifting off')-T0+.1]; lv=.12+sum(.24*float(back(np.clip((t-k-.25)/.35,0,1))) for k in K)+.012*math.sin(t*9); c=V(0,2.15,-.6); R0=1.55
    lat(m,[(0,0),(R0*1.12,0),(R0*1.12,.18),(R0,.24),(0,.24)],c+V(0,0,-.2),hexc('#4a3a50'),64,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(m,[(0,.241),(R0*.95,.241)],c+V(0,0,-.2),(1,.96,.86),64,R=rot((1,0,0),np.pi/2),layer=FLAT)
    a0,a1=np.pi*1.18,-np.pi*.18; 
    for i in range(24): u0,u1=i/24,(i+.86)/24; col=np.array(hexc('#6fc0a0'))*(1-min(1,u0*1.5))+np.array(hexc('#ffc93c'))*min(1,u0*1.5) if u0<.66 else PK; a=np.linspace(a0+(a1-a0)*u0,a0+(a1-a0)*u1,4); quad(m,[c+V(1.28*math.cos(b_),1.28*math.sin(b_),.07) for b_ in a]+[c+V(1.04*math.cos(b_),1.04*math.sin(b_),.07) for b_ in a[::-1]],col)
    flat_txt(m,'EXCITED',c+V(0,-.62,.08),.36,(.22,.10,.16)); b_=a0+(a1-a0)*np.clip(lv,0,1); g=V(math.cos(b_),math.sin(b_),0); P,F_=loft([c-g*.2+V(0,0,.12),c+g*.5+V(0,0,.12),c+g*1.18+V(0,0,.12)],[.05,.045,.008],[.02]*3,(-g[1],g[0],0),8); m.add(P,F_,col=hexc('#d8402f'),layer=FLAT); ico(m,c+V(0,0,.13),.12,hexc('#3a2a40'),2,layer=FLAT)
    def come(k,p,fr): u=float(eo((t-k+.25)/.5)); return lerp(V(*p)+V(*fr),p,u)
    # a lamp, a test tube, a pillow
    if t>K[0]-.25: p=come(K[0],(-2.05,2.55,.45),(-4,.4,1)); bighand(m,p+V(-.10,-.30,.0),(.62,.75,.0),(.5,-.4,-.6),4.0,skin='a',curl=.75,sleeve='#2f8f8a',left=True,arm=3.); lat(m,[(0,0),(.20,0),(.20,.05),(.13,.08),(.13,.42),(.19,.46),(.17,.56),(.05,.62),(0,.62)],p+V(.18,-.05,.0),hexc('#c9a24a'),20,layer=FLAT); lat(d,[(.131,.10),(.131,.40)],p+V(.18,-.05,.0),(1,.92,.62),20,emis=2)
    if t>K[1]-.25: p=come(K[1],(2.10,2.75,.45),(4,.6,1)); bighand(m,p+V(.16,-.16,.05),(-.75,.45,.0),(-.4,-.6,-.5),4.0,skin='c',curl=.75,sleeve='#fff4de',arm=3.); P,F_,N=tube([p+V(-.20,-.55,0),p+V(-.20,.35,0)],.105,14); m.add(P,F_,N,col=(.78,.90,.94),layer=FLAT,gloss=.8); ico(m,p+V(-.20,-.55,0),.105,(.78,.90,.94),2,layer=FLAT); P,F_,N=tube([p+V(-.20,-.55,.02),p+V(-.20,-.12,.02)],.108,14); m.add(P,F_,N,col=hexc('#7fb08a'),layer=FLAT); ring(m,p+V(-.20,.35,0),.115,.022,(0,1,0),(.9,.96,.98),20)
    if t>K[2]-.25: p=come(K[2],(.55,.62,.75),(.6,-2.4,1)); m.tm(march(pillow,(-.72,-.2,-.42),(.72,.24,.42),.03),col=(1.,.98,.95),T=mat(p+V(-.35,.10,0),rot((1,0,0),1.15)@rot((0,1,0),.1),1.25),angle=60,layer=FLAT); bighand(m,p+V(.62,-.05,.18),(-.8,.35,-.1),(-.2,-.3,-1),4.0,skin='d',curl=.55,sleeve='#7a5cc8',arm=3.)
    e=lerp((.3,2.1,6.6),(0,2.05,5.9),t/D); return F.go(w,e,(0,1.95,0),44,[(m,True),(d,False)],ds=5.)
PPL=[dict(YOU,col='#6fae9a'),dict(GRAN),dict(KID),dict(fit='uniform',col='#33498a',hair='cap',skin='b'),dict(fit='robe',col='#f4ead8',col2='#b8402f',hair='bun',skin='a',haircol='#3a2620'),dict(fit='shirt',col='#e8f0f4',col2='#4a3a50',hair='bald',haircol='#e9e4da',beard='#e9e4da',skin='c'),dict(fit='dress',col='#d8603f',hair='long',skin='c',haircol='#241818')]
def anyone6(F,t,T,D):
    """seven people who have nothing in common, and the same shape over every one"""
    w=F.world('fern'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; K=[W('WHO you')-T0-.2,W('a few patterns')-T0,W('bends')-T0]; KD=['tunnel','spiral','honeycomb']; i=sum(t>=k for k in K)-1
    for j,p in enumerate(PPL):
        x=-4.05+1.35*j; sc=.72 if j==2 else 1.; P3(m,(x,0,.25*(j%2)),-.05*x,sc,**p,hd=(rd(.15*math.sin(q*.9+j*2)),rd(-.10)),up=.6,wide=.4,smile=.3,blink=1. if (q+j*.6)%2.7<.12 else 0.,wr=((-.28,.87,.10),(.28,.87,.10)))
        if i>=0:
            u=(t-K[i]-.05*j); g=float(back(np.clip(u/.35,0,1))) if u>0 else 0.; kd=KD[i] if u>0 else (KD[i-1] if i else None); g=max(g,.25) if i and u>0 else (1. if kd else 0.) if u<=0 else g
            if kd and g>.03: floating(d,kd,(x,1.95*sc+.55,.25*(j%2)),.46*g,t*.9)
    e=lerp((-1.0,1.6,7.2),(.4,1.6,6.6),t/D); return F.go(w,e,lerp((-.2,1.42,0),(.05,1.42,0),t/D),44,[(m,True),(d,False)],ds=7.)
SH=[(0,why),(W("That's where")-.12,enters),(W('In nineteen')-.10,watches),(W('is trying')+.55,ball),(W('His answer')-.15,rivals),(W('one that')-.12,fight),(W('So picture')-.15,crowdwide),(W('If your lamp')-.15,neighbors),(W('Start with')-.2,settle),(W('Brain cells')-.2,calm),(W('But in nineteen')-.15,board79),(W('The calm falls')-.15,breaks),(W('The idea')-.15,pushes),(W("And it wouldn't")-.15,anyone6)]
REEL=R3(6,SH,[(W('In nineteen')+.1,W('is trying')+.35,'Alan Turing, 1952','he helped break the Enigma code'),(W('nineteen seventy-nine')-.1,W('work out what')+.4,'1979','Bard Ermentrout and Jack Cowan')])
