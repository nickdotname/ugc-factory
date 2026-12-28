// The one scene every material draws: two runners, a ball with a face behind them, the words, the ground and each
// material's own props. Pass 1 of 2: finds what each pixel sees and writes it down (normal, depth, part, place on the part).
layout(location=0) out vec4 oN;   // normal, distance
layout(location=1) out vec4 oL;   // place on the part (sticks to it), part id
layout(location=2) out vec4 oS;   // shadow, ambient occlusion, view cosine, extra
in vec2 uv;
uniform vec2 uR; uniform float uT, uS, uBeat;
uniform vec3 uCo, uCr, uCu, uCf; uniform float uFl;              // camera: place, right, up, forward, focal length (half height = 1)
uniform vec3 J[30]; uniform mat3 HD[2], TR[2]; uniform vec3 FD[4];  // joints, heads, chests, feet
uniform vec4 EY[2], MO[2];                                       // look x, y, lid, crossed; mouth open, smile, brow, tongue
uniform vec4 uBall; uniform float uRoll; uniform mat3 uBF; uniform vec4 uBE;
uniform sampler2D uTxt; uniform vec3 uTc, uTr, uTu, uTn; uniform vec2 uTs; uniform float uTd;
uniform sampler2D uCone; uniform float uConeOn;
uniform vec4 uMask[4];
//MASK
#define PI 3.14159265
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,s,-s,c); }
float h1(float n){ return fract(sin(n*127.1+311.7)*43758.5453); }
float h2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y); }
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float cap(vec3 p,vec3 a,vec3 b,float r){ vec3 q=p-a, d=b-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.))-r; }
float cone(vec3 p,vec3 a,vec3 b,float r,float s){ vec3 q=p-a, d=b-a; float h=clamp(dot(q,d)/dot(d,d),0.,1.); return length(q-d*h)-mix(r,s,h); }
float ell(vec3 p,vec3 r){ float k0=length(p/r), k1=length(p/(r*r)); return k0*(k0-1.)/k1; }
float box(vec3 p,vec3 b,float r){ vec3 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r; }
float cyl(vec3 p,float r,float h,float e){ vec2 d=vec2(length(p.xz)-r,abs(p.y)-h)+e; return min(max(d.x,d.y),0.)+length(max(d,0.))-e; }
float tor(vec3 p,float R,float r){ return length(vec2(length(p.xz)-R,p.y))-r; }
void U(inout vec3 r,float d,float id,float part){ if(d<r.x) r=vec3(d,id,part); }

const int CURLS=24;
uniform vec4 uCurl[CURLS];
void chr(vec3 p,int c,inout vec3 r){
  int o=c*15; float b=length(p-J[o+1])-1.42; if(b>.3){ if(b<r.x) r=vec3(b,0,0); return; }
  float P=float(c)*20.; bool D=c==0; vec3 q;
  // legs, shoes
  for(int s=0;s<2;s++){ vec3 h=J[o+9+s*3], k=J[o+10+s*3], f=J[o+11+s*3]; float l=min(cone(p,h,k,.135,.115),cone(p,k,f,.115,.12)); U(r,l,D?7.:17.,P+4.+float(s)*2.+(dot(p-k,f-k)>0.?1.:0.));
    vec3 d=FD[c*2+s], a=f+vec3(0,-.045,0); float sh=smin(cone(p,a-d*.03,a+d*.17,.098,.105),length(p-a-vec3(0,.05,0))-.1,.06); U(r,sh,D?8.:18.,P+8.+float(s)); }
  // chest
  q=(p-J[o+1])*TR[c]; float t=smin(cone(p,J[o],J[o+1],.215,.235),ell(q-vec3(0,.09,0),vec3(.27,.17,.2)),.12);
  U(r,t,D?4.:14.,P+1.);
  if(D){ // wool: a collar and two lapels
    vec3 w=q-vec3(0,.215,.015); float g=.022*sin(q.x*46.)*sin(q.y*46.+1.)*sin(q.z*46.+2.);
    float co=tor(w*vec3(1,1.,1.06),.165,.088); co=smin(co,min(cap(q,vec3(-.13,.17,.15),vec3(-.105,-.16,.215),.056),cap(q,vec3(.13,.17,.15),vec3(.105,-.16,.215),.056)),.05); U(r,co-g,5.,P+1.);
    float hem=tor((p-J[o])*TR[c]-vec3(0,.02,0),.2,.05); U(r,hem-g*.7,5.,P+1.);
  } else { vec3 w=q-vec3(0,.2,.01); float co=tor(w,.135,.05); vec3 k=vec3(abs(q.x)-.075,q.y-.150,q.z-.175); k.xy=rot(-.75)*k.xy; k.yz=rot(.35)*k.yz; co=min(co,box(k,vec3(.035,.085,.020),.018)); U(r,co,15.,P+1.);
    U(r,box(q-vec3(0,.04,.208),vec3(.026,.1,.02),.012),15.,P+1.); }
  // arms, hands
  for(int s=0;s<2;s++){ vec3 h=J[o+3+s*3], k=J[o+4+s*3], f=J[o+5+s*3]; float pr=P+10.+float(s)*2.;
    if(D){ U(r,min(cone(p,h,k,.108,.1),cone(p,k,f,.1,.092)),4.,pr+(dot(p-k,f-k)>0.?1.:0.)); vec3 u=normalize(f-k); vec3 w=p-f+u*.02; float y=dot(w,u); float cu=length(vec2(length(w-u*y)-.078,y))-.047; U(r,cu-.012*sin(p.x*60.)*sin(p.y*60.)*sin(p.z*60.),5.,pr+1.); }
    else { U(r,cone(p,h,mix(h,k,.8),.112,.13),14.,pr); U(r,min(cap(p,h,k,.072),cone(p,k,f,.074,.062)),11.,pr+1.); if(s==0){ vec3 u=normalize(f-k), w=p-f+u*.07; float y=dot(w,u); U(r,length(vec2(length(w-u*y)-.058,y))-.026,19.,pr+1.); } }
    vec3 u=normalize(f-k), hh=f+u*.07; float hd=length(p-hh)-.088; vec3 th=normalize(cross(u,vec3(s==0?1.:-1.,.2,0))+vec3(0,.3,.2)); hd=smin(hd,cap(p,hh,hh+th*.1,.034),.04); hd=smin(hd,cap(p,hh,hh+u*.085,.05),.04); U(r,hd,D?1.:11.,pr+1.); }
  // head
  q=(p-J[o+2])*HD[c]; float hb=length(q-vec3(0,.05,0))-.68; if(hb>.12){ U(r,cap(p,J[o+1]+TR[c]*vec3(0,.2,0),J[o+2],.095),D?1.:11.,P+2.); if(hb<r.x) r=vec3(hb,0,0); return; }
  U(r,cap(p,J[o+1]+TR[c]*vec3(0,.2,0),J[o+2],.095),D?1.:11.,P+2.);
  vec3 m=vec3(abs(q.x),q.yz); float f=smin(ell(q,vec3(.335,.375,.325)),ell(q-vec3(0,-.17,.07),vec3(.23,.2,.23)),.12); f=smin(f,ell(m-vec3(.345,-.03,-.01),vec3(.06,.1,.07)),.03);
  // the mouth: a hole in the face
  float jaw=MO[c].x, sm=MO[c].y; vec2 mm=q.xy-vec2(0,-.175); mm.y-=sm*mm.x*mm.x*4.; float mw=mix(.13,.105,jaw), md=length(mm/vec2(mw,.018+.085*jaw))-1.;
  float hole=md*(.018+.085*jaw)*.8; f=max(f,-max(hole,.12-q.z)); U(r,f,D?1.:11.,P+2.);
  if(jaw>.12) { float in1=max(ell(q-vec3(0,-.17,.07),vec3(.2,.17,.2)),0.); U(r,in1,13.,P+2.); U(r,max(box(q-vec3(0,-.175+.018+.07*jaw,.245),vec3(mw*.72,.025,.03),.012),-hole-.02),16.,P+2.); U(r,ell(q-vec3(0,-.21-.05*jaw,.22),vec3(.07,.035,.07)),10.,P+2.); }
  U(r,smin(ell(q-vec3(0,-.055,.345),D?vec3(.062,.055,.07):vec3(.05,.052,.065)),cap(q,vec3(0,.03,.31),vec3(0,-.05,.35),.03),.04),D?9.:12.5,P+2.);
  float ey=ell(m-vec3(.127,.055,.262),vec3(.102,.122,.085)); U(r,ey,3.,P+2.);
  float by=.215+.05*MO[c].z; U(r,cap(m,vec3(.05,by-.035*MO[c].w,.335),vec3(.2,by+.035*MO[c].w-.01,.275),.03),D?2.:12.,P+2.);
  if(D){ float hr=ell(q-vec3(0,.12,-.07),vec3(.37,.36,.34)); hr=max(hr,-(q.z-.2+max(q.y-.2,0.)*-.55)); for(int i=0;i<CURLS;i++) hr=smin(hr,length(q-uCurl[i].xyz)-uCurl[i].w,.025); U(r,hr,2.,P+2.); }
  else { float hr=ell(q-vec3(0,.1,-.05),vec3(.375,.35,.35)); float fr=q.z-.13-.25*(q.y-.12); hr=max(hr,-(max(-fr,q.y-.2))) ;
    vec3 u=m-vec3(.175,.275,.225); u.xy=rot(.62)*u.xy; hr=smin(hr,ell(u,vec3(.225,.095,.13)),.06);
    u=m-vec3(.315,.09,.12); u.xy=rot(.12)*u.xy; hr=smin(hr,ell(u,vec3(.07,.2,.13)),.05); hr=smin(hr,ell(q-vec3(0,-.1,-.2),vec3(.29,.24,.17)),.08); U(r,hr,12.,P+2.); }
}
void ball(vec3 p,inout vec3 r){ vec3 q=p-uBall.xyz; float R=uBall.w, d=length(q)-R; if(d>.5*R){ if(d-.2<r.x) r=vec3(d-.2,0,0); return; }
#ifdef BALLSHAPE
  d=BALLSHAPE(q,R,d);
#endif
  U(r,d,20.,50.); q=q*uBF/R; vec3 m=vec3(abs(q.x),q.yz);
  float e=ell(m-vec3(.29,.22,.84),vec3(.235,.29,.16)); U(r,e*R,23.,50.);
  float w=cap(m,vec3(.1,.50-.12*uBE.z,.93),vec3(.52,.50+.12*uBE.z,.80),.062); U(r,w*R,27.,50.); }
void words(vec3 p,inout vec3 r){ if(uTd<=0.) return; vec3 q=p-uTc; q=vec3(dot(q,uTr),dot(q,uTu),dot(q,uTn)); vec3 a=abs(q)-vec3(uTs,uTd); float b=length(max(a,0.)); if(b>.06){ if(b<r.x) r=vec3(b,0,0); return; }
  vec2 k=clamp(q.xy/uTs,-1.,1.)*.5+.5; float s=texture(uTxt,k).r; vec2 w=vec2(s+.022,abs(q.z)-uTd+.022); float d=min(max(w.x,w.y),0.)+length(max(w,0.))-.022; U(r,d*.92,22.,60.); }
//WORLD
//PROPS
bool noW=false;                                                  // the words throw no shadow: it only muddies the faces
vec3 map(vec3 p){ vec3 r=vec3(60.,0,0); chr(p,0,r); chr(p,1,r);
#ifndef NOBALL
  ball(p,r);
#endif
  if(!noW) words(p,r);
#ifdef PROPS
  props(p,r);                                                    // the nightly film's things and places (studio/lyricmat)
#endif
#ifdef GWORLD
  gworld(p,r);
#else
  world(p,r);
#endif
  return r; }
float mapd(vec3 p){ return map(p).x; }
vec3 nrm(vec3 p,float t){ float e=.0012+.0006*t; vec2 k=vec2(1,-1); return normalize(k.xyy*mapd(p+k.xyy*e)+k.yyx*mapd(p+k.yyx*e)+k.yxy*mapd(p+k.yxy*e)+k.xxx*mapd(p+k.xxx*e)); }
vec3 limb(vec3 p,vec3 a,vec3 b){ vec3 y=normalize(b-a), x=normalize(cross(y,abs(y.x)>.8?vec3(0,0,1):vec3(1,0,0))), z=cross(x,y), q=p-a; return vec3(dot(q,x),dot(q,y),dot(q,z)); }
//AFTER
const vec3 LD=normalize(vec3(-.55,1.,.62));
void main(){
  vec2 s=(gl_FragCoord.xy*2.-uR)/uR.y; if(maskHide(gl_FragCoord.xy/uR.y*1920.)) discard;
  vec3 rd=normalize(uCf*uFl+uCr*s.x+uCu*s.y), ro=uCo; float t=.6, px=1./(uR.y*uFl); vec3 h=vec3(0);
#ifdef CONE
  px*=1.5; for(int i=0;i<48;i++){ h=map(ro+rd*t); if(h.x<px*t*1.5||t>FAR) break; t+=h.x*.96; } oN=vec4(t-px*t*2.); oL=vec4(0); oS=vec4(0); return;
#else
  t=max(.4,texture(uCone,uv).r-.02); { vec2 e=1.2/vec2(textureSize(uCone,0))*1.4; t=min(t,min(min(texture(uCone,uv+e).r,texture(uCone,uv-e).r),min(texture(uCone,uv+vec2(e.x,-e.y)).r,texture(uCone,uv+vec2(-e.x,e.y)).r))); }
#ifndef XMAIN
  #define MAXI 90
#else
  #define MAXI 1
#endif
  bool hit=false; for(int i=0;i<MAXI;i++){ h=map(ro+rd*t); if(h.x<px*t*.7){ hit=true; break; } if(t>FAR) break; t+=h.x*STEP; }
  if(!hit&&t<FAR&&h.x<.02) hit=true;
#ifdef XMAIN
  xmain(ro,rd,.6); return;
#endif
  if(!hit){ oN=vec4(-rd,FAR+1.); oL=vec4(rd,0); oS=vec4(1,1,1,0); return; }
  { float id0=h.y; for(int i=0;i<2;i++){ vec3 q=map(ro+rd*t); if(q.x<.03){ t+=q.x*.9; h=q; } } }
  vec3 p=ro+rd*t, n=nrm(p,t), L=p; float id=h.y; int part=int(h.z+.5); float ex=0.;
  if(part>=90){ L=p+vec3(0,0,uS); vec3 an=abs(n); if(id<21.||id>=22.) L=an.y>max(an.x,an.z)?L.xzy:an.x>an.z?L.zyx:L; }      // a place is painted flat on whichever side of a thing faces us
#ifdef PROPS
  else if(part>=80) L=propL(p,part-80);
#endif
  else if(id<20.){ int c=part>=20?1:0, o=c*15; part-=c*20; if(part==1){ L=(p-J[o+1])*TR[c]; if(c==0&&id==4.&&L.z>.05&&abs(L.x)<.1) id=6.; }
    else if(part==2) L=(p-J[o+2])*HD[c]; else if(part<8){ int s=(part-4)/2; bool lo=(part&1)==1; L=limb(p,J[o+9+s*3+(lo?1:0)],J[o+10+s*3+(lo?1:0)]); if(lo) L.y+=.36; }
    else if(part<10) { int s=part-8; vec3 z=FD[c*2+s], x=normalize(cross(vec3(0,1,.01),z)), y=cross(z,x), q=p-J[o+11+s*3]; L=vec3(dot(q,x),dot(q,y),dot(q,z)); if(L.y<-.1) ex=1.; }
    else { int s=(part-10)/2; bool lo=(part&1)==1; L=limb(p,J[o+3+s*3+(lo?1:0)],J[o+4+s*3+(lo?1:0)]); if(lo) L.y+=.3; }
    if(id==3.){ vec3 e=L; float sd=sign(e.x); vec4 E=EY[c]; vec2 k=vec2(E.x-sd*E.w,E.y)*vec2(.05,.055); vec2 d=e.xy-vec2(sd*.127,.055)-k; float pr=length(d/vec2(.045,.06)); if(pr<1.) id=length(d-vec2(-.014,.022))<.016?3.5:3.2; if(e.y-.055>.122-.244*E.z) id=c==0?1.5:11.5; } }
  else if(id==20.||id==23.||id==27.){ vec3 q=(p-uBall.xyz)*uBF/uBall.w; L=p-uBall.xyz; L.yz=rot(uRoll)*L.yz; L/=uBall.w;
    if(id==23.){ vec2 k=q.xy-vec2(sign(q.x)*(.29-.10*uBE.w),.22)-uBE.xy*vec2(.09,.11); float pr=length(k/vec2(.1,.13)); if(pr<1.) id=length(k-vec2(-.03,.045))<.036?23.5:24.; }
    else if(id==20.&&q.z>0.){ vec2 m=q.xy-vec2(0,-.30); m.y-=1.1*m.x*m.x; float w=length(m/vec2(.5,.2))-1.; float up=m.y; if(w<0.&&up<.12){ id=25.; float tx=fract(m.x*7.+.5)-.5; if(up>.02&&abs(tx)<.43||up<-.10&&abs(tx)<.43) id=26.; if(abs(w)<.06||abs(up-.12)<.012) id=25.; } } }
  else if(id==22.){ vec3 q=p-uTc; L=vec3(dot(q,uTr),dot(q,uTu),dot(q,uTn)); ex=texture(uTxt,L.xy/uTs*.5+.5).g; if(dot(n,uTn)<.6) id=22.5; }
  else if(id>=21.&&id<22.) { L=p+vec3(0,0,uS); }
  else L=LOCAL(p,h);
  float sh=1., ao=1.;
#ifdef SHADOW
  noW=id<22.||id>=23.; { float q=.03; for(int i=0;i<16;i++){ float d=mapd(p+n*.012+LD*q); sh=min(sh,9.*d/q); q+=clamp(d*.9,.035,.32); if(sh<.01||q>4.5) break; } sh=clamp(sh,0.,1.); sh=sh*sh*(3.-2.*sh); }
#endif
#ifdef AO
  { float a=0., k=1.; for(int i=1;i<4;i++){ float d=.09*float(i); a+=k*(d-mapd(p+n*d)); k*=.6; } ao=clamp(1.-2.4*a,0.,1.); }
#endif
  oN=vec4(n,t); oL=vec4(L,id); oS=vec4(sh,ao,dot(n,-rd),ex);
#endif
}
