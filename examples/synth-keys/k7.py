"""Scene 7: the doorbell"""
from kk import *
import k2,k3
from k6 import lx
s=S4(7); W=s.w; d_=s.d
MOOG=k3.MOOG; DEU=k3.DEU; BUC=k3.BUC
CYD=hexc('#0fb8d8')
def solid(m,X,Y,c,dp=.5,col=CY,em=1,y0=0.):
    """a block of sound: height over time"""
    P=[(X[0],y0)]+[(x,y0+max(y,.012)) for x,y in zip(X,Y)]+[(X[-1],y0)]; g=shapely.Polygon(P).buffer(0)
    for q in ([g] if g.geom_type=='Polygon' else list(g.geoms)):
        if q.area<1e-3: continue
        G=trimesh.creation.extrude_polygon(q,dp); G.apply_translation((c[0],c[1],c[2]-dp/2)); m.tm(G,col=col,emis=em,layer=FLAT)
def handpress(m,p,sc=1.6,sl='#7a4a34',sk='d',arm=3.6,fd=(-.05,-.12,-1.)): f=norm(V(*fd)); bighand(m,V(*p)-f*.150*sc,f,(0,-1.,.25),sc,sk,.35,sl,arm=arm)
FT=.40
def firsttry(F,t,T,D):
    """he plays it for the first time, and every note is a brick"""
    w=F.world('ny'); m=Mesh(); d=Mesh(); q=two(t); c,J=cabinet('A'); g=Mesh(); cables(g,J,t,7,1,.8); c.merge(g); m.merge(c,mat((-.35,.99,-.12),np.eye(3),.72)); t0=d_['flat']; i=int(np.clip((T-t0-.05)//FT,-1,8)); on=0<=i<8 and (T-t0-.05-i*FT)<.33; kbd(m,mat((-.35,1.02,.60),None,.78),3,{TUNE[i]-60+7:1.} if on else {}); p=V(-.35,0,1.28); h=rd(.05*on); hx=rd((TUNE[int(np.clip(i,0,7))]-68)*.016); P3(m,p,math.pi,1.,**DEU,chest=(0,1.25,.06),headp=(0,1.56,.12),hd=(rd(.08*math.sin(q*2)),.16),wr=((rd(-.16-hx),rd(1.12-h),.50),(rd(.16-hx),rd(1.12-h),.50))); P3(m,(1.15,0,.95),math.pi+1.0,1.,**MOOG,hd=(rd(.1*math.sin(q)),.12))
    e=ss(0,D,t); return bloom(F.go(w,lerp((1.2,2.0,4.4),(.5,1.9,3.9),e),lerp((.1,1.35,.1),(.0,1.4,.1),e),42,[(m,True),(d,False)]),.3)
def bricks(F,t,T,D):
    """on, off, on, off"""
    w=F.world('brick'); m=Mesh(); d=Mesh(); t0=d_['flat']+.05; bx(m,(0,.30,.0),(7.6,.12,1.2),hexc('#4a3040'),.02,layer=FLAT); a=W('switches on')-.05; b_=W('switches off')-.05 if 'switchesoff' in ''.join(s.key) else W('off')-.05
    demo=T>t0-.12
    if not demo:
        k=float(np.clip((T-a)/.05,0,1)); L=float(np.clip(min(T,b_)-a,0.,9))*1.35
        if k>0 and L>.02: solid(d,[0,1e-3,L,L+1e-3],[0,1.35,1.35,0],(-1.6,.36,0),.7,CY)
        txt(d,'on',(-1.6,2.2,.2),.46,Yl,pop(T,a)); txt(d,'off',(-1.6+max((b_-a)*1.35,.3),2.2,.2),.46,Yl,pop(T,b_))
    else:
        for j in range(8):
            u=T-t0-FT*j
            if u<0: continue
            L=min(u,.33)*2.25; y=.36+0.; h=.45+.115*(TUNE[j]-62); solid(d,[0,1e-3,max(L,.02),max(L,.02)+1e-3],[0,h,h,0],(-3.55+.90*j,.36,0),.7,np.array(CY)*(1 if u<.33 else .72))
    e=ss(0,D,t); return F.go(w,lerp((-1.3,2.2,6.2),(.6,2.3,6.9),e),lerp((-.3,1.35,0),(0,1.35,0),e),42,[(m,True),(d,False)])
def envT(x): return np.where(x<.06,x/.06,.72+.28*np.exp(-(x-.06)*14))*np.where(x>.86,np.clip((1-x)/.14,0,1),1)
def envP(x): return np.where(x<.02,x/.02,np.exp(-(x-.02)*3.6))
def carved(F,t,T,D):
    """the brick gets the shape of a trumpet, then of a piano"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); x=np.linspace(0,1,90); br=np.ones(90); a=W('trumpet')-.1; b_=W('bite')-.2; p=W('piano note')-.15; f=W('fades')-.2; X=x*3.6
    k1_=pop(T,a); k2_=pop(T,p)
    for cx,kk_,sh,E in((-2.25,k1_,b_,envT),(2.25,k2_,f,envP)):
        bx(m,(cx,.35,0),(4.1,.12,1.3),hexc('#4a3040'),.02,layer=FLAT)
        kk_=max(kk_,float(cx<0))
        if kk_<.03: continue
        u=float(eo(np.clip((T-sh)/.55,0,1))); Y=(br*(1-u)+E(x)*u)*1.55*min(kk_,1.05); Y=np.r_[0,Y,0]; solid(d,np.r_[-1e-3,X,X[-1]+1e-3],Y,(cx-1.8,.41,0),.75,CY)
        r=np.random.default_rng(int(T*12)); [bx(m,(cx-1.7+3.4*r.random(),.5+1.6*r.random(),.45),(.12,.05,.10),CY,.0,R=rot((0,0,1),r.uniform(0,3)),layer=FLAT) for _ in range(8) if .02<u<.9]
    if k1_>.03: k1.trumpetm(m,(-2.05,2.62+.04*math.sin(t*3),.2),rot((0,0,1),.12)@(np.eye(3)*1.2*k1_))
    if k2_>.03: upright(m,(2.25,2.12,-.1),0.,.62*k2_)
    e=ss(0,D,t); return F.go(w,lerp((-1.2,2.2,7.4),(.8,2.3,7.2),e),lerp((-.2,1.65,0),(.1,1.7,0),e),42,[(m,True),(d,False)])
@world
def world_store(R):
    w=World(R); m=Mesh(); m.add([(-7,0,-3),(7,0,-3),(7,0,6),(-7,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-7,-3),(7,-3),(7,6),(-7,6)])*.35,col=(.70,.56,.48),layer=6); bx(m,(0,2.2,-1.9),(14,4.4,.1),hexc('#3f7f6a'),.0); r=np.random.default_rng(9)
    for y in(1.35,2.0,2.65,3.3):
        bx(m,(0,y,-1.68),(9,.06,.42),hexc('#a8663a'),.0,layer=6); x=-4.3
        while x<4.3: wd=r.uniform(.22,.46); h=r.uniform(.22,.44); c=hexc(('#d8402f','#e0a030','#3f7fd0','#f0e0c0','#8a5ab0','#2f8f6a')[int(r.integers(6))]); (bx(m,(x+wd/2,y+.03+h/2,-1.66),(wd,h,.30),c,.01,layer=FLAT) if r.random()<.65 else cyl(m,(x+wd/2,y+.03,-1.66),(x+wd/2,y+.03+h,-1.66),wd*.42,wd*.42,c,16,layer=FLAT)); x+=wd+.05
    bx(m,(0,.50,.35),(9,1.0,.8),hexc('#8a4a30'),.01,layer=6); bx(m,(0,1.02,.40),(9.2,.07,1.0),hexc('#c98a5a'),.02,layer=6); bx(m,(0,3.95,-1.62),(3.6,.56,.06),(1.,.96,.84),.01,layer=FLAT); addtext(m,'HARDWARE',(0,3.80,-1.57),.36,hexc('#b8332a'),depth=.03)
    w.add(m,sunmask=False); w.light=dict(L=(-.35,.75,.65),center=(0,1,0),size=9); w.kw={**DAY,'ambLo':(.38,.36,.48),'ambHi':(.58,.54,.62),'sunC':(1.12,1.02,.84),'ds':4.8,'vig':.3,'bgA':(.2,.2,.2),'bgB':(.2,.2,.2)}; return w
def bell(m,c,s_=1.,pr=0.,R_=None,gl=0.):
    q=Mesh(); lat(q,[(0,0),(.30,0),(.30,.05),(.24,.09),(.13,.09)],(0,0,0),BRS,40,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(q,[(0,0),(.115,0),(.115,.12),(.09,.15),(0,.16)],(0,0,.03-.05*pr),np.array((1.,.97,.88))*(1-gl)+np.array(GR)*gl,30,R=rot((1,0,0),np.pi/2),layer=FLAT); [ico(q,(sx*.225,0,.085),(.025,.025,.012),(.6,.5,.3),1,layer=FLAT) for sx in(-1,1)]; m.merge(q,mat(c,R_,s_))
def store(F,t,T,D):
    """35 cents on the counter"""
    w=F.world('store'); m=Mesh(); d=Mesh(); q=two(t); b_=W('doorbell')-.2; c=W('35')-.25 if '35' in s.key else W('cents')-.6; fl=rot((1,0,0),-np.pi/2+.35); up=float(ss(b_,b_+.35,T)); bell(m,(-.45,1.10+.30*up,.45),.95,0.,rot((1,0,0),-1.57*(1-up)-.25*up))
    for i,(x,z,r_) in enumerate(((.42,.50,.115),(.75,.60,.075))):
        u=float(np.clip((T-c-.16*i)/.28,0,1)); 
        if u<=0: continue
        y=1.075+.9*(1-u)*(1-u*.2); cc=V(x,y,z); cyl(m,cc,cc+rot((1,0,0),9*(1-u))@V(0,.022,0),r_*1.5,r_*1.5,(.84,.86,.90),28,layer=FLAT); txt(m,('25','10')[i],cc+V(0,.03,.0),r_*1.25,INKP,1.,R_=rot((1,0,0),-np.pi/2),emis=0) if u>=1 else None
    k=pop(T,c+.35); board3(d,'35 cents',(.62,1.62,.45),.21,Yl) if k>.5 else None; hb=V(.98-.1*float(ss(c-.5,c+.1,T)),1.20,.78); P3(m,(1.22,0,1.45),math.pi+.55,1.,**DEU,hd=(rd(.06*math.sin(q*2)),.14),wr=(loc((1.22,0,1.45),math.pi+.55,hb),(.27,.90,.12)))
    e=ss(0,D,t); return F.go(w,lerp((.1,2.0,3.9),(.05,1.75,2.9),e),lerp((.2,1.6,-.2),(.15,1.40,.1),e),42,[(m,True),(d,False)])
def E3(j,u):
    """three shapes for one note: pluck, swell, long fade"""
    if j==0: return np.where(u<0,0,np.exp(-u*6.5)*np.clip(u/.008,0,1))
    if j==1: return np.where(u<0,0,np.where(u<1.15,(np.clip(u,0,1.15)/1.15)**1.7,np.exp(-(u-1.15)*9)))
    return np.where(u<0,0,np.clip(u/.012,0,1)*np.exp(-u*1.7))
S3=[(0.05,1.15),(1.30,1.55),(3.05,1.85)]
def pressed(F,t,T,D):
    """the button on the synth, and what one press does now"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); t0=d_['three']; a=W('now')-.1; pt=W('press it')-.05; demo=T>=t0; pr=float(pt<T<pt+.7) if not demo else 0.; 
    for o,L in S3: pr=max(pr,float(demo and t0+o-.02<T<t0+o+(.15,1.15,.2)[S3.index((o,L))]))
    A_=Mesh(); bx(A_,(0,0,-.14),(1.9,2.3,.26),hexc('#7a4326'),.02,layer=6); bx(A_,(0,0,-.01),(1.74,2.14,.05),PAN,.01,layer=FLAT); bell(A_,(0,.25,.02),1.6,pr,None,pr); [knob(A_,(x,-.62,.02),.12,x*4) for x in(-.5,0,.5)]; [ring(A_,(x,-.90,.03),.05,.018,(0,0,1),(.4,.38,.42),16) for x in(-.5,0,.5)]; m.merge(A_,mat((-2.55,1.62,0),rot((0,1,0),.30),1.12)); bx(m,(-2.55,.18,0),(2.4,.36,1.1),hexc('#4a3a4a'),.02,layer=FLAT); fp=V(-2.55,1.90,.18)+rot((0,1,0),.30)@V(0,0,.10-.06*pr+.22*(1-pr)); handpress(m,fp,1.75,'#7a4a34','d',3.2,(-.28,.22,-1.))
    bx(m,(1.35,.62,0),(5.4,.10,1.2),hexc('#4a3040'),.02,layer=FLAT); X0=-1.25
    if not demo:
        u=T-pt; 
        if u>0: rise=W('rise')-pt; fall=W('fall')-pt; n=int(max(3,min(u,2.6)*40)); x=np.linspace(0,min(u,2.6),n); Y=np.interp(x,[0,max(rise+.35,.2),fall+.05,fall+.9],[0,1.,1.,0.]); solid(d,np.r_[x*1.55+.0,x[-1]*1.55+1e-3],np.r_[Y*1.7,0],(X0,.67,0),.75,CY)
    else:
        for j,(o,L) in enumerate(S3):
            u=T-t0-o
            if u<=.02: continue
            n=int(max(4,min(u,L)*60)); x=np.linspace(0,min(u,L-.12),n); solid(d,np.r_[-1e-3,x*1.02,x[-1]*1.02+1e-3],np.r_[0,E3(j,x)*1.8,0],(X0+o*1.04,.67,0),.75,np.array(CY)*(1 if u<L else .72)); txt(d,('pluck','swell','long fade')[j],(X0+o*1.04+(.40,.62,.95)[j],2.85,.1),.30,Yl,pop(T,t0+o))
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.5,2.0,5.6),(.35,2.2,7.3),min(1,e*1.8)),lerp((-1.6,1.55,0),(.05,1.65,0),min(1,e*1.8)),42,[(m,True),(d,False)]),.3)
def eye(m,c,op,s_=1.):
    """a part that reacts to light, drawn as a sleepy eye looking toward the lamp"""
    q=Mesh(); ico(q,(0,0,0),.42,(.98,.97,.92),4,layer=FLAT); ico(q,(-.27,0,0),(.17,.25,.25),hexc('#2f8f8a'),3,layer=FLAT); ico(q,(-.375,0,0),(.08,.13,.13),(.08,.07,.12),3,layer=FLAT); ico(q,(-.425,.07,.06),(.03,.04,.04),(1,1,1),2,emis=2)
    f=1.02*op; 
    for sg,a0,a1 in((1,f,f*.35+1.75),(-1,f*.75,f*.3+1.45)):
        u=np.linspace(.02,np.pi-.02,22); v=np.linspace(a0,max(a1,a0+.3),12); P=np.array([(-math.cos(b_)*math.sin(a),sg*math.sin(b_)*math.sin(a),math.cos(a)) for b_ in v for a in u]); n=len(u); F_=[]
        for r_ in range(len(v)-1):
            for k in range(n-1): i_=r_*n+k; F_+=[(i_,i_+1,i_+n+1),(i_,i_+n+1,i_+n)] if sg<0 else [(i_,i_+n+1,i_+1),(i_,i_+n,i_+n+1)]
        q.add(P*.465,F_,n=P,uv=np.zeros((len(P),2)),col=hexc('#d98a5a') if sg>0 else hexc('#c87a4c'),layer=FLAT); e_=P[:n]*.468; q.add(*tube(e_,.020,5)[:2],col=hexc('#7a3f28'),layer=FLAT)
    m.merge(q,mat(c,rot((0,1,0),.62),s_))
def openy(T,bl):
    """the slow part: opens fast after a blink, closes slowly"""
    return float(np.clip(max([min(1,(T-b_)/.05)*math.exp(-max(0,T-b_-.08)*1.9) if T>b_ else 0 for b_ in bl]+[0]),0,1))
def vactrol(F,t,T,D):
    """a lamp and a sleepy eye in a sealed box"""
    w=F.world('leaf'); m=Mesh(); d=Mesh(); ct=W('inside')-.2; o=float(eo(np.clip((T-ct)/.6,0,1))); wd=hexc('#2a2a38'); bl=[W('tiny light')+.1,W('blinks')-.05,W('takes a moment')-.9]; bl=[b_ for b_ in bl]; 
    bx(m,(0,.62,0),(5.0,.16,2.2),wd,.02,layer=FLAT); bx(m,(0,3.0,0),(5.0,.16,2.2),wd,.02,layer=FLAT); [bx(m,(sx*2.42,1.81,0),(.16,2.4,2.2),wd,.02,layer=FLAT) for sx in(-1,1)]; bx(m,(0,1.81,-1.05),(4.8,2.4,.1),(.09,.09,.14),.0,layer=FLAT); bx(m,(0,.27,0),(4.2,.54,1.6),hexc('#4a3a4a'),.02,layer=FLAT)
    if o<.99: bx(m,(0,1.81-3.4*o,1.12+.25*o),(5.0,2.55,.10),wd,.02,layer=FLAT); txt(m,'?',(0,1.81-3.4*o,1.20+.25*o),1.1,(.75,.75,.85),emis=0)
    L=max([1. if b_<T<b_+.16 else 0. for b_ in bl]); op=openy(T,bl); c=V(-1.55,1.75,0); lat(m,[(0,-.62),(.20,-.62),(.20,-.30),(.14,-.24)],c,(.7,.72,.78),24,layer=FLAT); ico(d if L else m,c,(.30,.34,.30),(1.,.95,.6) if L else (.55,.50,.40),3,emis=2 if L else 0)
    if L: [dart(d,[c+V(.35*math.cos(a),.35*math.sin(a),0),c+V(1.75*math.cos(a),1.75*math.sin(a)*1.,0)],0,9,.05,(1.,.92,.5)) for a in(-.32,0,.32)]
    eye(m,(1.20,1.78,0),op,1.35)
    P=curve([(1.75,1.6,-.2),(2.4,1.5,-.2),(3.0,1.5,.1),(3.4,1.55,.2)],10); Pt,F_,N=tube(P,.05,7); m.add(Pt,F_,N,col=(.3,.3,.36),layer=FLAT)
    if op>.02:
        for i in range(3): v=(t*1.1+i/3)%1; a_=np.linspace(-.9,.9,24); r_=.5+.4*v; X=3.45+1.7*v; lx(d,np.c_[X-r_*(1-np.cos(a_))*.5,1.55+r_*np.sin(a_),0*a_+.2],.055*(1-v)*op**.6,CY)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.4,2.2,7.4),(.9,2.2,7.0),e),lerp((.0,1.75,0),(.45,1.75,0),e),42,[(m,True),(d,False)]),.35)
def jag(x,h,b_,f=26.,seed=0):
    """an outline with teeth: b_ is how bright it is"""
    n=np.array([1,2,3,5,7]); y=sum(np.sin(f*x*k+k*1.7+seed)*(b_**(k*.7)) for k in n)/2.6; return h*(1+.55*y*b_)
def drum(F,t,T,D):
    """hit a drum: tall and jagged, then low and smooth"""
    w=F.world('mustard'); m=Mesh(); d=Mesh(); hits=[W('drum does')-.1 if 'drum does' in ' '.join(s.key) else W('drum')-.05,W('hit it')-.05]; h0=max([b_ for b_ in hits if b_<=T] or [-9]); u=T-h0; DR=Mesh(); k1.drumm(DR,(0,0,0)); m.merge(DR,mat((-2.35,.05,.2),None,1.9)); 
    if h0>0:
        L=min(u*1.45,2.9 if h0==hits[-1] else 2.9); x=np.linspace(0,max(L,.05),int(max(12,L*70))); tt=x/1.45; H_=1.9*np.exp(-tt*1.05); B_=np.exp(-tt*1.6); y=np.maximum(jag(x,H_,B_)*1.,.02); solid(d,np.r_[-1e-3,x,x[-1]+1e-3],np.r_[0,y,0],(-.75,.42,.0),.6,CYD)
        for i in range(2): v=u/.45-.25*i; ring(d,(-2.35,1.12,.2),.5+1.1*v,.05*(1-v),(0,1,0),CYD,48) if 0<v<1 else None
    bx(m,(1.0,.36,0),(3.9,.12,1.),hexc('#7a4a3a'),.02,layer=FLAT)
    for tt,s_,x in((W('loud and bright')-.05,'loud and bright',.15),(W('quieter and duller')-.05,'quiet and dull',2.05)): txt(d,s_,(x,3.15 if x<1 else 2.05,.2),.30,INKP,pop(T,tt),emis=0)
    e=ss(0,D,t); return F.go(w,lerp((-1.7,2.1,6.6),(.1,2.0,6.9),e),lerp((-.7,1.4,0),(-.05,1.45,0),e),42,[(m,True),(d,False)])
BG=[0.05,1.30]+[2.55+.34*i for i in range(6)]; BN=[57,57,57,64,60,57,64,52]
def bongos(F,t,T,D):
    """quieter only, then quieter and duller, then six in a row"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); t0=d_['bongo']; demo=T>=t0-.02; bx(m,(0,.46,0),(8.2,.12,1.1),hexc('#4a3040'),.02,layer=FLAT)
    def shape(o,L,dull,c,k=1.,h=1.7,sc=1.5):
        x=np.linspace(0,max(L,.03),int(max(10,L*150))); H_=h*np.exp(-x*3.0); B_=np.exp(-x*5.) if dull else np.ones_like(x)*.9; y=np.maximum(jag(x*sc,H_,B_,24.),.015); solid(d,np.r_[-1e-3,x*sc,x[-1]*sc+1e-3],np.r_[0,y,0],(o,.52,0),.6,np.array(CY)*k)
    a=W('only gets')-.2; b_=W('does both')-.1
    X=[-3.75,-1.85]+[.05+.64*i for i in range(6)]
    if not demo:
        for tt,x,s_ in((a,X[0],'quieter'),(b_,X[1],'quieter and duller')):
            pass
    for i,(x,tt) in enumerate(((X[0],a),(X[1],b_))): txt(d,('only quieter','quieter and duller')[i],(x+.75,(3.05,2.62)[i],.1),.27,Yl,pop(T,tt))
    if not demo or T<t0+1.32:
        for i,tt in enumerate((a,b_)):
            if T>tt+.05 and (not demo or T<t0+BG[i]+.01): shape(X[i],min((T-tt)*2.2,1.1),i>0,0,.38)
    if demo:
        for i,o in enumerate(BG):
            u=T-t0-o
            if u<=.01: continue
            dl=i>0; shape(X[i],min(u,1.1 if i<2 else .36),dl,0,1. if u<.6 else .75,1.7*(1.0 if i<2 else .75+.05*(BN[i]-52)),1.5)
    e=ss(0,D,t); return F.go(w,lerp((-2.4,2.1,5.9),(.2,2.2,7.6),min(1,e*1.6)),lerp((-2.0,1.6,0),(.0,1.6,0),min(1,e*1.6)),42,[(m,True),(d,False)])
SH=[(0,firsttry),(W('every note')-.14,bricks),(W('He tells')-.14,carved),(W('So he goes')-.14,store),(W('and now')-.12,pressed),(W('Around')-.14,vactrol),(W("And that's")-.14,drum),(W("So here's")-.14,bongos)]
LAB=[(W('Deutsch')-.05,W('Deutsch')+2.2,'Herb Deutsch','trying it for the first time, summer 1964')]
REEL=R4(7,SH,LAB)
