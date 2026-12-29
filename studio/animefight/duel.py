"""What the short fights share: two recolourable fighters, simple shapes, skies, the cel pass and the frame loop."""
import math,random,sys,os,time,numpy as np,cv2,bpy
from mathutils import Matrix,Vector,Quaternion
import movie as MV
from movie import *
import shot as S
for o in list(bpy.data.objects):
    if o.type=='MESH': o.hide_render=True
CITY=[o for o in bpy.data.objects if o.name.startswith(('city','far'))]
MV.xp.clear(); MV.xr.clear()
def fromrest(P,bone): return P.W[bone]@(P.A0@P.rest[bone]).inverted()
def glow(n,c,i=64): return look.mat(n,c,glow=True,idx=i)
def paint(n,c,i=58): return look.mat(n,c,idx=i)
def fill(o,V,F,mi): me=o.data; me.clear_geometry(); me.from_pydata([tuple(v) for v in V],[],F); me.polygons.foreach_set('material_index',mi); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update(); o.hide_render=not F
def blank(n,mats): o=mesh(n,[(0,0,0)]*3,[(0,1,2)],mats); o.hide_render=True; return o
class Bag:
    """many shapes, one mesh"""
    def __init__(s): s.V=[];s.F=[];s.m=[]
    def add(s,vf,k=0,at=(0,0,0),sc=(1,1,1),rot=None):
        v,f=vf; q=len(s.V); R=rot or Matrix(); s.V+=[Vector(at)+R@Vector((x[0]*sc[0],x[1]*sc[1],x[2]*sc[2])) for x in v]; s.F+=[tuple(a+q for a in t) for t in f]; s.m+=[k]*len(f); return s
    def tube(s,p,r,k=0,n=10): return s.add(lathe([Vector(x) for x in p],r,n),k)
    def ball(s,c,r,k=0,sc=(1,1,1),sub=2): return s.add(ball(r,0,sub),k,c,sc)
    def ring(s,c,R,r,k=0,rot=None): return s.add(torus(R,r,28,8),k,c,(1,1,1),rot)
    def box(s,c,d,k=0,rot=None):
        x,y,z=(q/2 for q in d); V=[(a,b,c_) for c_ in(-z,z) for b in(-y,y) for a in(-x,x)]; F=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]; return s.add((V,F),k,c,(1,1,1),rot)
    def make(s,n,mats,smooth=False): o=mesh(n,s.V,s.F,mats,smooth,s.m); o.hide_render=True; return o
    def into(s,o): fill(o,s.V,s.F,s.m)
class Fighter(Hero):
    """a VRoid body in our own colours; extras(f, bag_of(bone)) adds beards, glasses, ruffs..."""
    def __init__(s,who,idx,body,hair,cloth,iris,trousers=None,brow=None,coat=.38,sleeves=True,shirt=None,tie=None,hairless=False):
        arm,ms=imp(f'glb/{body}.glb'); super().__init__(arm); s.A0=arm.matrix_world.copy(); s.meshes=ms; s.who=who
        s.head=link(bpy.data.objects.new(who+'_head',None)); s.toe=(s.A0@s.rest['J_Bip_L_ToeBase']).translation.z; s.ank=(s.A0@s.rest['J_Bip_L_Foot']).translation.z
        dk=lambda c,k=.25: tuple(x*k for x in c)
        for o in ms:
            for i,m in enumerate(o.data.materials):
                n=m.name; kw=dict(img=img_of(m),cut=True,idx=idx)
                if 'Tops' in n: kw.update(lum=(.0,.95,dk(cloth,.4),cloth),idx=idx+1)
                elif 'Accessory' in n: kw.update(lum=(.1,.6,dk(cloth,.4),cloth),idx=idx+4)
                elif 'HAIR' in n: kw.update(lum=(.0,.35,dk(hair),hair) if body=='male' else (.2,.9,dk(hair,.35),hair),idx=idx+2)
                elif 'Bottoms' in n: kw.update(lum=(0,.35,dk(trousers or cloth),trousers or cloth),idx=idx+3)
                elif 'Shoes' in n: kw.update(lum=(0,.5,(.006,.005,.006),(.08,.05,.04)),idx=idx+4)
                elif 'Face_00_SKIN' in n: kw.update(facehead=s.head,idx=idx+5)
                elif 'SKIN' in n: kw.update(idx=idx+5)
                elif 'EyeIris' in n: kw.update(lum=(.05,.6,dk(iris,.15),iris),glow=True,idx=idx+6)
                elif 'EyeExtra' in n: kw.update(glow=True,cut='blend',idx=idx+6)
                elif 'FaceBrow' in n: kw.update(lum=(0,.4,dk(brow or hair,.5),brow or hair),glow=True,cut='blend',idx=idx+6)
                else: kw.update(glow=True,cut='blend' if 'EyeWhite' not in n else True,idx=idx+6)
                o.data.materials[i]=look.mat(f'{who}_{n}',**kw)
            if o.data.shape_keys: s.keys=o.data.shape_keys.key_blocks; face=o
        A=s.A0; fv=[(A@v.co) for v in face.data.vertices]; s.ez=((A@s.rest['J_Adj_L_FaceEye'].translation+A@s.rest['J_Adj_R_FaceEye'].translation)/2).z
        s.hb=(A@s.rest['J_Bip_C_Head']).translation
        bv=[A@v.co for o in ms if o.name.startswith('Body') for v in o.data.vertices]
        s.front=lambda z,x=0,w=.012: max((v.y for v in fv if abs(v.x-x)<w and abs(v.z-z)<.012),default=.08)
        s.chest=lambda z,x=0,w=.028: max((v.y for v in bv if abs(v.x-x)<w and abs(v.z-z)<.024),default=.09)
        s.rig=[]
        def part(name,bone,bag,mats,smooth=True): o=bag.make(who+name,mats,smooth); s.rig.append((o,bone)); return o
        hz=s.hb.z
        if shirt:
            b=Bag()
            for rows,k,off in (([(.085,-.045,.045),(.13,-.050,.050),(.19,-.034,.034),(.25,-.008,.008)],0,.012),([(.22,-.015,.015),(.29,-.065,.065),(.38,-.072,.072),(.47,-.070,.070),(.50,-.03,.03)],1,.016)):
                q=len(b.V)
                for dz,a,c in rows: b.V+=[Vector((a+(c-a)*j/6,s.chest(hz-dz,a+(c-a)*j/6)+off,hz-dz)) for j in range(7)]
                for i in range(len(rows)-1):
                    for j in range(6): t=q+i*7+j; b.F.append((t,t+1,t+8,t+7)); b.m.append(k)
            part('shirt','J_Bip_C_Chest',b,[paint(who+'sh',shirt,idx+8),paint(who+'ve',dk(cloth,1.5),idx+9)])
        if tie:
            kz=hz-.10; ky=s.chest(kz)+.03; kind,col=tie
            b=Bag()
            if kind=='bow':
                for g_ in(-1,1): b.tube([(g_*.004,ky,kz),(g_*.022,ky+.004,kz),(g_*.05,ky-.004,kz)],[.008,.02,.022])
            else: b.tube([(0,ky,kz+.012),(0,ky+.004,kz-.004),(0,s.chest(kz-.05)+.03,kz-.05),(0,s.chest(kz-.14)+.026,kz-.15)],[.01,.016,.018,.002])
            part('tie','J_Bip_C_UpperChest',b,[paint(who+'tie',col,idx+4)])
        s.part=part; s.paint=lambda n,c,off=7: paint(who+n,c,idx+off)
        s.coatlen=coat; s.tail=blank(who+'_tail',[paint(who+'coat',cloth,idx+1)]); s.sl=blank(who+'_sl',[paint(who+'slv',cloth,idx+1)]) if sleeves else None
    def face(s,**k):
        for b in s.keys: b.value=0
        for n,v in k.items(): s.keys[1+FACE.index(n)].value=v
    def parts(s): return s.meshes+[o for o,_ in s.rig]+[s.tail]+([s.sl] if s.sl else [])
    def put(s,p,loc,yaw,wind=(0,0,0),flat=False):
        s.set(p,Vector(loc),yaw)
        if not flat:
            low=min(min(s.W[f'J_Bip_{q}_ToeBase'].translation.z-s.toe,s.W[f'J_Bip_{q}_Foot'].translation.z-s.ank) for q in 'LR')-loc[2]; s.set(p,Vector(loc)-Vector((0,0,low)),yaw)
        for o in s.meshes: o.hide_render=False
        w=Vector(wind); s.head.location=s.W['J_Bip_C_Head']@Vector((0,.05,0))
        for o,b in s.rig: o.matrix_world=fromrest(s,b); o.hide_render=False
        if s.coatlen:
            HP=fromrest(s,'J_Bip_C_Hips'); hz=(s.A0@s.rest['J_Bip_C_Hips']).translation; b=Bag(); NR,NC=8,24
            for i in range(NR):
                u=i/(NR-1)
                for j in range(NC):
                    a=math.radians(38+j*(284/(NC-1))); fl=1+.62*u; q=hz+Vector((math.sin(a)*.150*fl,math.cos(a)*.128*fl-.012,.045-s.coatlen*u)); P=HP@q; P+=w*(u**1.5)*.5; P.z=max(P.z,.03); b.V.append(P)
            b.F=[(i*NC+j,i*NC+j+1,(i+1)*NC+j+1,(i+1)*NC+j) for i in range(NR-1) for j in range(NC-1)]; b.m=[0]*len(b.F); b.into(s.tail)
        if s.sl:
            b=Bag()
            for q in 'LR':
                x,y,z=(s.W[f'J_Bip_{q}_{n}'].translation for n in('UpperArm','LowerArm','Hand')); b.tube([x.lerp(y,-.06),x.lerp(y,.3),x.lerp(y,.7),y,y.lerp(z,.45),y.lerp(z,.88),y.lerp(z,.9)],[.055,.052,.046,.043,.038,.035,.02])
            b.into(s.sl)
    def eyes(s): return (s.W['J_Adj_L_FaceEye'].translation+s.W['J_Adj_R_FaceEye'].translation)/2
    def hand(s,q='R'): return s.W[f'J_Bip_{q}_Hand'].translation.copy()
    def at(s,bone): return s.W[bone].translation.copy()
def beard(f,col,long=.09,wide=1.0):
    ez=f.ez; b=Bag(); R=random.Random(3); mz=ez-.066
    for i in range(70):
        u=R.uniform(-1,1); v=R.random(); x=u*.052*wide*(1-.45*v); z=mz-.022-v*long+abs(u)**2*.03*(1-v); y=f.front(max(z,ez-.11),x*.9,.02)-.012+.012*(1-abs(u))
        b.ball((x,y,z),R.uniform(.013,.022)*(1-.3*v))
    for g_ in(-1,1): my=f.front(mz)+.006; b.tube([(g_*.002,my,mz),(g_*.022,my,mz-.004),(g_*.045,my-.02,mz-.02)],[.007,.009,.002])
    f.part('beard','J_Bip_C_Head',b,[f.paint('bd',col,2)])
def glasses(f,col=(.05,.04,.03),R=.022):
    ez=f.ez; y=f.front(ez,.03)+.022; b=Bag(); M=Matrix.Rotation(math.pi/2,4,'X')
    for g_ in(-1,1): b.ring((g_*.031,y,ez),R,.0028,0,M); b.tube([(g_*(.031+R),y,ez),(g_*.075,y-.05,ez+.004),(g_*.085,y-.11,ez)],[.0025]*3)
    b.tube([(-.009,y,ez+.006),(.009,y,ez+.006)],[.0025]*2); f.part('glass','J_Bip_C_Head',b,[f.paint('gl',col,7)])
# ---- effects
VB=look.back(glow('dz_b',(.30,.40,1.0),62)); VH=glow('dz_h',(.90,.94,1.0),63)
def ribbons(o,P,w,mi=None):
    V=[];F=[];M_=[]
    for k,p in enumerate(P):
        ww=w[k] if isinstance(w,list) else w
        for i in range(len(p)):
            t=Vector(p[min(i+1,len(p)-1)])-Vector(p[max(i-1,0)]); t=t.normalized() if t.length>1e-6 else Vector((1,0,0)); n=t.cross(Vector((0,.35,1))); n=n.normalized() if n.length>1e-6 else Vector((1,0,0)); q=len(V); V+=[Vector(p[i])-n*ww,Vector(p[i])+n*ww]
            if i: F.append((q-2,q-1,q+1,q)); M_.append(mi[k] if mi else 0)
    fill(o,V,F,M_)
def jag(a,b,R,n,amp):
    a,b=Vector(a),Vector(b); return [a]+[a.lerp(b,k/n)+Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))*amp*math.sin(math.pi*k/n)**.6 for k in range(1,n)]+[b]
def burst(o,c,r,n,seed,w=.012):
    """short jagged sparks out of a point; o has materials [VB,VH]"""
    R=random.Random(seed); b=Bag()
    for i in range(n):
        p=jag(c,Vector(c)+Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,.8))).normalized()*r*R.uniform(.5,1.1),R,7,r*.09)
        for k,ww in((0,w),(1,w*.45)): b.add(lathe(p,[ww*(1-.6*j/7) for j in range(8)],5),k)
    b.into(o)
class Boom:
    """puffs and rings that start on a frame"""
    def __init__(s,at,f0,size=1.0,n=16,ringmat=None,ground=None):
        for i in range(n):
            d=Vector((rg.gauss(0,1),rg.gauss(0,1),abs(rg.gauss(0,.8)))).normalized(); xpuff(Vector(at)+d*size*.4,f0+rg.randrange(3),d*size*3.6,rg.uniform(.10,.24)*size,rg.uniform(16,34))
        for i in range(14): a=i/14*6.28; xpuff((at[0],at[1],(ground or 0)+.08),f0,(math.cos(a)*4.4*size,math.sin(a)*4.4*size,.35),rg.uniform(.11,.22)*size,20)
        if ringmat: xring(at,f0,2.2*size,10,ringmat,(0,1,.1),.7); xring((at[0],at[1],(ground or 0)+.06),f0,4.2*size,14,ringmat,(0,0,1),.6)
def skies(top,hor,cl1,cl2,top2=None,hor2=None,c3=None,c4=None,stars=1.0,seed=3):
    h,w=1100,2600; el=np.linspace(math.pi/2,-.2,h)[:,None]; r=np.random.default_rng(seed)
    n=np.zeros((h,w),np.float32)
    for k,(a,b) in enumerate(((5,4),(11,9),(23,19),(47,40),(96,80))): n+=cv2.resize(r.random((b,a)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)*.55**k
    n=(n-n.min())/(n.max()-n.min()); g=np.clip(1-el/.9,0,1)[...,None]; st=np.zeros((h,w),np.float32)
    for _ in range(int(1400*stars)): cv2.circle(st,(int(r.integers(w)),int(r.integers(int(h*.75)))),int(r.integers(1,3)),float(r.uniform(.25,.9)),-1)
    out_=[]
    for T,Hn,a_,b_ in((top,hor,cl1,cl2),(top2 or top,hor2 or hor,c3 or cl1,c4 or cl2)):
        c=np.array(T)*(1-g)+np.array(Hn)*g; c=c*np.ones((h,w,1))
        for t,col in((.52,a_),(.66,b_)): m=(comp.ss(t,t+.012,n)*.85)[...,None]; c=c*(1-m)+np.array(col)*m
        out_.append((c+st[...,None]*(1-g)).astype(np.float32))
    S.SKY0,S.SKY=out_
def draw(g,scene):
    for o in bpy.data.objects:
        if o.type=='MESH': o.hide_render=True
    M,L,li,X=scene(g); c=M.translation
    for o,*_ in MV.xp:
        if not o.hide_render and (o.matrix_world.translation-c).length<o.matrix_world.to_scale().x*1.5+1.2: o.hide_render=True
    sc.render.filepath=os.path.abspath(f'{OUT}/x{A.get("tag","")}.exr'); bpy.ops.render.render(write_still=True)
    Y=comp.layers(sc.render.filepath); Y['L']=np.stack([cv2.medianBlur(np.clip(Y['L'][...,1],0,4),5)]*3,-1); P=np.array(M.translation); I=Y['id']
    for ids,col,k in X.get('tint',()): m=np.isin(I,ids)[...,None]; Y['alb']=np.where(m,Y['alb']*(1-k)+np.array(col,np.float32)*k*Y['a'][...,None],Y['alb'])
    col,al,Z,Ed=comp.cel(Y,P,fog=X['fog'],lit=X['lit'],shd=X['shd'],lights=li,line=3.0*W0/1080,scale=SS)
    who=((I>=10)&(I<=31)&(I!=16)&(I!=26)); V=P.astype(np.float32)-Y['P']; V/=np.maximum(np.linalg.norm(V,axis=-1,keepdims=True),1e-4); nv=1-np.clip((V*Y['N']).sum(-1),0,1)
    sd=np.array((.45,1,.4),np.float32); sd/=np.linalg.norm(sd); r=comp.ss(.44,.52,nv)*comp.ss(.0,.1,(Y['N']*sd).sum(-1))*who; col=col+r[...,None]*(Y['alb']*.9+.10)*np.array(X.get('rimc',(1,.6,.3)),np.float32)
    im=col*al+S.sky(M,L)*(1-al); Gm=np.isin(I,(16,26,62,63,64,65,66,67)).astype(np.float32)*np.where(np.isin(I,(16,26)),.25,1.0)*Y['a']
    s=(W//4,H//4); k=1+.9*X.get('bloom',0); gl=cv2.resize(im*Gm[...,None],s,interpolation=cv2.INTER_AREA)
    b=cv2.GaussianBlur(gl,(0,0),W/220)*.55*k+cv2.GaussianBlur(gl,(0,0),W/70)*.50*k+cv2.GaussianBlur(gl,(0,0),W/26)*.35*X.get('bloom',0); im=im+cv2.resize(b,(W,H))
    im=comp.srgb(im/(1+.12*im)); lu=im.mean(-1,keepdims=True); im=lu+(im-lu)*1.16; im=np.clip(im,0,1); im=im*.45+.55*(im*im*(3-2*im)); im=(im*255).astype(np.uint8)
    if X.get('speed'): im=lines(im,(W/2,H*.42),X.get('speedc',(236,240,255)),g,46,.30,X['speed']*.8)
    if 'ink' in X:                                    # the hit, as a drawing: (point, which frame of it, two colours)
        p,kk,c1,c2=X['ink']; z=seen(M,L,p); z=z[:2] if z else (W/2,H*.4); x=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),(0,0),2*SS); keep=np.isin(I,range(10,30)); bg=lines(np.full_like(im,255),z,(0,0,0),g,80,.17,1,1.6); o=np.where(keep[...,None],np.stack([np.where(x>120,255,0).astype(np.uint8)]*3,-1),bg); o=star(o,z,W*.36,(255,255,255),g,12,.13)
        im=np.where(o>127,np.array(c1,np.uint8),np.array(c2,np.uint8)) if kk else o
    if 'star' in X:
        p,u,c1=X['star']; z=seen(M,L,p)
        if z: im=star(im,z,W*max(.08,.36-.2*u),c1,int(g),12,.08); im=star(im,z,W*max(.05,.22-.12*u),(255,255,246),int(g)+1,10,.11)
    if 'flash' in X: c_,a=X['flash']; im=cv2.addWeighted(im,1-a,np.full_like(im,c_),a,0)
    MV.out(im,g)
def main(scene,END):
    n=int(A.get('n',1)); fs=[int(x) for x in A['f'].split(',')] if 'f' in A else range(int(A.get('a',0)),END,n)
    for g in fs:
        if os.path.exists(f'{OUT}/m{g:04d}.jpg'): continue
        t=time.time(); draw(g,scene); print('g',g,round(time.time()-t,1),flush=True)
