"""Scene 7: A test"""
from v3 import *
from v3s4 import rig,CWN,CSH
from v3s5 import dimk,helper
import v3s6
s=S3(7); W=s.w
def poke(F,t,T,D):
    """poke the sheet and it answers"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=W('POKE')-T0-.02; u=ss(k-.35,k,t)-.5*ss(k+.1,k+.4,t); y0=2.75; c0=(-.25,-.65); a=max(0,t-k); r=np.hypot((SU-.5)*2.6+.25,(SV-.5)*3.9+.65); f=np.cos(9*(r-a*1.5))*np.exp(-((r-a*1.5)/.55)**2)*(t>k)*math.exp(-a*.35); g=aa(f-.18,.10)[...,None]; F.paint(SHEET,u8(PLUM*(1-g)+PK*g)); h=3.9; wd=h*LS/(2*np.pi); dn=.55*u if t<k+.1 else .55*.5*math.cos((t-k-.1)*9)*math.exp(-(t-k-.1)*2.5)
    fn=lambda U,V_:((U-.5)*wd,(V_-.5)*h,.03*np.sin(U*9+t*1.3)-dn*np.exp(-(((U-.5)*wd-c0[0])**2+((V_-.5)*h-c0[1])**2)/.35)); P,Fc,U=grid(fn,40,50); tq=trimesh.Trimesh(P,Fc,process=False); T_=mat((0,y0,0),rot((0,1,0),-.30)); m.add(P,Fc,n=np.asarray(tq.vertex_normals),uv=U,col=(1,1,1),layer=SHEET,emis=2,T=T_); E=np.linspace(0,1,24); o=np.ones(24); L=np.concatenate([np.c_[fn(E,0*E)],np.c_[fn(o,E)],np.c_[fn(E[::-1],o)],np.c_[fn(0*E,E[::-1])]]); P,Fc,N=tube(L,.044,8,False); m.add(P,Fc,N,col=PEACH,T=T_,layer=FLAT); cyl_(m,T_,(-wd/2-.3,h/2+.16,0),(wd/2+.3,h/2+.16,0),.045,hexc('#5d3230'))
    tip=T_[:3,:3]@V(c0[0],c0[1],.10-.0-dn*(t<k+.1)+(1-u)*.9*(t<k)+.55*ss(k+.1,k+.6,t))+T_[:3,3]; back_=norm(V(-.95,-.42,.75)); P,Fc,N=tube([tip,tip+back_*2.6],.045,9); m.add(P,Fc,N,col=hexc('#c9a24a'),layer=FLAT); ico(m,tip,.085,hexc('#d8402f'),2,layer=FLAT); hp=tip+back_*2.25; pp=V(hp[0]-.42,0,hp[2]+.30); pyaw=math.atan2(-back_[0],-back_[2]); hx=rot((0,1,0),pyaw).T@(hp-pp); P3(m,tuple(pp),pyaw,1.0,**WK,wr=((-.05,rd(hx[1]-.12),.42),(.16,rd(hx[1]-.02),.52)),hands=(((.3,.3,.9),(1,0,0)),((-.2,.3,.9),(-1,0,0))),curl=.85,hd=(0,-.22),smile=.6)
    e=lerp((-1.6,2.0,7.0),(-1.0,2.2,6.0),t/D); return F.go(w,e,(-.55,2.1,.3),44,[(m,True),(d,False)],ds=6.)
ST7=[dict(fit='tee',col='#d8603f',col2='#3a4a78',hair='short',haircol='#3a2620',skin='a'),dict(fit='shirt',col='#e8f0f4',col2='#4a3a50',hair='afro',haircol='#241818',skin='c'),dict(fit='tee',col='#2f8f8a',col2='#4a4038',hair='long',haircol='#c8803f',skin='d'),dict(fit='suit',col='#6a5a9a',col2='#3a3246',hair='bald',haircol='#c8c0b0',skin='b'),dict(fit='tee',col='#ffc93c',col2='#2e3550',hair='bun',haircol='#2a1a18',skin='c'),dict(fit='shirt',col='#c86a8a',col2='#3a4a68',hair='short',haircol='#e0c080',skin='d'),dict(fit='tee',col='#6fae5a',col2='#4a3a50',hair='long',haircol='#1a1214',skin='b')]
@world
def world_test(R):
    """a quiet room with a big screen"""
    w=World(R); m=Mesh(); m.add([(-8,0,-4),(8,0,-4),(8,0,7),(-8,0,7)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-8,-4),(8,-4),(8,7),(-8,7)])*.35,col=(.50,.44,.56),layer=6)
    for i in range(22): bx(m,(-7.9+.75*i,2.6,-3.95),(.75,5.2,.1),hexc('#3f4a72') if i%2 else hexc('#45517c'),.0,layer=FLAT)
    bx(m,(0,.14,-3.86),(16,.28,.08),hexc('#2a3050'),.0); bx(m,(0,2.75,-3.80),(6.5,3.95,.14),hexc('#2a2430'),.03,layer=FLAT); m.add([(-3.05,.98,-3.72),(3.05,.98,-3.72),(3.05,4.52,-3.72),(-3.05,4.52,-3.72)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(0,0),(1,0),(1,1),(0,1)],col=(1,1,1),layer=MISC,emis=2)
    for i in range(7): x=-2.55+.85*i; z=-.35+.28*abs(i-3)**.0*(i%2)*.6; [cyl(m,(x,0,z),(x,.5,z),.035,.035,(.7,.7,.76),8)]; lat(m,[(0,0),(.22,0),(.20,.03),(0,.04)],(x,0,z),(.7,.7,.76),20); lat(m,[(0,.48),(.21,.48),(.22,.53),(.20,.57),(0,.58)],(x,0,z),hexc('#d8402f'),24,layer=FLAT)
    w.add(m); w.kw={**DAY,'ambLo':(.24,.24,.42),'ambHi':(.40,.40,.58),'sunC':(.62,.62,.78),'ds':7.,'bgA':(.1,.1,.2),'bgB':(.1,.1,.2),'vig':.35}; w.light=dict(L=(-.25,.7,.8),center=(0,1,0),size=20); return w
YS,XS=np.mgrid[0:NT_,0:NT_]; XX=(XS/NT_*2-1)*3.05; YY=(1-YS/NT_*2)*1.77; RS=np.hypot(XX,YY)+1e-5; TS=np.arctan2(XX,YY); _st=np.random.default_rng(1).random((90,155)); STAT=_st[(YS*90//NT_),(XS*155//NT_)]
def screen(F,kind,see=0.,t=0.,R0=.62):
    """what's on it: a small set of rings or a small fan. see: how much of the part people add themselves is drawn in"""
    g=(.46+.07*(STAT-.5))[...,None]*np.ones(3); px=3.05*2/NT_*1.5; ln=np.log(RS); rings_=np.cos(ln*7.5-0.*t); fan=np.cos(8*TS+(t*.7 if kind=='rings' else 0)); inn=(rings_ if kind=='rings' else np.cos(8*TS)); out=(fan if kind=='rings' else np.cos(ln*7.5-t*.9)); a=aa(inn,np.maximum(px/RS*8,.02))[...,None]; ci=np.array((1.,.98,.94))*a+np.array((.12,.10,.16))*(1-a); k=aa(R0-RS,px)[...,None]; b_=aa(out,np.maximum(px/RS*8,.02))[...,None]; co=PK*b_+PL*(1-b_); s_=(np.clip((see*3.9-RS+R0)/.35,0,1)*np.clip(see*3,0,1))[...,None]; o=g*(1-s_)+co*s_; o=o*(1-k)+ci*k; e=aa(.018-np.abs(RS-R0),px)[...,None]; o=o*(1-e)+np.array((.12,.10,.16))*e; F.paint(MISC,u8(o))
def seven(m,q,wide=.0):
    for i,p in enumerate(ST7): x=-2.55+.85*i; z=-.35+.6*.28*(i%2); m.merge(hum(**{**SITK,**p},hd=(rd(.10*math.sin(q*.8+i*1.7)),rd(-.10))),mat((x,-.02,z),rot((0,1,0),math.pi)))
def setup(F,t,T,D):
    w=F.world('test'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; screen(F,'rings',0.,t); seven(m,q); k=W('with flickering')-T0-.05
    for sx in(-1,1): 
        g=pop(t,k+.12*(sx>0)); 
        if g>.03: c=V(sx*4.45,2.9,-3.4); q_=Mesh(); board(q_,(0,0,0),'',1.95,1.0,lines=['FLICKERING','LIGHT HERE'],size=.21,col='#ffd63d',frame='#3a2a34'); m.merge(q_,mat(c,rot((0,1,0),-sx*.25)@rot((0,0,1),sx*.04),g)); txt(d,"(we won't show it)",c+V(0,-.78,.1),.185,(1,1,1),g)
    e=lerp((1.4,2.35,5.6),(.2,2.25,4.7),t/D); return F.go(w,e,lerp((.2,1.95,-2),(0,2.0,-2.4),t/D),48,[(m,True),(d,False)])
def sawfan(F,t,T,D):
    """all seven see a fan turning in the empty part"""
    w=F.world('test'); q=two(t); m=Mesh(); T0=T-t; screen(F,'rings',float(ss(W('saw')-T0-.05,W('spinning')-T0+.4,t)),t); seven(m,q); e=lerp((0,2.2,3.6),(0,2.5,1.5),eo(t/D)); return F.go(w,e,lerp((0,2.1,-2.4),(0,2.6,-3.),eo(t/D)),46,[(m,True)])
def sawrings(F,t,T,D):
    """swap: a fan in the middle, and rings come up around it"""
    w=F.world('test'); q=two(t); m=Mesh(); T0=T-t; f=ss(W('put a')-T0-.1,W('put a')-T0+.25,t); screen(F,'rings' if f<.5 else 'fan',float(1-f)*(f<.5) if f<.5 else float(ss(W('saw RINGS')-T0-.10,W('saw RINGS')-T0+.7,t)),t); seven(m,q); e=lerp((.5,2.45,1.9),(-.2,2.3,2.9),t/D); return F.go(w,e,lerp((.05,2.6,-3.),(0,2.4,-3.),t/D),46,[(m,True)])
def opposite(F,t,T,D):
    """on the sheet: upright on one side, flat on the other, meeting at a right angle"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; a=W('those are')-T0-.1; b_=W('lie flat')-T0-.25; cut=-1.45; ph=.0
    def f(sv,th,px):
        k1=float(ss(a,a+.6,t)); k2=float(ss(b_,b_+.7,t)); A_=pat('stripes',sv,th,px,A=9.); B_=pat('stripes',sv,th+t*.25,px,A=0.,m=9.); o=np.ones(sv.shape+(3,))*PLUM; k=(aa(cut-sv,px)*k1)[...,None]; o=o*(1-k)+(A_*np.array((1.,1.,1.))*.0+two_tone(stripes_f(sv,th,9.,0.),px*12,np.array((1.,.97,.90)),PLUM2))*k; k=(aa(sv-cut,px)*k2)[...,None]; return o*(1-k)+B_*k
    F.paint(SHEET,u8(f(SS,ST,SPX))); F.paint(WIN,win_img(f(WS,WT,wpx()))); rig(m,t); wd=3.9*LS/(2*np.pi); x0=CSH[0]-wd/2+wd*(1+cut/LS); k=pop(t,W('OPPOSITE')-T0-.05)
    if k>.03: P,Fc,N=tube(np.array([V(x0,2.62-.0,.12),V(x0+.42*k,2.62,.12),V(x0+.42*k,2.62+.42*k,.12),V(x0,2.62+.42*k,.12),V(x0,2.62,.12)]),.030,6); d.add(P,Fc,N,col=Yl,emis=2); ring(d,(x0+.21,2.83,.1),.55+.5*((t*.6)%1),.03*(1-((t*.6)%1)),(0,0,1),Yl,40)
    txt(d,'shown',(x0-wd*.25,4.98,.1),.26,Wt,pop(t,a+.2)) if False else None; txt(d,'on the screen',(CSH[0]-.95,.40,.6),.25,Wt,pop(t,a+.1)); txt(d,'filled in',(CSH[0]+1.05,.40,.6),.27,PEA,pop(t,b_+.1)); u=ss(W('exact')-T0-.8,D,t); e=lerp((-.4,2.7,8.6),(.9,2.6,7.0),u); return F.go(w,e,lerp((0,2.5,0),(.95,2.3,0),u),40,[(m,True),(d,False)],ds=8.,**dimk(.55))
def puzzled(F,t,T,D):
    """back at the blackboard: it isn't on there"""
    w=F.world('board'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; z=-3.74; CH=v3s6.CH; k=W('there\'s still')-T0-.1; [ring(m,(-1.9,2.55,z),.18+.16*j,.013,(0,0,1),CH,30) for j in range(4)]; [m.add(*tube([V(-.75+.16*j,2.0,z),V(-.75+.16*j,3.1,z)],.013,4)[:2],col=CH,emis=2) for j in range(8)]; m.add(*tube([V(-1.18,2.55,z),V(-.95,2.55,z)],.013,4)[:2],col=CH,emis=2)
    for j in range(5): L=1.1+.4*math.sin(j*2.3); m.add(*tube([V(1.0,3.15-.2*j,z),V(1.0+L,3.15-.2*j,z)],.011,4)[:2],col=np.array(CH)*.85,emis=2)
    txt(m,'1979',(2.35,1.62,z),.34,CH,1.,depth=.01); txt(d,'?',(1.55,2.45,-3.2),1.5,Yl,pop(t,k,.4)); a=ss(1.2,1.6,q)
    P3(m,(-.95,0,-2.4),math.pi-.0,**v3s6.ERM,wr=((-.26,.90,.12),(.14,1.44,.18)),hands=(None,((-.6,.8,.1),(0,-.2,-1))),hd=(rd(-.5*a+.1),rd(.02)),elb=((-.8,-.7,-.35),(1.,-.5,.1))); P3(m,(.55,0,-2.35),math.pi+.1,**v3s6.COW,wr=((-.34,1.02+.02*math.sin(q*5),.24),(.34,1.02+.02*math.sin(q*5),.24)) if q>1.8 else ((-.26,.92,.12),(.26,.92,.12)),hands=(((-.5,.3,.8),(0,1,0)),((.5,.3,.8),(0,1,0))) if q>1.8 else None,hd=(rd(.55*a),rd(.0))); e=lerp((-.6,1.85,1.9),(.2,1.9,1.5),t/D); return F.go(w,e,(.15,2.0,-3.5),48,[(m,True),(d,False)],ds=6.)
SH=[(0,poke),(W('In two')-.12,setup),(W('ALL seven')-.12,sawfan),(W('Then they')-.10,sawrings),(W('On the sheet')-.15,opposite),(W('The nineteen')-.15,puzzled)]
REEL=R3(7,SH,[(W('In two')+.2,W('on a screen')-.0,'2007','Vincent Billock and Brian Tsou')])
