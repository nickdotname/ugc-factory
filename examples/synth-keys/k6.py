"""Scene 6: carve it or fold it"""
from kk import *
import k2,k3
s=S4(6); W=s.w; d_=s.d
def lx(m,P,w,col,k=1.,em=1): Pt,F_,N=tube(P,w,7); m.add(Pt,F_,N,col=np.array(col)*k,emis=em)
FL_=[1.,.24,.06,.02]; TR_=[1.,.72,.55,.44,.36,.28,.20,.14,.10]
def wv(A,x,ph=0.):
    y=sum(a*np.sin((i+1)*(x)+ph*(i+1)) for i,a in enumerate(A)); return y/np.abs(sum(a*np.sin((i+1)*np.linspace(0,6.283,200)) for i,a in enumerate(A))).max()
def flutem(m,c,R_,L=2.2):
    q=Mesh(); cyl(q,(-L/2,0,0),(L/2,0,0),.055,.055,(.86,.88,.92),16,layer=FLAT); ico(q,(L/2,0,0),(.03,.058,.058),(.7,.72,.78),2,layer=FLAT); [ring(q,(x,0,0),.060,.012,(1,0,0),BRS,22) for x in(-.35,L/2-.02,.72*L/2)]; bx(q,(.72,.05,0),(.18,.04,.12),(.86,.88,.92),.015,layer=FLAT); ico(q,(.72,.075,0),(.05,.01,.035),(.2,.18,.24),2,layer=FLAT); [(lat(q,[(0,0),(.045,0),(.045,.02),(0,.025)],(x,.052,.0),(.95,.96,1.),14,layer=FLAT)) for x in np.linspace(-1.0,.35,10)]; cyl(q,(-1.0,.085,.04),(.35,.085,.04),.010,.010,(.75,.77,.82),6,layer=FLAT); m.merge(q,mat(c,R_))
def stand(m,x,z=0.,h=1.1,col='#4a3a4a'): bx(m,(x,h/2,z),(.9,h,.7),hexc(col),.02,layer=FLAT); bx(m,(x,h+.03,z),(1.05,.08,.85),np.array(hexc(col))*1.25,.01,layer=FLAT)
def high(F,t,T,D):
    """how high it is: one ball on a ladder of lines"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); K=[(0,64),(W('more')-.1,64),(W('more')+.15,68),(W('how high')-.1,68),(W('how high')+.15,71),(W('high')-.05,71),(W('high')+.2,76),(99,76)]; n=float(np.interp(T,[k[0] for k in K],[k[1] for k in K])); Y=lambda q_: .85+.235*(q_-63)
    for q_ in range(63,77): bk=q_%12 in(1,3,6,8,10); bx(m,(0,Y(q_),-.4),(4.6-.7*bk,.045,.10),(1.,.98,.92) if not bk else (.14,.12,.18),.0,layer=FLAT)
    bnote(d,(0,Y(n),-.1),.24,1.,CY,1.3); [ring(d,(0,Y(n),0),.3+.8*((t*1.2+i/2)%1),.03*(1-(t*1.2+i/2)%1),(0,0,1),CY,44) for i in range(2)]; e=ss(0,D,t); return F.go(w,lerp((-1.4,2.0,6.6),(-.4,2.5,6.6),e),lerp((0,1.9,0),(0,2.3,0),e),42,[(m,True),(d,False)])
def same(F,t,T,D):
    """a flute and a trumpet on the same note, and two different waves"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); f=W('flute')-.10; tr=W('trumpet')-.10; sn=W('same one')-.10
    for x,a in((-2.05,f),(2.05,tr)): stand(m,x)
    kf=pop(T,f); kt=pop(T,tr); 
    if kf>.03: flutem(m,(-2.05,1.50,0),rot((0,0,1),.16*1.)@(np.eye(3)*max(kf,.03)*1.35),1.75)
    if kt>.03: k1.trumpetm(m,(2.25,1.62,0),rot((0,1,0),np.pi)@(np.eye(3)*1.45*max(kt,.03)))
    for x0,A,a in((-2.05,FL_,f+.35),(2.05,TR_,tr+.35)):
        k=float(ss(a,a+.5,T)); 
        if k>.02: X=np.linspace(-1.55,1.55,220); y=2.95+.48*k*wv(A,(X+1.55)/3.1*4*np.pi-t*5); lx(d,np.c_[X+x0,y,0*X-.3],.050,CY)
    k=pop(T,sn); 
    if k>.03:
        bx(d,(0,4.02,-.4),(5.4*min(k,1),.035,.035),Yl,.0,emis=2) if False else None; txt(d,'same note',(0,4.02,-.3),.52,Yl,k)
        for x0 in(-2.05,2.05): [bx(d,(x0-1.55+1.55*j,3.0,-.42),(.022,1.35*min(k,1),.02),Yl,.0,emis=2) for j in range(3)]
    e=ss(0,D,t); return F.go(w,lerp((-.7,2.2,6.6),(.5,2.35,7.0),e),lerp((0,2.2,0),(0,2.4,0),e),42,[(m,True),(d,False)])
def stack(F,t,T,D):
    """the trumpet's wave comes apart into layers"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); a=W('stack')-.25; u=float(eo(np.clip((T-a)/.9,0,1))); X=np.linspace(-2.7,2.7,260); ph=t*4.2; tt=[W('main one')-.1,W('quieter')-.1,W('twice')-.1,W('three times')-.1,W('four times')-.1]
    y=3.95+.42*wv([1.,.72,.55,.44,.36],(X+2.7)/5.4*4*np.pi-ph); lx(d,np.c_[X,y,0*X-.5],.055,CY); txt(d,'=',(-3.25,3.05,-.4),.42,LG,min(1,u)) if False else None
    A=[1.,.72,.55,.44,.36]
    for i in range(5):
        Y=.62+.60*i; yy=lerp(3.95,Y,u); hot=1. if (i==0 and T>tt[0]) or (i>0 and T>tt[1]) else .0; 
        if u<.02: continue
        kk_=1.; lit_=T>(tt[0],tt[2],tt[3],tt[4],tt[4]+.3)[i]; col=np.array(CY)*(1. if lit_ else .62); lx(d,np.c_[X,yy+.24*A[i]*np.sin((i+1)*((X+2.7)/5.4*4*np.pi)-ph*(i+1)),0*X+.10*(4-i)],.048*(A[i]**.35),col)
        k=pop(T,(tt[0],tt[2],tt[3],tt[4],tt[4]+.35)[i]); txt(d,f'{i+1}x',(3.35,Y,.10*(4-i)),.40,Yl,k)
    e=ss(0,D,t); return F.go(w,lerp((-1.0,2.5,7.6),(.7,2.35,8.0),e),lerp((0,2.35,0),(.25,2.15,0),e),42,[(m,True),(d,False)])
NS=10
def cut_at(T):
    """how many layers are left under the blade, as the filter closes"""
    t0=d_['carve']; b0=W('shaves')-.1; 
    if T<b0: return 99.
    if T<t0: return float(lerp(NS+.4,NS-3.6,ss(b0,b0+1.4,T)) if T<t0-.75 else lerp(NS-3.6,NS+.4,ss(t0-.75,t0-.1,T)))
    return float(np.exp(lerp(np.log(NS+.4),np.log(1.15),np.clip((T-t0-.2)/3.6,0,1))))
def carve(F,t,T,D):
    """a block with the big layer at the bottom. The blade takes the top off"""
    w=F.world('brick'); m=Mesh(); d=Mesh(); a=W('usually')-.3; c=cut_at(T); h=.27; X0=-1.35
    lens=[]
    for i in range(NS):
        k=pop(T,a+.09*i,.25); n=i+1; 
        if k<.03: continue
        A_=1./n; lv=float(np.clip(c-i,0,1)); wd=2.9*A_**.62
        if lv>.02: bx(m,(X0,.62+h*i+h*.46*lv,.1),(wd*k,h*.92*lv,wd*.62*k),np.array(CY)*(1.-.035*i),.012,layer=FLAT)
        lens.append(n)
    bx(m,(X0,.30,.1),(3.5,.60,2.4),hexc('#4a3040'),.02,layer=FLAT)
    if c<50:
        yb=.62+h*min(c,NS+.4); g=float(ss(W('shaves')-.4,W('shaves')-.05,T)); x=lerp(3.5,.0,g); bx(m,(X0+.25+x,yb+.03,.1),(3.5,.035,2.1),(.86,.89,.94),.0,layer=FLAT); bx(m,(X0+2.2+x,yb+.06,.1),(.55,.16,.34),hexc('#b8332a'),.03,layer=FLAT)
        r=np.random.default_rng(int(T*12)); mv=abs(cut_at(T+.05)-cut_at(T-.05))>.02 and T>W('shaves')
        if mv: [bx(m,V(X0-1.2-r.random()*.8,yb-.1-r.random()*.9,.1+r.uniform(-.8,.8)),(.10,.03,.12),CY,.0,R=rot(tuple(norm(r.normal(size=3))),r.uniform(0,6)),layer=FLAT) for _ in range(9)]
    # the sum up the side
    te=W('every layers')-.1 if 'everylayers' in s.key else W('quieter',1)-.6
    q=Mesh()
    for i,(nm) in enumerate(('1','1/2','1/3','1/4')):
        k=pop(T,te+.28*i)
        if k<.03: continue
        Y=.62+h*(i+.5)+.0; Y=.82+.62*i; 
        if i==0: txt(d,'1',(1.05,Y,.2),.46,Yl,k)
        else: txt(d,'+',(.55,Y,.2),.36,LG,k); txt(d,'1',(1.05,Y+.15,.2),.26,Yl,k); bx(d,(1.05,Y,.2),(.34*k,.03,.03),LG,.0,emis=2); txt(d,str(i+1),(1.05,Y-.16,.2),.26,Yl,k)
    k=pop(T,te+1.15); txt(d,'...',(1.05,3.25,.2),.4,Yl,k)
    # its wave
    kw_=pop(T,W('filter')-.3)
    if kw_>.03:
        X=np.linspace(0,2.7,200); cc=min(c,24); n=np.arange(1,25); lv=1/np.sqrt(1+(n/max(cc,.8))**8); th=X/2.7*4*np.pi-t*5; y=sum((lv[j]/n[j])*np.sin(n[j]*th) for j in range(24))*.62; lx(d,np.c_[1.95+X,2.0+y*min(kw_,1),0*X-.2],.055,CY); txt(d,'what comes out',(3.3,3.15,-.2),.26,LG,kw_)
    e=ss(0,D,t); f=float(ss(W('filter')-1.,W('filter')+.6,T)); return F.go(w,lerp((-1.9,2.5,6.6),(.9,2.5,7.7),f),lerp((-.7,1.75,0),(.85,1.85,0),f),42,[(m,True),(d,False)])
def fg(T):
    """how hard the plain wave is pushed"""
    t0=d_['fold']; p=W('push it')-.1; q_=W('folds back')-.1 if True else 0; ev=W('every fold')-.1
    if T<p: return .55
    if T<t0-.35: return float(np.interp(T,[p,p+.7,q_,q_+1.0,ev,ev+1.4],[.55,1.,1.,1.75,1.75,3.0]))
    if T<t0: return float(lerp(3.0,.8,ss(t0-.35,t0-.02,T)))
    return float(np.interp(T-t0,[0,.4,4.2,4.6],[.8,.8,5.,5.]))
def parts(g):
    x=np.linspace(0,2*np.pi,1024,endpoint=False); f=np.abs(np.fft.rfft(np.sin(np.pi/2*np.sin(np.pi/2*g*np.sin(x)))) if False else np.fft.rfft(foldwave(x,g)))[1:12]/512; return f
@world
def world_glass(R):
    w=k1.WORLDS['mustard'](R) if hasattr(k1,'WORLDS') else WORLDS['mustard'](R); return w
def fold(F,t,T,D):
    """a smooth hill, a glass ceiling, and nowhere to go but back down"""
    w=F.world('mustard'); m=Mesh(); d=Mesh(); g=fg(T); X=np.linspace(-3.4,1.5,500); th=(X+3.4)/4.9*4*np.pi-t*1.7; y=1.05*foldwave(th,g); Yc=2.05; cl=W('ceiling')-.45; k=pop(T,cl); Pt,F_,N=tube(np.c_[X,Yc+y,0*X],.070,7); d.add(Pt,F_,N,col=hexc('#0fb8d8'),emis=1)
    for sy in(1,-1):
        if k>.03: bx(d,(-.95,Yc+sy*1.20,0),(5.2*min(k,1),.10,.95),(.72,.90,.96),.01,layer=FLAT); [bx(m,(-.95+sx*2.6*min(k,1),Yc+sy*1.20,0),(.10,.2,1.05),INKP,.01,layer=FLAT) for sx in(-1,1)]
    if g>1.: # where it touches the glass
        pk_=np.where((np.abs(foldwave(th,g))>.985))[0]; last=-99
        for i in pk_:
            if i-last>14: ico(d,(X[i],Yc+y[i]*1.02,.05),.11,(1,1,.95),2,emis=2)
            last=i
    A=parts(g); A=A/max(A.max(),1e-6) if g>1 else np.array([1.]+[0]*10); lk=pop(T,W('bottom layer')-.2)
    if lk>.03:
        for i in range(11):
            on=A[i]>.03; wd=max(1.7*A[i]**.62,.02) if on else 1.7*(1/(i+1))**.62; bx(d if on else m,(3.05,.72+.27*i,.1),(wd*min(lk,1),.23,.5) if on else (wd*min(lk,1),.03,.05),hexc('#0fb8d8') if on else (.62,.42,.26),.01,layer=FLAT,emis=1 if on else 0)
        txt(d,'layers',(3.05,4.02,.1),.34,INKP,lk,emis=0); bx(m,(3.05,.28,.1),(2.1,.55,1.),hexc('#7a4a3a'),.02,layer=FLAT)
    e=ss(0,D,t); return F.go(w,lerp((-1.6,2.3,6.6),(.55,2.4,8.3),min(1,e*1.7)),lerp((-1.1,1.95,0),(.35,2.1,0),min(1,e*1.7)),42,[(m,True),(d,False)])
def cardAB(d,m,ch,c,k,lit_,yw=0.):
    q=Mesh(); bx(q,(0,0,-.08),(1.9,2.3,.14),LG if lit_ else (.30,.32,.44),.06,layer=FLAT); txt(q,ch,(0,0,.02),1.35,(.10,.55,.68) if lit_ else (.52,.55,.68),depth=.10,emis=0); (d if lit_ else m).merge(q,mat(c,rot((0,1,0),yw),k))
def guess(F,t,T,D):
    """A, then B"""
    w=vd(F,(.045,.050,.12)); m=Mesh(); d=Mesh(); t0=d_['guess']; a=t0+.1; b_=t0+1.95; la=a-.05<T<a+1.5; lb=b_-.05<T<b_+1.5; g0=T-t
    for x,ch,L,tt in((-1.6,'A',la,W("here's")-.0),(1.6,'B',lb,W('both ways')-.2)):
        k=pop(T,tt); 
        if k<.03: continue
        cardAB(d,m,ch,(x,.35,0),k*(1.+.05*L),L,.12*np.sign(-x))
        if L:
            u0=T-(a if ch=='A' else b_)
            for i in range(3): v=(u0*1.1+i/3)%1; ring(d,(x,.35,-.3),1.45+1.0*v,.045*(1-v)*min(1,u0*6),(0,0,1),CY,56)
    k=pop(T,b_+1.65); txt(d,'which one is folded?',(0,-1.55,.2),.46,Yl,k); e=ss(0,D,t); return F.go(w,lerp((0,.3,7.0),(0,.2,6.4),e),(0,.0,0),42,[(m,False),(d,False)])
def answer(F,t,T,D):
    """open both of them up and the gaps give it away"""
    w=vd(F,(.045,.050,.12)); m=Mesh(); d=Mesh(); a=W('second')-.15; ho=W('hollow')-.2; ev=W('every other')-.15; k=pop(T,a)
    for x,ch,odd in((-1.75,'A',0),(1.75,'B',1)):
        cardAB(d,m,ch,(x*1.0-1.35*np.sign(x)*0-.0,-1.72,.1),.42,odd and T>a,0)
        for i in range(9):
            kk_=pop(T,a+.05+.07*i); 
            if kk_<.03: continue
            n=i+1; miss=odd and n%2==0; wd=2.5*(1/n)**.55; Y=-.95+.36*i
            if miss: 
                h=float(ss(ho,ho+.3,T)); [bx(m,(x+sx*wd/2,Y,0),(.03,.28,.03),(.55,.55,.70),.0,emis=1) for sx in(-1,1)]; [bx(m,(x,Y+sy*.14,0),(wd,.025,.03),(.55,.55,.70),.0,emis=1) for sy in(-1,1)]
            else: bx(d,(x,Y,0),(wd*min(kk_,1.1),.30,.5),np.array(CY)*(1-.03*i),.01,layer=FLAT,emis=1)
            if (odd and T>ev) or (not odd and T>a+.9): txt(d,str(n),(x+(-1.55 if x<0 else 1.55),Y,.2),.24,Yl if not miss else (.45,.45,.58),pop(T,(ev if odd else a+.9)+.05*i))
    txt(d,'folded',(1.75,2.55,.1),.42,Yl,k); e=ss(0,D,t); return F.go(w,lerp((-.5,.6,7.6),(.5,.55,7.2),e),lerp((0,.35,0),(0,.35,0),e),42,[(m,False),(d,False)])
@world
def world_coast(R):
    w=k1.world_us(R) if callable(getattr(k1,'world_us',None)) else WORLDS['us'](R); return w
def coffee(F,t,T,D):
    """a tidy line down the map, and a cup of coffee"""
    w=F.world('us'); m=Mesh(); d=Mesh(); tx=Mesh(); a=W('East Coast')-.1; b_=W('West Coast')-.1; sp=W('take that')-.55; e=ss(0,D,t); cx=.20; wh=1-.0
    k=float(ss(a-.7,a-.1,T)); 
    n=int(13*k); [bx(d,(cx,1.75-.29*i,.24),(.06,.18,.03),RD,.0,layer=FLAT) for i in range(n)]
    for tt,s_,x in((a,('East','Coast'),1.75),(b_,('West','Coast'),-1.75)):
        kk_=pop(T,tt)
        if kk_>.03: q=Mesh(); [txt(q,z,(0,.24-.50*j,0),.46,Yl) for j,z in enumerate(s_)]; tx.merge(q,mat((x,2.45,.3),rot((1,0,0),.44),kk_))
    # cup tips over
    u=float(ss(sp,sp+.45,T)); C=V(2.9,-2.35,.0); q=Mesh(); lat(q,[(0,0),(.36,0),(.42,.75),(.38,.75),(.33,.06),(0,.06)],(0,0,0),(1.,.97,.9),30,layer=FLAT); P,F_,N=tube(curve([(.40,.6,0),(.66,.55,0),(.66,.25,0),(.38,.2,0)],8),.045,7); q.add(P,F_,N,col=(1.,.97,.9),layer=FLAT); 
    if u<.5: lat(q,[(0,.62),(.37,.62)],(0,0,0),hexc('#5a3220'),30,layer=FLAT)
    R1=rot((1,0,0),np.pi/2); m.merge(q,mat(lerp((2.9,-2.0,.02),(2.55,-1.75,.42),u),rot((0,0,1),.8)@rot((0,1,0),-1.55*u)@R1,1.25))
    v=float(eo(np.clip((T-sp-.35)/2.2,0,1)))
    if v>.01:
        r=np.random.default_rng(6); B=[]
        for i in range(26): f=i/25; 
        pts=[(2.1,-1.5,.35),(1.5,-1.1,.55),(.8,-.6,.70),(.25,-.1,.85),(-.3,.25,.70),(.45,.65,.60),(-.75,-.35,.45),(-.1,-.95,.55),(-.95,.55,.30),(.9,.25,.5)]
        sh=[shapely.Point(x,y).buffer(R*float(np.clip(v*1.5-.055*i,0,1))+.001,20) for i,(x,y,R) in enumerate(pts)]; S=shapely.union_all(sh).buffer(.12).buffer(-.12); 
        for g_ in ([S] if S.geom_type=='Polygon' else list(S.geoms)):
            if g_.area<.02: continue
            G=trimesh.creation.extrude_polygon(g_,.045); G.apply_translation((0,0,.235)); m.tm(G,col=hexc('#6a3c22'),layer=FLAT)
        [ico(m,(x,y,.26),(.06,.06,.02),hexc('#6a3c22'),1,layer=FLAT) for x,y in((-1.5,.9),(-1.3,-.9),(1.3,.95),(.1,1.3),(-1.75,.1)) if v>.6]
    return F.go(w,lerp((-.1,-4.4,7.4),(.05,-3.7,7.0),e),lerp((.0,.05,0),(.0,.15,0),e),42,[(m,True),(d,False),(tx,False)])
def swap(F,t,T,D):
    """each of them had some of the other's"""
    w=F.world('duel'); m=Mesh(); d=Mesh(); a=W('plain wave',0)-.15 if s.key.count('plain')<2 else W('had the plain')-.1; b_=W('filters')-.25
    for kd,x,yw in(('A',-1.86,.16),('B',1.86,-.16)):
        A_=Mesh(); c,J=cabinet(kd); A_.merge(c,mat((0,0,-.10))); g=Mesh(); cables(g,J,t,7,1 if kd=='A' else 8,.85); A_.merge(g,mat((0,0,-.10))); (kbd(A_,mat((0,.07,.50)),3) if kd=='A' else plates(A_,mat((0,.08,.46)))); m.merge(A_,mat((x,.44,-.42),rot((0,1,0),yw),1.12))
    k=pop(T,a)
    if k>.03: q=Mesh(); bx(q,(0,0,-.08),(1.75,.95,.08),(.10,.12,.24),.03,layer=FLAT); X=np.linspace(-.72,.72,90); lx(q,np.c_[X,.27*np.sin(X/.72*2*np.pi-t*4),0*X+.02],.036,CY); d.merge(q,mat((-1.86,2.72,.4),rot((0,1,0),.12),k))
    k=pop(T,b_)
    if k>.03:
        q=Mesh(); bx(q,(0,0,-.08),(1.75,.95,.08),(.10,.12,.24),.03,layer=FLAT); [bx(q,(0,-.32+.16*i,.0),(1.3*(1/(i+1))**.6,.12,.05),CY if i<3 else (.25,.32,.45),.0,emis=1) for i in range(5)]; bx(q,(.05,.09,.05),(1.5,.03,.10),(.86,.89,.94),.0,emis=1); d.merge(q,mat((1.86,2.72,.4),rot((0,1,0),-.12),k))
    e=ss(0,D,t); return bloom(F.go(w,lerp((-.5,1.9,6.3),(.4,1.9,5.9),e),(0,1.62,0),42,[(m,True),(d,False)]),.3)
SH=[(0,high),(W('A flute')-.14,same),(W("That's because")-.14,stack),(W("On Moog's")-.14,carve),(W('By the early')-.14,fold),(W("So here's")-.12,guess),(W('It was')-.10,answer),(W('People')-.14,coffee),(W("Moog's machine",1)-.12,swap)]
LAB=[]
REEL=R4(6,SH,LAB)
