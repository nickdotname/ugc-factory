from human import *
import film as fm
from film import *
import shapely
from shapely.geometry import LineString
Yl=hexc('#ffd63d'); Wt=(1,.98,.93); Or=hexc('#ff8a4a'); Pk=hexc('#ff6f9f'); CY2=np.array(CY)*V(.62,.70,.92)
WORLDS={}
def world(f): WORLDS[f.__name__.replace('world_','')]=f; return f
class Film2(Film):
    def world(s,k):
        if k not in s.w: s.w[k]=(WORLDS.get(k) or getattr(fm,'world_'+k))(s.R)
        return s.w[k]
def mm(m,T): q=Mesh(); q.merge(m,T); return q
def put(m,o,pos,yaw=0,s=1.): m.merge(o,mat(pos,rot((0,1,0),yaw),s)); return m
def cave_p(pos,yaw,**k): return mm(person(**k),mat(pos,rot((0,1,0),yaw)))
# ---- moving sound
def rays2d(poly,src,angs,n=6,z=0.):
    """bounce rays inside a flat room outline, properly reflected"""
    B=poly.exterior if poly.geom_type=='Polygon' else max(poly.geoms,key=lambda g:g.area).exterior; C=np.array(B.coords); A_,B_=C[:-1],C[1:]; E=B_-A_; out=[]
    for a in angs:
        p=np.array(src[:2],float); g=V(math.cos(a),math.sin(a)); P=[p.copy()]
        for k in range(n):
            den=g[0]*E[:,1]-g[1]*E[:,0]; w=A_-p; t=(w[:,0]*E[:,1]-w[:,1]*E[:,0])/(den+1e-12); u=(w[:,0]*g[1]-w[:,1]*g[0])/(den+1e-12); ok=(t>1e-3)&(u>=-1e-6)&(u<=1+1e-6)
            if not ok.any(): break
            i=np.argmin(np.where(ok,t,1e9)); p=p+g*t[i]; e=E[i]/(np.linalg.norm(E[i])+1e-9); nr=V(-e[1],e[0]); nr=nr if nr@g<0 else -nr; P.append(p.copy()); g=g-2*(g@nr)*nr; g/=np.linalg.norm(g); p=p+nr*1e-3
        out.append(np.array([(x,y,z) for x,y in P]))
    return out
def raysbox(lo,hi,src,n,k=7,seed=0,el=None):
    """rays bouncing in a box, or in an ellipsoid (center, radii) when el is given"""
    r=np.random.default_rng(seed); out=[]
    for i in range(n):
        y=1-2*(i+.5)/n; q=math.sqrt(1-y*y); a=i*2.399+r.normal()*.05; g=V(q*math.cos(a),y,q*math.sin(a)); p=np.array(src,float); P=[p.copy()]
        for j in range(k):
            if el is None:
                t=[((hi[d]-p[d])/g[d] if g[d]>0 else (lo[d]-p[d])/g[d]) if abs(g[d])>1e-6 else 1e9 for d in range(3)]; d=int(np.argmin(t)); p=p+g*max(t[d],0)*.999; P.append(p.copy()); g=g.copy(); g[d]*=-1
            else:
                c,R=[np.array(q_,float) for q_ in el]; o=(p-c)/R; h=g/R; aa=h@h; bb=o@h; cc=o@o-1; t=(-bb+math.sqrt(max(bb*bb-aa*cc,0)))/aa; p=p+g*t*.995; P.append(p.copy()); nr=norm((p-c)/R**2); g=norm(g-2*(g@nr)*nr)
        out.append(np.array(P))
    return out
def rays(d,paths,s,L,r,col=CY,fade_=None,jit=0.):
    """darts of length L whose heads have travelled s; fade_ = distance at which they are gone"""
    for i,p in enumerate(paths):
        q=s-jit*((i*7919)%13)/13.; k=1. if fade_ is None else np.clip(1-q/fade_,0,1)
        if q<=0 or k<=.03: continue
        dart(d,p,q-L*(.5+.5*k),q,r*(.35+.65*k),np.array(col)*(.55+.45*k))
def ring(m,c,r,w,n=(0,0,1),col=CY,seg=60,a0=0,a1=6.2832):
    if r<.02: return
    R_=look_rot(norm(n)); a=np.linspace(a0,a1,seg+1); p=np.c_[r*np.cos(a),0*a,r*np.sin(a)]@R_.T+np.asarray(c,float); P,F,N=tube(p,w,7,False); m.add(P,F,N,col=col,emis=1)
def burst(m,c,t,r=.5,n=10,col=(.88,1,1),w=.03,face=None):
    """little star at a clap or a hit, t in 0..1"""
    if not 0<=t<1: return
    R_=np.eye(3) if face is None else face
    for i in range(n): a=i*2*np.pi/n+.2; g=R_@V(math.cos(a),math.sin(a),0); dart(m,[np.asarray(c)+g*r*(.25+.9*eo(t)),np.asarray(c)+g*r*(.55+1.0*eo(t)+.2*(i%2))],0,99,w*(1-t),col)
# ---- things to read in the scene
def eq(m,parts,size,pos,t,R_=None,gap=.26,center=True):
    """3D equation: parts are (text, color, when it lands). Spaces inside a part are kept."""
    R_=np.eye(3) if R_ is None else R_; Ws=[]
    for s,c,t0 in parts: Ws.append(sum(letters(wd,size)[1]+size*gap for wd in s.split(' ') if wd))
    x=-sum(Ws)/2 if center else 0.; X=[]
    for (s,c,t0),W in zip(parts,Ws):
        k=back((t-t0)/.30) if t>t0 else 0.; y0=size*1.1*(1-min(1,max(0,(t-t0)/.22)))**2 if t>t0 else 0; xx=x; X.append(x+W/2-size*gap/2)
        if k>.02:
            for wd in s.split(' '):
                if not wd: continue
                w=letters(wd,size)[1]; g=word3d(wd,size,(0,0,0),np.eye(3),c,0.,amp=0.); m.merge(g,mat(np.asarray(pos)+R_@V(xx+w/2,y0,0),R_,max(k,.02))); xx+=w+size*gap
        x+=W
    return X
def clockface(m,c,r,frac,R_=None,ticks=12,face=(1.,.97,.88),rim='#5d3230',hand='#d8402f',nums=None):
    R_=np.eye(3) if R_ is None else R_; c=np.asarray(c,float); T=mat(c,R_@rot((1,0,0),np.pi/2)); 
    P,F,U=lathe([(0,.0),(r*.93,.0),(r*.93,.05*r),(r*1.0,.10*r),(r*1.08,.05*r),(r*1.08,-.10*r),(0,-.10*r)],48); m.add(P,F,col=hexc(rim),T=T,layer=FLAT); P,F,U=lathe([(0,.012*r),(r*.93,.012*r)],48); m.add(P,F,col=face,T=T,layer=FLAT)
    for i in range(ticks): a=2*np.pi*i/ticks; big=i%max(1,ticks//4)==0; p=V(math.sin(a),math.cos(a),0)*r*.80; bx(m,c+R_@(p+V(0,0,.03*r)),(r*(.05 if big else .03),r*(.17 if big else .10),.02*r),(.16,.10,.14),R=R_@rot((0,0,1),-a),layer=FLAT)
    if nums:
        for s,a in nums: addtext(m,s,c+R_@(V(math.sin(a),math.cos(a),0)*r*.56+V(0,-r*.09,.02*r)),r*.24,(.16,.10,.14),depth=.02*r)
    a=2*np.pi*frac; d=V(math.sin(a),math.cos(a),0); P,F=loft(np.array([-d*.16*r,V(0,0,0),d*.5*r,d*.78*r])+V(0,0,.06*r),[.022*r,.045*r,.030*r,.004*r],[.012*r]*4,V(d[1],-d[0],0),8); m.add(P@R_.T+c,F,col=hexc(hand),layer=FLAT); ico(m,c+R_@V(0,0,.07*r),.06*r,hexc(rim),2,layer=FLAT)
def ruler(m,x0,x1,y,z,h=.62,n=28,big=9,col='#ffd670',upto=1.):
    X=x0+(x1-x0)*max(upto,.001); bx(m,((x0+X)/2,y,z),(X-x0,h,.10),hexc(col),.02,layer=FLAT)
    for i in range(n):
        x=x0+(x1-x0)*i/(n-1); 
        if x<=X+1e-6: hh=h*(.58 if i%big==0 else .30); bx(m,(x+(.05*h if i==0 else -.05*h if i==n-1 else 0),y+h/2-hh/2,z+.07),(.08*h,hh,.04),(.18,.10,.12),layer=FLAT)
def board(m,c,s,w,h,R_=None,col='#fff0d2',tcol=(.16,.08,.12),frame='#8a4a34',size=None,lines=None):
    R_=np.eye(3) if R_ is None else R_; c=np.asarray(c,float); bx(m,c,(w,h,.06),hexc(frame),.01,R=R_,layer=FLAT); bx(m,c+R_@V(0,0,.03),(w*.93,h*.86,.03),hexc(col),.005,R=R_,layer=FLAT)
    L=lines or [s]; z=size or h*.45/len(L)
    for i,q in enumerate(L):
        ms,ww=text3d(q,z,.015); o=newid(); T=mat(c+R_@V(-ww/2,(len(L)/2-i-1)*z*1.35+z*.32,.045),R_)
        for t in ms: m.tm(t,col=tcol,T=T,oid=o,emis=2)
# ---- on screen words
def labels(im,T,LAB):
    fm.LAB=LAB; return fm.label(im,T)
def small(im,s,k=1.):
    """quiet note in the corner"""
    if k<=.02: return im
    H,W=im.shape[:2]; q=H/1080; L=Image.fromarray(im).convert('RGBA'); O=Image.new('RGBA',L.size,(0,0,0,0)); d=ImageDraw.Draw(O); d.text((W-60*q,H-52*q),s,font=font('600',int(34*q)),fill=(255,250,240,int(235*k)),stroke_width=max(1,int(4*q)),stroke_fill=(30,18,30,int(235*k)),anchor='rm'); L.alpha_composite(O); return np.array(L.convert('RGB'))
def clock(n): from_=__import__('timeline').S; return from_[n]
class Reel:
    """a scene: shots start at anchors and run to the next one"""
    def __init__(s,n,shots,lab=(),notes=()): s.n=n; s.tl=clock(n); s.dur=s.tl.dur; s.shots=sorted(shots,key=lambda q:q[0]); s.lab=list(lab); s.notes=notes; assert s.shots[0][0]<=0,s.shots[0]
    def frame(s,F,T):
        i=max(k for k,q in enumerate(s.shots) if q[0]<=T+1e-6); a=s.shots[i][0]; b_=s.shots[i+1][0] if i+1<len(s.shots) else s.dur; im=np.ascontiguousarray(s.shots[i][1](F,T-a,T,b_-a)); im=labels(im,T,s.lab)
        for a,b_,q in s.notes:
            if a<=T<b_: im=small(im,q,ss(a,a+.3,T)*(1-ss(b_-.3,b_,T)))
        return im
