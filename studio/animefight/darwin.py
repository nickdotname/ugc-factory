"""Darwin vs Lamarck on the savanna at sunset. 288 frames; Subway Maintenance from 9.6 s, the drop at frame 156."""
from duel import *
DROP=156
DA=Fighter('da',10,'fumi',hair=(.60,.58,.55),cloth=(.10,.085,.06),iris=(.30,.45,.40),brow=(.55,.52,.48),coat=.75,shirt=(.85,.82,.74),tie=('bow',(.03,.03,.03)))
beard(DA,(.82,.80,.76),.17,1.2)
LA=Fighter('la',20,'male',hair=(.62,.62,.66),cloth=(.035,.09,.26),iris=(.45,.30,.08),brow=(.2,.15,.12),coat=.62,shirt=(.94,.93,.90))
b=Bag(); z=LA.hb.z
for k in range(5): b.ball((0,LA.chest(z-.09-k*.028)+.022,z-.085-k*.028),.020+.004*k,0,(1.5,.5,.7))
LA.part('cravat','J_Bip_C_UpperChest',b,[LA.paint('crv',(.95,.94,.92),8)])
b=Bag(); b.tube([(0,LA.hb.y-.075,LA.ez),(0,LA.hb.y-.15,LA.ez-.07),(0,LA.hb.y-.14,LA.ez-.20)],[.035,.028,.008]); b.ring((0,LA.hb.y-.115,LA.ez-.03),.03,.012,1,Matrix.Rotation(.9,4,'X'))
LA.part('tail','J_Bip_C_Head',b,[LA.paint('wig',(.70,.70,.74),2),LA.paint('rib',(.03,.03,.04),9)])
b=Bag(); R_=random.Random(4)
for i in range(-12,12):
    for j in range(-9,24): b.box((i*1.1,j*1.1,-.07),(1.1,1.1,.1),R_.choice((0,0,0,1)))
for i in range(260):
    x,y=R_.uniform(-9,9),R_.uniform(-5,16)
    if abs(x)<2.4 and -3<y<3: continue
    for k in range(3): b.tube([(x+k*.06,y,0),(x+k*.06+R_.uniform(-.08,.08),y,R_.uniform(.14,.42))],[.025,.001],2,4)
def acacia(x,y,h):
    b.tube([(x,y,0),(x+.1,y,h*.55),(x-.25,y,h)],[.22,.15,.08],3)
    b.tube([(x+.1,y,h*.55),(x+.7,y,h*.95)],[.10,.05],3)
    for dx,dz,r in((-.7,0,1.0),(.3,.22,1.15),(1.1,-.05,.8)): b.ball((x+dx,y,h+dz),r,4,(1.3,1,.32))
for x,y,h in((-6.5,9,4.4),(5.5,13,5.0),(-2,19,3.8),(9,6,3.6),(-11,15,5)): acacia(x,y,h)
LAND_=b.make('savanna',[paint('s0',(.68,.40,.09),50),paint('s1',(.56,.31,.07),51),paint('grass',(.82,.58,.10),52),paint('trunk',(.14,.065,.03),55),paint('leafa',(.14,.27,.045),56)])
# the one high branch
b=Bag(); b.tube([(3.4,2.0,0),(3.2,2.0,2.6),(2.4,1.9,3.75)],[.20,.12,.05],0)
for dx,dy,dz in((0,0,0),(.45,.1,.15),(-.25,-.1,.2),(.2,0,.38),(.7,0,-.1)): b.ball((2.35+dx,1.9+dy,3.8+dz),.34,1,(1.2,1,.6))
SNACK=b.make('snack',[paint('trk2',(.16,.075,.03),55),paint('lf2',(.20,.50,.06),56)])
YEL=paint('gir',(.95,.60,.08),57); SPOT=paint('spot',(.30,.11,.02),58); HORN=paint('horn',(.12,.06,.03),59); EYE_=glow('geye',(.02,.015,.01),53); MUZ=paint('muz',(.98,.84,.60),54)
def giraffe(b,at,neck,yaw,s=1.0,walk=0,g=0,chew=0,droop=0):
    t=Bag()
    for i,(x,y) in enumerate(((-.20,-.28),(.20,-.28),(-.20,.34),(.20,.34))):
        sw=.22*math.sin(g*.55+(0 if i in(0,3) else math.pi))*walk
        t.tube([(x,y,.92),(x,y+sw*.4,.48),(x,y+sw,.04+max(0,sw)*.25)],[.085,.055,.048],0); t.tube([(x,y+sw,.06),(x,y+sw-.02,0)],[.065,.075],2)
    t.ball((0,.03,1.05),.34,0,(.9,1.45,.85))
    base=Vector((0,-.33,1.18)); d=Vector((0,-.42+.3*(1-droop),1)).normalized() if not droop else Vector((0,-1,.55)).normalized(); top=base+d*neck
    t.tube([base-d*.08,base.lerp(top,.5),top],[.17,.115,.095],0)
    for k in range(int(neck/.2)): c=base.lerp(top,(k+.6)/(int(neck/.2)+.3)); r=lerp(.15,.10,(k+.6)/(int(neck/.2)+.3)); t.ball(c+Vector(((-1)**k*r*.62,-r*.62,0)),.055,1,(1,.6,1.2))
    for x,y,z_ in((-.29,-.10,1.12),(.29,.12,1.02),(-.27,.28,1.0),(.26,-.22,1.0),(0,.0,1.33),(.12,.34,1.27)): t.ball((x,y,z_),.085,1,(.6,1,.9))
    h=top+Vector((0,-.09,.07)); cz=.018*math.sin(g*1.1)*chew
    t.ball(h,.14,0,(.95,1.15,.95)); t.ball(h+Vector((0,-.17,-.055+cz)),.09,3,(1,1.15,.85))
    for sx in(-1,1):
        t.tube([h+Vector((sx*.06,.03,.10)),h+Vector((sx*.08,.04,.27))],[.022,.018],0); t.ball(h+Vector((sx*.08,.04,.28)),.033,2)
        t.tube([h+Vector((sx*.11,.06,.05)),h+Vector((sx*.27,.08,.09))],[.045,.004],0); t.ball(h+Vector((sx*.075,-.135,.035)),.030,4)
    t.tube([(0,.50,1.12),(0,.68,.85),(0,.72,.55)],[.035,.025,.018],0); t.ball((0,.72,.52),.06,2)
    T=Matrix.Translation(at)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(s,4); b.add(([T@v for v in t.V],t.F)); b.m[-len(t.F):]=t.m
    return T@h
GIR=blank('giraffes',[YEL,SPOT,HORN,MUZ,EYE_])
BIRD=[paint('fb',(.11,.075,.05),58),paint('fbe',(.62,.52,.38),59),paint('beak',(1.0,.55,.05),54),paint('wing',(.26,.15,.08),55)]
FIN=blank('finches',BIRD); STR=blank('stretch',[glow('st',(1.0,.75,.15),64),glow('st2',(1.3,1.2,.8),65)])
def finch(b,p,d,flap,s,beak):
    d=Vector(d).normalized(); side=d.cross(Vector((0,0,1))).normalized(); up=side.cross(d); R=Matrix((side,d,up)).transposed().to_4x4(); t=Bag()
    t.ball((0,0,0),.07,0,(.85,1.35,.85)); t.ball((0,.015,-.022),.055,1,(.8,1.2,.8)); t.ball((0,.085,.035),.048,0)
    t.tube([(0,.115,.035),(0,.115+.05*beak,.022)],[.022*beak,.001],2,6)
    for sx in(-1,1): t.add(([Vector((sx*.04,.05,.01)),Vector((sx*.19,-.01,.01+.13*flap)),Vector((sx*.04,-.06,.01))],[(0,1,2)]),3); t.ball((sx*.025,.115,.055),.011,0)
    t.tube([(0,-.08,0),(0,-.17,.02)],[.03,.008],3,4)
    b.add(([Vector(p)+R@(v*s) for v in t.V],t.F)); b.m[-len(t.F):]=t.m
rr=random.Random(9); FL_=[(rr.uniform(0,6.28),rr.uniform(.35,1.5),rr.uniform(.6,2.6),rr.uniform(.6,1.4),rr.uniform(0,6),rr.choice((.6,1.0,1.6))) for _ in range(70)]
Boom((1.0,.3,1.1),DROP+1,.9,14,RG)
skies((.09,.035,.25),(1.0,.42,.06),(.55,.10,.22),(1.0,.55,.20),(.02,.14,.30),(.98,.72,.30),(.30,.28,.42),(1.0,.82,.55),stars=.25,seed=11)
BASE=dict(lit=(1.16,.98,.78),shd=(.44,.28,.52),fog=((.90,.35,.10),12,60,.8),rimc=(1.0,.60,.15))
def arms(p,up,fore=-20,q='R'): return twist(twist(p,f'DEF-upper_arm.{q}',(1,0,0),up),f'DEF-forearm.{q}',(1,0,0),fore)
L0=Vector((.85,.0,0)); D0=Vector((-.95,.1,0)); G0=Vector((2.0,1.7,0))
def scene(g):
    G=int(g); two=G-G%2; li=[]; X=dict(BASE); S.MOOD[0]=io((g-DROP)/40); xdo(G); LAND_.hide_render=False
    b=Bag(); birds=Bag()
    if g<198: SNACK.hide_render=False
    # ---- the stretched one, and its child
    neck=lerp(.75,2.45,io((g-44)/30))
    if g<198:
        giraffe(b,G0,neck,yaw_to(-.1,-1) if g<70 else yaw_to(.15,-1),1.15,chew=float(g>=74),g=g)
        if g>=86:
            k=eo((g-86)/10); giraffe(b,Vector((1.55,-.45,0)),.62,yaw_to(-.2,-1),.62*max(.1,k),g=g,walk=0)
        if 44<=g<76:
            P=[[G0+Vector((sx*(.55+.08*math.sin(g*.6+j)),-.5,z)) for j,z in enumerate((1.1,1.1+1.7*io((g-44)/30)))] for sx in(-1,1)]
            for p in list(P): P.append([p[1]+Vector((-.14,0,-.22)),p[1],p[1]+Vector((.14,0,-.22))])
            ribbons(STR,P,.035,[0,0,1,1])
    else:                                            # selection: the short necks walk off, the tall ones stay
        SNACK.hide_render=True
        for i,(x,n) in enumerate(((-2.1,.55),(-1.05,1.0),(0,2.3),(1.05,.7),(2.1,1.95))):
            short=n<1.5; u=max(0,g-222-i*3) if short else 0
            giraffe(b,Vector((x+(math.copysign(u*.055,x if x else 1)),3.4+u*.035,0)),n,yaw_to(math.copysign(1,x),.6) if u>0 else yaw_to(0,-1),.95,walk=1 if u>0 else 0,g=g+i*5,chew=float(not short),droop=0)
    b.into(GIR)
    # ---- Lamarck
    if g<DROP:
        if g<86: k=io((g-40)/8); a=arms(arms(pose('Idle_Loop',two*.6,True),-40-90*k,-10),-40-90*k,-10,'L'); LA.face(ALL_Fun=.5,MTH_A=.7*k,BRW_Fun=1); yw=yaw_to(.1,-1)
        elif g<112: a=arms(arms(pose('Idle_Loop',two*.6,True),-60,-105),-60,-105,'L'); a=twist(a,'DEF-neck',(1,0,0),22); LA.face(ALL_Surprised=1,MTH_O=1,EYE_Surprised=.6); yw=yaw_to(.35,-1)
        else: a=pose('Idle_FoldArms_Loop',two*.6,True); LA.face(ALL_Angry=.8,BRW_Angry=1); yw=yaw_to(-.55,-1)
        LA.put(a,L0,yw,wind=(.1*math.sin(g*.2),0,.06))
    else:
        v=g-DROP
        if v<42:
            a=arms(arms(pose('Jump_Loop',10),-80+40*math.sin(g*1.3),-50),-80-40*math.sin(g*1.3),-50,'L'); LA.put(a,L0+Vector((.02*v,0,.06*abs(math.sin(g*.8)))),yaw_to(-.4,-1),wind=(.5,.2,.3),flat=True); LA.face(ALL_Surprised=1,MTH_A=1,EYE_Close=1)
    # ---- Darwin
    if g<198:
        if g<112: a=pose('Idle_Loop',two*.6,True); DA.face(ALL_Fun=.2,EYE_Close=1 if G in(30,31) else 0)
        else:
            k=io((g-118)/10); a=arms(pose('Idle_Loop',two*.6,True),-40-70*k,-20); t=io((g-150)/6); a=mix(a,pose('Punch_Cross',track([(150,2),(156,7),(197,9)],g)),t); DA.face(ALL_Angry=.5*t,ALL_Fun=.4*(1-t),MTH_A=t,BRW_Angry=t)
        DA.put(a,D0,yaw_to(.45,-1),wind=(.1,0,.05+.4*io((g-118)/20)))
    elif g>=236:
        a=arms(pose('Idle_Loop',two*.6,True),-25,-105); DA.put(a,(-.1,-.1,0),yaw_to(0,-1),wind=(.12,0,.06)); DA.face(ALL_Fun=.6,MTH_Fun=.8,BRW_Fun=.6,EYE_Joy_L=1 if on(G,256,270) else 0)
    # ---- finches
    if 108<=g<198:
        for i,(ph,r,z,sp,w,beak) in enumerate(FL_):
            app=cl((g-108-i*.55)/10)
            if app<=0: continue
            def orbit(t): an=ph+t*.13*sp; return D0+Vector((math.cos(an)*r,math.sin(an)*r*.7,z+.15*math.sin(t*.25+w)+3*(1-app)))
            def path(t):
                u=cl((t-DROP+8-(i%18)*.7)/16); p=orbit(t); tg=L0+Vector((math.cos(ph+t*.3*sp)*.45*r,-.25+math.sin(ph+t*.3*sp)*.3,.35+z*.6)); return p.lerp(tg,u*u*(3-2*u))+Vector((0,-.5*math.sin(math.pi*u),.5*math.sin(math.pi*u)))
            p=path(g); finch(birds,p,path(g+1)-p,math.sin(g*1.9+w),1.25,beak)
    if g>=236:
        for i,(x,z) in enumerate(((-.55,1.72),(.42,1.95),(-.8,2.3),(.75,1.35))):
            u=eo((g-236-i*5)/14); p=Vector((x,-.3,z))+Vector(((-1)**i*3*(1-u),0,1.5*(1-u))); 
            if i==0: p=p.lerp(DA.at('J_Bip_L_UpperArm')+Vector((.07,.0,.10)),u)
            finch(birds,p,((-1)**(i+1)*.4,-1,0),math.sin(g*1.7+i)*(.2 if u>.9 else 1),1.0 if i==0 else 1.5,(1.0,1.6,.6,1.0)[i])
    birds.into(FIN)
    # ---- cameras: from the top of the neck down
    if G<40:
        k=io((g-6)/32); M=set_cam((lerp(.4,.2,k),lerp(-1.5,-4.1,k),lerp(2.5,1.2,k)),(lerp(2.0,1.05,k),lerp(1.3,.5,k),lerp(2.3,1.3,k)),lerp(34,27,k),lerp(8,-2,k),g)
    elif G<86:
        k=io((g-40)/46); M=set_cam((lerp(-.2,.3,k),lerp(-4.3,-4.8,k),lerp(.4,.7,k)),(1.45,.8,lerp(1.35,2.0,k)),25,lerp(-6,2,k),g,.006*(g<76))
    elif G<112:
        k=io((g-86)/26); M=set_cam((lerp(.45,.7,k),lerp(-3.4,-2.9,k),lerp(1.7,1.35,k)),(1.2,-.1,lerp(.95,1.05,k)),lerp(29,33,k),lerp(5,0,k),g,.002)
    elif G<DROP:
        k=io((g-112)/44); M=set_cam((lerp(-2.0,-.3,k),lerp(-3.0,-3.9,k),lerp(.55,1.7,k)),(lerp(-.9,-.2,k),.2,lerp(1.5,1.25,k)),lerp(30,24,k),lerp(-8,3,k),g,.004+.015*k)
    elif G<198:
        v=g-DROP; k=io(v/40); M=set_cam((lerp(.3,-.5,k),lerp(-3.9,-4.5,k),lerp(.5,1.6,k)),(lerp(.6,.4,k),.2,1.2),lerp(26,25,k),lerp(-9,2,k),g,.012+.11*math.exp(-v/7))
        if v<3: X['ink']=(Vector((.8,.1,1.2)),v,(150,40,20),(255,226,150))
        elif v<8: X['star']=(Vector((.8,-.1,1.2)),(v-3)/5,(255,180,40))
    elif G<236:
        k=io((g-198)/38); M=set_cam((lerp(-1.4,.2,k),lerp(-4.4,-3.2,k),lerp(2.6,1.9,k)),(lerp(-.3,0,k),3.4,lerp(1.2,1.9,k)),lerp(22,30,k),lerp(-4,0,k),g,.003)
    else:
        k=io((g-236)/52); M=set_cam((lerp(.45,.1,k),lerp(-2.9,-2.5,k),lerp(.65,.95,k)),(-.08,0,lerp(1.35,1.42,k)),32,lerp(3,0,k),g,.002)
    li+=[(Vector((-1.5,-1.6,2.0)),(1.0,.70,.35),5,.7),(Vector((2.0,-1.2,2.2)),(1.0,.82,.5),5,.6)]; X['bloom']=.15
    return *M,li,X
if __name__=='__main__': main(scene,288)
