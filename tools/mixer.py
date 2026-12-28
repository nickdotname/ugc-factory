"""The sound of a scene: Drew, demos, small sounds and songs, at the loudness YouTube likes. What is in it comes from videos/VIDEO/sound.py:
  cues(n,s,X)     [(song, second in the song, from, to, trim in dB, fade in, fade out)]
  demos(n,s,X,K)  [(time, sound, gain)], [(from, to)]   the second list is when the music steps aside
  small(n,s,X)    [(time, sound, gain, left -1 .. right 1)]
s is the clock, X('shot_name') when a shot starts, K the scene's own module. Songs come from songs/ (make.py songs)."""
import sys,os,importlib,numpy as np,soundfile as sf,pyloudnorm as pyln
import video; V=sys.argv[1]; video.use(V)
from paths import SONGS
from sounds import *
from clock import S
from scipy.ndimage import minimum_filter1d,uniform_filter1d
import importlib.util; _s=importlib.util.spec_from_file_location('video_sound',os.path.join(video.folder(),'sound.py')); H=importlib.util.module_from_spec(_s); _s.loader.exec_module(H)
M=pyln.Meter(SR); TAIL=6.; db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7)
def loud(x):
    if len(x)<.5*SR: return -99.
    v=M.integrated_loudness(x); return v if np.isfinite(v) else -99.
def limit(o,c=.86): p=np.abs(resample_poly(o,2,1,axis=0)).max(1); p=np.maximum(p[::2],p[1::2])[:len(o)]; g=np.minimum(1,c/np.maximum(p,1e-6)); return o*uniform_filter1d(minimum_filter1d(g,960),960)[:,None]
def scene(n):
    s=S(n); K=importlib.import_module(f's{n}'); ts={}; [ts.setdefault(f.__name__,t) for t,f in K.SCENE.shots]; X=lambda k: ts[k]; N=int((s.dur+TAIL)*SR); t=np.arange(N)/SR; v=np.zeros(N); fx=np.zeros((N,2)); dem=np.zeros((N,2)); mu=np.zeros((N,2))
    def put(o,t0,x,g,p=0.):
        x=np.asarray(x); x=st(x,p) if x.ndim==1 else x*np.array([1-p*.5,1+p*.5]); i=int(t0*SR)
        if i<0: x=x[-i:]; i=0
        k=min(len(x),N-i)
        if k>0: o[i:i+k]+=x[:k]*g
    for f,a,b,at in s.chunks:
        if f is None: continue
        x,_=sf.read(f,start=int(a*SR),stop=int(b*SR)); x=x.copy(); k=int(.004*SR); x[:k]*=np.linspace(0,1,k); x[-k:]*=np.linspace(1,0,k); i=int(at*SR); v[i:i+len(x)]+=x[:N-i]
    if v.any(): v=hp(v,75); v=np.tanh(v*1.6)/1.6+bp(v,2500,6000)*.10
    for q in H.small(n,s,X): put(fx,q[0],q[1],q[2]*1.2,q[3] if len(q)>3 else 0.)
    O,Q=H.demos(n,s,X,K); [put(dem,*q) for q in O]
    if Q:                                            # every demo as loud as the voice
        gs=[10**(np.clip(-17.4-loud(dem[int(a*SR):int(b*SR)]),-30,30)/20) if np.abs(dem[int(a*SR):int(b*SR)]).max()>1e-5 else 1. for a,b in Q]; dem*=np.interp(t,sum([[a,b+.4] for a,b in Q],[]),sum([[g,g] for g in gs],[]))[:,None]
    for so,a,x0,x1,tr,fi,fo in H.cues(n,s,X):
        f=os.path.join(SONGS,so+'.wav'); need=int((x1-x0)*SR)
        if not os.path.exists(f): print(f'NO SONG {so}: run make.py songs {so}'); continue
        x,_=sf.read(f,start=int(a*SR),frames=need,always_2d=True)
        if len(x)<need-SR//10: print(f'{so} ends {(need-len(x))/SR:.1f} s too early in scene {n}')
        x=hp(x,42); r=np.sqrt(uniform_filter1d((x**2).mean(1),min(3*SR,len(x)))); x*=(10**((-27.+tr)/20)/np.maximum(r**.6*np.sqrt((x**2).mean())**.4,1e-3))[:,None]; f1,f2=max(int(fi*SR),96),max(int(fo*SR),96); x[:f1]*=np.sin(np.linspace(0,np.pi/2,f1))[:,None]; x[-f2:]*=np.cos(np.linspace(0,np.pi/2,f2))[:,None]; put(mu,x0,x,1.)
    g=np.ones(N)
    for a,b in Q: g=np.minimum(g,np.interp(t,[a-.45,a+.05,b,b+.55],[1,.045,.045,1]))
    env=np.clip(lp(np.abs(v),4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mid=bp(mu,900,4500,1); mu=(mu*(1-.36*hold)[:,None]-mid*(.30*hold)[:,None])*g[:,None]; fx*=(1-.25*env)[:,None]; return s,v,st(v),fx,dem,mu,Q
if __name__=='__main__':
    for n in map(int,sys.argv[2:]):
        s,v,vo,fx,dem,mu,Q=scene(n); o=vo+fx+dem+mu; n1=int(s.dur*SR); G=1.
        for _ in range(3): y=limit(o*G); G*=10**(np.clip(-15.5-loud(y[:n1]),-30,30)/20)
        z=np.clip(limit(o*G),-.89,.89); sf.write(video.build(f'sound_{n}.wav'),z,SR,subtype='PCM_24'); act=uniform_filter1d((np.abs(v)>.01).astype(float),SR//10)>.3; a=act.copy(); a[n1:]=False
        print(f'scene {n}: {loud(z[:n1]):.1f} LUFS, peak {np.abs(z).max():.2f}',f'| while Drew talks: music {db(mu[a])-db(vo[a]):.0f} dB, small sounds {db(fx[a])-db(vo[a]):.0f} dB next to Drew' if a.any() else '| no voice yet',flush=True)
        for a,b in Q: c=slice(int(a*SR),int(b*SR)); print(f'   demo {a:.1f}-{b:.1f}: {loud(z[c]):.1f} LUFS')
