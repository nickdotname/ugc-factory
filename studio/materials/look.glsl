layout(location=0) out vec4 oC; in vec2 uv; uniform vec2 uR; uniform float uT, uS, uBeat; uniform sampler2D gN, gL, gS;
uniform vec3 uCo, uCr, uCu, uCf; uniform float uFl; uniform vec4 uBall; uniform float uRoll;
//MASK
#define PI 3.14159265
#define sat(x) clamp(x,0.,1.)
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,s,-s,c); }
float h2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float h3(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
float n3(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fb(vec2 p){ return n2(p)*.5+n2(p*2.03+7.)*.27+n2(p*4.1+3.)*.15+n2(p*8.3)*.08; }
float fb3(vec3 p){ return n3(p)*.55+n3(p*2.1+5.)*.29+n3(p*4.3)*.16; }
// nearest and second nearest cell in 3D, and the cell's own number
vec3 vor(vec3 x){ vec3 i=floor(x), f=x-i; float a=9., b=9., k=0.; for(int z=-1;z<2;z++) for(int y=-1;y<2;y++) for(int w=-1;w<2;w++){ vec3 g=vec3(w,y,z), c=i+g; vec3 o=vec3(h3(c),h3(c+17.),h3(c+41.)); float d=length(g+o*.9+.05-f); if(d<a){ b=a; a=d; k=h3(c+7.); } else if(d<b) b=d; } return vec3(a,b,k); }
// the way to the nearest cell's middle, and how far the edge between two cells is
vec4 vorv(vec3 x,out float k){ vec3 i=floor(x), f=x-i, w=vec3(0); float a=9., b=9.; k=0.; for(int z=-1;z<2;z++) for(int y=-1;y<2;y++) for(int u=-1;u<2;u++){ vec3 g=vec3(u,y,z), c=i+g; vec3 o=g+vec3(h3(c),h3(c+17.),h3(c+41.))*.9+.05-f; float d=dot(o,o); if(d<a){ b=a; a=d; w=o; k=h3(c+7.); } else if(d<b) b=d; } return vec4(w,sqrt(b)-sqrt(a)); }
vec3 bump(vec3 n,vec3 P,float h,float s){ vec3 x=dFdx(P), y=dFdy(P), a=cross(y,n), b=cross(n,x); float d=dot(x,a); vec3 g=sign(d)*(dFdx(h)*a+dFdy(h)*b); return normalize(abs(d)*n-g*s); }
const vec3 LD=normalize(vec3(-.55,1.,.62));
struct G { vec3 n; float t; vec3 L; float id; float sh, ao, ndv, ex; };
ivec2 IR; 
uniform sampler2D uPho; uniform float uPhoK; vec3 PHO=vec3(0);   // footage (footage.py): a real picture under the paint, and how much of its colour to keep
G at(vec2 px){ ivec2 i=clamp(ivec2(px),ivec2(0),IR-1); if(uPhoK>0.) PHO=texelFetch(uPho,i,0).rgb; vec4 a=texelFetch(gN,i,0), b=texelFetch(gL,i,0), c=texelFetch(gS,i,0); return G(a.xyz,a.w,b.xyz,b.w,c.x,c.y,c.z,c.w); }
vec3 dir(vec2 px){ vec2 s=(px*2.-uR)/uR.y; return normalize(uCf*uFl+uCr*s.x+uCu*s.y); }
// what each part is painted in life; every material bends this to its own stuff
vec3 hex(int c){ return pow(vec3((c>>16)&255,(c>>8)&255,c&255)/255.,vec3(2.2)); }
vec3 part(float id,float ex){
  if(id<1.2) return hex(0xf2b98c); if(id<1.7) return hex(0xe39a72); if(id<2.5) return hex(0x5a3019); if(id<3.1) return hex(0xfffaf0); if(id<3.3) return hex(0x1b1420); if(id<3.8) return vec3(1.);
  if(id<4.5) return hex(0x9a5426); if(id<5.5) return hex(0xfbeecb); if(id<6.5) return hex(0xffc21c); if(id<7.5) return hex(0x2b62b5); if(id<8.5) return ex>.5?hex(0xfff6e4):hex(0xe8362f); if(id<9.5) return hex(0xef9b78); if(id<10.5) return hex(0xf0627a);
  if(id<11.2) return hex(0xffcfae); if(id<11.7) return hex(0xf0ab88); if(id<12.2) return hex(0x7a4522); if(id<12.7) return hex(0xf9b292); if(id<13.5) return hex(0x54141f); if(id<14.5) return hex(0x74893a); if(id<15.5) return hex(0x5b6e2a); if(id<16.5) return hex(0xfffbf2);
  if(id<17.5) return hex(0x2a2b3a); if(id<18.5) return ex>.5?hex(0xffffff):hex(0xf4f1e6); if(id<19.5) return hex(0xd8dbe2);
  if(id<20.5) return hex(0xe8412f); if(id<22.2) return hex(0xffffff); if(id<22.7) return hex(0xb8321f); if(id<23.2) return hex(0xfffdf5); if(id<23.7) return vec3(1.); if(id<24.5) return hex(0x17101c); if(id<25.5) return hex(0x3c0d18); if(id<26.5) return hex(0xfffaf0); if(id<27.5) return hex(0x2a1410);
  if(id<28.2) return hex(0xff8a2a); if(id<28.8) return hex(0xf5b52e); if(id<29.2) return hex(0x8f5cf0); if(id<29.8) return hex(0x43b04a); if(id<30.5) return hex(0x6fd0f5); return vec3(.5); }
vec3 paint(float id,float ex){ vec3 c=part(id,ex); return uPhoK>0.&&id<20.?mix(c,PHO,uPhoK):c; }
vec3 tone(vec3 c){ c=max(c,0.); c=c*(1.+c*.12)/(1.+c*.35); return pow(c*1.16,vec3(1./2.2)); }
// an edge between parts, how sure (0-1), looking w pixels away
float edge(vec2 px,float w,G g){ float e=0.; for(int i=0;i<8;i++){ float a=float(i)*PI/4.; G q=at(px+w*vec2(cos(a),sin(a))); if(floor(q.id)!=floor(g.id)&&!(q.id>=3.&&q.id<3.9&&g.id>=3.&&g.id<3.9)) e+=1.; else if(abs(q.t-g.t)>.22+.02*g.t) e+=1.; } return sat(e/3.); }
float ggx(float nh,float r){ float a=r*r, d=nh*nh*(a*a-1.)+1.; return a*a/(PI*d*d); }
