"""The whole cut: 360 frames, song 42.21 -> 57.21. The fight (shot.py) sits at 144."""
from shot import *
import shot as S
T0=144; END=360
def on(x,a,b): return a<=x<b
# ---- more things
IRIS=[m for m in bpy.data.materials if m.name in('c_sred','c_shot')]
def eye(u):
    for m in IRIS:
        e=[n for n in m.node_tree.nodes if n.type=='EMISSION'][0]; c=(1,.05,.03) if m.name=='c_sred' else (1,.62,.42); e.inputs[0].default_value=(*[max(.012,x*u) for x in c],1)
xp=[]
def xpuff(at,f0,v,r,life,i=0):
    o=link(bpy.data.objects.new('xp',PUFF[len(xp)%4 if i==0 else i])); xp.append((o,Vector(at),f0,Vector(v),r,life,rg.uniform(0,6)))
xr=[]
def xring(at,f0,R,life,m,nrm=(0,0,1),w=1.0):
    o=mesh('xr',*torus(1,.018*w,72,6),m); xr.append((o,Vector(at),f0,R,life,Vector(nrm).to_track_quat('Z','Y')))
LAND=[(104,-.95,5.2),(108,1.05,6.0),(112,.03,2.9),(115,-2.9,6.2),(117,3.0,6.8)]; LR=[Robot(1.45) for _ in LAND]
for f0,x,y in LAND:
    for i in range(12): a=i/12*6.28+x; xpuff((x,y,.08),f0,(math.cos(a)*3.4,math.sin(a)*3.4,.6),rg.uniform(.16,.36),16)
    xring((x,y,.05),f0,3.4,10,RG)
for i in range(14): a=i/14*6.28; xpuff((0,0,.08),274,(math.cos(a)*3.6,math.sin(a)*3.6,.4),rg.uniform(.2,.4),18)
SC=Vector((6,175,150)); BOOM=[]; EX0=311
FX1=look.mat('boomhot',(1,.70,.22),glow=True,idx=65); FX2=look.mat('boomred',(1,.20,.04),glow=True,idx=64); FX3=look.mat('boomdark',(.20,.06,.10),idx=55)
BM=[]
for i,m in enumerate((FX1,FX2,FX3)): o=mesh('bm%d'%i,*cauli(20+i,14),m); BM.append(o.data); bpy.data.objects.remove(o)
for i in range(64):
    d=Vector((rg.gauss(0,1),rg.gauss(-.3,.8),rg.gauss(0,1))).normalized(); k=2 if i%5>2 else (1 if i%5>0 else 0); o=link(bpy.data.objects.new('boom',BM[k])); BOOM.append((o,d*rg.uniform(4,34),d*rg.uniform(26,92),rg.uniform(14,34)*(1.15 if k==2 else .95),rg.randrange(0,6)+(2 if k==2 else 0),rg.uniform(0,6),k))
SH=[]; sm=[look.mat('shard%d'%i,c,idx=58+i) for i,c in enumerate(((.05,.05,.09),(.11,.11,.18)))]
for i in range(60):
    b=city.B(); q=rg.uniform(1.2,5.5); b.box(-q,q,-q*.7,q*.7,-q*.16,q*.16,sm[i%2]); o=b.done('shard'); d=Vector((rg.gauss(0,1),rg.gauss(-.5,.7),rg.gauss(0,1))).normalized(); SH.append((o,d*rg.uniform(20,44),d*rg.uniform(30,110)+Vector((0,-rg.uniform(10,60),20)),Vector((rg.gauss(0,1),rg.gauss(0,1),rg.gauss(0,1))).normalized(),rg.uniform(1,7)))
xring(SC,EX0,240,26,RG,(0,-1,.35),1.5); xring(SC,EX0+4,170,24,RG,(.25,-1,.2),1.5)
tr1=mesh('tr1',[(0,0,0)]*3,[(0,1,2)],[FO,FY]); tr2=mesh('tr2',[(0,0,0)]*3,[(0,1,2)],[BL,BH])
def fill(o,V,Fc,mi): me=o.data; me.clear_geometry(); me.from_pydata([tuple(v) for v in V],[],Fc); me.polygons.foreach_set('material_index',mi); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update(); o.hide_render=not Fc
def park():
    for o,*_ in puffs+rings+xp+xr: o.hide_render=True
    for o,*_ in BOOM+SH: o.hide_render=True
    for o in(rib,flames,blade,bladeh,tr1,tr2): o.hide_render=True
    for q in ROB: q['r'].dead=None; q['r'].put(pose('Zombie_Idle_Loop',0),(0,-60,0),0)
    for r,*_ in CROWD: r.put(pose('Zombie_Idle_Loop',0),(0,-60,0),0)
    for r in LR: r.put(pose('Zombie_Idle_Loop',0),(0,-60,0),0)
    SHIP.location=SC; SHIP.hide_render=False; eye(1); MOOD[0]=1.0
def xdo(g):
    two=g-g%2
    for o,at,f0,v,r,life,ph in xp:
        t=two-f0+(f0%2); o.hide_render=not(0<=t<life)
        if not o.hide_render: q=t/24; u=t/life; s=r*(eo(t/5,2)+.25*u)*(1-ei((u-.45)/.55,2)); o.matrix_world=Matrix.LocRotScale(at+v*(1-math.exp(-3.2*q))/3.2*1.5+Vector((0,0,.25*q)),Quaternion((0,0,1),ph+q),(s,s,s))
    for o,at,f0,R_,life,Q in xr:
        t=g-f0; o.hide_render=not(0<=t<life)
        if not o.hide_render: s=R_*eo((t+1)/life,2.4); o.matrix_world=Matrix.LocRotScale(at,Q,(s,s,s*max(.05,1-t/life)*2.0))
def sword(k,F):
    a,d=sword_line(N); Q=d.to_track_quat('Z','Y'); fl=1+.07*math.sin(F*2.3)
    for o in(blade,bladeh): o.hide_render=k<=.02; o.matrix_world=Matrix.LocRotScale(a,Q,(fl,fl,max(k,.01)*1.05))
def fire(hs,amt,seed,vel=Vector((-.12,.05,1)),o=None):
    V=[];Fc=[];mi=[]; R=random.Random(seed)
    for h in hs:
        for m,sc_ in((0,1),(1,.58)):
            for j in range(9):
                b0=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*.075*amt*sc_; Ln=(.20+.34*R.random())*amt*sc_; dr=(vel+Vector((R.gauss(0,.28),R.gauss(0,.28),R.gauss(0,.18)))).normalized(); c=h+b0
                vv,ff=lathe([c-dr*.05,c,c+dr*Ln*.35,c+dr*Ln*.7,c+dr*Ln+Vector((0,0,.05))],[.01,.075*amt*sc_,.066*amt*sc_,.034*amt*sc_,.002],8); k=len(V); V+=vv; Fc+=[tuple(a+k for a in q) for q in ff]; mi+=[m]*len(ff)
    fill(o or flames,V,Fc,mi)
def sing(P,g,ws,**k):
    """the mouth follows the words"""
    t=42.21+g/24; a=0
    for s,e in ws:
        if s-.03<=t<e: a=max(a,.75*math.sin(math.pi*cl((t-s+.03)/(e-s+.03)))**.5)
    P.face(MTH_A=a,**k)
WS=[(42.37,42.75),(43.01,43.2),(43.23,43.45),(43.47,43.6),(43.63,43.92),(43.95,44.2),(44.29,44.5),(44.73,44.9),(44.91,45.0),(45.03,45.25),(45.29,45.55),(45.61,45.72),(45.87,46.1),(46.13,46.4),(46.41,46.6),(46.61,46.75),(46.79,47.0),(47.05,47.25),(47.27,47.36),(47.37,47.5),(47.51,47.78),(47.81,48.2),(53.33,53.4),(53.41,53.6),(53.65,53.9),(53.93,54.15),(54.19,54.45),(54.49,54.8),(54.85,55.05)]
def head(P): return P.W['J_Bip_C_Head'].translation+Vector((0,0,.09))
def eyes(P): return (P.W['J_Adj_L_FaceEye'].translation+P.W['J_Adj_R_FaceEye'].translation)/2
def kf(keys,g): return track(keys,g)
def vkf(keys,g): return Vector([track([(f,v[i]) for f,v in keys],g) for i in range(3)])
def set_cam(p,l,L,ro=0,g=0,shake=0):
    p,l=Vector(p),Vector(l); r=np.random.default_rng(int(g)*13+5); j=Vector(r.normal(size=3)*shake); hh=.010; j+=Vector((hh*math.sin(g*.31),0,hh*math.sin(g*.43+1)))*min(1,(l-p).length)
    d=(l+j-p-j*.3).normalized(); cam.matrix_world=Matrix.LocRotScale(p+j*.3,d.to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(ro+shake*30*(1 if int(g)%2 else -1))),None); cd.lens=L; return cam.matrix_world.copy(),L
RED,BLU,FIRE=(1,.10,.05),(.15,.60,1),(1,.42,.08)
def scene(g):
    """-> camera matrix, lens, lights, dict of finishing touches"""
    two=int(g)-int(g)%2; G=int(g); park(); li=[]; X=dict(lit=(1.06,1,.96),shd=(.36,.36,.66),fog=((.15,.055,.20),16,320,.86),rim=1.0)
    WARM=dict(lit=(1.16,.98,.80),shd=(.46,.36,.60),fog=((.95,.42,.26),14,300,.80),rim=0)
    if G<51:                                          # walking home
        MOOD[0]=0; SHIP.hide_render=True; X.update(WARM); y=2.6-g*.052; up=io((g-36)/8)
        p=pose('Walk_Loop',two*1.0,True); p=twist(p,'DEF-neck',(1,0,0),-22*up); D.put(p,(-.37,y,0),yaw_to(.08,-1),wind=(.12,.25,0)); sing(D,G,WS,BRW_Joy=.3,EYE_Close=1 if G in(20,21) else 0,BRW_Surprised=up)
        q=pose('Walk_Loop',two*1.0+14,True); q=twist(q,'DEF-neck',(0,0,1),18*(1-up)); q=twist(q,'DEF-neck',(1,0,0),-24*up); N.put(q,(.42,y+.18,0),yaw_to(-.05,-1),wind=(.10,.25,0)); N.face(MTH_Fun=.6*(1-up),EYE_Close=1 if G in(12,13) else 0,BRW_Surprised=up)
        M=set_cam((kf([(0,-.9),(50,.18)],g),y-kf([(0,2.35),(30,1.75),(50,1.35)],g),kf([(0,.42),(50,1.05)],g)),(0,y,kf([(0,1.18),(50,1.42)],g)),kf([(0,24),(50,27)],g),kf([(0,-3),(50,1)],g),g); return *M,li,X
    if G<103:                                         # what they see
        u=cl((g-51)/40); MOOD[0]=io((g-56)/18); q=MOOD[0]; X={k:(tuple(a*(1-q)+b*q for a,b in zip(WARM[k],X[k])) if k in('lit','shd') else X[k]) for k in X}; X['fog']=(tuple(a*(1-q)+b*q for a,b in zip(WARM['fog'][0],(.15,.055,.20))),16,320,.86); X['rim']=q
        SHIP.location=SC+Vector((0,20*(1-eo(u,2)),215*(1-eo(u,2.2)))); o=io((g-82)/4) if G>=82 else 0; eye(.012+.99*o); X['cloud']=1
        a=twist(pose('Idle_Loop',two*.6,True),'DEF-neck',(1,0,0),-20); D.put(a,(-.46,.0,0),yaw_to(.05,1),wind=(.25*q,-.55*q,.1)); b=twist(pose('Idle_Loop',two*.6+20,True),'DEF-neck',(1,0,0),-18); N.put(b,(.46,.05,0),yaw_to(-.08,1),wind=(.2*q,-.5*q,.1))
        k=eo((g-51)/46,2); M=set_cam((.10,-2.7+.5*k,lerp(1.25,.75,k)),(.35,6,lerp(2.4,5.2,k)),lerp(26,23,k),lerp(-2,2,k),g,.05*math.exp(-(g-82)/5) if g>=82 else .012*q); 
        if o>0: li.append((SHIP.location+Vector((-2,-60,-40)),RED,260,1.3*o))
        if on(G,82,86): X['flash']=((255,120,100),.42*(1-(G-82)/4))
        return *M,li,X
    if G<124:                                         # they land
        D.put(twist(pose('Punch_Enter',20),'DEF-spine.002',(1,0,0),8),(-.66,-.75,0),yaw_to(.15,1),wind=(0,-.5,.1)); N.put(pose('Sword_Idle',two*.5),(.66,-.65,0),yaw_to(-.1,1),wind=(0,-.4,.1)); xdo(G)
        for r,(f0,x,y) in zip(LR,LAND):
            if G<f0-5: continue
            z=max(0,(f0-g)*1.9); r.put(pose('NinjaJump_Idle_Loop',10) if g<f0 else pose('NinjaJump_Land',2+(two-f0)*.42) if g-f0<16 else pose('Zombie_Idle_Loop',two),(x,y,z),yaw_to(-x*.12,-1))
        sh=sum(.11*math.exp(-(g-f0)/2.6) for f0,_,_ in LAND if g>=f0); M=set_cam((.05,lerp(-3.75,-3.25,(g-103)/21),.70),(0,3.5,1.72),lerp(23,26,(g-103)/21),-3,g,sh); return *M,li,X
    if G<144:                                         # their faces
        nick=G<134; h=(g-124)/10 if nick else (g-134)/10
        if nick:
            b=twist(pose('Sword_Idle',6),'DEF-spine.002',(1,0,0),-8); b=twist(b,'DEF-neck',(1,0,0),-16); N.put(b,(0,0,0),yaw_to(.10,-1),wind=(.35,.1,.12)); D.put(pose('Idle_Loop',0),(0,-40,0),0); sing(N,G,WS,ALL_Angry=.9); H=eyes(N); c=eo(h*2.2,2)
            li.append((H+Vector((-.55,-.55,-.45)),BLU,2.2,2.6*c)); M=set_cam(H+Vector((.18-.12*h,-.70+.06*h,-.03)),H+Vector((0,0,.035)),lerp(32,36,h),-5,g,.004)
            X['streak']=((90,200,255),h) 
        else:
            a=twist(pose('Punch_Enter',20),'DEF-spine.002',(1,0,0),6); a=mix(a,pose('Idle_Loop',5),.85); D.put(a,(0,0,0),yaw_to(-.08,-1),wind=(-.4,.1,.12)); N.put(pose('Idle_Loop',0),(0,-40,0),0); sing(D,G,WS,ALL_Angry=1); H=eyes(D); c=eo(h*2.2,2); fire([H+Vector((.30,-.12,-.62)),H+Vector((-.34,-.10,-.66))],1.5*c+.05,two*7+3)
            li.append((H+Vector((.30,-.60,-.50)),FIRE,2.2,2.8*c)); M=set_cam(H+Vector((-.14+.08*h,-.66+.18*h,-.02)),H+Vector((0,0,.03)),lerp(32,44,h),5,g,.004)
        return *M,li,X
    if G<EX0:                                         # up
        q=g-267; u=cl((q-7)/37); P0=Vector((0,.4,1.02)); P1=SC+Vector((-2,-46,-6)); w=ei(u,2.1); mid=P0.lerp(P1,w)+Vector((0,0,14*math.sin(math.pi*w)*(1-w)))
        dirn=(P1-P0).normalized(); air=cl((q-7)/4)
        if q<7:
            a=mix(pose('NinjaJump_Land',3),pose('NinjaJump_Land',9),io(q/6)); D.put(a,(-.62,.3,0),yaw_to(0,1),wind=(0,-.2,.0)); N.put(mix(pose('NinjaJump_Land',2),pose('NinjaJump_Land',10),io(q/6)),(.62,.3,0),yaw_to(0,1)); sword(1,G); fire([D.W['J_Bip_R_Hand'].translation],1.1,two*7)
            for i,(r,x,y,ph,v) in enumerate(CROWD): r.put(pose('Sprint_Loop',two*.9+ph,True),(x,max(3.2,y*.6+1.5)-q*.12,0),yaw_to(-x*.1,-1))
            xdo(G); M=set_cam((.0,-3.1,.45),(0,3,lerp(1.6,2.6,q/7)),22,0,g,.02)
        else:
            s=.75+.0*w; ph=q*.42; off=Vector((math.cos(ph),0,math.sin(ph)*.8))*lerp(.75,1.25,u)
            def fly(P,at,pz,tw):
                P.set(pz,Vector((0,0,0)),0); 
                yaw=yaw_to(0,1); P.arm.matrix_world=Matrix.Translation(at)@Matrix.Rotation(math.radians(-47*air),4,'X')@Matrix.Rotation(tw,4,'Y' if False else 'Z')@Matrix.Rotation(yaw,4,'Z')@RZ@P.base; Q={b:None for b in P.W}
                old=P.W; A=P.arm.matrix_world; B0=(Matrix.Rotation(0,4,'Z')@RZ@P.base).inverted(); P.W={b:A@(B0@m) for b,m in old.items()}; P.fwd=Vector((0,.7,.7)); P.dress((0,-1.2,-1.1))
            fly(D,mid-off-Vector((0,0,1)),twist(pose('Punch_Cross',7),'DEF-spine.001',(0,0,1),18),0); fly(N,mid+off-Vector((0,0,1)),mix(pose('Sword_Heavy_Combo',9),pose('Jump_Loop',6),.35),0); D.face(ALL_Angry=1,MTH_A=.5); N.face(ALL_Angry=1,MTH_A=.5); sword(1.15,G)
            fire([D.W['J_Bip_R_Hand'].translation],1.7,two*7,Vector((0,-.8,-.7)))
            for o,sg in((tr1,-1),(tr2,1)):           # what they leave behind
                V=[];Fc=[];mi=[]
                for m,rr in((0,.17),(1,.085)):
                    pts=[];rad=[]
                    for k in range(16):
                        qq=max(7,q-k*.55); uu=cl((qq-7)/37); ww=ei(uu,2.1); mm=P0.lerp(P1,ww)+Vector((0,0,14*math.sin(math.pi*ww)*(1-ww))); pp=qq*.42; of=Vector((math.cos(pp),0,math.sin(pp)*.8))*lerp(.75,1.25,uu); c=mm+of*sg-dirn*(1.05+.05*k); 
                        if pts and (c-pts[-1]).length<.05: break
                        pts.append(c); rad.append(rr*(.12,.55,.85)[k]*(1) if k<3 else rr*(1-k/16)**.8*(1+.18*math.sin(k*2.1+q*2)))
                    if len(pts)>2: vv,ff=lathe(pts,rad,10); k0=len(V); V+=vv; Fc+=[tuple(a+k0 for a in t) for t in ff]; mi+=[m]*len(ff)
                fill(o,V,Fc,mi)
            for r,x,y,ph,v in CROWD: r.put(pose('Zombie_Idle_Loop',ph),(x,3+abs(x)*.4+y*.3,0),yaw_to(-x,-y))
            xdo(G); back=lerp(3.6,5.2,air); cp=mid-dirn*lerp(2.6,2.3,u)+Vector((lerp(.4,2.0,io(u*1.6)),-1.0,lerp(-1.2,-.5,u))); cp.z=max(cp.z,.35); M=set_cam(cp,mid+dirn*lerp(1.0,4.5,u),lerp(22,19,u),8*math.sin(q*.13),g,.03+.05*u); li+= [(D.W['J_Bip_R_Hand'].translation,FIRE,3.2,1.2),(N.W['J_Bip_R_Hand'].translation+Vector((0,.3,.6)),BLU,3.2,1.2)]; X['speed']=.30+.45*u
        if G>=308: X['ink']=G
        return *M,li,X
    # it goes up
    q=g-EX0; f_=EX0; land=329; two=int(q)-int(q)%2
    SHIP.hide_render=q>=5; eye(1); d=q/24
    for o,at,v,r,dl,ph,k in BOOM:
        t=two/24-dl/24; o.hide_render=t<0
        if t>=0: s=r*eo(t/.42,2.2)*(1+.35*t)*(1 if k==2 else max(.02,1-ei((t-1.05)/1.0,2))); o.matrix_world=Matrix.LocRotScale(SC+at+v*(1-math.exp(-2.2*t))/2.2+Vector((0,0,4*t)),Quaternion((0,0,1),ph+t*.5),(s,s,s))
    for o,at,v,ax,w in SH:
        o.hide_render=q<3; t=max(0,(q-3)/24); o.matrix_world=Matrix.Translation(SC+at+v*t+Vector((0,0,-14*t*t)))@Matrix.Rotation(w*t,4,ax)
    xdo(G); MOOD[0]=1-.65*io((g-325)/30); X['rim']=.8; boom=max(0,1-q/34); li.append((SC+Vector((0,-40,-30)),(1,.55,.25),330,2.0*boom+.35))
    z=max(0,(land-g)/9)**1.6*7 if g<land else 0; F2=G-G%2; t=g-land
    def pz(P,a,b): return mix(pose('NinjaJump_Idle_Loop',8),pose('NinjaJump_Land',4),io((g-land+4)/4)) if g<land else mix(pose('NinjaJump_Land',4+min(6,t)),a if P is D else b,io((t-7)/9))
    fd=mix(pose('Punch_Enter',20),pose('Idle_Loop',5),.80)
    for s_,ang in(('R',9),('L',-9)): fd=twist(fd,'DEF-thigh.'+s_,(0,1,0),ang)
    if g>=316: D.put(pz(D,fd,None),(.44,.1,z),yaw_to(.32,-1),wind=(-.15,.35,.12)); N.put(pz(N,None,fd),(-.44,.2,z),yaw_to(-.30,-1),wind=(-.15,.35,.12)); D.face(ALL_Angry=.55,MTH_Fun=.6*io((t-10)/6)); N.face(ALL_Angry=.5,MTH_Fun=.6*io((t-10)/6)); sword(1-.0*t,G) if g<350 else sword(max(0,1-(g-350)/5),G)
    else: D.put(pose('Idle_Loop',0),(0,-40,0),0); N.put(pose('Idle_Loop',0),(0,-42,0),0)
    if G>=land: 
        for i in range(0): pass
    k=eo((g-316)/20,2); M=set_cam((lerp(.6,.10,k),lerp(-3.6,-2.7,k)+.10*max(0,t)/31,lerp(.5,.42,k)),(lerp(3.2,.05,k),lerp(30,.6,k)*1.0,lerp(22,1.75,k)),lerp(23,22,k),lerp(-4,0,k),g,.16*math.exp(-q/5)+(.10*math.exp(-t/3) if t>=0 else 0))
    if q<4: X['flash']=((255,244,226),[.95,.7,.42,.2][int(q)])
    return *M,li,X
for i in range(20):
    a=i/20*6.28
    if math.sin(a)>-.55: xpuff((0,.1,.08),329,(math.cos(a)*4.4,math.sin(a)*4.0,.35),rg.uniform(.14,.28),15)
xring((0,.1,.05),329,5.5,13,RG); xring((0,.1,.06),331,3.8,12,RB)
def draw(g):
    M,L,li,X=scene(g); sc.render.filepath=os.path.abspath(f'{OUT}/x{A.get("tag","")}.exr'); bpy.ops.render.render(write_still=True)
    Y=comp.layers(sc.render.filepath); Y['L']=np.stack([cv2.medianBlur(np.clip(Y['L'][...,1],0,4),5)]*3,-1); P=np.array(M.translation)
    c,al,Z,E=comp.cel(Y,P,fog=X['fog'],lit=X['lit'],shd=X['shd'],lights=li,line=3.0*W0/1080,scale=SS)
    who=((Y['id']>=10)&(Y['id']<=31)&(Y['id']!=16)&(Y['id']!=26)); V=P.astype(np.float32)-Y['P']; V/=np.maximum(np.linalg.norm(V,axis=-1,keepdims=True),1e-4); nv=1-np.clip((V*Y['N']).sum(-1),0,1)
    if X['rim']>0: sd=np.array((SC-M.translation).normalized(),np.float32); r=comp.ss(.42,.50,nv)*comp.ss(.05,.15,(Y['N']*sd).sum(-1))*who; c=c+r[...,None]*(Y['alb']*1.2+.16)*np.array(X.get('rimc',(1,.13,.10) if int(g)<EX0 else (1,.50,.18)),np.float32)*X['rim']
    else: sd=np.array((.05,1,.35),np.float32); r=comp.ss(.45,.53,nv)*comp.ss(.0,.1,(Y['N']*sd).sum(-1))*who; c=c+r[...,None]*(Y['alb']*.9+.12)*np.array((1,.62,.30),np.float32)
    im=c*al+sky(M,L)*(1-al); wt=np.where(np.isin(Y['id'],(45,)),.35,np.where(np.isin(Y['id'],(16,26)),.25,1.0)); Gm=np.isin(Y['id'],(26,16,32,45,60,61,62,63,64,65,66,67)).astype(np.float32)*wt; return im.astype(np.float32),Gm*Y['a'],M,L,X,Y
def out(im,g): im=cv2.resize(im,(W0,W0*16//9),interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; v=1-.30*np.clip(((xx/w-.5)**2*1.5+(yy/h-.5)**2*1.3)*1.7-.12,0,1); im=(im*v[...,None]).astype(np.uint8); cv2.imwrite(f'{OUT}/m{g:04d}.jpg',im[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,97])
def done(g):
    im,G,M,L,X,Y=draw(g); s=(W//4,H//4); gl=cv2.resize(im*G[...,None],s,interpolation=cv2.INTER_AREA); b=cv2.GaussianBlur(gl,(0,0),W/220)*.55+cv2.GaussianBlur(gl,(0,0),W/70)*.50; im=im+cv2.resize(b,(W,H))
    im=comp.srgb(im/(1+.12*im)); lu=im.mean(-1,keepdims=True); im=lu+(im-lu)*1.16; im=np.clip(im,0,1); im=im*.45+.55*(im*im*(3-2*im)); im=(im*255).astype(np.uint8)
    if 'speed' in X: im=lines(im,(W/2,H*.42),(255,240,226),g,46,.30,X['speed']*.7)
    if 'streak' in X:                                 # the light of the blade slides over the lens
        col,h=X['streak']; x=W*(1.5-1.9*h); im=cv2.addWeighted(poly(im,[(x,0),(x+W*.10,0),(x-W*.22,H),(x-W*.32,H)],col),.55,im,.45,0) if h<.7 else im
    if 'ink' in X:
        z=seen(M,L,SC+Vector((0,-40,0))); z=z[:2] if z else (W/2,H*.4); x=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(0,0),2*SS); keep=np.isin(Y['id'],range(10,30))|np.isin(Y['id'],(62,64)); bg=lines(np.full_like(im,255),z,(0,0,0),g,90,.16,1,1.7); o=np.where(keep[...,None],np.stack([np.where(x>150,255,0).astype(np.uint8)]*3,-1),bg); o=star(o,z,W*.5,(255,255,255),g,13,.12); im=o if g%2 else np.where(o>127,np.array((255,236,214),np.uint8),np.array((196,16,22),np.uint8))
    if 'flash' in X: c,a=X['flash']; im=cv2.addWeighted(im,1-a,np.full_like(im,c),a,0)
    out(im,g)
if __name__=='__main__':
    n=int(A.get('n',1)); fs=[int(x) for x in A['f'].split(',')] if 'f' in A else range(int(A.get('a',0)),int(A.get('z',END)),n)
    for g in fs:
        if os.path.exists(f'{OUT}/m{g:04d}.jpg'): continue
        t=time.time()
        if T0<=g<267:
            park(); 
            for q in ROB: q['r'].dead=None
            MOOD[0]=1; S.finish(g-T0); im=cv2.imread(f'{OUT}/f{g-T0:04d}.png'); cv2.imwrite(f'{OUT}/m{g:04d}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,97]); os.remove(f'{OUT}/f{g-T0:04d}.png')
        else: done(g)
        print('g',g,round(time.time()-t,1),flush=True)
    try: os.remove(os.path.abspath(f'{OUT}/x{A.get("tag","")}.exr'))
    except OSError: pass
