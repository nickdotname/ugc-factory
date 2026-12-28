import numpy as np, moderngl, trimesh, math
from trimesh.graph import smooth_shade
rng=np.random.default_rng(3)
def V(*a): return np.array(a,float)
def norm(v): v=np.asarray(v,float); return v/np.linalg.norm(v)
def hexc(h): h=h.lstrip('#'); return tuple((int(h[i:i+2],16)/255) for i in (0,2,4))
_oid=[1.0]
def newid(): _oid[0]+=1; return _oid[0]
def boxuv(p,n):
    a=np.argmax(np.abs(n),1); uv=np.empty((len(p),2))
    m=a==0; uv[m]=np.c_[p[m,2],p[m,1]]
    m=a==1; uv[m]=np.c_[p[m,0],p[m,2]]
    m=a==2; uv[m]=np.c_[p[m,0],p[m,1]]
    return uv
class Mesh:
    """pos3 nrm3 uv2 col3 misc4(oid,layer,gloss,emis)"""
    def __init__(s): s.v=[]; s.f=[]; s.n=0
    def add(s,p,f,n=None,uv=None,col=(1,1,1),oid=None,layer=-1,gloss=0,emis=0,uvs=1.0,angle=35,T=None,flip=False):
        p=np.asarray(p,float); f=np.asarray(f,int)
        if flip: f=f[:,::-1]
        if n is None:
            tm=trimesh.Trimesh(p,f,process=True,merge_tex=True,merge_norm=True)
            uv_given=uv is not None
            if uv_given:
                tm=trimesh.Trimesh(p,f,process=False)
                n=tm.vertex_normals
            else:
                sm=smooth_shade(tm,angle=math.radians(angle)); p,f,n=np.array(sm.vertices),np.array(sm.faces),np.array(sm.vertex_normals)
        if uv is None: uv=boxuv(p,n)
        uv=np.asarray(uv,float)*uvs
        if T is not None:
            p=p@T[:3,:3].T+T[:3,3]; n=n@np.linalg.inv(T[:3,:3]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
        if oid is None: oid=newid()
        N=len(p); c=np.broadcast_to(np.asarray(col,float),(N,3))
        a=np.zeros((N,15),'f4'); a[:,0:3]=p; a[:,3:6]=n; a[:,6:8]=uv; a[:,8:11]=c; a[:,11]=oid; a[:,12]=layer; a[:,13]=gloss; a[:,14]=emis
        s.v.append(a); s.f.append((f+s.n).astype('u4')); s.n+=N; return s
    def tm(s,tm,**k): return s.add(tm.vertices,tm.faces,**k)
    def merge(s,o,T=None):
        for a,f in zip(o.arr()[0:1],o.arr()[1:2]):
            a=a.copy()
            if T is not None:
                a[:,:3]=a[:,:3]@T[:3,:3].T+T[:3,3]; n=a[:,3:6]@np.linalg.inv(T[:3,:3]); a[:,3:6]=n/(np.linalg.norm(n,axis=1)[:,None]+1e-9)
            s.v.append(a.astype('f4')); s.f.append(f+s.n); s.n+=len(a)
        return s
    def arr(s): return np.concatenate(s.v),np.concatenate(s.f)
def mat(t=(0,0,0),r=None,s=1.0):
    T=np.eye(4); 
    if r is not None: T[:3,:3]=r
    T[:3,:3]=T[:3,:3]*s; T[:3,3]=t; return T
def rot(axis,ang):
    return trimesh.transformations.rotation_matrix(ang,axis)[:3,:3]
def look_rot(d,up=(0,1,0)):
    """matrix whose +Y maps to d"""
    d=norm(d); u=np.asarray(up,float)
    if abs(d@u)>.98: u=V(1,0,0)
    x=norm(np.cross(u,d)); z=np.cross(x,d); return np.c_[x,d,z]
# ---- primitives
def lathe(prof,seg=48,a0=0,a1=2*math.pi):
    prof=np.asarray(prof,float); th=np.linspace(a0,a1,seg+1); P=[];U=[]
    r,y=prof[:,0],prof[:,1]; L=np.r_[0,np.cumsum(np.hypot(np.diff(r),np.diff(y)))]
    for t in th: P.append(np.c_[r*np.cos(t),y,r*np.sin(t)]); U.append(np.c_[np.full(len(r),t),L])
    k=len(r); F=[]
    for i in range(seg):
        b=i*k; j=np.arange(k-1)
        F.append(np.c_[b+j,b+j+1,b+k+j]); F.append(np.c_[b+j+1,b+k+j+1,b+k+j])
    return np.concatenate(P),np.concatenate(F),np.concatenate(U)
def grid(fn,nu,nv):
    """fn(u,v)->xyz arrays, u,v in 0..1"""
    u,v=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1),indexing='ij')
    P=np.stack(fn(u,v),-1).reshape(-1,3); i,j=np.meshgrid(np.arange(nu),np.arange(nv),indexing='ij'); a=(i*(nv+1)+j).ravel()
    F=np.concatenate([np.c_[a,a+1,a+nv+1],np.c_[a+1,a+nv+2,a+nv+1]]); return P,F,np.c_[u.ravel(),v.ravel()]
def tube(path,r,seg=10,cap=True):
    path=np.asarray(path,float); n=len(path); r=np.broadcast_to(r,(n,))
    t=np.gradient(path,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
    u=V(0,1,0) if abs(t[0][1])<.9 else V(1,0,0); P=[]
    x=norm(np.cross(u,t[0])); th=np.linspace(0,2*math.pi,seg,endpoint=False)
    N=[]
    for i in range(n):
        x=x-t[i]*(x@t[i]); x/=np.linalg.norm(x)+1e-9; y=np.cross(t[i],x)
        d=np.cos(th)[:,None]*x+np.sin(th)[:,None]*y; P.append(path[i]+d*r[i]); N.append(d)
    F=[]; j=np.arange(seg); k=(j+1)%seg
    for i in range(n-1):
        b=i*seg; F.append(np.c_[b+j,b+k,b+seg+j]); F.append(np.c_[b+k,b+seg+k,b+seg+j])
    P=np.concatenate(P);N=np.concatenate(N);F=np.concatenate(F)
    if cap:
        c=len(P); P=np.r_[P,[path[0],path[-1]]]; N=np.r_[N,[-t[0],t[-1]]]
        F=np.r_[F,np.c_[k,j,np.full(seg,c)],np.c_[(n-1)*seg+j,(n-1)*seg+k,np.full(seg,c+1)]]
    return P,F,N
def sweep(prof,path,up=(0,1,0),closed=False):
    """prof: (out,up) pts; path xyz horizontal, out = left-normal"""
    path=np.asarray(path,float); prof=np.asarray(prof,float); t=np.gradient(path,axis=0)
    if closed: t[0]=t[-1]=path[1]-path[-2]
    t/=np.linalg.norm(t,axis=1)[:,None]; o=np.cross(np.asarray(up,float),t)
    P=np.concatenate([path[i]+prof[:,:1]*o[i]+prof[:,1:]*np.asarray(up,float) for i in range(len(path))]); k=len(prof);F=[]
    j=np.arange(k-1)
    for i in range(len(path)-1):
        b=i*k; F.append(np.c_[b+j,b+k+j,b+j+1]); F.append(np.c_[b+j+1,b+k+j,b+k+j+1])
    return P,np.concatenate(F)
def rbox(sx,sy,sz,b=0.0):
    if b<=0: return trimesh.creation.box((sx,sy,sz))
    pts=[]
    for i in (-1,1):
        for j in (-1,1):
            for k in (-1,1):
                c=V(i*sx/2,j*sy/2,k*sz/2)
                for ax in range(3):
                    d=V(-i*b,-j*b,-k*b); d[ax]=0; pts.append(c+d)
    return trimesh.convex.convex_hull(np.array(pts))
# ---- camera
def persp(fov,asp,n,f):
    t=1/math.tan(math.radians(fov)/2); M=np.zeros((4,4)); M[0,0]=t/asp; M[1,1]=t; M[2,2]=(f+n)/(n-f); M[2,3]=2*f*n/(n-f); M[3,2]=-1; return M
def ortho(w,h,n,f):
    M=np.eye(4); M[0,0]=2/w; M[1,1]=2/h; M[2,2]=-2/(f-n); M[2,3]=-(f+n)/(f-n); return M
def lookat(e,t,up=(0,1,0),roll=0):
    e=np.asarray(e,float); f=norm(np.asarray(t,float)-e); s=norm(np.cross(f,up)); u=np.cross(s,f)
    if roll: c,q=math.cos(roll),math.sin(roll); s,u=c*s+q*u,-q*s+c*u
    M=np.eye(4); M[0,:3]=s; M[1,:3]=u; M[2,:3]=-f; M[:3,3]=-M[:3,:3]@e; return M
def b(M): return np.asarray(M,'f4').T.tobytes()

NOISE='''
float h3(vec3 p){p=fract(p*.3183099+vec3(.1,.2,.3));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){return vn(p)*.55+vn(p*2.3+7.)*.3+vn(p*5.1+3.)*.15;}
'''
VS='''#version 330
in vec3 p;in vec3 n;in vec2 uv;in vec3 c;in vec4 m;
uniform mat4 M,VM,P;out vec3 wp,op,wn,col;out vec2 tuv;flat out vec4 ms;out float vz;out vec3 vN;
void main(){vec4 w=M*vec4(p,1);wp=w.xyz;op=p;wn=mat3(M)*n;col=c;tuv=uv;ms=m;vec4 v=VM*w;vz=-v.z;vN=mat3(VM)*wn;gl_Position=P*v;}'''
FS='''#version 330
in vec3 wp,op,wn,col;in vec2 tuv;flat in vec4 ms;in float vz;in vec3 vN;
layout(location=0) out vec4 oC;layout(location=1) out vec4 oN;layout(location=2) out vec2 oI;
uniform sampler2DArray tex;uniform sampler2DShadow sh,ts;
uniform mat4 LM,TF[6];uniform vec3 L,A,eye,ambLo,ambHi,haze,sunC,TP,TC,clipN,rimC;uniform float desat,hazeK,mott,sunOn,oidOff,alphaCut,bright,TR,clipD,tseed,clipOn,stoneY;
'''+NOISE+'''
float shad(vec3 p,vec3 n){vec4 q=LM*vec4(p+n*.05,1);vec3 s=q.xyz/q.w*.5+.5;if(any(lessThan(s,vec3(0)))||any(greaterThan(s,vec3(1))))return 1.;return texture(sh,vec3(s.xy,s.z-.0006));}
float tsh(vec3 p,vec3 n){vec3 d=p+n*.05-TP;vec3 a=abs(d);int f=a.x>a.y&&a.x>a.z?(d.x>0.?0:1):(a.y>a.z?(d.y>0.?2:3):(d.z>0.?4:5));
 vec4 q=TF[f]*vec4(p+n*.05,1);vec3 s=q.xyz/q.w*.5+.5;s.xy=clamp(s.xy,vec2(.001),vec2(.999));vec2 o=vec2(float(f-(f/3)*3),float(f/3));
 return texture(ts,vec3((s.xy+o)/vec2(3.,2.),s.z-.00012));}
void main(){
 if(clipOn>.5&&dot(wp,clipN)>clipD)discard;if(stoneY>-900.){}
 vec3 N=normalize(wn);vec3 Vd=normalize(eye-wp);bool back=dot(N,Vd)<0.;if(back)N=-N;
 vec3 a=col;if(ms.y>=0.){vec4 t;if(ms.y>=100.){vec3 w=pow(abs(N),vec3(6.));w/=w.x+w.y+w.z;float l=ms.y-100.;float u=.16;vec3 q=op*u;
   t=w.x>w.y&&w.x>w.z?texture(tex,vec3(q.zy,l)):(w.y>w.z?texture(tex,vec3(q.xz,l)):texture(tex,vec3(q.xy,l)));}
   else t=texture(tex,vec3(tuv,ms.y));if(t.a<.5&&alphaCut>.5)discard;a*=t.rgb;}
 float em=ms.w;
 if(stoneY>-900.){float e=wp.y+(fbm(op*5.)-.5)*.35-stoneY;if(e<0.){vec3 w=abs(N);vec4 t=w.x>w.z?texture(tex,vec3(op.zy*.8,0.)):texture(tex,vec3(op.xy*.8,0.));a=vec3(.70,.72,.78)*t.rgb;}else if(e<.035)a=vec3(1.6,1.7,1.8);}
 if(em<.5&&ms.y>-1.5){float f=fbm(op*mott);a*=mix(.92,1.04,smoothstep(.44,.51,f));a*=mix(1.,.955,smoothstep(.60,.63,fbm(op*mott*2.7+9.)));
  a*=mix(1.,.90,step(.84,vn(op*mott*24.)));}
 vec3 a0=mix(a,vec3(dot(a,vec3(.35,.5,.15)))*1.05,desat*((ms.y>=100.||ms.y==1.)?1.:.30));vec3 c=a0*mix(ambLo,ambHi,smoothstep(.0,.04,dot(N,A)));c*=mix(1.,.82,smoothstep(-.45,-.5,dot(N,A)));
 if(sunOn>.5){float k=dot(N,L);float s=smoothstep(.0,.035,k)*smoothstep(.35,.65,shad(wp,N));c=mix(c,a*sunC*mix(.9,1.06,smoothstep(.6,.63,k)),s);}
 if(TR>0.){vec3 d=TP-wp;float r=length(d);vec3 l=d/r;float w=(fbm(wp*.9+tseed)-.5)*1.1;float q=r/TR+w*.22;
  float k=dot(N,l);float s=smoothstep(.0,.05,k)*smoothstep(.35,.65,tsh(wp,N));
  float lev=1.12*smoothstep(.36,.33,q)+.30*0.;lev=q<.99?(mix(.0,.42,smoothstep(1.,.97,q))+.30*smoothstep(.66,.63,q)+.34*smoothstep(.34,.31,q)):0.;
  vec3 tc=mix(TC*vec3(1.,.72,.55),TC,clamp(lev,0.,1.));c=mix(c,max(c,mix(a,a0,.6)*tc*lev*1.25),s);}
 if(ms.z>0.){vec3 R=reflect(-Vd,N);vec3 l=TR>0.?normalize(TP-wp):L;float sp=dot(R,l);c=mix(c,vec3(1.,.95,.85),smoothstep(1.-.10*ms.z,1.-.085*ms.z,sp)*.75);
   float fr=1.-max(dot(N,Vd),0.);c+=rimC*.5*smoothstep(.66,.70,fr)*min(ms.z,1.);}
 if(em>.5&&em<2.5){float f=max(dot(N,Vd),0.);c=a*(em>1.5?1.:mix(.74,1.,smoothstep(.40,.46,dot(N,normalize(Vd+vec3(.0,.9,.2)))*.8)));if(em<1.5)c=mix(c,vec3(1),.85*smoothstep(.93,.95,dot(N,normalize(Vd+vec3(.0,1.0,.15)))));}
 c=mix(c,haze,em>.5?0.:clamp(1.-exp(-vz*hazeK),0.,.7));
 oC=vec4(c*bright,1);oN=vec4(normalize(back?-vN:vN),vz);oI=vec2(ms.x+oidOff,em);
}'''
SVS='''#version 330
in vec3 p;uniform mat4 M,LM;void main(){gl_Position=LM*M*vec4(p,1);}'''
SFS='''#version 330
out vec4 o;void main(){o=vec4(1);}'''
QVS='''#version 330
in vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}'''
CFS='''#version 330
in vec2 uv;out vec4 o;uniform sampler2D C,N,I;uniform vec2 px;uniform float lw,ds,fade;uniform vec3 ink;uniform vec3 bgA,bgB;
'''+NOISE+'''
void main(){
 vec2 w=(vec2(vn(vec3(uv*vec2(160,90),1.)),vn(vec3(uv*vec2(160,90),5.)))-.5)*px*1.6;
 vec2 u=uv+w;vec4 n0=texture(N,u);float z0=n0.w;vec2 i0=texture(I,u).rg;float zz=z0<=0.?1e3:z0;
 float e=0.;float t=lw*clamp(ds/zz,.55,1.25);
 float eo=0.,en=0.;
 for(int k=0;k<8;k++){float a=float(k)*.7853982;vec2 d=vec2(cos(a),sin(a));
  vec2 q=u+d*px*t;vec4 n1=texture(N,q);float z1=n1.w<=0.?1e3:n1.w;float i1=texture(I,q).r;
  if(abs(i1-i0.r)>.5)eo+=1.;
  vec2 q2=u+d*px*t*.62;vec4 n2=texture(N,q2);float i2=texture(I,q2).r;
  if(abs(i2-i0.r)<.5&&n2.w>0.&&z0>0.){en+=step(dot(n0.xyz,n2.xyz),.80);
   vec2 q3=u-d*px*t*.62;vec4 n3=texture(N,q3);if(abs(n2.w+n3.w-2.*z0)>.035*z0*(.3+max(0.,1.-n0.z)))en+=.6;}}
 e=max(smoothstep(.5,2.,eo),smoothstep(.9,2.2,en)*.85);
 vec3 c=texture(C,uv).rgb;if(texture(N,uv).w<=0.)c=mix(bgA,bgB,uv.y);
 float f=mix(1.,.45,clamp((zz-fade)/(fade*3.),0.,1.));
 vec3 lc=mix(ink,c*.22,.45);
 o=vec4(mix(c,lc,e*f),1);
}'''
OVS='''#version 330
in vec3 p;in vec4 c;uniform mat4 VP,VM;out vec4 col;out float vz;void main(){vec4 v=VM*vec4(p,1);vz=-v.z;col=c;gl_Position=VP*vec4(p,1);}'''
OFS='''#version 330
in vec4 col;in float vz;out vec4 o;uniform sampler2D N;uniform vec2 px;void main(){float z=texture(N,gl_FragCoord.xy*px).w;if(z>0.&&vz>z)discard;o=col;}'''
DFS='''#version 330
in vec2 uv;out vec4 o;uniform sampler2D C;uniform vec2 px;uniform float vig,seed;
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){vec3 c=texture(C,uv).rgb;vec2 q=uv-.5;c*=1.-vig*smoothstep(.35,.85,length(q*vec2(1.1,1.)));o=vec4(c,1);}'''
class Obj:
    def __init__(s,R,mesh,cast=True,M=None,dyn=False,sunmask=False,alpha=False,hide=False):
        v,f=mesh.arr(); s.R=R; c=R.ctx; s.vb=c.buffer(v.astype('f4').tobytes(),dynamic=dyn); s.ib=c.buffer(f.astype('u4').tobytes())
        fm=[(s.vb,'3f 3f 2f 3f 4f','p','n','uv','c','m')]; s.va=c.vertex_array(R.gp,fm,s.ib)
        s.sv=c.vertex_array(R.sp,[(s.vb,'3f 48x','p')],s.ib); s.M=np.eye(4) if M is None else M; s.cast=cast; s.sunmask=sunmask; s.alpha=alpha; s.vis=not hide; s.oo=0.; s.clip=False; s.stone=-1000.
def release(o):
    for x in (o.va,o.sv,o.vb,o.ib): x.release()
class Renderer:
    def __init__(s,W,H,ss=2,shadow=4096,tsize=1536):
        s.W,s.H,s.ss=W,H,ss; c=s.ctx=moderngl.create_context(standalone=True,backend='egl'); w,h=W*ss,H*ss; s.w,s.h=w,h
        s.gp=c.program(vertex_shader=VS,fragment_shader=FS); s.sp=c.program(vertex_shader=SVS,fragment_shader=SFS)
        s.cp=c.program(vertex_shader=QVS,fragment_shader=CFS); s.op=c.program(vertex_shader=OVS,fragment_shader=OFS); s.dp=c.program(vertex_shader=QVS,fragment_shader=DFS)
        s.tC=c.texture((w,h),4); s.tN=c.texture((w,h),4,dtype='f2'); s.tI=c.texture((w,h),2,dtype='f4')
        for t in (s.tN,s.tI): t.filter=(moderngl.NEAREST,)*2
        for t in (s.tC,s.tN,s.tI): t.repeat_x=t.repeat_y=False
        s.gb=c.framebuffer([s.tC,s.tN,s.tI],c.depth_renderbuffer((w,h)))
        s.tE=c.texture((w,h),4); s.eb=c.framebuffer([s.tE]); s.out=c.framebuffer([c.texture((W,H),4)])
        s.tE.filter=(moderngl.LINEAR,)*2
        s.S=shadow; s.sd=c.depth_texture((shadow,)*2); s.sb=c.framebuffer(depth_attachment=s.sd)
        s.TS=tsize; s.s2=c.depth_texture((tsize*3,tsize*2)); s.s2b=c.framebuffer(depth_attachment=s.s2)
        for d in (s.sd,s.s2): d.compare_func='<='; d.repeat_x=d.repeat_y=False
        q=c.buffer(np.array([-1,-1,3,-1,-1,3],'f4').tobytes()); s.qc=c.vertex_array(s.cp,[(q,'2f','p')]); s.qd=c.vertex_array(s.dp,[(q,'2f','p')])
        s.objs=[]; s.set_light()
        s.ovb=c.buffer(reserve=28*400000,dynamic=True); s.ova=c.vertex_array(s.op,[(s.ovb,'3f 4f','p','c')])
        s.par=dict(desat=0.,ambLo=(.16,.22,.36),ambHi=(.24,.36,.50),haze=(.10,.22,.34),hazeK=.012,sunC=(1.25,1.15,.95),TC=(1.35,1.0,.62),TR=0.,TP=(0,2,0),tseed=0.,A=(.2,.9,.35),clipN=(0,0,1),clipD=1e6,rimC=(.3,.6,.7),lw=1.75,ds=14.,fade=45.,ink=(.10,.06,.10),bgA=(.1,.1,.1),bgB=(.1,.1,.1),vig=.25,mott=.35,bright=1.)
    def textures(s,arrs):
        n=arrs[0].shape[0]; s.tex=s.ctx.texture_array((n,n,len(arrs)),4,b''.join(np.flipud(a).astype('u1').tobytes() for a in arrs)); s.tex.build_mipmaps(); s.tex.anisotropy=8.; s.tex.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
    def set_light(s,L=(.35,.9,.45),S=(.5,.7,.3),center=(0,8,0),size=80):
        s.L=norm(L); s.Sd=norm(S); c=np.asarray(center,float)
        s.LM=ortho(size,size,.1,size*3)@lookat(c+s.L*size*1.5,c,(0,0,1) if abs(s.L[1])>.95 else (0,1,0)); s.SM=ortho(size,size,.1,size*3)@lookat(c+s.Sd*size*1.5,c)
    def add(s,mesh,**k): o=Obj(s,mesh,**k); s.objs.append(o); return o
    def render(s,VMt,P,eye,extra=(),overlay=None,sun=True,**kw):
        c=s.ctx; pr={**s.par,**kw}; objs=[o for o in list(s.objs)+list(extra) if o.vis]
        c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.BLEND|moderngl.CULL_FACE)
        if sun:
            s.sb.use(); s.sb.clear(depth=1.); s.sp['LM'].write(b(s.LM))
            for o in objs:
                if o.cast: s.sp['M'].write(b(o.M)); o.sv.render()
        TF=[]
        if pr['TR']>0:
            tp=np.asarray(pr['TP'],float); s.s2b.use(); s.s2b.clear(depth=1.); n=s.TS
            for i,(d,u) in enumerate((((1,0,0),(0,1,0)),((-1,0,0),(0,1,0)),((0,1,0),(0,0,1)),((0,-1,0),(0,0,1)),((0,0,1),(0,1,0)),((0,0,-1),(0,1,0)))):
                m=persp(90,1,.06,120)@lookat(tp,tp+V(*d),u); TF.append(m); s.s2b.viewport=((i%3)*n,(i//3)*n,n,n); s.sp['LM'].write(b(m))
                for o in objs:
                    if o.cast and not o.sunmask: s.sp['M'].write(b(o.M)); o.sv.render()
            s.s2b.viewport=(0,0,3*n,2*n)
        else: TF=[np.eye(4)]*6
        s.gb.use(); s.gb.clear(0,0,0,0,1.); g=s.gp
        s.tex.use(0); s.sd.use(1); s.s2.use(3); g['tex']=0; g['sh']=1; g['ts']=3; g['TF'].write(bytes().join([b(m) for m in TF]))
        g['VM'].write(b(VMt)); g['P'].write(b(P)); g['LM'].write(b(s.LM)); g['L']=tuple(s.L); g['eye']=tuple(eye)
        for k in ('desat','ambLo','ambHi','haze','hazeK','sunC','mott','bright','TC','TR','TP','tseed','clipN','clipD','rimC'): g[k]=pr[k]
        g['A']=tuple(norm(pr['A']))
        g['sunOn']=1. if sun else 0.
        for o in objs: g['M'].write(b(o.M)); g['oidOff']=o.oo; g['alphaCut']=1. if o.alpha else 0.; g['clipOn']=1. if o.clip else 0.; g['stoneY']=o.stone; o.va.render()
        c.disable(moderngl.DEPTH_TEST); s.eb.use(); s.tC.use(0); s.tN.use(1); s.tI.use(2); q=s.cp; q['C']=0; q['N']=1; q['I']=2; q['px']=(1/s.w,1/s.h)
        q['lw']=pr['lw']*s.w/3840*1.0*(1); 
        for k in ('ds','fade','ink','bgA','bgB'): q[k]=pr[k]
        s.qc.render()
        if overlay is not None and len(overlay):
            c.enable(moderngl.BLEND); c.blend_func=moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA
            d=np.asarray(overlay,'f4'); s.ovb.write(d.tobytes()); s.op['VP'].write(b(P@VMt)); s.op['VM'].write(b(VMt)); s.tN.use(1); s.op['N']=1; s.op['px']=(1/s.w,1/s.h); s.ova.render(vertices=len(d)); c.disable(moderngl.BLEND)
        s.out.use(); s.tE.use(0); s.dp['C']=0; s.dp['vig']=pr['vig']; s.qd.render()
        return np.flipud(np.frombuffer(s.out.read(components=3),'u1').reshape(s.H,s.W,3))
