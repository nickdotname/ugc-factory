"""pov: you're the chair. What the chair in a dorm room sees at night: him, a shirt, and the hamper that is right there. From "Baby girl you threw it away"
he throws; in the morning he digs through the pile for it; a sock on the pile sings that it does not care."""
import numpy as np
from factlyric.worlds import ease, keys, hop, spring

SONG, SUNG, END, WAIT = 'wont-be-the-same-again', 89.50, 98.86, .42
TITLE, TITLE_Y, TITLE_SIZE, CAP_Y = ["pov: you're the chair"], 300, 88, 1480
ROWS = [['Baby girl', 'you threw it away'], ["and you'll be", 'regretting that'], ['for your life,'], ["I don't", 'care,'], ["I don't give", 'a fuck,'], ["I don't", 'care,'], ["it's just every night", "I'm sitting here"], ['trying not to', 'get another beer']]
LINES = [('chair', 'every', .45, 'He does this every night.'), ('chair', 'hamper', .30, 'The hamper is right there.'), ('chair', 'dont', 1.05, "Don't.")]
TAGS = [('hey', 300)]

GLSL = r'''
#define STEPS 170
#define STRIDE .82
uniform sampler2D uTags; uniform vec4 uHim, uHimB, uLook, uHL, uHR, uShirt, uShirtR, uPup, uPupB, uHamp, uLump[8]; uniform float uDay, uHood, uSock, uGar, uHang;
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
float lids(vec3 q,float r,float up,float lo){ float s=abs(length(q)-r-.040)-.036; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.04); }
void head(vec3 q,float up,float lo,float open,inout float d){ float bd=length(q-vec3(0,.12,0))-1.45; if(bd>.35&&!gExact){ d=min(d,bd); return; }
  float b=smin(ell(q,vec3(.78,.88,.74)),ell(q-vec3(0,-.35,.08),vec3(.72,.55,.66)),.25); b=smin(b,length(vec3(abs(q.x)-.80,q.y+.05,q.z))-.17,.08); b=smin(b,ell(q-vec3(0,-.12,.74),vec3(.13,.12,.16)),.08);
  vec3 mo=q-vec3(0,-.50,.66); b=smax(b,-ell(mo,vec3(.20-.05*open,.035+.16*open,.24)),.03); hit(d,b,11.); if(gWant&&gId==11.&&ell(mo,vec3(.215-.05*open,.05+.16*open,.255))<0.) gId=14.;
  vec3 e=vec3(abs(q.x)-.30,q.y-.18,q.z-.58); hit(d,length(e)-.235,12.); if(gWant&&gId==12.) gQ=vec3(q.x-(q.x<0.?-1.:1.)*.30,e.yz); hit(d,lids(e,.235,up,lo)*.9,11.);
  float h=smax(ell(q-vec3(0,.16,-.10),vec3(.90,.92,.84)),-(q.y-.42+.12*sin(q.x*9.)),.08); h+=.05*sin(q.x*13.+3.*q.y)*sin(q.z*11.); h=min(h,cap2(q,vec3(.15,.95,.1),vec3(.42,1.35,.05),.12,.02)); h=min(h,cap2(q,vec3(-.2,.95,0.),vec3(-.52,1.22,.1),.12,.02)); hit(d,h*.7,13.); }
float cloth(vec3 p,vec3 r,float sd){ vec3 q=p+.10*vec3(sin(p.y*5.+sd),sin(p.x*4.+sd*2.),sin(p.x*5.+p.y*3.+sd)); return (ell(q,r)+.07*sin(q.x*7.+2.*sin(q.y*4.+sd)+sd)+.045*sin(q.y*11.+q.x*5.))*.55; }
// a shirt as it hangs, flies and lands; w: how much it is still a shirt (1) or a heap (0)
float shirt(vec3 q,float fl){ q.z+=.06*sin(q.x*7.+q.y*5.+uT*9.*fl)+fl*.16*sin(q.x*3.+uT*15.); q.y+=.05*sin(q.x*9.); float c=box(q,vec3(.50,.50,.05),.05); c=smin(c,cap2(vec3(abs(q.x),q.yz),vec3(.42,.34,0.),vec3(.80,-.02+.30*fl*sin(uT*13.),.03),.15,.12),.08); return smax(c,-(length(q.xy-vec2(0,.56))-.17),.03)*.55; }
float map(vec3 p){ float d=1e3; hit(d,p.y+1.4,40.); hit(d,p.z+4.2,41.);
  // him: when he is far back he is only far back
  { vec3 q=p-uHim.xyz; float bd=box(q-vec3(0,-1.6,1.4),vec3(1.8,3.2,3.0),.1); if(bd>.4&&!gExact) d=min(d,bd); else {
    vec3 h=q; h.xz=rot(uHim.w)*h.xz; h.yz=rot(uHimB.x)*h.yz; h.xy=rot(uHimB.y)*h.xy; head(h,uLook.z,uLook.w,uHimB.z,d);
    vec3 b=q+vec3(0,2.55,0); float t=smin(ell(b-vec3(0,.75,-.20),vec3(1.02,1.35,.70)),cap2(b,vec3(-.65,1.45,-.10),vec3(.65,1.45,-.10),.32,.32),.35)*.9; t=min(t,(length(vec2(length((b-vec3(0,1.78,-.05)).xz)-.52,b.y-1.78))-.17)*.9); hit(d,t,15.); hit(d,smin(cap2(b,vec3(-.40,-.3,-.2),vec3(-.42,-1.6,-.1),.40,.30),cap2(b,vec3(.40,-.3,-.2),vec3(.42,-1.6,-.1),.40,.30),.1),16.);
    for(int k=0;k<2;k++){ vec3 hd=k==0?uHL.xyz:uHR.xyz; float n=k==0?-1.:1.; vec3 sh=uHim.xyz+vec3(n*.88,-1.17,0.),el=mix(sh,hd,.5)+vec3(n*.28,-.42,.05); hit(d,smin(cap2(p,sh,el,.27,.23),cap2(p,el,hd,.23,.18),.1),uHood>.5?15.:11.); hit(d,length(p-hd-vec3(0,.06,.08))-.20,11.); } } }
  // the shirt, and the heap it joins
  if(uShirt.w>.02){ vec3 q=(p-uShirt.xyz)/uShirt.w; float bd=(length(q)-1.15)*uShirt.w; if(bd>.35&&!gExact) d=min(d,bd); else { q.xz=rot(uShirtR.x)*q.xz; q.yz=rot(uShirtR.y)*q.yz; q.xy=rot(uShirtR.z)*q.xy; hit(d,shirt(q,uShirtR.w)*uShirt.w,5.); if(gWant&&gId==5.) gQ=q; } }
  for(int i=0;i<8;i++){ vec4 L=uLump[i]; if(L.w<.02) continue; vec3 q=(p-L.xyz)/L.w; float bd=(length(q/vec3(1.35,1.,1.))-.78)*L.w; if(bd>.35&&!gExact){ d=min(d,bd*.8); continue; } float f=float(i); hit(d,cloth(q,vec3(.78,.42,.52),f*3.+1.)*L.w,20.+f); if(gWant&&gId==20.+f) gQ=q; }
  if(uHang<4.){ vec3 q=p-vec3(.92,2.72+uHang,3.05); hit(d,smin(cap2(q,vec3(.0,.9,0),vec3(-.04,-.35,0),.20,.19),cap2(q,vec3(-.04,-.38,0),vec3(-.40,-.60,.06),.20,.17),.12)*.9,4.); if(gWant&&gId==4.) gQ=q; }
  // the sock with an opinion
  if(uPup.w>.02){ vec3 q=(p-uPup.xyz)/uPup.w; float bd=(length(q-vec3(0,-.5,.2))-1.7)*uPup.w; if(bd>.3&&!gExact) d=min(d,bd); else { vec3 a=q; a.xz=rot(uPupB.x)*a.xz; a.xy=rot(uPupB.y*sat(a.y+1.4))*a.xy; float m=uPupB.z; float nk=cap2(a,vec3(0,-2.2,-.12),vec3(0,-.05,-.05),.27,.29); float up=cap2(a,vec3(0,.02,0),vec3(0,.12+.34*m,.62),.30,.25); float lo=cap2(a,vec3(0,-.12,.02),vec3(0,-.16-.42*m,.52),.23,.19); float s=smin(nk,up,.10); s=smin(s,lo,.07); s=smax(s,-ell(a-vec3(0,-.03,.62),vec3(.21,.02+.27*m,.46)),.03); hit(d,s*.85*uPup.w,17.); if(gWant&&gId==17.){ gQ=a; if(ell(a-vec3(0,-.03,.62),vec3(.23,.035+.27*m,.48))<0.) gId=18.; }
      vec3 e=vec3(abs(a.x)-.15,a.y-.38-.24*m,a.z-.26); hit(d,(length(e)-.155)*uPup.w,19.); if(gWant&&gId==19.) gQ=vec3(a.x-(a.x<0.?-1.:1.)*.15,e.yz); hit(d,lids(e*1.5,.2325,uPupB.w,-.95)/1.5*.9*uPup.w,17.); if(gWant&&gId==17.) gQ=a; } }
  // the hamper: right there, empty, hopeful
  { vec3 q=p-vec3(1.52,.02,-.55); float bd=cyl(q,.72,.95,.05); if(bd>.35&&!gExact) d=min(d,bd); else { q.y/=1.+uHamp.w; hit(d,max(cyl(q,.50+.10*q.y,.72,.06),-cyl(q-vec3(0,.25,0),.42+.10*q.y,.72,.05)),6.); if(gWant&&gId==6.) gQ=q; hit(d,(length(vec2(length(q.xz)-.55,q.y-.72))-.055),7.); vec3 e=vec3(abs(q.x+.10)-.17,q.y-.26,q.z-.47); hit(d,length(e)-.15,9.); if(gWant&&gId==9.) gQ=vec3(q.x+.10-(q.x+.10<0.?-1.:1.)*.17,e.yz); vec3 mo=q-vec3(-.10,-.10,.49); mo.y-=uHamp.z*mo.x*mo.x*3.; hit(d,box(mo,vec3(.13,.022,.05),.02)*.8,8.); } }
  hit(d,box(p-vec3(-2.3,-.55,-3.0),vec3(1.5,.45,1.1),.18),2.); hit(d,box(p-vec3(-2.75,.05,-3.1),vec3(.6,.22,.7),.20),3.);
  { vec3 q=p-vec3(1.62,3.35,-4.15); hit(d,max(box(q,vec3(.98,1.25,.12),.05),-min(box(q-vec3(.0,.60,0),vec3(.84,.50,.4),.03),box(q-vec3(.0,-.60,0),vec3(.84,.50,.4),.03))),10.); hit(d,max(p.z+4.17,max(abs(q.x)-.86,abs(q.y)-1.12)),45.); }
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(mix(vec3(.12,.08,.16),vec3(.42,.40,.52),sat(d.y*.6+.5)),mix(vec3(.25,.18,.14),vec3(.62,.60,.58),sat(d.y*.6+.5)),uDay); float s=smoothstep(.80,.88,dot(d,normalize(vec3(-.45,.66,.60)))); return c+(1.-smoothstep(.12,.3,gRough))*vec3(3.6)*s; }
vec3 back(vec3 d){ return vec3(.10,.06,.16); }
void eye(vec2 look,vec3 ic,float pu,out Mat m){ vec3 q=normalize(gQ),g=normalize(vec3(look,1.4)); float a=acos(clamp(dot(q,g),-1.,1.)); m=Mat(vec3(.95,.92,.90),.6,.02,.2,vec3(0),vec3(.4,.35,.35)); m.alb=mix(m.alb,ic,smoothstep(.60,.57,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(pu+.03,pu,a)); m.glow=m.alb*.12; }
vec3 garment(float k){ return k<.5?vec3(.95,.18,.03):k<1.5?vec3(.05,.12,.72):k<2.5?vec3(.95,.60,.02):k<3.5?vec3(.98,.14,.40):k<4.5?vec3(.02,.46,.36):k<5.5?vec3(.42,.14,.82):k<6.5?vec3(.93,.90,.84):vec3(.75,.02,.06); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){ m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id>89.){ float face=smoothstep(.24,.29,gQ.z); m.alb=mix(vec3(.05,.02,.40),vec3(1.,.96,.90),face); m.gloss=mix(.2,1.,face); m.rough=.08; m.glow=mix(vec3(.03,.01,.16),vec3(.74,.70,.62),face)*(1.+.5*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id>19.5&&id<28.5){ float k=id-20.; m.alb=garment(k); if(abs(k-1.)<.5&&fract(gQ.x*2.2+.3*sin(gQ.y*5.))<.28) m.alb=vec3(.93,.92,.88); if(abs(k-6.)<.5&&fract(gQ.y*4.+.2*sin(gQ.x*6.))<.35) m.alb=vec3(.02,.30,.60); m.gloss=.35; m.rough=.45; m.sss=.5; m.inner=m.alb; return; }
  if(id<2.5){ m.alb=vec3(.03,.34,.42); m.gloss=.4; m.rough=.5; return; } if(id<3.5){ m.alb=vec3(.93,.90,.95); m.gloss=.3; m.rough=.5; return; }
  if(id<4.5){ m.alb=fract(gQ.y*3.2+.1)<.42?vec3(.98,.06,.25):vec3(.95,.93,.88); m.gloss=.3; m.rough=.5; m.sss=.5; m.inner=m.alb; return; }
  if(id<5.5){ m.alb=garment(uGar); m.gloss=.5; m.rough=.35; m.sss=.7; m.inner=m.alb; if(abs(length(gQ.xy-vec2(0,-.02))-.16)<.035) m.alb=vec3(1.); return; }
  if(id<6.5){ m.alb=vec3(.86,.90,.94); vec2 u=fract(vec2(atan(gQ.z,gQ.x)*2.6+.5,gQ.y*3.6))-.5; float hole=max(abs(u.x),abs(u.y)); if(hole<.27&&!(gQ.z>.2&&abs(gQ.x+.1)<.38&&abs(gQ.y-.10)<.36)) m.alb=vec3(.16,.20,.30); m.gloss=1.2; m.rough=.12; return; }
  if(id<7.5){ m.alb=vec3(1.,.55,.02); m.gloss=1.5; m.rough=.08; return; } if(id<8.5){ m.alb=vec3(.05,.03,.10); return; }
  if(id<9.5){ eye(uHamp.xy,vec3(.02,.35,.75),.36,m); return; } if(id<10.5){ m.alb=vec3(.92,.90,.86); return; }
  if(id<11.5){ m.alb=vec3(.42,.80,.08); m.gloss=1.5; m.rough=.08; m.sss=.6; m.inner=vec3(.35,.75,.05); return; }
  if(id<12.5){ eye(uLook.xy,vec3(.25,.12,.55),.30,m); return; } if(id<13.5){ m.alb=vec3(.28,.04,.32); m.gloss=1.2; m.rough=.15; return; } if(id<14.5){ m.alb=vec3(.10,.01,.03); return; }
  if(id<15.5){ m.alb=uHood>.5?vec3(.42,.20,.88):vec3(.94,.93,.90); m.gloss=.5; m.rough=.35; m.sss=.4; m.inner=m.alb; return; } if(id<16.5){ m.alb=vec3(.06,.10,.22); m.gloss=.4; m.rough=.4; return; }
  if(id<17.5){ float y=gQ.y<-.2?gQ.y*3.2:gQ.z*4.2+.3; m.alb=fract(y)<.42?vec3(.98,.06,.25):vec3(.97,.95,.90); if(gQ.z>.52&&gQ.y>-.02) m.alb=vec3(.98,.06,.25); m.gloss=.4; m.rough=.4; m.sss=.5; m.inner=m.alb; return; }
  if(id<18.5){ m.alb=vec3(.12,.005,.03); if(gQ.y<-.10) m.alb=vec3(.95,.25,.32); return; } if(id<19.5){ eye(vec2(0,-.05),vec3(.02,.02,.03),.50,m); return; }
  if(id<40.5){ float f=fract(p.x/.8); m.alb=mix(vec3(.45,.17,.05),vec3(.62,.27,.09),h11(floor(p.x/.8)))*(f<.03?.5:1.); m.gloss=1.; m.rough=.15; return; }
  if(id<41.5){ m.alb=vec3(.10,.42,.66); m.gloss=.3; m.rough=.6; vec2 w=p.xy-vec2(-1.0,2.9); w.x+=w.y*.25; float win=smoothstep(.06,-.06,max(abs(w.x)-.95,abs(w.y)-1.25))*smoothstep(.04,.10,abs(w.y)); m.glow=m.alb*vec3(1.1,.80,.45)*win*uDay; return; }
  { vec2 u=p.xy; m.alb=vec3(0); m.gloss=.6; m.rough=.05; vec3 c=mix(vec3(.05,.04,.22),vec3(.22,.12,.50),sat(5.-u.y)*.5); float mo=length(u-vec2(1.95,3.95)); c+=vec3(1.6,1.45,1.0)*smoothstep(.23,.21,mo); vec3 dy=mix(vec3(1.5,.95,.55),vec3(.55,.85,1.5),sat((u.y-2.2)*.45)); m.glow=mix(c,dy,uDay); } }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){ return c; }
'''


class World:
    FONT, WIDE, BIG, LEAD, DROPS, GLSL = 'Montserrat-ExtraBold.ttf', 1.98, .43, 1.10, False, GLSL

    def __init__(self, R):
        self.R = R; s = R.sung; L = self.L = R.starts; e = R.dur; D = R.D
        self.threw, self.andd, self.regret, self.life, self.c1, self.give, self.fk, self.c3, self.just, self.night, self.sit, self.here, self.trying, self.another, self.beer = s('threw'), s('and'), s('regretting'), s('life'), s('care'), s('give'), s('fuck'), s('care', 1), s('just'), s('night'), s('sitting'), s('here'), s('trying'), s('another'), s('beer')
        self.i1 = s("don't"); self.says = [t for hf in R.rows[3:6] for r in hf['rows'] for _w, t in r]; self.title_off = L['hamper'] - .15; self.go = self.i1 - .22; self.back = self.just + .05; self.fast = [(x - .08, x + .62) for x in (self.threw, self.another)] + [(self.andd - .02, self.regret), (self.night - .3, self.sit + .02), (self.go, self.go + .28), (e - .4, e)]
        self.sfx = [('whoosh', self.threw - .12, 1.), ('thud', self.threw + .10, .5), ('whoosh', self.another - .12, .9), ('thud', self.another + .10, .4)] + [('tick', x, .8) for x in np.arange(.2, D - .2, .5)]

    def at(self, t):
        R, L = self.R, self.L; D, e = R.D, R.dur; since, to, nb = R.beat(t); ph = since / max(since + to, 1e-3); on = ease(t, D, D + .25); sw = np.cos(2 * np.pi * ph); bt = (.5 + .5 * sw) * on; sway = np.sin(np.pi * (nb + ph)) * on; end = ease(t, e - .42, e - .04)
        E = lambda a, b: ease(t, a, b)
        day = E(self.regret - .28, self.regret + .02) * (1 - E(self.just - .05, self.just + .25)); far = E(self.threw + .05, self.andd) * (1 - end)
        # where he is: in front of us; a step back when it has left his hands; bent over the heap in the morning; back at night with the next one
        look1 = E(L['hamper'] + .05, L['hamper'] + .30) * (1 - E(L['hamper'] + .95, L['hamper'] + 1.20)); look2 = E(L['hamper'] + 1.65, L['hamper'] + 1.85) * (1 - E(L['dont'] - .28, L['dont'] - .08)); lk = max(look1, look2)
        dig = day * E(self.regret - .10, self.regret + .15) * (1 - E(self.just - .15, self.just + .05)); gone = E(self.just - .12, self.just + .10) * (1 - E(self.night - .30, self.night + .20))
        him = np.array([-.10, 2.55, -.55]); him = him + far * np.array([0, 0, -1.15]) + dig * np.array([.18 * np.sin((t - self.regret) * 5.), -.55, .75]); him = him + gone * np.array([-4.2, 0, 0]); him[1] += -.05 * bt * (1 - dig); him[0] += .10 * sway * far * (1 - dig)
        blink = any(abs(t - x) < .06 for x in (.28, L['every'] + 1.2, L['hamper'] + 1.45, self.sit + .1)); lx, ly, up, lo = .02, -.42, .02, -.50
        lx += .95 * lk; ly += .12 * lk; up += .22 * lk; aim = E(L['dont'] - .02, L['dont'] + .2) * (1 - E(self.threw, self.threw + .2)); up -= .10 * aim
        k = dig; lx, ly, up, lo = lx * (1 - k) + .8 * k * np.sin((t - self.regret) * 7.5), ly * (1 - k) - .55 * k, up * (1 - k) + 1.05 * k, lo * (1 - k) - .95 * k
        if blink: up = -.45
        yaw = .50 * lk + .22 * np.sin((t - self.regret) * 5) * dig; pit = .10 + .22 * dig - .04 * lk; roll = .05 * np.sin(t * 1.1) + .07 * sway * far * (1 - dig)
        # his hands and what is in them: th1 is the throw at "threw", th2 the one at "another"
        def throw(at): return E(at - .30, at - .10) * (1 - E(at - .08, at + .06)), E(at - .08, at + .06) * (1 - E(at + .30, at + .60))
        w1, f1 = throw(self.threw); w2, f2 = throw(self.another); w = max(w1, w2); f = max(f1, f2); base = him + np.array([0, -1.11, 2.29 - .45 * w + .55 * f]); lift = .42 * w - .05 * f; have = 1. if t < self.threw - .04 or t > self.back else 0.
        HL = base + np.array([-.52, lift, 0]); HR = base + np.array([.70, lift, 0]); rest = E(self.threw + .25, self.threw + .60) * (1 - E(self.just - .02, self.just + .20)); dg = dig
        HL = HL * (1 - rest) + (him + np.array([-1.15, -2.2, .55])) * rest; HR = HR * (1 - rest) + (him + np.array([1.15, -2.2, .55])) * rest; q = (t - self.regret) * 11
        HL = HL * (1 - dg) + np.array([-.62 + .22 * np.sin(q), .42 + .30 * max(0, np.sin(q)), 2.15 + .2 * np.cos(q)]) * dg; HR = HR * (1 - dg) + np.array([.58 + .22 * np.sin(q + 2.6), .42 + .30 * max(0, np.sin(q + 2.6)), 2.15 + .2 * np.cos(q + 2.6)]) * dg
        held = np.array([(HL[0] + HR[0]) / 2 - .01, (HL[1] + HR[1]) / 2 - .46, (HL[2] + HR[2]) / 2 + .13]); gar = 3. if t < self.night - .4 else 2.; S, Q = np.array([*held, 1.]), np.array([0, .10 * np.sin(t * 2.1) + .06 * sway, .03 * np.sin(t * 1.7), .06])
        for at, home in ((self.threw, (-.05, .16, 3.25)), (self.another, (.10, .30, 3.2))):
            if t >= at - .06 and t < at + (.9 if at == self.threw else .60):                              # out of his hands, onto us, down onto the heap
                a = E(at - .06, at + .16); b = E(at + .20, at + .55); p0 = him + np.array([0, -1.0, 2.6]); p1 = np.array([.02, 1.25, 4.42]); p2 = np.array(home); pos = (p0 * (1 - a) + p1 * a) * (1 - b) + p2 * b; pos[1] += .35 * hop(a); S = np.array([*pos, 1. - .10 * b]); Q = np.array([.5 * np.sin(a * 5) * (1 - b), -.5 * a * (1 - b) - 1.25 * b, .9 * a * (1 - b) + .25 * b, .9 * (1 - b)])
        if t >= self.another + .60: S[1] -= 2.4 * (1 - E(self.another + .60, e - .05)); gar = 3.
        if self.threw + .9 <= t < self.back: S = np.array([-.05, .16 - 1.2 * E(self.threw + .9, self.threw + 1.15), 3.25, .90 if t < self.threw + 1.15 else .0]); Q = np.array([0, -1.25, .25, 0.])
        # the heap: three things on frame 0, more with every night
        up_ = lambda at: 1 - (1 - E(at - .16, at)) ** 1; fallp = [(.0, 0), (.0, 0), (.0, 0), (self.threw + .80, 2), (self.andd + .24, 1), (self.regret - .16, 1), (self.night - .05, 1), (self.sit, 1)]
        spots = [(-1.05, .06, 3.1, .92), (.12, -.14, 3.2, 1.), (1.08, -.20, 3.1, .85), (-.35, .24, 2.95, .80), (.62, .20, 3.0, .74), (-.98, .50, 2.95, .66), (.95, .38, 2.9, .62), (-.42, .52, 2.85, .58)]; LU = np.zeros((8, 4), 'f4'); leave = E(e - .36, e - .04)
        for i, ((x, y, z, s), (at, new)) in enumerate(zip(spots, fallp)):
            if new:
                k = E(at - .24, at); y = y + (3.6 if new == 1 else -.9) * (1 - k); sq = -.06 * np.exp(-max(0, t - at) * 7) * np.cos(max(0, t - at) * 20) if t > at else 0; y += sq; y -= 1.7 * leave; s = s if t > at - .24 else 0.
            j = .05 * dig * np.sin(q + i * 1.7); LU[i] = x + j * 1.4, y + abs(j) + .025 * bt * (1 - end) - .10 * dig * (i > 2), z, s
        rise = E(self.go, self.go + .26) * (1 - E(self.just - .02, self.just + .26)); m = 0.
        for a in self.says:
            x = t - a + .05
            if 0 < x < .42: m = max(m, min(1, x / .06) * np.exp(-max(0, x - .08) * 5.))
        shake = np.sin((t - self.i1) * 9) * rise; pup = (.16 + .05 * sway, -1.25 + 2.18 * rise + .05 * bt, 3.55, .56 if rise > .01 else 0.); hop_ = E(self.night, self.sit); sad = E(self.threw, self.threw + .4) * (1 - end); hope = max(lk, .5 * E(L['hamper'], L['hamper'] + .3) * (1 - sad))
        cam = keys(t, [(0, (0, .95, 5.5)), (D - .1, (0, .98, 5.42)), (self.threw + .12, (0, 1.0, 5.6)), (self.andd + .1, (0, 1.02, 5.55)), (self.regret, (0, 1.10, 5.55)), (self.go + .2, (-.10, 1.12, 5.5)), (self.just, (-.06, 1.12, 5.5)), (self.sit, (0, 1.05, 5.55)), (e - .4, (0, 1.02, 5.5)), (e - .03, (0, .95, 5.5))]); tgt = keys(t, [(0, (0, 1.62, 0)), (self.threw - .1, (0, 1.64, 0)), (self.andd, (0, 2.02, 0)), (self.regret + .1, (0, 1.95, 0)), (self.go + .2, (0, 1.85, 0)), (self.sit, (0, 2.0, 0)), (e - .4, (0, 1.95, 0)), (e - .03, (0, 1.62, 0))])
        cam = cam + np.array([.02 * np.sin(t * .8), .02 * bt * (1 - end), 0]); g = tgt - cam; g /= np.linalg.norm(g); dp = 3.4; hz = np.array([g[0], 0, g[2]]); hz /= np.linalg.norm(hz); pan = cam + hz * dp; pan[1] = cam[1] + dp * np.tan(np.arcsin(g[1]) + np.arctan(.42 / 1.9)); pyaw = np.arctan2(-g[0], -g[2]); key = np.array([-.45, .62, .64]) * (1 - day) + np.array([-.62, .52, .58]) * day; key /= np.linalg.norm(key)
        u = dict(uCam=cam, uTgt=tgt, uFov=1.9, uRoll=.012 * sway, uHim=(*him, yaw), uHimB=(pit, roll, .55 * dig + .10 * aim, 0), uLook=(lx, ly, up, lo), uHL=(*HL, 0), uHR=(*HR, 0), uShirt=S, uShirtR=Q, uPup=pup, uPupB=(-.16 + .24 * shake, .16 * np.sin((t - self.i1) * 4.5), .12 * rise + .88 * m, .34 - .20 * E(self.fk - .1, self.fk + .05) * (1 - E(self.c3, self.c3 + .2))), uHamp=(-.35 + .1 * np.sin(t), .55 * hope - .35 * sad, .9 * hope - 1.1 * sad, .05 * lk + .03 * bt), uLump=LU,
                 uDay=day, uHood=0. if self.regret - .13 < t < self.just + .1 else 1., uSock=0., uGar=gar, uHang=4.5 * E(self.threw + .05, self.andd) * (1 - end),
                 uPanel=pan, uPanelYaw=pyaw, uDeep=.30, uFromTop=0., uWater=-99., uChop=0., uSea=(0, 0, 0), uKey=key, uKeyC=np.array([1.0, .88, .76]) * (1 - day) + np.array([1.08, .92, .74]) * day, uFillC=np.array([.17, .15, .20]) * (1 - day) + np.array([.24, .24, .25]) * day, uRimC=(.20, .14, .30), uLampC=(0, 0, 0), uLamp=(0, 0, 0, 0), uFar=30., uFogK=.004)
        close = max(E(self.threw - .02, self.threw + .1) * (1 - E(self.threw + .3, self.threw + .5)), rise); return u, dict(dof=1.0, focus=5.9 + 1.0 * far * (1 - dig), near=2.0 + 1.9 * close, far=1.7 + .4 * far, gain=.95, sat=1.2)
