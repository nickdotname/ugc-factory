"""Scene 2: You don't have to be sick"""
from v3 import *
s=S3(2); W=s.w
def page_shapes(m,k0=0):
    for i,(x,z,kd) in enumerate(((-1.55,-.55,'spiral'),(-.62,.45,'cobweb'),(.72,-.5,'tunnel'),(1.62,.45,'honeycomb'))):
        q=Mesh(); 
        if kd=='tunnel': tunnel_d(q,depth=0.,rows=4)
        else: q=shape(kd,1.)
        m.merge(q,mat((x,.115,z),rot((1,0,0),-np.pi/2),.42))
def book(F,t,T,D):
    """an old book, a quill, and page after page of the same drawings"""
    w=F.world('desk0'); q=two(t); m=Mesh(); d=Mesh()
    for i in range(3):
        u=np.clip((t-.35-1.05*i)/.75,0,1); u=u*u*(3-2*u)
        if 0<u<1:
            a=np.pi*u; P,F_,U=grid(lambda x,z:(2.3*x*np.cos(a+.35*np.sin(np.pi*u)*(x-.5)),.13+2.3*x*np.sin(a+.35*np.sin(np.pi*u)*(x-.5)),(z-.5)*3.0),14,1); m.add(P,F_[:,::-1],col=(.99,.94,.80),angle=80,layer=FLAT)
    tip=V(1.60+.16*math.cos(q*5),.14,.42+.10*math.sin(q*7)); page_shapes(d); up=norm(V(.55,1.,.35)); P,F_,N=tube([tip,tip+up*.9],[.012,.030],8); m.add(P,F_,N,col=(.95,.90,.8),layer=FLAT); P,F_=loft(curve([tip+up*.75,tip+up*1.5+V(.08,0,0),tip+up*2.3+V(.25,-.05,0)],14),np.interp(np.linspace(0,1,len(curve([(0,0,0),(1,0,0),(2,0,0)],14))),[0,.3,.7,1],[.03,.22,.20,.02]),.02,(0,.3,1),12); m.add(P,F_,col=(1,.98,.95),layer=FLAT)
    bighand(m,tip+V(.42,.42,.40),(-.75,-.35,-.45),(-.3,-.9,.3),5.4,skin='d',curl=.75,sleeve='#3a4a68',arm=2.6)
    e=lerp((.2,4.7,4.0),(.75,3.7,3.2),eo(t/D)); return F.go(w,e,lerp((.05,.1,.15),(.5,.1,.1),t/D),42,[(m,True),(d,False)],ds=4.6)
@world
def world_desk0(R):
    w=World(R); m=Mesh(); m.add([(-7,0,-5),(7,0,-5),(7,0,5),(-7,0,5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-7,-5),(7,-5),(7,5),(-7,5)])*.22,col=(.72,.48,.40),layer=6)
    for sx in(-1,1): bx(m,(sx*1.22,.05,0),(2.44,.10,3.2),(.93,.86,.70),.02,layer=FLAT); bx(m,(sx*1.18,.085,0),(2.32,.05,3.05),(.99,.94,.80),.02,layer=FLAT); [m.add(*tube([(sx*(.30+.0)+ (0 if sx>0 else 0),.112,-1.25+.17*i),(sx*(.30+.55+.25*((i*7)%4)/3),.112,-1.25+.17*i)],.008,4)[:2],col=(.45,.36,.32),emis=2) for i in(0,1,2,13,14)]
    bx(m,(0,.02,0),(5.1,.05,3.4),hexc('#7a2f2a'),.02,layer=FLAT); lat(m,[(0,0),(.36,0),(.40,.30),(.22,.42),(.20,.55),(.26,.58),(0,.58)],(3.3,0,-1.4),hexc('#2f4a5a'),26,gloss=.8); lat(m,[(0,.56),(.18,.56),(0,.57)],(3.3,0,-1.4),(.08,.05,.12),20)
    lat(m,[(0,0),(.55,0),(.58,.06),(.12,.10),(.12,.16),(0,.16)],(-3.5,0,-1.3),hexc('#c9a24a'),30); lat(m,[(0,.1),(.16,.1),(.16,1.2),(0,1.2)],(-3.5,0,-1.3),(1,.96,.86),20); f=Mesh(); flame(f,(-3.5,1.45,-1.3),.30,.4); w.add(m); w.add(f,cast=False)
    w.kw={**DAY,'ambLo':(.34,.28,.44),'ambHi':(.56,.48,.58),'sunC':(1.05,.92,.76),'ds':5.,'TR':7.,'TP':(-3.3,1.9,-1.),'TC':(1.2,.85,.5)}; w.light=dict(L=(-.5,.8,.3),center=(0,0,0),size=14); return w
PUR=dict(fit='coat',col='#4a5a7a',col2='#3a3246',hair='short',haircol='#4a2c1c',skin='d',shoe='#2a1a20',shirt='#fff4de')
def hat(m,T,col='#3a2a34'): lat_=Mesh(); lat(lat_,[(0,.10),(.165,.10),(.170,.115),(.108,.125),(.104,.33),(.112,.36),(0,.365)],(0,0,-.02),hexc(col),30,layer=FLAT); lat(lat_,[(.110,.125),(.110,.165)],(0,0,-.02),hexc('#8a5a4a'),30,layer=FLAT); m.merge(lat_,T)
@world
def world_field(R):
    """a hill of long grass, and the sun"""
    w=World(R); m=Mesh(); hl=lambda x,z:.5*np.sin(x*.22+1)*np.cos(z*.17)-.012*z*z*(z<0)*.2; terrain(m,hl,-34,34,-40,12,70,hexc('#a8c85a'),107,uvs=.1); w.hl=hl; ridge(m,-39,-70,70,3.0,4.,8,hexc('#7fa8c0')); ridge(m,-37,-70,70,1.2,2.6,3,hexc('#6fae7a')); r=np.random.default_rng(8)
    for i in range(170): x,z=r.uniform(-9,9),r.uniform(-9,4.5); (tuft(m,x,hl(x,z),z,r.uniform(.16,.34),i,np.array(hexc('#d8c050'))*r.uniform(.85,1.1)) if abs(x)>.5 or z<-1 else None)
    for i in range(30): x,z=r.uniform(-8,8),r.uniform(-7,3.5); y=hl(x,z); (cyl(m,(x,y,z),(x,y+.30,z),.012,.012,(.3,.55,.25),5),ico(m,(x,y+.32,z),(.07,.035,.07),hexc(['#ffffff','#d8402f','#7a5cc8'][i%3]),1,layer=FLAT))
    for x,z,k in((-9,-16,1.1),(12,-20,1.4),(-15,-24,1.5)): y=hl(x,z); cyl(m,(x,y-.2,z),(x,y+1.6*k,z),.22*k,.16*k,hexc('#7a4a34'),9); [ico(m,(x+a*k,y+2.3*k+b_*k,z),1.0*k,np.array(hexc('#5f9a50'))*c,2,angle=22) for a,b_,c in((-.7,0,1),(.7,.1,.95),(0,.7,1.1))]
    ico(m,(1.6,9.0,-38.5),(2.5,2.5,.3),(1.,.94,.66),4,emis=2); [ring(m,(1.6,9.0,-38.8),3.3+.9*i,.09,(0,0,1),np.array((1.,.93,.70))*(.98-.03*i),60) for i in range(2)]; [cloud(m,(-20+19*i,12+1.2*(i%2),-37),3.2,i+5,(1.,.97,.92)) for i in range(3)]
    w.add(m); w.kw={**DAY,'bgA':hexc('#ffe9b8'),'bgB':hexc('#6fc0ea'),'ds':7.,'fade':60.,'sunC':(1.18,1.08,.86)}; w.light=dict(L=(.10,.50,-.86),center=(0,1,-2),size=26); return w
def wave(q): a=math.sin(q*6.0); return a
def field(F,t,T,D):
    """from behind: he faces the sun"""
    w=F.world('field'); q=two(t); m=Mesh(); T0=T-t; y=w.hl(0,0); up=ss(W('and waves')-T0-1.0,W('and waves')-T0,q); wr=lerp((.28,.88,.10),(.10,1.60,.36),up); P3(m,(0,y,0),math.pi,**PUR,wr=((-.28,.88,.10),tuple(rd(v) for v in wr)),hd=(0,-.10)); hat(m,mat((0,y,0))@mat((0,1.625,-.035),rot((0,1,0),math.pi)@rot((1,0,0),-.10)))
    for i in range(5): x=-6+(t*1.3+i*2.7)%13; ico(m,(x,4.4+.5*i%2+.2*math.sin(t*6+i),-12),(.10,.03,.04),(.25,.2,.3),1,layer=FLAT)
    e=lerp((-.9,1.5,4.6),(-.45,1.75,3.0),eo(t/D)); return F.go(w,e,lerp((.3,1.9,-3),(.25,2.1,-3),t/D),44,[(m,True)])
def facesun(F,t,T,D):
    """close from the front: eyes shut, the hand goes slowly back and forth and its shadow with it"""
    w=F.world('field'); q=two(t); m=Mesh(); y=w.hl(0,-1); a=wave(q*.8); fc=rot((0,1,0),0); 
    P3(m,(0,y,-1),0,**PUR,wr=((-.28,.88,.10),(rd(.02+.10*a),1.56,.33)),hands=(None,((-.12-.25*a,1.,.05),(0,-.05,-1))),curl=(.3,.05),elb=((-.8,-.7,-.35),(1.,-.5,.2)),hd=(0,-.10),blink=1.,smile=.25,mouth=.1); hat(m,mat((0,y+1.625,-1+.035),rot((1,0,0),-.10)))
    e=lerp((.75,1.62,1.05),(.52,1.60,.75),t/D); return F.go(w,e,(0,1.60+y,-1),38,[(m,True)],ds=3.,mott=2.,bgA=hexc('#ffe9b8'))if False else golit(F,w,e,(0,1.60+y,-1),38,[(m,True)],ds=3.,mott=2.)
def golit(F,w,e,at,f,ex,L=(.30,.42,.85),**k): l=w.light; w.light={**l,'L':L}; im=F.go(w,e,at,f,ex,**k); w.light=l; return im
def lidglow(F,t,T,D):
    """what he sees: sunlight through eyelids, and slow swirls. Nothing here blinks"""
    w=voidw(F,vig=.5); d=Mesh(); g=.55+.45*ss(0,1.,t); k=ss(W('sees')-(T-t)-1.2,W('patterns')-(T-t)+.2,t); n=512; y,x=np.mgrid[0:n,0:n]; x=(x/n*2-1)*1.78; y=1-y/n*2; base=np.array((.50,.12,.10))*(1.05-.35*np.hypot(x*.6,y))[...,None]+np.array((.16,.06,.0))*np.exp(-((x-.5)**2+(y-.5)**2)*1.2)[...,None]; col=base*g
    for i,(cx,cy,r,m_,sg) in enumerate(((-.75,.15,.95,3,1),(.85,-.10,1.05,4,-1),(.05,.75,.62,2,1),(.0,-.95,.60,3,-1))):
        R_=np.hypot(x-cx,y-cy)+1e-5; th=np.arctan2(x-cx,y-cy); f=np.cos(m_*th+sg*5.*np.log(R_/r+.02)+sg*t*.9+i); a=aa(f-.1+.9*(1-k),.35)*np.clip((1-R_/r)/.35,0,1)*np.clip(R_/.08,0,1)*k; col=col*(1-.85*a[...,None])+PK*(.85*a[...,None])
    F.paint(MISC,u8(col)); backdrop(d,-5.,MISC,w=9.6,h=5.4); im=F.go(w,(.10*math.sin(t*.6),.05*math.cos(t*.5),.9),(.05*math.sin(t*.6),0,-5),46,[(d,False)],sun=False); return fm.fade(im,ss(-.1,.35,t))
def sign(F,t,T,D):
    """please don't"""
    w=F.world('field'); q=two(t); m=Mesh(); u=float(eo(t/.32)); y=lerp(-1.6,0,u).item()+.02*math.sin(q*3); wob=.05*math.sin(q*5)*math.exp(-t*1.2); R_=rot((0,0,1),-.04+wob); c=V(.0,2.0+y,2.0)
    board(m,c,'',2.7,1.25,R_=R_,col='#ffd63d',frame='#3a2a34',lines=['PLEASE',"DON'T"],size=.42); bx(m,c+R_@V(0,-1.3,-.06),(.14,1.6,.08),hexc('#a8704a'),.01,R=R_,layer=FLAT); bighand(m,c+R_@V(.02,-1.02,.10),(-1,.12,0),(0,0,-1),3.6,skin='b',curl=.95,sleeve='#2f8f8a',arm=3.)
    return F.go(w,(.1,1.95,6.2),(.0,1.85,0),38,[(m,True)],ds=4.) if False else golit(F,w,(.1,1.95,6.2),(.0,1.85,0),38,[(m,True)],L=(-.4,.6,.7),ds=4.)
def unplug(F,t,T,D):
    """a party strobe on a stage; somebody pulls the plug before it can do anything"""
    w=F.world('fern'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=W('nothing')-T0-.15; u=ss(k,k+.30,t); on=.0+1.*(1-ss(k+.1,k+.8,t))*ss(0,.8,t)
    c=V(-1.7,0,0); bx(m,c+V(0,.35,0),(1.5,.12,1.0),hexc('#3a3246'),.03,layer=FLAT); [cyl(m,c+V(a,.0,b_),c+V(a,.35,b_),.06,.06,hexc('#2a2430'),10) for a in(-.6,.6) for b_ in(-.35,.35)]; bx(m,c+V(0,1.05,-.05),(1.7,1.25,.75),hexc('#4a4a66'),.08,layer=FLAT); bx(m,c+V(0,1.05,.34),(1.45,1.0,.06),(.82,.85,.92),.04,layer=FLAT)
    lit=np.array((1.,.93,.70)); [bx(d,c+V((i-1)*.44,1.05,.385),(.36,.84,.03),lit*(.35+.60*on),.03,emis=2) for i in range(3)]; addtext(m,'STROBE',(c[0],1.80,.30),.24,Yl,depth=.05) 
    sk=V(2.7,1.15,-.9); bx(m,sk+V(0,0,-.05),(.95,1.15,.10),(1,.97,.90),.04,layer=FLAT); [bx(m,sk+V(a,.05,.01),(.09,.26,.03),(.15,.1,.15),.0,layer=FLAT) for a in(-.16,.16)]; bx(m,sk+V(0,-1.3,-.08),(.2,1.8,.08),hexc('#c9a24a'),.0,layer=FLAT)
    pl=sk+V(0,.05,.16)+V(.15,.12,1.5)*u; bx(m,pl+V(0,0,.12),(.46,.42,.26),hexc('#2a2430'),.05,layer=FLAT); [bx(m,pl+V(a,0,-.08),(.06,.18,.20),(.85,.82,.7),.0,layer=FLAT) for a in(-.16,.16)]
    P,F_,N=tube(curve([c+V(.8,.6,-.1),c+V(1.6,.08,.5),V(.8,.06,1.2),V(1.9,.10,.9),pl+V(-.1,-.75,.65),pl+V(0,-.1,.28)],50),.05,8); m.add(P,F_,N,col=hexc('#2a2430'),layer=FLAT)
    hp=pl+V(.25,.12,.16)+V(.9,.3,1.0)*(1-ss(k-.8,k-.25,t)); bighand(m,hp,(-.85,-.1,-.35),(-.35,-.2,.9) if False else (-.4,-.5,-.6),4.2,skin='c',curl=.7,sleeve='#d8402f',arm=2.8)
    e=lerp((.2,1.9,7.4),(.9,1.75,6.2),ss(0,D,t)); return F.go(w,e,lerp((.2,1.15,0),(.6,1.1,0),t/D),42,[(m,True),(d,False)],TR=3.4 if on>.02 else 0.,TP=(-1.7,1.1,1.3),TC=tuple(np.array((.95,.85,.55))*on),ds=5.)
def _bricks():
    r=np.random.default_rng(2); L=[]
    for j in range(22):
        for i in range(-1,24): x=-4+.36*i+(.18 if j%2 else 0); y=.32+.165*j; L.append((x,y,r.random()))
    return L
BR=_bricks()
def bricks_on(d,u,z=-2.385,c=(-.3,1.9)):
    for x,y,k in BR:
        a=np.hypot(x-c[0],(y-c[1])*1.2)+k*.6
        if a>u: continue
        g=float(back(np.clip((u-a)/.45,0,1))); w_,h_=.165*g,.070*g; quad(d,[(x-w_,y-h_,z),(x+w_,y-h_,z),(x+w_,y+h_,z),(x-w_,y+h_,z)],PK*(.82+.18*k) if k>.35 else PK2)
CUP=lambda m,p: (lat(m,[(0,0),(.028,0),(.042,.06),(.038,.06),(.026,.008),(0,.008)],p,(1,.98,.92),18,layer=FLAT),lat(m,[(0,.05),(.038,.05)],p,hexc('#8a4a24'),18,layer=FLAT),m.add(*tube(curve([V(*p)+V(.038,.05,0),V(*p)+V(.066,.040,0),V(*p)+V(.034,.018,0)],8),.006,6)[:2],col=(1,.98,.92),layer=FLAT))
def granny(m,q,sip=0.,hd=0.,**k):
    p=(-.35,.02,-.50); y=.92+.33*sip; z=.34-.12*sip; seated(m,p,.35,**GRAN,**{**dict(smile=.3,wide=.35),**k},wr=((-.20,.74,.30),(rd(.10-.07*sip),rd(y),rd(z))),hands=(((.1,-.1,1),(0,-1,0)),((-.75,.25,.35),(-.35,0,-1))),curl=(.3,.75),hd=(rd(hd),rd(-.04+.10*sip))); lap(m,p,.35)
    R_=rot((0,1,0),.35); c=V(*p)+R_@V(rd(.10-.07*sip)-.075,rd(y)+.015,rd(z)+.065); CUP(m,c)
def tea(F,t,T,D):
    """pink bricks grow over her wallpaper. She looks, and has another sip"""
    w=F.world('sitting'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; bricks_on(d,ss(.2,D,t)*5.6); lk=ss(.9,1.4,q)*(1-ss(2.2,2.6,q)); sp=ss(2.3,2.8,q); granny(m,q,sp,hd=-.9*lk+.1,wide=.35+.5*lk,look=rd(-.6*lk,1),up=rd(.8*lk,1),blink=1. if 3.0<q<3.3 else 0.)
    e=lerp((1.7,1.75,3.4),(1.15,1.65,2.7),t/D); return F.go(w,e,lerp((-.1,1.45,-1),(-.15,1.35,-.8),t/D),44,[(m,True),(d,False)])
NP=492
@world
def world_crowd(R):
    w=stage(R,'#4a2f66','#553874',(.52,.40,.62)); m=Mesh(); r=np.random.default_rng(7); C=['#d8402f','#2f8f8a','#ffb52e','#7a5cc8','#e8697d','#3f7fd0','#f4ead8','#6fae5a']; SK=['a','b','c','d']; w.pp=[]; n=0
    from human import SKINS
    for j in range(17):
        for i in range(29):
            if n>=NP: break
            x=(i-14)*.42+(.21 if j%2 else 0)+r.normal()*.03; z=3.6-.42*j; c=hexc(C[r.integers(8)]); sk=np.array(SKINS[SK[r.integers(4)]]); h=r.uniform(.9,1.1); lat(m,[(0,0),(.12,0),(.13,.05),(.105,.30*h),(.05,.38*h),(0,.38*h)],(x,0,z),c,10,layer=FLAT); ico(m,(x,.47*h,z),.092,sk,2,layer=FLAT); ico(m,(x,.505*h,z-.02),(.10,.075,.10),hexc(['#3a2620','#e9e4da','#241818','#c8803f','#d8d4cc'][r.integers(5)]),2,layer=FLAT); w.pp.append((x,.47*h,z,r.random())); n+=1
    k=np.argsort([p[3] for p in w.pp]); w.hit=set(int(i) for i in k[:round(.63*NP)]); w.add(m); return w
def survey(F,t,T,D):
    """492 people, one small figure each. 63 in every hundred light up"""
    w=F.world('crowd'); d=Mesh(); T0=T-t; k=W('SIXTY-THREE')-T0-.1
    for i,(x,y,z,r_) in enumerate(w.pp):
        if i not in w.hit: continue
        a=pop(t,k+.10+1.0*((x+6)/12)+.25*r_,.35)
        if a<.04: continue
        c=V(x,y+.36+.02*math.sin(t*2+i),z+.02); g=.135*a; q=np.linspace(0,6.283,15)[:-1]; quad(d,[c+V(g*math.cos(b_),g*math.sin(b_),0) for b_ in q],PK); [quad(d,[c+V(g*rr*math.cos(b_),g*rr*math.sin(b_),.012*(j+1)) for b_ in q],cc) for j,(rr,cc) in enumerate(((.70,PL),(.42,PK),(.18,PL)))]
    txt(d,'63%',(0,4.35,-3.0),2.0,Yl,pop(t,k,.35)); u=ss(0,D,t); e=lerp((-1.6,3.4,7.0),(.0,5.4,9.6),u); return F.go(w,e,lerp((-.6,.6,1.2),(0,1.75,-.4),u),44,[(d,True)],ds=8.)
def painter(F,t,T,D):
    """inside her head: hardly anything comes down the wire, so someone paints the wall"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=W('and the brain')-T0-.5; wire(d,w,t,.15); u=np.clip((t-k)/(D-k-.2),0,1); a=q*4.
    F.paint(SHEET,u8(np.ones((NT_,NT_,3))*PLUM)); insheet(d,t); px=lerp(-2.2,1.2,u).item(); pol=shapely.geometry
    if not hasattr(w,'bk'):
        w.bk=[]; r=np.random.default_rng(5); rr=w.rm.buffer(-.10)
        for j in range(14):
            for i in range(20): x=-3.5+.40*i+(.20 if j%2 else 0); y=-.88+.235*j; (w.bk.append((x,y,r.random())) if rr.contains(pol.Point(x,y)) and rr.contains(pol.Point(x+.17,y+.09)) and rr.contains(pol.Point(x-.17,y+.09)) else None)
    for x,y,r_ in w.bk:
        f=-3.0+6.6*u+.45*math.sin(y*3+1) if t>k else -99
        g=np.clip((f-x-r_*.5)/.3,0,1)
        if g<=0: continue
        g=float(back(g)); quad(d,[(x-.18*g,y-.095*g,-3.02),(x+.18*g,y-.095*g,-3.02),(x+.18*g,y+.095*g,-3.02),(x-.18*g,y+.095*g,-3.02)],PK*(.80+.20*r_) if r_>.3 else PK2)
    st=.5*math.sin(a) if t>k else 0.; P3(m,(px,-1.02,-2.35),math.pi if t>k else .4,1.25,**{**WK,'hair':'cap'} if False else WK,wr=((-.28,.88,.10),(.22,rd(1.45+.22*st),.34)) if t>k else ((-.2,.95,.2),(.2,.95,.2)),hd=(0,-.25) if t>k else (rd(.5*math.sin(q*1.2)),-.2)); 
    if t>k: hp=V(px,-1.02,-2.35)+1.25*V(-.22,rd(1.45+.22*st),-.34); P,F_,N=tube([hp,hp+V(0,.55,-.12)],.025,6); m.add(P,F_,N,col=hexc('#c9a24a'),layer=FLAT); cyl(m,hp+V(-.16,.60,-.14),hp+V(.16,.60,-.14),.07,.07,PK,12,layer=FLAT)
    lat(m,[(0,0),(.15,0),(.18,.26),(0,.26)],(px+.65,-1.02,-1.9),(.8,.8,.86),18,layer=FLAT); lat(m,[(0,.27),(.165,.27)],(px+.65,-1.02,-1.9),PK,18,layer=FLAT)
    e=lerp((-1.0,1.1,13.4),(.1,1.0,9.4),ss(.4,D*.8,t)); return F.go(w,e,lerp((-.3,.6,0),(.1,.95,-1),ss(.4,D*.8,t)),42,[(m,True),(d,False)])
def define(F,t,T,D):
    """the word, spelled out on her wall"""
    w=F.world('sitting'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; bricks_on(d,5.6); granny(m,q,.0,hd=-.55,smile=.6,look=-.4,up=.5,blink=1. if 1.6<q<1.74 else 0.); a=W('hallucination')-T0-.05; b_=W('seeing something')-T0-.05; c=W("isn't there")-T0-.1
    c0=V(-1.10,2.52,-2.16); bx(m,c0,(3.05,1.42,.07),hexc('#8a4a34'),.02,layer=FLAT); bx(m,c0+V(0,0,.03),(2.88,1.25,.04),PLUM,.01,layer=FLAT,emis=2)
    txt(d,'hallucination',c0+V(0,.32,.06),.40,Yl,pop(t,a)); txt(d,'= seeing something',c0+V(0,-.10,.06),.255,Wt,pop(t,b_)); txt(d,"that isn't there",c0+V(0,-.40,.06),.255,Wt,pop(t,c))
    e=lerp((.1,1.85,3.3),(-.45,1.95,2.5),t/D); return F.go(w,e,lerp((-.7,1.80,-1.5),(-.85,1.98,-1.5),t/D),48,[(m,True),(d,False)])
KID=dict(fit='tee',col='#3f7fd0',col2='#d8402f',hair='bun',haircol='#7a3f2c',skin='d',shoe='#fff4de')
def anyone(F,t,T,D):
    """four people who feel fine, each with one"""
    w=F.world('ochre'); q=two(t); m=Mesh(); d=Mesh(); L=((-3.0,1.,dict(YOU,col='#6fae9a'),'spiral'),(-1.05,1.,dict(fit='shirt',col='#e8f0f4',col2='#4a3a50',hair='bald',haircol='#e9e4da',beard='#e9e4da',skin='d'),'honeycomb'),(.85,.72,KID,'cobweb'),(2.75,1.,dict(fit='uniform',col='#33498a',hair='cap',skin='b'),'tunnel'))
    for i,(x,sc,k,kd) in enumerate(L):
        t0=.25+.22*i; a=pop(t,t0,.4); bob_=.02*abs(math.sin(q*2+i)); look=ss(t0+.2,t0+.5,q); P3(m,(x,.0,0),.10*(1-i)*.6,sc,**k,up=rd(.9*look,1),wide=rd(.5*look,1),hd=(rd(.12*math.sin(q+i)),rd(-.16*look)),smile=.4,wr=((-.28,.86+.02*i,.10),(.28,.86,.10)) if i!=1 else ((-.12,.95,.24),(.14,.95,.24)),blink=1. if (q*1.0+i*.7)%2.6<.12 else 0.)
        if a>.04: floating(d,kd,(x,1.95*sc+.62+.05*math.sin(t*1.8+i*1.4),0),.48*a,t*.8+i,**({'w':.034} if kd=='cobweb' else {}))
    e=lerp((-1.0,1.7,7.6),(.4,1.65,6.7),t/D); return F.go(w,e,lerp((-.3,1.45,0),(.05,1.45,0),t/D),40,[(m,True),(d,False)],ds=6.)
SH=[(0,book),(W('In eighteen')-.1,field),(W('closes his')-.10,facesun),(W('And behind')-.55,lidglow),(W("Please")-.18,sign),(W('Flickering')-.12,unplug),(W('It also')-.15,tea),(W('In one survey')-.12,survey),(W("There's nothing")-.15,painter),(W("That's all")-.15,define),(W("You don't")-.12,anyone)]
REEL=R3(2,SH,[(W('eighteen nineteen')-.1,W('closes his')-.15,'1819','Jan Purkinje, a Czech scientist')])
