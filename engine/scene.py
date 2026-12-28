from engine import *
import cave, tex, os
from paths import asset,load_mesh
from shapely.geometry import Polygon, box as sbox, Point
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image
CY=hexc('#1fd6f5'); INK=(.10,.06,.10)
def rockmesh(name,wall=(.78,.66,.62),flo=(.92,.78,.62)):
    p,f=load_mesh(name); m=Mesh(); tm=trimesh.Trimesh(p,f,process=True); tm=max(tm.split(only_watertight=False),key=lambda t:len(t.faces)); n=tm.face_normals; c=tm.triangles_center
    # void inside: orient normals inward
    up=np.abs(n[:,1])>.80; isf=up&(c[:,1]<.55); oid=newid()
    sm=smooth_shade(tm,angle=math.radians(24)); P,F,N=np.array(sm.vertices),np.array(sm.faces),np.array(sm.vertex_normals)
    fc=P[F].mean(1); fn=N[F].mean(1); isf=(np.abs(fn[:,1])>.75)&(fc[:,1]<.55)
    h=np.clip(P[:,1]/9,0,1)[:,None]; col=np.array(wall)*(1-h)+np.array((.62,.52,.62))*h
    m.add(P,F[~isf],N,uv=boxuv(P,N),col=col,layer=100,oid=oid); m.add(P,F[isf],N,uv=boxuv(P,N),col=flo,layer=101,oid=oid)
    return m,tm
def stal(m,x,z,y0,L,R,up=False,seed=0,col=(.80,.68,.62)):
    r=np.random.default_rng(seed); n=14; t=np.linspace(0,1,n); rr=R*(1-t)**.8*(1+.22*np.sin(t*21+r.uniform(0,6))*(1-t*.5))+.02; y=t*L*(1 if up else -1)
    P,F,U=lathe(np.c_[rr,y],12); k=len(rr)
    for i in range(13): P[i*k:(i+1)*k,[0,2]]*=1+.12*np.sin(i/12*6.283*3+seed)
    P[:,0]+=x+.10*np.sin(P[:,1]*1.5); P[:,2]+=z; P[:,1]+=y0; m.add(P,F,col=np.array(col)*r.uniform(.9,1.1),layer=100,angle=50)
def pebble(m,x,z,s,seed,col=(.66,.58,.56),y=.05):
    r=np.random.default_rng(seed); q=r.normal(size=(16,3)); q/=np.linalg.norm(q,axis=1)[:,None]; q*=[s*1.2,s*.7,s]; h=trimesh.convex.convex_hull(q); h.apply_translation((x,y+s*.25,z)); m.tm(h,col=np.array(col)*r.uniform(.8,1.15),angle=20,layer=100)
def text3d(s,size=1.,depth=.18,font=asset('font.ttf')):
    from fontTools.ttLib import TTFont; from fontTools.pens.recordingPen import DecomposingRecordingPen
    f=TTFont(font); gs=f.getGlyphSet(); cm=f.getBestCmap(); u=f['head'].unitsPerEm; x=0; polys=[]
    for ch in s:
        g=cm.get(ord(ch)); 
        if g is None: x+=u*.3; continue
        pen=DecomposingRecordingPen(gs); gs[g].draw(pen); cs=[];cur=[]
        for op,a in pen.value:
            if op=='moveTo': cur=[a[0]]
            elif op=='lineTo': cur.append(a[0])
            elif op=='qCurveTo':
                pts=[cur[-1]]+list(a); 
                off=pts[1:-1]; end=pts[-1]; p0=pts[0]
                for i,o in enumerate(off):
                    e=end if i==len(off)-1 else ((o[0]+off[i+1][0])/2,(o[1]+off[i+1][1])/2)
                    for t in np.linspace(.17,1,6): cur.append(((1-t)**2*p0[0]+2*t*(1-t)*o[0]+t*t*e[0],(1-t)**2*p0[1]+2*t*(1-t)*o[1]+t*t*e[1]))
                    p0=e
            elif op=='curveTo':
                p0=cur[-1];a1,a2,e=a
                for t in np.linspace(.125,1,8): cur.append(tuple((1-t)**3*p0[k]+3*t*(1-t)**2*a1[k]+3*t*t*(1-t)*a2[k]+t**3*e[k] for k in (0,1)))
            elif op in('closePath','endPath'):
                if len(cur)>2: cs.append(cur)
        shp=None
        for c in sorted(cs,key=lambda c:-abs(Polygon(c).area)):
            p=Polygon(c).buffer(0); shp=p if shp is None else shp.symmetric_difference(p)
        if shp is not None: polys.append(affinity.translate(shp,x,0))
        x+=gs[g].width
    k=size/u; out=[]
    for sh in polys:
        sh=affinity.scale(sh,k,k,origin=(0,0))
        for q in (sh.geoms if hasattr(sh,'geoms') else [sh]):
            if q.area>1e-6: out.append(trimesh.creation.extrude_polygon(q.simplify(size*.002),depth))
    return out,x*k
def addtext(m,s,pos,size,col,depth=None,oid=None,center=True,yaw=0,emis=0,tcol=None):
    ms,w=text3d(s,size,depth or size*.16); R=rot((0,1,0),yaw); oid=oid or newid()
    for t in ms:
        t.apply_translation((-w/2 if center else 0,0,0)); T=mat(pos,R); 
        n=t.face_normals; front=n[:,2]>.5
        side=trimesh.Trimesh(t.vertices,t.faces[~front],process=True); fr=trimesh.Trimesh(t.vertices,t.faces[front],process=True)
        m.tm(fr,col=col,T=T,oid=oid,emis=2); m.tm(side,col=np.array(col)*.55,T=T,oid=newid(),emis=2)
    return w
