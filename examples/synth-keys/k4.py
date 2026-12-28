"""Scene 4: keys or plates"""
from kk import *
import k2
s=S4(4); W=s.w; d_=s.d
MOOG=dict(k1.MA); BUC=dict(k1.MB); DEU=dict(fit='suit',col='#7a4a34',col2='#3a2a34',shirt='#f4e6d0',tie='#2f8f8a',hair='short',haircol='#231a1a',skin='d',shoe='#241820'); USS=dict(fit='suit',col='#4a4f6a',col2='#2f3350',shirt='#f4e6d0',tie='#b8332a',hair='bald',haircol='#8a8078',skin='a',shoe='#241820')
WOOD_='#8a4a30'
def tip(p,fd,sc,k=.150): return V(*p)-norm(V(*fd))*k*sc
def loosehand(F,t,T,D):
    """the end of the wire, held up. What goes here?"""
    w=F.world('ny'); m=Mesh(); d=Mesh(); q=two(t); c,J=cabinet('A'); g=Mesh(); cables(g,J,t,7,1,.8); c.merge(g); m.merge(c,mat((-.45,.99,-.05),np.eye(3),.72)); e_=V(.62,1.62+.03*math.sin(t*2.2),.72); P=curve([(-.10,1.40,.32),(.10,1.16,.62),(.42,1.12,.74),(.60,1.36,.74),e_],16); gwire(d,P,.022,1.); jack(m,e_+V(0,.05,0),(0,1,0),.42); p=V(1.12,0,1.25); yw=math.pi+.55; P3(m,p,yw,1.,**MOOG,chest=(0,1.27,.05),headp=(0,1.59,.09),hd=(rd(.12*math.sin(q*1.4)),.02),wr=(loc(p,yw,e_+V(.03,-.10,.06)),(.27,.90,.12)))
    k=pop(T,W('what')-.1); txt(d,'?',e_+V(-.06,.42,.25),.50,Yl,k); e=ss(0,D,t); return bloom(F.go(w,lerp((.9,1.75,4.2),(.45,1.75,3.4),e),lerp((.25,1.45,.1),(.35,1.50,.2),e),42,[(m,True),(d,False)]),.4)
@world
def world_columbia(R):
    w=workshop(R,'#4a4f8a','#3d4276',(.58,.50,.56),'fog',trim='#e8dcc0',peg='#8f93c0',lamp=(-2.6,2.75,1.0),desk='#5d3a34'); return lit(w,ambLo=(.32,.30,.52),ambHi=(.50,.48,.64),sunC=(1.08,1.0,.86),ds=4.6,vig=.25)
def skip(F,t,T,D):
    """the man with the big studio. No keyboard"""
    w=F.world('columbia'); m=Mesh(); d=Mesh(); q=two(t); [k2.deck(m,(x,.91,-.22),t*(1-.2*i),.62,0.) for i,x in enumerate((-1.55,-.35))]; sk=W('SKIP')-.05; u=float(ss(sk-.05,sk+.35,two(T))); kbd(m,mat((.95,1.02,.52),rot((0,1,0),-.12),1.),2)
    sh=.22*math.sin(q*7.5)*float(ss(W('tells')-.1,W('tells')+.1,T)); P3(m,(.05,0,1.35),math.pi-1.0,1.,**USS,hd=(rd(sh+.1),rd(.05)),wr=((-.02,1.12,.30),(.02,1.20,.27)),hands=(((.9,.2,.3),(0,-.2,1)),((-.9,.2,.3),(0,-.2,1))),curl=.3)
    if T>sk: k=pop(T,sk); [bx(d,(.95,1.42,.62),(1.15*k,.13,.05),RD,.01,R=rot((0,0,1),sx*.55),emis=2) for sx in(-1,1)]
    e=ss(0,D,t); return bloom(F.go(w,lerp((-.8,1.95,4.9),(.25,1.85,4.0),e),lerp((-.1,1.4,.1),(.35,1.35,.2),e),42,[(m,True),(d,False)]),.3)
def puton(F,t,T,D):
    """the friend shoves the keys right up to the machine"""
    w=F.world('ny'); m=Mesh(); d=Mesh(); q=two(t); on=W('ON')-(T-t); u=float(ss(on-.45,on+.05,q)); c,J=cabinet('A'); g=Mesh(); cables(g,J,t,7,1,.8); c.merge(g); m.merge(c,mat((.35,.99,-.12),np.eye(3),.72)); x=lerp(-1.25,.10,u); z=.62; kbd(m,mat((x,1.02,z),None,.78),3); p=V(x-.72-.12*(1-u),0,.98); yw=math.pi/2+.35; P3(m,p,yw,1.,**DEU,chest=(0,1.25,.10+.08*(u>0)*(u<1)),headp=(0,1.56,.19),hd=(rd(.1*math.sin(q*3)),.12),wr=(loc(p,yw,(x-.62,1.06,.40)),loc(p,yw,(x-.60,1.06,.62))),feet=((-.12,0,-.28),(.12,0,.16)))
    P3(m,(1.55,0,1.15),math.pi+.8,1.,**MOOG,hd=(rd(.1*math.sin(q)),.15)); k=pop(T,on+(T-t)-.02)
    if T>on+(T-t): dust_=Mesh(); k1.poof(d,V(.95,1.05,.55),(T-W('ON'))/.45,.35,12)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-.5,1.9,4.4),(.1,1.85,3.9),e),lerp((-.1,1.35,.1),(.15,1.35,.2),e),42,[(m,True),(d,False)]),.3)
def strangest(F,t,T,D):
    """an ordinary piano, and what came out of it"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); r=np.random.default_rng(11); a=W('writing')-.1; st=W('STRANGEST')-.1; pr={}
    N=[(a-.35+.30*i+(.12 if i%3==1 else 0),int(k)) for i,k in enumerate(r.permutation(12))]; hit={k:1. for tt,k in N if tt<T<tt+.22}; upright(m,(0,0,-.3),0.,1.75,press={k+6:v for k,v in hit.items()}); bx(m,(0,.62,2.15),(.9,.10,.5),RD,.03,layer=FLAT); [cyl(m,(sx*.38,.6,2.15+sz*.18),(sx*.38,0,2.15+sz*.18),.035,.035,INKP,7,layer=FLAT) for sx in(-1,1) for sz in(-1,1)]
    for i,(tt,k) in enumerate(N):
        u=T-tt; 
        if u<0: continue
        x0=(-1.0+.18*k); p=V(x0*(1+.9*eo(min(1,u/2.2))),2.55+1.35*eo(min(1,u/1.4))+.10*math.sin(t*2+i)+.45*((i*5)%4-1.5)*eo(min(1,u/1.4)),.2-.1*i%.5); kd=i%4; k_=back(u/.25); R_=rot((.3,1,.2),t*1.1+i)
        if kd==0: bx(d,p,(.42*k_,)*3,CY,.0,R=R_,emis=1)
        elif kd==1: ico(d,p,.27*k_,CY,1,emis=1)
        elif kd==2: lat(d,[(0,-.30*k_),(.28*k_,-.25*k_),(0,.34*k_)],p,CY,4,R=R_,emis=1)
        else: Pt,F_,Nn=tube(curve([p+V(.40*k_*(j/8-.5)*2,.20*k_*(1 if j%2 else -1),0) for j in range(9)],2),.035,5); d.add(Pt,F_,Nn,col=CY,emis=1)
    e=ss(0,D,t); return F.go(w,lerp((-1.3,1.7,5.7),(1.0,2.2,6.5),e),lerp((0,1.6,0),(0,2.15,0),e),42,[(m,True),(d,False)])
@world
def world_organ(R):
    w=stage(R,'#2f5f74','#376b82',(.60,.52,.50)); m=Mesh(); wd=hexc('#9a5a34')
    bx(m,(-1.35,1.35,-.9),(2.9,.12,1.5),wd,.01,layer=6); bx(m,(-2.75,1.75,-.9),(.12,3.5,1.5),wd,.01,layer=6); bx(m,(.05,1.75,-.9),(.12,3.5,1.5),wd,.01,layer=6); bx(m,(-1.35,3.52,-.9),(3.04,.14,1.6),np.array(wd)*1.12,.01,layer=6); bx(m,(-1.35,1.75,-1.6),(2.8,3.5,.10),np.array(wd)*.75,.0,layer=6); bx(m,(-1.35,.65,-.25),(2.8,1.3,.10),wd,.01,layer=6)
    for i in range(7): cyl(m,(-2.45+.36*i,2.05,-1.1),(-2.45+.36*i,2.75+.12*(i%3),-1.1),.10,.10,(.62,.84,.80),12,layer=FLAT); ico(m,(-2.45+.36*i,2.75+.12*(i%3),-1.1),(.10,.09,.10),(.80,.95,.92),2,layer=FLAT); lat(m,[(.11,0),(.12,.12),(0,.12)],(-2.45+.36*i,1.98,-1.1),INKP,12,layer=FLAT)
    bx(m,(-1.35,1.90,-1.0),(2.6,.16,.8),(.45,.46,.52),.01,layer=FLAT); w.add(m); w.kw.update(vig=.3); return w
def organ(F,t,T,D):
    """the keys slide out of an organ, wires and all"""
    w=F.world('organ'); m=Mesh(); d=Mesh(); a=W('takes')-(T-t)-.15; u=float(ss(a,a+1.1,t)); X=lerp((-1.35,1.50,-.35),(1.05,1.05,1.35),u)+V(0,.85*math.sin(np.pi*u),0); kbd(m,mat(X,rot((0,1,0),-.35*u)@rot((1,0,0),.12*u),1.45),2)
    for i in range(9): x=-.75+.19*i; b_=V(-2.2+.21*i,1.75,-.75); c=X+rot((0,1,0),-.35*u)@V(x*1.2,.02,-.62); P=sag(b_,c,.25+.5*u*(1-.05*i),14,.10); Pt,F_,N=tube(P,.020,6); m.add(Pt,F_,N,col=hexc(('#e8562f','#ffc93c','#4a6fd0','#e8697d','#2f8f6a')[i%5]),layer=FLAT)
    e=ss(0,D,t); return F.go(w,lerp((-.9,2.2,6.2),(.2,2.3,6.6),e),lerp((-1.2,1.7,-.3),(-.2,1.6,0),e),42,[(m,True),(d,False)])
KW=.082*2.6
def ladder(F,t,T,D):
    """press the next key along, and the green in the jar goes up one step out of twelve"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); a=W('Every')-.05; full=W('ONE volt')+.05; ks=[a+.10,W('TWELFTH')-.05]; T3=np.linspace(W('and twelve'),full,12); demo=T>d_['keys']-.35; t0=d_['keys']+.05
    if not demo: n=int(sum(T>=x for x in T3)) if T>T3[1] else (1 if T>ks[0]+.6 else 0); n=max(n,1 if T>ks[0]+.6 else 0); pr={n:1.} if n else {}; f=n+(-1+back((T-(T3[n-1] if T>T3[1] else ks[0]+.6))/.14) if n else 0); f=max(f,0)
    else:
        i=int(np.clip((T-t0)//.46,-1,7)); k=TUNE[i]-60 if i>=0 else 12; on=i>=0 and (T-t0-.46*i)<.40 and T<t0+3.72; pr={k:1.} if on else {}; pv=TUNE[i-1]-60 if i>0 else 12; f=pv+(k-pv)*float(ss(0,.10,T-t0-.46*i)) if i>=0 else 12
    kbd(m,mat((-.9,.55,1.55),rot((1,0,0),.16),2.6),2,pr)
    # the jar
    J=V(2.85,.0,-.1); lat(d,[(.92,.06),(.92,3.15),(.88,3.22)],J,(.78,.92,.95),40,gloss=1.,layer=FLAT) if False else None; [ring(m,J+V(0,y,0),.95,.030,(0,1,0),(.80,.93,.95),48) for y in(.06,3.2)]; [cyl(m,J+V(.95*math.cos(b_),.06,.95*math.sin(b_)),J+V(.95*math.cos(b_),3.2,.95*math.sin(b_)),.016,.016,(.80,.93,.95),6) for b_ in np.linspace(.3,6.58,9)[:-1]]
    for i in range(24): 
        lv=float(np.clip(f-i,0,1)); 
        if i>=12 and not demo: continue
        if i>=13: continue
        b_=-2.4+.42*i; h=.245; y=.10+h*i; c=np.array(GR)*lv+np.array((.20,.30,.30))*(1-lv); q=Mesh(); bx(q,(.50,0,0),(.78,.13,.34),c,.01,layer=FLAT,emis=2 if lv>.5 else 0); (d if lv>.5 else m).merge(q,mat(J+V(0,y+.06,0),rot((0,1,0),b_)))
    cyl(m,J,J+V(0,3.1,0),.07,.07,(.35,.36,.44),12,layer=FLAT); vk=pop(T,full-.05); lab=1. if demo else vk; board3(m,'1 VOLT',J+V(0,3.62,0),.36,GR if lab>.5 else (.6,.7,.6)); 
    if not demo and T<W('and twelve')+99: k=pop(T,W('TWELFTH')-.1); eq(d,'1\\ \\mathrm{key}=\\frac{1}{12}\\ \\mathrm{volt}',(-.9,3.35,.0),1.0,LG) if False else None; q=Mesh(); txt(q,'1 key  =',(-1.0,0,0),.52,LG); txt(q,'1',(.62,.36,0),.50,GR); bx(q,(.62,0,0),(.62,.05,.05),LG,.0,emis=2); txt(q,'12',(.62,-.36,0),.50,GR); txt(q,'volt',(1.75,0,0),.52,GR); d.merge(q,mat((-1.1,2.95,-.2),None,max(k,.001))) if k>.03 else None
    if demo:
        for j in range(8):
            tj=t0+.46*j
            if T<tj: continue
            k=TUNE[j]-60; u=T-tj; y=1.75+.145*k; x=-3.1+.62*j; kk_=back(u/.14)*(1+.0*u); bnote(d,(x,y,-.2),.17,min(kk_,1.3),CY,1.45); [ring(d,(x,y,-.1),.25+1.1*u,.03*(1-u/.45),(0,0,1),CY,40) for _ in(0,) if u<.45]
        for k in(0,12): [bx(m,(-.95,1.75+.145*k,-.6),(5.4,.02,.02),(.30,.45,.48),.0,layer=FLAT)]
    if pr: k=list(pr)[0]; kx,bl=keyx(k,2); fp=V(-.9+kx*2.6,.55+(.16 if bl else .06),1.55-(.55 if bl else .30)); fd=(-.10,-.05,-1.); 
    else: k=0; kx,bl=keyx(int(round(f)) if f>0 else 1,2); fp=V(-.9+kx*2.6,.90,1.45); fd=(-.10,-.05,-1.)
    bighand(m,tip(fp,fd,2.6),fd,(0,-1.,.25),2.6,'d',.35,'#7a4a34',arm=3.7); bx(m,(-.9,.17,1.05),(3.6,.34,1.0),hexc('#4a3a4a'),.02,layer=FLAT); e=ss(0,D,t); return F.go(w,lerp((-.6,2.9,7.2),(.35,2.8,7.7),e),lerp((.2,1.75,0),(.45,1.85,0),e),42,[(m,True),(d,False)])
def hammers(F,t,T,D):
    """the same row of keys lands on the other bench, hammers and all"""
    w=F.world('mustard'); m=Mesh(); d=Mesh(); ld=W("WON'T")-.1; u=float(np.clip((T-ld+.28)/.28,0,1)); y=.27+3.4*(1-u*u); ho=float(ss(W('throw')-.35,W('throw'),T)); K=mat((0,y,.9),rot((1,0,0),.05),2.6); kbd(m,K,2); 
    # hammers on wire necks
    for i in range(12):
        x=-1.35+.245*i; ph=t*7.5+i*1.9; sw=(.55*max(0,math.sin(ph))**2)*ho; h=1.15*back(np.clip((T-W('throw')+.45-.03*i)/.4,0,1)) if ho>0 else 0
        if h<.05: continue
        b_=V(x,y+.15,-.25); hd=b_+V(0,h*math.cos(sw*1.3),h*math.sin(sw*1.3)+.0); cyl(m,b_,hd,.030,.026,hexc('#d8a060'),8,layer=FLAT); q=Mesh(); bx(q,(0,0,.12),(.12,.12,.34),hexc('#b9713a'),.012,layer=FLAT); ico(q,(0,0,.33),(.095,.12,.13),(1.,.97,.90),3,layer=FLAT); ico(q,(0,0,.27),(.10,.125,.07),RD,2,layer=FLAT); m.merge(q,mat(hd,rot((1,0,0),sw*1.3)))
    if ho>0 and W('strings')-.15<T<W('and he')+.4:
        k=float(ss(W('strings')-.15,W('strings')+.15,T)*(1-ss(W('and he')-.1,W('and he')+.3,T))); [cyl(m,(-3.2,1.72+.15*j,.62),(-3.2+6.4*k,1.72+.15*j,.62),.016,.016,(.84,.86,.9),6,layer=FLAT) for j in range(5)]
    if ld<T<ld+.6: k1.poof(d,V(0,.55,1.3),(T-ld)/.6,1.6,18)
    e=ss(0,D,t); return F.go(w,lerp((-1.5,2.0,5.4),(.9,1.9,5.0),e),lerp((0,1.05,.2),(0,1.05,.2),e),42,[(m,True),(d,False)])
def dictate(F,t,T,D):
    """every key already has its note stamped on it"""
    w=F.world('brick'); m=Mesh(); d=Mesh(); st=W('black')-.1; pk=W('picked')-.25; kbd(m,mat((0,.95,1.05),rot((1,0,0),.55),3.7),1); NM='CDEFGABC'; bx(m,(0,.36,.42),(2.7,.95,1.0),hexc('#4a3040'),.02,layer=FLAT); w_=.082*3.7; R_=rot((1,0,0),.55)
    for i in range(8):
        a=pk+.085*i; k=pop(T,a,.2)
        if k<.03: continue
        x=-4*w_+w_*(i+.5); txt(m,NM[i],V(0,.95,1.05)+R_@V(x,.105,-.20),.25,hexc('#b8332a'),k,R_=R_@rot((1,0,0),-np.pi/2),emis=0)
    # a stamp coming down key by key
    j=(T-pk)/.085; 
    if -3<j<9: i=np.clip(j,0,7); x=-4*w_+w_*(i+.5); hp=.35+.5*abs(math.sin(math.pi*max(j,0))) if j>0 else .9; b_=V(0,.95,1.05)+R_@V(x,hp,-.20); q=Mesh(); lat(q,[(0,0),(.13,0),(.13,.12),(.05,.18),(.05,.40),(.11,.50),(0,.62)],(0,0,0),RD,20,layer=FLAT); m.merge(q,mat(b_,R_))
    k=pop(T,W('DICTATORIAL')-.05); q=Mesh(); txt(q,'dictatorial',(0,0,0),.70,Yl); d.merge(q,mat((0,3.45,-.3),None,max(k,.001))) if k>.03 else None
    e=ss(0,D,t); return F.go(w,lerp((-.9,3.0,6.2),(.5,3.1,5.6),e),lerp((0,1.9,.2),(0,1.95,.2),e),42,[(m,True),(d,False)])
PL=dict(n=12,w=.15); PS=2.5; PC=V(-1.55,.62,1.30); PR=rot((1,0,0),.20)
def platex(i): return -12*.15/2+.15*(i+.5)
PAT=[2,6,4,9,7]; P1=[64,71,68,73,71]; P2=[65.5,70.45,67.6,72.5,69.4]; LOUDS=[.35,.95,.55,1.25,.75]; TT=[(p,j,.12+2.42*p+.42*j) for p in range(3) for j in range(5)]
def platesh(F,t,T,D):
    """a finger on the metal, and the picture of what each touch does"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); t0=d_['plates']; demo=T>t0-.1; c0,c1,c2=W('normal')-.1,W('between')-.55,W('LOUD')-.15; tch=W('touch,')-.05
    # which plate, how hard
    on={}; ip=5; lift=0.; mode=0; ev=[]
    if demo:
        ev=[(t0+a,p,j) for p,j,a in TT]; cur=[x for x in ev if x[0]<=T]; 
        if cur: a,p,j=cur[-1]; ip=PAT[j]; mode=p; g=float(T-a<.36); on={ip:g*(1. if p<2 else LOUDS[j]/1.25)}; lift=1-g; nx=[x for x in ev if x[0]>T]; v=np.clip((T-a-.30)/.12,0,1); ip=ip+(PAT[nx[0][2]]-ip)*v if nx else ip
        else: lift=1.
    else:
        for a,i_,mm in((tch,5,-1),(c0,3,0),(c1,7,1),(c2,7,2)):
            if T>=a: ip=i_; mode=mm; ta=a
        if T>=tch: g=float(ss(ta-.05,ta+.08,T)); on={ip:g if mode!=2 else .45+.55*float(ss(c2,c2+.8,T))}
        else: lift=1.
    plates(m,mat(PC,PR,PS),12,{int(round(k)):v for k,v in on.items()}); fp=PC+PR@(V(platex(ip),.03+.16*lift,-.12)*PS); fd=(.06,-.05,-1.); a_=ss(c0-.6,c0+.4,T).item(); bighand(m,tip(fp,fd,2.5),fd,(0,-1.,.25),2.5,'c',.35,'#4f8f6a',arm=float(lerp(2.2,3.7,a_))); bx(m,(PC[0],.17,.85),(4.3,.34,.9),hexc('#4a3a4a'),.02,layer=FLAT); 
    for k,v in on.items():
        if v>.1: ico(d,fp+V(0,-.02,.0),(.10+.10*v,.05,.10+.10*v),GR,2,emis=2)
    # right: the piano's own notes as shelves, and where our note lands
    X0,X1=1.35,4.0; Y=lambda n: 1.15+.225*(n-63); show=pop(T,c0-.25,.4) if not demo else 1.
    if show>.05:
        for n in range(63,76): bk=(n%12) in(1,3,6,8,10); bx(m,((X0+X1)/2,Y(n),-.6),((X1-X0+(.0 if not bk else -.5))*min(show,1),.05,.12),(1.,.98,.92) if not bk else (.16,.13,.2),.0,layer=FLAT)
        txt(d,'piano notes',((X0+X1)/2,Y(75)+.42,-.5),.26,LG,min(show,1))
        def ball(n,sz,x,k): bnote(d,(x,Y(n)+.02,-.42),.13*sz,k,CY,1.25)
        if demo:
            for a,p,j in ev:
                if a<=T and p==mode: u=T-a; n=(P1[j],P2[j],64)[p]; sz=(1,1,LOUDS[j]*1.6)[p]; ball(n,sz,X0+.35+.48*j,min(back(u/.12),1.25)); [ring(d,(X0+.35+.48*j,Y(n)+.02,-.35),.16+.9*u,.028*(1-u/.4),(0,0,1),CY,36) for _ in(0,) if u<.4]
        elif mode>=0:
            n=(68,69.5,69.5)[mode]; n=68+1.5*float(ss(c1,c1+.3,T)) if mode==1 else n; sz=1. if mode<2 else 1.+.9*float(ss(c2,c2+.8,T))*(1+.10*math.sin(t*9)); n=n if mode<2 else 64; ball(n,sz,2.6,1.); u=(T*1.3)%1; ring(d,(2.6,Y(n)+.02,-.35),.18*sz+.8*u,.03*(1-u),(0,0,1),CY,40)
    lbl={0:'normal notes',1:'in-between notes',2:'how loud'}.get(mode); 
    if lbl and T>c0 : txt(d,lbl,(-1.55,2.85,-.3),.46,Yl,1.)
    e=ss(0,D,t); a_=ss(c0-.6,c0+.4,T).item(); return bloom(F.go(w,lerp(lerp((-2.6,2.2,4.0),(-1.7,2.3,3.9),min(1,e*3)),(.55,2.55,7.4),a_),lerp((-1.5,.75,.9),(.45,1.95,0),a_),42,[(m,True),(d,False)]),.5)
def myth(F,t,T,D):
    """he plays one himself, and turns the headline over"""
    w=F.world('sfday2'); m=Mesh(); q=two(t); T0=T-t; tn=W('hated')-T0+.55; u=float(ss(tn,tn+.55,t)); st=q*6.5; pl=u<.02 or u>.98; pr={int(4+7*abs(math.sin(q*3.1))):1.,int(14+6*abs(math.cos(q*2.3))):1.} if pl else {}; upright(m,(.15,0,-1.05),0.,1.12,press=pr)
    # newspaper: stands on the piano, then lies face down
    A_=Mesh(); bx(A_,(0,.33,0),(1.12,.66,.02),(.95,.93,.86),.0,layer=FLAT); addtext(A_,'KEYBOARD',(0,.40,.02),.165,INKP,depth=.012); addtext(A_,'HATER',(0,.18,.02),.165,hexc('#b8332a'),depth=.012); [bx(A_,(0,.055+.045*j,.014),(.95,.014,.008),(.5,.48,.46),.0,layer=FLAT) for j in range(2)]; m.merge(A_,mat((.15,1.445,-1.12+.16*u),rot((1,0,0),-.10+1.65*u)))
    p=V(.15,-.20,.02); yw=math.pi; hx=float(math.sin(q*2.1))*.16; reach=(rd(.05),1.40,.62); pk=dict(SITK); pk.update(wr=((-.26+hx*.5,.99,.52),(rd(.24+hx),.99,.52) if (u<.02 or u>.98) else tuple(lerp((.24,.99,.52),reach,math.sin(np.pi*min(u*.8+.1,1)))))); P3(m,p,yw,1.,**{**BUC,**pk},hd=(rd(.10*math.sin(q*2)),rd(.12*math.sin(q*4)*.4+.12))); bx(m,(.15,.38,.05),(.62,.08,.40),hexc('#a8663a'),.02,layer=6); [bx(m,(.15+sx*.26,.18,.05+sz*.15),(.05,.36,.05),hexc('#8a4a30'),.0,layer=6) for sx in(-1,1) for sz in(-1,1)]
    e=ss(0,D,t); return F.go(w,lerp((-1.3,1.75,3.5),(-.7,1.65,2.9),e),lerp((.10,1.18,-.8),(.12,1.22,-.8),e),42,[(m,True)])
@world
def world_sfday2(R):
    w=World(R); m=Mesh(); m.add([(-7,0,-3),(7,0,-3),(7,0,6),(-7,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-7,-3),(7,-3),(7,6),(-7,6)])*.35,col=(.74,.58,.50),layer=6); bx(m,(0,2.2,-1.68),(14,4.4,.1),hexc('#4f86b8'),.0); bx(m,(0,.14,-1.60),(14,.28,.06),(1,.96,.86),.0); bx(m,(-2.0,1.9,-1.61),(1.3,1.5,.06),(1,.96,.86),.0); bx(m,(-2.0,1.9,-1.57),(1.1,1.3,.03),(.80,.86,.92),.0,emis=1); bx(m,(-2.0,1.9,-1.55),(.05,1.3,.04),(1,.96,.86),.0); bx(m,(-2.0,1.9,-1.55),(1.1,.05,.04),(1,.96,.86),.0); bx(m,(1.75,2.05,-1.60),(.95,1.15,.05),hexc('#e0a838'),.01); bx(m,(1.75,2.05,-1.565),(.80,1.0,.03),hexc('#c9503a'),.0); lat(m,[(0,0),(.22,0),(.28,.34),(0,.34)],(-1.35,0,-1.2),hexc('#d8733f'),20); [m.add(*tube(curve([(-1.35,.3,-1.2),(-1.35+.18*math.cos(a),.75,-1.2+.10*math.sin(a)),(-1.35+.42*math.cos(a),1.0+.1*math.sin(a*3),-1.2+.2*math.sin(a))],8),.03,5)[:2],col=hexc('#3f8f5a'),layer=FLAT) for a in np.linspace(0,5.6,8)]
    w.add(m,sunmask=False); w.light=dict(L=(-.40,.70,.72),center=(0,1,-.5),size=8); w.kw={**DAY,'ambLo':(.42,.42,.60),'ambHi':(.60,.60,.74),'sunC':(1.14,1.05,.90),'ds':4.8,'vig':.25,'bgA':(.3,.3,.4),'bgB':(.3,.3,.4)}; return w
SH=[(0,loosehand),(W('Vladimir')-.14,skip),(W('Deutsch')-.14,puton),(W('having')-.12,strangest),(W('So Moog')-.14,organ),(W('Every')-.14,ladder),(W('Buchla')-.16,hammers),(W('He also')-.14,dictate),(W('So his')-.14,platesh),(W('To be')-.14,myth)]
LAB=[(W('Vladimir')-.02,W('Vladimir')+2.6,'Vladimir Ussachevsky','electronic music studio, Columbia University'),(W('Schoenberg')-.05,W('Schoenberg')+2.2,'Arnold Schoenberg','composer')]
REEL=R4(4,SH,LAB)
