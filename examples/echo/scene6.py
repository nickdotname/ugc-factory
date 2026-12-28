from kit import *
from timeline import S as TL
import worlds as wl, scene5
s=TL[6]; W=s.w; G=s.g; kk=' '.join(s.key)
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
R3=lambda v: tuple(np.round(np.asarray(v,float),2))
B1=dict(fit='suit',col='#2e3550',col2='#232842',hair='short',haircol='#241818',skin='c',tie='#ffc93c'); B2=dict(fit='suit',col='#5d3230',col2='#3a2430',hair='bald',haircol='#7a3f2c',skin='d',tie='#2f8f8a',glasses=True); B3=dict(fit='suit',col='#3f5a4a',col2='#2a3a34',hair='short',haircol='#7a3f2c',skin='a',tie='#d8402f',beard='#7a3f2c')
def clarinet(m,a,b_): d=norm(V(*b_)-V(*a)); P,F,N=tube([V(*a),V(*a)+d*.04,V(*a)+d*.08,V(*b_)-d*.07,V(*b_)],[.008,.012,.018,.020,.045],12); m.add(P,F,N,col=(.16,.12,.18),layer=FLAT,gloss=.6); [ico(m,V(*a)+d*(.14+.06*i)+V(0,.012,.016),.010,(.86,.88,.92),1,layer=FLAT) for i in range(6)]
def banjo(m,c,yaw=0): 
    q=Mesh(); lat(q,[(0,-.04),(.17,-.04),(.18,0),(.17,.05),(.155,.055),(0,.055)],(0,0,0),hexc('#fff0d2'),32,R=rot((1,0,0),np.pi/2),layer=FLAT); ring(q,(0,0,.05),.175,.014,(0,0,1),hexc('#c9a24a'),32); bx(q,(.40,.14,.03),(.62,.045,.03),hexc('#7a3f2c'),.005,R=rot((0,0,1),.34),layer=FLAT); bx(q,(.74,.262,.03),(.14,.075,.035),hexc('#5d3230'),.01,R=rot((0,0,1),.34),layer=FLAT); [P_ for P_ in ()]
    for i in range(4): P,F,N=tube([(-.10,-.05+.018*i-.02,.066),(.70,.235+.010*i,.052)],.0022,4); q.add(P,F,N,col=(.9,.9,.95),layer=FLAT)
    m.merge(q,mat(c,rot((0,1,0),yaw)))
def bass(m,c,yaw=0):
    q=Mesh(); sh=[(0,0)]; t=np.linspace(0,1,40); w_=np.interp(t,[0,.06,.22,.42,.55,.75,.92,1.],[.10,.24,.30,.20,.185,.25,.17,.05]); pts=[(w_[i],.12+.98*t[i]) for i in range(40)]+[(-w_[i],.12+.98*t[i]) for i in range(39,-1,-1)]; g=trimesh.creation.extrude_polygon(Polygon(pts).buffer(0),.18); q.tm(g,col=hexc('#b8602f'),T=mat((0,0,-.09)),layer=FLAT); bx(q,(0,1.30,.10),(.05,.85,.04),(.16,.11,.14),.0,layer=FLAT); bx(q,(0,1.80,.09),(.07,.20,.06),hexc('#8a4a30'),.01,layer=FLAT); bx(q,(0,.52,.12),(.14,.10,.02),hexc('#f0d8a0'),.0,layer=FLAT); cyl(q,(0,-.02,0),(0,.14,0),.012,.016,(.3,.3,.35),8)
    for s_ in (-1,1): P,F,N=tube(curve([(s_*.10,.72,.095),(s_*.13,.62,.095),(s_*.10,.52,.095)],8),.010,5); q.add(P,F,N,col=(.16,.1,.12),layer=FLAT)
    for i in range(4): P,F,N=tube([(-.018+.012*i,.42,.13),(-.014+.009*i,1.72,.125)],.0025,4); q.add(P,F,N,col=(.92,.9,.85),layer=FLAT)
    m.merge(q,mat(c,rot((0,1,0),yaw)))
def band(m,q,play=True,o=(0,0,0),sq=1.):
    """clarinet, banjo and bass, playing on twos"""
    o=V(*o); a=round(.05*math.sin(q*7),2) if play else 0; b_=round(.05*math.sin(q*14),2) if play else 0; n=round(.05*math.sin(q*3.5),2) if play else 0
    p=o+V(-.95*sq,0,.0); m.merge(H(p,.25,**B1,wr=((-.10,1.24+a*.4,.30),(.08,1.10-a*.4,.37)),hands=(((.55,.2,.7),(.4,.1,.9)),((-.55,.1,.7),(-.4,.1,.9))),curl=.6,hd=(0,n),blink=1.)); R_=rot((0,1,0),.25); clarinet(m,p+R_@V(0,1.56,.15),p+R_@V(.0,.98+a*.3,.52))
    p=o+V(0,0,-.55*sq-.05); m.merge(H(p,-.05,**B2,wr=((-.02+b_,1.06+b_,.28),(.47,1.22,.18)),hands=(((.8,-.35,.2),(.1,0,-1)),((.2,.8,.2),(-.7,.2,-.6))),curl=(.5,.7),hd=(-.15,.12+n),smile=.7)); banjo(m,p+V(-.05,1.04,.20),-.05)
    p=o+V(.98*sq,0,-.05); m.merge(H(p,-.30,**B3,wr=((-.16,1.0+a*.6,.36),(.02,1.56,.24)),hands=(((.6,-.5,.3),(.2,0,-1)),((-.5,.4,-.5),(-.2,.2,-1))),curl=(.4,.8),hd=(.2,.05+n),smile=.4)); bass(m,p+rot((0,1,0),-.30)@V(-.07,.0,.34),-.25)
def mic30(m,c,h=1.35,R0=.16):
    c=V(*c); cyl(m,c,c+V(0,h,0),.020,.018,(.25,.22,.28),10,layer=FLAT); lat(m,[(0,0),(.24,0),(.22,.04),(0,.06)],c,(.25,.22,.28),24,layer=FLAT); ring(m,c+V(0,h+R0,0),R0,.016,(0,0,1),hexc('#c9a24a'),32); lat(m,[(0,-.05),(R0*.62,-.05),(R0*.66,0),(R0*.62,.05),(0,.05)],c+V(0,h+R0,0),(.80,.80,.86),28,R=rot((1,0,0),np.pi/2),layer=FLAT); [m.add(*tube([c+V(0,h+R0,0)+V(math.cos(a),math.sin(a),0)*R0*.66,c+V(0,h+R0,0)+V(math.cos(a),math.sin(a),0)*R0],.004,4)[:2],col=(.8,.8,.86),layer=FLAT) for a in np.linspace(.4,6.7,9)[:-1]]
def curtain(m,x0,x1,y0,y1,z,col,R_=None,off=(0,0,0),amp=.11,k=2.3):
    P,F,U=grid(lambda u,v:(x0+(x1-x0)*u,y0+(y1-y0)*v,z+amp*np.sin((x0+(x1-x0)*u)*k*2*np.pi/1.)*(.75+.25*v)+.03*np.sin(u*37)),int(abs(x1-x0)*26),6); P=P if R_ is None else P@R_.T; P=P+V(*off); m.add(P,F,col=col,angle=80,layer=FLAT)
@world
def world_radio(R):
    """a square studio; the curtains are drawn per shot"""
    w=World(R); m=Mesh(); m.add([(-4,0,-3),(4,0,-3),(4,0,6),(-4,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-4,-3),(4,-3),(4,6),(-4,6)])*.3,col=(.90,.70,.58),layer=106)
    P,F,U=grid(lambda u,v:(-4+8*u,4*v,-3+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#e8c79a')); 
    for s_ in (-1,1): P,F,U=grid(lambda u,v:(s_*4+0*u,4*v,-3+9*u),1,1); m.add(P,F,n=np.tile([-s_*1.,0,0],(4,1)),uv=U,col=hexc('#dcb488'))
    bx(m,(0,.16,-2.96),(8,.32,.08),hexc('#5d3230')); bx(m,(0,3.72,-2.94),(8,.08,.14),hexc('#5d3230')); [bx(m,(s_*3.96,.16,1.5),(.08,.32,9),hexc('#5d3230')) for s_ in(-1,1)]; w.bare=w.add(m)
    r=Mesh(); lat(r,[(0,0),(2.1,0),(2.1,.02),(0,.02)],(0,.0,.2),hexc('#a8344a'),50); [ring(r,(0,.025,.2),q,.02,(0,1,0),hexc('#ffc93c'),50) for q in (1.95,1.5)]; w.add(r)
    w.kw={**DAY,'ambLo':(.36,.31,.52),'ambHi':(.56,.48,.60),'sunC':(1.12,1.0,.82),'ds':5.,'TR':8.,'TP':(1.2,3.3,2.4),'TC':(1.2,1.0,.72),'bgA':(.3,.2,.2),'bgB':(.3,.2,.2)}; w.light=dict(L=(-.35,.8,.7),center=(0,1,0),size=16); return w
RED6=hexc('#8f2f45'); RED7=hexc('#a83a50')
def drapes(m,k=1.,sx=0.,layers=2):
    """k: how far down they have come; sx: how far the walls have crept in"""
    y0=3.7*(1-eo(k)); 
    if k<=.02: return
    for L in range(layers): curtain(m,-4+sx,4-sx,y0+.02,3.75,-2.78+.16*L+sx*.55,RED6 if L==0 else RED7,k=1.7+.5*L) if k>.5*L else None
    for s_ in (-1,1): curtain(m,-6 ,2.8,y0+.02,3.75,0,RED6,R_=rot((0,1,0),np.pi/2),off=(s_*(3.78-sx),0,0))
def deadstreak(d,t,o,hit,per=1.2,n=4):
    for i in range(n):
        ph=((t+i*per/n)%per)/per; h=V(*hit)+V(.35*math.sin(i*2.4),.45*math.cos(i*1.7),0); L=np.linalg.norm(h-o)
        if ph<.6: dart(d,[o,h],ph/.6*(L+.3)-.55,min(ph/.6*(L+.3),L),.034)
        else: q=(ph-.6)/.4; ico(d,h+V(0,0,.05),(.17*(1-q),.17*(1-q),.04),np.array(CY)*(1-q)+np.array(RED7)*q,2,layer=FLAT)
def drop(F,t,T,D):
    w=F.world('radio'); m=Mesh(); d=Mesh(); T0=T-t; k=(W('get rid of it')-T0-.25); drapes(m,np.clip((t-k)/.5,0,1)); q=two(t); m.merge(H((-1.1,.02,.5),.5,**B2,mouth=.7 if t<k else .0,wide=.4 if t<k else .9,hd=(.2,-.05) if t<k else (.0,-.2),wr=((-.30,.9,.1),(.30,1.15,.35))))
    if t<k+.1: rays(d,raysbox(V(-3.8,.2,-2.8),V(3.8,3.6,3),(-1,1.6,.75),50,9,4),t*7,1.0,.034,CY,60,jit=3)
    e=lerp((1.7,1.9,6.0),(.3,1.75,4.3),ss(0,D,t)); return F.go(w,e,(-.25,1.62,-1),46,[(m,True),(d,False)])
def draped(F,t,T,D):
    w=F.world('radio'); m=Mesh(); d=Mesh(); drapes(m,1.); mic30(m,(.55,.02,.6)); mic30(m,(-1.9,.02,-.4),1.5) if False else None; q=two(t); m.merge(H((-.25,.02,.15),.75,**B1,mouth=round(.5+.4*math.sin(q*13),1),wr=((-.12,1.18,.34),(.14,1.20,.34)),hands=(((.2,.6,.8),(.8,-.2,.4)),((-.2,.6,.8),(-.8,-.2,.4))),curl=.2,hd=(0,.05))); bx(m,(-.02,1.33,.42),(.24,.006,.30),(1,.97,.88),.0,R=rot((0,1,0),.75)@rot((1,0,0),.7),layer=FLAT); deadstreak(d,t*.8,V(0,1.6,.3),(-2.4,2.2,-2.45),1.4,3); deadstreak(d,t*.8+.5,V(.1,1.6,.3),(2.2,2.5,-2.45),1.4,3); e=lerp((-1.4,1.8,4.9),(-.6,1.75,4.2),t/D); return F.go(w,e,(.1,1.6,-1),46,[(m,True),(d,False)])
def clean(F,t,T,D):
    """each word arrives in one piece"""
    w=F.world('radio'); m=Mesh(); d=Mesh(); drapes(m,1.); mic30(m,(1.05,.02,.62),1.36); q=two(t); m.merge(H((-.55,.02,.3),1.35,**B1,mouth=round(.5+.4*math.sin(q*13),1),hd=(0,0),wr=((-.25,.95,.2),(.22,1.15,.36)))); WS=['EVERY','WORD','CLEAN']; 
    for i,x in enumerate(WS): 
        u=t-.05-i*.45; 
        if 0<u<.75: c=lerp((-.25,1.60,.42),(.98,1.54,.66),u/.75); d.merge(word3d(x,.115,c,np.eye(3),CY,t,amp=0.))
    e=lerp((.35,1.6,2.7),(.4,1.6,2.45),t/D); return F.go(w,e,(.28,1.52,0),42,[(m,True),(d,False)],ds=3.6)
def closet(F,t,T,D):
    """the walls creep in until the band is in a closet"""
    w=F.world('radio'); T0=T-t; g=s.gaps[0]; end=g['t1']-T0; k=ss(0,min(3.2,end*.6),t); sx=2.25*k; m=Mesh(); d=Mesh(); drapes(m,1.,sx,3); q=two(t); band(m,q,True,(0,.02,-.35),1-.36*k); 
    for i in range(10): a=i*2.4; o=V(-.6+.6*(i%3),1.45,-.1); ph=((t*1.3+i*.17)%1); h=o+V(math.cos(a)*.9,.25+.5*abs(math.sin(a)),.25)*1.; L=np.linalg.norm(h-o); dart(d,[o,h],ph*1.6*L-.3,min(ph*1.6*L,L),.022*(1 if ph<.62 else max(0,1-(ph-.62)/.3)))
    e=lerp((.5,1.65,5.3),(.05,1.45,3.6),ss(0,D,t)); return F.go(w,e,(0,1.18,-.4),44,[(m,True),(d,False)],ds=4.6)
def patent(F,t,T,D):
    """two engineers, from behind, over a drawing"""
    w=F.world('radio'); m=Mesh(); d=Mesh(); bx(m,(0,.88,-.35),(2.6,.10,1.3),hexc('#8a4a30'),.02); [bx(m,(x,.42,z),(.12,.84,.12),hexc('#5d3230')) for x in(-1.15,1.15) for z in(-.85,.15)]; q=two(t); m.merge(H((-.72,.02,.75),math.pi-.25,**B2,wr=((-.22,1.02,.42),(.22,1.0,.46)),hands=(((0,-.5,1),(0,-1,0)),((0,-.4,1),(0,-1,0))),hd=(round(.2*math.sin(q),1),.3))); m.merge(H((.74,.02,.75),math.pi+.25,**B3,wr=((-.20,1.05+.03*round(math.sin(q*8),1),.44),(.28,1.0,.42)),hands=(((.2,-.6,1),(0,-1,0)),((0,-.4,1),(0,-1,0))),curl=(.9,.2),hd=(round(-.2*math.sin(q*1.2),1),.3)))
    pp=V(0,1.75,-1.75); bx(m,pp,(3.3,2.0,.05),(1.,.97,.88),.0,layer=FLAT); bx(m,pp+V(0,0,-.03),(3.45,2.15,.05),hexc('#8a4a34'),.0,layer=FLAT); u=t/max(D*.8,1)*5; ink=(.16,.12,.30)
    L=[([(-1.4,.55),(-.75,.55),(-.75,-.45),(-1.4,-.45),(-1.4,.55)],0),([(.2,.7),(1.35,.7),(1.35,-.6),(.2,-.6),(.2,.7)],1),([(-.75,.15),(-.15,.15),(-.15,-.1),(.45,-.1)],2),([(1.1,-.1),(1.1,-.85),(-1.05,-.85),(-1.05,-.5)],3)]
    for p,i in L:
        k=np.clip(u-i*.9,0,1); P_=np.array([(x,y,.03) for x,y in p]); 
        if k>0: l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P_,axis=0),axis=1))]; n_=max(3,int(24*k)); qx=np.linspace(0,l[-1]*k,n_); PP=np.stack([np.interp(qx,l,P_[:,j]) for j in range(3)],1)+pp; P,Fc,N=tube(PP,.016,5); d.add(P,Fc,N,col=ink,emis=2)
    for tx,c,i in (('band',(-1.08,-.02),.5),('empty',(.78,.42),1.4),('room',(.78,.18),1.5)):
        if u>i: addtext(d,tx,pp+V(c[0],c[1],.035),.20,ink,depth=.01)
    e=lerp((1.7,2.2,3.5),(.7,2.1,3.2),t/D); return F.go(w,e,(0,1.55,-1.2),46,[(m,True),(d,True)],ds=4.8)
@world
def world_tworooms(R):
    """cutaway: the band's room, a wall, and an empty stone room"""
    w=World(R); m=Mesh(); bx(m,(0,-.6,0),(26,1.2,5),hexc('#6a4038'),.0,layer=103); bx(m,(0,4.6,-.0),(26,1.8,5),hexc('#7a4a40'),.0,layer=103)
    for x,ww in ((-12.4,9),(.0,.5),(12.4,9)): bx(m,(x if abs(x)>1 else 0,2,0),(ww,4.2,5),hexc('#7a4a40'),.0,layer=103)
    P,F,U=grid(lambda u,v:(-7.9+7.7*u,3.75*v,-2.3+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#8f2f45')); curtain(m,-7.9,-.25,0,3.7,-2.15,RED7,k=1.8); m.add([(-7.9,.01,-2.3),(-.25,.01,-2.3),(-.25,.01,2.5),(-7.9,.01,2.5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-7.9,-2.3),(-.25,-2.3),(-.25,2.5),(-7.9,2.5)])*.3,col=(.90,.70,.58),layer=6)
    P,F,U=grid(lambda u,v:(.25+7.7*u,3.75*v,-2.3+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=np.c_[U[:,0]*2.4,U[:,1]*1.2],col=(.72,.80,.92),layer=0); m.add([(.25,.01,-2.3),(7.9,.01,-2.3),(7.9,.01,2.5),(.25,.01,2.5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(0,0),(7,0),(7,5),(0,5)])*.3,col=(.70,.78,.90),layer=1)
    bx(m,(1.75,.55,-1.0),(.9,1.1,.7),hexc('#7a4a34'),.03); R_=rot((0,1,0),.9); lat(m,[(.05,-.10),(.08,.1),(.36,.42),(.38,.40)],V(1.75,1.35,-.75),hexc('#c9a24a'),28,R=R_@rot((1,0,0),np.pi/2)); mic30(m,(6.4,.02,-.6),1.2)
    P,F,N=tube(curve([(-2.3,.05,.6),(-1.4,.06,.9),(-.5,.10,.7),(0,.12,.6),(.6,.10,.4),(1.2,.10,-.2),(1.6,.12,-.6)],30),.035,7); m.add(P,F,N,col=(.16,.12,.18)); P,F,N=tube(curve([(6.4,.05,-.5),(5.2,.06,.8),(3,.06,1.3),(.5,.08,1.2),(-.4,.10,1.1),(-.9,.5,.9)],40),.03,7); m.add(P,F,N,col=hexc('#2f8f8a'))
    w.w1=curve([(-2.3,.12,.6),(-1.4,.12,.9),(-.5,.16,.7),(0,.18,.6),(.6,.16,.4),(1.2,.16,-.2),(1.6,.3,-.6),(1.75,1.35,-.6)],40); w.w2=curve([(6.4,.12,-.5),(5.2,.12,.8),(3,.12,1.3),(.5,.14,1.2),(-.4,.16,1.1),(-.9,1.0,.9)],50)
    w.add(m); w.kw={**DAY,'ambLo':(.38,.34,.56),'ambHi':(.60,.54,.68),'sunC':(1.1,1.0,.86),'ds':9.,'bgA':(.2,.13,.18),'bgB':(.2,.13,.18),'TR':7.,'TP':(-4,3.2,1.5),'TC':(1.2,1.0,.72)}; w.light=dict(L=(-.2,.5,.95),center=(0,1.5,0),size=26); return w
def trick(F,t,T,D):
    """follow the wire: band, speaker, empty room, microphone, back"""
    w=F.world('tworooms'); T0=T-t; m=Mesh(); d=Mesh(); q=two(t); band(m,q,True,(-4.4,.02,-.5)); bx(m,(-.95,.62,.9),(.9,1.2,.5),hexc('#4a5a6e'),.03); lat(m,[(0,0),(.20,0),(.18,.08),(0,.08)],(-.95,.85,1.16),(1.,.95,.8),28,R=rot((1,0,0),np.pi/2),layer=FLAT); mic30(m,(-2.35,.02,.55),1.15)
    a,b_,c=W('You send')-T0,(W('empty echoey')-T0 if 'empty echoey' in kk else W('echoey room')-T0),W('put a microphone')-T0; e_=W('mix it back')-T0
    for i in range(4): o=V(-4.8+.5*i,1.4,0); ph=((t*1.1+i*.27)%1); dart(d,[o,(-2.35,1.45,.55)],ph*2.6-.5,min(ph*2.6,2.2),.03)
    L1=np.r_[0,np.cumsum(np.linalg.norm(np.diff(w.w1,axis=0),axis=1))][-1]; L2=np.r_[0,np.cumsum(np.linalg.norm(np.diff(w.w2,axis=0),axis=1))][-1]
    if t>a: [dart(d,w.w1,((t-a)*3.4-i*1.5)-.7,min((t-a)*3.4-i*1.5,L1),.06) for i in range(int((t-a)*3)+1)]
    if t>a+1.2: 
        if not hasattr(w,'pr'): w.pr=raysbox(V(.4,.1,-2.2),V(7.7,3.6,1.8),(2.1,1.4,-.4),70,9,6)
        rays(d,w.pr,(t-a-1.2)*6,1.1,.045,CY,None,jit=4) if (t-a-1.2)*6<30 else rays(d,w.pr,20+((t*6)%14),1.1,.045,CY,None,jit=4)
    if t>e_-.8: [dart(d,w.w2,((t-e_+.8)*4-i*1.6)-.7,min((t-e_+.8)*4-i*1.6,L2),.05,CY2) for i in range(int((t-e_+.8)*3)+1)]
    x=lerp(-3.8,3.2,ss(a+.2,a+2.6,t)).item(); x=lerp(x,.2,ss(e_-.6,e_+.6,t)).item(); z=lerp(7.4,8.2,ss(0,a+1,t)).item(); z=lerp(z,12.6,ss(e_-.6,e_+.6,t)).item(); return F.go(w,(x,2.3,z),(x,1.75,0),46,[(m,True),(d,False)],TP=(x+.6,3.3,1.9),TR=9.)
def knobm(d,c,r,a,R_=None,col='#4a3a50'):
    """a big knob, turned to angle a, with a scale around it"""
    R_=np.eye(3) if R_ is None else R_; c=V(*c); Rk=R_@rot((1,0,0),np.pi/2); lat(d,[(0,0),(r,0),(r,.12*r),(r*.86,.22*r),(r*.82,.80*r),(r*.72,.90*r),(0,.90*r)],c,hexc(col),44,R=Rk,layer=FLAT,gloss=.6)
    for i in range(28): b_=i*2*np.pi/28; bx(d,c+R_@V(.84*r*math.cos(b_),.84*r*math.sin(b_),.48*r),(.06*r,.06*r,.56*r),np.array(hexc(col))*.7,.0,R=R_@rot((0,0,1),b_),layer=FLAT)
    v=V(math.sin(a),math.cos(a),0); bx(d,c+R_@(v*.42*r+V(0,0,.91*r)),(.10*r,.56*r,.05*r),(1,.96,.86),.0,R=R_@rot((0,0,1),-a),layer=FLAT)
    for i in range(11): b_=-2.4+4.8*i/10; g=V(math.sin(b_),math.cos(b_),0); on=b_<=a+.05; bx(d,c+R_@(g*1.24*r),(.07*r,(.20 if i%5==0 else .12)*r,.05*r),CY if on else (.95,.90,.80),.0,R=R_@rot((0,0,1),-b_),layer=FLAT,emis=2 if on else 0)
def knob(F,t,T,D):
    """the knob really is the wet level in the demo"""
    g=s.gaps[1]; T0=T-t; up,dn=g['t0']+g['up'],g['t0']+g['down']; k=float(ss(up-.9,up+1.2,T)*(1-ss(dn-.6,dn+.8,T))); w=F.world('radio'); m=Mesh(); d=Mesh(); drapes(m,1.); q=two(t); band(m,q,True,(-1.0,.02,-.7),.85); bx(m,(1.55,1.0,1.7),(1.7,2.0,.5),hexc('#4a5a6e'),.05,layer=FLAT); knobm(m,(1.55,1.18,1.96),.44,-2.4+4.8*k); addtext(m,'room',(1.55,1.78,1.96),.20,(1,.96,.86),depth=.02); hx=1.55+.40*math.sin(-2.4+4.8*k+.9); hy=1.18+.40*math.cos(-2.4+4.8*k+.9)
    m.merge(H((2.75,.02,2.35),math.pi+.95,**B2,wr=((-.30,.9,.1),R3((.18,1.16+.05*math.sin(4*k),.50))),hands=(None,((-.3,.1,1),(-.6,-.2,-.6))),curl=(.3,.6),hd=(.1,.05)))
    if not hasattr(w,'pk'): w.pk=raysbox(V(-3.6,.2,-2.5),V(3.6,3.5,2.6),(-1,1.5,-.3),80,10,5)
    if k>.03: rays(d,w.pk[:int(80*k)],3+((t*6)%18),1.0,.040*k**.5,CY,None,jit=3)
    eq(d,[('band',Or,T0),('+',Wt,T0+.15),('knob',Yl,T0+.3),('×',Wt,T0+.45),('room',CY,T0+.6)],.42,(-.35,3.02,-.4),T); e=lerp((.35,1.9,5.6),(.25,1.85,5.2),t/D); return F.go(w,e,(.1,1.72,-.4),46,[(m,True),(d,False)],ds=5.)
def roomknob(F,t,T,D):
    w=F.world('radio'); d=Mesh(); m=Mesh(); T0=T-t; k=W('for a ROOM')-T0; u=eo(np.clip((t-k+.2)/.9,0,1)); drapes(m,1.); bx(m,(0,1.4,1.4),(4.2,2.6,.3),hexc('#4a5a6e'),.05,layer=FLAT); knobm(m,(0,1.4,1.58),.72,-2.4+4.8*u); c=V(0,1.4,2.58)
    if u>.02: # a little room rises out of the knob
        g=u; bx(d,c+V(0,-.30*g,.0),(.95*g,.05*g,.55*g),hexc('#c98b5a'),.0,layer=FLAT); bx(d,c+V(0,.0,-.25*g),(.95*g,.62*g,.04*g),hexc('#8fd0e0'),.0,layer=FLAT); [bx(d,c+V(sx*.46*g,.0,0),(.04*g,.62*g,.5*g),hexc('#6fb8cc'),.0,layer=FLAT) for sx in(-1,1)]; rays(d,[p*g+c for p in raysbox(V(-.43,-.26,-.22),V(.43,.28,.22),(0,0,0),26,12,3)],t*1.6*g,.16*g,.010*g,CY,None,jit=.6)
    e=lerp((.8,1.7,4.6),(.3,1.55,4.0),t/D); return F.go(w,e,(0,1.42,1.6),42,[(m,True),(d,False)],ds=3.4)
def harp(m,p,yaw,q,v,play=True):
    k=dict((B1,B2,B3)[v]); a=round(.03*math.sin(q*9+v),2) if play else 0; m.merge(H(p,yaw,**k,wr=((-.17+a,1.46,.23),(.17+a,1.46,.23)),hands=(((.45,.8,.25),(.8,-.1,-.5)),((-.45,.8,.25),(-.8,-.1,-.5))),curl=.7,elb=((-1,-.6,.1),(1,-.6,.1)),hd=(a*2,.0),blink=1. if (q*1.2+v)%3<.2 else 0.)); R_=rot((0,1,0),yaw); bx(m,V(*p)+R_@V(a,1.572,.195),(.25,.046,.05),(.86,.88,.94),.008,R=R_,layer=FLAT,gloss=1.); bx(m,V(*p)+R_@V(a,1.572,.195),(.255,.018,.056),hexc('#d8402f'),.0,R=R_,layer=FLAT)
def harps(F,t,T,D):
    """the trio from behind, around one microphone"""
    w=F.world('radio'); m=Mesh(); d=Mesh(); drapes(m,1.); q=two(t); mic30(m,(0,.02,-1.35),1.42); [harp(m,(x,.02,z),math.pi+.30*x,q,i) for i,(x,z) in enumerate(((-.82,-.15),(0,.05),(.82,-.15)))]
    for i in range(6): o=V(-.75+.75*(i%3),1.60,-.42); ph=((t*1.2+i*.21)%1); L=np.linalg.norm(V(0,1.58,-1.3)-o); dart(d,[o,V(0,1.58,-1.3)],ph*1.4-.3,min(ph*1.4,L),.026)
    e=lerp((1.7,2.2,3.7),(.7,2.05,3.1),t/D); return F.go(w,e,(0,1.38,-.5),44,[(m,True),(d,False)],ds=4.4)
def harpclose(F,t,T,D):
    """close on the hands: a dry harmonica"""
    w=F.world('radio'); m=Mesh(); d=Mesh(); drapes(m,1.); q=two(t); harp(m,(0,.02,.1),.5,q,1); mic30(m,(.62,.02,.98),1.30,.13); R_=rot((0,1,0),.5); o=V(0,0,.1)+R_@V(0,1.58,.26); h=V(.62,1.45,.94)
    for i in range(4): ph=((t*1.3+i*.25)%1); L=np.linalg.norm(h-o); dart(d,[o,h],ph*1.3-.25,min(ph*1.3,L),.018)
    e=lerp((-.35,1.38,1.75),(-.15,1.38,1.65),t/D); return F.go(w,e,(.24,1.335,.35),28,[(m,True),(d,False)],ds=2.6)
def hall6(F,t,T,D):
    """the hallway: a cable runs under the door marked WOMEN"""
    w=F.world('door'); w.door.M=mat((-.60,0,.0)); d=Mesh(); T0=T-t; k=W('BATHROOM')-T0-.3 if 'bathroom' in kk else 1; p=curve([(6,.05,1.4),(2.2,.05,1.6),(.5,.05,1.0),(.12,.05,.12)],40); [dart(d,p,(t*5-i*1.4)-.6,min(t*5-i*1.4,7.4),.045) for i in range(int(t*4)+1)]; u=ss(k-.8,k+.2,t); e=lerp((2.6,1.5,4.9),(.05,1.62,2.0),u); return F.go(w,e,lerp((.7,1.2,0),(0,1.60,0),u),44,[(d,False)])
def record(F,t,T,D):
    w=F.world('stage5'); d=Mesh(); T0=T-t; R_=rot((0,1,0),.25*math.sin(t*.8)); c=V(-1.85,2.3,.6); k=W('and sells')-T0 if 'and sells' in kk else D*.5; g=hexc('#ffc93c'); R9=R_@rot((1,0,0),np.pi/2); sp=t*3.4
    lat(d,[(0,-.03),(1.7,-.03),(1.72,0),(1.7,.03),(0,.03)],c,(.16,.12,.18),64,R=R9,layer=FLAT,gloss=.9); [ring(d,c+R_@V(0,0,.035),r_,.008,R_@V(0,0,1),(.32,.27,.36),64) for r_ in np.linspace(.75,1.6,8)]; lat(d,[(0,.03),(.60,.03),(.60,.045),(0,.045)],c,hexc('#d8402f'),40,R=R9,layer=FLAT); bx(d,c+R_@(rot((0,0,1),-sp)@V(0,.36,.05)),(.30,.07,.01),(1,.95,.8),.0,R=R_@rot((0,0,1),-sp),layer=FLAT); bx(d,c+R_@(rot((0,0,1),-sp)@V(0,-.36,.05)),(.36,.05,.01),(1,.95,.8),.0,R=R_@rot((0,0,1),-sp),layer=FLAT); lat(d,[(0,.045),(.06,.045),(.06,.05),(0,.05)],c,(.1,.08,.1),16,R=R9,layer=FLAT)
    addtext(d,'No. 1',(2.45,2.75,.6),1.25*back(t/.35)+.001,Yl,depth=.2); n=int(1.0e6*ss(k,k+1.1,t)); 
    if t>k: addtext(d,(f'{n:,}'+('+' if n>=1e6 else '')),(2.45,1.45,.6),.74,(1,1,1),depth=.12); addtext(d,'copies',(2.45,.75,.6),.55,(1,1,1),depth=.09)
    r=np.random.default_rng(4)
    for i in range(46): u=((t*.5+r.random())%1); bx(d,(r.uniform(-5,5),5.4-5.4*u,r.uniform(-1.5,1.5)),(.12,.07,.01),[g,CY,hexc('#ff6a4a'),(1,1,1)][i%4],.0,R=rot(norm(r.normal(size=3)),t*5+i),layer=FLAT)
    e=lerp((-.4,2.5,8.2),(.3,2.4,7.6),t/D); return F.go(w,e,(.35,2.15,0),44,[(d,True)])
def shiny(F,t,T,D):
    """dry in the studio, then the door opens and the tiles answer"""
    g=s.gaps[2]; dr=g['t0']+g['door']-(T-t); w=F.world('door'); a=1.22*back((t-dr)/.5) if t>dr else 0; w.door.M=mat((-.60,0,.0),rot((0,1,0),-max(a,0))); d=Mesh(); 
    if t>dr+.1:
        if not hasattr(w,'pt'): w.pt=raysbox(V(-1.6,.1,-3.9),V(1.6,3.3,-.2),(.4,.9,-2.8),70,9,2)
        rays(d,w.pt,(t-dr)*6+2,.8,.034,CY,None if (t-dr)*6<20 else 60,jit=4)
        for i in range(10): r=np.random.default_rng(i); g_=norm(V(-.9+.2*i,r.uniform(-.35,.5),2.)); o=V(.1,1.5,-1.6); ph=((t*1.05+i*.23)%1); dart(d,[o,o+g_*5.],ph*4.6,ph*4.6+.75,.034)
    e=lerp((-.5,1.6,3.6),(.25,1.5,1.7),ss(dr-.3,dr+3.4,t)); return F.go(w,e,(.02,1.42,-.3),46,[(d,False)])
def queue(F,t,T,D):
    """musicians wait outside the bathroom"""
    w=F.world('door'); w.door.M=mat((-.60,0,.0)); m=Mesh(); d=Mesh(); q=two(t); X=[-1.35,-2.05,-2.75,-3.45]
    ck=round(max(0,math.sin(q*1.7)),1); m.merge(H((X[0],.02,.75),1.45,**B1,wr=((-.10,1.36,.30),(.28,.9,.1)),hands=(((.8,.25,.3),(0,-.3,1)),None),hd=(-.2*0,.35*ck),mouth=0.,lids=.4)); m.merge(H((X[1],.02,.70),1.35,**B2,wr=((-.16,1.06,.32),(.40,1.20,.22)),hands=(((.8,-.35,.2),(.1,0,-1)),((.2,.8,.2),(-.7,.2,-.6))),hd=(round(.3*math.sin(q*.9),1),0))); banjo(m,(X[1]+.25,1.04,.90),1.2); m.merge(H((X[2],.02,.72),1.5,**B3,wr=((-.16,1.0,.36),(.02,1.56,.24)),hd=(round(-.3*math.sin(q*.7),1),0),blink=1. if q%2.2<.25 else 0)); bass(m,(X[2]+.38,.02,.95),.9)
    m.merge(H((X[3],.02,.75),1.4,**dict(B1,col='#7a5cc8',skin='a',hair='long',haircol='#a04a2c'),wr=((-.12,1.2,.30),(.12,1.2,.30)),hd=(0,.1))); [bx(d,(.0,.10+.0*i,.1),(.0001,.0001,.0001),(1,1,1)) for i in range(1)]
    e=lerp((-.9,1.6,5.2),(-1.5,1.6,4.7),t/D); return F.go(w,e,(-1.35,1.25,0),46,[(m,True)],ds=5.)
def noroom(F,t,T,D):
    """the walls go away, one after another, and only the sound is left"""
    T0=T-t; k=W("didn't need a room")-T0 if "didnt need a room" in kk else D*.6; w=World(F.R); u=ss(k-.6,k+1.4,t); c=lerp((.30,.20,.24),(.05,.05,.13),u); w.kw=dict(DAY,bgA=tuple(c),bgB=tuple(c*.8),ds=6.,ambLo=(.32,.30,.52),ambHi=(.52,.48,.66)); w.light=dict(L=(-.4,.7,.7),center=(0,1,0),size=14); d=Mesh(); m=Mesh(); z=ss(0,.35,t); tile=hexc('#cfe9e2')
    f=lambda i: max(0.,1-ss(k-.5+.28*i,k-.1+.28*i,t))
    for i,(p,sz) in enumerate((((0,1.5,-1.6),(3.4,3.,.10)),((-1.7,1.5,0),(.10,3.,3.2)),((1.7,1.5,0),(.10,3.,3.2)),((0,-.05,0),(3.4,.10,3.2)))):
        q=f(i); 
        if q>.01: bx(m,V(*p)+V(0,3.5*(1-q)*(1 if i<3 else -1),0),sz,tile,.0,layer=105)
    q=f(1.5); 
    if q>.01: put(m,F.world('door').dm,(-.6,.0+3.5*(1-q),1.62),0)
    rays(d,raysbox(V(-1.6,.1,-1.5),V(1.6,2.9,1.5),(0,1.4,0),50,20,3),t*5,.7,.030,CY,None,jit=3) if t<k+1.4 else None
    if t>k: rr=1-.25*ss(k,D,t); ring(d,(0,1.45,0),1.15*rr,.055,(0,.0,1),CY,60,a0=t*2.6,a1=t*2.6+5.3); 
    e=lerp((2.6,2.3,6.0),(.6,1.7,5.4),t/D); return F.go(w,e,(0,1.45,0),44,[(m,True),(d,False)])
SH=[(0,drop),(W('The BBC')-.1,draped),(W('Every word')-.1,clean),(W('but music')-.1,closet),(W('So in 1926') -.1 if 'so in 1926' in kk else W('So in')-.1,patent),(W('You send')-.35,trick),(G(1)-.05,knob),(W("It's a volume")-.1,roomknob),(W('Twenty years')-.1,harps),(W('and his echoey')-.1 if 'and his echoey' in kk else W("is the women's")-.5,hall6),(W('The record')-.1,record),(G(2)-.05,harpclose),(G(2,'door')-1.0,shiny),(W('But you still')-.1,queue),(W('So what if')-.1,noroom)]
REEL=Reel(6,SH,[(W('The BBC')+.1,W('The BBC')+2.6,'London, 1920s','the first radio studios'),(W('Henry Round')-.05,W('Arthur West',end=True)+.7,'1926','Henry Round and Arthur West'),(W('in Chicago')-.05,W('in Chicago')+2.4,'Chicago, 1947','Bill Putnam')])
