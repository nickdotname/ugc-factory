"""Sound for video 2, scene 1: Drew, room and small sounds, a low note for the tunnel, and Fixation (Close Quarters, EDUCATION) without its vocals"""
import numpy as np,soundfile as sf,math,os,sys,pyloudnorm as pyln
from synth import *
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from tl2 import Scene
import v2s1 as V2
s=Scene(); W=s.w; M=pyln.Meter(SR); N=int((s.dur+3)*SR); START={f.__name__:t for t,f in V2.SH}; X=lambda n: START[n]
def lay(): return np.zeros((N,2))
def put(o,x,t,g=1.,pan=0.):
    x=np.asarray(x); x=st(x,pan) if x.ndim==1 else x*np.array([1-pan*.5,1+pan*.5]); i=int(t*SR)
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i); o[i:i+n]+=x[:n]*g
q=np.random.default_rng(4); nz=lambda L,a,b,k=0: bp(np.random.default_rng(k).normal(size=int(L*SR)),a,b,1)
# ---- voice: whisper dry, the rest dry too
v=np.zeros(N)
for n,f,t in s.chunks:
    x,_=sf.read(f); i=int(t*SR); v[i:i+len(x)]+=x
v=hp(v,75); v=np.tanh(v*1.6)/1.6+bp(v,2500,6000)*.10; vo=st(v)
# ---- the room at night: a fan. Muffled while the eyes are shut
L=N/SR; t=T(L)[:N]; a0,a1=X('behind')-1.3,X('eyes_open')
def fan():
    r=np.random.default_rng(9); y=np.stack([bp(r.normal(size=N),90,700,1)+.35*bp(r.normal(size=N),700,2600,1) for _ in(0,1)],1); mo=1+.32*np.sin(2*np.pi*1.66*t)+.10*np.sin(2*np.pi*3.32*t+1); hum=.35*np.sin(2*np.pi*58.3*t)+.16*np.sin(2*np.pi*116.6*t+.4)+.05*np.sin(2*np.pi*233*t); y=y/np.sqrt((y**2).mean())*mo[:,None]+st(hum)*1.1; return y
F_=fan(); cl=np.clip((t-a0)/.9,0,1)*(t<a1); dark=lp(F_,170,2); fx=lay(); fx+=(F_*(1-cl)[:,None]+dark*(cl*.9)[:,None])*.012
e=np.interp(t,[0,.7,X('flats')-.1,X('flats')+1.2,L],[0,1,1,0,0]); fx*=e[:,None]
put(fx,fade(nz(.5,120,900,2)*np.exp(-T(.5)*9),.02,.1),1.2,.10,-.4)                 # bed settles
put(fx,lp(nz(.9,250,1400,3)*np.sin(np.pi*T(.9)/.9)**2,1500),W('fall asleep')+.75,.10,.05)   # a breath out
# ---- behind the eyelids: specks, tiles, and one low note
E3=[164.81,207.65,246.94,311.13,329.63,415.3,493.88,622.25,659.26,830.6,987.77]
t1,tc,tg,tt,tp=W('something')-.35,W('colors')-.25,W('grid')-.55,W('TUNNEL')-.55,W('pull')
sp=lay()
for i in range(46): x=t1-1.6+ (tc+1.0-t1+1.6)*(i/46)**.8+q.uniform(-.06,.06); f=E3[4+q.integers(0,7)]*2; put(sp,ding(f,1.,9.),x,.016*(.4+.9*i/46),q.uniform(-.8,.8))
fx+=rv(sp,BIG,.55,.7)[:N]
for i in range(30): put(fx,tick(q.choice([1318,1661,1975,2489]),1.),tg+.12+.75*(i/30)**.9,.028,-.8+1.6*i/30)
put(fx,whoosh(1.0,240,1500,.13,5),tg-.1,.7); put(fx,whoosh(1.5,1400,180,.20,6),tt-.05,.9)
nt=lay(); a,b=int((tc-.4)*SR),int((a1+.012)*SR); k=np.arange(b-a)/SR; D_=k[-1]; sw=np.clip(k/D_,0,1); y=np.zeros((b-a,2))
for f,g in ((41.2,1.),(82.41,.9),(123.47,.42),(164.81,.38),(207.65,.20),(246.94,.16),(329.63,.10)):
    for ch in(0,1):
        for dt in(-.10,.07,.16): ph=2*np.pi*np.cumsum(f*2**((dt*(1 if ch else -1)+.05*np.sin(2*np.pi*.21*k+f))/12*.6))/SR; y[:,ch]+=(np.sin(ph)+.33*np.sin(2*ph+.3)+.18*np.sin(3*ph))*g*np.clip((sw-(.0 if f<130 else .25+.1*(f>200)))/.35,0,1)
y=y/np.abs(y).max(); y*=(sw**1.5*(1+.12*np.sin(2*np.pi*np.cumsum(.8+2.2*sw)/SR)))[:,None]; r=np.random.default_rng(3); air=np.stack([bp(r.normal(size=b-a),200,900,1),bp(r.normal(size=b-a),200,900,1)],1); y+=air/np.abs(air).max()*(sw**3)[:,None]*.35; y[-int(.012*SR):]*=np.linspace(1,0,int(.012*SR))[:,None]; nt[a:b]=y*.17
for i in range(7): x=tt+.9+i*.55-.018*i*i; put(nt,whoosh(.6,700,220,.10,20+i),x,.35+.05*i,(-1)**i*.5) if x+.6<a1 else None
fx+=nt
put(fx,fade(nz(.28,700,3200,8)*np.linspace(0,1,int(.28*SR))**1.5,.02,.03),a1+.10,.045)          # a quick breath in
put(fx,fade(nz(.4,120,800,6)*np.exp(-T(.4)*10),.01,.1),a1+.02,.13,-.2)
# ---- the building, the four shapes
put(fx,whoosh(3.2,220,1300,.10,7),X('flats')+.25,.7)
for i in range(16): put(fx,blip(E3[i%8]*2,E3[i%8]*2.6,.09),X('flats')+.12+.21*i,.050*(1-.03*i),(-1)**i*min(.8,.05*i))
for i,w in enumerate(('tunnels','spirals','honeycombs','cobwebs')): x=W(w)-.05; put(fx,whoosh(.30,2200,400,.16,30+i),x-.24,.8,-.4+.27*i); put(fx,thud(92+8*i,24,1.,i),x,.24,-.4+.27*i); put(fx,rv(ding((329.63,415.3,493.88,622.25)[i],1.,4.),SMALL,.4,.8),x+.02,.085,-.4+.27*i)
# ---- three people
for n,p in (('who_sleep',0),('who_window',0),('lab_back',0)): put(fx,blip(300,620,.12),X(n)+.03,.07,p)
cr=lambda k: sum((np.pad(np.sin(2*np.pi*4300*T(.018))*np.hanning(len(T(.018))),(int(.026*j*SR),int((.09-.026*j)*SR))) for j in range(3)),np.zeros(len(T(.018))+int(.09*SR)))
for i in range(4): put(fx,cr(i),X('who_sleep')+.15+.5*i,.020,.6)
for i,(f,x) in enumerate(((3300,.2),(3700,.32),(2900,.95),(3500,1.05),(3500,1.17))): put(fx,blip(f,f*1.25,.07),X('who_window')+x,.030,.6)
for i in range(4): put(fx,tick(1500 if i%2 else 1250),X('who_window')+.1+.5*i,.03,-.6)
scr=lambda L,k: fade(nz(L,2200,6500,k)*(.4+.6*np.abs(np.sin(2*np.pi*3.1*T(L)+k))),.03,.05)
for i in range(6): put(fx,scr(.62,40+i),X('lab_back')+.25+.80*i,.018 if X('lab_back')+.25+.8*i<W('STRANGE')-.3 else .038,.2)
put(fx,lp(nz(5.2,150,500,12),500)*.0+0,X('lab_back')); [put(fx,blip(260+40*(i%3),420+50*(i%3),.05),X('lab_back')+.3+.23*i+.1*q.random(),.022,-.5) for i in range(18)]
put(fx,whoosh(.8,300,1300,.10,9),W('with a pretty')-.3,.8,.1)
a=W('never')-.15; b=W('notes'); sqk=lambda f: fade(np.sin(2*np.pi*np.cumsum(f+.25*f*np.sin(2*np.pi*2.4*T(.32)))/SR)*np.sin(np.pi*T(.32)/.32)**2,.02,.05)
for i,(x,f,p) in enumerate(((a,520,-.7),(a+.04,640,0),(a+.02,440,.7),(b,700,0))): put(fx,sqk(f),x+.05,.030,p)
put(fx,whoosh(.35,1500,300,.16,11),X('trio')-.12,.7); put(fx,whoosh(.5,1600,250,.15,12),X('samething')-.1,.8)
c=W('they all'); put(fx,whoosh(1.05,300,1500,.15,13),c-.15,.9); put(fx,thud(70,14,1.),c+.80,.34); put(fx,rv(sum(ding(f,1.,2.6) for f in(329.63,493.88,622.25)),BIG,.35,.6),c+.80,.055)
put(fx,whoosh(1.45,200,2400,.20,14),X('zebra')-1.42,.9)
# ---- zebra, map, dogs
put(fx,fade(nz(2.4,3500,7500,15)*(.5+.5*np.sin(2*np.pi*11*T(2.4))**2),.2,.3),X('zebra')+.05,.007,.3); [put(fx,lp(nz(.10,300,1800,50+i)*np.exp(-T(.10)*35),1500),X('zebra')+.35+.36*i,.09,.1) for i in range(5)]; put(fx,blip(420,760,.12),W('ZEBRA')-.08,.08)
put(fx,fade(nz(.9,1200,8000,16)*(.25+np.abs(np.sin(2*np.pi*5*T(.9))))*np.sin(np.pi*T(.9)/.9),.05,.1),X('maphead')+.35,.075,.2); put(fx,fade(nz(.35,900,7000,17)*np.exp(-T(.35)*12),.004,.05),W('HEAD')+.15,.10,.3)
[put(fx,blip(q.choice([880,1174,1318,1567]),q.choice([987,1318,1760]),.05),X('dogcloud')+.1+.13*i,.040,-.5) for i in range(8)]
def bark(p=1.,k=0):
    d=T(.17); f=np.interp(d,[0,.03,.09,.17],[330,560,420,250])*p; ph=2*np.pi*np.cumsum(f)/SR; y=sum(np.sin(h*ph)/h**.7*np.exp(-((h*f-900*p**.5)/900)**2) for h in range(1,9))+bp(np.random.default_rng(k).normal(size=len(d)),500,2600,1)*.7; return pk(np.tanh(y*np.interp(d,[0,.012,.09,.17],[0,1,.6,0])*1.4))
k1=W('DOGS')-.05; ke=W('everything'); put(fx,ding(1318,1.,8.),k1,.05,-.4)
for x,p,g,pan in ((k1+.05,.85,.17,.1),(k1+.30,.85,.13,.1),(ke+.02,1.25,.13,.45),(ke+.26,.62,.14,.35),(ke+1.05,.85,.08,.1),(ke+1.22,1.25,.07,.45)): put(fx,rv(bark(p,int(x*10)),SMALL,.18,.9),x,g,pan)
[put(fx,blip(300,760,.10),x,.09,pan) for x,pan in((k1,.1),(ke-.02,.4),(ke+.24,.35))]
# ---- music: Fixation. Its beat comes in exactly on the zebra
DROP=32.1156; m0=X('eyes_open')+1.05; m1=s.dur-.05; x,_=sf.read('mus/x/inst/fixation.wav',always_2d=True); x=hp(x,40); td=X('zebra'); a=DROP-(td-m0); w=x[int(a*SR):int((a+m1-m0)*SR)].copy(); print('Fixation from %.2f s, beat at %.2f'%(a,td))
r=np.sqrt(uniform_filter1d((w**2).mean(1),2*SR)); j=int((td-m0)*SR); g=np.empty(len(w)); g[:j]=10**(-30.5/20)/np.maximum((r[:j]*np.sqrt((w[:j]**2).mean()))**.5,1e-3); g[j:]=10**(-26.0/20)/np.sqrt((w[j:]**2).mean()); g[:j]=uniform_filter1d(g[:j],SR); w*=g[:,None]; w[:int(1.6*SR)]*=np.linspace(0,1,int(1.6*SR))[:,None]**1.5; w[-int(.5*SR):]*=np.linspace(1,0,int(.5*SR))[:,None]; mu=lay(); i=int(m0*SR); mu[i:i+len(w)]=w[:N-i]
av=np.abs(v); env=np.clip(lp(av,4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mid=bp(mu,900,4500,1); mu=mu*(1-.30*hold)[:,None]-mid*(.25*hold)[:,None]; fx*=(1-.22*env)[:,None]
def limit(o,c=.86): p=np.abs(resample_poly(o,2,1,axis=0)).max(1); p=np.maximum(p[::2],p[1::2])[:len(o)]; g=np.minimum(1,c/np.maximum(p,1e-6)); return o*uniform_filter1d(minimum_filter1d(g,960),960)[:,None]
o=vo+fx+mu; n1=int(s.dur*SR); G=1.
for _ in range(4): y=limit(o*G); G*=10**((-15.5-M.integrated_loudness(y[:n1]))/20)
z=limit(o*G)[:n1]; z[-int(.45*SR):]*=np.linspace(1,0,int(.45*SR))[:,None]; z=np.clip(z,-.89,.89); sf.write('out/v2s1.wav',z,SR,subtype='PCM_24')
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7); act=uniform_filter1d((av>.01).astype(float),SR//10)>.3
for nm,a_,b_ in (('whisper',2.4,10.4),('tunnel',17,24.2),('ambient music',28,53.5),('beat',54,61.5)): k=act&(t>a_)&(t<b_); print(nm,'voice %.1f fx %.1f music %.1f'%(db(vo[k]*G),db(fx[k]*G),db(mu[k]*G)))
print('LUFS %.1f peak %.3f %.2f s'%(M.integrated_loudness(z),np.abs(z).max(),len(z)/SR)); [sf.write(f'out/v2s1_{k}.wav',(y*G)[:n1].astype('f4'),SR,subtype='FLOAT') for k,y in(('voice',vo),('fx',fx),('music',mu))]
