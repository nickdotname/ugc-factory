"""Every sound demo, made the way the narration says. Each returns (stereo audio, second inside the gap it starts at)."""
from synth import *
HERE=os.path.dirname(os.path.abspath(__file__))
import demos, soundfile as sf, json
from timeline import S
CL=clap(3); CW=CL*CLAPW; 
def mixat(L,items):
    y=np.zeros((int(L*SR),2))
    for x,t,g in items:
        x=st(np.asarray(x)); i=int(round(t*SR)); n=min(len(x),len(y)-i)
        if n>0: y[i:i+n]+=x[:n]*g
    return y
def air(x,L): return x
# scene 2
def s2_echo():
    """one wall far away: one copy, .6 s later, duller and softer"""
    g=S[2].gaps[0]; return mixat(g['L']+1.5,[(CL,g['clap'],.80),(rv(CW,CAVE),g['clap'],.05),(lp(CL,2600),g['echo'],.42),(rv(lp(CL,2200),CAVE),g['echo'],.10)])
def s2_reverb(): g=S[2].gaps[1]; return mixat(g['L']+2,[(CL,g['clap'],.70),(rv(CW,CHAMBER),g['clap'],1.1)])
def s2_tunnels(): g=S[2].gaps[2]; return mixat(g['L']+2,[(CL,g['big'],.62),(rv(CW,BIG),g['big'],1.5),(CL,g['small'],.70),(rv(CW,SMALL),g['small'],.45)])
# scene 3: half a second exactly
def s3_half(): g=S[3].gaps[0]; return mixat(g['L']+1,[(CL,g['clap'],.80),(rv(CW,CAVE),g['clap'],.03),(lp(CL,3000),g['echo'],.55),(rv(lp(CL,2400),CAVE),g['echo'],.07)])
# scene 4
def s4_clap(): g=S[4].gaps[0]; return mixat(12.5,[(CL,g['clap'],.55),(rv(CW,CH),g['clap'],3.2)])
def s4_melody():
    g=S[4].gaps[1]; f=sing(demos.FASTN,'ah',1.08,vib=.0,seed=3,attack=.02,rel=.05); s_=sing(demos.SLOWN,'ah',1.08,vib=.38,seed=4,rel=.3); F=rv(f,CH,1.05,.45); S_=rv(s_,CH,1.05,.45); k=int((g['slow']-g['fast'])*SR); F=F[:k+int(.35*SR)].copy(); F[-int(.6*SR):]*=np.linspace(1,0,int(.6*SR))[:,None]**1.5; return mixat(g['L']+9,[(F,g['fast'],1.),(S_,g['slow'],1.)])
def s4_pop(): g=S[4].gaps[2]; return mixat(12.5,[(pop(),g['pop'],.60),(rv(pop(),CH),g['pop'],4.4)])
# scene 5: the organ tone and Sabine's times
def organ(f=512.,on=.6): d=T(on+.02); y=sum(a*np.sin(2*np.pi*f*k*d+k) for k,a in ((1,1.),(2,.42),(3,.22),(4,.10),(5,.05)))+bp(rng.normal(size=len(d)),400,2500,1)*.05; return fade(y,.03,.012)/1.8
def lect(rt,seed): return room((rt*1.05,rt,rt,rt*.85,rt*.6),(.7,1.,.9,.5,.2),seed=seed,build=.02,L=rt*1.15)
def s5_tones():
    g=S[5].gaps[0]; o=organ(); it=[]
    for k,rt,sd in (('a',5.6,31),('b',2.0,32),('c',1.1,33)): h=lect(rt,sd); it+=[(o,g[k],.30),(rv(o,h),g[k],.42)]
    return mixat(g['L']+1.2,it)
def s5_rooms():
    g=S[5].gaps[1]; it=[]
    for k,rt,sd,sz in (('a',1.5,41,(5,3.5,4)),('b',3.0,42,(10,3.5,4)),('c',1.5,43,(10,3.5,4))): h=lect(rt,sd); it+=[(CL,g[k],.62),(rv(CW,h),g[k],1.0),(rv(CW,shoebox(sz,(2,1.5,1.5),(3,1.5,2.4),.75,3)),g[k],.18)]
    return mixat(g['L']+1.5,it)
# scene 6: a small hot band, written for this video, in a room full of curtains
def band(L):
    sw=lambda b: int(b)+(.64 if b%1>=.49 else 0.); ch=[(41,(65,69,72)),(38,(66,69,72)),(43,(65,71,74)),(36,(64,70,72)),(41,(65,69,72)),(38,(66,69,72)),(43,(65,71,74)),(41,(65,69,72))]; B=[];J=[];D=[]
    for i,(r,t3) in enumerate(ch):
        for k,(b,p) in enumerate(((0,r),(2,r+7 if r<41 else r-5))): B.append((i*4+b,p,.9,104)); 
        for b in range(4): [J.append((i*4+b+.012*j,p,.35,(92 if b%2 else 70)-6*j)) for j,p in enumerate(t3)]
    M=[(0,77,.5),(.5,76,.5),(1,77,.5),(1.5,81,1.),(2.5,84,.5),(3,81,1.),(4,78,.5),(4.5,81,.5),(5,84,1.),(6,82,.5),(6.5,81,.5),(7,78,1.),(8,79,.5),(8.5,83,.5),(9,86,1.5),(10.5,84,.5),(11,83,1.),(12,82,.5),(12.5,79,.5),(13,76,.5),(13.5,79,.5),(14,81,.5),(14.5,79,.5),(15,76,1.),(16,77,.5),(16.5,81,.5),(17,84,.5),(17.5,89,1.),(18.5,88,.5),(19,86,1.),(20,84,1.),(21,81,.5),(21.5,78,.5),(22,81,1.),(23,82,1.),(24,83,.5),(24.5,86,.5),(25,83,.5),(25.5,79,.5),(26,82,.5),(26.5,79,.5),(27,76,1.),(28,77,3.)]
    a,b_,c=midi([(71,[(sw(b),p,d*.92,102) for b,p,d in M]),(105,J),(32,B)],172,L,'band'); return a*.95+b_*.80+c*1.25
def lev(x,r): return x*(r/np.sqrt((x[np.abs(x).max(1)>.01]**2).mean()))
def s6_dead(): g=S[6].gaps[0]; b=lev(band(g['L']-.3),.13); b=fade(b,.01,.35); return mixat(g['L']+.3,[(b,.15,.85),(rv(b,DEAD),.15,.25)])
STONE=room((3.0,2.9,2.4,1.3,.6),(.8,1.,.9,.5,.2),seed=21,pre=.02)
def s6_knob():
    """band + knob x room: the only thing that changes is the knob"""
    g=S[6].gaps[1]; L=g['L']; b=fade(lev(band(L-.25),.13),.01,.4); dry=mixat(L+3,[(b,.1,.85),(rv(b,DEAD),.1,.25)]); wet=mixat(L+3,[(rv(b,STONE),.1,1.35)]); t=np.arange(len(dry))/SR; k=np.clip((t-g['up']+.9)/2.1,0,1); k=k*k*(3-2*k); k2=np.clip((t-g['down']+.6)/1.4,0,1); k2=k2*k2*(3-2*k2); return dry+wet*(k*(1-k2))[:,None]
def s6_harps():
    """three harmonicas: dry, then the bathroom door opens"""
    g=S[6].gaps[2]; L=g['L']; M=[(0,79,1.5),(1.5,81,.5),(2,83,1),(3,86,2),(5,84,1),(6,83,1.5),(7.5,81,.5),(8,79,1),(9,81,3),(12,83,1.5),(13.5,84,.5),(14,86,1),(15,88,2),(17,86,1),(18,83,3)]; A=[(b,p-(4 if p%12 in(7,0,2) else 3),d) for b,p,d in M]; C=[(0,55,3),(3,59,3),(6,55,3),(9,50,3),(12,55,3),(15,60,3),(18,55,3)]
    x,y,z=midi([(22,[(b,p,d*.96,96) for b,p,d in M]),(22,[(b,p,d*.96,72) for b,p,d in A]),(22,[(b,p+12,d*.97,64) for b,p,d in C])],132,L-.3,'harp'); h=fade(lev(x+y*.8+z*.7,.12),.02,.5); t=np.arange(int((L+2.)*SR))/SR; k=np.clip((t-g['door'])/.45,0,1); dry=mixat(L+2,[(h,.1,.80),(rv(h,DEAD),.1,.2)]); wet=mixat(L+2,[(rv(h,SHINY),.1,1.05)]); return dry*(1-.30*k)[:,None]+wet*k[:,None]
# scene 7
def loadv(names):
    for n in names:
        f=os.path.join(HERE,f'voice/{n}.wav')
        if os.path.exists(f): x,_=sf.read(f); return x if x.ndim==1 else x.mean(1)
def hello_word():
    x=loadv(['hello-calm']); 
    if x is None: x,_=sf.read(os.path.join(HERE,'h1.wav')) if os.path.exists(os.path.join(HERE,'h1.wav')) else sf.read(os.path.join(HERE,'h1.wav')); x=resample_poly(x,2,1) if _==24000 else x; x=x if x.ndim==1 else x.mean(1); x=x[int(.0*SR):int(.95*SR)]
    return pk(hp(x,110),.62)
def tape(x,f=3600): return np.tanh(lp(hp(x,140),f,2)*1.6)/1.6
def s7_hello():
    """one block: hello. two blocks: hello, and hello again .62 s later"""
    g=S[7].gaps[0]; h=hello_word(); it=[(h,g['one'],.85)]
    for i in range(2): it+=[(h,g['two']+1.75*i,.85),(tape(h),g['two']+1.75*i+.62,.62)]
    return mixat(g['L']+.6,it)
def s7_move():
    g=S[7].gaps[1]; it=[]
    for c,d in zip(g['c'],g['d']): it+=[(CL,c,.80),(tape(CL,3800),c+d,.62)]
    return mixat(g['L']+.5,it)
def rocka(L):
    sw=lambda b: int(b)+(.62 if b%1>=.49 else 0.); E=[]; R=[]; D=[]; prog=[40,40,45,47,40,40]; lick=[(0,64),(.5,67),(1,68),(1.5,71),(2.5,73),(3,71),(3.5,68)]
    for i,r in enumerate(prog):
        for k,b in enumerate((0,1,2,3)): R.append((i*4+b,r+(0,4,7,9)[k],.7,112)); D+=[(i*4+b+.5+.12,37,.1,88)]
        for b in (1,3): D.append((i*4+b,38,.2,70))
        tr={40:0,45:5,47:7}[r]; E+=[(i*4+sw(b),p+tr,.28,112) for b,p in lick]
    E=[e for e in E if e[0]<18]+[(18,64,.3,118),(18,68,.3,110),(18,71,.3,110),(19,64,.3,118),(19,68,.3,110),(19,71,.3,110)]; R=[q for q in R if q[0]<20]; D=[q for q in D if q[0]<20]
    a,b_,c=midi([(26,E),(32,R),('drums',D)],168,L,'rock'); return a,b_,c
def s7_slap():
    g=S[7].gaps[2]; a,b_,c=rocka(g['L']-.1); n=np.sqrt(((a+b_+c)**2).mean()); a,b_,c=[q*.12/n for q in(a,b_,c)]; a=np.tanh(a*2.6)/2.2; d=int(.133*SR); y=np.zeros((len(a)+d,2)); y[:len(a)]=a+b_*1.2+c*.8; y[d:]+=tape(a,3400)*.72+tape(c,3400)*.35; y=fade(y,.002,.4); return mixat(g['L']+.4,[(y,.1,.95),(rv(y,STUDIO),.1,.10)])
def space_word():
    x=loadv(['x-space']); 
    if x is None: x=pk(sing([(0,50,.55)],'ah',.92,vib=.1,seed=9),.6)
    return pk(hp(x,100),.6)
def s7_space():
    """one word, sent round the loop: each pass goes back in, and the loop is turned up past the point where it dies away"""
    g=S[7].gaps[3]; h=space_word(); d=int(.42*SR); n=int(g['cut']*SR); y=np.zeros((n,2)); i=int(g['say']*SR); m=min(len(h),n-i); y[i:i+m]+=st(h[:m])*.85; buf=st(h[:m]); k=1; p=.5
    while i+k*d<n:
        gain=.90 if k<3 else 1.17; buf=np.tanh(hp(lp(buf,4200-60*min(k,30),1),130+3*k,1)*gain*1.25)/1.25; j=i+k*d; q=min(len(buf),n-j); pan=p*(-1)**k; y[j:j+q]+=buf[:q]*np.array([1-pan*.6,1+pan*.6])*.80; k+=1
    y=np.tanh(y*1.1)/1.1; y[-240:]*=np.linspace(1,0,240)[:,None]; return y
# scene 8
def s8_clang():
    """the loop itself: what comes out goes back in, and the trip keeps getting shorter"""
    g=S[8].gaps[0]; ts=demos.looptimes(8.0); it=[]; amp=1.
    for k,t in enumerate(ts):
        f=max(2600,9000*.985**k); it.append((t,f)); 
    L=g['L']+.5; y=np.zeros(int(L*SR)+SR); bank=[lp(CL,f,1) for f in np.geomspace(9000,2600,40)]
    for k,t in enumerate(ts): x=bank[min(39,k)]; dl=demos.loopd(t); n=min(len(x),int(max(.012,min(.16,dl*2.2))*SR)); i=int((t+.3)*SR); w=x[:n]*np.r_[np.ones(n-n//4),np.linspace(1,0,n//4)]; y[i:i+n]+=w*(.75 if dl>.05 else .75*(dl/.05)**.55)
    d=T(1.2); e=int(8.3*SR); r=y[e-int(.05*SR):e].copy(); tail=np.zeros(int(1.0*SR)); per=int(demos.LOOP1*SR); seg=y[e-per:e]; 
    for k in range(len(tail)//per): tail[k*per:(k+1)*per]=seg*np.exp(-k*per/SR*7)
    y[e:e+len(tail)]=tail; return st(y[:int(L*SR)])
def s8_density():
    """the same tail, built from 10, then 100, then 1,000 echoes a second"""
    g=S[8].gaps[1]; it=[]; 
    for k,rate,sd in (('a',10,3),('b',100,4),('c',1000,5)):
        q=np.random.default_rng(sd); L=3.05; h=np.zeros((int(L*SR),2)); n=int(L*rate); t=(np.arange(n)+q.random(n))/rate; a=np.exp(-6.9*t/3.4)*q.choice((-1,1),n); i=(t*SR).astype(int).clip(0,len(h)-1); p=q.uniform(-.7,.7,n); np.add.at(h,(i,0),a*np.sqrt((1-p)/2)); np.add.at(h,(i,1),a*np.sqrt((1+p)/2)); h[0]=1.; s_=CL[:int(.03*SR)] if rate>50 else CL; y=rv(s_,h); y=y/np.sqrt((y[:int(1.*SR)]**2).mean())*(.10 if rate>10 else .085); y=pk(y,min(.8,np.abs(y).max())); it.append((fade(y[:int(3.2*SR)],.0005,.25),g[k],1.))
    return mixat(g['L']+.4,it)
def comb(x,ms,rt,L):
    d=int(ms/1000*SR); gn=10**(-3*ms/1000/rt); y=np.zeros(int(L*SR)); y[:len(x)]=x
    for i in range(d,len(y),d): m=min(d,len(y)-i); y[i:i+m]+=gn*y[i-d:i-d+m]
    return y
def allp(x,ms,gn=.7):
    d=int(ms/1000*SR); y=np.zeros(len(x)); z=np.r_[np.zeros(d),x]
    y[:d]=-gn*x[:d]
    for i in range(d,len(x),d): m=min(d,len(x)-i); y[i:i+m]=-gn*x[i:i+m]+x[i-d:i-d+m]+gn*y[i-d:i-d+m]
    return y
def schroeder(x,L,n,ap):
    y=sum(comb(x,ms,1.9,L) for ms in demos.COMBS[:n])/n**.5
    for ms in demos.ALLP[:ap]: y=allp(y,ms)
    return y
def s8_pieces():
    g=S[8].gaps[2]; it=[]
    for t,(n,ap) in zip(g['t'],((1,0),(4,0),(4,1),(4,2))): y=schroeder(np.r_[CL,np.zeros(100)],2.35,n,ap); y=y/np.sqrt((y[:SR]**2).mean())*.085; it.append((fade(pk(y,min(.8,np.abs(y).max())),.0005,.3),t,1.))
    return mixat(g['L']+.3,it)
# scene 9
def s9_pop(): g=S[9].gaps[0]; return mixat(12.5,[(pop(),g['pop'],.60),(rv(pop(),CH),g['pop'],4.4)])
def bigvoice():
    x=loadv(['x-hello-sung']); 
    if x is None: x=loadv(['4d'])[int(.0*SR):int(3.6*SR)]
    return pk(hp(x,90),.7)
def s9_build():
    """two clicks in a small room; fifty; then every click of a real voice, let in faster and faster until it is the voice, in the church"""
    g=S[9].gaps[1]; it=[]; 
    for j,a in enumerate((1.,.5)):
        for i,h in enumerate((1,.5,.25)): it.append((click(),g['two']+.42*j+.42*i,.34*a*h))
    q=np.random.default_rng(9); from numpy import interp
    amp=[.25+.75*_ for _ in np.random.default_rng(9).random(50)]
    for i in range(50): it.append((st(click(1500+500*q.random()),q.uniform(-.6,.6)),g['fifty']+.05*i,.27*amp[i]))
    v=bigvoice(); L=g['voice']-g['more']; n=int(L*SR); src=np.tile(v,int(np.ceil(n/len(v)))+1)[:n]; t=np.arange(n)/SR; rate=np.minimum(SR,60*(SR/60)**(np.clip(t/(L*.92),0,1)**1.1)); ph=np.cumsum(rate/SR); on=np.diff(np.floor(ph),prepend=0)>0; y=np.where(on,src,0.); comp=np.sqrt(SR/rate); y=y*np.minimum(comp,14.)*1.; y=lp(y,14000,1); y=y/np.abs(y).max(); e=np.linspace(.35,.62,n); it.append((fade(y,.01,.02),g['more'],1.)); o=mixat(g['L']+11,it); i=int(g['more']*SR); o[i:i+n]=o[i:i+n]*e[:,None]
    big=rv(v,CH,1.25,.62); k=int(g['voice']*SR); m=min(len(big),len(o)-k); big*=.50/np.abs(big).max(); o[k:k+m]+=big[:m]; return o
# scene 10
def s10_choir(L):
    """our own slow chant for fifteen voices, a drone and a melody, in the church"""
    mel=[(0,57,1.6),(1.7,60,1.4),(3.2,62,2.2),(5.5,60,1.2),(6.8,57,2.6)]; dr=[(0,45,L)]; hi=[(3.2,69,2.2),(5.5,67,1.2),(6.8,64,2.6)]; x=choir([(mel,6,.98),(dr,6,.90),(hi,3,1.12)],L,15,vow='ah'); return rv(x,CH,1.0,.35)
def s10_hello():
    """the call from the opening, exactly as it was"""
    x,_=sf.read(os.path.join(HERE,'scene-01-shouts.wav'),always_2d=True); a=int(17.24*SR); y=x[a:int(23.2*SR)].copy(); return fade(y,.005,1.),-.06
def s10_clap(): g=S[10].gaps[1]; return mixat(g['L'],[(CL,g['clap'],.55),(rv(CW,CH),g['clap'],3.2)])
ALL={2:[s2_echo,s2_reverb,s2_tunnels],3:[s3_half],4:[s4_clap,s4_melody,s4_pop],5:[s5_tones,s5_rooms],6:[s6_dead,s6_knob,s6_harps],7:[s7_hello,s7_move,s7_slap,s7_space],8:[s8_clang,s8_density,s8_pieces],9:[s9_pop,s9_build],10:[s10_hello,s10_clap]}
if __name__=='__main__':
    import sys,pyloudnorm as pl; os.makedirs('dm',exist_ok=True); M=pl.Meter(SR)
    for n,L in ALL.items():
        for i,f in enumerate(L):
            r=f(); y,o=r if isinstance(r,tuple) else (r,0.); sf.write(f'dm/{n:02d}_{i}.wav',y.astype('f4'),SR,subtype='FLOAT'); print(n,i,f.__name__,round(len(y)/SR,1),'s  LUFS %.1f peak %.2f'%(M.integrated_loudness(y) if len(y)>SR else -99,np.abs(y).max()),flush=True)
