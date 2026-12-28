from church import *
from scene2 import CLAP,clapk
from demos import *
s=TL[4]; W=s.w; G=s.g
YOU=dict(fit='tee',col='#ffc93c',col2='#3a4a78',hair='afro',skin='c',haircol='#241818',shoe='#fff4de')
SING=dict(fit='robe',col='#f4ead8',col2='#b8402f',hair='bun',skin='d',haircol='#7a3f2c')
GUARD=dict(fit='uniform',col='#33498a',hair='cap',skin='b',beard='#3a2620')
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
P0=V(0,.05,1.5)
def church(F,lamps=True): w=F.world('church'); w.lamps.vis=lamps; return w
def paths(w,key,src,n,k=9,seed=3):
    if not hasattr(w,key):
        a=raysbox(None,None,src,n,k,seed,el=((0,11,0),(9.6,17.5,16.))); 
        for p in a: p[:,1]=np.maximum(p[:,1],.25)
        setattr(w,key,a)
    return getattr(w,key)
def ext1(F,t,T,D):
    w=F.world('istanbul'); d=Mesh()
    for i in range(7): x=-40+((t*5+i*13)%90); y=30+4*math.sin(i*2+t*.7); f=.5*math.sin(t*9+i); c=V(x,y,30+5*(i%3)); P,Fc,N=tube([c+V(-1.6,.6*f+.3,0),c,c+V(1.6,.6*f+.3,0)],[.05,.16,.05],5); d.add(P,Fc,N,col=(1,1,1),emis=2)
    e=lerp((-66,20,104),(-46,15,92),ss(-.5,D+.5,t)); return F.go(w,e,(-1,18.5,0),40,[(d,False)])
def ext2(F,t,T,D):
    """push in to the big door"""
    w=F.world('istanbul'); u=ss(0,D+.25,t)**1.5; e=lerp((-9,5.5,78),(0,3.0,30.5),u); return F.go(w,e,lerp((0,13,0),(0,3.4,0),u),44)
def bigclap(F,t,T,D):
    """tiny figure, one clap, the whole church fills"""
    w=church(F); g=s.gaps[0]; c0=g['t0']+g['clap']-(T-t); p=paths(w,'pc',P0+V(0,1.4,.45),170); d=Mesh(); k=clapk(t,c0); m=H(P0,0.+math.pi,**YOU,**CLAP(float(np.round(k*3)/3)),hd=(0,-.1)); s_=(t-c0)*15.
    rays(d,p,s_,2.6,.10,CY,95,jit=3.); burst(d,P0+V(0,1.42,-.5),(t-c0)/.35,.55,12,w=.05)
    e=lerp((1.5,2.4,8.8),(3.4,5.2,16.5),ss(-.5,D,t)); return F.go(w,e,lerp((0,2.6,-3),(0,8.0,-5),ss(0,D*.7,t)),lerp(52,64,ss(0,D,t)).item(),[(m,True),(d,False)])
def eleven(F,t,T,D):
    """the clock runs while the sound is still going"""
    w=church(F,False); g=s.gaps[0]; c0=g['t0']+g['clap']; el=T-c0; d=Mesh(); p=paths(w,'pc',P0+V(0,1.4,.45),170); rays(d,p,el*15.,2.6,.10,CY,165,jit=3.); m=H(P0,math.pi,**YOU,hd=(0,-.7),head_none=0) if False else H(P0,math.pi,**YOU,hd=(0,-.55))
    clockface(d,(0,11.4,-7.4),3.3,min(el,11)/11.,None,11,nums=[(str(i),2*np.pi*i/11) for i in (3,6,9)]+[('11',0)]); 
    for sx in (-1,1): P,Fc,N=tube([(sx*1.8,14.4,-7.6),(sx*1.0,29,-1.5)],.03,4); d.add(P,Fc,N,col=(.3,.24,.28),layer=FLAT)
    e=lerp((-2.4,1.0,7.2),(-1.2,1.2,8.2),t/D); return F.go(w,e,lerp((0,10.2,-5),(0,9.8,-5),t/D),62,[(m,True),(d,True)])
def modern(F,t,T,D):
    w=church(F); d=Mesh(); u=back(t/.35); k2=W('less than')-(T-t)-1.2
    clockface(d,(-3.0,4.4,-2),2.5*u,1.,None,11); 
    if t>k2: q=back((t-k2)/.3); clockface(d,(3.4,3.7,-2),1.7*q,min((t-k2)/1.1,1)*1.8/11,None,11,rim='#2f8f8a',hand='#1fb6d6')
    for sx,y0,c in ((-3.0,1.4,'#5d3230'),(3.4,1.6,'#2f8f8a')): 
        if sx<0 or t>k2: cyl(d,(sx,.0,-2.1),(sx,y0+.8,-2.1),.16,.12,hexc(c),14,layer=FLAT); lat(d,[(0,0),(.8,0),(.7,.15),(0,.2)],(sx,0,-2.1),hexc(c),24,layer=FLAT)
    addtext(d,'this church',(-3.0,.35,-.9),.62,(1,1,1),depth=.12,tcol=None); addtext(d,'11 s',(-3.0,2.85,-1.95),1.05*u+.001,hexc('#c8301f'),depth=.03)
    if t>k2: addtext(d,'concert hall',(3.4,.35,-.9),.62,(1,1,1),depth=.12); addtext(d,'< 2 s',(3.4,2.62,-1.965),.78,hexc('#0b6a84'),depth=.03)
    e=lerp((.4,3.4,11.),(.2,3.6,10.2),t/D); return F.go(w,e,(.2,4.1,-2),50,[(d,True)])
def words_up(F,t,T,D,v=0):
    """every word flies up and hangs under the dome until the next thirty are on top of it"""
    w=church(F); d=Mesh(); a0=W('I can say'); a1=W('place for a speech',end=True); WS=[x for x in s.words if a0-.01<=x[1]<=a1]; q=two(t); mth=.15
    for i,(tx,ta,tb) in enumerate(WS):
        u=T-ta
        if u<0: continue
        if ta<=T<=tb: mth=.8
        tx=re.sub(r'[^A-Za-z\']','',tx).upper(); r=np.random.default_rng(i); A=i*2.399; h=ss(0,3.2,u); R0=1.0+4.6*((i*.618)%1); y=2.0+(7.5+10*((i*.38)%1))*eo(u/4.); c=V(R0*math.cos(A)*h,y,.6*(1-h)+(-2+R0*.7*math.sin(A))*h+P0[2]*(1-h)*0); size=(.34+.75*h)*(1. if v==0 else 1.15); k=1-.45*ss(6,12,u); g=word3d(tx,size,(0,0,0),np.eye(3),np.array(CY)*k,T*.5+i,amp=.04); R_=rot((0,1,0),r.uniform(-.5,.5)+.1*math.sin(T*.5+i))@rot((0,0,1),r.uniform(-.25,.25)*h); d.merge(g,mat(c,R_))
    import re as _r
    m=H((0,.75,1.7),math.pi,**YOU,wr=((-.42,1.2+.08*math.sin(q*5),.28),(.42,1.2-.08*math.sin(q*5),.28)),hd=(0,-.15)); st=Mesh(); lat(st,[(0,0),(1.5,0),(1.5,.35),(1.25,.38),(1.25,.72),(0,.72)],(0,.03,1.7),(.80,.56,.46),40)
    bx(st,(0,1.35,1.02),(.75,1.2,.42),hexc('#8a4a30'),.03); bx(st,(0,1.98,1.02),(.95,.08,.55),hexc('#5d3230'),.02,R=rot((1,0,0),-.35))
    if v==0: e,at,f=lerp((1.7,2.6,6.4),(2.2,2.8,7.6),t/D),lerp((0,3.6,0),(0,6.8,-1),ss(0,D,t)),58
    else: e,at,f=lerp((.6,1.5,4.6),(-.8,1.5,4.8),t/D),(0,12.5,-2.2),70
    return F.go(w,e,at,f,[(m,True),(st,True),(d,False)])
import re
def singer(F,q,mo=.6,yaw=math.pi): return H((0,.05,1.2),yaw,**SING,wr=((-.34,1.12+.03*math.sin(q*1.5),.34),(.34,1.12+.03*math.sin(q*1.5+1),.34)),hands=(((-.3,.3,.9),(.4,.9,0)),((.3,.3,.9),(-.4,.9,0))),hd=(0,-.12),mouth=mo)
def sing1(F,t,T,D):
    w=church(F); d=Mesh(); m=singer(F,two(t)); 
    for i in range(7):
        a=(i-3)*.30; ph=((t*.35+i*.29)%1); o=V(0,1.75,.9); P=[o+V(math.sin(a)*x*7+.3*math.sin(x*9+i+t*2),.05+x*x*11+.3*math.sin(x*7+i)*x,-.05+x*4) for x in np.linspace(0,1,26)]; dart(d,P,ph*16-3.,ph*16,.07)
    e=lerp((1.35,1.55,-1.25),(.75,1.45,-1.0),t/D); return F.go(w,e,lerp((-.05,1.55,1.4),(-.1,1.85,1.6),t/D),46,[(m,True),(d,False)],ds=4.)
PC=[hexc(q) for q in('#1fd6f5','#3aa0ff','#5fe0c0','#1fb6d6','#8fe8ff','#4fc3ff','#2fd0b0')]
def notebars(d,notes,T,t0,x0,vx,y0,dy,z,h,tail=11.):
    """each note is a bar at its own height; it keeps sounding, so it keeps growing and fading"""
    for i,(on,p,ln) in enumerate(notes):
        u=T-t0-on
        if u<=0: continue
        x=x0+vx*on; X=x0+vx*min(T-t0,on+tail); y=y0+dy*(p-62); k=max(0,1-u/tail)**1.4; hh=h*(.25+.75*k)
        if X-x<.05: continue
        bx(d,((x+X)/2,y,z-.02*i),(X-x,hh,.18),np.array(PC[i%7])*(.35+.65*k),.02,layer=FLAT,emis=2); bx(d,(x+min(vx*ln,X-x)/2,y,z+.10),(min(vx*ln,X-x),h*1.15,.20),(1,1,1) if u<ln+.12 else PC[i%7],.03,emis=2)
def mud(F,t,T,D):
    """preview of fast notes while it is being said"""
    w=church(F); d=Mesh(); m=singer(F,two(t)); T0=T-t; r=np.random.default_rng(2)
    for i in range(70):
        ta=.05+i*.055; u=t-ta
        if u<0: continue
        c=V(-3.6+.12*i%7.2,2.8+3.4*r.random(),-1.4-1.8*r.random())+V(.5*math.sin(u+i),.25*u,0); o=V(0,1.75,.8); c=lerp(o,c,eo(u/.5)); s_=.13+.22*ss(0,1.6,u); ico(d,c,(s_*1.35,s_,s_),lerp(CY,(.30,.42,.40),ss(.2,1.8,u)),2,layer=FLAT); 
    e=lerp((7.4,1.5,2.6),(7.0,1.8,3.6),t/D); return F.go(w,e,(-1.2,3.0,-.6),52,[(m,True),(d,False)])
def shelves(F,t,T,D):
    w=church(F); d=Mesh(); m=singer(F,two(t)); T0=T-t; n=6
    for i in range(n):
        ta=.1+i*max(.45,(D-.6)/n); 
        if t<ta: continue
        u=t-ta; bx(d,(0,2.7+.62*i,-1.6),(8.4*eo(u/.7),.26,.5),np.array(PC[i])*(1-.10*(t-ta)/D),.04,emis=2)
    e=lerp((-4.4,1.3,6.0),(-3.0,1.5,6.8),t/D); return F.go(w,e,(0,4.0,-1),54,[(m,True),(d,False)])
def melody(F,t,T,D):
    """the same tune, fast and then slow, drawn from the notes the demo really plays"""
    w=church(F); g=s.gaps[1]; d=Mesh(); st=Mesh(); a,b_=g['t0']+g['fast'],g['t0']+g['slow']; q=two(t); bx(st,(0,4.6,-3.05),(13.4,6.1,.12),(.20,.13,.22),.05,layer=FLAT); bx(st,(0,4.6,-3.12),(13.8,6.5,.12),hexc('#8a4a34'),.05,layer=FLAT)
    if T<b_: notebars(d,FASTN,T,a,-6.0,2.7,2.6,.32,-2.8,.26); tag='fast'
    else: notebars(d,SLOWN,T,b_,-6.0,1.62,2.6,.32,-2.8,.30); tag='slow'
    addtext(st,tag,(-5.2,6.75,-2.95),.62,Yl,depth=.05)
    m=singer(F,q,.7 if (T>a and T<a+2) or T>b_ else .1); m2=Mesh(); m2.merge(m,mat((3.6,0,2.2),None)); e=lerp((.3,3.0,9.6),(-.2,3.2,8.9),t/D); return F.go(w,e,(0,3.95,-2.5),50,[(m2,True),(st,True),(d,False)])
def drift(F,t,T,D):
    """the stacked notes rise into the dome"""
    w=church(F); d=Mesh(); u=t/D; m=singer(F,two(t),.4)
    for i in range(9): y=3.2+1.55*i+3.2*u+.15*math.sin(t+i); r_=4.6-.18*i; ring(d,(0,y,-.5),r_*(.92+.05*math.sin(t*1.4+i)),.10*(1-.05*i),(0,1,0),np.array(PC[i%7])*(1-.04*i),70)
    e=lerp((1.4,1.4,6.6),(.5,1.2,5.4),u); return F.go(w,e,lerp((0,6.5,-1),(0,13.5,-1.6),ss(0,1,u)),lerp(60,68,u).item(),[(m,True),(d,False)])
def rope(d,x0,x1,z,n=4):
    X=np.linspace(x0,x1,n)
    for x in X: lat(d,[(0,0),(.17,0),(.16,.03),(.03,.06),(.03,.92),(.055,.96),(.055,1.02),(0,1.06)],(x,.03,z),hexc('#f0b93a'),18,gloss=.8)
    for a,b_ in zip(X[:-1],X[1:]): P,F,N=tube(np.c_[np.linspace(a,b_,14),.93-.24*(1-(2*np.linspace(0,1,14)-1)**2),np.full(14,z)],.030,8); d.add(P,F,N,col=hexc('#b0304a'),layer=FLAT)
def balloonm(d,c,r,col='#ee3b30'):
    t=np.linspace(0,np.pi,26); R_=np.sin(t)*(1-.10*np.cos(t))*r*.92; y=-np.cos(t)*r*1.05; y=np.where(y<0,y*1.12,y); lat(d,np.c_[R_,y],c,hexc(col),40,angle=80,layer=FLAT,gloss=.9); lat(d,[(0,-1.18*r),(.05*r,-1.17*r),(.12*r,-1.33*r),(0,-1.30*r)],c,np.array(hexc(col))*.8,14,layer=FLAT)
def museum(F,t,T,D):
    w=church(F); d=Mesh(); q=two(t); rope(d,-3.6,3.6,-.6,5); cyl(d,(-1.5,.03,.4),(-1.5,1.3,.4),.03,.03,hexc('#5d3230'),10,layer=FLAT); lat(d,[(0,0),(.24,0),(.2,.05),(0,.06)],(-1.5,.03,.4),hexc('#5d3230'),20,layer=FLAT); k=W("wasn't allowed")-(T-t)-.75; sw=.10*math.exp(-max(t-k,0)*2.5)*math.sin((t-k)*14)*(t>k)
    if t>k-.1: board(d,(-1.5,1.62,.42),None,1.55,.82,rot((0,0,1),sw),lines=['NO','SINGING'],col='#fff0d2',tcol=hexc('#c0301f'))
    else: board(d,(-1.5,1.62,.42),None,1.55,.82,lines=['MUSEUM','2010'],col='#fff0d2')
    shush=t>k; m=H((.75,.05,.2),-.18,**GUARD,wr=((-.28,.86,.10),(.045,1.545,.215) if shush else (.28,.86,.10)),hands=(None,((0,1,.05),(-.6,0,-.8)) if shush else None),curl=(.3,.25),hd=(-.15,0),wide=.4,mouth=0.,look=-.4)
    e=lerp((-.6,1.6,4.6),(-.45,1.6,4.0),t/D); return F.go(w,e,(-.35,1.45,0),44,[(m,True),(d,True)],ds=5.)
PIN=lambda x:dict(wr=((-.28,1.30,.40),(.40-.30*x,1.40,.34)),hands=(((.05,.8,.6),(.9,.1,-.3)),((-1,.15,.25),(0,-.3,1))),curl=(.6,.9))
def guard(F,t,T,D):
    """balloon, pin, pop: exactly on the sound"""
    w=church(F); g=s.gaps[2]; c0=g['t0']+g['pop']-(T-t); d=Mesh(); q=two(t); near=ss(c0-1.6,c0-.05,t); B=V(-.33,1.96,.62)+V(0,.012*math.sin(q*3),0); x=float(np.round(near*6)/6); bl=max(0,1-abs(q-c0+1.9)/.1); sq=ss(c0-.5,c0,t)
    m=H((0,.05,0),0,**GUARD,**PIN(x*.55),hd=(-.05,-.02),wide=.3+.6*sq*(t<c0),blink=1. if t>=c0 and t<c0+.5 else bl,mouth=.0,look=-.3)
    if t<c0: balloonm(d,B,.30); P,Fc,N=tube([B+V(0,-.40,0),V(-.25,1.40,.46)],.006,5); d.add(P,Fc,N,col=(1,.95,.85),layer=FLAT)
    else:
        burst(d,B,(t-c0)/.4,.75,16,w=.06,col=CY); r=np.random.default_rng(1)
        for i in range(14): u=t-c0; g_=V(r.normal(),r.normal()+.4,r.normal()*.5+.5)*1.7; c=B+g_*u*(1-.35*u)+V(0,-2.2*u*u,0); bx(d,c,(.10,.07,.012),hexc('#ee3b30'),.0,R=rot(norm(g_),u*9+i),layer=FLAT)
    hp=V(.40-.30*x*.55,1.45,.34)+V(-.10,.02,.05); tip=lerp(hp+V(-.10,.10,.05),B+V(.262,-.05,.02),near) if t<c0+.1 else hp+V(-.10,.10,.05); P,Fc,N=tube([hp,tip],[.007,.0025],6); d.add(P,Fc,N,col=(.9,.92,.98),layer=FLAT); ico(d,hp,.016,hexc('#ffc93c'),1,layer=FLAT)
    e=lerp((.25,1.75,2.7),(.05,1.78,2.0),eo(t/max(c0,1))); return F.go(w,e,(-.03,1.72,.2),40,[(m,True),(d,True)],ds=3.)
def popfill(F,t,T,D):
    w=church(F); g=s.gaps[2]; c0=g['t0']+g['pop']; p=paths(w,'pp',(-.16,1.95,.6),190,10,5); d=Mesh(); rays(d,p,(T-c0)*15,2.6,.11,CY,120,jit=2.5); m=H((0,.05,0),0,**GUARD,**PIN(.5),hd=(0,-.5)); rope(d,-3.6,3.6,-.9,5); e=lerp((-6.8,1.4,8.4),(-5.2,3.4,10.4),ss(-.3,D,t)); return F.go(w,e,lerp((0,6,-2),(0,11,-3),ss(0,D,t)),66,[(m,True),(d,False)])
VAR=[dict(SING),dict(SING,skin='c',hair='afro',haircol='#241818'),dict(SING,skin='a',hair='short',haircol='#3a2620',beard='#3a2620'),dict(SING,skin='b',hair='long',haircol='#2a1a20'),dict(SING,skin='d',hair='bald',haircol='#e9e4da',glasses=True)]
SP=dict(wr=((-.13,1.12,.30),(.13,1.12,.30)),hands=(((.2,.5,.9),(.5,-.2,.6)),((-.2,.5,.9),(-.5,-.2,.6))),curl=.3)
def choir(d,pos,yaw,sc,mo,n=15,rows=2,sp=.62,res=.02):
    k=0
    for j in range(rows):
        nn=n//rows+(1 if j==0 and n%rows else 0)
        for i in range(nn):
            v=VAR[(k*2+j)%5]; x=(i-(nn-1)/2)*sp; a=-x*.12; p=V(x,.32*j,-.75*j-.10*x*x*.25); R_=rot((0,1,0),yaw); m=hum(**v,**SP,res=res,mouth=mo[(k)%len(mo)],smile=.2,hd=(0,-.1)); f=Mesh(); bx(f,(0,1.18,.36),(.30,.02,.22),hexc('#8f2f3a'),.0,R=rot((1,0,0),.7),layer=FLAT); d.merge(m,mat(V(*pos)+R_@(p*sc),R_@rot((0,1,0),a),sc)); d.merge(f,mat(V(*pos)+R_@(p*sc),R_@rot((0,1,0),a),sc)); k+=1
def bchoir(F,t,T,D):
    """the dome in the balloon, with fifteen singers in it"""
    w=F.world('balloon'); bob=.05*math.sin(t*1.5); k=ss(.1,1.0,t); w.full.vis=k<=0; w.shell.vis=w.inn.vis=k>0; w.church.vis=k>0; Mb=mat((0,bob,0),rot((0,1,0),.08*math.sin(t*.9)))
    for o in (w.full,w.shell,w.inn,w.k): o.M=Mb
    w.church.M=mat((0,bob-.10,-.28),None,.92); mo=(.15,.8) if int(t*5)%2 else (.8,.35); 
    ck=('c',int(t*5)%2); w.__dict__.setdefault('chs',{})
    if ck not in w.chs: c=Mesh(); choir(c,(0,-1.02,.60),0,.20,mo,15,2,.60,.024); lat(c,[(0,-1.10),(1.02,-1.10),(1.0,-1.03),(0,-1.03)],(0,0,.35),hexc('#7a3f2c'),40,layer=FLAT); w.chs[ck]=w.add(c)
    for q_,o in w.chs.items(): o.vis=(q_==ck) and k>.3; o.M=mat((0,bob,0))
    d=Mesh(); 
    if k>.9:
        for i in range(11): a=(i-5)*.17; o=V((i-5)*.13,-.55+bob,.72); ph=((t*.8+i*.3)%1); dart(d,[o,o+V(math.sin(a)*1.0,.9,-.1),o+V(math.sin(a)*.2,1.65,-.2)],ph*2.4-.35,ph*2.4,.020)
    e=lerp((-.5,.5,7.6),(.25,-.10,4.4),ss(.3,D,t)); im=F.go(w,e,lerp((0,-.1,0),(0,-.32,0),ss(.3,D,t)),40,[(d,False)],clipD=float(lerp(1.75,.95,k)),clipN=(0,.12,1),TP=(.35,.95+bob,1.2),ds=4.)
    return im
def pieces(F,t,T,D):
    """three things still to come: a cushion, a knob, a reel of tape"""
    w=church(F); d=Mesh(); T0=T-t; ks=[W('To see how')-T0+.1,W('we need')-T0+.05,W('few more')-T0+.1]; q=two(t)
    for i,k in enumerate(ks):
        u=back((t-k)/.35) if t>k else 0
        if u<=.02: continue
        o=Mesh(); x=(-2.5,0,2.5)[i]; lat(d,[(0,0),(.75,0),(.75,.12),(.60,.18),(.60,.75),(.78,.82),(.78,.95),(0,.95)],(x,.03,2.4),(.98,.86,.72),36)
        if i==0: bx(o,(0,.20,0),(1.0,.34,1.0),hexc('#d8402f'),.12,layer=2); ico(o,(0,.38,0),.05,hexc('#ffc93c'),1); [ico(o,(sx*.48,.2,sz*.48),.07,hexc('#ffe9b8'),1) for sx in(-1,1) for sz in(-1,1)]
        if i==1: lat(o,[(0,0),(.52,0),(.52,.10),(.44,.14),(.42,.50),(.36,.55),(0,.55)],(0,.62,.1),hexc('#4a3a50'),40,R=rot((1,0,0),1.25)); bx(o,V(0,.62,.1)+rot((1,0,0),1.25)@V(0,.56,-.2),(.06,.03,.34),(1,.96,.86),.0,R=rot((1,0,0),1.25))
        if i==2:
            R_=rot((0,0,1),-t*1.5); R9=rot((1,0,0),np.pi/2); lat(o,[(0,0),(.62,0),(.62,.03),(0,.03)],(0,.72,0),(.86,.88,.92),40,R=R9); lat(o,[(.18,.03),(.48,.03),(.48,.14),(.18,.14)],(0,.72,0),hexc('#7a3f2c'),40,R=R9); lat(o,[(.17,.03),(.17,.17),(.0,.17)],(0,.72,0),(.95,.75,.3),24,R=R9); [bx(o,V(0,.72,.16)+R_@V(.36*math.cos(a),.36*math.sin(a),0),(.34,.09,.03),(.86,.88,.92),.0,R=R_@rot((0,0,1),a)) for a in (0,2.09,4.19)]
        d.merge(o,mat((x,.98+.03*math.sin(q*2+i),2.4),rot((0,1,0),.25-.25*i+(1-min(u,1))*2),max(u,.02)))
    e=lerp((-.6,1.9,8.2),(.2,2.0,7.4),t/D); return F.go(w,e,(0,1.7,2),46,[(d,True)],ds=6.)
SH=[(0,ext1),(W('This is Hagia')-.1,ext2),(G(0)-.05,bigclap),(W('It opened')-.1,eleven),(W('In a modern')-.1,modern),(W('I can say')-.1,words_up),(W("right now you're")-.1,lambda F,t,T,D:words_up(F,t,T,D,1)),(W('a TERRIBLE place')-.35,lambda F,t,T,D:words_up(F,t,T,D,0)),(W('But listen')-.1,sing1),(W('Fast notes')-.1,mud),(W('Slow notes')-.1,shelves),(G(1)-.05,melody),(W('A team at')-.1,drift),(W('But in 2010')-.1,museum),(W('They could only')-.1 if 'they' in s.key else W('pop a balloon')-2,guard),(G(2,'pop')+.75,popfill),(W('And a few years')-.1,bchoir),(W('To see how')-.1,pieces)]
REEL=Reel(4,SH,[(W('Hagia Sophia')+.1,W('Istanbul',end=True)+.8,'Hagia Sophia','Istanbul, Türkiye'),(W('in the year',end=True),W('in the year',end=True)+2.2,'537','the year it opened')],
  notes=[(G(0,'clap')+.1,G(0,'t1'),'our computer recreation of the church'),(G(1),G(1,'t1'),'our computer recreation'),(G(2,'pop')+.1,G(2,'t1'),'our computer recreation')])
