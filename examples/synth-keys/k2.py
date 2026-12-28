"""Scene 2: the second wire"""
from kk import *
s=S4(2); W=s.w; d_=s.d
@world
def world_spk(R):
    w=World(R); m=Mesh(); wl=hexc('#6a3a5e'); P,F,U=grid(lambda u,v:(-9+20*u,-3+9*v,-3.2+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U*2,col=wl); bx(m,(1,-1.62,-.4),(20,.16,6.4),hexc('#a8663a'),.0,layer=6)
    # half a speaker: everything with z<0 stays
    def hl(pr,col,**k): q=Mesh(); P,F,U=lathe(pr,48,np.pi/2,1.5*np.pi); q.add(P,F,col=col,layer=FLAT); return q
    R0=np.array([[0,1.,0],[1.,0,0],[0,0,-1.]])            # lathe axis y -> +x
    bx(m,(-1.45,0,-.75),(.14,3.1,1.5),hexc('#b9713a'),.0,layer=6); [bx(m,(-.35,sy*1.52,-.75),(2.35,.14,1.5),hexc('#b9713a'),.0,layer=6) for sy in(-1,1)]; bx(m,(-.35,0,-1.52),(2.35,3.1,.10),hexc('#8f5530'),.0,layer=6); [bx(m,(.76,sy*1.28,-.72),(.14,.40,1.44),hexc('#b9713a'),.0,layer=6) for sy in(-1,1)]
    bx(m,(-1.0,0,-.36),(.62,1.05,.72),(.42,.44,.50),.03,layer=FLAT); bx(m,(-.62,0,-.18),(.26,.30,.36),(.70,.72,.78),.02,layer=FLAT); [bx(m,(-.55,sy*.44,-.36),(.34,.17,.72),(.42,.44,.50),.02,layer=FLAT) for sy in(-1,1)]
    w.add(m,sunmask=False); w.light=dict(L=(-.25,.65,.85),center=(1,0,0),size=9); w.kw={**DAY,'ambLo':(.34,.28,.50),'ambHi':(.54,.46,.62),'sunC':(1.10,.98,.86),'ds':4.6,'vig':.3,'bgA':(.2,.1,.2),'bgB':(.2,.1,.2)}; return w
def cone4(m,x):
    """the moving part, at offset x"""
    q=Mesh(); n=26; a=np.linspace(np.pi/2,1.5*np.pi,n)
    for (x0,r0),(x1,r1),c in (((-.40,.25),(-.12,.27),hexc('#e8562f')),((-.12,.27),(.62,1.02),(.93,.88,.76)),((.62,1.02),(.72,1.12),(.25,.18,.24))):
        mv0=x if x0<.6 else x*.5; mv1=x if x1<.6 else x*.5 if x1<.7 else 0
        P=np.concatenate([np.c_[0*a+x0+mv0,r0*np.sin(a+0),r0*np.cos(a)],np.c_[0*a+x1+mv1,r1*np.sin(a),r1*np.cos(a)]]); P[:,2]=-np.abs(P[:,2]); nn=np.concatenate([np.c_[0*a+.55,-np.sin(a),np.abs(np.cos(a))+.15]]*2); nn/=np.linalg.norm(nn,axis=1)[:,None]; F=[]
        for i in range(n-1): F+=[(i,i+1,n+i+1),(i,n+i+1,n+i)]
        q.add(P,F,n=nn,uv=np.zeros((2*n,2)),col=c,layer=FLAT)
        for sy in(-1,1): Pt,F_,N=tube([(x0+mv0,sy*r0,0),(x1+mv1,sy*r1,0)],.028,6); q.add(Pt,F_,N,col=np.array(c)*.72,layer=FLAT)
    ico(q,(-.05+x,0,-.02),(.10,.26,.24),(.35,.28,.34),3,layer=FLAT); m.merge(q)
def spkwire(t,x): return curve([(-4.6,-1.2,.35),(-3.0,-1.28,.35),(-2.0,-.75,.30),(-1.55,-.02,.22),(-.8,.36,.14),(-.40+x,.27,.05)],40)
def spkshot(F,t,T,D,close=False):
    """electricity goes back and forth, the cone follows, sound comes off the front"""
    w=F.world('spk'); m=Mesh(); d=Mesh(); T_=T; dbl=W('DOUBLE'); t2=d_['two']; demo=T_>=t2-.05
    f=1.; 
    if T_>=dbl: f=2.
    if demo: f=1. if T_<t2+1.35 else 2.
    k=1.; 
    if demo: k=float(np.clip(min((T_-t2)/.05,(t2+1.15-T_)/.15),0,1) if T_<t2+1.35 else np.clip(min((T_-t2-1.35)/.05,(t2+2.6-T_)/.15),0,1))
    on=ss(W('push')-.2,W('push')+.2,T_).item()*k; ph=2*np.pi*1.55*f*T_; x=.115*math.sin(ph)*on; cone4(m,x); P=spkwire(t,x); gwire(d,P,.05,.55+.45*on); bx(m,(-4.75,-1.2,.3),(.4,.5,.4),(.2,.16,.24),.02,layer=FLAT) if False else None
    u0=.5+.42*math.sin(ph-1.2); 
    if on>.05: [ico(d,P[int(np.clip(u0-.07*j,0,1)*39)],.12-.012*j,(.93,1,.80),2,emis=2) for j in range(4)]
    lam=1.75/f; 
    for i in range(9):
        X=.9+((T_*2.71*1.0)%lam)+i*lam      # wavefronts leave at a fixed speed, closer together when it's faster
        if X>9 or on<.05: continue
        q=1-(X-.9)/8.4; a=np.linspace(-1.05,1.05,40); r=1.25+.32*(X-.9); Pt,F_,N=tube(np.c_[X-r*(1-np.cos(a))*.55,r*np.sin(a),0*a+.0],.052*max(q,.12)*on,7); d.add(Pt,F_,N,col=CY,emis=1)
    num='110' if f==1 else '220'; pk_=W('110')-.05; kk=pop(T_,pk_) ; kk*=1+.18*math.exp(-max(0,T_-dbl)*7)*math.cos((T_-dbl)*20) if T_>dbl else 1
    if kk>.03: q=Mesh(); board3(q,num,(0,0,0),.62,Yl); txt(q,'times a second',(0,-.78,.03),.24,LG); d.merge(q,mat((3.1,2.02,-.6),rot((0,1,0),-.10),max(kk,.03)))
    if close: u=ss(0,D,t); return bloom(F.go(w,lerp((1.2,.75,3.1),(1.9,.85,3.9),u),lerp((-.35,-.05,-.2),(.35,.10,-.2),u),42,[(m,True),(d,False)]),.5)
    u=ss(0,D,t); return bloom(F.go(w,lerp((2.6,.95,6.3),(2.2,.75,6.9),u),lerp((1.55,.45,-.2),(1.6,.42,-.2),u),42,[(m,True),(d,False)]),.5)
def spk_close(F,t,T,D): return spkshot(F,t,T,D,True)
def spk_wide(F,t,T,D): return spkshot(F,t,T,D)
def recap2(F,t,T,D):
    """the two machines again, and one bulb for the one idea"""
    w=F.world('duel'); m=Mesh(); d=Mesh()
    for kd,x,yw in(('A',-1.86,.16),('B',1.86,-.16)):
        A_=Mesh(); c,J=cabinet(kd); A_.merge(c,mat((0,0,-.10))); g=Mesh(); cables(g,J,t,7,1 if kd=='A' else 8,.85); A_.merge(g,mat((0,0,-.10))); (kbd(A_,mat((0,.07,.50)),3) if kd=='A' else plates(A_,mat((0,.08,.46)))); m.merge(A_,mat((x,.44,-.42),rot((0,1,0),yw),1.12))
    a=W('ONE'); k=pop(T,a-.08,.32)
    if k>.03: q=Mesh(); ico(q,(0,.12,0),(.30,.32,.30),(1.,.93,.55),3,emis=2); lat(q,[(.17,-.18),(.14,-.36),(.10,-.44),(0,-.44)],(0,0,0),(.72,.74,.78),20,layer=FLAT); [ring(q,(0,-.22-.07*i,0),.160-.015*i,.016,(0,1,0),(.5,.5,.55),24) for i in range(3)]; txt(q,'1',(0,.10,.32),.30,INKP); [dart(q,[V(math.cos(b_),math.sin(b_),0)*.46+V(0,.12,0),V(math.cos(b_),math.sin(b_),0)*(.62+.05*math.sin(t*6+i))+V(0,.12,0)],0,9,.030,Yl) for i,b_ in enumerate(np.linspace(-.6,3.74,8))]; d.merge(q,mat((0,2.12+.03*math.sin(t*2.4),.7),rot((0,0,1),.05*math.sin(t*1.7)),k))
    e=ss(0,D,t); return bloom(F.go(w,lerp((0,1.75,6.6),(0,1.75,5.7),e),lerp((0,1.24,0),(0,1.36,0),e),42,[(m,True),(d,False)]),.3)
# ---- the fifties
@world
def world_bench50(R):
    w=World(R); m=Mesh(); P,F,U=grid(lambda u,v:(-8+16*u,-1+7*v,-2.0+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U*2,col=hexc('#b8893e')); bx(m,(0,-.12,.2),(12,.24,4.),hexc('#7a4a30'),.02,layer=6); 
    for i in range(9): x=-5.6+1.4*i; [m.add(*tube(curve([(x,5.2,-1.93),(x+.05,3.8-.2*(i%3),-1.90),(x-.04,2.5+.4*(i%2),-1.86)],8),.030,5)[:2],col=hexc('#7a4326'),layer=FLAT)]
    bx(m,(0,3.05,-1.9),(11,.08,.14),hexc('#5d3230'),.0)
    w.add(m,sunmask=False); w.light=dict(L=(-.35,.70,.70),center=(0,1,0),size=9); w.kw={**DAY,'ambLo':(.36,.30,.46),'ambHi':(.56,.50,.58),'sunC':(1.10,1.0,.84),'ds':4.6,'vig':.3,'bgA':(.3,.2,.1),'bgB':(.3,.2,.1)}; return w
def notebars4(d,t,x0,y0,dx,h,z,shown=8,cur=-1,w_=.30,dim=.45):
    for i,n in enumerate(TUNE[:shown]): k=1.18 if i==cur else 1.; c=np.array(CY)*(1. if (i==cur or cur<0) else dim); bx(d,(x0+dx*i,y0+h*noteh(n)*1.6,z),(w_*k,.13*k,.10*k),c,.03,emis=1)
def wanttune(F,t,T,D):
    """a tune, and a machine with only one knob"""
    w=F.world('bench50'); m=Mesh(); d=Mesh(); a0=W('TUNE')-.45; n=int(np.clip((T-a0)/.11,0,8)); oscbox(m,(0,0,0),-.6,1.35); 
    for i in range(n): u=min(1,(T-a0-.11*i)/.25); y=2.35+1.15*noteh(TUNE[i])*1.0+.10*math.sin(t*3+i); q=back(u); bx(d,(-1.85+.53*i,y,.2),(.38*q,.17*q,.14*q),CY,.04,emis=1)
    if T<a0:
        for k in range(3): v=(t*1.2+k/3)%1; ring(d,(0,1.0,.35),.35+1.1*v,.035*(1-v),(0,0,1),CY,44)
    e=ss(0,D,t); return F.go(w,lerp((.9,1.9,5.6),(.3,2.1,5.9),e),lerp((0,1.2,0),(0,1.75,0),e),42,[(m,True),(d,False)])
def setknob(F,t,T,D):
    """turn, record, turn, record"""
    w=F.world('bench50'); m=Mesh(); d=Mesh(); q=two(t); per=.95; i=int(t/per)%8; u=(t%per)/per; a0=-2.0+3.6*noteh(TUNE[i-1] if i else 60)*1.3; a1=-2.0+3.6*noteh(TUNE[i])*1.3; a=lerp(a0,a1,ss(.0,.35,u)).item(); oscbox(m,(-1.25,0,.1),a,1.45,.22)
    R_=rot((0,1,0),.22); hc=V(-1.25,0,.1)+R_@V(.0,.50*1.45,.02+.30); b_=a+.9; bighand(m,hc+R_@V(.28*math.sin(b_)*1.0+.16,.28*math.cos(b_)-.30,.20),(-.35-.25*math.sin(a),.85,-.45),(-.2,-.25,-1),3.3,'b',.62,'#3f5f8a',arm=2.4)
    rec=u>.40; deck(m,(1.55,0,-.1),t if rec else int(t/per)*per+.4*per,1.25,-.20,1.,rec)
    if rec:
        v=(u-.40)/.60; P=curve([(-.4,1.25,.7),(.4,1.55,.8),(1.3,1.0,.55)],20); [dart(d,P,x*3.-.25,x*3.,.05,CY) for x in((v*1.2)%1,(v*1.2+.5)%1)]
    e=ss(0,D,t); return F.go(w,lerp((-.9,1.9,4.6),(.55,1.95,5.0),e),lerp((-.75,.85,0),(.35,.95,0),e),42,[(m,True),(d,False)])
CUT=[.75,1.55,2.35,3.15]
def razorm(m,p,R_=None,s=1.): q=Mesh(); bx(q,(0,.28,0),(.80,.50,.025),(.82,.85,.90),.0,layer=FLAT); bx(q,(0,.55,0),(.82,.10,.07),(.55,.58,.64),.01,layer=FLAT); [bx(q,(x,.30,.015),(.16,.07,.02),(.35,.36,.42),.0,layer=FLAT) for x in(-.2,.2)]; m.merge(q,mat(p,R_,s))
def tapebit(m,x0,x1,y,z,n=None,wd=.62,h=.02,lab=True):
    bx(m,((x0+x1)/2,y,z),(x1-x0-.02,h,wd),hexc('#7a4326'),.0,layer=FLAT)
    if n is not None: L=x1-x0; k=1+noteh(n)*1.; xs=np.linspace(x0+.08,x1-.08,70); Pt,F,N=tube(np.c_[xs,0*xs+y+h,z+.20*np.sin((xs-x0)*7*2**(noteh(n)*1.6))],.022,5); m.add(Pt,F,N,col=CY,emis=1)
def razor(F,t,T,D):
    """top down: slice, slide, slice"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); bx(m,(0,-.16,0),(16,.4,9),hexc('#8a5238'),.0,layer=6); bx(m,(0,.03,0),(5.6,.10,1.15),(.72,.74,.80),.02,layer=FLAT); bx(m,(0,.085,0),(5.6,.02,.70),(.50,.52,.60),.0,layer=FLAT)
    q=t; done=sum(q>c for c in CUT); fr=0.
    for c in CUT: fr+=float(ss(c+.10,c+.42,q))
    # pieces already cut slide left and stick; the uncut tape feeds from the right
    LN=1.30
    for i in range(6): x1=0-LN*(fr-i-0)+0.; x0=x1-LN; tapebit(m,x0+.02,x1-.02,.11,0,TUNE[(i+5)%8]) if (i<done or True) and x0>-9 and x1<=.02 else None
    for i in range(int(fr),8): x0=0+LN*(i-fr); tapebit(m,x0+(.10 if i>fr else 0),x0+LN-.02,.11,0,TUNE[(i+6)%8]) if x0>-.01 else None
    for i in range(done): c=CUT[i]; x=-LN*(fr-i); bx(m,(x,.135,0),(.26,.012,.66),(1,.97,.88),.0,layer=FLAT) if x>-8 and q>c+.35 else None
    y=.9
    for c in CUT: 
        if c-.16<q<c+.16: y=.9*abs(q-c)/.16
    sw=0.; razorm(m,(.0,.11+y,.0),rot((0,1,0),np.pi/2)@rot((0,0,1),.12*(y>.3)),1.05); r=np.random.default_rng(3)
    ns=done*4
    for i in range(6+ns): a=r.uniform(0,6.28); c=V(-3.0+r.uniform(-1.6,1.2),.03+.012*i,1.85+r.uniform(-.45,.6)); P=np.array([c+V(.22*math.cos(a+j*.9)*(1+.1*j),.02+.05*math.sin(j*1.7)**2,.16*math.sin(a+j*.9)*(1+.1*j)) for j in range(6)]); Pt,F_,N=tube(curve(P,4),.030,4); m.add(Pt,F_,N,col=hexc('#7a4326') if i%3 else hexc('#a8663a'),layer=FLAT)
    bighand(m,(.30,.62+y,.62),(-.55,-.75,-.6),(-.6,.1,-.6),2.7,'a',.55,'#fff0d8',arm=3.)
    e=ss(0,D,t); return F.go(w,lerp((.3,5.3,2.9),(-.4,4.7,3.0),e),lerp((-.1,0,.25),(-.5,0,.35),e),42,[(m,True)],ds=5.)
TP=.56
def tapeplay(F,t,T,D):
    """the finished tape runs past the head: eight notes, eight cuts"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); t0=d_['tape']; u=(T-t0)/TP; LN=1.7; x_=lambda i:(i-u)*LN
    bx(m,(0,.45,-.5),(17,.9,2.2),hexc('#8a4a30'),.02,layer=6); bx(m,(0,1.25,-.62),(1.0,.9,.8),(.62,.65,.72),.05,layer=FLAT); bx(m,(0,1.14,-.16),(.30,.62,.14),(.86,.88,.92),.03,layer=FLAT)
    tp=Mesh(); [tapebit(tp,x_(i),x_(i+1),0,0,n) for i,n in enumerate(TUNE)]; [bx(tp,(x_(i),.02,0),(.30,.012,.66),(1,.97,.88),.0,layer=FLAT) for i in range(9)]; [bx(tp,(x_(-1)-6 if sx<0 else x_(8)+7,0,0),(13.96,.02,.62),hexc('#a85f3e') if False else (.95,.90,.78),.0,layer=FLAT) for sx in(-1,1)]; m.merge(tp,mat((0,1.14,.0),rot((1,0,0),np.pi/2)))
    i=int(np.floor(u)); 
    if 0<=i<8:
        n=TUNE[i]; v=u-i; y=2.35+1.0*noteh(n); [ring(d,(0,1.75+.9*x+.4*noteh(n),.1),.22+1.5*x,.045*(1-x),(0,.35,1),CY,48) for x in(v*.9,(v*.9+.45)%1) if x<1]
    for j in range(min(max(i+1,0),8)): bx(d,(-3.05+.87*j,3.15+.85*noteh(TUNE[j]),-.8),(.62,.17,.14),np.array(CY)*(1. if j==i else .5),.04,emis=1)
    P=np.interp(t,[0,D],[-.5,.6]); return F.go(w,(P,2.1,6.9),(P*.3,2.0,0),42,[(m,True),(d,False)])
def forever(F,t,T,D):
    """the clock runs, the pile grows"""
    w=F.world('bench50'); m=Mesh(); r=np.random.default_rng(5); k=ss(0,D*.95,t); n=int(12+150*k)
    for i in range(n): R0=.35+1.75*(i/160)**.5; a=i*2.4; yy=1.35*(i/160)*(1-(r.random())**2*.75); c=V(R0*math.cos(a)*(1-.35*yy)+.2,yy+.05,.55*R0*math.sin(a)*(1-.3*yy)+.3); a=r.uniform(0,6.28); P=np.array([c+V(.24*math.cos(a+j*.9),.10*math.sin(j*1.7+i),.20*math.sin(a+j*.9)) for j in range(5)]); Pt,F_,N=tube(curve(P,3),.036,4); m.add(Pt,F_,N,col=hexc(('#7a4326','#a8663a','#5d3230')[i%3]),layer=FLAT)
    clockface(m,(2.6,2.55,-1.75),.78,(t*1.4)%1); a=-2.0; oscbox(m,(-2.6,0,-.6),.4,1.2,.3); P3(m,(.25,-1.28,1.95),math.pi+.12,1.45,**{**k1.MA,'glasses':False,'col':'#d8a24a'},hd=(rd(.12*math.sin(two(t)*2.2)),.32),chest=(0,1.27,.05),headp=(0,1.58,.12),wr=((-.30,1.28,.36),(.30,1.28,.36)))
    e=ss(0,D,t); return F.go(w,lerp((.9,2.2,5.0),(.6,2.15,5.6),e),lerp((.3,1.0,0),(.3,1.25,0),e),42,[(m,True)])
def plugin(F,t,T,D):
    """a second wire comes in and turns the knob by itself"""
    w=F.world('leaf'); m=Mesh(); d=Mesh(); f_=W('FOR')-.10; pl=W('a way')+.55; sc=2.3; k=ss(W('around')+.4,pl,T).item(); a=-1.9
    if T>pl: a=-1.9+(3.4*ss(f_-.45,f_+.15,T).item())+(.5*math.sin((T-f_)*3.4) if T>f_ else 0)
    oscbox(m,(0,0,0),a,sc); y=.42*sc; hx=.75*sc; bx(m,(hx+.02,y,-.45),(.10,.36,.36),(.30,.28,.36),.02,layer=FLAT); ring(m,(hx+.08,y,-.45),.11,.03,(1,0,0),(.86,.88,.90),24)
    tip=lerp((6.4,1.5,1.2),(hx+.12,y,-.45),k); tip=tip+V(0,.35*math.sin(k*9)*(1-k),.3*math.sin(k*7)*(1-k)); dr=norm(lerp((-1,-.4,-.3),(-1,0,0),k)); jack(m,tip-dr*.0,dr,1.5); P=curve([tip-dr*.5,tip-dr*1.2+V(0,-.25,.1),(5.2,.55+.4*math.sin(t*2),1.0),(7.5,.9,1.6)],24); gwire(d,P,.075,.75+.25*(T>pl)); 
    if T>pl: pulses(d,P[::-1],t,5,.7,.13)
    if 0<T-pl<.4: burst(d,(hx+.2,y,-.3),(T-pl)/.4,.5,10,(.9,1,.7),.04)
    if T>f_: 
        for i in range(3): v=((T-f_)*1.1+i/3)%1; ring(d,(0,.50*sc,.6),.75+1.0*v,.05*(1-v),(0,0,1),CY,50)
    e=ss(0,D,t); return bloom(F.go(w,lerp((1.6,2.4,6.6),(.9,1.9,5.3),e),lerp((1.0,1.25,0),(.55,1.2,0),e),42,[(m,True),(d,False)]),.5)
def twowires(F,t,T,D):
    """one wire carries the sound, the other one only gives orders"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); sc=1.55; hr=W('HEAR'); hi=W('how high'); lv=[.2,.2]; st_=max(0,int((T-hi)/.42)+1) if T>hi else 0; vol=[.15,.35,.6,.9,.7,.45,.8][min(st_,6)] if T>hi else .15+.0*math.sin(t); a=-1.9+3.8*vol
    oscbox(m,(0,.0,0),a,sc); speaker(m,(3.1,0,-.2),1.75,.03*math.sin(t*60)); P=curve([(1.2,.35,-.2),(1.7,.15,.3),(2.2,.12,.3),(2.55,.35,-.1)],16); Pt,F_,N=tube(P,.05,7); m.add(Pt,F_,N,col=hexc('#e0d8c4'),layer=FLAT); 
    G=curve([(-6.5,1.6,.4),(-4.2,1.15,.7),(-2.6,.55,.4),(-1.25,.62,-.2)],40); jack(m,(-1.35,.62,-.2),(1,0,0),1.1); gwire(d,G[:-3],.07,.95)
    # the level on the wire, as a little bar that rides along
    for i in range(4): u=(t*.42+i/4)%1; p=G[int(u*35)]; h=.15+.75*vol; bx(d,p+V(0,.12+h/2,0),(.16,h,.10),(.93,1.,.80),.02,emis=2)
    lam=.95-.62*vol
    for i in range(12):
        X=3.35+(t*1.9)%lam+i*lam
        if X<7: a_=np.linspace(-1.,1.,26); r=.62+.30*(X-3.3); Pt,F_,N=tube(np.c_[X-r*(1-np.cos(a_))*.5,.80+r*np.sin(a_),0*a_+.55],.045*(1-(X-3.3)/4),6); d.add(Pt,F_,N,col=CY,emis=1)
    k=pop(T,W('second')-.05); txt(d,'control voltage',(-3.35,2.35,.5),.42,Yl,k); k=pop(T,hr-.05); txt(d,'you never hear this',(-3.35,1.86,.5),.25,LG,k); k=pop(T,W('machine')+.3); txt(d,'sound',(3.25,2.35,.3),.42,CY,k)
    if T>hi-.1: txt(d,'how high',(0,2.42,.2),.40,Yl,pop(T,hi-.1))
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.0,1.8,8.2),(.25,1.75,8.5),e),lerp((-.7,1.15,0),(.10,1.25,0),e),42,[(m,True),(d,False)]),.5)
def volts(F,t,T,D):
    """pitch = 110 x 2^volts: every volt doubles it"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); X=[-3.0,-1.0,1.0,3.0]; HH=[.42,.84,1.68,3.36]; vt=[W('zero'),W('one',4),W('two'),W('three')]; pt=[W('110',1),W('220'),W('440'),W('880')]; t4=d_['four']; nn=int(np.floor((T-t4)/.62)) if T>=t4 else -1; e0=W('Every')-.2
    P=[]
    for i,x in enumerate(X):
        k=pop(T,vt[i]-.06); bx(m,(x,.12+.0,0),(1.5,.24,1.5),(1,.95,.84),.03,layer=FLAT); 
        if k>.03: h=.24; board3(d,f'{i} V',(x,.62,1.05),.30*1.,np.array(GR),R_=rot((1,0,0),-.25)); [bx(d,(x-.45+.30*j,.29,.62),(.20,.08,.20),GR,.02,emis=2) for j in range(i)]
        k=float(eo((T-pt[i]+.06)/.35)) if T>pt[i]-.06 else 0.
        lit=(nn==i) or (T<t4-.3 and T<pt[i]+.9)
        if k>.02:
            hh=HH[i]*k; bx(d,(x,.24+hh/2,-.05),(.86,hh,.86),np.array(CY)*(1. if lit else .55),.03,emis=1); [bx(d,(x,.24+HH[0]*j,.40),(.88,.02,.02),np.array(CY)*.25,.0,emis=2) for j in range(1,int(hh/HH[0]+.01))]
            if k>.6: txt(d,str(110*2**i),(x,.24+hh+.34,0),.44,LG if not lit else Yl,min(1,(k-.6)/.3))
        if nn==i: v=(T-t4)/.62-i; ring(d,(x,.24+HH[i]*.5,.1),.7+1.2*v,.05*(1-v),(0,.1,1),CY,48)
    eqk=[e0+.05,e0+.35,W('one',0)-.05,W('octave',1)-.45] if False else [W('time')-.0,W('time')+.25,W('add')-.0,W('volt',1)-.05 if s.key.count('volt')>1 else W('volt')]
    eq(d,[('pitch',CY,W('Every')-.05),('= 110',LG,W('time')),('x 2',LG,W('add'))],.74,(-1.15,4.75,-.8),T); k=pop(T,W('volt')-.05); txt(d,'volts',(1.98,5.22,-.8),.50,GR,k)
    u=ss(0,W('zero')-e0,t); v=ss(t4-.6,t4+.2,T); e=lerp(lerp((-.3,3.6,6.6),(0,2.7,8.6),u),(0,2.6,8.2),v); return bloom(F.go(w,e,lerp((-.3,3.55,0),(0,2.62,0),u),42,[(m,True),(d,False)]),.4)
def follow(F,t,T,D):
    """along the second wire, away from the machine, until it runs out"""
    w=World(F.R); w.kw=dict(VOID,bgA=(.020,.022,.06),bgB=(.008,.01,.03),ds=7.,fade=90.); w.light=dict(L=(-.35,.55,.75),center=(0,1,0),size=9); m=Mesh(); d=Mesh(); u=ss(0,D-.15,t); oscbox(m,(0,0,0),-1.9+1.9*(1+math.sin(t*2.6)),1.5); P=np.array([(1.2+17*q,.62+.35*math.sin(q*9)*(1-q*.3)+.25*q,-.2+1.1*math.sin(q*6)) for q in np.linspace(0,1,150)]); jack(m,P[0]-V(.05,0,0),(-1,0,0),1.); gwire(d,P[3:],.055,.95); pulses(d,P[::-1],t,14,.10,.10); dust(d,40,4,t); c=np.interp(u,np.linspace(0,1,150),P[:,0]); y=np.interp(u,np.linspace(0,1,150),P[:,1]); z=np.interp(u,np.linspace(0,1,150),P[:,2])
    return bloom(F.go(w,(c-.6+.2*u,y+.75,z+4.3-1.0*u),(c+.35,y+.12,z),42,[(m,True),(d,False)],roll=.03),.7)
def looseend(F,t,T,D,q=False):
    """nothing on the other end. It sways"""
    w=World(F.R); w.kw=dict(VOID,bgA=(.020,.022,.06),bgB=(.008,.01,.03)); w.light=dict(L=(-.35,.55,.75),center=(0,1,0),size=6); m=Mesh(); d=Mesh(); a=.42*math.sin(t*1.5)*math.exp(-t*.05); top=V(-1.2,3.4,0); L=[V(-3.4,1.5,-.6),V(-2.0,2.0,-.3)]; piv=V(-.9,1.75,0); tip=piv+V(math.sin(a)*1.7+.25,-math.cos(a)*1.55,.25*math.sin(t*1.1)); mid=(piv+tip)/2+V(.30*math.cos(a),.12,0); P=curve([*L,piv,mid,tip],22); gwire(d,P,.052,.95); pulses(d,P,t,7,.22,.095); dr=norm(P[-1]-P[-4]); jack(m,tip+dr*.30,dr,1.05); dust(d,60,7,t)
    for i in range(3):
        v=(t*.55+i/3)%1; k=(1-v); [ico(d,tip+dr*.55+V(math.sin(i*2+j)*.5*v,-.9*v*.4+.1*j,.2*math.cos(j)*v),.018*k,GR,1,emis=2) for j in range(3)]
    o=W('OTHER')-.05; kk=pop(T,o,.35); txt(d,'?',(1.75,.95+.05*math.sin(t*2),.1),1.5,Yl,kk) if kk>.03 else None
    e=ss(0,D,t); return bloom(F.go(w,lerp((.3,.95,5.2),(.35,.85,4.5),e),lerp((-.1,.85,0),(.15,.75,0),e),42,[(m,True),(d,False)]),.7)
SH=[(0,recap2),(W('If')-.12,spk_close),(W('110')-.35,spk_wide),(W('Now')-.14,wanttune),(W('In the')-.12,setknob),(W('then cut')-.12,razor),(d_['tape']-.30,tapeplay),(W('It works')-.14,forever),(W('So around')-.14,plugin),(W('You run')-.14,twowires),(W('Every')-.14,volts),(W('And that means')-.12,follow),(W('So what')-.14,looseend)]
LAB=[]
REEL=R4(2,SH,LAB)
