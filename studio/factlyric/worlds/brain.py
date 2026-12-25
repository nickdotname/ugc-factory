"""`brain`: a pink brain with a face of its own in the salt water of a green clay head, behind a porthole in the forehead. Dark inside, ice blue
outside: the camera backs out of the window on the last spoken line, goes over the open lid, and falls back in."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 170
#define STRIDE .86
uniform vec4 uBr, uWorry, uFinger, uHands; uniform vec3 uSq; uniform vec2 uLook, uGaze; uniform float uLidA, uBars, uShut, uTight, uFlat, uCold, uBub, uMouth, uFace, uFaceLid, uSnork, uDent, uBeat, uTip, uDark;
const vec3 WC=vec3(0.,1.2,0.);
float skull(vec3 p){ float f=ell(p-vec3(0,.2,0),vec3(2.65,3.6,2.5)); f=smin(f,ell(p-vec3(0,-2.05,.35),vec3(1.95,1.55,1.95)),.8); vec3 s=vec3(abs(p.x),p.yz); f=smin(f,length(s-vec3(1.30,-1.75,1.25))-.85,.5); return f; }
float cave(vec3 p){ return ell(p-vec3(0,1.2,0),vec3(2.12,2.42,2.1)); }
float lids(vec3 q,float r,float up,float lo){ float s=abs(length(q)-r-.05)-.045; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.05); }
// the brain in its own space, about 1.1 wide each way; gQ.x keeps how deep in a groove we are
float gGr=0.; int gBp=0; vec3 gE=vec3(0);
float brain(vec3 q){
  float b=length(q)-1.75; if(b>.6&&(!gExact||b>1.8)) return b;
  vec3 s=vec3(abs(q.x),q.yz); float d=smin(ell(s-vec3(.42,.08,-.05),vec3(.80,.92,1.20)),ell(s-vec3(.55,-.42,-.10),vec3(.58,.50,.85)),.25);
  float face=smoothstep(.75,.45,length((q.xy-vec2(0,-.06))*vec2(.95,1.25)))*step(0.,q.z);
  vec3 w=q*7.4+vec3(q.x<0.?2.7:0.,0,0); w+=.9*sin(w.yzx*.55+vec3(1,2,3)); float g=dot(sin(w),cos(w.yzx))/1.5; float k=mix(.27,.36,uTight); float gr=exp(-sq(g/k))*(1.-.92*face); float mid=exp(-sq(q.x/.075))*(1.-.75*face*step(q.y,.35));
  gGr=max(gr,mid); d+=(.075+.035*uTight)*gr+.17*mid-.035; d*=.62; gBp=0; float x;
  // stem
  x=cap2(q,vec3(0,-.6,-.35),vec3(0,-1.25,-.5),.26,.17)*.9; if(x<d) gGr=0.; d=smin(d,x,.10);
  vec3 e=vec3(abs(q.x)-.40,q.y-.10,q.z-.98); x=length(e)-.29; if(x<d){ d=x; gBp=1; gE=vec3(q.x-sign(q.x)*.40,e.yz); }
  x=lids(e,.29,uLook.x,uLook.y)*.9; if(x<d){ d=x; gBp=2; }
  float mx=clamp(q.x,-.20,.20); x=(length(vec3(q.x-mx,q.y+.37+uMouth*mx*mx*3.,q.z-1.13))-.042)*.8; if(x<d){ d=x; gBp=3; }
  return d; }
float map(vec3 p){
  float d=1e3; float sk=skull(p),ca=cave(p); vec2 w=p.xy-WC.xy; float wr=length(w);
  // the skull: hollow, a round window in front, open at the top
  float h=smax(sk,-ca,.08); h=smax(h,-max(wr-1.50,-p.z),.06); float cut=3.02; float bot=smax(h,p.y-cut,.05); hit(d,bot,1.);
  { vec3 q=p-vec3(0,cut,-1.55); q.yz=rot(uLidA)*q.yz; q+=vec3(0,cut,-1.55); float b=length(q-vec3(0,3.2,0))-2.1; if(b<.5||gExact&&b<1.6){ float l=smax(smax(skull(q),-cave(q),.06),cut+.015-q.y,.05); hit(d,l,2.); if(uLidA>.03){ vec3 a=vec3(abs(p.x)-.45,p.y-cut,p.z+1.72); hit(d,length(a)-.17,7.); } } else d=min(d,b); }
  // the porthole
  if(p.z>.5){ vec2 r=vec2(wr-1.60,p.z-2.06); r=abs(r)-vec2(.12,.50); float po=length(max(r,0.))+min(max(r.x,r.y),0.)-.05; hit(d,po,7.); float an=atan(w.y,w.x); float aa=PI/5.; an=mod(an+aa*.5,aa)-aa*.5; vec3 bo=vec3(vec2(cos(an),sin(an))*wr-vec2(1.60,0),p.z-2.60); hit(d,ell(bo,vec3(.075,.075,.06))*.8,7.);
    if(uBars<6.){ float bx=clamp(floor(w.x/.62+.5),-2.,2.)*.62; vec3 q=vec3(w.x-bx,w.y-uBars,p.z-2.36); float hh=sqrt(max(2.3-bx*bx,.01)); float ba=max(max(length(q.xz)-.085,abs(q.y)-hh),wr-1.55); hit(d,ba,8.); } }
  // its owner's face
  if(p.z>0.&&p.y<.4){ vec3 s=vec3(abs(p.x),p.yz); vec3 e=s-vec3(.92,-1.02,2.02); hit(d,length(e)-.46,3.); if(gWant&&gId==3.) gQ=vec3(p.x-sign(p.x)*.92,e.yz); hit(d,lids(e,.46,uFaceLid,-.62)*.9,4.); hit(d,cap2(p,vec3(0,-1.25,2.35),vec3(0,-1.62,2.58),.17,.28),5.);
    hit(d,cap2(s,vec3(.55,-.50+.10*uFace,2.45),vec3(1.30,-.52-.06*uFace,2.02),.10,.07),6.); float mx=clamp(p.x,-.55,.55); hit(d,(length(vec3(p.x-mx,p.y+2.30+uFace*mx*mx*.5+uCold*.05*sin(p.x*14.+uT*40.),p.z-(2.33-mx*mx*.40)))-.075)*.8,9.); }
  { vec3 s=vec3(abs(p.x),p.yz); float ea=length((s-vec3(2.62,-.9,-.1))*vec3(1.5,1.,1.2))-.52; hit(d,ea*.7,1.); }
  if(p.y<-2.8){ float ne=cap2(p,vec3(0,-3.,-.2),vec3(0,-4.6,-.2),1.05,1.1); hit(d,ne,1.); vec3 q=p-vec3(0,-4.25,-.2); float co=1e3; for(int i=0;i<3;i++) co=min(co,length(vec2(length(q.xz)-1.22-.10*float(i),q.y+.42*float(i)))-.27); float bo=ell(p-vec3(0,-6.7,-.3),vec3(3.6,1.9,1.9)); hit(d,smin(co,bo,.15),10.); }
  // the brain
  { vec3 q=(p-uBr.xyz); q.xy=rot(uBr.w)*q.xy; q/=uSq; float m=min(uSq.x,min(uSq.y,uSq.z)); float dn=uDent*exp(-dot(q-vec3(.66,.62,.80),q-vec3(.66,.62,.80))*3.4); float x=brain(q); x=(x+dn*.5)*m; if(uFlat>0.) x=smax(x,p.z-2.44,.14); if(x<d){ d=x; if(gWant){ gId=20.+float(gBp); gQ=q; gTag=gGr; if(gBp==1) gQ=gE; } } }
  if(uHands.w>.02){ vec3 s=vec3(abs(p.x-uHands.x),p.y-uHands.y,p.z-uHands.z); vec3 a=vec3(.62,0,0); float x=min(ell(s-a,vec3(.19,.17,.17)),smin(cap2(s,a-vec3(0,.02,.12),vec3(.80,-.45,-1.3),.075,.09),length(s-a-vec3(-.12,.12,.08))-.075,.04)); hit(d,x,24.); }
  if(uFinger.w>.02){ vec3 a=uFinger.xyz,v=normalize(vec3(.62,.36,.70)); vec3 q=p-a; float t=dot(q,v); float r=.27+.03*exp(-sq((t-.95)*4.))+.04*sat(t*.3); float x=(length(q-v*clamp(t,.0,6.))-r)*.85; x=smin(x,cap2(q,v*1.9+vec3(.5,-.5,0),v*6.+vec3(.6,-.7,0),.42,.6),.25); hit(d,x,12.); if(gWant&&gId==12.) gQ=vec3(t,0,0); }
  if(uWorry.w>.02) for(int i=0;i<3;i++){ float a=uWorry.x+float(i)*2.094; vec3 c=vec3(cos(a)*1.32,1.25+.55*sin(a*2.+float(i)),.55+.95*sin(a)); vec3 q=p-c; q.xy=rot(uT*3.+float(i))*q.xy; q.yz=rot(uT*2.)*q.yz; float r=length(q),R=.20*uWorry.w; if(r>R*2.6){ d=min(d,r-R*2.); continue; } vec3 u=q/max(r,1e-3); float sp=pow(sat(max(abs(u.x),max(abs(u.y),abs(u.z)))),14.)+pow(sat(max(abs(u.x+u.y),max(abs(u.y+u.z),abs(u.x-u.z)))*.7071),18.); hit(d,(r-R*(1.+.75*sp))*.45,13.); }
  if(uBub>.01) for(int i=0;i<7;i++){ float f=float(i),t=fract(uT*(.22+.05*h11(f))+h11(f+3.)); vec3 c=vec3((h11(f+7.)-.5)*2.5+.08*sin(uT*5.+f),-.5+3.2*t,.3+1.4*h11(f+9.)); hit(d,length(p-c)-(.03+.06*h11(f+1.))*uBub*smoothstep(0.,.1,t)*smoothstep(1.,.9,t),14.); }
  if(uSnork>.02){ vec3 q=p-uBr.xyz-vec3(1.12,.1,.9); float y=clamp(q.y,-.35,1.0*uSnork); float x=length(vec3(q.x,q.y-y,q.z))-.105; x=min(x,cap2(q,vec3(0,-.35,0),vec3(-.95,-.46,.42),.10,.10)); hit(d,x,15.); if(gWant&&gId==15.) gQ=q; }
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.55,.70,.85),vec3(1.05,1.12,1.2),sat(d.y*.6+.5)); float s=smoothstep(.82,.90,dot(d,normalize(vec3(-.50,.66,.56))))+.35*smoothstep(.92,.96,dot(d,normalize(vec3(.75,.35,.56)))); return c+s*(1.-smoothstep(.12,.3,gRough))*4.6; }
vec3 back(vec3 d){ return mix(vec3(.62,.86,.96),vec3(.18,.55,.90),sat(d.y*1.3+.45)); }
void eye(vec3 q0,vec2 look,vec3 ic,out Mat m){ vec3 q=normalize(q0),g=normalize(vec3(look,1.5)); float a=acos(clamp(dot(q,g),-1.,1.)); m=Mat(vec3(.95,.94,.92),1.,.02,.2,vec3(0),vec3(.4,.3,.3)); m.alb=mix(m.alb,ic*(1.-.6*smoothstep(.50,.60,a)),smoothstep(.60,.57,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(.36,.33,a)); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id>89.){ float face=smoothstep(.02,.07,gQ.z); m.alb=mix(vec3(.95,.90,.93),vec3(.98,.015,.24),face); m.gloss=1.; m.rough=.1; m.glow=face*vec3(.42,.0,.09)*(1.+.6*exp(-uRowB[int(gTag)].w*7.)); return; }
  bool in_=cave(p)<.03&&id<2.5;
  if(in_){ m.alb=vec3(.02,.20,.26)*(.8+.5*vn(p*3.)); m.gloss=.5; m.rough=.4; return; }
  if(id<2.5||id>3.5&&id<5.5){ float f=fbm(p*2.2); m.alb=mix(vec3(.36,.80,.12),vec3(.50,.90,.20),f); m.alb*=.93+.14*vn(p*vec3(9.,26.,9.)); m.alb=mix(m.alb,vec3(.95,.62,.30),.40*smoothstep(1.,.2,length(vec3(abs(p.x),p.yz)-vec3(1.45,-1.75,1.7)))); m.alb*=.9; if(id>4.5) m.alb=mix(m.alb,vec3(.95,.55,.30),.45); m.alb=mix(m.alb,vec3(.40,.80,.98),uCold*(.10+.32*sat(n.y))); m.gloss=.5; m.rough=.40; m.sss=.8; m.inner=vec3(.45,.75,.08); return; }
  if(id<3.5){ eye(gQ,uGaze,vec3(.85,.42,.05),m); return; }
  if(id<6.5){ m.alb=vec3(.03,.16,.10)*(.7+.6*vn(p*vec3(30.,9.,9.))); m.gloss=.4; m.rough=.4; return; }
  if(id<8.5){ m.alb=id<7.5?vec3(.80,.20,.02):vec3(.30,.33,.38); m.gloss=id<7.5?1.1:3.6; m.rough=.06; return; }
  if(id<9.5){ m.alb=vec3(.05,.28,.07); m.gloss=1.; m.rough=.14; return; }
  if(id<10.5){ float k=.5+.5*sin(p.x*26.); m.alb=vec3(.98,.36,.05)*(.72+.35*k); m.gloss=.25; m.rough=.6; return; }
  if(id<12.5){ m.alb=vec3(1.,.72,.03); m.gloss=1.; m.rough=.16; m.sss=.7; m.inner=vec3(.9,.45,.02); return; }
  if(id<13.5){ m.alb=vec3(.20,.03,.55); m.glow=vec3(.10,.0,.30); m.gloss=1.5; m.rough=.08; return; }
  if(id<14.5){ m.alb=vec3(.45,.85,.95); m.gloss=2.; m.rough=.03; m.glow=vec3(.05,.22,.28); return; }
  if(id<15.5){ m.alb=mix(vec3(1.,.72,.03),vec3(.95,.12,.10),step(.78,gQ.y)); m.gloss=1.2; m.rough=.08; m.glow=m.alb*.12; return; }
  if(id>20.5&&id<21.5){ eye(gQ,uGaze,vec3(.10,.55,.85),m); m.glow=m.alb*(.10+.42*uDark); return; }
  float g=id<20.5?gTag:0.; vec3 pk=vec3(1.,.24,.46); if(id>21.5&&id<22.5) pk=vec3(1.,.32,.52); m.alb=mix(pk,vec3(.50,.01,.14),g*.9); m.alb=mix(m.alb,vec3(1.,.22,.30),uTight*.45*(1.-g)); m.alb=mix(m.alb,vec3(.62,.50,1.),uCold*.45); if(id>22.5&&id<23.5) m.alb=vec3(.40,.02,.14);
  if(id<20.5){ float ck=smoothstep(.20,.05,length((vec2(abs(gQ.x),gQ.y)-vec2(.62,-.24))*vec2(1.,1.3)))*step(.3,gQ.z); m.alb=mix(m.alb,vec3(1.,.12,.30),ck*.55); }
  m.alb*=1.-.62*uDark; m.gloss=1.3; m.rough=.12; m.sss=.9; m.inner=vec3(1.,.12,.32)*(1.-.7*uDark); m.glow=m.alb*vec3(.10,.07,.10); }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){
  vec3 p=o+rd*t; bool inside=cave(p)<.06&&p.y<3.1; float tw=(2.5-o.z)/min(rd.z,-1e-3); vec2 w=(o+rd*tw).xy-WC.xy; bool win=rd.z<0.&&tw>0.&&length(w)<1.52&&tw<t+.1;
  if(inside){ float dep=win?max(t-tw,0.):1.2; float k=exp(-dep*.23); vec3 sea=mix(vec3(.004,.05,.085),vec3(.01,.17,.23),sat((p.y+.8)*.32))*(1.-.85*uDark); float ca=pow(.5+.5*sin(p.x*5.+uT*1.7+2.*sin(p.z*3.+uT)+2.*vn(p*2.+uT*.6)),6.); c=mix(sea,c*mix(vec3(.75,.92,1.),vec3(1.),k),k)+vec3(.02,.09,.10)*ca*sat(p.y*.3)*(1.-uDark); }
  if(win&&inside){ float r=length(w)/1.5; float a=dot(w,normalize(vec2(-.6,1.))); float st=smoothstep(.72,.80,a)*smoothstep(1.16,1.08,a)*smoothstep(1.0,.9,r)+.6*smoothstep(1.20,1.22,a)*smoothstep(1.30,1.28,a)*smoothstep(1.0,.94,r); float far=smoothstep(3.,9.,o.z-2.5); c+=vec3(.55,.75,.85)*(st*.34*far+.18*pow(r,8.)*far); }
  if(uCold>.01){ float mo=0.; for(int k=0;k<6;k++){ float z=6.+float(k)*1.9; if(z>t) break; vec3 q=o+rd*z; vec2 u=vec2(q.x+.3*sin(uT*.9+float(k)*2.),q.y+uT*(2.4+.4*float(k)))/1.25; vec2 i=floor(u); vec2 f=fract(u)-.5-(vec2(h21(i+float(k)*7.),h21(i+31.+float(k)))-.5)*.7; float rr=.10*mix(.45,1.,h21(i+5.)); mo+=smoothstep(rr,rr*.5,length(f))*step(.42,h21(i+9.)); } c=mix(c,vec3(1.05,1.1,1.15),sat(mo)*uCold*.92); }
  return c; }
'''


class World:
    FONT, WIDE, BIG, LEAD, GLSL = 'Montserrat-ExtraBold.ttf', 4.1, 1.0, 1.10, GLSL

    def __init__(self, R):
        self.R = R; W = R.word; s = R.sung; D = R.D; self.float_, self.salt, self.dark, self.poke, self.no, self.pain, self.so, self.lump, self.never = W(1, 'It'), W(1, 'salt'), W(1, 'dark'), W(2, 'Poke'), W(2, 'No'), W(2, 'pain'), W(3, 'So'), W(3, 'lump'), W(3, 'never')
        self.head, self.like, self.treason, self.still, self.stress, self.whil, self.breath, self.cant, self.out, self.it, self.frz = s('head'), s('like'), s('treason'), s('still'), s('stress'), s('while'), s('breathing'), s("can't"), s('outside'), s('it'), s('freezing')
        self.hit = self.poke + .34; self.gone = self.so - .06; e = R.dur
        self.sfx = [('room', 0, D), ('trickle', .1, self.so)] + [('pop', self.float_ + .16 * i, .35) for i in range(7)] + [('squelch', self.hit - .04, 1.4), ('squelch', self.hit + .50, .9), ('squelch', self.hit + 1.2, 1.1), ('whoosh', self.lump, .5), ('squelch', D + .05, 1.0), ('click', self.dark, 1.2), ('click', self.poke - .24, 1.2), ('click', self.like + .02, 1.3), ('click', self.like + .12, .9), ('whoosh', self.cant, .5), ('click', e - .52, 1.4), ('whoosh', e - .3, .5)]

    def at(self, t):
        R = self.R; D, e = R.D, R.dur; since, to, n = R.beat(t); q = since / max(since + to, 1e-3); on = t > D; loop = ease(t, e - .46, e - .05); beat = np.exp(-since * 8) if on else 0
        cam = keys(t, [(0, (.42, 1.45, 5.0)), (self.float_, (-.10, 1.30, 5.15)), (self.dark, (-.45, 1.05, 5.25)), (self.poke, (-.2, 1.25, 5.3)), (self.so, (-.1, 1.3, 5.35)), (self.never, (0, .6, 12.6)), (D + .1, (0, -.2, 15.8)), (self.treason, (.5, .2, 15.2)), (self.still, (-.5, .1, 15.0)), (self.breath, (.3, -.1, 15.2)), (self.cant - .30, (.2, .0, 15.4)), (self.cant + .22, (.5, 7.2, 17.6)), (self.frz, (.2, 6.9, 17.4)), (e - .46, (0, 4.8, 15.8)), (e - .20, (.1, 1.9, 8.6)), (e - .05, (.42, 1.45, 5.0))])
        tgt = keys(t, [(0, (.02, 1.02, .9)), (self.so, (.02, .98, .9)), (self.never, (0, -.35, .6)), (D + .1, (0, -.95, .6)), (self.cant - .30, (0, -.95, .6)), (self.cant + .22, (0, .62, .3)), (self.frz, (0, .55, .3)), (e - .46, (0, -.4, .4)), (e - .20, (.02, .9, .8)), (e - .05, (.02, 1.02, .9))])
        fov = float(keys(t, [(0, 1.92), (self.so, 1.95), (D, 2.5), (e - .46, 2.5), (e - .05, 1.92)])); cam = cam + np.array([0, 0, -.28 * beat * (1 - loop)])
        # where the brain is and how it is squeezed
        bx, by, bz = .05 * np.sin(t * .9), 1.16 + .07 * np.sin(t * 1.7), .25; roll = .05 * np.sin(t * 1.1); sq = np.ones(3); flat = 0.; up, lo = .52, -.62; gx, gy = .15 * np.sin(t * .8), .05; mouth = .0
        if t < .5: gy = .05; up = .52 + .25 * (1 - ease(t, 0, .4))
        if (abs(t - self.float_ - .5) < .07) or (on and (t * .41 + .2) % 1 > .965): up = -.10; lo = -.12
        fing = 0.; fx = np.array([4.6, 3.4, 4.6]); dent = 0.
        if self.poke - .35 < t < self.so + .5:
            k = ease(t, self.poke - .2, self.hit) - .32 * ease(t, self.hit + .16, self.hit + .30) + .32 * ease(t, self.hit + .42, self.hit + .55) - .40 * ease(t, self.hit + .85, self.hit + 1.0) + .40 * ease(t, self.hit + 1.12, self.hit + 1.25) - 1.0 * ease(t, self.so - .5, self.so); fing = 1.; tip = np.array([.80, 1.84, 1.36]); fx = tip + np.array([.62, .36, .70]) * 3.6 * (1 - k); dent = max(0., (k - .72) / .28) * .75; bx -= .16 * dent; roll += .10 * dent
            wob = spring(t - self.hit, 5, 24) if t > self.hit else 0; sq = sq * (1 + np.array([-.05, .05, .02]) * (np.sin((t - self.hit) * 24) * np.exp(-(t - self.hit) * 4) if t > self.hit else 0)); look = ease(t, self.hit + 1.40, self.hit + 1.52) * (1 - ease(t, self.so + .1, self.so + .3)); gx, gy = .02 + .75 * look, .02 + .45 * look; up = .46 + .12 * look
        bub = .8 + .2 * np.sin(t); lid = 0.; bars = 9.; hands = 0.; hy = 1.05; worry = 0.; tight = 0.; cold = 0.; snork = 0.; fl = .30; fmouth = .25; fgx, fgy = 0., 0.
        if on and t < self.still: k = ease(t, D - .02, D + .10); bz = .25 + k * 1.22 + .10 * beat; flat = k; sq = np.array([1 + .24 * k + .05 * beat, 1 + .24 * k + .05 * beat, 1 - .10 * k]); up, lo = .62, -.70; mouth = 1.; gy = -.25; gx = .25 * np.sin(t * 5); fgy, fl = .75 * k, .55
        if self.like - .2 < t < self.whil:
            k = min(1, max(0, (t - self.like + .05) / .16)); u = ease(t, self.still - .12, self.still + .12) if t > self.still - .12 else 0; bars = 3.4 * (1 - k * k) + .10 * np.exp(-max(0, t - self.like - .11) * 12) * np.sin(max(0, t - self.like - .11) * 50) + 3.4 * u; hands = ease(t, self.like + .12, self.like + .25) * (1 - u); back = ease(t, self.like, self.like + .14)
            if t < self.still: bz -= .95 * back; flat = 1 - back; mouth = 1.; hy = 1.0 + .03 * np.sin(t * 30) * (t > self.treason); bx = .07 * np.sin(t * 21) * (t > self.treason)
        if self.still - .05 <= t < self.whil + .1: tight = ease(t, self.still, self.stress) * (1 - ease(t, self.whil - .1, self.whil + .1)); worry = tight; sq = sq * (1 - .05 * tight + .02 * np.sin(t * 44) * tight); up, lo = .75, -.72; mouth = 1.6; gx, gy = .55 * np.sin(t * 9), .35 * np.cos(t * 9); fl = .42
        if self.whil - .05 <= t < self.cant: k = ease(t, self.whil, self.breath + .28) * (1 - ease(t, self.breath + .42, self.cant)); sq = np.ones(3) * (1 + .17 * k); snork = ease(t, self.whil - .05, self.whil + .1); up, lo = .28, -.45; mouth = -.8; fl = .10
        if self.cant - .1 <= t:
            snork = 1 - ease(t, self.cant - .1, self.cant + .05); k = spring(t - self.cant, 7, 13); drop = ease(t, self.frz + .10, e - .42); lid = 1.75 * min(1.06, max(0, k)) * (1 - ease(t, e - .62, e - .46) ** 1.5); by += 2.12 * min(1.08, max(0, k)) * (1 - drop); bz = .25 + .15 * k * (1 - drop)
            up, lo, mouth = .80, -.72, -.6; gx, gy = .5 * np.sin((t - self.cant) * 6), .25; cold = ease(t, self.it - .12, self.frz + .1) * (1 - loop); fl = .62; fgy = .8; fmouth = -.2 * (1 - cold) + .0
            if cold > .1: bx += .045 * np.sin(t * 62) * cold; mouth = .8; up, lo = .55, -.55
        if loop > 0: up, lo, gx, gy, mouth = [a * (1 - loop) + b * loop for a, b in zip((up, lo, gx, gy, mouth), (.77, -.62, 0, .05, 0))]
        if on and (t * .47) % 1 > .97: fl = -.12
        lamp = np.array([.1 + .5 * np.sin(t * .5) * (t < self.so), 2.45, 2.15]); dk = ease(t, self.dark - .05, self.dark + .12) * (1 - ease(t, self.poke - .28, self.poke - .16)); k = .74 * (1 - .93 * dk); snd = lid / 1.75
        key = np.array([-.50, .64, .58]); key = key / np.linalg.norm(key)
        u = dict(uCam=cam, uTgt=tgt, uFov=fov, uRoll=.05 * np.sin(t * .8) * (1 - loop) * (not on), uBr=(bx, by, bz, roll), uSq=sq, uFlat=flat, uLook=(up, lo), uGaze=(gx if t < self.so or on and fgy == 0 else fgx, gy if fgy == 0 else fgy), uMouth=mouth, uDent=dent, uFinger=(*fx, fing), uBars=bars, uHands=(bx * .3, hy + .15, 2.44, hands), uWorry=(t * 4.2, 0, 0, worry), uTight=tight,
                 uBub=bub, uSnork=snork, uDark=dk, uLidA=lid, uCold=cold, uFace=fmouth, uFaceLid=fl, uPanel=(0, -2.75 + 1.75 * ease(t, self.cant - .22, self.cant + .22), 3.9), uPanelYaw=.05 * np.sin(t * 1.6), uDeep=.20, uFromTop=0., uWater=-99., uChop=0., uSea=(0, 0, 0),
                 uKey=key, uKeyC=(1.22, 1.14, 1.02), uFillC=(.26, .30, .34), uRimC=(.22, .30, .36), uLampC=(1.05, .96, .88), uLamp=(*lamp, 1.45 * k + .3 * snd), uFar=48., uFogK=.002)
        d = float(np.linalg.norm(cam - np.array([0, 1.2, 1.3])))
        return u, dict(dof=.55 if t < self.so else .25, focus=d, near=2.2, far=2.6 + 4 * on, gain=1., sat=1.22)
