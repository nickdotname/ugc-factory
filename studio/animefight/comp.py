import numpy as np,cv2,OpenEXR
def read(f):
    P={}
    with OpenEXR.File(f) as x:
        for q in x.parts:
            for k,c in q.channels.items(): P[(q.name()+'|' if len(x.parts)>1 else '')+k]=c.pixels
    return P
def show(f):
    p=read(f); return {k:(v.shape,float(np.nanmin(v)),float(np.nanmax(v))) for k,v in p.items()}

def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def srgb(x): x=np.clip(x,0,1); return np.where(x<.0031308,12.92*x,1.055*np.power(x,1/2.4)-.055).astype(np.float32)
def get(p,n):
    for k in p:
        if k.endswith(n): return np.nan_to_num(p[k].astype(np.float32))
    raise KeyError(n)
def layers(f):
    p=read(f); C=get(p,'.Combined'); return dict(a=np.clip(C[...,3],0,1),alb=get(p,'.Emission'),L=get(p,'Diffuse Direct'),N=np.stack([get(p,f'Normal.{x}') for x in 'XYZ'],-1),P=np.stack([get(p,f'Position.{x}') for x in 'XYZ'],-1),id=np.round(get(p,'Material Index.X')).astype(np.int16))
def cel(D,cam,lit=(1.06,1.0,.96),shd=(.36,.36,.66),fog=None,lights=(),line=2.4,scale=1.0):
    """flat colour x two tones, a rim of light, ink where depth, normal or thing changes"""
    a,alb,N,P,I=D['a'],D['alb'],D['N'],D['P'],D['id']; al=np.maximum(a,1e-3)[...,None]; alb=alb/al; L=D['L'][...,1]/al[...,0]
    V=np.asarray(cam,np.float32)-P; Z=np.linalg.norm(V,axis=-1); V/=np.maximum(Z,1e-4)[...,None]; Z=np.where(a>.02,Z,1e3)
    t=ss(.40,.50,L)[...,None]; col=alb*(np.array(shd,np.float32)*(1-t)+np.array(lit,np.float32)*t)
    glow=np.isin(I,(16,26,32,60,61))[...,None]; col=np.where(glow,alb,col)
    for pos,c,R,k in lights:
        d=np.asarray(pos,np.float32)-P; r=np.linalg.norm(d,axis=-1); d/=np.maximum(r,1e-3)[...,None]; q=np.clip((d*N).sum(-1),0,1)*np.clip(1-r/R,0,1)**1.5*k
        q=((ss(.10,.16,q)*.55+ss(.38,.46,q)*.6)*np.where((I>=50)&(I<=52),.38,1))[...,None]; col=col+np.where(glow,0,q)*(alb*.75+.10)*np.array(c,np.float32)
    if fog: f=np.clip((Z-fog[1])/(fog[2]-fog[1]),0,1)[...,None]*fog[3]; col=col*(1-f)+np.array(fog[0],np.float32)*f
    h,w=a.shape; k=max(1,int(round(line*scale/2)))
    def edge(x,k): 
        m=np.zeros((h,w),np.float32)
        for dy,dx in((0,k),(k,0),(k,k),(k,-k)):
            u=np.roll(x,(dy,dx),(0,1)); v=np.roll(x,(-dy,-dx),(0,1)); m=np.maximum(m,np.abs(u+v-2*x) if x.ndim==2 else 0)
        return m
    iz=1/Z; e1=edge(iz,k)/np.maximum(iz,1e-5); E=ss(.035,.09,e1)
    grp=np.where(I<30,I,I); e2=np.zeros((h,w),bool)
    for dy,dx in((0,k),(k,0)): e2|=np.roll(grp,(dy,dx),(0,1))!=np.roll(grp,(-dy,-dx),(0,1))
    e3=np.zeros((h,w),np.float32)
    for dy,dx in((0,k),(k,0)): e3=np.maximum(e3,1-(np.roll(N,(dy,dx),(0,1))*np.roll(N,(-dy,-dx),(0,1))).sum(-1))
    hair=np.isin(I,(12,22,16,26,15,25)); E=np.maximum(E*np.where(hair,.55,1),np.maximum(e2*1.0,ss(.55,.9,e3)*np.where(hair,.0,.9)))
    E=E*np.clip(1.25-Z/60,.25,1)*(a>.02); E=cv2.GaussianBlur(E.astype(np.float32),(0,0),.7*scale)
    ink=alb*.10+np.array((.010,.008,.028),np.float32); col=col*(1-E[...,None])+ink*E[...,None]
    return col,a[...,None],Z,E
