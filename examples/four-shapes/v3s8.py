"""Scene 8: The computer that saw dogs"""
from v3 import *
from v3s6 import eqline
from PIL import ImageFilter
from scipy.ndimage import gaussian_filter,map_coordinates
s=S3(8); W=s.w
MOR=dict(fit='tee',col='#5a6a8a',col2='#2e3550',hair='short',haircol='#4a3426',skin='a')
@world
def world_apt(R):
    """a flat at night, one screen on"""
    w=World(R); m=Mesh(); m.add([(-5,0,-3),(5,0,-3),(5,0,5),(-5,0,5)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-5,-3),(5,-3),(5,5),(-5,5)])*.4,col=(.70,.54,.48),layer=6)
    wl=hexc('#4a5a86'); P,F,U=grid(lambda u,v:(-5+10*u,3.6*v,-2.9+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=wl); [m.add(*(lambda q:(q[0],q[1]))(grid(lambda u,v:(sx*4.2+0*u,3.6*v,-2.9+7*u),1,1)),n=np.tile([-sx*1.,0,0],(4,1)),uv=np.zeros((4,2)),col=np.array(wl)*.92) for sx in(-1,1)]; bx(m,(0,.12,-2.86),(8.4,.24,.06),(.95,.92,.88),.0)
    x=1.65; bx(m,(x,1.95,-2.90),(2.5,1.9,.06),(.07,.08,.20),.0,emis=2); r=np.random.default_rng(4)
    for i in range(9): h=r.uniform(.4,1.3); xx=x-1.1+.275*i; bx(m,(xx,1.0+h/2,-2.86),(.25,h,.03),np.array((.13,.14,.30))*r.uniform(.8,1.3),.0,emis=2); [bx(m,(xx-.06+.12*(k%2),1.1+.16*(k//2),-2.84),(.05,.07,.02),(1.,.86,.5),.0,emis=2) for k in range(int(h/.16)*2) if r.random()<.45]
    ico(m,(x+.85,2.62,-2.85),(.13,.13,.02),(1,.96,.82),2,emis=2); fr=(.96,.93,.88); [bx(m,a,b_,fr,.01) for a,b_ in(((x,.96,-2.80),(2.75,.10,.22)),((x,2.94,-2.84),(2.65,.10,.10)),((x-1.28,1.95,-2.84),(.10,2.0,.10)),((x+1.28,1.95,-2.84),(.10,2.0,.10)),((x,1.95,-2.85),(.06,1.9,.05)))]
    bx(m,(-.15,.74,-1.35),(2.7,.07,1.05),hexc('#a87048'),.01,layer=6); [bx(m,(-.15+a,.36,-1.35+b_),(.07,.72,.07),hexc('#6a4030'),.0) for a in(-1.25,1.25) for b_ in(-.45,.45)]
    # laptop, open toward him
    bx(m,(-.15,.79,-1.22),(.72,.03,.48),(.62,.64,.70),.01,layer=FLAT); w.scr=(V(-.15,1.045,-1.52),rot((1,0,0),-.20)); bx(m,w.scr[0]+V(0,0,-.03),(.74,.50,.025),(.55,.57,.64),.01,R=w.scr[1],layer=FLAT); CUPS=(.78,.78,-1.25); lat(m,[(0,0),(.04,0),(.045,.10),(.04,.10),(.036,.01),(0,.01)],CUPS,hexc('#d8603f'),18,layer=FLAT)
    bx(m,(-2.95,1.0,-2.65),(1.3,2.0,.42),hexc('#7a4a34'),.01); [bx(m,(-2.95,.45+.5*i,-2.45),(1.16,.40,.06),hexc('#3a2a34'),.0,layer=FLAT) for i in range(4)]; [bx(m,(-3.45+.10*i,.43+.5*j,-2.42),(.08,.30+.03*((i*3+j)%3),.10),hexc(['#d8603f','#2f8f8a','#ffc93c','#7a6ac0','#e0d0a8'][(i+j*2)%5]),.0,layer=FLAT) for i in range(10) for j in range(4) if (i*7+j*5)%6]
    lat(m,[(0,0),(.17,0),(.21,.30),(0,.30)],(-3.6,0,-1.1),hexc('#e0d0a8'),20); [m.add(*tube(curve([V(-3.6,.3,-1.1),V(-3.6+.2*math.cos(a),1.0,-1.1+.2*math.sin(a)),V(-3.6+.55*math.cos(a),1.25+.1*math.sin(a*3),-1.1+.5*math.sin(a))],8),np.linspace(.045,.008,len(curve([(0,0,0),(1,0,0),(2,0,0)],8))),6)[:2],col=hexc('#4a8a5a'),layer=FLAT) for a in np.linspace(0,6.28,10)[:-1]]
    bx(m,(-.15,.45,-.42),(.52,.08,.50),hexc('#3a3a4e'),.03,layer=FLAT); bx(m,(-.15,.92,-.17),(.50,.62,.07),hexc('#3a3a4e'),.03,layer=FLAT); cyl(m,(-.15,.0,-.42),(-.15,.42,-.42),.04,.04,(.3,.3,.36),8); lat(m,[(0,0),(.28,0),(.24,.05),(0,.06)],(-.15,0,-.42),(.25,.25,.32),20)
    w.add(m); w.kw={**DAY,'ambLo':(.20,.21,.40),'ambHi':(.33,.34,.56),'sunC':(.20,.22,.40),'ds':5.,'bgA':(.05,.05,.12),'bgB':(.05,.05,.12),'TR':3.8,'TP':(-.15,1.20,-1.20),'TC':(.75,.95,1.15),'vig':.4}; w.light=dict(L=(.35,.7,.55),center=(0,1,0),size=14); return w
def dogpic(F,k=99.,t=0.,square=True):
    """the cloud with everything in it that the computer has found so far, as a picture"""
    w=F.world('meadow'); m=Mesh(); dreams(m,w,t,k); im=F.go(w,(-.2,2.9,8.2),(1.6,3.5,-3),44,[(m,True)]); H_,W_=im.shape[:2]; c=im[:,(W_-H_)//2:(W_+H_)//2] if square else im; return np.array(Image.fromarray(c).resize((NT_,NT_)))
DG=None
def dreams(m,w,t,k):
    """dog faces, eyes and noses pop up one after another; k = how many are out (a number that can have a fraction)"""
    C=V(1.2,5.6,-6.); w.cl.M=mat(C); L=[(C+V(0,.35,1.15),1.75,(1,1,1),'#c8803f'),(w.tree,1.25,hexc('#5faa55'),'#3a7a3f'),(w.rock,.78,(.78,.76,.82),'#7a7488')]
    r=np.random.default_rng(12); hl=w.hl
    for i in range(34): x,z=r.uniform(-7,7.5),r.uniform(-8,1.2); L.append((V(x,hl(x,z)+.24,z),r.uniform(.22,.48),np.array(hexc('#7fc05a'))*r.uniform(.9,1.15),['#4a8a3a','#c8803f','#6a9a4a'][i%3]))
    for i,(x,y,s_) in enumerate(((-5.2,7.2,1.0),(6.6,8.0,1.1),(-1.8,8.6,.8),(-7.4,5.2,.8))): L.append((V(x,y,-9.),s_,(1,1,1),['#8a6a4a','#c8803f','#3a3034','#e0b070'][i]))
    for i,(p,s_,c,e) in enumerate(L):
        g=float(back(np.clip(k-i*(1. if i<3 else 0)-(3+.12*(i-3) if i>=3 else 0),0,1)))
        if g>.03: dogface(m,p,s_*(1+.03*math.sin(t*5+i)),g,t+i,c,ear=e)
def flat2015(F,t,T,D):
    w=F.world('apt'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t
    if not hasattr(F,'dp'): F.dp=dogpic(F); F.cp=dogpic(F,0.)
    k=ss(W('that look')-T0-.3,W('a hallucination')-T0,t); F.paint(MISC,(F.cp*(1-k)+F.dp*k).astype('u1')); c,R_=w.scr; q_=Mesh(); q_.add([(-.34,-.225,0),(.34,-.225,0),(.34,.225,0),(-.34,.225,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(0,.17),(1,.17),(1,.83),(0,.83)],col=(1.1,1.1,1.1),layer=MISC,emis=2); d.merge(q_,mat(c,R_))
    a=.02*math.sin(q*13)*(t<W('that look')-T0); S3_(m,(-.15,.0,-.42),math.pi,**MOR,wr=((-.13,.86+a,.50),(.13,.86-a,.50)),hd=(rd(.08*math.sin(q*.8)),rd(.10-.10*float(k)))); e=lerp((1.6,1.75,2.6),(.35,1.42,.75),ss(.2,D,t)); return F.go(w,e,lerp((.0,1.25,-1.4),(-.12,1.12,-1.5),ss(.2,D,t)),46,[(m,True),(d,False)],ds=lerp(5.,2.8,ss(.2,D,t)).item())
LX=(-1.75,-.75,.25,1.25); LN_=(6,5,4,3)
def network(F,t,T,D):
    """a photo goes in, a word comes out. Then the whole thing is run the other way"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; tr=W('takes a')-T0; rv=W('AROUND')-T0-.35; u=ss(rv,rv+.6,t)
    if not hasattr(F,'cp'): F.dp=dogpic(F); F.cp=dogpic(F,0.)
    pic=F.cp if t<rv+1.0 else None; k=ss(rv+.9,rv+1.6,t); F.paint(MISC,(F.cp*(1-k)+dogpic1(F)*k).astype('u1') if k>0 else F.cp); Y=2.35; c=V(-3.95,Y,0); bx(m,c+V(0,0,-.06),(2.35,2.35,.10),(1,.97,.9),.02,layer=FLAT); h=1.05; d.add([(-h,-h,0),(h,-h,0),(h,h,0),(-h,h,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(0,0),(1,0),(1,1),(0,1)],col=(1,1,1),layer=MISC,emis=2,T=mat(c))
    N=[[V(x,Y+(i-(n-1)/2)*.62,.0) for i in range(n)] for x,n in zip(LX,LN_)]; on=ss(.2,1.2,t); ph=(t*.85)%1
    for a,b_ in zip(N[:-1],N[1:]): [m.add(*tube([p,q_],.012,4)[:2],col=(.55,.46,.70),emis=2) for p in a for q_ in b_]
    for li,L in enumerate(N):
        v=(li/4-ph)%1 if u<.5 else ((3-li)/4-ph)%1; g=max(0,1-v*2.2) if (t>.9) else 0
        for i,p in enumerate(L): col=(np.array(Yl) if u<.5 else PK); ico(m,p,.185,np.array((.86,.82,.92))*(1-g)+col*g,2,layer=FLAT,emis=1 if g>.4 else 0)
    wd=V(3.35,Y,0); bx(m,wd+V(0,0,-.05),(2.1,1.0,.10),hexc('#3a2a4a'),.04,layer=FLAT); lab_='cloud' if t<rv+.3 else 'dog?'; flat_txt(m,lab_,wd+V(0,0,.02),.46,Yl if t<rv+.3 else PEA,pop(t,1.4) if t<rv+.3 else pop(t,rv+.3))
    # arrows
    def arrow(x0,x1,y,col): sg=np.sign(x1-x0); P,F_,N_=tube([(x0,y,.15),(x1-sg*.25,y,.15)],.05,7); m.add(P,F_,N_,col=col,emis=2); P,F_,N_=tube([(x1-sg*.30,y,.15),(x1,y,.15)],[.16,.004],12); m.add(P,F_,N_,col=col,emis=2)
    if u<.02 and t>.5: v=ss(.5,1.1,t); arrow(-2.6,-2.6+5.*v,.55,Yl) if v>.12 else None
    if u>0: v=ss(rv+.1,rv+.7,t); arrow(2.4,2.4-5.*v,.55,PK) if v>.12 else None
    e=lerp((-.4,2.2,8.6),(.1,2.2,8.0),t/D); return F.go(w,e,(-.2,2.1,0),44,[(m,True),(d,False)],ds=8.)
def dogpic1(F):
    if not hasattr(F,'dp1'): F.dp1=dogpic(F,1.2)
    return F.dp1
def looper(F,t,T,D):
    """the same picture goes round and round, and picks up a little more each time"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; c=V(0,2.75,0); lp=np.clip((t-.6)/ (D-.6),0,1)*3; i=int(min(lp,2.999)); f=lp-i
    if not hasattr(F,'lps'): F.lps=[dogpic2(F,k) for k in(0,.33,.66,1.)]
    k=ss(.62,.95,f); F.paint(MISC,(F.lps[i]*(1-k)+F.lps[i+1]*k).astype('u1')); h=1.15; R_=rot((0,0,1),.03*math.sin(t*2)); s_=1+.05*math.sin(np.pi*np.clip((f-.6)/.4,0,1)); bx(m,c+V(0,0,-.06),(2*h*1.12*s_,2*h*1.12*s_,.10),(1,.97,.9),.02,R=R_,layer=FLAT); d.add([(-h,-h,0),(h,-h,0),(h,h,0),(-h,h,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(0,0),(1,0),(1,1),(0,1)],col=(1,1,1),layer=MISC,emis=2,T=mat(c,R_,s_))
    # the loop, with an eye that looks each time it passes the top
    r=2.05; a=np.linspace(-2.6,2.6,60); [ (m.add(*tube(np.c_[c[0]+r*1.25*np.sin(a[j:j+7]),c[1]+r*np.cos(a[j:j+7])*.98,0*a[j:j+7]-.1],.045,7)[:2],col=PK,emis=2)) for j in range(0,54,9)]; b_=2.6; p=V(c[0]+r*1.25*math.sin(b_),c[1]+r*.98*math.cos(b_),-.1); g=norm(V(1.25*math.cos(b_),-.98*math.sin(b_),0)); P,F_,N=tube([p-g*.05,p+g*.45],[.17,.004],12); m.add(P,F_,N,col=PK,emis=2)
    x=-2.6+5.2*f; pe=V(c[0]+r*1.25*math.sin(x),c[1]+r*.98*math.cos(x),.1); ico(m,pe,(.30,.20,.12),(1,.99,.95),3,layer=FLAT); ico(m,pe+V(-.06*math.sin(x),-.05*math.cos(x),.09),.11,hexc('#4a8fb0'),2,layer=FLAT); ico(m,pe+V(-.07*math.sin(x),-.055*math.cos(x),.17),.055,(.08,.05,.08),2,layer=FLAT)
    im=F.go(w,lerp((.2,2.45,8.0),(0,2.4,7.5),t/D),(0,2.35,0),44,[(m,True),(d,False)],ds=7.); g=ss(W('it makes')-T0-.1,W('it makes')-T0+.3,t); return eqline(im,[('picture',(255,214,61)),(' = ',(255,250,240)),('picture',(255,214,61)),(' + ',(255,250,240)),('a little more of what you see',(255,154,194))],float(g),sz=56) if g>.02 else im
def dogpic2(F,k):
    """only the cloud, closer; k: how far the dog in it has come"""
    w=F.world('meadow'); m=Mesh(); C=V(1.2,5.6,-6.); w.cl.M=mat(C); (dogpart(m,C+V(0,.35,1.15),1.75,k,1.) if k>0 else None); im=F.go(w,(1.0,5.1,3.4),(1.2,5.75,-5),40,[(m,True)]); H_,W_=im.shape[:2]; return np.array(Image.fromarray(im[:,(W_-H_)//2:(W_+H_)//2]).resize((NT_,NT_)))
def dogpart(m,c,s_,k,t):
    """a dog that comes in pieces: nose, then eyes, then ears and tongue"""
    q=Mesh(); a=float(back(np.clip(k/.28,0,1))); b_=float(back(np.clip((k-.36)/.26,0,1))); e=float(back(np.clip((k-.70)/.28,0,1)))
    if a>.03: ico(q,(0,-.02,.69-.25*(1-b_)),(.125*a,.092*a,.075*a),(.12,.08,.10),3,layer=FLAT,gloss=1.2); ico(q,(0,-.12,.44),(.36*a,.25*a,.24*a),(1,1,1),3,layer=FLAT)
    if b_>.03: [ (ico(q,(sx*.27,.24,.40),(.115*b_,.135*b_,.07),(1,1,1),3,layer=FLAT),ico(q,(sx*.25,.22,.47),(.060*b_,.075*b_,.03),(.10,.06,.08),2,layer=FLAT),ico(q,(sx*.23,.26,.50),.018*b_,(1,1,1),1,emis=2)) for sx in(-1,1)]
    m.merge(q,mat(c,None,s_)) if q.n else None
    if e>.03:
        m2=Mesh(); dogface(m2,c,s_,1.,t); q2=Mesh()
        for sx in(-1,1): fl_=.10*math.sin(t*9+sx); P,F=loft(curve([V(sx*.42,.55,0),V(sx*(.42+.32*e),.62,.05),V(sx*(.42+(.50+fl_*.3)*e),.55-.35*e,.10),V(sx*(.42+(.44+fl_)*e),.55-.77*e,.12)],14),np.interp(np.linspace(0,1,len(curve([V(0,0,0),V(1,0,0),V(2,0,0),V(3,0,0)],14))),[0,.15,.4,.8,1],[.03,.13,.22,.26,.08])*max(e,.3),.07,(1,.3*sx,0),14); q2.add(P,F,col=hexc('#c8803f'),layer=FLAT)
        P,F,N=tube(curve([(-.20,-.20,.62),(-.08,-.27,.67),(0,-.20,.69),(.08,-.27,.67),(.20,-.20,.62)],18),.016,6); q2.add(P,F,N,col=(.12,.08,.10),layer=FLAT); ico(q2,(.02,-.36-.02*math.sin(t*14),.60),(.085*e,.13*e,.035),hexc('#f07a6a'),2,layer=FLAT); m.merge(q2,mat(c,None,s_))
def becomes(F,t,T,D):
    """a cloud that looks a tiny bit like a dog"""
    w=F.world('meadow'); q=two(t); m=Mesh(); T0=T-t; C=V(1.2+.05*t,5.6+.07*math.sin(t*1.5),-6.); w.cl.M=mat(C); K=[W('TINY')-T0-.05,W('like a dog')-T0,W('INTO')-T0]; k=.30*ss(K[0],K[0]+.3,t)+.34*ss(K[1],K[1]+.35,t)+.36*ss(K[2],K[2]+.35,t); dogpart(m,C+V(0,.35,1.15),1.75,float(k),t) if k>.02 else None
    e=lerp((.2,3.6,4.6),(.9,4.6,2.6),ss(0,K[2]+.3,t)); return F.go(w,e,lerp((1.0,5.0,-5),(1.2,5.65,-5),ss(0,K[2],t)),44,[(m,True)])
def everydog(F,t,T,D):
    """DeepDream: dogs in everything"""
    w=F.world('meadow'); m=Mesh(); T0=T-t; k=1.+max(0,t-.15)*3.0 if t<.9 else 3.25+(t-.9)*3.; dreams(m,w,t,k); e=lerp((-1.8,2.3,8.2),(-.8,2.9,9.6),t/D); return F.go(w,e,lerp((.6,3.0,-3),(.9,3.0,-3),t/D),48,[(m,True)])
BR8=[('#c8803f','#fff4e0','#8a4a24'),('#3a3034','#3a3034','#241c20'),('#e8d8b8','#e8d8b8','#c8a878'),('#f4f0e8','#f4f0e8','#3a3034'),('#a86a3a','#e8c898','#6a3a1c'),('#8a8a96','#c8c8d0','#5a5a68'),('#d8a860','#f0d8a8','#a87838'),('#6a4a34','#8a6a4a','#3a2618')]
def breeds(F,t,T,D):
    """what it studied: a wall of dog photos"""
    w=F.world('ochre'); q=two(t); m=Mesh(); d=Mesh(); bg=['#7fc0d8','#e8a0a8','#a8d08a','#f0d080','#b8a8e0','#f0b088']; n=0
    for j in range(5):
        for i in range(11):
            t0=.02*((i*7+j*5)%23); g=pop(t,t0,.3); n+=1
            if g<.03: continue
            x=(i-5)*1.42; y=.85+1.18*j; c=V(x,y,-3.7+.0); k=(i*3+j*5)%8; f,mu,ea=[hexc(z) for z in BR8[k]]; q_=Mesh(); bx(q_,(0,0,0),(1.18,1.0,.06),(1,.98,.92),.01,layer=FLAT); bx(q_,(0,.04,.03),(1.02,.80,.03),hexc(bg[(i*5+j*2)%6]),.0,layer=FLAT); sc=.36; h=Mesh(); ico(h,(0,.10,.05),(.62*(1+.10*((k*3)%3-1)),.66,.30),f,3,layer=FLAT); ico(h,(0,-.18,.32),(.33,.27*(1+.25*(k%2)),.22),mu,3,layer=FLAT); ico(h,(0,-.06,.54),(.12,.09,.06),(.12,.08,.1),2,layer=FLAT); [ico(h,(sx*.24,.20,.32),(.085,.10,.05),(1,1,1) if k!=1 else (1,.9,.6),2,layer=FLAT) for sx in(-1,1)]; [ico(h,(sx*.235,.19,.365),(.05,.062,.02),(.1,.06,.08),2,layer=FLAT) for sx in(-1,1)]
            for sx in(-1,1):
                if k%3==1: P,F_=loft([V(sx*.36,.52,.05),V(sx*.46,.85,.04),V(sx*.50,1.10,.03)],[.20,.14,.01],.05,(1,0,0),8)
                else: P,F_=loft(curve([V(sx*.45,.50,.05),V(sx*.74,.46,.10),V(sx*.80,.05,.12),V(sx*.74,-.25,.12)],10),np.interp(np.linspace(0,1,len(curve([V(0,0,0),V(1,0,0),V(2,0,0),V(3,0,0)],10))),[0,.3,.8,1],[.08,.20,.20,.05]),.05,(1,.3*sx,0),10)
                h.add(P,F_,col=ea,layer=FLAT)
            if (i+j)%3==0: ico(h,(.0,-.40,.42),(.08,.12,.03),hexc('#f07a6a'),1,layer=FLAT)
            q_.merge(h,mat((0,-.02,.10),rot((0,0,1),.12*math.sin(i*2.1+j)),sc)); m.merge(q_,mat(c,rot((0,0,1),.04*math.sin(i*3+j*7)),g))
    P3(m,(-.6,0,-1.4),math.pi,1.0,**MOR,wr=((-.28,.88,.10),(.28,.88,.10)),hd=(rd(.5*math.sin(q*1.1)),-.2)); e=lerp((1.8,2.4,3.2),(.3,2.7,5.6),eo(t/D)); return F.go(w,e,lerp((.9,2.6,-3.6),(.1,2.75,-3.6),eo(t/D)),50,[(m,True),(d,False)],ds=7.)
# ------------------------------------------------ the ones after that
def castle():
    N=512; im=Image.new('RGB',(N,N)); d=ImageDraw.Draw(im); [d.line([(0,y),(N,y)],fill=(int(250-60*y/N),int(190-40*y/N),int(170+40*y/N))) for y in range(N)]; d.ellipse((330,60,410,140),fill=(255,240,200)); d.polygon([(0,360),(120,250),(210,330),(330,230),(512,350),(512,512),(0,512)],fill=(150,130,180)); d.polygon([(0,430),(160,380),(330,400),(512,370),(512,512),(0,512)],fill=(96,120,120)); o=(50,36,60)
    for x,w_,h in((190,150,150),): d.rectangle((x-10,400-h,x+w_,410),fill=(170,150,170),outline=o,width=4)
    for x,w_,h in((168,46,230),(310,48,250),(232,56,300)): d.rectangle((x,410-h,x+w_,410),fill=(190,170,186),outline=o,width=4); d.polygon([(x-8,410-h),(x+w_/2,410-h-70),(x+w_+8,410-h)],fill=(120,70,110),outline=o); [d.rectangle((x+w_/2-6,410-h+30+56*i,x+w_/2+6,410-h+54+56*i),fill=(255,220,130),outline=o,width=2) for i in range(int(h/70))]
    d.pieslice((236,340,290,470),180,360,fill=(70,46,60)); d.polygon([(240,410),(286,410),(330,512),(180,512)],fill=(200,184,170)); return np.array(im).astype(float)
def fogcastle(F):
    if not hasattr(F,'fc'):
        c=castle(); r=np.random.default_rng(3); n1,n2=[gaussian_filter(r.normal(size=(512,512)),26) for _ in(0,1)]; n1/=n1.std(); n2/=n2.std(); f=gaussian_filter(r.normal(size=(512,512)),40); f=(f-f.min())/(f.max()-f.min()); f2=gaussian_filter(r.normal(size=(512,512,3)),(9,9,0)); f2/=f2.std(); y,x=np.mgrid[0:512,0:512].astype(float); F.fc=[]
        for i in range(13):
            a=(1-i/12); yy,xx=y+n1*60*a**1.2+4*np.sin(x/9)*(.35+.65*a),x+n2*60*a**1.2+4*np.sin(y/11)*(.35+.65*a); z=np.stack([map_coordinates(gaussian_filter(c[...,k],1+26*a**1.6),(yy,xx),order=1,mode='nearest') for k in range(3)],-1); fog=np.array((214,206,226))*(.75+.25*f[...,None]); b_=np.clip(a**1.3*1.15,0,1); z=z*(1-b_)+fog*b_+f2*(10*a+5); F.fc.append(np.clip(z,0,255))
    return F.fc
def meltfaces(F):
    """nine small portraits, each one pulled out of shape in its own way"""
    if hasattr(F,'mf'): return F.mf
    r=np.random.default_rng(9); N=340; A=np.zeros((NT_,NT_,3),'u1')+245; bg=['#e8b0a0','#90b8d0','#c8d090','#d0a8d0','#f0d090','#a0c8b8','#e09080','#a8a8d8','#d8c0a0']; H9=[('short','a','#3a2620'),('long','c','#241818'),('bald','d','#c8c0b0'),('bun','b','#3a2620'),('afro','c','#241818'),('long','d','#c8803f'),('cap','a','#3a2620'),('short','b','#1a1214'),('long','a','#e0c080')]
    for i in range(9):
        w=voidw(F,bgA=hexc(bg[i]),bgB=hexc(bg[i]),ambLo=(.5,.46,.6),ambHi=(.74,.70,.78),sunC=(1.05,1.,.9),vig=0.,ds=3.); w.light=dict(L=(-.4,.5,.8),center=(0,0,0),size=3); m=Mesh(); P3(m,(0,-1.60,0),0,fit=['suit','tee','dress'][i%3] if i%3!=2 else 'tee',col=['#4a5a86','#d8603f','#2f8f8a','#7a5cc8'][i%4],hair=H9[i][0],skin=H9[i][1],haircol=H9[i][2],mouth=.3*(i%3),smile=.4,wide=.3,look=.3*(i%3-1),hd=(.12*(i%3-1),0)); im=F.go(w,(0,.06,.92),(0,0,0),30,[(m,True)]); H_,W_=im.shape[:2]; im=np.array(Image.fromarray(im[:,(W_-H_)//2:(W_+H_)//2]).resize((N,N))).astype(float); y,x=np.mgrid[0:N,0:N].astype(float); u,v=x/N-.5,y/N-.5
        n=gaussian_filter(r.normal(size=(N,N)),30); n/=n.std(); n2=gaussian_filter(r.normal(size=(N,N)),24); n2/=n2.std(); g=np.exp(-((u/.27)**2+((v+.02)/.30)**2)); sg=-1 if i%2 else 1; yy=y-g*N*(.10*np.clip(sg*u*4+.4,0,1.3)+.030*n); xx=x-g*N*(.05*sg*np.sin(v*9+i)+.035*n2); im=np.stack([map_coordinates(gaussian_filter(im[...,k],.8),(yy,xx),order=1,mode='nearest') for k in range(3)],-1); a,b_=divmod(i,3); A[2+a*341:2+a*341+N,2+b_*341:2+b_*341+N]=np.clip(im,0,255); A[a*341:a*341+4]=250; A[:,b_*341:b_*341+4]=250
    F.mf=A; return A
def frame_(m,d,c,w_,h_,layer=None,gold='#d8a840'):
    c=V(*c); bx(m,c+V(0,0,-.05),(w_+.34,h_+.34,.12),hexc(gold),.03,layer=FLAT); bx(m,c+V(0,0,.0),(w_+.14,h_+.14,.10),np.array(hexc(gold))*.72,.02,layer=FLAT); d.add([(-w_/2,-h_/2,0),(w_/2,-h_/2,0),(w_/2,h_/2,0),(-w_/2,h_/2,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(0,0),(1,0),(1,1),(0,1)],col=(1,1,1) if layer is not None else hexc('#8fb8b0'),layer=-2 if layer is None else layer,emis=2,T=mat(c+V(0,0,.07)))
def teadog(m,c,sc,t):
    """a teapot. Or a spaniel. It's very sure of itself"""
    q=Mesh(); br=np.array(hexc('#c88a52')); wh=np.array((1.,.96,.88)); lat(q,[(0,-.62),(.42,-.60),(.70,-.30),(.76,.0),(.62,.36),(.34,.52),(0,.54)],(0,0,0),wh,36,layer=FLAT,gloss=.6); r=np.random.default_rng(2)
    for i in range(26): a=r.uniform(-.2,2.2); h=r.uniform(-.45,.35); rr=np.interp(h,[-.6,-.3,0,.36,.52],[.42,.70,.76,.62,.34]); p=V(rr*math.cos(a),h,rr*math.sin(a)); ico(q,p,(.17,.12,.09),br*r.uniform(.85,1.1),2,angle=20,layer=FLAT)
    P,F,N=tube(curve([V(-.62,-.12,.10),V(-.98,.02,.16),V(-1.16,.28,.18),V(-1.40,.36,.18)],14),np.interp(np.linspace(0,1,len(curve([V(0,0,0),V(1,0,0),V(2,0,0),V(3,0,0)],14))),[0,.6,1],[.26,.17,.20]),12); q.add(P,F,N,col=wh,layer=FLAT); ico(q,(-1.52,.40,.18),(.10,.09,.12),(.14,.09,.11),2,layer=FLAT,gloss=1.); ico(q,(-1.18,.42,.30),(.05,.06,.04),(.1,.06,.08),2,layer=FLAT); ico(q,(-.35,.18,.62),(.05,.045,.03),(.1,.06,.08),2,layer=FLAT)
    P,F,N=tube(curve([V(.60,.30,0),V(1.05,.42,.02),V(1.16,-.02,.04),V(.86,-.34,.02),V(.66,-.30,0)],22),.075,9); q.add(P,F,N,col=br,layer=FLAT); 
    for i in range(9): a=i/8; p=curve([V(.60,.30,0),V(1.05,.42,.02),V(1.16,-.02,.04),V(.86,-.34,.02),V(.66,-.30,0)],22); k=p[int(a*(len(p)-1))]; ico(q,k+V(.05,-.05,.05),(.09,.13,.06),br*r.uniform(.85,1.1),1,angle=20,layer=FLAT)
    lat(q,[(0,.50),(.30,.50),(.26,.62),(.08,.68),(.07,.74),(.10,.80),(0,.84)],(0,0,0),wh,26,layer=FLAT)
    for sx in(-1,1): P,F=loft(curve([V(-.30+.12*sx,.52,.30*sx),V(-.45+.1*sx,.40,.62*sx),V(-.42,-.05,.80*sx),V(-.38,-.32,.76*sx)],12),np.interp(np.linspace(0,1,len(curve([V(0,0,0),V(1,0,0),V(2,0,0),V(3,0,0)],12))),[0,.3,.8,1],[.08,.20,.24,.06]),.06,(1,0,0),12); q.add(P,F,col=br*.8,layer=FLAT)
    [ico(q,(x,-.66,z),(.15,.09,.17),br*.95,2,layer=FLAT) for x in(-.34,.34) for z in(-.28,.28)]; m.merge(q,mat(c,rot((0,1,0),.25+.12*math.sin(t*.8)),sc))
def gallery(F,t,T,D):
    """three frames on a wall"""
    w=F.world('fern'); q=two(t); m=Mesh(); d=Mesh(); f=fogcastle(F); F.paint(MISC,f[8].astype('u1')); F.paint(MISC2,meltfaces(F)); X=(-3.6,0,3.6); z=-3.8; [frame_(m,d,(x,2.75,z),2.3,2.3,l) for x,l in zip(X,(None,MISC,MISC2))]; teadog(m,V(X[0],2.70,z+.55),.62,t)
    for i,(x,y) in enumerate(zip(X,('2018','2021','2022'))): bx(m,(x,1.02,z),(1.1,.42,.05),(1,.96,.86),.01,layer=FLAT); flat_txt(m,y,(x,1.02,z+.04),.28,(.2,.1,.15))
    P3(m,(-1.5,0,-1.2),math.pi+.2,**{**ST_,'col':'#d8603f'},hd=(rd(.4*math.sin(q*1.0)),-.1)); P3(m,(1.7,0,-1.0),math.pi-.15,.72,**KID,hd=(rd(-.3*math.sin(q*1.2)),-.25)); e=lerp((-.8,2.2,5.0),(.2,2.2,4.3),t/D); return F.go(w,e,(0,2.15,-3.5),52,[(m,True),(d,False)],ds=7.)
ST_=dict(fit='tee',col='#d8603f',col2='#3a4a78',hair='long',haircol='#241818',skin='c')
def gan(F,t,T,D):
    """looks real until you try to say what it is"""
    w=F.world('fern'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; frame_(m,d,(0,2.55,-3.6),4.6,3.0); lat(m,[(0,0),(1.5,0),(1.5,.08),(0,.08)],(0,1.13,-2.75),hexc('#f0e0c0'),40,layer=FLAT); teadog(m,V(.15,2.12,-2.65),1.22,t); k=W('try to')-T0; [txt(d,s_,p,.42,Yl,pop(t,k+.30*i)) for i,(s_,p) in enumerate((('teapot?',(-1.75,3.65,-2.3)),('dog?',(1.95,3.55,-2.3)),('…both?',(1.95,1.50,-1.8))))]; e=lerp((.7,2.5,2.5),(.05,2.45,1.7),t/D); return F.go(w,e,lerp((.1,2.4,-3),(0,2.45,-3),t/D),48,[(m,True),(d,False)],ds=5.)
def typed(F,t,T,D):
    """a sentence is typed; the picture gets nudged toward it, over and over"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; f=fogcastle(F); a=W('nudged')-T0-.3; b_=W('matched')-T0; k=np.clip((t-a)/(b_-a),0,1)*12; k=max(0,k); i=int(k); u=k-i; st_=ss(.45,1.,u); im=f[i]*(1-st_)+f[min(i+1,12)]*st_; F.paint(MISC,im.astype('u1')); jx=.03*math.sin(np.pi*np.clip((u-.45)/.4,0,1))*(0<k<12); frame_(m,d,(jx,3.05,-2.6),3.35,3.35,MISC)
    S_='a castle in the fog'; n=int(np.clip((t-(W('type a')-T0-.2))/1.2,0,1)*len(S_)); bx(m,(0,.62,-1.6),(4.6,.80,.10),(1,.98,.94),.06,layer=FLAT); bx(m,(0,.62,-1.63),(4.75,.95,.10),hexc('#3a2a4a'),.06,layer=FLAT); 
    if n: ms,wd=text3d(S_,.36,.01); flat_left(m,S_[:n],(-wd/2,.62,-1.54),.36,(.2,.1,.18)); 
    if int(t*2.4)%2==0 and t<a: ms,wd=text3d(S_,.36,.01); w2=text3d(S_[:n],.36,.01)[1] if n else 0; bx(m,(-wd/2+w2+.06,.62,-1.54),(.03,.42,.01),(.2,.1,.18),.0,emis=2)
    if k>0: flat_txt(d,f'nudge {int(k/12*400)}',(2.75,1.75,-2.2),.24,Yl)
    e=lerp((-.5,2.35,4.2),(.15,2.4,3.7),t/D); return F.go(w,e,(0,2.45,-2.4),50,[(m,True),(d,False)],ds=5.)
def flat_left(m,s,p,z,col):
    ms,w_=text3d(s,z,.01); o=newid()
    for t in ms: n=t.face_normals[:,2]>.5; f=trimesh.Trimesh(t.vertices,t.faces[n],process=True); f.apply_translation((0,-z*.35,-.01)); m.tm(f,col=col,oid=o,emis=2,T=mat(p))
def melted(F,t,T,D):
    """nine little portraits, and nobody's face is quite where it should be"""
    w=F.world('ochre'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; F.paint(MISC,meltfaces(F)); sw=.05*math.sin(q*2); bx(m,(0,2.45,-1.05),(4.35,4.45,.14),hexc('#2a2430'),.12,layer=FLAT); d.add([(-2.0,-2.0,0),(2.0,-2.0,0),(2.0,2.0,0),(-2.0,2.0,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(0,0),(1,0),(1,1),(0,1)],col=(1,1,1),layer=MISC,emis=2,T=mat((0,2.45,-.96)))
    for i in range(7):
        a=(t*.55+i*.37)%1; x=(-3.2 if i%2 else 3.2)+.4*math.sin(i*2+t*2); y=.4+4.6*a; g=.26*math.sin(np.pi*a); P=[]; 
        if g>.03: h=Mesh(); [ico(h,(sx*.42,.25,0),(.52,.50,.18),hexc('#ff5a6a'),2,layer=FLAT) for sx in(-1,1)]; P_,F_,U=lathe([(.86,.10),(.55,-.35),(0,-.95)],4); h.add(P_*V(1,1,.2),F_,col=hexc('#ff5a6a'),layer=FLAT); m.merge(h,mat((x,y,-.6),rot((0,0,1),.2*math.sin(t*3+i)),g))
    e=lerp((.0,2.55,2.0),(.0,2.45,5.0),eo(t/(D*.85))); return F.go(w,e,lerp((.0,2.75,-1),(0,2.4,-1),eo(t/(D*.85))),50,[(m,True),(d,False)],ds=5.)
SH=[(0,flat2015),(W('A Google')-.15,network),(W('Whatever it sees')-.15,looper),(W('So a cloud')-.15,becomes),(W('It got called')-.15,everydog),(W('it studied')-.25,breeds),(W('The image makers')-.2,gallery),(W('Around two')-.15,gan),(W('By twenty')-.15,typed),(W('And in twenty')-.15,melted)]
REEL=R3(8,SH,[(W('two thousand fifteen')-.1,W('making pictures')+.2,'2015','a new kind of picture'),(W('Alexander')-.1,W('been trained')+.2,'Alexander Mordvintsev','a Google engineer'),(W('called')-.0,W('it studied')-.4,'DeepDream','2015'),(W('two thousand eighteen')-.1,W('look real')+.3,'2018','pictures from scratch'),(W('twenty twenty-one')-.1,W('type a')-.05,'2021','words into pictures'),(W('twenty twenty-two')-.1,W('sharing')+.6,'2022','everybody had a go')])
