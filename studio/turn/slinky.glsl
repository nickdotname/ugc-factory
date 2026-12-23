// a steel slinky, close enough to see the wire, and the supermarket it turns out to be hanging in. uS its bottom ring, uL its stretch, uF how many turns the news has not reached
uniform vec3 uS,uCart; uniform float uL,uF,uLit,uFlick; uniform vec4 uM; uniform vec2 uBend; float W;
const float N=40.,RR=.034,CP=.0023;
float yn(float n){ return uL*(n/N)*(n/N)+CP*n; }
float inv(float y){ float H=yn(uF); if(y>H) return uF+(y-H)/CP; float a=uL/(N*N); return a<1e-7?y/CP:(-CP+sqrt(max(CP*CP+4.*a*y,0.)))/(2.*a); }
float strand(float n){ return n>uF?yn(uF)+CP*(n-uF):yn(n); }
float coil(vec3 p){ p-=uS; float y0=p.y; p.xz-=uBend*y0*y0; float top=strand(N); float bd=max(length(p.xz)-.045,max(-p.y-.01,p.y-top-.01)); if(bd>.03) return bd; float th=fract(atan(p.z,p.x)/(2.*PI)),r=length(p.xz)-RR; float n=inv(max(p.y,0.)),k=floor(n-th+.5),d=1e3;
  for(int i=-1;i<2;i++){ float m=clamp(k+float(i)+th,th,N-1.+th); float s=m<uF?(2.*uL*m/(N*N)+CP)/(2.*PI*RR):CP/(2.*PI*RR); vec2 q=vec2(r,(p.y-strand(m))/sqrt(1.+s*s)); q=abs(q)-vec2(.0021,.0006); d=min(d,length(max(q,0.))+min(max(q.x,q.y),0.)-.00035); } return d*.75; }
void put(inout float r,float d,float m){ if(d<r){ r=d; W=m; } }
float cart(vec3 p){ p-=uCart; float bd=box(p-vec3(0,.55,0),vec3(.42,.62,.75),0.); if(bd>.15) return bd; float R=1e3; vec3 q=p-vec3(0,.72,-.08); float ta=.86+.22*(q.y+.2); vec3 b=vec3(.27*ta,.20,.42*ta); float sh=abs(box(q,b,.02))-.004; sh=max(sh,q.y-.19); vec3 g=abs(fract(q/vec3(.045,.05,.045)+.5)-.5)*vec3(.045,.05,.045); float wx=abs(abs(q.x)-b.x)<.02?min(g.z,g.y):(abs(abs(q.z)-b.z)<.02?min(g.x,g.y):min(g.x,g.z)); R=max(sh,wx-.0035);
  R=min(R,cone2(vec3(abs(p.x),p.yz),vec3(0,1.0,.50),vec3(.27,1.0,.50),.017,.017)); vec3 a=vec3(abs(p.x),p.yz); R=min(R,cone2(a,vec3(.26,1.0,.50),vec3(.25,.55,.36),.011,.011)); R=min(R,cone2(a,vec3(.25,.55,.36),vec3(.25,.16,.40),.012,.012)); R=min(R,cone2(a,vec3(.25,.16,.40),vec3(.19,.16,-.46),.013,.013)); R=min(R,cone2(a,vec3(0,.17,.40),vec3(.25,.17,.40),.012,.012)); R=min(R,cone2(a,vec3(.19,.16,-.44),vec3(.24,.53,-.40),.011,.011));
  vec3 w=vec3(a.x-.22,p.y-.055,abs(p.z+.03)-.40); R=min(R,max(length(w.yz)-.055,abs(w.x)-.013)); return R*.8; }
vec4 bx(vec3 p,float sd,out vec2 c){ float lv=clamp(floor((p.y-.12)/.40),0.,4.); float z=p.z+h11(lv*7.+sd*13.)*3.; c=vec2(floor(z/.215),lv+sd*9.); float h=h21(c); return vec4(p.y-.12-lv*.40,(fract(z/.215)-.5)*.215,.115+.050*h,h); }
float map(vec3 p){ float R=p.y; W=1.; put(R,coil(p),2.); if(uM.w<.003) return R;
  put(R,3.05-p.y,3.); put(R,2.3-abs(p.x),3.); float sd=sign(p.x),x=1.20-abs(p.x);                    // two runs of shelves, 2.2 m high, their fronts at x = 1.2
  if(x>.30||p.y>2.35) put(R,x>0.?length(vec2(x,max(p.y-2.2,0.))):p.y-2.2,4.);
  else { float l=p.y-.105-min(floor((p.y-.105)/.40+.5),5.)*.40; put(R,box(vec3(x+.24,l,0.),vec3(.24,.013,900.),.002),4.); put(R,x+.46,4.); put(R,box(vec3(x+.0,l+.004,0.),vec3(.010,.027,900.),.002),4.); put(R,box(vec3(x+.24,p.y-2.16,0.),vec3(.24,.04,900.),.004),4.);
    if(p.y>.1&&p.y<2.12){ vec2 c; vec4 b=bx(p,sd,c); float d=b.w>.94?x+.40:box(vec3(x+.17+.06*fract(b.w*7.),b.x-b.z,b.y),vec3(.13,b.z,.094),.006); put(R,min(d,max(.107-abs(b.y),.004)+max(x,0.)),5.); if(R>d-1e-5) W=5.; } }
  float tz=p.z-floor(p.z/2.4+.5)*2.4; put(R,box(vec3(p.x,p.y-2.92,tz),vec3(.10,.035,.62),.01),6.);
  put(R,cart(p),7.); float g=person(p); put(R,g*.85,8.); return R; }
vec3 nor(vec3 p,float e0){ vec2 e=vec2(1,-1)*e0; return normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); }
float tube(float k){ float z=k*2.4; float on=smoothstep(uLit,uLit-1.2,abs(z-uS.z)); return on*(k==-2.?uFlick:1.); }
// what the steel sees: a soft box, a runway at night, a road at night, tubes
float env(vec3 d,vec3 p){ float a=atan(d.x,-d.z),v=0.; v+=uM.x*(1.7*smoothstep(.30,.06,abs(a-1.0-.25*sin(uT*.5)))*smoothstep(1.2,.2,abs(d.y))+.55*smoothstep(.16,.05,abs(a+1.35))+.05+.25*sat(d.y));
  if(uM.y>0.){ float c=a*7.+uT*.35; v+=uM.y*(.05+.9*smoothstep(.22,.10,abs(fract(c)-.5))*smoothstep(.30,.10,abs(d.y-.05))+.5*smoothstep(.12,.02,abs(d.y-.45))); }
  if(uM.z>0.){ float c=a*1.3+uT*1.9; v+=uM.z*(.03+2.3*pow(sat(cos(c*2.*PI*.5)),26.)*smoothstep(1.1,.0,abs(d.y-.3))); }
  if(uM.w>0.){ float t=(2.9-p.y)/max(d.y,.04); vec3 q=p+d*t; float k=floor(q.z/2.4+.5); float tz=abs(q.z-k*2.4); v+=uM.w*(.10+.12*sat(d.y)+(d.y>0.?1.:0.)*2.6*tube(k)*smoothstep(.30,.10,abs(q.x))*smoothstep(.75,.55,tz)); } return v; }
float back(vec3 d){ float a=atan(d.x,-d.z),v=.012+.02*sat(1.-abs(d.y)*2.); if(uM.y>0.) for(int k=0;k<3;k++){ float n=9.+5.*float(k),c=a*n/PI+uT*(.12+.07*float(k)); vec2 q=vec2(fract(c)-.5,(d.y-.02-.13*float(k)+.05*h11(floor(c)+float(k)*9.))*n/PI); v+=uM.y*(.16+.20*h11(floor(c)*3.+float(k)))*smoothstep(.26,.21,length(q)); }
  if(uM.z>0.) for(int k=0;k<3;k++){ float n=6.+4.*float(k),c=a*n/PI+uT*(1.1+.6*float(k)); vec2 q=vec2((fract(c)-.5)*.55,(d.y-.10-.17*float(k)*h11(floor(c)+4.))*n/PI); v+=uM.z*.42*smoothstep(.24,.18,length(q)); } return v; }
float light(vec3 p,vec3 n){ float L=0.; float k0=floor(p.z/2.4+.5); for(int i=-2;i<3;i++){ float k=k0+float(i); vec3 l=vec3(0,2.88,k*2.4+clamp(p.z-k*2.4,-.55,.55))-p; float r2=dot(l,l); l/=sqrt(r2); L+=tube(k)*sat(dot(n,l)*.85+.15)*sat(l.y)*1.5/(.5+r2); } return L; }
float shade(vec3 p,vec3 d,float t,float m,bool second){ vec3 n=nor(p,max(.00025,.0008*t)); float ao=1.; if(!second){ ao=sat(map(p+n*.05)/.05)*.5+sat(map(p+n*.18)/.18)*.5; ao=.25+.75*ao; } float L=light(p,n)*uM.w*ao; float fr=pow(1.-sat(-dot(n,d)),4.);
  if(m<1.5) return (.30+.05*step(.985,max(fract(p.x/.6),fract(p.z/.6))))*L+.008*uM.x+.02*(uM.y+uM.z);
  if(m<2.5){ vec3 r=reflect(d,n); return (.10+.95*env(r,p))*(.72+.28*ao)+.35*fr*env(d,p); }
  if(m<3.5) return .5*L+.05*uM.w; if(m<4.5) return .55*L+.02;
  if(m<5.5){ float sd=sign(p.x); vec2 c; vec4 b=bx(p,sd,c); vec2 q=vec2(b.y/.092,b.x/b.z-1.); float h=b.w,h2=h21(c+7.); float a=.16+.55*h2; float pic=smoothstep(.62,.58,length((q-vec2(0,-.25))*vec2(1.,1.25))); a=mix(a,.85-.6*h2,pic); a=mix(a,h2>.5?.08:.95,step(abs(q.y-.62+.10*q.x*(h-.5)),.17)*step(abs(q.x),.78)); a=mix(a,.9,pic*step(length((q-vec2(0,-.35))*vec2(1.,2.)),.38)); a*=.8+.2*step(abs(q.x),.95); return a*L*.95+.18*fr*L; }
  if(m<6.5){ float k=floor(p.z/2.4+.5); return .05*uM.w+3.4*tube(k)*step(p.y,2.96); }
  if(m<7.5){ return .12*L+.55*env(reflect(d,n),p); }
  return (p.y>uJ[2].y+.03?.24:p.y>uJ[0].y-.06?.42:.13)*(L*1.15+.02)+.20*fr*(L+.1); }
float march(vec3 o,vec3 d,float t,float far,int n,float e){ for(int i=0;i<n;i++){ float h=map(o+d*t); if(h<e*(.12+t)) return t; t+=h*.93; if(t>far) break; } return -1.; }
void main(){ vec3 o,d; ray(o,d); float t=march(o,d,.01,26.,130,.0006),L; if(t<0.){ t=26.; L=uM.w>.5?.55*uM.w*tube(floor(o.z/2.4+sign(d.z)*10.)):back(d); }
  else { vec3 p=o+d*t; map(p); float m=W; L=shade(p,d,t,m,false); if(m<1.5){ vec3 r=reflect(d,vec3(0,1,0)); r=normalize(r+.012*(h33(floor(p*900.))-.5)); float f=.10+.75*pow(1.-sat(-d.y),4.); float s=march(p,r,.01,14.,60,.002); float q; if(s<0.) q=uM.w>.5?.4*uM.w:back(r); else { vec3 g=p+r*s; map(g); q=shade(g,r,s+t,W,true); } L+=f*q; } if(uM.w>0.) L=mix(L,.42*uM.w,1.-exp(-t*t*.0022)); }
  if(uBead.w>0.){ vec3 b=uBead.xyz-o; float tb=dot(b,d); float rb=length(b-d*tb); if(tb<t+.12) L+=uBead.w*(.00005/(rb*rb+.000012)+.0009/(rb+.012)); for(int i=0;i+1<uN;i++) { float k=1.-float(i)/float(uN),r=rayseg(o,d,uTrail[i].xyz,uTrail[i+1].xyz,t+.12); L+=uBead.w*k*.000022/(r*r+.00002); } }
  O=vec4(L,t,0,1); }
