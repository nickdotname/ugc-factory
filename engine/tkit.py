"""Video 3 parts: the synth cabinet, keys, plates, the green line, rooms"""
from kit import *
import film as fm
from PIL import ImageFilter
GR=hexc('#8dff3f'); GRd=np.array(GR)*V(.30,.46,.30); CRM=(1.,.96,.86); WD=hexc('#b9713a'); WD2=hexc('#7a4326'); PAN=hexc('#cfd3d6'); INKP=(.13,.09,.14)
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
def ss(a,b_,x): x=np.clip((np.asarray(x,float)-a)/(b_-a),0,1); return x*x*(3-2*x)
def bloom(im,k=.75,r=.018,col=True):
    """soft light round the green line, only where the picture is bright green or cyan"""
    if k<=.01: return im
    a=im.astype('f4'); mk=np.clip((a[...,1]-np.minimum(a[...,0]*.55+a[...,2]*.45,255)-40)/90,0,1)*np.clip((a[...,1]-130)/70,0,1); s=(a*mk[...,None]).astype('u1'); H_,W_=im.shape[:2]; q=Image.fromarray(s).resize((W_//4,H_//4),Image.BILINEAR)
    b1=np.asarray(q.filter(ImageFilter.GaussianBlur(W_*r/4)).resize((W_,H_),Image.BICUBIC),'f4'); b2=np.asarray(q.filter(ImageFilter.GaussianBlur(W_*r*.28/4)).resize((W_,H_),Image.BICUBIC),'f4'); return np.clip(a+(b1*1.5+b2*.7)*k,0,255).astype('u1')
def line3(m,P,w=.045,col=GR): P,F,N=tube(P,w,8); m.add(P,F,N,col=col,emis=2)
def sag(a,b_,d=.3,n=18,out=.10):
    a,b_=np.asarray(a,float),np.asarray(b_,float); u=np.linspace(0,1,n)[:,None]; P=a*(1-u)+b_*u; P[:,1]-=d*4*(u*(1-u))[:,0]; P[:,2]+=out*(np.sin(np.pi*u)[:,0])**.6; return P
def plug(m,p,col,s=1.): cyl(m,p,np.asarray(p)+V(0,0,.07*s),.030*s,.024*s,col,10,layer=FLAT)
def knob(m,c,r,a,col=(.16,.12,.18)):
    c=np.asarray(c,float); lat(m,[(0,0),(r,0),(r*.96,r*.55),(r*.70,r*.66),(0,r*.66)],c,col,18,R=rot((1,0,0),np.pi/2),layer=FLAT); d=V(math.sin(a),math.cos(a),0); bx(m,c+d*r*.52+V(0,0,r*.68),(r*.16,r*.75,.012),CRM,.0,R=rot((0,0,1),-a),layer=FLAT)
_cab={}
def cabinet(kind='A',nx=6,ny=2,W=2.6,Hh=1.42,Dp=.55,cut=False):
    """body and panels of a synth, front face at z=0, bottom at y=0. returns (mesh, jacks)"""
    k=(kind,nx,ny,W,Hh,cut)
    if k in _cab: return _cab[k]
    m=Mesh(); r=np.random.default_rng({'A':3,'B':8,'C':5}[kind[0]]); wd,wd2={'A':(WD,WD2),'B':(hexc('#6a3f2a'),hexc('#4a2a20')),'C':(WD,WD2)}[kind[0]]; t=.09
    for sx in(-1,1): bx(m,(sx*(W/2+t/2),Hh/2,-Dp/2+.03),(t,Hh+2*t,Dp+.06),wd,.015,layer=6)
    for y in(-t/2,Hh+t/2): bx(m,(0,y,-Dp/2+.03),(W+.001,t,Dp+.06),wd,.012,layer=6)
    if not cut: bx(m,(0,Hh/2,-Dp),(W,Hh,.05),wd2,.0)
    J=[]; mw=W/nx; mh=Hh/ny; cols={'A':[PAN,(.86,.87,.86),PAN,(.78,.81,.84)],'B':[hexc('#e8e4d8'),hexc('#4f7fb8'),hexc('#e8e4d8'),hexc('#d9563a')],'C':[PAN]}[kind[0]]
    for j in range(ny):
        for i in range(nx):
            x=-W/2+mw*(i+.5); y=mh*(j+.5); c=cols[(i*3+j*2)%len(cols)] if kind[0]!='A' else (.17,.14,.20) if (i+j*2)%5==3 else cols[(i+j)%4]; dk=np.mean(c)<.45
            bx(m,(x,y,-.02),(mw-.022,mh-.022,.04),c,.004,layer=FLAT); [ico(m,(x+a*(mw/2-.035),y+b_*(mh/2-.035),.002),(.010,.010,.006),(.45,.43,.45),1,layer=FLAT) for a in(-1,1) for b_ in(-1,1)]
            ty=(i*2+j*3)%4; top=y+mh/2
            if ty==0: knob(m,(x,top-.17*mh/.7,.0),.085*mw/.42,r.uniform(-2,2)); [knob(m,(x+a*mw*.24,top-.38*mh/.7,.0),.048*mw/.42,r.uniform(-2,2),hexc('#c8432b') if a>0 else (.16,.12,.18)) for a in(-1,1)]
            elif ty==1: [knob(m,(x+a*mw*.23,top-(.14+.17*b_)*mh/.7,.0),.054*mw/.42,r.uniform(-2,2)) for a in(-1,1) for b_ in(0,1)]
            elif ty==2:
                for a in range(4): bx(m,(x+(a-1.5)*mw*.21,top-.24*mh/.7,.002),(.014,.30*mh/.7,.006),INKP,.0,layer=FLAT); bx(m,(x+(a-1.5)*mw*.21,top-(.13+.22*r.random())*mh/.7,.018),(.052,.040,.036),hexc('#ffc93c') if not dk else CRM,.006,layer=FLAT)
            else: bx(m,(x,top-.17*mh/.7,.006),(mw*.70,.20*mh/.7,.012),(1.,.97,.86),.004,layer=FLAT); a=r.uniform(-.7,.7); P,F,N=tube([V(x,top-.25*mh/.7,.018),V(x+.10*math.sin(a),top-.25*mh/.7+.14*math.cos(a),.018)],.005,5); m.add(P,F,N,col=hexc('#d8402f'),layer=FLAT); knob(m,(x,top-.40*mh/.7,.0),.050*mw/.42,r.uniform(-2,2))
            for a in range(3 if mw>.3 else 2):
                n=3 if mw>.3 else 2
                for b_ in range(2 if mh>.5 else 1): p=V(x+(a-(n-1)/2)*mw*.28,y-mh/2+(.09+.13*b_)*mh/.7,.004); ring(m,p,.026,.009,(0,0,1),(.95,.92,.80) if dk else (.40,.38,.42),14); ico(m,p,(.018,.018,.004),(.05,.04,.06),1,layer=FLAT); J.append(p)
    _cab[k]=(m,J); return _cab[k]
def cables(m,J,t=0.,n=7,seed=1,glow=1.,wild=0.,colr=('#e8562f','#ffc93c','#4a6fd0','#e8697d')):
    """patch cords. The green ones carry voltage"""
    r=np.random.default_rng(seed); ix=r.permutation(len(J))
    for k in range(n):
        a,b_=J[ix[2*k]],J[ix[2*k+1]]; g=k%2==0; c=np.array(GR)*(.30+.70*glow)*(1-.0) if g else np.array(hexc(colr[k%4])); P=sag(a+V(0,0,.05),b_+V(0,0,.05),.13+.22*r.random()+.02*math.sin(t*2+k)*(1+wild*3),20,.13+.07*r.random()); q,F,N=tube(P,.017 if g else .015,7); m.add(q,F,N,col=c,emis=2 if g else 0,layer=FLAT)
        for p in(a,b_): plug(m,p,(.9,.9,.86) if not g else c,.9)
def kbd(m,T,octv=3,press={},w=.082,L=.40,body=True,col=WD,dark=1.):
    """piano keys. T places the middle of the front edge; keys run back along -z. press: key number -> 0..1"""
    q=Mesh(); nw=7*octv+1; W=nw*w; 
    if body: bx(q,(0,-.045,-L/2-.02),(W+.16,.07,L+.14),col,.012,layer=6); [bx(q,(s*(W/2+.045),.022,-L/2-.02),(.07,.11,L+.14),col,.012,layer=6) for s in(-1,1)]; bx(q,(0,.035,-L-.045),(W+.02,.10,.09),col,.01,layer=6)
    wi=[0,2,4,5,7,9,11]
    for i in range(nw):
        k=12*(i//7)+wi[i%7]; d=press.get(k,0); x=-W/2+w*(i+.5); bx(q,(x,.012-.022*d,-L/2),(w*.91,.040,L-.01),np.array((1.,.98,.92))*dark if not d else np.array((.86,.95,.80))*dark,.006,R=rot((1,0,0),.05*d),layer=FLAT)
        if i%7 in(0,1,3,4,5) and i<nw-1: d=press.get(k+1,0); bx(q,(x+w/2,.048-.020*d,-L*.64),(w*.56,.050,L*.62),np.array((.12,.09,.13))*dark,.008,layer=FLAT)
    m.merge(q,T); return W
def plates(m,T,n=12,on={},w=.15,L=.34):
    """touch plates: flat brass, no black, no white"""
    q=Mesh(); W=n*w; bx(q,(0,-.04,-L/2),(W+.14,.08,L+.24),hexc('#6a3f2a'),.012,layer=6)
    for i in range(n): x=-W/2+w*(i+.5); g=on.get(i,0); bx(q,(x,.008,-L/2+.03),(w*.80,.016,L-.02),np.array(hexc('#e0a838'))*(1-g)+np.array(GR)*g,.004,layer=FLAT); knob(q,(0,0,0),.0001,0) if False else None; kq=Mesh(); knob(kq,(0,0,0),.030,i*.7-2); q.merge(kq,mat((x,.002,-L-.02),rot((1,0,0),-np.pi/2)))
    m.merge(q,T); return W
def speaker(m,c,s=1.,push=0.,R_=None):
    q=Mesh(); bx(q,(0,.42,-.20),(.70,.84,.44),WD,.015,layer=6); bx(q,(0,.42,.022),(.62,.76,.02),hexc('#3a2a34'),.0,layer=FLAT); lat(q,[(.0,.02+push),(.07,.03+push),(.10,.0+push*.8),(.22,.06+push*.2),(.255,.075),(.285,.06),(.285,0)],(0,.36,.03),(.62,.50,.42),32,R=rot((1,0,0),np.pi/2),layer=FLAT); ico(q,(0,.36,.055+push),(.075,.075,.045),(.20,.14,.18),2,layer=FLAT); lat(q,[(0,.02),(.06,.03),(.085,0)],(0,.70,.03),(.7,.6,.45),20,R=rot((1,0,0),np.pi/2),layer=FLAT); m.merge(q,mat(c,R_,s))
def foldwave(x,g): return 2/np.pi*np.arcsin(np.sin(np.pi/2*g*np.sin(x)))
# ---- rooms
def workshop(R,wall,wall2,floor_,view,trim='#fff0d2',peg='#c89a5a',lamp=(-1.55,2.75,1.0),desk='#8a4a30'):
    """a bench under a window. view: 'snow' or 'fog'"""
    w=World(R); m=Mesh(); r=np.random.default_rng(7)
    m.add([(-6,0,-1.6),(6,0,-1.6),(6,0,6),(-6,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-6,-3),(6,-3),(6,5),(-6,5)])*.35,col=floor_,layer=6)
    # back wall with a hole for the window, on the left
    x0,x1,y0,y1=-3.1,-1.55,1.55,2.95; z=-1.6
    for a,b_,c,d in((-6,x0,0,4.2),(x1,6,0,4.2),(x0,x1,0,y0),(x0,x1,y1,4.2)): bx(m,((a+b_)/2,(c+d)/2,z-.05),(b_-a,d-c,.1),hexc(wall),.0)
    bx(m,(0,.55,z+.02),(12,1.1,.06),hexc(wall2),.0); bx(m,(0,1.12,z+.05),(12,.07,.10),hexc(trim),.0); bx(m,(0,.08,z+.05),(12,.16,.10),hexc(trim),.0)
    for y in(y0,y1): bx(m,((x0+x1)/2,y,z+.03),(x1-x0+.18,.10,.16),hexc(trim),.01)
    for x in(x0,(x0+x1)/2,x1): bx(m,(x,(y0+y1)/2,z+.02),(.09 if x!=(x0+x1)/2 else .05,y1-y0,.12),hexc(trim),.0)
    bx(m,((x0+x1)/2,(y0+y1)/2,z+.0),(x1-x0,.05,.08),hexc(trim),.0)
    if view=='snow':
        P,F,U=grid(lambda u,v:(-14+20*u,-2+9*v,-12+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=(.16,.22,.46),emis=2); ico(m,(-6.6,4.8,-11.5),(.5,.5,.1),(1,.97,.85),3,emis=2); [ico(m,(r.uniform(-4.4,-1.6),r.uniform(1.3,3.2),r.uniform(-4,-2)),.018,(1,1,1),1,emis=2) for i in range(26)]; P,F,U=grid(lambda u,v:(-14+20*u,.9+.6*np.sin(u*9)+0*v,-11+8*v),14,2); m.add(P,F,col=(.80,.88,1.0),layer=FLAT); [pine(m,x,1.0,zz,2.2,i,(.20,.42,.44)) for i,(x,zz) in enumerate(((-5.4,-8),(-4.0,-9.2),(-6.8,-9),(-2.6,-8.4)))]
    else:
        P,F,U=grid(lambda u,v:(-14+20*u,-2+9*v,-12+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=(.62,.56,.66),emis=2)
        for x in(-7.0,-4.2): bx(m,(x,1.8,-10.5),(.35,6.2,.3),(.78,.42,.38),.0,emis=2); bx(m,(x+.8,1.8,-10.5),(.35,6.2,.3),(.78,.42,.38),.0,emis=2); [bx(m,(x+.4,y,-10.5),(.8,.25,.25),(.78,.42,.38),.0,emis=2) for y in(1.6,3.2,4.7)]
        P,F,U=grid(lambda u,v:(-14+20*u,-2+3.7*v,-9.6+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=(.74,.68,.74),emis=2)
    # pegboard with tools and coiled cable, shelf with boxes
    bx(m,(1.55,2.25,z+.03),(2.7,1.45,.05),hexc(peg),.0); [ico(m,(.35+.2*i,1.68+.19*j,z+.058),(.012,.012,.004),(.35,.22,.14),1,layer=FLAT) for i in range(13) for j in range(7)]
    for i,c in enumerate(('#d8402f','#ffc93c','#3f7fd0','#2f8f8a')): p=V(.65+.52*i,2.55,z+.10); [ring(m,p+V(0,-.02*k,.02*k),.17-.012*k,.016,(0,.15,1),hexc(c),26) for k in range(4)]; ico(m,p+V(0,.17,.03),(.03,.02,.05),(.3,.2,.2),1,layer=FLAT)
    for i in range(3): x=.62+.36*i; bx(m,(x,1.92,z+.08),(.05,.26,.04),hexc(('#d8402f','#2f8f8a','#ffc93c')[i]),.012,layer=FLAT); cyl(m,(x,1.80,z+.08),(x,1.62,z+.08),.012,.010,(.7,.72,.76),7,layer=FLAT)
    q=Mesh(); bx(q,(0,0,0),(.42,.30,.04),(.55,.58,.62),.0,layer=FLAT); bx(q,(-.26,-.10,.01),(.16,.14,.05),hexc('#8a4a30'),.01,layer=FLAT); m.merge(q,mat((2.25,1.88,z+.09),rot((0,0,1),-.35)))
    bx(m,(.2,3.35,z+.20),(5.4,.07,.36),hexc(desk),.0,layer=6)
    for i in range(13): x=-2.2+.38*i; h=r.uniform(.16,.34); bx(m,(x,3.39+h/2,z+.20),(.30,h,.26),hexc(('#e8c79a','#c85a4a','#4a8fb0','#e8d9b0','#5a9a6a','#7a6ac0')[int(r.integers(0,6))]),.01,layer=FLAT); bx(m,(x,3.39+h*.45,z+.335),(.16,.06,.01),CRM,.0,layer=FLAT)
    # the bench
    bx(m,(0,.86,0),(4.4,.10,1.5),hexc(desk),.015,layer=6); [bx(m,(x,.41,zz),(.13,.82,.13),np.array(hexc(desk))*.7,.01) for x in(-2.05,2.05) for zz in(-.6,.6)]; bx(m,(0,.28,-.55),(4.0,.10,.10),np.array(hexc(desk))*.7,.0)
    # hanging lamp
    L_=V(*lamp); cyl(m,L_+V(0,.25,0),L_+V(0,2.,0),.012,.012,(.2,.15,.2),6); lat(m,[(.26,0),(.24,.03),(.08,.20),(.05,.26),(0,.26)],L_,hexc('#2f8f6a'),26,layer=FLAT); ico(m,L_+V(0,.03,0),.085,(1.,.95,.72),2,emis=2)
    w.add(m,sunmask=False); w.light=dict(L=(-.30,.75,.75),center=(0,1.2,0),size=15); return w
def lit(w,**k): w.kw={**DAY,**k}; return w
@world
def world_shop1(R): return lit(workshop(R,'#2c6f78','#23565f',(.80,.58,.50),'snow'),ambLo=(.36,.34,.54),ambHi=(.54,.50,.62),sunC=(1.10,.98,.80),ds=4.6,vig=.25)
@world
def world_ny(R): return lit(workshop(R,'#b8503f','#8f3a32',(.78,.56,.48),'snow',desk='#9a5a34'),ambLo=(.30,.24,.46),ambHi=(.46,.38,.54),sunC=(1.10,.94,.74),ds=4.6,vig=.25)
@world
def world_sf(R): return lit(workshop(R,'#3f6fa0','#31557f',(.62,.52,.52),'fog',trim='#f4e6d0',peg='#8fb0a0',lamp=(1.75,2.75,1.0),desk='#6a4636'),ambLo=(.28,.30,.54),ambHi=(.44,.46,.66),sunC=(1.02,.96,.88),ds=4.6,vig=.25)
