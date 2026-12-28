from kit import *
from timeline import S as TL
import worlds as wl, scene5
from scene6 import mic30, bass, banjo, knobm
from PIL import Image
s=TL[7]; W=s.w; G=s.g
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
LES=dict(fit='suit',col='#4f5f96',col2='#2e3550',hair='short',haircol='#4a2a1c',skin='a'); LLO=dict(fit='suit',col='#8a5a3a',col2='#4a3a50',hair='short',haircol='#241818',skin='d')
SITK=dict(hip=(0,.60,-.02),chest=(0,.98,.02),headp=(0,1.305,.05),feet=((-.11,0,.36),(.11,0,.36)),sit=1)
def bighand(m,p,fd,pn,sc,skin='d',curl=.3,sleeve='#5d3230',left=False,arm=3.2):
    """one hand at scale sc, palm centre at p, fingers along fd, palm facing pn; arm runs back out of frame"""
    from human import SKINS
    p,fd,pn=V(*p),norm(V(*fd)),V(*pn); pn=norm(pn-fd*(pn@fd)); x=np.cross(fd,pn)*(-1 if left else 1); sk=np.array(SKINS[skin]); g=handmesh(curl,.10); A_,F_=g.arr(); A_=A_.copy(); k=np.abs(A_[:,8:11]-np.array(SK)).max(1)<.02 if A_.shape[1]>11 else np.ones(len(A_),bool); A_[k,8:11]=sk; A_[~k,8:11]=np.clip(sk*1.22,0,1); R_=np.c_[x,fd,pn]; A_[:,:3]=A_[:,:3]@R_.T*sc+p; A_[:,3:6]=A_[:,3:6]@R_.T
    if left: F_=F_[:,::-1]
    m.v.append(A_.astype('f4')); m.f.append((F_+m.n).astype('u4')); m.n+=len(A_); b_=p-fd*.11*sc; P,F=loft([b_+fd*.02*sc,b_-fd*.05*sc],[.036*sc,.036*sc],[.030*sc,.030*sc],x,18); m.add(P,F,col=(1.,.95,.86),layer=FLAT); P,F=loft([b_-fd*.03*sc,b_-fd*.2*sc,b_-fd*arm*.3*sc],[.046*sc,.055*sc,.075*sc],[.040*sc,.05*sc,.07*sc],x,20); m.add(P,F,col=hexc(sleeve),layer=FLAT)
def bottles(m,x0,x1,y,z,r,sc=.30):
    n=int((x1-x0)/(.44*sc)); 
    for i in range(n): x=x0+.44*sc*i+r.normal()*.01; h=r.uniform(.8,1.1)*sc; c=[hexc(q) for q in ('#2f8f5a','#e0a030','#b8402f','#3f6fc0','#8fd0c8','#d8d0b8')][r.integers(6)]; q=sc; lat(m,[(0,0),(.13*q,0),(.14*q,.04*q),(.14*q,h*.55),(.05*q,h*.75),(.05*q,h),(0,h)],(x,y,z),c,12,gloss=.8); lat(m,[(.143*q,h*.15),(.143*q,h*.42)],(x,y,z),(.98,.93,.82),12)
@world
def world_tavern(R):
    w=World(R); m=Mesh(); r=np.random.default_rng(8); m.add([(-6,0,-3),(6,0,-3),(6,0,5),(-6,0,5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-6,-3),(6,-3),(6,5),(-6,5)])*.35,col=(.80,.58,.50),layer=6)
    P,F,U=grid(lambda u,v:(-6+12*u,4.2*v,-2.2+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#7a3550')); bx(m,(0,.52,-.05),(9,1.04,.6),hexc('#8a4a34'),.01); bx(m,(0,1.07,0),(9.2,.07,.80),hexc('#c07a44'),.02,layer=106); [bx(m,(x,.52,.27),(.86,.76,.04),hexc('#a85f3e'),.02) for x in np.arange(-4,4.1,1.)]; P,F,N=tube([(-4.6,.22,.42),(4.6,.22,.42)],.022,10); m.add(P,F,N,col=hexc('#e0b050'),gloss=1.)
    for y in (1.35,1.85,2.35): bx(m,(0,y,-2.05),(5.4,.05,.28),hexc('#5d3230'),.0); bottles(m,-2.6,2.6,y+.025,-2.05,r)
    bx(m,(0,1.85,-2.18),(5.5,1.6,.04),hexc('#93b8c8'),.0,layer=FLAT); [bx(m,(sx*2.76,1.9,-2.05),(.10,1.9,.32),hexc('#5d3230'),.0) for sx in(-1,1)]
    for x in (-1.7,0,1.7): cyl(m,(x,4.4,-.1),(x,2.9,-.1),.012,.012,(.15,.1,.15),6); lat(m,[(.30,2.62),(.07,2.86),(.05,2.92)],(x,0,-.1),hexc('#2f8f8a'),28); ico(m,(x,2.66,-.1),.09,(1.,.92,.65),2,emis=2)
    w.add(m); w.kw={**DAY,'ambLo':(.30,.26,.50),'ambHi':(.48,.40,.60),'sunC':(1.0,.88,.78),'ds':5.,'bgA':(.2,.1,.16),'bgB':(.2,.1,.16),'TR':6.,'TP':(.0,2.75,.6),'TC':(1.4,1.05,.62)}; w.light=dict(L=(-.45,.8,.6),center=(0,1,0),size=14); return w
def stool(m,x,z,a=0.): lat(m,[(0,.68),(.19,.68),(.20,.72),(.18,.76),(0,.77)],(x,0,z),hexc('#d8402f'),28,layer=FLAT); ring(m,(x,.70,z),.198,.012,(0,1,0),hexc('#e0b050'),32); cyl(m,(x,.0,z),(x,.68,z),.03,.03,(.7,.7,.76),10,gloss=1.); lat(m,[(0,0),(.20,0),(.18,.04),(0,.05)],(x,0,z),(.7,.7,.76),24); ring(m,(x,.26,z),.15,.012,(0,1,0),(.7,.7,.76),24); bx(m,(x+.12*math.cos(a),.775,z+.12*math.sin(a)),(.05,.012,.05),(1.,.95,.8),.0,layer=FLAT)
def beer(m,x,z): lat(m,[(0,0),(.045,0),(.048,.13),(0,.13)],(x,1.105,z),hexc('#ffb52e'),20,layer=FLAT); lat(m,[(0,.13),(.052,.128),(.054,.155),(.03,.165),(0,.165)],(x,1.105,z),(1,.98,.92),20,layer=FLAT); P,F,N=tube(curve([(x+.047,1.13,z),(x+.085,1.14,z),(x+.085,1.20,z),(x+.047,1.21,z)],10),.008,7); m.add(P,F,N,col=(.9,.93,.95),layer=FLAT)
def twomen(F,t,T,D):
    w=F.world('tavern'); m=Mesh(); q=two(t); [stool(m,x,.78) for x in (-1.5,-.48,.48,1.5)]; beer(m,-.55,-.06); beer(m,.62,-.06); T0=T-t; g=1. if t>W('he wants a sound')-T0-3 else 0.; a=round(math.sin(q*5)*.06,2)
    m.merge(H((-.48,.16,.80),math.pi-.22,**LES,**SITK,wr=((-.42,1.08+a,.34),(.38,1.10-a,.36)),hands=(((-.6,.5,.6),(.3,.4,-.8)),((.6,.5,.6),(-.3,.4,-.8))),hd=(round(-.25+.1*math.sin(q*1.3),1),0))); m.merge(H((.48,.16,.80),math.pi+.25,**LLO,**SITK,wr=((-.16,.92,.40),(.20,.92,.40)),hands=(((.2,-.1,1),(0,-1,0)),((-.2,-.1,1),(0,-1,0))),hd=(round(.4+.1*math.sin(q*1.7),1),0)))
    e=lerp((.9,1.75,4.6),(.15,1.65,3.2),ss(0,D,t)); return F.go(w,e,(0,1.38,-.3),42,[(m,True)])
def beeralps(F,t,T,D):
    """a tiny voice bounces between the peaks in the glass"""
    w=F.world('bar'); A=w.A; d=Mesh(); T0=T-t; k=W('shouting hello')-T0; pk=[V(-.12,.80,-.10),V(.16,.68,-.14),V(-.30,.56,-.06),V(.30,.52,-.02)]; o=A+V(-.16,.33,.24); q=two(t); wl.small_person(d,o-V(0,.11,0),.11,hexc('#ffcf57')); L_=[.0,.55,1.1,1.65,2.2,2.75]
    if t>k:
        c=o+V(.0,.16+.05*ss(0,1,t-k),.02); 
        for i in range(12):
            u=t-k-i*.42; 
            if u<0: continue
            p=pk[i%4]+A; pth=[o+V(0,.07,0),p+V(0,-.10,.10),pk[(i+1)%4]+A+V(0,-.12,.12),o+V(.05*(i%3),.10,.02)]; dart(d,pth,u*1.1-.22,u*1.1,.016*max(.35,1-.07*i))
        u=t-k; [d.merge(word3d('HELLO',.10*q_,o+V(x,y,.10),np.eye(3),np.array(CY)*b_,t)) for q_,x,y,b_,s_ in ((1.,.02,.17,1,.0),(.62,.30,.42,.85,.9),(.42,-.10,.58,.7,1.8),(.28,.22,.72,.6,2.6)) if u>s_ and u<s_+1.6]
    e=lerp((-.3,.92,2.9),(-.35,.78,1.9),ss(0,D,t)); return F.go(w,e,A+V(0,.60,-.1),34,[(d,False)],ds=3.)
def coasters(F,t,T,D):
    """one coaster slides up behind the other"""
    w=F.world('bar'); d=Mesh(); T0=T-t; k=W('playback head behind')-T0; u=ss(k-.3,k+.9,t); x1=lerp(3.05,2.15,u).item(); y=.02
    for x,col,tx in ((1.05,'#d8402f','RECORD'),(x1,'#2f8f8a','PLAY')):
        lat(d,[(0,0),(.46,0),(.47,.02),(.46,.05),(0,.05)],(x,y,.95),hexc('#f2dfb4'),44,layer=FLAT); ring(d,(x,y+.052,.95),.38,.014,(0,1,0),hexc(col),44); R_=rot((1,0,0),-np.pi/2); ms=Mesh(); addtext(ms,tx,(0,0,0),.15,hexc(col),depth=.01); d.merge(ms,mat((x,y+.055,1.0),R_))
    bighand(d,(x1+.42,.20,1.35),(-.75,-.12,-.65),(.1,-1,.1),5.6,'d',.45,'#8a5a3a',arm=2.6); e=lerp((1.7,2.0,3.6),(1.65,1.75,3.1),t/D); return F.go(w,e,(1.75,.12,.95),38,[(d,True)],ds=3.4,TP=(1.6,2.4,.6))
def gone(F,t,T,D):
    w=F.world('tavern'); m=Mesh(); a=9*eo(t/1.6)*1.; [stool(m,x,.78,(a if abs(x)<1 else 0)+x) for x in (-1.5,-.48,.48,1.5)]; beer(m,-.55,-.06); beer(m,.62,-.06); st=Mesh(); u=t/.5
    for sx in (-1,1): 
        if u<1.3: r=np.random.default_rng(3+sx); [ico(st,(sx*.48+r.normal()*.25+sx*t*1.5,.10+r.random()*.5,1.0+r.random()*.4),.13*(1-u/1.3)*r.uniform(.5,1.1),(1.,.92,.80),2,layer=FLAT) for i in range(9)]
    return F.go(w,(.15,1.65,3.2),(0,1.38,-.3),42,[(m,True),(st,False)])
# ------------------------------------------------ the tape, up close
@world
def world_tape7(R):
    w=World(R); m=Mesh(); m.add([(-16,0,-4.6),(16,0,-4.6),(16,0,7),(-16,0,7)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-16,-4.6),(16,-4.6),(16,7),(-16,7)])*.16,col=(.88,.62,.50),layer=6)
    c=hexc('#2f7f86'); [bx(m,q[0],q[1],c,.0) for q in (((-11.,5,-5),(12.,10,.5)),((11.,5,-5),(12.,10,.5)),((0,.9,-5),(10.,1.8,.5)),((0,8.6,-5),(10.,3.,.5)))]; fr=hexc('#fff0d2')
    for q in (((0,1.86,-4.7),(10.6,.22,.5)),((0,7.05,-4.74),(10.4,.24,.3)),((-5.05,4.4,-4.74),(.24,5.2,.3)),((5.05,4.4,-4.74),(.24,5.2,.3)),((0,4.4,-4.95),(.13,5.2,.12)),((0,5.4,-4.95),(10,.11,.12))): bx(m,q[0],q[1],fr,.02)
    terrain(m,lambda x,z:-1.5+.12*np.sin(x*.4)+0*z,-70,70,-150,-5.4,30,(.50,.80,.38),107,uvs=.08); ridge(m,-260,-300,300,-2,16,3,hexc('#8fb0d6')); [cloud(m,(x,y,-190),s_,i+70) for i,(x,y,s_) in enumerate(((-60,62,22),(48,74,26),(110,56,20)))]
    w.add(m); w.reel=[]
    for sx,ro in ((-1,1.45),(1,.95)):
        q=Mesh(); Rz=rot((1,0,0),np.pi/2); lat(q,[(0,0),(1.9,0),(1.9,.08),(0,.08)],(0,0,-.30),(.86,.88,.92),56,R=Rz,gloss=.7); lat(q,[(0,.08),(ro,.08),(ro,.46),(0,.46)],(0,0,-.30),hexc('#7a3f2c'),56,R=Rz)
        for k in range(3): a=k*2.094+.5; bx(q,(.95*np.cos(a),.95*np.sin(a),.22),(1.75,.34,.07),(.86,.88,.92),.02,R=rot((0,0,1),a))
        lat(q,[(0,0),(.42,0),(.42,.10),(0,.14)],(0,0,.22),hexc('#ffc93c'),24,R=Rz); ring(q,(0,0,.22),1.86,.05,(0,0,1),(.86,.88,.92),56); w.reel.append(w.add(q,M=mat((sx*5.6,2.55,.1))))
    w.kw={**DAY,'ambLo':(.40,.38,.60),'ambHi':(.62,.60,.72),'sunC':(1.12,1.02,.88),'bgA':hexc('#cdeefa'),'bgB':hexc('#3a93e6'),'ds':9.,'TR':12.,'TP':(1.,5.6,3.),'TC':(.9,.78,.55)}; w.light=dict(L=(-.4,.75,.75),center=(0,1.5,-1),size=30); return w
TY=1.55; XR=-1.7
def heads(m,t,x2=1.7,on=1.,rec=1.,pulse=0.):
    """the two blocks, and the tape sliding past them"""
    for x,col,k in ((XR,'#d8402f',rec),(x2,'#1aa7c4',on)):
        t_=trimesh.creation.extrude_polygon(Polygon([(-.62,0),(.62,0),(.62,1.9),(.34,2.25),(-.34,2.25),(-.62,1.9)]),1.0); m.tm(t_,col=(.52,.56,.68),T=mat((x,0,-.95)),angle=25,layer=FLAT); bx(m,(x,TY,.10),(.12,.95,.10),(.2,.16,.24),.0,layer=FLAT); bx(m,(x,.36,.08),(.86,.40,.06),hexc(col),.02,layer=FLAT); ico(m,(x,2.42,-.45),.17,np.array(hexc(col))*(1.35 if k>.5 else .45),2,emis=2 if k>.5 else 0,layer=FLAT)
    P,F,U=grid(lambda u,v:(-5.2+10.4*u,TY-.42+.84*v,.20+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#8a4a34'),layer=FLAT); bx(m,(0,TY+.44,.19),(10.4,.05,.05),hexc('#5d3230'),.0,layer=FLAT); bx(m,(0,TY-.44,.19),(10.4,.05,.05),hexc('#5d3230'),.0,layer=FLAT)
    for sx in (-1,1): x=sx*5.2; P,F,N=tube([(x,TY,.2),(x+sx*.1,TY+.2,.1)],.02,5); lat(m,[(0,0),(.22,0),(.22,2.2),(0,2.2)],(x,.0,.0),(.75,.76,.82),20,gloss=.8)
def spin(w,t,v=1.): w.reel[0].M=mat((-5.6,2.55,.1),rot((0,0,1),-t*1.5*v)); w.reel[1].M=mat((5.6,2.55,.1),rot((0,0,1),-t*2.2*v))
VT=1.7
def ontape(d,tx,u,x2,live=True,size=.62,v=VT,col=CY):
    """a word pressed on at the first block; when it reaches the second, a copy lifts off"""
    x=XR+v*u; 
    if u<-.35 or x>4.7: return
    if u<0: d.merge(word3d(tx,size,(XR-1.9*(-u/.35)*.6,TY+1.6*(-u/.35),1.6*(-u/.35)+.34),np.eye(3),col,0.,amp=0.)); return
    d.merge(word3d(tx,size*.92,(x,TY,.27),np.eye(3),np.array(col)*(.80 if x<x2 else .60),0.,amp=0.))
    if live and x>x2:
        p=(x-x2)/v; d.merge(word3d(tx,size*(1+.5*eo(p/1.2)),(x2+.9*p,TY+2.6*eo(p/1.4),.5+2.2*p),np.eye(3),col,p*2,amp=.05)) if p<1.5 else None
def machine(F,t,T,D):
    w=F.world('tape7'); spin(w,t); d=Mesh(); m=Mesh(); T0=T-t; heads(m,t); r_,p_=W('one part that records')-T0,W('then past another')-T0; k=t-r_; per=3.6
    for i in range(-1,5): ontape(d,'HELLO',t-.55-i*per+0*.5,1.7)
    if t>r_: addtext(d,'record',(XR,3.05,-.2),.52*back((t-r_)/.3),hexc('#ff6a4a'),depth=.1)
    if t>p_: addtext(d,'play',(1.7,3.05,-.2),.52*back((t-p_)/.3),CY,depth=.1)
    x=lerp(-1.6,.6,ss(0,D,t)).item(); return F.go(w,(x*.9,2.7,8.4),(x,2.0,0),42,[(m,True),(d,False)])
def moment(F,t,T,D):
    """from one block to the next: that gap is the echo"""
    w=F.world('tape7'); spin(w,t*.5); d=Mesh(); m=Mesh(); heads(m,t); T0=T-t; k=W('that moment is an echo')-T0+.5; v=3.4/max(k,1.5); u=t; x=XR+v*u
    if x<1.7: d.merge(word3d('HELLO',.66,(x,TY,.27),np.eye(3),CY,0.,amp=0.))
    else: p=(t-k); d.merge(word3d('HELLO',.66*(1+.7*eo(p)),(1.7+.3*p,TY+1.9*eo(p),.5+1.6*p),np.eye(3),CY,p*2,amp=.05)); burst(d,(1.7,TY,.4),p/.35,.8,11,w=.05)
    P,F_,N=tube([(XR,.62,.55),(min(x,1.7),.62,.55)],.045,7); d.add(P,F_,N,col=Yl,emis=2); [bx(d,(q,.62,.55),(.07,.34,.07),Yl,.0,layer=FLAT) for q in (XR,min(x,1.7))]
    e=lerp((-1.4,2.0,5.4),(.7,2.1,5.9),ss(0,k,t)); return F.go(w,e,(e[0]*.9,1.75,0),42,[(m,True),(d,False)])
def switch(F,t,T,D):
    """demo: one hello, then the second block comes on"""
    g=s.gaps[0]; T0=T-t; a=g['t0']+g['one']-T0; b_=g['t0']+g['two']-T0; w=F.world('tape7'); spin(w,t); d=Mesh(); m=Mesh(); v=3.4/.62; on=t>b_-.55; heads(m,t,1.7,1. if on else 0.); 
    ontape(d,'HELLO',t-a,1.7,False,v=v); 
    for i in range(2): ontape(d,'HELLO',t-b_-1.75*i,1.7,True,v=v)
    if t>b_-.55: burst(d,(1.7,2.42,-.3),(t-b_+.55)/.3,.5,10,w=.04)
    return F.go(w,(.1,2.5,7.6-.05*t),(.1,1.95,0),42,[(m,True),(d,False)])
def ruler2(F,t,T,D):
    """two inches of tape, then the time"""
    w=F.world('tape7'); spin(w,t); d=Mesh(); m=Mesh(); heads(m,t); T0=T-t; k=W('two inches apart')-T0; u=back((t-k+.1)/.4) if t>k-.1 else 0; [ontape(d,'HELLO',t-.2-i*2.2,1.7,v=2.4) for i in range(5)] if False else None
    if u>0: ruler(d,XR,1.7,.55+2.2*(1-u),.62,h=.52,n=17,big=8)
    if t>k+.3: addtext(d,'2 in',(0,.46,.76),.25*back((t-k-.3)/.3),(.16,.08,.12),depth=.03)
    v_=W('fifteen inches per second')-T0; [dart(d,[(-4.8,TY+.2*q,.34),(4.8,TY+.2*q,.34)],((t-v_)*5+q*1.7)%11-1.4,((t-v_)*5+q*1.7)%11,.04) for q in (-1,0,1)] if t>v_ else None
    eq(d,[('2 in',Or,W('two inches apart')),('÷',Wt,W('and the tape moves')),('15 in/s',Wt,W('fifteen inches')),('=',Wt,W('the echo takes')),('0.13 s',Yl,W('about an eighth'))],.66,(0,3.80,.2),T); e=lerp((.5,2.7,8.4),(0,2.75,7.9),t/D); return F.go(w,e,(0,2.3,0),42,[(m,True),(d,False)])
def bricks(d,z,h=5.,wd=13.,col='#c8603f'):
    bx(d,(0,-1.5+h/2,z),(wd,h,.6),hexc(col),.0,layer=100); n=int(h/.5)
    for i in range(1,n): bx(d,(0,-1.5+.5*i,z+.31),(wd,.05,.02),hexc('#f0c8a0'),.0,layer=FLAT)
    for i in range(n):
        for j in range(int(wd/1.2)): x=-wd/2+1.2*(j+.5*(i%2)); bx(d,(x,-1.25+.5*i,z+.31),(.05,.5,.02),hexc('#f0c8a0'),.0,layer=FLAT)
def seventyfive(F,t,T,D):
    """the number goes into the ruler: a wall outside, 75 feet away; then back to two inches"""
    w=F.world('tape7'); spin(w,t); d=Mesh(); m=Mesh(); st=Mesh(); heads(m,t); T0=T-t; k=W('a wall seventy')-T0; b_=W('in two inches')-T0; ruler(m,XR,1.7,.55,.62,h=.52,n=17,big=8); Z=-46.
    zz=lerp(-9,Z,ss(k-.5,k+.7,t)).item() 
    if t>k-.5: bricks(st,zz,8.,16.); 
    if t>W('seventy five feet')-T0: addtext(st,'75 ft',(0,2.7,Z+.6),3.6*back((t-W('seventy five feet')+T0)/.3),(1,1,1),depth=.5)
    if t>k: r_=Mesh(); ruler(r_,0,38,0,0,h=1.0,n=76,big=15,upto=ss(k-.2,k+.9,t)); st.merge(r_,mat((-1.2,-1.32,-7),rot((0,1,0),np.pi/2)@rot((1,0,0),-np.pi/2)))
    if t<k-.1: eq(d,[('1,125',Wt,0),('×',Wt,0),('0.13 s',Yl,W('Put that')),('÷',Wt,0),('2',Wt,0),('=',Wt,0),('?',Or,0)],.70,(0,3.75,.2),T)
    u=ss(k-.6,k+.3,t)*(1-ss(b_-.1,b_+.5,t)); 
    if t>b_: addtext(d,'2 in',(0,.46,.76),.25*back((t-b_)/.3),(.16,.08,.12),depth=.03)
    e=lerp((0,2.75,7.9),(1.6,4.0,-6.6),u); f=lerp((0,2.3,0),(-.3,1.2,-30),u); return F.go(w,e,f,42,[(m,True),(d,False),(st,True)])
def mount(d,z,sc=1.):
    r=np.random.default_rng(5); n=15; a=np.linspace(0,2*np.pi,n,endpoint=False); L=[]; 
    for y,R_ in ((-1.6,9.),(1.6,6.3),(4.6,4.0),(7.,2.1)): L.append(np.c_[R_*np.cos(a+.2*y)*r.uniform(.82,1.15,n),np.full(n,y)+r.normal(size=n)*.35,z+R_*np.sin(a+.2*y)*r.uniform(.82,1.15,n)])
    j=np.arange(n); k=(j+1)%n; P=np.concatenate(L+[[[.4,10.2,z]]]); F_=np.concatenate([np.r_[np.c_[i*n+j,(i+1)*n+j,i*n+k],np.c_[i*n+k,(i+1)*n+j,(i+1)*n+k]] for i in range(3)]+[np.c_[3*n+j,np.full(n,4*n),3*n+k]]); lo=F_[:4*n]; hi=F_[4*n:]; d.add(P,lo,col=hexc('#7a86b8'),angle=15); d.add(P,hi,col=(1.,1.,1.06),angle=15,layer=FLAT)
def slide(F,t,T,D):
    """the block moves along; out of the window, so does the mountain"""
    g=s.gaps[1]; T0=T-t; C=[g['t0']+c-T0 for c in g['c']]; Dl=g['d']; w=F.world('tape7'); spin(w,t); d=Mesh(); m=Mesh(); st=Mesh(); i=max([k for k,c in enumerate(C) if t>c-.75] or [0]); dl=lerp(Dl[max(i-1,0)],Dl[i],ss(C[i]-.75,C[i]-.15,t) if i else 1.).item(); X=lambda q:-3.4+1.1+5.6*(q-.133)/.467; x2=X(dl)+.0
    global XR; keep=XR; XR=-3.6; heads(m,t,x2); xr=XR; XR=keep; zm=lerp(-24,-120,(dl-.133)/.467).item(); mount(st,zm); bighand(m,(x2+.95,2.0,.05),(-.75,-.2,-.12),(-.3,-.2,-1) if False else (-.2,-.3,-1),5.2,'d',.5,'#8a5a3a',arm=3.)
    for k,c in enumerate(C):
        u=t-c; q=Dl[k]
        if -.02<u<q+.8:
            burst(d,(xr,TY,.5),u/.25,.55,10,w=.05); burst(d,(X(q),TY,.5),(u-q)/.3,.7,12,col=CY,w=.06)
            if u<q: f=u/q; x=lerp(xr,X(q),f).item(); dart(d,[(xr,TY,.45),(X(q),TY,.45)],(x-xr)-.9,x-xr,.085); zz=lerp(-6,zm+8,1-abs(2*f-1)).item(); dart(st,[(0,3.4,-6),(0,3.6,zm+8)],abs(zz+6)-9,abs(zz+6),.35)
        if u>q-.05 and u<1.5: addtext(d,f'{q:.2f} s',((xr+X(q))/2+.0,.62,1.0),.52*back((u-q+.05)/.2),Yl,depth=.09)
    return F.go(w,(.2,3.0,8.8),(.2,2.7,0),44,[(m,True),(d,False),(st,False)])
def further(F,t,T,D):
    """slide it on, then loop the echo back in"""
    w=F.world('tape7'); spin(w,t); d=Mesh(); m=Mesh(); st=Mesh(); T0=T-t; k=W('Then feed')-T0; q=ss(.1,1.6,t); x2=lerp(-.6,2.6,q).item(); global XR; keep=XR; XR=-3.2; heads(m,t,x2); xr=XR; XR=keep; mount(st,lerp(-34,-110,q).item())
    if t<k-.2: bighand(m,(x2+.95,2.0,.05),(-.75,-.2,-.12),(-.2,-.3,-1),5.2,'d',.5,'#8a5a3a',arm=3.)
    if t>k-.2:
        p=curve([(x2,2.5,-.3),(x2-.2,4.0,.4),((x2+xr)/2,4.7,.7),(xr+.2,4.0,.4),(xr,2.5,-.3)],60); u=ss(k-.2,k+.8,t); n=max(3,int(len(p)*u)); P,F_,N=tube(p[:n],.09,9); m.add(P,F_,N,col=hexc('#ffc93c'),gloss=1.,layer=FLAT); L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
        [dart(d,p+V(0,0,.12),((t-k)*4.5-i*2.2)%L-.9,((t-k)*4.5-i*2.2)%L,.10) for i in range(4) if t>k+.7]; per=1.3
        for i in range(8): a=t-k-.2-i*per; ontape(d,'HELLO',a,x2,True,v=5.8/per)
    else: ontape(d,'HELLO',t-.1,x2,True,v=2.4)
    return F.go(w,(0,3.1,8.8),(0,2.75,0),44,[(m,True),(d,False),(st,False)])
def alps(F,t,T,D):
    w=F.world('dwarf'); [setattr(o,'vis',False) for o in w.objs[1:]]; d=Mesh(); e=lerp((0,3.2,8.5),(0,3.7,6.5),t/D)
    for i,(x,y) in enumerate(((-.30,-.07),(.27,.05),(-.12,.14),(.40,.21),(-.40,.225),(.08,.265),(-.20,.30),(.26,.325))):
        u=t*1.45-i*.30; z=11+8*i; k=.84**i
        if u>0: d.merge(word3d('HELLO',1.75*back(u/.35),V(0,3.6,7)+V(x*z,y*z,-z),np.eye(3),np.array(CY)*(.4+.6*k)+np.array((.56,.70,.88))*(1-k)*.55,t))
    r=F.go(w,e,(0,6.0,-30),46,[(d,False)]); [setattr(o,'vis',True) for o in w.objs[1:]]; return r
# ------------------------------------------------ the small studio
@world
def world_memphis(R):
    """a thirty foot room cut open, on a street with nothing on the far side"""
    w=World(R); m=Mesh(); L=9.1; bx(m,(0,-.15,0),(L+.5,.3,5.4),hexc('#8a4a34'),.0); m.add([(-L/2,.01,-2.4),(L/2,.01,-2.4),(L/2,.01,2.4),(-L/2,.01,2.4)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(0,0),(9,0),(9,5),(0,5)])*.4,col=(.86,.92,.88),layer=5)
    P,F,U=grid(lambda u,v:(-L/2+L*u,3.2*v,-2.4+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=(.94,.88,.76)); 
    for i in range(13): bx(m,(-L/2+.36+.70*i,2.1,-2.36),(.62,1.6,.06),(.98,.94,.84) if i%2 else (.86,.80,.68),.02); 
    [bx(m,(-L/2+.36+.70*i+.31*0,2.1,-2.32),(.02,1.6,.02),(.5,.42,.38),.0) for i in range(13)]
    for sx in (-1,1): bx(m,(sx*(L/2+.12),1.6,0),(.24,3.4,5.0),hexc('#c8603f'),.0,layer=100)
    bx(m,(0,3.36,-.2),(L+.6,.28,5.2),hexc('#5d3230'),.0); mic30(m,(-1.0,.02,.15),1.36,.10); 
    q=Mesh(); bx(q,(0,.55,0),(1.0,.8,.5),hexc('#4a5a6e'),.03); [lat(q,[(0,0),(.22,0),(.20,.05),(0,.05)],(x,.72,.26),(.88,.9,.94),24,R=rot((1,0,0),np.pi/2)) for x in(-.24,.24)]; m.merge(q,mat((3.3,.0,-1.7))); 
    m.add([(-60,-.3,-30),(60,-.3,-30),(60,-.3,30),(-60,-.3,30)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-60,-30),(60,-30),(60,30),(-60,30)])*.12,col=(.42,.40,.62),layer=107)
    for i,x in enumerate(np.arange(-46,60,9.)): h=[5,8,6.5,9,5.5,7][i%6]; bx(m,(x,h/2-.3,-18-3*(i%2)),(8,h,5),hexc(('#4a4a86','#5d4a86','#3f5a8a')[i%3]),.0); [bx(m,(x-2.6+1.7*a,1.2+1.7*b_,-15.4-3*(i%2)),(.8,.9,.05),(1.,.85,.5) if (a*3+b_*5+i)%4==0 else (.28,.30,.55),.0,emis=2 if (a*3+b_*5+i)%4==0 else 0) for a in range(4) for b_ in range(int(h/1.9))]
    w.add(m); w.kw={**DAY,'ambLo':(.30,.30,.58),'ambHi':(.46,.48,.72),'sunC':(.70,.66,.80),'bgA':hexc('#7a5a9a'),'bgB':hexc('#2f2f6a'),'ds':9.,'TR':8.,'TP':(-.6,2.9,.8),'TC':(1.35,1.05,.66)}; w.light=dict(L=(-.35,.6,.8),center=(2,1,0),size=34); return w
def guitar(m,c,R_):
    q=Mesh(); t=np.linspace(0,2*np.pi,48,endpoint=False); r_=np.interp((t%(2*np.pi)),[0,.8,1.571,2.3,3.1416,4.0,4.712,5.5,6.2832],[.20,.17,.185,.17,.27,.25,.24,.17,.20]); sh=Polygon(np.c_[r_*np.cos(t)-.02,r_*np.sin(t)*.92]).buffer(.0); g=trimesh.creation.extrude_polygon(sh,.09); q.tm(g,col=hexc('#e0a050'),layer=FLAT); cyl(q,(.02,0,.09),(.02,0,.095),.055,.055,(.16,.1,.12),20,layer=FLAT); bx(q,(.42,0,.095),(.62,.05,.03),hexc('#5d3230'),.0,layer=FLAT); bx(q,(.79,0,.09),(.15,.08,.025),hexc('#3a2620'),.005,layer=FLAT); bx(q,(-.14,0,.095),(.03,.12,.02),hexc('#3a2620'),.0,layer=FLAT); [q.add(*tube([(-.14,-.018+.009*i,.112),(.74,-.018+.009*i,.112)],.0016,4)[:2],col=(.95,.95,.9),layer=FLAT) for i in range(5)]; m.merge(q,mat(c,R_))
EP=dict(fit='suit',col='#e8697d',col2='#2a2438',hair='short',haircol='#1c1418',skin='a')
def singer7(m,p,yaw,q,play=0.):
    a=round(.05*math.sin(q*11),2)*play; m.merge(H(p,yaw,**EP,wr=((-.42,1.24,.30),(.10,1.00+a,.34)),hands=(((-.3,.7,.6),(.5,.1,-.8)),((-.7,-.3,.5),(-.3,.2,-.9))),curl=(.8,.4),feet=((-.20,0,.05),(.18,.0,-.06)),hd=(0,round(-.08+.05*math.sin(q*5.5)*play,2)))); R_=rot((0,1,0),yaw); guitar(m,V(*p)+R_@V(.10,1.03,.20),R_@rot((0,0,1),2.72))
def studio30(F,t,T,D):
    """thirty feet of room, then a slap from far outside"""
    w=F.world('memphis'); m=Mesh(); d=Mesh(); T0=T-t; q=two(t); singer7(m,(-1.95,.02,.15),np.pi/2+.35,q); k=W('thirty feet long')-T0; b_=W('so that quick slap')-T0; X=14.; ruler(d,-4.55,4.55,-.02,2.80,h=.50,n=31,big=10,upto=eo((t-k+.2)/.5)) if t>k-.2 else None
    if t>k+.2: addtext(d,'30 ft',(0,.36,2.95),.0001+.62*back((t-k-.2)/.3),(1,1,1),depth=.1)
    u=ss(b_-.5,b_+.9,t); f=W('that was never there')-T0
    if t>b_-.4: # ghost wall: only an outline
        al=1.; z0,z1,y0,y1=-2.6,2.6,-.2,4.2; 
        for a,b2 in (((X,y0,z0),(X,y1,z0)),((X,y1,z0),(X,y1,z1)),((X,y1,z1),(X,y0,z1)),((X,y0,z1),(X,y0,z0))): dash(d,a,b2,.05,t)
        for y in (.9,2.,3.1): dash(d,(X,y,z0),(X,y,z1),.03,t)
        L=X+1; ph=((t-b_+.2)*26)%(2*L+12)
        for i in range(4): o=(i-1.5)*.28; dart(d,[(-1.0,1.5+o*.2,.15),(X,1.9+o,.1),(-1.2,1.6+o*.4,.2)],ph-4-abs(i-1.5)*.4,ph-abs(i-1.5)*.4,.11,CY if ph<L else CY2*1.2)
    e=lerp((0,1.9,12.2),(4.9,1.7,15.),u); return F.go(w,e,(lerp(0,4.9,u).item(),lerp(1.25,1.95,u).item(),0),42,[(m,True),(d,False)])
def dash(d,a,b_,r,t,n=None):
    a,b_=V(*a),V(*b_); L=np.linalg.norm(b_-a); n=n or max(3,int(L/.55)); o=(t*.5)%1
    for i in range(n+1):
        u0=(i-1+o)/n; u1=u0+.55/n; u0,u1=max(u0,0),min(u1,1)
        if u1>u0: P,F,N=tube([a+(b_-a)*u0,a+(b_-a)*u1],r,6); d.add(P,F,N,col=CY,emis=1)
BPM7=168.
def rocka(F,t,T,D):
    """close from behind; every hit comes straight back"""
    g=s.gaps[2]; T0=T-t; t0=g['t0']-T0+.1; w=F.world('memphis'); m=Mesh(); d=Mesh(); q=two(t); singer7(m,(-1.0,.02,.95),math.pi,q,1.); u=(t-t0); b_=60/BPM7; n=int(u/b_) if u>0 else -1; m.merge(H((1.15,.02,-.9),-.45,fit='shirt',col='#e8f0f4',col2='#4a3a50',hair='short',haircol='#7a3f2c',skin='d',wr=((-.16,1.0+.06*((n%2)),.36),(.02,1.56,.24)),hd=(.2,.05))); bass(m,(1.0,.02,-.52),-.35)
    for k in range(max(0,n-1),n+1):
        x=u-k*b_; 
        if 0<=x<b_*1.6: ring(d,(-1.0,1.45,.0),.25+x*4.2,.045*(1-x/(b_*1.6)),(0,0,1),CY,50); y=x-.13; ring(d,(-1.0,1.45,-.9),.2+max(y,.0)*3.8,.030*(1-x/(b_*1.6)),(0,0,1),CY2*1.2,50) if y>0 else None
    e=lerp((-.1,2.0,4.6),(-.75,1.9,4.0),t/D); return F.go(w,e,(-.45,1.40,-.8),42,[(m,True),(d,False)],ds=4.8)
# ------------------------------------------------ the dub desk
@world
def world_dub(R):
    w=World(R); m=Mesh(); teal=hexc('#1f6f78'); m.add([(-6,0,-4),(6,0,-4),(6,0,5),(-6,0,5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-6,-4),(6,-4),(6,5),(-6,5)])*.3,col=(.42,.55,.62),layer=6)
    P,F,U=grid(lambda u,v:(-6+12*u,4*v,-2.6+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=teal); 
    for sx in (-1,1): bx(m,(sx*2.3,1.5,-2.2),(1.15,2.3,.7),hexc('#3a2a3c'),.03); [lat(m,[(0,0),(r_,0),(r_*.9,.05),(r_*.3,-.02),(0,.0)],(sx*2.3,y,-1.84),(.75,.60,.36),30,R=rot((1,0,0),np.pi/2)) for y,r_ in((.95,.40),(1.85,.36),(2.40,.13))]
    ds=Mesh(); bx(ds,(0,0,0),(3.6,.18,1.15),hexc('#d8c8a0'),.02,layer=FLAT); bx(ds,(0,.10,0),(3.45,.03,1.02),hexc('#4a4460'),.01,layer=FLAT); w.dR=rot((1,0,0),.34); w.dc=V(0,.98,-.55); m.merge(ds,mat(w.dc,w.dR)); bx(m,(0,.44,-.75),(3.4,.88,.7),hexc('#8a4a34'),.02); 
    bx(m,(0,1.55,-1.55),(2.2,.9,.4),hexc('#4a5a6e'),.02); [lat(m,[(0,0),(.32,0),(.30,.05),(0,.05)],(x,1.62,-1.34),(.88,.9,.94),30,R=rot((1,0,0),np.pi/2)) for x in(-.5,.5)]
    w.add(m); w.kw={**DAY,'ambLo':(.12,.30,.42),'ambHi':(.22,.46,.54),'sunC':(.34,.62,.62),'bgA':(.05,.14,.20),'bgB':(.05,.14,.20),'ds':5.,'TR':5.,'TP':(.9,2.6,.3),'TC':(1.25,.92,.52)}; w.light=dict(L=(-.4,.8,.5),center=(0,1,0),size=14); return w
FC=['#d8402f','#ffc93c','#7fd069','#ff8a4a','#e8697d','#a98cf0','#3fc8e0','#fff0d2']
def desk(m,w,lv,glow=None):
    for i in range(8):
        x=-1.5+.43*i; p=lambda x_,y,z: w.dc+w.dR@V(x_,y,z); bx(m,p(x,.12,.12),(.03,.02,.62),(.10,.08,.14),.0,R=w.dR,layer=FLAT); z=.40-.55*lv[i]; bx(m,p(x,.16,z),(.17,.09,.10),hexc(FC[i]),.015,R=w.dR,layer=FLAT); ico(m,p(x,.14,-.40),.045,np.array(hexc(FC[i]))*(1.3 if lv[i]>.4 else .35),2,emis=2 if lv[i]>.4 else 0,layer=FLAT); [lat(m,[(0,0),(.035,0),(.03,.05),(0,.05)],p(x+a,.11,-.28),(.9,.88,.8),12,R=w.dR,layer=FLAT) for a in(-.07,.07)]
TUB=dict(fit='shirt',col='#ffb52e',col2='#4a3a50',hair='afro',haircol='#1c1418',skin='c')
def tubby(F,t,T,D):
    """from behind at the desk; he plays it like an instrument"""
    w=F.world('dub'); m=Mesh(); d=Mesh(); q=two(t); T0=T-t; k=W('He cuts')-T0; b_=t/.42; lv=[.9 if (int(b_)>>(i%3))&1 or t<k else .1 for i in range(8)]; desk(m,w,lv); a=round(.10*math.sin(q*3.1),2); c=round(.10*math.sin(q*2.3+1),2); m.merge(H((0,.02,.62),math.pi,**TUB,wr=((-.48+a,1.06,.62),(.48+c,1.06,.62)),hands=(((0,-.35,1),(0,-1,0)),((0,-.35,1),(0,-1,0))),curl=.5,hd=(round(.25*math.sin(q*1.4),1),.12)))
    for sx in (-1,1): x=b_%1; ring(d,(sx*2.3,.95,-1.75),.35+x*1.1,.05*(1-x),(0,0,1),CY,46)
    e=lerp((1.7,2.2,3.6),(.7,2.0,2.7),t/D); return F.go(w,e,(0,1.28,-.6),44,[(m,True),(d,False)])
def faders(F,t,T,D):
    """close: hands pull everything down but one"""
    w=F.world('dub'); m=Mesh(); d=Mesh(); T0=T-t; k=W('and throws')-T0; u=ss(.2,1.2,t); lv=[lerp(.9,.05,ss(.1+.12*i,.6+.12*i,t)).item() for i in range(8)]; lv[6]=.9; desk(m,w,lv); q=two(t); p=lambda x,y,z:w.dc+w.dR@V(x,y,z)
    for hx,i,lf in ((-.95,2,True),(.36,4,False)): z=.40-.55*lv[i]; bighand(m,p(hx+(.0),.26,z+.17),w.dR@V(.06 if lf else -.06,-.30,-1),w.dR@V(0,-1,.25),1.65,'c',.35,'#ffb52e',lf,arm=3.)
    if t>k: tt=t-k; [d.merge(word3d('SPACE',.20*(1+.7*eo((tt-j*.42)/1.2)),p(.85,.25,-.2)+V(-.6*(tt-j*.42),.85*(tt-j*.42),-.6*(tt-j*.42)),rot((1,0,0),-.2),CY,t)) for j in range(5) if 0<tt-j*.42<1.3]
    e=lerp((.1,2.35,1.7),(.35,2.15,1.45),t/D); return F.go(w,e,(.12,1.02,-.55),44,[(m,True),(d,False)],ds=3.2)
def space(F,t,T,D):
    """one word, further and further, until there is nothing else"""
    g=s.gaps[3]; T0=T-t; a=g['t0']+g['say']-T0; c=g['t0']+g['cut']-T0
    if t>=c: return black(F)
    if not hasattr(F,'sp7'):
        w=World(F.R); m=Mesh(); r=np.random.default_rng(2); [ico(m,(r.uniform(-60,60),r.uniform(-34,34),r.uniform(-90,-30)),r.uniform(.05,.22),(.75,.85,1.) if i%3 else (1.,.85,.6),1,emis=2) for i in range(260)]; w.add(m); w.kw=dict(DAY,bgA=(.045,.05,.15),bgB=(.02,.02,.08),ds=8.,ambLo=(.3,.3,.5),ambHi=(.5,.5,.7)); w.light=dict(L=(-.4,.7,.7),center=(0,0,0),size=40); F.sp7=w
    d=Mesh(); u=t-a; per=.42; n=int(u/per)+1 if u>0 else 0; grow=1+u*.05
    for i in range(max(0,n-34),n):
        x=u-i*per; k=.86**max(0,8-u)*1.; ang=i*2.399; z=2.-x*5.; R0=min(1,i/3.)*1.5; p=V(math.cos(ang)*R0*(1+x*2.6),math.sin(ang)*R0*.60*(1+x*2.6),z); sz=(1.15 if i==0 else .75+.05*min(i,12)); br=max(.12,1-x*.09); d.merge(word3d('SPACE',sz*back(x/.16),p,rot((0,0,1),.10*math.sin(i*1.7)),np.array(CY)*br,t))
    return F.go(F.sp7,(0,0,7.5+.0*u),(0,0,0),44,[(d,False)])
SH=[(0,twomen),(W('he wants a sound')-.1,beeralps),(W('And his friend')-.1,coasters),(W('They leave')-.05,gone),(W('On a tape')-.1,machine),(W('It takes a moment')-.1,moment),(G(0)-.1,switch),(W('And remember')-.1,ruler2),(W('Put that in')-.1,seventyfive),(G(1)-.05,slide),(W('Slide the second')-.1,further),(W('there are your')-.15,alps),(W('Sam Phillips')-.1,studio30),(G(2)-.05,rocka),(W('And in Jamaica')-.1,tubby),(W('and throws')-1.1,faders),(G(3)-.05,space)]
REEL=Reel(7,SH,[(W('He\'s Les')+.05,W('like the guitar',end=True)+.8,'Les Paul','and his friend Lloyd'),(W('Sam Phillips')+.05,W('Sam Phillips')+2.6,'Memphis, 1954','Sam Phillips'),(W('And in Jamaica')+.05,W('And in Jamaica')+3.,'Jamaica, 1970s','King Tubby')])
