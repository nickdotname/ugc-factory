from person import *
ROCK=(.80,.68,.64)
def ico(m,c,r,col,sub=2,oid=None,**k):
    e=trimesh.creation.icosphere(sub); e.apply_scale(r if np.isscalar(r) else tuple(r)); e.apply_translation(c); m.tm(e,col=col,oid=oid,angle=k.pop('angle',70),**k)
def cyl(m,a,b_,r0,r1,col,seg=20,**k): P,F,N=tube([a,b_],[r0,r1],seg); m.add(P,F,col=col,angle=40,**k)
def bx(m,c,s,col,b_=.0,R=None,**k): t=rbox(*s,b_); m.tm(t,col=col,T=mat(c,R),angle=25,**k)
def lat(m,prof,c,col,seg=36,R=None,**k):
    P,F,U=lathe(prof,seg); m.add(P,F,col=col,T=mat(c,R),angle=k.pop('angle',35),**k)
def cloud(m,c,s,seed,col=(1,1,1)):
    r=np.random.default_rng(seed); o=newid(); n=9
    def f(P):
        d=None
        for i in range(n):
            x=(i/(n-1)-.5)*2; q=E_(P,(x*1.0,.10*(1-x*x)+r2[i]*.12,r3[i]*.1),(.30,.24+.16*(1-x*x),.25)); d=q if d is None else np.minimum(d,q)
        return np.maximum(d,-(P[:,1]+.10))
    r2=r.normal(size=n); r3=r.normal(size=n); t=march(f,(-1.5,-.3,-.6),(1.5,.8,.6),.06); m.tm(t,col=col,T=mat(c,s=s),oid=o,angle=60,layer=-2)
def ridge(m,z,x0,x1,y0,amp,seed,col,snow=None,rough=1.,n=90):
    r=np.random.default_rng(seed); x=np.linspace(x0,x1,n); y=np.zeros(n)
    for k in range(1,7): y+=np.sin((x-x0)/(x1-x0)*6.283*k*1.3+r.uniform(0,6))*amp/k**1.1*r.uniform(.6,1)
    y+=y0; y+=r.normal(size=n)*amp*.03*rough; o=newid(); P=np.r_[np.c_[x,y,np.full(n,z)],np.c_[x,np.full(n,y0-60),np.full(n,z)]]; j=np.arange(n-1); F=np.r_[np.c_[j,j+1,n+j],np.c_[j+1,n+j+1,n+j]]
    m.add(P,F,n=np.tile([0,.6,.8],(2*n,1)),uv=np.zeros((2*n,2)),col=col,oid=o,emis=3)
    if snow is not None:
        th=y0+amp*.12; X=np.linspace(x0,x1,n*6); Y=np.interp(X,x,y); zz=np.abs(((X/(amp*.42)+r.uniform())%1)*2-1)*amp*.20+np.abs(((X/(amp*.17))%1)*2-1)*amp*.07; ys=np.minimum(Y,th+zz); N_=len(X); Q=np.r_[np.c_[X,Y,np.full(N_,z+1.)],np.c_[X,ys,np.full(N_,z+1.)]]; j=np.arange(N_-1); k=(Y-ys)[:-1]+(Y-ys)[1:]>.02; j=j[k]; F=np.r_[np.c_[j,j+1,N_+j],np.c_[j+1,N_+j+1,N_+j]]; m.add(Q,F,n=np.tile([0,.6,.8],(2*N_,1)),uv=np.zeros((2*N_,2)),col=snow,oid=o,emis=3)
def pine(m,x,y,z,h,seed,col=(.16,.42,.32)):
    r=np.random.default_rng(seed); cyl(m,(x,y,z),(x,y+h*.25,z),h*.035,h*.03,(.42,.26,.2),8)
    for i in range(5):
        t=i/5; R=h*.24*(1-t*.82); y0=y+h*(.12+t*.72); P,F,U=lathe([(R,0),(R*.45,h*.13),(0.001,h*.26)],11); k=np.arange(len(P))%3==0; P[k,1]+=r.normal(size=k.sum())*h*.018; P[k]*=[1+.1*np.sin(seed),1,1]; m.add(P,F,col=np.array(col)*(.85+.3*t),T=mat((x,y0,z),rot((0,1,0),r.uniform(0,6))),angle=20)
def terrain(m,fn,x0,x1,z0,z1,n,col,layer=107-0,oid=None,uvs=.16):
    P,F,U=grid(lambda u,v:(x0+(x1-x0)*u,fn(x0+(x1-x0)*u,z0+(z1-z0)*v),z0+(z1-z0)*v),n,n); m.add(P,F[:,::-1],col=col,layer=layer,oid=oid,angle=40)
def tuft(m,x,y,z,s,seed,col=(.30,.62,.28)):
    r=np.random.default_rng(seed)
    for i in range(6): a=r.uniform(0,6.28); d=V(np.cos(a)*.45,1,np.sin(a)*.45)*s*r.uniform(.6,1.1); P,F,N=tube([(x,y,z),V(x,y,z)+d*.6,V(x,y,z)+d*V(1.5,1,1.5)],[s*.07,s*.055,.002],5); m.add(P,F,N,col=np.array(col)*r.uniform(.8,1.15))
def facetrock(c,r,seed,cell=.9,amp=.4,h=.09,extra=None):
    r=np.array(r,float); 
    def f(P):
        d=E_(P,(0,0,0),r); n=np.abs(d)<1.; d[n]+=cave.facet(P[n],cell,amp,seed); 
        return d if extra is None else extra(P,d)
    t=march(f,-r*1.3-.2,r*1.3+.2,h); t=t.simplify_quadric_decimation(face_count=int(len(t.faces)*.4)); t.apply_translation(c); return t
def capface(m,t,axis,val,col=(1,1,1),layer=3,uvs=.3,minA=.01):
    n=[0,0,0]; n[axis]=1; o=[0,0,0]; o[axis]=val; s=t.section(plane_origin=o,plane_normal=n); L=[l for l in s.discrete if len(l)>3]; ab=[a for a in range(3) if a!=axis]; ps=sorted([Polygon(l[:,ab]).buffer(0) for l in L],key=lambda p:-p.area); sh=ps[0]
    for p in ps[1:]:
        if p.area>minA: sh=sh.symmetric_difference(p)
    capoly(m,sh,axis,val,col,layer,uvs)
def capoly(m,sh,axis,val,col=(1,1,1),layer=3,uvs=.3,oid=None):
    ab=[a for a in range(3) if a!=axis]; oid=oid or newid()
    for g in (sh.geoms if hasattr(sh,'geoms') else [sh]):
        if g.area<1e-4: continue
        v,f=trimesh.creation.triangulate_polygon(g,engine='earcut'); P=np.zeros((len(v),3)); P[:,ab]=v; P[:,axis]=val; n=np.zeros((len(v),3)); n[:,axis]=1; m.add(P,f,n=n,uv=v*uvs,col=col,layer=layer,oid=oid)
SEA=[]
class World: 
    def __init__(s,R): s.R=R; s.objs=[]; s.kw={}
    def add(s,m,**k): clip=k.pop('clip',False); st=k.pop('stone',None); o=Obj(s.R,m,**k); o.clip=clip; s.objs.append(o); return o
DAY=dict(ambLo=(.42,.44,.66),ambHi=(.62,.64,.78),sunC=(1.10,1.05,.94),hazeK=.0,mott=1.2,vig=.12,TR=0.)
# ------------------------------------------------ dwarf in the rock
def dwarf_char(mouth=0.,blink=0.):
    m=Mesh(); red=hexc('#d8402f'); blue=hexc('#2f6fae'); beard=hexc('#f0a03c'); skin=hexc('#f0b088')
    for s in (-1,1): P,F=loft([(s*.13,.05,-.05),(s*.13,.07,.02),(s*.14,.06,.16),(s*.14,.05,.24)],[.07,.095,.085,.03],[.05,.075,.06,.03],(1,0,0),14); m.add(P,F,col=hexc('#6b3f2a')); cyl(m,(s*.12,.08,0),(s*.11,.34,0),.085,.10,hexc('#5b4a6e'))
    p=curve([(0,.26,0),(0,.42,.01),(0,.62,.01),(0,.80,0)],14); u=np.linspace(0,1,len(p)); P,F=loft(p,np.interp(u,[0,.3,.7,1],[.23,.27,.24,.15]),np.interp(u,[0,.3,.7,1],[.21,.25,.21,.14]),(1,0,0),26); m.add(P,F,uv=np.c_[P[:,0],P[:,1]]*2,col=blue,layer=2)
    th=np.linspace(0,6.283,25); P,F,N=tube(np.c_[.272*np.cos(th),.40+0*th,.01+.255*np.sin(th)],.03,8,False); m.add(P,F,N,col=hexc('#4a2c20')); bx(m,(0,.40,.27),(.10,.08,.03),hexc('#ffc93c'),.01)
    ico(m,(0,.90,.02),(.17,.165,.16),skin,3); ico(m,(0,.885,.19),(.055,.05,.05),hexc('#f08a6a'),2)
    for s in (-1,1):
        ico(m,(s*.075,.935,.145),(.034,.036*(1-.9*blink),.022),(1,1,.96),2); ico(m,(s*.075,.935,.166),(.015,.018*(1-.9*blink),.008),(.12,.08,.10),2); ico(m,(s*.175,.90,.01),(.03,.05,.04),skin)
        P,F=loft(curve([(s*.03,.985,.17),(s*.08,1.0,.165),(s*.135,.975,.12)],8),[.018]*8+[.006],[.014]*9,(0,1,0),8); m.add(P,F,col=beard*np.array(1.) if False else np.array(beard)*.85)
    ico(m,(0,.822,.150),(.045,.012+.035*mouth,.03),(.35,.08,.10),2)
    r=np.random.default_rng(2)
    for ring in range(3):
        n=13-ring*2
        for i in range(n):
            a=np.pi*(-.02+1.04*i/(n-1)); x=.155*np.cos(a)*(1-.12*ring); z=.02+.15*np.sin(a)+.012*ring; y=.86-.05*ring-.055*np.sin(a); L=.20+.14*np.sin(a)-.03*ring; o=V(x,y,z)
            if ring==0 and abs(np.cos(a))<.25: continue
            pth=curve([o,o+V(x*.18,-L*.5,.05*np.sin(a)),o+V(-x*.35,-L,.02)],8); P,F,N=tube(pth,np.interp(np.linspace(0,1,len(pth)),[0,.3,1],[.026,.038,.003]),7); m.add(P,F,N,col=np.array(beard)*r.uniform(.82,1.08))
    for s in (-1,1): P,F,N=tube(curve([(s*.01,.852,.19),(s*.08,.835,.185),(s*.15,.80,.13)],8),np.linspace(.026,.004,9),8); m.add(P,F,N,col=np.array(beard)*1.05)
    prof=[(.19,.0),(.195,.03),(.17,.08),(.12,.18),(.07,.27),(.03,.34),(.004,.37)]; P,F,U=lathe(prof,22); P[:,0]+=np.clip(P[:,1]-.12,0,1)**1.5*1.2; P[:,1]+=.97; P[:,2]+=.0; m.add(P,F,col=red,layer=2,uv=np.c_[P[:,0],P[:,1]]*2); P,F,N=tube(np.c_[.192*np.cos(th),.98+0*th,.0+.188*np.sin(th)],.03,8,False); m.add(P,F,N,col=hexc('#fff0d0'))
    for i,s in enumerate((-1,1)): # arms cupping mouth
        p=curve([(s*.20,.74,.02),(s*.40,.58,.12),(s*.215,.735,.25)],12); P,F=loft(p,np.linspace(.07,.052,len(p)),np.linspace(.07,.05,len(p)),(0,1,0),12); m.add(P,F,col=blue,layer=2,uv=np.c_[P[:,0],P[:,1]]*2)
        for k in range(4): a=V(s*(.205-.012*k),.745+.026*k,.285); P,F,N=tube([a,a+V(-s*.012,.02,.045),a+V(-s*.035,.03,.075)],[.02,.019,.014],8); m.add(P,F,N,col=skin)
        ico(m,(s*.205,.765,.27),(.045,.06,.045),skin)
    return m
def world_dwarf(R):
    w=World(R); m=Mesh(); hf=lambda x,z:.25*np.sin(x*.5+1)*np.cos(z*.45)+.10*np.sin(x*1.7+z)-np.clip(-z-5,0,40)*.35
    terrain(m,hf,-26,26,-24,9,90,(.52,.80,.36),107)
    ridge(m,-160,-190,190,14,22,3,hexc('#8fa9d6'),snow=(.96,.98,1.)); ridge(m,-120,-160,160,4,16,5,hexc('#5f86b5'),snow=(.88,.94,1.)); ridge(m,-80,-120,120,-4,10,8,hexc('#3f7a78'))
    m.add([(-200,-9,-140),(200,-9,-140),(200,-9,-18),(-200,-9,-18)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#2f8fc0'),emis=3)
    r=np.random.default_rng(1)
    for i in range(26): x=r.choice([-1,1])*r.uniform(4.5,18); z=r.uniform(-10,-1.5); pine(m,x,hf(x,z)-.1,z,r.uniform(2.2,4.8),i)
    for i in range(90): x=r.uniform(-8,8); z=r.uniform(-3,6); tuft(m,x,hf(x,z)-.02,z,r.uniform(.12,.3),i,(.36,.68,.30))
    for i in range(30): x=r.uniform(-8,8); z=r.uniform(-1,6); pebble(m,x,z,r.uniform(.06,.25),i,(.7,.68,.72),hf(x,z))
    for i in range(26): x=r.uniform(-7,7); z=r.uniform(1,6); y=hf(x,z); cyl(m,(x,y,z),(x,y+.22,z),.008,.008,(.3,.6,.3),5); ico(m,(x,y+.24,z),(.05,.035,.05),[hexc('#ffd23f'),hexc('#ff6f91'),(1,1,1)][i%3],1)
    for i,(x,y,z,s) in enumerate(((-38,34,-110,16),(40,40,-120,20),(4,46,-140,12))): cloud(m,(x,y,z),s,i)
    w.add(m)
    def room(P,d): return np.maximum(d,-np.maximum(E_(P,(0,-.12,.3),(1.08,.86,1.1)),-(P[:,1]+.72)))
    t=facetrock((0,1.15,0),(2.3,1.75,1.8),12,1.2,.45,.075,room); b_=Mesh(); b_.tm(t,col=(.74,.74,.82),layer=100,angle=24); w.add(b_,clip=True)
    c=Mesh(); capface(c,t,2,.45,col=(.92,.92,1.02),uvs=.28); w.add(c)
    d=Mesh(); 
    for i in range(16): x=r.uniform(-1.9,1.9); z=r.uniform(-.8,.35); l=t.ray.intersects_location([(x,5,z)],[(0,-1,0)],multiple_hits=False)[0]; 
    # furniture
    bx(d,(.62,.60,-.25),(.42,.05,.34),hexc('#c07a44'),.01,layer=106); [cyl(d,(.62+a*.16,.42,-.25+b2*.12),(.62+a*.16,.58,-.25+b2*.12),.02,.02,hexc('#8a5230'),8) for a in(-1,1) for b2 in(-1,1)]
    cyl(d,(.62,.62,-.25),(.62,.74,-.25),.035,.032,(1,.96,.86),12); ico(d,(.62,.79,-.25),(.022,.05,.022),(1.,.75,.25),2,emis=2)
    for i in range(3): bx(d,(-.72,.62+.17*i,-.42),(.44,.03,.2),hexc('#a4683a'),.005); [ico(d,(-.86+.13*k,.67+.17*i,-.42),(.045,.05,.045),[hexc('#e85d4a'),hexc('#3fa7d6'),hexc('#ffd23f'),hexc('#7fd069')][(i+k)%4]) for k in range(3)]
    w.add(d); w.cz=.45
    w.dw=[w.add(dwarf_char(a),M=mat((-.02,.43,-.12),rot((0,1,0),.18))) for a in (0.,1.)]
    w.kw={**DAY,'bgA':hexc('#bfe6f5'),'bgB':hexc('#3f9fe0'),'clipN':(0,0,1),'clipD':.45,'TR':2.0,'TP':(.45,1.15,.15),'TC':(1.3,1.0,.6),'ds':7.}; w.light=dict(L=(-.45,.75,.62),center=(0,1,0),size=26); return w
# ------------------------------------------------ mountain spirit
def yama_char(arms=0.,mouth=0.):
    m=Mesh(); fur=hexc('#c9b8f0'); face=hexc('#ffe9cf'); r=np.random.default_rng(4)
    ico(m,(0,.52,0),(.40,.46,.36),np.array(fur)*.8,3); ico(m,(0,1.08,.03),(.33,.29,.29),np.array(fur)*.85,3)
    def furry(c,rad,n,L,lo=-1.,skip=None):
        for i in range(n):
            y=1-2*(i+.5)/n; a=i*2.399; q=math.sqrt(1-y*y); d=V(q*np.cos(a),y,q*np.sin(a))
            if y<lo or (skip and skip(d)): continue
            o=np.array(c)+d*np.array(rad)*.92; g=d*.5+V(0,-.75,0); g/=np.linalg.norm(g); l=L*r.uniform(.75,1.2); P,F,N=tube([o-g*l*.2,o,o+g*l*.5+d*.02,o+g*l],[.01,.05,.04,.002],7); m.add(P,F,N,col=np.array(fur)*r.uniform(.86,1.08))
    furry((0,.52,0),(.40,.46,.36),150,.20,-.85); furry((0,1.08,.03),(.33,.29,.29),110,.15,-.8,lambda d:d[2]>.52 and abs(d[0])<.72 and -.62<d[1]<.60)
    ico(m,(0,1.05,.20),(.235,.20,.15),face,3)
    for s in (-1,1):
        ico(m,(s*.095,1.09,.325),(.042,.052,.02),(.13,.08,.16),2,gloss=0); ico(m,(s*.095+.012,1.11,.345),(.013,.015,.006),(1,1,1),1,emis=2); ico(m,(s*.16,1.0,.30),(.035,.022,.02),hexc('#ff9b8a'),2)
        ico(m,(s*.24,1.36,-.02),(.115,.13,.06),np.array(fur)*.9,3); ico(m,(s*.24,1.355,.03),(.07,.085,.03),face,2); 
        e=V(s*(.62-.18*arms),.62+.62*arms,.12); p=curve([(s*.32,.76,.02),V(s*.52,.66+.22*arms,.08),e],10); P,F=loft(p,np.linspace(.095,.075,len(p)),np.linspace(.095,.075,len(p)),(0,0,1),12); m.add(P,F,col=fur)
        for k in range(16): j=r.integers(1,len(p)-1); a=r.uniform(0,6.28); o=p[j]+V(0,np.sin(a),np.cos(a))*.07; P,F,N=tube([o,o+V(0,-.05,.0),o+V(s*.02,-.13,0)],[.03,.03,.002],6); m.add(P,F,N,col=np.array(fur)*r.uniform(.86,1.05))
        ico(m,e,(.085,.085,.08),face,2); ico(m,(s*.19,.10,.20),(.13,.085,.17),face,2)
    ico(m,(0,1.035,.35),(.03,.02,.018),(.3,.14,.2),2); ico(m,(0,.955,.325),(.035+.02*mouth,.010+.045*mouth,.025),(.45,.10,.16),2)
    return m
def world_yama(R):
    w=World(R); m=Mesh()
    t=facetrock((0,-3.1,0),(5.2,3.3,4.2),21,1.5,.55,.14); p=Mesh(); V_=t.vertices; c=np.where((V_[:,1:2]>-1.15),(1.0,1.0,1.06),(.62,.50,.66)); 
    f=t.triangles_center; sn=(f[:,1]>-1.25+.35*np.sin(f[:,0]*2.3))&(t.face_normals[:,1]>.25); o=newid()
    a=trimesh.Trimesh(t.vertices,t.faces[sn],process=True); b_=trimesh.Trimesh(t.vertices,t.faces[~sn],process=True); p.tm(a,col=(.98,.98,1.06),oid=o,angle=30); p.tm(b_,col=(.70,.56,.74),layer=100,oid=newid(),angle=24); w.add(p); w.t=t
    ridge(m,-200,-408,408,8,30,11,hexc('#f2a6a0'),snow=(1.,.93,.88)); ridge(m,-150,-323,323,-6,20,14,hexc('#d97f98')); ridge(m,-110,-255,255,-14,14,16,hexc('#9a5f94')); ridge(m,-70,-170,170,-14,8,19,hexc('#5f4684'))
    ico(m,(46,42,-230),30,hexc('#ff5a4d'),4,emis=2)
    for i,(x,y,z,s) in enumerate(((-48,-8,-120,22),(40,-14,-95,20),(-10,-17,-80,17),(-70,22,-160,18),(70,34,-190,16))): cloud(m,(x,y,z),s,i+20,(1.,.93,.90))
    r=np.random.default_rng(6)
    for i in range(16):
        x=r.choice([-1,1])*r.uniform(2.0,4.6); z=r.uniform(-1.5,2.2); l=t.ray.intersects_location([(x,5,z)],[(0,-1,0)],multiple_hits=False)[0]
        if len(l): pine(m,x,l[0][1]-.15,z,r.uniform(1.0,2.2),i+50,(.20,.40,.42))
    w.add(m); l=t.ray.intersects_location([(0,5,.5)],[(0,-1,0)],multiple_hits=False)[0][0]; w.top=l
    w.ch=[w.add(yama_char(a,mm),M=mat(l+V(0,-.06,0))) for a,mm in ((0,0),(1.,1.))]
    w.kw={**DAY,'ambLo':(.50,.36,.60),'ambHi':(.74,.56,.72),'sunC':(1.18,1.0,.86),'bgA':hexc('#ffd9a0'),'bgB':hexc('#f0798a'),'ds':8.}; w.light=dict(L=(.7,.55,.45),center=(0,0,0),size=22); return w
# ------------------------------------------------ Echo turning to stone
def echo_char(armup=0.,mouth=.6):
    m=Mesh(); skin=hexc('#f0b48c'); dress=hexc('#fff2dc')
    # dress: one smooth bell with a gathered waist and a soft, open neckline
    p=curve([(0,.02,0),(0,.45,.0),(0,.90,0),(0,1.10,.005),(0,1.22,.015),(0,1.285,.018),(0,1.31,.016)],40); y=p[:,1]; n=72
    Y=[.02,.45,.90,1.06,1.12,1.20,1.27,1.31]; P,F=loft(p,np.interp(y,Y,[.36,.265,.170,.140,.138,.150,.156,.150]),np.interp(y,Y,[.31,.225,.150,.118,.116,.128,.124,.110]),(1,0,0),n)
    th=np.arange(n)/n*2*np.pi; k=len(p); fold=np.concatenate([1+np.interp(y[i],[0,.9,1.1,1.31],[.085,.045,.018,.022])*np.sin(th*12+.3*np.sin(i*.15)) for i in range(k)]+[[1,1]]); P[:,0]*=fold; P[:,2]*=fold; m.add(P,F,col=dress,angle=50)
    q=np.linspace(0,6.283,37); P,F,N=tube(np.c_[.146*np.cos(q),1.10+0*q,.005+.124*np.sin(q)],.013,8,False); m.add(P,F,N,col=hexc('#ffc93c'))
    # body, arms and hands are one surface, so nothing can look detached
    arms=[]
    for i,s in enumerate((-1,1)):
        a=V(s*.150,1.352,0); wr=V(s*.215,1.47,.20) if i==0 else V(s*(.40+.04*armup),1.18+.35*armup,.20); e=V(s*.345,1.215,.11) if i==0 else V(s*.345,1.13,.05)
        fd=norm(wr-e) if i else norm(V(s*-.45,1,.35)); pn=V(1.*-s,0,.25) if i==0 else V(0,-.6,.5); pn=norm(pn-fd*(pn@fd)); arms.append((a,e,wr,np.c_[np.cross(fd,pn),fd,pn],wr+fd*.10,s))
        d=norm(wr-e); c=e+(wr-e)*.72; P,F,N=tube(np.array([c-d*.022,c-d*.007,c+d*.007,c+d*.022]),.036,16); m.add(P,F,N,col=hexc('#ffc93c'))
    def body(P):
        d=E_(P,(0,1.27,.005),(.135,.13,.092)); d=sm(d,C_(P,(-.135,1.345,0),(.135,1.345,0),.044,.044),.05); d=sm(d,C_(P,(0,1.34,.0),(0,1.49,.012),.050,.046),.05)
        for a,e,wr,T,o,s in arms:
            d=sm(d,C_(P,a,e,.045,.034),.03); d=sm(d,C_(P,e,wr,.034,.026),.016); Q=(P-o)@T; Q=Q*np.array([1 if s<0 else -1,1,1]); nr=np.linalg.norm(Q,axis=1)<.26; g=np.full(len(P),.2)
            if nr.any(): g[nr]=handsdf(Q[nr],.35,.10)
            d=sm(d,g,.012)
        return d
    m.tm(march(body,(-.47,1.05,-.13),(.56,1.80,.36),.0042),col=skin,oid=IDS['skin'],angle=60,layer=-2)
    for s in (-1,1):
        P,F,N=tube(curve([(s*.088,1.285,.112),(s*.100,1.352,.070),(s*.104,1.394,.005),(s*.098,1.350,-.055),(s*.085,1.28,-.100)],24),.013,8); m.add(P,F,N,col=dress)
        ico(m,V(s*.100,1.392,.022),(.018,.016,.018),hexc('#ffc93c'),2)
    from human import head2; m.merge(head2(0,mouth,.5,skin='d',hair='long',haircol='#a04a2c'),mat((0,1.62,.03)))
    for i in range(15): a=np.pi*(i/14); c=V(.100*np.cos(a),1.722+.0*np.sin(a),.0+.100*np.sin(a)); ico(m,c,(.022,.013,.013),(.36,.70,.34),1); 
    return m
def world_echo(R):
    w=World(R); m=Mesh(); hf=lambda x,z:.12*np.sin(x*.6)*np.cos(z*.5)-np.clip(-z-6,0,40)*.3
    terrain(m,hf,-26,26,-22,8,80,(.86,.84,.48),107)
    ridge(m,-160,-330,330,6,14,31,hexc('#9db4e6')); ridge(m,-110,-255,255,-2,9,33,hexc('#7a9fd0')); ridge(m,-60,-90,90,-6,6,35,hexc('#6fa36a'))
    m.add([(-200,-8.4,-150),(200,-8.4,-150),(200,-8.4,-14),(-200,-8.4,-14)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#2aa7c9'),emis=3)
    r=np.random.default_rng(2)
    def column(x,z,h,brk=False):
        n=20*4; th=np.linspace(0,2*np.pi,n+1); y=hf(x,z); bx(m,(x,y+.1,z),(1.1,.3,1.1),(.96,.90,.82),.03); lat(m,[(.50,.25),(.52,.32),(.50,.40),(.42,.45)],(x,y,z),(.98,.93,.85))
        P,F,U=grid(lambda u,v:((.40-.05*v)*(1-.09*np.abs(np.sin(u*np.pi*16)))*np.cos(u*6.2832),.45+h*v+(.22*np.sin(u*6.28*2+1)*(v>.99) if brk else 0),(.40-.05*v)*(1-.09*np.abs(np.sin(u*np.pi*16)))*np.sin(u*6.2832)),128,8); m.add(P,F,col=(.98,.94,.86),T=mat((x,y,z)),angle=30)
        if not brk: lat(m,[(.36,h+.45),(.46,h+.60),(.50,h+.66)],(x,y,z),(.98,.93,.85)); bx(m,(x,y+h+.75,z),(1.05,.18,1.05),(.96,.90,.82),.02)
        else: c=Polygon([(.35*np.cos(a),.35*np.sin(a)) for a in th[:-1:4]]); capoly(m,affinity.translate(c,x,z),1,y+.45+h-.05,(.8,.74,.70),-1)
    column(-3.6,-3,4.4); column(-6.8,-3.4,4.4); column(3.7,-3.2,2.1,True); column(7.0,-3.0,4.4); bx(m,(-5.2,5.75,-3.2),(5.4,.55,1.1),(.95,.89,.80),.04)
    lat(m,[(.0,0),(.34,0),(.36,1.3),(.0,1.3)],(4.9,.36,-1.4),(.97,.92,.84),20,R=rot((0,0,1),1.57)@rot((1,0,0),.3))
    for i in range(80): x=r.uniform(-8,8); z=r.uniform(-4,5); tuft(m,x,hf(x,z)-.02,z,r.uniform(.12,.28),i,(.62,.74,.34))
    for i in range(40): x=r.uniform(-8,8); z=r.uniform(-3,5); pebble(m,x,z,r.uniform(.05,.2),i,(.9,.85,.8),hf(x,z))
    for (x,z,s) in ((-1.9,-4.6,2.6),(9,-6,3.4)): # olive trees
        y=hf(x,z); P,F,N=tube(curve([(x,y,z),(x+.12*s,y+.35*s,z),(x-.05*s,y+.65*s,z),(x+.1*s,y+.9*s,z)],14),np.linspace(.11*s,.05*s,13),9); m.add(P,F,N,col=(.62,.48,.40))
        for i in range(16): a=r.uniform(0,6.28); q=r.uniform(0,.42)*s; rr=r.uniform(.14,.24)*s; t=trimesh.creation.icosphere(2); t.vertices*=(1+.13*np.sin(t.vertices[:,:1]*9)+.13*np.cos(t.vertices[:,1:2]*8)); t.apply_scale(rr); t.apply_translation((x+q*np.cos(a),y+s*(.95+r.uniform(-.1,.28)),z+q*np.sin(a))); m.tm(t,col=np.array((.50,.66,.42))*r.uniform(.85,1.15),angle=20)
    for i,(x,y,z,s) in enumerate(((-40,30,-110,16),(34,24,-100,14),(80,44,-130,18))): cloud(m,(x,y,z),s,i+40)
    w.add(m); w.ch=w.add(echo_char(1.,.7),M=mat((.35,hf(.35,0)-.02,0),rot((0,1,0),.0)))
    w.kw={**DAY,'bgA':hexc('#cdeefa'),'bgB':hexc('#3a93e6'),'ds':6.}; w.light=dict(L=(-.55,.52,.85),center=(0,1,0),size=24); return w

# ------------------------------------------------ cushions / sabine
def world_cush(R):
    w=World(R); m=Mesh(); r=np.random.default_rng(3)
    m.add([(-9,0,-5),(9,0,-5),(9,0,6),(-9,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-9,-5),(9,-5),(9,6),(-9,6)])*.35,col=(.95,.78,.62),layer=106)
    # curved lecture hall wall with panels + arched windows
    th=np.linspace(-.08*np.pi,1.08*np.pi,70); ps=np.c_[7.2*np.cos(th),0*th,1-5.6*np.sin(th)]
    for prof,col in (([(0,0),(0,1.5)],'#7a4a3a'),([(.12,1.5),(.12,1.62),(0,1.62)],'#5d3730'),([(0,1.62),(0,8)],'#ecca9c'),([(.10,0),(.10,.28),(0,.30)],'#5d3730')): P,F=sweep([(-x,y) for x,y in prof],ps); m.add(P,F,col=hexc(col),angle=30)
    for i in range(13):
        a=np.pi*(.03+.94*i/12.); c=V(7.2*np.cos(a),0,1-5.6*np.sin(a)); tn=norm(V(-7.2*np.sin(a),0,-5.6*np.cos(a))); nr=np.cross(tn,V(0,1,0)); nr*=np.sign(nr@(V(0,0,1.5)-c)); R_=np.c_[np.cross(V(0,1,0),nr),V(0,1,0),nr]; c=c+nr*.02
        bx(m,c+V(0,.86,0),(1.05,.90,.06),hexc('#96604a'),.02,R=R_)
        if i%2==0:
            q=np.linspace(0,np.pi,13); sh=Polygon([(-.46,0),(.46,0)]+[(.46*np.cos(t),2.0+.46*np.sin(t)) for t in q]); t=trimesh.creation.extrude_polygon(sh.buffer(.10),.08); m.tm(t,col=hexc('#fff0d2'),T=mat(c+V(0,1.95,0),R_)); t=trimesh.creation.extrude_polygon(sh,.10); m.tm(t,col=hexc('#2c4f8f'),T=mat(c+V(0,1.95,0),R_),layer=-2)
            for y in (.65,1.3,1.95): bx(m,c+V(0,1.95+y,0)+nr*.11,(.92,.045,.03),hexc('#fff0d2'),R=R_)
            bx(m,c+V(0,3.12,0)+nr*.11,(.045,2.35,.03),hexc('#fff0d2'),R=R_)
    # organ pipe + stand
    bx(m,(-2.75,.30,.9),(1.55,.60,.62),hexc('#8a4a30'),.02); bx(m,(-2.75,.62,.9),(1.68,.07,.74),hexc('#5d3230'),.01); bx(m,(-2.75,.30,1.22),(1.3,.36,.03),hexc('#a85f3e'),.01)
    for i,h in enumerate((1.25,1.6,1.95,1.6,1.25)):
        x=-3.33+.29*i; lat(m,[(.02,.64),(.105,.90),(.115,.95),(.115,.95+h),(.125,.96+h),(.125,1.0+h),(.09,1.0+h),(.09,.8)],(x,0,.92),[hexc('#ffd670'),hexc('#f2be4e')][i%2],22,gloss=.8); bx(m,(x,1.04,1.03),(.11,.07,.03),(.18,.10,.12)); bx(m,(x,1.10,1.045),(.13,.025,.03),hexc('#fff0c0'))
    bx(m,(-2.75,1.75,1.06),(1.6,.07,.05),hexc('#8a4a30'),.01)
    w.add(m); cols=[hexc(h) for h in ('#d8402f','#2f8f8a','#ffb52e','#7a5cc8','#e8697d','#3f7fd0')]; w.c=[]
    def cush(col):
        c=Mesh(); P,F,U=grid(lambda u,v:(_sq(u,v,0),_sq(u,v,1),_sq(u,v,2)),48,16); c.add(P,F,col=col,angle=60,layer=2,uv=np.c_[P[:,0],P[:,2]]*1.5)
        t=np.linspace(0,2*np.pi,65); s=(np.abs(np.cos(t))**5+np.abs(np.sin(t))**5)**(-1/5.); P,F,N=tube(np.c_[.42*s*np.cos(t),0*t,.42*s*np.sin(t)],.022,8,False); c.add(P,F,N,col=np.array(col)*.62); ico(c,(0,.115,0),(.035,.02,.035),np.array(col)*.55,2)
        for a in (.785,2.356,3.927,5.498): ico(c,(.50*np.cos(a),0,.50*np.sin(a)),(.05,.04,.05),hexc('#ffe9b8'),1)
        return c
    def _sq(u,v,k):
        t=u*2*np.pi; p=(v-.5)*np.pi; s=(np.abs(np.cos(t))**5+np.abs(np.sin(t))**5)**(-1/5.); q=np.cos(p)**.55; h=.15*np.sin(p); dim=1-.35*np.exp(-((1-np.cos(p))*3)**0 *0) 
        x=.42*s*np.cos(t)*q; z=.42*s*np.sin(t)*q; r2=np.hypot(x,z); return (x,h*(1-.45*np.exp(-(r2/.09)**2)),z)[k]
    for i in range(16): o=w.add(cush(cols[i%6])); w.c.append(o)
    w.pos=[]; yy=0
    for i in range(16):
        x=[-.05,.98,-1.0,.45,-.52,.02,1.45,-1.5,.5,-.5,0,.95,-.98,.42,-.42,.03][i]; lvl=[0,0,0,1,1,2,0,0,2,2,3,1,1,3,3,4][i]; w.pos.append((x,.14+lvl*.235,.9+.1*np.sin(i*2.1),np.sin(i*4.3)*.25))
    w.kw={**DAY,'ambLo':(.40,.36,.58),'ambHi':(.56,.50,.68),'sunC':(1.2,1.05,.82),'bgA':hexc('#caa07a'),'bgB':hexc('#caa07a'),'ds':6.,'TR':9.,'TP':(1.8,3.2,3.6),'TC':(1.15,.95,.70)}; w.light=dict(L=(-.55,.8,.5),center=(0,1,0),size=20); return w
# ------------------------------------------------ headphones with a room inside
def small_person(m,p,s,col,skin=(.75,.48,.34),hair=(.18,.10,.12)):
    o=np.array(p,float); 
    for k in (-1,1): cyl(m,o+V(k*.10,0,0)*s,o+V(k*.09,.75,0)*s,.075*s,.09*s,(.22,.28,.48),10); ico(m,o+V(k*.10,.04,.05)*s,(.08*s,.05*s,.13*s),(.95,.92,.88),1)
    pp=[o+V(0,.70,0)*s,o+V(0,1.0,0)*s,o+V(0,1.32,0)*s,o+V(0,1.42,0)*s]; P,F=loft(pp,np.array([.17,.17,.20,.08])*s,np.array([.12,.12,.13,.07])*s,(1,0,0),16); m.add(P,F,col=col); ico(m,o+V(0,1.60,.0)*s,np.array((.13,.155,.14))*s,skin,2); ico(m,o+V(0,1.665,-.03)*s,np.array((.145,.12,.145))*s,hair,2)
    for k in (-1,1): ico(m,o+V(k*.05,1.60,.128)*s,np.array((.018,.024,.012))*s,(.1,.06,.08),1)
    ico(m,o+V(0,1.525,.122)*s,np.array((.045,.03,.02))*s,(.45,.1,.14),1)
    for k in (-1,1): P,F,N=tube(curve([o+V(k*.16,1.31,0)*s,o+V(k*.30,1.05,.10)*s,o+V(k*.17,1.17,.27)*s],10),.058*s,10); m.add(P,F,N,col=col); ico(m,o+V(k*.16,1.20,.31)*s,np.array((.055,.06,.06))*s,skin,2)
def world_head(R):
    w=World(R); m=Mesh()
    m.add([(-9,0,-6),(9,0,-6),(9,0,6),(-9,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-9,-6),(9,-6),(9,6),(-9,6)])*.22,col=(.92,.72,.60),layer=106)
    P,F,U=grid(lambda u,v:(-9+18*u,6*v,-3.2+0*u),1,1); m.add(P,F,col=hexc('#2f7f86'),n=np.tile([0,0,1.],(len(P),1)))
    for i in range(7): bx(m,(-7.5+2.5*i,3,-3.15),(.06,6,.06),hexc('#256a72'))
    red=hexc('#e0452f'); yel=hexc('#ffc93c'); dk=hexc('#3a2a3c')
    # headphones lying: band arc in XY plane, cups on both ends facing +z (front one cut open)
    th=np.linspace(.0,np.pi,40); path=np.c_[2.15*np.cos(th),1.35+2.1*np.sin(th),-1.02*np.ones(40)]; P,F=loft(path,.13,.30,(0,0,1),14); m.add(P,F,col=dk); P,F=loft(path[8:-8]*[.955,1,1]+[0,-.06,0],.10,.26,(0,0,1),14); m.add(P,F,col=red)
    for s in (-1,1):
        x=s*2.15; bx(m,(x,1.55,-1.0),(.18,.7,.22),yel,.03)
        for k in range(3): cyl(m,(x-.0,1.35+.2*k,-.89),(x,1.35+.2*k,-.87),.035,.035,dk,8)
    c=(-2.15,1.12,-.1); lat(m,[(.0,-.42),(.80,-.42),(.92,-.30),(.95,0),(.92,.10)],c,red,40,R=rot((1,0,0),np.pi/2),gloss=1.); P,F,U=lathe([(.92+.13*np.cos(t),.22+.13*np.sin(t)) for t in np.linspace(0,6.283,15)],44); m.add(P,F,col=dk,T=mat(c,rot((1,0,0),np.pi/2)),gloss=.6); 
    q=np.linspace(0,6.283,37); m.add(np.r_[[[0,0,.12]],np.c_[.85*np.cos(q),.85*np.sin(q),np.full(37,.12)]]+c,[(0,i+1,i+2) for i in range(36)],col=(.25,.18,.24)); [cyl(m,V(*c)+V(.17*i,.17*j,.12),V(*c)+V(.17*i,.17*j,.135),.05,.05,(.12,.08,.12),8) for i in range(-4,5) for j in range(-4,5) if i*i+j*j<18]
    C=V(2.15,1.12,-.1); w.C=C # open cup with room
    P,F,U=lathe([(.92+.13*np.cos(t),.22+.13*np.sin(t)) for t in np.linspace(0,6.283,15)],44); m.add(P,F,col=dk,T=mat(C,rot((1,0,0),np.pi/2)),gloss=.6); lat(m,[(.95,.10),(.95,-.55),(.80,-.80),(0,-.80)],C,red,40,R=rot((1,0,0),np.pi/2),gloss=1.)
    # room: half-cylinder clipped box inside radius .84
    rm=Mesh(); D=.72; fl=-.50; 
    bx(rm,C+V(0,fl-.03,-.32),(1.5,.06,.95),hexc('#c98b5a'),layer=106); q8=np.linspace(0,6.283,49); rm.add(np.r_[[[0,0,-.72]],np.c_[.86*np.cos(q8),.86*np.sin(q8),np.full(49,-.72)]]+C,[(0,i+1,i+2) for i in range(48)],n=np.tile([0,0,1.],(50,1)),uv=np.zeros((50,2)),col=(1.,.86,.62))
    [bx(rm,C+V(x_,(math.sqrt(.70-x_*x_)+fl)/2,-.715),(.03,math.sqrt(.70-x_*x_)-fl,.01),hexc('#f0b95a')) for x_ in np.linspace(-.72,.72,11)]
    for s in (-1,1): P,F,U=grid(lambda u,v:(s*(.74+0*u),fl+.92*v,-.72+.80*u),1,1); rm.add(P+C,F,n=np.tile([-s*1.,0,0],(4,1)),uv=U,col=hexc('#e8a24a'))
    bx(rm,C+V(-.30,fl+.12,-.50),(.56,.16,.26),hexc('#3f7fd0'),.02); bx(rm,C+V(-.30,fl+.27,-.62),(.56,.26,.09),hexc('#356fb8'),.02); [bx(rm,C+V(-.30+s*.29,fl+.18,-.50),(.08,.26,.28),hexc('#356fb8'),.02) for s in(-1,1)]
    cyl(rm,C+V(.56,fl,-.55),C+V(.56,fl+.62,-.55),.012,.012,dk,8); lat(rm,[(.14,0),(.08,.17)],C+V(.56,fl+.58,-.55),hexc('#fff0c0'),20); bx(rm,C+V(.02,.17,-.70),(.34,.26,.02),hexc('#fff5df')); bx(rm,C+V(.02,.17,-.69),(.28,.20,.02),hexc('#5fc3d6')); 
    small_person(rm,C+V(.18,fl,-.28),.40,hexc('#ffcf57'))
    cyl(rm,C+V(.40,fl,-.12),C+V(.40,fl+.50,-.12),.008,.008,dk,8); cyl(rm,C+V(.40,fl,-.12),C+V(.40,fl+.012,-.12),.05,.05,dk,16); cyl(rm,C+V(.40,fl+.50,-.12),C+V(.345,fl+.555,-.135),.010,.013,dk,10); ico(rm,C+V(.33,fl+.572,-.139),(.026,.026,.026),(.75,.75,.8),2,gloss=1.); 
    m.merge(rm)
    # cable
    P,F,N=tube(curve([(2.15,.18,-.1),(2.3,.06,.8),(1.0,.05,1.6),(-.6,.05,1.0),(-1.8,.05,1.8),(-4,.05,1.5),(-7,.05,2.6)],60),.045,8); m.add(P,F,N,col=dk)
    for i,(x,z,c_) in enumerate(((4.6,.6,'#ffc93c'),(-4.6,-.6,'#7a5cc8'))): # records leaning / pencil
        lat(m,[(0,0),(1.0,0),(1.0,.03),(0,.03)],(x,.02,z),(.16,.12,.18),48,gloss=.8); [lat(m,[(q_,.032),(q_+.01,.036)],(x,.02,z),(.36,.30,.40),48) for q_ in (.5,.62,.74,.86)]; lat(m,[(0,.03),(.34,.03),(.34,.045),(0,.045)],(x,.02,z),hexc(c_),32); cyl(m,(x,.06,z),(x,.075,z),.04,.04,(.1,.08,.1),10)
    w.add(m); w.kw={**DAY,'ambLo':(.38,.38,.60),'ambHi':(.56,.55,.70),'sunC':(1.15,1.05,.9),'bgA':hexc('#2f7f86'),'bgB':hexc('#2f7f86'),'ds':4.,'mott':2.2,'TR':2.3,'TP':tuple(C+V(.35,.35,-.05)),'TC':(1.3,1.08,.72)}; w.light=dict(L=(-.45,.72,.75),center=(0,1,0),size=16); return w
# ------------------------------------------------ bathroom door
def world_door(R):
    w=World(R); m=Mesh(); W=3.
    def wall(x0,x1,y0,y1,z,layer=105,col=(.70,.92,.90)):
        P,F,U=grid(lambda u,v:(x0+(x1-x0)*u,y0+(y1-y0)*v,z+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),col=col,layer=layer-100,uv=P[:,:2]*.5)
    hall=hexc('#d98a4a'); 
    for x0,x1,y0,y1 in ((-6,-.62,0,4.4),(.62,6,0,4.4),(-.62,.62,2.35,4.4)): P,F,U=grid(lambda u,v:(x0+(x1-x0)*u,y0+(y1-y0)*v,0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#e0a35c'))
    for x0,x1 in ((-6,-.74),(.74,6)): 
        bx(m,((x0+x1)/2,.55,.03),(x1-x0,1.1,.06),hexc('#8f4a34')); bx(m,((x0+x1)/2,1.13,.05),(x1-x0,.07,.12),hexc('#6b3428')); bx(m,((x0+x1)/2,.09,.05),(x1-x0,.18,.10),hexc('#6b3428'))
        for x in np.arange(x0+.35,x1,.62): bx(m,(x,.62,.07),(.46,.66,.03),hexc('#a35a40'),.01)
    for s in (-1,1): bx(m,(s*.68,1.2,.06),(.14,2.4,.18),hexc('#5d2c26'),.01)
    bx(m,(0,2.44,.06),(1.5,.16,.18),hexc('#5d2c26'),.01)
    m.add([(-6,0,0),(6,0,0),(6,0,6),(-6,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-6,0),(6,0),(6,6),(-6,6)])*.4,col=(.80,.56,.46),layer=6)
    # bathroom behind
    wall(-3,3,0,3.6,-4.); m.add([(-3,0,-4),(3,0,-4),(3,0,0),(-3,0,0)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-3,-4),(3,-4),(3,0),(-3,0)])*.8,col=(.60,.72,.80),layer=5)
    for s in (-1,1): P,F,U=grid(lambda u,v:(s*1.7+0*u,3.6*v,-4*u),1,1); m.add(P,F,n=np.tile([-s*1.,0,0],(4,1)),col=(.72,.93,.92),layer=5,uv=np.c_[P[:,2],P[:,1]]*.5)
    P,F,U=grid(lambda u,v:(-1.7+3.4*u,3.4+0*u,-4*v),1,1); m.add(P,F,n=np.tile([0,-1.,0],(4,1)),col=(.85,.95,.92),uv=U)
    lat(m,[(.10,0),(.09,.7),(.30,.82),(.34,.98),(.30,.98),(.12,.86)],(-1.05,0,-3.4),(.98,.98,1.),28,gloss=.8); cyl(m,(-1.05,.98,-3.7),(-1.05,1.15,-3.55),.03,.03,(.75,.78,.85),10,gloss=1.); bx(m,(-1.05,1.75,-3.95),(.7,.9,.05),(.75,.78,.85),.02); bx(m,(-1.05,1.75,-3.92),(.58,.78,.04),hexc('#8fd8ee'),layer=-2)
    # mic + speaker
    cyl(m,(.10,0,-1.75),(.10,1.34,-1.75),.022,.022,(.3,.28,.34),10); lat(m,[(0,0),(.26,0),(.24,.05),(0,.07)],(.10,0,-1.75),(.3,.28,.34),24); cyl(m,(.10,1.32,-1.75),(.10,1.42,-1.75),.05,.06,(.35,.33,.40),14); lat(m,[(.0,0),(.10,.0),(.11,.03),(.11,.26),(.08,.31),(0,.32)],(.10,1.40,-1.75),(.82,.80,.84),28,gloss=1.); [lat(m,[(.113,y),(.118,y+.01),(.113,y+.02)],(.10,1.40,-1.75),(.35,.32,.38),28) for y in (.05,.10,.15,.20)]
    bx(m,(.95,.42,-3.1),(.75,.84,.6),hexc('#7a4a34'),.02); lat(m,[(0,.05),(.10,.05),(.27,.0),(.28,.03)],(.95,.45,-2.79),(.25,.20,.24),30,R=rot((1,0,0),np.pi/2)); 
    P,F,N=tube(curve([(.10,.03,-1.6),(.3,.03,-.8),(.12,.03,.1),(.5,.03,1.0),(2.2,.03,1.6),(6,.03,1.4)],40),.022,8); m.add(P,F,N,col=(.16,.12,.18)); 
    lat(m,[(.05,0),(.22,.10),(.20,.16)],(2.6,2.75,.28),hexc('#fff0c0'),24); bx(m,(2.6,2.72,.08),(.10,.3,.16),hexc('#6b3428')); w.add(m)
    d=Mesh(); bx(d,(.60,1.16,0),(1.20,2.30,.07),hexc('#2f8f8a'),.01); [bx(d,(.60,y,.045),(.86,h,.03),hexc('#3aa39c'),.02) for y,h in ((.55,.72),)]; bx(d,(.60,1.62,.045),(.90,.95,.02),hexc('#3aa39c'),.01); bx(d,(.60,1.66,.065),(.88,.24,.02),hexc('#fff0d2'),.01); addtext(d,'WOMEN',(.60,1.595,.075),.185,(.16,.08,.12),depth=.012)
    ico(d,(1.10,1.05,.10),.052,hexc('#ffcf57'),2,gloss=1.); ico(d,(1.10,1.05,-.10),.052,hexc('#ffcf57'),2); bx(d,(1.10,1.05,.04),(.09,.24,.02),hexc('#ffcf57'),.01); w.dm=d; w.door=w.add(d)
    w.kw={**DAY,'ambLo':(.34,.32,.56),'ambHi':(.52,.46,.62),'sunC':(1.12,1.0,.82),'bgA':(.3,.2,.2),'bgB':(.3,.2,.2),'ds':5.,'mott':1.6,'TR':8.5,'TP':(.4,3.1,-1.4),'TC':(.98,1.02,.94)}; w.light=dict(L=(-.42,.62,.8),center=(0,1,0),size=16); return w
# ------------------------------------------------ bar with alps in the beer
def mug(m,c,s=1.,alps=False,cut=False):
    c=np.array(c,float); lat(m,[(0,0),(.36,0),(.38,.05),(.36,.10),(.36,.10),(0,.10)],c,(.80,.92,.96),32,gloss=.9) if not alps else lat(m,[(0,0),(.46,0),(.48,.05),(.46,.09),(0,.09)],c,(.80,.92,.96),36,gloss=.9)
    if not alps: lat(m,[(.35,.10),(.35,.90),(.36,.90),(.37,.94),(.36,.98),(.33,.98)],c,hexc('#ffb52e'),32,gloss=.8); [bx(m,c+V(.365*np.cos(a),.48,.365*np.sin(a)),(.05,.62,.10),hexc('#ffcf66'),.015,R=rot((0,1,0),-a)) for a in np.linspace(0,6.283,13)[:-1]]
    r=np.random.default_rng(4); R0=.44 if alps else .33; h=1.18 if alps else .90
    for i in range(26): a=i*2.4; q=R0*math.sqrt((i+.5)/26); ico(m,c+V(q*np.cos(a),h+.05*r.random(),q*np.sin(a)),r.uniform(.08,.13),hexc('#fffaf0'),2)
    P,F,N=tube(curve([c+V(R0+.02,.80,0),c+V(R0+.30,.74,0),c+V(R0+.30,.30,0),c+V(R0+.02,.24,0)],24),.055,10); m.add(P,F,N,col=(.80,.92,.96),gloss=.9)
def world_bar(R):
    w=World(R); m=Mesh(); m.add([(-6,0,-1.5),(6,0,-1.5),(6,0,3),(-6,0,3)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-6,-1.5),(6,-1.5),(6,3),(-6,3)])*.35,col=(.86,.58,.48),layer=6); bx(m,(0,-.14,-1.5),(12,.26,.12),hexc('#6b3428'),.02)
    P,F,U=grid(lambda u,v:(-9+18*u,-2+9*v,-4.4+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#6b2f45'))
    for y in (1.0,2.35): bx(m,(0,y,-4.1),(12,.10,.55),hexc('#8a4a34'),.01)
    r=np.random.default_rng(5)
    for y in (1.05,2.40):
        for i in range(24):
            x=-5.6+.48*i+r.normal()*.04; h=r.uniform(.7,1.0); c=[hexc(q) for q in ('#2f8f5a','#e0a030','#b8402f','#3f6fc0','#8fd0c8','#d8d0b8')][r.integers(6)]; lat(m,[(0,0),(.13,0),(.14,.04),(.14,h*.55),(.05,h*.75),(.05,h),(0,h)],(x,y,-4.05),c,14,gloss=.8); lat(m,[(.143,h*.15),(.143,h*.42)],(x,y,-4.05),(.98,.93,.82),14)
    mug(m,(1.25,0,-.35)); 
    A=V(-.35,0,.25); w.A=A; mug(m,A,alps=True) # big mug with alps: glass back half
    P,F,U=lathe([(.46,.09),(.46,1.12)],30,np.pi,2*np.pi); m.add(P,F,col=hexc('#ffc65a'),T=mat(A),angle=60); lat(m,[(.0,.09),(.445,.09),(.445,.20),(0,.20)],A,hexc('#7fc46a'),36)
    for s in (-1,1): bx(m,A+V(s*.455,.60,.03),(.05,1.06,.06),(.80,.92,.96),.01)
    pk=Mesh()
    for i,(x,z,h,rr) in enumerate(((-.12,-.14,.72,.25),(.14,-.18,.60,.23),(-.29,-.10,.44,.16),(.30,-.06,.40,.15),(.02,.02,.34,.16))):
        n=11; t=np.linspace(0,2*np.pi,n,endpoint=False); q=np.random.default_rng(i).uniform(.8,1.2,n); lo=np.c_[x+rr*q*np.cos(t),np.full(n,.18),z+rr*q*np.sin(t)]; md=np.c_[x+rr*.42*q[::-1]*np.cos(t),.18+h*(.56+.12*np.sin(t*4+i)),z+rr*.42*q[::-1]*np.sin(t)]; top=[[x,.18+h,z]]; j=np.arange(n); k=(j+1)%n
        m.add(np.r_[lo,md]+A,np.r_[np.c_[j,n+j,k],np.c_[k,n+j,n+k]],col=hexc('#7a86b8'),angle=15); m.add(np.r_[md,top]+A,np.c_[j,np.full(n,n),k],col=(1.,1.,1.06),angle=15,layer=-2)
    for i in range(14): a=r.uniform(.1,3.0); q=r.uniform(.2,.38); pine(m,A[0]+q*np.cos(a),.18,A[2]+q*np.sin(a),r.uniform(.10,.17),i,(.20,.50,.34))
    # tape machine
    T=V(-1.95,0,-.35); bx(m,T+V(0,.62,-.1),(1.55,1.24,.55),hexc('#4a5a6e'),.04); bx(m,T+V(0,.62,.18),(1.42,1.12,.03),hexc('#d8d2c4'),.02)
    w.reel=[]
    for s in (-1,1):
        q=Mesh(); lat(q,[(0,0),(.30,0),(.30,.02),(0,.02)],(0,0,0),(.86,.88,.92),36,R=rot((1,0,0),np.pi/2),gloss=.7); lat(q,[(0,.02),(.22 if s<0 else .15,.02),(.22 if s<0 else .15,.055),(0,.055)],(0,0,0),hexc('#7a3f2c'),36,R=rot((1,0,0),np.pi/2)); 
        for k in range(3): a=k*2.094; cyl(q,(.20*np.cos(a),.20*np.sin(a),.056),(.20*np.cos(a),.20*np.sin(a),.066),.055,.055,(.25,.2,.25),14); bx(q,(.13*np.cos(a),.13*np.sin(a),.07),(.24,.06,.02),(.86,.88,.92),.005,R=rot((0,0,1),a))
        ico(q,(0,0,.07),(.05,.05,.03),(.95,.75,.3),2); w.reel.append(w.add(q,M=mat(T+V(s*.36,.84,.20))))
    bx(m,T+V(0,.40,.21),(.34,.16,.05),(.3,.28,.36),.01); [bx(m,T+V(x,.40,.245),(.07,.10,.03),(.85,.85,.9),.005) for x in (-.09,0,.09)]; P,F,N=tube([T+V(-.55,.66,.235),T+V(-.2,.36,.255),T+V(.2,.36,.255),T+V(.52,.70,.235)],.014,6); m.add(P,F,N,col=hexc('#7a3f2c'))
    for x in (-.5,-.3): bx(m,T+V(x,.17,.21),(.16,.14,.03),(1.,.95,.75),.005); cyl(m,T+V(x-.03,.13,.23),T+V(x+.04,.21,.23),.006,.006,(.8,.15,.12),6)
    for i in range(4): cyl(m,T+V(.1+.14*i,.17,.2),T+V(.1+.14*i,.17,.26),.045,.04,[(.85,.25,.2),(.25,.22,.28),(.25,.22,.28),(.95,.75,.3)][i],14)
    cyl(m,(1.0,3.6,-1.6),(1.0,6,-1.6),.02,.02,(.15,.1,.15),6); lat(m,[(.55,3.05),(.12,3.45),(.10,3.55)],(1.0,0,-1.6),hexc('#2f8f8a'),32); ico(m,(1.0,3.08,-1.6),.17,(1.,.92,.65),3,emis=2)
    for i,(x,z) in enumerate(((.55,.7),(2.3,.5))): lat(m,[(0,0),(.30,0),(.30,.02),(0,.02)],(x,.005,z),hexc('#e8d3a6'),30)
    w.add(m); w.kw={**DAY,'ambLo':(.34,.28,.52),'ambHi':(.52,.42,.62),'sunC':(1.10,.95,.82),'bgA':hexc('#6b2f45'),'bgB':hexc('#6b2f45'),'ds':4.5,'mott':2.,'TR':8.,'TP':(.45,2.6,-1.3),'TC':(1.2,.95,.62)}; w.light=dict(L=(-.4,.8,.75),center=(0,1,0),size=16); return w
# ------------------------------------------------ balloon with a church in it
def world_balloon(R):
    w=World(R); m=Mesh(); red=hexc('#ee3b30')
    def bal(c=1.0,seg=72):
        t=np.linspace(0,np.pi,50); r_=np.sin(t)*(1-.10*np.cos(t))*1.55; y=-np.cos(t)*1.75-.0; y=np.where(y<0,y*1.12,y); return np.c_[r_*c,y*c]
    P,F,U=lathe(bal(),80); s=Mesh(); s.add(P,F,col=red,angle=80,layer=-2,gloss=.9); w.shell=w.add(s,clip=True,cast=False)
    P2,F2,U2=lathe(bal(.975),80); s=Mesh(); s.add(P2,F2,col=np.array(red)*.62,angle=80,layer=-2); w.inn=w.add(s,clip=True,cast=False)
    full=Mesh(); full.add(P,F,col=red,angle=80,layer=-2,gloss=.9); w.full=w.add(full); 
    k=Mesh(); lat(k,[(.0,-2.0),(.05,-1.98),(.09,-2.10),(.17,-2.22),(.10,-2.20),(0,-2.14)],(0,0,0),np.array(red)*.85,20,gloss=.6); pth=curve([(0,-2.15,0),(.12,-2.9,.05),(-.12,-3.7,-.03),(.1,-4.6,.05),(0,-6.5,0)],40); P,F,N=tube(pth,.018,6); k.add(P,F,N,col=(.98,.92,.84)); w.k=w.add(k)
    # rim of cut
    # church model (stands on disc at y=-.95)
    g=hexc('#f2c66a'); st=hexc('#e6a878'); lead=hexc('#7f8fc0'); y0=-.98; c=Mesh(); lat(c,[(0,y0-.10),(.98,y0-.10),(1.02,y0-.04),(.98,y0),(0,y0)],(0,0,0),hexc('#7fc46a'),44)
    bx(c,(0,y0+.36,0),(1.12,.72,.94),st,.01); [bx(c,(sx*.40,y0+.52,sz*.44),(.24,1.02,.24),np.array(st)*.93,.015) for sx in(-1,1) for sz in(-1,1)]
    bx(c,(0,y0+.76,0),(.84,.10,.84),hexc('#ffe3a6'),.01); lat(c,[(.40,y0+.80),(.40,y0+1.0),(.43,y0+1.02),(.43,y0+1.05)],(0,0,0),g,40)
    q=np.linspace(0,np.pi/2,12); lat(c,[(.42*np.cos(t),y0+1.04+.36*np.sin(t)) for t in q],(0,0,0),lead,40,gloss=.5); [c.add(*tube([(.423*np.cos(t)*np.cos(a),y0+1.04+.364*np.sin(t),.423*np.cos(t)*np.sin(a)) for t in q],.009,5)[:2],col=np.array(lead)*.7) for a in np.linspace(0,6.283,17)[:-1]]
    for a in np.linspace(0,6.283,21)[:-1]: cc=V(.405*np.cos(a),y0+.90,.405*np.sin(a)); bx(c,cc,(.03,.12,.055),(1.,.93,.6),R=rot((0,1,0),-a),emis=2)
    for sx in (-1,1): lat(c,[(.36*np.cos(t),y0+.66+.26*np.sin(t)) for t in q],(sx*.50,0,0),lead,32,gloss=.5); lat(c,[(.36,y0),(.36,y0+.66)],(sx*.50,0,0),st,32)
    for sx in (-1,1):
        for sz in (-1,1): lat(c,[(.17*np.cos(t),y0+.46+.13*np.sin(t)) for t in q],(sx*.72,0,sz*.33),lead,20); lat(c,[(.17,y0),(.17,y0+.46)],(sx*.72,0,sz*.33),st,20)
    for x in (-.36,-.18,0,.18,.36):
        for yy,hh in ((.10,.17),(.42,.14)):
            sh=Polygon([(-.045,0),(.045,0)]+[(.045*np.cos(t),hh+.045*np.sin(t)) for t in np.linspace(0,np.pi,9)]); t=trimesh.creation.extrude_polygon(sh,.02); c.tm(t,col=(1.,.90,.55),T=mat((x,y0+yy,.465)),emis=2)
    sh=Polygon([(-.30,0),(.30,0)]+[(.30*np.cos(t),.0+.30*np.sin(t)) for t in np.linspace(0,np.pi,17)][:-1]); 
    for i in range(12): a=i*2.399; q_=.62+.3*((i*7)%5)/5; pine(c,q_*np.cos(a)*1.0,y0,abs(q_*np.sin(a))*.55+.42,.20+.02*(i%4),i,(.24,.52,.34)) if np.hypot(q_*np.cos(a),abs(q_*np.sin(a))*.55+.42)<.95 else None
    w.church=w.add(c)
    b2=Mesh(); 
    for i,(x,y,z,s) in enumerate(((-7,2.5,-14,3.0),(7.5,-1.5,-12,2.6),(5,4.2,-18,2.6),(-8,-3.2,-16,3.2))): cloud(b2,(x,y,z),s,i+60)
    w.add(b2); 
    w.kw={**DAY,'ambLo':(.46,.46,.70),'ambHi':(.70,.68,.82),'bgA':hexc('#c5ecfa'),'bgB':hexc('#3b9be8'),'clipN':(0,.12,1),'clipD':.50,'ds':6.,'TR':2.2,'TP':(.35,.75,.55),'TC':(1.3,1.05,.7),'mott':2.}; w.light=dict(L=(-.45,.72,.75),center=(0,0,0),size=14); return w

# ------------------------------------------------ the cave
def voidpoly(tm):
    from shapely.geometry import LineString; from shapely.ops import polygonize
    sg=trimesh.intersections.mesh_plane(tm,[0,0,1],[0,0,.5003])[:,:,:2]; sg=np.round(sg,3); L=[LineString(q) for q in sg if np.any(q[0]!=q[1])]; e=sg.reshape(-1,2); e=e[e[:,0]<-15.7]
    if len(e): L.append(LineString([(e[:,0].min()-.0,-3),(e[:,0].min(),14)])); L+= [LineString([(x,y),(e[:,0].min()-.05,y)]) for x,y in e]
    ps=[p for p in polygonize(unary_union(L)) if p.area>.02]; print('void',len(sg),sorted([round(p.area,1) for p in ps])[-4:]); big=max(ps,key=lambda p:p.area); return unary_union([p for p in ps if p.intersects(big)]).buffer(.01)
NIGHT=dict(desat=.62,ambLo=(.10,.19,.36),ambHi=(.23,.43,.58),hazeK=.010,haze=(.05,.13,.24),bgA=(.05,.09,.20),bgB=(.03,.05,.13),mott=.55,ds=9.,vig=.35,rimC=(.25,.6,.75))
def world_hall(R):
    w=World(R); m,tm=rockmesh('hall.pkl'); w.tm=tm; w.add(m,clip=True); d=Mesh(); r=np.random.default_rng(5)
    def hit(o,dd): l,_,_=tm.ray.intersects_location([o],[dd],multiple_hits=False); return l[0] if len(l) else None
    w.hit=hit
    for i in range(60):
        x=r.uniform(-8,33); z=r.uniform(-4.5,4.5); h=hit((x,1.5,z),(0,1,0))
        if h is not None and not (10.5<x<16.5 and z<1.2): stal(d,x,z,h[1]+.15,r.uniform(.5,2.6),r.uniform(.15,.42),seed=i)
    for i in range(34):
        x=r.uniform(-9,33); z=r.choice([-1,1])*r.uniform(2.8,5.4); h=hit((x,1.5,z),(0,-1,0))
        if h is not None and not (10.5<x<16.5 and z<1.2): stal(d,x,z,h[1]-.1,r.uniform(.4,1.9),r.uniform(.18,.45),up=True,seed=100+i)
    for i in range(200): pebble(d,r.uniform(-8,33),r.uniform(-4.5,4.5),r.uniform(.05,.22),i)
    for i in range(7): # puddles
        x=r.uniform(0,30); z=r.uniform(-2.5,2.5); a=np.linspace(0,6.283,26); q=r.uniform(.5,1.1)*(1+.18*np.sin(a*3+i)); capoly(d,Polygon(np.c_[x+q*1.4*np.cos(a),z+q*.7*np.sin(a)]),1,.17,(.35,.62,.80),-2)
    w.add(d,clip=True)
    c=Mesh(); void=voidpoly(tm); capoly(c,sbox(-90,-60,160,90).difference(void),2,.5,(.98,.74,.78),3,.11); w.sec=w.add(c,hide=True)
    w.kw=dict(NIGHT); w.light=dict(L=(0,1,0),center=(5,3,0),size=60); return w
def world_paint(R):
    w=World(R); m=Mesh(); n=150; x,y=np.meshgrid(np.linspace(-7,7,n*2+1),np.linspace(-.3,6.6,n+1),indexing='ij'); Q=np.c_[x.ravel(),y.ravel(),0*x.ravel()]; h=cave.facet(Q,2.1,.42,5)+cave.facet(Q,.7,.10,6)
    z=h.reshape(x.shape)+.5*np.clip(np.abs(x)-4.2,0,9)**1.3*.6
    k=n+1; i,j=np.meshgrid(np.arange(2*n),np.arange(n),indexing='ij'); a=(i*k+j).ravel(); F=np.r_[np.c_[a,a+k,a+1],np.c_[a+1,a+k,a+k+1]]; P=np.c_[x.ravel(),y.ravel(),z.ravel()]; o=newid()
    m.add(P,F,col=(.98,.82,.66),layer=100,oid=o,angle=24); w.add(m)
    p=Mesh(); uv=np.c_[(P[:,0]+3.1)/6.2,(P[:,1]-.0)/6.2]; k_=(uv.min(1)>=0)&(uv.max(1)<=1); f=F[k_[F].all(1)]; tm=trimesh.Trimesh(P,F,process=False); p.add(P+[0,0,.012],f,n=tm.vertex_normals,uv=np.c_[uv[:,0],uv[:,1]],col=(1,1,1),layer=4,oid=o); w.add(p,alpha=True,cast=False)
    d=Mesh(); r=np.random.default_rng(1); d.add([(-9,0,-1),(9,0,-1),(9,0,7),(-9,0,7)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-9,-1),(9,-1),(9,7),(-9,7)])*.16,col=(.92,.78,.62),layer=1)
    for i in range(50): pebble(d,r.uniform(-5,5),r.uniform(.5,4),r.uniform(.05,.25),i)
    for i in range(5): stal(d,-4.6+2.4*i+r.normal()*.3,.9,6.7,r.uniform(.8,1.9),r.uniform(.2,.35),seed=i)
    w.add(d); w.kw={**NIGHT,'ds':6.}; w.light=dict(L=(0,1,0),center=(0,3,0),size=30); return w
