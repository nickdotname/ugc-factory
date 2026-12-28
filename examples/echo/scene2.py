from kit import *
from timeline import S as TL
from paths import has_mesh
s=TL[2]; W=s.w; G=s.g
WARM=dict(ambLo=(.13,.17,.33),ambHi=(.24,.32,.46),desat=.12)
FL=(1.42,1.02,.62)
@world
def world_chamber(R):
    if not has_mesh('chamber2'): cave.mesh(cave.chamber,(-7,-1.5,-6),(7.5,7.5,6),.09,name='chamber2.pkl',cells=((2.2,.50),(.9,.16)))
    w=World(R); m,tm=rockmesh('chamber2.pkl'); w.add(m,clip=True); d=Mesh(); r=np.random.default_rng(9)
    for i in range(26):
        x=r.uniform(-4,4); z=r.uniform(-3.5,.2); l,_,_=tm.ray.intersects_location([(x,1.5,z)],[(0,1,0)],multiple_hits=False)
        if len(l): stal(d,x,z,l[0][1]+.12,r.uniform(.3,1.3),r.uniform(.10,.26),seed=i)
    for i in range(70): pebble(d,r.uniform(-4,4.5),r.uniform(-3.5,.4),r.uniform(.05,.18),i)
    w.add(d,clip=True); sg=trimesh.intersections.mesh_plane(tm,[0,0,1],[0,0,.5003])[:,:,:2]; from shapely.ops import polygonize
    ps=list(polygonize(unary_union([LineString(np.round(q,3)) for q in sg if np.any(np.round(q[0],3)!=np.round(q[1],3))]))); w.poly=max(ps,key=lambda p:p.area).buffer(.01); c=Mesh(); capoly(c,sbox(-60,-40,60,60).difference(w.poly),2,.5,(.98,.74,.78),3,.11); w.sec=w.add(c)
    w.kw=dict(NIGHT); w.light=dict(L=(0,1,0),center=(0,3,0),size=40); return w
def forkf(P):
    d=cap_(P,(0,2.4,3.5),(0,2.4,9),4.2,4.6); q=cap_(P,(-2.1,1.75,1.5),(-4.2,2.0,-9),1.55,2.1); d=cave.smin(d,q,.5); d=cave.smin(d,cave.ell(P,np.array([-5.4,3.4,-15.]),np.array([7.5,6.0,7.])),1.2)
    d=np.minimum(d,cave.smin(d,cap_(P,(2.5,1.15,1.5),(3.6,1.2,-4.5),.98,.72),.25)); return np.maximum(d,cave.fl(P))
cap_=cave.cap
@world
def world_fork(R):
    if not has_mesh('fork'): cave.mesh(forkf,(-14,-1.5,-23),(6.5,10.5,14),.13,name='fork.pkl',cells=((2.4,.52),(1.0,.17)))
    w=World(R); m,tm=rockmesh('fork.pkl'); w.tm=tm; w.add(m); d=Mesh(); r=np.random.default_rng(4)
    for i in range(46):
        x=r.uniform(-9,1); z=r.uniform(-20,-9); l,_,_=tm.ray.intersects_location([(x,1.5,z)],[(0,1,0)],multiple_hits=False)
        if len(l) and l[0][1]>4: stal(d,x,z,l[0][1]+.15,r.uniform(.8,3.2),r.uniform(.2,.5),seed=i)
        l,_,_=tm.ray.intersects_location([(x,1.5,z)],[(0,-1,0)],multiple_hits=False)
        if len(l) and i%2 and abs(x+5)>2: stal(d,x,z,l[0][1]-.1,r.uniform(.5,2.2),r.uniform(.2,.5),up=True,seed=200+i)
    for i in range(120): x=r.uniform(-3.5,3.5); z=r.uniform(2,8); pebble(d,x,z,r.uniform(.04,.2),i)
    for i in range(80): pebble(d,r.uniform(-10,0),r.uniform(-19,-9),r.uniform(.06,.3),i+300)
    w.add(d); w.kw=dict(NIGHT); w.light=dict(L=(0,1,0),center=(0,3,-4),size=60); return w
def flame(m,c,s,t):
    """a drawn flame: tongues that lick, hot in the middle"""
    for k,(q,col) in enumerate(((1.,(1.,.42,.10)),(.66,(1.,.70,.18)),(.36,(1.,.95,.62)))):
        for j,(dx,h) in enumerate(((0,1.),(-.16,.62),(.17,.70))):
            if k==2 and j: continue
            n=9; u=np.linspace(0,1,n); hh=h*(1+.14*math.sin(t*13+j*2)); y=u*s*1.15*q*hh; sw=(np.sin(t*11+u*4.5+j*2)*.13+dx*(1-.3*u))*s*u**.8; p=np.c_[sw,y,0*u]+np.asarray(c)+V(0,-.05*s,.16*k*s+.05*j*s); P,F,N=tube(p,s*q*(.30 if j==0 else .20)*np.sin(np.pi*np.clip(u*.84+.16,0,1))**.8+.002,10); m.add(P,F,N,col=col,emis=2,oid=77.+k)
CLAP=lambda k:dict(wr=((-.05-.17*(1-k),1.18,.36),(.05+.17*(1-k),1.18,.36)),hands=(((.10,.75,.65),(1,0,0)),((-.10,.75,.65),(-1,0,0))),curl=(.12,.12),elb=((-1,-.6,.0),(1,-.6,.0)))
def clapk(t,t0): return float(np.clip(1-abs(t-t0)/.16,0,1))**.6 if t<t0 else float(np.clip(1-(t-t0-.10)/.30,0,1))
TP_=lambda h:dict(wr=((-.27,.88,.14),(.38,1.24+.2*h,.26)),hands=(((-.1,-1,.15),(1,0,.1)),((0,.2,1),(-1,0,0))),torch=(1,(.02,1,.15)),curl=(.3,.9))
def light_torch(F,t,T,D):
    w=F.world('hall'); w.sec.vis=False; q=two(t); g=ss(.55,.95,t); k=g*(1+.5*math.exp(-max(t-.95,0)*4)); u=eo(np.clip((t-.5)/(D-.5),0,1)); m=cave_p((6,.05,0),0,**{**TP_(.0),'head_kw':dict(wide=.3+.7*g*(1-ss(1.6,2.2,t)),smile=.9*ss(1.4,2.0,t),look=.5*(1-g))}); tip=V(6.40,1.90,.50); f=Mesh()
    if g>0: flame(f,tip,.26*k,q)
    return F.go(w,lerp((6.2,1.75,1.6),(8.6,2.0,2.6),u),lerp((6.10,1.68,.2),(5.6,1.75,-.6),u),lerp(42,52,u).item(),[(m,True),(f,False)],sun=False,TP=tuple(tip+V(.02,.16,.16)),TR=.3+11.5*k*fl(two(t),.035),TC=FL,tseed=q*2,ds=lerp(2.6,6,u).item(),bright=max(.04,min(1,.10+g)),**WARM)
CUT=dict(clipD=.5,clipN=(0,0,1),ambLo=(.34,.36,.60),ambHi=(.66,.66,.86),ds=15.,vig=.28,desat=.15)
def cut_spread(F,t,T,D):
    w=F.world('chamber'); w.sec.vis=True; src=V(-.9,1.62,.2); q=two(t)
    if not hasattr(w,'p2'): w.p2=rays2d(w.poly,src,np.linspace(0,2*np.pi,43)[:-1]+.05,5,.30)
    d=Mesh(); m=cave_p((-1.05,.02,.1),math.pi/2-.4,**{**CUP,'head_kw':dict(mouth=.9 if q<.7 else .2,wide=.5)}); s_=(t-.25)*2.3; h=W('hits the rock')-W("Your voice")
    rays(d,w.p2,s_,1.25,.052,CY,26)
    f=Mesh(); flame(f,V(-.78,1.55,.35),.15,q); e=lerp((.6,2.7,9.4),(.1,2.9,11.6),eo(t/D)); return F.go(w,e,(e[0]*.7,2.45,0),40,[(m,True),(d,False),(f,False)],sun=False,TP=(-.6,2.2,.35),TR=6.5*fl(q,.03),TC=FL,**CUT)
def one_wall(F,t,T,D):
    w=F.world('hall'); w.sec.vis=True; m0=V(4.3,1.6,-.4); wl=V(33.3,2.7,-.5); L=np.linalg.norm(wl-m0); tt=[W('one copy'),W('one copy',end=True)]; go_=W('far away',end=True)-.15-s.w("If there's"); s_=np.clip((t-go_)*L/1.15,0,2*L); d=Mesh(); q=two(t); m=cave_p((4.0,.05,-.45),math.pi/2,**{**CUP,'head_kw':dict(mouth=.8*(go_<q<go_+.6),wide=.6)}); f=Mesh(); flame(f,V(4.28,1.55,-.18),.20,q)
    for i in range(5): o=(i-2)*.32; dart(d,[m0+V(0,o*.15,0),wl+V(-.1*abs(i-2),o,0),m0+V(.3,.5+o*.7,0)],s_-3.2-abs(i-2)*.4,s_-abs(i-2)*.4,.12 if s_<L else .10,CY if s_<L else CY2)
    burst(d,wl+V(-.5,0,.4),(s_-L)/6,1.6,11,w=.10); u=ss(0,go_+.4,t); cx=lerp(12,19,u); dist=lerp(13,24.5,u); return F.go(w,(cx,3.6,dist),(cx,2.6,0),42,[(m,True),(d,False),(f,False)],sun=False,TP=(float(np.clip(m0[0]+min(s_,2*L-s_),5,32)),2.7,-.2) if s_>.5 else (6,2.6,.1),TR=9.,TC=CYL if s_>.5 else FL,**{**CUT,'ds':19.})
def echo_clap(F,t,T,D):
    """behind the clapper, the streak leaves on the clap and is back on the echo"""
    g=s.gaps[0]; c0=g['t0']+g['clap']-s.shots_[('echo_clap',)]; c1=g['t0']+g['echo']-s.shots_[('echo_clap',)]; w=F.world('hall'); w.sec.vis=False; q=t; k=clapk(q,c0); hit=max(0,1-abs(t-c1)/.25)
    m=cave_p((3.0,.05,0),math.pi/2,**{**CLAP(k),'headp':(0,1.60,.05),'hd':(-.35*ss(c1,c1+.12,t)*(1-ss(c1+.9,c1+1.3,t)),0),'head_kw':dict(wide=.3+.7*hit)}); o=V(3.45,1.42,0); far=V(33.4,3.2,-.4); d=Mesh(); u=(t-c0)/(c1-c0)
    burst(d,o+V(.05,0,0),(t-c0)/.28,.34,10,face=rot((0,1,0),-1.2))
    if 0<u<1.35:
        P=np.array([o,far,V(1.2,2.1,.9)]); L=np.linalg.norm(far-o); s_=2*L*u if u<1 else 2*L+ (u-1)*L*.9
        for i in range(5): a=i*1.257; oo=V(0,math.sin(a),math.cos(a))*.32; dart(d,[P[0],P[1]+oo*3,P[2]+oo],s_-6-.5*i,s_-.5*i,.075 if u>.5 else .06,CY if u<.5 else CY2*1.15)
        if .45<u<.8: burst(d,far+V(-.6,0,0),(u-.48)/.3,3.2,12,face=rot((0,1,0),math.pi/2),w=.2)
        tp=lerp(o,far,1-abs(1-2*min(u,1)))+V(0,.6,.3)
    else: tp=V(4.4,2.4,1.2)
    e=lerp((.15,2.35,1.75),(-.05,2.45,1.95),t/D); return F.go(w,e,(9,1.9,-.35),50,[(m,True),(d,False)],sun=False,TP=tuple(tp),TR=9.5 if 0<u<1.35 else 8.0,TC=CYL if 0<u<1.35 else FL,**WARM)
def close_in(F,t,T,D,v=0):
    """walls all around: a swarm that fills the room, timed on the clap"""
    w=F.world('chamber'); w.sec.vis=False; g=s.gaps[1]; o=V(.25,1.42,-.55); T0=T-t; c0=g['t0']+g['clap']-T0; k=clapk(t,c0); u=ss(0,1.2,t)
    if not hasattr(w,'p3'): w.p3=raysbox(None,None,o,150,9,3,el=((0,1.9,-.3),(4.3,3.6,3.6)))
    d=Mesh(); sp=5.2; a=W('thousands')-T0-.5; b_=c0
    if t<b_-.05: rays(d,w.p3[:int(40+110*ss(a,a+1.0,t))],(t-a)*sp*.8,.95,.040,CY,60,jit=2.)
    else: rays(d,w.p3,(t-b_)*sp*1.5,1.0,.042,CY,30,jit=1.2)
    burst(d,o+V(0,0,.1),(t-c0)/.28,.3,10)
    m=cave_p((.25,.0,-.95),.0,**{**CLAP(k),'hd':(.5*math.sin(two(t)*1.1),-.12),'head_kw':dict(wide=.9,mouth=.25,look=.6*math.sin(two(t)*1.1))}); f=Mesh(); A_=t/D; e,at,fo=(lerp((2.6,.9,2.2),(1.2,.7,2.7),A_),lerp((-.2,2.6,-1.2),(0,2.3,-1.2),A_),62) if v==0 else (lerp((-1.3,1.7,2.6),(-.5,1.65,2.0),A_),(.18,1.62,-1.0),50); return F.go(w,e,at,fo,[(m,True),(d,False),(f,False)],sun=False,TP=(.9,2.9,1.2),TR=7.0,TC=FL if v==0 and t<a else (.55,1.02,1.12),ds=5.5,**WARM)
def tunnels(F,t,T,D):
    """one clap at each tunnel"""
    w=F.world('fork'); T0=T-t; g=s.gaps[2]; a,b_=g['t0']+g['big']-T0,g['t0']+g['small']-T0; q=two(t); side=ss(b_-1.0,b_-.45,t); k=max(clapk(t,a),clapk(t,b_)); yaw=math.pi+lerp(.30,-.42,side).item(); p=lerp(V(-.9,.1,4.3),V(1.15,.1,3.9),side); stp=.05*abs(math.sin(side*9.4))
    m=cave_p(p+V(0,stp,0),yaw,**{**CLAP(k),'head_kw':dict(wide=.4)}); fw=V(math.sin(yaw),0,math.cos(yaw)); o=p+fw*.45+V(0,1.4,0); d=Mesh()
    if not hasattr(w,'pb'):
        r=np.random.default_rng(2); w.pb=[]; w.ps=[]
        for i in range(46): A=i*2.399; R0=1.1*math.sqrt((i+.5)/46); w.pb.append(np.array([V(-.9,1.5,3.9),V(-2.2+R0*math.cos(A),1.8+R0*math.sin(A),.5),V(-3.9+1.3*R0*math.cos(A),2.0+1.3*R0*math.sin(A),-8.6),V(-5+6*r.uniform(-1,1),3.5+3.5*r.uniform(-.8,1),-14+4*r.uniform(-1,1)),V(-5+6*r.uniform(-1,1),3.5+3.5*r.uniform(-.8,1),-14+4*r.uniform(-1,1)),V(-3.8+R0*math.cos(A),2.0+R0*math.sin(A),-8),V(-2.2+R0*1.1*math.cos(A),1.8+R0*1.1*math.sin(A),.6),V(-.5+2.6*math.cos(A),2.2+1.9*math.sin(A),6.5)]))
        for i in range(14): A=i*2.399; R0=.6*math.sqrt((i+.5)/14); w.ps.append(np.array([V(1.6,1.45,3.4),V(2.6+R0*math.cos(A),1.15+R0*math.sin(A),1.0),V(3.3+.6*R0*math.cos(A),1.2+.7*R0*math.sin(A),-2.4),V(2.6+R0*math.cos(A),1.2+R0*math.sin(A),1.6)]))
    if t>a: rays(d,w.pb,(t-a)*17,3.2,.055,CY,72,jit=16)
    if t>b_: rays(d,w.ps,(t-b_)*15,1.0,.045,CY,9.6,jit=1.)
    burst(d,o,(t-a)/.28,.34,10); burst(d,o,(t-b_)/.28,.34,10)
    gl=max(0,(1-(t-a)/3.2)) if t>a else 0; gs=max(0,1-(t-b_)/.35) if t>b_ else 0; TP=lerp(V(.3,3.0,4.6),V(-3.4,2.4,-3.0),min(1,gl*1.6)) if gl>gs else lerp(V(.3,3.0,4.6),V(2.9,1.6,-.6),gs); e=lerp((-.15,2.15,8.6),(.35,2.05,8.0),t/D); return F.go(w,e,(-.15,1.72,0),50,[(m,True),(d,False)],sun=False,TP=tuple(TP),TR=8.8,TC=CYL if max(gl*1.6,gs)>.45 else FL,ds=8.,**WARM)
def fly_big(F,t,T,D):
    w=F.world('fork'); u=ss(-.2,D+.3,t); e=lerp((-2.6,1.9,-.6),(-5.0,2.6,-9.4),u); q=two(t); m=cave_p((-4.6,.12,-12.6),math.pi+.2,**{**TP_(.3),'chest':(0,1.32,.02),'hd':(.2,-.35),'head_kw':dict(wide=1.)}); f=Mesh(); tip=V(-4.86,1.98,-13.05); flame(f,tip,.30,q)
    return F.go(w,e,lerp((-4.0,2.3,-9),(-5.0,3.4,-16),u),lerp(50,60,u).item(),[(m,True),(f,False)],sun=False,TP=tuple(tip+V(0,.5,.3)),TR=11.5*fl(q,.03),TC=FL,tseed=q,ds=9.,**WARM)
def big_inside(F,t,T,D):
    """the same clap, seen from inside the big chamber as it fills"""
    w=F.world('fork'); T0=T-t; a=s.gaps[2]['t0']+s.gaps[2]['big']-T0
    if not hasattr(w,'pi'): w.pi=raysbox(None,None,(-4.4,2.2,-9.2),120,8,5,el=((-5.2,3.6,-14.8),(6.6,5.4,6.0)))
    d=Mesh(); k=max(0,1-(t-a)/3.4); rays(d,w.pi,(t-a)*13,2.0,.06*(.4+.6*k),CY,48,jit=4); e=lerp((-8.6,2.0,-18.4),(-7.4,2.3,-18.8),t/D); return F.go(w,e,(-4.2,3.0,-9),62,[(d,False)],sun=False,TP=(-4.6,4.2,-11.5),TR=12*(.45+.55*k),TC=CYL,ds=9.,**WARM)
def hum_wall(F,t,T,D):
    """walking along the paintings, humming; they glow where it rings"""
    w=F.world('paint'); q=two(t); x=lerp(-3.4,.7,t/D).item(); st=q*5.2; ft=lambda p:(max(0,math.sin(p))*.10,.24*math.cos(p)); (l1,z1),(l2,z2)=ft(st),ft(st+math.pi)
    m=cave_p((x,.02+.02*abs(math.sin(st)),2.0),math.pi/2,**{**TP_(.0),'feet':((-.10,l1,z1),(.10,l2,z2)),'hd':(1.0,-.10),'head_kw':dict(mouth=.45,wide=.1,blink=0,smile=.6)}); d=Mesh(); o=V(x+.12,1.62,1.85); f=Mesh(); tip=V(x+.57,1.93,1.74); flame(f,tip,.24,q); glow=ss(-1.4,.2,x)
    for i in range(9):
        a=(i-4)*.24; g=norm(V(.35+math.sin(a)*.8,.45+.35*math.cos(i*2.3),-1)); L=1.55/abs(g[2]); hit=o+g*L; back_=hit+V(g[0],g[1],-g[2])*(.4+1.6*glow); ph=((t*.75+i*.31)%1)*(L+2.2*glow+.3); dart(d,[o,hit,back_],ph-.5,ph,.030*(.6+.6*glow))
    e=lerp((-1.6,2.2,6.0),(1.0,2.35,5.4),t/D); return F.go(w,e,lerp((-1.4,2.2,0),(.9,2.35,0),t/D),46,[(m,True),(d,False),(f,False)],sun=False,TP=tuple(tip+V(.05,.35,.25)),TR=(6.0+1.2*glow)*fl(q,.03),TC=FL,tseed=q,ds=6.,**WARM)
def bison(F,t,T,D):
    w=F.world('paint'); q=two(t); d=Mesh(); p=.5+.5*math.sin(t*3.0); u=t/D
    for i in range(16):
        a=i*2.399; R0=.35+1.5*((i*.618)%1); c=V(.0+R0*1.25*math.cos(a),3.3+R0*.72*math.sin(a),.75); ph=(t*.9+i*.37)%1; dart(d,[c+V(0,0,1.2),c+V(.0,0,-.05),c+V(.25*math.cos(a),.25*math.sin(a),1.3)],ph*2.7-.55,ph*2.7,.030)
    e=lerp((-.9,3.0,3.6),(.6,3.35,2.9),u); return F.go(w,e,lerp((-.5,3.2,0),(.25,3.3,0),u),44,[(d,False)],sun=False,TP=(lerp(-1,1.2,u).item(),3.6,1.7),TR=4.6+.5*p,TC=(1.05,1.20,1.05),ds=4.2,**WARM)
def dialmesh(v):
    m=Mesh(); bx(m,(0,.42,0),(1.10,.84,.42),hexc('#4a5a6e'),.05,layer=FLAT); bx(m,(0,.47,.20),(.98,.62,.04),hexc('#d8d2c4'),.02,layer=FLAT); c=V(0,.30,.235); a=np.linspace(np.pi*.86,np.pi*.14,30)
    for i in range(3): k=slice(i*10,(i+1)*10+1); p=np.c_[.40*np.cos(a[k]),.40*np.sin(a[k]),0*a[k]]+c; P,F_,N=tube(p,.018,6); m.add(P,F_,N,col=[hexc('#d8402f'),hexc('#ffc93c'),hexc('#2f9f5a')][i],layer=FLAT)
    for i in range(11): b_=np.pi*(.86-.72*i/10); g=V(math.cos(b_),math.sin(b_),0); bx(m,c+g*.345,(.012,.05 if i%5 else .08,.01),(.16,.1,.14),R=rot((0,0,1),b_-np.pi/2),layer=FLAT)
    b_=np.pi*(.86-.72*v); g=V(math.cos(b_),math.sin(b_),0); P,F_=loft([c+V(0,0,.02),c+g*.2+V(0,0,.02),c+g*.37+V(0,0,.02)],[.016,.011,.003],[.006]*3,(-g[1],g[0],0),8); m.add(P,F_,col=(.8,.15,.12),layer=FLAT); ico(m,c+V(0,0,.02),.032,(.2,.14,.2),2,layer=FLAT)
    for i,(x,h) in enumerate(((-.36,'#d8402f'),(-.2,'#ffc93c'),(.36,'#2f8f8a'))): cyl(m,(x,.10,.2),(x,.10,.27),.045,.04,hexc(h),16,layer=FLAT)
    return m
def testers(F,t,T,D):
    w=F.world('paint'); q=two(t); T0=T-t; m=Mesh(); dk=(.22,.18,.26)
    for a in (0,2.09,4.19): cyl(m,(-2.0,1.0,1.9),(-2.0+.35*math.cos(a),.02,1.9+.35*math.sin(a)),.018,.018,dk,8,layer=FLAT)
    bx(m,(-2.0,1.35,1.9),(.50,.72,.42),hexc('#3a3246'),.03,R=rot((0,1,0),2.6),layer=FLAT); R_=rot((0,1,0),2.6)
    for y,r_ in ((1.24,.17),(1.55,.09)): lat(m,[(0,.02),(r_*.4,.02),(r_*.9,.06),(r_,.05),(r_*1.05,.0)],V(-2.0,y,1.9)+R_@V(0,0,.215),hexc('#8f97b8'),26,R=R_@rot((1,0,0),np.pi/2),layer=FLAT)
    for a in (0,2.09,4.19): cyl(m,(1.7,.9,1.7),(1.7+.32*math.cos(a),.02,1.7+.32*math.sin(a)),.016,.016,dk,8,layer=FLAT)
    cyl(m,(1.7,.8,1.7),(1.7,1.75,1.7),.018,.018,dk,8,layer=FLAT); cyl(m,(1.7,1.75,1.7),(1.60,1.86,1.45),.022,.022,hexc('#c9cde0'),12,layer=FLAT); ico(m,(1.59,1.87,1.43),.045,hexc('#8f97b8'),2,layer=FLAT)
    P,Fc,N=tube(curve([(1.7,.05,1.75),(1.4,.03,2.6),(.5,.03,2.9),(.15,.05,2.75)],20),.014,6); m.add(P,Fc,N,col=dk); d=Mesh()
    for i in range(7): o=V(-1.9,1.35,1.7); hit=V(-1.2+.45*i,2.0+.35*math.sin(i*2),.2); ph=((t*1.0+i*.3)%1)*4.5; dart(d,[o,hit,V(1.6,1.86,1.4)],ph-.5,ph,.026)
    nd=W('weak')-T0; v=.08+.50*back((t-nd+.5)/.6)*(t>nd-.5)+.025*math.sin(t*9)*ss(nd,nd+.4,t)+.03*math.sin(t*5); dm=dialmesh(float(np.clip(v,.03,.97))); m.merge(dm,mat((0.0,.0,2.7),rot((0,1,0),.06)))
    u=ss(nd-1.6,nd-.2,t); e,at=(lerp((-.9,1.7,6.4),(.5,1.8,6.0),t/D),(-.1,1.45,0)) if t<nd-1.0 else (lerp((.15,.75,4.55),(.05,.66,4.2),(t-nd+1)/(D-nd+1)),(0,.46,2.7)); return F.go(w,e,at,46,[(m,True),(d,False)],sun=False,TP=(.4,3.0,3.9),TR=6.5,TC=(1.25,1.1,.86),ds=4.,**WARM)
SH=[(0,light_torch),(W('Your voice')-.12,cut_spread),(W("If there's one")-.10,one_wall),(W("That's an echo")-.1,echo_clap),(W('But with walls')-.15,close_in),(W('All it hears')-.1,lambda F,t,T,D: close_in(F,t,T,D,1)),(W('two different tunnels')-1.5,tunnels),(G(2,'big')+.9,big_inside),(G(2,'small')-1.15,tunnels),(W('You can hear')-.1,fly_big),(W('One researcher')-.1,hum_wall),(W('painted where')-.2,bison),(W('When another')-.1,testers)]
s.shots_={(f.__name__,):a for a,f in SH[::-1]}
REEL=Reel(2,SH,[(W("That's an echo")+.35,G(0,'t1')-.1,'echo','one copy, a moment later'),(W("reverb")-.05,G(1,'t1')-.1,'reverb','thousands of copies at once'),(W("weak but")-.1,W('tenable',end=True)+1.0,'"statistically weak but tenable"','= maybe')])
