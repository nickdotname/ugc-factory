"""Scene 8: how the keys won"""
from kk import *
import k2,k3
from k6 import lx
s=S4(8); W=s.w; d_=s.d
MOOG=k3.MOOG; DEU=k3.DEU; BUC=k3.BUC; CYD=hexc('#0fb8d8')
SUITS=[dict(fit='suit',col='#4a5f7a',col2='#2f3350',hair='short',haircol='#231a1a',skin='a'),dict(fit='suit',col='#7a5a3a',col2='#33304f',hair='bald',haircol='#8a7a6a',skin='c'),dict(fit='suit',col='#5a6f4a',col2='#33304f',hair='short',haircol='#c8803f',skin='b'),dict(fit='suit',col='#6a4a6a',col2='#2f3350',hair='short',haircol='#5d3230',skin='d')]
@world
def world_ballroom(R):
    w=World(R); m=Mesh(); m.add([(-10,0,-5),(10,0,-5),(10,0,7),(-10,0,7)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#2f4f7a'),layer=FLAT)
    for i in range(18):
        for j in range(11): x,z=-9.4+1.1*i+.55*(j%2),-4.6+1.05*j; bx(m,(x,.002,z),(.30,.004,.30),hexc('#c9a040'),.0,R=rot((0,1,0),.785),layer=FLAT)
    bx(m,(0,3.0,-5.05),(20,6,.1),hexc('#c9b48a'),.0); bx(m,(0,.6,-4.98),(20,1.2,.06),hexc('#8a5a3a'),.0,layer=6)
    for i in range(6): x=-7.5+3*i; bx(m,(x,3.0,-4.95),(.35,6,.2),(1.,.95,.84),.0); 
    for x in(-6,-3,0,3,6): P,F,U=grid(lambda u,v:(x-.9+1.8*u,1.4+3.6*v,-4.90+.07*np.sin(u*30)),30,1); m.add(P,F,col=hexc('#8a2f3a'),angle=80,layer=FLAT)
    for x in(-3.2,3.2):
        cyl(m,(x,6.,0),(x,4.3,0),.03,.03,BRS,6); [ring(m,(x,4.1+.2*k,0),.75-.2*k,.05,(0,1,0),BRS,30) for k in range(3)]; [ico(m,(x+.75*math.cos(a),4.2,.75*math.sin(a)),.10,(1.,.94,.72),2,emis=2) for a in np.linspace(0,5.5,8)]
    # giant tape machines
    for x,z,s_,yw in((-4.6,-3.2,1.75,.25),(-2.4,-3.7,1.85,.1),(2.5,-3.7,1.85,-.1),(4.7,-3.1,1.75,-.25),(-6.6,-1.8,1.7,.6),(6.7,-1.8,1.7,-.6)):
        q=Mesh(); bx(q,(0,.35,-.22),(2.0,.70,.60),(.40,.43,.50),.02,layer=FLAT); m.merge(q,mat((x,0,z),rot((0,1,0),yw),s_*.75)); k2.deck(m,(x,.70*s_*.75,z),0.7*x,s_*.75,yw)
    bx(m,(0,4.55,-4.8),(5.2,.75,.08),(1.,.97,.88),.01,layer=FLAT); addtext(m,'AUDIO ENGINEERS 1964',(0,4.42,-4.74),.32,hexc('#2f5f8a'),depth=.02)
    w.add(m,sunmask=False); w.light=dict(L=(-.30,.75,.65),center=(0,1,0),size=11); w.kw={**DAY,'ambLo':(.34,.30,.46),'ambHi':(.54,.50,.60),'sunC':(1.10,1.0,.82),'ds':6.,'vig':.3,'bgA':(.2,.18,.15),'bgB':(.2,.18,.15)}; return w
def quilt(m,c,w_=1.5,dp=.75,h=.80):
    """a small table with a bedspread over it"""
    [cyl(m,(c[0]+sx*(w_/2-.1),0,c[2]+sz*(dp/2-.08)),(c[0]+sx*(w_/2-.1),h,c[2]+sz*(dp/2-.08)),.03,.03,(.6,.62,.66),7,layer=FLAT) for sx in(-1,1) for sz in(-1,1)]; CL=[hexc(q) for q in('#d8607a','#f0e0c0','#5a8fc0','#e0a838','#6aa87a')]; n=8; k=4
    for i in range(n):
        for j in range(k): bx(m,(c[0]-w_/2+w_/n*(i+.5),h+.012,c[2]-dp/2+dp/k*(j+.5)),(w_/n,.024,dp/k),CL[(i*2+j*3)%5],.0,layer=FLAT)
        for j in range(3): y=h-.10-.17*j; bx(m,(c[0]-w_/2+w_/n*(i+.5),y+.02,c[2]+dp/2+.015+.01*math.sin(i*2.)),(w_/n,.17,.025),CL[(i*2+j*3+1)%5],.0,layer=FLAT)
def box4(m,c,s_=1.):
    for i in range(4): q=Mesh(); bx(q,(0,.14,0),(.29,.28,.22),hexc('#7a4326'),.01,layer=6); bx(q,(0,.14,.115),(.26,.25,.01),PAN if i%2 else (.20,.17,.24),.0,layer=FLAT); [knob(q,(sx*.065,.19,.122),.032,i+sx) for sx in(-1,1)]; [ring(q,(sx*.07,.07,.125),.018,.007,(0,0,1),(.85,.85,.82),10) for sx in(-1,0,1)]; m.merge(q,mat(V(*c)+V((-.48+.32*i)*s_,0,0),None,s_))
def ballroom(F,t,T,D):
    """the big machines, and one small table"""
    w=F.world('ballroom'); m=Mesh(); d=Mesh(); q=two(t); C=(0,0,.6); quilt(m,C); box4(m,(0,.83,.50)); P=[]; T0=T-t; od=W('people start')-T0-.3
    P3(m,(.0,0,-.25),0.,1.,**MOOG,hd=(rd(.15*math.sin(q*1.2)),.08),wr=((-.26,.95,.22),(.26,.95,.22)),smile=.6)
    for i,k in enumerate(SUITS):
        x=(-1.35,1.45,-2.0,2.15)[i]; z=(1.55,1.5,2.0,1.9)[i]; u=float(ss(od-.7+.35*i,od+.5+.35*i,q)); x0=(-6,6,-7.5,7.5)[i]; p=V(lerp(x0,x,u),0,lerp(-.5,z,u)); mv=0<u<1; a=q*7+i; yw=math.atan2(-p[0]*.9,.6-p[2]) if not mv else (math.pi/2 if x0<0 else -math.pi/2); lf=rd(.30*float(u>=1)); fr=dict(feet=((-.11,rd(.05*max(0,math.sin(a))),rd(.18*math.cos(a))),(.11,rd(.05*max(0,-math.sin(a))),rd(-.18*math.cos(a))))) if mv else {}
        P3(m,p,yw,1.,**k,**fr,wr=((-.27,.90,.12),(.24,rd(.95+lf*.8),rd(.18+lf*.8)))); 
        if u>=1: hh=p+rot((0,1,0),yw)@V(.24,.98+lf*.8,.30+lf*.8); bx(d,hh,(.22,.15,.01),(1,1,.97),.0,R=rot((0,1,0),yw),layer=FLAT)
    n=int(np.clip((t-od-1.4)/.16,0,14)); r=np.random.default_rng(4); [bx(m,(-.30+.6*r.random(),.85+.012*i,.82+.10*r.random()),(.24,.01,.16),(1,1,.95),.0,R=rot((0,1,0),r.uniform(-.7,.7)),layer=FLAT) for i in range(n)]
    e=ss(0,D,t); return bloom(F.go(w,lerp((-2.6,3.1,9.2),(.5,1.95,4.6),min(1,e*1.35)),lerp((0,1.9,-1.),(0,1.05,.3),min(1,e*1.35)),42,[(m,True),(d,False)]),.3)
def camera_(m,c,R_,s_=1.):
    q=Mesh(); bx(q,(0,0,0),(.36,.26,.16),(.18,.16,.22),.02,layer=FLAT); lat(q,[(0,0),(.10,0),(.10,.13),(.08,.14),(0,.10)],(0,-.01,.08),(.30,.30,.36),24,R=rot((1,0,0),np.pi/2),layer=FLAT); bx(q,(0,.17,0),(.14,.08,.12),(.30,.30,.36),.01,layer=FLAT); lat(q,[(0,0),(.03,0),(.12,.10),(.10,.10)],(.22,.16,.02),(.88,.9,.92),20,R=rot((1,0,0),np.pi/2),layer=FLAT); m.merge(q,mat(c,R_,s_))
def photo(F,t,T,D):
    """not the cables. The keys"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); q=two(t); T0=T-t; pi_=W('PICTURES')-T0-.1; c,J=cabinet('A'); g=Mesh(); cables(g,J,t,8,1,.9); c.merge(g); m.merge(c,mat((-.1,1.08,-.2),None,1.05)); bx(m,(-.1,.52,-.1),(3.1,1.02,1.1),hexc('#4a3040'),.02,layer=FLAT); kbd(m,mat((-.1,1.12,.62),rot((1,0,0),.12),.95),3); bx(m,(-.1,.92,.45),(2.8,.24,.5),hexc('#4a3040'),.02,layer=FLAT)
    p=V(1.55,0,1.75); yw=math.pi+.62; A_=V(1.0,1.72,.55); B_=V(.75,1.30,.75); mv=float(ss(W('turns')-T0-.2,W('great')-T0,q)); hb=lerp(A_,B_,mv)+V(.05*math.sin(q*9)*(1-mv),0,0); P3(m,p,yw,1.,**SUITS[1],hd=(rd(.25*math.sin(q*7)*(1-mv)),.05),wr=(loc(p,yw,hb),(.27,.9,.12)))
    p2=V(-1.5,0,2.35); y2=math.pi-.52; P3(m,p2,y2,1.,**SUITS[0],wr=((-.12,1.50,.32),(.16,1.50,.32)),hd=(0,.03)); camera_(m,p2+rot((0,1,0),y2)@V(.02,1.55,.36),rot((0,1,0),y2),.9)
    u=t-pi_; 
    if 0<u<.5: [dart(d,[p2+rot((0,1,0),y2)@V(.24,1.72,.45)+V(math.cos(a)*.10,math.sin(a)*.10,.1),p2+rot((0,1,0),y2)@V(.24,1.72,.45)+V(math.cos(a)*(.22+.5*u),math.sin(a)*(.22+.5*u),.1)],0,9,.035,(1,1,.85)) for a in np.linspace(0,5.6,8)]
    e=ss(0,D,t); return F.go(w,lerp((.8,2.1,6.0),(-.1,1.95,5.2),e),lerp((.0,1.35,.2),(-.0,1.35,.2),e),42,[(m,True),(d,False)])
def prints(F,t,T,D):
    """two photographs. Only one of them explains itself"""
    w=F.world('leaf'); m=Mesh(); d=Mesh(); a=W('Moog said')-.0; k2_=W('playing')-.25
    for j,(x,tt,yw) in enumerate(((-1.75,a,.14),(1.75,k2_,-.14))):
        k=pop(T,tt) if j else 1.
        if k<.03: continue
        q=Mesh(); bx(q,(0,0,-.05),(2.9,2.6,.06),(1.,.99,.95),.01,layer=FLAT); bx(q,(0,.14,-.01),(2.65,2.1,.03),hexc('#c9b48a') if j else hexc('#8fa0a8'),.0,layer=FLAT); c,J=cabinet('A'); g=Mesh(); cables(g,J,1.,9 if not j else 4,3,.45); c.merge(g); q.merge(c,mat((0,-.62 if not j else -.10,.05),np.diag([1,1,.25]),.86 if not j else .74))
        if j: kbd(q,mat((0,-.42,.22),rot((1,0,0),.45),.78),3); [ (bighand(q,(x_,-.44,.36),(0,.75,-.6),(0,-.6,-.8),1.45,'c',.35,'#6a4a6a',left=x_<0,arm=.55)) for x_ in(-.45,.45)]
        m.merge(q,mat((x,1.95,0),rot((0,1,0),yw),k)); 
        cyl(m,(x,3.25,.05),(x,3.25,.12),.05,.05,RD,12,layer=FLAT)
    k=pop(T,W('always')-.1); txt(d,'?',(-1.75,2.65,.75),.95,Yl,k); k=pop(T,W('making music')-.1); txt(d,'music',(1.75,3.55,.4),.52,Yl,k) if k>.03 else None
    e=ss(0,D,t); return F.go(w,lerp((-1.6,2.1,5.6),(.4,2.2,6.9),e),lerp((-1.2,1.95,0),(0,2.05,0),e),42,[(m,True),(d,False)])
# ---- line by line
LN=[[64,71,68,73,71,66,68,64],[52,52,56,56,57,57,59,52],[59,64,64,68,66,62.999,63,59],[76,75,76,80,78,76,75,76]]
@world
def world_apt(R):
    w=stage(R,'#33406f','#3a4880',(.48,.42,.50)); m=Mesh(); bx(m,(4.75,2.6,-1.85),(1.4,1.9,.08),(1.,.95,.82),.0); bx(m,(4.75,2.6,-1.80),(1.2,1.7,.04),(.05,.07,.18),.0,emis=1); ico(m,(4.95,2.95,-1.77),(.16,.16,.02),(1,.96,.8),2,emis=2); w.add(m); w.kw.update(vig=.35); return w
def wall(F,t,T,D):
    """one line of notes, then another on top of it, like bricks"""
    w=F.world('apt'); m=Mesh(); d=Mesh(); t0=d_['lines']; demo=T>t0-.05; a=W('line by line')-.35; CL=[CY,hexc('#4fe0c8'),hexc('#7ab8ff'),hexc('#b0f0ff')]; X0=-2.7; bw=.60; st=.21; one=W('ONE')-.1
    def brick(r_,i,k,hot): h=.50; y=.55+.62*r_; n=LN[r_][i]; b_=min(LN[r_]); (d if hot else m).merge(_br(k),mat((X0+bw*(i+.5)+.0,y+.018*(n-b_),0))) if False else bx(d if hot else m,(X0+bw*(i+.5),y+.016*(n-b_)+.10,0),(bw*.90*min(k,1),h*min(k,1.08),.55),np.array(CL[r_])*(1. if hot else .72),.015,emis=2 if hot else 0,layer=FLAT)
    bx(m,(X0+4*bw,.18,0),(8*bw+.5,.20,1.0),hexc('#4a3040'),.02,layer=FLAT)
    if not demo:
        for r_ in range(4):
            for i in range(8):
                tt=(one+.16*i if r_==0 else a+.55*(r_-1)+.06*i); k=pop(T,tt,.18)
                if T>t0-.55: k=k*float(1-ss(t0-.55,t0-.2,T)) if r_ else k
                if k>.05: brick(r_,i,k,False)
    else:
        for r_ in range(4):
            for i in range(8):
                tt=t0+1.78*r_+st*i; 
                if T<tt and r_>0: continue
                ps=int((T-t0)/1.78); ii=int(((T-t0)-1.78*ps)/st); hot=r_<=min(ps,3) and i==ii and T<t0+7.1; brick(r_,i,pop(T,tt,.10) if r_ else 1.,hot)
    if demo and T<t0+7.12: ps=int((T-t0)/1.78); x=X0+min((T-t0-1.78*ps)/st,8)*bw; bx(d,(x,1.75,.45),(.045,3.0,.03),Yl,.0,emis=2)
    # the calendar
    h0=W('THOUSAND')-1.6; q=Mesh(); bx(q,(0,0,0),(1.25,1.45,.08),(1,.98,.92),.01,layer=FLAT); bx(q,(0,.52,.05),(1.25,.40,.04),RD,.0,layer=FLAT); addtext(q,'1968',(0,.42,.08),.26,(1,1,.95),depth=.02); [bx(q,(-.42+.21*i,.12-.22*j,.05),(.13,.13,.01),(.78,.74,.68),.0,layer=FLAT) for i in range(5) for j in range(3)]; m.merge(q,mat((-4.35,2.75,-.6),rot((0,1,0),.25)))
    if T>h0: 
        for i in range(12):
            u=(T-h0-.13*i)/.9
            if 0<u<1: bx(m,V(-4.35-.6*u*(1+i%2),2.6-1.9*u*u+.4*u,-.45+.8*u),(1.1,1.0,.015),(1,.98,.92),.0,R=rot(tuple(norm(V(1,.4*(i%3),.6))),2.5*u+i),layer=FLAT)
    k=pop(T,W('THOUSAND')-.1); k=k if T<W('million')-.3 else 0
    if k>.03: q=Mesh(); board3(q,'1,000 hours',(0,0,0),.44,Yl); d.merge(q,mat((-.3,3.75,.0),None,k))
    k=pop(T,W('million')-.2)
    if k>.03 and T<t0-.3: q=Mesh(); board3(q,'1,000,000+ sold',(0,0,0),.44,Yl); d.merge(q,mat((-.3,3.75,.0),None,k))
    e=ss(0,D,t); return bloom(F.go(w,lerp((-2.0,2.1,6.4),(-.3,2.2,7.1),min(1,e*1.8)),lerp((-1.2,1.75,0),(-.45,1.95,0),min(1,e*1.8)),42,[(m,True),(d,False)]),.3)
def mini(m,p,s_=1.,yaw=0.,legs=None,t=0.,face=False):
    """keys and knobs in one case"""
    q=Mesh(); bx(q,(0,.10,-.05),(1.9,.20,.92),hexc('#9a5a34'),.02,layer=6); P=Mesh(); bx(P,(0,.27,0),(1.84,.56,.08),(.17,.14,.20),.01,layer=FLAT); bx(P,(0,.27,-.03),(1.92,.64,.05),hexc('#9a5a34'),.01,layer=6); [knob(P,(-.78+.195*i,.38,.045),.045,i*1.7,CRM if i%4==1 else (.40,.38,.44)) for i in range(9)]; [knob(P,(-.78+.195*i,.16,.045),.045,i*2.3,(.40,.38,.44)) for i in range(9) if i%3!=1]; [bx(P,(-.78+.195*i,.16,.045),(.05,.11,.02),RD if i%2 else CRM,.0,layer=FLAT) for i in(1,4,7)]; q.merge(P,mat((0,.18,-.30),rot((1,0,0),-.42))); kbd(q,mat((0,.235,.42),None,.80),3,body=False)
    if legs is not None:
        for j,sx in enumerate((-.5,.5)): a=legs+j*np.pi; f=V(sx+.0,-.42+.16*max(0,math.sin(a)),.05+.28*math.cos(a)); cyl(q,(sx,.02,.0),f+V(0,.05,0),.05,.045,INKP,9,layer=FLAT); ico(q,f+V(0,.03,.07),(.10,.07,.17),RD,2,layer=FLAT)
    m.merge(q,mat(p,rot((0,1,0),yaw),s_))
def shrink(F,t,T,D):
    """the cabinet gets small enough to carry, and the keys move in"""
    w=F.world('brick'); m=Mesh(); d=Mesh(); a=W('INTO')-.35; u=float(np.clip((T-a)/.35,0,1)); 
    if u<.5: v=1-ss(0,.5,u).item()*.55; c,J=cabinet('A'); g=Mesh(); cables(g,J,t,7,1,.8); c.merge(g); m.merge(c,mat((0,.62,-.3),None,1.35*v)); kbd(m,mat((0,.70,.9),None,1.25*v),3)
    else: v=.45+.55*float(back(np.clip((u-.5)/.5,0,1))); mini(m,(0,.62,.2),1.75*v,-.25)
    bx(m,(0,.30,.1),(4.4,.60,2.2),hexc('#4a3040'),.02,layer=FLAT)
    if 0<T-a-.12<.5: k1.poof(d,V(0,1.4,.6),(T-a-.12)/.5,1.3,16)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.2,2.4,6.4),(.8,2.4,5.4),e),lerp((0,1.4,0),(0,1.2,0),e),42,[(m,True),(d,False)]),.25)
@world
def world_front(R):
    w=World(R); m=Mesh(); bx(m,(0,-.05,1.5),(18,.1,9),(.60,.57,.62),.0,layer=FLAT); bx(m,(0,3.0,-1.2),(18,6.2,.2),hexc('#b85a44'),.0); [bx(m,(-8.7+.62*(i%29)+.31*((i//29)%2),.35+.27*(i//29),-1.09),(.50,.012,.01),hexc('#8f4030'),.0,layer=FLAT) for i in range(29*20)]
    bx(m,(-1.5,1.55,-1.06),(3.7,2.3,.12),hexc('#2f6f5a'),.02,layer=FLAT); bx(m,(-1.5,1.55,-1.0),(3.4,2.0,.06),hexc('#ffc65a'),.0,emis=1); bx(m,(-1.5,.30,-.9),(3.9,.18,.4),hexc('#2f6f5a'),.02,layer=FLAT); bx(m,(-1.5,.62,-.93),(3.4,.08,.12),hexc('#8a4a30'),.0,layer=6)
    k1.guitarm(m,V(-2.6,1.45,-.93),rot((0,0,1),1.45)@(np.eye(3)*1.0)); k1.trumpetm(m,V(-1.5,1.2,-.90),np.eye(3)*.9); D_=Mesh(); k1.drumm(D_,(0,0,0)); m.merge(D_,mat((-.45,.66,-.95),np.diag([1,1,.3]),.9))
    bx(m,(1.65,1.35,-1.06),(1.5,2.7,.12),hexc('#2f6f5a'),.02,layer=FLAT); bx(m,(1.65,1.30,-1.0),(1.24,2.5,.06),(.16,.10,.16),.0,layer=FLAT); bx(m,(0,3.35,-.98),(5.6,.85,.16),hexc('#2f6f5a'),.03,layer=FLAT); bx(m,(0,3.35,-.89),(5.35,.62,.04),(1,.96,.86),.02,layer=FLAT); addtext(m,'MUSIC STORE',(0,3.18,-.86),.42,hexc('#d8402f'),depth=.04)
    w.add(m,sunmask=False); w.light=dict(L=(-.40,.70,.72),center=(0,1.5,0),size=9); w.kw={**DAY,'ambLo':(.40,.40,.58),'ambHi':(.58,.58,.72),'sunC':(1.15,1.05,.88),'ds':5.5,'vig':.25}; return w
def walkin(F,t,T,D):
    """it walks into a shop"""
    w=F.world('front'); m=Mesh(); d=Mesh(); u=float(np.clip(t/(D-.25),0,1)); x=lerp((-4.2,.50,1.4),(1.65,.50,-.2),u); x[0]=lerp(-4.2,1.65,min(1,u*1.25)); x[2]=lerp(1.5,-.75,float(ss(.62,1.,u))); yw=lerp(1.25,math.pi,float(ss(.6,.85,u))); mini(m,x+V(0,.05*abs(math.sin(t*9)),0),.92,yw+.0,legs=t*9); op=float(ss(.45,.65,u)); q=Mesh(); bx(q,(.62,0,0),(1.24,2.5,.07),hexc('#e0a838'),.01,layer=FLAT); bx(q,(.62,.35,.04),(.85,1.3,.03),(.72,.88,.95),.0,layer=FLAT); ico(q,(1.10,-.15,.08),.05,BRS,2,layer=FLAT); m.merge(q,mat((1.03,1.30,-.94),rot((0,1,0),-1.75*op)))
    e=ss(0,D,t); return F.go(w,lerp((-1.2,1.9,6.8),(.9,1.7,5.6),e),lerp((-.6,1.6,0),(.7,1.5,-.3),e),42,[(m,True),(d,False)])
def env2(m,c,R_,s_=1.,op=0.,col='#f4e6d0'):
    q=Mesh(); bx(q,(0,0,0),(1.0,.62,.05),hexc(col),.01,layer=FLAT); [q.add(*tube([(-.5,sy,.035),(0,-.02*np.sign(sy),.035),(.5,sy,.035)],.012,4)[:2],col=hexc('#a8855a'),layer=FLAT) for sy in((.31,) if op<.5 else ())]; ico(q,(0,-.03,.04),(.07,.07,.025),RD,2,layer=FLAT) if op<.5 else None; m.merge(q,mat(c,R_,s_))
def midi(F,t,T,D):
    """two machines, one cable, one tiny letter"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); ag=W('agree')-.2; md=W('MIDI')-.1; pl=W('play a note')-.0; sn=W('sends')-.15
    for x,c1,yw in((-2.55,'#3a3444',.22),(2.55,'#d8d4c8',-.22)):
        q=Mesh(); bx(q,(0,.16,0),(2.3,.32,1.0),hexc(c1),.02,layer=FLAT); [bx(q,(sx*1.17,.17,0),(.06,.36,1.04),hexc('#9a5a34'),.0,layer=6) for sx in(-1,1)]; [knob(q,(0,0,0),.0001,0) for _ in ()]; pr={0:1.} if x<0 and pl<T<pl+.9 or x>0 and T>sn+1.0 and T<sn+2. else {}; kbd(q,mat((0,.345,.45),None,.95),3,{12:1.} if pr else {},body=False); [bx(q,(-.95+.17*i,.335,-.25),(.11,.04,.14),(hexc('#4a9fd0') if x<0 else hexc('#d8733f')) if i%3 else CRM,.0,layer=FLAT) for i in range(9)]; bx(q,(.85,.335,-.25),(.40,.04,.20),(.55,.95,.55),.0,emis=1); bx(m,(x,.42,0),(2.2,.84,.9),hexc('#4a3a4a'),.02,layer=FLAT); m.merge(q,mat((x,.84,0),rot((0,1,0),yw)))
    k=float(ss(ag,ag+.6,T)); P=curve([(-2.1,1.30,-.35),(-1.5,1.75,-.45),(0,1.45,-.5),(1.5,1.75,-.45),(2.1,1.30,-.35)],20); L=max(2,int(len(P)*k)); 
    if k>.03: Pt,F_,N=tube(P[:L],.045,8); m.add(Pt,F_,N,col=INKP,layer=FLAT)
    txt(d,'MIDI',(0,3.55,-.3),.80,Yl,pop(T,md)); txt(d,'1983',(0,2.95,-.3),.34,LG,pop(T,W('1983')-.05))
    if T>sn:
        u=float(np.clip((T-sn)/1.1,0,1)); p=P[int(u*(len(P)-1))]+V(0,.36,.25); env2(m,p,rot((0,1,0),.0)@rot((0,0,1),.12*math.sin(t*9)*(u<1)),.62)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.0,2.9,6.6),(.4,2.9,6.2),e),lerp((0,1.75,0),(0,1.85,0),e),42,[(m,True),(d,False)]),.25)
def letter(F,t,T,D):
    """open it up: key 60, down"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); a=t; u=float(back(np.clip((t-.05)/.35,0,1))); env2(m,(0,1.25,.0),None,3.0,1.); q=Mesh(); bx(q,(0,0,0),(2.5,1.5,.03),(1,1,.97),.0,layer=FLAT); k=pop(T,W('number')-.1); txt(q,'KEY 60',(0,.30,.04),.48,INKP,max(k,.0),emis=0); k=pop(T,W('went down')-.1); txt(q,'DOWN',(0,-.28,.04),.48,RD,k,emis=0); m.merge(q,mat((0,1.25+1.45*u,-.09)))
    bx(m,(0,1.0,.05),(3.02,1.42,.06),hexc('#ead8b8'),.01,layer=FLAT); m.add(*tube([(-1.5,1.7,.10),(0,.95,.12),(1.5,1.7,.10)],.03,5)[:2],col=hexc('#a8855a'),layer=FLAT)
    e=ss(0,D,t); return F.go(w,lerp((-.8,2.1,6.2),(.3,2.2,5.6),e),lerp((0,2.0,0),(0,2.05,0),e),42,[(m,True),(d,False)])
def laptop(F,t,T,D):
    """a piano, standing on its side, on every laptop since"""
    w=F.world('mustard'); m=Mesh(); d=Mesh(); bx(m,(0,.30,.3),(5.6,.60,2.6),hexc('#7a4a3a'),.02,layer=FLAT); bx(m,(0,.65,.75),(3.6,.09,1.6),(.70,.72,.78),.03,layer=FLAT); [bx(m,(-1.45+.29*i,.70,.45+.24*j),(.24,.03,.19),(.22,.20,.27),.0,layer=FLAT) for i in range(11) for j in range(3)]; bx(m,(0,.70,1.30),(1.1,.02,.36),(.60,.62,.68),.0,layer=FLAT)
    S=Mesh(); bx(S,(0,1.12,-.04),(3.6,2.3,.08),(.70,.72,.78),.03,layer=FLAT); bx(S,(0,1.14,.01),(3.38,2.06,.02),(.09,.10,.18),.0,emis=1); n=13; h=2.0/n; B_={1,3,6,8,10}
    for i in range(n): y=.14+h*(i+.5); b_=i%12 in B_; bx(S,(-1.42,y,.03),(.50,h*.94,.03),(1,.98,.93),.0,layer=FLAT,emis=1); (bx(S,(-1.52,y,.05),(.30,h*.86,.03),(.10,.08,.12),.0,layer=FLAT) if b_ else None); bx(S,(.25,y,.022),(2.8,.010,.01),(.24,.26,.38),.0,emis=1)
    for j in range(8): 
        k=pop(T,W('That\'s STILL' if False else "That's")-.05+.17*j); n_=TUNE[j]-64+4 if TUNE[j]-64+4<13 else 12; bx(S,(-1.0+.33*j+.16*1.0,.14+h*(min(n_-2 if n_>12 else n_,12)+.5),.04),(.30*min(k,1.05),h*.80,.03),CY,.0,emis=2) if k>.05 else None
    ph=(t*.55)%1; bx(S,(-1.12+2.7*ph,1.14,.06),(.02,2.0,.02),Yl,.0,emis=2); d.merge(S,mat((0,.70,-.02),rot((1,0,0),-.16)))
    e=ss(0,D,t); return F.go(w,lerp((-1.4,2.3,5.8),(.5,2.2,5.2),e),lerp((0,1.6,0),(0,1.65,0),e),42,[(m,True),(d,False)])
SH=[(0,ballroom),(W('And the keyboard')-.14,photo),(W('Moog said')-.14,prints),(W('Then in')-.14,wall),(W('Two years')-.14,shrink),(W('and you can')-.12,walkin),(W('And in 1983')-.14,midi),(W('basically')-.10,letter),(W("That's")-.14,laptop)]
LAB=[(W('Wendy')-.05,W('Wendy')+2.8,'Wendy Carlos','Switched-On Bach, 1968'),(W('Two years')+.4,W('Two years')+2.6,'1970','the Minimoog')]
REEL=R4(8,SH,LAB)
