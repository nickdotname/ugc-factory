"""Scene 3: two workbenches"""
from kk import *
import k2
s=S4(3); W=s.w; d_=s.d
MOOG=dict(k1.MA); BUC=dict(k1.MB); DEU=dict(fit='suit',col='#7a4a34',col2='#3a2a34',shirt='#f4e6d0',tie='#2f8f8a',hair='short',haircol='#231a1a',skin='d',shoe='#241820'); SUB=dict(fit='tee',col='#3f6fa0',col2='#2a2f4a',hair='short',haircol='#2a1c1a',skin='a',shoe='#3a2620'); SEN=dict(fit='shirt',col='#d8733f',col2='#3a3a30',hair='long',haircol='#7a4a2a',beard='#7a4a2a',skin='d',shoe='#3a2620')
def theremin(m,p,s_=1.,yaw=0.,stand=True):
    """box, a rod on the right, a loop on the left"""
    q=Mesh(); bx(q,(0,.0,0),(.95,.34,.42),hexc('#8a4a2c'),.02,layer=6); bx(q,(0,.0,.215),(.80,.22,.02),hexc('#c98a4a'),.0,layer=FLAT); [knobm4(q,(x,0,.225),.045) for x in(-.25,0,.25)]; cyl(q,(.40,.17,0),(.40,1.05,0),.020,.018,(.88,.89,.92),9,layer=FLAT); ico(q,(.40,1.06,0),.03,(.88,.89,.92),2,layer=FLAT); Pt,F,N=tube(curve([(-.47,.02,.04),(-.70,.02,.10),(-.98,.02,.06),(-1.02,.02,-.10),(-.75,.02,-.14),(-.47,.02,-.04)],14),.018,7); q.add(Pt,F,N,col=(.88,.89,.92),layer=FLAT)
    if stand: cyl(q,(0,-.17,0),(0,-1.0,0),.035,.035,INKP,9,layer=FLAT); [cyl(q,(0,-.85,0),(.32*math.cos(a),-1.02,.32*math.sin(a)),.022,.022,INKP,7,layer=FLAT) for a in(.5,2.6,4.7)]
    m.merge(q,mat(p,rot((0,1,0),yaw),s_))
def knobm4(q,c,r): lat(q,[(0,0),(r,0),(r*.9,r*.7),(0,r*.7)],c,INKP,14,R=rot((1,0,0),np.pi/2),layer=FLAT)
@world
def world_hotel(R):
    w=World(R); m=Mesh(); m.add([(-7,0,-3),(7,0,-3),(7,0,6),(-7,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#7a3444'),layer=FLAT)
    for i in range(14):
        for j in range(9): ico(m,(-6.5+1.*i+.5*(j%2),.003,-2.6+1.*j),(.14,.004,.14),hexc('#d8a24a'),1,layer=FLAT)
    bx(m,(0,2.2,-3.05),(14,4.4,.1),hexc('#d9b36a'),.0); bx(m,(0,.55,-2.98),(14,1.1,.06),hexc('#8a5a34'),.0,layer=6); bx(m,(0,1.13,-2.94),(14,.08,.12),(1,.95,.84),.0)
    # double door at the right, curtains at the left
    bx(m,(3.6,1.25,-2.95),(2.1,2.5,.08),hexc('#4a7a86'),.0,layer=FLAT); [bx(m,(3.6+sx*.5,1.22,-2.90),(.92,2.36,.05),hexc('#6fa3ac') if False else hexc('#3a5f6a'),.0,layer=FLAT) for sx in(-1,1)]; [bx(m,(3.6+sx*1.1,1.28,-2.93),(.12,2.62,.12),(1,.95,.84),.0) for sx in(-1,1)]; bx(m,(3.6,2.58,-2.93),(2.32,.12,.12),(1,.95,.84),.0)
    P,F,U=grid(lambda u,v:(-5.6+3.0*u,.15+3.3*v,-2.80+.09*np.sin(u*46)),70,1); m.add(P,F,col=hexc('#2f6f6a'),angle=80,layer=FLAT); cyl(m,(-5.8,3.5,-2.78),(-2.4,3.5,-2.78),.04,.04,BRS,9)
    # banner
    bx(m,(.35,3.05,-2.93),(4.5,.72,.05),(1,.97,.88),.01,layer=FLAT); addtext(m,'MUSIC TEACHERS 1963',(.35,2.91,-2.89),.34,hexc('#b8332a'),depth=.02)
    [lat(m,[(0,0),(.34,0),(.30,.10),(.05,.16),(0,.16)],(x,3.9,.6),(1.,.93,.72),24) for x in(-3,.3,3.6)]
    # folding table
    bx(m,(0,.80,.15),(3.5,.06,1.0),hexc('#e8dcc0'),.01,layer=FLAT); [cyl(m,(sx*1.5,.8,z),(sx*1.62,.0,z),.025,.025,(.6,.62,.66),7,layer=FLAT) for sx in(-1,1) for z in(-.2,.5)]; P,F,U=grid(lambda u,v:(-1.75+3.5*u,.80-.42*v,-.36+.015*np.sin(u*60)*v),50,2); m.add(P,F[:,::-1],col=hexc('#3f7fd0'),angle=80,layer=FLAT)
    w.add(m,sunmask=False); w.light=dict(L=(-.30,.72,.70),center=(0,1,0),size=12); w.kw={**DAY,'ambLo':(.36,.30,.46),'ambHi':(.56,.50,.58),'sunC':(1.08,.98,.82),'ds':5.,'vig':.3,'bgA':(.3,.2,.1),'bgB':(.3,.2,.1)}; return w
TEA=[dict(fit='suit',col='#5a6f4a',col2='#33304f',hair='short',haircol='#c8803f',skin='a'),dict(fit='dress',col='#c85a5a',col2='#c85a5a',hair='bun',haircol='#3a2620',skin='c'),dict(fit='suit',col='#6a5a7a',col2='#33304f',hair='bald',haircol='#cfc8bc',skin='b')]
def hotel(F,t,T,D):
    """from behind the table: the hall, and nobody stopping"""
    w=F.world('hotel'); m=Mesh(); q=two(t); theremin(m,(-.95,1.0,.05),.8,.1,False); theremin(m,(.85,1.0,.05),.8,-.15,False); P3(m,(.05,0,1.05),math.pi,1.,**MOOG,hd=(rd(.35*math.sin(q*.9)),.05),wr=((-.30,.92,.30),(.30,.92,.30)))
    for i,k in enumerate(TEA): x=-6.5+((t*1.25+i*3.9)%12.5); a=q*6+i; P3(m,(x,0,-1.45-.35*(i%2)),math.pi/2,1.,**k,feet=((-.11,.05*max(0,math.sin(a)),.20*math.cos(a)),(.11,.05*max(0,-math.sin(a)),-.20*math.cos(a))),wr=((-.24,.90,rd(-.18*math.cos(a))),(.24,.90,rd(.18*math.cos(a)))))
    e=ss(0,D,t); return F.go(w,lerp((-1.3,2.2,5.4),(.9,1.95,4.3),e),lerp((0,1.35,-.5),(.15,1.35,-.5),e),42,[(m,True)])
def bend(T,t0,L=4.3):
    """the line our theremin plays: hand distance over time, 0 low .. 1 high"""
    K=[(0,.25),(.45,.25),(.8,.62),(1.45,.62),(1.75,.5),(2.1,.8),(2.75,.8),(3.1,.45),(3.6,.25),(4.3,.25)]; return float(np.interp(T-t0,[k[0] for k in K],uniform_(K)))
def uniform_(K): return [k[1] for k in K]
def smooth_bend(T,t0): x=np.linspace(-.16,.16,9); return float(np.mean([bend(T+a,t0) for a in x]))+.018*math.sin(T*33)
def playing(F,t,T,D,close=True):
    """two hands in the air. The nearer to the rod, the higher the note"""
    w=F.world('hotel' if False else 'indigo'); m=Mesh(); d=Mesh(); t0=d_['ther']; demo=T>t0-.1; h=smooth_bend(T,t0) if demo else .5+.32*math.sin(t*2.1); sc=2.1; theremin(m,(0,1.35,0),sc,0.,True); on=1. if demo or T>W('waving')-.2 else .0; on=on*float(np.clip((t0+4.15-T)/.25,0,1))
    rx=.40*sc; ry=1.35+.62*sc; hx=rx+2.15-1.75*h; hv=.5+.4*math.sin(t*1.3) if not demo else (.75 if T<t0+4 else .1); lift=1.15+.65*hv
    bighand(m,(hx,ry-.05,.25),(-.75,.55,-.1),(-1,-.25,.15),3.0,'b',.35,'#f4efe2',arm=3.2); bighand(m,(-.78*sc,1.35+.55*lift+.02,.15),(.35,.1,-.8),(.0,-1,.0),3.0,'b',.30,'#f4efe2',left=True,arm=3.2)
    if on>.03:
        n=int(5+9*h)
        for i in range(4): v=(t*.9+i/4)%1; ring(d,(rx,ry+.05,0),.12+1.6*v,.040*(1-v)*on,(0,.12,1),CY,54)
        f=.8*2**(1.6*h); X=np.linspace(-4.6,4.6,360); y=4.05+.30*on*(.35+.65*hv)*np.sin(X*f*3.1-t*9*f**.5)*np.exp(-(X/4.4)**6); Pt,F_,N=tube(np.c_[X,y,0*X-.9],.055,7); d.add(Pt,F_,N,col=CY,emis=1)
    e=ss(0,D,t); return F.go(w,lerp((.9,2.7,7.4),(.1,2.6,6.8),e),lerp((.1,2.35,0),(.1,2.45,0),e),42,[(m,True),(d,False)])
def thintro(F,t,T,D):
    """the thing on its own, and the word for it"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); theremin(m,(0,1.35,0),2.1,.5-.25*t/D,True); a=W('theremins')-.05; txt(d,'theremin',(0,4.25,.1),.72,Yl,pop(T,a)); e=ss(0,D,t); return F.go(w,lerp((2.2,2.4,6.4),(1.2,2.7,7.2),e),lerp((0,1.9,0),(0,2.45,0),e),42,[(m,True),(d,False)])
def slowday(F,t,T,D):
    """nobody. A fly"""
    w=F.world('hotel'); m=Mesh(); q=two(t); theremin(m,(-.95,1.0,.05),.8,.1,False); theremin(m,(.85,1.0,.05),.8,-.15,False); P3(m,(.05,-.30,.95),math.pi,1.,**{**MOOG,**SITK},hd=(rd(.10*math.sin(q*1.1)),.42)); bx(m,(.05,.28,1.0),(.46,.06,.46),RD,.02); [cyl(m,(.05+a*.19,.0,1.0+b_*.19),(.05+a*.19,.28,1.0+b_*.19),.018,.018,(.6,.62,.66),6) for a in(-1,1) for b_ in(-1,1)]
    a=t*3.1; f=V(.4+1.0*math.sin(a*.9),1.75+.35*math.sin(a*1.7),.35+.5*math.cos(a)); ico(m,f,.035,INKP,2,layer=FLAT); [ico(m,f+V(sx*.035,.02,0),(.035,.008,.02),(.85,.9,1.),1,layer=FLAT) for sx in(-1,1)]
    x=-6+t*3.0; ico(m,(x,.28+.16*abs(math.sin(t*5)),-1.2),.26,hexc('#a8663a'),1,layer=FLAT) ; [m.add(*tube(np.c_[x+.27*np.cos(np.linspace(0,6.28,16)+b_)*math.cos(b_),.28+.16*abs(math.sin(t*5))+.27*np.sin(np.linspace(0,6.28,16)+b_),-1.2+.27*np.cos(np.linspace(0,6.28,16))*math.sin(b_)],.018,4,False)[:2],col=hexc('#7a4326'),layer=FLAT) for b_ in np.linspace(0,3,6)]
    e=ss(0,D,t); return F.go(w,lerp((-2.4,1.7,4.6),(-1.9,1.6,4.0),e),lerp((0,1.05,-.3),(0,1.05,-.3),e),42,[(m,True)])
def walksin(F,t,T,D):
    """a second man comes in from the hall and points"""
    w=F.world('hotel'); m=Mesh(); q=two(t); theremin(m,(-.95,1.0,.05),.8,.1,False); theremin(m,(.85,1.0,.05),.8,-.15,False); u=ss(0,W('walks')-T+t+.5,q).item(); x=lerp((3.5,0,-2.3),(1.55,0,-1.05),u); a=q*7; go=(u<.98); pt=float(ss(W('talking')-(T-t)-.9,W('talking')-(T-t)-.5,q)); yw=-.75; P3(m,(.05,0,1.05),math.pi-.45*u,1.,**MOOG,hd=(rd(-.15),.0),wr=((-.30,.92,.30),(.36,1.0+.12*pt,.36)))
    k=dict(feet=((-.11,rd(.05*max(0,math.sin(a))) if go else 0,rd(.18*math.cos(a)) if go else 0),(.11,rd(.05*max(0,-math.sin(a))) if go else 0,rd(-.18*math.cos(a)) if go else .05)),wr=((-.28,.88,.12),(rd(.28-.05*pt),rd(.88+.30*pt),rd(.14+.38*pt)))); P3(m,x,yw,1.,**DEU,**k,smile=.6,mouth=rd(.25+.2*math.sin(q*9),1) if pt>.2 else .1)
    e=ss(0,D,t); return F.go(w,lerp((-1.9,2.0,4.7),(-1.3,1.85,3.7),e),lerp((.9,1.2,-.9),(.75,1.25,-.5),e),42,[(m,True)])
def napkin(F,t,T,D):
    """a studio you could own, on a napkin"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); bx(m,(0,-.16,0),(16,.4,9),hexc('#e8dcc0'),.0,layer=FLAT); bx(m,(0,.06,0),(4.4,.02,3.4),(1.,.99,.96),.0,R=rot((0,1,0),.06),layer=FLAT); [bx(m,(0,.074,z),(4.4,.006,.05),hexc('#c8d8e8'),.0,R=rot((0,1,0),.06),layer=FLAT) for z in(-1.45,1.45)]; ring(m,(2.9,.05,-1.2),.42,.03,(0,1,0),hexc('#a8784a'),40)
    L=[]; r=np.random.default_rng(2)
    def rect(x,z,a,b_): return [(x-a,z-b_),(x+a,z-b_),(x+a,z+b_),(x-a,z+b_),(x-a,z-b_)]
    for i in range(4): L.append(rect(-1.45+.95*i,-.45,.36,.55)); L.append([(-1.45+.95*i+.14*math.cos(a),-.62+.14*math.sin(a)) for a in np.linspace(0,6.4,16)]); L.append([(-1.6+.95*i,-.12),(-1.3+.95*i,-.12)])
    for i in range(3): L.append([(-1.35+.95*i,.02),(-1.1+.95*i,.35),(-.75+.95*i,.35),(-.55+.95*i,.02)])
    L.append(rect(0,.92,1.5,.22)); L+= [[(-1.5+.25*j,.70),(-1.5+.25*j,1.14)] for j in range(1,12)]
    n=sum(len(x) for x in L); k=ss(0.,D-.6,t).item()*n; c=0; tip=V(0,.1,0)
    for x in L:
        g=int(min(len(x),max(0,k-c))); c+=len(x)
        if g>=2: P=np.array([(a+.012*math.sin(a*31+b_*17),.085,b_+.012*math.cos(b_*29)) for a,b_ in x[:g]]); m.add(*tube(P,.022,5)[:2],col=hexc('#2a3f86'),layer=FLAT)
        if g>0: tip=V(x[g-1][0],.09,x[g-1][1])
    a=tip; cyl(m,a,a+V(.30,.75,.42),.035,.05,hexc('#d8402f'),9,layer=FLAT); lat(m,[(0,0),(.045,.10)],(0,0,0),CRM,8) if False else None; bighand(m,a+V(.38,.62,.40),(-.62,-.30,-.72),(-.65,-.6,.3),2.9,'d',.85,'#7a4a34',arm=6.)
    o=W('OWN')-.05; txt(d,'a studio of your own',(0,.35,-2.05),.62,hexc('#d8402f'),pop(T,o),R_=rot((1,0,0),-1.0)) if T>o else None
    e=ss(0,D,t); return F.go(w,lerp((.7,4.6,3.6),(.1,5.0,3.4),e),lerp((-.2,0,.1),(0,0,-.1),e),42,[(m,True),(d,False)])
def build(F,t,T,D):
    """next summer: the first one goes together"""
    w=F.world('ny'); m=Mesh(); q=two(t); c,J=cabinet('A'); bx(m,(0,1.68,-.12),(2.9,1.64,.10),hexc('#7a4326'),.02,layer=6); [bx(m,(sx*1.36,1.71,.10),(.10,1.6,.56),hexc('#b9713a'),.01,layer=6) for sx in(-1,1)]; [bx(m,(0,y,.10),(2.8,.10,.56),hexc('#b9713a'),.01,layer=6) for y in(.96,2.48)]
    for i in range(12):
        a=.15+.13*i; 
        if t<a: continue
        u=1-(1-min(1,(t-a)/.22))**3; x=-1.08+.433*(i%6); y=1.36+.71*(1-i//6); z=.36+2.*(1-u); g=(PAN,(.86,.87,.86),(.17,.14,.20))[i%3 if i%5 else 2]; bx(m,(x,y,z),(.41,.68,.05),g,.004,layer=FLAT); knob(m,(x,y+.16,z+.03),.085,i*1.3); [knob(m,(x+sx*.10,y-.05,z+.03),.045,i+sx) for sx in(-1,1)]; [ring(m,(x+sx*.11,y-.22,z+.03),.028,.010,(0,0,1),(.4,.38,.42),14) for sx in(-1,0,1)]
    P3(m,(-1.15,0,1.25),math.pi-.45,1.,**MOOG,wr=((-.24,1.15+.06*math.sin(q*8),.44),(.24,1.30,.42)),hd=(0,.1)); P3(m,(1.3,0,1.25),math.pi+.45,1.,**DEU,wr=((-.24,1.30,.42),(.24,1.12+.06*math.sin(q*8+2),.44)),hd=(0,.1))
    e=ss(0,D,t); return F.go(w,lerp((.6,2.0,5.4),(-.2,1.95,4.9),e),(0,1.5,0),42,[(m,True)])
@world
def world_taperoom(R):
    w=workshop(R,'#3f7f8f','#31667a',(.70,.56,.48),'fog',trim='#f4e6d0',peg='#8fb0a0',lamp=(1.75,2.75,1.0),desk='#7a4a34'); m=Mesh(); r=np.random.default_rng(4)
    for y0,x0,x1 in((3.75,-4.6,4.6),(3.75,-4.6,4.6)):
        pass
    [cyl(m,(-5,3.55-.25*k,-1.25+.75*k),(5,3.55-.25*k,-1.25+.75*k),.018,.018,(.9,.88,.8),6) for k in range(3)]
    for k in range(3):
        for i in range(34):
            x=-4.6+.28*i+r.uniform(-.08,.08); L=r.uniform(.5,1.6); y=3.55-.25*k; z=-1.25+.75*k; P=curve([(x,y,z),(x+r.uniform(-.05,.05),y-L*.5,z+.04),(x+r.uniform(-.12,.12),y-L,z)],5); Pt,F_,N=tube(P,.026,4); m.add(Pt,F_,N,col=hexc(('#7a4326','#a8663a','#5d3230')[int(r.integers(0,3))]),layer=FLAT); bx(m,(x,y+.02,z),(.05,.10,.05),(1,.95,.8),.0,layer=FLAT)
    w.add(m); return lit(w,ambLo=(.30,.30,.52),ambHi=(.46,.46,.64),sunC=(1.04,.98,.88),ds=4.6,vig=.25)
def sick(F,t,T,D):
    """two composers in the laundry"""
    w=F.world('taperoom'); m=Mesh(); q=two(t); k2.deck(m,(-1.0,.91,-.1),t,.72,.15); k2.deck(m,(1.0,.91,-.1),t*.8,.72,-.15); r=np.random.default_rng(5); sk=W('SICK')
    for i in range(46): c=V(r.uniform(-2.2,2.2),.05+.5*r.random()**2,.9+r.uniform(-.5,1.0)); a=r.uniform(0,6.28); P=np.array([c+V(.22*math.cos(a+j*.9),.08*math.sin(j*1.7+i),.18*math.sin(a+j*.9)) for j in range(5)]); Pt,F_,N=tube(curve(P,3),.026,4); m.add(Pt,F_,N,col=hexc(('#7a4326','#a8663a','#5d3230')[i%3]),layer=FLAT)
    sl=float(ss(sk-.2,sk+.2,T)); P3(m,(-.75,0,1.35),math.pi-.15,1.,**SUB,wr=((-.26,rd(1.0+.55*sl),rd(.40-.25*sl)),(.26,rd(1.0+.55*sl),rd(.40-.25*sl))),hd=(rd(.12*math.sin(q*5)*sl),rd(.15+.2*sl))); P3(m,(.85,0,1.35),math.pi+.2,1.,**SEN,wr=((-.26,1.05,.42),(.26,1.05,.42)),hd=(rd(-.3*sl),rd(.2-.35*sl)))
    e=ss(0,D,t); return F.go(w,lerp((.9,2.0,5.0),(-.4,1.9,4.3),e),lerp((0,1.6,0),(0,1.55,0),e),42,[(m,True)])
def wheelm(m,c,a,r=.9,R_=None):
    """a disc with rings of holes"""
    q=Mesh(); H_=[]; 
    for j,(rr,n) in enumerate(((.80,18),(.58,12),(.36,6))): H_+=[shapely.Point(rr*math.cos(2*np.pi*i/n),rr*math.sin(2*np.pi*i/n)).buffer(.075,8) for i in range(n)]
    g=trimesh.creation.extrude_polygon(shapely.Point(0,0).buffer(1.,48).difference(shapely.union_all(H_)),.05); g.apply_translation((0,0,-.025)); q.tm(g,col=hexc('#c98a4a'),layer=FLAT); ico(q,(0,0,.04),(.12,.12,.05),(.3,.28,.32),2,layer=FLAT); m.merge(q,mat(c,(np.eye(3) if R_ is None else R_)@rot((0,0,1),a),r))
def lightsound(F,t,T,D):
    """light, a wheel full of holes, and sound on the other side"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); a=-1.5*max(0,T-W('spinning')+.1); Rx=rot((0,1,0),np.pi/2-.0); wh_=1.; lt=ss(W('LIGHT')-.1,W('LIGHT')+.2,T).item(); y=1.75
    bx(m,(-3.3,y-.55,0),(.9,2.2,.9),(.35,.33,.42),.04,layer=FLAT); lat(m,[(.10,0),(.34,.5),(.36,.55),(0,.10)],(-2.95,y,0),(.75,.77,.82),24,R=rot((0,0,1),-np.pi/2),layer=FLAT); ico(m,(-2.75,y,0),(.16,.16,.16),(1.,.95,.6) if lt>.5 else (.5,.48,.4),2,emis=2 if lt>.5 else 0)
    if wh_>.05: wheelm(m,(0,y,0),a,1.45*wh_,Rx); cyl(m,(0,y,0),(0,.1,0),.05,.07,(.3,.28,.34),10,layer=FLAT); bx(m,(0,.08,0),(.8,.16,.8),(.3,.28,.34),.02,layer=FLAT)
    bx(m,(3.0,y-.45,0),(.7,2.4,.9),(.35,.33,.42),.04,layer=FLAT); ico(m,(2.62,y,0),(.06,.26,.26),(.15,.10,.18),3,layer=FLAT); ring(m,(2.63,y,0),.28,.03,(1,0,0),BRS,30)
    ph=(a*18/(2*np.pi))%1; op=max(0,math.cos(2*np.pi*(a*18/(2*np.pi))))
    if lt>.05:
        Pt,F_,N=tube([(-2.7,y,0),(-.08,y+1.16,0)],[.10,.12],10); d.add(Pt,F_,N,col=np.array((1.,.90,.45))*lt,emis=2)
        for i in range(5): u=((t*2.6)+i/5)%1; p=V(.1,y+1.16,0)*(1-u)+V(2.6,y,0)*u; dart(d,[V(.1,y+1.16,0),V(2.6,y,0)],u*2.75-.22,u*2.75,.06,(1.,.90,.45))
        sn=ss(W('sound')-.15,W('sound')+.15,T).item()
        if sn>.03:
            for i in range(4): v=(t*1.0+i/4)%1; a_=np.linspace(-1.05,1.05,30); r_=.6+.6*v; X=3.45+2.4*v; Pt,F_,N=tube(np.c_[X-r_*(1-np.cos(a_))*.5,y+r_*np.sin(a_),0*a_+.1],.05*(1-v)*sn,7); d.add(Pt,F_,N,col=CY,emis=1)
    if T>W('somebody')-.05: k=pop(T,W('somebody')-.05); txt(d,'?',(0,3.75,.3),1.0,Yl,k)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.4,2.3,7.6),(1.3,2.4,7.6),e),lerp((-.2,1.9,0),(.4,2.0,0),e),42,[(m,True),(d,False)]),.4)
def buildwheel(F,t,T,D):
    """he builds them the wheel"""
    w=F.world('sf'); m=Mesh(); q=two(t); a=W('wheel')-(T-t); sp=max(0,t-a)*2.4; wheelm(m,(.55,1.62,.05),sp,.62,rot((0,1,0),-.25)); bx(m,(.55,.98,.05),(.35,.14,.3),(.3,.28,.34),.02,layer=FLAT); cyl(m,(.55,.95,.0),(.55,1.62,.0),.035,.035,(.3,.28,.34),8,layer=FLAT)
    p=V(-.55,0,1.15); yw=math.pi-.42; ty=math.sin(q*9)*.05*(t<a); P3(m,p,yw,1.,**BUC,chest=(0,1.27,.05),headp=(0,1.59,.10),hd=(0,.18),wr=(loc(p,yw,(-.10,1.25+ty,.40)),loc(p,yw,(.16,1.55-ty,.35)))) if True else None
    e=ss(0,D,t); return F.go(w,lerp((1.3,1.9,3.8),(.9,1.85,3.4),e),lerp((.1,1.4,0),(.05,1.4,0),e),42,[(m,True)])
@world
def world_sfday(R): w=workshop(R,'#4f86b8','#3f6c98',(.72,.60,.56),'fog',trim='#f4e6d0',peg='#a0c0a8',lamp=(1.75,2.75,1.0),desk='#8a5a42'); return lit(w,ambLo=(.42,.42,.60),ambHi=(.60,.60,.74),sunC=(1.16,1.06,.90),ds=4.6,vig=.2)
def nextday(F,t,T,D):
    """morning. The wheel goes in the bin, and a small box goes on the bench"""
    w=F.world('sfday'); m=Mesh(); d=Mesh(); q=two(t); T0=T-t; bxt=W('DIFFERENT')-T0; tr=W('wheel',2)-T0 if s.key.count('wheel')>2 else W('wheel',1)-T0; lat(m,[(0,0),(.30,0),(.36,.62),(.33,.62),(.27,.04),(0,.04)],(1.55,0,1.25),(.55,.58,.64),26,layer=FLAT); [ring(m,(1.55,y,1.25),.315+.06*(y/.6),.012,(0,1,0),(.42,.44,.5),26) for y in(.15,.35,.55)]
    u=float(np.clip((q-tr)/.75,0,1)); P=lerp((.75,1.42,.35),(1.55,.62,1.25),u)+V(0,1.0*math.sin(np.pi*u)*.8,0); wheelm(m,P,u*4,.45,rot((0,1,0),-.3+.6*u)@rot((1,0,0),1.1*u))
    k=float(ss(bxt-.25,bxt+.15,q)); y=1.0+.30+.5*(1-k); c=V(-.10,y-.05,.25+.5*(1-k)); bx(m,c,(.62,.44,.36),hexc('#e8e4d8'),.015,layer=FLAT); bx(m,c+V(0,0,.185),(.56,.38,.02),hexc('#4f7fb8'),.0,layer=FLAT); [knob(m,c+V(x,.06,.20),.05,x*9) for x in(-.17,0,.17)]; [ring(m,c+V(x,-.10,.20),.024,.009,(0,0,1),(.9,.9,.86),12) for x in(-.17,-.06,.06,.17)]
    if k>.98: gl=curve([c+V(-.17,-.10,.21),c+V(-.45,-.30,.45),V(-1.25,.98,.55),V(-2.4,1.0,.4)],16); gwire(d,gl,.018,.9)
    p=V(-.95,0,1.20); yw=math.pi-.50; hb=(c+V(-.30,-.05,.12)); P3(m,p,yw,1.,**BUC,chest=(0,1.27,.05),headp=(0,1.59,.10),hd=(rd(-.35*(u>0)),.16),wr=(loc(p,yw,hb),loc(p,yw,(.35+.30*(0<u<.9),1.25+.1*(u>0),.45))))
    e=ss(0,D,t); return bloom(F.go(w,lerp((1.5,2.0,4.4),(1.0,1.9,4.0),e),lerp((.25,1.15,.2),(.2,1.15,.2),e),42,[(m,True),(d,False)]),.4)
def grant(F,t,T,D):
    """five hundred dollars, then a machine of his own"""
    w=F.world('leaf'); m=Mesh(); d=Mesh(); a=W('five')-.10; o=W('starts')-.10; q=t; ev=1-ss(o-.15,o+.15,T).item(); 
    if ev>.02:
        E_=Mesh(); bx(E_,(0,0,0),(2.6,1.6,.08),hexc('#e8dcc0'),.01,layer=FLAT); E_.add(*tube([(-1.3,.8,.06),(0,-.1,.08),(1.3,.8,.06)],.02,5)[:2],col=hexc('#a8916a'),layer=FLAT); addtext(E_,'GRANT',(0,-.62,.06),.28,hexc('#b8332a'),depth=.02); m.merge(E_,mat((0,1.25,.4),rot((0,1,0),.12*math.sin(t*2)),max(ev,.02)))
        for i in range(5):
            u=np.clip((T-a-.10*i)/.45,0,1); 
            if u<=0: continue
            p=V((i-2)*.95*eo(u),2.05+1.3*eo(u)+.08*math.sin(t*3+i),.25+.1*i); q_=Mesh(); bx(q_,(0,0,0),(1.0,.48,.02),hexc('#8fc08a'),.0,layer=FLAT); bx(q_,(0,0,.012),(.90,.38,.012),hexc('#b8dcae'),.0,layer=FLAT); addtext(q_,'$100',(0,-.09,.03),.22,hexc('#2f6f4a'),depth=.01); m.merge(q_,mat(p,rot((0,0,1),-.16*(i-2)*eo(u)),max(.02,back(u)*ev)))
    k=back((T-o)/.4) if T>o else 0.
    if k>.03: B_=Mesh(); c,J=cabinet('B'); B_.merge(c); g=Mesh(); cables(g,J,t,7,8,.9); B_.merge(g); m.merge(B_,mat((0,.10,-.1),np.eye(3),1.75*k)); 
    e=ss(0,D,t); return bloom(F.go(w,lerp((.3,2.2,7.2),(-.3,2.0,6.8),e),(0,1.75,0),42,[(m,True),(d,False)]),.4)
def miles(F,t,T,D):
    """a whole country between them"""
    w=F.world('us'); m=Mesh(); d=Mesh(); tx=Mesh(); a=W('about')-.3; NY,SF=k1.NYP,k1.SFP; k1.lamp(d,NY,1.,t); k1.lamp(d,SF,1.,t+1); k=ss(W('twenty-four' if 'twentyfour' in s.key else 'twenty')-.3,W('miles')+.1,T).item(); n=60; u=np.linspace(0,1,n); P=np.c_[SF[0]+(NY[0]-SF[0])*u,SF[1]+(NY[1]-SF[1])*u,.62+1.15*np.sin(np.pi*u)]; L=max(2,int(n*k))
    [dart(d,P,j*.30,j*.30+.18,.045,Yl) for j in range(int(5.6*k/.30))]; mi=pop(T,W('hundred')-.1); txt(tx,'2,400 miles',(-.35,.75,2.45),.52,Yl,mi,R_=rot((1,0,0),.44))
    e=ss(0,D,t); return bloom(F.go(w,lerp((-.35,-3.6,6.6),(-.35,-3.2,6.2),e),lerp((-.35,.25,0),(-.35,.35,0),e),42,[(m,True),(d,False),(tx,False)]),.6)
def samewire(F,t,T,D):
    """one shot, mirrored: two men, two benches, and the green line runs right through the middle"""
    q=two(t); y0=1.40; m=k1.bench2('A',t,1,.55,.70); p=V(-.35,0,1.25); hh=(.62,1.30,.72); P3(m,p,math.pi-.45,1.,**MOOG,chest=(0,1.27,.05),headp=(0,1.59,.09),hd=(.0,.16),wr=(loc(p,math.pi-.45,(-.05,1.12,.75)),loc(p,math.pi-.45,(.28,1.30,.72)))); d=Mesh(); n=k1.bench2('B',t,8,-.55,.70); p=V(.35,0,1.25); P3(n,p,math.pi+.45,1.,**BUC,chest=(0,1.27,.05),headp=(0,1.59,.09),hd=(.0,.16),wr=(loc(p,math.pi+.45,(-.28,1.30,.72)),loc(p,math.pi+.45,(.05,1.12,.75))))
    sw=.05*math.sin(t*2); a=Mesh(); gwire(a,curve([(.30,1.34,.80),(.8,1.22+sw,.95),(1.5,1.34,1.0),(3.2,1.36,1.0)],20),.028,1.); b_=Mesh(); gwire(b_,curve([(-3.2,1.36,1.0),(-1.5,1.34,1.0),(-.8,1.22+sw,.95),(-.30,1.34,.80)],20),.028,1.); sm=W('SAME')-.1; [pulses(x,curve(P,20),t,6,.6,.05) for x,P in((a,[(.30,1.34,.80),(.8,1.22+sw,.95),(1.5,1.34,1.0),(3.2,1.36,1.0)]),(b_,[(-3.2,1.36,1.0),(-1.5,1.34,1.0),(-.8,1.22+sw,.95),(-.30,1.34,.80)]))] if T>sm else None
    e=ss(0,D,t); A_=F.go(F.world('ny'),lerp((.10,1.75,4.2),(.10,1.68,3.7),e),(.10,1.32,.1),42,[(m,True),(a,False)],ds=4.); B_=F.go(F.world('sf'),lerp((-.10,1.75,4.2),(-.10,1.68,3.7),e),(-.10,1.32,.1),42,[(n,True),(b_,False)],ds=4.); return k1.splitf(F,bloom(A_,.7),bloom(B_,.7),1.,.0)
SH=[(0,hotel),(W("He's")-.14,thintro),(W('which')-.12,playing),(W('Business')-.16,slowday),(W('Then')-.14,walksin),(W('about')-.14,napkin),(W('By the next')-.14,build),(W('In San')-.14,sick),(W("They've dreamed")-.14,lightsound),(W("That's")-.14,buildwheel),(W('and the next')-.10,nextday),(W('So he gets')-.14,grant),(W("So they're")-.14,miles),(W("and they've both")-.12,samewire)]
LAB=[(W('Bob')-.05,W('Bob')+2.3,'Bob Moog','Rochester, New York, late 1963'),(W('Herb')-.05,W('Herb')+1.9,'Herb Deutsch','composer and music professor'),(W('Morton')-.35,W('Morton')+2.2,'Morton Subotnick and Ramon Sender','San Francisco'),(W('Don')-.05,W('Don')+1.9,'Don Buchla','San Francisco')]
REEL=R4(3,SH,LAB)
