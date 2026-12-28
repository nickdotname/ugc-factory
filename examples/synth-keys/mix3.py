"""Sound for video 3, scene 1: Drew, the synth sounds (all made here from waves and voltages, no samples) and Notta Problem (Close Quarters), only parts where nobody sings"""
import numpy as np,soundfile as sf,math,os,sys,pyloudnorm as pyln
from synth import *
from paths import SONGS
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from tlk import Scene
import k1 as K
s=Scene(); W=s.w; M=pyln.Meter(SR); N=int((s.dur+3)*SR); START={f.__name__:t for t,f in K.SH}; X=lambda n: START[n]; os.makedirs('out',exist_ok=True)
def lay(): return np.zeros((N,2))
def put(o,x,t,g=1.,pan=0.):
    x=np.asarray(x); x=st(x,pan) if x.ndim==1 else x*np.array([1-pan*.5,1+pan*.5]); i=int(t*SR)
    if i<0: x=x[-i:]; i=0
    n=min(len(x),N-i); o[i:i+n]+=x[:n]*g
q=np.random.default_rng(4); nz=lambda L,a,b,k=0: bp(np.random.default_rng(k).normal(size=int(L*SR)),a,b,1); ph=lambda f: 2*np.pi*np.cumsum(f)/SR; I=np.interp
def saw(f,top=9000):
    p=ph(np.asarray(f,float)); y=0; m=int(top/np.max(f))
    for k in range(1,m+1): y=y+np.sin(k*p)/k
    return y*.6
fold=lambda x: 2/np.pi*np.arcsin(np.sin(np.pi/2*x))
v=np.zeros(N)
for n,f,t in [c[:3] for c in s.chunks]: x,_=sf.read(f); i=int(t*SR); v[i:i+len(x)]+=x
v=hp(v,75); v=np.tanh(v*1.6)/1.6+bp(v,2500,6000)*.10; vo=st(v); fx=lay(); dem=lay()
# ---- 1 the line: mains hum, twitches, then a crackle
L=s.demo+.02; d=T(L); el=W('electricity')
h=sum(np.sin(2*np.pi*60*k*d+k)*g for k,g in((1,1.),(2,.75),(3,.30),(4,.28),(5,.10),(6,.14),(8,.07),(10,.05))); h*=(1+.08*np.sin(2*np.pi*.7*d)+.05*np.sin(2*np.pi*3.1*d)); buzz=hp(saw(np.full(len(d),60.),7000),500); e=I(d,[0,.5,1.7,el-.1,el+.15,L-.45,L-.02],[0,.8,.75,1.,2.1,1.7,0]); put(fx,(h*.45+buzz*I(d,[0,el-.1,el+.1,L-.3,L],[.03,.10,.75,.6,0]))*e,0,.070)
for k,a in enumerate(K.TW): put(fx,fade(np.sin(ph(I(T(.30),[0,.05,.30],[180,520,120])))*np.exp(-T(.30)*13)+.5*nz(.30,900,5000,k)*np.exp(-T(.30)*40),.002,.05),a,.075+.012*k,-.6)
cr=np.zeros(int(1.15*SR)); r=np.random.default_rng(5)
for a in np.sort(r.uniform(0,1.05,46)): j=int(a*SR); m=int(.012*SR); z=r.normal(size=m)*np.exp(-np.arange(m)/SR*400); cr[j:j+m]+=z[:len(cr)-j]*r.uniform(.2,1.)
put(fx,bp(cr,1200,9000,1),el-.03,.11,.2)
# ---- 2 four sounds, all from one oscillator each
def drip(f=620,k=0):
    d=T(.34); y=np.sin(ph(f*(1+1.6*np.clip(d/.085,0,1)**1.6)))*np.exp(-d*30)*np.clip(d/.002,0,1); y2=np.sin(ph(f*1.9*(1+.9*np.clip((d-.05)/.06,0,1))))*np.exp(-np.clip(d-.05,0,9)*55)*(d>.05)*.45; return y+y2
for k,(a,f) in enumerate(zip(K.HIT,(560,690))): put(dem,rv(drip(f),BIG,.55,1.),X('tap')+a,.42,(-.1,.1)[k])
LB=X('bird')-X('motor'); d=T(LB+.05); f=I(d,[0,.12,.50,.56,1.05,1.11,LB],[52,74,128,92,150,112,158]); f*=1+.012*np.sin(2*np.pi*11*d); p=ph(f); pul=saw(f,7000)+.8*saw(f/2,3000); g_=(.55+.45*np.abs(np.sin(p/4))**.6); en=np.tanh(lp(pul*g_*2.4,I(0,[0,1],[1,1])*4200,2)*1.8)+.35*bp(np.random.default_rng(2).normal(size=len(d)),300,2600,1)*np.abs(np.sin(p/2))**3; en=.55*bp(en,55,5200,1)+.35*lp(en,180,2)+1.5*bp(en,450,3200,1); pn=I(d,[0,LB],[-.45,.45]); en*=I(d,[0,.05,LB-.10,LB+.04],[0,1,1,0]); put(dem,np.c_[en*np.sqrt((1-pn)/2),en*np.sqrt((1+pn)/2)]*1.4,X('motor'),.115)
for i,(a,l) in enumerate(K.CHP):
    d=T(l+.05); u=np.clip(d/l,0,1); f0=[(3100,4700),(4600,3300),(4600,3300),(4600,3300),(2900,5200)][i]; f=f0[0]+(f0[1]-f0[0])*u**(1.3 if i<4 else .8); f=f+(260 if i<4 else 520)*np.sin(2*np.pi*(38 if i<4 else 24)*d); y=(np.sin(ph(f))+.16*np.sin(2*ph(f)))*np.sin(np.pi*np.clip(d/(l+.04),0,1))**.7; put(dem,rv(y,SMALL,.35,.9),X('bird')+a,.17,.25)
LC=X('nothing')-X('choir'); d=T(LC+.5); ch=lay()[:len(d)]*0; r=np.random.default_rng(6)
def vowel(x,F_=((620,90,1.),(1080,110,.55),(2650,170,.22),(3300,200,.12))): return sum(sosfilt(butter(2,((f-b),(f+b)),'band',fs=SR,output='sos'),x)*g for f,b,g in F_)+.30*lp(x,480,1)
for f0,pan in((82.41,0),(164.81,-.5),(246.94,.5),(329.63,-.2),(415.30,.35),(493.88,-.6),(659.26,.6)):
    y=0
    for j in range(5): f=f0*2**((r.normal()*7+14*np.sin(2*np.pi*(4.6+r.uniform(0,1.2))*d+r.uniform(0,6)))/1200*1.); y=y+np.roll(saw(f,6500),int(r.integers(0,900)))
    ch+=st(vowel(y),pan)*(1.2 if f0<100 else .75 if f0>600 else 1.)
ch*=I(d,[0,.28,1.4,LC-.10,LC+.45],[0,.85,1.,.85,0])[:,None]; ch=ch+2.0*hp(ch,750,1)+1.5*bp(ch,2200,4200,1); ch=rv(pk(ch),BIG,.9,.7); put(dem,pk(ch),X('choir')+.02,.50)
# ---- 3 not a string, not a drum
for k,(a,w_) in enumerate((('string',.12),('drum',.10),('blowing',.42))): t0=W(a)+w_; put(fx,fade(nz(.34,250,2600,30+k)*np.exp(-T(.34)*13),.004,.08),t0,.34,(-.5,0,.5)[k]); put(fx,blip(330,150,.12),t0,.10,(-.5,0,.5)[k])
for k in range(3): put(fx,blip(260+70*k,420+90*k,.09),X('nothing')+.06+.10*k,.085,(-.5,0,.5)[k])
d=T(X('pullback')-X('nothing')); put(fx,(np.sin(2*np.pi*60*d)+.6*np.sin(2*np.pi*120*d)+.2*np.sin(2*np.pi*180*d))*I(d,[0,.3,len(d)/SR-.3,len(d)/SR],[0,1,1,.6]),X('nothing'),.020)
# ---- 4 the machine, and a sound that belongs to nothing
D4=X('keyson')-X('pullback'); d=T(D4); put(fx,(np.sin(2*np.pi*60*d)+.6*np.sin(2*np.pi*120*d)+.2*np.sin(2*np.pi*180*d))*I(d,[0,D4-.3,D4],[.8,.8,0]),X('pullback'),.016); put(fx,whoosh(1.7,240,1300,.12,4),X('pullback')-.05,.9); put(fx,thud(80,18,1.),W('synthesizer')-.02,.20)
L=s.growl-X('weird')+.05; d=T(L); hd=np.repeat(np.random.default_rng(8).choice([1,1.5,2.4,.62,3.3,1.9,.8],40),int(.085*SR))[:len(d)]; hd=lp(np.r_[hd,np.full(max(0,len(d)-len(hd)),1.)],24,1); mo=np.sin(ph(173*hd*1.41)); y=np.sin(ph(196*hd)+3.2*mo*(1+.6*np.sin(2*np.pi*1.7*d))); y=fold(y*1.7)*I(d,[0,.25,L-.25,L],[0,1,1,.2]); put(fx,rv(bp(y,160,3800,1),SMALL,.4,.8),X('weird'),.050,.35)
# ---- the growl: one low wave, pushed until it folds back on itself, with metal in it
L=2.75; d=T(L); f=I(d,[0,.18,1.2,1.75,L],[41,55,49,38.9,36.7])*(1+.006*np.sin(2*np.pi*5.3*d)); G=I(d,[0,.10,.9,1.75,2.2,L],[.8,1.4,4.4,6.2,3.2,1.2]); gr=np.zeros((len(d),2))
for c in(0,1):
    p=ph(f*(1+(.0035 if c else -.0035))); w1=fold(np.sin(p)*G+.35*np.sin(p*.5)); w2=fold(np.sin(p*4.02+1.6*np.sin(p*2.83))*G*.9); ri=np.sin(p*7.13+2.2*np.sin(p*2.76))*np.sin(p*3.02); y=w1+.55*w2+.42*ri*(G/6); y=np.tanh(y*1.5); y=y+2.6*hp(y,420,1)+2.2*bp(y,1100,4200,1); lo,hi=lp(y,900,2),lp(y,5200,2); mixv=I(d,[0,.25,1.75,2.4],[.35,.8,1.,.15]); gr[:,c]=lo*(1-mixv)+hi*mixv+1.1*np.sin(p)
A=I(d,[0,.03,1.70,2.15,L],[0,1,1,.35,0]); gr*=A[:,None]; put(dem,rv(pk(gr),BIG,.22,.95),s.growl-.03,.42); put(dem,thud(52,9,1.),s.growl-.03,.35)
# ---- 5 keys land, two screws
h=W('stick')+.10; put(fx,whoosh(.26,1700,260,.24,5),h-.25,.9); put(fx,whoosh(.45,500,1400,.10,15),W('strange')-.34,.8); [put(fx,blip(300+30*k,340+30*k,.10),W('strange')+.10+.26*k,.030) for k in range(3)]; put(fx,thud(74,14,1.,3),h,.62); put(fx,fade(nz(.25,300,2400,9)*np.exp(-T(.25)*20),.002,.05),h,.26)
for f in(261.6,277.2,370,392,493.9): put(fx,rv(sum(np.sin(2*np.pi*f*k*T(.9))*np.exp(-T(.9)*(5+k*2))/k**1.4 for k in range(1,6)),SMALL,.3,.8),h+.005,.032)
def ratch(k): d=T(.40); y=bp(np.random.default_rng(k).normal(size=len(d)),1200,5200,1)*(np.sin(2*np.pi*13*d)>.1)*.6+.25*np.sin(ph(I(d,[0,.4],[620,840])))*(np.sin(2*np.pi*13*d)>.1); return fade(y,.01,.03)
for k,a in enumerate((h+.36,h+.92)): put(fx,ratch(k),a,.075,(.5,-.5)[k]); put(fx,tick(1700),a+.41,.16,(.5,-.5)[k])
# ---- 6 a piano, cut open: key, hammer, string
def pno(f,L=1.5,b=.0004):
    d=T(L); y=sum(np.sin(2*np.pi*f*k*math.sqrt(1+b*k*k)*d+k)*np.exp(-d*(1.6+.55*k))*np.exp(-k*.30) for k in range(1,15)); return pk(y*np.clip(d/.0015,0,1)+.22*lp(np.random.default_rng(int(f)).normal(size=len(d)),900)*np.exp(-d*60))
H1=[(W('Piano keys')+.22,329.63),(W('Piano keys')+.62,415.30),(W('there to'),493.88),(W('hammers')+.05,329.63),(W('strings')+.06,659.26)]
for a,f in H1: put(fx,tick(900),a-.09,.06,-.4); put(fx,rv(pno(f),SMALL,.35,.8),a,.17,.1)
# ---- 7 inside: a flat hum, a spider
D7=X('usmap')-X('guts'); d=T(D7); put(fx,(np.sin(2*np.pi*60*d)+.7*np.sin(2*np.pi*120*d)+.3*np.sin(2*np.pi*240*d))*I(d,[0,.2,D7-.3,D7],[0,1,1,0]),X('guts'),.020); st_=W('or any strings'); put(fx,blip(900,260,.42),st_-.10,.10,.4); put(fx,blip(420,640,.10),st_+.32,.09,.4); put(fx,rv(pno(1318.5,.5),SMALL,.3,.6),W('strings',1)+.08,.05,.4)
# ---- 8 map, two towns
put(fx,whoosh(.5,1500,300,.12,6),X('usmap')-.15,.8)
put(fx,blip(300,520,.12),W('early')-.05,.07)
for k,a in enumerate((W('two people')-.02,W('two people')+.40)): put(fx,rv(ding((659.26,493.88)[k],1.,5.),SMALL,.4,.7),a,.085,(.6,-.6)[k])
put(fx,whoosh(.45,1700,260,.18,7),X('towns')-.16,.9); D8=X('twomen')-X('towns'); d=T(D8); wi=np.stack([nz(D8,240,900,50+c)*(1+.5*np.sin(2*np.pi*.23*d+c)) for c in(0,1)],1)*I(d,[0,.4,D8-.3,D8],[0,1,1,0])[:,None]; put(fx,wi,X('towns'),.0045)
def horn(): d=T(1.5); return rv(lp(saw(np.full(len(d),98.),900),420)*I(d,[0,.25,1.1,1.5],[0,1,1,0]),BIG,.8,.4)
put(fx,horn(),X('towns')+1.9,.011,.7)
# ---- 9 keys on, keys off
put(fx,whoosh(.35,1500,300,.15,8),X('twomen')-.12,.8); on=W('and the other one')-.42; put(fx,thud(92,20,1.,4),on,.36,-.5); [put(fx,rv(pno(f,.8),SMALL,.3,.7),on+.01,.045,-.5) for f in(329.63,415.3)]
wo=W("wouldn't"); put(fx,fade(nz(.34,400,2200,12)*np.sin(np.pi*T(.34)/.34),.02,.05),wo-.22,.15,.5); put(fx,thud(66,11,1.,6),wo+.52,.46,.5); put(fx,fade(nz(.4,250,3000,14)*np.exp(-T(.4)*12),.002,.1),wo+.52,.22,.5); [put(fx,rv(pno(f,1.2),SMALL,.5,.7),wo+.52+.012*k,.050,.5) for k,f in enumerate((233.1,277.2,329.6,466.2,523.3))]
# ---- 10 the shop, both machines, the prize
put(fx,whoosh(1.2,300,1700,.16,9),X('shopw')-.12,.9)
b=W('both'); mel=[329.63,415.3,493.88,659.26]
for k in range(4): d=T(.125); y=lp(saw(np.full(len(d),mel[k]),7000),1700,2)*np.exp(-d*7); put(dem,rv(fade(y,.003,.02),SMALL,.25,.8),b+.0+.13*k,.13,-.55)
for k in range(5): d=T(.20); f=[311.1,783.9,196,1046.5,440][k]; y=fold(np.sin(ph(np.full(len(d),f))+1.4*np.sin(ph(np.full(len(d),f*1.41))))*(1+2.2*np.exp(-d*18)))*np.exp(-d*20); put(dem,rv(lp(y,4500),SMALL,.4,.8),b+.60+.125*k,.15,.55)
rt=W('right one'); put(fx,whoosh(.7,350,1500,.17,10),rt-.15,.9); put(fx,rv(sum(ding(f,1.,3.) for f in(659.26,987.77,1318.5)),BIG,.4,.6),rt+.55,.045); put(fx,blip(300,560,.12),X('duel')+.10,.09,-.4)
# ---- music
BT=.382; P0=.0364; x,_=sf.read('mus/x/inst/notta-problem.wav',always_2d=True); x=hp(x,40); td=X('shopw'); m0=X('keyson')+.02; m1=s.dur; bt=lambda n: P0+n*BT
A0=bt(72)-(td-m0); i0=x[int(A0*SR):int(bt(72)*SR)+480].copy(); i1=x[int(bt(424)*SR):int((bt(424)+m1-td)*SR)].copy(); print('song: intro from %.2f s to %.2f, then %.2f; cut at %.2f'%(A0,bt(72),bt(424),td)); assert bt(72)<27.6
rm=lambda z: np.sqrt((z**2).mean()); i0*=10**(-29.5/20)/rm(i0); i1*=10**(-25.6/20)/rm(i1); n=int(.35*SR); i0[:n]*=np.linspace(0,1,n)[:,None]; i0[-480:]*=np.linspace(1,0,480)[:,None]; i1[:240]*=np.linspace(0,1,240)[:,None]; n=int(.55*SR); i1[-n:]*=np.linspace(1,0,n)[:,None]
mu=lay(); put(mu,i0,m0); put(mu,i1,td); t=np.arange(N)/SR
av=np.abs(v); env=np.clip(lp(av,4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mid=bp(mu,900,4500,1); mu=mu*(1-.28*hold)[:,None]-mid*(.25*hold)[:,None]; fx*=(1-.22*env)[:,None]
mu*=I(t,[0,b-.10,b,b+1.22,b+1.40,99],[1,1,.30,.30,1,1])[:,None]     # let the two machines through
def limit(o,c=.86): p=np.abs(resample_poly(o,2,1,axis=0)).max(1); p=np.maximum(p[::2],p[1::2])[:len(o)]; g=np.minimum(1,c/np.maximum(p,1e-6)); return o*uniform_filter1d(minimum_filter1d(g,960),960)[:,None]
o=vo+fx+dem+mu; n1=int(s.dur*SR); G=1.
for _ in range(4): y=limit(o*G); G*=10**((-15.5-M.integrated_loudness(y[:n1]))/20)
z=limit(o*G)[:n1]; z[-int(.45*SR):]*=np.linspace(1,0,int(.45*SR))[:,None]; z=np.clip(z,-.89,.89); sf.write('out/k1.wav',z,SR,subtype='PCM_24')
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7); act=uniform_filter1d((av>.01).astype(float),SR//10)>.3; TT=t
for nm,a_,b_ in (('line',1.8,6.6),('nothing',13.6,18),('synth',18.2,23.5),('keys',26.3,29.7),('piano',29.7,32.6),('inside',32.7,36.4),('towns',36.6,44.5),('two',44.6,48.9),('end',49,58)): k=act&(TT>a_)&(TT<b_); print('%-8s voice %.1f fx %.1f demo %.1f music %.1f'%(nm,*(db(q_[k]*G) for q_ in(vo,fx,dem,mu))))
for nm,a_,b_ in (('hum alone',.6,1.7),('drip',X('tap')+.3,X('motor')),('engine',X('motor'),X('bird')),('bird',X('bird'),X('choir')),('choir',X('choir'),X('nothing')),('growl',s.growl,s.growl+1.8),('weird',X('weird')+1.6,s.growl-.1),('towns fx',42.0,44.5)): k=z[int(a_*SR):int(b_*SR)]; print('%-10s %.1f dB rms, peak %.2f'%(nm,db(k),np.abs(k).max()))
print('LUFS %.1f peak %.3f %.2f s'%(M.integrated_loudness(z),np.abs(z).max(),len(z)/SR)); [sf.write(f'out/k1_{k}.wav',(y*G)[:n1].astype('f4'),SR,subtype='FLOAT') for k,y in(('voice',vo),('fx',fx),('demo',dem),('music',mu))]
