"""Scene 9: the same room"""
from kk import *
import k2,k3,k8
from k6 import lx
s=S4(9); W=s.w; d_=s.d
MOOG=k3.MOOG; BUC=k3.BUC
SUIT_M=dict(fit='suit',col='#6a5a4a',col2='#33304f',shirt='#f4e6d0',tie='#b8332a',hair='short',haircol='#b8b0a8',skin='a',shoe='#241820'); SUIT_B=dict(fit='shirt',col='#3f7a6a',col2='#2f3350',hair='short',haircol='#8a8078',beard='#a8a098',skin='a',shoe='#241820')
THER=dict(fit='suit',col='#3a3f5a',col2='#2f3350',shirt='#f4e6d0',tie='#4a3a4a',hair='short',haircol='#f2f0ec',skin='a',shoe='#241820')
def halves(nm,c1,c2,f1,f2):
    def f(R):
        w=World(R); m=Mesh()
        for s_,c,cf in((-1,c1,f1),(1,c2,f2)):
            P,F,U=grid(lambda u,v:(s_*9.*(u if s_>0 else 1-u),6*v,-2.6+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U*2,col=hexc(c)); P,F,U=grid(lambda u,v:(s_*9.*(u if s_>0 else 1-u),0*u,-2.6+8*v),1,1); m.add(P,F[:,::-1],n=np.tile([0,1.,0],(4,1)),uv=U*2,col=hexc(cf),layer=6)
        bx(m,(0,3,-2.57),(.07,6,.06),(1,.97,.90),.0,layer=FLAT); bx(m,(0,.005,1.3),(.07,.02,8),(1,.97,.90),.0,layer=FLAT); w.add(m,sunmask=False); w.light=dict(L=(-.25,.70,.75),center=(0,1.2,0),size=11); w.kw={**DAY,'ambLo':(.34,.30,.50),'ambHi':(.52,.48,.62),'sunC':(1.10,1.0,.86),'ds':6.2,'vig':.3}; return w
    WORLDS[nm]=f
halves('half','#c8503f','#3f74ac','#a83c34','#2f5a90')
def step_(a): return dict(feet=((-.11,rd(.06*max(0,math.sin(a))),rd(.22*math.cos(a))),(.11,rd(.06*max(0,-math.sin(a))),rd(-.22*math.cos(a)))),wr=((-.27,.90,rd(-.20*math.cos(a))),(.27,.90,rd(.20*math.cos(a)))))
def cross(F,t,T,D):
    """both of them reach the line, and miss each other"""
    w=F.world('half'); m=Mesh(); q=two(t); u=q/D; P3(m,(-4.3+7.0*u,0,-1.0),math.pi/2,1.18,**MOOG,**step_(q*6.5)); P3(m,(4.3-7.0*u,0,1.1),-math.pi/2,1.18,**BUC,**step_(q*6.5+1)); e=ss(0,D,t); return F.go(w,lerp((0,2.2,7.6),(0,2.0,7.0),e),(0,1.25,0),42,[(m,True)])
def looked(F,t,T,D):
    """the 1964 convention again, with a magnifying glass"""
    w=F.world('ballroom'); m=Mesh(); d=Mesh(); q=two(t); k8.quilt(m,(0,0,.6)); k8.box4(m,(0,.83,.50)); P3(m,(0,0,-.25),0.,1.,**MOOG,hd=(rd(.2*math.sin(q*.9)),.05),wr=((-.26,.95,.22),(.26,.95,.22)))
    for i in range(7): x,z=((-3.6,.6),(-2.4,-1.2),(2.5,-1.1),(3.7,.4),(-1.9,2.0),(2.1,2.1),(4.9,-.8))[i]; k=k8.SUITS[i%4]; P3(m,(x,0,z),(.8,2.2,-2.0,-1.0,2.6,-2.6,-1.8)[i],1.,**k,hd=(rd(.15*math.sin(q*1.1+i)),0))
    a=W('looked')-.25; b_=W('there',0)-.1 if False else W('puts')-.1
    if T>a:
        u=T-a; k=pop(T,a); c=V(lerp(-2.6,2.6,.5-.5*math.cos(u*1.25)),1.55+.25*math.sin(u*2.1),3.1); q_=Mesh(); ring(q_,(0,0,0),.62,.06,(0,0,1),BRS,40); cyl(q_,(.45,-.45,0),(1.05,-1.05,0),.075,.09,hexc('#8a3f2a'),12,layer=FLAT); d.merge(q_,mat(c,None,k))
    e=ss(0,D,t); k=pop(T,b_); txt(d,'?',(0,2.55,1.0),.9,Yl,k); return bloom(F.go(w,lerp((-1.5,2.7,9.0),(1.2,2.4,8.0),e),lerp((0,1.6,-.5),(0,1.75,-.5),e),42,[(m,True),(d,False)]),.3)
def heard(F,t,T,D):
    """around 1968 somebody mentions a man called Moog"""
    w=F.world('sf'); m=k1.bench2('B',t,8,-.45,.72); d=Mesh(); q=two(t); p=V(.55,0,1.25); P3(m,p,math.pi+.65,1.,**BUC,hd=(rd(.1*math.sin(q*1.5)),rd(-.08)),wr=((-.24,1.12,.36),(.26,1.05,.38))); k=pop(T,W('Moog')-.25)
    if k>.03:
        q_=Mesh(); [ico(q_,(x,y,-.1),r_,(1,.98,.93),3,layer=FLAT) for x,y,r_ in((-.55,0,.52),(.55,0,.52),(0,.30,.55),(0,-.22,.52),(-.95,-.05,.34),(.95,-.05,.34))]; c,J=cabinet('A'); G=Mesh(); G.merge(c); q_.merge(G,mat((0,-.28,.50),np.diag([1,1,.2]),.46)); m.merge(q_,mat((1.10,2.55,.35),rot((0,1,0),-.1),.72*k)); [ico(m,(.72-.05*i,1.95-.10*i,.9-.05*i),.07-.02*i,(1,.98,.93),2,layer=FLAT) for i in range(2)]; 
    k=pop(T,W('1968')-.1); txt(d,'1968',(-1.05,2.75,.3),.40,Yl,k); e=ss(0,D,t); return bloom(F.go(w,lerp((-.7,1.95,4.6),(.1,1.9,4.2),e),lerp((.2,1.65,0),(.2,1.75,0),e),42,[(m,True),(d,False)]),.3)
def ignored(F,t,T,D):
    """back to back, ten years"""
    w=F.world('half'); m=Mesh(); d=Mesh(); q=two(t); P3(m,(-1.15,0,.2),-math.pi/2+.15,1.25,**MOOG,hd=(rd(.12*math.sin(q*.8)),.02),wr=((-.02,1.14,.28),(.02,1.20,.25)),hands=(((.9,.2,.3),(0,-.2,1)),((-.9,.2,.3),(0,-.2,1)))); P3(m,(1.15,0,.2),math.pi/2-.15,1.25,**BUC,hd=(rd(.12*math.sin(q*.8+2)),.02),wr=((-.02,1.14,.28),(.02,1.20,.25)),hands=(((.9,.2,.3),(0,-.2,1)),((-.9,.2,.3),(0,-.2,1))))
    a,b_=W('IGNORED')-.1,W('years')+.15; y=1968+int(10*np.clip((T-a)/(b_-a),0,1)); q_=Mesh(); board3(q_,str(y),(0,0,0),.62,Yl); d.merge(q_,mat((0,3.15,.4),None,1.)); e=ss(0,D,t); return F.go(w,lerp((0,2.0,6.6),(0,2.0,5.9),e),lerp((0,1.6,0),(0,1.65,0),e),42,[(m,True),(d,False)])
def friends(F,t,T,D):
    """and then they turn around"""
    w=F.world('half'); m=Mesh(); d=Mesh(); q=two(t); tu=W('got to')-(T-t)-.3; u=float(ss(tu,tu+.7,q)); g=float(ss(tu+.7,tu+1.2,q)); y1=lerp(-math.pi/2+.15,math.pi/2+.25-2*math.pi*0,u); y2=lerp(math.pi/2-.15,-math.pi/2-.25,u); x=lerp(1.15,.62,u); sh=.05*math.sin(q*11)*(g>.95); H_=V(0,1.32+sh,.42)
    for sx,k,y in((-1,SUIT_M if False else MOOG,y1),(1,BUC,y2)): 
        p=V(sx*x,0,.2); hh=loc(p/1.,y,H_); hh=tuple(np.array(hh)/1.25); r_=(.27,.92,.10) if sx<0 else (-.27,.92,.10); tgt=tuple(np.round(lerp((.27,.92,.10),hh,g),2)); P3(m,p,y,1.25,**k,smile=.8*u,hd=(0,.03),wr=((-.27,.92,.10),tgt))
    if g>.5: [dart(d,[H_+V(math.cos(a)*.22,math.sin(a)*.22,.1),H_+V(math.cos(a)*(.40+.04*math.sin(t*8+i)),math.sin(a)*(.40+.04*math.sin(t*8+i)),.1)],0,9,.03,Yl) for i,a in enumerate(np.linspace(.3,2.84,6))]
    e=ss(0,D,t); return F.go(w,lerp((0,2.0,5.9),(0,1.9,4.8),e),lerp((0,1.6,0),(0,1.5,.1),e),42,[(m,True),(d,False)])
# ---- Stanford, 1991
SAND='#e8c088'; TILE='#c85a38'
def arcade(m,z,x0=-9.,n=7,dx=2.6,h=3.4):
    H_=[]
    for i in range(n): c=x0+dx*(i+.5); H_.append(shapely.union_all([shapely.box(c-.82,-.1,c+.82,1.65),shapely.Point(c,1.65).buffer(.82,24)]))
    g=trimesh.creation.extrude_polygon(shapely.box(x0,0,x0+dx*n,h).difference(shapely.union_all(H_)),.45); g.apply_translation((0,0,z-.45)); m.tm(g,col=hexc(SAND),layer=FLAT); bx(m,(x0+dx*n/2,h/2,z-2.6),(dx*n,h,.1),hexc('#a8794f'),.0,layer=FLAT); bx(m,(x0+dx*n/2,h+.05,z-.1),(dx*n+.4,.14,.8),hexc('#d0a468'),.01,layer=FLAT)
    for i in range(int(dx*n/.32)): x=x0+.32*(i+.5); cyl(m,(x,h+.16,z+.28),(x,h+1.05,z-1.5),.15,.15,np.array(hexc(TILE))*(1-.10*(i%2)),8,layer=FLAT)
    [m.add(*tube([(x0+dx*(i+.5)+.88*math.cos(a),1.65+.88*math.sin(a),z+.01) for a in np.linspace(0,np.pi,24)],.05,6)[:2],col=hexc('#d0a468'),layer=FLAT) for i in range(n)]
def palm(m,x,z,h=4.2):
    cyl(m,(x,0,z),(x+.15,h,z),.16,.11,hexc('#9a6a42'),9,layer=FLAT)
    for a in np.linspace(0,5.6,8): Pt,F_,N=tube(curve([(x+.15,h,z),(x+.15+.7*math.cos(a),h+.45,z+.7*math.sin(a)),(x+.15+1.35*math.cos(a),h-.15,z+1.35*math.sin(a))],8),.07,5); m.add(Pt,F_,N,col=hexc('#4f9a52'),layer=FLAT)
CROWD=[dict(fit='suit',col='#4a5f7a',col2='#2f3350',hair='short',haircol='#5d3230',skin='a'),dict(fit='shirt',col='#d8733f',col2='#33304f',hair='bald',haircol='#8a7a6a',skin='b'),dict(fit='dress',col='#8a5ab0',col2='#8a5ab0',hair='bun',haircol='#c8803f',skin='a'),dict(fit='tee',col='#e0b040',col2='#3a3a50',hair='short',haircol='#231a1a',skin='c'),dict(fit='suit',col='#7a5a3a',col2='#33304f',hair='short',haircol='#b8b0a8',skin='a'),dict(fit='shirt',col='#4f9a7a',col2='#33304f',hair='long',haircol='#5d3230',skin='d'),dict(fit='suit',col='#5a4a6a',col2='#2f3350',hair='short',haircol='#8a8078',skin='b')]
BX=[-3.15+.70*i for i in range(10)]; MI,BI=3,7
@world
def world_patio(R):
    w=World(R); m=Mesh(); m.add([(-14,0,-9),(14,0,-9),(14,0,9),(-14,0,9)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#d8b078'),layer=FLAT); [bx(m,(-13+2*i,.003,0),(.03,.006,18),hexc('#b88f5a'),.0,layer=FLAT) for i in range(14)]; [bx(m,(0,.003,-8+2*i),(28,.006,.03),hexc('#b88f5a'),.0,layer=FLAT) for i in range(9)]
    arcade(m,-2.6); bx(m,(0,6,-12),(50,16,.1),hexc('#5aa8d8'),.0,layer=FLAT,emis=1); palm(m,-6.6,-1.2,5.2); palm(m,6.9,-1.0,4.9); bx(m,(0,.16,-.75),(7.6,.32,.8),hexc('#a8794f'),.01,layer=6)
    for i,x in enumerate(BX):
        if i in(MI,BI): continue
        P3(m,(x,.32,-.75),(.0-x*.02),1.,**CROWD[(i*3)%7],smile=.5,hd=(0,0))
    for i in range(7):
        x=-2.7+.90*i
        if i==3: continue
        P3(m,(x,0,.35),-x*.02,1.,**CROWD[(i*2+1)%7],**SITK,smile=.5); bx(m,(x,.52,.28),(.44,.05,.40),(.9,.9,.88),.01,layer=FLAT); [cyl(m,(x+a*.19,0,.28+b_*.17),(x+a*.19,.5,.28+b_*.17),.015,.015,(.6,.6,.62),5,layer=FLAT) for a in(-1,1) for b_ in(-1,1)]
    w.add(m,sunmask=False); w.light=dict(L=(-.45,.75,.62),center=(0,1,0),size=11); w.kw={**DAY,'ambLo':(.44,.44,.62),'ambHi':(.62,.62,.76),'sunC':(1.20,1.08,.88),'ds':6.2,'vig':.2}; return w
def chair(m,x,z): bx(m,(x,.52,z),(.44,.05,.40),(.9,.9,.88),.01,layer=FLAT); [cyl(m,(x+a*.19,0,z+b_*.17),(x+a*.19,.5,z+b_*.17),.015,.015,(.6,.6,.62),5,layer=FLAT) for a in(-1,1) for b_ in(-1,1)]
def tripod(m,c,yaw=0.): 
    [cyl(m,(c[0],1.45,c[2]),(c[0]+.42*math.cos(a),0,c[2]+.42*math.sin(a)),.025,.02,INKP,7,layer=FLAT) for a in(.5,2.6,4.7)]; k8.camera_(m,V(c[0],1.58,c[2]),rot((0,1,0),yaw),1.15)
def lineup(F,t,T,D):
    """a crowd getting in two rows, seen from behind the camera"""
    w=F.world('patio'); m=Mesh(); d=Mesh(); q=two(t); far=1.
    for i,k in((MI,SUIT_M),(BI,SUIT_B)): P3(m,(BX[i],.32,-.75),0.,1.,**k,smile=.6,hd=(rd(.12*math.sin(q*1.3+i)),0))
    P3(m,(0,0,.35),0.,1.,**THER,**SITK,smile=.4,hd=(rd(.06*math.sin(q)),0)); chair(m,0,.28)
    tripod(m,(1.0,0,4.3),math.pi); p=V(1.75,0,4.9); P3(m,p,math.pi+.35,1.,fit='tee',col='#e8562f',col2='#2f3350',hair='short',haircol='#231a1a',skin='c',wr=((-.30,rd(1.45+.12*math.sin(q*5)),.35),(.27,.95,.10)),hd=(rd(.12*math.sin(q*1.5)),0))
    for tt,i,nm in((W("Moog's")-.05,MI,'Moog'),(W('Buchla',1)-.1,BI,'Buchla')):
        k=pop(T,tt)
        if k>.03: x=BX[i]; bob=.05*math.sin(t*5); txt(d,nm,(x,2.90+bob,-.7),.36,Yl,k); cyl(d,(x,2.68+bob,-.7),(x,2.42+bob,-.7),.10,.005,Yl,14)
    k=pop(T,W('1991')-.1); k=k if T<W("Moog's")-.4 else 0.; 
    if k>.03: q_=Mesh(); board3(q_,'Stanford, 1991',(0,0,0),.40,Yl); d.merge(q_,mat((0,3.15,-.3),None,k))
    f=float(ss(W("Moog's")-1.2,W("Moog's")+.6,T)); e=ss(0,D,t); return F.go(w,lerp(lerp((2.6,2.3,9.2),(2.1,2.1,8.2),e),(-.35,1.8,4.05),f),lerp((.2,1.35,-.5),(.0,1.70,-.7),f),42,[(m,True),(d,False)])
@world
def world_lawn(R):
    w=World(R); m=Mesh(); m.add([(-14,0,-14),(14,0,-14),(14,0,6),(-14,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#d8b078'),layer=FLAT); bx(m,(0,.02,-9),(28,.04,7),hexc('#7ab860'),.0,layer=FLAT); [bx(m,(-13+2*i,.003,0),(.03,.006,18),hexc('#b88f5a'),.0,layer=FLAT) for i in range(14)]; bx(m,(0,6,-14),(60,18,.1),hexc('#5aa8d8'),.0,layer=FLAT,emis=1); arcade(m,-11.5,-9.1); palm(m,-4.6,-7.5,4.6); palm(m,5.2,-8.0,5.0); [ico(m,(x,.35,-6.4),(.7,.55,.6),hexc('#4f9a52'),2,layer=FLAT) for x in(-7,-2.6,2.4,7.2)]
    for i,x in enumerate((-1.8,-.9,.9,1.8)): P3(m,(x,0,.35),math.pi,1.,**CROWD[(i*2+1)%7],**SITK); chair(m,x,.42)
    tripod(m,(.35,0,-4.0),0.); P3(m,(-.35,0,-4.5),.1,1.,fit='tee',col='#e8562f',col2='#2f3350',hair='short',haircol='#231a1a',skin='c',wr=((-.27,.95,.10),(.35,1.42,.38)),smile=.5)
    w.add(m,sunmask=False); w.light=dict(L=(-.45,.75,.45),center=(0,1,-1),size=11); w.kw={**DAY,'ambLo':(.44,.44,.62),'ambHi':(.62,.62,.76),'sunC':(1.20,1.08,.88),'ds':6.2,'vig':.2}; return w
KB=[(0,.25),(.7,.25),(1.15,.50),(2.0,.50),(2.35,.45),(2.9,.80),(3.6,.80),(4.0,.25),(5.2,.25)]
def slow_(T): x=np.linspace(-.18,.18,9); return float(np.mean([np.interp(T+a-d_['ther'],[k[0] for k in KB],[k[1] for k in KB]) for a in x]))+.014*math.sin(T*32)
def oldman(F,t,T,D):
    """the man in the front row lifts his hands"""
    w=F.world('lawn'); m=Mesh(); d=Mesh(); q=two(t); a=W('invented',1)-.2 if s.key.count('invented')>1 else W('THEREMIN')+.2; u=float(ss(a,a+.9,q)); kt=pop(T,a-.5,.35); chair(m,0,.42); kk_=dict(SITK); hr=lerp((.20,.74,.30),(.34,1.22,.42),u); hl=lerp((-.20,.74,.30),(-.40,1.05,.44),u); kk_['wr']=(tuple(np.round(hl+V(0,.03*math.sin(q*2),0),2)),tuple(np.round(hr+V(0,.03*math.sin(q*2+1),0),2))); P3(m,(0,0,.35),math.pi,1.,**THER,**kk_,hd=(0,.02))
    if kt>.03: k3.theremin(m,(0,1.0*min(kt,1.),-.62),.85*kt,math.pi+0.0,False); cyl(m,(0,.0,-.62),(0,.9*min(kt,1),-.62),.03,.03,INKP,8,layer=FLAT)
    k=pop(T,W('95')-.1); k=k if T<W('His name')-.2 else 0
    if k>.03: q_=Mesh(); board3(q_,'95 years old',(0,0,0),.26,Yl); d.merge(q_,mat((0,2.05,.2),None,k))
    e=ss(0,D,t); return F.go(w,lerp((1.0,2.0,4.9),(-.5,1.75,3.5),e),lerp((0,1.1,-.6),(0,1.15,-.5),e),42,[(m,True),(d,False)])
def handsair(F,t,T,D,only=None):
    """nothing around them but air"""
    t0=d_['ther']; w=F.world(only or 'indigo'); m=Mesh(); d=Mesh(); late=W('NOTHING')-.2; demo=t0-.1<T<t0+5.05; sing=T>W('sings')-.4; h=slow_(T) if T<t0+5.2 else (.42+.30*math.sin((T-W('You move'))*1.6) if T>W('You move')-.1 else .35); on=float(np.clip((T-t0)/.2,0,1)*np.clip((t0+5.1-T)/.35,0,1)) if T<W('You move')-.3 else float(ss(W('You move')-.2,W('You move')+.2,T))*.9
    c=V(0,1.0,0); k3.theremin(m,c,1.9,0.,True); rx=.76; ry=1.0+1.18; hx=rx+1.95-1.6*h; bighand(m,(hx,ry-.05,.25),(-.75,.55,-.1),(-1,-.25,.15),2.7,'a',.35,'#3a3f5a',arm=5.); lift=1.15+.25*math.sin(t*1.1); bighand(m,(-1.45,1.0+.52*lift,.15),(.35,.1,-.8),(0,-1,0),2.7,'a',.30,'#3a3f5a',left=True,arm=5.)
    if on>.02:
        for i in range(4): v=(t*.7+i/4)%1; ring(d,(rx,ry+.05,0),.12+1.6*v,.042*(1-v)*on,(0,.12,1),CY,54)
        X=np.linspace(-4.6,4.6,360); f=.7*2**(1.5*h); y=3.85+.30*on*np.sin(X*f*3.1-t*7*f**.5)*np.exp(-(X/4.4)**6); lx(d,np.c_[X,y,0*X-.9],.060,CY)
    return m,d,w
def ther(F,t,T,D):
    m,d,w=handsair(F,t,T,D); e=ss(0,D,t); return F.go(w,lerp((-.7,2.5,7.0),(.3,2.4,6.2),e),lerp((.1,2.15,0),(.15,2.25,0),e),42,[(m,True),(d,False)])
def merge_(F,t,T,D):
    """the line down the middle goes away"""
    f=W('NOTHING')-.25; u=float(ss(f,f+1.6,T)); e=ss(0,D,t); ey,tg=lerp((0,2.5,7.6),(0,2.35,6.3),e),lerp((0,2.2,0),(0,2.3,0),e)
    def one(nm): m,d,w=handsair(F,t,T,D,nm); k=pop(T,W('1920')-.1); k=k*(1-ss(W('picked')-.4,W('picked'),T).item()); txt(d,'1920',(-2.6,3.75,-.5),.62,Yl,k) if k>.03 else None; return F.go(w,ey,tg,42,[(m,True),(d,False)])
    b_=one('indigo')
    if u>=1: return b_
    a=one('brick'); H_,W_=a.shape[:2]; o=b_.astype(np.float32).copy(); hw=W_//2; o[:,:hw]=a[:,:hw]*(1-u)+b_[:,:hw]*u; lw=max(2,W_//240); k=1-u; o[:,hw-lw//2-1:hw+lw//2+1]=o[:,hw-lw//2-1:hw+lw//2+1]*(1-k)+np.array([255,247,230])*k; return np.clip(o,0,255).astype(np.uint8)
SH=[(0,cross),(W("It'd")-.12,looked),(W('He said')-.14,heard),(W('and then')-.10,ignored),(W('After')-.14,friends),(W('But here')-.14 if 'here' in s.key and False else W("But here's")-.14,lineup),(W('And in the front')-.14,oldman),(d_['ther']-.35,ther),(W('So way')-.14,merge_)]
LAB=[(W('Leon')-.05,W('Leon')+2.6,'Leon Theremin','inventor of the theremin')]
REEL=R4(9,SH,LAB)
