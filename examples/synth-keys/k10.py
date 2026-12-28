"""Scene 10: the thin bar"""
from kk import *
import k2,k3,k8
from k6 import lx
s=S4(10); W=s.w; d_=s.d
IR=(1.,.16,.12)
def thinbar(m,d,c,L=4.2,s_=1.,R_=None,on=1.,n=29,beams=None,t=0.,hot=()):
    """a long thin bar with a row of little red lights under it"""
    q=Mesh(); g=Mesh(); bx(q,(0,.05,0),(L,.10,.16),(.17,.17,.22),.02,layer=FLAT); bx(q,(0,.103,-.02),(L-.2,.012,.05),(.55,.57,.64),.0,layer=FLAT); [bx(q,(sx*(L/2),.05,0),(.06,.13,.19),(.75,.77,.82),.01,layer=FLAT) for sx in(-1,1)]
    for i in range(n):
        x=-L/2+.12+(L-.24)*i/(n-1); lv=on; ico(g if lv>.4 else q,(x,.01,.085),(.022,.022,.014),IR if lv>.4 else (.35,.12,.12),1,emis=2 if lv>.4 else 0)
        if beams: b_=beams*(1-.0); h=.75*b_ if i not in hot else .75*b_*.45; cyl(g,(x,-.02,.05),(x,-.02-h,.05),(.016 if beams else .008),.016,np.array(IR)*(.75 if i not in hot else 1.),5,emis=2)
    m.merge(q,mat(c,R_,s_)); d.merge(g,mat(c,R_,s_)) if g.v else None
def case_(F,t,T,D):
    """something long comes out of a case"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); tg=W('TOGETHER')-(T-t); a=W('something')-(T-t)-.5; o=float(eo(np.clip((t-a+.9)/.6,0,1))); u=float(ss(a-.2,a+1.0,t)); bx(m,(0,.45,.1),(5.6,.9,1.6),hexc('#4a3a4a'),.02,layer=FLAT); C=hexc('#2f2f3c'); bx(m,(0,1.02,.2),(4.9,.24,.75),C,.02,layer=FLAT); bx(m,(0,1.145,.2),(4.7,.01,.60),hexc('#8a3f5a'),.0,layer=FLAT); q=Mesh(); bx(q,(0,.0,.375),(4.9,.12,.75),C,.02,layer=FLAT); m.merge(q,mat((0,1.20,-.18),rot((1,0,0),-1.9*o))); 
    if o>.4: thinbar(m,d,(0,1.12+1.05*u,.25),4.3,1.,rot((1,0,0),-.15*u),float(u>.7),t=t)
    k=pop(T,W('2003')-.1); txt(d,'2003',(0,3.05,-.3),.72,Yl,k)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.4,2.5,5.6),(.5,2.4,5.2),e),lerp((0,1.5,0),(0,1.9,0),e),42,[(m,True),(d,False)]),.4)
def twonames(F,t,T,D):
    """his design, the other one's company"""
    w=F.world('half') if 'half' in WORLDS else F.world('indigo'); m=Mesh(); d=Mesh(); a,b_=W('designed')-.2,W("Moog's")-.15; thinbar(m,d,(0,1.45+.03*math.sin(t*2),.6),3.0,1.7,rot((1,0,0),-.10),1.,t=t)
    k=pop(T,a); txt(d,'designed by',(1.75,2.95,.2),.34,LG,k); txt(d,'Buchla',(1.75,2.42,.2),.62,Yl,k); k=pop(T,b_); txt(d,'sold by',(-1.75,2.95,.2),.34,LG,k); txt(d,'Moog',(-1.75,2.42,.2),.62,Yl,k); e=ss(0,D,t); return bloom(F.go(w,lerp((0,2.2,6.6),(0,2.1,5.9),e),(0,1.95,0),42,[(m,True),(d,False)]),.4)
def fingers(F,t,T,D):
    """red light nobody can see, and fingers in the way of it"""
    w=vd(F,(.040,.042,.10)); m=Mesh(); d=Mesh(); a=W('watches')-.2; el=W('electronic')-.35; q=t; hot=[]; P=[]
    f=float(ss(a-.1,a+.6,T)); L=4.6; n=25
    for j,sx in enumerate((-1,1)):
        x=sx*1.25+.55*math.sin(q*1.15+j*2.2); dn=.5+.5*math.sin(q*4.2+j*1.7); y=.52-1.6*(1-f)+.13*dn; bighand(m,(x,y,.42),(-.10*sx,.30,-1.),(0,-1,-.20),3.4,'cb'[j],.30,('#4f8f6a','#5d3230')[j],left=sx<0,arm=3.0); i0=int(round((x+L/2-.12)/(L-.24)*(n-1))); 
        if f>.7: hot+=[i for i in range(i0-1,i0+2)]
        P.append((x,dn))
    thinbar(m,d,(0,1.25,.0),L,1.,rot((1,0,0),.0),1.,n,float(ss(W('infrared')-.6,W('infrared')-.1,T))*1.05+.001 if T>W('infrared')-.6 else None,t,hot)
    if T>el:
        k=float(ss(el,el+.4,T)); X=np.linspace(-4.4,4.4,300); y=2.35+.32*k*foldwave(X*2.6-t*6,1.2+1.6*(.5+.5*math.sin(t*1.7)))*np.exp(-(X/4.2)**8); lx(d,np.c_[X,y,0*X-.5],.055,CY)
    txt(d,'infrared',(0,-.15,1.2),.30,(1.,.45,.38),pop(T,W('infrared')-.05)); e=ss(0,D,t); return bloom(F.go(w,lerp((-1.1,1.6,4.7),(.4,1.5,5.4),e),lerp((-.2,.95,0),(0,1.25,0),e),42,[(m,False),(d,False)]),.5)
def grand(m,press={}):
    """a grand piano from the player's side"""
    BK=(.12,.10,.15); bx(m,(0,.72,.42),(5.0,.34,1.2),BK,.03,layer=FLAT,gloss=.8); g=trimesh.creation.extrude_polygon(shapely.Polygon([(-2.5,0),(2.5,0),(2.5,-1.2),(2.2,-2.1),(1.3,-2.7),(.5,-3.2),(-.4,-4.2),(-1.4,-4.6),(-2.2,-4.3),(-2.5,-3.4)]).buffer(.05),.42); q=Mesh(); q.tm(g,col=BK,layer=FLAT,gloss=.8); m.merge(q,mat((0,.55,-.15),rot((1,0,0),-np.pi/2)@np.eye(3))) if False else None; V_=np.array([(-2.5,0),(2.5,0),(2.5,-1.2),(2.2,-2.1),(1.3,-2.7),(.5,-3.2),(-.4,-4.2),(-1.4,-4.6),(-2.2,-4.3),(-2.5,-3.4)]); g=trimesh.creation.extrude_polygon(shapely.Polygon(np.c_[V_[:,0],-V_[:,1]]).buffer(.05),.42); q=Mesh(); q.tm(g,col=BK,layer=FLAT,gloss=.8); m.merge(q,mat((0,.55,-.12),rot((1,0,0),-np.pi/2)))
    g=trimesh.creation.extrude_polygon(shapely.Polygon(np.c_[V_[:,0],-V_[:,1]]).buffer(.05),.05); q=Mesh(); q.tm(g,col=(.16,.13,.19),layer=FLAT,gloss=.8); m.merge(q,mat((-2.5,1.02,-.12),rot((0,0,1),.62)@rot((1,0,0),-np.pi/2)@np.eye(3))) if False else None
    q=Mesh(); q.tm(g.copy(),col=(.17,.14,.20),layer=FLAT,gloss=.8); q2=Mesh(); q2.merge(q,mat((2.5,0,0),rot((1,0,0),-np.pi/2))); m.merge(q2,mat((-2.5,1.0,-.12),rot((0,0,1),.70))); cyl(m,(1.3,.95,-1.2),(.95,3.2,-1.2),.03,.03,BRS,8,layer=FLAT)
    [bx(m,(-1.7+.17*i,1.0,-1.6-.05*i%.4),(.02,.02,2.2),BRS,.0,layer=FLAT) for i in range(20)]; bx(m,(0,1.06,-.02),(4.9,.34,.12),BK,.02,layer=FLAT,gloss=.8); [bx(m,(sx*2.42,.98,.50),(.16,.24,.95),BK,.03,layer=FLAT,gloss=.8) for sx in(-1,1)]; [cyl(m,(x,0,z),(x,.6,z),.09,.13,BK,12,layer=FLAT) for x,z in((-2.2,.5),(2.2,.5),(-.9,-3.6))]; return kbd(m,mat((0,.905,.96),None,1.55),5,press,body=False)
PN=[(0.05,[52,64]),(.75,[68]),(1.40,[71]),(2.05,[76]),(2.75,[73]),(3.45,[52,59,66,68])]
def onpiano(F,t,T,D):
    """it only works on a piano"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); t0=d_['piano']; pr={}; ld=W('PIANO')-.75; u=float(1-(1-np.clip((T-ld)/.55,0,1))**3)
    for i,(o,N) in enumerate(PN):
        e_=PN[i+1][0] if i<len(PN)-1 else 6.; 
        if o<=T-t0<e_-.06 and T-t0<5.4: pr={n-36:1. for n in N}
    WK_=grand(m,pr); thinbar(m,d,(0,1.17+1.3*(1-u),.62-.0+.4*(1-u)),4.7,1.,None,1.,36,t=t); K0=PN[-1][0]
    for i,(o,N) in enumerate(PN[:-1]):
        for n in N:
            a=T-t0-o
            if 0<a<2.2: x,b_=keyx(n-36,5); ico(d,(x*1.55,1.55+1.5*eo(a/2.2),.35),(.15*min(1,a/.1)*(1-a/2.4),)*3,CY,3,emis=1); [ring(d,(x*1.55,1.25,.55),.12+.9*a,.03*(1-a/.6),(0,.8,.6),CY,36) for _ in(0,) if a<.6]
    a=T-t0-K0
    if a>0:
        k=float(ss(0,.5,a)*(1-ss(2.0,2.6,a))) if T<t0+K0+2.6 else 0.; X=np.linspace(-4.8,4.8,420); G=float(np.interp(a,[0,.3,1.6,2.6],[.9,1.2,4.2,1.]))
        if k>.02: [lx(d,np.c_[X,2.75+.42*j+(.42-.10*j)*k*foldwave(X*(1.6+.35*j)-t*(4+j),G)*np.exp(-(X/4.6)**8),0*X-1.0-.3*j],.055-.010*j,CY,1-.22*j) for j in range(3)]
    e=ss(0,D,t); f=float(ss(W('PIANO')-.9,W('PIANO')+.5,T)); return bloom(F.go(w,lerp(lerp((-1.2,2.6,3.6),(-.9,2.6,3.7),e),(.8,3.0,7.4),f),lerp((-.4,1.5,.3),(0,1.75,-.2),f),42,[(m,True),(d,False)]),.4)
@world
def world_window2(R):
    o=k1.tiny; k1.tiny=lambda *a,**k: None
    try: w=k1.world_window(R) if callable(getattr(k1,'world_window',None)) else WORLDS['window'](R)
    finally: k1.tiny=o
    return w
_T={}
def tinyk(k,dark):
    if (k,dark) not in _T:
        q=Mesh(); o=k1.kbd; k1.kbd=(lambda m,T,octv=3,press={},w=.082,L=.40,body=True,col=None,dark=1.: o(m,T,octv,press,w,L,body,dark=.13)) if dark else o
        try: k1.tiny(q,(0,0,0),k,0)
        finally: k1.kbd=o
        _T[(k,dark)]=q
    return _T[(k,dark)]
def shop(F,t,T,D):
    """the window from the start. One by one the keys go dark"""
    w=F.world('window2'); m=Mesh(); d=Mesh(); Y=[.35,1.20,2.05,2.90]; a=W('But the')-.1; r=np.random.default_rng(7).permutation(20); rk=np.argsort(r)
    for k in range(20): i,j=k%5,k//5; dk=T>a+.115*rk[k]; m.merge(tinyk(k,bool(dk)),mat((-2.95+1.475*i,Y[j],-.82)))
    u=ss(0,D,t); return bloom(F.go(w,lerp((-.5,2.2,8.0),(.2,2.05,5.0),u),lerp((0,2.45,0),(0,1.95,0),u),44,[(m,True),(d,False)]),.3)
def cover(F,t,T,D):
    """put your hand over the keys"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); a=W('put your hand')-.25; u=float(ss(a,W('over the keys')+.05,T)); bx(m,(0,.30,.1),(4.6,.60,2.4),hexc('#4a3040'),.02,layer=FLAT); c,J=cabinet('A'); g=Mesh(); cables(g,J,t,6,1,.7); c.merge(g); m.merge(c,mat((0,.60,-.45),None,1.42)); kbd(m,mat((0,.70,.95),None,1.45),3); P=curve([(1.75,1.35,-.02),(2.3,1.10,.35),(2.75,.75,.55),(2.95,.15+.02*math.sin(t*2),.7)],16); gwire(d,P,.035,.9); jack(m,V(2.98+.03*math.sin(t*2),-.02+.12,.72),(.1,-1,.05),.6)
    y=lerp(5.2,1.02,u); z=lerp(3.0,1.12,u); bighand(m,(-.05,y,z),(-1.,-.03,-.10),(0,-1,.08),13.,'d',.16,'#7a4a34',arm=3.0)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-.7,2.6,6.8),(.5,2.7,6.0),e),lerp((0,1.4,0),(.1,1.45,0),e),42,[(m,True),(d,False)]),.4)
def whatsleft(F,t,T,D):
    """a box, and a wire"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); a=W('a wire')-.5; bx(m,(-1.2,.30,-.3),(4.4,.60,1.6),hexc('#4a3a4a'),.02,layer=FLAT); c,J=cabinet('A'); g=Mesh(); cables(g,J,t,6,1,.7); c.merge(g); m.merge(c,mat((-1.2,.60,-.35),None,1.42)); sw=.18*math.sin(t*1.5); P=curve([(.35,1.55,.05),(1.2,1.9,.5),(2.1,2.35,.6),(2.6,2.2,.6),(2.75+sw*.5,1.6,.6),(2.75+sw,1.05,.6)],24); gwire(d,P,.045,.95); pulses(d,P,t,6,.25,.08); dr=norm(P[-1]-P[-4]); jack(m,P[-1]+dr*.28,dr,.95)
    f=float(ss(a-.4,a+1.6,T)); sn=float(ss(W('any')-.6,W('any'),T)*(1-ss(a-.3,a+.3,T))); 
    if sn>.02:
        X=np.linspace(-3.4,1.2,260); lx(d,np.c_[X,3.05+.28*sn*foldwave(X*3.-t*6,1.2+2.2*(.5+.5*math.sin(t*2.3)))*np.exp(-((X+1.1)/2.2)**8),0*X-.3],.055,CY)
    e=ss(0,D,t); return bloom(F.go(w,lerp(lerp((-1.6,2.3,6.6),(-1.0,2.3,6.0),e),(2.1,1.7,4.6),f),lerp((-1.0,1.65,0),(2.3,1.55,.4),f),42,[(m,True),(d,False)]),.5)
def lastwire(F,t,T,D):
    """nothing on the end of it. Then room for the next video"""
    es=s.dur-10.6; T0=T-t; u=float(ss(es-.9,es+.6,T)); w=World(F.R); w.kw=dict(k2.VOID if hasattr(k2,'VOID') else {},bgA=(.020,.022,.06),bgB=(.008,.01,.03)); w.light=dict(L=(-.35,.55,.75),center=(0,1,0),size=6); m=Mesh(); d=Mesh(); a=.42*math.sin(t*1.5)*math.exp(-t*.05); L=[V(-3.4,1.5,-.6),V(-2.0,2.0,-.3)]; piv=V(-.9,1.75,0); tp=piv+V(math.sin(a)*1.7+.25,-math.cos(a)*1.55,.25*math.sin(t*1.1)); mid=(piv+tp)/2+V(.30*math.cos(a),.12,0); P=curve([*L,piv,mid,tp],22); gwire(d,P,.052,.95); pulses(d,P,t,7,.22,.095); dr=norm(P[-1]-P[-4]); jack(m,tp+dr*.30,dr,1.05); k1.dust(d,60,7,t)
    k=pop(T,W('YOU',2) if s.key.count('you')>5 and False else W('What would')-.05,.35)*(1-u); txt(d,'?',(1.75,.95+.05*math.sin(t*2),.1),1.5,Yl,k) if k>.03 else None
    k=pop(T,es+.3,.5); txt(d,'Close Quarters Explains',(-.85,3.15,-.6),.46,Yl,k); k=pop(T,es+.7,.5); txt(d,'Music: Close Quarters',(-.85,2.62,-.6),.25,(.92,.90,.96),k)
    e=ss(0,min(D,8.),t); im=bloom(F.go(w,lerp(lerp((.3,.95,5.2),(.35,.85,4.5),e),(-.6,1.1,9.2),u),lerp(lerp((-.1,.85,0),(.15,.75,0),e),(-.6,.95,0),u),42,[(m,True),(d,False)]),.7); k=1-float(ss(s.dur-1.0,s.dur-.12,T)); return (im*k).astype(np.uint8) if k<1 else im
import k9
SH=[(0,case_),(W('Buchla designed')-.14,twonames),(W("It's a")-.12,fingers),(W('And it only')-.14,onpiano),(W('So did')-.14,shop),(W('So the next')-.14,cover),(W("You've")-.14,whatsleft),(W('What would')-.45,lastwire)]
LAB=[]
REEL=R4(10,SH,LAB)
