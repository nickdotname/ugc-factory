"""Tesla ('t') and Edison ('d'): our own drawings, invented anime faces on the CC0 VRoid bodies."""
import math,numpy as np,bpy
from mathutils import Matrix,Vector
from people import *
def fromrest(P,bone): return P.W[bone]@(P.A0@P.rest[bone]).inverted()
class Inventor(Hero):
    def __init__(s,who):
        t=who=='t'
        arm,ms=imp('glb/male.glb' if t else 'glb/fumi.glb'); super().__init__(arm); s.who=who; s.A0=arm.matrix_world.copy(); s.meshes=ms; idx=10 if t else 20; s.idx=idx
        s.head=link(bpy.data.objects.new(who+'_head',None)); s.toe=(s.A0@s.rest['J_Bip_L_ToeBase']).translation.z; s.ank=(s.A0@s.rest['J_Bip_L_Foot']).translation.z
        cloth=((.010,.010,.018),(.050,.048,.078)) if t else ((.055,.038,.028),(.21,.155,.115))
        for o in ms:
            for i,m in enumerate(o.data.materials):
                n=m.name; kw=dict(img=img_of(m),cut=True,idx=idx)
                if 'Tops' in n: kw.update(lum=(.0,.95,*cloth),idx=idx+1)
                elif 'Accessory' in n: kw.update(lum=(.1,.6,*cloth),idx=idx+4)
                elif 'HAIR' in n: kw.update(lum=(.0,.35,(.008,.008,.014),(.060,.062,.110)) if t else (.2,.9,(.17,.17,.19),(.52,.52,.56)),idx=idx+2)
                elif 'Bottoms' in n: kw.update(lum=(0,.35,*cloth),idx=idx+3)
                elif 'Shoes' in n: kw.update(lum=(0,.5,(.006,.005,.006),(.06,.045,.04)),idx=idx+4)
                elif 'Face_00_SKIN' in n: kw.update(facehead=s.head,idx=idx+5)
                elif 'SKIN' in n: kw.update(idx=idx+5)
                elif 'EyeIris' in n: kw.update(lum=(.05,.6,(.02,.03,.16),(.22,.45,1.0)) if t else (.05,.6,(.10,.04,.0),(.80,.45,.09)),glow=True,idx=idx+6)
                elif 'EyeExtra' in n: kw.update(glow=True,cut='blend',idx=idx+6)
                elif 'FaceBrow' in n: kw.update(lum=(0,.4,(.006,.006,.01),(.03,.03,.05)) if t else (0,.4,(.16,.16,.18),(.34,.34,.37)),glow=True,cut='blend',idx=idx+6)
                else: kw.update(glow=True,cut='blend' if 'EyeWhite' not in n else True,idx=idx+6)
                o.data.materials[i]=look.mat(f'{who}_{n}',**kw)
            if o.data.shape_keys: s.keys=o.data.shape_keys.key_blocks; face=o
        A=s.A0; fv=[(A@v.co) for v in face.data.vertices]; s.eye0=(A@s.rest['J_Adj_L_FaceEye'].translation+A@s.rest['J_Adj_R_FaceEye'].translation)/2; ez=s.eye0.z
        front=lambda z,x=0,w=.012: max((v.y for v in fv if abs(v.x-x)<w and abs(v.z-z)<.012),default=.08)
        hb=(A@s.rest['J_Bip_C_Head']).translation; s.hb=hb; s.rig=[]; s.ez=ez
        def attach(o,b): s.rig.append((o,b)); return o
        def tubes(name,paths,rads,mat,n=8):
            V=[];F=[]
            for p,r in zip(paths,rads):
                v,f=lathe([Vector(x) for x in p],r,n); q=len(V); V+=v; F+=[tuple(a+q for a in u) for u in f]
            return mesh(name,V,F,mat)
        hairm=look.mat(who+'_hx',(.014,.014,.028) if t else (.34,.34,.37),idx=idx+2)
        mz=ez-(.060 if t else .066); my=front(mz)+.004
        if t:                                          # a thin moustache
            attach(tubes('t_tache',[[(sg*.002,my+.002,mz),(sg*.013,my+.003,mz+.001),(sg*.025,my-.003,mz-.004),(sg*.034,my-.010,mz-.006)] for sg in(-1,1)],[[.0018,.0026,.0020,.0004]]*2,hairm),'J_Bip_C_Head')
        else:                                          # heavy brows
            P=[];R=[]
            for sg in(-1,1):
                for k in range(2):
                    bz=ez+.028+k*.0045; P.append([(sg*.012,front(bz,sg*.012)+.005,bz-.004),(sg*.028,front(bz,sg*.028)+.007,bz+.004),(sg*.046,front(bz,sg*.046)+.004,bz+.006),(sg*.062,front(bz,sg*.052)-.008,bz-.002)]); R.append([.0045,.0072,.0062,.001])
            attach(tubes('d_brow',P,R,hairm),'J_Bip_C_Head')
        body=[o for o in ms if o.name.startswith('Body')][0]; bv=[A@v.co for v in body.data.vertices]
        def bf(z,x=0,w=.028): return max((v.y for v in bv if abs(v.x-x)<w and abs(v.z-z)<.024),default=.09)
        def sheet(name,rows,mat,off,bone):
            """a strip lying on the chest: rows of (drop below head bone, x left, x right)"""
            V=[];F=[];n=7
            for dz,a,b in rows:
                z=hb.z-dz
                for j in range(n): x=a+(b-a)*j/(n-1); V.append((x,bf(z,x)+off,z))
            for i in range(len(rows)-1):
                for j in range(n-1): k=i*n+j; F.append((k,k+1,k+n+1,k+n))
            return attach(mesh(name,V,F,mat),bone)
        white=look.mat(who+'_shirt',(.86,.85,.82),idx=idx+8); vest=look.mat(who+'_vest',(.075,.070,.115) if t else (.17,.085,.050),idx=idx+9); lap=look.mat(who+'_lapel',cloth[1],idx=idx+7); tie=look.mat(who+'_tie',(.14,.07,.42) if t else (.30,.035,.030),idx=idx+4); btn=look.mat(who+'_btn',(.75,.62,.30),idx=idx+7)
        sheet(who+'_shirtV',[(.085,-.045,.045),(.13,-.050,.050),(.19,-.034,.034),(.25,-.008,.008)],white,.010,'J_Bip_C_UpperChest')
        sheet(who+'_waist',[(.215,-.012,.012),(.27,-.060,.060),(.33,-.075,.075),(.40,-.070,.070),(.47,-.072,.072),(.50,-.030,.030)],vest,.014,'J_Bip_C_Chest')
        for sg in(-1,1):
            sheet(who+'_lap%d'%sg,[(.080,*sorted((sg*.042,sg*.060))),(.13,*sorted((sg*.048,sg*.098))),(.155,*sorted((sg*.043,sg*.072))),(.19,*sorted((sg*.032,sg*.078))),(.30,*sorted((sg*.006,sg*.020)))],lap,.020,'J_Bip_C_UpperChest')
        kz=hb.z-.100; ky=bf(kz)+.028
        if t: attach(tubes('t_tie',[[(0,ky,kz+.012),(0,ky+.004,kz-.004),(0,bf(kz-.04)+.026,kz-.04),(0,bf(kz-.11)+.024,kz-.12),(0,bf(kz-.145)+.02,kz-.15)]],[[.010,.014,.014,.022,.002]],tie,8),'J_Bip_C_UpperChest')
        else: attach(tubes('d_bow',[[(sg*.004,ky,kz),(sg*.022,ky+.004,kz),(sg*.050,ky-.004,kz)] for sg in(-1,1)]+[[(0,ky+.004,kz+.012),(0,ky+.008,kz-.012)]],[[.008,.020,.022]]*2+[[.010,.010]],tie,8),'J_Bip_C_UpperChest')
        V=[];F=[]
        for dz in(.31,.36,.41,.46):
            v,f=ball(.008,0,2); z=hb.z-dz; q=len(V); V+=[x+Vector((0,bf(z)+.022,z)) for x in v]; F+=[tuple(a+q for a in u) for u in f]
        attach(mesh(who+'_btns',V,F,btn),'J_Bip_C_Chest')
        # the jacket's tail
        s.NR,s.NC=7,24; s.coatm=look.mat(who+'_coat',(.030,.028,.048) if t else (.135,.095,.070),idx=idx+1)
        s.tail=mesh(who+'_tail',[(0,0,0)]*(s.NR*s.NC),[(i*s.NC+j,i*s.NC+j+1,(i+1)*s.NC+j+1,(i+1)*s.NC+j) for i in range(s.NR-1) for j in range(s.NC-1)],s.coatm)
        tm=s.tail.modifiers.new('t','SOLIDIFY'); tm.thickness=.012
        # hair blown straight up, for after
        s.spikes=None
        if not t:
            r=np.random.default_rng(9); P=[];R=[]
            for k in range(46):
                az=r.uniform(-math.pi,math.pi); q=r.uniform(0,1)**.5; root=Vector((math.sin(az)*.062*q,hb.y+.000+math.cos(az)*.064*q,ez+.098-.03*q*q)); d=Vector((math.sin(az)*q*.55+r.normal()*.1,math.cos(az)*q*.5+r.normal()*.1,1)).normalized(); L=r.uniform(.10,.20)*(1.2-.5*q)
                P.append([root,root+d*L*.4+Vector((r.normal()*.012,0,0)),root+d*L*.75,root+d*L]); R.append([.020,.015,.008,.001])
            s.spikes=attach(tubes('d_spikes',P,R,hairm,6),'J_Bip_C_Head'); s.spikes.hide_render=True
        s.sleeves=None
        if not t: s.sm=look.mat('d_sleeve',(.135,.095,.070),idx=idx+1); s.sleeves=mesh('d_sleeves',[(0,0,0)]*3,[(0,1,2)],s.sm)
        s.wind=Vector()
    def face(s,**k):
        for b in s.keys: b.value=0
        for n,v in k.items(): s.keys[1+FACE.index(n)].value=v
    def hide(s,h):
        for o in s.meshes+[o for o,_ in s.rig]+[s.tail]+([s.sleeves] if s.sleeves else []): o.hide_render=h
        if s.spikes: s.spikes.hide_render=True
    def put(s,p,loc,yaw,wind=(0,0,0),flat=False):
        s.set(p,Vector(loc),yaw)
        if not flat:
            low=min(min(s.W[f'J_Bip_{q}_ToeBase'].translation.z-s.toe,s.W[f'J_Bip_{q}_Foot'].translation.z-s.ank) for q in 'LR')-loc[2]; s.set(p,Vector(loc)-Vector((0,0,low)),yaw)
        w=Vector(wind); s.head.location=s.W['J_Bip_C_Head']@Vector((0,.05,0))
        for o,b in s.rig: o.matrix_world=fromrest(s,b)
        HP=fromrest(s,'J_Bip_C_Hips'); hz=(s.A0@s.rest['J_Bip_C_Hips']).translation; V=[]
        for i in range(s.NR):
            u=i/(s.NR-1)
            for j in range(s.NC):
                a=math.radians(38+j*(284/(s.NC-1))); fl=1+.62*u; q=hz+Vector((math.sin(a)*.150*fl,math.cos(a)*.128*fl-.012,.045-.38*u)); p_=HP@q; p_+=w*(u**1.5)*.5; p_.z=max(p_.z,.03); V.append(p_)
        s.tail.data.vertices.foreach_set('co',np.array(V,np.float32).ravel()); s.tail.data.update()
    def eyes(s): return (s.W['J_Adj_L_FaceEye'].translation+s.W['J_Adj_R_FaceEye'].translation)/2
