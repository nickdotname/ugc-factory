"""The waiting room: where a text goes when nobody answers it. Three speech bubbles are the cast: 0 "hey" (nine hours in, he has a beard), 1 the double
text, 2 the answer. One bench each side of a lift door; a sign over it that only knows DELIVERED, three dots, and READ."""
import numpy as np
from factlyric.worlds import ease, keys, hop, spring

SONG, SUNG, END, WAIT = 'subway-maintenance', 59.55, 67.86, .60
TITLE, TITLE_Y, TITLE_SIZE, CAP_Y = ['your text', '9 hours later'], 560, 104, 1480
ROWS = [["I'm the", 'main show,'], ['yeah I show up', 'to the set late.'], ['Take your', 'girl home'], ["while you're just", 'tryna get laid.'], ["Yeah I'm talking", 'out of nothing.'], ["I'm down in", 'the dumps'], ["while I'm", 'simply bluffing.']]
LINES = [('hey', 'driving', .18, "He's probably just driving."), ('double', 'double', .62, "Hi! I'm the double text."), ('hey', 'ohno', .08, 'Oh, no.'), ('double', 'know', .10, 'I know.'), ('hey', 'typing', .44, "He's typing! He's typing!"), ('double', 'stopped', .54, 'He stopped.')]
TAGS = [('hey', 300), ('lol nvm', 224), ('k', 400), ('DELIVERED', 176), ('READ', 250), ('3%', 200)]

GLSL = r'''
#define STEPS 150
#define STRIDE .88
uniform sampler2D uTags; uniform vec4 uA[3], uB[3], uC[3], uHand[3], uFeet[3]; uniform vec3 uDots; uniform float uDoor, uShow, uSign, uClock, uBlue, uCarpet, uSweat, uBeard, uBurst, uLift, uDance;
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
float lids(vec3 q,float r,float up,float lo){ float s=abs(length(q)-r-.040)-.036; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.04); }
float tag(vec2 u,float i){ if(abs(u.x)>.5||abs(u.y)>.5) return 0.; return texture(uTags,vec2(u.x+.5,1.-(i+.5-u.y)/6.)).r; }
// a character in its own space: the middle of the bubble is the origin
float guy(vec3 p,int i,inout float d){
  vec4 A=uA[i],B=uB[i],C=uC[i]; float s=A.w; vec3 q=(p-A.xyz)/s; float bd=length(q-vec3(0,-.1,.1))-1.75; if(bd>.35&&!gExact){ d=min(d,bd*s); return d; } if(bd>.6) return d;
  float id=float(i)*10.; vec3 w=q; q.xz=rot(B.x)*q.xz; q.xy=rot(B.y)*q.xy; q/=vec3(1./sqrt(B.z),B.z,1./sqrt(B.z)); float m=i==2?-1.:1., wd=i==1?.94:i==2?.62:.80, ht=i==1?.62:.60;
  float b=box(q-vec3(0,0,0),vec3(wd,ht,.42),.40); vec3 a=vec3(m*(wd-.28),-ht+.24,0.); b=smin(b,cap2(q,a,a+vec3(m*.34,-.30,0.),.24,.10),.16); b=smin(b,cap2(q,a+vec3(m*.34,-.30,0),a+vec3(m*.50,-.31,0),.09,.035),.06);
  vec3 mo=q-vec3(0,-.33,.42); float mr=.05+.16*B.w; b=smax(b,-ell(mo,vec3(.15+.05*B.w,mr,.20)),.035);
  float x=b*s; if(x<d){ d=x; if(gWant){ gId=id+1.; gQ=q; gTag=float(i); if(ell(mo,vec3(.16+.05*B.w,mr+.012,.215))<.0) gId=id+2.; } }
  vec3 e=vec3(abs(q.x)-(i==2?.25:.30),q.y-ht-.02,q.z-.16); float er=i==2?.21:.25;
  if(i==2){ // the answer wears sunglasses
    vec3 g=e-vec3(0,-.02,.17); float gl=min(box(g-vec3(.01,0,0),vec3(.225,.17,.05),.05),box(vec3(q.x,g.y-.09,g.z),vec3(.12,.030,.030),.025)); gl=min(gl,cap2(e,vec3(.22,.05,.18),vec3(.34,.05,-.30),.028,.028)); gl*=s; if(gl<d){ d=gl; if(gWant) gId=25.; }
    float bl=(length(e)-er)*s; bl=min(bl,1e3); if(bl<d){ d=bl; if(gWant) gId=21.,gQ=vec3(9); } }
  else { float x1=(length(e)-er)*s; if(x1<d){ d=x1; if(gWant){ gId=id+3.; gQ=vec3(q.x-(q.x<0.?-1.:1.)*.30,e.yz); gTag=float(i); } } float x2=lids(e,er,C.z,C.w)*.9*s; if(x2<d){ d=x2; if(gWant){ gId=id+1.; gQ=vec3(9); } } }
  // arms and legs are noodles; they are bent by where the hands and the feet are
  for(int k=0;k<2;k++){ float n=k==0?-1.:1.; vec2 hd=k==0?uHand[i].xy:uHand[i].zw; vec3 sh=vec3(n*(wd-.03),-.10,.08),h=vec3(hd,.42),el=mix(sh,h,.5)+vec3(n*.13,-.10,-.02); float y=smin(cap2(q,sh,el,.085,.075),cap2(q,el,h,.075,.070),.05); y=smin(y,length(q-h)-.125,.05); y*=s; if(y<d){ d=y; if(gWant){ gId=id+1.; gQ=vec3(9); } }
    vec2 ft=k==0?uFeet[i].xy:uFeet[i].zw; vec3 hp=vec3(n*.27,-ht+.08,.12),f=vec3(n*.27,ft.x,ft.y),kn=vec3(n*.29,mix(hp.y,ft.x,.35),max(ft.y,.2)*.95); float l=smin(cap2(w,hp,kn,.095,.085),cap2(w,kn,f,.085,.080),.06)*s; if(l<d){ d=l; if(gWant){ gId=id+1.; gQ=vec3(9); } } float so=smax(ell(w-f-vec3(0,-.02,.09),vec3(.155,.13,.25)),-(w.y-f.y+.10),.03)*s; if(so<d){ d=so; if(gWant) gId=id+4.; } }
  if(i==0&&uBeard>.02){ vec3 v=q-vec3(.03*sin(uT*1.3),-.56,.52); float lx=v.x/(1.-.42*sat(-v.y*1.1)); float r=ell(vec3(lx,v.y+.20*uBeard,v.z),vec3(.42,.52*uBeard,.19)); r+=.016*sin(lx*52.+2.5*sin(v.y*7.))+.010*sin(lx*23.-3.*v.y)+.02*(vn(q*7.)-.5); vec3 mu=vec3(abs(q.x)-.15,q.y+.20+.25*sat(abs(q.x)-.1),q.z-.47); r=min(r,ell(mu,vec3(.20,.060,.07))+.012*sin(q.x*40.)); r=max(r,-ell(mo-vec3(0,0,.12),vec3(.12+.05*B.w,mr*.8,.3))); r*=.62*s; if(r<d){ d=r; if(gWant) gId=5.; } }
  if(i==1&&uSweat>.01) for(int k=0;k<2;k++){ float f=fract(uT*.55+float(k)*.45); vec3 v=q-vec3(-.80+1.60*float(k),.40-.75*f,.36); float r=smin(length(v)-.055,length(v-vec3(0,.075,0))-.020,.07)*s; if(f<.85&&r<d){ d=r; if(gWant) gId=15.; } }
  return d; }
float chair(vec3 p){ vec3 q=p; float a=box(q-vec3(0,.98,.05),vec3(.86,.10,.62),.09); q.y-=1.0; float b=box(vec3(q.x,q.y-.80,q.z+.56+.10*q.y),vec3(.86,.72,.09),.08); return smin(a,b,.16); }
float map(vec3 p){
  float d=1e3; hit(d,p.y,40.);
  float hole=box(p-vec3(0,2.0,-3.6),vec3(.92,2.02,3.1),.10); { float wl=smax(p.z+1.55,-hole,.10); hit(d,wl,41.); } hit(d,max(box(p-vec3(0,.17,-1.52),vec3(9.,.17,.09),.04),1.24-abs(p.x)),42.);
  // the door, its frame of bulbs, what is behind it
  if(p.z>-.7&&!gExact) d=min(d,p.z+1.22); else { vec3 q=p; q.x=abs(q.x); hit(d,box(q-vec3(.46+uDoor*.95,2.,-1.82),vec3(.455,2.0,.07),.04),43.); if(gWant&&gId==43.) gQ=q-vec3(.46+uDoor*.95,2.,0); hit(d,p.z+4.3,44.);
    float fr=max(box(p-vec3(0,2.05,-1.5),vec3(1.20,2.30,.13),.12),-box(p-vec3(0,1.9,-1.5),vec3(.90,2.12,.5),.06)); hit(d,fr,45.);
    vec3 b=p-vec3(0,0,-1.36); float y=clamp(floor((b.y-.35)/.42+.5),0.,9.); float r=length(vec3(abs(b.x)-1.05,b.y-.35-y*.42,b.z))-.085; float x=clamp(floor(b.x/.42+.5),-2.,2.); r=min(r,length(vec3(b.x-x*.42,b.y-4.20,b.z))-.085); hit(d,r,46.); }
  // the sign
  { vec3 q=p-vec3(0,4.92+uLift,-1.38); hit(d,box(q,vec3(1.10,.33,.14),.10),47.); if(gWant&&gId==47.) gQ=q; if(uDots.x+uDots.y+uDots.z>.01) for(int k=0;k<3;k++){ float h=k==0?uDots.x:k==1?uDots.y:uDots.z; hit(d,length(q-vec3(-.44+.44*float(k),-.04+.12*h,.18))-.135*min(1.,h*9.),48.); } }
  // the clock, the battery
  { vec3 q=p-vec3(-1.68,4.86+uLift,-1.45); hit(d,cyl(q.xzy,.40,.10,.05),49.); if(gWant&&gId==49.) gQ=q; hit(d,(length(vec2(length(q.xy)-.41,q.z-.05))-.065),50.); float a=uClock*6.2832,b=a/12.; hit(d,min(cap2(q,vec3(0,0,.15),vec3(sin(a)*.28,cos(a)*.28,.15),.026,.018),cap2(q,vec3(0,0,.13),vec3(sin(b)*.21,cos(b)*.21,.13),.036,.026)),51.); }
  { vec3 q=p-vec3(1.70,4.88+uLift,-1.42); float o=max(box(q,vec3(.46,.25,.10),.09),-box(q-vec3(0,0,.1),vec3(.38,.17,.14),.05)); o=min(o,box(q-vec3(.52,0,0),vec3(.05,.10,.07),.03)); hit(d,o,50.); hit(d,box(q-vec3(-.31,0,.03),vec3(.045,.14,.06),.03),52.); }
  // the benches
  { vec3 q=p; q.x=abs(q.x)-1.20; float bd=box(q-vec3(0,1.32,0),vec3(1.05,1.40,.85),.1); if(bd>.4&&!gExact) d=min(d,bd); else { hit(d,chair(q),53.); vec3 l=vec3(abs(q.x)-.66,q.y,abs(q.z-.02)-.38); hit(d,cap2(l,vec3(0,.95,0),vec3(.06,.03,.05),.045,.040),50.); } }
  // the carpet comes out of the door by itself
  if(uCarpet>.01){ float z1=-3.9+uCarpet*7.0; hit(d,box(p-vec3(0,.02,(z1-3.9)*.5),vec3(.72,.030,(z1+3.9)*.5),.02),54.); float rr=.10+.26*(1.-uCarpet); if(uCarpet<.99) hit(d,cyl((p-vec3(0,rr,z1)).yxz,rr,.72,.03),54.); }
  for(int i=0;i<3;i++) guy(p,i,d);
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.16,.09,.07),vec3(.50,.44,.42),sat(d.y*.6+.5)); c=mix(c,vec3(.10,.05,.26)+vec3(.25,.12,.45)*sat(d.y),uShow); c=mix(c,vec3(.03,.07,.20),uBlue); float s=smoothstep(.80,.88,dot(d,normalize(vec3(-.45,.66,.60))))+.35*smoothstep(.92,.96,dot(d,normalize(vec3(.75,.35,.56)))); return c+(1.-smoothstep(.12,.3,gRough))*vec3(4.2)*s*(1.-.55*uShow)*(1.-.5*uBlue); }
vec3 back(vec3 d){ return mix(vec3(.8,.5,.2),vec3(.10,.03,.2),uShow); }
void eye(vec3 q0,vec2 look,vec3 ic,float pu,out Mat m){ vec3 q=normalize(q0),g=normalize(vec3(look,1.4)); float a=acos(clamp(dot(q,g),-1.,1.)); m=Mat(vec3(.95,.95,.93),.55,.02,.2,vec3(0),vec3(.4,.35,.35)); m.alb=mix(m.alb,ic*(1.-.6*smoothstep(.52,.62,a)),smoothstep(.62,.59,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(pu+.03,pu,a)); m.glow=m.alb*.12; }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id>89.){ float face=smoothstep(.24,.29,gQ.z); m.alb=mix(vec3(.93,.02,.30),vec3(1.,.97,.92),face); m.gloss=mix(.2,1.,face); m.rough=.08; m.glow=mix(vec3(.24,.0,.07),vec3(.74,.70,.62),face)*(1.+.5*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id<29.){ float k=floor(id/10.),j=id-k*10.; vec3 col=k<.5?vec3(.015,.20,.96):k<1.5?vec3(.015,.36,.98):vec3(.88,.88,.92);
    if(j<1.5){ m.alb=col; m.gloss=1.7; m.rough=.06; m.sss=.45; m.inner=col*.9; if(gQ.z>.25&&gQ.z<5.){ vec2 u=k<.5?(gQ.xy-vec2(0,.13))/vec2(1.50,.75):k<1.5?(gQ.xy-vec2(0,.16))/vec2(1.66,.83):(gQ.xy-vec2(0,.12))/vec2(1.56,.78); float c=tag(u,k); m.alb=mix(m.alb,k<1.5?vec3(1.):vec3(.012),c); m.glow=k<1.5?vec3(.28)*c:vec3(0); } return; }
    if(j<2.5){ float to=smoothstep(.02,-.05,gQ.y+.33+.02+.10*uB[int(k)].w-.05); m.alb=mix(vec3(.05,.005,.02),vec3(.95,.13,.20),to*step(.2,uB[int(k)].w)); m.gloss=.6; m.rough=.2; return; }
    if(j<3.5){ eye(gQ,uC[int(k)].xy,k<.5?vec3(.55,.30,.08):vec3(.05,.55,.35),k<.5?.30:.24,m); return; }
    if(j<4.5){ m.alb=k<.5?vec3(.95,.93,.88):k<1.5?vec3(1.,.36,.04):vec3(.95,.02,.12); m.gloss=1.6; m.rough=.06; return; }
    if(k<.5){ m.alb=vec3(.98,.98,1.); m.gloss=.2; m.rough=.6; m.sss=.5; m.inner=vec3(.7,.7,.74); return; }
    if(k<1.5){ m.alb=vec3(.60,.88,1.); m.gloss=2.5; m.rough=.02; m.sss=1.; m.inner=vec3(.6,.9,1.); m.glow=vec3(.12,.18,.22); return; }
    m.alb=vec3(.006); m.gloss=3.5; m.rough=.02; return; }
  if(id<40.5){ vec2 u=p.xz/.78+.5; vec2 i=floor(u),f=fract(u)-.5; float g=smoothstep(.490,.470,max(abs(f.x),abs(f.y))); m.alb=mod(i.x+i.y,2.)<1.?vec3(.96,.80,.60):vec3(.86,.05,.06); m.alb=mix(vec3(.5,.2,.15),m.alb,g); float od=mod(i.x+i.y,2.); m.glow=m.alb*(od<1.?max(0.,uDance):max(0.,-uDance))*vec3(1.5,1.1,1.0); m.gloss=1.3; m.rough=.08; return; }
  if(id<41.5){ float w=.46; float f=fract(p.x/w+.5)-.5; float hi=smoothstep(2.05,2.12,p.y); if(abs(n.z)>.5) n=normalize(n+vec3(f*mix(1.5,.0,hi),0,0)); m.alb=mix(vec3(.98,.36,.005),vec3(1.,.56,.03),hi); m.alb*=1.-.35*smoothstep(.05,.0,abs(p.y-2.06)); m.gloss=mix(1.2,.35,hi); m.rough=mix(.12,.5,hi); m.sss=.2; m.inner=vec3(1.,.5,.05); return; }
  if(id<42.5){ m.alb=vec3(.95,.93,.88); m.rough=.15; return; }
  if(id<43.5){ m.alb=vec3(.005,.36,.36); float g=smoothstep(.02,.0,abs(max(abs(gQ.x)-.30,abs(gQ.y)-1.72))-.012); m.alb*=1.-.55*g; m.gloss=1.8; m.rough=.10; return; }
  if(id<44.5){ vec2 u=p.xy-vec2(0,1.9); float a=atan(u.y,u.x),r=length(u); float s=smoothstep(-.08,.08,sin(a*9.+uBurst)); vec3 c=mix(vec3(1.,.30,.05),vec3(1.,.80,.12),s); m.alb=c; m.gloss=0.; m.glow=c*(.45+1.3*exp(-r*.9)); return; }
  if(id<45.5){ m.alb=vec3(.86,.03,.22); m.gloss=1.6; m.rough=.07; m.sss=.3; m.inner=vec3(.9,.05,.2); return; }
  if(id<46.5){ float k=mod(floor((p.y-.35)/.42+.5)+floor(p.x/.42+.25),2.); float on=uShow*(.65+.35*sin(uT*7.5+k*3.14159)); m.alb=mix(vec3(.80,.72,.62),vec3(1.,.9,.6),on); m.gloss=2.; m.rough=.03; m.glow=vec3(2.6,1.9,.8)*on; return; }
  if(id<47.5){ m.alb=vec3(.045,.035,.07); m.gloss=1.8; m.rough=.05; if(gQ.z>.08){ vec2 u=gQ.xy/vec2(1.96,.98); float a=tag(u,3.)*sat(1.-uSign),b=tag(u,4.)*sat(uSign-1.); m.glow=a*vec3(.95,.92,.85)+b*vec3(2.6,.18,.25); } return; }
  if(id<48.5){ m.alb=vec3(.80,.80,.86); m.gloss=2.; m.rough=.04; m.glow=vec3(.35,.35,.42); return; }
  if(id<49.5){ float a=atan(gQ.x,gQ.y)/6.2832*12.,r=length(gQ.xy); float k=smoothstep(.10,.06,abs(fract(a+.5)-.5))*step(.28,r)*step(r,.345); m.alb=mix(vec3(.98,.97,.93),vec3(.03),k); m.gloss=.8; m.rough=.1; return; }
  if(id<50.5){ m.alb=vec3(.55,.55,.60); m.gloss=3.6; m.rough=.04; return; }
  if(id<51.5){ m.alb=vec3(.02); m.gloss=1.; return; }
  if(id<52.5){ m.alb=vec3(1.,.03,.05); m.glow=vec3(1.4,.05,.08)*(.6+.4*sin(uT*4.)); return; }
  if(id<53.5){ m.alb=vec3(.005,.42,.40); m.gloss=1.6; m.rough=.08; m.sss=.3; m.inner=vec3(.02,.6,.5); return; }
  m.alb=vec3(.80,.01,.07); m.gloss=.25; m.rough=.55; if(abs(p.x)>.60&&abs(p.x)<.66) m.alb=vec3(1.,.70,.10); }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){ return c; }
'''


class World:
    FONT, WIDE, BIG, LEAD, DROPS, GLSL = 'Montserrat-ExtraBold.ttf', 1.98, .43, 1.10, False, GLSL

    def __init__(self, R):
        self.R = R; s = R.sung; D = R.D; L = R.starts; self.L = L; self.main, self.late, self.take, self.girl, self.home, self.while_, self.laid, self.nothing, self.down, self.dumps, self.while2, self.bluff = s("I'm"), s('late'), s('take'), s('girl'), s('home'), s('while'), s('laid'), s('nothing'), s('down'), s('dumps'), s('while', 1), s('bluffing'); self.talk = s('talking'); self.show = s('show', 1)
        self.says = [t for hf in R.rows for r in hf['rows'] for _w, t in r]; self.swap = self.laid + .30        # from here on it is "hey" who sings
        self.fall = L['double'] - .42; self.title_off = self.fall - .25; self.fast = [(self.fall - .45, self.fall + .03), (self.laid - .4, self.laid + .7), (self.home - .1, self.home + .4)]; self.drop = self.late - .28; self.dots = L['typing'] - .42; self.stop = L['stopped'] - .42; e = R.dur
        self.sfx = [('tick', x, 1) for x in np.arange(.15, self.fall - .2, .5)] + [('thud', self.fall, 1.), ('squelch', self.fall + .02, .6)] + [('blip', self.dots + .22 * i, 1) for i in range(int((self.stop - self.dots) / .22))] + [('ding', D - .52, 1.), ('slide', D - .30, 1.), ('whoosh', self.home, .5), ('slide', self.laid + .30, .5)]

    def mouth(self, t, times, k=.9):
        o = 0.
        for a in times:
            x = t - a + .04
            if 0 < x < .4: o = max(o, min(1, x / .05) * np.exp(-max(0, x - .05) * 6.))
        return k * o

    def at(self, t):
        R, L = self.R, self.L; D, e = R.D, R.dur; since, to, nb = R.beat(t); on = t > D; ph = since / max(since + to, 1e-3); bt = (.5 + .5 * np.cos(2 * np.pi * ph)) * ease(t, D, D + .25)      # a swing, never a kick: motion stays smooth on the drums
        end = ease(t, e - .55, e - .08); go = ease(t, self.home - .10, self.while_ + .75); show = ease(t, D - .10, D + .12) * (1 - ease(t, self.laid + .35, self.talk + .5)); show = max(show, 0)
        blue = ease(t, self.down - .10, self.down + .30) * (1 - ease(t, self.while2, self.while2 + .5)); door = ease(t, D - .30, D + .10) * (1 - ease(t, self.laid + .30, self.laid + .66)); lift = 2.6 * ease(t, D - .08, D + .22) * (1 - ease(t, e - .55, e - .12)); sig = 2. if D - .52 < t < e - .5 else 0.
        # hey: sunk in his seat, up when it types, out of it when the answer is what it is
        sit = np.array([-1.10, 1.72, .32]); A, B, C, HD, FT = [np.zeros((3, 4), 'f4') for _ in range(5)]; j = spring(t - self.fall, 7, 20) if t > self.fall else 0; kick = np.exp(-max(0, t - self.fall) * 6) * np.sin(max(0, t - self.fall) * 26) if t > self.fall else 0
        up = ease(t, self.dots + .1, self.dots + .3) * (1 - ease(t, self.stop + .1, self.stop + .5)); awe = ease(t, D - .45, D - .2) * (1 - ease(t, self.laid, self.nothing)); slump = blue; cool = ease(t, self.while2 + .05, self.while2 + .35) * (1 - end)
        breathe = .012 * np.sin(t * 2.2); bob = .10 * bt * (1 - blue) * (1 - end)
        A[0] = (*(sit + [0, .16 * up + .08 * awe - .16 * slump + bob + .10 * abs(kick) * 1, .05 * up]), .92); B[0] = (.24 - .24 * ease(t, .1, .8) + .30 * ease(t, self.fall, self.fall + .2) * (1 - ease(t, self.dots, self.dots + .3)) + .22 * awe - .1 * cool, .07 * np.sin(t * .9) * (1 - up) - .10 * slump + .10 * cool, 1 + breathe + .08 * up + .05 * awe - .13 * slump + .05 * kick, 0)
        A0t = R.words_of('hey'); B[0, 3] = self.mouth(t, A0t) if not on else self.mouth(t, [x for x in self.says if x > self.swap]) + .35 * awe * (t < self.laid)
        lx, ly, ul, ll = .25 * np.sin(t * .8), .10 + .25 * ease(t, 0, .4) * (1 - ease(t, .9, 1.2)), .34, -.62
        k = ease(t, self.fall + .02, self.fall + .14) * (1 - ease(t, self.dots, self.dots + .15)); lx, ly, ul = lx * (1 - k) + .95 * k, ly * (1 - k), ul + .75 * k * np.exp(-max(0, t - self.fall - .3) * 1.1)
        k = ease(t, self.dots + .02, self.dots + .16) * (1 - ease(t, self.stop + .5, self.stop + .8)); lx, ly, ul, ll = lx * (1 - k) + .55 * k, ly * (1 - k) + .85 * k, ul * (1 - k) + 1.25 * k, ll * (1 - k) - 1.0 * k
        k = awe; lx, ly, ul, ll = lx * (1 - k) + .70 * k, ly * (1 - k) - .05 * k, ul * (1 - k) + 1.2 * k, ll * (1 - k) - 1.0 * k
        k = blue; lx, ly, ul = lx * (1 - k), ly * (1 - k) - .55 * k, ul * (1 - k) + .12 * k; k = cool; lx, ly, ul = lx * (1 - k) - .9 * k, ly * (1 - k) + .45 * k, ul * (1 - k) + .45 * k
        if any(abs(t - x) < .055 for x in (.95, self.fall - .5, self.nothing + .2)): ul = -.5
        C[0] = lx, ly, ul, ll; h = .30 * up; HD[0] = -.62, -.62 + h * 2.2 + .25 * cool, .62, -.62 + h * 2.4 + .5 * cool; sw = .10 * np.sin(t * 2.6); FT[0] = -1.42, .82 + sw * (1 - up), -1.42, .82 - sw * (1 - up)
        # the double text: from the ceiling into the seat next door, then off with the answer
        st = np.array([1.04, 1.74, .32]); y = max(0., 5.4 * (1 - ((t - self.fall + .42) / .42) ** 2)) if t < self.fall else 0.
        if t < self.fall - .42: y = 6.
        pos = st + [0, y, 0]; yaw = -.22; tilt = .10 * np.exp(-max(0, t - self.fall) * 4) * np.sin(max(0, t - self.fall) * 18) if t > self.fall else .25; sq = 1 + (.12 if t < self.fall else -.34 * np.exp(-(t - self.fall) * 7) * np.cos((t - self.fall) * 22)); feet = (-1.40, .80); walk = 0.
        if t > self.girl - .2:                                             # down from the seat, over to him, out through the door together
            p1 = np.array([.98, 1.32, .95]); w1 = ease(t, self.girl - .2, self.home); ax = ease(t, self.home - .16, self.home + .22); g2 = ease(t, self.home + .10, self.while_ + .95); pos = st * (1 - w1) + p1 * w1; pos = np.array([pos[0] * (1 - ax) + .16 * ax, pos[1], pos[2] * (1 - g2) - 3.2 * g2]);      # first in front of the door, then through it, not through the chair
            pos[1] += .45 * hop(w1); feet = (-1.40 * (1 - w1) - 1.22 * w1, .80 * (1 - w1) + .05 * w1); yaw = -.35 * (1 - go) + 3.1 * ease(t, self.home - .05, self.home + .35); walk = w1
        hopy = .12 * abs(np.sin((t - self.girl) * 11)) * walk; A[1] = (*(pos + [0, hopy + .07 * bt * (1 - walk), 0]), .92 if self.fall - .45 < t < self.laid + .62 else .0001); B[1] = yaw, tilt + .07 * np.sin(t * 11) * walk, sq + breathe, self.mouth(t, R.words_of('double')) + (.45 * ease(t, D - .2, D) if on else .18 * (t > self.fall))
        gx, gy = -.75, .05; k = up; gx, gy = gx * (1 - k) - .55 * k, gy + .8 * k; k = ease(t, D - .3, D - .1); gx, gy = gx * (1 - k) - .75 * k, gy * (1 - k) - .1 * k; C[1] = gx, gy, .95 + .35 * max(up, k) + .1 * np.sin(t * 3), -.95
        wv = .28 * np.sin(t * 13) * ease(t, L['double'] - .1, L['double'] + .1) * (1 - ease(t, L['double'] + 1.0, L['double'] + 1.3)); wu = ease(t, L['double'] - .1, L['double'] + .1) * (1 - ease(t, L['double'] + 1.0, L['double'] + 1.3)); wu = max(wu, up, .9 * ease(t, D - .2, D) * (1 - walk)); HD[1] = -.50 - .55 * wu, -.55 + .75 * wu, .50 + .60 * wu + wv * .5, -.55 + 1.0 * wu; fw = .28 * np.sin(t * 11) * walk; FT[1] = feet[0] + .1 * max(0, fw), feet[1] + fw, feet[0] + .1 * max(0, -fw), feet[1] - fw
        # the answer
        kz = -3.2 + 4.75 * ease(t, D - .12, D + .74); kx = 0.; ky = .84
        if t > self.home - .1: gk = ease(t, self.home - .10, self.while_ + .40); kz = kz * (1 - gk) - 3.4 * gk; kx = -.42 * hop(gk) - .30 * gk
        st_ = (t - D) * 11; mv = 1 - ease(t, D + .64, D + .84) + go * (go < 1); A[2] = kx, ky + .10 * abs(np.sin(st_)) * mv + .09 * bt * (1 - mv), kz, .84 if D - .3 < t < self.laid + .62 else .0001
        B[2] = .18 * np.sin(st_) * mv + .30 * ease(t, self.take - .1, self.take + .2) * (1 - go) + 3.0 * ease(t, self.home - .1, self.home + .3), .10 * np.sin(st_) * mv + .09 * (1 - mv) * (1 if nb % 2 else -1) * np.sin(np.pi * ph), 1 + .07 * bt, self.mouth(t, [x for x in self.says if x <= self.swap])
        sh = ease(t, self.show - .1, self.show + .1); HD[2] = -.88 + .10 * np.sin(st_), -.20 + .75 * sh * (1 - go), .88 + .5 * ease(t, self.take, self.girl) * (1 - go), -.20 + .35 * ease(t, self.take, self.girl) + .75 * sh * (1 - ease(t, self.take - .1, self.take + .1)); f2 = .30 * np.sin(st_) * mv; FT[2] = -.82 + .12 * max(0, f2), .06 + f2, -.82 + .12 * max(0, -f2), .06 - f2
        # the camera is never quite still
        cam = keys(t, [(0, (-.50, 2.5, 7.2)), (self.fall - .30, (-.52, 2.5, 6.9)), (self.fall + .15, (0, 2.6, 9.3)), (self.dots - .1, (.10, 2.6, 8.8)), (self.dots + .35, (.0, 2.2, 9.3)), (self.stop + .3, (0, 2.5, 9.0)), (D - .45, (0, 2.6, 8.7)), (D + .15, (0, 2.1, 9.4)), (self.late, (0, 2.0, 9.4)), (self.home, (.1, 2.2, 9.5)), (self.laid, (0, 2.4, 9.3)), (self.talk + .4, (-.80, 2.6, 7.0)), (self.dumps, (-.95, 2.7, 6.8)), (self.bluff, (-.95, 2.5, 6.9)), (e - .03, (-.50, 2.5, 7.2))])
        tgt = keys(t, [(0, (-.52, 2.80, 0)), (self.fall - .30, (-.56, 2.75, 0)), (self.fall + .15, (0, 2.55, 0)), (self.dots - .1, (0, 2.6, 0)), (self.dots + .35, (0, 3.05, 0)), (self.stop + .3, (0, 2.7, 0)), (D - .45, (0, 2.7, 0)), (D + .15, (0, 2.75, 0)), (self.late, (0, 2.45, 0)), (self.home, (0, 2.6, 0)), (self.laid, (0, 2.7, 0)), (self.talk + .4, (-.95, 2.65, 0)), (self.bluff, (-.95, 2.65, 0)), (e - .03, (-.52, 2.80, 0))])
        cam = cam + np.array([.05 * np.sin(t * .7), 0, -.14 * bt * (1 - end)]); f = tgt - cam; f /= np.linalg.norm(f); dp = 4.6; hz = np.array([f[0], 0, f[2]]); hz /= np.linalg.norm(hz); pan = cam + hz * dp; pan[1] = cam[1] + dp * np.tan(np.arcsin(f[1]) + np.arctan(.41 / 2.5)); yaw = np.arctan2(-f[0], -f[2]); key = np.array([-.42, .66, .62]); key /= np.linalg.norm(key); dark = np.clip(show * .88 + blue * .92, 0, .92); day = 1 - dark
        dts = np.zeros(3)
        if self.dots < t < self.stop: dts = np.array([.35 + .65 * max(0, np.sin((t - self.dots) * 9 - i * 1.0)) for i in range(3)]) * ease(t, self.dots, self.dots + .1) * (1 - ease(t, self.stop - .1, self.stop)); sig = 1.
        u = dict(uCam=cam, uTgt=tgt, uFov=2.5, uRoll=0., uA=A, uB=B, uC=C, uHand=HD, uFeet=FT, uDots=dts, uDoor=door, uShow=max(show, .35 * door), uSign=sig, uClock=(4.5 * t if t < self.fall - .3 else 4.5 * (self.fall - .3) + .02 * t) if t < self.bluff - .3 else 4.5 * (t - e), uBlue=blue, uCarpet=ease(t, D - .15, D + .55) * (1 - ease(t, self.laid - .12, self.laid + .34)), uDance=show * ease(t, self.drop, self.drop + .15) * np.cos(np.pi * (nb + ph)) if t > self.drop else 0., uSweat=1. if self.fall < t < self.laid else 0., uBeard=1 + .10 * kick, uBurst=t * 1.4, uLift=lift,
                 uPanel=pan, uPanelYaw=yaw, uDeep=.30, uFromTop=0., uWater=-99., uChop=0., uSea=(0, 0, 0), uKey=key, uKeyC=np.array([1.0, .90, .78]) * day + np.array([.30, .16, .42]) * show * .8 + np.array([.10, .20, .52]) * blue, uFillC=np.array([.15, .13, .14]) * day + np.array([.10, .06, .17]) * show + np.array([.03, .06, .18]) * blue, uRimC=np.array([.14, .11, .10]) * day + np.array([.45, .22, .10]) * show + np.array([.05, .14, .40]) * blue,
                 uLampC=(1., .84, .66), uLamp=(.3, 5.0, 3.6, 1.5 * show), uFar=30., uFogK=.004)
        return u, dict(dof=.8, focus=float(np.linalg.norm(cam - tgt)), near=3.2, far=2.6, gain=.92 - .16 * blue - .08 * show, sat=1.18)
