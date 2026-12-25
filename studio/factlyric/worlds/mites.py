"""`mites`: the skin at the root of your eyelashes, and who lives there. One unit is about a tenth of a millimetre. The animals are our own:
gummy, eight short legs, two bead eyes (real ones have none), true only in what the voice says of them."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 160
#define STRIDE .82
uniform vec4 uA[4], uB[4], uC[4]; uniform float uNight, uFrost, uRed, uCrowd, uTails, uBeat, uHopN, uBreath, uCold;
// height of the skin without its pores; the lashes stand on a ridge
float land(vec2 q){ float h=1.25*smoothstep(.2,-2.2,q.y)-.05*max(q.y-4.,0.); h+=.10*sin(q.x*.83+1.)*sin(q.y*.71)+.05*sin(q.x*1.9+q.y*1.3); return h+uBreath*(.55+.45*cos(q.x*.35)); }
float pore(float r,float R){ return .20*exp(-sq((r-R*1.35)/(R*.40)))-1.5*fall(R*1.15,R*.15,r); }
float gPart=0.; vec3 gM=vec3(0);
// one animal standing in its pore, head up. q: its own space, feet at 0, three high. a: arms (angle, wave, phase, talk) c: horns, squint, hue, squash
float mite(vec3 q,vec4 a,vec4 c){
  float b=length(q-vec3(0,1.45,0))-1.95; if(b>.5&&(!gExact||b>2.)) return b;
  float d=cap2(q,vec3(0,.2,0),vec3(0,1.6,0),.17,.46); d=smin(d,ell(q-vec3(0,2.18,0),vec3(.60,.72,.56)),.35); d+=.022*sin(q.y*19.)*smoothstep(1.75,1.35,q.y)*smoothstep(.0,.3,q.y);
  float e=1e3; vec3 s=vec3(abs(q.x),q.y,q.z); float sd=q.x<0.?-1.:1.;
  for(int i=0;i<4;i++){ float j=float(i),an=a.x+(j-1.5)*.16+a.y*sin(a.z+j*.9+sd*1.1); vec3 u=vec3(.36,1.12+.27*j,.16),v=vec3(cos(an),sin(an),.30); float l=.40+.05*j; vec3 kn=u+v*l,ft=kn+vec3(cos(an+.7),sin(an+.7),.2)*.17; e=min(e,smin(cap2(s,u,kn,.125,.095),length(s-ft)-.115,.06)); }
  d=smin(d,e,.10); if(gWant){ gM=q; gPart=0.; }
  float mo=ell(q-vec3(0,2.02,.50),vec3(.115+.03*a.w,.035+.12*a.w,.14)); d=smax(d,-mo,.03);
  
  if(c.x>.01){ vec3 z=s-vec3(.27,2.68,.12); z.xy=rot(.35)*z.xy; float y=sat(z.y/(.62*c.x)); float x=(length(vec3(z.x-.10*y*y,max(abs(z.y-.31*c.x)-.31*c.x,0.),z.z))-.13*(1.-y*.92))*.75; if(x<d){ d=x; gPart=2.; } }
  vec3 w=s-vec3(.235,2.36,.475); w.y/=max(c.y,.08); float ey=(length(w)-.155)*max(c.y,.3); if(ey<d){ d=ey; gPart=1.; } return d; }
vec3 bend(vec3 q,vec2 l){ float y=max(q.y,0.)/3.; q.xz-=l*y*y*1.6; return q; }
const float CELL=4.6;
// the words come down on threads, as spiders do
float threads(vec3 p){ p-=uPanel; float d=1e3; if(uRows==0) return d; if(abs(p.z)>1.&&!gExact) return abs(p.z)-.8; for(int i=0;i<uRows;i++){ vec4 A=uRowA[i],B=uRowB[i]; if(B.x<.02) continue; float y=A.z+(1.-B.x)*7.; d=min(d,max(length(vec2(abs(p.x)-B.y/100.*A.w*.72,p.z))-.016,y+.2*A.w-p.y)); } return d*.9; }
float map(vec3 p){
  float g=land(p.xz),d=1e3; vec2 id=floor(p.xz/CELL+.5),q=p.xz-id*CELL; float cut=0.; bool lash=id.y<-.5&&p.y>-3.;
  // the crowd: one animal in every cell away from the stage
  vec2 jit=(vec2(h21(id+3.1),h21(id+7.7))-.5)*.6; bool stage=abs(id.x)<.5&&id.y>-1.5||abs(id.x)<1.5&&id.y>-.5&&id.y<1.5||id.y<-2.5&&p.y<0.; float bd=CELL*.5-max(abs(q.x),abs(q.y)); vec2 cp=jit+vec2(.85,.6); 
  if(!stage){ float r=length(q-cp); cut+=pore(r,.55);
    if(p.y<g+4.6){ float hh=h21(id+1.7),up=uCrowd*step(hh*.7,uCrowd*1.7-.02),dn=uTails; vec3 m=vec3(q.x-cp.x,p.y-land(id*CELL+cp),q.y-cp.y); float bob=abs(sin(PI*(uHopN+uBeat)+hh*1.2))*.55*up; float s=.86+.2*h21(id+9.); m/=s; m.xz=rot(.7*sin(hh*30.)-atan(id.x*CELL,14.)*.9)*m.xz; vec3 mm=m; float lw=sin(PI*(uHopN+uBeat)+hh*6.)*.30*up+sin(uT*7.+hh*40.)*.30*dn;
      float y=-2.9+2.55*up+bob+1.28*dn*step(up,.3); mm.y-=y; if(dn>.02&&up<.3) mm.y=3.-mm.y+dn*.0; mm=bend(mm,vec2(lw,0.)*(up>.3?1.:-1.)*1.); float x=mite(mm,vec4(-.1+.9*step(.45,hh)*up,.45,uT*6.+hh*20.,.4*step(.6,hh)*sat(sin(uT*13.+hh*9.))),vec4(0,1,hh,1))*s*.8; if(gWant&&x<d){ gTag=hh; gQ=gM; gId=5.+10.*gPart; } d=min(d,min(x,bd+1.4)); } else d=min(d,max(p.y-g-3.6,.3)); }
  else if(p.y<g+4.) d=min(d,bd+1.);
  // lashes: bent the same way, so the space is bent and they stand straight in it
  float y=max(p.y-1.,0.); vec2 lq=p.xz-vec2(-.05*y-.0015*y*y,-.16*y-.012*y*y); vec2 li=floor(lq/CELL+.5); li.y=min(li.y,-1.); vec2 lr=lq-li*CELL; vec2 lj=(vec2(h21(li+3.1),h21(li+7.7))-.5)*.7-vec2(.5,.2); float r=length(lr-lj),L=24.+16.*h21(li+2.),rr=.50*(1.-.9*sat(y/L)); float ld=(r-rr+.012*sin(y*3.+r*4.))*.80; ld=min(ld,max(CELL*.5-abs(lr.x),0.)+1.4); if(li.x*CELL+lj.x>-900.) if(gWant&&ld<d){ gQ=vec3(lr-lj,y); gTag=h21(li); } hit(d,ld,3.);
  { vec2 b=p.xz-li*CELL-lj; if(li.y>-3.) cut+=pore(length(b),.66)*.9; }
  // the four who act, each in a pore of its own; the fourth pore is the big one
  for(int i=0;i<4;i++){ vec4 a=uA[i]; if(i<2) cut+=pore(length(p.xz-vec2(i==0?0.:-1.95,i==0?2.4:1.5)),i==0?.72:.60);
    vec3 z=p-vec3(a.x,a.y,a.z); float s=uC[i].w; if(s<.05) continue; float sq=1.; z/=s; vec4 o=uB[i]; z-=vec3(0,1.5,0); z.xy=rot(a.w)*z.xy; z.y+=1.5; z.xz=rot(o.w)*z.xz; z=bend(z,o.xy); vec4 cc=uC[i]; float x=mite(z,vec4(cc.z,o.z<0.?.12:.5,uT*(o.z<0.?9.:7.)+float(i)*2.,max(o.z,0.)),vec4(fract(cc.x)*1.02,cc.y,0,1))*s*.82; if(gWant&&x<d){ gTag=float(i); gQ=gM; gId=50.+float(i)+10.*gPart; } d=min(d,x); }
  { vec2 b=p.xz-vec2(2.2,1.9); cut+=pore(length(b),1.05); }
  float sk=(p.y-g-cut)*mix(.40,.72,smoothstep(.25,1.3,p.y-g)); d=gWant?d:smin(d,sk,.10); hit(d,sk,1.); hit(d,words(p),90.); hit(d,threads(p),88.); return d; }
vec3 HUE(float h){ return h<.22?vec3(.98,.76,.40):h<.42?vec3(.62,.90,.74):h<.62?vec3(.80,.68,.98):h<.82?vec3(.99,.66,.62):vec3(.58,.82,.98); }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.95,.52,.40),vec3(1.05,.86,.76),sat(d.y*.6+.5))*.8; c=mix(c,mix(vec3(.02,.03,.09),vec3(.10,.17,.42),sat(d.y*.6+.5)),uNight); c=mix(c,vec3(.35,.05,.03),uRed*.7);
  float s=(smoothstep(.80,.90,dot(d,normalize(vec3(-.50,.66,.56))))+.35*smoothstep(.90,.96,dot(d,normalize(vec3(.75,.35,.56)))))*(1.-smoothstep(.12,.3,gRough)); return c+s*mix(vec3(5.2,4.7,4.2),vec3(2.2,3.0,4.6),uNight); }
vec3 back(vec3 d){ vec3 c=mix(vec3(.62,.24,.17),vec3(.86,.52,.38),sat(d.y*1.3+.5)); c=mix(c,mix(vec3(.030,.040,.12),vec3(.045,.085,.26),sat(d.y*1.3+.4)),uNight); return mix(c,vec3(.30,.02,.02),uRed*.75)+uFrost*vec3(.05,.09,.13); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id>87.&&id<89.){ m.alb=vec3(.5,.55,.7)*.7; m.gloss=.3; return; }
  if(id>89.){ vec3 a=uRed>.5?vec3(1.,.16,.07):mix(vec3(1.,.74,.26),vec3(.62,.90,1.),uFrost); float face=smoothstep(.02,.07,gQ.z); m.alb=a*a*.55; m.gloss=1.; m.rough=.12; m.glow=mix(a*a*.14,a*1.55,face)*(1.+.7*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id<2.){ float f=fbm(p*vec3(1.3,1.3,1.3)); vec3 q=p*7.; float l=abs(vn(q)-.5)+.6*abs(vn(q*2.1+4.)-.5); float e=.07; vec3 dn=vec3(vn(q*1.6+vec3(e*9.,0,0))-vn(q*1.6),0,vn(q*1.6+vec3(0,0,e*9.))-vn(q*1.6)); n=normalize(n-dn*.34);
    m.alb=mix(vec3(.90,.50,.36),vec3(.98,.66,.52),f); m.alb*=.66+.4*l; m.alb=mix(m.alb,vec3(.82,.28,.20),.45*smoothstep(.55,.8,vn(p*.6+3.))); float dp=smoothstep(-.25,-1.1,p.y-land(p.xz)); m.alb=mix(m.alb,vec3(.42,.08,.06),dp); m.gloss=.62; m.rough=.42; m.sss=1.; m.inner=vec3(.85,.16,.07)*(1.-.7*dp); m.alb=mix(m.alb,vec3(.86,.93,1.),uFrost*smoothstep(.35,.75,n.y*.7+.35*vn(p*5.)));  return; }
  if(id<4.){ m.alb=mix(vec3(.050,.022,.014),vec3(.13,.055,.028),vn(vec3(atan(gQ.x,gQ.y)*4.,gQ.z*.35,1.))); m.gloss=.38; m.rough=.22; if(uFrost>.001){ vec3 w=p; w.xy=rot(.6)*w.xy; w.yz=rot(.5)*w.yz; float f=fbm(w*2.1+2.2*fbm(w*1.3+5.)); m.alb=mix(m.alb,mix(vec3(.24,.32,.44),vec3(.80,.90,1.),smoothstep(.30,.70,f+.12*n.z)),uFrost); m.gloss*=1.-.6*uFrost; } return; }
  float hh=gTag; bool hero=id>=49.; float base=gTag; int part=int((id-(hero?50.:5.))/10.);
  if(hero){ hh=base<.5?.1:base<1.5?.5:base<2.5?.3:.9; } vec3 q=gQ,c=HUE(hh);
  if(part==1){ m.alb=vec3(.012,.010,.014); m.gloss=1.5; m.rough=.02; return; } if(part==2){ m.alb=vec3(.85,.04,.02); m.glow=vec3(.5,.02,.01); m.gloss=1.3; m.rough=.1; return; }
  if(ell(q-vec3(0,2.02,.50),vec3(.14+.03,.17,.20))<.02&&q.z>.35&&length((q.xy-vec2(0,2.02))*vec2(1.,1.2))<.15&&dot(n,vec3(0,0,1))<.8){ m.alb=vec3(.20,.02,.03); m.gloss=.6; return; }
  float ck=smoothstep(.17,.04,length((vec2(abs(q.x),q.y)-vec2(.40,2.14))*vec2(1.,1.25)))*step(.1,q.z); m.alb=mix(c,vec3(1.,.36,.38),ck*.6)*.64; m.alb=mix(m.alb,vec3(.95,.12,.05),uRed*float(hero&&base>.5&&base<1.5)*.85); m.alb=mix(m.alb,vec3(.75,.90,1.),uCold*.35); m.gloss=1.25; m.rough=.10; m.sss=.9; m.inner=c*vec3(1.,.75,.6); m.glow=m.alb*mix(c,vec3(1.),.3)*.17*uNight; }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){
  float mo=0.; for(int k=0;k<5;k++){ float z=3.+float(k)*2.1; if(z>t) break; vec3 q=o+rd*z; vec2 u=vec2(q.x+.25*sin(uT*.8+float(k)),q.y+uT*(1.1+.2*float(k))*uFrost)/1.15; vec2 i=floor(u); vec2 f=fract(u)-.5-(vec2(h21(i+float(k)*7.),h21(i+31.+float(k)))-.5)*.7; float rr=.05*mix(.35,1.,h21(i+5.)); mo+=smoothstep(rr,rr*.3,length(f))*step(.45,h21(i+9.)); }
  return c+mo*mix(vec3(.0),vec3(.65,.85,1.05),uFrost); }
'''


class World:
    FONT, WIDE, BIG, LEAD, GLSL = 'Montserrat-ExtraBold.ttf', 4.9, 1.35, 1.12, GLSL

    DROPS = True                                                    # the words come down on threads

    def __init__(self, R):
        self.R = R; W = R.word; self.eight, self.day, self.down, self.harm, self.off = W(1, 'eight'), W(2, 'All'), W(2, 'head'), W(3, 'Mostly'), W(4, 'off'); self.out = W(4, 'they'); s = R.sung
        self.demon, self.fill, self.dont, self.stuck, self.still, self.cant, self.talk, self.shoulder = s('demon'), s("fillin'"), s("don't"), s('stuck'), s('still'), s("can't"), s('talking'), s('shoulder')
        self.sfx = [('room', 0, R.D), ('squelch', self.eight - .1, .9), ('whoosh', self.down - .15, .5), ('squelch', self.down + .32, 1.2), ('click', self.off, 1.3)] + [('pop', self.out + .06 * i, .9 - .05 * i) for i in range(10)] + [('squelch', self.harm + .3, .5)]
        self.jump = [b for b in R.beats if self.fill - .1 < b < self.dont + .1]

    def at(self, t):
        R = self.R; D = R.D; e = R.dur; since, to, n = R.beat(t); q = since / max(since + to, 1e-3); bounce = hop(q) if t > D else 0; loop = ease(t, e - .30, e - .02)
        dark = float(np.clip((t - self.off) / .05, 0, 1)) * (1 - loop); frost = ease(t, self.cant - .25, self.cant + .5) * (1 - loop); red = ease(t, self.demon - .12, self.demon + .02) * (1 - ease(t, self.fill - .1, self.fill + .15))
        # the one we know: out of its pore, turns over, dives; back out in the dark
        out = -1.05 + .75 * spring(t - self.eight + .12, 9, 16) if t < self.down else 0; roll = 0; ang, wave = -.55 + 1.15 * spring(t - self.eight + .12, 9, 16), 0.
        if t < .9: ang += .8 * np.sin(t * 12) * (1 - t / .9) * .5
        if self.down - .15 <= t: k = np.clip((t - self.down + .15) / .5, 0, 1); roll = np.pi * ease(k, .0, .85); out = -.3 + 1.9 * np.sin(np.pi * min(k, 1)) * (1 - .3 * k) - 1.55 * k ** 2; ang = .9
        lean = .05 * np.sin(t * 2.1)
        if t > self.down + .35: lean = .28 * np.sin(t * 9) * (1 if t < self.off else 0)
        if t > self.off: k = ease(t, self.off + .02, self.off + .22); out = -1.85 - 1.4 * k; lean = 0
        if t > self.out: roll = 0; out = -3.2 + 3.0 * spring(t - self.out, 9, 14); ang = .5
        hold = t > D; ta = 0.
        if hold: out = -.25 + .55 * bounce; ang = .55 + .5 * np.sin(np.pi * (n + q)); lean = .20 * np.sin(np.pi * (n + q))
        squint = 1.0 if (t * .37 + .3) % 1 > .035 else .1; yaw = 0; talk = 0
        ears = self.talk - .15 <= t < self.fill
        if ears: ang, yaw, out, lean = -.25, .0, -.15, -.06
        if self.dont - .1 <= t < self.stuck - .25: k = spring(t - self.dont + .1, 9, 16); ang = -.3 + 1.25 * k; out = -.15 + .15 * k; lean = .16 * np.sin((t - self.dont) * 4)
        if self.stuck - .25 <= t < self.still - .05: k = np.clip((t - self.stuck + .25) / .42, 0, 1); roll = np.pi * ease(k, 0, .85); out = -.2 + 1.9 * np.sin(np.pi * k) - 1.35 * k ** 2; lean = (.35 * np.sin(t * 17) if k >= 1 else 0); ang = .9
        if self.still - .05 <= t < self.cant: k = ease(t, self.still - .05, self.still + .3); roll = np.pi * (1 - k); out = -.5 + 1.0 * hop(k) + .2 * k; ang = -.35; lean = 0; squint = .45
        cold = ease(t, self.cant - .1, self.cant + .5)
        if t >= self.cant: out = -.3 - .75 * ease(t, self.cant, self.cant + .5); ang = -.55; lean = .05 * np.sin(t * 46) * (1 - loop); squint = .8 if loop < .5 else 1
        A, B, C = np.zeros((4, 4)), np.zeros((4, 4)), np.zeros((4, 4)); gy = .02; A[0] = 0, out + gy, 2.4, roll; B[0] = lean, .05, talk, yaw; C[0] = 0, squint, ang, 1.0
        # the small one: beside it from the dark on, then on its shoulder, with horns, then into the big pore with the others
        if t > self.out:
            k = spring(t - self.out - .08, 9, 14); x, y, z, s, yw, tk, horn = -1.95, -3.0 + 2.8 * k + (.5 * hop((q + .5) % 1) if hold else 0), 1.5, .74, .25, 0, 0
            k = ease(t, self.talk - .22, self.talk + .12)
            if self.talk - .22 <= t < self.fill + .3: x, y, z = -1.95 + k * .98, -.2 + k * 1.95 + 1.0 * hop(k), 1.5 + k * 1.05; s = .74 - .20 * k; yw = .25 - .75 * k; tk = (.55 + .45 * np.sin(t * 24)) * (k > .9); horn = .98 * min(1, max(0, spring(t - self.demon + .06, 10, 18)))
            if t >= self.fill + .3: k = ease(t, self.fill + .3, self.fill + .62); x, y, z, s, horn = -.97 - .98 * k, 1.75 + hop(k) - 1.95 * k + (.45 * bounce if k >= 1 else 0), 2.55 - 1.05 * k, .54 + .2 * k, 0.
            if t >= self.cant: y = -.2 - 2.9 * ease(t, self.cant - .05, self.cant + .4)
            A[1] = x, y, z, 0; B[1] = .12 * np.sin(np.pi * (n + q)), .0, tk, yw; C[1] = horn * .98, squint, .5 + .6 * np.sin(np.pi * (n + q)), s
        for j in (2, 3):                                             # two who jump into the void, one a beat in turn
            js = self.jump[j - 2::2]; b = next((b for b in reversed(js) if t >= b - .28), None)
            if b is not None and t < b + .5: k = (t - b + .28) / .75; side = 1 if j == 2 else -1; A[j] = 2.2 + side * 2.2 * (1 - min(1, k * 1.5)) ** 1.0, 0 + 5.2 * k * (1 - k) * 1.35 - 4.6 * k * k, 1.9 + 1.4 * (1 - min(1, k * 1.5)), side * k * 2.2; B[j] = 0, 0, .8, 0; C[j] = 0, 1, 1.0, .72
        # the camera: one move
        cam = keys(t, [(0, (.35, 2.75, 8.3)), (self.day, (-.3, 3.2, 8.4)), (self.harm + .2, (.2, 5.6, 13.2)), (self.off, (.3, 5.8, 13.6)), (D, (0, 5.4, 12.6)), (D + .12, (0, 5.3, 13.3)), (self.talk + .3, (-.5, 5.2, 13.0)), (self.demon, (-.5, 5.0, 12.4)), (self.fill + .4, (1.0, 6.3, 13.4)), (self.dont + .2, (.2, 5.2, 13.0)), (self.still, (-.3, 5.3, 13.1)), (self.cant, (0, 5.3, 13.0)), (e - .40, (.0, 5.0, 12.8)), (e, (.35, 2.75, 8.3))])
        tgt = keys(t, [(0, (.05, .75, 2.2)), (self.day, (.0, .9, 2.2)), (self.harm + .2, (0, 1.9, -.4)), (D, (0, 3.1, 0)), (self.talk + .3, (-.15, 3.2, 0)), (self.demon, (-.2, 3.2, 0)), (self.fill + .4, (.85, 2.8, 0)), (self.dont + .2, (.05, 3.2, 0)), (e - .40, (0, 3.2, 0)), (e, (.05, .75, 2.2))]) - np.array([0, .60, 0]); cam = cam + np.array([.10 * np.sin(t * .9), .06 * np.sin(t * 1.3), 0]) * (1 - loop) * min(1, t)
        if t > D: cam[2] -= .16 * np.exp(-since * 9)
        near = ease(t, self.day, self.harm); br = .30 * np.sin((t - self.still) * 2 * np.pi / 1.35) * ease(t, self.still, self.still + .3) * (1 - ease(t, self.cant - .1, self.cant + .3)); day = 1 - dark
        lamp = 0 if t < D else 1.55 * (1 - loop); key = np.array([-.52, .62, .58]) * day + np.array([.50, .66, -.38]) * dark
        u = dict(uCam=cam, uTgt=tgt, uFov=2.55, uRoll=0., uA=A, uB=B, uC=C, uNight=dark, uFrost=frost, uRed=red, uCrowd=(ease(t, self.out - .05, self.out + .55) * (1 - ease(t, self.cant, self.cant + .5))), uTails=ease(t, .3, 1.0) * (1 - ease(t, self.off, self.off + .15)) if t < D else 0., uBeat=q if t > D else 0., uHopN=float(n % 2), uBreath=br, uCold=cold * (1 - loop),
                 uPanel=(cam[0] + (tgt[0] - cam[0]) * (cam[2] + .9) / (cam[2] - tgt[2]), 3.35, -.9), uFromTop=7., uPanelYaw=0., uDeep=.17, uKey=key / np.linalg.norm(key), uKeyC=np.array([1.40, 1.20, 1.00]) * day + np.array([.27, .46, 1.05]) * dark, uFillC=np.array([.34, .24, .22]) * day + np.array([.060, .085, .20]) * dark + np.array([.10, .16, .24]) * frost,
                 uRimC=np.array([.5, .28, .2]) * day + np.array([.12, .22, .60]) * dark, uLampC=np.array([1., .62, .22]) * (1 - red) * (1 - frost) + np.array([1.2, .10, .04]) * red + np.array([.45, .8, 1.1]) * frost, uLamp=(0, 5.2, 3.2, lamp), uFar=46., uFogK=.030, uWater=-99.)
        d = float(np.linalg.norm(cam - np.array([0, 1.2, 2.4]))); return u, dict(dof=1.15, focus=d, near=1.6, far=1.6 + 3.2 * near, gain=1.0, sat=1.10)
