"""The four shapes, as pink things that can float in a scene. Everything is flat color (emis 2) with ink lines between the pieces."""
from kit import *
PK=np.array(hexc('#ff4fa3')); PK2=np.array(hexc('#c2257f')); PL=np.array(hexc('#5a1650')); LAV=np.array(hexc('#b06cff')); PEA=np.array(hexc('#ff9ac2'))
def quad(m,P,col,oid=None):
    """one flat tile, corners in order"""
    P=np.asarray(P,float); n=np.cross(P[1]-P[0],P[2]-P[0]); n=n/(np.linalg.norm(n)+1e-9); k=len(P); m.add(P,[(0,i,i+1) for i in range(1,k-1)],n=np.tile(n,(k,1)),uv=np.zeros((k,2)),col=col,oid=oid,emis=2)
def tunnel_d(m,ph=0.,rot_=0.,n=18,rows=7,depth=.9,g=.72,dim=1.):
    """checkered funnel: ring edges shrink by a fixed factor, so they march outward evenly in log distance"""
    f=ph%2.
    for j in range(-2,rows*2+3):
        r0=g**(j-f); r1=g**(j+1-f); r0=min(r0,1.); 
        if r1>=1. or r0<=r1 or r1<.035: continue
        for i in range(n):
            a=2*np.pi*(i+np.array((.0,1.,)))/n+rot_; k=(i+j)%2; z0,z1=-depth*(1-r0),-depth*(1-r1); s=.35+.65*r0**.5
            am=(a[0]+a[1])/2; quad(m,[(r0*math.cos(a[0]),r0*math.sin(a[0]),z0),(r0*math.cos(am),r0*math.sin(am),z0),(r0*math.cos(a[1]),r0*math.sin(a[1]),z0),(r1*math.cos(a[1]),r1*math.sin(a[1]),z1),(r1*math.cos(am),r1*math.sin(am),z1),(r1*math.cos(a[0]),r1*math.sin(a[0]),z1)],(PK if k else PL)*s*dim)
def spiral_d(m,rot_=0.,arms=5,turn=1.15,dim=1.):
    """log spiral arms"""
    r=np.geomspace(.05,1.,34)
    for i in range(arms):
        a=2*np.pi*i/arms+rot_+turn*np.log(r)*1.35; w=np.pi/arms*.98
        L=np.c_[r*np.cos(a),r*np.sin(a),.10*np.sin(r*3)]; R_=np.c_[r*np.cos(a+w),r*np.sin(a+w),.10*np.sin(r*3)]; P=np.r_[L,R_]; k=len(r); j=np.arange(k-1); F=np.r_[np.c_[j,j+1,k+j],np.c_[j+1,k+j+1,k+j]]; m.add(P,F,n=np.tile([0,0,1.],(2*k,1)),uv=np.zeros((2*k,2)),col=(PK if i%2 or arms%2 else PK2)*dim,emis=2)
def honey_d(m,t=0.,s=.185,dim=1.):
    """hexagons, each one a little cup"""
    for a in range(-6,7):
        for b_ in range(-6,7):
            c=V(s*math.sqrt(3)*(a+b_/2),s*1.5*b_,0); d=np.hypot(*c[:2])
            if d>1.03-s*.62: continue
            k=.84+.05*math.sin(t*2.-d*5); h=[c+V(s*k*math.cos(np.pi/6+i*np.pi/3),s*k*math.sin(np.pi/6+i*np.pi/3),0) for i in range(6)]; quad(m,h,PK*(.80+.20*(1-d))*dim); q=[c+V(0,0,.012)+(p-c)*.62 for p in h]; quad(m,q,PL*dim)
def web_d(m,t=0.,n=12,dim=1.,w=.017):
    A=2*np.pi*np.arange(n)/n+.13; R=(.16,.33,.50,.67,.84)
    for i,a in enumerate(A): P,F,N=tube([(0,0,0),(1.02*math.cos(a),1.02*math.sin(a),0)],w,6); m.add(P,F,N,col=PEA*.95*dim,emis=2)
    for j,r in enumerate(R):
        rr=r*(1+.012*math.sin(t*3+j))
        for i in range(n):
            a,b_=A[i],A[i]+2*np.pi/n; u=np.linspace(0,1,7); q=rr*(1-.17*np.sin(np.pi*u)); an=a+(b_-a)*u; P,F,N=tube(np.c_[q*np.cos(an),q*np.sin(an),0*u],w*.95,6); m.add(P,F,N,col=PK*dim,emis=2)
    ico(m,(0,0,0),.035,PEA*dim,2,emis=2)
KINDS=('tunnel','spiral','honeycomb','cobweb')
def shape(kind,t=0.,dim=1.,**k):
    m=Mesh()
    if kind=='tunnel': tunnel_d(m,ph=t*.55,rot_=t*.10,dim=dim,**k)
    elif kind=='spiral': spiral_d(m,rot_=-t*.45,dim=dim,**k)
    elif kind=='honeycomb': honey_d(m,t,dim=dim,**k)
    else: web_d(m,t,dim=dim,**k)
    return m
def floating(d,kind,c,r,t,R_=None,dim=1.,rim=True,**k):
    """a shape on its own dark disc, so it reads over any background"""
    R_=np.eye(3) if R_ is None else R_; q=shape(kind,t,dim,**k); 
    if rim: a=np.linspace(0,6.283,41)[:-1]; rb,zb=(.10,-.92) if kind=='tunnel' else (1.045,-.06); quad(q,[(rb*math.cos(x),rb*math.sin(x),zb) for x in a],np.array((.13,.04,.16))*dim); ring(q,(0,0,.0),1.045,.030,(0,0,1),PEA*dim,44) if False else None; P,F,N=tube(np.c_[1.04*np.cos(np.r_[a,a[:1]]),1.04*np.sin(np.r_[a,a[:1]]),0*np.r_[a,a[:1]]],.028,7,False); q.add(P,F,N,col=PK*dim,emis=2)
    d.merge(q,mat(np.asarray(c,float),R_,r))
