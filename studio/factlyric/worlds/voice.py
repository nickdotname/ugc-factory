"""`voice`: the throat as a small theatre. Two raspberry flaps, an eye each, clap together on a turquoise stage; a cream column of air comes up
from below and leaves in slices. The camera is a stage camera: round from the side, down the column, up with the slices, back to the whole arch."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 150
#define STRIDE .84
uniform vec4 uL, uR2; uniform vec3 uLk, uRk; uniform vec2 uGL, uGR; uniform vec4 uLady; uniform vec3 uAir; uniform float uBuzz, uTie, uBulb, uBlue, uCards, uMouthL, uMouthR, uSpit, uBrow, uCol, uChase;
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
float lids(vec3 q,float r,float up,float lo){ float s=abs(length(q)-r-.05)-.045; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.05); }
int gFp=0; vec3 gE=vec3(0);
// one flap: q.x runs from the middle (0) into its wall. f: gap, how far it has gone into the wall, droop, squash. k: upper lid, lower lid, mouth
float flap(vec3 q0,vec4 f,vec3 k,float mo,float who){
  vec3 q=q0; q.x-=f.y; q-=vec3(2.95,-.2,.1); q.xy=rot(-f.z)*q.xy; q+=vec3(2.95,-.2,.1);
  float b=length(q-vec3(1.7,0,.3))-2.4; if(b>.5&&(!gExact||b>1.6)) return b; q.y/=1.+f.w; q.x*=1.+.5*f.w;
  float d=cap2(q,vec3(3.2,-.25,.0),vec3(.80+f.x,0,.30),1.05,.90); d=smin(d,ell(q-vec3(.95+f.x,.10,.55),vec3(.80,.85,.72)),.35); d+=.020*sin(q.y*9.+uT*61.)*uBuzz*smoothstep(1.2,.2,q.x);
  d+=.018*sin(q.x*7.+1.5*sin(q.y*2.))*smoothstep(1.4,2.2,q.x); d=smax(d,f.x-q.x,.20); gFp=0; float x;
  vec3 e=q-vec3(.80+f.x,.50,1.05); x=length(e)-.40; if(x<d){ d=x; gFp=1; gE=e; } x=lids(e,.40,k.x,k.y)*.9; if(x<d){ d=x; gFp=2; }
  x=cap2(q,vec3(.42+f.x,1.10+uBrow*k.z,1.20),vec3(1.18+f.x,1.10+.12*k.z,1.12),.085,.06); if(x<d){ d=x; gFp=3; }
  vec3 m=q-vec3(.68+f.x,-.28,1.18); float op=mo; x=ell(m,vec3(.20-.05*op,.035+.17*op,.20)); d=smax(d,-x,.03); if(gFp==0&&gWant&&x<.02) gFp=4;
  if(uTie>.02){ vec3 t=(q-vec3(.72+f.x,-.78,1.12))/uTie; t.xy=rot(.12*sin(uT*3.+who*2.))*t.xy; float w=abs(t.x); x=max(w-.42,max(abs(t.y)-.06-.42*w,abs(t.z)-.10-.10*w))-.02; x=min(x*.7,length(t)-.13); x*=uTie; if(x<d){ d=x; gFp=5; gE=t; } }
  return d*.92; }
float map(vec3 p){
  float d=1e3;
  // the arch: a slab with half a pipe in it, ribs all the way up, a dome on top
  float yy=max(p.y-3.3,0.); float R=2.75; float r=length(vec3(p.x,yy,p.z-.7)); float rb=p.y/.92; float rib=.20*sqrt(abs(sin(PI*rb)))*(1.-smoothstep(3.6,4.8,p.y)); float w=smax(p.z-.7,R-r-rib,.22); hit(d,w*.8,p.z>.42?1.:2.);
  // bulbs round it
  if(p.z>.2){ float a=atan(yy,abs(p.x)),s=p.y<3.3?p.y:3.3+3.12*atan(yy,abs(p.x)); float st=.70,i=clamp(floor(s/st+.5),-14.,11.); float c=i*st; vec2 q=c<3.3?vec2(3.12,c):vec2(cos((c-3.3)/3.12),sin((c-3.3)/3.12))*3.12+vec2(0,3.3); float x=length(vec3(abs(p.x)-q.x,p.y-q.y,p.z-.86))-.17; if(gWant&&x<d) gTag=i+(p.x<0.?100.:0.); hit(d,x,3.); hit(d,length(vec3(abs(p.x)-q.x,p.y-q.y,max(abs(p.z-.72)-.05,0.)))-.21,4.); }
  // the two of them
  { float a=flap(vec3(-p.x,p.yz),uL,uLk,uMouthL,0.); if(gWant&&a<d){ gTag=0.; gId=10.+float(gFp); gQ=gE; if(gFp==1) gQ.x=-gQ.x; } d=min(d,a); a=flap(p,uR2,uRk,uMouthR,1.); if(gWant&&a<d){ gTag=1.; gId=10.+float(gFp); gQ=gE; } d=min(d,a); }
  // the air: whole below, in slices above
  if(uCol>-9.){ float wob=.05*sin(p.y*4.+uT*9.)+.03*sin(p.y*9.-uT*13.); vec3 q=vec3(p.x+wob,p.y-(uCol-6.),p.z-.35); hit(d,cyl(q,.46+.03*sin(p.y*6.-uT*14.),6.,.20)*.85,20.); }
  if(uAir.y>.01&&p.y>.6){ float sp=.92; float k=floor((p.y-uAir.x)/sp+.5); float y=k*sp+uAir.x; float on=smoothstep(.75,1.25,y)*smoothstep(uAir.z,uAir.z-.8,y)*uAir.y; float h=h11(k+17.); vec3 q=p-vec3((h-.5)*.7*sat((y-1.)*.4),y,.6+.13*y+.05*y*y*.4); q.xy=rot((h-.5)*.9*sat(y-1.)+.15*sin(uT*3.+k))*q.xy; q.yz=rot(-.30-.25*sin(k*2.))*q.yz; if(on>.02){ float x=cyl(q,.54*on,.20*on,.10*on); hit(d,min(x*.85,sp*.6),21.); if(gWant&&gId==21.) gQ=q; } else d=min(d,sp*.45+max(0.,.3-on)); }
  // a slice with lashes
  if(uLady.w>.02){ vec3 q=(p-uLady.xyz)/uLady.w; q.xy=rot(.12*sin(uT*4.))*q.xy; vec3 z=q.xzy; float x=cyl(z,.62,.20,.12); float id=21.; vec3 s=vec3(abs(q.x),q.yz); float y=length(s-vec3(.22,.10,.20))-.13; if(y<x){ x=y; id=23.; } y=lids(s-vec3(.22,.10,.20),.13,.55,-1.1); if(y<x){ x=y; id=24.; }
    for(int i=0;i<3;i++){ float a=.55+.42*float(i); vec3 u=vec3(.22,.12,.32); y=cap2(s,u+vec3(cos(a),sin(a),.0)*.15,u+vec3(cos(a),sin(a),.25)*.27,.022,.010); if(y<x){ x=y; id=25.; } }
    y=ell(s-vec3(.055,-.225,.20),vec3(.10,.050,.07)); y=min(y,ell(q-vec3(0,-.28,.20),vec3(.12,.05,.07))); if(y<x){ x=y; id=26.; } vec3 t=q-vec3(.30,.60,.12); t.xy=rot(.4)*t.xy; float w2=abs(t.x); y=(max(w2-.27,max(abs(t.y)-.04-.45*w2,abs(t.z)-.10))-.02)*.7; y=min(y,length(t)-.09); if(y<x){ x=y; id=26.; } if(gWant&&x*uLady.w*.85<d) gQ=q; hit(d,x*uLady.w*.85,id); }
  if(uSpit<1.) for(int i=0;i<6;i++){ float f=float(i),a=.5+f*.43+.2*h11(f),T=uSpit*1.0; vec3 c=vec3(cos(a)*2.6*T,.5+sin(a)*3.0*T-4.5*T*T,1.1+1.8*T*h11(f+4.)); hit(d,length(p-c)-.09*(1.-.6*T)*smoothstep(0.,.08,T)*smoothstep(1.,.8,T),22.); }
  // a poker face
  if(uCards>.02) for(int j=0;j<2;j++){ float sg=j==0?-1.:1.; vec3 c=vec3(sg*(.92+uL.x*.5),-.62-2.6*(1.-uCards),1.95); vec3 q0=p-c; float bd=length(q0)-1.05; if(bd>.3){ d=min(d,bd); continue; } for(int i=0;i<2;i++){ vec3 q=q0-vec3(0,0,.09*float(i)); q.y+=.55; q.xy=rot((float(i)-.5)*.42)*q.xy; q.y-=.55; q.yz=rot(.12)*q.yz; float x=box(q,vec3(.38,.54,.028),.02); hit(d,x*.9,30.); if(gWant&&gId==30.&&abs(x*.9-d)<1e-5) { gQ=q; gTag=float(i)+2.*float(j); } } }
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.45,.20,.55),vec3(1.,.95,1.05),sat(d.y*.6+.5)); float s=smoothstep(.82,.90,dot(d,normalize(vec3(-.50,.66,.56))))+.35*smoothstep(.92,.96,dot(d,normalize(vec3(.75,.35,.56)))); return (c+s*(1.-smoothstep(.12,.3,gRough))*4.8)*mix(vec3(1.),vec3(.35,.5,.95),uBlue); }
vec3 back(vec3 d){ return vec3(.25,.05,.35); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0)); vec3 warm=vec3(1.,.93,.70);
  if(id>89.){ float face=smoothstep(.02,.07,gQ.z); m.alb=mix(vec3(.30,.02,.30),vec3(1.,.66,.01),face); m.gloss=1.; m.rough=.1; m.glow=face*vec3(.30,.16,.0)*(1.+.6*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id<1.5){ float f=fbm(p*1.6); m.alb=mix(vec3(.30,.04,.42),vec3(.42,.07,.52),f); m.gloss=.7; m.rough=.25; m.sss=.5; m.inner=vec3(.6,.05,.5); return; }
  if(id<2.5){ float k=sqrt(abs(sin(PI*p.y/.92))); m.alb=mix(vec3(.0,.24,.30),vec3(.02,.66,.66),smoothstep(.15,.6,k)); m.gloss=.9; m.rough=.14; m.sss=.5; m.inner=vec3(.0,.5,.45); return; }
  if(id<3.5){ float ch=.55+.45*step(.5,fract((gTag+uChase)*.5)); m.alb=vec3(1.,.90,.62); m.gloss=1.5; m.rough=.04; m.glow=vec3(1.5,1.02,.36)*uBulb*ch; return; }
  if(id<4.5){ m.alb=vec3(.95,.55,.08); m.gloss=2.; m.rough=.08; return; }
  if(id<15.5&&id>9.5){ int f=int(id-9.5); vec3 fl=gTag<.5?vec3(.98,.06,.24):vec3(1.,.13,.10);
    if(f==1){ vec3 q=normalize(gQ),g=normalize(vec3(gTag<.5?uGL:uGR,1.5)); float a=acos(clamp(dot(q,g),-1.,1.)); m=Mat(vec3(.96,.94,.90),1.,.02,.2,vec3(0),vec3(.4,.3,.3)); vec3 ic=gTag<.5?vec3(.02,.42,.75):vec3(.45,.22,.02); m.alb=mix(m.alb,ic*(1.-.6*smoothstep(.5,.6,a)),smoothstep(.60,.57,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(.36,.33,a)); return; }
    if(f==3){ m.alb=vec3(.22,.01,.10); m.gloss=.5; m.rough=.3; return; } if(f==4){ m.alb=vec3(.16,.0,.05); m.gloss=.8; m.rough=.2; return; }
    if(f==5){ vec2 u=fract(gE.xy*5.)-.5; m.alb=mix(vec3(.02,.12,.80),vec3(1.,.95,.9),smoothstep(.24,.20,length(u))); m.gloss=1.; m.rough=.15; return; }
    m.alb=fl*(.92+.16*vn(p*vec3(5.,16.,5.))); m.alb=mix(m.alb,vec3(.12,.12,.75),uBlue*.55); m.gloss=1.5; m.rough=.09; m.sss=1.; m.inner=mix(vec3(1.,.05,.10),vec3(.1,.1,.9),uBlue*.6); m.glow=m.alb*.05; return; }
  if(id<21.5){ float f=vn(p*vec3(3.,3.,3.)+vec3(0,-uT*2.,0)); vec3 z=id>20.5?gQ*1.1:p-vec3(0,uT*1.6,0); float st=smoothstep(.10,.0,abs(fract(z.y*1.1+.35*sin(atan(z.x,z.z+.02)*1.+z.y*1.5)+.3*vn(z*2.))-.5)-.10); m.alb=mix(vec3(.80,.93,1.),vec3(.12,.50,.98),st*.80); m.alb=mix(m.alb,vec3(1.),f*.2); m.gloss=.7; m.rough=.25; m.sss=.9; m.inner=vec3(.55,.80,1.); m.glow=m.alb*.14; return; }
  if(id<22.5){ m.alb=vec3(.60,.90,1.); m.gloss=2.; m.rough=.03; m.glow=vec3(.1,.2,.25); return; }
  if(id<23.5){ m.alb=vec3(.01); m.gloss=1.6; m.rough=.02; return; } if(id<24.5){ m.alb=vec3(.45,.15,.75); m.gloss=.6; return; } if(id<25.5){ m.alb=vec3(.02); return; }
  if(id<26.5){ m.alb=vec3(.92,.02,.16); m.gloss=1.6; m.rough=.05; m.glow=vec3(.12,.0,.02); return; }
  vec2 q=gQ.xy; float bd=step(.33,abs(q.x))+step(.49,abs(q.y)); bool bl=mod(gTag,2.)<.5; q.x=abs(q.x); vec2 z=q*vec2(1.,1.); float hrt=length(vec2(z.x-.085,z.y-.05))-.10; hrt=min(hrt,max(abs(z.x)+abs(z.y-.0)*.95-.185,z.y-.05)); if(bl){ hrt=length(vec2(z.x-.085,-z.y-.03))-.10; hrt=min(hrt,max(z.x+abs(z.y)*.95-.18,-z.y-.03)); hrt=min(hrt,max(z.x-.03-.2*max(-z.y-.1,0.),abs(z.y+.12)-.10)); }
  float cn=length(vec2(gQ.x*sign(gQ.y+1e-4),abs(gQ.y))-vec2(-.25,.40))-.045; vec3 ink=bl?vec3(.02,.02,.05):vec3(.85,.02,.05); m.alb=mix(vec3(.96,.95,.92),ink,max(smoothstep(.012,-.012,hrt),smoothstep(.01,-.01,cn))); if(n.z<-.2) m.alb=vec3(.1,.2,.7); m.gloss=.7; m.rough=.12; m.glow=vec3(.04); }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){ return c; }
'''


class World:
    FONT, WIDE, BIG, LEAD, GLSL = 'Montserrat-ExtraBold.ttf', 4.5, 1.15, 1.10, GLSL

    def __init__(self, R):
        self.R = R; W = R.word; s = R.sung; D = R.D; self.slap, self.over, self.every, self.said, self.chop, self.air, self.you, self.do = W(1, 'slap'), W(1, 'over'), W(2, 'Every'), W(2, 'said'), W(2, 'chopped'), W(2, 'air'), W(3, 'And'), W(3, 'do')
        self.show, self.yeah, self.set, self.late, self.take, self.home, self.whil, self.laid, self.talk, self.of, self.nothing, self.down, self.dumps, self.simply, self.bluff = s('show,'), s('yeah'), s('set'), s('late.'), s('take'), s('home'), s('while'), s('laid.'), s('yeah', 1), s('of'), s('nothing.'), s('down'), s('dumps'), s('simply'), s('bluffing.')
        self.main = s('main'); self.whil2 = s('while', 1); self.words = [t for hf in R.rows for r in hf['rows'] for _w, t in r]
        self.claps = [self.slap + .10 + .26 * i for i in range(int((self.every - self.slap - .1) / .26) + 1)]          # slowed down so that it can be seen
        self.claps += [self.every + .1 + .30 * i for i in range(int((self.you - self.every) / .30))]
        self.sfx = [('room', 0, D), ('squelch', .35, .6)] + [('squelch', c - .03, 1.1 if c < self.every else .55) for c in self.claps] + [('pop', c + .05, .4) for c in self.claps if c > self.chop - .3] + [('click', D - .02, 1.2), ('whoosh', self.yeah - .1, .6), ('squelch', self.late + .02, 1.6), ('pop', self.take - .05, 1.), ('pop', self.laid + .1, 1.), ('squelch', self.down, 1.), ('whoosh', self.simply - .1, .4)]

    def gap(self, t):
        """How far apart the two edges are: shut at every clap, or at every sung word."""
        R = self.R; g = .20 + .03 * np.sin(t * 2)
        if t < self.slap - .1: return g + .10 * np.sin(t * 3.1)
        ev = self.claps if t < self.you else None
        if ev is not None: x = min(abs(t - c) for c in ev); return float(np.clip(x / .13, 0, 1) ** 1.3 * .40)
        if t < R.D: return .10 * (1 - ease(t, self.you, self.you + .2)) + .02
        x = min([t - w for w in self.words if w <= t + .03] or [9.]); return .02 + .34 * float(np.sin(np.pi * np.clip((x + .03) / .22, 0, 1)))

    def at(self, t):
        R = self.R; D, e = R.D, R.dur; since, to, n = R.beat(t); q = since / max(since + to, 1e-3); on = t >= D - .02; loop = ease(t, e - .19, e - .05); beat = np.exp(-since * 8) * on * (1 - loop); bounce = hop(q) * on * (1 - loop)
        cam = keys(t, [(0, (-1.7, .75, 8.7)), (self.slap - .2, (-.9, .45, 7.4)), (self.over, (1.1, .25, 7.0)), (self.every - .1, (1.9, .05, 7.3)), (self.every + .55, (1.5, -2.6, 7.9)), (self.said, (.3, -1.6, 8.6)), (self.air, (-1.1, 1.9, 9.6)), (self.you - .2, (-1.0, 2.1, 9.6)), (self.you + .3, (0, .30, 6.6)), (D - .10, (0, .35, 6.2)), (D + .16, (0, 1.6, 16.6)), (self.take - .2, (1.5, 1.4, 16.2)), (self.whil, (-1.3, 1.4, 15.8)), (self.talk, (-.5, 1.2, 16.0)), (self.nothing, (.8, 1.0, 15.7)), (self.dumps, (1.4, 1.8, 15.7)), (self.simply, (.2, 1.4, 15.6)), (e - .19, (-.2, 1.3, 15.6)), (e - .05, (-1.7, .75, 8.7))])
        tgt = keys(t, [(0, (0, -.35, .5)), (self.every - .1, (0, -.35, .5)), (self.every + .55, (0, -2.4, .3)), (self.said, (0, -1.0, .3)), (self.air, (0, 1.4, .5)), (self.you - .2, (0, 1.5, .5)), (self.you + .3, (0, -.25, .5)), (D - .10, (0, -.25, .5)), (D + .16, (0, .95, .5)), (e - .19, (0, .95, .5)), (e - .05, (0, -.35, .5))])
        cam = cam + np.array([0, 0, -.25 * beat]); roll = .07 * np.sin(t * .9) * (t < D) * min(1, (D - t) * 2)
        g = self.gap(t) if t < e - .19 else self.gap(t) * (1 - loop) + .20 * loop; hitn = 0.
        for c in self.claps:
            if 0 <= t - c < .5: hitn = np.exp(-(t - c) * 11)
        sq = .13 * hitn * np.cos((min([t - c for c in self.claps if c <= t] or [9])) * 30) if t < self.you else .07 * beat; offL = offR = 0.; dl = dr = .03 * np.sin(t * 2.1); lidL, lidR, lo = .50, .50, -.60; gl, gr = np.array([.12 * np.sin(t), .04]), np.array([.12 * np.sin(t), .04]); ml = mr = .0; brow = .05; blue = 0.; tie = 0.; lady = (0, 0, 0, 0); cards = 0.; air = 1. if t > self.slap + .1 else 0.; top = 6.6; col = -.55; buzz = .5
        if self.slap - .1 < t < self.every: lidL = lidR = .50 - .55 * hitn
        if self.every <= t < self.you: gl = gr = np.array([0., -.5 + 1.1 * ease(t, self.said, self.air)])
        if self.you - .1 <= t < D: k = ease(t, self.you, self.you + .25); lidL = lidR = .50 + .10 * k; gl = gr = np.array([0., 0.]); brow = .16 * ease(t, self.do, self.do + .12); air = 1 - ease(t, self.you - .2, self.you + .1)
        if on:
            tie = min(1.15, max(0, spring(t - D + .02, 9, 18))) * (1 - loop); air = 1. - loop; ml = mr = .15 + .85 * min(1, g / .30); dl = dr = .10 * np.sin(np.pi * (n + q)); lidL = lidR = .72; gl, gr = np.array([.0, .1]), np.array([.0, .1])
            if self.yeah - .1 <= t < self.take - .05:
                k = ease(t, self.yeah - .1, self.yeah + .18); b = spring(t - self.late + .10, 9, 17) if t > self.late - .10 else 0; offR = 4.3 * k * (1 - b); shove = max(0, b) * np.exp(-max(0, t - self.late) * 5); offL = .5 * shove * hop(min(1, max(0, (t - self.late + .02) / .4))); mr = 1.; lidR = .95; gl = np.array([.60 * k, .0]); lidL = .60 - .2 * k; gr = np.array([-.3, 0.]); ml = ml * (1 if t < self.set else .4)
                if t > self.late: lidL = -.05 if t < self.late + .22 else .5
            if self.take - .1 <= t < self.talk + .1:
                k = ease(t, self.take - .1, self.take + .22); up = ease(t, self.laid - .02, self.laid + .42); lady = (-.18 * k + .06 * np.sin(t * 5), -.6 + 1.0 * k + .10 * bounce + 6.5 * up ** 2, 1.15 + 1.05 * k + .5 * up, 1.12 * min(1, k * 1.4)); gy = -.05 + .9 * up; gl = np.array([.55, gy]); gr = np.array([-.58, gy]); lidL = .70; lidR = .34 + .3 * up; offR = .55 * k * (1 - up); offL = .32 * k * (1 - up); ml = .35 + .5 * up; mr = .05; dl = .10 * k; brow = .15
            if self.talk - .02 <= t < self.down - .1: ml = mr = min(1, g / .26); gl, gr = np.array([.05, .05]), np.array([-.05, .05]); lidL = lidR = .62; col = -.55 - 7.5 * ease(t, self.of - .1, self.nothing + .25) ** 1.4; top = 7.4
            if self.nothing + .2 < t < self.whil2 + .3: air = 1 - ease(t, self.nothing + .15, self.down + .1)
            if self.down - .14 <= t < self.whil2 + .25: k = ease(t, self.down - .14, self.dumps + .1) * (1 - ease(t, self.whil2 - .05, self.whil2 + .22)); dl = dr = .62 * k + .03 * np.sin(t * 5); blue = k; lidL = lidR = .62 - .45 * k; gl = gr = np.array([0, -.75 * k]); ml = mr = .10; brow = -.05; col = -8.; g = g * (1 - k) + .16 * k
            if t >= self.whil2 + .1: cards = min(1.06, max(0, spring(t - self.simply + .12, 8, 14))) * (1 - ease(t, e - .27, e - .1)); lidL = lidR = .40; k = np.sin((t - self.simply) * 7); gl, gr = np.array([.55 * np.sign(k) * min(1, abs(k) * 3), .0]), np.array([.55 * np.sign(k) * min(1, abs(k) * 3), .0]); col = -8 + 7.45 * ease(t, e - .3, e - .03); air = 0.; ml = mr = .05; brow = .18 if t > self.bluff else .05
            if loop > 0: lidL, lidR, ml, mr = [a * (1 - loop) + b * loop for a, b in zip((lidL, lidR, ml, mr), (.5, .5, 0, 0))]; gl, gr = gl * (1 - loop) + np.array([0, .04]) * loop, gr * (1 - loop) + np.array([0, .04]) * loop
        if abs(t - 1.35) < .07 or (on and lady[3] == 0 and cards == 0 and (t * .53) % 1 > .97): lidL = lidR = -.12
        bulb = (.05 + .95 * ease(t, D - .06, D + .04)) * (1 - .75 * blue) * (1 - loop) + .05 * loop
        spit = 1.
        for c in [x for x in self.claps if x < self.every][::2]:
            if 0 <= t - c < .5: spit = (t - c) / .5
        phase = (t * 3.066) % .92 if t < self.you else (t * 2.6) % .92
        key = np.array([-.42, .62, .66]); key = key / np.linalg.norm(key)
        u = dict(uCam=cam, uTgt=tgt, uFov=2.55, uRoll=roll, uL=(g, offL, dl, sq), uR2=(g, offR, dr, sq), uLk=(lidL, lo, brow), uRk=(lidR, lo, brow), uGL=gl, uGR=gr, uLady=lady, uAir=(phase, air, top), uBuzz=buzz, uTie=tie, uBulb=bulb, uChase=np.floor(t / .5), uBlue=blue, uCards=cards, uMouthL=ml, uMouthR=mr, uSpit=spit, uBrow=brow, uCol=col,
                 uPanel=(0, 1.75, 2.9), uPanelYaw=.05 * np.sin(t * 1.6), uDeep=.20, uFromTop=5., uWater=-99., uChop=0., uSea=(0, 0, 0),
                 uKey=key, uKeyC=np.array([1.25, 1.12, 1.0]) * (1 - blue) + np.array([.35, .5, 1.0]) * blue, uFillC=np.array([.27, .20, .30]) * (1 - blue) + np.array([.10, .14, .34]) * blue, uRimC=np.array([.40, .28, .50]) * (1 - blue) + np.array([.15, .25, .6]) * blue, uLampC=(1., .80, .45), uLamp=(0, 5.0, 3.6, .8 * bulb), uFar=40., uFogK=.002)
        d = float(np.linalg.norm(cam - np.array([0, 0 if t < self.every or t > self.you else tgt[1], 1.0])))
        return u, dict(dof=.6 if t < D else .2, focus=d, near=1.6 + 3 * on, far=1.5 + 4 * on, gain=1., sat=1.25)
