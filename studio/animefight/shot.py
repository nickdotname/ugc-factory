import bpy,math,sys,os,json,time,random; bpy.ops.wm.read_factory_settings(use_empty=True)
from people import *; import city,comp,cv2,numpy as np
A=dict(a.split('=') for a in sys.argv[1:] if '=' in a); W0=int(A.get('w',1080)); SS=float(A.get('ss',1.5)); W,H=int(W0*SS),int(W0*16/9*SS); SPP=int(A.get('spp',6)); OUT=A.get('out','fr'); os.makedirs(OUT,exist_ok=True)
NF=123; sc=bpy.context.scene; look.setup(sc,W,H,SPP,gpu=A.get('gpu')=='1'); city.city(); SHIP=city.ship()
D=Person('red'); N=Person('blue')
sun=bpy.data.lights.new('sun','SUN'); sun.energy=3.14; sun.angle=0; so=link(bpy.data.objects.new('sun',sun)); so.rotation_euler=(math.radians(50),0,math.radians(-40))
cd=bpy.data.cameras.new('c'); cam=link(bpy.data.objects.new('c',cd)); sc.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_end=900; cd.clip_start=.05
def lerp(a,b,u): return a+(b-a)*u
def cl(x): return max(0.,min(1.,x))
def io(x): x=cl(x); return x*x*(3-2*x)
def eo(x,p=3): return 1-(1-cl(x))**p
def ei(x,p=3): return cl(x)**p
def track(keys,f):
    """[(frame, value)] straight lines"""
    if f<=keys[0][0]: return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f<=b: return x+(y-x)*((f-a)/(b-a))
    return keys[-1][1]
yaw_to=lambda dx,dy: math.atan2(dx,-dy)
# ---- the fighters' marks
DP=Vector((-.55,0,0)); NP=Vector((3.1,2.2,0)); HIT=10; SL=(51,62,73)
ROB=[dict(r=Robot(),kind='punched'),dict(r=Robot(),at=(1.55,.10),hit=SL[0]),dict(r=Robot(),at=(-1.25,.85),hit=SL[1]),dict(r=Robot(),at=(.55,1.70),hit=SL[1]+1),dict(r=Robot(),at=(-1.45,-.15),hit=SL[2]),dict(r=Robot(),at=(1.45,.35),hit=SL[2]+1)]
rg=random.Random(5); CROWD=[]
for i in range(26):
    y=4.2+i*.75+rg.uniform(-.3,.3); x=rg.uniform(-5.6,5.6); 
    if abs(x)<1.0: x+=math.copysign(1.2,x)
    CROWD.append((Robot(1.12*rg.uniform(.95,1.25)),x,y,rg.uniform(0,16),rg.uniform(.9,1.3)))

# ---- effects as solids
fx=lambda n,c,i,glow=True: look.mat(n,c,glow=glow,idx=i)
BL=look.back(fx('blade',(.10,.55,1),62)); BH=fx('bladehot',(.80,.97,1),63); FO=look.back(fx('fire',(1,.13,.01),64)); FY=fx('firehot',(1,.62,.10),65); SM=[fx('smoke%d'%i,c,55,False) for i,c in enumerate(((.78,.74,.80),(.55,.50,.62)))]; RG=fx('ring',(1,.75,.45),66); RB=fx('ringb',(.35,.80,1),67)
blade=mesh('blade',*lathe([(0,0,0),(0,0,.12),(0,0,.7),(0,0,1.25)],[.03,.055,.045,.004],10),BL); bladeh=mesh('bladeh',*lathe([(0,0,0),(0,0,.12),(0,0,.7),(0,0,1.18)],[.016,.03,.024,.003],10),BH)
BL2=fx('arc',(.10,.50,1),62); rib=mesh('rib',[(0,0,0)]*3,[(0,1,2)],[BL2,BH]); flames=mesh('flames',[(0,0,0)]*3,[(0,1,2)],[FO,FY])
PUFF=[mesh('puffm%d'%i,*cauli(i),SM[i%2]).data for i in range(4)]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('puffm')]
puffs=[]; rings=[]
def puff(at,f0,v,r,life):
    o=link(bpy.data.objects.new('puff',PUFF[len(puffs)%4])); puffs.append((o,Vector(at),f0,Vector(v),r,life,rg.uniform(0,6)))
def ring(at,f0,R,life,m,nrm=(0,0,1)):
    o=mesh('ringo',*torus(1,.018,64,6),m); rings.append((o,Vector(at),f0,R,life,Vector(nrm).to_track_quat('Z','Y')))
hp=DP+Vector((1.05,-.12,1.32))
for i in range(38): a=rg.uniform(0,6.28); s=rg.uniform(.6,3.8); puff(hp+Vector((.1,0,rg.uniform(-.9,.3))),HIT+2+rg.randrange(3),(2.6*rg.uniform(.2,1.5),math.cos(a)*s*.7,rg.uniform(-.2,1.6)),rg.uniform(.13,.36),rg.uniform(12,24))
for i in range(12): a=i/12*6.28; puff(DP+Vector((0,0,.08)),HIT+1,(math.cos(a)*2.6,math.sin(a)*2.6,.25),rg.uniform(.10,.18),14)
ring(hp,HIT+1,3.2,10,RG,(1,0,.1)); ring(hp,HIT+3,2.0,9,RG,(1,0,.1)); ring(DP+Vector((0,0,.05)),HIT+1,4.2,12,RG)
for q in ROB[1:]:
    p=NP+Vector((*q['at'],1.0))
    for i in range(8): a=rg.uniform(0,6.28); puff(p+Vector((0,0,rg.uniform(-.7,.5))),q['hit']+2+rg.randrange(2),(math.cos(a)*1.6,math.sin(a)*1.6,rg.uniform(.2,1.3)),rg.uniform(.14,.34),rg.uniform(9,17))
for i in range(18): a=i/18*6.28; puff(NP+Vector((0,0,.08)),SL[2],(math.cos(a)*4.2,math.sin(a)*4.2,.35),rg.uniform(.16,.30),15)
ring(NP+Vector((0,0,.05)),SL[2],5.0,13,RB); ring(Vector((0,0,.05)),93,6.5,16,RB); ring(Vector((0,0,.06)),95,4.5,16,RG)
def nick(f):
    """pose, place and heading of Nick in his fight"""
    t=track([(30,0),(44,2),(SL[0]-2,5),(SL[0]+1,8.5),(SL[0]+5,14),(SL[1]-2,19.5),(SL[1]+1,23),(SL[1]+3,30),(SL[2]-3,43.5),(SL[2]+1,47.2),(80,52)],f); p=pose('Sword_Regular_Combo',t)
    z=max(0,1-((f-(SL[2]-5))/5.5)**2)*1.15 if SL[1]+2<f<SL[2]+1 else 0; spin=0
    if SL[1]+1<f<SL[2]-1: spin=-2*math.pi*io((f-SL[1]-1)/(SL[2]-SL[1]-3))
    return p,NP+Vector((0,0,z)),yaw_to(.75,-.55)+.9*math.sin((f-44)/14)+spin
def hand(P): return P.W['J_Bip_R_Hand'].translation.copy()
def sword_line(P):
    M=P.W['J_Bip_R_Hand']; a=P.W['J_Bip_R_Index1'].translation; b=P.W['J_Bip_R_Little1'].translation; d=(a-b).normalized(); return (M.translation+(a+b)/2)/2+d*.02,d
def anim(f):
    F=int(f); two=F-(F%2)
    # Dylan
    if f<34:
        g=F if 5<=F<=15 else two
        t=track([(0,0),(HIT-4,1.5),(HIT-3,3),(HIT-1,6),(HIT,7),(HIT+6,8.5),(34,17)],g); p=pose('Punch_Cross',t); wind=track([(0,8),(HIT-4,42),(HIT-1,-10),(HIT,-26),(HIT+7,-22),(34,-5)],g); lean=track([(0,4),(HIT-4,-10),(HIT,17),(HIT+8,14),(34,3)],g)
        p=twist(p,'DEF-spine.001',(0,0,1),-wind); p=twist(p,'DEF-spine.001',(1,0,0),lean); p=(p[0],p[1]+Vector((0,-track([(0,-.1),(HIT-4,-.22),(HIT,.20),(34,.12)],g),-.04)))
        D.put(p,DP,yaw_to(1,-.28),wind=(-.5*(1 if HIT-2<=g<HIT+3 else .25),0,0)); D.face(ALL_Angry=1,MTH_A=.0 if F<HIT-3 else .55)
    elif f<79: D.put(pose('Punch_Enter',20),(0,-40,0),0)
    # Nick
    p,l,y=nick(F if any(-3<=F-s<=3 for s in SL) else two)
    if 32<=f<80: N.put(p,l,y,wind=(-.2,0,.0)); N.face(ALL_Angry=1,MTH_A=.45 if any(-2<=F-s<=6 for s in SL) else 0)
    elif f<32: N.put(pose('Sword_Idle',two%40),NP,yaw_to(.6,-.8)); N.face(ALL_Angry=1)
    if f>=79:                                         # the two of them, back to back
        g=F if F<96 else two; u=eo((g-82)/11); br=.012*math.sin(g/7)
        fin=mix(pose('Punch_Enter',20),pose('Idle_Loop',5),.80); fin=twist(fin,'DEF-upper_arm.R',(0,1,0),16); fin=twist(fin,'DEF-upper_arm.L',(0,1,0),-16); fin=twist(fin,'DEF-thigh.R',(0,1,0),9); fin=twist(fin,'DEF-thigh.L',(0,1,0),-9); a=mix(pose('NinjaJump_Land',7),fin,u); a=twist(a,'DEF-spine.002',(1,0,0),lerp(18,6,u)+br*90); a=twist(a,'DEF-spine.001',(0,0,1),lerp(30,-8,u)); D.put(a,(.42+lerp(1.6,0,u),0,0),yaw_to(.42,-1),wind=(lerp(-.9,-.12,u),.0,.05+.05*math.sin(g))); D.face(ALL_Angry=1,MTH_A=.0)
        b=mix(pose('NinjaJump_Land',9),pose('Sword_Idle',6+(g%30)*.3),u); b=twist(b,'DEF-spine.002',(1,0,0),lerp(18,4,u)+br*90); b=twist(b,'DEF-spine.001',(0,0,1),lerp(-35,8,u)); N.put(b,(-.40+lerp(-1.7,0,u),.12,0),yaw_to(-.10,-1),wind=(lerp(.9,.1,u),0,.05)); N.face(ALL_Angry=1)
        if f>=103:                                    # they go: straight at the lens
            g=F; v=io((g-103)/5); t=track([(103,0),(109,1.5),(111,3.5),(113,7),(NF,8)],g); q=pose('Punch_Cross',t); q=twist(q,'DEF-spine.001',(0,0,1),-track([(103,0),(109,40),(112,6),(114,2)],g)); q=twist(q,'DEF-spine.001',(1,0,0),track([(103,0),(109,-12),(113,24)],g)); q=(q[0],q[1]+Vector((0,0,-.10*v)))
            a=mix(a,q,v); y=track([(103,0),(109,.18),(113,-1.30),(NF,-1.42)],g); D.put(a,(.42-.10*io((g-108)/5),y,0),yaw_to(lerp(.42,-.06,v),-1),wind=(-.1,.8*io((g-108)/4),0)); D.face(ALL_Angry=1,MTH_A=.8*io((g-107)/4))
            t=track([(103,0),(109,4.5),(112,7),(114,9),(NF,11)],g); b=mix(b,pose('Sword_Regular_Combo',t),v); y=track([(103,.12),(109,.25),(113,-.62),(NF,-.72)],g); N.put(b,(-.52,y,0),yaw_to(lerp(-.10,.12,v),-1),wind=(0,.8*io((g-108)/4),0)); N.face(ALL_Angry=1,MTH_A=.6*io((g-107)/4))
    # robots
    for i,q in enumerate(ROB):
        r=q['r']
        if q.get('kind'):
            h=HIT+3
            if F<h:
                if F<6: r.put(pose('Sprint_Loop',F*1.5,True),DP+Vector((lerp(4.2,1.5,F/6),lerp(.9,.05,F/6),0)),yaw_to(-1,.18))
                else: r.put(twist(pose('Zombie_Scratch',min(F+6,15)),'DEF-spine.001',(1,0,0),0 if F<HIT else -26),DP+Vector((lerp(1.5,1.12,(F-6)/4) if F<HIT else 1.16+.03*(F-HIT),0,0)),yaw_to(-1,.05))
            else:
                if r.dead is None: r.put(twist(pose('Zombie_Scratch',15),'DEF-spine.001',(1,0,0),-26),DP+Vector((1.22,0,0)),yaw_to(-1,.05)); r.blow(hp,(8.5,-.6,1.6),3,7.5)
                r.fly((F-h)/24)
        else:
            c=NP+Vector((*q['at'],0)); h=q['hit']+1; d=(NP-c).normalized(); g=two
            if f<30 or f>86: r.put(pose('Zombie_Idle_Loop',0),(0,-60,0),0); r.dead=None if f<30 else r.dead; continue
            if F<h: u=cl((g-32)/(q['hit']-34)); r.put(mix(pose('Zombie_Walk_Fwd_Loop',g+i*7,True),pose('Zombie_Scratch',track([(q['hit']-12,2),(q['hit'],14)],g)),io((g-q['hit']+13)/6)),c-d*(1-u)*2.4,yaw_to(d.x,d.y))
            else:
                if r.dead is None: r.put(pose('Zombie_Scratch',14),c,yaw_to(d.x,d.y)); r.blow(c+Vector((0,0,1)),-d*2.6,20+i,4.6)
                r.fly((F-h)/24)
    for r,x,y,ph,v in CROWD:
        if f<72: r.put(pose('Zombie_Walk_Fwd_Loop',two+ph,True),(x,y+7,0),yaw_to(-x*.05,-1)); 
        else: yy=max(1.3+abs(x)*.25,y-(two-72)*.055*v-max(0,two-96)*.10*v) if y>0 else y; r.put(pose('Sprint_Loop',two*.8+ph,True) if y>7 else pose('Zombie_Walk_Fwd_Loop',two*1.4+ph,True),(x,yy,0),yaw_to(-x*.12,-1) if y>0 else yaw_to(-x,-y))
        if y<0:
            u=eo((f-86)/14); r.put(pose('Zombie_Scratch',4+4*math.sin(two/9+ph)),(x*lerp(2.2,1,u),y,0) if f>78 else (0,-60,0),yaw_to(-x,-y))
    # blade
    tr=[]
    on=(38<=f<80) or f>=90
    for o in(blade,bladeh): o.hide_render=not on
    if on:
        a,d=sword_line(N); Q=d.to_track_quat('Z','Y'); fl=1+.07*math.sin(F*2.3); k=1.05 if f<80 else 1.05*eo((f-90)/5)
        for o in(blade,bladeh): o.matrix_world=Matrix.LocRotScale(a,Q,(fl,fl,max(k,.01)))
    # the arc the blade leaves
    V=[];Fc=[];mi=[]; rib.hide_render=True
    if 38<=f<80:
        S=[]
        for q in np.arange(f-4.2,f+.01,.11):
            p,l,y=nick(q); W=fk(p); O=Matrix.Translation(l)@Matrix.Rotation(y,4,'Z')@Matrix.Scale(N.k,4); i1,i2,ih=(BN.index(x) for x in('DEF-f_index.01.R','DEF-f_pinky.01.R','DEF-hand.R')); a=O@W[i1].translation; b=O@W[i2].translation; d=(a-b).normalized(); S.append(((O@W[ih].translation+(a+b)/2)/2,d))
        sp=[(S[i+1][0]+S[i+1][1]*1.3-S[i][0]-S[i][1]*1.3).length for i in range(len(S)-1)]
        if max(sp)>.16:
            n=len(S)
            for i,(a,d) in enumerate(S): u=i/(n-1); V+=[a+d*lerp(1.28,.45,u**.7),a+d*lerp(1.30,1.12,u),a+d*1.42]
            for i in range(n-1): k=i*3; Fc+=[(k,k+3,k+4,k+1),(k+1,k+4,k+5,k+2)]; mi+=[0,1]
            me=rib.data; me.clear_geometry(); me.from_pydata([tuple(v) for v in V],[],Fc); me.polygons.foreach_set('material_index',mi); me.update(); rib.hide_render=False
    # fire on the fist
    V=[];Fc=[];mi=[]; flames.hide_render=True
    if f<30 or f>=90:
        flames.hide_render=False; me=flames.data; R=random.Random(two*7+1); hs=[D.W['J_Bip_R_Hand'].translation]+([D.W['J_Bip_L_Hand'].translation] if f>=90 else []); amt=track([(0,.20),(HIT-4,.45),(HIT,1.4),(HIT+5,1.1),(29,.25)],f) if f<30 else .60*eo((f-90)/6)*(1 if f<108 else 1.25)
        vel=Vector((-1,0.1,.12)) if HIT-4<=f<HIT+4 else Vector((-.12,.05,1)) if f<109 else Vector((.05,.9,.45))
        for hnd in hs:
            fw=hnd+Vector((.05,0,0)) if f<30 else hnd
            for m,sc_ in((0,1),(1,.58)):
                for j in range(9):
                    b0=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*.075*amt*sc_; L=(.20+.34*R.random())*amt*sc_; dr=(vel+Vector((R.gauss(0,.28),R.gauss(0,.28),R.gauss(0,.18)))).normalized(); c=fw+b0
                    vv,ff=lathe([c-dr*.05,c,c+dr*L*.35,c+dr*L*.7+Vector((0,0,.03)),c+dr*L+Vector((0,0,.07))],[.01,.075*amt*sc_,.066*amt*sc_,.034*amt*sc_,.002],8); k=len(V); V+=vv; Fc+=[tuple(a+k for a in q) for q in ff]; mi+=[m]*len(ff)
        me.clear_geometry(); me.from_pydata([tuple(v) for v in V],[],Fc); me.polygons.foreach_set('material_index',mi); me.update()
    for o,at,f0,v,r,life,ph in puffs:
        t=(two-f0); o.hide_render=not(0<=t<life)
        if not o.hide_render: q=t/24; u=t/life; s=r*(eo(t/5,2)*1.0+.25*u)*(1-ei((u-.45)/.55,2)); o.matrix_world=Matrix.LocRotScale(at+v*(1-math.exp(-3.2*q))/3.2*1.5+Vector((0,0,.25*q)),Quaternion((0,0,1),ph+q),(s,s,s))
    for o,at,f0,R_,life,Q in rings:
        t=f-f0; o.hide_render=not(0<=t<life)
        if not o.hide_render: s=R_*eo((t+1)/life,2.4); o.matrix_world=Matrix.LocRotScale(at,Q,(s,s,s*max(.05,1-t/life)*2.0))
    SHIP.location=Vector((6,175,150))+Vector((0,0,1.2*math.sin(f/20)))
CAM=[ # frame, position, look at, lens, roll
 (0,(1.35,-2.05,.95),(-.35,.10,1.42),25,7),(HIT-3,(.75,-2.35,.72),(-.10,.1,1.36),25,2),(HIT,(-.55,-2.35,.85),(.12,.05,1.30),29,-4),(HIT+4,(-.60,-2.5,.85),(.20,.05,1.28),27,-3),(33,(-1.7,-2.15,.75),(.85,.35,1.50),23,5),
 (40,(1.55,-1.30,.62),(3.15,2.2,1.30),22,7),(SL[0]+1,(2.35,-1.25,.55),(3.2,2.2,1.22),23,-6),(SL[1],(4.05,-1.05,.70),(3.05,2.2,1.30),23,8),(SL[2]-4,(3.7,-1.35,.42),(3.1,2.2,1.95),23,2),(SL[2]+1,(3.4,-1.5,.35),(3.1,2.2,1.05),24,-5),(77,(3.0,-1.7,.42),(2.5,2.2,1.2),23,-3),
 (84,(.45,-2.35,.30),(0,.0,1.25),23,4),(96,(.14,-2.45,.42),(0,.3,1.62),22,0),(108,(.0,-2.62,.62),(.03,.6,1.80),22,-1),(113,(.02,-2.62,.98),(.05,.3,1.50),20,-5),(NF,(.02,-2.72,1.02),(.05,.3,1.46),20,-7)]
def camera(f):
    for a,b in zip(CAM,CAM[1:]):
        if f<=b[0]: break
    u=cl((f-a[0])/(b[0]-a[0])); u=io(u) if b[0]-a[0]>5 else u; p=Vector(a[1]).lerp(Vector(b[1]),u); l=Vector(a[2]).lerp(Vector(b[2]),u); L=lerp(a[3],b[3],u); ro=lerp(a[4],b[4],u)
    sh=0
    for h,k in((HIT,.10),(HIT+3,.13),(SL[0],.045),(SL[1],.05),(SL[2],.13),(92,.05),(113,.10)):
        if f>=h: sh+=k*math.exp(-(f-h)/3.2)
    r=np.random.default_rng(int(f)*13+5); j=Vector(r.normal(size=3)*sh); hh=.012; j+=Vector((hh*math.sin(f*.31),0,hh*math.sin(f*.43+1)))
    d=(l+j*1.0-p-j*.3).normalized(); Q=d.to_track_quat('-Z','Y'); cam.matrix_world=Matrix.LocRotScale(p+j*.3,Q@Quaternion((0,0,1),math.radians(ro+sh*30*(1 if int(f)%2 else -1))),None); cd.lens=L; return cam.matrix_world.copy(),L
def seen(M,L,p):
    q=M.inverted()@Vector(p); k=L/36*H
    return (W/2+q.x/-q.z*k,H/2-q.y/-q.z*k,-q.z) if q.z<-.05 else None
SKY=None; SKY0=None; MOOD=[1.0]
def sky(M,L):
    """painted clouds on a dome, wound round the ship"""
    global SKY,SKY0
    if SKY is None:
        h,w=1100,2600; el=np.linspace(math.pi/2,-.2,h)[:,None]; az=np.linspace(-1.75,1.75,w)[None,:]; sh=Vector((6,175,150)).normalized(); sa=math.atan2(sh.x,sh.y); se=math.asin(sh.z); r=np.random.default_rng(4)
        dx=(az-sa)*np.cos(el); dy=el-se; R=np.hypot(dx,dy); T=np.arctan2(dy,dx)+1.9*np.exp(-R*1.6)
        n=np.zeros((h,w),np.float32)
        for k,(a,b) in enumerate(((5,3),(11,6),(23,13),(47,29),(90,60))):
            g=cv2.resize(r.random((b*3,a*2)).astype(np.float32),(1024,512),interpolation=cv2.INTER_CUBIC); g=np.concatenate([g,g[:,::-1]],1); n+=cv2.remap(g,((T%(2*math.pi))/(2*math.pi)*2047).astype(np.float32),(np.clip(R/2.2,0,1)*511).astype(np.float32),cv2.INTER_LINEAR)*.55**k
        n=(n-n.min())/(n.max()-n.min()); n=n+.10*np.exp(-((R-.42)/.12)**2)-.05; g=np.clip(1-el/1.2,0,1); base=np.array((.085,.028,.135))*(1-g[...,None])+np.array((.62,.10,.12))*g[...,None]
        c=base*np.ones((h,w,1)); 
        for t,m in((.42,(1.35,1.25,1.25)),(.52,(1.55,1.45,1.35)),(.62,(1.75,1.85,1.35))): c=c*(1-comp.ss(t,t+.012,n)[...,None])+c*np.array(m)*comp.ss(t,t+.012,n)[...,None]
        c+=np.array((.55,.03,.05))*np.exp(-(R/.50)**2)[...,None]*.7; SKY=c.astype(np.float32)
        n2=np.zeros((h,w),np.float32); r2=np.random.default_rng(11)
        for k,(a,b_) in enumerate(((4,5),(9,12),(20,26),(44,58))): n2+=cv2.resize(r2.random((b_,a)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)*.5**k
        n2=(n2-n2.min())/(n2.max()-n2.min()); g=np.clip(1-(el+.02)/.95,0,1)[...,None]; base=np.array((.05,.11,.36))*(1-g)+np.array((1.0,.36,.15))*g; base=base*np.ones((h,w,1)); m=(comp.ss(.52,.535,n2)*.8+comp.ss(.62,.635,n2)*.5)[...,None]; base=base*(1-m*.55)+np.array((1.0,.52,.36))*m*.55*(.45+.75*g); sun=np.hypot((az-.02)*np.cos(el),el-.19); base+=np.array((1,.62,.22))*np.exp(-(sun/.22)**2)[...,None]*.8; base=np.where((sun<.072)[...,None],np.array((1.25,1.0,.55)),base); SKY0=base.astype(np.float32)
    k=L/36*H; X,Y=np.meshgrid(np.arange(0,W,4),np.arange(0,H,4)); d=np.stack([(X-W/2)/k,-(Y-H/2)/k,-np.ones_like(X,float)],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True); d=d@np.array(M.to_3x3()).T
    u=((np.arctan2(d[...,0],np.abs(d[...,1]))+1.75)/3.5*2599).astype(np.float32); v=((math.pi/2-np.arcsin(np.clip(d[...,2],-1,1)))/(math.pi/2+.2)*1099).astype(np.float32); u=cv2.resize(u,(W,H)); v=cv2.resize(v,(W,H)); q=MOOD[0]; return cv2.remap(SKY if q>=1 else SKY0 if q<=0 else SKY*q+SKY0*(1-q),u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def poly(im,pts,c,a=1.0):
    o=im.copy(); cv2.fillPoly(o,[np.int32(np.array(pts)*16)],c,cv2.LINE_AA,4); return cv2.addWeighted(o,a,im,1-a,0) if a<1 else o
def star(im,p,R,c,seed,n=9,thin=.10):
    r=random.Random(seed)
    for i in range(n): a=i/n*6.283+r.uniform(-.2,.2); q=R*r.uniform(.45,1.1); w=R*thin*r.uniform(.6,1.3); im=poly(im,[(p[0]+math.cos(a)*q,p[1]+math.sin(a)*q),(p[0]-math.sin(a)*w,p[1]+math.cos(a)*w),(p[0]-math.cos(a)*w*1.2,p[1]-math.sin(a)*w*1.2),(p[0]+math.sin(a)*w,p[1]-math.cos(a)*w)],c)
    return im
def lines(im,p,c,seed,n=60,r0=.34,a=.8,wd=1.0):
    r=random.Random(seed); o=im.copy(); R=math.hypot(W,H)
    for i in range(n): t=r.uniform(0,6.283); q=H*r0*r.uniform(.8,1.7); w=r.uniform(.002,.011)*wd; cv2.fillPoly(o,[np.int32([[(p[0]+math.cos(t)*q)*16,(p[1]+math.sin(t)*q)*16],[(p[0]+math.cos(t-w)*R)*16,(p[1]+math.sin(t-w)*R)*16],[(p[0]+math.cos(t+w)*R)*16,(p[1]+math.sin(t+w)*R)*16]])],c,cv2.LINE_AA,4)
    return cv2.addWeighted(o,a,im,1-a,0)
def one(f):
    M,L=camera(f); anim(f); sc.render.filepath=os.path.abspath(f'{OUT}/x{A.get("tag","")}.exr'); bpy.ops.render.render(write_still=True)
    X=comp.layers(sc.render.filepath); X['L']=np.stack([cv2.medianBlur(np.clip(X['L'][...,1],0,4),5)]*3,-1); P=np.array(M.translation); red=(1,.10,.05); li=[]
    if HIT-2<=f<HIT+14: li.append((hp,(1,.55,.16),7,2.2*(1 if f<HIT+4 else math.exp(-(f-HIT-4)/5))))
    if f<30 or f>=90: li.append((D.W['J_Bip_R_Hand'].translation+Vector((0,-.1,.1)),(1,.42,.08),2.6,1.0))
    if 38<=f<80 or f>=90: a,d=sword_line(N); li.append((a+d*.7,(.15,.60,1),3.6,1.25))
    c,al,Z,E=comp.cel(X,P,fog=((.15,.055,.20),16,320,.86),lights=li,line=3.0*W0/1080,scale=SS)
    # red light from the ship along the edges facing it
    sd=np.array((Vector((6,175,150))-M.translation).normalized(),np.float32); V=P.astype(np.float32)-X['P']; V/=np.maximum(np.linalg.norm(V,axis=-1,keepdims=True),1e-4); rim=comp.ss(.42,.50,1-np.clip((V*X['N']).sum(-1),0,1))*comp.ss(.05,.15,(X['N']*sd).sum(-1))*((X['id']>=10)&(X['id']<=31)&(X['id']!=16)&(X['id']!=26)); c=c+rim[...,None]*(X['alb']*1.2+.16)*np.array((1.0,.13,.10),np.float32)
    im=c*al+sky(M,L)*(1-al); G=np.isin(X['id'],(26,16,32,45,60,61,62,63,64,65,66,67)).astype(np.float32)*np.where(np.isin(X['id'],(45,)),.35,np.where(np.isin(X['id'],(16,26)),.25,1.0)); return im.astype(np.float32),G*X['a'],M,L
def finish(f):
    whip=[a for a in((34,40),(77,84)) if a[0]<=f<a[1]]; sub=3 if whip and A.get('mb','1')=='1' else 1; im=0;G=0
    for k in range(sub): x,g_,M,L=one(f+(k/sub)*.8); im=im+x/sub; G=G+g_/sub
    s=(W//4,H//4); gl=cv2.resize(im*G[...,None],s,interpolation=cv2.INTER_AREA); b=cv2.GaussianBlur(gl,(0,0),W/220)*.55+cv2.GaussianBlur(gl,(0,0),W/70)*.50; im=im+cv2.resize(b,(W,H))
    im=comp.srgb(im/(1+.12*im)); lu=im.mean(-1,keepdims=True); im=lu+(im-lu)*1.16; im=np.clip(im,0,1); im=im*.45+.55*(im*im*(3-2*im)); im=(im*255).astype(np.uint8); F=int(f); p=seen(M,L,hp)
    if F in(HIT,HIT+1,HIT+2) and p:                 # the impact, in ink
        x=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(0,0),2*SS); bg=np.full_like(im,255); bg=lines(bg,p,(0,0,0),F,70,.17,1,1.6); keep=np.isin(np.round(comp.layers(sc.render.filepath)['id']),range(10,33)); keep=cv2.dilate(keep.astype(np.uint8),np.ones((3,3)))>0; t=np.where(x>125,255,0).astype(np.uint8); o=np.where(keep[...,None],np.stack([t]*3,-1),bg); o=star(o,p,W*.40,(255,255,255),F,11,.13)
        if F==HIT+1: o=255-o; im=np.where(o>127,np.array((255,236,214),np.uint8),np.array((196,16,22),np.uint8))
        else: im=o
    elif HIT+3<=F<HIT+7 and p: u=(F-HIT-3)/4; im=star(im,p,W*(.62-.25*u),(255,214,120),F,12,.09); im=star(im,p,W*(.40-.16*u),(255,255,246),F+1,10,.12); im=lines(im,p,(255,240,214),F,46,.30,.55*(1-u))
    elif HIT-4<=F<HIT and p: im=lines(im,p,(255,255,255),F,40,.36,.5)
    for q in ROB[1:]:
        h=q['hit']; z=seen(M,L,NP+Vector((*q['at'],1.25)))
        if z and h<=F<h+4: u=(F-h)/4; im=star(im,z,W*(.34-.12*u),(120,214,255),F+h,10,.07); im=star(im,z,W*(.21-.08*u),(255,255,255),F+h+1,8,.11)
    if F==SL[2]:
        z=seen(M,L,NP+Vector((.2,0,.4))); im=lines(255-im,z,(255,255,255),F,60,.22,.8) if z else im
    elif SL[2]<F<SL[2]+4: im=lines(im,(W/2,H*.62),(200,236,255),F,44,.30,.5*(1-(F-SL[2])/4))
    if 109<=F<NF:
        z=seen(M,L,D.W['J_Bip_R_Hand'].translation) or (W/2,H*.4); z=z[:2]
        if F<119: im=lines(im,z,(255,236,214),F,54,.26,.55 if F>=111 else .3)
        if F in(113,114,115,116): u=(F-113)/4; im=star(im,z,W*(.50-.2*u),(255,206,110),F,12,.08); im=star(im,z,W*(.32-.12*u),(255,255,246),F+1,10,.11)
        if F>=119:
            x=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(0,0),2*SS); keep=np.isin(comp.layers(sc.render.filepath)['id'],range(10,30)); bg=lines(np.full_like(im,255),z,(0,0,0),F,80,.24,1,1.7); o=np.where(keep[...,None],np.stack([np.where(x>170,255,0).astype(np.uint8)]*3,-1),bg); o=star(o,z,W*.24,(255,255,255),F,11,.13)
            im=o if F%2 else np.where(o>127,np.array((196,16,22),np.uint8),np.array((255,236,214),np.uint8))
    if F in(92,93): im=cv2.addWeighted(im,.55 if F==92 else .8,np.full_like(im,255),.45 if F==92 else .2,0)
    im=cv2.resize(im,(W0,W0*16//9),interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; v=1-.30*np.clip(((xx/w-.5)**2*1.5+(yy/h-.5)**2*1.3)*1.7-.12,0,1); im=(im*v[...,None]).astype(np.uint8); cv2.imwrite(f'{OUT}/f{F:04d}.png',im[...,::-1])
if __name__=='__main__':
    fs=[int(x) for x in A['f'].split(',')] if 'f' in A else range(int(A.get('a',0)),NF,int(A.get('n',1)))
    for f in fs:
        if os.path.exists(f'{OUT}/f{f:04d}.png'): continue
        t=time.time()
        for q in ROB:                                 # a wreck needs its first frame first
            h=(HIT+3) if q.get('kind') else q['hit']+1; q['r'].dead=None
        finish(f); print('f',f,round(time.time()-t,1),flush=True)
