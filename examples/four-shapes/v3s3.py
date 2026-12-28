"""Scene 3: Four boxes"""
from v3 import *
import cave
s=S3(3); W=s.w
AST=dict(fit='suit',col='#a85a6a',col2='#4a3650',hair='bun',haircol='#c8803f',skin='d',shirt='#fff4de',shoe='#3a2620')
KLU=dict(SCI)
def klu(m,q,wr=((-.18,.86,.44),(.22,.85,.44)),**k): seated(m,(0,.02,-.20),math.pi,**{**dict(KLU,wr=wr),**k})
def meet(F,t,T,D):
    """a psychologist at his desk, from behind"""
    w=F.world('lab26'); q=two(t); m=Mesh(); wv=.03*math.sin(q*7); klu(m,q,wr=((rd(-.10+wv),.87,.46),(.22,.85,.44)),hd=(rd(.10*math.sin(q*.9)),.28)); e=lerp((2.3,1.9,3.0),(1.25,1.75,2.1),eo(t/D)); return F.go(w,e,lerp((.2,1.35,-1.2),(.15,1.3,-1.0),t/D),44,[(m,True)])
def apple(d,c,r,gh=False,t=0.):
    col=np.array(hexc('#d8402f')) if not gh else PK; k=dict(emis=2) if gh else dict(layer=FLAT); P,F,U=lathe([(0,-.86),(.30,-.92),(.72,-.60),(.98,.05),(.86,.62),(.42,.86),(.12,.70),(0,.62)],34); d.add(P*r,F,col=col,T=mat(c),angle=70,**k); P,F,N=tube(curve([V(0,.62,0),V(.03,.95,0),V(.16,1.22,0)],8),.055,6); d.add(P*r,F,col=(PK2 if gh else hexc('#5d3230')),T=mat(c),**k); P,F=loft(curve([V(.10,1.0,0),V(.36,1.24,0),V(.70,1.18,0)],10),[.02,.06,.11,.14,.15,.14,.11,.07,.03,.01,.01][:len(curve([V(.10,1.0,0),V(.36,1.24,0),V(.70,1.18,0)],10))],.03,(0,1,0),8); d.add(P*r,F,col=(PEA if gh else hexc('#6fae5a')),T=mat(c),**k)
def eidetic(F,t,T,D):
    """she looks at a picture, looks away, and it comes with her"""
    w=F.world('fern'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; a=W('AWAY')-T0-.1; u=ss(a,a+.45,q); c=V(-2.0,1.75,-.9); bx(m,c,(1.75,1.95,.10),hexc('#ffc93c'),.03,layer=FLAT); bx(m,c+V(0,0,.05),(1.5,1.7,.05),(1,.97,.90),.01,layer=FLAT); apple(m,c+V(0,-.08,.16),.46); cyl(m,c+V(-.5,-.9,-.1),c+V(-.8,-1.75,.1),.05,.05,hexc('#8a4a34'),8); cyl(m,c+V(.5,-.9,-.1),c+V(.8,-1.75,.1),.05,.05,hexc('#8a4a34'),8)
    p=(.0,0,.35); P3(m,p,0,**{**KID,'hair':'long','haircol':'#4a2a1c','col':'#ffc93c','col2':'#2f8f8a'},hd=(rd(-1.0+2.0*u),0),look=rd(-.6+1.2*u,1),wide=.5*float(ss(a+.4,a+.7,q)),smile=.3+.4*float(u),blink=1. if a+.08<q<a+.25 else 0.); g=pop(t,W('still see')-T0-.05,.35)
    if g>.03: apple(d,V(1.95,1.62+.04*math.sin(t*2),.1),.50*g,True); [ring(d,V(1.95,1.62,.0),.95+.55*((t*.35+i/3)%1),.022*(1-((t*.35+i/3)%1)),(0,0,1),PEA,44) for i in range(3)]
    e=lerp((-.9,1.65,5.2),(.35,1.6,4.6),ss(a-.3,D,t)); return F.go(w,e,lerp((-.8,1.5,0),(.55,1.5,0),ss(a-.4,a+1.0,t)),44,[(m,True),(d,False)],ds=5.)
def cactus(F,t,T,D):
    """a small round cactus on the desk, a magnifying glass, a question"""
    w=F.world('lab26'); q=two(t); m=Mesh(); d=Mesh(); c=V(.10,.80,-.98); lat(m,[(0,0),(.11,0),(.15,.17),(.165,.17),(.165,.20),(0,.20)],c,hexc('#c8603f'),26,layer=FLAT); lat(m,[(0,.195),(.145,.195)],c,hexc('#5a3a2a'),24)
    n=8
    for i in range(n):
        a=2*np.pi*i/n; ico(m,c+V(.058*math.cos(a),.235,.058*math.sin(a)),(.056,.052,.056),np.array(hexc('#7fb08a'))*(.94+.06*(i%2)),3,layer=FLAT); ico(m,c+V(.088*math.cos(a),.262,.088*math.sin(a)),.009,(1,.98,.9),1,layer=FLAT); ico(m,c+V(.055*math.cos(a),.288,.055*math.sin(a)),.009,(1,.98,.9),1,layer=FLAT)
    ico(m,c+V(0,.27,0),(.035,.030,.035),(.98,.96,.88),2,layer=FLAT); [ico(m,c+V(.022*math.cos(x),.305,.022*math.sin(x)),(.018,.012,.018),hexc('#f4a8b8'),1,layer=FLAT) for x in np.linspace(0,6.28,7)[:-1]]; ico(m,c+V(0,.312,0),.010,hexc('#ffd63d'),1,layer=FLAT)
    u=ss(0,D,t); g=c+V(.30-.16*u+.02*math.sin(q*2),.29,.24); R_=look_rot(norm(V(-.35,.1,1.))) ; ring(m,g,.10,.012,norm(V(-.25,.1,1.)),hexc('#c9a24a'),36); P,F_,N=tube([g+V(.075,-.075,.02),g+V(.21,-.21,.07)],.016,8); m.add(P,F_,N,col=hexc('#5d3230'),layer=FLAT)
    txt(d,'?',c+V(-.34,.36,.0),.24*1.,Yl,pop(t,W('could help')-(T-t))); e=lerp((.75,1.45,.35),(.42,1.32,.02),eo(t/D)); return F.go(w,e,lerp((.05,1.0,-1.0),(.03,1.03,-1.0),t/D),38,[(m,True),(d,False)],ds=1.9,TP=(.75,1.55,-.5))
def tries(F,t,T,D):
    """he looks, the assistant writes it all down, the clock ticks"""
    w=F.world('lab26'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=W('and writes')-T0; P3(m,(1.35,.0,-.35),-1.25,**AST,wr=((-.12,1.12,.30),(rd(.10+.02*math.sin(q*9)),1.14,.30)),hands=(((.5,.1,.9),(0,1,0)),((-.4,.1,.9),(0,-1,0))),curl=(.4,.8),hd=(rd(.12*math.sin(q*.8)),rd(.15+.1*math.sin(q*1.3))),glasses=True)
    R_=rot((0,1,0),-1.25); b_=V(1.35,1.16,-.35)+R_@V(0,0,.42); bx(m,b_,(.24,.02,.32),hexc('#8a5438'),.0,R=R_@rot((1,0,0),.5),layer=FLAT); bx(m,b_+V(0,.012,0),(.21,.012,.28),(1,.98,.9),.0,R=R_@rot((1,0,0),.5),layer=FLAT)
    klu(m,q,wr=((-.20,.86,.44),(.22,.85,.44)),hd=(rd(-.05+.08*math.sin(q*.7)),rd(-.12))); clockface(m,(.15,3.05,-2.50),.36,(int(t*2)/2)*.0166*5,nums=None)
    for i,(kd,x,y,z,r) in enumerate((('spiral',-.75,1.90,-.9,.22),('tunnel',-.18,2.25,-.95,.24),('honeycomb',.45,1.95,-.9,.21),('cobweb',-1.25,2.35,-1.1,.20))):
        a=pop(t,.5+.55*i,.5)
        if a>.03: floating(d,kd,(x+.05*math.sin(t*1.1+i),y+.05*math.sin(t*1.4+i*2),z),r*a,t+i,**({'w':.034} if kd=='cobweb' else {}))
    e=lerp((-.9,1.85,3.1),(-.35,1.75,2.6),t/D); return F.go(w,e,lerp((.35,1.5,-1),(.3,1.55,-1),t/D),46,[(m,True),(d,False)])
def useless(F,t,T,D):
    """the page he wanted gets crumpled and thrown away"""
    w=F.world('lab26'); q=two(t); m=Mesh(); T0=T-t; k=W('useless')-T0-.55; bk=V(1.75,0,.55); lat(m,[(0,.02),(.20,.02),(.27,.52),(.285,.52),(.285,.55),(.265,.55),(.19,.05),(0,.05)],bk,hexc('#c9a24a'),26,layer=FLAT); [m.add(*tube(np.c_[bk[0]+r_*np.cos(np.linspace(0,6.283,27)),0*np.linspace(0,1,27)+y,bk[2]+r_*np.sin(np.linspace(0,6.283,27))],.008,5,False)[:2],col=hexc('#8a6a2a'),layer=FLAT) for y,r_ in((.15,.222),(.30,.245),(.44,.265))]
    r=np.random.default_rng(4)
    def pb(c,rr,sd): x=trimesh.creation.icosphere(2); z=np.random.default_rng(sd); x.vertices*=(z.uniform(.78,1.12,len(x.vertices)))[:,None]; x.apply_scale(rr); m.tm(x,col=(1,.98,.90),T=mat(c,rot((.3,1,.2),q*5 if sd==1 else sd)),angle=12,layer=FLAT)
    [pb(bk+V(a,.46+.05*(i%2),b_),.095,3+i) for i,(a,b_) in enumerate(((.09,.05),(-.10,.06),(.0,-.11),(-.02,.03)))]; pb(V(1.15,.09,.95),.095,9); pb(V(2.25,.09,.15),.09,11)
    u=np.clip((t-k)/.62,0,1); p0=V(.40,1.12,-.15); p1=bk+V(.02,.60,0); 
    up=ss(k-.45,k-.05,q)*(1-ss(k+.1,k+.5,q)); klu(m,q,wr=((rd(-.20-.12*up),rd(.88+.32*up),rd(.36-.12*up)),(.22,.85,.44)),hands=(((.1,.3,.9),(0,0,-1)),((-.1,-.1,1),(0,-1,0))),curl=(.6,.3),hd=(rd(-.35*float(up)),.2)); 
    if u<=0: pb(V(.26+.10*float(up),.93+.34*float(up),-.62+.12*float(up)),.075,1)
    else: p=lerp(p0,p1,u)+V(0,1.05*4*u*(1-u)*.55,0); (pb(p,.095,1) if u<1 else pb(bk+V(.04,.60,.02),.095,1))
    e=lerp((2.7,1.75,3.2),(2.35,1.45,2.7),ss(0,D,t)); return F.go(w,e,lerp((.55,1.05,-.5),(1.0,.85,-.1),ss(k-.4,k+.6,t)),44,[(m,True)],ds=4.6)
BX=(-3.15,-1.05,1.05,3.15); BC=['#d98a2e','#2f8f8a','#d8603f','#7a6ac0']
def crate(m,x,open_=0.,lab=None,z=0.,sc=1.,y=0.):
    """a wooden box; the lid swings back"""
    c=hexc('#c8864a'); c2=np.array(c)*.86; B=Mesh(); bx(B,(0,.06,0),(1.7,.12,1.3),c2,.01,layer=FLAT); 
    for zz in(-.62,.62): [bx(B,(0,.27+.30*i,zz),(1.72,.27,.09),c if i%2 else np.array(c)*.95,.01,layer=FLAT) for i in range(3)]
    for xx in(-.82,.82): [bx(B,(xx,.27+.30*i,0),(.09,.27,1.2),c2,.01,layer=FLAT) for i in range(3)]
    [bx(B,(a,.52,.67),(.13,.92,.05),np.array(c)*.72,.0,layer=FLAT) for a in(-.76,.76)]; L=Mesh(); bx(L,(0,.05,.66),(1.80,.10,1.36),c,.01,layer=FLAT); [bx(L,(a,.11,.66),(.14,.05,1.36),np.array(c)*.72,.0,layer=FLAT) for a in(-.6,.6)]; B.merge(L,mat((0,.98,-.66),rot((1,0,0),-1.95*open_))); 
    if lab: bx(B,(0,.52,.70),(1.18,.42,.03),(1,.96,.86),.01,layer=FLAT)
    m.merge(B,mat((x,y,z),None,sc)); 
FLY=[(i,k) for i in range(28) for k in [i%4]]
def sorting(F,t,T,D):
    """the drawings lift off the page and find their own box"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k0=W('RANDOM')-T0-.5; r=np.random.default_rng(6); c=V(0,2.55,-1.6)
    [crate(m,x,1.,z=.6) for x in BX]; bx(m,c+V(0,0,-.05),(5.4,3.1,.10),hexc('#7a2f2a'),.03,layer=FLAT); [bx(m,c+V(sx*1.31,0,0),(2.55,2.9,.06),(1.,.96,.84),.03,layer=FLAT) for sx in(-1,1)]; [m.add(*tube([c+V(sx*(.3),1.15-.2*i,.05),c+V(sx*(.3+.8+.9*((i*5)%3)/2),1.15-.2*i,.05)],.010,4)[:2],col=(.5,.42,.42),emis=2) for sx in(-1,1) for i in(0,)]
    kd4=('tunnel','spiral','honeycomb','cobweb')
    for i,k in FLY:
        gx=(i%7-3)*.70+(.12 if i%2 else -.05); gy=(i//7-1.5)*.62-.10+.08*math.sin(i*2.1); p0=c+V(gx+(.0 if gx>0 else -.0),gy,.06); u=float(ss(0,1,(t-k0-.09*((i*11)%28))/1.0)); p1=V(BX[k],.95-.10*u,.6); lift=V(0,.9,1.1)*4*u*(1-u); p=lerp(p0,p1,u)+lift; a=(.24+.10*math.sin(np.pi*u))*(1 if u<.93 else max(.02,(1-u)/.07)); 
        if u>=1: continue
        floating(d,kd4[k],p,a,t*.7+i,face_cam(p,V(0,3.,8.)) if u>0 else None,**({'w':.04} if k==3 else {}))
    for j,x in enumerate(BX):
        n=sum(1 for i,k in FLY if k==j and (t-k0-.09*((i*11)%28))/1.0>=1); 
        for i in range(min(n,5)): a=i*2.4; floating(d,kd4[j],V(x+.38*math.cos(a)*(i>0),.88+.05*math.sin(t*2+i)+.10*(i==0),.6+.25*math.sin(a)*(i>0)),.33,t*.7+i,face_cam(V(x,.9,.6),V(x*.3,4.4,7.)),**({'w':.04} if j==3 else {}))
    b_=W('FOUR')-T0-.1; txt(d,'4',(0,4.75,-1.2),.8,Yl,pop(t,b_)) if False else None
    e=lerp((0,2.7,7.6),(0,3.6,8.2),ss(k0,k0+2.,t)); return F.go(w,e,lerp((0,2.35,-1),(0,1.75,-.4),ss(k0,k0+2.,t)),44,[(m,True),(d,False)],ds=7.)
def boxes4(F,t,T,D):
    """one box at a time"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; KT=[W('tunnels')-T0-.1,W('there are spirals')-T0+.42,W('lattices')-T0-.1,W('cobwebs')-T0-.1]; kd4=('tunnel','spiral','honeycomb','cobweb'); nm=('tunnels','spirals','lattices','cobwebs'); fc=W('form')-T0-.1
    chk=ss(W('or a checkerboard')-T0-.1,W('or a checkerboard')-T0+.25,t)*(1-ss(W('and there are cobwebs')-T0-.2,W('and there are cobwebs')-T0+.2,t))
    for i,(x,k) in enumerate(zip(BX,KT)):
        o=float(eo((t-k+.15)/.35)); crate(m,x,o,lab=1); flat_txt(m,nm[i],(x,.52,.725),.25,(.22,.10,.16)); a=pop(t,k,.42)
        if a>.03:
            c=V(x,2.02+.06*math.sin(t*1.7+i*1.3),.15); R_=rot((0,1,0),.12*math.sin(t*1.1+i)); 
            if i==2 and chk>.02:
                floating(d,kd4[i],c,.88*a,t+i,R_@rot((0,1,0),np.pi*chk)) if chk<.5 else None
                if chk>=.5:
                    Q=Mesh(); n=7; h=.93/n*2; [quad(Q,[((u_-n/2+dx)*h*.74,(v_-n/2+dy)*h*.74,.0) for dx,dy in((0,0),(1,0),(1,1),(0,1))],PK if (u_+v_)%2 else PL) for u_ in range(n) for v_ in range(n)]; aa_=np.linspace(0,6.283,41)[:-1]; quad(Q,[(1.045*math.cos(z_),1.045*math.sin(z_),-.06) for z_ in aa_],np.array((.13,.04,.16))); ring(Q,(0,0,0),1.04,.028,(0,0,1),PK,40); d.merge(Q,mat(c,R_@rot((0,1,0),np.pi*(1-chk)),.88*a))
            else: floating(d,kd4[i],c,.88*a,t*.8+i,R_,**({'w':.024} if i==3 else {}))
            u=(t-k)/.5; [ico(d,V(x+1.2*eo(u)*math.cos(j*.785),1.35+1.0*eo(u)*abs(math.sin(j*.785)),.3),.05*(1-u),PEA,1,emis=2) for j in range(9)] if 0<u<1 else None
    txt(d,'form constants',(0,3.95,-.5),.72,Yl,pop(t,fc)); i=sum(t>=k-.15 for k in KT)-1; X=np.interp(t,[KT[0]-.5,KT[0],KT[1],KT[2],KT[3]],[BX[0]+.6,BX[0]+.5,BX[1]+.1,BX[2]-.1,BX[3]-.7]); u=ss(KT[3]+.5,fc,t); e=lerp((X,1.95,5.0),(0,2.35,8.9),u); return F.go(w,e,lerp((X,1.55,0),(0,2.05,0),u),44,[(m,True),(d,False)],ds=7.)
def gridpaint(d,c,sz=(1.5,1.2),n=(6,5),k=1.,z=.62,col=(.62,.16,.12),seed=2,sag=.02):
    """a painted grid on the rock; k is how much of it is done"""
    r=np.random.default_rng(seed); L=[]
    for i in range(n[0]+1): x=(i/n[0]-.5)*sz[0]; L.append([(x+r.normal()*.02,-.5*sz[1]),(x+r.normal()*sag,0),(x+r.normal()*.02,.5*sz[1])])
    for j in range(n[1]+1): y=(j/n[1]-.5)*sz[1]; L.append([(-.5*sz[0],y+r.normal()*.02),(0,y+r.normal()*sag),(.5*sz[0],y+r.normal()*.02)])
    for i,q in enumerate(L):
        u=np.clip(k*len(L)-i,0,1)
        if u<=0: continue
        p=curve([V(c[0]+a,c[1]+b_,0) for a,b_ in q],12); p=p[:max(2,int(len(p)*u))]; p[:,2]=wallz(p[:,0],p[:,1])+.05; P,F,N=tube(p,.028,5); d.add(P,F,N,col=col,layer=FLAT)
def wallz(x,y): x,y=np.asarray(x,float),np.asarray(y,float); Q=np.c_[x.ravel(),y.ravel(),0*x.ravel()]; h=cave.facet(Q,2.1,.42,5)+cave.facet(Q,.7,.10,6); return (h.reshape(x.shape)+.5*np.clip(np.abs(x)-4.2,0,9)**1.3*.6)
from scene2 import TP_,FL,WARM
from film import fl
def wallwalk(F,t,T,D):
    """torch light slides along the rock, past the animals, onto a grid"""
    w=F.world('paint'); q=two(t); u=ss(.0,D*.80,t); x=lerp(-2.6,2.9,u).item(); m=Mesh(); d=Mesh(); f=Mesh(); st=q*4.6*(u<.98); ft=lambda p:(max(0,math.sin(p))*.09*(u<.98),.22*math.cos(p)*(u<.98)); (l1,z1),(l2,z2)=ft(st),ft(st+math.pi)
    gridpaint(d,(4.35,2.25)); [d.add(*tube(np.c_[xs:=np.full(8,3.02+.16*i),ys:=np.linspace(1.6,2.75,8),wallz(xs,ys)+.02],.026,5)[:2],col=(.62,.16,.12),layer=FLAT) for i in range(4)]
    px=x-.9; m=cave_p((px,.02+.02*abs(math.sin(st)),2.1),math.pi/2+.35*ss(.85,1,u),**{**TP_(.0),'feet':((-.10,l1,z1),(.10,l2,z2)),'hd':(.75,-.12),'head_kw':dict(mouth=.15,wide=.5*ss(.7,.9,u),blink=0,smile=.3)}); tip=V(px+.57,1.93,1.84); flame(f,tip,.24,q)
    e=lerp((-2.2,2.0,5.4),(3.0,2.1,4.9),u); return F.go(w,e,lerp((-1.6,2.1,0),(3.25,2.1,0),u),46,[(m,True),(d,False),(f,False)],sun=False,TP=tuple(tip+V(.35,.35,-.1)),TR=6.2*fl(q,.03),TC=FL,tseed=q,ds=6.,**WARM)
CAV=dict(fit='shirt',col='#a8744a',col2='#5a3a2a',hair='wild',skin='cave',haircol='#2c1a22',shoe='#5a3a2a')
def trance(F,t,T,D):
    """someone sits by the fire with closed eyes; the same grid is in the air and on the wall"""
    w=F.world('paint'); q=two(t); m=Mesh(); d=Mesh(); f=Mesh(); T0=T-t; k=W('what people')-T0-.4; gridpaint(d,(2.2,2.45),(1.5,1.2)); p=(-.55,-.42,1.7); m.merge(hum(**{**SITK,**CAV},blink=1.,smile=.25,hd=(0,-.10)),mat(p,rot((0,1,0),.35))); bx(m,(-.62,.08,1.55),(.75,.20,.55),(.55,.48,.50),.08,layer=100)
    c=V(1.05,.0,2.25); [cyl(m,c+V(.30*math.cos(a),.05,.30*math.sin(a)),c+V(-.10*math.cos(a),.20,-.10*math.sin(a)),.05,.045,hexc('#6a4030'),8) for a in np.linspace(0,6.28,6)[:-1]]; flame(f,c+V(0,.30,0),.42,q); g=pop(t,k,.6)
    if g>.03:
        cc=V(-.50,2.32+.04*math.sin(t*1.8),1.35); Q=Mesh(); n=6; h=.30; [quad(Q,[((u_-n/2+dx)*h,(v_-n/2+dy)*h,0) for dx,dy in((.06,.06),(.94,.06),(.94,.94),(.06,.94))],PL) for u_ in range(n) for v_ in range(n)]; quad(Q,[(-.95,-.95,-.03),(.95,-.95,-.03),(.95,.95,-.03),(-.95,.95,-.03)],PK); d.merge(Q,mat(cc,rot((0,1,0),.12*math.sin(t))@rot((0,0,1),.05*math.sin(t*.8)),.60*g))
    e=lerp((-.3,1.7,6.0),(.55,1.85,5.2),t/D); return F.go(w,e,lerp((.3,1.45,0),(.65,1.65,0),t/D),46,[(m,True),(d,False),(f,False)],sun=False,TP=tuple(c+V(-.05,.75,.15)),TR=6.6*fl(q,.035),TC=FL,tseed=q,ds=6.,**WARM)
def boredkid(F,t,T,D):
    """a kid with nothing to do draws a grid with a stick"""
    w=F.world('paint'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; mb=W('a maybe')-T0-.05; dn=W('to draw',end=True)-T0; k=np.clip(t/dn,0,1); gridpaint(d,(1.0,1.35),(1.55,1.25),(6,5),k,col=(.92,.88,.80)); L=13; i=min(12,int(k*L)); fr=k*L-i; 
    tip=V(1.0+((i/6-.5)*1.55 if i<7 else (fr-.5)*1.55),1.35+((fr-.5)*1.25 if i<7 else ((i-7)/5-.5)*1.25),.30); 
    if t>dn+.1: tip=V(1.35,.7,1.0)
    p=V(-.05,0,1.25); y=np.clip(tip[1]/.78,.6,1.75); done=ss(dn+.1,dn+.5,q); hx=rot((0,1,0),math.pi/2+.55).T@(tip-p); 
    sc=.80; hw=V(np.clip(hx[0]/sc*.55,-.35,.42),np.clip(tip[1]/sc-.18,.75,1.75),.38); 
    m.merge(hum(**CAV,wr=((-.24,.86,.10),tuple(rd(v) for v in lerp(hw,(.26,.86,.12),done))),hands=(None,((0,.2,1),(-1,0,0))),curl=(.3,.8),hd=(rd(-.15-.9*float(ss(dn+.5,dn+.8,q))),rd(-.05)),blink=.45 if q<dn+.4 else (1. if dn+1.0<q<dn+1.12 else .3),mouth=.55*float(ss(.9,1.2,q)*(1-ss(1.9,2.2,q))),smile=-.2+.5*float(ss(mb-.1,mb+.2,q))),mat(p,rot((0,1,0),math.pi/2+.55),sc))
    h=p+rot((0,1,0),math.pi/2+.55)@(lerp(hw,(.26,.86,.12),done)*sc)+V(.05,.03,-.02); P,F_,N=tube([h-(norm(tip-h) if done<.5 else V(.2,-.9,.2))*.12,(tip if done<.5 else h+V(.12,-.62,.16))],[.020,.012],7); m.add(P,F_,N,col=hexc('#8a5a3a'),layer=FLAT)
    f=Mesh(); flame(f,(-1.9,1.9,1.5),.25,q); cyl(m,(-1.95,0,1.5),(-1.9,1.85,1.5),.045,.045,hexc('#6a4030'),8); txt(d,'maybe',(1.05,2.75,.95),.70,Yl,pop(t,mb)); e=lerp((.9,1.35,5.2),(.6,1.5,4.7),t/D); return F.go(w,e,lerp((.55,1.25,0),(.45,1.6,0),ss(dn,mb+.3,t)),44,[(m,True),(d,False),(f,False)],sun=False,TP=(-1.2,2.5,2.4),TR=6.6*fl(q,.03),TC=FL,tseed=q,ds=5.,**WARM)
SH=[(0,meet),(W("He's studying")-.12,eidetic),(W('and he wonders')-.10,cactus),(W('So he tries')-.12,tries),(W('For the thing')-.12,useless),(W('But he notices')-.12,sorting),(W('There are tunnels')-.15,boxes4),(W('Once you know')-.35,wallwalk),(W('two researchers')-.15,trance),(W('Critics')-.15,boredkid)]
REEL=R3(3,SH,[(W('Heinrich')-.1,W('Minnesota.',end=True)+.25,'Heinrich Klüver','University of Minnesota, 1926'),(W('nineteen eighty-eight')-1.2+1.05,W('two researchers')+2.2,'1988','an idea from two researchers')])
