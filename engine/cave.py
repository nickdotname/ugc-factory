import numpy as np, trimesh, os
from paths import has_mesh,load_mesh,save_mesh
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
def facet(P,cell,amp,seed):
    r=np.random.default_rng(seed); lo=P.min(0)-2*cell; hi=P.max(0)+2*cell; n=int(np.prod((hi-lo)/cell)); S=r.uniform(lo,hi,(n,3)); D=r.normal(size=(n,3)); D/=np.linalg.norm(D,axis=1)[:,None]; O=r.uniform(-.5,.5,n)
    d,i=cKDTree(S).query(P,k=3,workers=-1); w=np.clip(1-(d-d[:,:1])/(cell*.16),0,1)**1.5+1e-9; w/=w.sum(1)[:,None]
    v=sum((((P-S[i[:,k]])*D[i[:,k]]).sum(1)*amp+O[i[:,k]]*amp*cell*.8)*w[:,k] for k in range(3)); return v
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def ell(P,c,r): q=(P-c)/r; l=np.linalg.norm(q,axis=1); return (l-1)*min(r)
def cap(P,a,b,ra,rb,sy=1.):
    a=np.array(a,float);b=np.array(b,float); ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab),0,1); q=P-(a+t[:,None]*ab); q=q*[1,1/sy,1]; return np.linalg.norm(q,axis=1)-(ra+(rb-ra)*t)
def mesh(fn,lo,hi,h,cells=((3.0,.62),(1.15,.20)),seed=1,name=None):
    if name and has_mesh(name): return load_mesh(name)
    lo,hi=np.array(lo,float),np.array(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1
    G=np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]) for i in range(3)],indexing='ij'),-1).reshape(-1,3); d=np.empty(len(G))
    for k in range(0,len(G),1000000):
        P=G[k:k+1000000]; d[k:k+1000000]=fn(P)
    near=np.abs(d)<2.0; Q=G[near]; floor=np.clip((Q[:,1]-.2)/1.2,0.12,1)
    for i,(c,a) in enumerate(cells): d[near]+=facet(Q,c,a,seed+i)*floor
    v=d.reshape(n); v[0]=np.maximum(v[0],-9) 
    p,f,_,_=marching_cubes(v,0.,spacing=(h,)*3); p+=lo
    m=trimesh.Trimesh(p,f,process=True); 
    try: m=m.simplify_quadric_decimation(face_count=int(len(f)*.22))
    except Exception as e: print('nodecim',e)
    if name: save_mesh(name,m.vertices.view(np.ndarray),m.faces.view(np.ndarray))
    return np.array(m.vertices),np.array(m.faces)
def fl(P,s=0.): # floor plane w/ gentle bumps, void above
    return -(P[:,1]-(.10*np.sin(P[:,0]*.7+1)+.10*np.sin(P[:,2]*.9+P[:,0]*.3)))
def hall(P):
    d=cap(P,(-14,2.6,0),(3,2.8,0),6.5,5.2,.95)
    d=smin(d,cap(P,(4,3.4,0),(16,3.6,.5),5.6,5.4,1.15),2.)
    d=smin(d,cap(P,(16,3.4,.5),(29.0,2.9,-.3),5.2,4.6,1.1),2.)
    d=np.maximum(d,P[:,0]-34.1)
    return np.maximum(d,fl(P))
def chamber(P):
    d=ell(P,np.array([0,1.8,0]),np.array([5.0,4.6,4.4])); d=smin(d,ell(P,np.array([2.6,1.6,-1.6]),np.array([3.2,3.4,3.0])),1.5)
    return np.maximum(d,fl(P))
if __name__=='__main__':
    import time; t=time.time()
    a=mesh(hall,(-16,-1.5,-9),(36,11.5,9),.13,name='hall.pkl'); print(len(a[1]),time.time()-t)
    c=mesh(chamber,(-7,-1.5,-7),(8,8,7),.10,cells=((1.9,.55),(.8,.2)),seed=9,name='chamber.pkl'); print(len(c[1]),time.time()-t)
    m=trimesh.Trimesh(*c); print('chamber volume',m.volume, m.is_watertight)
