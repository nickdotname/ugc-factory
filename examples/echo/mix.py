"""Puts a scene's voice, demos, small sounds and music together. python3 mix.py [scenes] writes out/a_NN.wav (scene plus 12 s of ring-out) and prints levels.
python3 mix.py final joins the approved opening and the rest into out/final.wav"""
import sys,os,json,numpy as np,soundfile as sf,pyloudnorm as pyln
from synth import *
from paths import SONGS
import demosound as D, sfx
from music import dec
from timeline import S
from scipy.ndimage import minimum_filter1d,uniform_filter1d
M=pyln.Meter(SR); TAIL=13.
# how loud each demo should be: sustained ones by loudness, claps and pops by their own peak
LVL={(4,1):-16.5,(5,0):-17.5,(6,0):-17.5,(6,1):-16.5,(6,2):-16.5,(7,0):-17.,(7,2):-16.,(7,3):-15.,(8,0):-17.,(8,1):-18.,(8,2):-19.5,(9,1):-18.}
PEAK={(2,0):.88,(2,1):.8,(2,2):.8,(3,0):.88,(4,0):.85,(4,2):.85,(5,1):.8,(7,1):.88,(9,0):.85,(10,1):.85}
P,RR,EP,WB,SG=[f'{SONGS}/{s}.wav' for s in('passage-waiting','recess-rewind','epilogue-dismissal','wont-be-the-same-again','silver-and-gold')]
BAR=4*60/140; DROP=.2086+16*BAR
SRC=INST=SONGS+'/'
MYTH,PRO,SUB,NOT,TALK,HAIR,RIDE,EVIL,SUS,FIX,GOLD=[INST+q+'.wav' for q in('myth-of-sisyphus','prologue','subway-maintenance','notta-problem','talk','hair-of-the-dog','full-ride','evil-close-quarters','suspended','fixation','silver-and-gold')]
_bar={MYTH:(1.436,136.77),PRO:(1.641,110.),SUB:(.116,90.),NOT:(1.195,104.72),TALK:(1.351,122.),HAIR:(1.621,142.),RIDE:(.429,156.99),EVIL:(1.344,162.),SUS:(.048,156.),FIX:(8.145,120.19),GOLD:(3.358,110.54),EP:(.36,136.),RR:(.421,179.76)}
def bar(f,k): o,t=_bar[f]; return o+k*240/t
def cues(n):
    """every part of the story has its own song, and no song comes back once its part is over.
    (song, second of the song or None to go on from where it stopped, from, to, trim dB, low-pass)"""
    s=S[n]; W=s.w; g=s.gaps; t0=lambda i:g[i]['t0']-.30; t1=lambda i:g[i]['t1']-.15
    if n==2: return [(RR,0.,.2,t0(0),0,None),(RR,None,t1(0)+.2,t0(1),0,None),(RR,None,t1(1),t0(2),0,None),(RR,None,t1(2),W('One researcher')-.1,0,None),(RR,None,W('When another')-.3,s.dur,0,None)]
    if n==3: j=bar(MYTH,12)-bar(MYTH,0); return [(MYTH,bar(MYTH,0),.0,j+.12,0,None),(MYTH,bar(MYTH,7)-.12,j-.12,t0(0),0,None),(MYTH,bar(MYTH,22),t1(0),s.dur,0,None)]
    if n==4: return [(PRO,bar(PRO,16),.1,t0(0),1,None),(PRO,None,t1(1),t0(2),0,None),(PRO,None,W('To see how')-.2,s.dur,0,None)]
    if n==5: return [(SUB,bar(SUB,1),.1,t0(0),0,None),(NOT,bar(NOT,0),t1(0),t0(1),0,None),(NOT,None,t1(1),s.dur,0,None)]
    if n==6: c=W('Twenty years')-.25; return [(TALK,0.,1.75,t0(0),0,None),(TALK,bar(TALK,7),t1(0),t0(1),0,None),(TALK,None,t1(1),c+.1,0,None),(GOLD,bar(GOLD,41),c,t0(2),0,None),(GOLD,None,t1(2),s.dur,0,None)]
    if n==7: c=W('On a tape')-.25; e=W('Sam Phillips')-.25; return [(HAIR,bar(HAIR,40),.1,c+.1,0,None),(RIDE,bar(RIDE,63),c,t0(0),0,None),(RIDE,None,t1(0),t0(1),0,None),(RIDE,None,t1(1),e+.1,0,None),(EVIL,bar(EVIL,7),e,t0(2),0,None),(EVIL,None,t1(2),t0(3),0,None)]
    if n==8: return [(SUS,bar(SUS,74),.4,t0(0),-1,None),(SUS,bar(SUS,77),t1(0),W('The trouble is')-.15,0,None),(SUS,bar(SUS,15),t1(1),t0(2),0,None),(SUS,None,t1(2),s.dur-.1,0,None)]
    if n==9: a=W('A balloon pop')+1.5; return [(FIX,bar(FIX,12)-(W('And if you zoom')-a),a,W('Now do that')-.4,0,None),(FIX,bar(FIX,35),W("It's called")-.3,s.dur,0,None)]
    if n==10: return [(EP,bar(EP,83),W('There was never')-.4,W('So the next')-.1,-2,2600),(EP,None,W('So the next')-.2,W('hear what')+.1,0,None)]
_src={}
def song(f):
    if f not in _src: _src[f]=hp(dec(f),45)
    return _src[f]
def music(n,N):
    out=np.zeros((N,2)); pos={}
    for f,a,x,y,tr,tone in cues(n):
        if y-x<1.: continue
        if a is None: a=pos[f]
        pos[f]=a+(y-x); i=int(a*SR); k=int((y-x)*SR); w=song(f)[i:i+k].copy(); 
        if len(w)<k: print('SHORT',n,f,a,y-x); k=len(w)
        w=w if tone is None else lp(w,tone); q=SR; r=np.sqrt(uniform_filter1d((w**2).mean(1),min(4*SR,k))); ref=np.sqrt((w**2).mean()); w*=(10**((-29.5+tr)/20)/np.maximum((r*ref)**.5,1e-3))[:,None]; w=fade(w,.22 if x>.5 else .5,.30); j=int(x*SR); w=w[:N-j]; out[j:j+len(w)]+=w
    return out
def put(o,x,t,g=1.,pan=0.):
    x=st(np.asarray(x),pan) if np.asarray(x).ndim==1 else x*np.array([1-pan*.5,1+pan*.5]); i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    n=min(len(x),len(o)-i); o[i:i+n]+=x[:n]*g
def voice(n,N):
    v=np.zeros(N); church=np.zeros(N); s=S[n]
    for name,f,t in s.chunks:
        if not f: continue
        x,sr=sf.read(f); x=x if x.ndim==1 else x.mean(1); x=hp(x,75); x=x/np.sqrt((x[np.abs(x)>.02]**2).mean())*.115; i=max(0,int((t-.05)*SR)); v[i:i+len(x)]+=x[:N-i]
        if name=='4c': k=int((s.w('a TERRIBLE place',end=False)-(t-.05)+.2)*SR); q=x.copy(); q[k:]*=np.linspace(1,0,int(.35*SR)).tolist()+[0]*(len(q)-k-int(.35*SR)) if len(q)-k>int(.35*SR) else 0; church[i:i+len(q)]+=q
        if name=='4b': church[i:i+len(x)]+=x*.10
    v=np.tanh(v*1.6)/1.6+bp(v,2500,6000)*.10; o=st(v); 
    if n==4: 
        w=rv(church,CH,.39)[:N]; W=s.w; a,b=int((W('place for a speech')+.05)*SR),int((W('place for a speech')+.9)*SR); e=np.ones(N); e[a:b]=np.linspace(1,.10,b-a); e[b:int(W('But listen')*SR)]=.10; e[int(W('But listen')*SR):]=0.; e=uniform_filter1d(e,int(.1*SR)); o=o+w*e[:,None]
    if n==2: o=o+rv(v,CAVE,.07)[:N]
    if n==10:
        a,b=S[10].w('So go back'),S[10].w('So the next'); c=np.zeros(N); c[int(a*SR):int(b*SR)]=v[int(a*SR):int(b*SR)]; o=o+rv(c,CAVE,.13)[:N]
    return o,v
def scene(n):
    s=S[n]; N=int((s.dur+TAIL)*SR); vo,v=voice(n,N); dm=np.zeros((N,2)); fx=np.zeros((N,2))
    for i,f in enumerate(D.ALL[n]):
        r=f(); y,o=r if isinstance(r,tuple) else (r,0.)
        if (n,i) in LVL: y=y*10**((LVL[n,i]-M.integrated_loudness(y))/20)
        if (n,i) in PEAK: y=pk(y,PEAK[n,i])
        put(dm,y,s.gaps[i]['t0']+o)
    if n==10: L=S[10].w('So go back')-.9; y=D.s10_choir(max(6.,L-1.2)); y*=10**((-24.5-M.integrated_loudness(y))/20); put(dm,fade(y[:int((L+6.)*SR)],.3,5.),.5)
    for t,x,g,pan in sfx.ev(n): put(fx,x,t,g,pan)
    # nothing small may sit on a demo
    e=np.ones(N); 
    for g in s.gaps: e[int((g['t0']+.02)*SR):int((g['t1']-.05)*SR)]=.0
    keep=uniform_filter1d(e,int(.12*SR)); fx*=np.maximum(keep,.35 if n in(4,6,9) else 0.)[:,None] if n in (4,6,9) else keep[:,None]
    mu=music(n,N); a=np.abs(v); env=np.clip(lp(a,4,1)/.03,0,1); hold=uniform_filter1d(-minimum_filter1d(-env,int(.5*SR)),int(.25*SR)); mid=bp(mu,900,4500,1); mu=mu*(1-.36*hold)[:,None]-mid*(.25*hold)[:,None]
    return dict(vo=vo,dm=dm,fx=fx*(1-.25*env)[:,None],mu=mu)
def limit(o,c=.86):
    p=np.abs(resample_poly(o,2,1,axis=0)).max(1); p=np.maximum(p[::2],p[1::2])[:len(o)]; g=np.minimum(1,c/np.maximum(p,1e-6)); return o*uniform_filter1d(minimum_filter1d(g,960),960)[:,None]
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-7)
if __name__=='__main__':
    os.makedirs('out',exist_ok=True); A=sys.argv[1:]
    if A[0]!='final':
        for n in map(int,A):
            L=scene(n); o=sum(L.values()); act=uniform_filter1d((np.abs(L['vo']).max(1)>.01).astype(float),SR//10)>.3; muon=uniform_filter1d((np.abs(L['mu']).max(1)>.001).astype(float),SR//4)>.9; k=act&muon
            for q,x in L.items(): sf.write(f'out/a_{n:02d}_{q}.wav',x.astype('f4'),SR,subtype='FLOAT')
            print(n,'LUFS all %.1f voice %.1f'%(M.integrated_loudness(o[:int(S[n].dur*SR)]),M.integrated_loudness(L['vo'])),'music under voice %.1f dB'%(db(L['mu'][k])-db(L['vo'][k])),'fx/voice %.1f'%(db(L['fx'][act])-db(L['vo'][act])),'demos',[(round(M.integrated_loudness(L['dm'][int(g['t0']*SR):int(g['t1']*SR)]),1),round(float(np.abs(L['dm'][int(g['t0']*SR):int(g['t1']*SR)]).max()),2)) for g in S[n].gaps],flush=True)
    else:
        first,_=sf.read(os.path.join(os.path.dirname(os.path.abspath(__file__)),'scene-01-approved-mix.wav'),always_2d=True); fr=lambda t: round(t*24)/24; T0=round(99.5*24)*2000; off=[T0]; 
        for n in range(2,11): off.append(off[-1]+round(S[n].dur*24)*2000)
        o=np.zeros((off[-1]+int(TAIL*SR),2)); st_={q:np.zeros_like(o) for q in('vo','dm','fx','mu')}
        for n in range(2,11):
            for q in st_: x,_=sf.read(f'out/a_{n:02d}_{q}.wav',always_2d=True); i=off[n-2]; m=min(len(x),len(o)-i); st_[q][i:i+m]+=x[:m]
        o=sum(st_.values()); i7=off[7-2+1]; c=int((S[7].gaps[3]['t0']+S[7].gaps[3]['cut'])*SR)+off[7-2]; 
        G=10**((-15.5-M.integrated_loudness(o[T0:off[-1]]))/20); 
        for _ in range(3): z=limit(o*G); L=M.integrated_loudness(z[T0:off[-1]]); G*=10**((-15.5-L)/20)
        z=limit(o*G); z[:T0]=0; f=first[:T0]; z[:len(f)]+=f; z=z[:off[-1]]; z[-int(.5*SR):]*=np.linspace(1,0,int(.5*SR))[:,None]
        sf.write('out/final.wav',z,SR,subtype='PCM_24'); print('final %.1f LUFS, peak %.3f, %.2f s, gain %.1f dB'%(M.integrated_loudness(z),np.abs(z).max(),len(z)/SR,20*np.log10(G)))
