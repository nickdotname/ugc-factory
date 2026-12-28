"""shortmix.py NAME: the sound of one Short: Drew's recording, the demos and small sounds from the long video, and one Close Quarters song without vocals"""
import sys,numpy as np,soundfile as sf,re
from synth import *
import mix; from mix import M,limit,db,INST,SRC,dec
from short import Cut
from scipy.ndimage import uniform_filter1d,minimum_filter1d
D='voice/'; name=sys.argv[1]; cut=Cut(name); N=int(round(cut.N/24*SR)); L={k:np.zeros((N,2)) for k in('vo','dm','fx','mu')}
rd=lambda f: sf.read(f,always_2d=True)[0]
_c={}
def layer(n,k):
    if (n,k) not in _c:
        if n==1:
            if k=='vo': x=hp(rd(D+'scene-01.wav')[:,0],75); x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.115; x=np.tanh(x*1.6)/1.6+bp(x,2500,6000)*.10; o=st(x); c=np.zeros_like(x); c[:int(43.6*SR)]=x[:int(43.6*SR)]; y=o+rv(c,CAVE,.10)[:len(o)]
            elif k=='dm': y=rd(D+'scene-01-layers/shouts.wav')*1.15
            else: y=rd(D+'scene-01-layers/sfx.wav')*.95
        else: y=rd(f'out/a_{n:02d}_{k}.wav')
        _c[n,k]=y
    return _c[n,k]
def lay(k,x,t,g=1.): i=int(round(t*SR)); x=x[:max(0,N-i)]; L[k][i:i+len(x)]+=x*g
for q in cut.seg:
    ln=q['b']-q['a']
    for k in('vo','dm','fx'):
        X=layer(q['n'],k); a,b=int(q['a']*SR),int(q['b']*SR); tail=0
        if k=='dm' and q.get('ring'): tail=int(q['ring']*SR)
        if k=='fx' and q.get('nofx'): continue
        
        x=X[a:b+tail].copy(); f=int(.02*SR); x[:f]*=np.linspace(0,1,f)[:,None]; g=max(f,tail) if k=='dm' else int(.045*SR); x[-g:]*=(np.linspace(1,0,g)**(2 if tail and k=='dm' else 1))[:,None]; lay(k,x,q['t0'])
S_=cut.seg
WB=SRC+'wont-be-the-same-again.ogg'; 
def bars(f,o,bpm,b0,b1): return f,o+b0*240/bpm,(b1-b0)*240/bpm      # song, start, length of the loop
def bed(f,a,ln,x,y,tr=0,fi=.25,fo=.30):
    """a stretch of song from a, going round after ln seconds on the bar, between x and y"""
    w=mix.song(f); n=int((y-x)*SR); p=int(ln*SR); i=int(a*SR); o=np.zeros((n+SR,2)); j=0; xf=int(.012*SR)
    while j<n: s_=w[i-(xf if j else 0):i+p+xf].copy(); s_[:xf]*=np.sin(np.linspace(0,np.pi/2,xf))[:,None]; s_[-xf:]*=np.cos(np.linspace(0,np.pi/2,xf))[:,None]; k=j-(xf if j else 0); m=min(len(s_),len(o)-k); o[k:k+m]+=s_[:m]; j+=p
    o=o[:n]; r=np.sqrt(uniform_filter1d((o**2).mean(1),min(4*SR,n))); ref=np.sqrt((o**2).mean()); o*=(10**((-28.5+tr)/20)/np.maximum((r*ref)**.5,1e-3))[:,None]; lay('mu',fade(o,fi,fo),x)
if name=='cave': 
    drop=.2086+16*240/140; a=S_[3]['t0']-.1; b=S_[5]['t1']-.05; bed(WB,drop-(b-a),1e3,a,b,.5,.4,.12)
if name=='clap':
    f,a,ln=bars(INST+'myth-of-sisyphus.wav',1.436,136.77,0,12); g=S_[2]['t0']+30.487-S_[2]['a']-.3; h=S_[2]['t0']+36.087-S_[2]['a']-.15; bed(f,a,ln,0.,g); bed(f,a+4*240/136.77,8*240/136.77,h,cut.dur,0,.25,.5)
if name=='cushions':
    f,a,ln=bars(INST+'subway-maintenance.wav',.116,90,1,8); bed(f,a,ln,0.,S_[4]['t0']-.1); bed(f,a+2*240/90,5*240/90,S_[6]['t0']-.05,cut.dur,0,.25,.5)
if name=='bathroom':
    f,a,ln=bars(INST+'talk.wav',1.351,122,0,11); bed(f,a,ln,S_[1]['t0']-.1,S_[4]['t0']-.1)
if name=='balloon':
    f,a,ln=bars(INST+'fixation.wav',8.145,120.19,0,7); bed(f,a,ln,0.,S_[3]['t0']-.3); bed(f,a,ln,S_[4]['t0']-.1,S_[5]['t0']-.1)
    y=layer(10,'dm')[int(.5*SR):int(12.5*SR)].copy(); t=S_[5]['t0']-.1; y=y[:N-int(t*SR)]; e=np.ones(len(y)); w=int(1.1*SR); e[-w:]=np.linspace(1,0,w)**1.5; lay('dm',y*e[:,None],t,1.25)
v=np.abs(L['vo']).max(1); env=np.clip(lp(v,4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mu=L['mu']; mid=bp(mu,900,4500,1); L['mu']=mu*(1-.36*hold)[:,None]-mid*(.25*hold)[:,None]; L['fx']*=(1-.25*env)[:,None]
o=sum(L.values()); G=1.
for _ in range(5): y=limit(o*G,.84); G*=10**((-14.5-M.integrated_loudness(y))/20)
z=limit(o*G,.84); z[:int(.004*SR)]*=np.linspace(0,1,int(.004*SR))[:,None]; w=int(.12*SR); z[-w:]*=np.linspace(1,0,w)[:,None]
sf.write(f'out/short_{name}.wav',z,SR,subtype='PCM_24'); [sf.write(f'out/short_{name}_{k}.wav',(x*G).astype('f4'),SR,subtype='FLOAT') for k,x in L.items()]
act=uniform_filter1d((v>.01).astype(float),SR//10)>.3; mo=uniform_filter1d((np.abs(L['mu']).max(1)>.001).astype(float),SR//4)>.9; k=act&mo
print(name,round(cut.dur,2),'s LUFS %.1f peak %.2f'%(M.integrated_loudness(z),np.abs(z).max()),'music under voice %.1f dB'%(db(L['mu'][k])-db(L['vo'][k])),'limiter max cut dB',round(20*np.log10(np.abs(o*G).max()/.84),1))
