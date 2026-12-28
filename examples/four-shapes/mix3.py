"""Sound for video 2, scenes 2 to 10. python3 mix3.py 2 3 ... writes out/v3_N.wav (scene plus 6 s of ring-out) and its parts. Voice, small sounds on what's on screen, and one Close Quarters song (or two) per scene, none used twice"""
import numpy as np,soundfile as sf,math,os,sys,importlib,pyloudnorm as pyln
from synth import *
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from tl3 import S3
FXG={5:1.15,10:1.1}; M=pyln.Meter(SR); I='mus/x/inst/'; TAIL=6.
B={'myth-of-sisyphus':(1.436,136.77),'prologue':(1.641,110.),'subway-maintenance':(.116,90.),'notta-problem':(1.195,104.72),'talk':(1.351,122.),'hair-of-the-dog':(1.621,142.),'full-ride':(.429,156.99),'evil-close-quarters':(1.344,162.),'suspended':(.048,156.),'silver-and-gold':(3.358,110.54),'epilogue-dismissal':(.36,136.),'recess-rewind':(.421,179.76),'wont-be-the-same-again':(.2086,140.)}
def bar(s,k): o,t=B[s]; return o+k*240/t
def bl(s,k): return k*240/B[s][1]
# scene: [(song, start in the song, from, to, trim dB, fade in, fade out, low-pass)]
def cues(n,s,X):
    W=s.w; D=s.dur
    if n==2: a=X('tea')-.1; return [('prologue',bar('prologue',8),.0,a+.3,-.5,1.2,.5,None),('prologue',bar('prologue',112),a,D,0,.12,.6,None)]
    if n==3: b1=bl('talk',8); b2=b1+bl('talk',8); return [('talk',bar('talk',0),.0,b1+.02,0,.3,.02,None),('talk',bar('talk',40),b1,b2+.02,0,.01,.02,None),('talk',bar('talk',72),b2,b2+bl('talk',16)+.02,0,.01,.02,None),('talk',bar('talk',88),b2+bl('talk',16),D,-1,.01,.8,None)]
    if n==4: b1=bl('notta-problem',8); return [('notta-problem',bar('notta-problem',0),.0,b1+.02,0,.5,.02,None),('notta-problem',bar('notta-problem',72),b1,W('Now try to')+.0,0,.01,.6,None),('suspended',bar('suspended',74),X('bigletters')-.05,D,-.5,.25,.5,None)]
    if n==5: return [('recess-rewind',bar('recess-rewind',0),.0,W('What would you')-.1,0,.3,.5,None),('epilogue-dismissal',bar('epilogue-dismissal',24),X('three')-.0,D,0,.02,1.0,None)]
    if n==6: return [('hair-of-the-dog',bar('hair-of-the-dog',40),.0,X('neighbors')+.2,0,.1,.5,None),('subway-maintenance',bar('subway-maintenance',4)-(W('dark',1)-.15-X('neighbors')) if False else bar('subway-maintenance',0),X('neighbors'),X('settle')+.4,1,.4,.5,None),('subway-maintenance',bar('subway-maintenance',48),W('NOBODY')-.10,W('NOBODY')-.10+bl('subway-maintenance',4)+.02,0,.02,.02,None),('subway-maintenance',bar('subway-maintenance',52),W('NOBODY')-.10+bl('subway-maintenance',4),D,0,.01,.5,None)]
    if n==7: return [('wont-be-the-same-again',bar('wont-be-the-same-again',16)-X('opposite'),.0,D,0,.4,.5,None)]
    if n==8: b1=bl('evil-close-quarters',8); return [('evil-close-quarters',bar('evil-close-quarters',0),.0,b1+.02,0,.3,.02,None),('evil-close-quarters',bar('evil-close-quarters',160),b1,X('gallery')+.2,1.,.02,.5,None),('full-ride',bar('full-ride',64),X('gallery')-.02,D,-.5,.02,.5,None)]
    if n==9: return [('silver-and-gold',bar('silver-and-gold',40),.0,X('rebus')+.2,0,.1,.5,None),('myth-of-sisyphus',bar('myth-of-sisyphus',4),X('rebus')-.02,D,0,.1,.7,None)]
    if n==10: return [('passage-waiting',96.,X('allday')-.4,W('So for')+.6,-3.5,2.0,2.5,1800)]
# ---- small sounds
def nz(L,a,b,k=0): return bp(np.random.default_rng(k).normal(size=int(L*SR)),a,b,1)
E3=[164.81,207.65,246.94,311.13,329.63,415.3,493.88,622.25,659.26,830.6,987.77]
wh=lambda k=0,up=True,g=.15,L=.45: whoosh(L,300 if up else 1700,1700 if up else 300,g,k)
swish=lambda k=0: whoosh(.35,1500,300,.15,k)
paper=lambda s=0: fade(nz(.22,1500,9000,s)*np.exp(-T(.22)*14),.004,.02)
step=lambda s=0: fade(lp(nz(.12,80,900,s),700)*np.exp(-T(.12)*40),.002,.02)
scr=lambda L,k: fade(nz(L,2200,6500,k)*(.4+.6*np.abs(np.sin(2*np.pi*3.1*T(L)+k))),.03,.05)
chalk=lambda L,k: fade(nz(L,1800,7500,k)*(np.abs(np.sin(2*np.pi*2.6*T(L)+k))**.6),.02,.04)
creak=lambda f=420: fade(np.sin(2*np.pi*np.cumsum(f+.25*f*np.sin(2*np.pi*2.4*T(.32)))/SR)*np.sin(np.pi*T(.32)/.32)**2,.02,.05)
stamp=lambda k=0: thud(120+10*(k%3),30,1.,k)+.25*np.pad(paper(k),(0,max(0,int(.22*SR)-len(paper(k)))))[:int(.22*SR)]
chord=lambda f,h=BIG,w=.4,d=.7,dec=3.: rv(sum(ding(x,1.,dec) for x in f),h,w,d)
def chirps(L,k=0,n=2.2):
    q=np.random.default_rng(k); o=np.zeros(int((L+.3)*SR)); t=.1
    while t<L: f=q.uniform(2700,3900); x=blip(f,f*q.uniform(1.1,1.35),.07); [o.__setitem__(slice(int((t+.1*j)*SR),int((t+.1*j)*SR)+len(x)),o[int((t+.1*j)*SR):int((t+.1*j)*SR)+len(x)]+x) for j in range(q.integers(1,4)) if int((t+.1*j)*SR)+len(x)<len(o)]; t+=q.uniform(.5,1.5)*2.2/n
    return o
def bark(p=1.,k=0):
    d=T(.17); f=np.interp(d,[0,.03,.09,.17],[330,560,420,250])*p; ph=2*np.pi*np.cumsum(f)/SR; y=sum(np.sin(h*ph)/h**.7*np.exp(-((h*f-900*p**.5)/900)**2) for h in range(1,9))+bp(np.random.default_rng(k).normal(size=len(d)),500,2600,1)*.7; return pk(np.tanh(y*np.interp(d,[0,.012,.09,.17],[0,1,.6,0])*1.4))
wood=lambda k=0,f=520: fade((np.sin(2*np.pi*f*T(.09))+.5*np.sin(2*np.pi*f*2.4*T(.09)))*np.exp(-T(.09)*70)+lp(nz(.09,200,2500,k),2500)*np.exp(-T(.09)*60)*.8,.001,.02)
def drone(L,f0=82.41,rich=.5):
    t=T(L); o=np.zeros((len(t),2)); 
    for f,g in((f0/2,1.),(f0,.8),(f0*1.5,.35),(f0*2,.30*rich*2),(f0*3,.12*rich*2)):
        for c in(0,1): ph=2*np.pi*np.cumsum(f*(1+.0012*(1 if c else -1)+.0015*np.sin(2*np.pi*.23*t+f)))/SR; o[:,c]+=(np.sin(ph)+.25*np.sin(2*ph+.3))*g
    return o/np.abs(o).max()
def fan(L):
    N=int(L*SR); r=np.random.default_rng(9); t=np.arange(N)/SR; y=np.stack([bp(r.normal(size=N),90,700,1)+.35*bp(r.normal(size=N),700,2600,1) for _ in(0,1)],1); mo=1+.32*np.sin(2*np.pi*1.66*t)+.10*np.sin(2*np.pi*3.32*t+1); hum=.35*np.sin(2*np.pi*58.3*t)+.16*np.sin(2*np.pi*116.6*t+.4)+.05*np.sin(2*np.pi*233*t); return y/np.sqrt((y**2).mean())*mo[:,None]+st(hum)*1.1
def ev(n,s,X):
    W=s.w; E=[]; a=lambda t,x,g,p=0.: E.append((t,x,g,p)); q=np.random.default_rng(n); shots=[t for t in X.t]
    note=lambda t,i,g=.05,p=0.: a(t,rv(ding(E3[i],1.,4.),SMALL,.4,.8),g,p)
    pop_=lambda t,k=0,g=.10,p=0.: a(t,blip(300+40*(k%4),640+90*(k%4),.10),g,p)
    if n==2:
        a(.10,paper(1),.10,-.2); a(.9,scr(1.0,3),.03,.1); a(2.0,scr(1.1,4),.03,.1); a(3.4,paper(2),.12,.2)
        a(X('field'),chirps(X('lidglow')-X('field'),3),.035,.4); a(X('field'),fade(nz(9.,250,1100,5),1.,1.),.010); [a(W('waves')+.34*i,whoosh(.26,500,1300,.08,i),.9,(-1)**i*.4) for i in range(7)]
        a(X('lidglow')+.1,chord((246.94,329.63,493.88),dec=2.),.050); [a(X('lidglow')+.6+.35*i,ding(E3[5+q.integers(0,6)]*2,1.,9.),.012,q.uniform(-.7,.7)) for i in range(11)]
        a(X('sign')+.02,wh(3),.7,.2); a(X('sign')+.32,wood(1,420),.20,.1); a(X('unplug')+.05,step(3),.25); a(W('so nothing')-.35,wood(3,300),.35,-.2); a(W('so nothing')-.33,tick(700,1.),.12,-.2); a(W('so nothing')+.1,drone(.8,110)*np.exp(-T(.8)*5)[:,None],.05)
        a(X('tea')+.25,ding(2093,1.,14.),.028,.3); a(X('tea')+1.4,ding(2349,1.,16.),.018,.3); [a(X('survey')+.4+.30*i,wood(i,600+60*(i%4)),.045,q.uniform(-.6,.6)) for i in range(14)]; a(W('percent')-.3,rv(ding(659.26,1.,4.),SMALL,.4,.8),.06)
        [a(X('painter')+.4+.9*i,fade(nz(.6,900,5200,40+i)*np.sin(np.pi*T(.6)/.6)**.7,.05,.1),.022,.3) for i in range(7)]; a(X('define')+.05,wh(4),.7); a(W('something',2)-.05 if s.key.count('something')>2 else W('seeing something'),rv(ding(493.88,1.,4.),SMALL,.4,.8),.05); a(X('anyone')+.0,swish(5),.7); [pop_(X('anyone')+.25+.33*i,i,.06,-.6+.2*i) for i in range(7)]
    if n==3:
        L=X('sorting')-.2; [a(.35+.5*i,tick(1500 if i%2 else 1250),.022,-.6) for i in range(int(L/.5)) if i*.5+.35<L]; a(.2,creak(300),.02,.2); a(X('eidetic')+.05,paper(3),.12,.1); a(W('AWAY')-.05,wh(5),.6,.4); a(X('cactus')+.10,wood(2,360),.22); a(W('visions')-.1,chord((246.94,311.13,493.88),dec=2.5),.035)
        [a(X('tries')+.5+.75*i,scr(.6,50+i),.030,.25) for i in range(6)]; a(W('useless')+.05,creak(240),.05,-.2); a(W('useless')+.55,thud(80,24,.8),.12,-.1)
        [a(X('sorting')+.2+.24*i,paper(10+i),.07,q.uniform(-.7,.7)) for i in range(26)]; [a(W('FOUR groups')-.25+.16*i,wood(i,260+40*i),.20,-.6+.4*i) for i in range(4)]
        for i,w in enumerate(('tunnels','spirals','lattices','cobwebs')): x=W(w)-.12; a(x,creak(200+30*i),.05,-.45+.3*i); a(x+.14,wood(i,220+30*i),.30,-.45+.3*i); a(x+.18,rv(ding((329.63,415.3,493.88,622.25)[i],1.,4.),SMALL,.4,.8),.070,-.45+.3*i)
        a(W('form constants')-.05,chord((329.63,493.88,622.25)),.05); x0=X('wallwalk'); r_=lambda L,k: fade(lp(np.random.default_rng(k).normal(size=int(L*SR)),260,1)*.5+hp(np.random.default_rng(k+1).normal(size=int(L*SR))*(np.random.default_rng(k+2).random(int(L*SR))>.9993),1500)*6,.4,.5); a(x0,r_(s.dur-x0,7),.030,.2); [a(x0+.6+3.1*i,rv(tick(1900+300*(i%3),1.),CAVE,.5,.4),.05,(-1)**i*.6) for i in range(7)]; a(X('trance')+.1,rv(drone(4.4,82.41)*np.sin(np.pi*T(4.4)/4.4)[:,None],CAVE,.3,.8)[:int(6*SR)],.040); [a(X('boredkid')+.6+.62*i,rv(scr(.42,70+i),CAVE,.12,.9),.035,.2) for i in range(12)]; a(W('a maybe')-.1,rv(wood(4,300),CAVE,.3,.9),.12)
    if n==4:
        a(.1,wh(1),.6); [a(t,whoosh(.35,400,1100,.09,i),.9,p) for i,(t,p) in enumerate(((X('follow')+.7,-.6),(X('follow')+2.0,.6),(W('eyes move')-.0,-.6),(W('shapes move')-.1,.6)))]; a(X('cover')+.15,lp(step(2),900),.30); a(W('in the eyes')-.2,lp(step(3),900),.30); a(X('ride')-.05,whoosh(1.0,250,1500,.14,7),.9)
        a(X('ride')+1.2,fade(nz(5.,200,900,8)*(.6+.4*np.sin(2*np.pi*.9*T(5.))),.6,.8),.020); [a(X('ride')+1.0+.34*i,blip(E3[(i*3)%8]*2,E3[(i*3)%8]*2.5,.07),.028,-.6+.08*i) for i in range(15)]; a(W('a sheet')-.1,thud(90,22,1.),.18,.3)
        a(X('tape')+.1,wh(2),.5); a(W('tape')-.05,fade(nz(.85,900,8000,17)*np.linspace(.4,1,int(.85*SR)),.01,.02),.060); a(W('together')+.25,thud(130,30,1.),.16); [a(X('pins')+.55+.58*i,wood(i,700+70*(i%4)),.13,(-.5,.4)[i%2]) for i in range(7)]; a(X('warped')+.3,creak(260),.05); a(W('WARPED')-.1,np.pad(blip(520,180,.35),(0,10)),.12); a(X('eyetest'),drone(1.4,82.41)*np.exp(-T(1.4)*3)[:,None],.05)
        [a(W('edge')+.95+1.12*i,rv(tick(1250 if i%2 else 1500,1.),SMALL,.25,.9),.16) for i in range(4)]
        a(X('bigletters')-.02,wh(4),.5); a(W('until we')-.1,whoosh(1.5,180,900,.15,9),.9); a(W('HUGE')-.02,thud(70,14,1.),.30); a(X('share')+.0,swish(3),.6); a(W('gets a big')-.0,np.pad(blip(200,420,.4),(0,9)),.09,-.3); a(W('squeezed')-.05,np.pad(blip(700,300,.3),(0,9)),.08,.4)
        d=X('known')-X('scanner'); hum=drone(d,116.5,.2)*.4; [a(X('scanner')+.55*i,fade(np.sign(np.sin(2*np.pi*620*T(.10)))*np.hanning(int(.10*SR)),.01,.02)*.5,.016,-.3) for i in range(int(d/.55))]; a(X('scanner'),fade(hum,.3,.4),.022); a(W('growing ring')-.1,whoosh(1.0,300,1400,.12,12),.8,.2); a(W('MOVE')-.2,whoosh(1.0,1400,400,.12,13),.8,.4); a(X('known')+.05,chord((329.63,493.88,622.25)),.045)
    if n==5:
        a(.15,wh(1),.5); a(1.1,thud(95,22,1.),.18,.4); D4=[W('one inch'),W('two inches'),W('four'),W('eight')]; Z=[W('zero')-.0,W('zero')+.8,W('two',2) if s.key.count('two')>2 else W('two',1),W('three')]
        for i,t in enumerate(D4): a(t-.10,scr(.5,20+i),.022,-.3); note(t-.02,3+i,.060,-.35)
        for i in range(4): a(W('every time')+.1+.95*i,whoosh(.5,500,1500,.10,30+i),.7,-.2+.25*i); note(W('every time')+.55+.95*i,3+i,.050,.4)
        for i,w in enumerate(('zero','one','two','three')):
            k=max(j for j in range(9) if (lambda: j<s.key.count(w))()); t=W(w,k) if W(w,k)<23.5 else W(w,2); a(t-.05,tick((1320,1480,1760,1980)[i],1.),.06,.4)
        a(W('LOGARITHM')-.1,chord((329.63,493.88,622.25)),.050); a(X('around')+.3,scr(2.6,9),.022,.3); [a(X('around')+.5+.31*i,tick(1200+80*i,1.),.030,-.5+.07*i) for i in range(9)]; [note(W('spokes')+.18*i,2+i,.035,-.4+.1*i) for i in range(8)]; a(X('slant')+.5,scr(2.6,13),.022,-.1); a(W('BACKWARDS')-.25,whoosh(.9,1500,200,.16,5),1.); a(W('BACKWARDS')+.55,thud(60,12,1.),.18)
        a(W('stripes show')-.1,chord((164.81,246.94,329.63),dec=1.8),.045,.3)
        t0,t1=W('stand up')-.2,W('And if you get')-.3; t=T(t1-t0); f=np.interp(t+t0,[t0,W('Tip them')-.1,W('to spiral'),W('Lay them')-.1,W('a funnel')-.2,t1],[164.81,164.81,207.65,207.65,246.94,246.94]); f=uniform_filter1d(f,int(.25*SR)); ph=2*np.pi*np.cumsum(f)/SR; y=(np.sin(ph)+.35*np.sin(2*ph+.4)+.22*np.sin(3*ph+.2)+.35*np.sin(ph/2)); a(t0,fade(rv(y*(1+.10*np.sin(2*np.pi*3*t)),SMALL,.3,.8)[:len(t)],.5,.8),.017)
        a(W('looking down')-.2,whoosh(1.4,1400,200,.18,6),.9); a(W('Tip them')-.0,whoosh(.9,300,1000,.12,7),.8); a(W('Lay them'),whoosh(.9,300,1000,.12,8),.8); [a(W(w)+.02,thud(90,22,1.),.16) for w in('a tunnel','a funnel')]
        [a(W('TILES')-.25+.05*i,tick(q.choice([1318,1661,1975,2489]),1.),.028,q.uniform(-.2,.8)) for i in range(16)]; [a(W('or a web')-.12+.045*i,tick(q.choice([1174,1480,1760,2217]),1.),.026,q.uniform(-.2,.8)) for i in range(14)]
        [a(X('allfour')+.10+.17*i,rv(ding((329.63,415.3,493.88,622.25)[i],1.,4.),SMALL,.4,.8),.060,-.6+.4*i) for i in range(4)]; a(W('a MAP')-.05,chord((329.63,493.88,622.25,830.6)),.055)
    if n==6:
        [a(X('enters')+.10+.24*i,lp(nz(.10,300,1800,50+i)*np.exp(-T(.10)*35),1500),.10,.7-.09*i) for i in range(16)]; a(W('zebra')-.1,blip(420,760,.12),.07,.3); a(X('watches')+.2,creak(300),.02,-.2); a(W('ball')-.1,wood(1,240),.16); a(W('stripes',1)-.05 if s.key.count('stripes')>1 else W('stripes'),whoosh(.5,400,1700,.13,3),.8)
        a(X('rivals')+.1,wh(4),.5); a(W('FIGHTING')-.05,thud(110,26,1.),.18,-.4); a(W('FIGHTING')+.2,thud(80,22,1.),.18,.4); a(W('says go')+.25,blip(420,840,.16),.13,-.4); a(W('says stop')+.25,blip(420,190,.22),.15,.4); a(W('spread further')-.1,whoosh(1.0,300,900,.13,5),.8)
        x=X('crowdwide'); cr=lambda: sum((np.pad(np.sin(2*np.pi*4300*T(.018))*np.hanning(len(T(.018))),(int(.026*j*SR),int((.09-.026*j)*SR))) for j in range(3)),np.zeros(len(T(.018))+int(.09*SR))); [a(x+.3+.62*i,cr(),.012,.6*(-1)**(i//3)) for i in range(40) if x+.62*i<X('calm')-1]
        [a(t,wood(k,900),.12,p) for k,(t,p) in enumerate(((W('lamp is on')+.4,0),(W('turn theirs')+.0,-.3),(W('turn theirs')+.14,.3),(W('turn theirs OFF')+.10,-.5),(W('turn theirs OFF')+.24,.5)))]
        t0=W('at random')-.6; [a(t0+.13*i,wood(i,700+90*(i%5)),.06,q.uniform(-.8,.8)) for i in range(14)]; t1=W('settles')-.1
        for i in range(150): u=q.random()**.8; a(t1+3.7*u,wood(i,600+q.integers(0,9)*70),.040*(1-.4*u),q.uniform(-.9,.9))
        a(W('light dark')-.05,chord((246.94,329.63,415.3),dec=2.2),.045); a(X('calm')+.1,wh(6,False),.6); a(X('calm')+.5,fade(drone(4.8,82.41,.3),.8,1.),.030); [a(X('board79')+.35+.55*i,chalk(.4,80+i),.040,.1) for i in range(9)]; a(W('EXCITED')-.5,creak(520),.06,.2)
        t=T(1.5); a(W('calm falls')-.3,fade(np.sin(2*np.pi*np.cumsum(70+30*np.sin(2*np.pi*9*t)*np.linspace(0,1,len(t)))/SR)*np.linspace(.1,1,len(t)),.05,.03),.10); a(W('apart')+.55,thud(65,12,1.),.32); a(W('stripes',3) if s.key.count('stripes')>3 else W('is stripes'),swish(7),.6); a(W('or tiles')+.1,swish(8),.7)
        [a(W(w)-.15,thud(100+10*i,24,.9),.16,p) for i,(w,p) in enumerate((('flickering light',-.5),('or a drug',0.),('drifting off',.5)))]; a(X('anyone6')+.0,wh(9),.6); [pop_(W('WHO you')-.1+.2*i,i,.05,-.5+.25*i) for i in range(5)]; a(W('same way')-.05,chord((329.63,493.88,622.25)),.05)
    if n==7:
        a(W('POKE')+.0,blip(600,300,.12),.12,.1); a(W('POKE')+.03,fade(drone(1.4,164.81,.4)*np.exp(-T(1.4)*3)[:,None],.01,.1),.06); a(X('setup'),swish(1),.6); [a(X('setup')+.4+.21*i,creak(300+30*i),.012,-.6+.2*i) for i in range(7)]; a(W('a small set')-.05,wood(2,420),.15); a(W('flickering light')-.1,wood(3,300),.18,-.6); a(W('flickering light')+.15,wood(4,300),.18,.6)
        a(X('sawfan'),wh(4),.5); L=W('part')+.4-W('a fan'); a(W('a fan')-.15,fade(np.stack([nz(L,300,1500,k) for k in(5,6)],1)*(.6+.4*np.sin(2*np.pi*1.1*T(L)))[:,None],.3,.4),.045); a(X('sawrings'),wh(7),.5); a(W('saw RINGS')+.0,whoosh(.9,300,1300,.14,8),.9); a(W('RINGS')+.1,chord((246.94,329.63,493.88),dec=2.5),.045); a(X('opposite')+.0,thud(75,16,1.),.20); a(W('stand up')-.05,wood(5,330),.16,.2); a(W('lie flat')-.0,wood(6,260),.16,.5); a(W('OPPOSITE')-.05,rv(ding(622.25,1.,4.),SMALL,.4,.8),.055)
        [a(X('puzzled')+.3+.6*i,chalk(.4,90+i),.028,-.1) for i in range(3)]; a(W("there's still")-.05,blip(500,900,.18),.08,.2)
    if n==8:
        a(.0,fade(lp(nz(7.4,120,600,4),600),.5,.6),.016); [a(.5+.13*i+.06*q.random(),wood(i,1200+200*(i%4)),.020,.0) for i in range(50) if .5+.13*i<X('network')-.6 and i%9<6]; a(W('hallucination')-.1,chord((246.94,311.13,493.88),dec=2.5),.035)
        [a(X('network')+1.0+.294*i,blip(E3[(i*2)%8]*2,E3[(i*2)%8]*2.3,.05),.022,-.6+.4*(i%4)) for i in range(18) if X('network')+1.0+.294*i<W('AROUND')-.4]; a(W('AROUND')-.35,whoosh(.7,1700,250,.18,3),1.); a(W('AROUND')+.2,thud(80,18,1.),.18)
        l0,d=X('looper')+.6,(X('becomes')-X('looper')-.6)/3
        for i in range(3): a(l0+d*i,whoosh(d*.9,300,900,.10,10+i),.8,.0); (a(l0+d*(i+.80),blip(300,760,.10),.10,.0)); a(l0+d*(i+.80)+.02,rv(bark(1.4-.2*i,i),SMALL,.15,.9),.05+.02*i,0)
        for i,t in enumerate((W('TINY')-.05,W('like a dog'),W('INTO'))): a(t,blip(280+60*i,720+90*i,.12),.11,.1)
        a(W('INTO')+.25,rv(bark(.85,5),SMALL,.18,.9),.17,.1); a(W('INTO')+.52,rv(bark(.85,6),SMALL,.18,.9),.13,.1)
        x=X('everydog')
        for i in range(24): t=x+.15+2.7*(i/24)**.75; a(t,rv(bark(q.uniform(.65,1.7),i),SMALL,.2,.9),(.05+.04*q.random())*(1-.35*i/24),q.uniform(-.9,.9)); a(t-.03,blip(320,700,.07),.035,q.uniform(-.8,.8))
        [a(X('breeds')+.02*i*1.6,paper(100+i),.040,q.uniform(-.8,.8)) for i in range(16)]; a(W('BREEDS')-.05,rv(bark(1.1,31),SMALL,.2,.9),.07,.4)
        a(X('gallery')+.02,thud(95,20,1.),.16); [a(X('gallery')+.5+.45*i,step(20+i),.10,(-1)**i*.2) for i in range(7)]; a(X('gan')+.05,swish(4),.6); a(W('look real')-.05,ding(1318,1.,8.),.030); a(W('try to')+.05,blip(500,700,.10),.09,-.4); a(W('try to')+.35,rv(bark(1.3,33),SMALL,.15,.9),.08,.4); a(W('try to')+.65,blip(420,800,.18),.09,.2)
        [a(W('type a')-.2+1.2*i/19,wood(i,1300+150*(i%5)),.055,q.uniform(-.2,.2)) for i in range(19)]; t0=W('nudged')-.3; t1=W('matched'); [a(t0+(t1-t0)*i/12+.12,lp(step(60+i),1500),.13,(-1)**i*.15) for i in range(12)]; a(t0,fade(np.stack([nz(t1-t0,800,5000,k) for k in(7,8)],1)*np.linspace(1,0,int((t1-t0)*SR))[:,None]**.8,.2,.1),.016); a(W('matched')+.05,chord((329.63,493.88,622.25)),.05)
        a(X('melted')+.0,wh(8),.6); [a(X('melted')+.3+.33*i,blip(700+80*(i%4),1100+100*(i%4),.06),.040,(-1)**i*.6) for i in range(9)]; t=T(1.1); a(W('MELTED')-.1,fade(np.sin(2*np.pi*np.cumsum(np.geomspace(520,190,len(t))*(1+.05*np.sin(2*np.pi*6*t)))/SR)*np.exp(-t*1.5),.02,.1),.075)
    if n==9:
        a(.05,rv(bark(1.1,3),SMALL,.2,.9),.06,.3); a(.5,whoosh(1.6,900,250,.12,1),.9); a(W('OUR heads')-.05,thud(75,16,1.),.20); L=X('justvideo')-X('campus'); a(X('campus'),chirps(L,8),.030,-.4); a(X('campus'),fade(nz(L,250,1200,9),.5,.4),.009); a(X('campus')+.6,ding(1760,1.,9.),.03,.1); a(W('in every')-.05,whoosh(1.3,300,1500,.14,3),.9)
        t0=W('DeepDream')-.35; [a(t0+.12+1.5*(i/20)**.8,blip(340+30*(i%6),760+50*(i%6),.07),.045,q.uniform(-.8,.8)) for i in range(20)]; [a(t0+.75+.3*i,rv(bark(q.uniform(.6,1.5),40+i),SMALL,.25,.9),.075,q.uniform(-.7,.7)) for i in range(9) if t0+.75+.3*i<X('justvideo')-.25]
        a(X('justvideo'),wh(4,False),.7); a(X('justvideo')+.0,lp(nz(2.6,100,500,6),400),.012); a(X('forms')+.1,paper(5),.14,-.4); [a(X('forms')+.5+.28*i,wood(i,800),.060,-.4) for i in range(4)]; b2=W('like the volunteers')-.3; a(b2,paper(6),.14,.4); [a(b2+.35+.22*i,wood(i+4,900),.060,.4) for i in range(4)]; h=W('How intense')-.1; a(h+.05,blip(420,280,.16),.12,-.4); a(h+.15,blip(420,840,.16),.12,.4); a(W('a hint')-.05,rv(ding(493.88,1.,4.),SMALL,.4,.8),.055)
        a(X('rebus')+.0,swish(7),.7); sp=.55*1.6; g=1.10
        for i in range(-3,30):
            t=(.1-(.55-2.75)+g*i)/sp-6.+X('rebus')     # when card i passes the guesser
            if X('rebus')+.2<t<W('loosen')+.1: a(t-.03,stamp(i),.20 if t>W('It says')-.5 else .09,0)
        L=W('loosen'); a(L+.1,creak(230),.06); a(L+.35,whoosh(1.2,250,1300,.14,9),.9); [a(L+.7+.2*i,ding(E3[4+q.integers(0,7)]*2,1.,9.),.014,q.uniform(-.8,.8)) for i in range(16)]
        x=X('robostamp'); f=lambda u: .9*u+.32*u*u
        for i in range(0,40):
            c=.10+4.4-1.+1.12*i; u=(-.9+math.sqrt(.81+4*.32*c))/.64-1.
            if .05<u<X('bothdesks')-x-.05: a(x+u-.03,stamp(i),.19,0); a(x+u+.03,blip(180,130,.06),.05,0); a(x+u+.10,rv(bark(1.6,60+i),SMALL,.15,.9),.035,.5)
        x=X('bothdesks')
        for i in range(-8,16):
            u=(.05+1.9+1.05*i)/.62-3
            if .05<u<X('alike')-x-.1: a(x+u-.02,stamp(i),.14,.5); a(x+u,blip(180,130,.06),.03,.5); (a(x+u+.01,stamp(i+1),.14,-.5) if i%2==0 else None)
        a(W("it's not")-.05,blip(500,900,.18),.10); a(X('alike'),swish(9),.7); a(X('alike')+.2,rv(bark(.9,71),SMALL,.2,.9),.09,-.6); a(W('LOOK alike')-.1,fade(drone(3.0,82.41,.6),.4,1.2),.035,.4); [a(W('The dogs')-.1+.10*i,paper(120+i),.060,-.5) for i in range(16)]; a(X('built')+.1,chord((246.94,329.63,493.88),dec=2.5),.045); a(W('BUILT')-.05,thud(70,14,1.),.26); a(W('BUILT'),chord((329.63,493.88,622.25)),.04)
    if n==10:
        a(X('shows')+.55,rv(ding(329.63,1.,3.),BIG,.5,.6),.050); [a(X('shows')+.45+.03*i,tick(q.choice([1318,1661,1975,2489]),1.),.020,q.uniform(-.5,.5)) for i in range(18)]; a(W('a spiral')-.1,whoosh(.9,300,1000,.12,2),.8); a(W('a spiral'),rv(ding(415.3,1.,3.),BIG,.5,.6),.045)
        [a(X('allday')+1.05*i+.78,paper(140+i),.045,.4) for i in range(8)]; a(X('allday')+.5,whoosh(2.2,900,250,.12,4),.9); a(W('nothing on')-.55,wood(3,240),.30); a(W('nothing on')+.35,chord((82.41,123.47,164.81),dec=1.2),.030,.3)
        out=W('SCREEN',2)+1.; [a(out+.42*i+.12,wood(i,300-22*i),.12,-.1+.12*i) for i in range(6)]
    return E
class Shots(dict):
    pass
def scene(n):
    s=S3(n); SH=importlib.import_module(f'v3s{n}').SH; ts={}; [ts.setdefault(f.__name__,t) for t,f in SH]; X=lambda k: ts[k]; X.t=[t for t,_ in SH]; N=int((s.dur+TAIL)*SR); t=np.arange(N)/SR
    v=np.zeros(N)
    for f,a,b,at in s.chunks: x,_=sf.read(f); x=x if x.ndim==1 else x.mean(1); x=x[int(a*SR):int(b*SR)].copy(); k=int(.004*SR); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); i=int(at*SR); v[i:i+len(x)]+=x[:N-i]
    v=hp(v,75); v=np.tanh(v*1.6)/1.6+bp(v,2500,6000)*.10; vo=st(v); fx=np.zeros((N,2))
    for t0,x,g,p in ev(n,s,X):
        x=np.asarray(x); x=st(x,p) if x.ndim==1 else x*np.array([1-p*.5,1+p*.5]); i=int(t0*SR); 
        if i<0: x=x[-i:]; i=0
        k=min(len(x),N-i); fx[i:i+k]+=x[:k]*g*FXG.get(n,1.3)
    if n==10:
        F_=fan(N/SR); d=lp(F_,170,2); a0,a1=X('allday')-.4,X('endscreen')+.0; cl=np.clip((t-a0)/.9,0,1)*np.clip((a1+1.2-t)/1.2,0,1); e=np.interp(t,[0,.5,s.dur-2.2,s.dur-.1,s.dur+9],[0,1,1,0,0]); fx+=(F_*(1-cl)[:,None]+d*(cl*.9)[:,None])*.012*e[:,None]; L=8.2; y=drone(L,82.41,.5)*np.interp(T(L),[0,2.2,4.6,L],[0,1,.8,0])[:,None]; i=int((W_:=s.w('SCREEN',2)+3.6)*SR); k=min(len(y),N-i); fx[i:i+k]+=y[:k]*.075
    mu=np.zeros((N,2)); 
    for so,a,x0,y0,tr,fi,fo,tone in cues(n,s,X):
        pre=0; x,_=sf.read(f'{I}{so}.wav',start=int(a*SR),frames=int((y0-x0)*SR),always_2d=True) if a>=0 else (None,0); need=int((y0-x0)*SR)
        if len(x)<need-SR//10: print('SHORT',n,so,'by %.1f s'%((need-len(x))/SR))
        x=hp(x,42); x=x if tone is None else lp(x,tone,2); r=np.sqrt(uniform_filter1d((x**2).mean(1),min(3*SR,len(x)))); ref=np.sqrt((x**2).mean()); x*=(10**((-27.+tr)/20)/np.maximum(r**.6*ref**.4,1e-3))[:,None]; f1,f2=max(int(fi*SR),96),max(int(fo*SR),96); x[:f1]*=np.sin(np.linspace(0,np.pi/2,f1))[:,None]; x[-f2:]*=np.cos(np.linspace(0,np.pi/2,f2))[:,None]; i=int(x0*SR); k=min(len(x),N-i); mu[i:i+k]+=x[:k]
    av=np.abs(v); env=np.clip(lp(av,4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mid=bp(mu,900,4500,1); mu=mu*(1-.36*hold)[:,None]-mid*(.30*hold)[:,None]; fx*=(1-.25*env)[:,None]
    return s,X,v,vo,fx,mu
def limit(o,c=.86): p=np.abs(resample_poly(o,2,1,axis=0)).max(1); p=np.maximum(p[::2],p[1::2])[:len(o)]; g=np.minimum(1,c/np.maximum(p,1e-6)); return o*uniform_filter1d(minimum_filter1d(g,960),960)[:,None]
if __name__=='__main__':
    db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7)
    for n in map(int,sys.argv[1:]):
        s,X,v,vo,fx,mu=scene(n); o=vo+fx+mu; n1=int(s.dur*SR); act=uniform_filter1d((np.abs(v)>.01).astype(float),SR//10)>.3; G=1.
        for _ in range(3): y=limit(o*G); G*=10**((-15.5-M.integrated_loudness(y[:n1]))/20)
        z=limit(o*G); sf.write(f'out/v3_{n}.wav',np.clip(z,-.89,.89),SR,subtype='PCM_24'); np.savez(f'out/v3_{n}.npz',G=G); [sf.write(f'out/v3_{n}_{k}.wav',(y*G).astype('f4'),SR,subtype='FLOAT') for k,y in(('voice',vo),('fx',fx),('music',mu))]
        a=act.copy(); a[n1:]=False; b=~act; b[n1:]=False; print(n,'LUFS %.1f peak %.2f gain %.1f dB | under voice: voice %.1f music %.1f fx %.1f | gaps: music %.1f fx %.1f'%(M.integrated_loudness(z[:n1]),np.abs(z).max(),20*np.log10(G),db(vo[a]*G),db(mu[a]*G),db(fx[a]*G),db(mu[b]*G),db(fx[b]*G)),flush=True)
