import bpy,math,numpy as np,bmesh
from mathutils import Matrix,Vector,Quaternion
from rig import *; import look
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(name,V,F,mats,smooth=True,fm=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],F)
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if fm is not None: me.polygons.foreach_set('material_index',fm)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update(); return link(bpy.data.objects.new(name,me))
def lathe(path,rad,n=20):
    """tube round a path of points"""
    V=[];F=[]; P=[Vector(p) for p in path]
    x=None
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); 
        x=(x-t*x.dot(t)).normalized() if x is not None else t.orthogonal().normalized(); y=t.cross(x)
        for k in range(n):
            a=2*math.pi*k/n; V.append(p+(x*math.cos(a)+y*math.sin(a))*rad[i])
    m=len(P)
    for i in range(m-1):
        for k in range(n): a=i*n+k;b=i*n+(k+1)%n; F.append((a,b,b+n,a+n))
    F.append(tuple(range(n))[::-1]); F.append(tuple((m-1)*n+k for k in range(n))); return V,F
def imp(path):
    b=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new=[o for o in bpy.data.objects if o not in b]
    arm=[o for o in new if o.type=='ARMATURE'][0]
    for o in new:
        if o.type=='MESH' and 'Icosphere' in o.name: bpy.data.objects.remove(o)
    return arm,[o for o in bpy.data.objects if o not in b and o.type=='MESH']
def img_of(m):
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.outputs[0].links and 'Normal' not in n.outputs[0].links[0].to_socket.name: return n.image
class Person(Hero):
    def __init__(s,who):
        arm,ms=imp('glb/male.glb'); super().__init__(arm); s.who=who; s.meshes=ms; red=who=='red'
        s.toe=(arm.matrix_world@s.rest['J_Bip_L_ToeBase']).translation.z; s.ank=(arm.matrix_world@s.rest['J_Bip_L_Foot']).translation.z; s.head=link(bpy.data.objects.new(who+'_head',None)); idx=10 if red else 20
        if red:
            a2,m2=imp('glb/fumi.glb'); hair=[o for o in m2 if o.name.startswith('Hair')][0]
            hb=a2.matrix_world@a2.data.bones['J_Bip_C_Head'].matrix_local; mb=arm.matrix_world@arm.data.bones['J_Bip_C_Head'].matrix_local
            hair.data=hair.data.copy(); X=mb@hb.inverted()@hair.matrix_world; hair.data.transform(arm.matrix_world.inverted()@X); hair.modifiers.clear(); hair.parent=arm; hair.matrix_parent_inverse=Matrix(); hair.matrix_basis=Matrix(); hair.vertex_groups.clear()
            g=hair.vertex_groups.new(name='J_Bip_C_Head'); g.add(range(len(hair.data.vertices)),1,'REPLACE'); hair.modifiers.new('a','ARMATURE').object=arm
            for o in m2:
                if o is not hair: bpy.data.objects.remove(o)
            bpy.data.objects.remove(a2)
            old=[o for o in ms if o.name.startswith('Hair')][0]; ms.remove(old); bpy.data.objects.remove(old); ms.append(hair)
        for o in ms:
            for i,m in enumerate(o.data.materials):
                n=m.name; im=img_of(m); kw=dict(img=im,cut=True,idx=idx)
                if 'Tops' in n: kw.update(mul=(.92,.085,.075) if red else (.075,.30,.95),idx=idx+1)
                elif 'HAIR' in n: kw.update(lum=(.25,.95,(.10,.035,.018),(.36,.14,.06)) if red else (.0,.30,(.012,.013,.03),(.10,.12,.24)),idx=idx+2)
                elif 'Bottoms' in n: kw.update(lum=(0,.35,(.018,.026,.06),(.10,.14,.27)),idx=idx+3)
                elif 'Shoes' in n: kw.update(lum=(0,.5,(.35,.02,.02),(.9,.12,.1)) if red else (0,.5,(.02,.08,.35),(.1,.35,.95)),idx=idx+4)
                elif 'Face_00_SKIN' in n: kw.update(facehead=s.head,idx=idx+5)
                elif 'SKIN' in n: kw.update(idx=idx+5)
                elif 'EyeIris' in n: kw.update(lum=(.05,.6,(.22,.02,.01),(1,.28,.05)) if red else (.05,.6,(.01,.06,.3),(.15,.75,1)),glow=True,idx=idx+6)
                elif 'EyeExtra' in n: kw.update(glow=True,cut='blend',idx=idx+6)
                else: kw.update(glow=True,cut='blend' if 'EyeWhite' not in n else True,idx=idx+6)
                o.data.materials[i]=look.mat(f'{who}_{n}',**kw)
            if o.data.shape_keys:
                s.keys=o.data.shape_keys.key_blocks
        hm=[o for o in ms if o.name.startswith('Hair')][0]; hb=arm.matrix_world@s.rest['J_Bip_C_Head']; H0=hb.translation; X=hm.matrix_world; Xi=X.inverted(); hm.data=hm.data.copy()   # what is under the hat is pressed flat
        for v in hm.data.vertices:
            q=X@v.co-H0
            if q.z>.105: u=min(1,(q.z-.105)/.05); k=1-.30*u; q.x*=k; q.y=(q.y-.01)*k+.01; q.z=.105+(q.z-.105)*(1-.35*u); v.co=Xi@(q+H0)
        fur=look.mat(who+'fur',(.93,.93,.95),idx=idx+7); cl=look.mat(who+'hat',(.80,.035,.03) if red else (.035,.20,.85),idx=idx+8); band=look.mat(who+'band',(.42,.86,1),idx=idx+9)
        s.hat=mesh(who+'_hat',*lathe([(0,0,i*.05) for i in range(12)],[.1]*12,24),cl); s.pom=mesh(who+'_pom',*ball(.052,.008),fur); s.fur=[]
        V,F=torus(.146,.036 if red else .028,40,12,.006 if red else 0); s.fur=mesh(who+'_fur',V,F,fur if red else band); s.tip=None; s.vel=Vector()
    def face(s,**k):
        for b in s.keys: b.value=0
        for n,v in k.items(): s.keys[1+FACE.index(n)].value=v
    def dress(s,wind=(0,0,0)):
        """the hat sits on the head bone; its tip lags behind"""
        M=s.W['J_Bip_C_Head']; R=M.to_3x3(); R.normalize(); s.head.location=M@Vector((0,.05,0)); 
        up=(R@Vector((0,1,0))).normalized(); B=Matrix.Translation(M.translation)@R.to_4x4(); red=s.who=='red'
        fw=s.fwd; tilt=.10
        C=B@Matrix.Translation((0,.165,0)); ax=C.to_3x3()
        back=-(fw-up*fw.dot(up)).normalized(); side=up.cross(back)
        up2=(up+back*.22).normalized(); base=M.translation+up*.118+back*.022
        L=.36 if red else .37; n=12; w=Vector(wind); P=[];r=[]
        d=up2.copy(); p=base.copy(); fall=(side*.55+back*.75-Vector((0,0,.35))) if red else (back*.25+side*.1)
        for i in range(n):
            u=i/(n-1); P.append(p.copy()); r.append((.150*(1-u**(1.25 if red else .95)))+.012); g=(fall*(1.15 if red else .35)+w)*u*(.42 if red else .25)
            d=(d+g).normalized(); p=p+d*L/(n-1)
        V,F=lathe(P,r,24); me=s.hat.data; me.vertices.foreach_set('co',np.array(V,np.float32).ravel()); me.update(); s.pom.location=P[-1]+d*.03
        z=up2; x=z.orthogonal(); Q=Matrix((x.normalized(),z.cross(x).normalized(),z)).transposed().to_4x4(); s.fur.matrix_world=Matrix.Translation(base+up2*.006)@Q
        if not red: s.pom.scale=(.72,)*3
    def put(s,p,loc,yaw,wind=(0,0,0),sway=None):
        s.set(p,Vector(loc),yaw,sway); low=min(min(s.W[f'J_Bip_{q}_ToeBase'].translation.z-s.toe,s.W[f'J_Bip_{q}_Foot'].translation.z-s.ank) for q in 'LR')-loc[2]
        s.set(p,Vector(loc)-Vector((0,0,low)),yaw,sway); s.fwd=(s.W['J_Bip_C_Head'].to_3x3()@s.rest['J_Bip_C_Head'].to_3x3().inverted()@s.base.to_3x3().inverted()@Vector((0,1,0))).normalized(); s.dress(wind)
def ball(r,amp=0,sub=3,seed=1):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=r); rg=np.random.default_rng(seed); D=[Vector(rg.normal(size=3)).normalized() for _ in range(26)]
    for v in bm.verts:
        n=v.co.normalized(); v.co+=n*amp*max(max(0,n.dot(d))**24 for d in D)*2.2
    V=[v.co.copy() for v in bm.verts]; F=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return V,F
def torus(R,r,n,m,amp=0):
    V=[];F=[]
    for i in range(n):
        a=2*math.pi*i/n; q=r*(1+(.16*math.sin(a*11)+.1*math.sin(a*17+1)) if amp else 1)
        for j in range(m): b=2*math.pi*j/m; V.append((math.cos(a)*(R+q*math.cos(b)),math.sin(a)*(R+q*math.cos(b)),q*1.15*math.sin(b)))
    for i in range(n):
        for j in range(m): F.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m))
    return V,F
FACE='ALL_Fun ALL_Sorrow ALL_Angry ALL_Joy ALL_Surprised BRW_Fun BRW_Sorrow BRW_Angry BRW_Joy BRW_Surprised EYE_Close EYE_Close_R EYE_Close_L EYE_Joy EYE_Joy_R EYE_Joy_L EYE_Angry EYE_Sorrow EYE_Surprised MTH_Natural MTH_Close MTH_Up MTH_Down MTH_A MTH_I MTH_U MTH_E MTH_O MTH_Angry MTH_Fun MTH_Joy MTH_Sorrow MTH_Surprised'.split()
RM={}
def robot_mats():
    if not RM:
        RM['dark']=look.mat('r_dark',(.030,.034,.055),idx=30); RM['mid']=look.mat('r_mid',(.095,.105,.15),idx=31); RM['red']=look.mat('r_red',(1.0,.045,.03),glow=True,idx=32)
    return RM
MS={}
class Robot:
    """rigid parts on the canonical skeleton"""
    def __init__(s,k=1.12):
        m=robot_mats(); s.k=k; s.parts=[]; s.dead=None
        def part(key,bone,make,mt,off=(0,0,0),scale=(1,1,1)):
            if key not in MS: o=mesh('R_'+key,*make(),m[mt]); MS[key]=o.data; bpy.data.objects.remove(o)
            o=link(bpy.data.objects.new(key,MS[key])); s.parts.append((o,BN.index(bone),Matrix.Translation(off)@Matrix.Diagonal((*scale,1)))); return o
        def limb(L,a,b,n=14): return lambda: lathe([(0,L*u,0) for u in(-.03,0,.1,.3,.5,.75,.95,1.02)],[a*.55,a*.9,a,a*1.05,(a+b)/2,b,b*.9,b*.5],n)
        for sd in 'LR':
            for key,b,a1,b1,mt in(('ua','upper_arm',.058,.045,'dark'),('fa','forearm',.062,.040,'mid'),('th','thigh',.092,.062,'dark'),('sh','shin',.074,.042,'mid')):
                L=LEN[BN.index(f'DEF-{b}.{sd}')]; part(key,f'DEF-{b}.{sd}',limb(L,a1*(1.0 if b!='thigh' else .92),b1*.82),mt)
            part('hand',f'DEF-hand.{sd}',lambda: ball(.055,0,2),'dark',(0,.05,0),(1,1.2,.7)); [part(f'claw{q}',f'DEF-hand.{sd}',(lambda q=q: lathe([(q*.030,.06,0),(q*.042,.13,.012),(q*.040,.20,-.012),(q*.030,.25,-.045)],[.018,.017,.012,.002],6)),'mid') for q in(-1,0,1)]; part('foot',f'DEF-foot.{sd}',lambda: ball(.07,0,2),'dark',(0,.09,0),(.85,1.75,.75))
            part('jnt',f'DEF-forearm.{sd}',lambda: ball(.05,0,2),'red',(0,0,0),(1.0,.5,1.0)); part('jnt',f'DEF-shin.{sd}',lambda: ball(.05,0,2),'red',(0,0,0),(1.3,.5,1.3)); part('shl',f'DEF-upper_arm.{sd}',lambda: ball(.095,0,2),'mid',(0,.02,0))
        part('hip','DEF-hips',lambda: ball(.135,0,3),'dark',(0,.04,0),(1.1,.9,.8)); part('bel','DEF-spine.002',lambda: ball(.092,0,3),'mid',(0,.0,0),(1.0,1.6,.8)); part('chs','DEF-spine.003',lambda: ball(.185,0,3),'dark',(0,.075,0),(1.18,.98,.80))
        part('core','DEF-spine.003',lambda: ball(.05,0,2),'red',(0,.07,.135))
        part('nck','DEF-neck',lambda: ball(.05,0,2),'mid',(0,.05,0),(1,1.6,1)); part('hd','DEF-head',lambda: ball(.118,0,3),'dark',(0,.135,-.02),(.92,1.35,1.35)); part('eye','DEF-head',lambda: ball(.052,0,3),'red',(0,.13,.112),(1,1,.75)); part('ring','DEF-head',lambda: torus(.062,.012,24,8),'mid',(0,.13,.118))
    def put(s,p,loc,yaw):
        O=Matrix.Translation(loc)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(s.k,4); s.W=[O@w for w in fk(p)]
        for o,b,L in s.parts: o.matrix_world=s.W[b]@L
    def blow(s,at,push,seed,power=6.0):
        r=np.random.default_rng(seed); s.dead=[]
        for o,b,L in s.parts:
            M=o.matrix_world.copy(); d=(M.translation-Vector(at)); d=d.normalized() if d.length>.01 else Vector((0,0,1)); v=Vector(push)*r.uniform(.5,1.25)+d*power*r.uniform(.35,1)+Vector(r.normal(size=3)*power*.18)+Vector((0,0,power*.32)); s.dead.append((o,M,v,Vector(r.normal(size=3)).normalized(),r.uniform(6,22)))
    def fly(s,t):
        for o,M,v,ax,w in s.dead:
            p=M.translation+v*t*(1-.12*min(t,1.5))+Vector((0,0,-4.9*t*t)); p.z=max(p.z,.06); o.matrix_world=Matrix.Translation(p)@Matrix.Rotation(w*t,4,ax)@Matrix.LocRotScale(None,M.to_quaternion(),M.to_scale())

def cauli(seed,n=9):
    """a clump of balls: a drawn puff"""
    r=np.random.default_rng(seed); V=[];F=[]
    for i in range(n):
        d=r.normal(size=3); d/=np.linalg.norm(d); d*=.62*(r.random()**.5) if i else 0; q=r.uniform(.42,.66) if i else .74; v,f=ball(q,0,2); k=len(V); V+=[x+Vector(d) for x in v]; F+=[tuple(a+k for a in t) for t in f]
    return V,F
