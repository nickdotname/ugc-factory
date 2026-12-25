// shared by every world of style factlyric. A world gives: float map(vec3 p) (sets gId when gWant), void mat(...), vec3 sky(vec3 d), vec3 after(...)
in vec2 uv; out vec4 O;
uniform vec2 uR, uJit; uniform float uT, uFov, uRoll; uniform vec3 uCam, uTgt;
uniform sampler2D uWords; uniform vec4 uRowA[6], uRowB[6]; uniform int uRows; uniform vec3 uPanel; uniform float uPanelYaw, uDeep, uFromTop;
#define PI 3.14159265
#define sat(x) clamp(x,0.,1.)
float gId=0., gRough=0.; bool gWant=false, gExact=false; vec3 gQ=vec3(0); float gTag=0.;       // what was hit, the point in its own space, a number of its own
float sq(float x){ return x*x; }                                       // never pow(x,2.): of a negative number it is not a number
float fall(float a,float b,float x){ x=sat((a-x)/(a-b)); return x*x*(3.-2.*x); }      // 1 below b, 0 above a (smoothstep the wrong way round is undefined)
float h11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float h31(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vn(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=p*2.03+vec3(1.7,9.2,3.1); a*=.5; } return s; }
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float smax(float a,float b,float k){ return -smin(-a,-b,k); }
float box(vec3 p,vec3 b,float r){ vec3 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r; }
float cap2(vec3 p,vec3 a,vec3 b,float ra,float rb){ vec3 d=b-a; float t=sat(dot(p-a,d)/max(dot(d,d),1e-6)); return length(p-a-d*t)-mix(ra,rb,t); }
float ell(vec3 p,vec3 r){ float a=length(p/r),b=length(p/(r*r)); return a*(a-1.)/max(b,1e-4); }
mat2 rot(float a){ float c=cos(a),s=sin(a); return mat2(c,s,-s,c); }
void hit(inout float d,float x,float id){ if(x<d){ d=x; if(gWant) gId=id; } }
// the sung words, solid: rows standing on a panel that faces uPanelYaw. id 90 + the row
float words(vec3 p){
  p-=uPanel; p.xz=rot(uPanelYaw)*p.xz; float d=1e3;
  for(int i=0;i<uRows;i++){ vec4 A=uRowA[i],B=uRowB[i]; float s=A.w,up=B.x; if(up<.02) continue;
    vec3 q=p; q.y-=A.z+(1.-up)*(uFromTop>0.?uFromTop:-(A.z+s)); q/=vec3(1./sqrt(B.z),B.z,1.); float hw=B.y/100.*s+.1*s; vec3 e=abs(q)-vec3(hw,.72*s,uDeep*s); float bd=length(max(e,0.)); if(bd>.35*s){ d=min(d,bd*.9); continue; }
    vec2 px=q.xy/s*100.; vec2 t=vec2(px.x/1024.+.5,(px.y+104.)/208.); if(abs(px.x)>511.||abs(px.y)>103.){ d=min(d,bd+.05*s); continue; }
    float v=texture(uWords,vec2(t.x,1.-(A.x+1.-t.y)/ATLAS_N)).r; v=max(v,px.x-A.y); v=v/100.*s; float r=.055*s; vec2 w=vec2(v+r+.004*s,abs(q.z)-uDeep*s+r); float x=length(max(w,0.))+min(max(w.x,w.y),0.)-r; x=max(x,bd)*.8;
    if(x<d){ d=x; if(gWant){ gQ=q/s; gTag=float(i); } } }
  return d; }
void ray(out vec3 o,out vec3 d){ vec2 p=(uv*uR+uJit-.5*uR)/uR.y*2.; float c=cos(uRoll),s=sin(uRoll); p=mat2(c,s,-s,c)*p; o=uCam; vec3 f=normalize(uTgt-uCam),r=normalize(cross(f,vec3(0,1,0))),u=cross(r,f); d=normalize(f*uFov+r*p.x+u*p.y); }
// ---- a surface as the light finds it
struct Mat { vec3 alb; float gloss, rough, sss; vec3 glow, inner; };
float map(vec3 p);
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m);
vec3 sky(vec3 d);                                                       // what a shiny thing mirrors
// for worlds with water (uWater > -90: its level): the surface, what is seen through it, what it mirrors
uniform float uWater, uChop; uniform vec3 uSea;
float sea(vec2 q){ return uWater+uChop*(.055*sin(q.x*1.7+uT*2.3)+.045*sin(q.y*2.1-uT*2.9+q.x*.6)+.03*sin(q.x*4.1-q.y*3.3+uT*4.6)+.05*(vn(vec3(q*1.6,uT*1.3))-.5)); }
