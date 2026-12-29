"""Schrodinger vs Heisenberg in a teal void. 276 frames; Myth of Sisyphus from 33.78 s, the drop at frame 156. The cat wins."""
from duel import *
DROP=156
sch=dict(body='male',hair=(.11,.055,.028),cloth=(.30,.20,.11),iris=(.15,.55,.45),shirt=(.9,.88,.84),tie=('bow',(.02,.25,.25)))
SC_=Fighter('sc',10,**sch); glasses(SC_)
hei=dict(body='fumi',hair=(.72,.50,.22),cloth=(.085,.11,.20),iris=(.20,.45,.95),shirt=(.9,.9,.92),tie=('tie',(.45,.04,.06)))
HE=Fighter('he',20,**hei); HE2=Fighter('hg',20,**hei)
floor=Bag()
for i in range(-14,14):
    for j in range(-10,24): floor.box((i+.5,j+.5,-.06),(1,1,.1),(i+j)%2)
FL=floor.make('floor',[paint('f0',(.015,.085,.095),50),paint('f1',(.03,.15,.16),51)])
CARD=paint('card',(.55,.36,.17),57); DK=paint('cardk',(.20,.12,.05),55); TAPE=paint('tape',(.72,.60,.36),56)
BX=Vector((0,1.0,0))
def box_(shake,openk,g):
    b=Bag(); R=Matrix.Rotation(shake*math.sin(g*2.3),4,'Y')
    w,d,h=.82,.70,.62
    b.box((0,0,.02),(w,d,.04),1)
    for sx in(-1,1): b.box((sx*w/2,0,h/2),(.035,d,h),0); b.box((0,sx*d/2,h/2),(w,.035,h),0)
    b.box((0,-d/2-.022,h*.5),(w*.18,.01,h),2)
    for sx in(-1,1):
        a=sx*(openk*2.3+.06*abs(shake)*40*max(0,math.sin(g*1.7+sx))); F=Matrix.Translation((sx*w/2,0,h))@Matrix.Rotation(a,4,'Y'); v,f=Bag().box((-sx*w/4,0,.0),(w/2,d,.03)).V,None
        t=Bag().box((-sx*w/4,0,0),(w/2,d,.03)); b.add(([F@x for x in t.V],t.F),0)
    b.V=[R@x+BX for x in b.V]; return b
BOXO=blank('box',[CARD,DK,TAPE])
FUR=paint('catfur',(.95,.45,.10),58); FUR2=paint('catfur2',(.98,.86,.66),59); CEY=glow('cateye',(.45,1.2,.35),64); PUP=paint('catpup',(.02,.02,.02),53)
GH=glow('ghost',(.25,.95,1.0),66); GH2=glow('ghost2',(.75,1.3,1.4),65)
def cat_(o,at,yaw,s,g,walk=0,sit=1,paw=0,mats=None):
    b=Bag()
    if sit: b.ball((0,.05,.17),.17,0,(1,1,1.05)); b.ball((0,-.06,.25),.12,1,(1,1,1.25))
    else: b.ball((0,.05,.27),.15,0,(1,1.7,.95)); b.ball((0,-.12,.29),.11,1)
    for i,(x,y) in enumerate(((-.09,-.14),(.09,-.14),(-.11,.20),(.11,.20))):
        sw=.09*math.sin(g*.7+(0 if i in(0,3) else math.pi))*walk
        if sit and i>1: b.ball((x*1.3,.06,.06),.075,0,(1,1.4,.8)); continue
        top=(x,y,.24); foot=(x,y+sw,.02+max(0,sw)*.3)
        if i==1 and paw: foot=(x+.02,y-.20,.30+.06*math.sin(g*.9)); 
        b.tube([top,foot],[.042,.034],0); b.ball(foot,.042,1)
    hz=.50 if sit else .46; hy=-.10 if sit else -.24
    b.ball((0,hy,hz),.15,0,(1.1,.95,.95)); b.ball((0,hy-.11,hz-.04),.07,1,(1.25,.8,.8))
    for sx in(-1,1):
        b.tube([(sx*.09,hy,hz+.09),(sx*.125,hy,hz+.22)],[.058,.002],0,8)
        b.ball((sx*.062,hy-.132,hz+.025),.033,2,(1,.5,1.15)); b.ball((sx*.062,hy-.150,hz+.025),.012,3,(.7,.5,2.0))
        for k in(-1,1): b.tube([(sx*.05,hy-.17,hz-.04),(sx*.21,hy-.14,hz-.04+k*.025)],[.0028,.001],1,4)
    tl=[(0,.20,.12),(.16,.28,.14),(.22,.20,.30+.04*math.sin(g*.2)),(.20+.05*math.sin(g*.17),.20,.48)] if sit else [(0,.28,.30),(0,.38,.42),(.04*math.sin(g*.3),.40,.58),(.09*math.sin(g*.3),.34,.70)]
    b.tube(tl,[.045,.04,.034,.022],0,8)
    T=Matrix.Translation(at)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(s,4); b.V=[T@x for x in b.V]
    if mats: b.m=[1 if k in(1,2) else 0 for k in b.m]
    b.into(o)
CAT=blank('cat',[FUR,FUR2,CEY,PUP]); GHOST=blank('ghostcat',[GH,GH2]); WAV=blank('wav',[glow('wv',(.2,1.0,.75),67),VH]); SPK=blank('spk',[VB,VH])
MINT=glow('mint',(.35,1.0,.8),67); RG2=glow('rg2',(.5,1.0,.9),66)
Boom(BX+Vector((0,0,.8)),DROP+1,1.0,16,RG2)
for f0,p in((188,(-1.0,.2,0)),(188,(1.0,.2,0))): Boom(Vector(p)+Vector((0,0,.5)),f0,.55,8)
rr=random.Random(8); FLAPS=[(Vector((rr.uniform(-1,1),rr.uniform(-1,.4),rr.uniform(.6,1.8))).normalized(),rr.uniform(3,6),rr.uniform(.12,.3)) for _ in range(16)]
DEB=blank('debris',[CARD,DK,TAPE])
skies((.004,.020,.040),(.03,.30,.27),(.02,.12,.16),(.07,.33,.33),(.010,.004,.045),(.16,.45,.40),(.07,.06,.22),(.20,.55,.45))
BASE=dict(lit=(1.0,1.05,1.02),shd=(.28,.40,.56),fog=((.01,.09,.10),8,40,.92),rimc=(.3,1.0,.75))
def pz(n,t,loop=True): return pose(n,t,loop)
def arms(p,up,fore=-20,q='R'): return twist(twist(p,f'DEF-upper_arm.{q}',(1,0,0),up),f'DEF-forearm.{q}',(1,0,0),fore)
S0=Vector((-.95,.55,0)); H0=Vector((.98,.60,0))
def scene(g):
    G=int(g); two=G-G%2; li=[]; X=dict(BASE); S.MOOD[0]=io((g-84)/80); xdo(G); FL.hide_render=False
    teal=(.3,1.0,.8); warm=(1.0,.75,.45); blue=(.35,.55,1.0)
    opened=g>=DROP
    if not opened: box_(.02+.05*io((g-110)/40),0,g).into(BOXO)
    elif g<DROP+30:
        b=Bag(); t=(g-DROP)/24
        for i,(d,v,s) in enumerate(FLAPS): p=BX+Vector((0,0,.4))+d*v*t+Vector((0,0,-3.5*t*t)); b.box(p,(s,s*.8,.03),0,Matrix.Rotation(t*9+i,4,Vector((1,i%3,.5)).normalized()))
        b.into(DEB); box_(0,1,g).into(BOXO)
    else: box_(0,1,g).into(BOXO)
    # ---- the two men
    pa=arms(pz('Idle_Loop',two*.6),-35,-40); 
    he_at=H0.copy(); jump=0
    if G<40: pass
    fall=max(0,g-188)
    if G>=40:
        if fall==0:
            a=pz('Idle_FoldArms_Loop',two*.6) if G<84 else arms(pz('Spell_Simple_Idle_Loop',two),-30*io((g-118)/8),-10)
            if opened: a=arms(arms(pz('Idle_Loop',two),-60,-70),-60,-70,'L')
            if G<156:                               # he is never in just one place
                j=((G//4)%2); d=Vector((.30,0,0))
                HE.put(a,H0+(d if j else -d),yaw_to(-.3,-1),wind=(.3 if j else -.3,0,0)); HE.face(ALL_Fun=.5,MTH_Fun=.7,BRW_Angry=.3)
                HE2.put(a,H0+(-d if j else d)*.9+Vector((0,.45,0)),yaw_to(-.3,-1)); HE2.face(ALL_Fun=.5,MTH_Joy=.6,EYE_Joy_L=1)
                X['tint']=[]
            else: HE.put(a,H0,yaw_to(-.4,-1),wind=(.3,.3,.1)); HE.face(ALL_Surprised=1,MTH_A=.8)
        else:
            HE.put(mix(pz('Idle_Loop',0),pose('Death01',min(57,fall*2.6)),io(fall/5)),H0+Vector((.25,.1,0)),yaw_to(-.5,-1),flat=fall>15); HE.face(EYE_Close=1,MTH_O=.6)
    if fall==0:
        k=io((g-92)/10); a=arms(arms(pz('Idle_Loop',two*.6),-30-45*k,-40),-20-50*k,-40,'L')
        if opened: a=arms(arms(pz('Idle_Loop',two),-70,-80),-70,-80,'L')
        SC_.put(a,S0,yaw_to(.35,-1),wind=(.05*math.sin(g*.2),0,.05+.3*k)); SC_.face(ALL_Fun=.4*(1-opened),MTH_Fun=.8*(1-opened),ALL_Surprised=float(opened),MTH_A=.8*opened,EYE_Close=1 if G in(20,21,60) else 0)
    else:
        SC_.put(mix(pz('Idle_Loop',0),pose('Death01',min(57,fall*2.4)),io(fall/6)),S0+Vector((-.25,.15,0)),yaw_to(.6,-1),flat=fall>16); SC_.face(EYE_Close=1,MTH_O=.5)
    # ---- the cat, both and neither
    if 92<=g<DROP:
        k=eo((g-92)/14); an=g*.09
        if g<138 or (G//3)%2: cat_(CAT,BX+Vector((-.34*k,0,.55+.55*k+.05*math.sin(g*.2))),.3,.85*max(.05,k),g,sit=1)
        if g<138 or not (G//3)%2: cat_(GHOST,BX+Vector((.34*k,0,.55+.55*k-.05*math.sin(g*.2))),-.3,.85*max(.05,k),g,sit=1,mats=1)
        P=[[BX+Vector((math.cos(j/40*6.28)*(.95*k),math.sin(j/40*6.28)*.6*k,.8+.6*k+.10*math.sin(j/40*6.28*5-g*.5+q*3))) for j in range(41)] for q in(0,1)]
        ribbons(WAV,P,[.016,.007],[0,1])
    if 12<=g<40 and (G//6)%2==0: cat_(GHOST,BX+Vector((0,.0,.52)),0,.6,g,mats=1)
    if 134<=g<DROP: burst(SPK,BX+Vector((0,-.45,.45)),.5+.5*(g-134)/22,6+int((g-134)/3),two,.012)
    if opened:                                       # out it walks, alive
        v=g-DROP
        if v<26:
            u=v/26; p=BX.lerp(Vector((0,-.45,0)),u)+Vector((0,0,.5+1.7*math.sin(math.pi*u)-.5*u)); cat_(CAT,p,.25*math.sin(u*6),1.25+.35*u,g,walk=1,sit=0)
        elif g<232:
            u=io((g-186)/34); paw=1 if 182<=g<196 else 0; cat_(CAT,Vector((0,lerp(-.45,-1.15,u),0)),.0 if not paw else .35,1.6,g,walk=1 if 0<u<1 else 0,sit=0 if g<222 else 1,paw=paw)
        else: cat_(CAT,Vector((0,-1.15,0)),0,1.65,g,sit=1,paw=1 if on(G,246,262) else 0)
    # ---- the camera: the box, then the man who will not sit still, then up and in
    if G<40:
        k=io((g-8)/30); M=set_cam((lerp(.45,-.1,k),lerp(-.9,-3.7,k),lerp(1.15,1.45,k)),(lerp(0,-.42,k),lerp(1.0,.8,k),lerp(.45,1.05,k)),lerp(34,28,k),lerp(9,-2,k),g)
    elif G<84:
        k=io((g-40)/44); M=set_cam((lerp(-.15,.45,k),lerp(-2.3,-1.9,k),lerp(.75,1.15,k)),(lerp(.85,.98,k),.7,lerp(1.15,1.38,k)),lerp(28,33,k),lerp(-9,-3,k),g,.003)
    elif G<134:
        k=io((g-84)/50); M=set_cam((lerp(-1.3,.3,k),lerp(-2.8,-3.3,k),lerp(2.5,1.7,k)),(0,.9,lerp(.85,1.2,k)),25,lerp(6,-4,k),g,.004)
    elif G<DROP:
        k=io((g-134)/22); M=set_cam((0,lerp(-1.6,-.9,k),lerp(1.25,.85,k)),(0,1.0,lerp(.65,.55,k)),lerp(30,36,k),lerp(-5,8,k),g,.004+.03*k*k); X['speed']=.5*k
    elif G<188:
        v=g-DROP; k=io(v/30); M=set_cam((lerp(.5,-.2,k),lerp(-3.2,-2.9,k),lerp(.35,.55,k)),(0,.3,lerp(1.5,1.0,k)),lerp(23,27,k),lerp(-10,0,k),g,.015+.12*math.exp(-v/7))
        if v<3: X['ink']=(BX+Vector((0,0,.8)),v,(14,60,70),(215,255,240))
        elif v<8: X['star']=(BX+Vector((0,0,.9)),(v-3)/5,(150,255,215))
    elif G<214:
        k=io((g-188)/26); M=set_cam((lerp(.9,.55,k),lerp(-3.6,-3.9,k),lerp(2.3,1.9,k)),(0,-.2,lerp(.55,.65,k)),27,lerp(-6,0,k),g,.05*math.exp(-(g-188)/5))
    else:
        k=io((g-214)/62); M=set_cam((lerp(.35,0,k),lerp(-3.4,-3.05,k),lerp(.45,.75,k)),(0,-1.1,lerp(.75,.98,k)),lerp(30,36,k),lerp(4,0,k),g,.002)
    C=BX+Vector((0,-.4,1.0))
    li+=[(C,teal,3.5,.5+1.3*io((g-92)/40)),(Vector((H0.x+.6,H0.y-1.2,1.9)),blue,3.5,.8),(Vector((S0.x-.6,S0.y-1.2,1.9)),warm,3.5,.9)]
    if g>=222: li.append((Vector((.8,-2.0,1.3)),warm,3,1.2))
    X['bloom']=.15+.35*io((g-134)/22)*(1-io((g-176)/20))
    return *M,li,X
if __name__=='__main__': main(scene,276)
