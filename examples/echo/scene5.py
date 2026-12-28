from kit import *
from timeline import S as TL
from scene2 import clapk,CLAP
import worlds as wl
s=TL[5]; W=s.w; G=s.g
SAB=dict(fit='suit',col='#3f4a6e',col2='#2a3048',hair='short',haircol='#3a2620',skin='d',shoe='#2a1a20')
STU=[dict(fit='suit',col='#7a4a3a',col2='#4a3a50',hair='short',haircol='#7a3f2c',skin='d',tie='#2f8f8a'),dict(fit='shirt',col='#f4ead8',col2='#5d3230',hair='short',haircol='#241818',skin='c'),dict(fit='suit',col='#4f6a5a',col2='#3a3246',hair='bald',haircol='#7a3f2c',skin='a',glasses=True,tie='#d8402f')]
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
ROWS=[(-1.35,.12),(-2.55,.42),(-3.75,.72)]; SX=[-3.6+1.2*i for i in range(7)]
SEATS=[(x,y+.50,z) for z,y in ROWS for x in SX]
EARS=dict(wr=((-.17,1.60,.02),(.17,1.60,.02)),hands=(((.25,.9,.05),(1,0,0)),((-.25,.9,.05),(-1,0,0))),curl=.2,elb=((-1,-.1,.3),(1,-.1,.3)))
def sitp(p,**k): return H((p[0],p[1]-.50,p[2]-.05),0,**{**dict(hip=(0,.60,-.02),chest=(0,.98,.02),headp=(0,1.305,.05),feet=((-.11,0,.40),(.11,0,.40)),sit=1,wr=((-.14,.72,.34),(.14,.72,.34)),hands=(((.2,-.1,1),(0,-1,0)),((-.2,-.1,1),(0,-1,0)))),**k})
EARS2=dict(wr=((-.155,1.27,.05),(.155,1.27,.05)),hands=(((.25,.9,.05),(1,0,0)),((-.25,.9,.05),(-1,0,0))),curl=.2,elb=((-1,-.2,.3),(1,-.2,.3)))
@world
def world_lect(R):
    w=wl.world_cush(R); w.cush=w.c; m=Mesh(); 
    for z,y in ROWS:
        bx(m,(0,y/2-.03,z-.05),(9.6,y+.06,1.2),hexc('#b8764e'),.01,layer=106) if y>.2 else None
        bx(m,(0,y+.44,z),(9.2,.08,.52),hexc('#8a4a30'),.02); bx(m,(0,y+.80,z-.30),(9.2,.62,.07),hexc('#a85f3e'),.02); bx(m,(0,y+1.13,z-.30),(9.3,.08,.11),hexc('#5d3230'),.02)
        for x in (-4.5,-1.5,1.5,4.5): bx(m,(x,y+.22,z),(.08,.44,.48),hexc('#5d3230'),.01)
    w.add(m); w.c=w.c; [setattr(o,'vis',False) for o in w.c]; cols=[hexc(h) for h in('#d8402f','#2f8f8a','#ffb52e','#7a5cc8','#e8697d','#3f7fd0')]; w.day=dict(w.kw); w.sun=dict(w.light); w.cm=[]
    for c in cols:
        q=Mesh(); bx(q,(0,0,0),(.86,.20,.50),c,.07,layer=2); ico(q,(0,.10,0),.030,np.array(c)*.6,1); [ico(q,(sx*.41,0,sz*.23),.045,hexc('#ffe9b8'),1) for sx in(-1,1) for sz in(-1,1)]; w.cm.append(q)
    return w
NIGHT5=dict(ambLo=(.09,.10,.24),ambHi=(.17,.20,.38),TC=(1.25,.95,.58),sunC=(.26,.33,.62),bgA=(.04,.05,.14),bgB=(.04,.05,.14),vig=.34)
def lect(F,night=False):
    w=F.world('lect'); w.kw={**w.day,**(NIGHT5 if night else {})}; return w
LO,HI=V(-5.6,.1,-3.6),V(5.6,5.2,3.2)
def swarm5(w,n=90): 
    if not hasattr(w,'pw'): w.pw=raysbox(LO,HI,V(-.4,1.7,1.4),n,10,2)
    return w.pw
def students(d,q,ears,skip=()):
    for i,k in enumerate((8,11,5,16,2)):
        if i in skip: continue
        p=SEATS[k]; wob=float(np.round(.10*math.sin(q*2+i),2)); d.merge(sitp(p,**STU[i%3],**(EARS2 if ears else {}),hd=(wob,.05 if ears else -.05),wide=.9 if ears else .4,mouth=.35 if ears else 0.,look=float(np.round(.7*math.sin(q*1.7+i*2)))))
def loud(F,t,T,D):
    w=lect(F); d=Mesh(); m=Mesh(); q=two(t); students(m,q,t>.8); rays(d,swarm5(w),(t+.1)*9,1.3,.050,CY,120,jit=3); e=lerp((2.6,2.2,6.6),(1.4,2.0,5.4),t/D); return F.go(w,e,(-.3,1.55,-1.5),52,[(m,True),(d,False)],ds=7.)
def ears(F,t,T,D):
    w=lect(F); d=Mesh(); m=Mesh(); q=two(t)
    for i,k in enumerate((8,9)): p=SEATS[k]; m.merge(sitp(p,**STU[(i+2)%3],**EARS2,hd=(float(np.round(.10*math.sin(q*2.3+i),2)),.05),wide=1.,mouth=.55,blink=float(np.round(max(0,1-abs((q+i*.4)%1.6-.8)/.12),1)),look=float(np.round(.8*math.sin(q*2+i)))))
    rays(d,swarm5(w),12+(t+.3)*8,1.1,.040,CY,150,jit=3); x=(SEATS[8][0]+SEATS[9][0])/2; e=lerp((x+.5,1.75,.35),(x+.1,1.72,-.0),t/D); return F.go(w,e,(x,1.62,-2.5),44,[(m,True),(d,False)],ds=4.)
def handed(F,t,T,D):
    """a man from behind takes in the room"""
    w=lect(F); d=Mesh(); q=two(t); m=H((.9,.02,1.75),math.pi+.12,**SAB,wr=((-.17,1.02,-.20),(.17,1.02,-.20)) if False else ((-.30,.88,.06),(.13,1.50,.20)),hands=(None,((0,.9,.4),(-.3,0,-1))),curl=(.3,.8),hd=(float(np.round(.25*math.sin(q*1.0),2)),-.10)); rays(d,swarm5(w),22+t*7,.9,.035,CY,100,jit=3); e=lerp((1.9,1.9,4.7),(1.5,1.85,4.0),t/D); return F.go(w,e,lerp((-.2,1.7,-1.5),(-.1,1.75,-1.5),t/D),48,[(m,True),(d,False)])
def watch(d,c,r,frac,R_=None): 
    clockface(d,c,r,frac,R_,12,rim='#c9a24a'); R_=np.eye(3) if R_ is None else R_; cyl(d,V(*c)+R_@V(0,r*1.08,-.02*r),V(*c)+R_@V(0,r*1.34,-.02*r),.13*r,.16*r,hexc('#c9a24a'),14,layer=FLAT); ring(d,V(*c)+R_@V(0,r*1.45,0),.17*r,.035*r,R_@V(0,0,1),hexc('#c9a24a'),20)
def tonewave(d,c,t,k=1.,n=5): 
    for i in range(n): u=((t*1.1+i/n)%1); ring(d,V(*c)+V(0,.12+u*1.3,0),.12+u*.75,.020*(1-u)*k+.004,(0,1,0),np.array(CY)*(1-.45*u),36)
def pipe(F,t,T,D):
    w=lect(F,True); d=Mesh(); q=two(t); k=.5+.5*math.sin(t*3.2)>.35; m=H((-1.55,.02,1.75),math.pi+.75,**SAB,wr=((-.30,1.10,.30),(.22,1.16,.40)),hands=(((-.6,.1,.8),(0,-1,0)),((-.2,.4,1),(-.8,.3,0))),curl=(.3,.85),hd=(-.1,.05)); watch(d,(-1.86,1.36,1.38),.085,t*.12,rot((0,1,0),.6)); 
    if k: tonewave(d,(-2.75,2.95,.92),t)
    e=lerp((.2,1.7,3.7),(-.5,1.75,3.2),t/D); return F.go(w,e,lerp((-2.0,1.55,1.1),(-2.1,1.65,1.1),t/D),44,[(m,True),(d,False)],TP=(-1.1,2.6,2.7),TR=5.4,ds=5.)
def midnight(F,t,T,D):
    """a streetcar's light slides past the windows and he freezes"""
    w=lect(F,True); d=Mesh(); T0=T-t; q=two(t); k=W('streetcar')-T0-.55; sw=np.clip((t-k)/2.4,0,1); fr=t>k; clockface(d,(-.05,3.9,-4.15),.62,.5/12+t*.004,None,12); P,Fc=loft([V(-.05,3.9,-4.05),V(-.05,3.9,-4.05)+V(math.sin(.26),math.cos(.26),0)*.30],[.03,.012],[.01,.01],(1,0,0),6); d.add(P,Fc,col=(.16,.1,.14),layer=FLAT)
    st=q if not fr else 0; m=H((-.9 if fr else -1.5+.6*min(t/max(k,.1),1),.02,.7),math.pi/2 if not fr else 2.6,**SAB,wr=((-.30,1.06,.30),(.30,1.06,.28)) if not fr else ((-.42,1.20,.18),(.42,1.20,.18)),hd=(0,0) if not fr else (.35,-.12),feet=((-.10,.0,round(.22*math.sin(st*6),2)),(.10,.0,round(-.22*math.sin(st*6),2))) if not fr else ((-.13,0,0),(.13,0,0)))
    x=lerp(-5.5,5.5,sw).item(); l=(1.45,1.25,.75) if 0<sw<1 else (1.25,.95,.58); TP=(x,2.6,-1.2) if 0<sw<1 else (1.6,2.6,2.4)
    if 0<sw<1: [ico(d,(x+o,3.0,-4.55-.05*abs(x)),.18,(1.,.95,.70),2,emis=2) for o in (-.3,.3)]
    e=lerp((1.2,1.9,5.2),(.9,1.95,4.6),t/D); return F.go(w,e,(-.3,1.95,-1.5),50,[(m,True),(d,True)],TP=TP,TR=6.8 if 0<sw<1 else 4.6,TC=l)
def cushions(w,d,T,t0,n1=21,rate=.10,second=None):
    """one cushion per seat, dropping in from t0; second layer from `second`"""
    r=np.random.default_rng(5)
    for L,ts in ((0,t0),(1,second)):
        if ts is None: continue
        for i in range(21):
            k=(i*8)%21; ta=ts+i*rate*(.5 if L else 1); u=(T-ta)/.42
            if u<=0: continue
            x,y,z=SEATS[k]; y=y+.08+.19*L; fly=(1-min(u,1)); p=V(x+fly*(5.5-x)*.9,y+4*fly*min(u,1)+.9*fly,z+fly*4.2); sq=1-.35*math.exp(-max(u-1,0)*6)*(u>=1); d.merge(w.cm[(k+L*2)%6],mat(p,rot((0,1,0),fly*5+.10*math.sin(k*3))@np.diag([1+.1*(1-sq),sq,1+.1*(1-sq)])))
def borrow(F,t,T,D):
    w=lect(F,True); d=Mesh(); m=Mesh(); q=two(t); fl_=Mesh(); T0=T-t; r=np.random.default_rng(3)
    m.merge(H((2.35,.02,.3),-.9,**SAB,wr=((-.18,1.12,.36),(.18,1.12,.36)),hands=(((.3,0,1),(1,0,0)),((-.3,0,1),(-1,0,0))),hd=(0,0)))
    for i in range(3): m.merge(w.cm[i],mat((2.35-.33,1.12+.21*i,.3+.26),rot((0,1,0),-.9)))
    for i in range(16): u=((t*.55+i*.0625*1.7)%1.3); p=lerp((6.5,2.4+.8*math.sin(i*2.1),2.6),(-4.4,1.6+1.4*math.sin(i*1.3),-2.2+.4*math.sin(i)),min(u,1)); p[1]+=1.2*math.sin(math.pi*min(u,1)); fl_.merge(w.cm[i%6],mat(p,rot((0,1,.3),u*7+i)))
    e=lerp((-1.6,1.9,4.9),(-1.0,2.0,4.4),t/D); return F.go(w,e,(.9,1.65,-1),50,[(m,True),(fl_,True)],TP=(1.2,3.3,2.6),TR=8.,ds=6.)
BAR=[('5.6 s','#ff6a4a',5.6,'With no cushions'),('2.0 s','#ffb52e',2.0,'with one on'),('1.1 s','#5fe0a0',1.1,'with even more')]
def bars(d,T,x0=1.35,y0=3.05,z=-2.9,s_=.62):
    """how long the sound lasts, to scale"""
    for i,(tx,c,v,ph) in enumerate(BAR):
        ta=W(ph)+(.55 if i==0 else .75 if i==1 else .85); k=np.clip((T-ta)/.5,0,1)
        if k<=0: continue
        y=y0+1.15-.62*i; X=v*s_*eo(k); bx(d,(-2.75+X/2,y,z),(X,.42,.22),hexc(c),.03,layer=FLAT); addtext(d,tx,(-2.75+X+.12,y-.14,z-.05),.40,(1,1,1),depth=.08,center=False)
def count3(F,t,T,D):
    w=lect(F,True); d=Mesh(); st=Mesh(); cushions(w,d,T,W('With one on')+.05,second=W('with even more')+.05); bx(st,(-.6,3.6,-3.15),(6.0,2.35,.10),(.20,.14,.24),.04,layer=FLAT); bx(st,(-.6,3.6,-3.2),(6.25,2.6,.10),hexc('#8a4a34'),.04,layer=FLAT); bars(st,T)
    e=lerp((.5,2.7,5.2),(-.1,2.75,4.7),t/D); return F.go(w,e,(-.35,2.15,-2),50,[(d,True),(st,True)],TP=(.6,4.0,2.6),TR=9.5,ds=6.)
def tones(F,t,T,D):
    """a tone, cut off three times; the watch runs until each one has died away"""
    g=s.gaps[0]; w=lect(F,True); d=Mesh(); st=Mesh(); on=.6; A_=[(g['t0']+g['a'],5.6,0),(g['t0']+g['b'],2.0,1),(g['t0']+g['c'],1.1,2)]; cur=[a for a in A_ if T>=a[0]-.12] or [A_[0]]; t0,rt,lv=cur[-1]; u=T-t0
    if lv>=1: cushions(w,d,T,-99 if lv==2 or u>.5 else t0-2.4,second=(-99 if lv==2 else None))
    if 0<u<on: tonewave(st,(-2.75,2.95,.92),u*1.3)
    if u>0: rays(st,swarm5(w),u*8,1.3,.05,CY,(on+rt*.72)*8,jit=1.5)
    el=np.clip(u-on,0,rt); c=(1.35,2.05,2.2); watch(st,c,.80,el/6.,rot((0,1,0),.12)); addtext(st,'%.1f s'%el,(1.38,.52,2.25),.46,[hexc(b_[1]) for b_ in BAR][lv],depth=.07)
    m=H((-1.75,.02,2.0),math.pi+.55,**SAB,wr=((-.30,1.10,.30),(.22,1.16,.40)),hands=(((-.6,.1,.8),(0,-1,0)),((-.2,.4,1),(-.8,.3,0))),curl=(.3,.85),hd=(.35,-.08)); e=lerp((-.1,2.1,6.4),(-.05,2.05,6.1),t/D); return F.go(w,e,(-.45,1.85,-.5),48,[(d,True),(m,True),(st,True)],TP=(.2,3.8,3.6),TR=9.,ds=6.)
@world
def world_stage5(R):
    """a plain stage for the equation: warm boards, teal curtain"""
    w=World(R); m=Mesh(); m.add([(-12,0,-4),(12,0,-4),(12,0,8),(-12,0,8)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-12,-4),(12,-4),(12,8),(-12,8)])*.2,col=(.95,.76,.60),layer=106); P,F,U=grid(lambda u,v:(-12+24*u,9*v,-3.4+.32*np.sin(u*24*2.1)+.12*np.sin(u*61)),260,1); m.add(P,F,col=hexc('#1f7f86'),angle=80,layer=FLAT); bx(m,(0,.10,-3.0),(24,.12,.12),hexc('#ffc93c'),.02,layer=FLAT)
    w.add(m); w.kw={**DAY,'ambLo':(.38,.36,.58),'ambHi':(.58,.54,.68),'sunC':(1.18,1.06,.86),'bgA':hexc('#1f7f86'),'bgB':hexc('#1f7f86'),'ds':7.,'TR':0.}; w.light=dict(L=(-.35,.85,.65),center=(0,2,0),size=26); return w
def glassbox(d,c,sz,col=hexc('#8fd8ee')):
    a=V(*sz)/2
    for i in (-1,1):
        for j in (-1,1): 
            for ax in range(3): o=[0,0,0]; k=[q for q in range(3) if q!=ax]; o[k[0]]=i*a[k[0]]; o[k[1]]=j*a[k[1]]; L=[.07]*3; L[ax]=sz[ax]+.07; bx(d,V(*c)+V(*o),L,col,.01,layer=FLAT)
def pile(d,w5,c,n,s_=1.):
    for i in range(n): L=i//3; d.merge(w5.cm[i%6],mat(V(*c)+V((i%3-1)*.62*(1-.12*L),.10+.20*L,.10*math.sin(i*2)),rot((0,1,0),.2*math.sin(i*3)),s_*.82))
def equation(F,t,T,D):
    w=F.world('stage5'); w5=F.world('lect'); d=Mesh(); T0=T-t; q=two(t); tt,tv,ta=W('T is how'),W('V is the size'),W('A is how'); a0=W('ONE equation')-.1
    X=eq(d,[('T',hexc('#ff8a4a'),a0),('=',Wt,a0+.12),('0.161',Wt,a0+.24),('×',Wt,a0+.36),('V',hexc('#5fd0f0'),a0+.48),('÷',Wt,a0+.60),('A',hexc('#ffd63d'),a0+.72)],1.25,(0,3.35,-.8),T); 
    if T>tt: clockface(d,(X[0],1.35,.2),.85*back((T-tt)/.35),t*.16,None,12)
    if T>tv: k=back((T-tv)/.35); glassbox(d,(X[4],.95*k+.05,.1),(1.9*k,1.8*k,1.5*k)); d.merge(sitless(.85*k),mat((X[4]-.3,.05,.1),rot((0,1,0),.3)))
    if T>ta: pile(d,w5,(X[6]+.25,.0,.4),max(1,min(9,int((T-ta)*9))),.95)
    e=lerp((-1.0,2.5,9.6),(.2,2.4,9.0),t/D); return F.go(w,e,lerp((-.4,2.2,0),(.1,2.15,0),t/D),44,[(d,True)])
def sitless(sc): m=Mesh(); m.merge(H((0,0,0),0,sc,**STU[0],res=.02,smile=.8)); return m
def doubles(F,t,T,D):
    """double the room, then double the cushions; one clap each time. T follows the equation exactly"""
    g=s.gaps[1]; w=F.world('stage5'); w5=F.world('lect'); d=Mesh(); st=Mesh(); a,b_,c=[g['t0']+g[k] for k in 'abc']; kv=1+ss(b_-.75,b_-.15,T); ka=1+ss(c-.75,c-.15,T); T60=1.5*kv/ka; bw=2.6*kv; bc=(-1.55+.65*(kv-1),1.45,0); glassbox(d,bc,(bw,2.7,2.2)); n=int(round(4*ka)); 
    for i in range(n): d.merge(w5.cm[i%6],mat((bc[0]-bw/2+.55+.62*(i%4),.16+.21*(i//4),-.35),rot((0,1,0),.1*math.sin(i*3)),.72))
    cl=[x for x in (a,b_,c) if T>=x-.2] or [a]; c0=cl[-1]; k=clapk(T,c0); m=H((bc[0]+bw/2-.60,.03,.45),-.35,**dict(STU[1]),**CLAP(float(np.round(k*3)/3)),smile=.8,wide=.4); lo,hi=V(bc[0]-bw/2+.1,.15,-1.0),V(bc[0]+bw/2-.1,2.7,1.0); o=V(bc[0]+bw/2-.75,1.42,.75); u=T-c0
    if u>0: rays(st,raysbox(lo,hi,o,46,14,int(c0*10)%97),u*6,.6,.026,CY,T60*6*.85,jit=1.); burst(st,o,u/.3,.32,9)
    x=4.6; clockface(d,(x,2.55,-.2),1.15,(np.clip(u,0,T60) if u>0 else 0)/4.,None,12); addtext(d,'%.1f s'%T60,(x,.75,-.1),.62,hexc('#ff8a4a'),depth=.10)
    if T>b_-.8: addtext(st,'room ×2',(bc[0],3.15,.2),.80*back((T-b_+.8)/.3),hexc('#5fd0f0') ,depth=.08)
    if T>c-.8: addtext(st,'cushions ×2',(bc[0],4.05,.2),.80*back((T-c+.8)/.3),Yl,depth=.08)
    e=lerp((.9,2.4,9.2),(1.1,2.3,8.7),t/D); return F.go(w,e,(1.0,2.1,0),44,[(d,True),(m,True),(st,False)])
def recap(F,t,T,D):
    """the two doublings again as pure proportion"""
    w=F.world('stage5'); w5=F.world('lect'); d=Mesh(); T0=T-t; ta=W('and if you double')-T0+.15; k2=ss(.9,1.4,t); k3=ss(ta+.8,ta+1.3,t); first=t<ta; 
    if first: glassbox(d,(-2.6+.0,1.2,0),(1.9*(1+k2),2.1,1.8)); fr=.25*(1+k2); lab=('2 × V',hexc('#5fd0f0')) if k2>.5 else ('V',hexc('#5fd0f0')); tl='2 × T' if k2>.5 else 'T'
    else: pile(d,w5,(-2.6,0,.3),int(round(6*(1+k3))),1.15); fr=.5/(1+k3); lab=('2 × A',Yl) if k3>.5 else ('A',Yl); tl='T ÷ 2' if k3>.5 else 'T'
    addtext(d,lab[0],(-2.6,3.0,.2),.85,lab[1],depth=.13); clockface(d,(2.9,1.55,0),1.35,fr,None,12); addtext(d,tl,(2.9,3.2,.2),.85,hexc('#ff8a4a'),depth=.13); bx(d,(.35,1.55,0),(.9,.16,.16),(1,1,1),.02,layer=FLAT); P,Fc=loft([(.75,1.55,0),(1.25,1.55,0)],[.30,.005],[.12,.005],(0,1,0),12); d.add(P,Fc,col=(1,1,1),layer=FLAT)
    e=lerp((-.5,2.3,9.0),(.4,2.2,8.6),t/D); return F.go(w,e,(.1,1.95,0),44,[(d,True)])
def blueprint(F,t,T,D):
    """a hall drawn before it exists"""
    w=World(F.R); w.kw=dict(DAY,bgA=hexc('#1b3f7a'),bgB=hexc('#2a5aa8'),ds=6.,vig=.2); w.light=dict(L=(0,1,.3)); d=Mesh(); u=ss(0,D*.72,t); wh=(.95,.98,1.); n=0
    segs=[]; A_=np.linspace(-1.15,1.15,9)
    arc=lambda r,y:[V(r*math.sin(a),y,-r*math.cos(a)+1) for a in A_]
    for r,y in ((2.4,.25),(3.3,.55),(4.2,.9),(5.1,1.3),(5.1,4.6)): p=arc(r,y); segs+=list(zip(p[:-1],p[1:]))
    segs+=[(p,q) for p,q in zip(arc(5.1,1.3),arc(5.1,4.6))]; segs+=[(p,V(0,5.6,1)) for p in arc(5.1,4.6)[::2]]; b_=[V(-2,0,2.2),V(2,0,2.2),V(2,0,3.6),V(-2,0,3.6)]; segs+=list(zip(b_,b_[1:]+b_[:1]))
    for i,(p,q) in enumerate(segs):
        k=np.clip(u*len(segs)-i,0,1); 
        if k>0: P,Fc,N=tube([p,p+(q-p)*k],.042,5); d.add(P,Fc,N,col=wh,emis=2)
    for x in np.arange(-14,14.1,1.0): P,Fc,N=tube([(x,-.05,-12),(x,-.05,8)],.010,4); d.add(P,Fc,N,col=(.35,.55,.85),emis=2)
    for z in np.arange(-12,8.1,1.0): P,Fc,N=tube([(-14,-.05,z),(14,-.05,z)],.010,4); d.add(P,Fc,N,col=(.35,.55,.85),emis=2)
    if u>.98 or t>D*.72: k=back((t-D*.72)/.35); addtext(d,'T = 2.0 s',(0,2.35,2.4),.80*max(k,.02),Yl,depth=.10)
    a=-.5+.75*t/D; return F.go(w,(10.5*math.sin(a),6.2,10.5*math.cos(a)),(0,1.9,.2),44,[(d,False)],sun=False)
def coat(F,t,T,D):
    """close on the wool: sound goes in and does not come out"""
    w=F.world('stage5'); d=Mesh(); st=Mesh(); u=t/D; C1=np.array(hexc('#6476a8')); r=np.random.default_rng(3)
    if t<D*.42:
        m=H((0,.02,0),math.pi+.25,**SAB,hd=(float(np.round(.5*ss(.6,1.0,t),1)),0),wr=((-.34,.90,.05),(.34,.90,.05)))
        for i in range(34): a=i*2.399; tgt=V(.14*math.cos(a),1.15+.30*math.sin(i*1.7),.10*abs(math.sin(a))+.05); g=norm(V(math.cos(a)*1.2,.5*math.sin(i*2.1),.9)); ph=((t*.9+i*.31)%1); L=2.6; dart(st,[tgt+g*L,tgt],ph*L-.5,ph*L,.030)
        e=lerp((.9,1.6,3.2),(.4,1.45,2.3),eo(t/(D*.42))); return F.go(w,e,(0,1.22,0),40,[(m,True),(st,False)],ds=4.)
    t=t-D*.42; D=D*.58
    P,Fc,U=grid(lambda a,b_:(-4+8*a,-.5+5*b_,.30*np.sin(a*11)+.12*np.sin(b_*9+a*4)),70,40); d.add(P,Fc,col=C1,layer=2,uv=U*4,angle=70)
    for k in range(3): bx(d,(-.15,.7+1.25*k,.50+.1*math.sin(k)),(.02,.02,.02),C1); ico(d,(-.15,.75+1.25*k,.52),(.20,.20,.07),hexc('#2a1a20'),3,layer=FLAT,gloss=.8); [ico(d,(-.15+ox,.75+1.25*k+oy,.59),.028,(.7,.6,.5),1,layer=FLAT) for ox in(-.05,.05) for oy in(-.05,.05)]
    for i in range(320): x,y=r.uniform(-3.8,3.8),r.uniform(-.3,4.3); z=.30*math.sin((x+4)/8*11)+.12*math.sin((y+.5)/5*9+(x+4)/8*4); g=V(r.normal()*.5,r.normal()*.5,1)*.16; P,F_,N=tube([(x,y,z-.02),V(x,y,z)+g*.6,V(x,y,z)+g+V(.05,-.05,0)],[.030,.024,.004],5); d.add(P,F_,N,col=C1*r.uniform(.8,1.35),layer=FLAT)
    for i in range(26):
        x,y=r.uniform(-3,3),r.uniform(.1,4); ph=(t*.75+i*.137)%1.25; z=.25*math.sin((x+4)/8*11); a=V(x+r.uniform(-1.5,1.5),y+r.uniform(-1,1),4.4); b2=V(x,y,z+.05); L=np.linalg.norm(b2-a)
        if ph<.62: dart(st,[a,b2],ph/.62*L-.8,ph/.62*L,.05)
        else: q=(ph-.62)/.63; ico(st,(x,y,z+.02),(.30*eo(q),.30*eo(q),.05),np.array(CY)*(1-q)+C1*1.1*q,2,layer=FLAT)
    e=lerp((-1.3,2.2,4.6),(.3,1.9,3.7),u); return F.go(w,e,lerp((-.4,2.0,0),(-.1,1.8,0),u),46,[(d,True),(st,False)],ds=4.)
def void(F,t,T,D):
    """three thousand measurements, stamped"""
    w=lect(F,True); d=Mesh(); T0=T-t; r=np.random.default_rng(6); k=W('three thousand')-T0+.35 if 'three thousand' in ' '.join(s.key) else 1.6; bx(d,(0,.86,2.2),(3.2,.10,1.5),hexc('#8a4a30'),.02); [bx(d,(x,.43,z),(.12,.86,.12),hexc('#5d3230'),.01) for x in(-1.45,1.45) for z in(1.6,2.8)]
    n=int(20+26*ss(0,k,t)); 
    for i in range(n): bx(d,(-.1+r.normal()*.03,.92+.014*i,2.2+r.normal()*.03),(.82,.012,1.02),np.array((1.,.97,.88))*r.uniform(.93,1.),.0,R=rot((0,1,0),r.normal()*.08),layer=FLAT)
    top=.92+.014*n; bx(d,(-.1,top+.004,2.2),(.80,.010,1.0),(1.,.98,.90),.0,layer=FLAT); [bx(d,(-.12,top+.011,1.86+.09*j),(.58-.12*(j%3),.004,.022),(.45,.42,.50),layer=FLAT) for j in range(8)]
    u=np.clip((t-k+.16)/.16,0,1); y=top+.12+1.1*(1-u)**2 if t<k else top+.12+.9*eo((t-k-.18)/.5); 
    if t>k: ms,ww=text3d('VOID',.34,.012); T_=mat((-.1,top+.045,2.30),rot((0,1,0),.18)@rot((1,0,0),-np.pi/2)); o=newid(); [(q.apply_translation((-ww/2,-.02,0)),d.tm(q,col=hexc('#d8301f'),T=T_,oid=o,emis=2)) for q in ms]
    hx=-.1+.35*ss(k+.3,k+.8,t); lat(d,[(0,0),(.30,0),(.30,.07),(.09,.10),(.07,.30),(.11,.38),(.08,.46),(0,.48)],(hx,y-.10,2.24),hexc('#7a3f2c'),24,layer=FLAT); m=H((hx-.42,.0,3.25),math.pi-.15,**SAB,wr=((-.30,1.0,.40),(.36,min(y+.30,1.62),.86)),hands=(((0,-.3,1),(0,-1,0)),((0,-.55,1),(0,-1,0))),curl=(.2,.9),hd=(0,.30)); 
    for i in range(12): u2=((t*.5+i*.09)%1); a=i*2.4; bx(d,V(1.0+.9*u2+.3*math.sin(a),1.0+1.2*u2-1.9*u2*u2+.2*math.cos(a),2.4-.8*math.sin(a)*u2),(.42,.006,.55),(1.,.97,.88),.0,R=rot(norm((math.sin(a),1,.4)),u2*5+a),layer=FLAT) if t>k+.2 else None
    e=lerp((1.5,2.2,4.9),(1.05,2.15,4.1),t/D); return F.go(w,e,(-.02,1.12,2.2),40,[(d,True),(m,True)],TP=(.7,2.9,3.4),TR=6.,ds=4.)
kk=' '.join(s.key)
SH=[(0,loud),(W('loud sound')-.45,ears),(W('So Harvard')-.1,handed),(W('All he has')-.1,pipe),(W('so he works')-.1,midnight),(W('Then he borrows')-.1,borrow),(W('With no cushions')-.1,count3),(G(0)-.05,tones),(W('And it all fits')-.1,equation),(G(1)-.05,doubles),(W('So if you double')-.1,recap),(W('That means')-.1,blueprint),(W('The catch')-.1,coat),(W('Sabine had to')-.1,void)]
REEL=Reel(5,SH,[(W("It's 1895")+.3 if "its 1895" in kk else .9,(W("It's 1895") if "its 1895" in kk else .9)+2.6,'1895','a new lecture hall at Harvard'),(W('Wallace')-.05,W('Wallace')+2.0,'Wallace Sabine','physics professor'),(W('over three')-.05 if 'over three' in kk else W('three thousand')-.05,W('measurements',end=True)+.9,'3,000+','measurements thrown out')])
