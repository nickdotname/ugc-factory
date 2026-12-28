"""Video 3, scene 1: a line, four things, a synth with piano keys on it"""
from tkit import *
import scene7
from tlk import Scene as S3
s=S3(); W=s.w
VOID=dict(DAY,bgA=(.030,.034,.085),bgB=(.012,.014,.04),vig=.35,ds=7.,ink=(.010,.012,.03),fade=80.)
def void(F,tint=None,L=(-.35,.55,.75)):
    w=World(F.R); w.kw=dict(VOID); w.light=dict(L=L,center=(0,1,0),size=9)
    if tint: w.kw.update(bgA=tint,bgB=tuple(np.array(tint)*.42))
    return w
def wire(m,f,x0=-9,x1=9,n=420,w=.040,z=0.,mir=.0,col=GR):
    x=np.linspace(x0,x1,n); y=f(x); P=np.c_[x,y,0*x+z]; line3(m,P,w,col)
    if mir: Q=P.copy(); Q[:,1]=-Q[:,1]-mir; line3(m,Q,w*1.2,np.array(col)*.13)
def dust(m,n=60,seed=2,t=0.,col=(.22,.34,.26),box=(9,4,-9,-2)):
    r=np.random.default_rng(seed)
    for i in range(n): ico(m,(r.uniform(-box[0],box[0]),r.uniform(-box[1],box[1])+.15*math.sin(t*.6+i),r.uniform(box[2],box[3])),.012+.018*r.random(),col,1,emis=2)
# 1 ---- the line
TW=[1.05,1.75,2.60,3.30,4.05,4.72,5.30]
def flatline(F,t,T,D):
    w=void(F); m=Mesh(); q=t; el=W('electricity')
    def f(x):
        y=0*x
        for k,a in enumerate(TW):
            u=q-a
            if u<0 or u>1.6: continue
            c=-4.2+9*u*(1 if k%2 else 1); g=(.16+.06*k)*np.exp(-u*1.5); y=y+g*np.exp(-((x-c)/.33)**2)*np.sin((x-c)*13)
        g=ss(el-.10,el+.20,T)*(1-ss(D-.45,D-.02,t)); 
        if g>0: st_=two(t*1.5)*8; y=y+g*(.34*np.sin(x*2.3+t*9)+.22*np.sin(x*5.1-t*13+1)+.12*np.sin(x*11.7+t*21)+.07*np.sin(x*23-t*31))*np.exp(-(x/5.5)**4)
        return y
    x1=-9+18*eo(t/1.0); wire(m,f,-9,max(x1,-8.9),700,.034+.014*float(ss(el,el+.3,T)),mir=1.5); dust(m,70,2,t)
    if T>el:
        r=np.random.default_rng(int(two(t)*12))
        for i in range(7):
            x=r.uniform(-3.4,3.4); y=float(f(np.array([x]))[0]); a=r.uniform(0,6.28); P=[V(x,y,0)]; k=(1-ss(D-.5,D-.1,t))
            for j in range(4): a+=r.uniform(-.9,.9); P.append(P[-1]+V(math.cos(a),math.sin(a),0)*r.uniform(.07,.17)*k)
            if k>.05: P_,F_,N=tube(P,np.linspace(.013,.003,5),5); m.add(P_,F_,N,col=(.86,1,.72),emis=2)
    u=t/D; e=lerp((-2.6,.62,4.4),(0,.30,5.4),ss(0,1,u)); im=F.go(w,e,lerp((-.4,-.12,0),(0,-.05,0),ss(0,1,u)),40,[(m,False)],roll=lerp(.05,0,u).item()); return bloom(im,.8*float(ss(0,.4,t)))
# 2 ---- four things made of nothing but the line
DM=s.demo; D4=[DM,DM+1.35,DM+2.95,DM+4.30,DM+6.42]
HIT=[.34,.86]     # drops land, s after the shot starts
BRS=hexc('#e0a838')
def tap(F,t,T,D):
    w=void(F,(.05,.19,.26)); m=Mesh(); l=Mesh(); q=t
    def f(x):
        y=0*x
        for a in HIT:
            u=q-a
            if u>0: r=np.abs(x); y=y+.20*np.exp(-u*2.0)*np.cos(r*7.5-u*17)*np.exp(-((r-u*2.3)/.75)**2)*(1+.0*r)
        return y
    wire(l,f,-7,7,500,.042,mir=1.3)
    # brass tap, spout over x=0
    P=curve([(-2.6,1.62,-.1),(-1.4,1.62,-.05),(-.55,1.66,0),(-.10,1.60,0),(0,1.30,0),(0,1.14,0)],30); P_,F_,N=tube(P,np.interp(np.linspace(0,1,len(P)),[0,.45,.8,1],[.20,.17,.15,.17]),18); m.add(P_,F_,N,col=BRS,layer=FLAT,gloss=.8); lat(m,[(.0,-.05),(.20,-.05),(.21,.03),(.17,.06),(0,.06)],(0,1.13,0),np.array(BRS)*.9,24,layer=FLAT,gloss=.8)
    lat(m,[(0,0),(.17,0),(.13,.10),(.07,.16),(.06,.34),(0,.34)],(-.72,1.80,0),BRS,24,layer=FLAT,gloss=.8); [bx(m,V(-.72,2.18,0)+rot((0,1,0),a+.5)@V(.17,0,0),(.32,.085,.10),hexc('#d8402f'),.03,R=rot((0,1,0),a+.5),layer=FLAT) for a in(0,np.pi/2,np.pi,-np.pi/2)]; ico(m,(-.72,2.18,0),(.10,.07,.10),(1,.97,.9),2,layer=FLAT); lat(m,[(0,0),(.36,0),(.36,.10),(0,.10)],(-2.3,1.62,-.1),BRS,30,R=rot((0,0,1),-np.pi/2),layer=FLAT)
    for a in HIT+[1.42]:
        u=(q-(a-.30))/.30
        if u<=0: g=np.clip(1+u*.9,0,1); (ico(m,(0,1.06-.05*g,0),(.075*g,.10*g,.075*g),(.55,.92,1.),2,layer=FLAT) if g>.15 else None); break
        if u<1: y=1.0-1.0*u*u; lat(m,[(0,-.10),(.07,-.075),(.095,-.02),(.07,.05),(.025,.13),(0,.17)],(0,y+.08,0),(.55,.92,1.),18,layer=FLAT); break
    for a in HIT:
        u=(q-a)/.62
        if 0<u<1: [ring(m,(0,.03+.25*k,0),(.30+1.6*eo(u))*(1-.18*k),.030*(1-u),(0,1,0),CY,50) for k in range(2)]; [ico(m,V(.45*u*math.cos(b_),.62*u-1.1*u*u+.05,.45*u*math.sin(b_)),.045*(1-u),(.6,.95,1.),1,layer=FLAT) for b_ in np.linspace(0,6.28,7)[:-1]]
    dust(m,40,3,t); return bloom(F.go(w,lerp((1.5,1.35,4.5),(1.1,1.2,4.1),t/D),(0,.68,0),40,[(m,True),(l,False)],roll=-.02),.7)
def bike(m,rid=True,sp=0.,lean=0.):
    """side view, faces +x, wheels touch y=0 at x=-.70 and .72"""
    B=Mesh(); R1=hexc('#d8402f'); K=(.17,.13,.19); CR=(.86,.88,.90)
    for x in(-.70,.72):
        ring_=Mesh(); a=np.linspace(0,2*np.pi,37); P,F_,N=tube(np.c_[x+.31*np.cos(a),.36+.31*np.sin(a),0*a],.055,10,False); B.add(P,F_,N,col=K,layer=FLAT); P,F_,N=tube(np.c_[x+.245*np.cos(a),.36+.245*np.sin(a),0*a],.018,8,False); B.add(P,F_,N,col=CR,layer=FLAT); ico(B,(x,.36,0),(.06,.06,.08),CR,2,layer=FLAT)
        for k in range(8): b_=sp+k*np.pi/4; cyl(B,(x,.36,0),(x+.24*math.cos(b_),.36+.24*math.sin(b_),0),.008,.008,CR,5,layer=FLAT)
    for z in(-.07,.07): cyl(B,(.72,.36,z),(.47,.98,z),.026,.026,CR,10,layer=FLAT); cyl(B,(-.70,.36,z),(-.12,.44,z),.026,.026,K,8,layer=FLAT)
    ico(B,(.20,.84,0),(.33,.155,.15),R1,3,layer=FLAT,gloss=.8); bx(B,(.20,.84,.0),(.34,.05,.31),(1,.96,.86),.02,layer=FLAT); ico(B,(-.30,.80,0),(.36,.075,.14),K,3,layer=FLAT); ico(B,(-.72,.76,0),(.20,.08,.11),R1,2,layer=FLAT)
    ico(B,(.06,.42,0),(.20,.14,.15),(.62,.63,.68),2,layer=FLAT); [bx(B,(.13,.52+.045*k,0),(.26,.024,.26),CR,.006,R=rot((0,0,1),-.25),layer=FLAT) for k in range(5)]
    P,F_,N=tube(curve([(.22,.50,.12),(.33,.32,.15),(.1,.22,.17),(-.5,.25,.18),(-.98,.33,.18)],24),np.r_[np.full(16,.032),np.linspace(.036,.056,100)][:len(curve([(.22,.50,.12),(.33,.32,.15),(.1,.22,.17),(-.5,.25,.18),(-.98,.33,.18)],24))],10); B.add(P,F_,N,col=CR,layer=FLAT,gloss=.8)
    ico(B,(.62,.92,0),(.10,.12,.12),CR,2,layer=FLAT); ico(B,(.69,.92,0),(.05,.10,.10),(1,.96,.70),2,emis=2); P,F_,N=tube([(.44,1.06,-.26),(.48,1.04,0),(.44,1.06,.26)],.020,8); B.add(P,F_,N,col=K,layer=FLAT)
    if rid:
        h=hum(fit='coat' if False else 'suit',col='#3a2f48',col2='#33406a',shirt='#ffc93c',hair='bald',skin='b',shoe='#241820',hip=(0,.86,-.28),chest=(0,1.18,-.05),headp=(0,1.48,.10),hd=(0,.10),feet=((-.17,.26,.08),(.17,.26,.08)),sit=1,wr=((-.23,1.08,.38),(.23,1.08,.38)),hands=(((0,-.1,1),(0,-1,0)),((0,-.1,1),(0,-1,0))),curl=.95,toe=((0,1),(0,1)))
        B.merge(h,mat((0,.02,0),rot((0,1,0),np.pi/2))); ico(B,(.11,1.605,0),(.175,.180,.165),hexc('#ffc93c'),3,layer=FLAT,gloss=.9); ico(B,(.20,1.575,0),(.115,.085,.145),(.10,.10,.18),3,layer=FLAT,gloss=1.); bx(B,(.11,1.70,0),(.24,.13,.045),(1,.97,.9),.02,layer=FLAT)
        P,F_,N=tube(curve([(-.02,1.36,0),(-.30,1.40+.03*math.sin(sp*2),.02),(-.62,1.36+.05*math.sin(sp*2+1),.0)],14),np.linspace(.05,.02,len(curve([(0,0,0),(1,0,0),(2,0,0)],14))),8); B.add(P,F_,N,col=R1,layer=FLAT)
    m.merge(B,mat((0,0,0),rot((0,0,1),lean)))
def motor(F,t,T,D):
    w=void(F,(.30,.115,.05)); m=Mesh(); l=Mesh(); v=5.2; ph=t*v
    saw_=lambda x: .10*(2*(((x+ph)/.42)%1)-1)
    f=lambda x: .10*np.sin((x+ph)*2.1)+.05*np.sin((x+ph)*4.7+1)+saw_(x)*np.clip((np.abs(x)-1.15)/.5,0,1)*(x<0)
    wire(l,f,-8,8,900,.042,mir=1.2); fx=lambda a: float(f(np.array([a]))[0]); y0,y1=fx(-.70),fx(.72); ln=math.atan2(y1-y0,1.42); B=Mesh(); bike(B,True,round(-ph*1.4,2)); m.merge(B,mat((-.3+.35*math.sin(t*1.4),(y0+y1)/2+.04+.012*math.sin(two(t)*40),0),rot((0,0,1),ln+.05)))
    for k in range(5): u=((t*2.6+k/5)%1); ring(m,(-1.35-2.6*u,.38+.25*u,.18),.12+.42*u,.034*(1-u),(1,0,0),CY,30)
    r=np.random.default_rng(3); [(lambda x,y: m.add(*tube([(x,y,-1.2),(x+.9,y,-1.2)],.008,4),col=(.8,.55,.3),emis=2))(6-((r.random()*12+t*9)%12),r.uniform(.4,2.3)) for i in range(11)]
    return bloom(F.go(w,lerp((.8,1.25,5.0),(-.5,1.05,4.7),t/D),(-.15,.80,0),40,[(m,True),(l,False)],roll=.03),.7)
def birdm(m,op=0.,hd=0.,wing=0.,col='#ffc93c'):
    """round songbird, faces +x, feet at y=0"""
    C=hexc(col); B=Mesh(); ico(B,(0,.40,0),(.34,.29,.27),C,3,layer=FLAT); ico(B,(.09,.34,0),(.27,.22,.24),(1,.96,.84),3,layer=FLAT)
    P,F_=loft([V(-.22,.42,0),V(-.48,.52,0),V(-.80,.64,0)],[.09,.10,.13],.03,(0,0,1),12); B.add(P,F_,col=np.array(C)*V(.72,.55,.5),layer=FLAT)
    for z in(-1,1):
        w_=Mesh(); ico(w_,(-.12,-.02,0),(.27,.15,.05),np.array(C)*V(.85,.62,.5),3,layer=FLAT); ico(w_,(-.22,-.05,.02*z),(.20,.09,.05),hexc('#4a6fd0'),2,layer=FLAT); B.merge(w_,mat((-.02,.45,z*.25),rot((1,0,0),-z*wing)@rot((0,0,1),.25)))
        P,F_,N=tube([(.03,.16,z*.09),(.05,.02,z*.10)],.017,6); B.add(P,F_,N,col=hexc('#e8562f'),layer=FLAT); [B.add(*tube([(.05,.025,z*.10),(.05+.11*math.cos(a),.02,z*.10+.11*math.sin(a))],.014,5)[:2],col=hexc('#e8562f'),layer=FLAT) for a in(-.5,0,.5,3.14)]
    h=Mesh(); ico(h,(0,0,0),(.215,.205,.20),C,3,layer=FLAT); [ico(h,(.10,.045,z*.165),(.055,.062,.040),(1,1,1),2,layer=FLAT) for z in(-1,1)]; [ico(h,(.125,.050,z*.195),(.030,.036,.018),(.06,.04,.09),2,layer=FLAT) for z in(-1,1)]; [ico(h,(.02,-.07,z*.17),(.06,.045,.03),hexc('#ff8a5a'),2,layer=FLAT) for z in(-1,1)]
    for sg,a in((1,.55*op),(-1,-.75*op)): P,F_=loft([V(0,0,0),V(.12,.012*sg,0),V(.23,0,0)],[.062,.042,.004],[.042,.030,.004],(0,0,1),10); h.add(P,F_,col=hexc('#e8562f'),T=mat((.185,-.02+.012*sg,0),rot((0,0,1),a)),layer=FLAT)
    [h.add(*tube(curve([(-.05,.18,0),(-.10+.05*k,.30,0),(-.17+.07*k,.36,0)],8),np.linspace(.022,.008,len(curve([(0,0,0),(1,0,0),(2,0,0)],8))),6)[:2],col=np.array(C)*V(.85,.62,.5),layer=FLAT) for k in range(3)]
    B.merge(h,mat((.20,.70,0),rot((0,0,1),hd))); m.merge(B,mat((0,.02,0)))
CHP=[(.10,.10),(.26,.08),(.40,.08),(.54,.08),(.76,.30)]   # chirps: start, length
def bird(F,t,T,D):
    w=void(F,(.055,.20,.10)); m=Mesh(); l=Mesh(); q=two(t); on=max([np.clip(min((t-a)/.02,(a+L+.05-t)/.05),0,1) for a,L in CHP])
    f=lambda x: .11*(on*.9+.06)*np.sin((x-t*4)*17)*np.clip(np.abs(x-.05)/.7-.25,0,1)*np.exp(-(x/5.)**4)-.05*np.exp(-(x/.8)**2)
    wire(l,f,-7,7,1000,.040,mir=1.1); hop=.10*abs(math.sin(np.clip(t/.16,0,1)*np.pi))*(t<.16); birdm(m,round(on*.95,1),round(.10+.20*on,2),round(.05+.35*on*(t>.7)+.1*math.sin(q*30)*on*(t>.7),2)); m2=Mesh(); m2.merge(m,mat((0,hop-.045,0),rot((0,1,0),-.45),1.35)); 
    for i,(a,L) in enumerate(CHP):
        u=(t-a)/.6
        if 0<u<1: d=norm(V(math.cos(.45),.32,math.sin(.45))); ring(m2,V(.55,1.02,.25)+d*(.12+2.1*eo(u)),.09+.50*eo(u),.032*(1-u)*(1.2 if i==4 else 1),d,CY,36)
    dust(m2,40,5,t); return bloom(F.go(w,lerp((.7,1.0,4.3),(.55,.95,3.9),t/D),(.35,.72,0),40,[(m2,True),(l,False)],roll=.02),.7)
CH=[dict(col='#d8402f',col2='#fff0dc',hair='long',haircol='#3a2620',skin='c'),dict(col='#d8402f',col2='#fff0dc',hair='bald',haircol='#3a2620',beard='#6a3a26',skin='a'),dict(col='#d8402f',col2='#fff0dc',hair='afro',haircol='#241818',skin='d'),dict(col='#d8402f',col2='#fff0dc',hair='bun',haircol='#c8803f',skin='b')]
def choir(F,t,T,D):
    w=void(F,(.20,.075,.27)); m=Mesh(); l=Mesh(); q=two(t); a=float(ss(.05,.4,t)*(1-.75*ss(D-.35,D,t)))
    f=lambda x: a*(.10*np.sin((x-t*1.6)*5)+.06*np.sin((x-t*1.6)*10+.5)+.035*np.sin((x-t*1.6)*15+1))*np.clip((np.abs(x)-1.75)/.8,0,1)
    wire(l,f,-8,8,800,.042,mir=1.0)
    for i,c in enumerate(CH):
        x=-1.32+.88*i; mo=round((.25+.65*a+.10*math.sin(q*7+i))*5)/5; m.merge(H((x,.0,.12*(i in(1,2))),-.10*(i-1.5),1.,fit='robe',**c,mouth=mo,wide=.3,blink=1. if (i==1 and .9<t<1.0) else round(.55*a*3)/3,hd=(round(.05*math.sin(q*2+i)/.025)*.025,-.10-round(a*2)*.05),wr=((-.11,1.12,.29),(.11,1.12,.29)),hands=(((.5,.5,.4),(0,0,1)),((-.5,.5,.4),(0,0,1))),res=.014)); bx(m,(x,1.18,.46+.12*(i in(1,2))),(.30,.24,.03),hexc('#33406a'),.01,R=rot((1,0,0),-.5),layer=FLAT)
        for k in range(3):
            u=(t*.8+k/3+i*.13)%1; c_=V(x,1.92,.34)
            if t*.8+i*.13+0>k/3-.0 and a>.1: ring(m,c_+V(-.12*(i-1.5)*-1*u*1.6,1.25*u,.9*u),.10+.42*u,.030*(1-u)*a,(0,.9,.6),CY,36)
    dust(m,40,6,t); return bloom(F.go(w,lerp((.5,1.15,4.6),(-.1,1.25,3.9),t/D),lerp((0,1.06,0),(0,1.12,0),t/D),36,[(m,True),(l,False)]),.7)
# 3 ---- not a string, not a drum, nobody blowing
def poof(m,c,u,r=.9,n=20,col=(.96,.93,.88)):
    if not 0<=u<1: return
    q=np.random.default_rng(int(abs(c[0]*10))+3)
    for i in range(n): a=i*2.4; d=V(math.cos(a),math.sin(a)*.85,q.uniform(-.3,.5))*math.sqrt((i+.5)/n); ico(m,np.asarray(c)+d*r*(.45+.75*eo(u))+V(0,.25*u,0),(.34*(1-u)**.8+.01)*q.uniform(.6,1.25),col,2,layer=FLAT)
def guitarm(m,c,R_):
    q=Mesh(); sh=shapely.union_all([shapely.Point(-.20,0).buffer(.235,24),shapely.Point(.10,0).buffer(.165,24)]).buffer(.07,8).buffer(-.14,8).buffer(.07,8); g=trimesh.creation.extrude_polygon(sh,.10); q.tm(g,col=hexc('#b9582a'),layer=FLAT); g=trimesh.creation.extrude_polygon(sh.buffer(-.018),.008); g.apply_translation((0,0,.10)); q.tm(g,col=hexc('#f0b050'),layer=FLAT)
    lat(q,[(0,0),(.075,0),(.075,.006),(0,.006)],(.05,0,.108),hexc('#8a4428'),26,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(q,[(0,0),(.058,0),(0,.004)],(.05,0,.116),(.10,.06,.09),26,R=rot((1,0,0),np.pi/2),layer=FLAT); bx(q,(.50,0,.118),(.66,.055,.03),hexc('#5d3230'),.004,layer=FLAT); [bx(q,(.27+.07*i,0,.135),(.007,.055,.006),(.9,.88,.8),.0,layer=FLAT) for i in range(8)]; bx(q,(.90,0,.110),(.17,.085,.025),hexc('#3a2620'),.01,layer=FLAT); [ico(q,(.86+.045*k,z*.058,.112),(.013,.018,.013),(.92,.9,.84),1,layer=FLAT) for k in range(3) for z in(-1,1)]; bx(q,(-.24,0,.115),(.035,.15,.022),hexc('#5d3230'),.004,layer=FLAT); [q.add(*tube([(-.24,-.020+.010*i,.134),(.83,-.020+.010*i,.142)],.0022,4)[:2],col=(1,1,.95),layer=FLAT) for i in range(5)]; m.merge(q,mat(c,R_))
def drumm(m,c):
    lat(m,[(0,0),(.46,0),(.46,.52),(.44,.54),(0,.54)],c,hexc('#d8402f'),36,layer=FLAT); lat(m,[(0,.545),(.43,.545)],c,(1,.97,.88),36,layer=FLAT); [ring(m,V(*c)+V(0,y,0),.475,.028,(0,1,0),hexc('#ffc93c'),40) for y in(.03,.52)]; [cyl(m,V(*c)+V(.475*math.cos(a),.05,.475*math.sin(a)),V(*c)+V(.475*math.cos(a+.26*(-1)**k),.50,.475*math.sin(a+.26*(-1)**k)),.011,.011,CRM,5,layer=FLAT) for k,a in enumerate(np.linspace(0,6.283,13)[:-1])]
    for sx in(-1,1): a_=V(*c)+V(sx*.10,.60,.05); b_=a_+V(sx*.52,.40,.20); cyl(m,a_,b_,.020,.024,hexc('#b9713a'),8,layer=FLAT); ico(m,a_,.045,hexc('#b9713a'),2,layer=FLAT)
def trumpetm(m,c,R_):
    q=Mesh(); lat(q,[(.030,0),(.034,.45),(.045,.75),(.08,.95),(.16,1.08),(.27,1.14),(.255,1.145),(.07,.98)],(0,0,0),BRS,32,R=rot((0,0,1),-np.pi/2),layer=FLAT,gloss=.9); a=curve([(.05,0,0),(-.12,0,0),(-.20,-.10,0),(-.12,-.20,0),(.45,-.20,0),(.55,-.10,0),(.45,0,0)],40); P,F_,N=tube(a,.030,9); q.add(P,F_,N,col=BRS,layer=FLAT,gloss=.9); cyl(q,(-.12,0,0),(-.52,0,0),.026,.022,BRS,10,layer=FLAT); lat(q,[(0,0),(.028,0),(.055,.09),(.04,.09)],(-.50,0,0),(.9,.9,.92),18,R=rot((0,0,1),np.pi/2),layer=FLAT)
    for k in range(3): cyl(q,(.10+.11*k,-.27,0),(.10+.11*k,.08,0),.042,.042,BRS,12,layer=FLAT); cyl(q,(.10+.11*k,.08,0),(.10+.11*k,.17,0),.014,.014,(.9,.9,.92),7,layer=FLAT); ico(q,(.10+.11*k,.18,0),(.035,.014,.035),(1,1,.96),2,layer=FLAT)
    m.merge(q,mat(c,R_))
def nothing(F,t,T,D):
    w=void(F,(.07,.09,.24)); m=Mesh(); l=Mesh(); T0=T-t; g=[W('string')-T0+.12,W('drum')-T0+.10,W('blowing')-T0+.42]; X=(-1.85,0.,1.85)
    def f(x):
        y=0*x
        for a,c in zip(g,X):
            u=t-a
            if u>0: r=np.abs(x-c); y=y+.17*np.exp(-u*2.4)*np.cos(r*8-u*15)*np.exp(-((r-u*2.2)/.7)**2)
        return y
    wire(l,f,-8,8,700,.042,mir=1.1)
    for k,(a,c) in enumerate(zip(g,X)):
        in_=back((t-.06-.10*k)/.30) if t>.06+.10*k else 0; u=t-a; b_=.03*math.sin(t*2+k)
        if u<0 and in_>.02:
            q=Mesh(); an=1+.10*math.exp(-max(0,a-t)*9)*math.sin(t*60)
            if k==0: guitarm(q,(-.02,-.05,0),rot((0,1,0),.25)@rot((0,0,1),1.30))
            elif k==1: drumm(q,(0,0,0))
            else: trumpetm(q,(-.22,.95,0),rot((0,1,0),-.35)@rot((0,0,1),.22)); lat(q,[(0,0),(.20,0),(.03,.05),(.025,.72),(0,.72)],(0,0,0),(.35,.30,.42),20,layer=FLAT)
            m.merge(q,mat((c,.05+(b_ if k!=1 else 0)+(.62 if k==0 else 0),0),np.eye(3),in_*an*(1.75,1.35,1.30)[k]))
        poof(m,(c,.62,.1),u/.5)
    if D-t>0: 
        u=ss(W('anything')-T0+.25,D,t); z_=ss(-.5,g[2],t); e=lerp(lerp((-.25,1.08,5.1),(.30,1.0,4.45),z_),(0,.42,3.9),u); return bloom(F.go(w,e,lerp(lerp((-.05,.78,0),(.28,.80,0),z_),(0,.05,0),u),44,[(m,True),(l,False)]),.7)
# 4 ---- the machine
CP=mat((0,1.0,.10)); SPK=(1.95,.92,.12)
def rig(kind='A',t=0.,glow=1.,wild=0.,seed=1,n=8,J_=False):
    m=Mesh(); c,J=cabinet(kind); m.merge(c,CP); q=Mesh(); cables(q,J,t,n,seed,glow,wild); m.merge(q,CP); return (m,J) if J_ else m
def cone(m,t,amp=1.): speaker(m,SPK,1.,.035*amp*math.sin(t*70))
def pullback(F,t,T,D):
    """out from one green cable to the whole thing"""
    w=F.world('shop1'); m=rig(t=t,glow=.8+.2*math.sin(t*9)); cone(m,t,.4); u=ss(-.25,D*1.02,t); e=lerp((.18,1.62,2.05),(.55,1.95,4.6),u); im=F.go(w,e,lerp((.12,1.42,.2),(.12,1.62,0),u),lerp(38,40,u).item(),[(m,True)],ds=lerp(2.6,4.6,u).item(),roll=lerp(-.04,0,u).item()); return bloom(im,lerp(.8,.45,u).item())
def blob(m,c,t,s=1.,sp=1.):
    """a sound that doesn't belong to anything: no name for this shape. Spikes, holes and lumps that keep trading places"""
    q=t*2.6*sp; n=46; k=np.arange(n); y=1-2*(k+.5)/n; a=k*2.39996; D_=np.c_[np.sqrt(1-y*y)*np.cos(a),y,np.sqrt(1-y*y)*np.sin(a)]; g=(.5+.5*np.sin(q*1.9+3.4*D_[:,1]+2.6*D_[:,0]))**1.6+.12*np.sin(q*5+k)
    def f(P):
        nr=np.linalg.norm(P,axis=1)+1e-6; U=P/nr[:,None]; R0=.46+.05*np.sin(P[:,0]*7+q)*np.cos(P[:,1]*6-q*1.2)+((.10+.66*g)[None]*np.exp((U@D_.T-1)*62)).sum(1); return (nr-R0)*.55
    tm=march(f,(-1.3,)*3,(1.3,)*3,.036); P=tm.vertices; k=np.clip((np.linalg.norm(P,axis=1)-.42)/.65,0,1)[:,None]; m.add(P*s+np.asarray(c),tm.faces,n=np.asarray(tm.vertex_normals),col=np.array(CY)*(.50+.75*k),oid=newid(),layer=FLAT)
def weird(F,t,T,D):
    w=F.world('shop1'); m=rig(t=t,glow=.8+.2*math.sin(t*11)); cone(m,t,1.); d=Mesh(); k=back(t/.45); c=V(1.50,2.02+.04*math.sin(t*3),.95); sp=V(1.95,1.30,.25)
    blob(d,c,t,.52*max(k,.02)*(1+.10*ss(D-.5,D,t)))
    for i in range(6): u=(t*1.15+i/6)%1; p=sp+(c-sp)*u*.72+V(.10*math.sin(i*2+u*6),.05*math.sin(i*5),.08*math.cos(i*3)); ico(d,p,(.030+.035*math.sin(np.pi*u))*k,CY,2,layer=FLAT) if k>.1 else None
    u=t/D; return bloom(F.go(w,lerp((2.7,1.75,3.7),(2.1,1.85,3.3),ss(0,1,u)),lerp((1.2,1.68,.2),(1.32,1.75,.3),u),42,[(m,True),(d,True)],ds=3.6),.45)
def growl(F,t,T,D):
    """one huge sound, a wave whose peaks fold back in on themselves"""
    w=F.world('shop1'); q=two(t); a=float(np.exp(-max(0,t-1.75)*2.4)*ss(0,.10,t)); r=np.random.default_rng(int(q*12)+1); sh=V(*r.uniform(-1,1,3))*.016*a; m=Mesh(); g=rig(t=t*3,glow=1.,wild=2.*a); cone(g,t,1.7*a); m.merge(g,mat(sh*.6,rot((0,0,1),r.uniform(-1,1)*.005*a)))
    d=Mesh(); u=np.linspace(0,1,520); ln=eo(t/.40); fo=.95+3.1*ss(.25,1.9,t); c0=V(1.95,1.30,.36); X=1.95-5.9*u*ln; am=.78*ss(0,.10,u)*(.25+.75*a)*(1+.25*u); wv=foldwave(u*ln*13-t*2.2,fo); yc=1.30+.72*ss(0,.22,u); zc=.36+1.15*ss(0,.30,u)
    P=np.c_[X,yc+wv*am,zc]
    for k,(dz,wd,cl) in enumerate(((0,.040,1.),(-.16,.018,.55))): Pt,F_,N=tube(P+V(0,.02*k,dz),(wd*(.35+.65*ss(0,.15,u)))*(.25+.75*a),8); d.add(Pt,F_,N,col=np.array(CY)*cl,emis=1)
    for k in range(3): v=((t*1.1+k/3)%1); ring(d,c0+V(0,0,.9*v),.26+.75*v,.036*(1-v)*a,(0,0,1),CY,44)
    im=F.go(w,V(.55,1.75,4.75)+sh*.4+V(-.15,.05,-.35)*t/D,(-.05,1.70,0),46,[(m,True),(d,False)],ds=4.6,roll=.006*a*math.sin(q*31)); return bloom(im,.5)
# 5 ---- piano keys, of all things
KT=(0,1.0,.74)
def screwdr(m,p,a,out=0.):
    q=Mesh(); cyl(q,(0,0,.0+out),(0,0,.34+out),.020,.020,(.80,.82,.86),8,layer=FLAT); bx(q,(0,0,.02+out),(.055,.012,.05),(.80,.82,.86),.0,layer=FLAT); lat(q,[(0,.33),(.035,.33),(.075,.40),(.082,.55),(.070,.66),(.045,.70),(0,.70)],(0,0,out),hexc('#ffc93c'),12,R=rot((1,0,0),np.pi/2),layer=FLAT); [bx(q,(.078*math.cos(b_),.078*math.sin(b_),.52+out),(.022,.022,.24),hexc('#d8402f'),.006,layer=FLAT) for b_ in np.linspace(0,6.283,7)[:-1]]; m.merge(q,mat(p,rot((0,0,1),a)))
def screwh(m,p,a,out=0.): q=Mesh(); lat(q,[(0,0),(.036,0),(.030,.016),(0,.018)],(0,0,out),(.86,.88,.90),16,R=rot((1,0,0),np.pi/2),layer=FLAT); bx(q,(0,0,.019+out),(.055,.010,.006),INKP,.0,layer=FLAT); cyl(q,(0,0,out),(0,0,-.05),.014,.012,(.7,.72,.76),8,layer=FLAT); m.merge(q,mat(p,rot((0,0,1),a)))
def keyson(F,t,T,D):
    w=F.world('shop1'); T0=T-t; m=rig(t=t,glow=.75); cone(m,t,.0); h=W('stick')-T0+.10; u=t-h; hv=W('strange')-T0-.30; y=(1.62+1.3*(1-back((t-hv)/.45))+.035*math.sin(t*6))*(1-np.clip((t-h+.24)/.24,0,1)**2) if u<0 else .10*math.exp(-u*9)*abs(math.sin(u*21)); 
    if t>hv: kbd(m,mat(V(*KT)+V(0,y,0),rot((0,0,1),(.07*math.sin(t*4.3) if u<0 else .05*math.exp(-u*9)*math.cos(u*25)))),3)
    d=Mesh()
    if 0<=u<.5: [ico(d,V(sx*(1.02+(.25+.09*k)*eo(u/.5)*1.6),.97+(.03+.05*(k%3))*(1+2*u),.55+.13*k),(.05+.04*((k*2)%3))*(1-u/.5),(.96,.93,.88),2,layer=FLAT) for sx in(-1,1) for k in range(6)]
    if u>0:
        for k,(sx,t0) in enumerate(((1,h+.36),(-1,h+.92))):
            v=np.clip((t-t0)/.42,0,1); p=V(sx*.93,1.0-.045,.795); a=-14*v
            if t>t0-.12: screwh(m,p,a,.09*(1-v))
            if t0-.16<t<t0+.55: o=.09*(1-v)+.02+.9*(1-ss(t0-.16,t0-.02,t))+1.2*ss(t0+.44,t0+.56,t); screwdr(m,p,a,o)
    z=ss(h+.15,h+.9,t); z0=ss(0,h,t); e=lerp(lerp((1.25,1.95,4.55),(.80,2.10,4.75),z0),(.75,1.62,3.0),z)+V(0,.02*math.exp(-max(u,0)*8)*math.sin(u*60) if u>0 else 0,0); return bloom(F.go(w,e,lerp(lerp((.25,1.60,0),(.10,1.78,0),z0),(.05,1.18,.3),z),40,[(m,True),(d,False)],ds=4.),.4)
@world
def world_action(R):
    """inside a piano, cut open"""
    w=World(R); m=Mesh(); P,F,U=grid(lambda u,v:(-6+13*u,-2+7*v,-2.4+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#7d2f3a')); wd=hexc('#8a4428')
    bx(m,(.6,-.42,-.75),(5.2,.16,2.9),wd,.02,layer=6); bx(m,(3.05,.45,-.75),(.24,1.9,2.9),wd,.02,layer=6); bx(m,(.05,-.20,-.75),(.24,.28,2.7),np.array(wd)*.8,.02,layer=6); bx(m,(-1.35,-.26,-.75),(.16,.14,2.7),hexc('#2f8f6a'),.02,layer=FLAT)
    bx(m,(1.05,.52,-.75),(.20,.14,2.7),np.array(wd)*.85,.02,layer=6); [bx(m,(1.05,.05,z),(.14,.9,.10),np.array(wd)*.7,.0) for z in(.52,-2.0)]
    bx(m,(2.62,1.06,-.75),(.5,.22,2.7),hexc('#e0a838'),.04,layer=FLAT); bx(m,(-.62,1.10,-.75),(.22,.18,2.7),hexc('#e0a838'),.04,layer=FLAT)
    for i in range(12): z=.42-.205*i; ico(m,(2.55,1.19,z),(.035,.06,.035),(.86,.88,.9),2,layer=FLAT)
    w.add(m); w.light=dict(L=(-.35,.75,.75),center=(.4,.3,0),size=8); w.kw={**DAY,'ambLo':(.36,.30,.50),'ambHi':(.54,.48,.62),'sunC':(1.12,1.0,.84),'ds':3.6,'vig':.3,'bgA':(.2,.08,.12),'bgB':(.2,.08,.12)}; return w
def action(F,t,T,D):
    """key down, hammer up, string rings"""
    w=F.world('action'); T0=T-t; m=Mesh(); d=Mesh(); H1=[(0,W('Piano keys')-T0+.22),(2,W('Piano keys')-T0+.62),(4,W('there to')-T0),(0,W('hammers')-T0+.05),(1,W('strings')-T0+.06)]
    for i in range(12):
        z=.42-.205*i; hits=[a for k,a in H1 if k==i]; pr=0.; hm=0.; vb=0.
        for a in hits:
            pr=max(pr,float(ss(a-.10,a-.02,t)*(1-ss(a+.22,a+.36,t)))); hm=max(hm,float(ss(a-.09,a,t)**1.5*(1-.62*ss(a,a+.12,t))*(1-ss(a+.22,a+.40,t)))); 
            if t>a: vb=max(vb,math.exp(-(t-a)*3.2))
        an=.075*pr; K=Mesh(); bx(K,(-.02,0,0),(3.0,.10,.165),hexc('#e0b070'),.01,layer=6); bx(K,(-1.02,.06,0),(1.02,.035,.182),(1.,.98,.92),.006,layer=FLAT); bx(K,(1.30,.10,0),(.10,.12,.10),(.45,.72,.55),.01,layer=FLAT)
        if i%7 not in(2,6): bx(K,(-.72,.115,-.10),(.46,.09,.10),INKP,.01,layer=FLAT)
        m.merge(K,mat((.05,-.01,z),rot((0,0,1),an)))
        G=Mesh(); cyl(G,(0,0,0),(-.95,.02,0),.024,.020,hexc('#d8a060'),8,layer=FLAT); bx(G,(-.95,.16,0),(.10,.30,.085),hexc('#b9713a'),.012,layer=FLAT); ico(G,(-.95,.335,0),(.105,.135,.075),(1.,.97,.90),3,layer=FLAT); ico(G,(-.95,.29,0),(.108,.07,.077),hexc('#d8402f'),2,layer=FLAT); ico(G,(0,0,0),(.055,.055,.06),(.8,.8,.84),2,layer=FLAT); m.merge(G,mat((1.05,.56,z),rot((0,0,1),-.185*hm+.02)))
        x=np.linspace(-.62,2.55,60); y=1.185+.075*vb*np.sin(np.pi*(x+.62)/3.17)*math.sin(t*95+i); P,F_,N=tube(np.c_[x,y,0*x+z],.013+.012*vb,6); (d if vb>.04 else m).add(P,F_,N,col=np.array(CY) if vb>.04 else (.84,.86,.88),**(dict(emis=1) if vb>.04 else dict(layer=FLAT)))
        for a in hits:
            v=(t-a)/.7
            if 0<v<1: [ring(d,(.12,1.20,z+.05),(.10+.85*eo(v))*(1-.25*k),.030*(1-v),(-.12,.42,.9),CY,44) for k in range(2)]; burst(d,(.12,1.19,z),(t-a)/.22,.22,8,(1,1,.9),.022)
    u=t/D; return F.go(w,lerp((-1.05,1.02,3.55),(-.10,1.0,2.95),u),lerp((-.05,.52,-.2),(.22,.72,-.2),u),42,[(m,True),(d,False)])
@world
def world_guts(R):
    """behind the panels: boards, parts and green wire"""
    w=World(R); m=Mesh(); r=np.random.default_rng(6); wd=hexc('#8a4a2c')
    bx(m,(0,-.05,.2),(6.4,.1,3.),wd,.0,layer=6); bx(m,(0,2.05,.2),(6.4,.1,3.),wd,.0,layer=6); bx(m,(0,1.,-1.0),(6.4,2.2,.08),(.56,.58,.62),.0,layer=FLAT); [bx(m,(s_*3.1,1.,.2),(.1,2.2,3.),wd,.0,layer=6) for s_ in(-1,1)]
    PC=['#2f7f5a','#2a6f8a','#2f7f5a','#8a5a2a']; w.pt=[]
    for i in range(6):
        x=-2.45+.92*i; c=hexc(PC[i%4]); z=-.72+.10*(i%2); bx(m,(x,1.05,z),(.80,1.72,.05),c,.0,layer=FLAT); [cyl(m,(x+a*.34,1.05+b_*.80,z),(x+a*.34,1.05+b_*.80,-.98),.02,.02,(.8,.8,.82),6) for a in(-1,1) for b_ in(-1,1)]
        for k in range(20):
            px,py=x+r.uniform(-.30,.30),1.05+r.uniform(-.74,.74); f=z+.03; ty=k%5
            if ty in(0,1): L=.16; a=r.choice([0,np.pi/2]); dd=V(math.cos(a),math.sin(a),0); p=V(px,py,f+.045); cyl(m,p-dd*L/2,p+dd*L/2,.030,.030,hexc('#e8cfa0'),10,layer=FLAT); [cyl(m,p+dd*o-dd*.009,p+dd*o+dd*.009,.0325,.0325,hexc(q),10,layer=FLAT) for o,q in((-.045,'#d8402f'),(-.012,'#3a2620'),(.022,'#ffc93c'))]; cyl(m,p-dd*.12,p+dd*.12,.007,.007,(.85,.85,.88),5,layer=FLAT)
            elif ty==2: h=r.uniform(.12,.26); cyl(m,(px,py,f),(px,py,f+h),.062,.062,hexc(r.choice(['#4a6fd0','#e8562f','#2a2438'])),14,layer=FLAT); lat(m,[(0,0),(.055,0)],(px,py,f+h+.004),(.86,.88,.9),14,R=rot((1,0,0),np.pi/2),layer=FLAT)
            elif ty==3: lat(m,[(0,0),(.055,0),(.055,.07),(.045,.085),(0,.09)],(px,py,f+.05),(.78,.80,.84),14,R=rot((1,0,0),np.pi/2),layer=FLAT); [cyl(m,(px+.03*a,py,f),(px+.03*a,py,f+.06),.006,.006,(.9,.8,.4),5) for a in(-1,0,1)]
            else: ico(m,(px,py,f+.05),(.06,.05,.03),hexc('#e8a23a'),2,layer=FLAT)
            w.pt.append(V(px,py,f+.06))
    # a corner cobweb-free, one strand for the spider
    w.add(m,sunmask=False); w.light=dict(L=(-.25,.45,.9),center=(0,1,0),size=8); w.kw={**DAY,'ambLo':(.26,.24,.44),'ambHi':(.40,.38,.56),'sunC':(1.06,.98,.84),'ds':3.4,'vig':.4,'TR':3.4,'TP':(0,1.0,1.4),'TC':(.75,.68,.48),'bgA':(.03,.02,.05),'bgB':(.03,.02,.05)}; return w
def spider(m,c,t,s=1.,up=0.,bl=0.):
    B=Mesh(); K=hexc('#4a3a6a'); ico(B,(0,.02,0),(.21,.20,.19),K,3,layer=FLAT); ico(B,(0,-.16,.07),(.13,.12,.12),np.array(K)*1.15,3,layer=FLAT)
    for sx in(-1,1):
        ico(B,(sx*.062,-.13,.175),(.056,.062*(1-.85*bl)+.004,.03),(1,1,1),2,layer=FLAT); ico(B,(sx*.058+.012*math.sin(t*2),-.135,.200),(.026,.030*(1-.9*bl)+.002,.014),(.05,.03,.08),2,layer=FLAT) if bl<.6 else None
        for k in range(4): a=.75-.50*k; w_=.05*math.sin(t*3+k+sx); ln=up*(k<2); p0=V(sx*.13,-.06+.03*k,.02); p1=p0+V(sx*.24,.16+.05*a+w_+.05*ln,.04); p2=p1+V(sx*(.13-.02*ln),-.26*(1-1.7*ln)+.16*a*.5,.05); P=curve([p0,p1,p2],10); P_,F_,N=tube(P,np.linspace(.024,.010,len(P)),6); B.add(P_,F_,N,col=np.array(K)*.8,layer=FLAT)
    m.merge(B,mat(c,np.eye(3),s))
def guts(F,t,T,D):
    """looking for the hammers. Then for the strings"""
    w=F.world('guts'); T0=T-t; m=Mesh(); g=Mesh(); r=np.random.default_rng(12); pt=w.pt
    for k in range(17): a,b_=pt[r.integers(len(pt))],pt[r.integers(len(pt))]; pu=.82+.18*math.sin(t*6+k*1.7); P,F_,N=tube(sag(a,b_,.10+.35*r.random(),22,.28+.35*r.random()),.022,7); g.add(P,F_,N,col=np.array(GR)*pu,emis=2) if k%3 else m.add(P,F_,N,col=hexc(('#e8562f','#ffc93c','#4a6fd0')[k%3 if k%2 else 1]),layer=FLAT)
    st_=W('or any strings')-T0; y=lerp(1.72,1.02,back((t-st_+.10)/.55)).item() if t>st_-.10 else 1.9; xs=1.85
    if t>st_-.12: c=V(xs+.03*math.sin(t*2.2),y,.42); P,F_,N=tube([V(xs,2.0,.42),c+V(0,.12,0)],.0075,5); m.add(P,F_,N,col=(.95,.96,1.),emis=2); e_=W('strings',1)-T0; spider(m,c,t,.86,up=float(ss(e_+.05,e_+.25,t)),bl=1. if e_+.62<t<e_+.72 else 0.)
    u=ss(0,st_+.05,t); v=ss(st_-.15,st_+.65,t); e=lerp(lerp((-1.7,1.15,1.75),(.55,1.05,1.85),u),(1.55,1.02,2.0),v); return bloom(F.go(w,e,lerp(lerp((-1.45,.95,-.6),(.75,1.0,-.6),u),(1.62,1.05,-.2),v),50,[(m,True),(g,False)],roll=lerp(-.05,.0,v).item()),.45)
# 6 ---- two people
import json as _j
US=_j.load(open(__file__.rsplit('k1.py',1)[0]+'us.json')); MS=7.2; NYP,SFP=[np.array(US[k])*MS for k in('ny','sf')]
@world
def world_us(R):
    w=World(R); m=Mesh(); m.add([(-9,-6,0),(9,-6,0),(9,6,0),(-9,6,0)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=np.array([(-9,-6),(9,-6),(9,6),(-9,6)])*.3,col=hexc('#2f6f94'),layer=FLAT)
    pl=shapely.Polygon(np.array(US['us'])*MS).buffer(0); pl=pl.buffer(.03).buffer(-.03); g=trimesh.creation.extrude_polygon(pl.buffer(.10),.06); m.tm(g,col=hexc('#58a0b8'),layer=FLAT); g=trimesh.creation.extrude_polygon(pl,.20); m.tm(g,col=hexc('#f0d9a0'),layer=FLAT)
    r=np.random.default_rng(3)
    def on(x,y): return pl.buffer(-.10).contains(shapely.Point(x,y))
    for i in range(18): x=SFP[0]+.62+.42*(i%3)+r.uniform(-.09,.09); y=-1.05+.42*(i//3)+.14*(i%3)+r.uniform(-.06,.06); (lat(m,[(.13,0),(.05,.16),(0,.19)],(x,y,.20),hexc('#c98a5a'),7,R=rot((1,0,0),np.pi/2),layer=FLAT),lat(m,[(.052,.155),(0,.195)],(x,y,.202),(1,1,1),7,R=rot((1,0,0),np.pi/2),layer=FLAT)) if on(x,y) else None
    for i in range(80): x,y=.55+.24*(i%8)+r.uniform(-.06,.06),-1.5+.29*(i//8)+r.uniform(-.06,.06); lat(m,[(.055,0),(0,.13)],(x,y,.20),hexc('#5f9a5a'),6,R=rot((1,0,0),np.pi/2),layer=FLAT) if on(x,y) and np.hypot(x-NYP[0],y-NYP[1])>.3 else None
    w.add(m); w.light=dict(L=(-.5,.55,.8),center=(0,0,0),size=11); w.kw={**DAY,'ambLo':(.30,.32,.54),'ambHi':(.46,.48,.66),'sunC':(1.05,.98,.86),'ds':7.,'vig':.35}; return w
def lamp(m,p,k,t):
    if k<=.02: return
    p=np.asarray(p); cyl(m,(p[0],p[1],.2),(p[0],p[1],.2+.42*k),.018,.018,(.25,.16,.2),7,layer=FLAT); ico(m,(p[0],p[1],.24+.44*k),.085*k*(1+.05*math.sin(t*5)),GR,3,emis=2)
def usmap(F,t,T,D):
    """two lights, a whole country apart"""
    w=F.world('us'); T0=T-t; m=Mesh(); d=Mesh(); tx=Mesh(); a=[W('two people')-T0-.02,W('two people')-T0+.40]
    for p,a0,lb,off,x in ((NYP,a[0],('New York','State'),(1.42,-.12,.30),0),(SFP,a[1],('San','Francisco'),(-1.18,.10,.30),0)):
        k=back((t-a0)/.3) if t>a0 else 0.; lamp(d,p,k,t+x); v=(t-a0)/.8
        if 0<v<1: ring(d,(p[0],p[1],.30),.1+.7*eo(v),.030*(1-v),(0,0,1),GR,44)
        k=back((t-a0-.12)/.3) if t>a0+.12 else 0.
        if k>.03: L_=Mesh(); [addtext(L_,q_,(0,.22-.46*i_,0),.38,Yl,depth=.05,emis=2) for i_,q_ in enumerate(lb)]; tx.merge(L_,mat((p[0]+off[0],p[1]+off[1],off[2]),rot((1,0,0),.44),k))
    k=back((t-(W('early')-T0-.05))/.32) if t>W('early')-T0-.05 else 0.
    if k>.03: L_=Mesh(); addtext(L_,'early 1960s',(0,0,0),.52,(1,.98,.93),depth=.06,emis=2); tx.merge(L_,mat((-.42,1.98,.40),rot((1,0,0),.44),k))
    u=eo(t/D); return bloom(F.go(w,lerp((-.42,-4.3,8.4),(-.42,-2.75,6.7),u),lerp((-.42,.30,0),(-.42,.30,.0),u),42,[(m,True),(d,False),(tx,False)]),.6)
def splitf(F,a,b_,k=1.,sh=.05,cx=.25):
    """two pictures side by side, a leaning paper-coloured line between; k slides the line in"""
    H_,W_=a.shape[:2]; y=np.arange(H_)[:,None]; x=np.arange(W_)[None]; e=W_*.5+W_*sh*(.5-y/H_)*2; dx=int(W_*cx); A_=np.roll(a,-dx,1); B_=np.roll(b_,dx,1); o=np.where((x<e)[...,None],A_,B_); lw=W_*.0045*k; q=np.clip(lw-np.abs(x-e)+.5,0,1)[...,None]; return (o*(1-q)+np.array((255,247,232))*q).astype('u1')
def house(m,x,z,w_,h,d_,col,roof,r,lit_=None,trim=(1,.97,.9),snow=True,win=True):
    bx(m,(x,h/2,z),(w_,h,d_),hexc(col),.0,layer=FLAT); P=V((-w_/2-.18,h-.05,0),(w_/2+.18,h-.05,0),(0,h+w_*.52,0)); g=trimesh.creation.extrude_polygon(shapely.Polygon([p[:2] for p in P]),d_+.3); g.apply_translation((x,0,z-d_/2-.15)); m.tm(g,col=hexc(roof),layer=FLAT)
    if snow: 
        for sx in(-1,1): c=V(x+sx*(w_/4+.09),h+w_*.26-.02,z); an=math.atan2(w_*.52+.05,w_/2+.18); bx(m,c+V(sx*.04,.10,0),(math.hypot(w_*.57,w_/2+.18)+.1,.13,d_+.42),(.86,.92,1.),.05,R=rot((0,0,1),-sx*an),layer=FLAT)
    zf=z+d_/2
    if win:
        for i,(a,b_) in enumerate(((-.27,.62),(.27,.62),(-.27,.26),(.27,.26))):
            L_=lit_==i; bx(m,(x+a*w_,h*b_+.1,zf+.01),(w_*.24+.12,h*.24+.12,.05),trim,.0,layer=FLAT); bx(m,(x+a*w_,h*b_+.1,zf+.045),(w_*.24,h*.24,.03),(1.,.86,.42) if L_ else (.13,.16,.33),.0,**(dict(emis=2) if L_ else dict(layer=FLAT))); bx(m,(x+a*w_,h*b_+.1,zf+.065),(.045,h*.24,.02),trim,.0,layer=FLAT); bx(m,(x+a*w_,h*b_+.1,zf+.065),(w_*.24,.045,.02),trim,.0,layer=FLAT)
        bx(m,(x,.55,zf+.02),(.52,1.1,.06),hexc('#d8402f'),.0,layer=FLAT)
@world
def world_town(R):
    """a small town in New York State, snow, one window lit"""
    w=World(R); m=Mesh(); r=np.random.default_rng(8); P,F,U=grid(lambda u,v:(-16+32*u,.12*np.sin(u*14)*np.sin(v*7)+.5*(1-v)**2,-16+24*v),40,30); m.add(P,F,col=(.72,.80,.98),angle=70,layer=FLAT)
    P,F,U=grid(lambda u,v:(-16+32*u,.16+.0*u,1.6+1.9*v),1,1); m.add(P,F,col=(.40,.46,.66),layer=FLAT); [m.add(*tube([(-16,.17,z),(16,.17,z)],.03,4)[:2],col=(.34,.39,.60),layer=FLAT) for z in(2.1,2.9)]
    house(m,.1,-1.3,2.5,2.5,2.2,'#c85a4a','#4a3450',r,lit_=2); house(m,-3.6,-1.6,2.3,2.3,2.2,'#4a7fa0','#33304f',r); house(m,3.7,-1.7,2.4,2.4,2.2,'#d8a24a','#4a3450',r); house(m,-7.3,-1.9,2.5,2.4,2.2,'#5a8a6a','#33304f',r); house(m,7.4,-1.9,2.5,2.4,2.2,'#7a6ac0','#33304f',r)
    bx(m,(1.9,1.2,-6.5),(1.7,3.8,1.7),(.93,.94,1.),.0,layer=FLAT); lat(m,[(1.05,0),(0,2.9)],(1.9,3.1,-6.5),hexc('#4a3450'),4,R=rot((0,1,0),np.pi/4),layer=FLAT); bx(m,(.6+1.3,2.6,-5.62),(.45,.7,.05),(.13,.16,.33),.0,layer=FLAT)
    for i in range(16): x=-15+2*i+r.uniform(-.6,.6); pine(m,x,.3,-8.5-r.random()*2,r.uniform(2.4,4.2),i,(.16,.36,.40))
    for x in(-1.7,1.95): pine(m,x,.0,.05,1.5,int(x*3)+9,(.20,.44,.40))
    q=V(-1.35,.1,1.35); cyl(m,q,q+V(0,2.3,0),.035,.03,(.14,.12,.22),8); ico(m,q+V(0,2.4,0),.13,(1.,.90,.60),2,emis=2); lat(m,[(.20,0),(0,.14)],q+V(0,2.5,0),(.14,.12,.22),12)
    ico(m,(-3.2,8.2,-24),(1.1,1.1,.2),(1.,.97,.85),3,emis=2); [ico(m,(r.uniform(-20,20),r.uniform(4,16),-25),r.uniform(.03,.08),(.85,.9,1.),1,emis=2) for i in range(90)]
    w.add(m); w.light=dict(L=(-.45,.65,.65),center=(0,1.5,0),size=13); w.kw={**DAY,'ambLo':(.17,.20,.44),'ambHi':(.32,.37,.64),'sunC':(.62,.68,.98),'bgA':(.13,.16,.38),'bgB':(.05,.06,.20),'ds':9.,'vig':.3,'TR':3.2,'TP':(-.6,1.0,.9),'TC':(.95,.70,.36)}; return w
@world
def world_hill(R):
    """a steep street in San Francisco, fog, one window lit"""
    w=World(R); m=Mesh(); r=np.random.default_rng(9); sl=.30; hy=lambda x: sl*x
    P,F,U=grid(lambda u,v:(-12+24*u,hy(-12+24*u),1.0+5*v),1,1); m.add(P,F,col=(.44,.42,.54),layer=FLAT); P,F,U=grid(lambda u,v:(-12+24*u,hy(-12+24*u)+.10,-1.2+2.4*v),1,1); m.add(P,F,col=(.74,.70,.74),layer=FLAT)
    cs=['#e8a0a0','#8fc0c8','#f0d080','#b8a0d8','#90c090','#f0b080','#9ab0e0']
    for i in range(9):
        x=-9.4+2.35*i; y=hy(x)-.5; c=np.array(hexc(cs[i%7])); W_=2.2; h=4.2; bx(m,(x,y+h/2,-2.3),(W_,h,2.2),c,.0,layer=FLAT); tr=(1,.97,.92)
        lp_=shapely.Polygon([(-W_/2-.08,0),(W_/2+.08,0),(0,1.25)]); g=trimesh.creation.extrude_polygon(lp_,2.3); g.apply_translation((x,y+h,-3.4)); m.tm(g,col=c*.86,layer=FLAT); bx(m,(x,y+h,-1.17),(W_+.16,.12,.14),tr,.0,layer=FLAT); lat(m,[(0,0),(.24,0),(.24,.04),(0,.04)],(x,y+h+.45,-1.10),tr,20,R=rot((1,0,0),np.pi/2),layer=FLAT)
        for k,yy in enumerate((1.55,3.05)):   # bay windows
            bx(m,(x-.45,y+yy,-1.05),(.95,1.15,.42),c*1.06,.0,layer=FLAT); [bx(m,(x-.45,y+yy+s_*.60,-1.03),(1.05,.09,.50),tr,.0,layer=FLAT) for s_ in(-1,1)]; L_=(i==4 and k==1)
            for a in(-.24,.24): bx(m,(x-.45+a,y+yy,-.835),(.38,.86,.03),(1.,.86,.42) if L_ else (.24,.26,.42),.0,**(dict(emis=2) if L_ else dict(layer=FLAT))); bx(m,(x-.45+a,y+yy+.02,-.815),(.38,.04,.02),tr,.0,layer=FLAT)
        bx(m,(x+.62,y+1.45,-1.18),(.55,1.3,.08),hexc(('#8a3a34','#33406a','#2f6f5a')[i%3]),.0,layer=FLAT); bx(m,(x+.62,y+3.05,-1.18),(.50,.86,.06),tr,.0,layer=FLAT); bx(m,(x+.62,y+3.05,-1.14),(.38,.74,.04),(.24,.26,.42),.0,layer=FLAT)
        [bx(m,(x+.62,y+.72-.12*q,-.98+.16*q),(.62,.14,.2),(.86,.80,.82),.0,layer=FLAT) for q in range(3)]
    q=V(1.35,hy(1.35)+.1,.95); cyl(m,q,q+V(0,2.5,0),.04,.03,(.18,.14,.24),8); ico(m,q+V(0,2.62,0),.16,(1.,.90,.62),2,emis=2)
    w.add(m); w.light=dict(L=(-.35,.60,.75),center=(0,2,0),size=14); w.kw={**DAY,'ambLo':(.32,.30,.50),'ambHi':(.48,.46,.62),'sunC':(.66,.60,.70),'bgA':(.62,.56,.68),'bgB':(.44,.42,.60),'ds':9.,'vig':.3,'TR':3.4,'TP':(-.5,3.2,.3),'TC':(.85,.62,.32)}; return w
_sn=np.random.default_rng(1).uniform(0,1,(150,4))
def snow(m,t):
    for a,b_,c,e in _sn: y=(b_-t*(.09+.05*e))%1; ico(m,(-6+12*a+.15*math.sin(t*1.3+e*9),5.4*y,-1.0+6*c),.018+.014*e,(1,1,1),1,emis=2)
def fog(im,t,F):
    """bands of fog sliding across"""
    H_,W_=im.shape[:2]; x=np.arange(W_)[None]/W_; y=np.arange(H_)[:,None]/H_; f=0
    for k,(yc,wd,sp,a) in enumerate(((.80,.13,.035,.55),(.62,.07,-.05,.30),(.24,.09,.028,.42),(.95,.12,-.03,.6))): e=yc+.035*np.sin(x*7+k*2+t*sp*18)+.02*np.sin(x*17-t*sp*25+k); f=np.maximum(f,a*np.exp(-((y-e)/wd)**2)*(.75+.25*np.sin(x*9+t*sp*30+k*3)))
    f=np.asarray(f)[...,None]; return (im*(1-f)+np.array((214,202,220))*f).astype('u1')
def towns(F,t,T,D):
    """same night, two towns"""
    u=ss(0,D,t); s1=Mesh(); snow(s1,t+3); a=F.go(F.world('town'),lerp((-.2,1.75,9.0),(-.45,1.45,5.4),u),lerp((-.2,1.75,-1),(-.5,1.10,-1),u),40,[(s1,False)]); b_=F.go(F.world('hill'),lerp((.1,2.3,10.4),(-.35,2.9,6.2),u),lerp((.1,2.1,-1),(-.42,2.72,-1),u),40); b_=fog(b_,t,F); return splitf(F,a,b_,1.)
MA=dict(fit='shirt',col='#f4efe2',col2='#4a5a86',hair='short',haircol='#8a5a34',skin='a',glasses=True,shoe='#3a2620')
MB=dict(fit='suit',col='#4a7a5a',col2='#33304f',hair='afro',haircol='#3a2622',skin='b',shoe='#3a2620')
def bench2(kind,t,seed,x=.1,sc=.78):
    m=Mesh(); c,J=cabinet(kind); q=Mesh(); q.merge(c); g=Mesh(); cables(g,J,t,7,seed,.8+.2*math.sin(t*7)); q.merge(g); m.merge(q,mat((x,.99,-.05),np.eye(3),sc)); return m
def twomen(F,t,T,D):
    """one puts the keys on. The other pushes them off"""
    T0=T-t; q=two(t); pu=W('put')-T0; on=W('on',2)-T0 if False else W('and the other one')-T0-.42; wo=W("wouldn't")-T0
    # left: keys held up, then set down on the bench
    v=float(ss(pu-.1,on,q)); y=1.02+.34*(1-v)-.0; z=.68+.10*(1-v); m=bench2('A',t,1); kbd(m,mat((.1,y,z),rot((1,0,0),.18*(1-v)),.72),3); X=.1; hw=.72*.98
    m.merge(H((X-.0,.0,1.40),math.pi,1.02,**MA,chest=(0,1.27,.06),headp=(0,1.59,.11),hd=(round(.10*math.sin(q*.9),2),.26),wr=((-.50,round(y/1.02+.02,2),round((1.40-z)/1.02+.10,2)),(.50,round(y/1.02+.02,2),round((1.40-z)/1.02+.10,2))),hands=(((.2,-.1,1),(.6,-.6,0)),((-.2,-.1,1),(-.6,-.6,0))),curl=.45),np.eye(4)) if False else None
    p=V(-.62,0,1.18); hy=round(y+.03,2); m.merge(H(p,math.pi-.50,1.,**MA,chest=(0,1.27,.05),headp=(0,1.59,.10),hd=(-.15,round(.22+.04*math.sin(q*3),2)),wr=((-.30,hy,.50),(.16,hy,.46)),hands=(((.3,-.1,1),(0,-1,0)),((-.2,-.1,1),(0,-1,0))),curl=.4))
    ei=lerp((1.05,1.95,3.75),(.75,1.85,3.35),t/D); a=F.go(F.world('ny'),ei,(-.12,1.32,.1),40,[(m,True)],ds=4.); a=bloom(a,.4)
    # right: keys waiting on the bench, one push
    s_=float(ss(wo-.22,wo+.10,q)); fl=max(0.,t-wo-.06); kx=.20*s_+.10*fl; kz=.50+.50*s_+.9*fl; ky=1.02-(4.9*max(0,fl-.03)**2 if fl>.03 else 0); kr=2.6*max(0,fl); n=bench2('B',t,8,-.35); vis=ky>-.2
    if vis: kbd(n,mat((.35+kx,max(ky,.05),kz),rot((1,0,0),kr)@rot((0,1,0),-.25*s_),.60),2)
    R_=rot((0,1,0),math.pi+.30); p=V(-.55,0,1.22); hx=.35+min(kx,.40)-.60*.50-.10; loc=lambda q_: tuple(np.round(R_.T@(V(*q_)-p),2)); wr=(loc((-.35,.95,.80)),loc((max(hx,-.1),1.10,.62))); wr=(loc((max(hx,-.1),1.09,.64+.25*s_)),loc((-.95,.98,1.0)))
    n.merge(H(p,math.pi+.30,1.,**MB,chest=(round(-.02-.05*s_,2),1.27,.05),headp=(round(-.02-.05*s_,2),1.59,.09),hd=(round(-.25*s_-.10,2),.18),wr=wr,hands=(((-.6,.0,.8),(-.7,0,-.6)),None),curl=.15))
    b_=F.go(F.world('sf'),lerp((-.45,1.95,3.75),(-.15,1.85,3.45),t/D),(.30,1.22,.1),40,[(n,True)],ds=4.); b_=bloom(b_,.4); return splitf(F,a,b_)
# 7 ---- who won
def tiny(m,p,k,t,yaw=0.):
    """twenty different synths, all of them with piano keys"""
    r=np.random.default_rng(k*7+1); C=['#d8402f','#2f8f8a','#ffc93c','#4a6fd0','#2a2438','#e8e2d2','#7a5cc8','#e8764f','#5a9a6a','#b9713a']; c=hexc(C[(k*3+k//5)%10]); q=Mesh(); W_=1.12; hb=.16; bx(q,(0,hb/2,0),(W_,hb,.52),c,.02,layer=FLAT); kbd(q,mat((0,hb+.005,.25)),2,w=.064,L=.25,body=False)
    a=(.95,1.30,.75,1.42)[k%4]; T_=mat((0,hb,-.03),rot((1,0,0),a)); g=Mesh(); hh=(.24,.42,.20,.34)[k%4]; bx(g,(0,.02,-hh/2),(W_-.04,.05,hh),np.array(c)*.82 if k%3 else (.16,.13,.2),.01,layer=FLAT)
    n=int(r.integers(4,8)); 
    for i in range(n): x=-W_/2+W_*(i+.5)/n; 
    for i in range(n):
        x=-W_/2+W_*(i+.5)/n; [lat(g,[(0,0),(.035,0),(.030,.03),(0,.03)],(x,.045,-hh*f),hexc(C[int(r.integers(0,10))]) if k%2 else CRM,10,layer=FLAT) for f in((.35,.75) if hh>.22 else (.5,))]
    q.merge(g,T_); (bx(q,(W_*.32,hb+.10,-.16),(.22,.10,.03),GR,.0,emis=2) if k%5==0 else None); m.merge(q,mat(p,rot((0,1,0),yaw),1.18))
@world
def world_window(R):
    w=World(R); m=Mesh(); br=hexc('#a8483a'); W_,H_=7.6,3.9
    [bx(m,c,s_,br,.0) for c,s_ in(((-W_/2-1.5,2.4,0),(3.,6.,.5)),((W_/2+1.5,2.4,0),(3.,6.,.5)),((0,H_+1.45,0),(W_+.1,2.1,.5)))]; bx(m,(0,.14,.05),(W_+.3,.42,.7),hexc('#2f6f5a'),.02,layer=FLAT); bx(m,(0,-.4,2),(16,.7,6),(.52,.50,.60),.0,layer=FLAT)
    bx(m,(0,2.1,-1.75),(W_,4.2,.1),hexc('#ffc65a'),.0,emis=2); bx(m,(0,.32,-.8),(W_,.06,1.9),hexc('#a85f3a'),.0,layer=6); [bx(m,(s_*(W_/2-.0),2.1,-.8),(.1,4.2,2.),hexc('#c8803f'),.0) for s_ in(-1,1)]; [bx(m,(s_*W_/2,2.1,.28),(.16,3.7,.16),hexc('#2f6f5a'),.02,layer=FLAT) for s_ in(-1,1)]; bx(m,(0,H_+.02,.28),(W_+.3,.20,.2),hexc('#2f6f5a'),.02,layer=FLAT)
    w.Y=[.35+.0,1.20,2.05,2.90]; [bx(m,(0,y-.035,-.95),(W_-.1,.07,.85),hexc('#8a4a30'),.0,layer=6) for y in w.Y[1:]]
    for k in range(20): i,j=k%5,k//5; tiny(m,(-2.95+1.475*i,w.Y[j],-.82),k,0)
    bx(m,(0,H_+.86,.36),(5.6,.95,.14),hexc('#2f6f5a'),.03,layer=FLAT); bx(m,(0,H_+.86,.44),(5.35,.72,.04),(1,.96,.86),.02,layer=FLAT); addtext(m,'SYNTHESIZERS',(0,H_+.66,.48),.50,hexc('#d8402f'),depth=.06)
    for i in range(12): x=-3.6+.6*i; P,F,U=grid(lambda u,v:(x+.6*u,H_+.36-.42*v-.05*np.sin(np.pi*u)*(v>.9),.28+.85*v),6,2); m.add(P,F[:,::-1],col=hexc('#d8402f') if i%2 else (1,.96,.88),layer=FLAT)
    q=V(5.4,-.05,1.7); w.add(m,sunmask=False); w.light=dict(L=(-.22,.22,.95),center=(0,2,0),size=11); w.kw={**DAY,'ambLo':(.34,.32,.52),'ambHi':(.52,.50,.66),'sunC':(1.08,.98,.86),'ds':7.,'vig':.3,'TR':5.5,'TP':(0,3.3,.2),'TC':(1.0,.82,.52)}; return w
def shopw(F,t,T,D):
    w=F.world('window'); m=Mesh(); u=ss(-.35,D*.95,t); d=Mesh(); r=np.random.default_rng(2)
    for k in range(3): v=((t*.55+k/3)%1); P,F_,U=grid(lambda a,b_:(-3.8+.9*a+k*2.9+.6*b_,.4+3.4*b_,.30+0*a),1,1) if False else (None,)*3
    return bloom(F.go(w,lerp((-1.0,1.85,3.0),(.25,2.25,7.5),u),lerp((-1.3,1.65,-.9),(0,2.48,0),u),44,[(m,True),(d,False)]),.3)
@world
def world_duel(R):
    """a stage split down the middle"""
    w=World(R); m=Mesh(); 
    for s_,c,c2 in((-1,'#c8503f','#a83c34'),(1,'#3f74ac','#2f5a90')):
        P,F,U=grid(lambda u,v:(s_*7.*(u if s_>0 else 1-u),6*v,-2.2+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U*2,col=hexc(c)); P,F,U=grid(lambda u,v:(s_*7.*(u if s_>0 else 1-u),0*u,-2.2+7*v),1,1); m.add(P,F[:,::-1],n=np.tile([0,1.,0],(4,1)),uv=U*2,col=hexc(c2),layer=6)
        lat(m,[(0,0),(1.72,0),(1.72,.34),(1.66,.40),(0,.40)],(s_*1.95,0,-.35),(1,.95,.84),52,layer=FLAT); [ring(m,(s_*1.95,y,-.35),1.73,.030,(0,1,0),hexc('#ffc93c'),60) for y in(.06,.32)]
    bx(m,(0,3,-2.17),(.07,6,.06),(1,.97,.90),.0,layer=FLAT); bx(m,(0,.005,1.3),(.07,.02,7),(1,.97,.90),.0,layer=FLAT)
    w.add(m,sunmask=False); w.light=dict(L=(-.25,.70,.75),center=(0,1.2,0),size=11); w.kw={**DAY,'ambLo':(.34,.30,.50),'ambHi':(.52,.48,.62),'sunC':(1.10,1.0,.86),'ds':6.2,'vig':.3}; return w
def rosette(m,c,s,a,t):
    q=Mesh(); n=20; an=np.linspace(0,2*np.pi,n*4+1); rr=.30+.035*np.cos(an*n); sh=shapely.Polygon(np.c_[rr*np.cos(an),rr*np.sin(an)]).buffer(0); g=trimesh.creation.extrude_polygon(sh,.05); q.tm(g,col=hexc('#ffc93c'),layer=FLAT); lat(q,[(0,0),(.20,0),(.20,.03),(0,.03)],(0,0,.05),(1,.97,.88),30,R=rot((1,0,0),np.pi/2),layer=FLAT); addtext(q,'1st',(0,-.065,.085),.17,hexc('#d8402f'),depth=.02)
    for sx in(-1,1): g=trimesh.creation.extrude_polygon(shapely.Polygon([(-.075,0),(.075,0),(.085,-.55),(0,-.47),(-.085,-.55)]),.02); q.tm(g,col=hexc('#e8a82a'),T=mat((sx*.08,-.20,-.02),rot((0,0,1),sx*(.22+.03*math.sin(t*3)))),layer=FLAT)
    m.merge(q,mat(c,rot((0,1,0),a),s))
MEL=[(0,0),(.30,4),(.60,7),(.90,12),(1.20,7),(1.50,16),(1.80,12)]
def duel(F,t,T,D):
    """both machines, and a prize that hasn't quite made up its mind"""
    w=F.world('duel'); T0=T-t; m=Mesh(); d=Mesh(); both=W('both')-T0; end=W('at the end')-T0; rt=W('right one')-T0; q=two(t)
    pa=float(ss(both-.05,both+.1,t)*(1-ss(both+.52,both+.62,t))); pb=float(ss(both+.55,both+.7,t)*(1-ss(both+1.25,both+1.35,t)))
    k=[0,4,7,12,16][int(q*8)%5]; A_=Mesh(); c,J=cabinet('A'); A_.merge(c,mat((0,0,-.10))); g=Mesh(); cables(g,J,t,7,1,.75+.25*pa); A_.merge(g,mat((0,0,-.10))); kbd(A_,mat((0,0.07,.50)),3,press={12+k:1.} if pa>.5 else {}); m.merge(A_,mat((-1.86,.44,-.42),rot((0,1,0),.16),1.12))
    B_=Mesh(); c,J=cabinet('B'); B_.merge(c,mat((0,0,-.10))); g=Mesh(); cables(g,J,t,8,8,.75+.25*pb); B_.merge(g,mat((0,0,-.10))); i=int(q*8)*5%12; plates(B_,mat((0,.08,.46)),on={i:1.} if pb>.5 else {}); m.merge(B_,mat((1.86,.44,-.42),rot((0,1,0),-.16),1.12))
    for x,a0,pp in((-1.95,both,pa),(1.95,both+.60,pb)):
        for j in range(3):
            v=(t-a0-.17*j)/.75
            if 0<v<1: ring(d,(x,1.25,.35+.5*v),.25+1.35*eo(v),.040*(1-v),(0,.05,1),CY,56)
    # the rosette hangs on the left, then lifts and hangs in the middle
    u=float(ss(rt-.15,rt+.55,t)); k0=back((t-.10)/.35) if t>.10 else 0.; sw=.10*math.sin(t*2.2)*(1-u); p=lerp((-1.95,2.20,.12),(0,2.18+.05*math.sin(t*2),.75),u)+V(0,.35*math.sin(np.pi*u),0); rosette(m,p,max(k0,.02)*lerp(.86,1.12,u).item(),u*2*np.pi+(.35*math.sin((t-rt)*2.4) if u>.99 else 0)+sw,t) if k0>.02 else None
    e=ss(0,D,t); return bloom(F.go(w,lerp((0,1.75,6.5),(0,1.65,5.75),e),lerp((0,1.22,0),(0,1.28,0),e),42,[(m,True),(d,False)]),.4)
SH=[(0,flatline),(D4[0],tap),(D4[1],motor),(D4[2],bird),(D4[3],choir),(D4[4],nothing),(W("It's")-.14,pullback),(W('and it can make')+1.0 if False else W('it can')+.62,weird),(s.growl-.04,growl),(W('So')-.12,keyson),(W('Piano keys')-.12,action),(W('and there')-.06,guts),(W('In the early')-.14,usmap),(W('building')-.12,towns),(W('One of them')-.14,twomen),(W('The keys won')-.14,shopw),(W('But I want')-.12,duel)]
class R:
    def __init__(o,SH,lab=()): o.S=sorted(SH,key=lambda q:q[0]); o.lab=list(lab); o.dur=s.dur
    def frame(o,F,T):
        i=max(k for k,q in enumerate(o.S) if q[0]<=T+1e-6); a=o.S[i][0]; b_=o.S[i+1][0] if i+1<len(o.S) else o.dur; return labels(np.ascontiguousarray(o.S[i][1](F,T-a,T,b_-a)),T,o.lab)
LAB=[(W('synthesizer'),W('synthesizer')+1.45,'synthesizer','a machine that makes sound out of electricity')]
REEL=R(SH,LAB)
