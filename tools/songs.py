"""Close Quarters songs with the singing taken out. The band's own vocal split (a small file next to every master in ugc-factory) tells which parts are voice, and those are turned down in the full stereo master.
songs.py [SONG ...]   without a name: every released song that is there"""
import sys,os,subprocess,tempfile,numpy as np,soundfile as sf
from scipy.signal import stft,istft
from scipy.ndimage import uniform_filter,uniform_filter1d
from numpy.fft import rfft,irfft
from paths import SONGS
from repo import fetch,read,names
SR=48000; os.makedirs(SONGS,exist_ok=True)
def dec(f,ch):
    x=np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-v','error','-i',f,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'f4'); return x.reshape(-1,ch)
def clean(s,R):
    m=dec(f'{R}{s}/master.ogg',2); v,d,b,o=[dec(f'{R}{s}/stems/{k}.ogg',1)[:,0] for k in('Vocals','Drums','Bass','Other')]; n=min(map(len,(m,v,d,b,o))); m=m[:n].copy(); mono=m.mean(1); i=(d+b+o)[:n]; v=v[:n]
    A=np.c_[i,v]; lag=0
    c=irfft(rfft(mono[:SR*60],2**22)*np.conj(rfft((i+v)[:SR*60],2**22))); k=int(np.argmax(c)); lag=k if k<2**21 else k-2**22
    if abs(lag)<SR//10 and lag: i=np.roll(i,lag); v=np.roll(v,lag); A=np.c_[i,v]
    g=np.linalg.lstsq(A[::7],mono[::7],rcond=None)[0]; r=mono-A@g; print(s,'lag',lag,'gain',np.round(g,3),'unexplained dB',round(10*np.log10((r**2).mean()/(mono**2).mean()),1))
    N=4096; H=1024
    # first take the split's own voice straight out of each channel (it lines up sample for sample), then turn down what is left
    for ch in(0,1):
        f_,_,Xc=stft(m[:,ch],SR,nperseg=N,noverlap=N-H); _,_,Vc=stft(v,SR,nperseg=N,noverlap=N-H); w=60
        num=Xc*np.conj(Vc); num=uniform_filter1d(num.real,w,axis=1)+1j*uniform_filter1d(num.imag,w,axis=1); den=uniform_filter1d(np.abs(Vc)**2,w,axis=1); gg=num/(den+1e-9); gg=np.where(f_[:,None]<10500,gg,0); gg*=np.minimum(1,1.3/np.maximum(np.abs(gg),1e-6)); _,y=istft(Xc-gg*Vc,SR,nperseg=N,noverlap=N-H); L=min(n,len(y)); m[:L,ch]=y[:L]
    f,t,V=stft(v*g[1],SR,nperseg=N,noverlap=N-H); _,_,I=stft(i*g[0],SR,nperseg=N,noverlap=N-H); V=np.abs(V)**2; I=np.abs(I)**2
    V=uniform_filter(V,(3,3)); I=uniform_filter(I,(3,1)); M=I/(I+2.6*V+1e-12)
    top=np.searchsorted(f,9500); hi=M[np.searchsorted(f,5000):top].mean(0); M[top:]=np.minimum(1,hi)[None]
    M=np.maximum(M,.03); M=np.sqrt(uniform_filter(M,(1,2))**1.6)
    out=np.zeros_like(m)
    for ch in(0,1): _,_,X=stft(m[:,ch],SR,nperseg=N,noverlap=N-H); q=min(X.shape[1],M.shape[1]); _,y=istft(X[:,:q]*M[:,:q],SR,nperseg=N,noverlap=N-H); L=min(n,len(y)); out[:L,ch]=y[:L]
    sf.write(os.path.join(SONGS,s+'.wav'),out,SR,subtype='PCM_16')
if __name__=='__main__':
    tip=fetch('main'); D='studio/songs/'; N=names(tip,D)
    for s in sys.argv[1:] or sorted(f.split('/')[2] for f in N if f.endswith('/master.ogg')):
        if os.path.exists(os.path.join(SONGS,s+'.wav')): print(s,'is already here'); continue
        if f'{D}{s}/master.ogg' not in N: print('No song called',s); continue
        with tempfile.TemporaryDirectory() as T:
            os.makedirs(f'{T}/{s}/stems')
            for f in ['master.ogg']+[f'stems/{k}.ogg' for k in('Vocals','Drums','Bass','Other')]: open(f'{T}/{s}/{f}','wb').write(read(tip,f'{D}{s}/{f}'))
            clean(s,T+'/')
        open(os.path.join(SONGS,s+'.json'),'wb').write(read(tip,f'{D}{s}/song.json')); print(s,'saved',flush=True)
