"""Tesla against Edison on a night street. 396 frames at 24 fps; the song is Talk, 6.6 -> 23.1, the drop at frame 240."""
from tesla_sages import *
import movie as MV
from movie import *
import shot as S
END=396; DROP=240
for o in list(D.meshes)+list(N.meshes)+[D.hat,D.pom,D.fur,N.hat,N.pom,N.fur]: o.hide_render=True
for r in [q['r'] for q in ROB]+[c[0] for c in CROWD]+LR:
    for o,_,_ in r.parts: o.hide_render=True
for o,*_ in list(MV.xp)+list(MV.xr)+list(BOOM)+list(SH)+list(puffs)+list(rings): o.hide_render=True
MV.xp.clear(); MV.xr.clear()
HID=[rib,flames,blade,bladeh,tr1,tr2,SHIP]
T_=Inventor('t'); E_=Inventor('d')
_far=bpy.data.objects['far'].copy(); link(_far); _far.rotation_euler=(0,0,math.pi); _c2=bpy.data.objects['city'].copy(); link(_c2); _c2.location=(0,-229,0)
# ---- the street's lamps, which can be put out
WIN=[]
for m in city.C.values():
    N_=m.node_tree.nodes; e=[n for n in N_ if n.type=='EMISSION']
    if m.name.startswith('c_lit') and e: WIN.append((e[0],tuple(e[0].inputs[0].default_value)))
def lamps(k):
    for e,c in WIN: e.inputs[0].default_value=(c[0]*k+.012*(1-k),c[1]*k+.014*(1-k),c[2]*k+.030*(1-k),1)
def emis(m,c): [n for n in m.node_tree.nodes if n.type=='EMISSION'][0].inputs[0].default_value=(*c,1)
# ---- things
gl=lambda n,c,i: look.mat(n,c,glow=True,idx=i)
VB=look.back(gl('tz_b',(.30,.34,1.0),62)); VH=gl('tz_h',(.82,.90,1.0),63); WV=gl('tz_w',(.55,.30,1.0),67); GRD=gl('tz_grid',(.30,.42,1.0),67)
MOTE=gl('tz_mote',(1.0,.66,.18),64); GLASS=look.mat('tz_glass',(.34,.36,.40),idx=59); GLIT=gl('tz_glit',(1.5,1.05,.42),65); SW=gl('tz_sw',(1.4,.92,.30),65)
METAL=look.mat('tz_metal',(.30,.31,.36),idx=58); COPPER=look.mat('tz_copper',(.62,.25,.09),idx=57); DARKW=look.mat('tz_wood',(.10,.05,.03),idx=55); FIL=gl('tz_fil',(.10,.08,.06),59)
def join(parts):
    V=[];F=[];mi=[]
    for k,(v,f) in parts:
        q=len(V); V+=v; F+=[tuple(a+q for a in t) for t in f]; mi+=[k]*len(f)
    return V,F,mi
def bulb(name,glass):
    V,F,mi=join([(0,lathe([(0,0,z) for z in(.03,.055,.09,.135,.18,.21,.228)],[.026,.030,.056,.074,.062,.036,.004],14)),(1,lathe([(0,0,z) for z in(-.035,-.028,-.012,-.004,.006,.016,.024,.032)],[.008,.028,.034,.029,.034,.029,.033,.027],12)),(2,lathe([(-.018,-.070,.085),(-.012,-.078,.150),(0,-.080,.125),(.012,-.078,.150),(.018,-.070,.085)],[.0045]*5,5))])
    return mesh(name,V,F,[glass,METAL,FIL],True,mi)
BULB=bulb('tz_bulb',GLASS)
def hb(p,s=1.0,rot=(0,0,0),on_=0.0,hide=False):
    BULB.hide_render=hide; BULB.matrix_world=Matrix.LocRotScale(Vector(p),Matrix.Rotation(rot[1],4,'Y').to_quaternion()@Matrix.Rotation(rot[0],4,'X').to_quaternion(),(s,s,s))
    BULB.data.materials[0]=GLIT if on_>.5 else GLASS; emis(FIL,(1.6,1.5,1.1) if on_>.5 else (.10,.08,.06))
_sw=bulb('tz_swb',SW); SWARM=[_sw]+[link(bpy.data.objects.new('tz_sw%d'%i,_sw.data)) for i in range(35)]
rr=random.Random(17); SWP=[(rr.uniform(0,6.28),rr.uniform(.55,1.7),rr.uniform(.3,2.6),rr.uniform(.6,1.4),rr.uniform(-.5,.5),rr.uniform(0,10)) for _ in SWARM]
motes=mesh('tz_motes',[(0,0,0)]*3,[(0,1,2)],MOTE); MO=[(Vector((rr.choice((-1,1))*rr.uniform(4,9),rr.uniform(-4,20),rr.uniform(1,9))),rr.uniform(0,14),rr.uniform(.03,.075)) for _ in range(150)]
waves=mesh('tz_waves',[(0,0,0)]*3,[(0,1,2)],[WV,VH]); bolt=mesh('tz_bolt',[(0,0,0)]*3,[(0,1,2)],[VB,VH]); grid=mesh('tz_grid_',[(0,0,0)]*3,[(0,1,2)],GRD)
# the coil
CP=Vector((2.35,7.6,0)); CT=CP+Vector((0,0,2.75))
def coil_():
    parts=[(2,lathe([(0,0,0),(0,0,.04),(0,0,.42),(0,0,.46)],[.62,.66,.58,.40],20)),(0,lathe([(0,0,.45),(0,0,2.55)],[.17,.17],16))]
    for i in range(30):
        v,f=torus(.19,.018,24,6); parts.append((1,([Vector(x)+Vector((0,0,.55+i*.064)) for x in v],f)))
    v,f=torus(.42,.15,32,12); parts.append((0,([Vector(x)+Vector((0,0,2.7)) for x in v],f))); v,f=ball(.16,0,3); parts.append((0,([x+Vector((0,0,2.72)) for x in v],f)))
    V,F,mi=join(parts); o=mesh('tz_coil',V,F,[METAL,COPPER,DARKW],True,mi); o.location=CP; return o
COIL=coil_()
def lines3(o,P,w,mi=None):
    V=[];F=[];M_=[]
    for k,p in enumerate(P):
        ww=w[k] if isinstance(w,list) else w
        for i in range(len(p)):
            t=(p[min(i+1,len(p)-1)]-p[max(i-1,0)]); t=t.normalized() if t.length>1e-6 else Vector((1,0,0)); n=t.cross(Vector((0,.35,1))); n=n.normalized() if n.length>1e-6 else Vector((1,0,0)); q=len(V); V+=[p[i]-n*ww,p[i]+n*ww]
            if i: F.append((q-2,q-1,q+1,q)); M_.append(mi[k] if mi else 0)
    fill(o,V,F,M_)
def spacetime(c,amp,R=6.5,ph=0):
    def w(x,y):
        d=Vector((x-c.x,y-c.y)); r=d.length; return Vector((x,y,.04+amp*.16*math.sin(r*3.4-ph)*math.exp(-r/3.2)))
    P=[]
    for i in range(-8,9): P.append([w(c.x+i*.7,c.y+(j/34-.5)*2*R) for j in range(35)]); P.append([w(c.x+(j/34-.5)*2*R,c.y+i*.7) for j in range(35)])
    lines3(grid,P,.010+.010*amp)
def jag(a,b,R,n,amp):
    a,b=Vector(a),Vector(b); L=[a]; d=b-a
    for k in range(1,n):
        u=k/n; L.append(a+d*u+Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))*amp*math.sin(math.pi*u)**.6)
    L.append(b); return L
def zaps(Z,seed):
    """[(from, to, thickness, wander)] each with a hot middle and side branches"""
    R=random.Random(seed); P=[];mi=[];ww=[]
    for a,b,w,amp in Z:
        p=jag(a,b,R,12,amp); P+=[p,p]; mi+=[0,1]; ww+=[w,w*.45]
        for k in range(3):
            i=R.randrange(2,10); q=jag(p[i],p[i]+Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))*amp*4,R,5,amp*.7); P+=[q,q]; mi+=[0,1]; ww+=[w*.4,w*.18]
    V=[];F=[];M_=[]
    for p,m,w in zip(P,mi,ww):
        v,f=lathe(p,[w*(1-.45*i/(len(p)-1)) for i in range(len(p))],5); q=len(V); V+=v; F+=[tuple(a+q for a in t) for t in f]; M_+=[m]*len(f)
    fill(bolt,V,F,M_)
def sparks(c,r,n,seed,w=.012):
    R=random.Random(seed); return [(Vector(c),Vector(c)+Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,.8))).normalized()*r*R.uniform(.5,1.1),w,r*.10) for _ in range(n)]
def sinewaves(a,b,u,g,amp=.28):
    a,b=Vector(a),Vector(b); d=b-a; side=d.cross(Vector((0,0,1))).normalized(); P=[];mi=[];ww=[]
    for k,(ax,ph,am) in enumerate(((Vector((0,0,1)),0,1),(side,2.1,.9),(Vector((0,0,1)),3.14,.55))):
        p=[a+d*(j/90*u)+ax*math.sin(j/90*u*d.length*2.7-g*.75+ph)*amp*am*min(1,j/90*u*6) for j in range(91)]; P+=[p,p]; mi+=[0,1]; ww+=[.040-.008*k,.012]
    lines3(waves,P,ww,mi)
def blast(P_,f0,n,sc_,rrr,life=(16,30),spd=1.0,ring=True):
    for i in range(n):
        d=Vector((rg.gauss(0,1),rg.gauss(0,1),abs(rg.gauss(0,.8)))).normalized(); xpuff(Vector(P_)+d*sc_*.4,f0+rg.randrange(3),d*sc_*4*spd,rg.uniform(*rrr),rg.uniform(*life))
    if ring: xring(P_,f0,sc_*4,12,RG)
EP=Vector((-.6,0,0)); TP=Vector((.9,6.2,0)); Ec=EP+Vector((0,0,1.15)); Tc=TP+Vector((0,0,1.25))
blast(EP+Vector((0,0,1.0)),DROP+1,10,.9,(.10,.24),(18,36),ring=False)
for i in range(14): a=i/14*6.28; xpuff(EP+Vector((0,0,.08)),DROP+1,(math.cos(a)*4.6,math.sin(a)*4.6,.35),rg.uniform(.12,.24),22)
xring(Ec,DROP+1,2.0,10,RB,(0,1,.1),.7); xring(Ec,DROP+4,1.5,9,RB,(0,1,.1),.6); xring(EP+Vector((0,0,.06)),DROP+1,4.0,14,RB,(0,0,1),.6)
for i in range(3): xpuff(EP+Vector((0,0,1.85)),292+i*9,(rg.uniform(-.2,.2),0,.7),rg.uniform(.022,.038),18)
for i in range(16): a=i/16*6.28; xpuff(EP+Vector((0,.55,.08)),352,(math.cos(a)*2.4,math.sin(a)*2.4,.3),rg.uniform(.12,.24),18)
def off(P): P.put(pose('Idle_Loop',0),(0,-90,0),0)
def raise_(p,up=-62,fore=-40): p=twist(p,'DEF-upper_arm.R',(1,0,0),up); return twist(p,'DEF-forearm.R',(1,0,0),fore)
def spread(p,k,lift=55):
    p=twist(p,'DEF-upper_arm.L',(0,1,0),-lift*k); p=twist(p,'DEF-upper_arm.R',(0,1,0),lift*k); p=twist(p,'DEF-upper_arm.L',(1,0,0),-35*k); return twist(p,'DEF-upper_arm.R',(1,0,0),-35*k)
def hand(P,d=(0,0,0)): return P.W['J_Bip_R_Hand'].translation+Vector(d)
def lhand(P): return P.W['J_Bip_L_Hand'].translation.copy()
WARM=dict(lit=(1.10,.97,.82),shd=(.34,.27,.46),fog=((.10,.055,.075),10,160,.86),rim=1,rimc=(1,.55,.18))
COLD=dict(lit=(.94,1.0,1.12),shd=(.26,.28,.62),fog=((.035,.055,.17),12,200,.86),rim=1,rimc=(.40,.45,1.0))
WC=(1,.66,.28); BC=(.35,.5,1.0); PUR=(.55,.35,1)
def mixlook(q): return {k:(WARM[k] if k=='rim' else (tuple(a*(1-q)+b*q for a,b in zip(WARM[k],COLD[k])) if k!='fog' else (tuple(a*(1-q)+b*q for a,b in zip(WARM[k][0],COLD[k][0])),*[WARM[k][i]*(1-q)+COLD[k][i]*q for i in(1,2,3)]))) for k in WARM}
def skies():
    h,w=1100,2600; el=np.linspace(math.pi/2,-.2,h)[:,None]; az=np.linspace(-1.75,1.75,w)[None,:]; r=np.random.default_rng(3)
    def noise(oct_):
        n=np.zeros((h,w),np.float32)
        for k,(a,b) in enumerate(oct_): n+=cv2.resize(r.random((b,a)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)*.55**k
        return (n-n.min())/(n.max()-n.min())
    g=np.clip(1-el/.9,0,1)[...,None]; st=np.zeros((h,w),np.float32)
    for _ in range(1400): cv2.circle(st,(int(r.integers(w)),int(r.integers(int(h*.75)))),int(r.integers(1,3)),float(r.uniform(.25,.9)),-1)
    out_=[]
    for top,hor,cl1,cl2 in(((.012,.016,.055),(.40,.155,.075),(.11,.065,.11),(.24,.11,.10)),((.008,.010,.070),(.16,.12,.55),(.10,.08,.36),(.34,.25,.80))):
        n=noise(((5,4),(11,9),(23,19),(47,40),(96,80))); c=np.array(top)*(1-g)+np.array(hor)*g; c=c*np.ones((h,w,1))
        for t,col in((.52,cl1),(.66,cl2)): m=(comp.ss(t,t+.012,n)*.85)[...,None]; c=c*(1-m)+np.array(col)*m
        out_.append((c+st[...,None]*(1-g)).astype(np.float32))
    S.SKY0,S.SKY=out_
def scene(g):
    G=int(g); two=G-G%2; li=[]; X={}
    for o in HID+[grid,waves,bolt,motes,BULB,COIL]+SWARM: o.hide_render=True
    for o,*_ in list(MV.xp)+list(MV.xr): o.hide_render=True
    T_.hide(False); E_.hide(False); sin=math.sin; w0=(.08*sin(g*.13),.04,.03)
    q=0 if G<204 else io((g-204)/36); S.MOOD[0]=q; X.update(mixlook(q))
    lamps(1 if g<90 else max(0,1-io((g-92)/34)) if g<DROP else .0 if g<DROP+6 else .35)
    if G<51:                                          # Edison lights a bulb
        T_.hide(True); off(T_); a=raise_(pose('Idle_Loop',two*.6,True),-50,-62); a=twist(a,'DEF-neck',(1,0,0),lerp(10,-4,io((g-30)/10))); E_.put(a,EP,yaw_to(.10,1),wind=w0); lit=1 if g>=28 else 0
        k=io((g-28)/6); E_.face(ALL_Fun=.55*k,MTH_Fun=.8*k,BRW_Angry=.5*k,EYE_Close=1 if G in(20,21) else 0,EYE_Joy_R=1 if on(G,40,48) else 0)
        h=hand(E_,(0,.06,.11)); hb(h,.75,on_=lit); H=E_.eyes(); v=io((g-8)/26)
        p0=h+Vector((.10,.62,.02)); p1=H+Vector((.34,1.30,-.20)); l0=h+Vector((0,0,.07)); l1=H.lerp(h,.45)
        M=set_cam(p0.lerp(p1,v),l0.lerp(l1,v),lerp(42,32,v),lerp(-10,4,v),g,.02*math.exp(-(g-28)/3) if g>=28 else 0)
        li+=[(h+Vector((0,.12,.12)),WC,2.2,2.2*lit+.15),(H+Vector((-.9,.7,.4)),(.5,.6,1),3,.55)]
        if on(G,28,31): X['star']=(h+Vector((0,0,.12)),.45+(G-28)/5)
        X['bloom']=.25*lit
        return *M,li,X
    if G<87:                                          # Tesla looks up
        E_.hide(True); off(E_); v=(g-51)/36; up=io((g-62)/8); a=twist(pose('Idle_Loop',two*.5,True),'DEF-neck',(1,0,0),lerp(30,-3,up)); a=twist(a,'DEF-spine.001',(1,0,0),lerp(8,0,up)); T_.put(a,TP,yaw_to(-.10,-1),wind=(.14,0,.05+.10*up))
        T_.face(ALL_Angry=.7*up,EYE_Close=1 if g<59 else 0,BRW_Angry=up); H=T_.eyes(); X['eyeglow']=io((g-74)/5)*.85
        C=T_.W['J_Bip_C_Chest'].translation; M=set_cam((TP.x+lerp(-.75,-.28,io(v)),TP.y-lerp(2.25,1.15,io(v)),lerp(.35,1.30,io(v))),C.lerp(H,lerp(.0,.85,io(v)))+Vector((0,0,.02)),lerp(28,40,v),lerp(9,-4,v),g,.004)
        li+=[(H+Vector((.7,-.7,.1)),BC,3,.5+.9*up),(C+Vector((-.9,.4,.5)),WC,3,.8)]
        if g>=74: zaps(sparks(hand(T_),.30,5,two)+sparks(lhand(T_),.25,4,two+1),two)
        return *M,li,X
    if G<123:                                         # all the light of the street
        v=(g-87)/36; up=io((g-90)/10); a=raise_(pose('Idle_Loop',two*.5,True),lerp(-50,-118,up),lerp(-62,-30,up)); a=twist(a,'DEF-upper_arm.L',(0,1,0),-30*up); E_.put(a,EP,yaw_to(.2,1),wind=(.05,-.1,.1*up)); E_.face(ALL_Angry=.6,MTH_A=.5*up,BRW_Angry=1)
        T_.put(pose('Idle_FoldArms_Loop',two*.5,True),TP,yaw_to(-.22,-1),wind=w0); h=hand(E_,(0,.02,.13)); hb(h,.95,on_=1)
        P=[];ww=[]
        for p0,t0,r_ in MO:
            u=cl((g-92-t0)/20)
            if 0<u<1:
                e=lambda x: p0.lerp(h,x*x)+Vector((0,0,sin(x*math.pi)*.8)); P.append([e(max(0,u-.07+j*.018)) for j in range(5)]); ww.append(r_*.6)
        if P: lines3(motes,P,ww)
        k=io(v); M=set_cam((lerp(-3.6,-2.5,k),lerp(-4.6,-3.5,k),lerp(3.9,2.6,k)),(lerp(.3,-.1,k),lerp(4.5,2.0,k),lerp(1.2,1.75,k)),23,lerp(-7,-2,k),g,.006+.02*v)
        li+=[(h+Vector((0,-.2,0)),WC,5,.8+1.8*io((g-95)/24)),(E_.W['J_Bip_C_Chest'].translation+Vector((-1,-.8,.2)),(.5,.6,1),3,.5)]; X['bloom']=.2+.3*v
        return *M,li,X
    if G<157:                                         # direct current: a swarm
        v=g-123; go=io((g-134)/3); a=raise_(pose('Idle_Loop',two*.5,True),-112,-30); t=pose('Punch_Cross',track([(132,0),(136,3),(139,7),(157,9)],g)); a=mix(a,t,io((g-132)/4)); E_.put(a,EP,yaw_to(.2,1),wind=(0,-.4*go,.15)); E_.face(ALL_Angry=1,MTH_A=.8*go,BRW_Angry=1)
        duck=io((g-148)/8); a=mix(pose('Idle_FoldArms_Loop',two*.5,True),pose('Spell_Simple_Idle_Loop',two,True),io((g-142)/8)); T_.put(a,TP,yaw_to(-.22,-1),wind=(.1,.3*duck,.2*duck)); T_.face(ALL_Angry=.8,ALL_Surprised=.5*duck)
        for i,(o,(ph,r_,z,sp,tw,t0)) in enumerate(zip(SWARM,SWP)):
            app=cl((g-123-t0*.5)/4)
            if app<=0: continue
            an=ph+g*.11*sp; orb=EP+Vector((math.cos(an)*r_,math.sin(an)*r_*.8,z+.12*sin(g*.3+ph)))
            u=cl((g-136-t0*.9)/(16+4*sp)); tgt=TP+Vector((math.cos(ph)*.55*r_,-.55-.25*sp+math.sin(ph)*.3,.35+z*.75))
            p=orb.lerp(tgt,u*u*(3-2*u))+Vector((tw*2.2*sin(math.pi*u),0,.5*sin(math.pi*u)))
            o.hide_render=False; s=1.15*app*(1 if i%3 else 1.35); o.matrix_world=Matrix.LocRotScale(p,Matrix.Rotation(.4*sin(g*.2+ph),4,'X').to_quaternion(),(s,s,s))
        if g<136:
            k=io(v/13); M=set_cam((lerp(2.3,1.9,k),lerp(2.9,2.3,k),lerp(.55,.75,k)),(EP.x+.1,0,lerp(1.35,1.45,k)),26,lerp(8,3,k),g,.008)
        else:
            k=io((g-136)/21); M=set_cam((lerp(2.35,2.15,k),lerp(9.2,8.4,k),lerp(2.15,1.85,k)),(lerp(.0,.55,k),lerp(2,5,k),lerp(1.25,1.45,k)),lerp(27,32,k),lerp(-6,3,k),g,.012+.02*k); X['speed']=.35*go
        li+=[(EP+Vector((0,.8,2.2)),WC,6,2.0),(TP+Vector((0,-1.2,1.6)),WC,4,1.8*io((g-140)/12)),(TP+Vector((1.2,.5,1.5)),BC,3,.8)]; X['bloom']=.3
        return *M,li,X
    if G<204:                                         # alternating current
        v=g-157; k=io(v/6); a=spread(mix(pose('Spell_Simple_Idle_Loop',two,True),pose('Idle_Loop',0),k),k,42+10*sin(g*.53)); a=twist(a,'DEF-spine.001',(0,0,1),7*sin(g*.53)); T_.put(a,TP,yaw_to(-.22,-1),wind=(.18*sin(g*.53),.15,.30)); T_.face(ALL_Angry=1,MTH_A=.7*math.exp(-v/14),BRW_Angry=1); X['eyeglow']=.9
        sh=io((g-182)/6); b=twist(pose('Sword_Block',two%12+4),'DEF-spine.001',(1,0,0),-10*sh); E_.put(mix(pose('Punch_Cross',9),b,sh),EP+Vector((0,-.45*sh,0)),yaw_to(.2,1),wind=(0,-.6*sh,.2*sh)); E_.face(ALL_Surprised=sh,MTH_A=.7*sh,BRW_Surprised=sh)
        C=T_.W['J_Bip_C_Chest'].translation; a0=(hand(T_)+lhand(T_))/2+Vector((0,-.25,0)); u=eo((g-160)/26); sinewaves(a0,Ec+Vector((0,.45,.15)),u,g,.52+.12*sin(g*.2))
        spacetime(TP,.9,6.5,g*.8)
        front_=a0.y+(Ec.y-a0.y)*u
        for i,(o,(ph,r_,z,sp,tw,t0)) in enumerate(zip(SWARM,SWP)):
            tgt=TP+Vector((math.cos(ph)*.9*r_,-.75-.25*sp-1.4*(i%5)/4+math.sin(ph)*.3,.35+z*.8)); hit=163+t0*1.9
            if g<hit: o.hide_render=False; s=1.15 if i%3 else 1.5; o.matrix_world=Matrix.LocRotScale(tgt+Vector((0,0,.22*sin(g*.6+ph))),Matrix.Rotation(.5*sin(g*.4+ph),4,'Y').to_quaternion(),(s,s,s))
            elif g<hit+9: tt=(g-hit)/24; o.hide_render=False; s=1.1*max(.05,1-tt*2.4); o.matrix_world=Matrix.LocRotScale(tgt+Vector((tw*6*tt,-3*tt,(2.2*tt-7*tt*tt)*sp*1.6)),Matrix.Rotation(tt*18,4,'X').to_quaternion(),(s,s,s))
        if g<181:
            k=io(v/24); M=set_cam((lerp(3.5,3.0,k),lerp(2.2,3.2,k),lerp(.75,1.05,k)),(lerp(.4,.6,k),lerp(5.0,4.6,k),1.35),22,lerp(6,-3,k),g,.008+.02*math.exp(-v/6))
        else:
            k=io((g-181)/23); M=set_cam((lerp(-2.5,-1.95,k),lerp(-2.9,-2.35,k),lerp(1.35,1.6,k)),(lerp(.15,-.05,k),2.2,1.35),29,lerp(-8,-2,k),g,.012+.03*sh)
        li+=[(a0+Vector((0,-.3,0)),PUR,6,2.0),(TP+Vector((-1.2,-.5,.8)),BC,4,1.0),(Ec+Vector((.2,1.0,.2)),PUR,4,1.6*sh)]; X['bloom']=.3
        return *M,li,X
    if G<DROP:                                        # the coil wakes
        v=g-204; COIL.hide_render=False; ch=io(v/32)
        if g<226:
            E_.hide(True); off(E_); up=io((g-208)/10); a=spread(pose('Idle_Loop',two*.4,True),.6,30); a=raise_(a,-95*up,-20*up); T_.put(a,TP,yaw_to(-.12,-1),wind=(.2*sin(g),.0,.45*up)); T_.face(ALL_Angry=1,MTH_A=.6*up,BRW_Angry=1); X['eyeglow']=1
            k=io(v/22); M=set_cam((lerp(-1.3,-.35,k),lerp(2.9,2.4,k),lerp(.35,.55,k)),(lerp(1.5,1.6,k),7.0,lerp(1.7,2.0,k)),lerp(25,28,k),lerp(-9,4,k),g,.006+.025*ch)
            Z=sparks(CT,.5+.9*ch,4+int(6*ch),two,.018)+[(CT,hand(T_),.028+.02*ch,.16)]
            if g>214: Z+=[(CT,CP+Vector((-1.4,-.8,0)),.015,.22),(CT,CP+Vector((1.2,-1.4,0)),.015,.22)]
            zaps(Z,two); spacetime(TP,1.0,6.5,g*1.1)
        else:
            E_.hide(True); off(E_); w=(g-226)/14; a=spread(pose('Idle_Loop',two*.4,True),.5,28); T_.put(a,TP,yaw_to(0,-1),wind=(.1*sin(g),.05,.5)); T_.face(ALL_Angry=1,BRW_Angry=1); X['eyeglow']=1
            H=T_.eyes(); M=set_cam(H+Vector((.06,-.80+.22*w,-.05)),H+Vector((0,0,-.015)),lerp(36,44,w),lerp(5,9,w),g,.002+.012*w*w); zaps(sparks(H+Vector((0,.35,-.1)),.55,7,two,.006),two); X['speed']=.45*w; X['lit']=(.8,.86,1.0); X['shd']=(.15,.16,.42)
        li+=[(CT,BC,9,2.0*ch+.4),(hand(T_)+Vector((0,-.2,0)),PUR,4,1.6*ch),(T_.eyes()+Vector((-.8,-.5,-.2)),BC,3,.8)]; X['bloom']=.25+.35*ch
        return *M,li,X
    if G<290:                                         # the drop
        COIL.hide_render=False; v=g-DROP; push=eo(v/20)
        a=raise_(pose('Punch_Cross',track([(240,2),(243,7),(290,9)],g)),-18,-6); a=mix(a,raise_(pose('Idle_Loop',two*.4,True),-35,-105),io((g-272)/8)); T_.put(a,TP,yaw_to(-.18,-1),wind=(.1*sin(g),.9*math.exp(-v/30),.3)); T_.face(ALL_Angry=1,MTH_A=1,BRW_Angry=1); X['eyeglow']=1
        sh=math.exp(-v/34); b=spread(mix(pose('Idle_Loop',0),pose('Jump_Loop',10),.6),1,62+16*sin(g*2.4)); b=twist(b,'DEF-neck',(1,0,0),-14); b=twist(b,'DEF-spine.001',(1,0,0),-8+6*sin(g*2.9)); E_.put(b,EP+Vector((.05*sin(g*3.1),-.35*push,.28*math.sin(math.pi*cl(v/44)))),yaw_to(.2,1),wind=(.3*sin(g*2),-.6,.5),flat=True)
        E_.face(ALL_Surprised=1,MTH_A=1,EYE_Surprised=1); T_.face(MTH_Fun=.8,ALL_Fun=.4,BRW_Angry=.6) if g>=272 else 0; hE=E_.W['J_Bip_C_Chest'].translation; hT=hand(T_,(0,-.12,0)); E_.spikes.hide_render=v<6; X['char']=lerp(1,.24,io((g-254)/20))
        fade=1-io((g-272)/12)
        if fade>0:
            Z=[(hT,hE,.055*fade,.34),(CT,hT,.035*fade,.30),(CT,hE+Vector((0,0,.4)),.028*fade,.55),(hE+Vector((0,0,9)),hE+Vector((0,0,.5)),.06*math.exp(-v/8),.5)]+sparks(hE,1.15*fade,8,two,.012*fade)
            zaps(Z,two)
        xdo(G)
        if g<250:
            k=io((g-240)/10); M=set_cam((lerp(2.25,2.0,k),lerp(8.9,8.3,k),lerp(.75,1.0,k)),(lerp(.1,-.1,k),lerp(2.4,2.0,k),lerp(1.35,1.45,k)),lerp(29,37,k),lerp(-8,-4,k),g,.015+.12*math.exp(-v/7))
        elif g<272:
            k=io((g-250)/22); M=set_cam((lerp(1.3,.8,k),lerp(3.1,2.4,k),lerp(.9,.8,k)),(EP.x,-.3,lerp(1.30,1.38,k)),lerp(29,34,k),lerp(7,-2,k),g,.03*sh+.02)
        else:
            k=io((g-272)/18); M=set_cam((lerp(.0,.3,k),lerp(3.6,3.9,k),lerp(.45,.6,k)),(TP.x,TP.y,lerp(1.45,1.35,k)),lerp(28,32,k),lerp(-7,-2,k),g,.04*math.exp(-(g-272)/6)+.005)
        if g<DROP+3: X['ink']=(Ec,G-DROP)
        elif g<DROP+8: X['star']=(hE,(g-DROP-3)/5)
        li+=[(hE+Vector((.4,.7,.3)),BC,7,2.6*fade+.3),(CT,BC,10,1.8*fade),(hT+Vector((0,-.3,0)),PUR,4,1.6*fade)]; X['bloom']=.2+.5*fade*math.exp(-v/20)
        return *M,li,X
    if G<358:                                         # one bulb, one second
        T_.hide(True); off(T_); X.update(mixlook(1)); E_.spikes.hide_render=False; X['char']=.24; pop=323
        a=raise_(pose('Idle_Loop',two*.35,True),-52,-58); a=twist(a,'DEF-neck',(0,1,0),6*sin(g*.17)); fall=max(0,g-336)
        if fall>0: a=mix(a,pose('Death01',min(57,fall*3.0)),io(fall/5))
        E_.put(a,EP,yaw_to(.10,1),wind=(.02*sin(g*.3),0,.06),flat=fall>18); E_.spikes.hide_render=False
        lit=1 if 311<=g<pop and not G in(314,315) else 0
        E_.face(EYE_Close=1 if G in(296,297,302,303) or g>=334 else 0,EYE_Surprised=.8 if g<311 else 0,MTH_O=.6 if on(G,pop,336) else 0,MTH_Fun=.9 if lit else 0,ALL_Joy=.4 if lit else 0,BRW_Surprised=.7,BRW_Sorrow=.8 if g>=pop else 0)
        H=E_.eyes(); h=hand(E_,(0,.06,.11))
        hb(h,.85,on_=lit,hide=g>=pop) if g<pop else None
        if on(G,pop,pop+9):
            tt=(g-pop)/24; P=[]
            R=random.Random(4)
            for i in range(26):
                d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized(); s0=h+Vector((0,0,.12))+d*(.05+tt*1.4*R.uniform(.5,1.2))+Vector((0,0,-4*tt*tt)); P.append([s0,s0+d*.045])
            lines3(motes,P,.009)
        xdo(G)
        if g<336:
            k=io((g-290)/34); M=set_cam((lerp(.55,.25,k),lerp(2.25,1.75,k),lerp(1.15,1.35,k)),(EP.x+.02,EP.y,lerp(1.32,H.z-.17,k)),lerp(31,36,k),lerp(5,-3,k),g,.03*math.exp(-(g-pop)/3) if g>=pop else 0)
        else:
            k=io((g-336)/16); M=set_cam((lerp(.6,1.2,k),lerp(2.3,2.0,k),lerp(1.3,1.6,k)),(EP.x,lerp(0,-.7,k),lerp(1.1,.35,k)),lerp(30,31,k),lerp(-3,-8,k),g,.05*math.exp(-(g-352)/3) if g>=352 else 0)
        if on(G,pop,pop+4): X['star']=(h+Vector((0,0,.12)),.55+(G-pop)/6)
        li+=[(H+Vector((-.9,.8,.3)),BC,3.5,.9),(H+Vector((1.0,.6,.0)),(.8,.8,1),3,.45),(h+Vector((0,.15,.12)),WC,2.4,2.4*lit)]; X['bloom']=.3*lit
        return *M,li,X
    # who's next
    X.update(mixlook(1)); v=g-358; E_.spikes.hide_render=False; X['char']=.24
    E_.put(pose('Death01',57),EP+Vector((-.5,1.2,0)),yaw_to(.6,1),flat=True); E_.spikes.hide_render=False; E_.face(EYE_Close=1,MTH_O=.3)
    a=pose('Idle_FoldArms_Loop',two*.6,True); a=twist(a,'DEF-neck',(0,1,0),-7*io((g-366)/8)); TQ=Vector((.35,3.0,0)); T_.put(a,TQ,yaw_to(-.04,-1),wind=(.16+.05*sin(g*.4),.05,.10)); k=io((g-370)/6); T_.face(ALL_Fun=.5*k,MTH_Fun=.7*k,BRW_Angry=.6,EYE_Joy_L=1 if on(G,378,388) else 0); X['eyeglow']=.35
    xdo(G); COIL.hide_render=False; zaps(sparks(CT,.7,5,two,.014),two); h=v/38
    M=set_cam((TQ.x+lerp(-.20,.10,h),TQ.y-lerp(2.55,2.15,io(h)),lerp(.75,.90,h)),(TQ.x,TQ.y,1.42),31,lerp(-3,1,h),g,.003)
    li+=[(TQ+Vector((-1.0,-1.0,1.8)),(.8,.85,1),4,1.1),(TQ+Vector((1.2,.6,1.6)),BC,3.5,1.3),(CT,BC,8,1.0)]
    return *M,li,X
_cel=comp.cel; HOOK={}
def cel(Y,P,**k):
    X=HOOK['X']; I=Y['id']
    if X.get('char',1)<1: m=((I>=20)&(I<=29)&(I!=26))[...,None]; Y['alb']=np.where(m,Y['alb']*X['char']+.012*(1-X['char']),Y['alb'])
    if X.get('eyeglow'): m=(I==16)[...,None]; Y['alb']=np.where(m,Y['alb']*(1-X['eyeglow'])+np.array((.55,.80,1.6),np.float32)*X['eyeglow']*np.clip(Y['alb'].mean(-1,keepdims=True)*2.6+.25,0,1.2),Y['alb'])
    return _cel(Y,P,**k)
def draw(g):
    M,L,li,X=scene(g); HOOK["X"]=X; c=M.translation
    for o,*_ in MV.xp:
        if not o.hide_render and (o.matrix_world.translation-c).length<o.matrix_world.to_scale().x*1.5+1.2: o.hide_render=True
    for o in SWARM:
        if not o.hide_render and (o.matrix_world.translation-c).length<.6: o.hide_render=True
    sc.render.filepath=os.path.abspath(f'{OUT}/x{A.get("tag","")}.exr'); bpy.ops.render.render(write_still=True)
    Y=comp.layers(sc.render.filepath); Y['L']=np.stack([cv2.medianBlur(np.clip(Y['L'][...,1],0,4),5)]*3,-1); P=np.array(M.translation)
    col,al,Z,Ed=cel(Y,P,fog=X['fog'],lit=X['lit'],shd=X['shd'],lights=li,line=3.0*W0/1080,scale=SS)
    who=((Y['id']>=10)&(Y['id']<=31)&(Y['id']!=16)&(Y['id']!=26)); V=P.astype(np.float32)-Y['P']; V/=np.maximum(np.linalg.norm(V,axis=-1,keepdims=True),1e-4); nv=1-np.clip((V*Y['N']).sum(-1),0,1)
    sd=np.array((.45,1,.4),np.float32); sd/=np.linalg.norm(sd); r=comp.ss(.44,.52,nv)*comp.ss(.0,.1,(Y['N']*sd).sum(-1))*who; col=col+r[...,None]*(Y['alb']*.9+.10)*np.array(X['rimc'],np.float32)
    im=col*al+S.sky(M,L)*(1-al); wt=np.where(Y['id']==59,0,np.where(np.isin(Y['id'],(16,26)),.25 if not X.get('eyeglow') else .7,1.0))
    Gm=(np.isin(Y['id'],(26,16,32,45,61,62,63,64,65,66,67)).astype(np.float32)*wt*np.where(Y['id']==45,.3,1))*Y['a']
    return im.astype(np.float32),Gm,M,L,X,Y
def done(g):
    im,Gm,M,L,X,Y=draw(g); s=(W//4,H//4); k=1+.9*X.get('bloom',0); glw=cv2.resize(im*Gm[...,None],s,interpolation=cv2.INTER_AREA)
    b=cv2.GaussianBlur(glw,(0,0),W/220)*.55*k+cv2.GaussianBlur(glw,(0,0),W/70)*.50*k+cv2.GaussianBlur(glw,(0,0),W/26)*.35*X.get('bloom',0); im=im+cv2.resize(b,(W,H))
    im=comp.srgb(im/(1+.12*im)); lu=im.mean(-1,keepdims=True); im=lu+(im-lu)*1.16; im=np.clip(im,0,1); im=im*.45+.55*(im*im*(3-2*im)); im=(im*255).astype(np.uint8)
    if X.get('speed'): im=lines(im,(W/2,H*.42),(226,236,255),g,46,.30,X['speed']*.8)
    if 'ink' in X:
        p,kk=X['ink']; z=seen(M,L,p); z=z[:2] if z else (W/2,H*.4); x=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(0,0),2*SS); keep=np.isin(Y['id'],range(10,30))|np.isin(Y['id'],(62,63)); bg=lines(np.full_like(im,255),z,(0,0,0),g,80,.17,1,1.6); o=np.where(keep[...,None],np.stack([np.where(x>135,255,0).astype(np.uint8)]*3,-1),bg); o=star(o,z,W*.36,(255,255,255),g,12,.13)
        im=np.where(o>127,np.array((40,44,150),np.uint8),np.array((232,238,255),np.uint8)) if kk==1 else o if kk==0 else np.where(o>127,np.array((232,238,255),np.uint8),np.array((28,20,96),np.uint8))
    if 'star' in X:
        p,u=X['star']; z=seen(M,L,p)
        if z: warm=not(DROP<=g<DROP+10); im=star(im,z,W*max(.10,.55-.25*u)*(.6 if warm else 1),(255,214,120) if warm else (130,190,255),int(g),12,.08); im=star(im,z,W*max(.06,.34-.16*u)*(.6 if warm else 1),(255,255,246),int(g)+1,10,.11)
    MV.out(im,g)
skies()
if __name__=='__main__':
    n=int(A.get('n',1)); fs=[int(x) for x in A['f'].split(',')] if 'f' in A else range(int(A.get('a',0)),int(A.get('z',END)),n)
    for g in fs:
        if os.path.exists(f'{OUT}/m{g:04d}.jpg'): continue
        t=time.time(); done(g); print('g',g,round(time.time()-t,1),flush=True)
