// A blanket: points on a grid held at their distances (position based dynamics), over a heightfield and a body made of capsules.
#include <math.h>
static inline void join(float*a, float*b, float rest, float k, float wa, float wb, int push){ float dx=b[0]-a[0], dy=b[1]-a[1], dz=b[2]-a[2], l=sqrtf(dx*dx+dy*dy+dz*dz)+1e-9f; if(!push&&l<rest) return; float s=k*(l-rest)/l/(wa+wb+1e-9f); a[0]+=dx*s*wa; a[1]+=dy*s*wa; a[2]+=dz*s*wa; b[0]-=dx*s*wb; b[1]-=dy*s*wb; b[2]-=dz*s*wb; }
float dune(float x, float y){ float a=.62f*x+.42f*y+1.1f*sinf(.31f*y+.4f), s=sinf(a), r=.5f+.5f*(s+.28f*sinf(2*a+.5f)); float b=.5f+.5f*sinf(.23f*x-.55f*y+2.f+.8f*sinf(.4f*x)); return .55f*r*r+.38f*b*r; }
// caps: ax ay az bx by bz r  px py pz qx qy qz (where its ends were a step ago, for friction)
void step(float*p, float*q, const float*R, int nx, int ny, const float*caps, int nc, int iters, float g, float damp, float fric){
  int n=nx*ny; 
  for(int i=0;i<n;i++) for(int c=0;c<3;c++){ float v=(p[3*i+c]-q[3*i+c])*damp; q[3*i+c]=p[3*i+c]; p[3*i+c]+=v; if(c==2) p[3*i+2]-=g; }
  #define W(i,j) ((i)==0||(j)==0||(i)==nx-1||(j)==ny-1?0.f:1.f)
  for(int it=0;it<iters;it++){ int f=it&1;
    for(int jj=0;jj<ny;jj++) for(int ii=0;ii<nx;ii++){ int i=f?nx-1-ii:ii, j=f?ny-1-jj:jj, k=j*nx+i; const float*r=R+4*k; float w=W(i,j);
      if(i+1<nx) join(p+3*k,p+3*(k+1),r[0],1.f,w,W(i+1,j),1); if(j+1<ny) join(p+3*k,p+3*(k+nx),r[1],1.f,w,W(i,j+1),1);
      if(i+1<nx&&j+1<ny) join(p+3*k,p+3*(k+nx+1),r[2],.25f,w,W(i+1,j+1),1);
      if(i+6<nx) join(p+3*k,p+3*(k+6),r[0]*6*.985f,.10f,w,W(i+6,j),1); if(j+6<ny) join(p+3*k,p+3*(k+6*nx),r[1]*6*.985f,.10f,w,W(i,j+6),1); }
    if(it%3==2||it==iters-1) for(int j=1;j<ny-1;j++) for(int i=1;i<nx-1;i++){ float*a=p+3*(j*nx+i),*b=q+3*(j*nx+i); 
      for(int c=0;c<nc;c++){ const float*C=caps+13*c; float r=C[6], x=a[0]-C[0],y=a[1]-C[1],z=a[2]-C[2],u=C[3]-C[0],v=C[4]-C[1],w=C[5]-C[2]; float t=(x*u+y*v+z*w)/(u*u+v*v+w*w+1e-9f); t=t<0?0:t>1?1:t; x-=u*t;y-=v*t;z-=w*t; float d=x*x+y*y+z*z; if(d<r*r){ d=sqrtf(d)+1e-6f; if(z<0&&a[2]<r*.3f){ } float s=(r-d)/d; a[0]+=x*s;a[1]+=y*s;a[2]+=z*s;
          float mx=(C[0]-C[7])*(1-t)+(C[3]-C[10])*t,my=(C[1]-C[8])*(1-t)+(C[4]-C[11])*t,mz=(C[2]-C[9])*(1-t)+(C[5]-C[12])*t; float ex=a[0]-b[0]-mx,ey=a[1]-b[1]-my,ez=a[2]-b[2]-mz; a[0]-=ex*fric;a[1]-=ey*fric;a[2]-=ez*fric*.3f; } }
      float h=dune(a[0],a[1])+.02f; if(a[2]<h){ a[2]=h; a[0]-=(a[0]-b[0])*fric; a[1]-=(a[1]-b[1])*fric; } } } }
// seen from above: height, and which bit of blanket is on top
void above(const float*p, int nx, int ny, float x0, float y0, float x1, float y1, float*o, int w, int h){
  for(int i=0;i<w*h;i++){ o[4*i]=-9; } float sx=w/(x1-x0), sy=h/(y1-y0);
  for(int j=0;j+1<ny;j++) for(int i=0;i+1<nx;i++) for(int t=0;t<2;t++){ int k[3]={j*nx+i, t?(j+1)*nx+i+1:j*nx+i+1, t?(j+1)*nx+i:(j+1)*nx+i+1}; float X[3],Y[3],Z[3]; for(int c=0;c<3;c++){ X[c]=(p[3*k[c]]-x0)*sx-.5f; Y[c]=(p[3*k[c]+1]-y0)*sy-.5f; Z[c]=p[3*k[c]+2]; }
    float A=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]); if(fabsf(A)<1e-6f) continue; int a=(int)ceilf(fminf(X[0],fminf(X[1],X[2]))-.01f), b=(int)floorf(fmaxf(X[0],fmaxf(X[1],X[2]))+.01f), c=(int)ceilf(fminf(Y[0],fminf(Y[1],Y[2]))-.01f), d=(int)floorf(fmaxf(Y[0],fmaxf(Y[1],Y[2]))+.01f);
    if(a<0)a=0; if(c<0)c=0; if(b>w-1)b=w-1; if(d>h-1)d=h-1;
    for(int y=c;y<=d;y++) for(int x=a;x<=b;x++){ float u=((x-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(y-Y[0]))/A, v=((X[1]-X[0])*(y-Y[0])-(x-X[0])*(Y[1]-Y[0]))/A; if(u<-.02f||v<-.02f||u+v>1.02f) continue; float z=Z[0]*(1-u-v)+Z[1]*u+Z[2]*v; float*q=o+4*(y*w+x); if(z>q[0]){ q[0]=z; int ii[3]={k[0]%nx,k[1]%nx,k[2]%nx}, jj[3]={k[0]/nx,k[1]/nx,k[2]/nx}; q[1]=(ii[0]*(1-u-v)+ii[1]*u+ii[2]*v)/(nx-1); q[2]=(jj[0]*(1-u-v)+jj[1]*u+jj[2]*v)/(ny-1); } } } }
