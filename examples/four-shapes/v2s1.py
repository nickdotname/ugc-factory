"""Video 2, scene 1: The tunnel in the dark"""
from kit import *
import film as fm, inspect, scene10
from shapes import *
from tl2 import Scene as S2
s=S2(); W=s.w; H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
YOU=dict(fit='tee',col='#ffc93c',col2='#3a4a78',hair='afro',skin='c',haircol='#241818',shoe='#fff4de')
NIGHT2=dict(ambLo=(.085,.105,.27),ambHi=(.16,.21,.42),sunC=(.50,.60,.95),bgA=(.05,.06,.14),bgB=(.05,.06,.14),TR=0.,vig=.35)
# ------------------------------------------------ the bedroom, at night
def pillow(P):
    q=np.abs(P/np.array((.60,.105,.30))); d=((q**np.array((3.2,2.,3.2))).sum(1)**.42-1)*.10; return d+.135*np.exp(-((P[:,0]/.17)**2+((P[:,2]-.0)/.19)**2)**2)*(P[:,1]>0)+.006*np.sin(P[:,0]*16+P[:,2]*9)
_src=inspect.getsource(scene10.world_bedroom).replace('@world\n','').replace('world_bedroom','_bed').replace("'#e8697d'","'#2f8f8a'")
_src=_src.replace("bx(m,(-2.1,.63,-.35),(1.66,.24,1.85),hexc('#ffb52e'),.10,layer=FLAT);","").replace("(1.,.90,.62),24,emis=2)","(.86,.78,.60),24)").replace("bx(m,(-2.1,.78,-1.95),(1.1,.20,.5),(1.,.98,.95),.09,layer=FLAT);","m.tm(march(pillow,(-.72,-.2,-.42),(.72,.24,.42),.02),col=(1.,.98,.95),T=mat((-2.1,.775,-1.93)),angle=60,layer=FLAT);"); exec(_src); WORLDS['bed']=_bed
LY=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)   # standing person to lying on the back, head toward -z
def blanket(m,x0,y0,z0,z1,w,col,br=0.):
    """a sheet over someone: a bump for the body, two for the feet, folds"""
    def f(u,v):
        z=z0+(z1-z0)*v; x=(u-.5)*2; body=np.exp(-(x*w/2/.36)**4); hgt=.285*body*(1-.30*ss(.35,.9,v))+.10*np.exp(-((v-.90)/.055)**2)*(np.exp(-((x*w/2-.11)/.09)**2)+np.exp(-((x*w/2+.11)/.09)**2)); fold=.016*np.sin(x*9+v*5)*(1-.6*body)+.012*np.sin(v*23+x*4+1)*body; dr=-.36*ss(.90,1.,np.abs(x))
        return x0+x*w/2,y0+hgt+fold+dr+br*body*np.exp(-((v-.05)/.18)**2),z
    P,F,U=grid(f,46,56); m.add(P,F[:,::-1],col=hexc(col),angle=60,layer=FLAT); 
    P,F,U=grid(lambda u,v:tuple(q+(np.array(.022) if i==1 else -.02 if i==2 else 0) for i,q in enumerate(f(u,v*.085))),46,4); m.add(P,F[:,::-1],col=(1.,.97,.90),angle=60,layer=FLAT)
def ss(a,b_,x): x=np.clip((np.asarray(x,float)-a)/(b_-a),0,1); return x*x*(3-2*x)
def sleeper(q,blink=1.,mouth=0.,look=0.,up=0.,wide=0.,smile=.1,turn=0.,at=(-2.1,.80,-.25),tilt=0.):
    m=Mesh(); h=hum(**YOU,wr=((-.24,.80,.02),(.24,.80,.02)),headp=(0,1.60,.085),hd=(round(turn,2),round(tilt,2)),blink=round(blink,2),mouth=round(mouth,2),look=round(look,1),up=round(up,1),wide=round(wide,1),smile=smile,res=.014); m.merge(h,mat(at,LY)); blanket(m,-2.1,.735,-1.42,.66,1.74,'#2f8f8a',.012*math.sin(q*1.5)); return m
def fanm(m,c,a,R_=None):
    """small desk fan"""
    c=V(*c); lat(m,[(0,0),(.12,0),(.10,.03),(.02,.05),(.018,.20),(0,.20)],c,hexc('#d8d2c4'),24,layer=FLAT); h=c+V(0,.34,0); R_=np.eye(3) if R_ is None else R_
    for k in range(4): x=a+k*np.pi/2; P,F=loft([h+R_@V(.03*math.cos(x),.03*math.sin(x),0),h+R_@V(.10*math.cos(x+.12),.10*math.sin(x+.12),.01),h+R_@V(.155*math.cos(x+.2),.155*math.sin(x+.2),.02)],[.02,.05,.03],.006,R_@V(-math.sin(x),math.cos(x),.35),8); m.add(P,F,col=hexc('#ffc93c'),layer=FLAT)
    ico(m,h,.035,hexc('#8a4a34'),2,layer=FLAT); [ring(m,h+R_@V(0,0,z),r,.006,R_@V(0,0,1),(.85,.83,.78),30) for z,r in((.05,.18),(-.03,.18),(.06,.10))]
def bed_top(F,t,T,D):
    """the room from above, drifting down to the pillow"""
    w=F.world('bed'); q=two(t); bl=.45+.35*math.sin(q*1.1+1.4) if q<D-.3 else .8; m=sleeper(q,blink=np.clip(bl,.25,1),up=.3); fo=getattr(F,'fan0',None) or fanblades(F); m.merge(fo,mat((.55,3.0,-.35),rot((1,0,0),-np.pi/2)@rot((0,0,1),t*2.6)));
    e=lerp((.35,4.9,2.6),(-.75,3.6,1.3),ss(-.4,D+.6,t)); return F.go(w,e,lerp((-.95,.35,-.75),(-1.75,.6,-.95),ss(-.4,D+.6,t)),44,[(m,True)],roll=lerp(.06,-.03,t/D).item(),**NIGHT2)
def bed_face(F,t,T,D):
    """close on the face, lids getting heavy"""
    w=F.world('bed'); q=two(t); T0=T-t; k=W('JUST about')-T0; a=W('fall asleep')-T0
    bl=.30 if q<.5 else .30+.62*ss(.5,.85,q)-.50*ss(1.,1.25,q); bl=bl+(1-bl)*ss(a-.05,a+.45,q); m=sleeper(q,blink=float(np.round(bl,2)),up=.2,mouth=.12*ss(a+.2,a+.8,q));
    e=lerp((-1.72,1.90,-1.02),(-1.92,1.62,-1.28),eo(t/D)); return F.go(w,e,lerp((-2.07,.92,-1.70),(-2.09,.94,-1.80),t/D),38,[(m,True)],ds=2.4,mott=2.,roll=lerp(.10,.04,t/D).item(),**{**NIGHT2,'ambLo':(.13,.15,.34),'ambHi':(.26,.32,.56),'sunC':(.68,.76,1.08)})
@world
def world_ceil(R):
    """what the ceiling looks like from the pillow. It is built standing up, so the camera can look straight at it"""
    w=World(R); m=Mesh(); P,F,U=grid(lambda u,v:(-6+12*u,-4+8*v,0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#7fa6b0'))
    fr=(1,.96,.86); [bx(m,(0,y,.06),(12,.18,.14),fr,.03) for y in(-2.9,2.9)]; [bx(m,(x,0,.06),(.18,8,.14),fr,.03) for x in(-4.6,4.6)]
    P,F,U=grid(lambda u,v:(-6+12*u,2.9+0*u,.1+3*v),1,1); m.add(P,F,n=np.tile([0,-1.,0],(4,1)),uv=U,col=hexc('#3f7f8f')); P,F,U=grid(lambda u,v:(4.6+0*u,-4+8*v,.1+3*u),1,1); m.add(P,F,n=np.tile([-1.,0,0],(4,1)),uv=U,col=np.array(hexc('#3f7f8f'))*.9); P,F,U=grid(lambda u,v:(-4.6+0*u,-4+8*v,.1+3*u),1,1); m.add(P,F,n=np.tile([1.,0,0],(4,1)),uv=U,col=np.array(hexc('#3f7f8f'))*.9)
    r=np.random.default_rng(5); p=V(1.9,1.9,.012); L=[p]
    for i in range(9): p=p+V(r.uniform(.12,.34),r.uniform(-.24,.12),0); L.append(p)
    P,F,N=tube(L,np.linspace(.014,.003,len(L)),5); m.add(P,F,N,col=(.25,.30,.40),layer=FLAT); P,F,N=tube([L[4],L[4]+V(.15,-.3,0),L[4]+V(.22,-.62,0)],[.009,.006,.002],5); m.add(P,F,N,col=(.25,.30,.40),layer=FLAT)
    q=[(-3.6,-.2,.012),(-1.3,.7,.012),(-1.1,1.95,.012),(-3.4,1.15,.012)]; quad(m,[V(*a) for a in q],(.62,.74,.98)); [bx(m,(V(*q[a])+V(*q[b_]))/2+V(0,0,.004),(.06,1.3,.01) if a==0 else (2.4,.06,.01),(.42,.54,.72),.0,R=rot((0,0,1),.40 if a else .15),layer=FLAT) for a,b_ in()]
    a=(V(*q[0])+V(*q[1]))/2; b_=(V(*q[2])+V(*q[3]))/2; P,F,N=tube([a,b_],.035,5); m.add(P,F,N,col=(.36,.48,.66),emis=2); a=(V(*q[0])+V(*q[3]))/2; b_=(V(*q[2])+V(*q[1]))/2; P,F,N=tube([a,b_],.035,5); m.add(P,F,N,col=(.36,.48,.66),emis=2)
    lat(m,[(0,0),(.26,0),(.22,.10),(.10,.14),(.07,.34),(0,.34)],(.3,-.1,0),hexc('#c9a24a'),28,R=rot((1,0,0),np.pi/2)); w.add(m)
    w.fan=w.add(fanblades()); w.light=dict(L=(-.45,-.25,.75),center=(0,0,0),size=13); w.kw={**DAY,'ds':5.}; return w
def fanblades(Fm=None):
    b=Mesh(); lat(b,[(0,-.12),(.22,-.12),(.27,-.02),(.24,.10),(0,.12)],(0,0,0),hexc('#8a4a34'),30,R=rot((1,0,0),np.pi/2)); ico(b,(0,0,.13),(.17,.17,.12),(.98,.93,.80),3,layer=FLAT)
    for k in range(4):
        a=k*np.pi/2; u=V(math.cos(a),math.sin(a),0); v_=V(-math.sin(a),math.cos(a),0); bx(b,u*.36,(.30,.07,.03),hexc('#c9a24a'),.01,R=np.c_[u,v_,V(0,0,1)],layer=FLAT); P,F=loft([u*.42,u*.62,u*1.35,u*1.55,u*1.62],[.09,.15,.19,.17,.09],.016,v_+V(0,0,.12),14); b.add(P,F,col=hexc('#a85f3e'),layer=FLAT)
    if Fm is not None: Fm.fan0=b
    return b
def ceiling(F,t,z0,z1,D):
    w=F.world('ceil'); w.fan.M=mat((.3,-.1,.42),rot((0,0,1),t*2.6)); return F.go(w,lerp((-.25,-.55,z0),(-.05,-.35,z1),t/D),lerp((-.1,-.05,0),(.05,.05,0),t/D),58,roll=lerp(.05,.0,t/D).item(),**{**NIGHT2,'ambLo':(.12,.15,.32),'ambHi':(.24,.30,.50)})
def lids(im,op,bow=.55):
    """the picture seen through eyelids: op 0 shut, 1 open"""
    H_,W_=im.shape[:2]
    if op>=1: return im
    y,x=np.mgrid[0:H_,0:W_]; u=(x/W_-.5)*2; hh=op*(1.25-bow*u*u)*.62; v=(y/H_-.5); d=(hh-np.abs(v+.03))*H_; e=np.clip(d/(H_*.035),0,1)[...,None]
    return (im*e).astype('u1')
def pov_close(F,t,T,D):
    """from the pillow: the ceiling, and the lids come down"""
    im=ceiling(F,t,3.5,3.1,D); op=1.02-.45*ss(.0,.35,t)+.22*ss(.40,.62,t)-.82*ss(.72,1.25,t); return lids(im,float(np.clip(op,0,1.1))) if op>.02 else fm.black(F)
# ------------------------------------------------ behind the eyelids
NT,NR=24,40
_r=np.random.default_rng(8); _n=NT*NR
SC0=np.c_[_r.uniform(-1,1,_n),_r.uniform(-1,1,_n),_r.uniform(-11,-4.2,_n)]; _d=np.linalg.norm(SC0[:,:2],axis=1)[:,None]; SC0[:,:2]*=(.55+.75*_r.random((_n,1))); SP=_r.uniform(.5,1.5,_n); RA=_r.normal(size=(_n,3)); RA/=np.linalg.norm(RA,axis=1)[:,None]; RW=_r.uniform(-1.6,1.6,_n); PH=_r.uniform(0,6.28,_n)
BG0=dict(DAY,bgA=(.018,.008,.028),bgB=(.018,.008,.028),vig=.30,ds=6.,lw=1.5,fade=16.,ink=(.018,.008,.028))
TCOL=np.array([PK,PEA,LAV,PK2*1.15])
def rotv(ax,an,v): c,s_=np.cos(an)[:,None],np.sin(an)[:,None]; return v*c+np.cross(ax,v)*s_+ax*(ax*v).sum(1)[:,None]*(1-c)
def behind(F,t,T,D):
    """specks, colors, a grid, and the grid closes round us into a tunnel"""
    w=World(F.R); w.kw=BG0; w.light=dict(L=(0,.3,1)); T0=T-t; tq=t
    t1=W('something')-T0-.35; tc=W('colors')-T0-.25; tg=W('grid')-T0-.55; tt=W('TUNNEL')-T0-.55; tp=W('pull')-T0; i,j=np.divmod(np.arange(_n),NR); 
    # how far each tile has got: gathered into colors, into the grid, into the tunnel
    dl=.35*np.hypot((i-NT/2+.5)/NT*2,(j-6.5)/7.)*(j<14)+.0; kin=np.clip((tq-.15-PH/6.28*3.0)/1.4,0,1); kg=ss(0,1,(tq-tg-dl*.7)/.85); kt=ss(0,1,(tq-tt-.25*np.abs(i-NT/2+.5)/NT*2-.02*j)/1.05); 
    # A: loose specks drifting in, swirling a little; brighter and bigger once they're colors
    sw=.12*tq+.55*ss(tc,tc+1.2,tq); x,y=SC0[:,0]*8,SC0[:,1]*5; A_=np.stack([x*np.cos(sw)-y*np.sin(sw)*1.3,x*np.sin(sw)*.75+y*np.cos(sw),SC0[:,2]+.5*np.sin(tq*.7*SP+PH)],1); inn=1+1.1*(1-ss(0,1,kin)); A_[:,:2]*=inn[:,None]; A_[:,1]+=.25*np.sin(tq*SP+PH)
    szA=(.075+.035*ss(t1,t1+1.5,tq)+.065*ss(tc-.1,tc+.9,tq))*(.6+.8*((i*7+j*3)%5)/4)*np.minimum(1,kin*2.)
    # B: flat grid in front of us; rows past 14 wait far away
    s_=.56; B=np.stack([(i-NT/2+.5)*s_,(j-6.5)*s_,np.full(_n,-6.6)],1); far=j>=14; B[far]=np.stack([.9*np.cos(2*np.pi*i[far]/NT),.9*np.sin(2*np.pi*i[far]/NT),-26.-j[far]*.3],1)
    # C: the tunnel, moving toward us
    dz=.78; v=1.5*np.clip(tq-tt-.5,0,None)+.55*np.clip(tq-tp+.3,0,None)**1.6; Lz=NR*dz; zz=((j*dz-v)%Lz); jj=j; th=2*np.pi*(i+.5)/NT+.13*np.clip(tq-tt,0,None); Rt=1.75; bend=.35*np.sin(zz*.16+tq*.5)*(zz/14)**1.3; Cx=Rt*np.cos(th)+bend; Cy=Rt*np.sin(th)+.22*np.cos(zz*.13+tq*.4)*(zz/14)**1.3; C_=np.stack([Cx,Cy,1.2-zz],1)
    pos=A_*(1-kg)[:,None]+B*kg[:,None]; pos=pos*(1-kt)[:,None]+C_*kt[:,None]
    # each tile: two edges u (around) and w_ (along)
    ax=RA; an=RW*tq+PH; uA=rotv(ax,an,np.tile([1.,0,0],(_n,1))); wA=rotv(ax,an,np.tile([0,1.,0],(_n,1))); uB=np.tile([1.,0,0],(_n,1)); wB=np.tile([0,1.,0],(_n,1)); uC=np.stack([-np.sin(th),np.cos(th),0*th],1); wC=np.tile([0,0,-1.],(_n,1))
    def mix3(a,b_,c): q=a*(1-kg)[:,None]+b_*kg[:,None]; q/=np.linalg.norm(q,axis=1)[:,None]+1e-6; q=q*(1-kt)[:,None]+c*kt[:,None]; return q/(np.linalg.norm(q,axis=1)[:,None]+1e-6)
    U,W_=mix3(uA,uB,uC),mix3(wA,wB,wC); hu=(szA*(1-kg)+s_*.43*kg)*(1-kt)+(np.pi*Rt/NT*.97)*kt; hw=(szA*(1-kg)+s_*.43*kg)*(1-kt)+dz*.487*kt
    show=(kin>.02)&(~far|(kt>.03)); hu=np.where(far,hu*kt**.5,hu); hw=np.where(far,hw*kt**.5,hw)
    chk=((i+j)%2).astype(float)[:,None]; cA=TCOL[(i*5+j*3)%4]*(.35+.65*np.minimum(1,kin))[:,None]*(.50+.28*ss(t1,t1+1.2,tq)+.22*ss(tc-.2,tc+.6,tq)); cB=PK*chk+PK2*.62*(1-chk); cC=PK*chk+PL*(1-chk); dim=np.exp(-np.clip(-pos[:,2]-3,0,99)*.085)[:,None]*kt[:,None]+(1-kt[:,None]); near=np.clip((-pos[:,2]-.1)/.8,0,1)[:,None]*kt[:,None]+(1-kt[:,None])
    col=((cA*(1-kg)[:,None]+cB*kg[:,None])*(1-kt)[:,None]+cC*kt[:,None])*dim; col=col*(1-.60*(ss(tt-.35,tt+.15,tq)-ss(tt+1.15,tt+2.0,tq)));   # the grid folds in half light, so nothing flickers while tiles sweep past each other
    P=np.concatenate([pos-U*hu[:,None]-W_*hw[:,None],pos+U*hu[:,None]-W_*hw[:,None],pos+U*hu[:,None]+W_*hw[:,None],pos-U*hu[:,None]+W_*hw[:,None]],0); ok=np.flatnonzero(show&(pos[:,2]<.9)); m=Mesh(); k=len(ok)
    if k:
        a=np.zeros((4*k,15),'f4'); idx=np.concatenate([ok+_n*q for q in range(4)]); a[:,:3]=P[idx]; a[:,3:6]=(0,0,1); a[:,8:11]=np.tile(col[ok],(4,1)); a[:,11]=np.tile(5000+ok,4); a[:,12]=-1; a[:,14]=2; b0=np.arange(k); m.v=[a]; m.f=[np.r_[np.c_[b0,b0+k,b0+2*k],np.c_[b0,b0+2*k,b0+3*k]].astype('u4')]; m.n=4*k
    ro=.10*math.sin(tq*.35)+.05*np.clip(tq-tt,0,None); im=F.go(w,(.12*math.sin(tq*.5),.08*math.cos(tq*.4),0),(.0,0,-8),62,[(m,False)],sun=False,roll=ro); g=ss(.1,1.,t); return fm.fade(im,g) if g<1 else im
def eyes_open(F,t,T,D):
    """hard cut: awake"""
    w=F.world('bed'); q=two(t); lk=0. if q<.62 else -.9 if q<1.0 else .9; m=sleeper(q,blink=0. if not .30<q<.38 else 1.,wide=1.,look=lk,mouth=.25,up=.0,smile=0.,tilt=-.05*eo(q/.12));
    e=lerp((-1.98,1.70,-1.28),(-1.98,1.78,-1.20),eo(t/.5)); return F.go(w,e,(-2.09,.95,-1.80),36,[(m,True)],ds=2.4,mott=2.,**{**NIGHT2,'ambLo':(.14,.16,.35),'ambHi':(.28,.34,.58),'sunC':(.74,.82,1.12)})
def pov_open(F,t,T,D):
    im=ceiling(F,t+3,3.0,3.35,D); return im
# ------------------------------------------------ everybody's asleep in here
@world
def world_flats(R):
    w=World(R); m=Mesh(); r=np.random.default_rng(12); NC_,NR_=6,4; CWd,RH=3.1,2.3; wl=['#3f7f8f','#8a5a9a','#c8803f','#4a7a5c','#a8504a','#4a5fa0','#b89a4a']; bl_=['#d8a24a','#4a8fb0','#c85a4a','#5a9a6a','#7a6ac0','#e0d0a0']; sk=['a','b','c','d']; w.pos=[]
    brick=hexc('#8a4a40'); W0=NC_*CWd
    for i in range(NC_+1): bx(m,((i-NC_/2)*CWd,NR_*RH/2,-1.05),(.16,NR_*RH+.1,2.3),brick,.0)
    for j in range(NR_+1): bx(m,(0,j*RH,-1.05),(W0+.16,.16,2.3),brick,.0)
    for i in range(NC_):
        for j in range(NR_):
            x=(i-NC_/2+.5)*CWd; y=j*RH+.08; k=(i*5+j*3)%len(wl); q=(i+j*2)%2; sx=1 if (i+j)%2 else -1
            bx(m,(x,y+1.05,-2.10),(CWd-.16,2.14,.06),hexc(wl[k]),.0); bx(m,(x,y+.02,-1.05),(CWd-.16,.04,2.1),hexc('#a8704a') if q else hexc('#8f7a6a'),.0,layer=FLAT)
            bx(m,(x,y+.22,-1.15),(2.1,.22,1.05),hexc('#7a4a34'),.02,layer=FLAT); bx(m,(x,y+.40,-1.15),(2.04,.20,1.0),(1.,.96,.88),.06,layer=FLAT); bx(m,(x+sx*1.06,y+.45,-1.15),(.08,.9,1.1),hexc('#5d3230'),.03,layer=FLAT); ico(m,(x+sx*.78,y+.55,-1.10),(.24,.10,.36),(1.,.98,.95),2,layer=FLAT)
            c=hexc(bl_[(i*3+j*5)%6]); ico(m,(x-sx*.22,y+.55,-1.10),(.88,.20,.42),c,3,layer=FLAT); ico(m,(x-sx*.98,y+.58,-1.10),(.10,.20,.16),c,2,layer=FLAT)
            hd_=head2(blink=1.,skin=sk[(i+j*3)%4],hair=['short','afro','long','bald','short','long'][(i*2+j)%6],haircol=['#3a2620','#241818','#7a3f2c','#e9e4da','#c8803f'][(i+j*2)%5],smile=.2); a=rot((0,1,0),0)@np.array([[0,-sx,0],[0,0,1],[-sx,0,0]],float).T if False else np.c_[V(0,0,-sx),V(sx,0,0),V(0,1,0)]; m.merge(hd_,mat((x+sx*.68,y+.74,-1.06),a@rot((0,1,0),.0),1.15))
            z=-2.05
            if (i*7+j)%3==0: bx(m,(x-sx*.6,y+1.45,z),(.6,.5,.04),hexc(bl_[(i+j)%6]),.0,layer=FLAT)
            elif (i*7+j)%3==1: bx(m,(x-sx*.7,y+1.35,z),(.7,.8,.04),hexc('#223064'),.0,layer=FLAT); bx(m,(x-sx*.7,y+1.35,z+.03),(.05,.8,.03),(1,.95,.85),.0,layer=FLAT); bx(m,(x-sx*.7,y+1.35,z+.03),(.7,.05,.03),(1,.95,.85),.0,layer=FLAT)
            else: bx(m,(x-sx*.8,y+1.3,z+.08),(.7,.05,.2),hexc('#7a4a34'),.0,layer=FLAT); [bx(m,(x-sx*.8-.25+.1*g,y+1.47,z+.08),(.07,.24+.03*(g%3),.14),hexc(bl_[(g+i)%6]),.0,layer=FLAT) for g in range(5)]
            w.pos.append((x,y+1.42,-.95,i,j))
    H_=NR_*RH; bx(m,(0,H_+.22,-1.05),(W0+.5,.30,2.6),np.array(brick)*.85,.03); bx(m,(5.2,H_+.9,-1.3),(1.1,1.1,.9),np.array(brick)*.8,.0); lat(m,[(0,0),(.75,0),(.78,1.5),(.1,2.0),(0,2.0)],(-5.4,H_+1.1,-1.2),hexc('#7a4a34'),22); [cyl(m,(-5.4+.55*a_,H_+.3,-1.2+.5*b_),(-5.4+.55*a_,H_+1.15,-1.2+.5*b_),.05,.05,(.2,.15,.2),6) for a_ in(-1,1) for b_ in(-1,1)]
    bx(m,(0,-1.1,0),(60,2.0,8),hexc('#3a3450'),.0,layer=FLAT)
    for i in range(16): x=-30+4*i+r.uniform(-1,1); h=r.uniform(3,11); bx(m,(x,h/2,-14),(3.4,h,2),np.array((.10,.11,.24))*r.uniform(.9,1.3),.0,layer=FLAT); [bx(m,(x+r.uniform(-1.2,1.2),r.uniform(.5,h-.5),-12.95),(.35,.45,.05),(.9,.75,.4),.0,emis=2) for q in range(2)]
    ico(m,(11,13.5,-30),(1.7,1.7,.3),(1.,.96,.80),3,emis=2); [ico(m,(r.uniform(-34,34),r.uniform(3,24),-31),r.uniform(.04,.11),(.85,.9,1.),1,emis=2) for i in range(130)]
    w.add(m); w.light=dict(L=(.35,.55,.85),center=(0,4,0),size=30); w.kw={**DAY,'ambLo':(.15,.17,.36),'ambHi':(.28,.32,.54),'sunC':(.66,.68,.92),'bgA':(.10,.09,.24),'bgB':(.04,.05,.15),'ds':11.,'fade':60.,'vig':.3}; return w
def flats(F,t,T,D):
    """one sleeper, then the whole building, each with their own shape"""
    w=F.world('flats'); d=Mesh(); u=ss(.35,D*.92,t)
    for n,(x,y,z,i,j) in enumerate(w.pos):
        a=np.hypot(i-2,(j-1)*1.2); k=back((t-.10-.42*a)/.40) if t>.10+.42*a else 0.
        if k>.03: floating(d,KINDS[(i+3*j+1)%4] if (i,j)!=(2,1) else 'tunnel',(x,y+.03*math.sin(t*2+n),z),.42*k,t+n*.7,**({'w':.034} if (KINDS[(i+3*j+1)%4]=='cobweb' and (i,j)!=(2,1)) else {}))
    x,y,z,_,_=[q for q in w.pos if q[3:]==(2,1)][0]; e=lerp((x+.5,y-.05,3.0),(.6,5.6,16.6),u); return F.go(w,e,lerp((x,y-.35,-1),(.2,5.3,-1),u),44,[(d,False)])
# ------------------------------------------------ the four of them
VOID=dict(DAY,bgA=(.085,.022,.11),bgB=(.035,.012,.06),vig=.35,ds=8.,ink=(.05,.01,.07),fade=60.)
def four(F,t,T,D):
    w=World(F.R); w.kw=VOID; w.light=dict(L=(-.2,.6,.8),center=(0,0,0),size=16); T0=T-t; d=Mesh(); lt=Mesh(); X=(-4.35,-1.45,1.45,4.35); r_=np.random.default_rng(3)
    for i in range(70): p=V(r_.uniform(-14,14),r_.uniform(-7,7),r_.uniform(-14,-5)); p[1]+=.25*math.sin(t*.8+i); ico(d,p,.03+.03*r_.random(),PK2*.55,1,emis=2)
    KT=[W(q)-T0-.05 for q in('tunnels','spirals','honeycombs','cobwebs')]; bob=lambda i:.05*math.sin(t*1.7+i*1.3)
    for i,(kd,t0,x) in enumerate(zip(KINDS,KT,X)):
        if t<t0-.16: continue
        u=np.clip((t-t0+.16)/.16,0,1); z=3.2*(1-u)**2; k=1+(.16*math.exp(-(t-t0)*7)*math.cos((t-t0)*24) if t>t0 else 0); tl=.16*math.sin(t*1.1+i) ; R_=rot((0,1,0),tl)@rot((1,0,0),.05*math.cos(t*.9+i)); floating(d,kd,(x,.42+bob(i),z),1.24*k,t*.72+i,R_)
        if t>t0:
            q=(t-t0)/.5; [ring(d,(x,.42,-.4),1.3+1.3*eo(q),.05*(1-q),(0,0,1),PEA,50)] if q<1 else None
            v=back((t-t0-.08)/.26) if t>t0+.08 else 0.
            if v>.03: L_=Mesh(); addtext(L_,kd,(0,0,0),.44,Yl,depth=.035,emis=2); lt.merge(L_,mat((x,-1.72+.5*bob(i),.2),np.eye(3),v))
    u=ss(KT[3]-.2,KT[3]+.9,t); x0=np.interp(t,[0,KT[0],KT[1],KT[2],KT[3]],[X[0]+.3,X[0]+.5,X[1]+.1,X[2]-.1,X[3]-.8]); e=lerp((x0,.30,5.7),(0,-.02,8.7-.12*max(0,t-KT[3])),u); return F.go(w,e,lerp((x0,.05,0),(0,-.15,0),u),44,[(d,False),(lt,False)])
# ------------------------------------------------ three people
def tun(d,c,r,t,eye,**k): floating(d,'tunnel',c,r,t,face_cam(np.asarray(c,float),np.asarray(eye,float)),**k)
def who_sleep(F,t,T,D):
    w=F.world('bed'); q=two(t); d=Mesh(); m=sleeper(q,blink=1.,mouth=.12+.10*math.sin(q*1.5),smile=.3,turn=.35); e=lerp((.35,1.52,-.15),(-.05,1.50,-.45),t/D); k=back(t/.3); c=V(-1.95,1.72+.03*math.sin(t*2),-1.75); tun(d,c,.40*max(k,.03),t*1.2,e); return F.go(w,e,(-2.0,1.38,-1.62),40,[(m,True),(d,False)],ds=3.4,mott=1.8,**NIGHT2)
GRAN=dict(fit='suit',col='#7a5cc8',col2='#5a4038',shirt='#fff0dc',hair='long',haircol='#eee9e0',skin='d',glasses=True,shoe='#a8504a')
def seated(m,p,yaw,**k): m.merge(hum(**{**dict(hip=(0,.60,-.02),chest=(0,.98,.02),headp=(0,1.305,.05),feet=((-.11,0,.40),(.11,0,.40)),sit=1,wr=((-.20,.74,.30),(.20,.74,.30)),hands=(((.1,-.1,1),(0,-1,0)),((-.1,-.1,1),(0,-1,0)))),**k}),mat(p,rot((0,1,0),yaw)))
def lap(m,p,yaw):
    q=Mesh(); P,F,U=grid(lambda u,v:((u-.5)*.56*(1+.12*v),np.interp(v,[0,.45,.55,1],[.725,.715,.66,.20])+.012*np.cos(u*25)*v+.02*np.exp(-(((np.abs(u-.5)-.2)/.12)**2)),np.interp(v,[0,.45,.55,1],[.06,.44,.50,.53])),26,120); st_=(np.floor(U[:,1]*9)%2)[:,None]; tq=trimesh.Trimesh(P,F[:,::-1],process=False); q.add(P,F[:,::-1],n=np.asarray(tq.vertex_normals),uv=U,col=np.array(hexc('#d8603f'))*(1-st_)+np.array(hexc('#ffd670'))*st_,layer=FLAT); [ico(q,(.055*math.cos(a),1.115+.03*(1-math.sin(a)) ,.075+.045*abs(math.sin(a))),.011,(1,.98,.92),1,layer=FLAT) for a in np.linspace(.0,3.14,11)]; m.merge(q,mat(p,rot((0,1,0),yaw)))
@world
def world_sitting(R):
    w=World(R); m=Mesh(); m.add([(-4,0,-2.4),(4,0,-2.4),(4,0,4),(-4,0,4)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-4,-2.4),(4,-2.4),(4,4),(-4,4)])*.4,col=(.92,.70,.52),layer=6)
    for i in range(20): bx(m,(-3.8+.4*i,1.9,-2.43),(.4,3.8,.06),hexc('#e8b45a') if i%2 else hexc('#eec172'),.0,layer=FLAT)
    bx(m,(0,.12,-2.38),(8,.24,.06),(1,.96,.86),.0); P,F,U=grid(lambda u,v:(-4+0*u,3.8*v,-2.4+6.4*u),1,1); m.add(P,F,n=np.tile([1.,0,0],(4,1)),uv=U,col=hexc('#e0a850'))
    x=1.25; bx(m,(x,1.75,-2.42),(1.7,1.8,.08),hexc('#8fd0f0'),.0,emis=2); ico(m,(x-.35,1.45,-2.36),(.55,.34,.03),hexc('#6fae5a'),2,emis=2); ico(m,(x+.55,1.35,-2.36),(.5,.42,.03),hexc('#5f9a50'),2,emis=2); [ico(m,(x+a_,2.25+b_,-2.36),(c_,.09,.02),(1,1,1),2,emis=2) for a_,b_,c_ in((-.35,.0,.24),(-.15,.05,.18),(.45,-.15,.2))]
    fr=(1,.98,.92); [bx(m,q[0],q[1],fr,.01) for q in (((x,.83,-2.30),(1.96,.10,.24)),((x,2.68,-2.34),(1.86,.10,.12)),((x-.88,1.75,-2.34),(.10,1.9,.12)),((x+.88,1.75,-2.34),(.10,1.9,.12)),((x,1.75,-2.35),(.06,1.8,.06)),((x,1.75,-2.35),(1.7,.06,.06)))]
    for sx in(-1,1): P,F,U=grid(lambda u,v:(x+sx*(1.0+.40*u),.55+2.35*v,-2.24+.05*np.sin(u*20)),22,1); m.add(P,F,col=hexc('#4a8a7a'),angle=80,layer=FLAT)
    cyl(m,(x-1.5,2.92,-2.24),(x+1.5,2.92,-2.24),.03,.03,hexc('#8a4a34'),8)
    lat(m,[(0,0),(1.7,0),(1.7,.03),(0,.03)],(-.1,0,.1),hexc('#a8504a'),44,layer=FLAT); ring(m,(-.1,.03,.1),1.5,.03,(0,1,0),hexc('#ffd670'),44)
    A_=hexc('#3f7f6f'); T_=mat((-.35,0,-.55),rot((0,1,0),.35)); q=Mesh(); bx(q,(0,.30,0),(.95,.34,.90),A_,.07,layer=FLAT); bx(q,(0,.50,.05),(.66,.16,.74),np.array(A_)*1.15,.06,layer=FLAT); bx(q,(0,.85,-.38),(.92,1.05,.22),A_,.08,layer=FLAT); [bx(q,(s_*.42,.52,.04),(.18,.44,.86),np.array(A_)*.92,.07,layer=FLAT) for s_ in(-1,1)]; [bx(q,(s_*.38,.07,c_),(.08,.14,.08),hexc('#5d3230'),.0) for s_ in(-1,1) for c_ in(-.36,.36)]; m.merge(q,T_)
    lat(m,[(0,0),(.20,0),(.03,.05),(.03,.60),(.30,.62),(.30,.66),(0,.66)],(-1.35,0,-.35),hexc('#8a4a34'),28); lat(m,[(0,.66),(.05,.66),(.075,.75),(.065,.75),(.045,.68),(0,.68)],(-1.30,0,-.28),(1,.98,.92),20); cyl(m,(.33,0,-.02),(.24,.92,-.30),.014,.014,(1,1,.98),8); cyl(m,(.33,0,-.02),(.314,.16,-.07),.016,.016,hexc('#d8402f'),8)
    lat(m,[(0,0),(.22,0),(.03,.04),(.025,1.55),(0,1.55)],(-1.75,0,-1.55),hexc('#8a4a34'),24); lat(m,[(.30,1.50),(.17,1.90)],(-1.75,0,-1.55),hexc('#f4d8a0'),24)
    for x_,y_,c_ in((-1.05,2.0,'#7a5cc8'),(-.35,2.25,'#4a8fb0'),(-2.35,2.35,'#c85a4a')): bx(m,(x_,y_,-2.38),(.52,.62,.05),hexc('#8a4a34'),.01,layer=FLAT); bx(m,(x_,y_,-2.35),(.42,.52,.03),(1,.96,.86),.0,layer=FLAT); ico(m,(x_,y_+.05,-2.33),(.09,.11,.02),hexc(c_),2,layer=FLAT); ico(m,(x_,y_-.17,-2.33),(.15,.10,.02),hexc(c_),2,layer=FLAT)
    lat(m,[(0,0),(.10,0),(.13,.18),(0,.18)],(x-.55,.88,-2.26),hexc('#c8603f'),18); [m.add(*tube(curve([V(x-.55,1.04,-2.26),V(x-.55+.10*math.cos(a_),1.25,-2.26+.08*math.sin(a_)),V(x-.55+.24*math.cos(a_),1.22,-2.26+.15*math.sin(a_))],8),np.linspace(.03,.006,len(curve([(0,0,0),(1,0,0),(2,0,0)],8))),6)[:2],col=hexc('#5f9a50'),layer=FLAT) for a_ in np.linspace(0,6.28,9)[:-1]]
    c_=hexc('#e08a3a'); ico(m,(.85,.15,.42),(.30,.15,.20),c_,3,layer=FLAT); ico(m,(1.10,.17,.55),(.12,.10,.11),c_,3,layer=FLAT); [ico(m,(1.10+s_*.06,.27,.56),(.03,.05,.02),c_,1,layer=FLAT) for s_ in(-1,1)]; P,F,N=tube(curve([(.62,.08,.35),(.55,.07,.62),(.85,.07,.72)],12),.035,7); m.add(P,F,N,col=np.array(c_)*.85,layer=FLAT)
    w.add(m); w.kw={**DAY,'ambLo':(.40,.34,.50),'ambHi':(.62,.54,.62),'sunC':(1.12,1.0,.82),'ds':5.,'bgA':(.5,.4,.3),'bgB':(.5,.4,.3)}; w.light=dict(L=(.55,.70,.55),center=(0,1,0),size=13); return w
def who_window(F,t,T,D):
    w=F.world('sitting'); q=two(t); m=Mesh(); d=Mesh(); seated(m,(-.35,.02,-.50),.35,**GRAN,smile=.2,mouth=.15,wide=.5,blink=1. if .8<q<.92 else 0.,hd=(round(.25-.1*math.sin(q),2),-.12),up=1.); lap(m,(-.35,.02,-.50),.35); e=lerp((1.05,1.62,3.0),(.72,1.58,2.5),t/D); c=V(-.10,1.98+.03*math.sin(t*2),-.35); tun(d,c,.40*max(back(t/.3),.03),t*1.2,e); return F.go(w,e,(.12,1.38,-.7),42,[(m,True),(d,False)])
SCI=dict(fit='suit',col='#6a4a34',col2='#4a3630',hair='short',haircol='#4a2c1c',skin='a',tie='#2f8f8a',shirt='#fff4de',glasses=True)
@world
def world_lab26(R):
    w=World(R); m=Mesh(); m.add([(-4,0,-2.6),(4,0,-2.6),(4,0,4),(-4,0,4)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-4,-2.6),(4,-2.6),(4,4),(-4,4)])*.4,col=(.66,.52,.46),layer=6)
    for z_,n_ in((-2.6,1.),(3.4,-1.)): P,F,U=grid(lambda u,v:(-4+8*u,3.8*v,z_+0*u),1,1); m.add(P,F,n=np.tile([0,0,n_],(4,1)),uv=U,col=hexc('#5f7a5a')); bx(m,(0,.6,z_+.03*n_),(8,1.2,.06),hexc('#6a4030'),.0); [bx(m,(-3.6+.8*i,.6,z_+.07*n_),(.62,.9,.03),hexc('#7a4a38'),.01) for i in range(10)]; bx(m,(0,1.22,z_+.06*n_),(8,.08,.12),hexc('#5a3428'),.0)
    P,F,U=grid(lambda u,v:(-4+0*u,3.8*v,-2.6+6*u),1,1); m.add(P,F,n=np.tile([1.,0,0],(4,1)),uv=U,col=np.array(hexc('#5f7a5a'))*.92)
    r=np.random.default_rng(4); BC=['#c8803f','#4a8fb0','#7a9a4a','#a8504a','#d8c890','#5a4a7a']
    for z_,n_ in((-2.45,1.),(3.25,-1.)):
        for y in(1.75,2.35,2.95):
            bx(m,(-1.55,y,z_),(2.5,.06,.30),hexc('#5a3428'),.0)
            for i in range(9):
                x=-2.65+.28*i; h=r.uniform(.18,.34); c_=np.array(hexc(BC[r.integers(6)])); lat(m,[(0,0),(.085,0),(.085,h*.7),(.03,h*.85),(.03,h),(0,h)],(x,y+.03,z_),c_,14,layer=FLAT,gloss=.6); bx(m,(x,y+.03+h*.35,z_+.085*n_),(.09,.07,.02),(1,.96,.84),.0,layer=FLAT)
    bx(m,(1.35,2.25,-2.55),(1.5,1.2,.05),hexc('#8a5a3a'),.01); bx(m,(1.35,2.25,-2.52),(1.38,1.08,.04),hexc('#2f4a44'),.0,layer=FLAT); [ring(m,(1.0,2.35,-2.49),q_,.008,(0,0,1),(.85,.9,.85),30) for q_ in(.10,.20,.30)]; [m.add(*tube([(1.45,2.0+.1*i,-2.49),(1.45+.45-.05*i,2.0+.1*i,-2.49)],.007,4),col=(.85,.9,.85),emis=2) for i in range(6)]
    bx(m,(2.65,2.15,-2.53),(.52,.68,.04),(1,.96,.86),.0,layer=FLAT); bx(m,(2.65,2.42,-2.50),(.52,.15,.03),hexc('#d8402f'),.0,layer=FLAT); addtext(m,'1926',(2.65,2.08,-2.50),.20,(.2,.12,.14),depth=.02)
    bx(m,(0,.76,-1.05),(2.9,.08,1.0),hexc('#8a5438'),.01,layer=6); [bx(m,(s_*1.2,.37,-1.05),(.46,.74,.86),hexc('#6a4030'),.02) for s_ in(-1,1)]
    lat(m,[(0,0),(.13,0),(.13,.02),(.035,.20),(.035,.32),(.045,.33),(0,.33)],(-.85,.80,-1.2),hexc('#bfe0d8'),24,layer=FLAT,gloss=.8); lat(m,[(0,.01),(.122,.01),(.075,.105),(0,.105)],(-.85,.802,-1.2),hexc('#6fae6a'),24,layer=FLAT); lat(m,[(0,0),(.10,0),(.10,.02),(.025,.04),(.02,.13),(0,.13)],(-1.15,.80,-.95),hexc('#c9a24a'),18); ico(m,(-1.15,1.00,-.95),(.028,.06,.028),hexc('#5aa8ff'),2,emis=2)
    q=Mesh(); bx(q,(0,.02,0),(.20,.04,.26),hexc('#2a2430'),.01); bx(q,(0,.20,-.08),(.05,.34,.05),hexc('#c9a24a'),.01); bx(q,(0,.14,.02),(.16,.02,.16),hexc('#2a2430'),.0); cyl(q,(0,.18,.02),(0,.46,-.06),.035,.035,hexc('#c9a24a'),14); m.merge(q,mat((.98,.80,-1.25),rot((0,1,0),.5)))
    lat(m,[(0,0),(.12,0),(.10,.02),(.02,.04),(.02,.36),(0,.36)],(.62,.80,-1.38),hexc('#c9a24a'),20); lat(m,[(.17,.30),(.10,.42),(.03,.44)],(.62,.80,-1.38),hexc('#2f8f6a'),24); 
    for sx in(-1,1): bx(m,(sx*.135-.02,.812,-.74),(.26,.022,.36),(1,.98,.90),.005,R=rot((0,1,0),-.06),layer=FLAT)
    bx(m,(-.02,.806,-.74),(.56,.012,.40),hexc('#7a2f2a'),.003,R=rot((0,1,0),-.06),layer=FLAT); [m.add(*tube([(-.24,.826,-.86+.035*i),(-.08+.02*(i%2),.826,-.87+.035*i)],.0022,4),col=(.35,.3,.35),emis=2) for i in range(7)]
    bx(m,(0,.44,-.16),(.46,.05,.44),hexc('#6a4030'),.01); [bx(m,(s_*.2,.21,-.16+c_*.18),(.05,.42,.05),hexc('#6a4030'),.0) for s_ in(-1,1) for c_ in(-1,1)]; [bx(m,(s_*.2,.72,.04),(.045,.55,.045),hexc('#6a4030'),.0) for s_ in(-1,1)]; [bx(m,(0,y,.04),(.40,.06,.03),hexc('#6a4030'),.0) for y in(.72,.93)]
    w.add(m); w.kw={**DAY,'ambLo':(.26,.24,.40),'ambHi':(.42,.40,.50),'sunC':(.74,.68,.66),'ds':5.,'bgA':(.2,.2,.2),'bgB':(.2,.2,.2),'TR':4.2,'TP':(.62,1.12,-1.30),'TC':(.98,.80,.52)}; w.light=dict(L=(-.4,.8,.5),center=(0,1,0),size=13); return w
def spir(n,a1,r1): a=np.linspace(0,a1,n); r=r1*a/a1; return np.c_[.125+r*np.cos(a),0*a+.828,-.745+r*np.sin(a)*.95]
def lab_back(F,t,T,D):
    """from behind, then over the shoulder to the notebook"""
    w=F.world('lab26'); q=two(t); T0=T-t; m=Mesh(); d=Mesh(); k=ss(W('with a pretty')-T0-.35,W('STRANGE')-T0+.55,t); S_=spir(90,15.5,.105); g=ss(.2,D-.2,q); n=max(3,int(90*g)); tip=S_[n-1]; wr=lambda p:(-p[0],p[1],-p[2])   # he faces -z, so his own axes are turned round
    m.add(*tube(S_[:n],.0045,5),col=PK2,emis=2); hp=np.round(tip+V(.035,.085,.125),2); seated(m,(0,.02,-.20),math.pi,**SCI,chest=(0,.98,.08),headp=(0,1.29,.14),hd=(round(.05*math.sin(q),2),.34),wr=((-hp[0],hp[1]-.02,-hp[2]-.20),(.22,.85,.44)),hands=(((.10,-.38,.85),(.75,-.55,.0)),((-.25,-.10,1),(0,-1,0))),curl=(.9,.25)); pc=tip+V(.045,.115,.075); P,F_,N=tube([tip,tip+(pc-tip)*.12,pc],[.001,.0055,.0055],6); m.add(P,F_,N,col=hexc('#ffc93c'),layer=FLAT)
    e=lerp(lerp((.95,1.95,2.75),(.75,1.90,2.35),t/D),(.46,1.50,-.12),k); c=V(-.02,1.94+.03*math.sin(t*2),-.33); tun(d,c+V(0,.30,-.2)*k,.40*max(back(t/.3),.03),t*1.2,e) if k<.75 else None
    return F.go(w,e,lerp((.05,1.45,-.9),(.10,.80,-.76),k),lerp(42,34,k).item(),[(m,True),(d,False)],ds=lerp(5.,2.2,k).item())
# ------------------------------------------------ comparing notes
def panels(F,ims,cut=(.0,.0),sh=.035):
    H_,W_=ims[0].shape[:2]; o=np.zeros_like(ims[0]); y=np.arange(H_)[:,None]; x=np.arange(W_)[None]; b1=W_*(1/3)+W_*sh*(.5-y/H_)*2; b2=W_*(2/3)+W_*sh*(.5-y/H_)*2
    for k,(im,m_) in enumerate(zip(ims,((x<b1),(x>=b1)&(x<b2),(x>=b2)))): dx=int(round((k-1)*W_/3)); s_=np.roll(im,dx,1); o[m_]=s_[m_]
    lw=W_*.0045
    for b_ in(b1,b2): e=np.clip(lw-np.abs(x-b_)+.5,0,1)[...,None]; o=(o*(1-e)+np.array((255,247,232))*e).astype('u1')
    return o
def trio(F,t,T,D):
    """three separate rooms. Slowly, they look over"""
    q=two(t); T0=T-t; a=W('never')-T0-.15; b_=W('notes')-T0; u=ss(a,a+.4,q); v=ss(b_,b_+.35,q); ims=[]; z=1-.05*t/D
    w=F.world('bed'); m=sleeper(q,blink=1. if q<a else .25*(1-v),mouth=.12+.2*v,turn=1.05*u,look=.6*u,wide=.6*v,smile=0.); d=Mesh(); e=V(-1.62,2.18,-.02)*1.; tg=V(-2.06,1.28,-1.72); e=tg+(e-tg)*z; tun(d,(-2.05,1.60+.02*math.sin(t*2),-1.90),.32,t*1.2,e); ims.append(F.go(w,e,tg,46,[(m,True),(d,False)],ds=3.,mott=1.8,**NIGHT2))
    w=F.world('sitting'); m=Mesh(); lk=-u+2*v*u; seated(m,(-.35,.02,-.50),.35,**GRAN,wide=.4+.5*u,mouth=.1+.2*u,hd=(round(float(.0+.75*lk),2),-.08),look=round(float(.7*lk),1)); lap(m,(-.35,.02,-.50),.35); d=Mesh(); tg=V(-.24,1.40,-.40); e=tg+V(.75,.10,2.05)*z; tun(d,(-.24,1.86+.02*math.sin(t*2+1),-.40),.33,t*1.2,e); ims.append(F.go(w,e,tg,46,[(m,True),(d,False)],ds=3.))
    w=F.world('lab26'); m=Mesh(); seated(m,(0,.02,-.20),math.pi,**SCI,wr=((-.16,.86,.44),(.24,.85,.44)),hd=(round(float(.95*u),2),.22*(1-float(u))),look=round(float(.8*u),1),wide=.5*float(u),mouth=.15*float(v)); d=Mesh(); tg=V(0,1.40,-.28); e=tg+V(.10,.12,-2.05)*z; tun(d,(0,1.86+.02*math.sin(t*2+2),-.23),.33,t*1.2,e); ims.append(F.go(w,e,tg,46,[(m,True),(d,False)],ds=3.,TP=(.9,1.9,-1.9),TR=5.))
    return panels(F,ims)
def samething(F,t,T,D):
    """the rooms go away, and there is only one tunnel"""
    w=World(F.R); w.kw=VOID; w.light=dict(L=(-.2,.6,.8)); T0=T-t; d=Mesh(); a=W('they all')-T0; u=ss(a-.1,a+.95,t); c=W('same thing')-T0; pu=ss(c-.1,D+.6,t); r_=np.random.default_rng(3); tt=t*1.2
    for i in range(60): p=V(r_.uniform(-12,12),r_.uniform(-6,6),r_.uniform(-14,-5)); p[1]+=.25*math.sin(t*.8+i); ico(d,p,.03+.03*r_.random(),PK2*.55,1,emis=2)
    for i in(-1,0,1): floating(d,'tunnel',(i*3.05*(1-u),.55*(1-u)+.04*math.sin(t*2+i)*(1-u),-.02*abs(i)*4*u),1.02+.55*u,tt+(1-u)*i*.4) if u<.995 or i==0 else None
    q=(t-a-.8)/.7; ring(d,(0,0,-.5),1.7+2.4*eo(q),.07*(1-q),(0,0,1),PEA,60) if 0<q<1 else None
    e=lerp((0,.1,7.2),(0,0,2.35),pu); return F.go(w,e,(0,.02,-.3),44,[(d,False)],roll=.12*pu)
# ------------------------------------------------ what we'll need
def stripes(P,f): return (np.sin(f)>-.05).astype(float)
def zebra_body(R_=None):
    m=Mesh(); WH,BK=np.array((1.,.98,.93)),np.array((.13,.10,.15)); L=[((.46,.92,s_*.14),(.49,.50,s_*.135),(.47,.07,s_*.135)) for s_ in(-1,1)]+[((-.50,.95,s_*.15),(-.40,.53,s_*.145),(-.52,.07,s_*.14)) for s_ in(-1,1)]
    def legs(P): 
        d=None
        for a,b_,c in L: q=limb(P,[V(*a),V(*b_),V(*c)],[.115 if a[0]>0 else .15,.056,.045],.03); d=q if d is None else np.minimum(d,q)
        return d
    def neck(P): return C_(P,V(.52,1.14,0),V(.90,1.62,0),.20,.115)
    def body(P): d=E_(P,(0,1.04,0),(.64,.29,.26)); d=sm(d,E_(P,(.42,1.05,0),(.30,.31,.235)),.05); return sm(d,E_(P,(-.44,1.08,0),(.33,.31,.265)),.05)
    f=lambda P: sm(sm(body(P),neck(P),.10),legs(P),.045)
    t=march(f,(-.95,.0,-.45),(1.15,1.85,.45),.0125); P=np.asarray(t.vertices); db,dn,dl=body(P),neck(P),legs(P); u=V(.38,.48,0)/np.linalg.norm(V(.38,.48,0)); 
    fb=P[:,0]*30+np.sin(P[:,1]*7)*1.1+(P[:,0]<-.25)*(-(P[:,0]+.25)*28+(1.2-P[:,1])*26*np.clip((-P[:,0]-.25)*4,0,1)); fn=((P-V(.5,1.1,0))@u)*36; fl_=P[:,1]*46; w=np.exp(-np.stack([db,dn,dl],1)*28.); w/=w.sum(1)[:,None]; k=w.argmax(1); ph=np.where(k==0,fb,np.where(k==1,fn,fl_)); s_=stripes(P,ph); s_[(P[:,1]<.80)&(k==0)&(np.abs(P[:,2])<.12)]=0; s_[P[:,1]<.10]=1
    m.add(P,np.asarray(t.faces),n=np.asarray(t.vertex_normals),uv=np.zeros((len(P),2)),col=WH*(1-s_[:,None])+BK*s_[:,None],oid=newid(),layer=FLAT)
    for i in range(22): x=i/21; p=V(.50,1.33,0)+(V(.86,1.80,0)-V(.50,1.33,0))*x; ico(m,p,(.045,.085,.022),BK if i%4<2 else WH,1,layer=FLAT)
    return m
def zebra_head(mouth=0.,blink=0.,ear=0.):
    """faces +z"""
    m=Mesh(); WH,BK=np.array((1.,.98,.93)),np.array((.13,.10,.15)); f=lambda P: sm(sm(E_(P,(0,.02,0),(.115,.135,.14)),C_(P,V(0,-.01,.06),V(0,-.13,.30),.095,.066),.05),E_(P,(0,-.155,.335),(.078,.070,.075)),.03); t=march(f,(-.2,-.3,-.2),(.2,.22,.46),.0075); P=np.asarray(t.vertices); s_=stripes(P,np.where(P[:,2]>.05,np.abs(P[:,0])*95+P[:,2]*10,np.hypot(P[:,0]*1.0,P[:,1]-.0)*62+P[:,2]*30)); s_[P[:,2]>.27]=1; m.add(P,np.asarray(t.faces),n=np.asarray(t.vertex_normals),uv=np.zeros((len(P),2)),col=WH*(1-s_[:,None])+BK*s_[:,None],oid=newid(),layer=FLAT)
    for sx in(-1,1):
        ico(m,(sx*.085,.035,.085),(.030,.034*(1-.9*blink),.030),(1,.98,.94),3,layer=FLAT); ico(m,(sx*.094,.035,.108),(.016,.020*(1-.9*blink),.010),(.10,.06,.08),2,layer=FLAT); ico(m,(sx*.092,.044,.118),.0045,(1,1,1),1,emis=2); ico(m,(sx*.030,-.140,.405),(.012,.016,.006),(.42,.34,.38),1,layer=FLAT)
        P,F=loft([V(sx*.065,.12,-.01),V(sx*(.10+.03*ear),.19,-.01),V(sx*(.115+.05*ear),.275,.0)],[.028,.042,.006],.014,(1,0,.25*sx),10); m.add(P,F,col=WH,layer=FLAT); P,F=loft([V(sx*.070,.135,.008),V(sx*(.10+.03*ear),.19,.010),V(sx*(.112+.05*ear),.25,.010)],[.014,.024,.004],.006,(1,0,.25*sx),8); m.add(P,F,col=BK,layer=FLAT)
    ico(m,(.012*math.sin(mouth*6),-.222-.012*abs(math.sin(mouth*6)),.325),(.050,.022,.052),BK*1.25,2,layer=FLAT)
    if mouth: P,F,N=tube(curve([(.02,-.215,.375),(.09,-.235,.42),(.17,-.205,.43)],8),.006,5); m.add(P,F,N,col=hexc('#9ac04a'),layer=FLAT)
    for i in range(6): ico(m,(0,.15+.028*math.sin(i*1.1),.04-.035*i),(.020,.055,.028),BK if i%2 else WH,1,layer=FLAT)
    return m
@world
def world_savanna(R):
    w=World(R); m=Mesh(); terrain(m,lambda x,z:.06*np.sin(x*.5)*np.cos(z*.4),-30,30,-40,10,60,hexc('#e8b04a'),107,uvs=.08); ridge(m,-39,-60,60,2.2,3.2,4,hexc('#b88a9a')); ridge(m,-37,-60,60,.6,2.0,9,hexc('#d8986a'))
    r=np.random.default_rng(6)
    for x,z,s_ in((-6.5,-13,1.),(8.5,-19,1.2),(17,-28,1.3)):
        P,F,N=tube(curve([(x,0,z),(x+.2*s_,1.6*s_,z),(x-.1,2.7*s_,z)],10),np.linspace(.24,.12,len(curve([(x,0,z),(x+.2*s_,1.6*s_,z),(x-.1,2.7*s_,z)],10)))*s_,8); m.add(P,F,N,col=hexc('#7a4a34')); [m.add(*tube([(x,2.4*s_,z),(x+a_*s_,3.4*s_,z+.3*a_)],.09*s_,6)[:2],col=hexc('#7a4a34')) for a_ in(-1.3,-.4,1.1)]; [ico(m,(x+a_*s_,3.55*s_+b_,z),(1.5*s_,.34*s_,1.1*s_),np.array(hexc('#6f9a45'))*c_,2,angle=25) for a_,b_,c_ in((-1.5,0,1.),(0.,.35,1.12),(1.5,.05,.95))]
    for i in range(150): x,z=r.uniform(-9,9),r.uniform(-9,3.2); (tuft(m,x,.02,z,r.uniform(.16,.36),i,np.array(hexc('#d8a040'))*r.uniform(.8,1.1)) if abs(z)>.5 or abs(x)>1.2 else None)
    ico(m,(5.2,8.6,-38),(2.0,2.0,.2),(1.,.93,.70),3,emis=2); [cloud(m,(-14+16*i,11+1.5*i,-37),3.2,i+3,(1.,.95,.88)) for i in range(3)]; w.add(m); w.zb=w.add(zebra_body()); w.kw={**DAY,'bgA':hexc('#ffd9a0'),'bgB':hexc('#5fb0e0'),'ds':6.,'fade':60.,'sunC':(1.14,1.04,.86)}; w.light=dict(L=(-.5,.6,.65),center=(0,1,-2),size=26); return w
def zebra(F,t,T,D):
    w=F.world('savanna'); q=two(t); m=Mesh(); T0=T-t; k=W('ZEBRA')-T0; tn=ss(k-.25,k+.10,q); w.zb.M=mat((-.15,0,0),rot((0,1,0),-.18)); Hm=zebra_head(mouth=q+.01,blink=1. if k+.45<q<k+.55 else 0.,ear=.6*math.sin(q*5)*(q>k)); yaw=lerp(1.35,.12,tn).item(); hp=V(-.15,0,0)+rot((0,1,0),-.18)@V(.93,1.71+.02*math.sin(q*3),0); m.merge(Hm,mat(hp,rot((0,1,0),yaw)@rot((1,0,0),.12),1.12))
    x=-1.0; P,F_,N=tube(curve([V(-.78,1.12,.12),V(-.98,.85,.16),V(-.95+.10*math.sin(q*5),.55,.18)],10),np.linspace(.03,.016,len(curve([(0,0,0),(1,1,0),(2,0,0)],10))),6); m.add(P,F_,N,col=(.98,.95,.9),layer=FLAT); ico(m,V(-.95+.10*math.sin(q*5),.50,.18),(.035,.10,.035),(.13,.10,.15),2,layer=FLAT)
    e=lerp((1.9,1.35,4.7),(1.35,1.45,3.6),eo(t/D)); return F.go(w,e,(.12,1.08,0),40,[(m,True)])
def maptex():
    """a creased paper street map"""
    from PIL import ImageFilter; N=1024; K=2; S_=N*K; im=Image.new('RGBA',(S_,S_),(250,240,214,255)); d=ImageDraw.Draw(im); r=np.random.default_rng(5)
    for i in range(9): c=r.uniform(0,S_,2); z=r.uniform(130,330); d.polygon([tuple(c+z*r.uniform(.7,1.2)*np.array((math.cos(a),math.sin(a)))) for a in np.linspace(0,6.28,11)[:-1]],fill=[(188,214,150,255),(244,212,160,255),(206,224,176,255)][i%3])
    x=np.linspace(-50,S_+50,60); y=S_*.62+170*np.sin(x/330)+60*np.sin(x/140); d.line(list(zip(x,y)),fill=(120,186,214,255),width=92,joint='curve')
    for i in range(9): a=S_*(i+.5)/9; d.line([(a+40*math.sin(i),0),(a-60*math.cos(i*2),S_)],fill=(255,255,255,255),width=22 if i%3 else 44); d.line([(0,a+50*math.sin(i*3)),(S_,a-40*math.cos(i))],fill=(255,255,255,255),width=22 if i%3 else 44)
    p=[(300,1700),(520,1420),(860,1500),(1000,1050),(1340,980),(1500,560)]
    for i in range(len(p)-1): a,b_=np.array(p[i],float),np.array(p[i+1],float); n=int(np.linalg.norm(b_-a)/70); [d.line([tuple(a+(b_-a)*(j+.15)/n),tuple(a+(b_-a)*(j+.7)/n)],fill=(255,79,163,255),width=34) for j in range(n)]
    c=p[-1]; [d.line([(c[0]-90,c[1]-90*q),(c[0]+90,c[1]+90*q)],fill=(214,50,60,255),width=44) for q in(-1,1)]
    for i in range(1,4): d.line([(S_*i/4,0),(S_*i/4,S_)],fill=(196,176,150,255),width=9)
    for i in range(1,3): d.line([(0,S_*i/3),(S_,S_*i/3)],fill=(196,176,150,255),width=9)
    d.rectangle([14,14,S_-14,S_-14],outline=(110,70,60,255),width=26); return tex.fin(im)
if not hasattr(tex,'_all0'): tex._all0=tex.all_tex; tex.all_tex=lambda: tex._all0()+[maptex()]
MAPL=8
@world
def world_head2(R):
    """someone seen from behind, with the back of the head taken off"""
    w=World(R); K=9.; h=Mesh(); h.merge(head2(skin='b',hair='short',haircol='#3a2620'),mat((0,0,0),None,K)); w.skull=w.add(h,cast=False); w.skull.clip=True; bw=1.62; m=Mesh()
    pc=curve([(-7,-4.2,-.2),(-3.0,-2.95,-.3),(-1.0,-2.15,-.25),(1.0,-2.15,-.25),(3.0,-2.95,-.3),(7,-4.2,-.2)],50); P,F,N=tube(pc,np.interp(np.abs(pc[:,0]),[0,1.0,2.6,7],[.80,.85,1.35,1.5]),28); m.add(P,F,col=hexc('#2f7f8a'),angle=70,layer=FLAT)
    # the cut edge, and the brain
    n=norm(V(0,.80,-1.)); w.cn=n; w.cd=.34; A,Fa=h.v[0],h.f[0]; hs=Mesh(); hs.merge(head2(skin='b',hair='bald',haircol='#3a2620'),mat((0,0,0),None,K)); A,Fa=hs.arr(); tm=trimesh.Trimesh(A[:,:3],Fa,process=True); sc=trimesh.load_path(trimesh.intersections.mesh_plane(tm,n,n*w.cd)); lo=max(sc.discrete,key=lambda q:np.linalg.norm(np.diff(q,axis=0),axis=1).sum()); lo=np.array(lo)[::max(1,len(lo)//70)]; lo=np.r_[lo,lo[:1]]; P,F,N=tube(lo,.075,10,False); m.add(P,F,N,col=(1.,.95,.84),layer=FLAT); P,F,N=tube(lo+n*.05,.045,8,False); m.add(P,F,N,col=hexc('#d8604a'),layer=FLAT)

    def br(P):
        q=np.abs(P[:,0]); d=E_(P,(0,.46,-.12),(.70,.70,.84)); g=np.sin(q*9+2.4*np.sin(P[:,1]*4.6+P[:,2]*3.)+1.5*np.sin(P[:,2]*5+q*3)); d=d+.075*np.exp(-(g/.30)**2)-.02; return d+.16*np.exp(-(q/.045)**2)
    t=march(br,(-.9,-.4,-1.15),(.9,1.35,.9),.022); m.tm(t,col=hexc('#f6c9a0'),angle=80,layer=FLAT)
    r=np.random.default_rng(3); w.add(m); w.kw={**DAY,'bgA':hexc('#3a2a6a'),'bgB':hexc('#5a3f92'),'ds':5.,'ambLo':(.44,.38,.62),'ambHi':(.66,.60,.76)}; w.light=dict(L=(-.45,.65,-.75),center=(0,0,0),size=9); return w
def maphead(F,t,T,D):
    w=F.world('head2'); q=two(t); T0=T-t; m=Mesh(); d=Mesh(); k=ss(.15,W('HEAD')-T0+.25,t); wd=.62
    # the map lies on the back of the brain; its lower edge lifts and curls out
    nv,nu=34,18; ph=np.linspace(0,1,nv+1); cy,cz,ry,rz=.46,-.12,.70*1.09,.84*1.09; f0,f1=1.12,-.62; vp=lerp(1.02,.22,k).item(); Y=[];Z=[];K_=[]; y,z,an=0,0,0; L=1.62/nv
    for v in ph:
        if v<=vp or not Y: f=f0+(f1-f0)*v; y,z=cy+ry*math.sin(f),cz-rz*math.cos(f); an=math.atan2(-ry*math.cos(f),-rz*math.sin(f)); K_.append(1.)   # an: which way the sheet is heading, as (dy,dz)
        else: x_=(v-vp); an2=an-(.10+2.9*x_)*k*1.0*0-0.; dy,dz=math.sin(an),math.cos(an); an-=(1.9*k)*(1./nv)*(1+1.6*x_); y+=L*dy; z+=L*dz; K_.append(max(0,1-x_*2.2))
        Y.append(y); Z.append(z)
    Y=np.array(Y)+.025*np.sin(q*5+ph*3)*k*ph**2; Z=np.array(Z); K_=np.array(K_)
    def sheet(u,v): x=(u-.5)*2*wd; kk=np.interp(v,ph,K_); bow=1-np.sqrt(np.maximum(1-(x/.78)**2,0)); f=f0+(f1-f0)*v; return x*(1-.04*kk),np.interp(v,ph,Y)-.70*bow*np.sin(f)*kk*(v<2),np.interp(v,ph,Z)+.90*bow*np.cos(f)*kk-.014*np.abs(((v*3)%1)-.5)*(1-kk)
    P,F_,U=grid(sheet,nu,nv); m.add(P,F_,uv=np.c_[1-U[:,0],1-U[:,1]],col=(1,1,1),layer=MAPL,angle=70)
    a=lerp(.62,.30,t/D).item(); e=V(5.6*math.sin(a),1.75,-5.6*math.cos(a))*lerp(1.0,.86,eo(t/D)).item(); return F.go(w,e,(.12,.12,-.35),40,[(m,True),(d,False)],clipN=tuple(w.cn),clipD=w.cd)
def dogface(m,c,s_,k,t,col=(1,1,1),R_=None,ear='#c8803f'):
    """nose, eyes, ears and a tongue, popping on; faces +z"""
    if k<.03: return
    q=Mesh(); 
    for sx in(-1,1):
        fl_=.12*math.sin(t*9+sx); P,F=loft(curve([V(sx*.42,.55,0),V(sx*.74,.62,.05),V(sx*(.92+fl_*.3),.20,.10),V(sx*(.86+fl_),-.22,.12)],14),np.interp(np.linspace(0,1,len(curve([V(0,0,0),V(1,0,0),V(2,0,0),V(3,0,0)],14))),[0,.15,.4,.8,1],[.03,.13,.22,.26,.08]),.07,(0,0,1) if False else (1,.3*sx,0),14); q.add(P,F,col=hexc(ear),layer=FLAT)
        ico(q,(sx*.27,.24,.40),(.115,.135,.07),(1,1,1),3,layer=FLAT); ico(q,(sx*.25,.22,.47),(.060,.075,.03),(.10,.06,.08),2,layer=FLAT); ico(q,(sx*.23,.26,.50),.018,(1,1,1),1,emis=2)
    ico(q,(0,-.12,.44),(.36,.25,.24),np.array(col)*1.0,3,layer=FLAT); ico(q,(0,-.02,.69),(.125,.092,.075),(.12,.08,.10),3,layer=FLAT,gloss=1.2); P,F,N=tube(curve([(-.20,-.20,.62),(-.08,-.27,.67),(0,-.20,.69),(.08,-.27,.67),(.20,-.20,.62)],18),.016,6); q.add(P,F,N,col=(.12,.08,.10),layer=FLAT); ico(q,(.02,-.36-.02*math.sin(t*14),.60),(.085,.13,.035),hexc('#f07a6a'),2,layer=FLAT)
    m.merge(q,mat(c,R_,s_*k))
@world
def world_meadow(R):
    w=World(R); m=Mesh(); hl=lambda x,z:.9*np.sin(x*.16+1)*np.cos(z*.13)-.03*z-.4+.9*np.exp(-((x-7)/4)**2-((z+8)/5)**2); terrain(m,hl,-34,34,-40,12,70,hexc('#7fc05a'),107,uvs=.1); w.hl=hl; ridge(m,-39,-70,70,5.5,6,8,hexc('#7f9ad0'),snow=(1,1,1)); ridge(m,-37,-70,70,2.,3.2,3,hexc('#5f9a7a')); r=np.random.default_rng(8)
    for i in range(110): x,z=r.uniform(-9,9),r.uniform(-9,4.5); tuft(m,x,hl(x,z),z,r.uniform(.14,.30),i)
    for i in range(26): x,z=r.uniform(-8,8),r.uniform(-7,3.5); y=hl(x,z); cyl(m,(x,y,z),(x,y+.28,z),.012,.012,(.3,.55,.25),5); ico(m,(x,y+.30,z),(.07,.03,.07),hexc(['#ffffff','#ffd63d','#ff8a4a'][i%3]),1,layer=FLAT)
    # the computer, on a picnic table
    y=hl(-2.6,1.2); w.pc=V(-2.6,y+.86,1.2); bx(m,(-2.6,y+.80,1.2),(2.3,.10,1.3),hexc('#a8704a'),.02,layer=6); [bx(m,(-2.6+a_,y+.38,1.2+b_),(.12,.8,.12),hexc('#8a5438'),.0) for a_ in(-.95,.95) for b_ in(-.45,.45)]
    q=Mesh(); bg=hexc('#e6dcc0'); bx(q,(0,.11,0),(.92,.20,.80),bg,.03,layer=FLAT); bx(q,(.22,.12,.41),(.34,.05,.02),np.array(bg)*.6,.0,layer=FLAT); bx(q,(0,.62,.02),(.86,.74,.66),bg,.05,layer=FLAT); bx(q,(0,.62,-.34),(.6,.5,.2),np.array(bg)*.92,.05,layer=FLAT); bx(q,(0,.65,.35),(.70,.54,.03),hexc('#2a2f3a'),.03,layer=FLAT); bx(q,(0,.05,.72),(.86,.07,.30),bg,.02,R=rot((1,0,0),.08),layer=FLAT); [bx(q,(-.34+.075*i,.095,.64+.07*j),(.055,.03,.05),(1,.98,.92),.0,R=rot((1,0,0),.08),layer=FLAT) for i in range(10) for j in range(3)]
    w.pr=rot((0,1,0),.42); m.merge(q,mat(w.pc,w.pr)); x,z=6.2,-7.; yy=hl(x,z); P,F,N=tube(curve([(x,yy-.2,z),(x+.15,yy+1.5,z),(x,yy+2.6,z)],10),.26,9); m.add(P,F,N,col=hexc('#8a5a3f')); [ico(m,(x+a_,yy+3.3+b_,z+c_),d_,np.array(hexc('#4f9a4a'))*e_,2,angle=22) for a_,b_,c_,d_,e_ in((-.9,0,0,1.1,1.),(.9,.1,0,1.1,.95),(0,.8,0,1.25,1.1),(0,-.1,.5,1.1,1.05))]; w.tree=V(x,yy+3.5,z+1.3)
    x,z=2.6,-1.6; yy=hl(x,z); t=facetrock((x,yy+.35,z),(1.0,.75,.7),4,.5,.12,.06); m.tm(t,col=(.72,.70,.76),angle=30); w.rock=V(x,yy+.62,z+.45)
    w.add(m); c=Mesh(); cloud(c,(0,0,0),2.6,11); w.cl=w.add(c); c2=Mesh(); cloud(c2,(-17,14,-36),3.6,5); cloud(c2,(19,15,-36),3.,8); w.add(c2); w.kw={**DAY,'bgA':hexc('#cdeefa'),'bgB':hexc('#3a93e6'),'ds':9.,'fade':60.}; w.light=dict(L=(-.35,.65,.75),center=(0,2,-2),size=28); return w
def dogcloud(F,t,T,D):
    """a computer, a cloud, and then dogs in everything"""
    w=F.world('meadow'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k1=W('DOGS')-T0-.05; ke=W('everything')-T0; C=V(1.2+.10*t,5.6+.08*math.sin(t*1.5),-6.); w.cl.M=mat(C); pop=lambda t0: back((t-t0)/.28) if t>t0 else 0.
    dogface(m,C+V(0,.35,1.15),1.75,pop(k1),t); dogface(m,w.tree,1.25,pop(ke-.02),t,hexc('#5faa55'),ear='#3a7a3f'); dogface(m,w.rock,.78,pop(ke+.24),t,(.78,.76,.82),ear='#7a7488')
    # the screen shows what it has found
    o=w.pc+w.pr@V(0,.65,.372); g=(.35,1.,.62); on=t>k1; 
    if not on: a=np.linspace(0,6.283,25); y_=.17*math.sin(q*4); [m.add(*tube([o+w.pr@V(-.30,.19-.075*i,0),o+w.pr@V(-.30+.12+.4*abs(math.sin(i*2.1+int(q*8))),.19-.075*i,0)],.010,4),col=g,emis=2) for i in range(6)]
    else: L_=Mesh(); addtext(L_,'DOG',(0,-.09,0),.25,g,depth=.01,emis=2); m.merge(L_,mat(o,w.pr,min(1.15,pop(k1)))) if int((t-k1)*2.5)%4!=3 else m.merge(L_,mat(o,w.pr))
    y3=back((t-ke-.40)/.28) if t>ke+.40 else 0.; dogface(m,w.pc+w.pr@V(0,1.12,-.05),.42,y3,t,hexc('#e6dcc0'),R_=w.pr,ear='#b8a888') if False else None
    e=lerp((-3.1,1.9,6.6),(-.9,2.5,9.0),ss(-.2,k1+.6,t)); return F.go(w,e,lerp((-1.5,2.3,-1),(.9,3.0,-3),ss(-.2,k1+.6,t)),46,[(m,True),(d,False)])
SH=[(0,bed_top),(W('it\'s dark')-.15,bed_face),(W('Your eyes')-.05,pov_close),(W('so there')if False else W('nothing')-.1,behind),(W('Then you')-.08,eyes_open),(W('and it\'s gone')-.10,pov_open),(W('A lot of')-.15,flats),(W('back:',end=True)-.05,four),(W('They show')-.05,who_sleep),(W('for people losing')-.05,who_window),(W('and for a scientist')-.02,lab_back),(W('Most of')-.10,trio),(W('So why')-.10,samething),(W('To find out')-.08,zebra),(W('a map')-.08,maphead),(W('and a computer')-.05,dogcloud)]
class R(Reel):
    def __init__(s2,shots,lab=(),notes=()): s2.n=1; s2.dur=s.dur; s2.shots=sorted(shots,key=lambda q:q[0]); s2.lab=list(lab); s2.notes=notes
    def frame(s2,F,T):
        im=Reel.frame(s2,F,T); return fm.fade(im,1-ss(s2.dur-.55,s2.dur-.10,T)) if T>s2.dur-.55 else im
