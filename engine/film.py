from worlds import *
from PIL import ImageDraw, ImageFont
from paths import asset
FPS=24; DUR=77.5
def ss(a,b_,x): x=np.clip((x-a)/(b_-a),0,1); return x*x*(3-2*x)
def eo(x): x=np.clip(x,0,1); return 1-(1-x)**3
def back(x): x=np.clip(x,0,1); c=1.9; return 1+(c+1)*(x-1)**3+c*(x-1)**2
def lerp(a,b_,t): return np.asarray(a,float)*(1-t)+np.asarray(b_,float)*t
def two(t): return math.floor(t*12)/12   # animate on twos
CYL=(.30,1.15,1.5)
def dart(m,path,s0,s1,r,col=CY,oid=None):
    """glossy tapered streak along a polyline between arclengths s0..s1"""
    path=np.asarray(path,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; s0,s1=max(0,s0),min(d[-1],s1)
    if s1-s0<.02: return
    n=14; q=np.linspace(s0,s1,n); q=np.unique(np.r_[q,d[(d>s0)&(d<s1)]]); p=np.stack([np.interp(q,d,path[:,k]) for k in range(3)],1); u=(q-s0)/(s1-s0); P,F,N=tube(p,r*np.clip(np.minimum(u*1.25,(1-u)*7),0.02,1)**.7,8); m.add(P,F,N,col=col,emis=1,oid=oid)
_let={}
def letters(s,size):
    k=(s,size)
    if k not in _let:
        L=[];x=0
        from fontTools.ttLib import TTFont
        for ch in s:
            ms,w=text3d(ch,size,size*.24); m=Mesh()
            f1=newid()
            for t in ms:
                t.apply_translation((-w/2,-size*.35,-size*.12)); fr=t.face_normals[:,2]>.5; m.tm(trimesh.Trimesh(t.vertices,t.faces[~fr],process=True),col=(.45,.55,.62),emis=2,oid=f1+5000); m.tm(trimesh.Trimesh(t.vertices,t.faces[fr],process=True),col=(1,1,1),emis=2,oid=f1)
            L.append((m,x+w/2,w)); x+=w*1.03
        _let[k]=(L,x)
    return _let[k]
def word3d(s,size,c,R_,col,t,spread=1.,amp=.07):
    L,W=letters(s,size); m=Mesh()
    for i,(g,x,w) in enumerate(L):
        A,F=g.arr(); A=A.copy(); A[:,8:11]*=np.array(col); wob_=amp*size*math.sin(t*9-i*.9); T=mat(np.asarray(c)+R_@V((x-W/2)*spread,wob_,0),R_@rot((0,0,1),.06*math.sin(t*7+i*1.3))); A[:,:3]=A[:,:3]@T[:3,:3].T+T[:3,3]; A[:,3:6]=A[:,3:6]@T[:3,:3].T; m.v.append(A.astype('f4')); m.f.append((F+m.n).astype('u4')); m.n+=len(A)
    return m
def face_cam(c,eye,up=(0,1,0)): z=norm(np.asarray(eye)-np.asarray(c)); x=norm(np.cross(up,z)); return np.c_[x,np.cross(z,x),z]
IDLE=dict(wr=((-.27,.86,.16),(.27,.86,.16)))
TORCH=dict(wr=((-.27,.88,.14),(.26,.98,.26)),hands=(((-.1,-1,.15),(1,0,.1)),((0,-.1,1),(-1,0,0))),torch=(1,(.12,.8,.6)),curl=(.3,.9))
CUP=dict(wr=((-.155,1.44,.26),(.26,.98,.28)),hands=(((.35,.85,.35),(.9,0,.3)),((0,-.1,1),(-1,0,0))),torch=(1,(.12,.8,.6)),curl=(.3,.9),elb=((-1,-.7,.1),(.9,-.6,-.3)))
class Film:
    def __init__(s,W=1920,H=1080,ss_=2):
        s.R=Renderer(W,H,ss_,tsize=1536 if W>1000 else 1024); s.R.textures(tex.all_tex()); s.w={}; s.asp=W/H; s.W,s.H=W,H
    def world(s,k):
        if k not in s.w: s.w[k]=globals()['world_'+k](s.R)
        return s.w[k]
    def go(s,w,e,t,f,extra=(),sun=True,roll=0,**kw):
        R=s.R; R.objs=w.objs; R.set_light(**w.light); ob=[Obj(R,m,cast=c) for m,c in extra if m.n]
        im=R.render(lookat(e,t,roll=roll),persp(f,s.asp,.05,600),np.asarray(e,float),extra=ob,sun=sun,**{**w.kw,**kw}); [release(o) for o in ob]; return im
    def pmesh(s,pos,yaw,**k):
        m=Mesh(); m.merge(person(**k),mat(pos,rot((0,1,0),yaw))); return m
F_=Film
def fl(t,a=.06): return 1+a*math.sin(t*23)+a*.6*math.sin(t*37+1)
def black(F): return np.zeros((F.H,F.W,3),'u1')
def fade(im,k): return (im.astype('f4')*k).astype('u1')
# ---- A: ember dies, eyes in the dark
def A(F,t,T):
    if t>10.4: return black(F)
    if t<3.3:
        w=F.world('hall'); k=(1-ss(1.3,2.85,t))*ss(.35,.9,t); fl_=max(k,.0)*fl(two(t),.10); tip=V(5.05,1.62,.30)
        m=Mesh(); H=F.pmesh((5,.05,0),0,**{**TORCH,'wr':((-.27,.88,.14),(.10,1.16,.26)),'torch':(1,(.02,1,.12)),'head_kw':dict(look=-.4)}); 
        r=np.random.default_rng(4); e=Mesh(); base=V(5.105,1.665,.45); tw=int(two(t)*12)
        for i in range(16):
            a_=r.uniform(-1.3,1.3); h_=r.uniform(-.07,.10); s_=r.uniform(.003,.0075)*(1-.25*abs(h_)/.1); die=r.uniform(.25,1.); g_=max(0,k-1+die)/die if i else k**.4; tk=.7+.3*math.sin(tw*1.7+i*2.1)
            if g_*tk>.04: q=V(5.10+.062*math.sin(a_),1.665+h_,.437+.060*math.cos(a_)); ico(e,q,(s_*1.4*g_**.5,s_*g_**.5,.006),np.array((1.,.38+.42*g_*tk,.10+.25*g_*tk*(i%3==0)))*(.45+.55*g_),2,emis=2)
        e_=lerp((5.02,1.60,1.55),(5.05,1.62,1.30),t/3.3); im=F.go(w,e_,lerp((5.06,1.58,.2),(5.09,1.64,.3),t/3.3),34,[(H,True),(e,False),],sun=False,TR=.47*max(fl_,.02)+.02,TP=tuple(base+V(-.05,.02,.10)),TC=(1.45,.92,.50),tseed=two(t)*3,ds=2.2,mott=2.2,bright=max(.015,min(1,k*1.25)),ambLo=(.012,.018,.04),ambHi=(.02,.035,.06))
        return fade(im,1-ss(2.7,3.25,t))
    # eyes only
    m=Mesh(); u=two(t)-4.6; w=World(F.R); w.light=dict(L=(0,1,0)); w.kw=dict(NIGHT,bgA=(0,0,0),bgB=(0,0,0),ink=(0,0,0))
    if u<0: return black(F)
    op=back(u/.25)
    for b0 in (1.05,2.7,2.95,4.55): op*=1-max(0,1-abs(u-b0)/.10)
    look=(-.8 if .5<u<1.5 else (.85 if 1.5<=u<2.6 else (0 if u<4.2 else .5))); wide=1. if u<3.4 else .75
    for s_ in (-1,1):
        ico(m,(s_*.040,0,0),(.027,.030*wide*max(op,.03),.012),(.97,.96,.90),3,emis=2); ico(m,(s_*.040+.011*look,-.001,.011),(.0125,.0145*max(op,.03),.004),(.05,.03,.06),2,emis=2); ico(m,(s_*.040+.011*look+.004,.005,.0165),(.0036,.0036*max(op,.03),.002),(1,1,1),1,emis=2)
    return F.go(w,(.02,.02,1.25-.03*t*.3),(0,.0,0),30,[(m,False)],sun=False,ds=1.)
# ---- B: hello out / hello back
def hello(F,t): pass
def B1(F,t,T):  # over the shoulder, word flies away. t 0..1.75
    w=F.world('hall'); w.sec.vis=False; q=two(t); m0=V(3.1,1.95,.05); far=V(33.5,3.4,-.6); u=ss(0,1.55,t)**1.15; c=m0+(far-m0)*u+V(0,1.0*math.sin(u*3.14),0)
    eye=lerp((-1.0,2.15,1.9),(-.35,2.25,1.75),eo(t/1.9)); hp=F.pmesh((2,.05,0),math.pi/2,**{**CUP,'chest':(0,1.32,.02+.05*ss(0,.12,q)),'headp':(0,1.60,.05+.07*ss(0,.12,q)),'head_kw':dict(mouth=1. if q<.7 else .3,wide=.6)})
    sz=.30+1.9*u; wd=word3d('HELLO?',sz,c,face_cam(c,eye),CY,t); d=Mesh(); L=np.linalg.norm(far-m0); path=np.array([m0+(far-m0)*x+V(0,1.0*math.sin(x*3.14),0) for x in np.linspace(0,1,30)])
    for i in range(6): a=i*1.047+t*2; o=V(0,math.sin(a),math.cos(a))*(.10+.75*u); dart(d,path+o*np.linspace(.3,1.3,30)[:,None],u*L-2.2-4.5*u-.3*i,u*L-.5-.15*i,.022+.045*u)
    return F.go(w,eye,lerp((9,2.3,-.5),(12,2.5,-.6),eo(t/1.9)),50,[(hp,True),(wd,False),(d,False)],sun=False,TP=tuple(c+V(.25,.35,.2)),TR=8.5+3*u,TC=CYL,bright=ss(0,.10,t)*1.05,tseed=0)
def B2(F,t,T): # from the far wall, word hits, comes back at camera dark. 
    w=F.world('hall'); q=two(t); eye=lerp((31.2,2.0,2.3),(30.6,2.2,2.1),t/3); me=V(2.25,1.6,0)
    d=Mesh(); ex=[]
    hp=F.pmesh((2,.05,0),math.pi/2,**{**CUP,'head_kw':dict(mouth=.2,wide=1.)}); ex.append((hp,True)); TP=(20,2.6,0);TR=5.;k=1.
    # echo 1 travels from wall back to person, echo 2 starts from the side wall, darker
    c1=np.array(CY)*V(.78,.80,.95); c2=np.array(CY)*V(.42,.50,.74)
    u=np.clip(t/1.35,0,1); p0,p1=V(25.2,3.2,-1.7),V(3.2,2.0,0); 
    if t<1.45:
        c=lerp(p0,p1,ss(0,1,u)**1.0); sz=1.05-.10*u; ex.append((word3d('HELLO?',sz,c,face_cam(c,eye),c1,t),False)); pa=[p0+(p1-p0)*x for x in np.linspace(0,1,12)]; L=np.linalg.norm(p1-p0); s_=ss(0,1,u)*L
        for i in range(5): a=i*1.257; dart(d,np.array(pa)+V(0,math.sin(a),math.cos(a))*.75,s_-4.5-.4*i,s_-.4,.055,c1)
        TP=tuple(c+V(1.,.2,0)); TR=9.
        if t<.28: # impact star
            for i in range(12): a=i*.5236; g=V(-.35,math.sin(a),math.cos(a)); o=V(26.5,3.4,-2.6); dart(d,[o+g*.3,o+g*(1.+5*t)*1.6],0.,9,.06*(1-t/.3),(.85,1.,1.))
    if t>=1.05:
        u=np.clip((t-1.05)/1.7,0,1); p0,p1=V(22.5,2.0,-1.9),V(5,2.4,1.0); c=lerp(p0,p1,ss(0,1,u)); ex.append((word3d('HELLO?',1.0-.25*u,c,face_cam(c,eye),c2*(1-.35*u),t+3),False)); L=np.linalg.norm(p1-p0); s_=ss(0,1,u)*L
        for i in range(3): a=i*2.1; dart(d,np.array([p0,p1])+V(0,math.sin(a),math.cos(a))*.5,s_-3.5,s_-.4,.04,c2)
        if t>1.45: TP=tuple(c+V(.8,.3,.3)); TR=7.5*(1-.45*u); 
        TC=lerp(CYL,V(.16,.62,1.0),ss(1.3,1.7,t))
    else: TC=CYL
    ex.append((d,False)); return F.go(w,eye,(16,2.4,-.6),50,ex,sun=False,TP=TP,TR=TR,TC=tuple(TC))
# ---- C: reaction
def C1(F,t,T): # face close up
    w=F.world('hall'); w.sec.vis=False; q=two(t); lk=-.9*(1-ss(1.6,1.85,q))+.9*ss(1.6,1.85,q); wd=ss(0,.25,q); bl=max(0,1-abs(q-1.55)/.09); a=.22+.10*lk
    m=F.pmesh((6,.05,0),0,**{**TORCH,'headp':(0,1.60+.004*math.sin(q*5),.05),'hd':(.45*lk*.8,-.03),'head_kw':dict(look=lk*.9,wide=wd,mouth=.35*wd+.15*ss(2.2,2.5,q),blink=bl)})
    e=lerp((6.22,1.70,1.55),(6.10,1.66,1.05),eo(t/3.9)); sw=ss(0,.9,t); TP=lerp((3.8,2.0,1.0),(8.0,2.0,1.2),sw); k=1-.45*ss(.9,1.6,t); g=ss(2.1,2.3,t)*(1-ss(3.0,3.7,t))
    return F.go(w,e,(6.02,1.585,0),36,[(m,True)],sun=False,TP=tuple(TP),TR=6.2*max(k,.70+.2*g),TC=tuple(lerp(V(.80,1.22,1.42),V(1.08,1.10,1.14),ss(1.,2.,t))),ds=2.6,mott=2.0,ambLo=(.15,.22,.42),ambHi=(.32,.48,.66))
def C2(F,t,T): # alone, high and wide
    w=F.world('hall'); q=two(t); m=F.pmesh((12,.05,.2),.7+.5*math.sin(q*1.6),**{**TORCH,'hd':(.6*math.sin(q*1.9),-.15),'head_kw':dict(wide=.8)}); e=lerp((21.5,6.6,1.2),(20.3,6.0,1.6),t/2.6)
    return F.go(w,e,lerp((11.5,1.5,0),(11.8,1.4,0),t/2.6),46,[(m,True)],sun=False,TP=(13.2,3.4,1.0),TR=6.5,TC=(.62,.98,1.15),ambLo=(.10,.18,.38))
def C3(F,t,T): # shrugs, looks both ways
    w=F.world('hall'); q=two(t); s_=ss(.9,1.15,q)*(1-ss(2.1,2.4,q)); lk=-.8 if q<.55 else (.8 if q<1.0 else 0); wr=[lerp((-.27,.88,.14),(-.42,1.18,.22),s_),lerp((.26,.98,.26),(.42,1.16,.24),s_)]
    m=F.pmesh((9,.05,-.3),.25,chest=(0,1.32+.03*s_,.02),wr=wr,elb=((-1,-.9,-.1),(1,-.9,-.1)),hands=((lerp((-.1,-1,.15),(-.75,.25,.6),s_),lerp((1,0,.1),(.1,.9,.3),s_)),((.15,.1,1),(-1,0,0))),torch=(1,lerp((.12,.8,.6),(.5,.8,.35),s_)),curl=(.3,.9),hd=(lk*.75,-.05),headp=(.0,1.60-.02*s_,.05),head_kw=dict(look=lk,wide=.55+.4*s_,mouth=.05,blink=max(0,1-abs(q-1.02)/.09)))
    e=lerp((9.7,1.55,2.95),(9.5,1.55,2.7),t/3); return F.go(w,e,(9.12,1.22,-.3),38,[(m,True)],sun=False,TP=(10.7,2.3,2.0),TR=8.,TC=(1.08,1.12,1.14),ds=4.,mott=1.4,ambLo=(.11,.18,.38),ambHi=(.22,.38,.56))
def C4(F,t,T): # cutaway: sound travels, rock throws it back
    w=F.world('hall'); w.sec.vis=True; q=two(t); mouth=V(6.3,1.6,-.4); wall=V(33.3,2.7,-.5); L=np.linalg.norm(wall-mouth); v=L/1.45; s_=np.clip(t-.35,0,9)*v; d=Mesh(); path=np.array([mouth,wall,V(20,1.9,-.4),V(3,2.2,-.4)])
    hp=F.pmesh((6,.05,-.45),math.pi/2,**{**CUP,'head_kw':dict(mouth=1. if .3<q<.9 else .2,wide=.5)}); W_=2.6
    for i in range(7):
        o=(i-3)*.30; pa=np.array([mouth+V(0,o*.12,0),wall+V(-.12*abs(i-3),o,0),V(18,2.0+o*1.7,-.4),V(2,2.2+o*2.4,-.4)]); s2=s_-abs(i-3)*.42; dart(d,pa,s2-W_,s2,.10 if s_<L else .085,CY if s_<L+.5 else np.array(CY)*V(.62,.70,.92))
    im_=max(0,1-abs(s_-L-1)/4.5) if s_>L-.5 else 0
    if im_>0:
        for i in range(9): a=(i-4)*.33; g=V(-math.cos(a),math.sin(a),0); dart(d,[wall+g*.4,wall+g*(1+3.4*(1-im_)+.6)],0,9,.09*im_,(.88,1.,1.))
    head_=np.clip(mouth[0]+s_,0,33) if s_<L else max(33-(s_-L),6); cx=lerp(9.5,27.5,ss(.35,1.75,t)); cx=cx-(17.0*ss(1.95,3.45,t)); dist=lerp(14.5,17.5,ss(.2,1.6,t))-3.0*ss(2.2,3.6,t)
    return F.go(w,(cx,3.3,dist),(cx,2.9,0),42,[(hp,True),(d,False)],sun=False,roll=0,TP=(float(head_)-1.,2.6,-.3),TR=8.5,TC=CYL,clipD=.5,clipN=(0,0,1),ambLo=(.34,.38,.62),ambHi=(.66,.70,.92),ds=16.,vig=.3,desat=.25)
WP=None
def C5(F,t,T): # somebody in the wall
    global WP
    w=F.world('hall'); w.sec.vis=False; q=two(t)
    if WP is None:
        h=[w.hit((13+dx,1.65+dy,0),(0,0,-1)) for dx in (-.28,.28,0) for dy in (0,)]; WP=[np.array(x) for x in h]
    m=Mesh(); op=back((q-2.05)/.22) if q>2.05 else 0.; 
    for b0 in (3.15,4.3): op*=1-max(0,1-abs(q-b0)/.10)
    lk=0 if q<2.7 else (-1 if q<3.7 else .3); zf=max(WP[0][2],WP[1][2])+.05
    for s_ in (-1,1):
        c=V(13+s_*.30,1.72,zf); o=max(op,.0)
        ico(m,c,(.235,.05+.15*o,.10),(.50,.42,.46),3,layer=100); 
        if o>.05: ico(m,c+V(0,0,.035),(.185,.150*o,.085),(1.,.98,.88),3,emis=2); ico(m,c+V(.062*lk,-.028,.110),(.062,.066*o,.018),(.06,.04,.08),2,emis=2); ico(m,c+V(.062*lk+.022,-.002,.128),(.016,.016*o,.006),(1,1,1),1,emis=2)
        P,Fc,N=tube(curve([c+V(-.21,-.0-.05*o,.06),c+V(-.10,.045+.12*o,.10),c+V(.10,.045+.12*o,.10),c+V(.21,-.0-.05*o,.06)],14),.026,7); m.add(P,Fc,N,col=(.32,.26,.32),layer=-2)
        P,Fc,N=tube(curve([c+V(-.21,-.0-.05*o,.06),c+V(-.10,-.035-.12*o,.10),c+V(.10,-.035-.12*o,.10),c+V(.21,-.0-.05*o,.06)],14),.022,7); m.add(P,Fc,N,col=(.32,.26,.32),layer=-2)
    j=ss(2.55,2.75,q); lean=ss(0,.9,q)*(1-j); x=12.15; z=zf+.62+.75*j; yw=math.pi+(-.75)*(1-j)+.35*j*-1
    p=F.pmesh((x-.10*j,.05+.10*math.sin(math.pi*np.clip((q-2.55)/.25,0,1)),z),2.45 if j<.5 else 2.2,**{**TORCH,'chest':(0,1.32,.02+.10*lean-.08*j),'headp':(0,1.60-.02*lean,.05+.16*lean-.10*j),'hd':(.7*lean-.3*j,0),'wr':((lerp((-.27,.88,.14),(-.30,1.42,.42),max(lean,j))),(.26,.98+.2*j,.26)),'hands':((lerp((-.1,-1,.15),(0,1,.35),max(lean,j)),(0,-.2,1)),((0,-.1,1),(-1,0,0))),'head_kw':dict(look=.8*lean,wide=.2+.8*j,mouth=.8*j)})
    e=lerp((13.5,1.75,zf+4.4),(12.95,1.70,zf+3.35),eo(t/4.6)); return F.go(w,e,(12.62,1.50,zf),40,[(m,True),(p,True)],sun=False,TP=(13.6,2.6,zf+2.4),TR=6.4,TC=(.88,1.06,1.14),ds=4.2,mott=1.2,ambLo=(.11,.19,.36),ambHi=(.25,.45,.60))
# ---- D: stories
def D1(F,t,T):
    w=F.world('paint'); x=lerp(-4.4,2.4,ss(.0,3.9,t)); e=lerp((-1.7,2.4,5.2),(.5,2.7,4.6),t/4.6); f=fl(two(t),.03)
    return F.go(w,e,lerp((-1.5,2.8,0),(.4,3.0,0),t/4.6),48,sun=False,TP=(float(x),2.2,2.1),TR=5.2*f*ss(0,.4,t),TC=(1.32,1.0,.64),tseed=two(t)*.8,ambLo=(.10,.14,.30),ambHi=(.18,.26,.42))
def D2(F,t,T):
    w=F.world('dwarf'); q=two(t); sh=(1.9<q<2.6) or (q>5.12); w.dw[0].vis=not sh; w.dw[1].vis=sh; M=mat((-.02,.43+.025*abs(math.sin(q*9))*sh,-.12),rot((0,1,0),.18+.05*math.sin(q*3))); [setattr(o,'M',M) for o in w.dw]
    d=Mesh()
    if sh:
        for i in range(7): a=(i-3)*.33; g=norm(V(math.sin(a),.16+.10*math.cos(i*2),math.cos(a)*1.1)); o=V(.03,1.25,.12)+g*.30; ph=((q*1.6+i*.13)%1); dart(d,[o,o+g*2.6],ph*2.0,ph*2.0+.55,.026)
    e=lerp((2.3,2.3,7.2),(.45,1.42,3.9),ss(0,2.3,t)); e=e+V(.18,.02,-.15)*max(0,t-2.3); return F.go(w,e,lerp((0,1.45,0),(0,1.20,0),ss(0,2.3,t)),40,[(d,False)],tseed=two(t)*.5)
def D3(F,t,T):
    w=F.world('yama'); q=two(t); sh=q>1.15; w.ch[0].vis=not sh; w.ch[1].vis=sh; hop=.10*abs(math.sin((q-1.15)*7))*(1-ss(2.2,3.2,q)) if sh else 0; M=mat(w.top+V(0,-.06+hop,0),rot((0,1,0),.12*math.sin(q*2.2))); [setattr(o,'M',M) for o in w.ch]; d=Mesh()
    if sh:
        for i in range(9): a=(i-4)*.36; g=norm(V(math.sin(a),.25+.2*math.cos(a*2),math.cos(a)*.9)); o=w.top+V(0,.92,.38); ph=((q*1.3+i*.17)%1); dart(d,[o,o+g*4.6],ph*4,ph*4+.8,.042)
    y=w.top[1]; e=lerp((-3.0,y+2.3,8.2),(-.9,y+1.35,4.9),eo(t/3.9)); return F.go(w,e,V(.45,y+.98,0),42,[(d,False)])
def D4a(F,t,T):
    w=F.world('echo'); w.ch.stone=-1000; q=two(t); d=Mesh(); o=V(.37,1.52,.16)
    for i in range(6): a=(i-2.5)*.30+.25; g=norm(V(math.sin(a),.22+.12*math.cos(i*3),math.cos(a)*.8)); ph=((q*1.1+i*.21)%1); dart(d,[o,o+g*3.6],ph*3.2,ph*3.2+.6,.026)
    e=lerp((-2.0,1.5,4.6),(-.3,1.5,3.3),eo(t/3.9)); w.ch.M=mat((.35,.0,0),rot((0,1,0),-.12+.05*math.sin(q*2))); return F.go(w,e,lerp((.6,1.6,0),(.45,1.32,0),t/3.9),40,[(d,False)],ds=5.)
def D4b(F,t,T): # turns to stone, voice leaves
    w=F.world('echo'); w.ch.M=mat((.35,0,0),rot((0,1,0),-.12)); u=ss(.2,3.2,t); w.ch.stone=-.25+2.35*u; q=two(t); d=Mesh(); o=V(.37,1.52,.17); a=np.linspace(0,1,40); k=ss(2.4,5.2,t); pa=np.c_[o[0]+a*3.8+.25*np.sin(a*9+t),o[1]+a*1.5+.28*np.sin(a*7+t*2)*a,o[2]+a*1.2]
    dart(d,pa,k*4.0-1.2,k*4.4+.12,.05); dart(d,pa+V(0,.13,.05)*a[:,None]*3,k*3.6-1.0,k*3.9,.030); dart(d,pa-V(0,.15,.0)*a[:,None]*3,k*3.7-1.4,k*3.8-.1,.028)
    if k<.01: d=Mesh()
    e=lerp((1.25,1.25,2.7),(.95,1.55,2.35),eo(t/5.2)); return F.go(w,e,lerp((.36,1.0,0),(.75,1.52,0),ss(.3,3.4,t)),40,[(d,False)],ds=4.5)
# ---- E: teaser
def E1(F,t,T): # cushions land
    w=F.world('cush'); 
    for i,(o,p) in enumerate(zip(w.c,w.pos)):
        t0=-.4+i*.155; u=(t-t0)/.42; o.vis=u>0; y=p[1]+ (4.2*(1-min(u,1))**1.0*(1-min(u,1)) if u<1 else .05*math.exp(-(u-1)*4)*abs(math.sin((u-1)*9))); sq=1-.35*math.exp(-max(u-1,0)*7)*(u>=1); R_=rot((0,1,0),p[3]+(1-min(max(u,0),1))*2.0)@np.diag([1+.12*(1-sq),sq,1+.12*(1-sq)]); o.M=mat((p[0],y-.14*(1-sq),p[2]),R_)
    d=Mesh(); q=two(t)
    if t>2.0:
        for i in range(4): pa=[V(-2.7,1.5+.1*i,1.25),V(-.60+.1*i,1.05-.25*i,1.45)]; ph=np.clip((t-2.0-i*.10)/.75,0,1); dart(d,pa,ph*3.0-.9,min(ph*3.0,2.2),.055*(1-ss(.75,1,ph)))
    e=lerp((2.3,1.5,5.8),(1.2,1.7,5.0),eo(t/3.6)); return F.go(w,e,lerp((-.1,1.5,0),(-.1,1.15,0),t/3.6),42,[(d,False)])
def E2(F,t,T): # headphones -> room
    w=F.world('head'); u=ss(1.7,4.4,t); C=w.C; e=lerp((-.9,2.3,6.6),C+V(.18,.12,2.0),u)+V(.25,0,-.15)*min(t,1.7)*(1-u); d=Mesh(); q=two(t); o=C+V(.18,.135,-.20)
    if t>3.2:
        for i in range(12):
            r=np.random.default_rng(i); a=i*.5236+.2; p=[o]; g=V(math.cos(a),math.sin(a)*.8,-.35); pos=o.copy()
            for k in range(4):
                b1=C+V(-.70,-.45,-.68); b2=C+V(.70,.55,.02); tt=min([(b2[j]-pos[j])/g[j] if g[j]>0 else (b1[j]-pos[j])/g[j] for j in range(3) if abs(g[j])>1e-6]); pos=pos+g*tt*.98; p.append(pos.copy()); j=int(np.argmin([min(abs(pos[j]-b1[j]),abs(pos[j]-b2[j])) for j in range(3)])); g=g.copy(); g[j]*=-1
            s_=(t-3.2)*1.25; dart(d,p,s_-.28,s_,.0135*(1-ss(1.5,2.1,t-3.2)))
    return F.go(w,e,lerp((.35,1.75,0),C+V(.02,-.02,-.3),u),42,[(d,False)],ds=lerp(4.5,2.6,u).item())
def E3(F,t,T): # women's bathroom
    w=F.world('door'); a=1.22*back((t-1.15)/.55) if t>1.15 else 0; w.door.M=mat((-.60,0,.0),rot((0,1,0),-max(a,0))); d=Mesh(); q=two(t)
    if t>1.5:
        for i in range(10): r=np.random.default_rng(i); g=norm(V(-.9+.2*i+r.normal()*.05,r.uniform(-.35,.5),2.)); o=V(.1,1.5,-1.6); ph=((t*1.05+i*.23)%1); dart(d,[o,o+g*5.],ph*4.6,ph*4.6+.75,.034)
    e=lerp((.25,1.6,4.6),(.45,1.55,3.3),ss(0,3.9,t)); return F.go(w,e,(.02,1.40,0),42,[(d,False)],TR=6. if t>1.12 else 6.)
def E4(F,t,T): # the alps in a beer
    w=F.world('bar'); q=t*3.2; Tm=V(-1.95,0,-.35); [setattr(o,'M',mat(Tm+V(s_*.36,.84,.20),rot((0,0,1),-q))) for s_,o in zip((-1,1),w.reel)]; d=Mesh(); A_=w.A
    pts=[A_+V(-.36,.86,.10),A_+V(.10,.66,-.05),A_+V(.36,.80,.12),A_+V(.0,.58,.08),A_+V(-.34,.70,.12)]; s_=t*1.15; dart(d,pts,s_-.35,s_,.024); dart(d,pts,s_-.95,s_-.65,.018,np.array(CY)*.75); dart(d,pts,s_-1.5,s_-1.25,.014,np.array(CY)*.55)
    e=lerp((-.6,1.5,4.1),(-.35,1.05,2.05),ss(.1,2.3,t)); return F.go(w,e,lerp((-.25,.95,0),(-.32,.72,0),ss(.1,2.2,t)),42,[(d,False)],ds=3.8)
def E5(F,t,T): # church in a balloon
    w=F.world('balloon'); bob=.06*math.sin(t*1.5); k=ss(.55,1.35,t); w.full.vis=k<=0; w.shell.vis=w.inn.vis=k>0; w.church.vis=k>0; 
    Mb=mat((0,bob,0),rot((0,1,0),.10*math.sin(t*.9))@rot((0,0,1),.03*math.sin(t*1.2))); [setattr(o,'M',Mb) for o in (w.full,w.shell,w.inn,w.k,w.church)]; d=Mesh(); D=lerp(1.75,.50,k)
    if t>2.65:
        for i in range(16):
            a=i*2.399; p=[V(0,.25+bob,.35)]; g=norm(V(math.cos(a),.35+.7*math.sin(i*1.7),.25*math.sin(a))); 
            for k_ in range(5):
                o=p[-1]; c=V(0,bob+.05,0); R0=1.38; oc=o-c; b_=oc@g; tt=-b_+math.sqrt(max(b_*b_-oc@oc+R0*R0,0)); hit=o+g*tt*.97; hit[2]=np.clip(hit[2],-.5,.45); p.append(hit); n=norm(c-hit); g=norm(g-2*(g@n)*n+V(0,0,.02))
            s_=(t-2.65)*2.6; dart(d,p,s_-.55,s_,.026*(1-ss(1.9,2.9,t-2.65)),np.array(CY)*(1-.35*ss(1.0,2.7,t-2.65)))
    e=lerp((-.9,.9,8.4),(.55,.25,5.6),ss(0,2.6,t)); e[2]-=.10*max(t-2.6,0); im=F.go(w,e,(0,-.12,0),40,[(d,False)],clipD=float(D),TP=(.35,.75+bob,.55)); return im
SHOTS=[(0,10.55,A),(10.55,12.3,B1),(12.3,15.1,B2),(15.1,18.9,C1),(18.9,21.2,C2),(21.2,23.9,C3),(23.9,28.0,C4),(28.0,33.2,C5),(33.2,37.8,D1),(37.8,43.5,D2),(43.5,47.2,D3),(47.2,50.9,D4a),(50.9,56.0,D4b),(56.0,59.6,E1),(59.6,65.4,E2),(65.4,69.3,E3),(69.3,71.8,E4),(71.8,DUR,E5)]
LAB=[(39.0,43.3,'dvergmál','dwarf talk'),(44.7,47.1,'yamabiko','mountain spirit'),(48.5,50.8,'Echo','the nymph'),]
_f={}
def font(w,s):
    if (w,s) not in _f: _f[w,s]=ImageFont.truetype(asset(f'font{w}.ttf'),s)
    return _f[w,s]
def label(im,T):
    H=im.shape[0]; k=H/1080
    for a,b_,x,y in LAB:
        if a<=T<b_:
            s=back((T-a)/.28)*(1-ss(b_-.15,b_,T)); 
            if s<.02: continue
            L=Image.new('RGBA',(1920,420),(0,0,0,0)); d=ImageDraw.Draw(L); 
            fs=118 if font('700',118).getlength(x)<1560 else int(118*1560/font('700',118).getlength(x)); d.text((110,150),x,font=font('700',fs),fill=(255,214,61,255),stroke_width=12,stroke_fill=(30,18,30,255),anchor='lm'); d.text((116,262),y,font=font('600',56),fill=(255,250,240,255),stroke_width=8,stroke_fill=(30,18,30,255),anchor='lm')
            sz=(int(1920*k*s),int(420*k*s)); L=L.resize(sz,Image.LANCZOS); I=Image.fromarray(im).convert('RGBA'); I.alpha_composite(L,(int(110*k*(1-s)),int(H-400*k+(420*k-sz[1])/2))) if s<=1 else I.paste(L,(0,int(H-400*k+(420*k-sz[1])/2)),L); im=np.array(I.convert('RGB'))
    return im
def frame(F,T):
    for a,b_,f in SHOTS:
        if a<=T<b_: im=f(F,T-a,T); break
    else: im=black(F)
    if T>DUR-.5: im=fade(im,1-ss(DUR-.5,DUR-.05,T))
    return label(im,T)
