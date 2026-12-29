// The rings of escape_video.py: every pixel asks which ring it is on and whether that ring's gap is there. float RGB out, 0..1+.
#include <math.h>
#include <stdlib.h>
#define PI 3.14159265358979f
static inline float cl(float x){return x<0?0:x>1?1:x;}
void rings(float*out,const float*rad,const float*ang,int W,int H,float R,float P,int first,int total,const float*gap,const float*half,
           const float*pal,int npal,float dim,float lit,float glow,float hitang,float hit,float hue){
  #pragma omp parallel for schedule(dynamic,16)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    int i=y*W+x;float r=rad[i],a=ang[i],*o=out+3*i;o[0]=o[1]=o[2]=0;
    float u=(r-R)/P;
    if(u<-1.2f)continue;
    // the ring of light round the core
    float e=r-R,rim=expf(-e*e/(2*9.f*9.f));
    if(u>=0){
      int k=(int)u;float f=u-k;int n=first+k;
      if(n<total){
        float d=a-gap[k];d-=2*PI*floorf((d+PI)/(2*PI));
        float s=cl((fabsf(d)-half[k])*r/1.3f+.5f);              // how much of the ring is here
        float w=.36f,t=(f-.5f)/w,body=cl((w-fabsf(f-.5f))*P/1.1f+.5f),round=.62f+.38f*sqrtf(fmaxf(0,1-t*t));
        float edge=expf(-(fabsf(d)-half[k])*r/46.f);             // the cut ends catch the light
        float fall=expf(-(r-R)/520.f),L=dim+lit*(.34f+.95f*fall)+glow*expf(-(r-R)/90.f);
        float h=hitang-a;h-=2*PI*floorf((h+PI)/(2*PI));L+=hit*expf(-h*h/.10f)*expf(-(r-R)/70.f);
        float q=cl((r-R)/900.f)*(npal-1.001f)+hue;q=fmodf(q,npal-1.001f);int j=(int)q;float g=q-j;const float*A=pal+3*j,*B=A+3;
        float m=s*body*round*(L+edge*(.10f+.35f*lit));
        for(int c=0;c<3;c++)o[c]=m*(A[c]*(1-g)+B[c]*g)+m*m*.16f;
      }
    }
    if(rim>.002f){int k=0;float d=a-gap[0];d-=2*PI*floorf((d+PI)/(2*PI));float s=first<total?cl((fabsf(d)-half[0])*r/2.f+.5f):0;
      float h=hitang-a;h-=2*PI*floorf((h+PI)/(2*PI));
      float v=rim*(.10f+.85f*glow+1.5f*hit*expf(-h*h/.10f))*(.16f+.84f*s);(void)k;
      for(int c=0;c<3;c++)o[c]+=v*(.35f+.65f*pal[c]);}
  }
}
