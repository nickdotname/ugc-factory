#!/usr/bin/env python3
"""Stills for "pov: you're the ___" (@dining.hall.philosopher, 2026-12-28, an idea with pictures, no film yet): the world as the chair, or the alarm, sees it.
    python studio/inphone/pov.py OUTDIR"""
import os, sys
import numpy as np, cv2
os.environ.setdefault('CQ_FACT_SIZE', '1080x1920'); os.environ.setdefault('CQ_FACT_SUB', '4')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))

GLSL = r'''
#define STEPS 170
#define STRIDE .80
uniform float uMode;
float cyl(vec3 p,float r,float hh,float e){ vec2 d=vec2(length(p.xz)-r+e,abs(p.y)-hh+e); return length(max(d,0.))+min(max(d.x,d.y),0.)-e; }
float lids(vec3 q,float r,float up,float lo){ float s=abs(length(q)-r-.040)-.036; float a=dot(q,vec3(0,cos(up),-sin(up))),b=dot(q,vec3(0,-cos(lo),sin(lo))); return smax(s,min(-a,-b),.04); }
// a head on its own: eyes up front, a nose, a mouth. ids k+1 skin, +2 eyes, +3 hair, +4 mouth
void head(vec3 q,float up,float lo,float open,float k,inout float d){ float b=smin(ell(q,vec3(.78,.88,.74)),ell(q-vec3(0,-.35,.08),vec3(.72,.55,.66)),.25); b=smin(b,length(vec3(abs(q.x)-.80,q.y+.05,q.z))-.17,.08); b=smin(b,ell(q-vec3(0,-.12,.74),vec3(.13,.12,.16)),.08);
  vec3 mo=q-vec3(0,-.50,.66); b=smax(b,-ell(mo,vec3(.20,.035+open,.24)),.03); hit(d,b,k+1.); if(gWant&&gId==k+1.&&ell(mo,vec3(.215,.05+open,.255))<0.) gId=k+4.;
  vec3 e=vec3(abs(q.x)-.30,q.y-.18,q.z-.58); hit(d,length(e)-.235,k+2.); if(gWant&&gId==k+2.) gQ=vec3(q.x-(q.x<0.?-1.:1.)*.30,e.yz); hit(d,lids(e,.235,up,lo)*.9,k+1.);
  float h=smax(ell(q-vec3(0,.16,-.10),vec3(.90,.92,.84)),-(q.y-.42+.30*q.z*q.z*0.+.12*sin(q.x*9.)),.08); h+=.05*sin(q.x*13.+3.*q.y)*sin(q.z*11.); h=min(h,cap2(q,vec3(.15,.95,.1),vec3(.42,1.35,.05),.12,.02)); h=min(h,cap2(q,vec3(-.2,.95,0.),vec3(-.52,1.22,.1),.12,.02)); hit(d,h*.7,k+3.); }
float cloth(vec3 p,vec3 r,float sd){ vec3 q=p+.10*vec3(sin(p.y*5.+sd),sin(p.x*4.+sd*2.),sin(p.x*5.+p.y*3.+sd)); return (ell(q,r)+.07*sin(q.x*7.+2.*sin(q.y*4.+sd)+sd)+.045*sin(q.y*11.+q.x*5.))*.55; }
float map(vec3 p){ float d=1e3;
  if(uMode<.5){ hit(d,p.y+1.4,40.); hit(d,p.z+4.2,41.);
    // the pile: we are under it
    hit(d,cloth(p-vec3(-1.15,.10,3.1),vec3(.75,.42,.55),1.),1.); hit(d,cloth(p-vec3(.15,-.12,3.2),vec3(.85,.40,.50),4.),2.); hit(d,cloth(p-vec3(1.15,-.22,3.1),vec3(.60,.40,.50),7.),3.);
    { vec3 q=p-vec3(.92,2.72,3.05); float s=smin(cap2(q,vec3(.0,.9,0),vec3(-.04,-.35,0),.20,.19),cap2(q,vec3(-.04,-.38,0),vec3(-.40,-.60,.06),.20,.17),.12); hit(d,s*.9,4.); if(gWant&&gId==4.) gQ=q; }
    // him, and what he is about to do
    head(p-vec3(-.10,2.55,-.55),.02,-.50,.0,10.,d); hit(d,smin(ell(p-vec3(-.10,.75,-.75),vec3(1.02,1.35,.70)),cap2(p,vec3(-.75,1.45,-.65),vec3(.55,1.45,-.65),.32,.32),.35)*.9,15.); hit(d,(length(vec2(length((p-vec3(-.10,1.78,-.60)).xz)-.52,p.y-1.78))-.17)*.9,15.);
    hit(d,smin(cap2(p,vec3(-.98,1.38,-.55),vec3(-1.05,.72,.55),.27,.23),cap2(p,vec3(-1.05,.72,.55),vec3(-.66,1.38,1.55),.23,.19),.1),15.); hit(d,smin(cap2(p,vec3(.78,1.38,-.55),vec3(.98,.74,.55),.27,.23),cap2(p,vec3(.98,.74,.55),vec3(.62,1.38,1.55),.23,.19),.1),15.); hit(d,min(length(p-vec3(-.62,1.44,1.74))-.19,length(p-vec3(.58,1.44,1.74))-.19),11.);
    { vec3 q=p-vec3(-.02,.98,1.72); float c=(box(q+vec3(0,.05*sin(q.x*9.),.06*sin(q.x*7.+q.y*5.)),vec3(.50,.50,.05),.05)); c=smin(c,cap2(vec3(abs(q.x),q.yz),vec3(.42,.34,0.),vec3(.80,-.02,.03),.15,.12),.08)*.6; hit(d,c,5.); if(gWant&&gId==5.) gQ=q; }
    // the hamper: right there, empty; the bed; the window
    { vec3 q=p-vec3(1.42,.10,.30); hit(d,max(cyl(q,.46+.10*q.y,.62,.06),-cyl(q-vec3(0,.25,0),.39+.10*q.y,.62,.05)),6.); if(gWant&&gId==6.) gQ=q; }
    hit(d,box(p-vec3(-2.3,-.55,-3.0),vec3(1.5,.45,1.1),.18),7.); hit(d,box(p-vec3(-2.9,.05,-3.1),vec3(.6,.22,.7),.20),8.);
    { vec3 q=p-vec3(1.55,3.35,-4.15); hit(d,max(box(q,vec3(.98,1.25,.12),.05),-min(box(q-vec3(.0,.60,0),vec3(.84,.50,.4),.03),box(q-vec3(.0,-.60,0),vec3(.84,.50,.4),.03))),9.); hit(d,p.z+4.17+step(.86,abs(q.x))+step(1.12,abs(q.y)),45.); }
  } else { // the nightstand's view of 7:00
    hit(d,p.z+3.6,41.); { vec3 q=p-vec3(-.25,.55,-1.2); q.xy=rot(1.22)*q.xy; head(q,-.12,-.62,.05,10.,d); }
    hit(d,(ell(p-vec3(.35,-.75,-1.5),vec3(2.6,.72,1.3))+.03*sin(p.x*4.+p.z*3.))*.8,8.); { vec3 q=p-vec3(1.75,.55,-1.6); hit(d,(ell(q,vec3(1.35,1.25,1.2))+.05*sin(p.x*6.+p.y*4.)+.03*sin(p.y*13.))*.6,7.); }
    // the finger
    { vec3 a=vec3(.62,1.05,2.55),b=vec3(1.35,2.35,.9),c=vec3(1.75,2.2,-.9); float f=smin(cap2(p,a,b,.30,.33),cap2(p,b,c,.33,.40),.12); hit(d,f*.9,11.); vec3 n=p-(a+vec3(.10,.22,-.02)); n.xy=rot(-.5)*n.xy; hit(d,ell(n,vec3(.17,.10,.20))*.8,12.5); }
    { vec3 q=p-vec3(-1.05,3.05,-3.45); hit(d,max(box(q,vec3(.75,1.0,.12),.05),-box(q,vec3(.63,.88,.4),.03)),9.); hit(d,p.z+3.55+step(.65,abs(q.x))+step(.90,abs(q.y)),45.); }
  } return d; }
vec3 sky(vec3 d){ vec3 c=mix(vec3(.12,.08,.16),vec3(.42,.40,.52),sat(d.y*.6+.5)); float s=smoothstep(.80,.88,dot(d,normalize(vec3(-.45,.66,.60)))); return c+(1.-smoothstep(.12,.3,gRough))*vec3(3.6)*s; }
vec3 back(vec3 d){ return vec3(.10,.06,.16); }
void mat(vec3 p,inout vec3 n,float id,vec3 rd,out Mat m){ m=Mat(vec3(.5),1.,.3,0.,vec3(0),vec3(0));
  if(id<3.5){ m.alb=id<1.5?vec3(.95,.18,.03):id<2.5?vec3(.06,.12,.70):vec3(.95,.62,.03); if(id>1.5&&id<2.5&&fract(p.x*2.6+.3*sin(p.y*5.))<.28) m.alb=vec3(.93,.92,.88); m.gloss=.35; m.rough=.45; m.sss=.5; m.inner=m.alb; return; }
  if(id<4.5){ m.alb=fract(gQ.y*3.2+.1)<.42?vec3(.98,.06,.25):vec3(.95,.93,.88); m.gloss=.3; m.rough=.5; m.sss=.5; m.inner=m.alb; return; }
  if(id<5.5){ m.alb=vec3(.98,.16,.42); m.gloss=.5; m.rough=.35; m.sss=.7; m.inner=m.alb; if(abs(length(gQ.xy-vec2(0,.05))-.16)<.035) m.alb=vec3(1.); return; }
  if(id<6.5){ m.alb=vec3(.80,.86,.92); vec2 u=fract(vec2(atan(gQ.z,gQ.x)*3.2,gQ.y*4.))-.5; if(max(abs(u.x),abs(u.y))<.28) m.alb*=.42; m.gloss=1.2; m.rough=.12; return; }
  if(id<7.5){ m.alb=vec3(.03,.34,.42); m.gloss=.4; m.rough=.5; m.sss=.4; m.inner=m.alb; return; } if(id<8.5){ m.alb=vec3(.93,.90,.95); m.gloss=.3; m.rough=.5; m.sss=.5; m.inner=vec3(.6,.55,.65); return; } if(id<9.5){ m.alb=vec3(.92,.90,.86); return; }
  if(id<11.5){ m.alb=vec3(.42,.80,.08); m.gloss=1.5; m.rough=.08; m.sss=.6; m.inner=vec3(.35,.75,.05); return; }
  if(id>12.2&&id<12.8){ m.alb=vec3(.75,.93,.45); m.gloss=2.; m.rough=.05; return; }
  if(id<12.2){ vec3 q=normalize(gQ),g=normalize(uMode<.5?vec3(.02,-.42,1.4):vec3(.35,-.1,1.4)); float a=acos(clamp(dot(q,g),-1.,1.)); m.alb=mix(vec3(.95,.86,.84),vec3(.25,.12,.55),smoothstep(.60,.57,a)); m.alb=mix(m.alb,vec3(.006),smoothstep(.33,.30,a)); m.gloss=.6; m.rough=.02; m.glow=m.alb*.12; return; }
  if(id<13.5){ m.alb=vec3(.28,.04,.32); m.gloss=1.2; m.rough=.15; return; } if(id<14.5){ m.alb=vec3(.10,.01,.03); return; }
  if(id<15.5){ m.alb=vec3(.42,.20,.88); m.gloss=.5; m.rough=.35; m.sss=.4; m.inner=m.alb; return; }
  if(id<40.5){ float f=fract(p.x/.8); m.alb=mix(vec3(.45,.17,.05),vec3(.62,.27,.09),h11(floor(p.x/.8)))*(f<.03?.5:1.); m.gloss=1.; m.rough=.15; return; }
  if(id<41.5){ m.alb=uMode<.5?vec3(.10,.42,.66):vec3(.42,.20,.62); m.gloss=.3; m.rough=.6; return; }
  { vec2 u=p.xy; m.alb=vec3(0); m.gloss=.6; m.rough=.05; vec3 c=uMode<.5?mix(vec3(.05,.04,.22),vec3(.22,.12,.50),sat(5.-u.y)*.5):mix(vec3(1.5,.62,.30),vec3(.60,.70,1.3),sat(u.y-2.4)); if(uMode<.5){ float mo=length(u-vec2(1.85,3.95)); c+=vec3(1.6,1.45,1.0)*smoothstep(.23,.21,mo); } m.glow=c; } }
vec3 after(vec3 c,vec3 o,vec3 rd,float t){ return c; }
'''


class Pov:
    FONT, WIDE, BIG, LEAD, GLSL = 'Montserrat-ExtraBold.ttf', 1.9, .4, 1.1, GLSL
    def __init__(self, mode): self.mode = mode
    def at(self, t):
        key = np.array([-.45, .62, .64]); key /= np.linalg.norm(key); cam, tgt = ((0, .95, 5.5), (0, 1.62, 0)) if self.mode == 0 else ((0, .55, 5.2), (.15, 1.15, 0))
        return dict(uMode=self.mode, uCam=cam, uTgt=tgt, uFov=1.9, uRoll=0., uPanel=(0, 90, 0), uPanelYaw=0., uDeep=.3, uFromTop=0., uWater=-99., uChop=0., uSea=(0, 0, 0), uKey=key, uKeyC=(1.0, .88, .76) if self.mode == 0 else (1.15, .80, .58), uFillC=(.17, .15, .20), uRimC=(.20, .14, .30), uLampC=(0, 0, 0), uLamp=(0, 0, 0, 0), uFar=30., uFogK=.004), dict(dof=1.3, focus=5.6 if self.mode == 0 else 6.2, near=1.6, far=1.6, gain=.95, sat=1.2)


def main(out):
    import inphone_video as V, factlyric_video as F
    R = V.Film(os.path.join(HERE, '..', 'songs', 'subway-maintenance')); big = os.path.join(F.FONTS, 'Montserrat-ExtraBold.ttf')
    for mode, name, top, low in ((0, 'chair', "pov: you're the chair", ['he does this every night.', 'the hamper is RIGHT there.']), (1, 'alarm', "pov: you're the 7:00 alarm", ['there are eleven of us.', 'he fears none of us.'])):
        scr = F.Screen(Pov(mode), R); img = scr.draw(.2); w = V.T.Words([], 0); w.put(img, w.plate(top, 78, big, 960), 540, 300, 1, shade=.6)
        for i, x in enumerate(low): w.put(img, w.plate(x, 60, big, 900), 540, 1440 + 78 * i, 1, shade=.65)
        cv2.imwrite(os.path.join(out, 'pov_%s.jpg' % name), np.clip(img, 0, 255).astype('u1'), [1, 95])


if __name__ == '__main__': main(sys.argv[1])
