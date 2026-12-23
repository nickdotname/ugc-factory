// shared by every shot of style `turn` (studio/turn_video.py): one channel of light, the colour is laid on afterwards. out = light, distance
in vec2 uv; out vec4 O;
uniform vec2 uR, uJit; uniform float uT, uP, uA, uB, uC, uD, uFov, uRoll; uniform vec3 uCam, uTgt; uniform vec3 uJ[16]; uniform vec4 uBead; uniform vec4 uTrail[24]; uniform int uN;
#define PI 3.14159265
#define sat(x) clamp(x,0.,1.)
float h11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float h31(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
vec3 h33(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
float vn(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=p*2.03+vec3(1.7,9.2,3.1); a*=.5; } return s; }
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float box(vec3 p,vec3 b,float r){ vec3 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r; }
float cone2(vec3 p,vec3 a,vec3 b,float ra,float rb){ vec3 d=b-a; float h=sat(dot(p-a,d)/max(dot(d,d),1e-6)); return length(p-a-d*h)-mix(ra,rb,h); }
vec2 sph(vec3 o,vec3 d,vec4 s){ vec3 c=o-s.xyz; float b=dot(c,d),q=b*b-dot(c,c)+s.w*s.w; if(q<0.) return vec2(-1); q=sqrt(q); return vec2(-b-q,-b+q); }
// how near a ray passes to a segment: the glow of a trail
float rayseg(vec3 o,vec3 d,vec3 a,vec3 b,float far){ vec3 u=b-a,w=o-a; float B=dot(d,u),C=dot(u,u),D=dot(d,w),E=dot(u,w),q=C-B*B; float s=q<1e-5?0.:sat((E-B*D)/q); float t=clamp(B*s-D,0.,far); s=sat((E+t*B)/max(C,1e-5)); return length(w+d*t-u*s); }
// the jumper's hem: straight across, a hand's width under the hips
float hem(vec3 p){ vec3 u=normalize(uJ[1]-uJ[0]); return max(cone2(p,mix(uJ[10],uJ[13],.14)+u*.05,mix(uJ[13],uJ[10],.14)+u*.05,.099,.099),-dot(p-uJ[0],u)-.055); }
// a person. joints: 0 hips 1 chest 2 neck 3 head 4-6 left shoulder elbow hand 7-9 right 10-12 left hip knee ankle 13-15 right. metres
float person(vec3 p){
  vec3 c=(uJ[0]+uJ[3])*.5; float far=length(p-c)-1.25; if(far>.4) return far;
  float t=cone2(p,uJ[0],uJ[1],.118,.132); t=smin(t,cone2(p,uJ[4],uJ[7],.056,.056),.10);
  t=smin(t,cone2(p,uJ[1],uJ[2],.112,.072),.07);                                                       // a hoodie: the hood lies thick round the neck
  float a=min(cone2(p,uJ[4],uJ[5],.054,.045),cone2(p,uJ[5],uJ[6],.045,.034)); a=min(a,min(cone2(p,uJ[7],uJ[8],.054,.045),cone2(p,uJ[8],uJ[9],.045,.034))); t=smin(t,a,.05);
  t+=.0012*sin(p.y*88.+4.*sin(p.x*21.+p.z*17.))+.0035*sin(p.y*24.+p.x*13.+4.*sin(p.x*9.-p.z*12.));                                                      // folds
  t=smin(t,hem(p),.03);
  float l=min(cone2(p,uJ[10],uJ[11],.077,.060),cone2(p,uJ[11],uJ[12],.060,.047)); l=min(l,min(cone2(p,uJ[13],uJ[14],.077,.060),cone2(p,uJ[14],uJ[15],.060,.047))); t=smin(t,l,.018);
  vec3 f=normalize(vec3(uC,0,uD)+1e-5);                                                          // the way the feet point
  t=min(t,min(cone2(p,uJ[12]+vec3(0,-.035,0),uJ[12]+f*.15+vec3(0,-.055,0),.052,.04),cone2(p,uJ[15]+vec3(0,-.035,0),uJ[15]+f*.15+vec3(0,-.055,0),.052,.04)));
  t=min(t,min(length(p-uJ[6])-.040,length(p-uJ[9])-.040));
  vec3 q=p-uJ[3]; float hd=length(q*vec3(1.12,.9,1.))-.098; float hr=length((q-vec3(-f.x*.026,.032,-f.z*.026))*vec3(1.,.94,1.))-.112+.020*(vn(p*34.-uJ[3]*34.)-.5); hr=max(hr,dot(q,f)-.052-.55*max(q.y-.045,0.)); hd=min(hd,hr); hd=min(hd,length(q-f*.103-vec3(0,-.012,0))-.013); return min(t,smin(hd,cone2(p,uJ[2],uJ[3],.055,.05),.03)); }
// how light the person is at p: hair, face with two eyes, hands, a pale jumper, dark trousers
float skin(vec3 p){ vec3 f=normalize(vec3(uC,0,uD)+1e-5),q=p-uJ[3]; if(p.y>uJ[2].y+.045&&length(q)<.2){ float a=dot(q,f); vec3 r=q-f*a; float s=dot(r,vec3(-f.z,0,f.x)); if(a>.02&&q.y<.055+.012*sin(s*70.)&&abs(s)<.088){ float e=length(vec2(abs(s)-.034,q.y-.012)*vec2(1.,.8)); return e<.0095||(abs(s)<.020-.2*abs(q.y+.045)&&abs(q.y+.045-s*s*9.)<.0032)?.02:.46; } return .055; }
  if(min(length(p-uJ[6]),length(p-uJ[9]))<.055) return .46; if(min(length(p-uJ[12]),length(p-uJ[15]))<.10||min(length(p-uJ[12]-f*.12),length(p-uJ[15]-f*.12))<.09) return .5;
  float arm=min(cone2(p,uJ[4],uJ[5],.054,.045),min(cone2(p,uJ[5],uJ[6],.045,.034),min(cone2(p,uJ[7],uJ[8],.054,.045),cone2(p,uJ[8],uJ[9],.045,.034))));
  float l0=min(cone2(p,uJ[10],uJ[11],.077,.060),cone2(p,uJ[11],uJ[12],.060,.047)),l1=min(cone2(p,uJ[13],uJ[14],.077,.060),cone2(p,uJ[14],uJ[15],.060,.047)); vec3 u=normalize(uJ[1]-uJ[0]);
  if(arm<min(l0,l1)) return .42; vec3 a=l0<l1?uJ[10]:uJ[13],k=l0<l1?uJ[11]:uJ[14];                      // trousers under the hem, and along a thigh when it is bent forwards
  return dot(p-uJ[0],u)<-.055||(min(l0,l1)<.02&&dot(p-a,normalize(k-a))>.085)?.10:.42; }
void ray(out vec3 o,out vec3 d){ vec2 p=(uv*uR+uJit-.5*uR)/uR.y*2.; float c=cos(uRoll),s=sin(uRoll); p=mat2(c,s,-s,c)*p; o=uCam; vec3 f=normalize(uTgt-uCam),r=normalize(cross(f,vec3(0,1,0))),u=cross(r,f); d=normalize(f*uFov+r*p.x+u*p.y); }
