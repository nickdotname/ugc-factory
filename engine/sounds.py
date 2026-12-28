"""Instruments and small sounds made from waves, on top of synth.py (rooms, voices, whooshes). `from sounds import *`"""
from synth import *
I=np.interp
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
wh=lambda k=0,up=True,g=.15,L=.45: whoosh(L,300 if up else 1700,1700 if up else 300,g,k)
paper=lambda s=0: fade(nz(.22,1500,9000,s)*np.exp(-T(.22)*14),.004,.02)
step=lambda s=0: fade(lp(nz(.12,80,900,s),700)*np.exp(-T(.12)*40),.002,.02)
snip=lambda k=0: fade(nz(.07,2500,9500,k)*np.exp(-T(.07)*55)+.5*np.roll(nz(.07,3000,9000,k+9)*np.exp(-T(.07)*80),int(.025*SR)),.001,.01)
clunk=lambda k=0: thud(110+12*(k%3),30,.8,k)
tape_=lambda k=0: fade(nz(.34,900,6500,k)*np.linspace(.4,1.,int(.34*SR))*(.6+.4*np.sin(2*np.pi*46*T(.34))),.02,.02)
gliss=lambda f,k=0: rv(ding(f,1.,4.),SMALL,.4,.8)
hum60=lambda L: st((np.sin(2*np.pi*60*T(L))+.6*np.sin(2*np.pi*120*T(L))+.2*np.sin(2*np.pi*180*T(L)))*np.interp(T(L),[0,.4,L-.4,L],[0,1,1,0]))
