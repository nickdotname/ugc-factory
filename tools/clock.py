"""One clock for picture and sound. from clock import S; s=S(2); s.w('some words') is when they start, s.w('words',end=True) when they end, s.w('the',3) the fourth 'the'.
s.d['name'] is where a demo starts. Lines that aren't recorded yet get estimated times, so shots can be drawn first; once the voice is in, everything moves to the real words by itself."""
import json,re,sys,os
import video
def key(w): return re.sub(r'[^a-z0-9]','',w.lower())
def lines(): return {p['name']:p['text'] for p in json.load(open(os.path.join(video.folder(),'lines.json')))}
def est(text):
    W=[]; x=.12
    for w in re.sub(r'\[.*?\]','',text).split():
        q=re.sub(r'[^A-Za-z0-9]','',w); d=.075+.052*len(q)+(.10 if q.isdigit() else 0); W.append((w,x,x+d)); x+=d+.035+(.62 if w.endswith('...') else .42 if w[-1] in '.?!' or w.endswith('."') else .22 if w[-1]==',' else 0)
    return W,x-.3
class Sc:
    """words: (word, start, end). chunks: (sound file or None, from, to, where it goes)"""
    def __init__(s,n):
        from plan import PLAN; import plan; ROOM=getattr(plan,'ROOM',{}); V=os.path.join(video.folder(),'voice',''); T=lines()
        lead,ps,tail=PLAN[n]; t=lead; s.n=n; s.words=[]; s.chunks=[]; s.d={}; s.real=True
        for p,g in ps:
            if p not in T: s.d[p]=t+.12; t+=g; continue          # a name that isn't a line is a demo, g seconds long
            t+=g; f=V+p+'.wav'; j=V+p+'.json'; cut=[]; off=0.
            if os.path.exists(j): W=json.load(open(j)); L=W[-1][2]+.12
            else: W,L=est(T[p]); s.real=False
            if os.path.exists(f): import soundfile as sf; L=sf.info(f).duration
            else: f=None
            Z=[]
            for i,(w,a,b) in enumerate(W):
                Z.append((w,a+off+t,b+off+t)); x=ROOM.get((p,w),0)
                if x and i+1<len(W): cut.append(((b+W[i+1][1])/2,x)); off+=x
            u=0.; at=t
            for c,x in cut: s.chunks.append((f,u,c,at)); at+=c-u+x; u=c
            s.chunks.append((f,u,L,at)); s.words+=Z; t+=L+off
        s.dur=round((t+tail)*24)/24; s.key=[key(w[0]) for w in s.words]
    def w(s,ph,k=0,end=False):
        p=[key(q) for q in ph.split()]; h=[i for i in range(len(s.key)-len(p)+1) if s.key[i:i+len(p)]==p]
        if len(h)<=k: raise KeyError(f'scene {s.n} never says: {ph}')
        return s.words[h[k]+len(p)-1][2] if end else s.words[h[k]][1]
_c={}
def S(n):
    if n not in _c: _c[n]=Sc(n)
    return _c[n]
def starts(): 
    t=0.; o={}
    for n in video.scenes(): o[n]=t; t+=S(n).dur
    return o,t
if __name__=='__main__':
    video.use(sys.argv[1]); o,tot=starts()
    for n,t in o.items():
        s=S(n); print(f'scene {n} starts {int(t//60)}:{t%60:05.2f}, lasts {s.dur:.2f} s,','recorded' if s.real else 'estimated',{k:round(v,2) for k,v in s.d.items()} or '')
        if sys.argv[2:]==[str(n)]: print('  '+' '.join(f'{w}@{a:.2f}' for w,a,b in s.words))
    print(f'whole video {int(tot//60)}:{tot%60:04.1f}')
