"""`thoughts`: a head in bed on its side of the night, an ear, and the snail in it. The world is drawn as it lies in bed (face up); the camera starts rolled
a quarter turn, close, so that the ear stands upright, and finds the bed by rolling back. Orange clay, mint snail, violet night."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 160
#define STRIDE .80
uniform vec4 uSn, uEye, uBub, uTear; uniform vec3 uSt, uMob, uMoon; uniform float uCut, uHum, uHumA, uSing, uBrow, uMouth, uBlink, uNose, uPlug, uWave, uPupil;
const vec3 EC=vec3(-.15,.0,1.62);
float ghair=0.;
// a snail, 1 high or so; shell in the xy plane. a: stalks up, eyes' look, mouth. gP: 0 shell 1 body 2 eye 3 mouth 4 water 5 hair 6 cheek
int gP=0; vec3 gE=vec3(0);
float snail(vec3 q,float up,float look,float mo,float cut,float low){
  float b=length(q-vec3(.12,.05,.1))-1.45; if(b>.5&&(!gExact||b>1.4)) return b;
  gP=0; float x; vec3 s=q-vec3(-.18,.12,-.02); s.xy=rot(3.75)*s.xy; float r=max(length(s.xy),.02),a=atan(s.y,s.x);
  // the shell: a tube wound up, every turn 1.9 times as wide as the last
  float gw=.1021; float k=(log(r/.86)/gw-a)/(2.*PI); float m=min(floor(k+.5),0.); float d=1e3; float R0=0.; for(int i=0;i<2;i++){ float mm=m-float(i)+(k>m?0.:0.); mm=min(mm,0.); float R=.86*exp(gw*(a+2.*PI*mm))*.80; float w=R*.31; x=length(vec2(r-R,s.z*.86))-w; if(x<d){ d=x; R0=R; } }
  d=min(d,length(s*vec3(1.,1.,.9))-.10); d*=.86; if(low<.5) d+=.012*sin(log(r)*0.+a*22.)*smoothstep(.2,.6,r);
  if(cut>.01){ float zc=mix(.40,.06,cut); float c2=smax(d,s.z-zc,.03); float wa=max(d+.045,s.z-zc+.05+.012*sin(a*9.+uT*4.)); d=smax(c2,-(d+.055),.02); if(wa<d){ d=wa; gP=4; }
    if(R0>.16&&q.y>-.50){ float w=R0*.31; float na=max(8.,floor(34.*R0)); float ai=(floor(a/(2.*PI)*na)+.5)/na*2.*PI; for(int j=0;j<2;j++){ float da=a-ai; float ph=ai*4.-uT*7.; vec3 h=vec3((da)*r,r-R0-(float(j)-.5)*w*.75,s.z-zc+.05); float hl=.20+.06*sin(ph*1.7); h.x-=.045*sin(ph)*sat(h.z/hl); h.y-=.04*cos(ph)*sat(h.z/hl); float z=clamp(h.z,0.,hl); x=(length(vec3(h.xy,h.z-z))-.016-.024*smoothstep(hl*.8,hl,h.z))*.55; if(x<d){ d=x; gP=5; ghair=h.z/hl; } } } }
  // the body: a foot, a neck, a head with two stalks
  float bo=cap2(q,vec3(-.85,-.62,.05),vec3(.55,-.62,.10),.13,.24); bo=smin(bo,cap2(q,vec3(.45,-.55,.10),vec3(.86,.02,.22),.24,.25),.18); bo=smin(bo,length(q-vec3(.92,.10,.26))-.31,.12); float fo=q.y+.80; bo=smax(bo,-fo,.05);
  vec3 h=q-vec3(.92,.10,.26); vec3 z=vec3(abs(h.x+.02)-.16,h.y,h.z); float L=.34+.30*up; vec3 tip=vec3(.07+.05*look*sign(h.x),.20+L,.06); bo=smin(bo,cap2(z,vec3(0,.15,.03),tip,.075,.055),.08); if(bo<d){ d=bo; gP=1; }
  vec3 e=z-tip; x=length(e)-.165; if(x<d){ d=x; gP=2; gE=vec3(e.x*sign(h.x),e.yz); } float mx=clamp(h.x,-.09,.09); x=ell(h-vec3(0,-.08,.29),vec3(.10-.02*mo,.020+.10*mo,.08)); if(x<d){ d=x; gP=3; }
  return d; }
float cloud(vec3 q){ float d=length(q*vec3(1.,1.25,1.))-1.0; d=smin(d,length(q-vec3(.95,-.18,.05))-.62,.12); d=smin(d,length(q-vec3(-.98,-.12,.0))-.66,.12); d=smin(d,length(q-vec3(.42,.50,.0))-.62,.12); d=smin(d,length(q-vec3(-.45,.46,.05))-.66,.12); return d; }
void sn(inout float d,vec3 p,vec3 c,float s,float rz,float ry,vec4 k,float low,float tag){ vec3 q=(p-c)/s; q.xy=rot(rz)*q.xy; q.xz=rot(ry)*q.xz; float x=snail(q,k.x,k.y,k.z,k.w,low)*s*.9; if(x<d){ d=x; if(gWant){ gId=20.+float(gP); gQ=q; gTag=tag; if(gP==2) gQ=gE; if(gP==5) gQ.x=ghair; } } }
float map(vec3 p){
  float d=1e3;
  // the head, lying: the top of it to the right, the face up
  float f=ell(p-vec3(.35,-.05,0),vec3(2.35,2.0,1.72)); f=smin(f,ell(p-vec3(-1.45,.75,0),vec3(1.05,.95,1.10)),.7); f=smin(f,cap2(p,vec3(-1.7,-.3,0),vec3(-3.9,-.7,0),.95,1.05),.4);
  float no=smin(cap2(p,vec3(.45,1.6,0),vec3(-.12,2.28,.05),.30,.46),length(vec3(p.x+.22,p.y-2.02,abs(p.z)-.36))-.25,.15); f=smin(f,no,.14);
  vec3 el=p-vec3(.98,1.42,1.02); f=smax(f,-(length(el)-.70),.10); f=smin(f,cap2(p,vec3(-.95,1.72,0),vec3(-1.02,1.74,.42),.17,.09),.10); f=smin(f,cap2(p,vec3(-1.30,1.68,0),vec3(-1.30,1.62,.40),.18,.10),.10);
  // the ear hole's bowl
  vec3 q=p-EC; vec2 u=q.xy; 
  f=smax(f,-ell(q-vec3(.02,.05,.10),vec3(.78,.74,.62)),.16); hit(d,f,1.);
  float mo=max(abs(p.z)-.46,length(vec2((p.x+1.13)*1.6,p.y-1.82+.02*sin(p.x*9.)))-.05-.16*uMouth); hit(d,mo*.6,9.);
  // the ear itself: the rim, the inner fold, the lobe (towards the feet), the little flap in front
  { float a=atan(q.y,q.x); float k=length(q-vec3(0,0,.2))-2.1; if(k<.3||gExact){ vec2 e=(q.xy-vec2(.12,-.10))/vec2(1.42,1.12); float r=length(e); float an=atan(e.y,e.x); float gap=smoothstep(2.05,2.65,an)*1.; float rr=(r-1.)*1.15; float z=q.z-.42-.10*cos(an); float he=length(vec2(rr,z))-.215*(1.-.75*gap); float wall=max(abs(rr+.02)-.13,abs(q.z-.05)-.42); float ear=smin(he,wall+.05*gap,.16);
      vec2 e2=(q.xy-vec2(.28,-.06))/vec2(.98,.78); float an2=atan(e2.y,e2.x); float g2=smoothstep(1.3,2.0,abs(an2+.55)); float x=length(vec2((length(e2)-1.)*.88,q.z-.30))-.135*(1.-.85*g2)+.12*g2; ear=smin(ear,x,.14);
      ear=smin(ear,ell(q-vec3(-1.35,-.12,.32),vec3(.52,.48,.24)),.22); ear=smin(ear,ell(q-vec3(-.42,.80,.28),vec3(.36,.24,.30)),.12); float fl=ell(q-vec3(.12,-.10,.02),vec3(1.40,1.10,.20)); fl=smax(fl,-ell(q-vec3(.02,.05,.10),vec3(.78,.74,.62)),.12); ear=smin(ear,fl,.12); f=smin(f,ear,.16); hit(d,f,1.); } else d=min(d,k); }
  // the hole, the eye
  hit(d,length(q-vec3(.02,.05,-.60))-.30,2.);
  hit(d,length(el)-.66,3.); if(gWant&&gId==3.) gQ=el;
  { float s=abs(length(el)-.71)-.05; vec3 v=normalize(vec3(-.10,.62,.78)); vec3 uo=vec3(1,0,0); float a1=uEye.z,a2=uEye.w; float A=dot(el,uo*cos(a1)-v*sin(a1)),B=dot(el,-uo*cos(a2)+v*sin(a2)); hit(d,smax(s,min(-A,-B),.05)*.9,4.); }
  hit(d,cap2(p,vec3(1.86+.10*uBrow,1.90+.16*uBrow,.55),vec3(1.80,1.50,1.40),.12,.09),5.);
  // pillow, blanket, mattress
  { vec3 z=p-vec3(1.2,-2.35,-.2); float pu=.30*(1.-.5*sat(length(z.xz/vec2(3.2,2.0)))); float x=box(z+vec3(0,.0,0),vec3(3.1,.70,2.0),.62)-pu; x=smax(x,-(f-.10),.30); x+=.03*sin(z.x*2.3+z.z*3.)+.012*sin(z.x*7.-z.z*4.); hit(d,x*.8,6.); hit(d,max(abs(z.y)-.07-.3*0.,abs(box(vec3(z.x,0,z.z),vec3(3.32,9.,2.22),.65))-.05)*.7,7.);
    float bl=box(p-vec3(-5.2,-1.3,0),vec3(3.0,1.9,2.6),.8)+.05*sin(p.x*4.+p.y*2.5)+.03*sin(p.y*7.); hit(d,bl*.8,8.); hit(d,box(p-vec3(0,-4.9,-.3),vec3(9.,1.85,2.9),.45)*.9,10.); }
  // moon
  if(uMoon.z>.02){ vec3 c=vec3(uMoon.xy,-4.); float x=length(p-c)-.95*uMoon.z; x=smax(x,-(length(p.xy-c.xy-vec2(.42,.24)*uMoon.z)-.80*uMoon.z),.08); hit(d,x,11.); }
  // a thought, and what is in it
  if(uBub.w>.02){ vec3 z=(p-uBub.xyz)/uBub.w; float b=length(z)-2.; if(b>.5) d=min(d,b*uBub.w); else { float x=cloud(z); hit(d,x*uBub.w*.9,12.); } for(int i=0;i<2;i++){ vec3 c=mix(vec3(1.9,2.1,.0),uBub.xyz,.18+.27*float(i)); hit(d,length(p-c)-uBub.w*(.09+.07*float(i)),12.); } }
  // the snail in the ear, and all the others
  sn(d,p,uSn.xyz,uSn.w,uSt.x,uSt.y,vec4(uSt.z,uSing*.3,uSing,uCut),0.,0.);
  if(uMob.x>.01) for(int i=0;i<6;i++){ float g=float(i); float t=sat(uMob.x*1.9-g*.16); if(t<.02) continue; float s=.52*t*(1.+.25*sin(t*PI)); vec3 c=i==0?vec3(.2,2.42,.62):i==1?vec3(2.35,1.42,.55):i==2?vec3(-1.95,1.42,1.0):i==3?vec3(2.75,-.72,1.55):i==4?vec3(-1.75,-.98,2.15):vec3(1.1,-1.02,2.35); c.y+=.36*s/.52+uMob.y*(.25+.15*sin(g*2.4)); float b=length(p-c)-1.45*s; if(b>.5){ d=min(d,b); continue; } sn(d,p,c,s,.12*sin(uT*6.+g*2.),i==1||i==3?PI:0.,vec4(.7,0.,.6*uMob.z,0.),1.,1.+g); }
  // its song, going out in rings
  if(uHumA>.01) for(int i=0;i<3;i++){ float t=fract(uHum+float(i)*.3333); vec3 z=p-uSn.xyz-vec3(-.05,.05,.35+2.1*t); float R=.50+.95*t; float x=length(vec2(length(z.xy)-R+.05*sin(atan(z.y,z.x)*9.+uT*12.),z.z))-.052*uHumA*smoothstep(0.,.12,t)*smoothstep(1.,.75,t); hit(d,x*.85,13.); }
  // tears: the snail's and the owner's
  if(uTear.x>.01){ vec3 a=uSn.xyz; for(int i=0;i<6;i++){ float t=fract(uT*1.7+float(i)*.167),sg=mod(float(i),2.)*2.-1.; vec3 c=a+uSn.w*(vec3(.90+sg*(.22+.55*t),.80+1.1*t-2.4*t*t,.42+.5*t)); hit(d,length(p-c)-.085*uTear.x*smoothstep(0.,.1,t)*smoothstep(1.,.8,t),14.); }
    float L=uTear.y; vec3 c0=vec3(1.02,1.10,1.68),c1=c0+vec3(.40,-.42,.62)*L; hit(d,min(cap2(p,c0,c1,.08,.13),cap2(p,c1,c1+vec3(.22,-1.75,.05)*sat(L*2.-1.),.13,.18))*.9,14.); }
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.30,.16,.62),vec3(.62,.55,1.05),sat(d.y*.6+.5)); float s=smoothstep(.82,.90,dot(d,normalize(vec3(.50,.66,.56))))+.35*smoothstep(.92,.96,dot(d,normalize(vec3(-.75,.35,.56)))); return c+s*(1.-smoothstep(.12,.3,gRough))*vec3(4.8,4.4,4.0); }
vec3 back(vec3 d){ vec3 c=mix(vec3(.34,.16,.80),vec3(.13,.06,.44),sat(d.y*1.5+.35)); vec2 u=vec2(atan(d.x,-d.z),d.y)*14.; vec2 i=floor(u); vec2 f=fract(u)-.5-(vec2(h21(i),h21(i+7.))-.5)*.6; float st=smoothstep(.10,.03,length(f))*step(.80,h21(i+3.))*(.7+.3*sin(uT*2.+h21(i)*20.)); return c+vec3(1.,.9,.6)*st*.8*step(.02,d.y+.15); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id>89.){ float face=smoothstep(.02,.07,gQ.z); m.alb=mix(vec3(.05,.02,.28),vec3(.45,1.,.62),face); m.gloss=1.; m.rough=.1; m.glow=face*vec3(.22,.48,.34)*(1.+.6*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id<1.5||id>3.5&&id<4.5){ float f=fbm(p*2.2); m.alb=mix(vec3(.95,.20,.012),vec3(.98,.32,.03),f)*.92; m.alb*=.93+.14*vn(p*vec3(9.,26.,9.)); vec3 q=p-EC; float bowl=smoothstep(1.,.2,length(q.xy/vec2(.95,.85)))*smoothstep(.45,-.35,q.z); m.alb=mix(m.alb,vec3(.55,.05,.06),bowl*.75); m.alb=mix(m.alb,vec3(1.,.16,.10),.45*smoothstep(.75,.1,length((p-vec3(-.45,1.35,1.2))*vec3(1.,1.,.8)))); m.gloss=.6; m.rough=.36; m.sss=1.; m.inner=vec3(1.,.18,.04); return; }
  if(id<2.5){ m.alb=vec3(.10,.0,.02); m.gloss=.2; return; }
  if(id<3.5){ vec3 q=normalize(gQ),v=normalize(vec3(-.10,.62,.78)),r=vec3(1,0,0),w=normalize(cross(r,v)); vec3 g=normalize(v*1.5+r*uEye.x+w*uEye.y); float a=acos(clamp(dot(q,g),-1.,1.)); m=Mat(vec3(.96,.95,.93),1.,.02,.2,vec3(.03),vec3(.4,.3,.3)); float ve=smoothstep(.06,.0,abs(vn(q*7.+vn(q*15.))-.5))*smoothstep(.55,1.1,a); m.alb=mix(m.alb,vec3(.95,.10,.10),ve*.75); m.alb=mix(m.alb,vec3(.10,.35,.80)*(1.-.6*smoothstep(.36,.45,a)),smoothstep(.46,.43,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(uPupil+.03,uPupil,a)); return; }
  if(id<5.5){ m.alb=vec3(.16,.03,.10)*(.7+.6*vn(p*vec3(30.,9.,9.))); m.gloss=.4; m.rough=.4; return; }
  if(id<6.5){ m.alb=vec3(.98,.62,.80); vec2 u=fract(p.xz*.9+vec2(0,.3*p.y))-.5; m.alb=mix(m.alb,vec3(1.,.86,.92),smoothstep(.20,.17,length(u))); m.gloss=.25; m.rough=.5; m.sss=.5; m.inner=vec3(.9,.3,.6); return; }
  if(id<7.5){ m.alb=vec3(.95,.20,.50); m.gloss=.4; m.rough=.3; return; }
  if(id<8.5){ float k=smoothstep(-.05,.05,sin(p.x*3.6)); m.alb=mix(vec3(.05,.20,.80),vec3(.08,.55,.95),k); m.gloss=.25; m.rough=.55; return; }
  if(id<9.5){ m.alb=vec3(.30,.01,.03); m.gloss=.8; m.rough=.2; return; }
  if(id<10.5){ m.alb=vec3(.30,.14,.70)*(.9+.1*sin(p.x*5.)); m.gloss=.2; m.rough=.6; return; }
  if(id<11.5){ m.alb=vec3(1.,.82,.25); m.gloss=.6; m.rough=.25; m.glow=vec3(.75,.55,.12); return; }
  if(id<12.5){ m.alb=vec3(.98,.16,.46); m.gloss=.7; m.rough=.25; m.sss=.9; m.inner=vec3(1.,.15,.5); m.glow=vec3(.08,.01,.05); return; }
  if(id<13.5){ m.alb=vec3(1.,.90,.20); m.gloss=1.; m.rough=.1; m.glow=vec3(.75,.58,.05)*uHumA; return; }
  if(id<14.5){ m.alb=vec3(.25,.70,1.); m.gloss=2.; m.rough=.03; m.glow=vec3(.04,.16,.26); m.sss=.8; m.inner=vec3(.1,.5,1.); return; }
  float h=gTag; vec3 bo=h<.5?vec3(.14,.80,.42):h<2.5?vec3(1.,.70,.08):h<4.5?vec3(.98,.28,.52):vec3(.22,.65,1.); vec3 sh=h<.5?vec3(.98,.14,.42):h<2.5?vec3(.10,.50,.95):h<4.5?vec3(.50,.22,.90):vec3(1.,.45,.10);
  int k=int(id-19.5); if(k==0){ vec3 s=gQ-vec3(-.18,.12,-.02); s.xy=rot(3.75)*s.xy; float r=length(s.xy),a=atan(s.y,s.x); float t=fract((log(r/.86)/.1021-a)/(2.*PI)); m.alb=mix(sh,mix(sh,vec3(1.),.62),smoothstep(.36,.30,abs(t-.5))*smoothstep(.0,.4,sin(a*11.)*.5+.5)*.55); m.gloss=1.6; m.rough=.07; m.sss=.7; m.inner=sh; return; }
  if(k==1){ m.alb=bo*(.9+.15*vn(gQ*9.)); float ck=smoothstep(.13,.04,length((vec2(abs(gQ.x-.90),gQ.y)-vec2(.19,.05))))*step(.35,gQ.z); m.alb=mix(m.alb,vec3(1.,.35,.45),ck*.7); m.gloss=1.6; m.rough=.07; m.sss=1.; m.inner=bo*vec3(.7,1.,.7); m.glow=bo*.05; return; }
  if(k==2){ vec3 q=normalize(gQ); float a=acos(clamp(dot(q,normalize(vec3(.12*sin(uT*.9),-.05,1.))),-1.,1.)); m.alb=mix(vec3(.96),vec3(.008),smoothstep(.62,.55,a)); m.gloss=1.; m.rough=.02; m.glow=vec3(.05); if(uBlink>.5&&h<.5) m.alb=bo; return; }
  if(k==3){ m.alb=vec3(.18,.0,.05); m.gloss=.8; m.rough=.2; return; }
  if(k==4){ float w=smoothstep(.55,.75,vn(vec3(gQ.xy*7.+uT*.6,uT*.8))); m.alb=mix(vec3(.01,.32,.85),vec3(.30,.85,1.),w); m.gloss=2.2; m.rough=.03; m.glow=m.alb*.22; return; }
  m.alb=mix(vec3(.95,.45,.05),vec3(1.,.86,.12),smoothstep(.6,.9,gQ.x)); m.gloss=1.; m.rough=.15; m.glow=m.alb*.12; }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){ return c; }
'''


class World:
    FONT, WIDE, BIG, LEAD, GLSL = 'Montserrat-ExtraBold.ttf', 4.3, .88, 1.10, GLSL

    def __init__(self, R):
        self.R = R; W = R.word; s = R.sung; D = R.D; self.thats, self.name, self.full, self.water, self.hairs, self.andin, self.hums, self.all, self.so = W(1, "That's"), W(1, 'name'), W(2, 'It'), W(2, 'water'), W(2, 'hairs'), W(3, 'And'), W(3, 'hums'), W(4, 'All'), W(4, 'So')
        self.stuck, self.awake, self.night, self.cant, self.listen, self.my, self.th, self.any, self.cry, self.cause, self.much, self.more, self.baby, self.threw, self.away = s('stuck'), s('awake'), s('night'), s("can't"), s('listen'), s('my'), s('thoughts'), s('anymore'), s('crying'), s('cause'), s('so'), s('more.'), s('baby'), s('threw'), s('away')
        self.im2 = s("i'm", 1); e = R.dur
        self.sfx = [('room', 0, D), ('squelch', .15, .8), ('squelch', self.thats + .05, .7), ('pop', self.name + .05, .8), ('squelch', self.full + .15, 1.1), ('trickle', self.water - .1, self.andin), ('whoosh', self.so - .1, .5), ('pop', self.awake, 1.), ('pop', self.cant - .1, .8), ('squelch', self.cry, .8)] + [('pop', self.cause + .10 + .13 * i, .9) for i in range(6)] + [('drip', self.cry + .3 * i, .8) for i in range(4)] + [('whoosh', self.threw + .12, .9), ('squelch', e - .30, 1.2)]

    def at(self, t):
        R = self.R; D, e = R.D, R.dur; since, to, n = R.beat(t); q = since / max(since + to, 1e-3); on = t >= D - .02; loop = ease(t, e - .20, e - .05); beat = np.exp(-since * 8) * on * (1 - loop); bounce = hop(q) * on * (1 - loop); HP = np.pi / 2
        S0 = np.array([-.12, .02, 1.98])                                              # where the snail sits
        roll = float(keys(t, [(0, -HP), (self.thats, -HP + .10), (self.full, -HP - .06), (self.andin, -HP + .10), (self.so - .15, -HP + .02), (D + .25, 0), (e - .20, 0), (e - .05, -HP)]))
        cam = keys(t, [(0, (.35, -.25, 8.4)), (self.thats, (.10, .10, 7.6)), (self.full, (.05, .15, 7.2)), (self.water, (-.35, .10, 6.9)), (self.andin, (-.1, -.55, 7.0)), (self.hums + .3, (.6, -.8, 9.0)), (self.so - .15, (.3, -.6, 9.4)), (D + .25, (-.2, 2.3, 16.6)), (self.cant, (.9, 2.4, 16.3)), (self.any, (-.8, 2.3, 16.2)), (self.cry, (-.3, 2.1, 15.6)), (self.much, (.8, 2.3, 16.3)), (self.threw, (.0, 2.4, 16.6)), (e - .20, (-.2, 2.3, 16.4)), (e - .05, (.35, -.25, 8.4))])
        tgt = keys(t, [(0, (-.32, -.02, 1.8)), (self.full, (-.30, .02, 1.8)), (self.water, (-.36, -.16, 1.9)), (self.andin, (-.36, -.16, 1.9)), (self.hums + .3, (-.30, .0, 1.8)), (self.so - .15, (-.30, .0, 1.8)), (D + .25, (.05, 1.75, .6)), (e - .20, (.05, 1.75, .6)), (e - .05, (-.32, -.02, 1.8))])
        cam = cam + np.array([0, 0, -.24 * beat])
        # the snail: upright in the picture while the camera is rolled, so it lies on its side in the bed's world; it stays that way in the ear
        out = 1 - .22 * np.exp(-t * 6) * (t < 1.5); s = .66 * out; pos = S0 + np.array([.02 * np.sin(t * 1.9), 0, .03 * np.sin(t * 2.3)]); rz = HP + .06 * np.sin(t * 1.6); ry = .10 * np.sin(t * 1.1); up = .55 + .1 * np.sin(t * 2.2); sing = .12; blink = 1. if (t * .43 + .55) % 1 > .965 else 0.
        up += .55 * hop(np.clip((t - self.thats) / .9, 0, 1)); cut = ease(t, self.full + .05, self.water) * (1 - ease(t, D + .1, D + .5)); hum = 0.
        if self.andin < t < self.stuck + .2 or on: hum = ease(t, self.hums - .10, self.hums + .12) * (1 - ease(t, self.im2 - .35, self.im2 - .1)); sing = max(.12, hum * (.55 + .45 * np.sin(t * 15)))
        if on: rz = HP + .16 * np.sin(np.pi * (n + q)); up = .6 + .3 * bounce
        k = ease(t, D + .05, D + .45) * (1 - loop); rz -= (HP) * k; pos = pos + np.array([.0, .10, .45]) * k; s *= 1 + .16 * k                                                                                                        # it turns with the picture
        tear = tl = 0.; mob = (0, 0, 0); bub = (0, 0, 0, 0); moon = (-1.55, 5.0, 0.); gx, gy = 0., .15; l1, l2 = .22, -.35; brow = .2; mouth = .15; pup = .20
        if self.so - .2 < t or on: mm = min(1.08, max(0, spring(t - self.awake + .05, 7, 13))) * (1 - loop); moon = (-2.3, 7.7 + .06 * np.sin(t * 2), mm * 1.15); k = ease(t, self.stuck - .1, self.awake + .05); l1, l2 = .10 + .95 * k, -.10 - .75 * k
        if on:
            gx = .30 * np.sin(t * 2.2); gy = .10; brow = .9; mouth = .2; pup = .16 + .03 * beat; tw = .30 * (((t - self.awake) % .85) < .09) * (self.night < t < self.cry); l1 -= tw * 2; l2 += tw * 1.5
            if self.cant - .15 <= t < self.im2:
                k = min(1.08, max(0, spring(t - self.cant + .12, 7, 13))); shove = ease(t, self.my - .1, self.th + .1); go = ease(t, self.any - .05, self.any + .75); shake = .07 * np.sin(t * 38) * shove * (1 - go); bub = (.05 + shake + 5.5 * go ** 2, 4.35 + .06 * np.sin(t * 3) + 1.6 * go ** 2, .3, 1.62 * k * (1 - .06 * shove * abs(np.sin(t * 19)))); gx = .45 + .3 * go; brow = 1.1; hum = max(hum, .6 + .4 * shove) * (1 - ease(t, self.any + .5, self.im2 - .1))
            if t >= self.im2 - .05:
                tear = ease(t, self.im2 - .05, self.cry + .05) * (1 - ease(t, self.baby - .1, self.baby + .15)); tl = tear * min(1, (t - self.im2 + .05) / 1.3); sing = .75 * tear + .1; mouth = .15 + .55 * tear + .1 * bounce; brow = -.5 * tear + .4; l2 = -.85 + .40 * tear; l1 = 1.05 - .50 * tear; gy = .35
            if t >= self.cause - .1: mob = (ease(t, self.cause, self.more - .2) * (1 - ease(t, self.threw - .1, self.away - .05)), bounce, .5 + .5 * np.sin(t * 13)); gx = .55 * np.sin(t * 5.5) * (t < self.baby); brow = brow * .5 + .5
            if self.baby - .05 <= t: gx, gy = .1, .55; l1, l2 = .8, -.7; brow = .1; mouth = .1
            if t >= self.threw - .05:                                                    # thrown out in a high arc, and straight back in
                k = np.clip((t - self.threw + .02) / (e - .14 - self.threw), 0, 1); a = np.sin(np.pi * k); pos = pos + np.array([1.9 * a * (1 - .3 * k), 4.6 * a, 1.3 * abs(np.sin(2 * np.pi * k)) - 1.4 * a ** 3]) ; rz += 4 * np.pi * ease(k, 0, 1); s *= 1 + .10 * a; sing = .9 * a + .1; up = .9; l1, l2 = 1.1 - .8 * k, -.9 + .5 * k; gx, gy = .6 * a, .3
        if loop > 0: l1, l2, brow, mouth, gx, gy = [a * (1 - loop) + b * loop for a, b in zip((l1, l2, brow, mouth, gx, gy), (.22, -.35, .2, .15, 0, .15))]
        if on and tear == 0 and mob[0] == 0 and self.cry < t: pass
        kz = roll; key0 = np.array([.45, .66, .60]); c, sn = np.cos(roll), np.sin(roll); key = np.array([c * key0[0] + sn * key0[1], -sn * key0[0] + c * key0[1], key0[2]]) if abs(roll) > .02 else key0; key = key / np.linalg.norm(key)          # the light turns with the picture, so the ear is lit from above both ways
        u = dict(uCam=cam, uTgt=tgt, uFov=2.55, uRoll=roll, uSn=(*pos, s), uSt=(rz, ry, up), uEye=(gx, gy, l1, l2), uBub=bub, uTear=(tear, tl, 0, 0), uMob=mob, uMoon=moon, uCut=cut, uHum=(t * .85) % 1, uHumA=hum, uSing=min(1., sing), uBrow=brow, uMouth=mouth, uBlink=blink, uNose=0., uPlug=0., uWave=0., uPupil=pup,
                 uPanel=(.0, 3.35, 2.3), uPanelYaw=.05 * np.sin(t * 1.6), uDeep=.20, uFromTop=5., uWater=-99., uChop=0., uSea=(0, 0, 0),
                 uKey=key, uKeyC=(1.16, 1.06, 1.04), uFillC=(.24, .20, .40), uRimC=(.40, .28, .70), uLampC=(.7, 1., .8), uLamp=(0, 4.2, 5.0, .30 * on), uFar=44., uFogK=.002)
        d = float(np.linalg.norm(cam - np.array([-.2, 0, 2.2])))
        return u, dict(dof=.6 if t < self.so else .2, focus=d, near=1.3 + 3 * on, far=1.0 + 5 * on, gain=1., sat=1.22)
