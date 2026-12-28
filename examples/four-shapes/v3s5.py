"""Scene 5: The map"""
from v3 import *
from v3s4 import rig,CWN,CSH,ongeo
s=S3(5); W=s.w
HH=3.9; WD=HH*LS/(2*np.pi); RR=1.95
sx_=lambda ln: CSH[0]+(ln/LS+.5)*WD
LN=[math.log(v/8*K8) for v in(1,2,4,8)]
def cam(t,D,a=(-.35,2.75,8.7),b_=(.3,2.75,8.2),at=(0,2.62,0)): return lerp(a,b_,t/D),at
def helper(m,p,yaw,q,**k): P3(m,p,yaw,.62,**WK,**{**dict(smile=.5,blink=1. if (q+.3)%2.9<.12 else 0.),**k})
def arrive(F,t,T,D):
    """the window rolls in, the sheet drops from its rail"""
    w=F.world('navy'); m=Mesh(); u=float(back(np.clip(t/.75,0,1))); v=float(back(np.clip((t-.75)/.6,0,1))); F.paint(WIN,win_img(np.ones((NT_,NT_,3))*PLUM)); F.paint(SHEET,u8(np.ones((NT_,NT_,3))*PLUM)); window(m,(lerp(-9,CWN[0],u).item(),CWN[1],0),RR,R_=rot((0,0,1),2.*(1-u))); sheetm(m,(CSH[0],lerp(8.,CSH[1],v).item(),0),HH,t=t+3*(1-v)); e,at=cam(t,D); return F.go(w,e,at,40,[(m,True)],ds=8.)
def rings(F,t,T,D):
    """rings one, two, four and eight inches out; then each lands on the sheet, one step further along"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; A=[W('one inch')-T0-.05,W('two inches')-T0-.05,W('four')-T0-.05,W('and eight')-T0+.05]; B=[W('every time')-T0-.35,W('you DOUBLE')-T0,W('you only')-T0,W('to the side')-T0-.15]; ks=[np.clip((t-a)/.45,0,1) for a in A]; sk=[eo((t-b_)/.40) for b_ in B]
    C1=[W('one two four')-T0,W('two four eight')-T0,W('four eight turns')-T0,W('eight turns')-T0]; Z=[W('zero')-T0-.05,W('one',3)-T0-.05,W('two three')-T0-.05,W('three')-T0-.05]; hot=None
    for i in range(4):
        if C1[i]-.05<=t<C1[i]+.75: hot=i
        if Z[i]<=t<Z[i]+.6: hot=i
    target(F,ks,hot=hot,sk=sk); rig(m,t)
    for i,(v,r_) in enumerate(zip((1,2,4,8),(K8/8,K8/4,K8/2,K8))):
        x=CWN[0]+RR*r_; k=pop(t,A[i]+.25); big=1+(.45 if hot==i and t>C1[0]-.1 else 0); flat_txt(d,str(v)+(' in' if t<B[0] and i==3 else ''),(x+(.13 if i<3 else .30 if t<B[0] else .16),CWN[1]+.17,.30),.30*big,Yl if i==3 else (1,.98,.92),k)
        txt(d,str(i),(sx_(LN[i]),CSH[1]+HH/2+.52,.1),.46*(1.25 if hot==i and t>Z[0]-.1 else 1.),Yl,pop(t,Z[i]))
    # the little hop from stripe to stripe
    if t>B[1]-.2:
        for i in range(3):
            u=ss(B[i+1]-.05,B[i+1]+.35,t); 
            if u>0: a,b_=sx_(LN[i]),sx_(LN[i+1]); y=CSH[1]-HH/2-.18; p=np.array([(a+(b_-a)*z,y-.34*math.sin(np.pi*z),.12) for z in np.linspace(0,1,14)]); n=max(2,int(14*u)); P,F_,N=tube(p[:n],.026,6); d.add(P,F_,N,col=(1,.98,.92),emis=2); ico(d,p[n-1],.055,(1,.98,.92),1,emis=2)
    u=ss(B[0]-.4,B[0]+.8,t); e=lerp(lerp((-1.6,2.75,6.6),(-1.2,2.75,6.2),t/max(B[0],.1)),(.35,2.72,8.6),u); return F.go(w,e,lerp((-1.75,2.62,0),(.05,2.62,0),u),40,[(m,True),(d,False)],ds=8.)
def logeq(F,t,T,D):
    """steps across = log2(distance)"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; target(F,(1,1,1,1)); up=ss(-.1,.7,t); o=.70*up
    window(m,V(*CWN)+V(0,o,0),RR*.76); sheetm(m,V(*CSH)+V(0,o,0),HH*.76,t=t); wd=WD*.76
    for i in range(4): txt(d,str(i),(CSH[0]+(LN[i]/LS+.5)*wd,CSH[1]+o+HH*.38+.42,.1),.36,Yl)
    a=W('LOGARITHM')-T0-.45; R_=np.eye(3); X=eq(d,[('steps across',Yl,a),('=',Wt,a+.35),('log',np.array(hexc('#ff8a4a')),a+.55),('( distance )',Wt,a+.95)],.50,(.2,.62,1.3),t); 
    if t>a+.72: txt(d,'2',(X[2]+.66,.49,1.34),.25,np.array(hexc('#ff8a4a')),pop(t,a+.72))
    # rings to stripes, one after another
    b_=W('rings into')-T0
    for i in range(4):
        u=np.clip((t-b_-.28*i)/.8,0,1)
        if 0<u<1:
            r_=(1,2,4,8)[i]/8*K8*RR*.76; x1=CSH[0]+(LN[i]/LS+.5)*wd; n=40; th=np.linspace(-np.pi,np.pi,n); c0=V(*CWN)+V(0,o,.12); ring_=np.c_[c0[0]+r_*np.sin(th+np.pi),c0[1]+r_*np.cos(th+np.pi),np.full(n,.12)]; st_=np.c_[np.full(n,x1),CSH[1]+o+(np.linspace(-.5,.5,n))*HH*.76,np.full(n,.12)]; z=u*u*(3-2*u); p=ring_*(1-z)+st_*z; p[:,2]+=1.2*math.sin(np.pi*z); P,F_,N=tube(p,.035,6); d.add(P,F_,N,col=Yl,emis=2)
    e,at=cam(t,D,(.2,2.35,8.6),(-.1,2.35,8.2),(0,2.35,0)); return F.go(w,e,at,42,[(m,True),(d,False)],ds=8.)
def around(F,t,T,D):
    """a clock hand goes round; its line climbs the sheet. Then spokes"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; a=W('AROUND')-T0-.2; b_=W('up the sheet')-T0+.45; sp=W('So the spokes')-T0; h=ss(a,b_,t)*2*np.pi*.999; sk=ss(sp-.05,W('stripes too')-T0+.3,t); target(F,(0,0,0,0),hand=h if t<sp+.2 else None,spokes=float(sk)); o=1.05*ss(b_-.4,b_+.2,t); window(m,V(*CWN)+V(0,.0+o*.55,0),RR*(1-.12*o)); sheetm(m,V(*CSH)+V(0,o*.55,0),HH*(1-.12*o),t=t)
    X=eq(d,[('steps up',Yl,b_),('=',Wt,b_+.25),('angle',np.array(hexc('#ff8a4a')),b_+.45)],.56,(0,.62,1.3),t) if t>b_ else None
    if t<sp+.2: hh=HH*(1-.12*o); y=CSH[1]+o*.55+(h/(2*np.pi)-.5)*hh; x=CSH[0]+WD/2+.12; pc=Mesh(); cyl(pc,(0,0,0),(.13,0,0),.004,.05,hexc('#f0c8a0'),10,layer=FLAT); cyl(pc,(.13,0,0),(.85,0,0),.05,.05,Yl,10,layer=FLAT); cyl(pc,(.85,0,0),(.98,0,0),.052,.052,hexc('#e8697d'),10,layer=FLAT); m.merge(pc,mat((x-.10,y,.16),rot((0,1,0),-.35)))
    e,at=cam(t,D); at=(0,2.45,0); return F.go(w,e,at,40,[(m,True),(d,False)],ds=8.)
def slant(F,t,T,D):
    """out and around at the same time"""
    w=F.world('navy'); m=Mesh(); T0=T-t; u=ss(W('goes out')-T0-.3,W('on the sheet',1)-T0+.5,t); target(F,(0,0,0,0),spiral=float(u)); rig(m,t); d=Mesh()
    k=W('on a slant')-T0; e=lerp((-.3,2.75,8.5),(.9,2.72,7.4),ss(.5,k,t)); return F.go(w,e,lerp((0,2.62,0),(.8,2.62,0),ss(.5,k,t)),40,[(m,True),(d,False)],ds=8.)
DIM=dict(ambLo=(.13,.12,.27),ambHi=(.22,.20,.40),sunC=(.42,.40,.60),vig=.45)
def dimk(k): return {a:tuple(lerp(b_,DIM[a],k)) for a,b_ in dict(ambLo=(.34,.30,.56),ambHi=(.54,.48,.70),sunC=(1.1,.98,.92)).items()}
def backwards(F,t,T,D):
    """lights down, the window is dark. Stripes come up on the sheet on their own. What would you see?"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=ss(.2,1.0,t); a=W('and stripes')-T0; f=ss(a,W('by themselves')-T0+.5,t); g=pat('stripes',SS,ST,SPX,A=9.); n=np.clip((f*1.6-np.mod(np.floor((SS+LS)/.698)*.618,1)*.6)/.35,0,1)[...,None] if f>0 else 0; F.paint(SHEET,u8((np.asarray(PLUM)*(1-n)+g*n)*(.75+.25*k))); F.paint(WIN,win_img(np.ones((NT_,NT_,3))*PLUM2)); rig(m,t); 
    h=W('What')-T0; txt(d,'?',(CWN[0],CWN[1],.25),1.5*(1+.03*math.sin(t*3)),Yl,pop(t,h,.4)); helper(m,(.40,0,1.0),-.5,q,hd=(rd(-.5+.9*float(ss(a+1.,a+1.6,q)) if t<h else -.7),rd(-.25)),wide=.6,mouth=.15,wr=((-.24,.92,.14),(.13,1.42,.17)) if t>h else ((-.26,.92,.12),(.26,.92,.12)),hands=None if t<h else (None,((-.6,.8,.1),(0,-.2,-1))))
    e=lerp((.2,2.7,8.4),(-.2,2.7,8.0),t/D); return F.go(w,e,(0,2.55,0),40,[(m,True),(d,False)],ds=8.,vig=.4,**dimk(k))
def morph(t,T0):
    """(A, m) of the stripes through the scene: upright, tipped, flat"""
    a=W('Tip them')-T0+.15; b_=W('starts to')-T0+.5; c=W('Lay them')-T0-.35; d_=W('funnel')-T0+.1; u=ss(a,b_,t); v=ss(c,d_,t); an=.62*u+(np.pi/2-.62)*v; return 9.*math.cos(an),9.*math.sin(an)
def three(F,t,T,D):
    """one move: tunnel, spiral, funnel"""
    w=F.world('navy'); m=Mesh(); d=Mesh(); T0=T-t; A,mm_=morph(t,T0); A=max(A,1e-3) if A>.02 else 0.; ph=.42*t; on=float(back(np.clip((t-W('looking down')-(-T0)+.25)/.5,0,1))) if t>W('looking down')-T0-.25 else 0.
    p=pat('stripes',WS,WT,wpx(),ph=ph,A=A,m=mm_); F.paint(SHEET,u8(pat('stripes',SS,ST,SPX,ph=ph,A=A,m=mm_))); k=(np.clip((on*1.3-WR)/.12,0,1))[...,None]; F.paint(WIN,win_img(p*(k)+PLUM2*(1-k))); rig(m,t)
    lb=[(W('looking down')-T0+.3,W('Tip them')-T0+.5,'tunnel'),(W('spiral',1)-T0-.05,W('Lay them')-T0+.4,'spiral'),(W('funnel')-T0-.05,99,'funnel')]
    for a,b_,q_ in lb: txt(d,q_,(CWN[0],.42,.9),.50,Yl,pop(t,a)*(1-ss(b_-.12,b_,t)))
    x=ss(W('looking down')-T0,W('a tunnel')-T0+1.2,t)*(1-ss(W('Tip them')-T0-.2,W('Tip them')-T0+.5,t)); y=ss(W('starts to')-T0,W('starts to')-T0+1.4,t)*(1-ss(W('Lay them')-T0-.2,W('Lay them')-T0+.5,t)); z=ss(W('opens up')-T0,W('opens up')-T0+1.4,t)*(1-ss(D-.6,D,t)); u=max(x,y,z); e=lerp((-.2,2.6,8.3),(-1.2,2.45,7.2),u); return F.go(w,e,lerp((0,2.45,0),(-1.05,2.28,0),u),40,[(m,True),(d,False)],ds=8.,vig=.4,**dimk(1.))
def tiles(F,t,T,D):
    """six sided tiles: a honeycomb. A square net: a web"""
    w=F.world('navy'); m=Mesh(); d=Mesh(); T0=T-t; a=W('TILES')-T0-.25; b_=W('or a web')-T0-.12; ph=.25*t; kd='hex' if t<b_ else 'web'; t0=a if kd=='hex' else b_; f=np.clip((t-t0)/.75,0,1); g=pat(kd,SS,ST,SPX,ph=ph); j=2*np.pi/(10 if kd=='hex' else 14); h=np.mod(np.floor(ST/j)*.377+np.floor((SS+LS)/j)*.618,1); n=np.clip((f*1.35-h)/.25,0,1)[...,None]; F.paint(SHEET,u8(PLUM*(1-n)+g*n)); p=pat(kd,WS,WT,wpx(),ph=ph); r=np.clip((ss(.35,1.15,(t-t0)).item()*1.15-WR)/.1,0,1)[...,None]; F.paint(WIN,win_img(p*r+PLUM2*(1-r))); rig(m,t)
    txt(d,'honeycomb',(CWN[0],.42,.9),.50,Yl,pop(t,W('honeycomb')-T0-.05)*(1-ss(b_-.1,b_,t))); txt(d,'web',(CWN[0],.42,.9),.50,Yl,pop(t,W('a web')-T0)); e=lerp((.3,2.6,8.2),(-.4,2.6,7.6),t/D); return F.go(w,e,lerp((0,2.45,0),(-.3,2.45,0),t/D),40,[(m,True),(d,False)],ds=8.,vig=.4,**dimk(1.))
def allfour(F,t,T,D):
    """all four in a row, each with the plain pattern that makes it"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; ks=dict(tunnel=('stripes',dict(A=9.)),spiral=('stripes',dict(A=6.7,m=6)),honeycomb=('hex',{}),web=('web',{})); mp=W('a MAP')-T0-.1; Y=2.95
    lay=[(MISC,MISC2),(MISC3,MISC4),(WIN,SHEET)]
    # two atlases: windows on one layer, sheets on another, four to a layer
    A=np.zeros((NT_,NT_,3)); B=A.copy(); h=NT_//2; ph=.35*t
    for i,(nm,(kd,k)) in enumerate(ks.items()): y0,x0=(i//2)*h,(i%2)*h; A[y0:y0+h,x0:x0+h]=win_img(pat(kd,WS[::2,::2],WT[::2,::2],wpx()[::2,::2]*2,ph=ph,**k),hole=False)/255.; B[y0:y0+h,x0:x0+h]=pat(kd,SS[::2,::2],ST[::2,::2],SPX*2,ph=ph,**k)
    F.paint(MISC,u8(A)); F.paint(MISC2,u8(B))
    for i,nm in enumerate(ks):
        x=-4.05+2.7*i; g=pop(t,.05+.16*i,.4); u0,v0=(i%2)*.5,(.5 if i<2 else 0.)
        if g<.03: continue
        q_=Mesh(); n=60; a=np.linspace(0,2*np.pi,n+1); P=np.r_[[(0,0,0)],np.c_[np.cos(a),np.sin(a),0*a]]; uv=np.r_[[(u0+.25,v0+.25)],np.c_[u0+.25+.249*np.cos(a),v0+.25+.249*np.sin(a)]]; q_.add(P,[(0,j,j+1) for j in range(1,n+1)],n=np.tile([0,0,1.],(n+2,1)),uv=uv,col=(1,1,1),layer=MISC,emis=2); P,F_,N=tube(np.c_[np.cos(a),np.sin(a),0*a]*1.05,.06,9,False); q_.add(P,F_,N,col=hexc('#a85f3e'),layer=FLAT); d.merge(q_,mat((x,Y+.62,0),None,1.08*g)); 
        w_,h_=.94,1.40; g2=pop(t,.55+.16*i,.35); 
        if g2>.03: q_=Mesh(); q_.add([(-w_/2,-h_/2,0),(w_/2,-h_/2,0),(w_/2,h_/2,0),(-w_/2,h_/2,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(u0+.003,v0+.003),(u0+.497,v0+.003),(u0+.497,v0+.497),(u0+.003,v0+.497)],col=(1,1,1),layer=MISC2,emis=2); P,F_,N=tube(np.array([(-w_/2,-h_/2,0),(w_/2,-h_/2,0),(w_/2,h_/2,0),(-w_/2,h_/2,0),(-w_/2,-h_/2,0)]),.035,6); q_.add(P,F_,N,col=PEACH,layer=FLAT); d.merge(q_,mat((x,Y-1.36,0),None,g2))
    txt(d,'stripes',(-1.45,.50,1.2),.52,Wt,pop(t,W('some stripes')-T0+.15)); txt(d,'+',(-.10,.50,1.2),.52,Wt,pop(t,mp-.15)); txt(d,'a map',(1.25,.50,1.2),.62,Yl,pop(t,mp)); e=lerp((-.3,2.5,9.4),(.1,2.5,8.9),t/D); return F.go(w,e,(0,2.4,0),42,[(m,True),(d,False)],ds=8.,vig=.4,**dimk(1.-ss(mp,mp+.5,t)))
SH=[(0,arrive),(W('Say')-.12,rings),(W("That's a")-.2,logeq),(W('And when')-.15,around),(W('A spiral')-.15,slant),(W('Now run')-.15,backwards),(W('If the stripes')-.15,three),(W('And if you get')-.15,tiles),(W("That's all")-.12,allfour)]
REEL=R3(5,SH)
