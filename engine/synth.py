"""Sound sources and rooms, all computed here. 48 kHz."""
import numpy as np, math, subprocess, os
from paths import asset
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
SR=48000; rng=np.random.default_rng(11)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x,axis=0)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x,axis=0)
def bp(x,a,b,o=2): return sosfilt(butter(o,(a,b),'band',fs=SR,output='sos'),x,axis=0)
def T(d): return np.arange(int(d*SR))/SR
def st(x,pan=0.): return x if x.ndim==2 else np.c_[x*np.sqrt((1-pan)/2),x*np.sqrt((1+pan)/2)]*1.4142
def pk(x,p=1.): return x*(p/max(1e-9,np.abs(x).max()))
def fade(x,a=.005,b=.01):
    y=x.copy(); n=int(a*SR); m=int(b*SR); s=(slice(None),None) if y.ndim==2 else slice(None)
    if n: y[:n]*=np.linspace(0,1,n)[s]
    if m: y[-m:]*=np.linspace(1,0,m)[s]
    return y
# ---- rooms
BANDS=((60,250),(250,900),(900,2500),(2500,6000),(6000,14000))
def room(rts,g=(1.,1.,.85,.55,.28),build=.012,pre=0.,seed=0,early=None,L=None):
    """noise that dies at its own rate in every band: rts are the seconds each band takes to fall 60 dB"""
    q=np.random.default_rng(seed); L=L or max(rts)*1.1; t=T(L); y=np.zeros((len(t),2))
    for (a,b),rt,w in zip(BANDS,rts,g): n=bp(q.normal(size=(len(t),2)),a,b); y+=n/np.sqrt((n**2).mean())*np.exp(-6.908*t/rt)[:,None]*w
    k=int(build*SR); y[:k]*=np.linspace(0,1,k)[:,None]; y/=np.sqrt((y**2).sum()/2); y=np.r_[np.zeros((int(pre*SR),2)),y]
    if early is not None: n=max(len(y),len(early)); z=np.zeros((n,2)); z[:len(y)]+=y; z[:len(early)]+=early; y=z
    return y
def shoebox(size,src,mic,refl=.8,order=4,c=343.):
    """the first echoes off six flat walls, by mirroring the source in each one"""
    S_=np.array(size,float); ev=[]
    for i in range(-order,order+1):
        for j in range(-order,order+1):
            for k in range(-order,order+1):
                n=np.array((i,j,k)); 
                if np.abs(n).sum()>order: continue
                p=n*S_+np.where(n%2==0,src,S_-np.array(src)); d=np.linalg.norm(p-mic); ev.append((d/c,refl**np.abs(n).sum()/max(d,.5),(p-mic)[0]/max(d,.5)))
    t0=min(e[0] for e in ev); a0=max(e[1] for e in ev); n=int((max(e[0] for e in ev)-t0+.01)*SR); y=np.zeros((n,2))
    for t,a,p in ev:
        if a>=a0*.999: continue
        i=int((t-t0)*SR); y[i]+=np.array((math.sqrt((1-p*.8)/2),math.sqrt((1+p*.8)/2)))*a/a0
    return y
def rv(x,h,wet=1.,dry=0.):
    x=st(x); y=np.stack([fftconvolve(x[:,k],h[:,k]) for k in (0,1)],1)*wet; y[:len(x)]+=x*dry; return y
def rt_of(x):
    """how long a decay really takes: line through the backward integral, -5 to -35 dB"""
    e=(st(x)**2).sum(1)[::-1].cumsum()[::-1]; e=10*np.log10(e/e[0]+1e-12); a=np.argmax(e<-5); b=np.argmax(e<-35); return (b-a)/SR*2
# ---- things that make a sound
_CL=None
def clap(seed=1,hard=1.):
    """a real recorded handclap (VCSL SoloClap_vl4, CC0; see THIRD-PARTY.md), trimmed, a little brighter, 3 dB of peak limiting"""
    global _CL
    if _CL is None:
        import soundfile as sf
        x,r=sf.read(asset('clap-vcsl.wav'),always_2d=True); x=resample_poly(x.mean(1),160,147); x=pk(x); i=int(np.argmax(np.abs(x)>.03)); x=x[max(0,i-24):i+int(.26*SR)]
        x=hp(x,90,1); x=x+hp(x,3000,1)*.58; x=pk(x); x=np.tanh(x*1.75); _CL=pk(fade(x,.0003,.12))
    return _CL*hard
CLAPW=1.41 # the real clap is shorter than the first one, so it goes into a room this much hotter to keep the fades as loud as they were
def pop(seed=2):
    q=np.random.default_rng(seed); d=T(.03); y=q.normal(size=len(d))*np.exp(-d*300); y[:24]+=np.hanning(24)*3.5; return pk(fade(y,.0002,.01))
def click(f=1900,amp=1.): d=T(.02); return amp*(np.sin(2*np.pi*f*d)*np.exp(-d*380)+np.exp(-d*2200)*.8)
FORM={'ah':((800,90,1.),(1180,100,.55),(2800,150,.22),(3500,180,.14),(4900,250,.05)),'oh':((480,80,1.),(860,90,.40),(2700,150,.12),(3400,180,.08),(4700,250,.03)),'oo':((340,70,1.),(780,90,.18),(2600,150,.05),(3300,180,.04),(4500,250,.02)),'mm':((250,60,1.),(1100,200,.05),(2200,250,.02),(3200,300,.01),(4500,300,.005))}
def sing(notes,vow='ah',scale=1.,vib=.35,seed=0,L=None,breath=.012,attack=.06,rel=.16):
    """one voice: a buzzing source through the shape of a mouth. notes: (start, midi, length)"""
    q=np.random.default_rng(seed); L=L or max(a+c for a,_,c in notes)+.4; n=int(L*SR); t=np.arange(n)/SR; m=np.full(n,notes[0][1],float); e=np.zeros(n)
    for a,p,c in notes:
        i,j=int(a*SR),min(n,int((a+c)*SR)); m[i:]=p; k=np.arange(j-i)/SR; g=np.minimum(1,k/min(attack,c*.3))*np.minimum(1,(c-k)/min(rel,c*.35)).clip(0); e[i:j]=np.maximum(e[i:j],g*(1-.12*np.exp(-k*6)))
    gl=int(.045*SR); m=np.convolve(np.r_[np.full(gl,m[0]),m],np.hanning(gl)/np.hanning(gl).sum(),'same')[gl:]; dl=np.zeros(n)
    for a,p,c in notes: i,j=int(a*SR),min(n,int((a+c)*SR)); k=np.arange(j-i)/SR; dl[i:j]=np.clip((k-.22)/.35,0,1)
    dr=np.cumsum(q.normal(size=n//480+2)); dr=np.interp(np.arange(n),np.arange(len(dr))*480,dr-dr.mean()); dr=dr/np.abs(dr).max()*.07; f=440*2**((m-69+vib*dl*np.sin(2*np.pi*(5.4+.25*q.normal())*t+q.uniform(0,6))+dr)/12); ph=2*np.pi*np.cumsum(f)/SR; y=np.zeros(n); F=FORM[vow]
    H=lambda x: sum(a/np.sqrt(((x/(fc*scale))**2-1)**2*(fc*scale/bw)**2/4+1) for fc,bw,a in F)
    for h in range(1,60):
        fh=f*h
        if fh.min()>11000: break
        y+=np.sin(h*ph+h*h*.05)*H(fh)/h**.95*(fh<11500)
    y+=bp(q.normal(size=n),1500,6000,1)*breath*3; y*=e; return y/(np.sqrt((y[e>.3]**2).mean())+1e-9)*.16
def choir(parts,L,n=15,seed=5,vow='ah'):
    """n singers, each a little off from the next in pitch, timing, mouth and place. parts: [(notes, singers, mouth size)]"""
    q=np.random.default_rng(seed); out=np.zeros((int(L*SR)+SR,2)); k=0
    for notes,cnt,sc in parts:
        for i in range(cnt):
            dt=abs(q.normal())*.035; dn=q.normal()*.07; y=sing([(a+dt,p+dn,c) for a,p,c in notes],vow,sc*q.uniform(.95,1.05),vib=q.uniform(.12,.30),seed=100+k,L=L); m=min(len(y),len(out)); out[:m]+=st(y[:m],q.uniform(-.7,.7)); k+=1
    return out/np.sqrt(n)
def whoosh(L,a,b,g,seed=0):
    q=np.random.default_rng(seed); d=T(L); n=q.normal(size=(len(d),2)); f=np.geomspace(a,b,6); w=np.linspace(0,5,len(d)); x=np.zeros((len(d),2))
    for j in range(6): x+=bp(n,f[j]*.7,min(f[j]*1.4,20000),1)*np.clip(1-np.abs(w-j),0,1)[:,None]
    return x*(np.sin(np.pi*d/L)**2*g)[:,None]
def thud(f=95,dec=26,g=1.,seed=0): d=T(.22); q=np.random.default_rng(seed); return (np.sin(2*np.pi*(f*d-120*d*d*.8))*np.exp(-d*dec)*.8+lp(q.normal(size=len(d)),900)*np.exp(-d*38)*.6)*g
def tick(f=2400,g=1.): d=T(.05); return np.sin(2*np.pi*f*d)*np.exp(-d*110)*g
def ding(f=880,g=1.,dec=5.): d=T(1.1); return fade(sum(np.sin(2*np.pi*f*k*d)*np.exp(-d*dec*k**.7)/k**1.3 for k in (1,2,3.01,4.2)),.002,.05)*g
def blip(f0,f1,L=.09,g=1.): d=T(L); f=np.geomspace(f0,f1,len(d)); return fade(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-d*14),.002,.02)*g
# ---- notes played by free sampled instruments (FluidR3, MIT license)
def midi(tracks,bpm,L,name,sf2='/usr/share/sounds/sf2/FluidR3_GM.sf2'):
    """tracks: [(program or 'drums', [(beat, midi, beats, velocity)])] -> list of dry stereo tracks"""
    import mido,soundfile as sf; out=[]
    for i,(pr,notes) in enumerate(tracks):
        f=mido.MidiFile(ticks_per_beat=480); tr=mido.MidiTrack(); f.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm))); ch=9 if pr=='drums' else 0
        if ch==0: tr.append(mido.Message('program_change',program=pr,channel=0))
        ev=[]
        for b,p,d,v in notes: ev+=[(b,1,p,v),(b+d,0,p,0)]
        ev.sort(key=lambda q:(q[0],q[1])); t=0
        for b,on,p,v in ev: k=int(round(b*480)); tr.append(mido.Message('note_on' if on else 'note_off',note=p,velocity=v,time=k-t,channel=ch)); t=k
        fn=f'/tmp/{name}{i}'; f.save(fn+'.mid'); subprocess.run(['fluidsynth','-ni','-R','0','-C','0','-g','.7','-r',str(SR),'-F',fn+'.wav',sf2,fn+'.mid'],check=True,capture_output=True); x,_=sf.read(fn+'.wav',always_2d=True); n=int(L*SR); y=np.zeros((n,2)); m=min(n,len(x)); y[:m]=x[:m]; out.append(y)
    return out
# the 11 second church, the same one as in the approved opening
def church(L=12.):
    q=np.random.default_rng(7); t=T(L); y=np.zeros((len(t),2))
    for lo,hi,rt,g in ((60,250,11.5,1.),(250,900,11.,1.),(900,2500,8.,.75),(2500,6000,3.6,.4),(6000,12000,1.5,.2)): b=bp(q.normal(size=(len(t),2)),lo,hi); y+=b/np.sqrt((b**2).mean())*np.exp(-6.91*t/rt)[:,None]*g
    y[:int(.03*SR)]*=np.linspace(0,1,int(.03*SR))[:,None]; return y/np.sqrt((y**2).sum()/2)
CH=church(); CAVE=room((2.0,1.8,1.5,.9,.5),seed=2,pre=.02); BIG=room((5.2,4.8,3.9,2.1,1.),seed=4,pre=.03,build=.05); SMALL=room((.75,.7,.55,.4,.25),seed=6,early=shoebox((2.6,2.1,5.),(1.2,1.3,1.),(1.4,1.3,1.6),.85,4)*.6); CHAMBER=room((3.2,2.9,2.4,1.4,.7),seed=8,early=shoebox((9,6,11),(4.,1.4,4.),(4.4,1.5,4.8),.88,4)*.5)
SHINY=room((.9,1.3,1.6,1.4,.9),(.35,.8,1.,.95,.7),seed=5,early=shoebox((3.4,3.4,4.),(1.2,1.2,.8),(1.7,1.5,2.6),.95,5)*.9,build=.004); DEAD=room((.12,.10,.08,.06,.05),seed=3,build=.001); STUDIO=room((.45,.40,.35,.30,.2),seed=9,build=.003)
