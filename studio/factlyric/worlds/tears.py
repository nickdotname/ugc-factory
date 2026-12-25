"""`tears`: a clay face with its plumbing on the outside: two drains an eye, glass pipes, a nose that fills, a glass throat. Then the flood."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 170
#define STRIDE .88
uniform vec2 uGaze; uniform vec4 uLid; uniform float uCry, uDrip, uGulp, uPull, uMouth, uWob, uGlowD, uNight, uGlass, uFlow, uBrow, uSwirl; uniform vec4 uHeart, uRing, uBot; uniform vec3 uSpin;
float lids(vec3 q,float up,float lo){ float s=abs(length(q)-.90)-.055; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.06); }
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
float map(vec3 p){
  float d=1e3; float sd=p.x<0.?-1.:1.; vec3 s=vec3(abs(p.x),p.y,p.z);
  if(p.y>-3.9){
  // the head
  float f=ell(p-vec3(0,.35,-.75),vec3(2.55,3.35,2.35)); f=smin(f,length(p-vec3(0,-1.75,-.05))-1.45,.9); f=smin(f,length(s-vec3(1.35,-.55,.35))-.95,.6); vec3 ec=vec3(1.12,1.55,.90); f=smax(f,-(length(s-ec)-.93),.18);
  f=smin(f,cap2(p,vec3(0,1.5,1.35),vec3(0,-.1,1.78),.13,.22),.25); float ear=length((s-vec3(2.55,.3,-.8))*vec3(1.4,1.,1.))-.42; f=smin(f,ear,.12);
  hit(d,f,1.);
  float no=smin(ell(p-vec3(0,-.28,1.78),vec3(.40,.34,.46)),length(s-vec3(.32,-.36,1.62))-.21,.14); no=smin(no,f+.02,.05*step(f,.4)+.001); no=smax(no,-(length(s-vec3(.17,-.60,1.93))-.095),.05); hit(d,no,2.);
  vec3 e=s-ec; hit(d,length(e)-.84,3.+0.); if(gWant&&gId==3.) gQ=vec3(p.x-sd*ec.x,p.y-ec.y,p.z-ec.z);
  hit(d,lids(e,sd<0.?uLid.x:uLid.y,sd<0.?uLid.z:uLid.w)*.9,4.);
  float br=cap2(s,vec3(.62,2.72+uBrow*.30,1.30),vec3(1.65,2.72-uBrow*.16,1.02),.13,.09); hit(d,br,5.);
  float mx=clamp(s.x,0.,.62),my=-1.42+uMouth*(mx*mx*1.05-.18)+uWob*.05*sin(p.x*13.+uT*24.); hit(d,(length(vec3(s.x-mx,p.y-my,p.z-(1.50-mx*mx*.35)))-.085)*.8,6.);
  // the plumbing: drains, pipes, collars
  if(length(s-vec3(.35,.9,1.6))<1.5){
    for(int i=0;i<2;i++){ vec3 c=i==0?vec3(.36,1.93,1.50):vec3(.36,1.27,1.60); vec3 q=s-c; q.xz=rot(-.25)*q.xz; float r=length(q.xy); float ri=length(vec2(r-.135,q.z-.02))-.034; float gr=max(max(abs(q.z)-.014,r-.13),min(abs(q.x),abs(q.y))-.012); hit(d,min(ri,gr),7.); hit(d,max(r-.12,abs(q.z+.03)-.012),8.); if(gWant&&gId==8.) gQ=vec3(q.xy,float(i)); }
    float w=.072+.010*sin(uT*9.+p.y*9.)*uFlow; float pi=cap2(s,vec3(.33,1.82,1.46),vec3(.27,1.60,1.60),w,w); pi=min(pi,cap2(s,vec3(.27,1.60,1.60),vec3(.29,.95,1.74),w,w)); pi=smin(pi,cap2(s,vec3(.34,1.20,1.58),vec3(.29,.95,1.74),w,w),.05); pi=smin(pi,ell(s-vec3(.29,.80,1.76),vec3(.13,.24,.13)*(1.+.12*uPull)),.06); pi=smin(pi,cap2(s,vec3(.29,.62,1.78),vec3(.25,-.02,1.86),w,w),.05); hit(d,pi,9.);
    float co=min(abs(p.y-1.02),min(abs(p.y-.50),abs(p.y-.12))); float cx=mix(.265,.295,sat(p.y)); hit(d,max(length(vec2(s.x-cx,p.z-mix(1.85,1.735,sat(p.y))))-.115,co-.035)*.9,7.); }
  // what hangs from the nose
  if(uDrip>.01){ float L=uDrip; vec3 a=vec3(.17,-.62,1.95); hit(d,cap2(p,a,a-vec3(0,.10+.55*L,-.02),.045,.05+.055*L)*.9,10.); }
  // glasses
  if(uGlass<4.){ vec3 g=s-vec3(0,1.52+uGlass,1.92); float q=box(g-vec3(1.02,0,0),vec3(.84,.50,.07),.06); q=min(q,box(g-vec3(0,.28,0),vec3(.30,.07,.05),.03)); q=min(q,box(g-vec3(1.95,.32,-.9),vec3(.05,.07,1.),.03)); hit(d,q,11.); } }
  // the throat
  if(p.y<-1.5){ vec3 q=p-vec3(0,-6.6,-.15); float gy=p.y-uGulp; float R=.80+.20*exp(-gy*gy*3.5); hit(d,cyl(q,R,3.4,.05)*.85,12.); float c2=max(length(q.xz)-.98,min(abs(p.y+3.35),min(abs(p.y+5.3),abs(p.y+8.)))-.13); hit(d,c2-.02,7.); }
  // two fountains
  if(uCry>.01){ vec3 a=vec3(1.52,1.28,1.68),v=vec3(.30,2.7,1.55); float T=1.75*min(uCry*1.4,1.); vec3 q=s-a; float bd=max(cap2(vec3(q.x,0.,q.z),vec3(0),vec3(.55,0,2.8),.45,.75),q.y-1.); if(bd<.25||gExact&&bd<1.6){ float x=1e3; vec3 u=vec3(0); float t0=0.; for(int i=1;i<=8;i++){ float t1=T*float(i)/8.; vec3 w=v*t1-vec3(0,3.6*t1*t1,0),e=w-u; float h=sat(dot(q-u,e)/dot(e,e)),tt=mix(t0,t1,h); float rr=(.10+.085*tt)*(1.+.22*sin(tt*17.-uT*26.))+.05*(vn(vec3(q.xz*5.,tt*9.-uT*12.))-.5); x=min(x,length(q-u-e*h)-rr); u=w; t0=t1; } hit(d,x*.75,10.); } else d=min(d,bd); }
  if(uHeart.w>.05){ vec3 q=(p-uHeart.xyz)/uHeart.w; q.xz=rot(uSpin.x)*q.xz; q.xy=rot(uSpin.y)*q.xy; q.x=abs(q.x); float x=smin(cap2(q,vec3(0,-.52,0),vec3(.30,.16,0),.10,.34),length(q-vec3(.30,.18,0))-.33,.1); hit(d,x*uHeart.w*.85,13.); }
  if(uRing.w>.05){ vec3 q=(p-uRing.xyz)/uRing.w; q.yz=rot(1.05+.12*sin(uT*3.))*q.yz; q.xy=rot(uSpin.z)*q.xy; float x=length(vec2(length(q.xy)-.62,q.z))-.22; if(gWant&&x*uRing.w<d) gQ=q; hit(d,x*uRing.w,14.); }
  if(uBot.w>.05){ vec3 q=(p-uBot.xyz)/uBot.w; q.xy=rot(.42+.16*sin(uT*2.6))*q.xy; float x=smin(cyl(q-vec3(0,-.25,0),.34,.62,.10),cap2(q,vec3(0,.3,0),vec3(0,.98,0),.17,.105),.16); x=min(x,cyl(q-vec3(0,1.05,0),.15,.05,.02)); if(gWant&&x*uBot.w<d) gQ=q; hit(d,x*uBot.w*.85,15.); }
  hit(d,words(p),90.); return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.95,.62,.18),vec3(1.15,1.0,.75),sat(d.y*.6+.5)); c=mix(c,mix(vec3(.02,.03,.10),vec3(.08,.13,.36),sat(d.y*.6+.5)),uNight)*mix(.5,1.,uNight); float s=smoothstep(.82,.90,dot(d,normalize(vec3(-.50,.66,.56))))+.35*smoothstep(.92,.96,dot(d,normalize(vec3(.75,.35,.56)))); return c+s*(1.-smoothstep(.12,.3,gRough))*mix(vec3(5.),vec3(2.4,3.,4.4),uNight); }
vec3 back(vec3 d){ vec3 c=mix(vec3(.92,.42,.05),vec3(1.0,.62,.12),sat(d.y*1.2+.6)); vec3 q=mix(vec3(.05,.07,.22),vec3(.018,.028,.11),sat(d.y*1.6+.4)); float m=dot(d,normalize(vec3(.30,.36,-1.))); q+=vec3(1.5,1.42,1.15)*smoothstep(.9958,.9966,m)+vec3(.10,.13,.24)*pow(sat(m),40.); return mix(c,q,uNight); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0)); vec3 blue=vec3(.015,.22,.72);
  if(id>89.){ float face=smoothstep(.02,.07,gQ.z); m.alb=mix(vec3(.02,.10,.42),vec3(.95,.97,1.),face); m.gloss=1.; m.rough=.1; m.glow=face*vec3(.26,.30,.36)*(1.+.6*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id<1.5||id>3.5&&id<4.5){ float f=fbm(p*2.2); m.alb=mix(vec3(.93,.40,.42),vec3(.98,.55,.50),f); m.alb*=.93+.14*vn(p*vec3(9.,26.,9.)); m.alb=mix(m.alb,vec3(.95,.22,.28),.55*smoothstep(1.,.2,length(vec3(abs(p.x),p.yz)-vec3(1.55,-.15,1.1)))); m.gloss=.5; m.rough=.42; m.sss=1.; m.inner=vec3(.85,.13,.10); return; }
  if(id<2.5){ float lv=-.25+.035*sin(p.x*9.+uT*6.)+.03*sin(uT*3.); float w=smoothstep(.02,-.02,p.y-lv)*smoothstep(1.55,1.75,p.z); m.alb=mix(vec3(.98,.50,.46),blue,w*.85); m.glow=vec3(.0,.05,.16)*w; m.gloss=1.2; m.rough=.12; m.sss=.8; m.inner=mix(vec3(.85,.15,.10),vec3(.05,.4,.9),w); if(length(vec3(abs(p.x),p.yz)-vec3(.17,-.60,1.93))<.12) m.alb*=.12; return; }
  if(id<3.5){ vec3 q=normalize(gQ); vec3 g=normalize(vec3(uGaze,1.6)); float a=acos(clamp(dot(q,g),-1.,1.)); vec3 u=normalize(cross(g,vec3(0,1,0))); float an=atan(dot(q,u),dot(q,cross(u,g))); m.alb=vec3(.93,.91,.88); float ve=smoothstep(.07,.0,abs(vn(q*7.+vn(q*15.))-.5))*smoothstep(.6,1.2,a); m.alb=mix(m.alb,vec3(.85,.16,.14),ve*.55); float ir=smoothstep(.50,.47,a); vec3 ic=mix(vec3(.02,.26,.24),vec3(.16,.72,.55),vn(vec3(an*9.,a*4.,1.))*smoothstep(.5,.2,a)+.1); m.alb=mix(m.alb,ic*(1.-.7*smoothstep(.42,.49,a)),ir); m.alb=mix(m.alb,vec3(.006),smoothstep(.245,.225,a)); m.gloss=mix(.9,.6,smoothstep(.245,.225,a)); m.rough=.02; m.sss=.25; m.inner=vec3(.5,.2,.2); return; }
  if(id<5.5){ m.alb=vec3(.20,.07,.05)*(.7+.6*vn(p*vec3(30.,9.,9.))); m.gloss=.4; m.rough=.4; return; } if(id<6.5){ m.alb=vec3(.55,.06,.09); m.gloss=1.; m.rough=.14; m.sss=.5; m.inner=vec3(.6,.05,.05); return; }
  if(id<7.5){ m.alb=vec3(.16,.18,.22); m.gloss=4.2; m.rough=.05; m.glow=vec3(.25,.65,1.1)*uGlowD*step(1.1,p.y)*.7; return; }
  if(id<8.5){ float r=length(gQ.xy),a=atan(gQ.y,gQ.x); float w=.5+.5*sin(a*3.+r*46.-uT*9.*sign(p.x)); m.alb=mix(vec3(.01,.03,.08),blue*1.2,w*smoothstep(.02,.10,r)); m.gloss=1.4; m.rough=.05; m.glow=m.alb*.35; return; }
  if(id<9.5){ float b=smoothstep(.80,.88,vn(vec3(p.x*9.,p.y*7.+uT*7.,3.))); m.alb=mix(blue,vec3(.7,.92,1.),b); m.glow=m.alb*.22; m.gloss=2.; m.rough=.04; return; }
  if(id<10.5){ m.alb=mix(vec3(.03,.32,.85),vec3(.70,.92,1.),smoothstep(.45,.75,vn(vec3(p.xy*5.,p.z*3.-uT*12.)))*step(.02,uCry)); m.glow=m.alb*.25; m.gloss=1.6; m.rough=.04; m.sss=.8; m.inner=vec3(.1,.5,1.); return; }
  if(id<11.5){ m.alb=vec3(.008); m.gloss=.9; m.rough=.02; return; }
  if(id<12.5){ float lv=-6.15+.10*sin(uT*2.2)+.05*sin(p.x*6.+uT*7.); float st=smoothstep(.20,.12,abs(p.x-.05*sin(p.y*3.+uT*6.)))*(.55+.45*vn(vec3(p.x*8.,p.y*2.5+uT*9.,1.))); float gu=exp(-pow(p.y-uGulp,2.)*3.5); float w=max(smoothstep(.03,-.03,p.y-lv),max(st,gu*.9)); m.alb=mix(vec3(.96,.62,.58),mix(blue,vec3(.55,.85,1.),.35*vn(p*4.+vec3(0,uT*5.,0))),w*.92); m.glow=m.alb*.16; m.gloss=2.; m.rough=.05; m.sss=.5; m.inner=mix(vec3(.9,.3,.25),vec3(.1,.5,1.),w); return; }
  if(id<13.5){ m.alb=vec3(.86,.03,.07); m.gloss=2.; m.rough=.05; m.sss=.6; m.inner=vec3(.9,.03,.05); return; }
  if(id<14.5){ float a=atan(gQ.y,gQ.x); m.alb=mix(vec3(.95,.93,.88),vec3(.92,.12,.06),smoothstep(-.05,.05,cos(a*4.)-.45)); m.gloss=1.; m.rough=.2; return; }
  m.alb=vec3(.30,.10,.015); m.gloss=2.2; m.rough=.04; m.sss=.7; m.inner=vec3(.75,.28,.03); m.glow=vec3(.10,.035,.0); if(gQ.y>.98) m.alb=vec3(.85,.65,.2); if(abs(gQ.y+.28)<.26&&length(gQ.xz)>.30){ m.alb=vec3(.93,.88,.74); m.gloss=.4; m.rough=.4; m.glow=vec3(0); } }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){ return c; }
'''


class World:
    FONT, WIDE, BIG, LEAD, GLSL = 'Montserrat-ExtraBold.ttf', 2.55, .66, 1.12, GLSL

    def __init__(self, R):
        self.R = R; W = R.word; s = R.sung; D = R.D; self.two, self.empty, self.nose, self.then, self.all, self.when, self.runs, self.sick, self.its = W(1, 'Two'), W(2, 'They'), W(2, 'nose'), W(3, 'Then'), W(4, 'All'), W(5, 'And'), W(5, 'runs'), W(5, 'sick'), W(5, "it's")
        self.more, self.baby, self.threw, self.away, self.life, self.care, self.care3, self.night, self.beer, self.trying = s('more'), s('baby'), s('threw'), s('away'), s('for'), s('care'), s('care', 1), s('every'), s('beer'), s('trying')
        self.dontcare = s("don't"); self.just = s('just')
        self.gulps = [self.then + .75, self.all + .55]
        self.sfx = [('trickle', .0, self.when), ('room', 0, D), ('gulp', self.gulps[0], 1.), ('gulp', self.gulps[1], .9), ('drip', self.two, 1.), ('drip', self.two + .22, .9), ('squelch', self.runs, .7), ('whoosh', self.empty + .3, .4), ('splash', D, .8), ('splash', self.away + .22, .8), ('drip', self.dontcare, .8)]

    def at(self, t):
        R = self.R; D, e = R.D, R.dur; since, to, n = R.beat(t); q = since / max(since + to, 1e-3); loop = ease(t, e - .42, e - .03); on = t > D
        night = ease(t, self.night - .25, self.night + .25) * (1 - loop)
        cam = keys(t, [(0, (.72, 1.85, 4.55)), (self.two, (.80, 1.75, 4.75)), (self.empty + .1, (.45, 1.75, 5.2)), (self.nose + .25, (.30, .10, 5.4)), (self.then + .15, (.2, -.6, 6.2)), (self.gulps[0], (.3, -4.6, 8.6)), (self.when - .05, (.3, -5.3, 8.8)), (self.runs - .15, (.35, -.45, 5.6)), (self.sick - .1, (.25, -.35, 5.6)), (D - .06, (0, 1.6, 11.6)), (D + .14, (0, 1.9, 12.8)), (self.more, (0, 3.0, 12.4)), (self.life, (.3, 3.2, 12.3)), (self.dontcare, (0, 3.2, 11.8)), (self.night, (-.2, 3.2, 12.2)), (e - .45, (.1, 3.1, 12.0)), (e, (.72, 1.85, 4.55))])
        tgt = keys(t, [(0, (.62, 1.35, 1.6)), (self.two, (.62, 1.32, 1.6)), (self.empty + .1, (.33, 1.15, 1.7)), (self.nose + .25, (.05, -.50, 1.7)), (self.then + .15, (0, -1.2, 1.6)), (self.gulps[0], (0, -5.6, 0)), (self.when - .05, (0, -5.9, 0)), (self.runs - .15, (.1, -.95, 1.7)), (self.sick - .1, (.08, -.95, 1.7)), (D - .06, (0, -.1, 1.2)), (D + .14, (0, -.75, 1.2)), (self.more, (0, -.75, 1.2)), (self.dontcare, (0, -.62, 1.2)), (e - .45, (0, -.62, 1.2)), (e, (.62, 1.35, 1.6))])
        if on: cam = cam + np.array([0, 0, -.14 * np.exp(-since * 9)]) * (1 - loop)
        water = keys(t, [(D - .05, -5.6), (D + .22, -1.35), (self.more - .1, -.85), (self.more + .35, -.35), (self.away, -.15), (self.dontcare, .12), (e - .5, .18), (e - .08, -5.6)])
        lvl = float(water); cry = 0.
        if on: cry = min(1, (t - D + .03) / .10) * (1 - .9 * ease(t, self.dontcare - .5, self.dontcare - .1)); cry = 0 if t > self.dontcare else cry
        blink = 1 if (t * .31 + .02) % 1 < .985 or not (1.5 < t) else 0
        up, lo = .80, -.72; brow, mouth, wob = .1, .35, 0.; gx, gy = .08 * np.sin(t * 1.3), .03
        if t < self.empty: gx, gy = (.55 * ease(t, .45, .7) - .95 * ease(t, self.two - .05, self.two + .12)), -.10 * ease(t, self.two, self.two + .1)
        if self.when < t < D: k = ease(t, self.sick, D); brow, mouth, wob = .1 + .9 * k, .35 - 1.35 * k, k; gx, gy = 0, -.35 * (1 - k) + .1; up = .80 - .15 * k; lo = -.72 + .25 * k
        if on: brow, mouth, wob = 1., -1., 1.; up, lo = .42 + .12 * hop(q), -.38; gx, gy = 0, .1
        if on and self.threw - .2 < t < self.life: k = ease(t, self.threw - .1, self.away + .1); gx, gy = -.9 + 1.8 * k, .5 - .9 * k ** 2; up, lo = .66, -.5
        if on and self.life <= t < self.dontcare: gx = .8 - 1.6 * ease(t, self.life, self.life + .9); gy = -.35; up, lo = .6, -.5
        glass = 9.
        if self.dontcare - .16 <= t < self.night + .1: k = 1 - min(1, (t - self.dontcare + .16) / .20); glass = 3.2 * k * k + .05 * np.exp(-(max(0, t - self.dontcare - .04)) * 9) * abs(np.sin((t - self.dontcare) * 26)) + 4.5 * ease(t, self.just + .02, self.night + .1) ** 2; brow, mouth, wob = .0, -.05, 0; up, lo = .25, -.55
        bx = 9.
        if t >= self.night: k = np.clip((t - self.night - .15) / (e - .35 - self.night), 0, 1); bx = 2.9 - 5.2 * k; gx = np.clip(bx * .62, -1.1, 1.1); gy = -.55; up, lo = .52, -.55; brow, mouth, wob = .55, -.35, 0
        if self.trying - .05 <= t < self.beer - .35: k = ease(t, self.trying - .05, self.trying + .08); gx, gy = gx * (1 - k) + 1.0 * k, gy * (1 - k) + .75 * k; brow = .2          # it looks the other way, on purpose
        if loop > 0: gx, gy, up, lo, brow, mouth = [a * (1 - loop) + b * loop for a, b in zip((gx, gy, up, lo, brow, mouth), (0, 0, .80, -.72, .1, .35))]
        if (abs(t - 1.02) < .055) or (on and glass > 4 and (t * .43) % 1 > .97): up, lo = -.12, -.14
        drip = 0.
        if self.when < t < D + .1: drip = .15 + .85 * ease(t, self.runs - .1, self.its) + .05 * np.sin(t * 13)
        g = 9.
        for a in self.gulps:
            if a - .25 < t < a + .7: g = -3.4 - 5.6 * (t - a + .25) / .95
        hk = (t - self.threw + .15) / (self.away + .22 - self.threw + .15); heart = (0, 0, 0, 0); spin = [0, 0, 0]
        if 0 < hk < 1: heart = (-2.0 + 3.45 * hk, .7 + 8.4 * hk * (1 - hk) - .6 * hk, 5.6 - 2.2 * hk, .95); spin[0], spin[1] = 6.0 * hk, 2.2 * hk
        elif hk >= 1 and t < self.dontcare: k = t - self.away - .22; heart = (1.45 + .1 * k, lvl + .1 - .6 * np.exp(-k * 5) * np.cos(k * 9) - .30 * k, 3.4, .95); spin[0], spin[1] = 6.0 + .3 * np.sin(k * 3), 2.2 - 1.9 * min(1, k * 3)
        ring = (0, 0, 0, 0); k = (t - self.life + .35) / 1.5
        if 0 < k < 1: ring = (3.2 - 5.8 * k, lvl + .30 + .05 * np.sin(t * 4), 3.6, 1.1); spin[2] = 2.5 * k
        dk = night; key = np.array([-.50, .64, .58]) * (1 - dk) + np.array([.34, .62, .25]) * dk
        u = dict(uCam=cam, uTgt=tgt, uFov=2.55, uRoll=0., uGaze=(gx, gy), uLid=(up, up, lo, lo), uCry=cry, uDrip=drip, uGulp=g, uPull=np.sin(t * 5), uMouth=mouth, uWob=wob, uGlowD=ease(t, self.two - .05, self.two + .1) * (1 - ease(t, self.empty, self.empty + .3)) * (.65 + .35 * np.sin(t * 9)), uNight=dk, uGlass=glass, uFlow=1., uBrow=brow, uSwirl=0.,
                 uHeart=heart, uRing=ring, uBot=(bx, lvl + .40, 3.6, 1.2 if bx < 4 else 0), uSpin=spin, uPanel=(0, lvl + .24 + .03 * np.sin(t * 3.1), 5.6), uPanelYaw=.03 * np.sin(t * 1.7), uDeep=.20, uFromTop=0.,
                 uWater=lvl if t > D - .1 else -99., uChop=1. * ease(t, D, D + .3) if t < e - .5 else 1., uSea=np.array([.02, .36, .72]) * (1 - .55 * dk), uKey=key / np.linalg.norm(key), uKeyC=np.array([1.22, 1.08, .92]) * (1 - dk) + np.array([.42, .60, 1.05]) * dk, uFillC=np.array([.25, .19, .19]) * (1 - dk) + np.array([.085, .12, .27]) * dk, uRimC=np.array([.55, .34, .12]) * (1 - dk) + np.array([.12, .2, .5]) * dk,
                 uLampC=(1., .9, .75), uLamp=(0, lvl + 2.2, 8., .55 * dk), uFar=40., uFogK=.004)
        close = 1 - ease(t, self.sick, D); d = float(np.linalg.norm(cam - np.array([.3, 1.4, 1.7]))) if t < self.empty or t > D or loop > 0 else float(cam[2] - 1.4)
        return u, dict(dof=.9, focus=d, near=1. + 6. * (1 - close), far=1.2 + 3 * (1 - close), gain=1., sat=1.08)
