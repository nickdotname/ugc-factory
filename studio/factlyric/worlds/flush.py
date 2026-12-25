"""`flush`: a toilet with eyes on its tank and a pink lid for a mouth, in a mint green bathroom. The camera goes straight up with the cloud, past a tape
measure, to a toothbrush that has to stand there; falls back down; and the toilet answers. The cloud is dyed: the real one cannot be seen."""
import numpy as np
from . import ease, keys, hop, spring

GLSL = r'''
#define STEPS 170
#define STRIDE .86
uniform vec4 uLook, uMouthA, uCloud, uBot, uBrush, uPour; uniform float uNight, uSwirl, uLever, uFall, uTint, uShake, uFoam;
const vec3 BC=vec3(0,1.55,.85);
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
float lids(vec3 q,float r,float up,float lo){ float s=abs(length(q)-r-.055)-.050; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.06); }
float inner(vec3 p){ return ell(p-BC,vec3(.76,1.12,1.0)); }
float level(vec2 u){ float r=length(u*vec2(1.,.85)),a=atan(u.y,u.x); return .98-uSwirl*(.55*exp(-r*r*7.)-.10*smoothstep(.1,.6,r))+uSwirl*.030*sin(a*3.+r*17.-uT*13.)*smoothstep(.06,.3,r)+.012*sin(u.x*9.+uT*3.)*sin(u.y*8.-uT*2.6); }
float seg(vec2 p,vec2 a,vec2 b){ vec2 d=b-a; return length(p-a-d*sat(dot(p-a,d)/dot(d,d))); }
float digit(vec2 p,int n){ float d=1e3; vec2 a=vec2(-.09,.18),b=vec2(.09,.18),c=vec2(-.09,0),e=vec2(.09,0),f=vec2(-.09,-.18),g=vec2(.09,-.18);
  if(n==1){ d=min(seg(p,vec2(0,.18),vec2(0,-.18)),seg(p,vec2(0,.18),vec2(-.07,.11))); return d; }
  d=min(seg(p,a,b),seg(p,f,g)); if(n==2) return min(d,min(seg(p,b,e),min(seg(p,c,e),seg(p,c,f)))); if(n==3) return min(d,min(seg(p,b,g),seg(p,c,e))); if(n==4) return min(seg(p,a,c),min(seg(p,c,e),seg(p,b,g))); return min(d,min(seg(p,a,c),min(seg(p,c,e),seg(p,e,g)))); }
float map(vec3 p){
  float d=1e3; hit(d,p.y,40.); hit(d,p.z+1.25,41.); vec3 s=vec3(abs(p.x),p.yz);
  if(p.y<5.6){ float bd=box(p-vec3(0,2.5,.4),vec3(1.7,2.6,2.),.1); if(bd>.5&&!gExact) d=min(d,bd); else {
    vec3 w=p; w.x+=uShake*.02*sin(uT*47.); vec3 sw=vec3(abs(w.x),w.yz);
    float o=smax(ell(w-vec3(0,1.50,.82),vec3(1.03,1.22,1.30)),w.y-1.60,.08); o=smin(o,cap2(w*vec3(1.,1.,.8),vec3(0,.15,.22),vec3(0,.85,.42),.60,.50),.35); o=smin(o,ell(w-vec3(0,.06,.35),vec3(.86,.20,1.15)),.18); o=smax(o,-inner(w),.05); o=smin(o,box(w-vec3(0,1.62,-.52),vec3(.72,.34,.50),.12),.18); hit(d,o*.9,1.);
    if(inner(w)<.25){ float wl=max(w.y-level(w.xz-BC.xz),inner(w)-.02); hit(d,wl*.6,2.); if(gWant&&gId==2.) gQ=vec3(w.xz-BC.xz,0); }
    { float e=length(vec2(w.x/.96,(w.z-.85)/1.17)); float r=(abs(e-.835)-.165)*.93; hit(d,smax(r,abs(w.y-1.70)-.065,.07),3.); }
    { vec3 q=w-vec3(0,1.80,-.24); q.yz=rot(uMouthA.x)*q.yz; float e=length(vec2(q.x/.98,(q.z-1.09)/1.19)); float l=smax((e-1.)*.93,abs(q.y-.05-.09*(1.-e*e))-.060,.07); hit(d,l*.9,4.); if(gWant&&gId==4.) gQ=q; hit(d,cap2(sw,vec3(.40,1.78,-.27),vec3(.62,1.78,-.27),.09,.09),7.); }
    hit(d,box(w-vec3(0,2.78,-.80),vec3(1.05-.05*(3.7-w.y),.98,.42),.17),1.); hit(d,box(w-vec3(0,3.80,-.78),vec3(1.16,.115,.52),.09),1.);
    { vec3 a=vec3(-.98,3.40,-.32),v=vec3(-sin(1.35-uLever),-cos(1.35-uLever),0.); hit(d,min(cyl((w-a).xzy,.14,.06,.03),cap2(w,a+vec3(0,0,.09),a+vec3(0,0,.12)+v*.62,.055,.085)),7.); }
    vec3 e=sw-vec3(.50,4.28,-.52); hit(d,length(e)-.47,5.); if(gWant&&gId==5.) gQ=vec3(w.x-(w.x<0.?-1.:1.)*.50,e.yz); hit(d,lids(e,.47,uLook.z,uLook.w)*.9,6.); hit(d,smin(length(e-vec3(0,-.42,0))-.30,1e3,.1),6.);
  } }
  // a roll of paper
  if(p.y<5.6){ vec3 q=p-vec3(1.80,2.45,-.78); float b=length(q)-.9; if(b<.3||gExact){ hit(d,max(cyl(q.yxz,.36,.30,.04),-(length(q.yz)-.12)),8.); hit(d,box(q-vec3(0,-.42,.35),vec3(.28,.44,.012),.01),8.); hit(d,cyl(q.yxz,.07,.42,.03),7.); } else d=min(d,b); }
  // the tape measure: a foot is 1.28
  { vec3 q=p-vec3(-1.62,4.95,-1.20); hit(d,box(q,vec3(.27,3.32,.035),.02),9.); }
  // the shelf and who lives there
  if(p.y<=6.6&&!gExact) d=min(d,max(7.05-p.y,.05)); else if(p.y>4.5) { vec3 q=p-vec3(.42,7.66,-.70); float bd=box(q-vec3(0,1.4,0),vec3(1.25,1.6,.7),.1); if(bd>.4&&!gExact) d=min(d,bd); else {
    hit(d,box(q,vec3(1.12,.07,.50),.05),10.); hit(d,cap2(vec3(abs(q.x)-.8,q.yz),vec3(0,-.05,-.3),vec3(0,-.38,-.5),.05,.05),7.);
    vec3 c=q-vec3(0,.50,.02); hit(d,max(cyl(c,.40+.05*c.y,.44,.05),-cyl(c-vec3(0,.12,0),.33,.44,.03)),11.);
    vec3 b=q-vec3(0,.25,.02); b.xy=rot(.10+uBrush.w)*b.xy; b.y/=uBrush.z; float hw=.17+.13*smoothstep(.45,1.0,b.y); hit(d,box(b-vec3(0,.95,0),vec3(hw,.95,.12),.10)*.85,12.); hit(d,box(b-vec3(0,2.12,0),vec3(.24,.42,.10),.09),12.); hit(d,box(b-vec3(0,.98,.09),vec3(.30,.045,.06),.04),11.);
    { vec3 r=b-vec3(0,2.13,.22); vec3 g=r; g.xy=mod(g.xy+.05,.10)-.05; float br=max(length(g.xy)-.041,abs(r.z)-.17); br=max(br,max(abs(r.x)-.20,abs(r.y)-.35)); hit(d,br*.7,13.); if(gWant&&gId==13.) gQ=r; }
    vec3 e=vec3(abs(b.x)-.135,b.y-1.50,b.z-.075); hit(d,length(e)-.125,14.); if(gWant&&gId==14.) gQ=vec3(b.x-sign(b.x)*.135,e.yz); hit(d,max(lids(e,.115,uBrush.x,uBrush.y),-e.z-.02)*.9,15.); { float mx=clamp(b.x,-.13,.13); hit(d,length(vec3(b.x-mx,b.y-1.20-.05*sin(b.x*34.+uT*9.)*uBrush.w*9.,b.z-.125))-.026,16.); }
    // what comes down
    if(uFall>0.) for(int i=0;i<12;i++){ float f=float(i); vec2 u=vec2((h11(f+2.)-.5)*1.9,.10+.34*h11(f+5.)); float ld=.10; if(abs(u.x)<.42) ld=.96; if(i==3){ u=vec2(-.17,.12); ld=2.56; } if(i==7){ u=vec2(-.30,.22); ld=2.05; } if(i==9){ u=vec2(-.62,.3); ld=.10; } float k=uFall*1.5-h11(f+9.)*.75; float y=ld+max(0.,1.-k)*3.4; if(k<.0) continue; float sq_=k>1.?1.+.8*exp(-(k-1.)*14.):.8; hit(d,ell(q-vec3(u.x,y,u.y),vec3(.075*sq_,.075/sq_,.075*sq_))*.8,17.); }
  } }
  // the bottle, and what is in it
  if(uBot.w>.05){ vec3 q=p-uBot.xyz; float b=length(q)-1.7; if(b<.3||gExact){ q.xy=rot(uPour.x)*q.xy; float x=smin(cyl(q-vec3(0,-.35,0),.36,.68,.10),cap2(q,vec3(0,.25,0),vec3(0,1.0,0),.17,.105),.18); x=min(x,cyl(q-vec3(0,1.08,0),.145,.05,.02)); hit(d,x*.85,18.); if(gWant&&gId==18.) gQ=q; } else d=min(d,b); }
  if(uPour.y>.01){ vec3 a=vec3(uPour.z,uPour.w,1.10-.2*sat(-(p.y-uPour.w)*.4)),q=p-a; float k=sat(-q.y/(uPour.w-1.0)); float L=uPour.y; vec2 c=vec2(-.62*sqrt(k)+.02*sin(p.y*9.+uT*30.),0.); float x=length(q.xz-c)-(.085-.03*k); x=max(x,max(q.y,-(q.y+L*(uPour.w-1.0)))); hit(d,x*.6,19.); }
  { vec3 q9=gQ; float t9=gTag,w=words(p); if(w>=d){ gQ=q9; gTag=t9; } hit(d,w,90.); } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.30,.48,.42),vec3(.95,1.05,1.0),sat(d.y*.6+.5)); c=mix(c,vec3(.03,.06,.16)+vec3(.08,.13,.30)*sat(d.y),uNight); float s=smoothstep(.80,.88,dot(d,normalize(vec3(-.45,.66,.60))))+.35*smoothstep(.92,.96,dot(d,normalize(vec3(.75,.35,.56)))); float m=smoothstep(.90,.93,dot(d,normalize(vec3(.55,.55,.62)))); return c+(1.-smoothstep(.12,.3,gRough))*mix(vec3(4.4)*s,vec3(1.6,2.3,4.0)*m,uNight); }
vec3 back(vec3 d){ return mix(vec3(.4,.7,.6),vec3(.01,.03,.06),uNight); }
void eye(vec3 q0,vec2 look,vec3 ic,float pu,out Mat m){ vec3 q=normalize(q0),g=normalize(vec3(look,1.4)); float a=acos(clamp(dot(q,g),-1.,1.)); m=Mat(vec3(.95,.95,.93),.55,.02,.2,vec3(0),vec3(.4,.35,.35)); m.alb=mix(m.alb,ic*(1.-.6*smoothstep(.52,.62,a)),smoothstep(.62,.59,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(pu+.03,pu,a)); m.glow=m.alb*.10*(1.+uNight); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){
  m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id>89.){ float face=smoothstep(.24,.29,gQ.z); m.alb=mix(mix(vec3(.80,.01,.14),vec3(.92,.01,.20),uNight),vec3(1.,.97,.95),face); m.gloss=mix(.15,1.,face); m.rough=.08; m.glow=mix(vec3(.16,.0,.03),mix(vec3(.62,.58,.55),vec3(1.0,.62,.80),uNight),face)*(1.+.5*exp(-uRowB[int(gTag)].w*7.)); return; }
  if(id<1.5||id>5.5&&id<6.5){ m.alb=vec3(.86,.87,.88); m.gloss=2.; m.rough=.05; m.sss=.35; m.inner=vec3(.35,.38,.40); if(inner(p)<.08&&id<1.5) m.alb*=mix(1.,.78,sat(1.6-p.y)); return; }
  if(id<2.5){ vec2 u=gQ.xy; float r=length(u*vec2(1.,.85)),a=atan(u.y,u.x); float sp=.5+.5*sin(a*3.+r*17.-uT*13.+1.2*vn(vec3(u*5.,uT*2.))); float fo=smoothstep(.62,.95,sp)*uSwirl*smoothstep(.04,.2,r)+uFoam*smoothstep(.25,.7,vn(vec3(u*9.,uT))); vec3 w=mix(vec3(.02,.42,.62),vec3(.10,.78,.88),sat(.4+r)); w=mix(w,vec3(1.,.62,.08),uTint); m.alb=mix(w,vec3(.93,.99,1.),sat(fo)); m.alb=mix(m.alb,vec3(.0,.06,.12),uSwirl*smoothstep(.17,.03,r)); m.gloss=1.8; m.rough=.04; m.sss=.5; m.inner=w; m.glow=m.alb*.12; return; }
  if(id<4.5){ m.alb=vec3(.98,.10,.32); if(id>3.5&&gQ.y<.02) m.alb=vec3(.70,.02,.13); m.gloss=1.5; m.rough=.07; m.sss=.5; m.inner=vec3(.95,.10,.32); if(id>3.5&&gQ.y<.02) m.gloss=.25; return; }
  if(id<5.5){ eye(gQ,uLook.xy,vec3(.20,.50,.95),.36,m); return; }
  if(id<7.5){ m.alb=vec3(.42,.46,.50); m.gloss=4.; m.rough=.04; return; }
  if(id<8.5){ m.alb=vec3(.97,.95,.92); m.gloss=.15; m.rough=.7; m.sss=.5; m.inner=vec3(.6,.55,.5); return; }
  if(id<9.5){ float y=(p.y-1.72)/1.28; float f=fract(y),k=floor(y+.5); float big=smoothstep(.030,.018,abs(y-k)*1.28); float small=smoothstep(.016,.008,abs(fract(y*12.+.5)-.5)/12.*1.28)*step(p.x,-1.72); float x=p.x+1.62; float dg=1e3; int c=int(k); if(c>=1&&c<=5) dg=digit(vec2(x-.02,(y-k)*1.28+.27)/1.05,c); float ink=max(max(big,small),smoothstep(.038,.026,dg)); m.alb=mix(vec3(1.,.74,.04),vec3(.02,.02,.03),ink); if(k>4.5&&big>.5) m.alb=vec3(.9,.04,.06); m.gloss=1.; m.rough=.12; return; }
  if(id<10.5){ m.alb=vec3(.98,.98,.97); m.gloss=1.5; m.rough=.08; return; }
  if(id<11.5){ m.alb=vec3(1.,.62,.02); m.gloss=1.5; m.rough=.06; m.sss=.5; m.inner=vec3(1.,.45,.02); return; }
  if(id<12.5||id>14.5&&id<15.5){ m.alb=vec3(.03,.16,.92); m.gloss=1.5; m.rough=.07; m.sss=.5; m.inner=vec3(.03,.18,.95); return; }
  if(id<13.5){ m.alb=mix(vec3(.96,.97,1.),vec3(.98,.12,.32),step(abs(gQ.y),.15)); m.gloss=.4; m.rough=.4; return; }
  if(id<14.5){ eye(gQ,vec2(-.10,uBrush.x>.5?.75:.1),vec3(.10,.07,.05),.45,m); return; }
  if(id<16.5){ m.alb=vec3(.01,.02,.12); return; }
  if(id<17.5){ m.alb=vec3(.72,.98,.06); m.gloss=2.2; m.rough=.04; m.sss=1.; m.inner=vec3(.6,.95,.02); m.glow=vec3(.22,.34,.0); return; }
  if(id<18.5){ m.alb=vec3(.34,.12,.015); m.gloss=2.4; m.rough=.04; m.sss=.7; m.inner=vec3(.75,.28,.03); m.glow=vec3(.10,.035,.0); if(gQ.y>1.0) m.alb=vec3(.85,.65,.2); if(abs(gQ.y+.36)<.28&&length(gQ.xz)>.30){ float st=smoothstep(.02,.0,abs(abs(gQ.y+.36)-.20)-.02); m.alb=mix(vec3(.96,.93,.82),vec3(.85,.06,.10),st); m.gloss=.4; m.rough=.4; m.glow=vec3(0); } return; }
  if(id<19.5){ m.alb=vec3(1.,.62,.05); m.gloss=2.; m.rough=.04; m.sss=1.; m.inner=vec3(1.,.5,.03); m.glow=vec3(.45,.22,.01); return; }
  if(id<40.5){ vec2 u=p.xz/.62; vec2 i=floor(u),f=fract(u)-.5; float g=smoothstep(.485,.465,max(abs(f.x),abs(f.y))); m.alb=mod(i.x+i.y,2.)<1.?vec3(.92,.93,.90):vec3(.03,.13,.13); m.alb=mix(vec3(.35,.4,.38),m.alb,g); m.gloss=1.3; m.rough=.08; return; }
  // the tiles: each a little pillow, in a running bond
  { vec2 u=p.xy/vec2(.86,.43); u.x+=.5*mod(floor(u.y),2.); vec2 i=floor(u),f=fract(u)-.5; vec2 e=smoothstep(vec2(.40,.33),vec2(.5),abs(f))*sign(f); float g=max(smoothstep(.480,.492,abs(f.x)),smoothstep(.462,.482,abs(f.y))); n=normalize(n+vec3(e*.50+(vec2(h21(i),h21(i+7.))-.5)*.05,0)); m.alb=mix(vec3(.05,.47,.34),vec3(.10,.60,.44),h21(i+3.)); m.alb=mix(m.alb,vec3(.62,.78,.70),g); m.gloss=mix(1.5,.1,g); m.rough=mix(.06,.6,g);
    // at night the window lies on the wall
    vec2 w=(p.xy-vec2(.55,5.55)); w.x+=w.y*.28; vec2 a=abs(w)-vec2(1.0,1.45); float win=smoothstep(.05,-.05,max(a.x,a.y))*smoothstep(.04,.09,abs(w.x))*smoothstep(.04,.09,abs(w.y-.1)); m.glow=m.alb*vec3(.30,.55,1.05)*win*uNight*.75; } }
float dens(vec3 p,out float hh){ float h=p.y-1.55; hh=h; float R=.50+.125*h; vec2 c=vec2(.22*sin(h*.9-uT*1.7),.72-.13*h); float r=length(p.xz-c)/R; if(r>1.35||h<-.2||p.y>uCloud.x+.5) return 0.; float nn=.62*vn(vec3(p.x*1.7,p.y*1.5-uT*3.1,p.z*1.7))+.38*vn(vec3(p.x*4.3,p.y*3.8-uT*6.,p.z*4.3+4.)); float e=smoothstep(1.35,.30,r+(nn-.5)*1.1); float top=smoothstep(uCloud.x+.45,uCloud.x-.75,p.y+(nn-.5)*1.6); return e*top*smoothstep(-.2,.3,h)*smoothstep(uCloud.z-.6,uCloud.z+1.2,p.y+(nn-.5))*smoothstep(.25,.60,nn+.12); }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){
  if(uCloud.y<.005) return c; vec2 q=o.xz-vec2(0,.35); float a=dot(rd.xz,rd.xz),b=dot(q,rd.xz),cc=dot(q,q)-2.7,D=b*b-a*cc; if(D<=0.) return c; D=sqrt(D); float t0=max((-b-D)/a,.05),t1=min((-b+D)/a,t); if(t1<=t0) return c;
  float T=1.; vec3 s=vec3(0); float dt=(t1-t0)/34.; float j=h21(gl_FragCoord.xy+fract(uT)*61.); for(int i=0;i<34;i++){ vec3 p=o+rd*(t0+dt*(float(i)+j)); float h; float d=dens(p,h); if(d>.01){ float h2,l=sat((d-dens(p+vec3(-.15,.23,.22),h2))*1.5+.50); vec3 col=mix(vec3(.06,.20,.01),vec3(.80,.98,.10),l*l*(3.-2.*l)); vec3 g=p*6.-vec3(0,uT*11.,0); vec3 gi=floor(g); float sp=smoothstep(.20,.05,length(fract(g)-.5-(vec3(h31(gi),h31(gi+3.),h31(gi+7.))-.5)*.5))*step(.80,h31(gi+11.)); col+=sp*vec3(1.6,1.8,.7); float al=1.-exp(-d*dt*3.4*uCloud.y); s+=T*al*col; T*=1.-al; if(T<.03) break; } }
  return c*T+s; }
'''
FT, RIM = 1.28, 1.72


class World:
    FONT, WIDE, BIG, LEAD, DROPS, CREDIT, GLSL = 'Montserrat-ExtraBold.ttf', 1.92, .42, 1.10, True, 176, GLSL

    def __init__(self, R):
        self.R = R; W = R.word; s = R.sung; D = self.D = R.D; e = R.dur
        self.cloud, self.cant, self.see, self.it, self.climb, self.five, self.eight, self.secs, self.then, self.lands, self.on_, self.things, self.so, self.asked, self.toilet, self.said = W(0, 'cloud'), W(1, "can't"), W(1, 'see'), W(2, 'It'), W(2, 'climb'), W(2, 'five'), W(2, 'eight'), W(2, 'seconds'), W(3, 'Then'), W(3, 'lands'), W(3, 'on'), W(3, 'things'), W(4, 'So'), W(4, 'asked'), W(4, 'toilet'), W(5, 'It')
        self.care, self.give, self.fk, self.dont3, self.care3, self.just, self.every, self.sit, self.trying, self.get, self.another, self.beer = s('care'), s('give'), s('fuck'), s("don't", 2), s('care', 1), s('just'), s('every'), s('sitting'), s('trying'), s('get'), s('another'), s('beer')
        self.says = [t for hf in R.rows for r in hf['rows'] for _w, t in r]
        self.sfx = [('room', 0, D), ('trickle', 0., self.cant + .3), ('gulp', .55, .9), ('whoosh', self.cloud, .8), ('whoosh', self.climb, .6), ('drip', self.lands + .10, 1.), ('drip', self.lands + .30, .8), ('drip', self.on_ + .1, .9), ('drip', self.things + .1, 1.), ('squelch', self.things + .05, .5), ('whoosh', self.so + .1, .8), ('click', self.toilet + .1, .7), ('click', self.every, 1.2), ('click', self.trying + .06, 1.3), ('click', self.another, .6), ('trickle', self.another + .08, e), ('gulp', self.another + .3, .7), ('click', e - .34, .8)]

    def at(self, t):
        R = self.R; D, e = self.D, R.dur; since, to, n = R.beat(t); on = t > D; beat = np.exp(-since * 7) if on else 0; end = ease(t, e - .40, e - .04)
        night = ease(t, self.every - .03, self.every + .12) * (1 - ease(t, e - .38, e - .10))
        # the mouth
        th = 1.47
        if self.so < t: th = 1.47 - (1.47 - .16) * ease(t, self.asked, self.toilet)
        if self.said - .05 < t < D - .02: th = .16 + .10 * hop(np.clip((t - self.said) / .5, 0, 1))
        if on or t > D - .04:
            o = 0.
            for a in self.says:
                x = t - a + .05
                if 0 < x < .5: o = max(o, min(1, x / .06) * np.exp(-max(0, x - .06) * 4.))
            th = .46 + .52 * o
        clamp = ease(t, self.trying - .04, self.trying + .06); give = ease(t, self.get, self.another + .02)
        shake = clamp * (1 - give) if t > self.trying else 0.
        if clamp > 0: th = th * (1 - clamp) + clamp * (.02 + 1.30 * give + .05 * abs(np.sin(t * 24)) * (1 - give) * ease(t, self.trying + .25, self.get))
        th = th * (1 - end) + 1.47 * end
        # the eyes: bored from the first frame
        gx, gy, up, lo = 0., .10, .30, -.95
        if t < self.so: gx, gy, up = .06 * np.sin(t * 1.1), .55, .34
        k = ease(t, self.toilet - .1, self.toilet + .1); gy = gy * (1 - k) + .02 * k; up = up * (1 - k) + .22 * k
        if on:
            up = .20 + .10 * beat; roll = ease(t, self.give - .25, self.fk + .2); gx = 0.
            if self.give - .25 < t < self.dont3: gx, gy = .75 * np.sin(roll * 2 * np.pi), .05 + .85 * np.sin(roll * np.pi); up = .20 + .55 * np.sin(roll * np.pi)
            if self.dont3 <= t < self.every: gx, gy = -.8 * ease(t, self.dont3, self.dont3 + .15), .05; up = .12
            if self.every <= t: gx, gy, up = -.8 * (1 - ease(t, self.every, self.every + .3)), .05 - .25 * ease(t, self.sit, self.sit + .3), .25
            if self.trying - .25 <= t: k = ease(t, self.trying - .25, self.trying - .08); gx, gy, up = .95 * k, .30 * k, .25 + .45 * k * (1 - .75 * clamp * (1 - give))
            gx, gy, up = [a * (1 - end) + b * end for a, b in zip((gx, gy, up), (0, .55, .34))]
        if abs(t - 1.7) < .06 or (on and abs(t - self.sit - .3) < .05): up = -.35
        swirl = (1 - ease(t, self.see, self.climb)) if t < self.so else ease(t, e - .55, e - .15); lever = 1.0 * (1 - ease(t, .5, .8)) if t < 2 else ease(t, e - .42, e - .28)
        # the cloud: seen, not seen, dyed again and up to just under five feet
        top = float(keys(t, [(self.cloud - .10, 1.3), (self.cloud + .55, 4.3), (self.cant, 4.6), (self.it, 4.7), (self.five, 7.0), (self.secs + .35, RIM + 4.86 * FT), (self.things, RIM + 4.86 * FT)])); vis = ease(t, self.cloud - .10, self.cloud) * (1 - .90 * ease(t, self.cant - .02, self.cant + .22) * (1 - ease(t, self.it, self.it + .30))) * (1 - ease(t, self.lands + .2, self.things + .4)); foot = float(keys(t, [(self.it, 0.), (self.secs, 3.2), (self.lands, 5.0)]))
        fall = max(0., (t - self.then - .10) / 1.0)
        cringe = ease(t, self.lands + .10, self.lands + .22); bl = .75 * ease(t, self.five, self.eight) + .35 * (1 - ease(t, self.five, self.eight)); bup = bl * (1 - cringe) + .10 * cringe; blo = -.9 * (1 - cringe) - .18 * cringe; bst = 1 + .06 * ease(t, self.five, self.eight) - .13 * cringe + .03 * cringe * np.sin(t * 40) * np.exp(-max(0, t - self.lands - .1) * 3); btl = .10 * cringe * np.sin(t * 31) * np.exp(-max(0, t - self.lands - .1) * 2.5)
        # the bottle
        bk = ease(t, self.trying - .42, self.trying + .02); bx = 3.6 - 1.95 * bk; by = 4.35 + .10 * np.sin(t * 5); tilt = .25 - .15 * bk; nud = clamp * (1 - give); bx -= .14 * nud * abs(np.sin((t - self.trying) * 11)); pour = ease(t, self.another - .16, self.another + .10); tilt = -tilt - 1.75 * pour
        by -= .10 * pour; bx += .20 * pour; away = ease(t, e - .42, e - .12); bx += 4.2 * away; stream = ease(t, self.another + .06, self.another + .22) * (1 - ease(t, e - .46, e - .36)); ca, sa = np.cos(tilt), np.sin(tilt); nx, ny = bx + 1.12 * sa, by + 1.12 * ca
        tint = .8 * ease(t, self.another + .2, self.another + .45) * (1 - ease(t, e - .3, e - .03))
        cam = keys(t, [(0, (0, 8.0, 6.3)), (self.cloud - .1, (.05, 7.7, 6.0)), (self.cant - .05, (.7, 4.8, 10.4)), (self.it, (.8, 4.4, 10.3)), (self.climb + .1, (.9, 5.0, 9.6)), (self.five + .1, (.8, 7.4, 8.9)), (self.secs + .1, (.9, 8.9, 7.9)), (self.lands, (.9, 9.2, 6.9)), (self.things + .2, (.8, 9.2, 6.2)), (self.asked, (.6, 6.0, 9.6)), (self.toilet + .1, (.2, 3.9, 9.4)), (D - .05, (0, 3.7, 8.8)), (D + .10, (0, 3.8, 10.8)), (self.dont3, (-.6, 3.7, 10.7)), (self.every, (-.3, 3.7, 10.7)), (self.sit + .3, (.3, 3.9, 11.3)), (self.trying, (.4, 3.9, 11.2)), (self.beer, (.5, 4.3, 10.9)), (e - .45, (.4, 4.6, 10.7)), (e - .03, (0, 8.0, 6.3))])
        tgt = keys(t, [(0, (0, 2.45, .10)), (self.cloud - .1, (0, 2.45, .10)), (self.cant - .05, (0, 3.5, 0)), (self.it, (0, 3.7, 0)), (self.climb + .1, (-.1, 4.4, 0)), (self.five + .1, (-.12, 6.8, -.2)), (self.secs + .1, (-.05, 8.1, -.5)), (self.lands, (.22, 8.55, -.6)), (self.things + .2, (.38, 8.6, -.6)), (self.asked, (.1, 4.8, -.2)), (self.toilet + .1, (0, 3.35, 0)), (D - .05, (0, 3.35, 0)), (D + .10, (0, 3.72, 0)), (self.every, (0, 3.72, 0)), (self.sit + .3, (0, 3.85, 0)), (self.trying, (.1, 3.8, 0)), (e - .45, (.12, 3.7, 0)), (e - .03, (0, 2.45, .10))])
        cam = cam + np.array([0, 0, -.16 * beat * (1 - end)]); f = tgt - cam; f = f / np.linalg.norm(f)
        dp = 5.0; hz = np.array([f[0], 0, f[2]]); hz /= np.linalg.norm(hz); pan = cam + hz * dp; pan[1] = cam[1] + dp * np.tan(np.arcsin(f[1]) + np.arctan(.29 / 2.5)); yaw = np.arctan2(-f[0], -f[2])
        key = np.array([-.44, .62, .65]) * (1 - night) + np.array([.55, .55, .62]) * night
        u = dict(uCam=cam, uTgt=tgt, uFov=2.5, uRoll=0., uLook=(gx, gy, up, lo), uMouthA=(th, 0, 0, 0), uCloud=(top, vis, foot, 0), uBot=(bx, by, 1.10, 1. if self.trying - .45 < t < e - .1 else 0), uBrush=(bup, blo, bst, btl), uPour=(tilt, stream, nx, ny), uNight=night, uSwirl=swirl, uLever=lever, uFall=fall if self.then < t < self.toilet else 0., uTint=tint, uShake=shake, uFoam=.6 * ease(t, self.another + .2, self.another + .45) * (1 - end),
                 uPanel=pan, uPanelYaw=yaw, uDeep=.32, uFromTop=2.4, uWater=-99., uChop=0., uSea=(0, 0, 0), uKey=key / np.linalg.norm(key), uKeyC=np.array([.92, .85, .75]) * (1 - night) + np.array([.22, .36, .72]) * night, uFillC=np.array([.15, .19, .20]) * (1 - night) + np.array([.045, .075, .17]) * night, uRimC=np.array([.18, .30, .26]) * (1 - night) + np.array([.05, .12, .30]) * night,
                 uLampC=(1., .55, .75), uLamp=(pan[0], pan[1] + .4, pan[2] - .4, 1.0 * night), uFar=40., uFogK=.004)
        d = float(np.linalg.norm(cam - tgt)); shelf = ease(t, self.secs, self.lands) * (1 - ease(t, self.so, self.asked)) if t < D else 0
        return u, dict(dof=.8, focus=d, near=2.5 + 5 * (1 if on else 0), far=2.4 - 1.4 * shelf, gain=.82 + .10 * night - .13 * (1 - night) * ease(t, self.said, D) * (1 - end), sat=1.12)
