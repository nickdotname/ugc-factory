"""Galileo vs Aristotle in a bright morning square. 264 frames; Hair of the Dog from 3.23 s, the drop at frame 144."""
from duel import *
DROP=144
GA=Fighter('ga',10,'male',hair=(.50,.50,.52),cloth=(.20,.035,.045),iris=(.20,.35,.65),brow=(.3,.3,.32),coat=.80,trousers=(.06,.03,.04))
beard(GA,(.62,.62,.64),.13,1.05)
b=Bag()
for k in range(30): a=k/30*6.283; b.ball((math.cos(a)*.082,GA.hb.y+math.sin(a)*.078+.008,GA.hb.z-.012),.024,0,(1,1,.55))
GA.part('ruff','J_Bip_C_Neck',b,[GA.paint('ruffm',(.93,.92,.88),8)])
AR=Fighter('ar',20,'fumi',hair=(.40,.36,.32),cloth=(.90,.86,.74),iris=(.45,.25,.06),brow=(.25,.2,.16),coat=0,trousers=(.90,.86,.74))
beard(AR,(.45,.40,.36),.075,1.15)
b=Bag()
for k in range(22): a=k/22*6.283; b.ball((math.cos(a)*.090,AR.hb.y+math.sin(a)*.096,AR.ez+.055+.012*math.sin(a)),.016,0,(1,1,.6))
AR.part('wreath','J_Bip_C_Head',b,[AR.paint('gold',(.90,.68,.12),7)])
ROBE=blank('robe',[AR.paint('robec',(.95,.91,.78),9),AR.paint('hem',(.92,.66,.10),7)])
def robe():
    """a long cream robe with a gold hem and a fold of it over the left shoulder"""
    W_=AR.at; up=Vector((0,0,1))
    sd=W_('J_Bip_L_UpperArm')-W_('J_Bip_R_UpperArm'); sd.z=0; sd.normalize(); fr=up.cross(sd).normalized()
    if (AR.eyes()-W_('J_Bip_C_Head')).dot(fr)<0: fr=-fr
    b=Bag(); N_=28; rings=[]
    def mid(n): return (W_(f'J_Bip_L_{n}')+W_(f'J_Bip_R_{n}'))/2, W_(f'J_Bip_L_{n}')-W_(f'J_Bip_R_{n}')
    levels=[(W_('J_Bip_C_Chest')+up*.07,None,.150,.125),(W_('J_Bip_C_Spine'),None,.135,.118),(W_('J_Bip_C_Hips'),None,.172,.135)]
    for n,ra,rb,dz in(('LowerLeg',.175,.135,0),('Foot',.215,.165,.05)):
        c,d=mid(n); levels.append((c+up*dz,d,ra,rb))
    for c,d,ra,rb in levels:
        if d is not None: ra=max(ra,abs(d.dot(sd))/2+.10); rb=max(rb,abs(d.dot(fr))/2+.10)
        rings.append([c+sd*math.cos(k/N_*6.283)*ra*(1+.06*math.sin(k/N_*6.283*7)*(c.z<.7))+fr*math.sin(k/N_*6.283)*rb*(1+.06*math.sin(k/N_*6.283*7)*(c.z<.7)) for k in range(N_)])
    for r in rings: b.V+=r
    for i in range(len(rings)-1):
        for k in range(N_): x=i*N_+k; y=i*N_+(k+1)%N_; b.F.append((x,y,y+N_,x+N_)); b.m.append(0)
    for r,w in((rings[0],.014),(rings[-1],.028)): b.tube(r+r[:2],[w]*(N_+2),1,6)
    sh=W_('J_Bip_L_UpperArm')-sd*.035+up*.055; hip=W_('J_Bip_C_Hips')-sd*.15; ch=W_('J_Bip_C_Chest')
    for side in(1,-1):
        path=[hip+fr*.13*side+up*.02,ch.lerp(hip,.45)+fr*.165*side,ch+sd*.045+fr*.16*side+up*.07,sh+fr*.085*side,sh+up*.035]
        L=[];R=[]
        for i,p in enumerate(path):
            t=(path[min(i+1,4)]-path[max(i-1,0)]).normalized(); w=t.cross(fr).normalized()*(.055 if i<3 else .045); L.append(p-w); R.append(p+w)
        q=len(b.V); b.V+=L+R
        for i in range(4): b.F.append((q+i,q+i+1,q+i+6,q+i+5)); b.m.append(0)
        for E_ in(L,R): b.tube([p+fr*.006*side for p in E_],[.009]*5,1,6)
    b.into(ROBE)
STONE=paint('stone',(.82,.74,.60),56); STONE2=paint('stone2',(.55,.46,.36),57); HOLE=paint('hole',(.09,.06,.07),55)
TB=Vector((-2.3,2.6,0)); TH=8.4
def tower_():
    b=Bag(); R=1.15
    b.tube([(0,0,0),(0,0,TH)],[R,R*.96],0,28)
    for t in range(6):
        z=1.4*t+1.35; b.ring((0,0,z),R*1.02,.09,1)
        for k in range(14):
            a=k/14*6.283; c=(math.cos(a)*R,math.sin(a)*R,z-.55); Rm=Matrix.Rotation(a,4,'Z'); b.box(c,(.07,.28,.62),2,Rm); b.ball((c[0],c[1],z-.24),.15,2,(1,1,1))
    b.ring((0,0,TH),R*.99,.12,1)
    for k in range(14): a=k/14*6.283; b.box((math.cos(a)*R,math.sin(a)*R,TH+.28),(.16,.16,.45),0,Matrix.Rotation(a,4,'Z'))
    o=b.make('tower',[STONE,STONE2,HOLE]); o.location=TB; return o
TOWER=tower_()
# the platform Galileo leans out from
b=Bag(); b.box((0,0,0),(1.9,1.0,.18),1); b.box((0,0,-.3),(1.2,.6,.4),0); LEDGE=b.make('ledge',[STONE,STONE2]); LZ=TH-.1; LP=Vector((-.75,1.7,LZ)); LEDGE.location=LP+Vector((-.35,.15,-.09))
b=Bag(); R_=random.Random(2)
for i in range(-12,12):
    for j in range(-9,22): b.box((i*1.0+.5*(j%2),j*1.0,-.08),(.97,.97,.1),R_.randrange(3))
PLAZA=b.make('plaza',[paint('pv0',(.62,.44,.30),50),paint('pv1',(.54,.36,.26),51),paint('pv2',(.68,.52,.36),52)])
b=Bag()
for x,y,h,w,c in((-9,14,4,3,0),(-5,17,5.5,3.2,1),(-1,19,3.6,3,2),(3,17,6,3.4,0),(7,15,4.4,3,1),(10.5,11,5,3,2),(-12,8,4.6,3,1),(12,5,3.8,3,0)):
    b.box((x,y,h/2),(w,2.4,h),c); b.tube([(x,y,h),(x,y,h+1.2)],[w*.74,.02],3,4)
    for i in range(3):
        for j in range(int(h//1.3)): b.box((x-w*.3+i*w*.3,y-1.22,1+j*1.2),(w*.14,.06,.55),4)
TOWN=b.make('town',[paint('h0',(.86,.55,.30),53),paint('h1',(.90,.76,.52),54),paint('h2',(.76,.38,.28),55),paint('roof',(.52,.12,.06),56),HOLE])
IRON=paint('iron',(.16,.18,.24),58); IRON2=paint('iron2',(.55,.60,.72),59)
def ball_(n,r):
    b=Bag(); b.ball((0,0,0),r,0,sub=3); b.ring((0,0,0),r*1.005,r*.07,1); return b.make(n,[IRON,IRON2],True)
BIG=ball_('big',.34); SML=ball_('small',.13)
def setball(o,p,roll=0): o.hide_render=False; o.matrix_world=Matrix.Translation(p)@Matrix.Rotation(roll,4,'X')
# the Earth
GR=4.2; SPIN=.040
def under(g): return (Matrix.Rotation((g-186)*SPIN*eo((g-186)/10),4,'X')@Matrix.Rotation(.3,4,'Y'))
def land_field(seed):
    rn=np.random.default_rng(seed); D=rn.normal(size=(90,3)); D/=np.linalg.norm(D,axis=1,keepdims=True); A_=rn.uniform(.6,1.4,90)
    return lambda V: (A_*np.exp((V@D.T-1)/.030)).sum(-1)
def globe():
    v,f=ball(1,0,6); V=np.array([Vector(x).normalized() for x in v]); path=np.array([under(g).inverted()@Vector((0,0,1)) for g in range(188,262)])
    eyes_=np.array((0,-.85,.53)); vis=[V[(V@np.array(under(g).to_3x3()).astype(float))@eyes_>.45] for g in range(190,262,8)]; best=1e9
    for seed in range(1,500):                      # half sea wherever you look, and a coast under their feet about once a second
        fn=land_field(seed); T_=np.median(fn(V[::8])); p=fn(path)>T_; at=np.nonzero(p[1:]!=p[:-1])[0]
        if not(3<=len(at)<=5 and np.diff(at).min()>=11 and np.diff(at).max()<=32 and at[0]<28 and p[0]): continue
        bad=max(abs(float((fn(v[::6])<T_).mean())-.5) for v in vis)
        if bad<best: best,pick=bad,(seed,T_,at)
        if best<.09: break
    seed,T,at=pick; fn=land_field(seed)
    val=fn(V)-T; print('globe seed',seed,'worst view',round(best,2),'coasts at',(at+188).tolist(),'sea',round(float((val<0).mean()),2))
    b=Bag(); b.V=[Vector(x)*GR for x in V]
    for tri in f:
        s_=[val[i]>0 for i in tri]
        if all(s_) or not any(s_): b.F.append(tuple(tri)); b.m.append(1 if s_[0] else 0); continue
        poly_={True:[],False:[]}
        for k in range(3):
            i,j=tri[k],tri[(k+1)%3]; poly_[bool(val[i]>0)].append(i)
            if (val[i]>0)!=(val[j]>0):
                u=val[i]/(val[i]-val[j]); n=len(b.V); b.V.append(Vector(V[i]*(1-u)+V[j]*u).normalized()*GR); poly_[True].append(n); poly_[False].append(n)
        for side,m in((True,1),(False,0)): b.F.append(tuple(poly_[side])); b.m.append(m)
    return b.make('earth',[paint('sea',(.03,.22,.66),50),paint('land',(.14,.50,.10),51)],True)
EARTH=globe()
for n,p in enumerate(((0,0,0),(1.2,.8,0))): Boom(Vector(p)+Vector((-.1,0,.35)),DROP+1+n,.9 if n==0 else .5,14,RG)
skies((.05,.22,.72),(.98,.66,.42),(.98,.82,.70),(1.0,.93,.82),(.004,.006,.035),(.05,.07,.25),(.03,.04,.16),(.09,.10,.32),stars=1.0)
DAY=dict(lit=(1.12,1.03,.88),shd=(.50,.42,.66),fog=((.80,.55,.45),14,70,.75),rimc=(1.0,.80,.40))
NIGHT=dict(lit=(1.05,1.02,1.0),shd=(.26,.30,.62),fog=((.01,.015,.07),30,80,.8),rimc=(.45,.65,1.0))
def arms(p,up,fore=-20,q='R'): return twist(twist(p,f'DEF-upper_arm.{q}',(1,0,0),up),f'DEF-forearm.{q}',(1,0,0),fore)
A0=Vector((.95,.2,0)); DX=Vector((-.35,.95,0))
def zball(g):
    """both fall exactly together"""
    if g<96: return LZ+1.15
    if g<126: return lerp(LZ+1.15,4.0,((g-96)/30)**1.5)
    if g<DROP: return lerp(4.0,0,((g-126)/(DROP-126))**1.3)
    return 0
def scene(g):
    G=int(g); two=G-G%2; li=[]; space=g>=186; q=io((g-180)/20); S.MOOD[0]=q; X={k:(DAY[k] if q<.5 else NIGHT[k]) for k in DAY}; xdo(G)
    if not space: PLAZA.hide_render=TOWN.hide_render=TOWER.hide_render=LEDGE.hide_render=False
    else:
        EARTH.hide_render=False; EARTH.matrix_world=Matrix.Translation((0,0,-GR-.02))@under(g)
    z=zball(g)
    if g<DROP+2: 
        setball(BIG,(-1.05,1.0,z+.34),0); setball(SML,(-.20,1.0,z+.13),0)
    elif not space: setball(BIG,(-1.05,1.0,.34)); setball(SML,(-.20,1.0,.13))
    # Galileo: up on the ledge, then down on the ground
    if g<150:
        k=io((g-96)/5); a=arms(arms(pose('Idle_Loop',two*.6,True),-85+55*k,-15),-85+55*k,-15,'L'); GA.put(a,(LP.x-.02,LP.y-.15,LZ),yaw_to(.05,-1),wind=(.2*math.sin(g*.2),0,.06),flat=True)
        low=min(GA.at('J_Bip_L_ToeBase').z,GA.at('J_Bip_R_ToeBase').z)-GA.toe; GA.put(a,(LP.x-.02,LP.y-.15,LZ-(low-LZ)),yaw_to(.05,-1),wind=(.2*math.sin(g*.2),0,.06),flat=True); GA.face(ALL_Fun=.4,MTH_Fun=.8,EYE_Joy_L=1 if on(G,80,90) else 0)
        if g<96:                                   # the two weights, held out
            setball(BIG,GA.hand("R")+Vector((-.14,-.06,.26))); setball(SML,GA.hand("L")+Vector((.08,-.06,.12)))
    else:
        v=g-150; a=pose('Idle_FoldArms_Loop',two*.6,True); p=Vector((-.75,-.1,0))
        if space: p=Vector((-.55,0,0))
        GA.put(a,p,yaw_to(.22 if g<216 else .05,-1),wind=(.15,.1,.08 if not space else .3)); GA.face(ALL_Fun=.6,MTH_Fun=.8,BRW_Fun=.5,EYE_Joy=1 if on(G,234,246) else 0)
    # Aristotle
    if not space:
        if g<96: a=arms(pose('Idle_Loop',two*.6,True),-95*io((g-34)/8),-60); at=A0; AR.face(ALL_Fun=.5,MTH_Fun=.4,BRW_Fun=.8,EYE_Close=1 if on(G,44,52) else 0)
        elif g<DROP: a=arms(pose('Idle_Loop',two*.6,True),-35,-95); a=twist(a,'DEF-neck',(1,0,0),lerp(-30,12,io((g-96)/44))); at=A0; AR.face(ALL_Fun=.3*(g<126),MTH_Fun=.6*(g<126),ALL_Surprised=float(g>=126),MTH_O=float(g>=126))
        else:
            sh=math.sin(g*3.1)*math.exp(-(g-DROP)/12); a=arms(arms(pose('Jump_Loop',10),-70,-60),-70,-60,'L'); at=A0+Vector((.06*sh,0,.35*math.sin(math.pi*cl((g-DROP)/16)))); AR.face(ALL_Surprised=1,EYE_Surprised=1,MTH_A=1)
        AR.put(a,at,yaw_to(-.35,-1),wind=(.1,0,0),flat=g>=DROP)
    else:                                            # running to stay on an Earth that is moving
        u=io((g-218)/34); a=pose('Sprint_Loop',two*1.6,True); at=Vector((.85,.1+1.5*u,-.02-2.4*u*u))
        AR.put(a,at,yaw_to(-.15,-1),wind=(0,.8,.1),flat=True); AR.face(ALL_Surprised=1,MTH_A=1,EYE_Surprised=1)
    robe()
    # ---- cameras: from the ground up, then down with the weights
    if G<34:
        k=io(g/34); M=set_cam((lerp(2.6,1.6,k),lerp(-4.6,-3.8,k),lerp(.35,.8,k)),(lerp(-1.3,-.95,k),2.0,lerp(3.0,LZ+.9,k)),lerp(24,34,k),lerp(-9,-2,k),g)
    elif G<62:
        k=io((g-34)/28); H=AR.eyes(); M=set_cam(H+Vector((lerp(-.75,-.45,k),lerp(-1.75,-1.45,k),lerp(-.45,-.25,k))),H+Vector((0,0,-.20)),34,lerp(7,2,k),g,.002)
    elif G<96:
        k=io((g-62)/34); H=GA.eyes(); M=set_cam(H+Vector((lerp(.9,.25,k),lerp(-3.0,-2.35,k),lerp(.35,.05,k))),H+Vector((.02,0,-.22)),lerp(31,35,k),lerp(-6,3,k),g,.003)
    elif G<126:
        k=(g-96)/30; M=set_cam((lerp(.9,.55,k),lerp(-3.6,-3.3,k),z+1.1),(-.65,1.1,z+.15),30,lerp(4,-7,k),g,.004+.01*k); X['speed']=.4*io(k*3); X['speedc']=(255,250,235)
    elif G<DROP:
        k=io((g-126)/18); M=set_cam((lerp(1.6,1.1,k),lerp(-4.2,-3.6,k),lerp(.45,.3,k)),(-.45,1.0,lerp(2.1,.8,k)),lerp(26,30,k),lerp(-5,4,k),g,.006)
    elif G<186:
        v=g-DROP; k=io(v/34); M=set_cam((lerp(.6,1.0,k),lerp(-4.0,-4.6,k),lerp(.55,1.3,k)),(lerp(-.2,0,k),.8,lerp(.55,.9,k)),lerp(27,25,k),lerp(-9,0,k),g,.012+.13*math.exp(-v/7))
        if v<3: X['ink']=(Vector((-.6,1.0,.4)),v,(196,62,30),(255,240,214))
        elif v<8: X['star']=(Vector((-.6,1.0,.3)),(v-3)/5,(255,196,90))
    elif G<230:
        k=io((g-186)/44); M=set_cam((lerp(1.0,.5,k),lerp(-4.4,-8.6,k),lerp(1.6,1.2,k)),(0,0,lerp(.8,-1.0,k)),lerp(28,30,k),lerp(0,10,k),g,.012*(1-k))
    else:
        k=io((g-230)/34); M=set_cam((lerp(-.1,-.55,k),lerp(-3.4,-3.0,k),lerp(.8,1.0,k)),(-.45,0,lerp(1.25,1.32,k)),31,lerp(3,0,k),g,.002)
    li+=[(Vector((1.6,-1.4,2.2)),(1.0,.85,.6),5,.7),(GA.eyes()+Vector((-.7,-.8,.3)),(1.0,.9,.75),2.5,.45)]
    X['bloom']=.12
    return *M,li,X
if __name__=='__main__': main(scene,264)
