from kit import *
from timeline import S as TL
from paths import has_mesh,load_mesh,save_mesh
GOLD=np.array(hexc('#efb545')); MARB=np.array(hexc('#e2b79c')); PORP=np.array(hexc('#7d4a5c'))
def nave(P):
    x,y,z=np.abs(P[:,0]),P[:,1],P[:,2]; az=np.abs(z)
    cube=np.maximum(np.maximum(x-10,az-10),y-12); pen=np.maximum(np.maximum(np.maximum(x-10,az-10),np.sqrt(x*x+(y-12)**2+z*z)-14.14),np.maximum(y-22.05,11.9-y)); dm=np.maximum(np.sqrt(x*x+((y-22)/.80)**2+z*z)-10.05,21.9-y)
    r=np.sqrt((x/9.2)**2+(np.maximum(az-9,0)/13.)**2); low=np.maximum((r-1)*9.2,np.maximum(y-12.,9-az)); hi=np.maximum((np.sqrt((x/9.2)**2+((y-12)/9.2)**2+(np.maximum(az-9,0)/13.)**2)-1)*9.2,np.maximum(11.9-y,9-az))
    ap=np.maximum((np.sqrt((x/3.4)**2+(np.maximum(z*-1-19,0)/6.)**2)-1)*3.4,np.maximum(y-9.,19+z)); 
    d=np.minimum.reduce([cube,pen,dm,low,hi,ap]); return np.maximum(d,-y)
def church_shell():
    if not has_mesh('nave'):
        t=march(nave,(-11,-.6,-26),(11,31,23.5),.28); t=t.simplify_quadric_decimation(face_count=int(len(t.faces)*.35)); save_mesh('nave',np.array(t.vertices),np.array(t.faces))
    return load_mesh('nave')
def archw(m,c,w,h,R_,col,dep=.06,emis=2,ins=0.):
    sh=Polygon([(-w/2,0),(w/2,0)]+[(w/2*math.cos(q),h+w/2*math.sin(q)) for q in np.linspace(0,np.pi,9)]); t=trimesh.creation.extrude_polygon(sh,dep); m.tm(t,col=col,T=mat(c,R_),emis=emis,oid=newid())
@world
def world_church(R):
    w=World(R); p,f=church_shell(); m=Mesh(); tm=trimesh.Trimesh(p,f,process=True); sm_=smooth_shade(tm,angle=math.radians(32)); P,Fc,N=np.array(sm_.vertices),np.array(sm_.faces),np.array(sm_.vertex_normals); y=P[:,1:2]
    band=lambda a,b_: ((y>=a)&(y<b_)); col=np.where(y<12,MARB,GOLD)*np.ones((len(P),3)); col=np.where(band(5.4,5.9)|band(11.3,12.0),PORP*1.15,col); col=np.where(band(0,1.3),PORP*1.25,col); col=np.where(y>22,GOLD*np.array((1.02,.96,.86)),col)
    m.add(P,Fc,N,uv=boxuv(P,N)*.12,col=col,oid=newid(),layer=-1); w.shell=w.add(m,cast=False,clip=True); d=Mesh()
    d.add([(-10,.02,-19),(10,.02,-19),(10,.02,20),(-10,.02,20)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-10,-19),(10,-19),(10,20),(-10,20)])*.09,col=(.98,.88,.80),layer=5)
    for r_ in (7.6,5.2): P_,F_,N_=tube(np.c_[r_*np.cos(a:=np.linspace(0,6.283,60)),.03+0*a,r_*np.sin(a)],.09,6,False); d.add(P_,F_,N_,col=hexc('#5d8f86'),layer=FLAT)
    lat(d,[(9.75,21.5),(9.45,21.6),(9.35,21.95),(9.75,22.1),(9.95,22.3)],(0,0,0),(1.,.92,.74),72)       # dome cornice
    for i in range(40): # ring of windows
        a=2*np.pi*(i+.5)/40; nr=V(-math.cos(a),0,-math.sin(a)); R_=np.c_[np.cross((0,1,0),nr),V(0,1,0),nr]; c=V(9.86*math.cos(a),22.5,9.86*math.sin(a)); archw(d,c+V(0,-.1,0)-nr*.05,1.02,1.55,R_,GOLD*.62,.06,0); archw(d,c,.74,1.45,R_,(1.0,.97,.80),.10)
    q=np.linspace(.27,np.pi/2-.16,14)
    for i in range(40): a=2*np.pi*i/40; P_,F_,N_=tube([(9.98*math.cos(t)*math.cos(a),22+7.98*math.sin(t),9.98*math.cos(t)*math.sin(a)) for t in q],.085,5); d.add(P_,F_,N_,col=GOLD*.70,layer=FLAT)
    lat(d,[(1.55,29.70),(1.70,29.62),(1.75,29.72)],(0,0,0),PORP,40); 
    for s in (-1,1): # side walls: arcades and windows
        R_=rot((0,1,0),-s*np.pi/2); xx=s*9.93
        for i in range(5): z=-6.6+3.3*i; archw(d,(xx,0.05,z),2.5,3.0,R_,np.array((.26,.17,.30)),.08,0); 
        for i in range(6): z=-8.25+3.3*i; lat(d,[(.36,0),(.36,.25),(.27,.35),(.24,3.0),(.28,3.1),(.40,3.5),(.42,3.6)],(xx-s*.45,0,z),hexc('#4f8074'),18); bx(d,(xx-s*.42,3.72,z),(.9,.22,.95),(1,.93,.80),.03)
        for i in range(7): z=-7.2+2.4*i; archw(d,(xx,6.1,z),1.8,2.5,R_,np.array((.30,.19,.32)),.08,0)
        for i in range(8): z=-8.4+2.4*i; lat(d,[(.24,6.0),(.24,6.2),(.18,6.3),(.16,8.4),(.27,8.8)],(xx-s*.35,0,z),hexc('#8f4a5c'),14); bx(d,(xx-s*.32,8.9,z),(.6,.16,.62),(1,.93,.80),.02)
        bx(d,(xx-s*.45,6.35,0),(.10,.75,17.4),(1.,.90,.78),.0); bx(d,(xx-s*.2,5.7,0),(.55,.35,19.6),(1.,.92,.76),.03); bx(d,(xx-s*.2,11.8,0),(.6,.40,19.8),(1.,.92,.76),.03)
        for y0,n,st in ((12.7,7,2.0),(15.6,5,2.0)):
            for i in range(n): z=(i-(n-1)/2)*st; archw(d,(xx,y0,z),1.30,1.55,R_,GOLD*.6,.05,0); archw(d,(xx-s*.02,y0+.08,z),1.0,1.45,R_,(1.0,.97,.80),.09)
        P_,F_=loft([(xx-s*.05,12+9.95*math.sin(t),9.95*math.cos(t)) for t in np.linspace(0,np.pi,40)],.32,.42,(1,0,0),8); d.add(P_,F_,col=(1.,.90,.70),angle=30)
        P_,F_=loft([(9.95*math.cos(t),12+9.95*math.sin(t),s*9.85) for t in np.linspace(0,np.pi,40)],.42,.32,(0,0,1),8); d.add(P_,F_,col=(1.,.90,.70),angle=30)
        for sx in (-1,1): bx(d,(sx*9.7,6,s*10.1),(1.7,12,1.5),(.96,.78,.66),.05); bx(d,(sx*9.6,12.0,s*10.0),(2.0,.45,1.9),(1,.92,.76),.03)
        for i in range(5): a=np.pi*(.22+.14*i); c=V(9.0*math.cos(a),13.2,s*(9+12.7*math.sin(a))); nr=norm(V(-math.cos(a),0,-s*math.sin(a))); R2=np.c_[np.cross((0,1,0),nr),V(0,1,0),nr]; archw(d,c+nr*.15,1.5,2.0,R2,(1.0,.97,.80),.08)
        for i in range(6): a=np.pi*(.10+.16*i); c=V(8.75*math.cos(a),0,s*(9+12.4*math.sin(a))); lat(d,[(.34,0),(.25,.3),(.23,4.4),(.40,5.0),(.42,5.2)],c,hexc('#8f4a5c'),16)
    L_=Mesh()
    for yy,r_,n in ((7.6,4.2,24),(7.2,2.4,14)): # hanging lamps
        P_,F_,N_=tube(np.c_[r_*np.cos(a:=np.linspace(0,6.283,60)),yy+0*a,r_*np.sin(a)],.06,6,False); L_.add(P_,F_,N_,col=(.24,.18,.22),layer=FLAT)
        for i in range(n): a=6.283*i/n; ico(L_,(r_*math.cos(a),yy+.18,r_*math.sin(a)),(.10,.15,.10),(1.,.90,.55),1,emis=2)
        for i in range(6): a=6.283*i/6; P_,F_,N_=tube([(r_*math.cos(a),yy,r_*math.sin(a)),(r_*.12*math.cos(a),21,r_*.12*math.sin(a))],.018,4); L_.add(P_,F_,N_,col=(.3,.24,.28),layer=FLAT)
    w.lamps=w.add(L_)
    w.det=w.add(d,clip=True); w.kw=dict(ambLo=(.36,.27,.44),ambHi=(.62,.47,.52),sunC=(1.1,1,.9),hazeK=.004,haze=(.75,.55,.42),mott=.5,vig=.22,TR=34.,TP=(3.,17.,6.),TC=(1.22,1.04,.74),bgA=(.35,.25,.35),bgB=(.35,.25,.35),ds=14.,fade=60.,desat=0.); w.light=dict(L=(0,1,0),center=(0,10,0),size=60); return w
@world
def world_istanbul(R):
    """outside: the church on its hill, the city and the water behind"""
    w=World(R); b_=R; src=[]; g=hexc('#f2c66a'); st=hexc('#e0906c'); lead=hexc('#8a93b8'); c=Mesh(); s_=1.
    def dome(x,y,z,r,h,col=lead,n=16):
        q=np.linspace(0,np.pi/2,12); lat(c,[(r*math.cos(t),y+h*math.sin(t)) for t in q],(x,0,z),col,48,gloss=.3); [c.add(*tube([(x+r*1.008*math.cos(t)*math.cos(a),y+h*1.012*math.sin(t),z+r*1.008*math.cos(t)*math.sin(a)) for t in q],.07,5)[:2],col=np.array(col)*.75) for a in np.linspace(0,6.283,n+1)[:-1]]
    bx(c,(0,9,0),(30,18,28),st,.1); bx(c,(0,18.4,0),(23,2.2,23),(.96,.74,.56),.1)
    for sx in (-1,1):
        for sz in (-1,1): bx(c,(sx*12.4,13,sz*12),(5.5,26,6),np.array(st)*.93,.1); dome(sx*12.4,26,sz*12,2.6,1.9,n=8)
    lat(c,[(10.6,19.4),(10.6,23.2),(11.1,23.6),(11.1,24.2)],(0,0,0),(.98,.80,.58),64); dome(0,24,0,10.7,8.6,n=24); cyl(c,(0,32.4,0),(0,35.4,0),.16,.10,g,8); ico(c,(0,33.6,0),.42,g,2)
    for i in range(24): a=6.283*(i+.5)/24; nr=V(math.cos(a),0,math.sin(a)); archw(c,nr*10.62+V(0,20.2,0),1.2,1.6,np.c_[np.cross((0,1,0),nr),V(0,1,0),nr],(1.,.90,.55),.10)
    for sz in (-1,1): dome(0,16.5,sz*12.5,9.6,6.6,n=18); lat(c,[(9.7,0),(9.7,16),(10.1,16.4),(10.1,16.8)],(0,0,sz*12.5),st,52)
    for sx in (-1,1):
        for sz in (-1,1): dome(sx*15.6,11.5,sz*8.5,4.4,3.2,n=10); lat(c,[(4.4,0),(4.4,11.2),(4.7,11.5)],(sx*15.6,0,sz*8.5),np.array(st)*1.05,32)
    bx(c,(0,5.5,25),(27,11,7),(.93,.66,.50),.1); bx(c,(0,11.2,25),(27.6,.6,7.6),(1.,.86,.66),.05)
    for i in range(9): x=-11.6+2.9*i; archw(c,(x,.2,28.5),1.7,3.6 if i!=4 else 5.2,np.eye(3),(.32,.18,.24) if i==4 else (.50,.28,.30),.12,0); archw(c,(x,7.2,28.5),1.1,1.7,np.eye(3),(1.,.90,.55),.12)
    for i in range(7): x=-9+3*i; 
    for sx in (-1,1):
        for z,h in ((27,44),(-17,46)): x=sx*20.5; lat(c,[(1.9,0),(1.9,9),(1.35,10),(1.30,h*.62),(2.0,h*.64),(2.0,h*.67),(1.15,h*.68),(1.10,h*.88),(1.4,h*.885),(0,h*1.10)],(x,0,z),(.98,.90,.80),20); lat(c,[(1.42,h*.885),(.0,h*1.105)],(x,0,z),lead,20)
    w.ch=w.add(c); m=Mesh(); hf=lambda x,z:-.3-.0006*(x*x+z*z)*(np.hypot(x,z)>30); terrain(m,hf,-90,90,-70,75,50,(.86,.80,.56),107); r=np.random.default_rng(5)
    for i in range(70):
        a=r.uniform(0,6.28); q=r.uniform(33,62); x,z=q*math.cos(a),q*math.sin(a)
        if abs(x)<13 and z>20: continue
        y=hf(x,z); s=r.uniform(3,5.5); [ico(m,(x+s*.3*math.cos(k*2.2),y+s*.75+s*.12*math.sin(k*3),z+s*.3*math.sin(k*2.2)),s*r.uniform(.32,.46),np.array((.34,.58,.34))*r.uniform(.8,1.15),1,angle=20) for k in range(5)]; cyl(m,(x,y,z),(x,y+s*.6,z),s*.07,s*.05,(.45,.3,.24),7)
    for i in range(150):
        x=r.uniform(-150,150); z=r.uniform(-150,-72); h=r.uniform(4,10); y=-8-.03*abs(x); s=r.uniform(6,11); bx(m,(x,y+h/2,z),(s,h,s*.8),[hexc(q) for q in ('#f0c9a0','#e8a988','#f6e0c0','#d99a86')][i%4],.0,layer=FLAT); t=trimesh.convex.convex_hull(np.array([(x-s*.55,y+h,z-s*.45),(x+s*.55,y+h,z-s*.45),(x-s*.55,y+h,z+s*.45),(x+s*.55,y+h,z+s*.45),(x-s*.3,y+h+2.2,z),(x+s*.3,y+h+2.2,z)])); m.tm(t,col=hexc('#c8553d'),layer=FLAT,angle=10)
    m.add([(-600,-9,-520),(600,-9,-520),(600,-9,-150),(-600,-9,-150)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=hexc('#2f8fc0'),emis=3); ridge(m,-520,-900,900,6,26,9,hexc('#8fa9d6')); 
    for i,(x,y,z,s) in enumerate(((-150,95,-300,46),(120,120,-340,52),(20,150,-380,40),(-40,70,-420,38))): cloud(m,(x,y,z),s,i+70)
    w.add(m); w.kw={**DAY,'bgA':hexc('#ffe2b0'),'bgB':hexc('#4d9fe4'),'ds':55.,'fade':400.,'sunC':(1.18,1.04,.84),'mott':.12}; w.light=dict(L=(-.55,.50,.62),center=(0,8,0),size=150); return w
if __name__=='__main__':
    F=Film2(960,540,2); w=F.world('istanbul'); a=F.go(w,(-52,14,92),(-2,17,0),42); w=F.world('church'); b_=F.go(w,(3,3.2,20),(0,11,-6),66); c=F.go(w,(4,1.6,7),(-1,20,-3),74); Image.fromarray(np.concatenate([a,b_,c],0)).save('ch.png')
