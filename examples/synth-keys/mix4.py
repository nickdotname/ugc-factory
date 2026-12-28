"""Sound for video 3, scenes 2 to 10. python3 mix4.py 2 3 ... writes out/k4_N.wav (scene plus 6 s of ring-out). Every synth sound is made here from waves and voltages. Close Quarters songs with the singing taken out, none used twice, and they step aside for the demos"""
import numpy as np,soundfile as sf,math,os,sys,importlib,pyloudnorm as pyln
from synth import *
from paths import SONGS
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from tl4 import S4
M=pyln.Meter(SR); INST=SONGS+'/'; TAIL=6.; I=np.interp; os.makedirs('out',exist_ok=True)
B={'myth-of-sisyphus':(1.436,136.77),'prologue':(1.641,110.),'subway-maintenance':(.116,90.),'talk':(1.351,122.),'hair-of-the-dog':(1.621,142.),'full-ride':(.429,156.99),'evil-close-quarters':(1.344,162.),'suspended':(.048,156.),'silver-and-gold':(3.358,110.54),'epilogue-dismissal':(.36,136.),'recess-rewind':(.421,179.76),'wont-be-the-same-again':(.2086,140.),'fixation':(0.,120.),'passage-waiting':(0.,120.)}
def bar(s,k): o,t=B[s]; return o+k*240/t
# (song, start in the song, from, to, trim dB, fade in, fade out)
def cues(n,s,X):
    W=s.w; D=s.dur
    if n==2: return [('prologue',bar('prologue',16),0.,D,0,.5,.8)]
    if n==3: a=X('sick')-.03; return [('suspended',bar('suspended',36),0.,a+.25,0,.4,.3),('silver-and-gold',bar('silver-and-gold',24),a,D,0,.03,.8)]
    if n==4: a=X('hammers')-.03; return [('talk',bar('talk',8),0.,a+.2,0,.05,.25),('full-ride',bar('full-ride',16),a,D,0,.02,.8)]
    if n==5: a=X('dance'); return [('evil-close-quarters',bar('evil-close-quarters',8),0.,a+.02,0,.3,.05),('hair-of-the-dog',bar('hair-of-the-dog',4),a,D,0,.01,.8)]
    if n==6: a=X('answer')-.03; return [('subway-maintenance',bar('subway-maintenance',4),0.,X('guess')+.3,0,.3,.8),('epilogue-dismissal',bar('epilogue-dismissal',24),a,D,0,.03,.8)]
    if n==7: return [('myth-of-sisyphus',bar('myth-of-sisyphus',8),0.,D,0,.3,.8)]
    if n==8: a=X('shrink')-.03; return [('recess-rewind',bar('recess-rewind',16),0.,a+.2,0,.3,.3),('fixation',64.,a,D,0,.03,.8)]
    if n==9: return [('wont-be-the-same-again',bar('wont-be-the-same-again',8),0.,D,0,.4,1.2)]
    if n==10: return [('passage-waiting',20.,0.,s.dur-9.,0,.6,3.5)]
Hz=lambda m: 440*2**((np.asarray(m,float)-69)/12)
ph=lambda f: 2*np.pi*np.cumsum(f)/SR
def nz(L,a,b,k=0): return bp(np.random.default_rng(k).normal(size=int(L*SR)),a,b,1)
def saw(f,top=9000):
    f=np.asarray(f,float); p=ph(f); y=0.
    for k in range(1,int(top/np.max(f))+1): y=y+np.sin(k*p)/k
    return y*.6
fold=lambda x: 2/np.pi*np.arcsin(np.sin(np.pi/2*x))
def moog(m,L,fc=1900,dec=3.,q=.12):
    """a saw through a filter that closes a little: warm and buzzy"""
    d=T(L); f=np.full(len(d),float(Hz(m))); a=saw(f,8000)+.7*saw(f*1.004,8000); y=lp(a,fc,2)*np.exp(-d*dec)*.8+lp(a,fc*.45,2)*.5; return fade(y*np.exp(-d*dec*.35),.003,.02)
def buch(m,L,g=2.2,dec=7.,soft=5.):
    """a plain wave, folded, through a gate that gets quieter and duller together"""
    d=T(L); f=float(Hz(m)); e=np.exp(-d*dec); y=fold(np.sin(2*np.pi*f*d+.6*np.sin(2*np.pi*f*1.41*d)*np.exp(-d*14))*(.7+g*np.exp(-d*soft))); return fade(y*e*np.clip(d/.003,0,1),.001,.03)
def pno(f,L=1.8,b=.0004):
    d=T(L); y=sum(np.sin(2*np.pi*f*k*math.sqrt(1+b*k*k)*d+k)*np.exp(-d*(1.4+.5*k))*np.exp(-k*.30) for k in range(1,15)); return pk(y*np.clip(d/.0015,0,1)+.22*lp(np.random.default_rng(int(f)).normal(size=len(d)),900)*np.exp(-d*60))*np.interp(d,[0,L-.2,L],[1,1,0])
HM=lambda h: I(h,[0,.25,.45,.5,.62,.8,1.],[57,64,68,69,71,76,83])
def there(hf,t0,L,on):
    """our theremin: hand distance in, one voice out"""
    d=T(L); g=np.linspace(0,L,int(L*100)); h=np.interp(d,g,[hf(t0+x) for x in g]); m=HM(h)+.28*np.sin(2*np.pi*5.4*d)*np.clip((d-.2)/.4,0,1); p=ph(Hz(m)); y=np.sin(p)+.34*np.sin(2*p)+.16*np.sin(3*p)+.06*np.sin(4*p)+.03*np.sin(5*p); return rv(y*on(d)*(1+.08*np.sin(2*np.pi*5.4*d+1)),BIG,.45,.85)
wh=lambda k=0,up=True,g=.15,L=.45: whoosh(L,300 if up else 1700,1700 if up else 300,g,k)
paper=lambda s=0: fade(nz(.22,1500,9000,s)*np.exp(-T(.22)*14),.004,.02)
step=lambda s=0: fade(lp(nz(.12,80,900,s),700)*np.exp(-T(.12)*40),.002,.02)
snip=lambda k=0: fade(nz(.07,2500,9500,k)*np.exp(-T(.07)*55)+.5*np.roll(nz(.07,3000,9000,k+9)*np.exp(-T(.07)*80),int(.025*SR)),.001,.01)
clunk=lambda k=0: thud(110+12*(k%3),30,.8,k)
tape_=lambda k=0: fade(nz(.34,900,6500,k)*np.linspace(.4,1.,int(.34*SR))*(.6+.4*np.sin(2*np.pi*46*T(.34))),.02,.02)
gliss=lambda f,k=0: rv(ding(f,1.,4.),SMALL,.4,.8)
hum60=lambda L: st((np.sin(2*np.pi*60*T(L))+.6*np.sin(2*np.pi*120*T(L))+.2*np.sin(2*np.pi*180*T(L)))*np.interp(T(L),[0,.4,L-.4,L],[0,1,1,0]))
def demos(n,s,X,K):
    """(time, sound, gain), plus the windows where the music gets out of the way"""
    W=s.w; O=[]; Q=[]; a=lambda t,x,g: O.append((t,x,g)); d=s.d
    if n==2:
        t0=d['two']; w1=lambda f,L: lp(saw(np.full(int(L*SR),float(f)),6000),1700)*np.interp(T(L),[0,.03,L-.12,L],[0,1,1,0]); a(t0,w1(110,1.15),.34); a(t0+1.35,w1(220,1.25),.30); Q.append((t0-.2,t0+2.7))
        t0=d['tape']
        for i,m in enumerate(K.TUNE): a(t0+K.TP*i,fade(np.sin(2*np.pi*float(Hz(m))*T(K.TP-.02))+.18*np.sin(4*np.pi*float(Hz(m))*T(K.TP-.02)),.004,.004),.26); a(t0+K.TP*i-.02,snip(i),.30)
        a(t0-.1,nz(5.1,2500,9000,5)*np.interp(T(5.1),[0,.2,4.8,5.1],[0,1,1,0]),.006); Q.append((t0-.35,t0+4.9)); t0=d['four']
        for i in range(4): a(t0+.62*i,rv(w1(110*2**i,.56),SMALL,.2,.9),(.34,.29,.23,.17)[i])
        Q.append((t0-.25,t0+2.6))
    if n==3:
        t0=d['ther']; a(t0,there(lambda T_:K.smooth_bend(T_,t0),t0,4.3,lambda x:np.interp(x,[0,.10,3.9,4.25],[0,1,1,0])),.24); Q.append((t0-.4,t0+4.2))
    if n==4:
        t0=d['keys']+.05
        for i,m in enumerate(K.TUNE): a(t0+.46*i,rv(moog(m,.42),SMALL,.2,.9),.23)
        Q.append((t0-.4,t0+3.7)); t0=d['plates']
        for p,j,o in K.TT:
            if p<2: a(t0+o,rv(buch((K.P1,K.P2)[p][j]-0,.60,1.6,5.),SMALL,.3,.9),.30)
        L=2.25; dd=T(L); o0=[o for p,j,o in K.TT if p==2]; lv=np.interp(dd,np.r_[0,np.repeat(np.array(o0)-o0[0],2)[1:]+np.tile([0,.05],5)[:9] if False else np.sort(np.r_[[x-o0[0] for x in o0],[x-o0[0]+.05 for x in o0]]),L-.12,L][1:] if False else [0,.05]+sum([[x-o0[0]-.001,x-o0[0]+.05] for x in o0[1:]],[])+[L-.15,L],[0,K.LOUDS[0]]+sum([[K.LOUDS[i],K.LOUDS[i+1]] for i in range(4)],[])+[K.LOUDS[4],0]); a(t0+o0[0],rv(fold(np.sin(2*np.pi*float(Hz(52))*dd)*(.5+1.7*lv))*lv,SMALL,.25,.9),.30); Q.append((t0-.35,t0+7.3))
    if n==5:
        t0=d['slow']+.02
        for i,m in enumerate(K.SQ): a(t0+.47*i,rv(buch(m-12,.46,1.5,3.6),SMALL,.25,.9),.30)
        a(W('hear')-.05+0,rv(buch(K.SQ[0]-12,.5,1.5,4.),SMALL,.25,.9),.20); Q.append((t0-.35,t0+3.85)); t0=d['fast']+.02; tu=d['fast']+4.5
        for i in range(72):
            m=K.SQ[i%8]; tt=t0+.1125*i; m=m+(78-m)*float(np.clip((tt-tu)/.35,0,1)) if i%8==3 else m; a(tt,buch(round(m)-12,.20,1.9+.8*(i%8==0),11.,14.),.30 if i%8==0 else .22)
        for b in np.arange(0,8.1,.45): a(t0+b,thud(58,16,1.),.34)
        Q.append((t0-.3,t0+8.2)); t0=d['rand']; N=np.random.default_rng(12).integers(52,88,22)
        for i,m in enumerate(N): a(t0+.15*i,rv(buch(int(m)-5,.32,2.4,10.,12.),SMALL,.35,.85),.26)
        Q.append((t0-.3,t0+3.5))
    if n==6:
        t0=d['carve']; L=4.4; dd=T(L); g=np.linspace(0,L,400); c=np.array([K.cut_at(t0+x) for x in g]); c=1.15*np.exp(np.log(60/1.15)*np.clip(np.log(c/1.15)/np.log((K.NS+.4)/1.15),0,1)); cc=np.interp(dd,g,c); f=82.41; y=sum(np.sin(2*np.pi*f*k*dd)/k/np.sqrt(1+(k/cc)**6) for k in range(1,75))*np.interp(dd,[0,.02,4.0,4.35],[0,1,1,0]); a(t0,y,.26); Q.append((t0-.3,t0+4.35)); t0=d['fold']; g=np.linspace(0,L,400); G=np.interp(dd,g,[K.fg(t0+x) for x in g]); y=fold(np.sin(2*np.pi*f*2*dd)*G)*np.interp(dd,[0,.05,4.0,4.35],[0,1,1,0]); a(t0,y,.27); Q.append((t0-.3,t0+4.35))
        t0=d['guess']; L=1.5; dd=T(L); e=np.interp(dd,[0,.02,1.25,1.5],[0,1,1,0]); n_=np.arange(1,40); A=sum(np.sin(2*np.pi*110*k*dd)/k/np.sqrt(1+(k/9)**4) for k in n_); Bf=lp(fold(np.sin(2*np.pi*110*dd)*2.55),5000); r=lambda x: x/np.sqrt((x**2).mean()); a(t0+.1,r(A)*e,.13); a(t0+1.95,r(Bf)*e,.13); Q.append((X('guess')+.6,W('It was')+.1))
    if n==7:
        t0=d['flat']+.05
        for i,m in enumerate(K.TUNE): L=.33; y=lp(saw(np.full(int(L*SR),float(Hz(m-12))),7000),2600); y[:48]*=np.linspace(0,1,48); y[-48:]*=np.linspace(1,0,48); a(t0+K.FT*i,y,.22)
        Q.append((t0-.3,t0+3.2)); t0=d['three']
        for j,(o,L) in enumerate(K.S3): L=min(L+.5,2.); dd=T(L); y=lp(saw(np.full(len(dd),float(Hz(52))),7000)+.6*saw(np.full(len(dd),float(Hz(52))*1.004),7000),2200)*K.E3(j,dd)*np.interp(dd,[0,L-.1,L],[1,1,0]); a(t0+o,rv(y,SMALL,.25,.9),.24)
        Q.append((t0-.3,t0+4.95)); t0=d['bongo']
        for i,(o,m) in enumerate(zip(K.BG,K.BN)):
            L=1.15 if i<2 else .5; dd=T(L); f=float(Hz(m-5)); w_=np.sin(2*np.pi*f*dd*(1)+.05*np.exp(-dd*30))
            y=fold(w_*2.6)*np.exp(-dd*3.2) if i==0 else fold(w_*(.62+2.*np.exp(-dd*(9 if i>1 else 6))))*np.exp(-dd*(3.6 if i<2 else 7.))
            a(t0+o,rv(fade(y,.002,.08),SMALL,.25,.9),.32); 
        Q.append((t0-.25,t0+4.7))
    if n==8:
        t0=d['lines']; TB=[1500,1100,1300,2000]
        for p in range(4):
            for r_ in range(p+1):
                for i in range(8): a(t0+1.78*p+.21*i,rv(moog(round(K.LN[r_][i]),.205 if r_!=1 else .22,TB[r_],2.2),SMALL,.22,.9),(.18,.22,.13,.10)[r_])
        Q.append((t0-.4,t0+7.0))
    if n==9:
        t0=d['ther']; a(t0,there(K.slow_,t0,5.3,lambda x:np.interp(x,[0,.25,4.7,5.2],[0,1,1,0])),.24); Q.append((t0-.5,t0+5.1)); b=W('sings')-.55; hf=lambda T_: .42+.30*math.sin((T_-W('You move'))*1.6); a(b,there(hf,b,2.4,lambda x:np.interp(x,[0,.4,1.6,2.35],[0,1,1,0])),.10)
    if n==10:
        t0=d['piano']
        for i,(o,N) in enumerate(K.PN):
            for m in N: a(t0+o,rv(pno(float(Hz(m)),2.2 if i<len(K.PN)-1 else 2.9),BIG,.25,.9),.20 if len(N)<3 else .15)
        L=2.6; dd=T(L); G=np.interp(dd,[0,.3,1.6,2.6],[.9,1.2,4.2,1.]); e=np.interp(dd,[0,.5,1.9,2.55],[0,1,1,0]); y=np.zeros((len(dd),2))
        for m,p in((40,0),(52,-.4),(59,.4),(64,-.6),(68,.6)): y+=st(fold(np.sin(2*np.pi*float(Hz(m))*dd*(1+.0007*p))*G),p)/2.4
        a(t0+K.PN[-1][0]+.05,rv(y*e[:,None],BIG,.4,.8),.20); Q.append((W('PIANO')+.2,t0+6.0)); e0=s.dur-10.6; b=e0-1.6; a(b,hum60(9.)*np.array(1.),.05); 
        d2=T(.34); dr=lambda f: np.sin(ph(f*(1+1.6*np.clip(d2/.085,0,1)**1.6)))*np.exp(-d2*30)*np.clip(d2/.002,0,1); a(s.dur-3.4,rv(dr(620),BIG,.7,1.),.30)
    return O,Q
def ev(n,s,X):
    """small sounds on what's on screen"""
    W=s.w; E=[]; a=lambda t,x,g,p=0.: E.append((t,x,g,p)); pop_=lambda t,k=0,g=.08,p=0.: a(t,blip(300+40*(k%4),640+90*(k%4),.10),g,p); note=lambda t,f,g=.05,p=0.: a(t,gliss(f),g,p); cut=lambda k,j=0,g=.55: a(X(k)-.12,wh(j),g)
    if n==2:
        pop_(W('ONE')-.08); cut('spk_close',1); a(X('spk_close'),hum60(X('spk_wide')-X('spk_close')),.016); pop_(W('110')-.05,1); [pop_(W('TUNE')-.45+.11*i,i,.045) for i in range(8)]; cut('setknob',2); [a(X('setknob')+.95*i+.05,fade(nz(.30,700,3800,i)*(np.sin(2*np.pi*17*T(.30))>0),.02,.05),.04) for i in range(int((X('razor')-X('setknob'))/.95))]; [a(X('razor')+c,snip(i),.26) for i,c in enumerate((.75,1.55,2.35,3.15)) if X('razor')+c<X('tapeplay')-.1]; cut('forever',3); [a(X('forever')+.35*i,tick(1500 if i%2 else 1250),.022,.5) for i in range(int((X('plugin')-X('forever'))/.35))]
        a(W('a way')+.55,clunk(1),.40,.3); a(W('a way')+.60,hum60(1.2),.03); cut('twowires',4); [a(W('how high')+.42*i,rv(lp(saw(np.full(int(.36*SR),110*2**(3*.0+[.35,.6,.9,.7,.45,.8][i])),5000),1500)*np.interp(T(.36),[0,.02,.30,.36],[0,1,1,0]),SMALL,.2,.9),.05,.4) for i in range(6) if W('how high')+.42*i<X('volts')-.3]
        [a(W(k,j)-.06,clunk(i),.16,-.6+.4*i) for i,(k,j) in enumerate((('zero',0),('one',4),('two',0),('three',0)))]; [note(W(k,j)-.05,440*2**(i*.5),.022,-.6+.4*i) for i,(k,j) in enumerate((('110',1),('220',0),('440',0),('880',0)))]; a(X('follow'),hum60(X('looseend')-X('follow')+3),.030); a(X('follow')-.05,wh(6,True,.14,1.6),.7); pop_(W('OTHER')-.05,2,.10)
    if n==3:
        [a(.3+.52*i,step(i),.10,-.5+.1*(i%10)) for i in range(12)]; pop_(W('theremins')-.05,1); cut('playing',1); a(X('slowday')+.2,fade(saw(np.full(int(2.6*SR),148.),3000)*(.4+.6*np.abs(np.sin(2*np.pi*.8*T(2.6)))),.3,.5),.010,.3); cut('walksin',2,.4); [a(X('walksin')+.1+.36*i,step(i+3),.16,.5) for i in range(6)]; a(X('napkin'),fade(nz(min(4.,X('build')-X('napkin')-.2),1800,6500,4)*(np.abs(np.sin(2*np.pi*2.3*T(min(4.,X('build')-X('napkin')-.2))))**.6),.1,.1),.028); [a(X('build')+.15+.13*i+.18,clunk(i),.20,-.4+.07*i) for i in range(12)]; cut('sick',3); [a(X('sick')+.5+.7*i,tape_(i),.022,(-1)**i*.4) for i in range(6)]
        a(W('LIGHT')-.1,tick(900),.2,-.5); a(W('spinning')-.1,fade(nz(X('buildwheel')-W('spinning'),200,1400,6)*(.5+.5*np.sin(2*np.pi*4.3*T(X('buildwheel')-W('spinning')))),.3,.2),.020); a(W('sound')-.1,fade(np.sin(2*np.pi*196*T(X('buildwheel')-W('sound')))*(.5+.5*np.sign(np.sin(2*np.pi*4.3*T(X('buildwheel')-W('sound'))))),.05,.2),.035,.5); pop_(W('somebody')-.05); a(X('buildwheel')+.2,fade(nz(2.2,900,4000,8)*np.abs(np.sin(2*np.pi*3*T(2.2)))**2,.1,.2),.02); a(W('wheel',1)+.70,clunk(2),.55,.5); a(W('wheel',1)+.74,ding(740,1.,9.),.05,.5); a(W('DIFFERENT')+.12,clunk(0),.35,-.1); a(W('five')-.1,paper(2),.14); [a(W('five')-.1+.1*i,paper(i+3),.09,-.4+.2*i) for i in range(5)]; a(W('starts')-.1,wh(5),.7); a(W('starts')+.15,clunk(1),.4); note(W('about')-.1,659.26,.03) if False else None; [tick_ for tick_ in ()]; cut('miles',6); pop_(W('hundred')-.1,1,.09); note(W('SAME')-.1,493.88,.06); note(W('SAME')-.02,659.26,.05); a(X('samewire'),hum60(3.),.022)
    if n==4:
        a(0,hum60(X('skip')),.022); pop_(W('what')-.1); cut('skip',1); a(W('SKIP')-.05,clunk(1),.40,.3); a(W('SKIP')+.02,clunk(2),.35,.3); cut('puton',2,.4); a(W('ON')-.45,fade(nz(.5,300,1800,3),.05,.05),.06,-.2); a(W('ON')+.03,clunk(0),.55)
        r=np.random.default_rng(11); pp=r.permutation(12); [a(W('writing')-.45+.30*i+(.12 if i%3==1 else 0),rv(pno(float(Hz(62+int(k))),1.2),SMALL,.35,.8),.075,-.5+.09*k) for i,k in enumerate(pp)]; a(W('takes')-.15,fade(nz(1.0,250,1500,7),.1,.2),.05,-.2); a(W('takes')+.9,clunk(1),.35,.4); T3=np.linspace(W('and twelve'),W('ONE volt')+.05,12); a(W('Every')+.65,rv(moog(61,.25),SMALL,.2,.9),.055); [a(x,rv(moog(61+i,.16),SMALL,.2,.9),.050) for i,x in enumerate(T3)]; note(W('ONE volt')+.05,1318.5,.03,.4)
        a(W("WON'T")-.10,thud(62,11,1.,3),.55); a(W("WON'T")-.08,rv(sum(pno(f,1.2) for f in(233.1,277.2,329.6)),SMALL,.4,.7),.06); [a(W('throw')-.2+.21*i,swsh,.35,(-1)**i*.5) for i,swsh in enumerate([whoosh(.16,900,2200,.07,k) for k in range(16)])]; pop_(W('DICTATORIAL')-.05,1); [a(W('picked')-.25+.085*i,clunk(i),.26,-.4+.1*i) for i in range(8)]; cut('platesh',4); a(W('touch,')-.02,rv(buch(64,.5,1.4,5.),SMALL,.3,.9),.12); a(W('normal'),rv(buch(68,.5,1.4,5.),SMALL,.3,.9),.10); a(W('between')-.45,rv(buch(69.5,.5,1.4,5.),SMALL,.3,.9),.10); a(W('LOUD')-.1,rv(np.sin(2*np.pi*165*T(.9))*np.interp(T(.9),[0,.8,.9],[.1,1,0]),SMALL,.3,.9),.08)
        pn=[64,66,68,71,73,71,68,66]; [a(X('myth')+.15+.31*i,rv(pno(float(Hz(pn[i%8]-(12 if i%4==0 else 0))),.9),SMALL,.4,.6),.040,.1) for i in range(int((W('hated')-X('myth')+.4)/.31))]; a(W('hated')+.60,paper(5),.14); a(W('hated')+1.05,paper(6),.12); [a(W('hated')+1.7+.31*i,rv(pno(float(Hz(pn[i%8])),.9),SMALL,.4,.6),.034,.1) for i in range(int(max(0,(s.dur-1.2-W('hated')-1.7)/.31)))]
    if n==5:
        a(0,hum60(W('OFF')+.3),.026); a(W('OFF')-.05,wh(1,True,.13,.7),.7); a(W('OFF')+.72,clunk(1),.40,.3); a(W('OFF')+.76,hum60(1.),.03); L0=W('light')-.10; [a(L0+.21*i,tick(1100+40*(i%16)),.045,-.6+.08*(i%16)) for i in range(int((X('eight')-L0)/.21))]; pop_(W('voltage')-.15); A=W('save')-.35; [a(A+.135*i+.50,rv(ding(1900+90*(i%5),1.,16.),SMALL,.2,.9),.055,-.2+.03*i) for i in range(16)]; be=W('end',1); [a(be-.05-.30*(7-j),tick(1000+60*j),.05,-.5+.14*j) for j in range(1,8)]; a(W('BACK')-.1,wh(3,False),.8); sp=W('speed'); [a(sp+x,tick(1200),.05) for x in np.cumsum(np.linspace(.30,.11,12)) if sp+x<s.d['fast']-.4]; pop_(W('SEQUENCER')-.05); cut('random_',4); a(W('random')-.30,fade(nz(.4,250,1500,3),.05,.1),.09); [a(W('random')+.15+.435*i,rv(ding(420+70*(i%3),1.,28.),SMALL,.2,.9)+.0,.10,-.4) for i in range(int((s.d['rand']-W('random'))/.435))]; [a(W('three')-.35+.17*i+.24,clunk(i),.42,-.4+.4*i) for i in range(3)]; [a(W('TAPE',1)-.45+.36*i,tape_(i),.075,.1) for i in range(7)]; a(W('piano')-.05,clunk(1),.42,-.5); a(W('DICE')-.05,clunk(2),.42,.5)
    if n==6:
        [note(W(k)-.02,f,.04) for k,f in(('more',415.3),('how high',493.88),('high',659.26))]; pop_(W('flute')-.1,0,.08,-.5); pop_(W('trumpet')-.1,2,.08,.5)
        d=T(1.3); fl=(np.sin(2*np.pi*329.63*d+.02*np.sin(2*np.pi*5*d))+.24*np.sin(4*np.pi*329.63*d)+.06*nz(1.3,1500,5000,2))*np.interp(d,[0,.12,1.0,1.3],[0,1,1,0]); tr=sum(np.sin(2*np.pi*329.63*k*d+.03*np.sin(2*np.pi*5.5*d))*g for k,g in enumerate((1.,.72,.55,.44,.36,.28,.20,.14,.10),1))*np.interp(d,[0,.04,1.0,1.3],[0,1,.9,0]); a(W('flute')+.25,rv(fl,BIG,.35,.8),.055,-.5); a(W('trumpet')+.25,rv(tr,BIG,.35,.8),.030,.5); pop_(W('same one')-.1,1); a(W('stack')-.25,wh(2,False,.14,.9),.7); [note(W(k)-.1,164.81*(i+1),.05,.3) for i,k in enumerate(('main one','twice','three times','four times'))]
        [a(W('usually')-.3+.09*i,clunk(i%3),.22,-.3) for i in range(10)]; [pop_(W('quieter',1)-.6+.28*i,i,.05,.3) for i in range(4)]; a(W('shaves')-.4,wh(5,True,.10,.4),.8,.3); a(W('shaves'),fade(nz(1.4,1200,5200,6)*(.5+.5*np.sin(2*np.pi*9*T(1.4))),.05,.2),.045,-.2); cut('fold',3); a(W('ceiling')-.45,rv(ding(1568,1.,4.),SMALL,.3,.8),.05); a(W('push it')-.1,fade(np.sin(2*np.pi*110*T(1.2))*np.linspace(.2,1.,int(1.2*SR)),.1,.2),.05)
        pop_(W("here's"),0,.07,-.4); pop_(W('both ways')-.2,2,.07,.4); pop_(s.d['guess']+3.6,1,.07); A=W('second')-.15; note(A,659.26,.07,.4); note(A+.08,830.6,.05,.4); [a(A+.05+.07*i,tick(700+60*i),.05) for i in range(9)]; cut('coffee',4); a(W('take that')-.30,rv(ding(1200,1.,14.),SMALL,.3,.9),.05,.5); a(W('take that')-.15,fade(lp(nz(1.6,150,1800,8),1400)*(.6+.4*np.sin(2*np.pi*7*T(1.6))),.05,.6),.07,.3); pop_(W('had the plain')+.3,0,.08,-.4); pop_(W('filters')-.25,2,.08,.4)
    if n==7:
        a(.2,hum60(3.),.018); a(W('switches')+.0,tick(800),.25); L=max(.2,W('off')-W('switches on')); a(W('switches on')-.05,fade(lp(saw(np.full(int(L*SR),164.81),5000),2200),.001,.001),.07); a(W('off')-.05,tick(600),.25); a(W('bite')-.2,fade(nz(.55,1500,6000,3),.02,.1),.07,-.4); a(W('fades')-.2,fade(nz(.55,1500,6000,4),.02,.1),.07,.4); d=T(.7); a(W('trumpet')+.05,rv(sum(np.sin(2*np.pi*329.63*k*d)*g for k,g in enumerate((1.,.72,.55,.44,.36,.28,.2),1))*np.interp(d,[0,.03,.12,.55,.7],[0,1,.7,.65,0]),BIG,.3,.8),.030,-.4); a(W('piano note')+.0,rv(pno(329.63,1.6),SMALL,.4,.8),.10,.4)
        a(X('store')+.05,rv(ding(2093,1.,5.)+.7*np.roll(ding(2637,1.,5.),int(.12*SR)),SMALL,.4,.8),.035,.5); c=(W('35') if '35' in s.key else W('cents')-.35)-.25; [a(c+.26+.16*i,rv(ding(2700+500*i,1.,12.),SMALL,.2,.9),.08,.3) for i in range(2)]; a(W('press it')-.05,tick(1300),.25,-.4); L=2.0; d=T(L); a(W('press it'),rv(lp(saw(np.full(len(d),164.81),5000),1600)*np.interp(d,[0,max(.2,W('rise')-W('press it')+.35),max(.5,W('fall')-W('press it')+.05),L],[0,1,1,0]),SMALL,.3,.9),.045); cut('vactrol',5); a(W('inside')-.2,fade(nz(.6,200,1300,5),.05,.1),.08); [a(b,tick(1800),.12,-.4) for b in(W('tiny light')+.1,W('blinks')-.05,W('takes a moment')-.9)]; [a(b,rv(buch(52,1.6,1.6,2.),SMALL,.3,.9),.11,.4) for b in(W('blinks')-.05,W('takes a moment')-.9)]
        dr=lambda: rv(thud(96,7,1.,4)+.5*np.pad(nz(.18,900,7000,3)*np.exp(-T(.18)*22),(0,int(.22*SR)-int(.18*SR))),SMALL,.5,.9); a(W('drum does')-.1,dr(),.38,-.3); a(W('hit it')-.05,dr(),.45,-.3); pop_(W('only gets')-.2,0,.07); pop_(W('does both')-.1,1,.07)
    if n==8:
        a(0,fade(nz(X('photo'),200,1300,3),1.,.6),.010); O_=W('people start')-.3; [a(O_-.4+.22*i,step(i),.10,-.6+.1*(i%12)) for i in range(12)]; [a(O_+1.4+.16*i,paper(i),.085) for i in range(12) if O_+1.4+.16*i<X('photo')+.3]; cut('photo',1); a(W('PICTURES')-.1,tick(2600)+.0,.35,-.3); a(W('PICTURES')-.07,fade(nz(.25,2500,9000,4)*np.exp(-T(.25)*14),.001,.05),.14,-.3); pop_(W('always')-.1,0,.08,-.4); a(W('playing')-.25,clunk(1),.25,.4); [note(W('making music')-.1+.09*i,f,.04,.4) for i,f in enumerate((329.63,415.3,493.88))]
        cut('wall',2); [a(W('ONE')-.1+.16*i,rv(moog(m,.15,1500),SMALL,.2,.9),.045,-.4+.1*i) for i,m in enumerate((64,71,68,73,71,66,68,64))]; [a(W('line by line')-.35+.55*r+.06*i,clunk(i),.10,-.4+.1*i) for r in range(3) for i in range(8)]; h=W('THOUSAND')-1.6; [a(h+.13*i,paper(i),.08,-.6) for i in range(12)]; pop_(W('THOUSAND')-.1); note(W('million')-.2,659.26,.06); note(W('million')-.1,987.77,.045); A=W('INTO')-.35; a(A,wh(4,False,.15,.35),.9); a(A+.30,clunk(0),.5); [a(X('walkin')+.10+.35*i,step(i),.18,-.5+.12*i) for i in range(int((X('midi')-X('walkin')-.4)/.35))]; a(X('walkin')+.5*(X('midi')-X('walkin')),rv(ding(2093,1.,5.),SMALL,.4,.8),.04,.4); cut('midi',3); a(W('agree')+.35,clunk(1),.3); pop_(W('MIDI')-.1,1,.09); a(W('play a note'),rv(moog(60,.5),SMALL,.2,.9),.09,-.5); a(W('sends')-.15,wh(6,True,.13,1.1),.7); a(W('sends')+.95,rv(moog(60,.5,2600),SMALL,.2,.9),.08,.5) if W('sends')+.95<X('letter') else None; a(X('letter')+.05,paper(3),.16); a(W('number')-.1,clunk(1),.22); a(W('went down')-.1,clunk(2),.28); [note(W("That's")-.05+.17*j,float(Hz(m)),.028,-.4+.1*j) for j,m in enumerate((64,71,68,73,71,66,68,64))]
    if n==9:
        [a(.1+.48*i,step(i),.16,(-.7+.18*i)*(1 if i%2 else -1)) for i in range(6)]; a(X('looked'),fade(nz(X('heard')-X('looked'),200,1300,3),.4,.6),.010); a(W('looked')-.25,wh(1),.6); pop_(W('puts')-.1,2,.09); pop_(W('Moog')-.25,1,.07,.3); [a(W('IGNORED')-.1+i*(W('years')+.15-W('IGNORED')+.1)/10,tick(1300),.10) for i in range(11)]; [a(W('got to')-.3+.25*i,step(i),.14) for i in range(3)]; note(W('got to')+.75,493.88,.05); note(W('got to')+.83,659.26,.045); br=X('lineup'); L=X('ther')-br; a(br,fade(nz(L,300,2200,5)*(.7+.3*np.sin(2*np.pi*.3*T(L))),.6,.6),.006); [a(br+.6+1.3*i,blip(3100+200*(i%3),3500,.08),.02,(-1)**i*.7) for i in range(int(L/1.3))]; pop_(W('1991')-.1,0,.07); pop_(W("Moog's")-.05,1,.08,-.3); pop_(W('Buchla',1)-.1,2,.08,.3); pop_(W('95')-.1,0,.07); pop_(W('1920')-.1,1,.07,-.4); a(W('NOTHING')-.25,wh(7,True,.11,1.5),.6)
    if n==10:
        a(W('something')-1.4,clunk(1),.3); a(W('something')-1.3,fade(nz(.6,200,1300,3),.1,.1),.06); pop_(W('2003')-.1); a(W('TOGETHER')-.3,rv(ding(880,1.,3.),BIG,.4,.7),.03); cut('twonames',2); pop_(W('designed')-.2,1,.08,.5); pop_(W("Moog's")-.15,2,.08,-.5); a(W('infrared')-.6,rv(np.sin(ph(np.geomspace(300,1200,int(.6*SR))))*np.interp(T(.6),[0,.1,.6],[0,1,0]),SMALL,.3,.8),.04); L=X('onpiano')-W('electronic')+.1; d=T(max(.5,L)); a(W('electronic')-.35,rv(fold(np.sin(2*np.pi*164.81*d)*(1.2+1.4*(.5+.5*np.sin(2*np.pi*.8*d))))*np.interp(d,[0,.3,d[-1]-.3,d[-1]],[0,1,1,0]),SMALL,.3,.8),.045); a(W('PIANO')-.22,clunk(0),.42); a(W('PIANO')-.20,rv(sum(pno(float(Hz(m)),1.4) for m in(40,52,59)),BIG,.4,.6),.030); b=W('But the')-.1; [a(b+.115*i,tick(900-18*i),.10,-.6+.06*i) for i in range(20)]; a(W('over the keys')-.05,thud(60,14,1.,3),.40); cut('whatsleft',3); d=T(1.6); a(W('any')-.6,rv(fold(np.sin(2*np.pi*110*d)*(1.2+2.2*(.5+.5*np.sin(2*np.pi*1.2*d))))*np.interp(d,[0,.4,1.2,1.6],[0,1,1,0]),SMALL,.3,.8),.045); a(W('a wire')-.3,hum60(s.dur-W('a wire')-2.),.028); pop_(W('What would')-.05,2,.08)
    return E
FXG={}; DG={}
def scene(n):
    s=S4(n); K=importlib.import_module(f'k{n}'); SH=K.SH; ts={}; [ts.setdefault(f.__name__,t) for t,f in SH]; X=lambda k: ts[k]; N=int((s.dur+TAIL)*SR); t=np.arange(N)/SR; v=np.zeros(N)
    for f,a,b,at in s.chunks:
        if f is None: continue
        x,_=sf.read(f); x=x if x.ndim==1 else x.mean(1); x=x.copy(); k=int(.004*SR); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); i=int(at*SR); v[i:i+len(x)]+=x[:N-i]
    v=hp(v,75) if v.any() else v; v=np.tanh(v*1.6)/1.6+bp(v,2500,6000)*.10; vo=st(v); fx=np.zeros((N,2)); dem=np.zeros((N,2))
    def put(o,t0,x,g,p=0.):
        x=np.asarray(x); x=st(x,p) if x.ndim==1 else x*np.array([1-p*.5,1+p*.5]); i=int(t0*SR)
        if i<0: x=x[-i:]; i=0
        k=min(len(x),N-i); 
        if k>0: o[i:i+k]+=x[:k]*g
    for t0,x,g,p in ev(n,s,X): put(fx,t0,x,g*FXG.get(n,1.2),p)
    O,Q=demos(n,s,X,K)
    for t0,x,g in O: put(dem,t0,x,g*DG.get(n,1.))
    c0=[(q0+q1)/2 for q0,q1 in Q]; gs=[10**((-17.4-M.integrated_loudness(dem[int((q0+.3)*SR):int(q1*SR)]))/20) for q0,q1 in Q]
    e_=sum([[q0,q1+.4] for q0,q1 in Q],[]); dem*=I(t,e_,sum([[g_,g_] for g_ in gs],[]))[:,None]
    mu=np.zeros((N,2)); 
    for so,a,x0,y0,tr,fi,fo in cues(n,s,X):
        need=int((y0-x0)*SR); f=f'{INST}{so}.wav'
        if not os.path.exists(f): print('NO SONG',so); continue
        x,_=sf.read(f,start=int(a*SR),frames=need,always_2d=True)
        if len(x)<need-SR//10: print('SHORT',n,so,'by %.1f s'%((need-len(x))/SR))
        x=hp(x,42); r=np.sqrt(uniform_filter1d((x**2).mean(1),min(3*SR,len(x)))); ref=np.sqrt((x**2).mean()); x*=(10**((-27.+tr)/20)/np.maximum(r**.6*ref**.4,1e-3))[:,None]; f1,f2=max(int(fi*SR),96),max(int(fo*SR),96); x[:f1]*=np.sin(np.linspace(0,np.pi/2,f1))[:,None]; x[-f2:]*=np.cos(np.linspace(0,np.pi/2,f2))[:,None]; i=int(x0*SR); k=min(len(x),N-i); mu[i:i+k]+=x[:k]
    g=np.ones(N)
    for a,b in Q: g=np.minimum(g,I(t,[a-.45,a+.05,b,b+.55],[1,.045,.045,1]))
    av=np.abs(v); env=np.clip(lp(av,4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mid=bp(mu,900,4500,1); mu=(mu*(1-.36*hold)[:,None]-mid*(.30*hold)[:,None])*g[:,None]; fx*=(1-.25*env)[:,None]
    return s,X,v,vo,fx,dem,mu,Q
def limit(o,c=.86): p=np.abs(resample_poly(o,2,1,axis=0)).max(1); p=np.maximum(p[::2],p[1::2])[:len(o)]; g=np.minimum(1,c/np.maximum(p,1e-6)); return o*uniform_filter1d(minimum_filter1d(g,960),960)[:,None]
if __name__=='__main__':
    db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7)
    for n in map(int,sys.argv[1:]):
        s,X,v,vo,fx,dem,mu,Q=scene(n); o=vo+fx+dem+mu; n1=int(s.dur*SR); act=uniform_filter1d((np.abs(v)>.01).astype(float),SR//10)>.3; G=1.
        for _ in range(3): y=limit(o*G); G*=10**((-15.5-M.integrated_loudness(y[:n1]))/20)
        z=limit(o*G); sf.write(f'out/k4_{n}.wav',np.clip(z,-.89,.89),SR,subtype='PCM_24'); [sf.write(f'out/k4_{n}_{k}.wav',(y*G).astype('f4'),SR,subtype='FLOAT') for k,y in(('voice',vo),('fx',fx),('demo',dem),('music',mu))]
        a=act.copy(); a[n1:]=False; b=~act; b[n1:]=False; print(n,'LUFS %.1f peak %.2f gain %.1f | under voice: voice %.1f music %.1f fx %.1f | gaps: music %.1f fx %.1f'%(M.integrated_loudness(z[:n1]),np.abs(z).max(),20*np.log10(G),db(vo[a]*G) if a.any() else 0,db(mu[a]*G) if a.any() else 0,db(fx[a]*G) if a.any() else 0,db(mu[b]*G),db(fx[b]*G)),flush=True)
        for q0,q1 in Q: c=slice(int((q0+.35)*SR),int(q1*SR)); k=z[c]; print('   demo %.1f-%.1f  %.1f dB rms, %.1f LUFS, music there %.1f'%(q0,q1,db(k),M.integrated_loudness(k) if q1-q0>1 else 0,db(mu[c]*G)))
