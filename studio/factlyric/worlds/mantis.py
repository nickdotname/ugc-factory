"""`mantis`: a steakhouse with red curtains, a row of tables without an end, a man with a bow tie at every one. She bites one head off, takes a beetle home
past all the others and sits down three tables on: the last frame is the first. Nothing gory: a neat green neck, and the body keeps its manners."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 180
#define STRIDE .84
const float P=7., FL=-2.3;
uniform vec4 uHer, uHerA, uHerB, uHerN, uHerW, uHim, uHimA, uHimW, uBug, uPlat, uGaze; uniform float uAct, uGone, uHeadS, uBugPh, uSpot, uHold, uBite;
// one mantis: where its hip is, which way it faces (+1 right), its size, how far it leans, its wrists (near and far), the head: turned to us, nodding, on the side, its size
struct Man { vec3 p; float f,s,lean; vec3 wn,wf; float hy,hp,hr,hs,jaw,lid,puff,walk,step_,fl,fx,fz; };
float lids(vec3 q,vec3 r,float up){ vec3 u=q/r; float s=abs(length(u)-1.10)-.07; return smax(s,-dot(u,vec3(0,cos(up),-sin(up))),.08)*min(r.x,r.y); }
void put(inout float d,float x,float s,float id){ x*=s; if(x<d){ d=x; if(gWant) gId=id; } }
float bow(vec3 o){ vec3 a=vec3(abs(o.x),o.y,o.z*1.7); float x=cap2(a,vec3(.03,0,0),vec3(.185,.055,0),.03,.075); x=smin(x,cap2(a,vec3(.03,0,0),vec3(.185,-.055,0),.03,.075),.05); return min(x*.6,length(o)-.062); }
void mantis(vec3 p,Man M,float base,inout float d){
  vec3 q=(p-M.p)/M.s; q.x*=M.f; float b=length(q-vec3(.1+.4*M.lean,.35,0))-2.35; if(b>.4&&(!gExact||b>1.4)){ d=min(d,b*M.s); return; }
  float s=M.s,sg=q.z<0.?-1.:1.; vec3 a=vec3(q.xy,abs(q.z)); vec3 N=vec3(.15+.9*M.lean,1.32-.28*M.lean,0),S=N*.74;
  float x=cap2(q,vec3(0),N,.19,.105); x=smin(x,length(a-S-vec3(0,0,.07))-.135,.12);
  vec3 g=q-vec3(-.56,-.26,0); g.xy=rot(.50)*g.xy; float ab=ell(g,vec3(.74,.29,.28))+.012*sin(g.x*24.); x=smin(x,ab*.9,.14); put(d,x*.95,s,base+1.);
  put(d,ell(g-vec3(-.08,.15,0),vec3(.80,.21,.25))*.9,s,base+6.);
  for(int j=0;j<2;j++){ float ph=M.walk+float(j)*1.7+(sg<0.?PI:0.); vec3 h=vec3(-.06+.10*float(j),-.06,.13),f=vec3(M.fx+(float(j)-.5)*.62+M.step_*.34*cos(ph),M.fl+M.step_*.30*max(0.,sin(ph)),.30+M.fz),k=mix(h,f,.42)+vec3(.05,.42,.20+.5*M.fz); put(d,min(cap2(a,h,k,.065,.05),min(cap2(a,k,f,.05,.034),cap2(a,f,f+vec3(.13,0,.02),.045,.03))),s,base+1.); }
  // the arms that catch things
  { vec3 W=sg>0.?M.wn:M.wf; W.z=abs(W.z); vec3 o=S+vec3(.02,.02,.13),e=mix(o,W,.42)+vec3(-.03,-.30,.10); float t=sat(dot(a-e,W-e)/dot(W-e,W-e)); float y=min(cap2(a,o,e,.07,.055),cap2(a,e,W,.105,.065)-.014*abs(sin(t*19.))); y=smin(y,cap2(a,W,W+vec3(.15,-.30,-.02),.058,.018),.03); put(d,y*.95,s,base+1.); }
  // the head: a soft triangle with an eye at each corner
  vec3 H=N+vec3(.10,.30,0); put(d,cap2(q,N,H,.085,.09),s,base+1.);
  if(M.hs>.02){ float z=s*M.hs; vec3 h=(q-H)/M.hs-vec3(0,.10,0); float c=cos(M.hy),n=sin(M.hy); h=vec3(h.x*n-h.z*c,h.y,h.x*c+h.z*n); h.yz=rot(M.hp)*h.yz; h.xy=rot(M.hr)*h.xy; float J=M.jaw,hb=length(h)-1.35; if(hb<.3||gExact){ vec3 m=vec3(abs(h.x),h.yz);
    float hd=smin(ell(h-vec3(0,.12,0),vec3(.44,.25,.25)),ell(h-vec3(0,-.20-.10*J,.05),vec3(.19+.16*J,.30+.13*J,.18+.06*J)),.24); hd=smin(hd,length(m-vec3(.20,-.16,.08))-.24*M.puff,.10*sat(M.puff*9.)+.001);
    float cv=ell(h-vec3(0,-.31-.02*J,.20),vec3(.095+.15*J,.016+.26*J,.13+.12*J)); float li; if(J>.06){ li=max(abs(cv)-.034,abs(hd)-.036); hd=smax(hd,-cv,.03); } else { vec3 u=vec3(m.x,h.y+.315,h.z-.215); li=min(ell(u-vec3(.045,.022,0),vec3(.085,.030,.050)),ell(u-vec3(0,-.022,.004),vec3(.095,.034,.052))); li=smin(li,ell(u,vec3(.125,.012,.04)),.01); } put(d,hd*.88,z,base+1.); if(gWant&&gId==base+1.&&cv<.02&&J>.05&&li>.01) gId=base+7.; put(d,li*.75,z,base+4.);
    vec3 e=m-vec3(.44,.24,.08); vec3 er=vec3(.215,.275,.22); float ey=ell(e,er); put(d,ey,z,base+2.); if(gWant&&gId==base+2.&&ey*z<=d+1e-5) gQ=vec3(e.x*sign(h.x),e.yz)/er; put(d,lids(e,er,M.lid)*.8,z,base+3.);
    vec3 a0=vec3(.09,.32,.12),a1=vec3(.22,.78+.03*sin(uT*3.),.16),a2=vec3(.55,1.12+.05*sin(uT*3.7),-.05); put(d,min(cap2(m,a0,a1,.030,.022),cap2(m,a1,a2,.022,.014)),z,base+5.);
    if(base<1.) for(int i=0;i<3;i++){ float u=.35+.42*float(i); vec3 r=vec3(sin(u),cos(u),.55); vec3 l0=vec3(.44,.24,.08)+er*normalize(r)*1.02; put(d,cap2(m,l0,l0+vec3(r.x*.17,r.y*.16+.02,.05),.020,.008),z,5.); }
    } else d=min(d,hb*z); }
  // hers: pearls. his: the tie
  if(base<1.){ vec3 o=q-mix(vec3(0),N,.93); o.xy=rot(.35)*o.xy; float an=atan(o.z,o.x); float be=PI/7.; float aa=mod(an+be*.5,be)-be*.5; float r=length(o.xz); put(d,length(vec3(r*cos(aa)-.165,o.y,r*sin(aa)))-.043,s,8.); }
  else { vec3 o=q-N-vec3(.13,-.05,.05); float c=cos(1.),n=sin(1.); o=vec3(o.x*n-o.z*c,o.y,o.x*c+o.z*n); put(d,bow(o/1.45)*1.45,s,29.); }
}
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
Man him(float c,float k){
  Man m; float mine=c==uAct?1.:0.; m.p=vec3(1.13+(c==uAct?uHim.x:0.),-.42+(c==uAct?uHim.y:.03*sin(uT*3.+c*2.)),0); m.f=-1.; m.s=.74; m.lean=c==uAct?uHim.z:.08+.05*sin(uT*2.+c); m.wn=c==uAct?uHimW.xyz:vec3(.72,1.05+.10*sin(uT*7.+c*2.),.26); m.wf=c==uAct?vec3(.55,.80+uHimA.w,.24):vec3(.52,.78,.24);
  float to=uHer.x-(k*P+1.13); m.hy=c==uAct?uHimA.x:clamp(1.57+atan(to*.55)*.75,.35,2.6); m.hp=c==uAct?uHimA.y:0.; m.hr=c==uAct?uHimA.z:.12*sin(uT*3.1+c*1.7); m.hs=c==uGone?uHeadS:1.02; m.jaw=c==uAct?uHimW.w:.25; m.lid=c==uAct?uHim.w:.95; m.puff=0.; m.walk=0.; m.step_=0.; m.fl=-2.42; m.fx=.42; m.fz=0.; return m; }
float map(vec3 p){
  float d=1e3; float k=floor(p.x/P+.5),c=mod(k,3.); vec3 l=p; l.x-=k*P; float nx=P-abs(l.x)-2.6; if(nx>.2) d=nx;                 // the next table is at least this far
  hit(d,p.y-FL,40.); { float f=.20*sin(p.x*PI*2.*8./7.)+.09*sin(p.x*PI*2.*19./7.+1.); hit(d,(p.z+3.5-f-.10*sin(p.y*.8+p.x))*.55,41.); }
  { vec3 q=vec3(abs(l.x)-3.5,p.y-1.9,p.z+2.75); hit(d,length(q)-.30,42.); hit(d,min(cyl(q+vec3(0,.36,0),.13,.07,.02),cap2(q,vec3(0,-.4,0),vec3(0,-.62,-.5),.04,.04)),43.); }
  // the table
  float r=length(l.xz); if(r<1.9||gExact){ float th=atan(l.z,l.x),dp=sat(-l.y*.45); float R=.90+(.03+.085*sin(th*11.))*dp+.10*dp; float cl=smax(r-R,max(l.y,FL+.12-l.y),.07); hit(d,cl*.8,44.);
    hit(d,cyl(l-vec3(-.40,.03,.38),.30,.025,.02),45.); hit(d,cyl(l-vec3(.44,.03,.34),.24,.025,.02),45.); hit(d,min(cyl(l-vec3(.02,.05,-.45),.17,.05,.03),cyl(l-vec3(.02,.12,-.45),.05,.10,.01)),43.); hit(d,cyl(l-vec3(.02,.42,-.45),.055,.26,.02),46.);
    float fw=.01*sin(uT*11.); hit(d,ell(l-vec3(.02+fw,.80,-.45),vec3(.055,.135,.055))*.8,47.); } else d=min(d,r-1.7);
  // stools
  { vec3 q=vec3(abs(l.x)-1.20,l.y+.72,l.z); hit(d,min(cyl(q,.38,.10,.07),min(cyl(q+vec3(0,.8,0),.06,.8,.02),cyl(q-vec3(0,-1.55,0),.34,.04,.03))),l.y>-.86?48.:43.); }
  Man h=him(c,k); mantis(l,h,20.,d);
  // the rose, in his near hand
  if(!(c==uAct&&uHold<.02)){ vec3 q=(l-h.p)/h.s; q.x*=-1.; vec3 W=h.wn+vec3(.10,-.06,.06); float b=length(q-W)-.7; if(b<.3||gExact){ hit(d,cap2(q,W+vec3(-.06,-.34,0),W+vec3(.04,.34,0),.022,.022)*h.s,49.); vec3 o=q-W-vec3(.05,.44,0); float ra=length(o.xz),an=atan(o.z,o.x),bl=1e3; for(int i=0;i<3;i++){ float f=float(i),R=.045+.05*f; float w=R+.018*sin(an*(2.+f)+f*2.)+.05*sat(o.y*4.)*f; bl=min(bl,max(abs(ra-w)-.016,abs(o.y+.015*f-.02*sin(an*(2.+f)+f*2.))-.10+.012*f)-.008); } bl=min(bl,ell(o+vec3(0,.05,0),vec3(.15,.10,.15))); hit(d,bl*.6*h.s,50.); } else d=min(d,b*h.s); }
  // her
  Man m; m.p=uHer.xyz; m.f=uHer.w; m.s=1.; m.lean=uHerA.x; m.jaw=uHerA.y; m.puff=uHerA.z; m.lid=uHerA.w; m.hy=uHerB.x; m.hp=uHerB.y; m.hr=uHerB.z; m.hs=uHerB.w; m.wn=uHerN.xyz; m.wf=vec3(uHerN.w,uHerW.w,.22); m.walk=uHerW.x; m.step_=uHerW.y; m.fl=uPlat.z; m.fx=uPlat.w; m.fz=uHerW.z; mantis(p,m,0.,d);
  // the plate she carries, with the ties of the evening
  if(uPlat.x>.02){ vec3 q=p-uHer.xyz-vec3(uHerA.x*.6+.92,.92,.34); float b=length(q-vec3(uPlat.y*1.5,uPlat.y*4.4,-uPlat.y*1.2)*uPlat.x)-.75; b=min(b,length(q)-.95); if(b<.3||gExact){ q/=uPlat.x; float z=uPlat.x; hit(d,max(cyl(q,.62,.03,.025),-ell(q-vec3(0,.05,0),vec3(.5,.03,.5)))*z,43.);
      if(uPlat.y<.98){ vec3 u=q-vec3(uPlat.y*1.5,.02+uPlat.y*4.4,-uPlat.y*1.2); u.xy=rot(uPlat.y*2.6)*u.xy; hit(d,smax(abs(length(u*vec3(1.,1.05,1.))-.53)-.018,-u.y+.02,.02)*z,43.); hit(d,(length(u-vec3(0,.57,0))-.07)*z,43.); }
      if(uPlat.y>.03||gWant) for(int i=0;i<7;i++){ float f=float(i); vec3 o=q-(i<4?vec3(-.39+.26*f,.12,.10*cos(f*3.)):i<6?vec3(-.17+.32*(f-4.),.30,.0):vec3(.0,.47,.02)); if(i==6) o-=vec3(-.62,.28,.10)*uBite; o.yz=rot(.35)*o.yz; o.xz=rot(.5*sin(f*4.+1.))*o.xz; o.xy=rot(.42*sin(f*5.))*o.xy; if(i==6&&uBite>.93) continue; float x=bow(o/1.15)*1.15*z; if(x<d){ d=x; if(gWant){ gId=51.; gTag=f; } } } } else d=min(d,b); }
  // her ride
  if(uBug.w>.5){ vec3 q=p-uBug.xyz; float b=length(q*vec3(.75,1.,1.))-1.55; if(b<.4||gExact){ float bo=ell(q,vec3(1.35,.62,.80)); bo=smax(bo,-(length(vec2(q.z,min(q.y-.1,0.)))-.022),.05); bo=max(bo,-q.y-.33); hit(d,bo*.85,52.); hit(d,ell(q-vec3(1.28,-.06,0),vec3(.42,.36,.50))*.85,53.);
      vec3 a=vec3(q.xy,abs(q.z)); hit(d,length(a-vec3(1.56,.05,.27))-.15,54.); hit(d,min(cap2(a,vec3(1.45,.2,.12),vec3(1.75,.55,.30),.03,.022),cap2(a,vec3(1.75,.55,.30),vec3(2.0,.55,.45),.022,.03)),53.); hit(d,box(q-vec3(-.78,.62,0),vec3(.16,.09,.24),.06),55.);
      for(int j=0;j<3;j++){ float ph=uBugPh+float(j)*2.1+(q.z<0.?PI:0.); vec3 h=vec3(-.65+.68*float(j),-.25,.55),f=vec3(h.x+.24*cos(ph),FL-uBug.y+.05+.20*max(0.,sin(ph)),1.08),kk=mix(h,f,.45)+vec3(0,.34,.12); hit(d,min(cap2(a,h,kk,.085,.06),cap2(a,kk,f,.06,.04)),53.); } } else d=min(d,b); }
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.10,.012,.018),vec3(.55,.20,.10),sat(d.y*.6+.4)); float s=smoothstep(.80,.90,dot(d,normalize(vec3(-.45,.66,.60))))+.4*smoothstep(.93,.965,dot(d,normalize(vec3(.75,.30,.58)))); return c+s*(1.-smoothstep(.12,.3,gRough))*vec3(4.8,4.3,3.6); }
vec3 back(vec3 d){ return vec3(.10,.008,.016); }
vec3 tie(float i){ float k=mod(i,8.); return k<1.?vec3(.95,.05,.30):k<2.?vec3(.05,.35,.95):k<3.?vec3(1.,.62,.02):k<4.?vec3(.55,.12,.85):k<5.?vec3(.02,.70,.62):k<6.?vec3(.95,.95,.92):k<7.?vec3(1.,.28,.05):vec3(.95,.05,.30); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0)); float k=floor(p.x/P+.5),c=mod(k,3.);
  if(id>89.){ float face=smoothstep(.02,.07,gQ.z); m.alb=mix(vec3(.55,.03,.05),vec3(1.,.93,.76),face); m.gloss=.8; m.rough=.12; m.glow=face*vec3(.62,.46,.22)*(1.+.5*exp(-uRowB[int(gTag)].w*7.)); return; }
  bool he=id>20.&&id<30.; float b=he?id-20.:id;
  if(b<1.5){ vec3 g=he?mix(vec3(.62,.42,.05),vec3(.74,.52,.09),fbm(p*3.)):mix(vec3(.10,.50,.045),vec3(.20,.66,.07),fbm(p*2.4)); if(he&&c>1.5) g=g.yxz*vec3(1.05,.72,.8); else if(he&&c>.5) g*=vec3(.62,.86,1.9); m.alb=g*(.94+.12*vn(p*22.)); m.gloss=1.; m.rough=.20; m.sss=.85; m.inner=he?vec3(.75,.60,.05):vec3(.30,.75,.03); return; }
  if(b<2.5){ vec3 q=normalize(gQ),g=normalize(vec3(he?vec2(0.):uGaze.xy,1.15)); if(he) g=normalize(vec3(uGaze.zw*(c==uAct?1.:0.),1.15)); float a=acos(clamp(dot(q,g),-1.,1.)); vec3 w=he?vec3(.98,.95,.80):vec3(.99,.97,.88); m.alb=mix(w,vec3(.72,.86,.45),smoothstep(.75,1.5,a)); m.alb=mix(m.alb,he?vec3(.38,.16,.03):vec3(.05,.42,.16),smoothstep(.62,.59,a)); m.alb=mix(m.alb,vec3(.005),smoothstep(.44,.41,a)); m.gloss=1.2; m.rough=.02; m.sss=.2; m.inner=vec3(.3,.35,.1); m.glow=m.alb*.10; return; }
  if(b<3.5){ m.alb=he?vec3(.55,.52,.08):vec3(.62,.05,.42); m.gloss=1.; m.rough=.18; m.sss=.5; m.inner=he?vec3(.5,.45,.05):vec3(.7,.05,.4); return; }
  if(b<4.5){ m.alb=he?vec3(.42,.30,.05):vec3(.92,.02,.06); m.gloss=1.8; m.rough=.06; return; }
  if(b<5.5){ m.alb=he?vec3(.20,.13,.03):vec3(.03,.05,.02); m.gloss=.9; m.rough=.2; return; }
  if(b<6.5){ m.alb=he?vec3(.42,.34,.07):vec3(.05,.40,.10); m.alb*=.85+.25*sin(p.x*30.+p.y*50.)*.5; m.gloss=1.3; m.rough=.14; m.sss=.5; m.inner=m.alb; return; }
  if(b<7.5){ m.alb=vec3(.30,.0,.02); m.gloss=.8; m.rough=.2; return; }
  if(b<8.5&&!he){ m.alb=vec3(.96,.93,.90); m.gloss=2.2; m.rough=.05; m.sss=.4; m.inner=vec3(.5,.4,.4); return; }
  if(he){ m.alb=tie(c); m.gloss=1.2; m.rough=.12; return; }
  if(id<40.5){ float z=fract(p.z*.62+abs(fract(p.x)-.5)*.9); float e=smoothstep(.0,.03,z)*smoothstep(.53,.50,z); m.alb=mix(vec3(.006,.004,.006),vec3(.72,.64,.50),e); m.gloss=.6; m.rough=.12; return; }
  if(id<41.5){ float f=.5+.5*sin(p.x*PI*2.*8./7.); m.alb=mix(vec3(.09,.002,.008),vec3(.42,.008,.020),f); m.gloss=.25; m.rough=.55; m.sss=.3; m.inner=vec3(.5,.01,.02); return; }
  if(id<42.5){ m.alb=vec3(1.,.85,.6); m.glow=vec3(1.9,1.25,.60)*(.65+.35*sat(dot(n,-rd))); return; }
  if(id<43.5){ m.alb=vec3(.80,.48,.12); m.gloss=4.; m.rough=.06; return; }
  if(id<44.5){ m.alb=vec3(.80,.75,.67); m.gloss=.25; m.rough=.5; m.sss=.5; m.inner=vec3(.8,.55,.40); float h=smoothstep(.03,.0,abs(p.y-FL-.32)); m.alb=mix(m.alb,vec3(.75,.05,.06),h); return; }
  if(id<45.5){ m.alb=vec3(.97,.97,.95); m.gloss=2.; m.rough=.05; return; }
  if(id<46.5){ m.alb=vec3(.97,.93,.84); m.gloss=.7; m.rough=.25; m.sss=1.; m.inner=vec3(.9,.5,.2); m.glow=vec3(.5,.22,.05)*smoothstep(.35,.7,p.y); return; }
  if(id<47.5){ m.alb=vec3(1.,.7,.2); m.glow=vec3(4.2,2.3,.7); return; }
  if(id<48.5){ m.alb=vec3(.60,.03,.05); m.gloss=1.4; m.rough=.12; return; }
  if(id<49.5){ m.alb=vec3(.05,.35,.06); m.gloss=.8; m.rough=.2; return; }
  if(id<50.5){ m.alb=vec3(.95,.02,.09); m.gloss=1.2; m.rough=.12; m.sss=.7; m.inner=vec3(.9,.02,.08); return; }
  if(id<51.5){ m.alb=tie(gTag); m.gloss=1.3; m.rough=.12; return; }
  if(id<52.5){ float s=smoothstep(.10,.07,length((vec2(mod(p.x-uBug.x+.3,.60)-.30,p.z-uBug.z-.42)))); m.alb=mix(vec3(.004,.02,.10),vec3(.012,.09,.34),.5+.5*n.y); m.gloss=2.6; m.rough=.03; return; }
  if(id<53.5){ m.alb=vec3(.010,.014,.035); m.gloss=2.; m.rough=.05; return; }
  if(id<54.5){ m.alb=vec3(1.,.95,.8); m.glow=vec3(3.4,2.9,1.9); return; }
  m.alb=vec3(1.,.75,.1); m.glow=vec3(1.7,1.05,.12); }
vec4 view(vec3 o,vec3 d);
vec3 after(vec3 c,vec3 o,vec3 rd,float t){
  { vec3 p=o+rd*t; if(rd.y<0.&&p.y<FL+.02&&t<30.){ vec3 r=reflect(rd,vec3(0,1,0)); float f=.10+.75*pow(1.-sat(-rd.y),4.); vec4 v=view(vec3(p.x,FL+.03,p.z),r); c+=v.rgb*f*exp(-v.a*.10); } }
  // the lights on the wall and her headlights in the smoke
  vec3 g=vec3(0); if(uBug.w>.5){ vec3 a=uBug.xyz+vec3(1.6,.05,0),v=normalize(vec3(1.,-.10,0)); float s=0.; for(int i=0;i<10;i++){ float u=t*(float(i)+.5)/10.; vec3 q=o+rd*u-a; float x=dot(q,v); if(x>0.&&x<6.){ float r=length(q-v*x)/(.18+.28*x); s+=exp(-r*r*2.)*exp(-x*.5)*t/10.; } } g+=vec3(1.,.82,.45)*s*.22; }
  if(uSpot>.01&&rd.z<0.){ float u=(.35-o.z)/rd.z; vec3 q=o+rd*min(u,t); float h=max(6.2-q.y,0.); float w=.10+.135*h; float x=(q.x-uSpotX+.05*(q.y))/w; g+=vec3(1.,.88,.66)*smoothstep(1.06,.80,abs(x))*(.65+.35*sqrt(max(1.-x*x,0.)))*smoothstep(FL-.3,FL+1.6,q.y)*.13*uSpot; }
  return c+g; }
'''.replace('uAct2()', 'uSpotX').replace('uniform float uAct,', 'uniform float uSpotX, uAct,')
P, N, FLOOR = 7.0, 3, -2.3


class World:
    FONT, WIDE, BIG, LEAD, DROPS, CREDIT, GLSL = 'Montserrat-ExtraBold.ttf', 1.90, .40, 1.10, True, 176, GLSL

    LOOP = N * P                      # the last frame is the first one, three tables further on

    def __init__(self, R):
        self.R = R; W = R.word; s = R.sung; D = self.D = R.D; e = R.dur
        self.girl, self.eats, self.guy, self.she, self.head, self.rest, self.stays, self.when, self.done, self.shell = W(0, 'girl'), W(0, 'eats'), W(0, 'guy'), W(1, 'She'), W(1, 'head'), W(2, 'rest'), W(2, 'stays'), W(3, 'And'), W(3, 'done'), W(3, "she'll")
        self.uber, self.talk, self.next, self.got, self.plat, self.eating, self.plate, self.im, self.main, self.show2, self.late, self.take, self.home, self.whil, self.laid = s('Uber'), s('talking'), s('next'), s('got'), s('platter'), s('eating'), s('plate'), s('main'), s('main'), s('show', 1), s('late'), s('take'), s('home'), s('while'), s('laid')
        self.bite = self.head + .16; self.on = self.uber + .10; self.arr = self.main + .10; self.sit = self.arr + .42
        self.sfx = [('room', 0, D), ('click', self.eats - .02, .5), ('whoosh', self.bite - .02, .8), ('squelch', self.bite, .3), ('pop', self.bite + .02, 2.2), ('gulp', self.stays - .02, 1.), ('pop', self.rest + .05, .7), ('whoosh', self.shell + .1, .5), ('whoosh', self.on - .1, .6), ('click', self.plat - .02, .8), ('pop', self.eating + .10, .9), ('whoosh', self.sit - .2, .5), ('click', self.show2, 1.), ('whoosh', self.late, .9), ('pop', self.take, .6)]

    def ride(self, t):
        """where the beetle is: it catches her up, trots past the tables, slows for the one she wants and is gone"""
        a, b = self.on, self.arr; x0, x1 = 1.15, N * P - 1.9
        if t < a: return x0 - (a - t) * (5.2 + 6. * (a - t))
        if t < b: k = (t - a) / (b - a); return x0 + (x1 - x0) * k
        return x1 + (t - b) * 5.2 + 5. * (t - b) ** 2

    def her(self, t):
        """(x, y, z) of her hip, how much she walks"""
        seat = np.array([-1.22, -.42, 0.]); a, b = self.shell, self.on; w = 0.
        if t < a: return seat, w
        if t < b - .16: q = keys(t, [(a, seat), (a + .22, (-1.25, -.72, 1.35)), (self.D + .02, (-.75, -.74, 2.2)), (b - .16, (.55, -.74, 2.35))]); return q, ease(t, a + .1, a + .3)
        if t < self.arr: x = self.ride(t); k = ease(t, b - .16, b + .10); q = np.array([x - .15, -.60, 2.35]) * k + np.array([.55 + (t - b + .16) * 3, -.74, 2.35]) * (1 - k); q[1] += .32 * hop(np.clip((t - b + .16) / .26, 0, 1)) + .05 * abs(np.sin(t * 15)) * k; return q, 0.
        k = np.clip((t - self.arr) / (self.sit - self.arr), 0, 1); u = np.array([self.ride(self.arr) - .15, -.60, 2.35]); v = seat + np.array([N * P, 0, 0]); q = u + (v - u) * (k * k * (3 - 2 * k)); q[1] += .18 * hop(k); return q, 0.

    def at(self, t):
        R = self.R; D, e = self.D, R.dur; since, to, n = R.beat(t); q = since / max(since + to, 1e-3); on = t > D; beat = np.exp(-since * 8) if on else 0; end = ease(t, self.laid + .05, e - .04)
        p, wk = self.her(t); riding = float(self.on - .1 < t < self.arr); seated = t < self.shell or t > self.sit
        # her face and arms: elegance, one bite, elegance
        lean, jaw, puff, lid, hy, hp, hr, hs = .10, .0, .0, .62, 1.02, .0, .10 * np.sin(t * 1.5), 1.18; wn, wf = np.array([.66, .98, .30]), (.55, .86); gx, gy = .16, -.04
        look = ease(t, self.eats - .25, self.eats - .05) * (1 - ease(t, self.guy + .1, self.guy + .3))             # 'eats the guy': straight at us
        hy += .55 * look; gx -= .16 * look; lid += -.22 * look
        b = self.bite; k = ease(t, b - .30, b - .02) * (1 - ease(t, b + .12, b + .46)); wind = ease(t, self.she, b - .34) * (1 - ease(t, b - .30, b - .18))
        if b - 1.2 < t < b + 1.0: lean += -.14 * wind + .86 * k; p = p + np.array([0.80 * k - .10 * wind, -.05 * k, .10 * k]); jaw = max(1.0 * ease(t, b - .30, b - .14) * (1 - ease(t, b - .03, b + .03)), .0); hs += .42 * k; hy += -.55 * k; hp = .30 * k; lid += .4 * k; wn = wn + np.array([.25, .15, .1]) * k
        chew = ease(t, b, b + .05) * (1 - ease(t, self.stays, self.stays + .10)); puff = chew * (.86 + .14 * np.sin(t * 21)); hr += .10 * chew * np.sin(t * 10.5); hy += .45 * ease(t, b + .3, b + .6) * (1 - ease(t, D - .1, D + .2))
        if self.when < t < self.shell + .1: jaw = .16 * np.exp(-((t - self.done - .1) / .10) ** 2); gx, gy = 0., 0.; lid = .62 - .45 * ease(t, self.done, self.done + .1)
        fl, fx, fz = FLOOR - p[1], .32, 0.
        if not seated: fx = 0.
        if riding: fl, fx, fz = -.62, .35, .52
        plate = lift = 0.; bite2 = 0.
        if self.on < t < self.arr + .3:
            hy = 1.05 + .30 * np.sin((t - self.on) * 2.2); gx = .1; lid = .66; hr = .12 * np.sin(t * 7); lean = .06 + .03 * beat
            plate = ease(t, self.got - .16, self.got + .04) * (1 - ease(t, self.arr - .12, self.arr + .08)); lift = spring(t - self.plat + .02, 7, 13) if t > self.plat - .02 else 0; wn = wn * (1 - plate) + np.array([.86, .80, .34]) * plate
            talk = ease(t, self.talk, self.talk + .1) * (1 - ease(t, self.got - .2, self.got)); jaw = talk * (.18 + .18 * np.sin(t * 24)); wf = (.55 + .2 * talk, .86 + .5 * talk + .12 * talk * np.sin(t * 9))
            bite2 = ease(t, self.eating - .06, self.eating + .26); ea = ease(t, self.eating, self.eating + .16); jaw += .75 * ea * (1 - ease(t, self.eating + .25, self.eating + .32)); puff = .9 * ease(t, self.eating + .27, self.eating + .33) * (1 - ease(t, self.plate, self.plate + .2)); hy = hy * (1 - .3 * ea) + .15 * ea; lid -= .5 * ease(t, self.plate, self.plate + .1) * (1 - ease(t, self.plate + .3, self.plate + .4))
        if t > self.arr:                                                # the next one: she waits, looks at us, and he comes
            wait = ease(t, self.sit, self.sit + .1) * (1 - ease(t, self.late - .05, self.late + .1)); hy = 1.02 + .50 * wait; lid = .62 - .40 * wait * (1 if t < self.late - .3 else .5); hr = .10 * np.sin(t * 1.5) * (1 - wait); hop2 = ease(t, self.home, self.home + .15) * (1 - ease(t, self.laid - .25, self.laid)); hy += .6 * hop2; gx = .16 * (1 - max(wait, hop2)); hr += .10 * hop2; jaw = .0
        # him: a rose, a hope, then manners without a head
        act = 0. if t < self.arr - 1.5 else float(N % 3); headS = 1.02 * (1 - ease(t, b - .05, b + .01)); hx, hyy, hl, hlid = 0., 0., .06, .95; hw = np.array([.74, 1.02, .28]); hj, hA = .22, [1.15, 0., .10 * np.sin(t * 2.1 + 1), 0.]; hg = [-.10, .05]; hw[1] += .03 * np.sin(t * 6)
        fear = ease(t, self.eats, self.eats + .2) * (1 if t < b + .1 else 0); hA[0] += .45 * fear * (1 - ease(t, self.she, self.she + .3)); hj += .25 * fear; hyy += .018 * fear * np.sin(t * 55); hlid += .25 * fear
        if b < t < self.arr - 1.5:                                    # headless
            j = t - b; hl = -.16 * np.exp(-j * 4) * np.cos(j * 14); off = ease(t, self.rest, self.rest + .25); hw = hw + np.array([.34, .12, .05]) * off + np.array([0, .10, 0]) * off * np.sin((t - self.rest) * 9); hl += .22 * off; hyy += .06 * abs(np.sin((t - self.rest) * 6)) * off
            bye = ease(t, D - .1, D + .1); hw = hw + np.array([-.2, .45, 0]) * bye + np.array([.30, 0, 0]) * bye * np.sin(t * 13)
        if t >= self.arr - 1.5:
            headS = 1.02; k = np.clip((t - self.late + .42) / .46, 0, 1); hx = 4.6 * (1 - k) ** 1.6 - .16 * np.exp(-max(0, t - self.late - .04) * 7) * np.sin(max(0, t - self.late - .04) * 20); hyy = .35 * hop(k); hl = .06 + .22 * (1 - k)
            give = ease(t, self.take, self.take + .15) * (1 - end); hw = hw + np.array([.28, .16, 0]) * give + np.array([0, .06, 0]) * give * np.sin(t * 13); wag = ease(t, self.whil, self.whil + .1) * (1 - end); hA[2] += .22 * wag * np.sin(t * 15); hA[0] += .55 * wag; hj += .2 * wag
            if end > 0: hA[2] = hA[2] * (1 - end) + end * .10 * np.sin((t - e) * 2.1 + 1); hw[1] += (np.sin((t - e) * 6) - np.sin(t * 6)) * .03 * end; hr = hr * (1 - end) + end * .10 * np.sin((t - e) * 1.5)
        # the camera: two at a table, him, then along the row with her
        x = p[0] if riding or t < self.on else N * P; fo = 0.
        if t > D - .2: fo = keys(t, [(D - .2, 0.), (self.on, self.ride(self.on))])
        if t > self.on: fo = self.ride(t)
        if t > self.arr - .5: k = ease(t, self.arr - .25, self.sit + .30); fo = self.ride(min(t, self.arr)) * (1 - k) + N * P * k
        F = np.array([float(fo), 0, 0]); two = ((.45, 1.15, 8.3), (.02, .42, 0)); a1 = self.sit + .15
        cam = keys(t, [(0, two[0]), (self.she, (.40, 1.05, 7.9)), (b - .05, (1.3, .95, 7.2)), (self.rest + .1, (1.3, .85, 7.5)), (self.when, (1.1, .9, 7.6)), (self.done, (.45, 1.1, 8.3)), (D, (.8, 1.1, 10.2)), (self.talk - .05, (.2, 1.3, 9.8)), (self.next - .10, (-6.0, 2.3, 6.4)), (self.got - .2, (-5.7, 2.2, 6.5)), (self.plat + .05, (2.4, 1.5, 9.0)), (self.plate, (1.7, 1.3, 8.6)), (self.arr - .1, (.4, 1.2, 9.6)), (a1, (-.35, 1.0, 9.2)), (self.take, (.25, 1.1, 8.8)), (self.laid + .2, (.55, 1.1, 8.7)), (e - .03, two[0])])
        tgt = keys(t, [(0, two[1]), (self.she, (-.06, .42, 0)), (b - .05, (.08, .42, 0)), (self.rest + .1, (.04, .38, 0)), (self.when, (.02, .38, 0)), (self.done, (.02, .34, 0)), (D, (.0, .85, 1.)), (self.talk - .05, (.25, 1.05, 2.)), (self.next - .10, (1.16, 1.40, 2.83)), (self.got - .2, (1.3, 1.40, 2.83)), (self.plat + .05, (.35, 1.05, 2.2)), (self.plate, (.35, 1.0, 2.2)), (self.arr - .1, (.1, 1.25, 1.)), (a1, (.02, 1.08, 0)), (self.laid + .2, (.02, 1.05, 0)), (e - .03, two[1])])
        cam = cam + F + np.array([0, 0, -.10 * beat * (1 - end)]); tgt = tgt + F; f = tgt - cam; f = f / np.linalg.norm(f); c = -f
        dp = 5.0; hz = np.array([f[0], 0, f[2]]); hz /= np.linalg.norm(hz); pan = cam + hz * dp; pan[1] = cam[1] + dp * np.tan(np.arcsin(f[1]) + np.arctan(.28 / 2.5)); yaw = np.arctan2(c[0], c[2])
        spot = ease(t, self.show2 - .02, self.show2 + .05) * (1 - ease(t, self.take + .1, self.laid - .2)); cx = 0. if t < D else (N * P if t > self.arr - .3 else float(p[0]))
        flick = 1 + .05 * np.sin(t * 13) * np.sin(t * 7.3); lamp = (cx + .02, .95, -.2, 1.9 * flick) if not riding else (float(p[0]) + 1.4, 1.6, 3.2, 1.3)
        u = dict(uCam=cam, uTgt=tgt, uFov=2.5, uRoll=0., uHer=(p[0], p[1], p[2], 1.), uHerA=(lean, jaw, puff, lid), uHerB=(hy, hp, hr, hs), uHerN=(*wn, wf[0]), uHerW=(t * 15, wk, fz, wf[1]), uHim=(hx, hyy, hl, hlid), uHimA=hA, uHimW=(*hw, hj), uGaze=(gx, gy, *hg), uAct=act, uGone=0. if t < self.arr - 1.5 else -1., uHeadS=headS, uHold=1.,
                 uBug=(self.ride(t), -1.36 + .05 * abs(np.sin(t * 15)), 2.35, 1. if t > D - .4 and t < self.arr + 1.6 else 0.), uBugPh=t * 21, uPlat=(plate, min(lift, 1.1), fl, fx), uBite=bite2, uSpot=spot, uSpotX=N * P + 1.1,
                 uPanel=pan, uPanelYaw=yaw, uDeep=.20, uFromTop=2.4, uWater=-99., uChop=0., uSea=(0, 0, 0), uKey=np.array([-.42, .62, .66]) / np.linalg.norm([-.42, .62, .66]), uKeyC=np.array([1.02, .92, .80]) * (1 - .35 * spot), uFillC=np.array([.20, .13, .14]) * (1 - .3 * spot), uRimC=(.50, .14, .12), uLampC=(1., .72, .38), uLamp=lamp, uFar=46., uFogK=.030)
        d = float(np.linalg.norm(cam - tgt)); wide = ease(t, self.talk, self.next - .1) * (1 - ease(t, self.got - .2, self.plat))
        return u, dict(dof=.8, focus=d, near=1.6 + 3.4 * on, far=1.6 + 9 * wide, gain=.92, sat=1.06)
