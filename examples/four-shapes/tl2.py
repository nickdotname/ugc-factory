"""Clock for video 2 (four shapes), scene 1. Same idea as timeline.py: every shot and sound hangs off a word."""
import json,re,sys,os,numpy as np
V_=os.path.dirname(os.path.abspath(__file__))+'/voice/'
ORDER=['v2-1a','v2-1b','v2-1c','v2-1d','v2-1e']
LEAD=2.3; GAP={'v2-1b':.75,'v2-1c':.70,'v2-1d':.55,'v2-1e':.50}; TAIL=1.5
# extra room inside a line, put in the silence after this word: (line, word index) -> seconds
ROOM={('v2-1b','in.'):1.25,('v2-1c','back:'):.10,('v2-1d','notes.'):.25,('v2-1a','at.'):.35}
class Scene:
    def __init__(s):
        import soundfile as sf
        t=LEAD; s.words=[]; s.chunks=[]
        for n in ORDER:
            t+=GAP.get(n,0); W=json.load(open(V_+n+'.json')); L=sf.info(V_+n+'.wav').duration if os.path.exists(V_+n+'.wav') else W[-1][2]+.12; s.chunks.append((n,V_+n+'.wav',t)); s.words+=[(w,a+t,b+t) for w,a,b in W]; t+=L
        s.dur=round((t+TAIL)*24)/24; s.key=[re.sub(r'[^a-z0-9]','',w[0].lower()) for w in s.words]
    def w(s,ph,k=0,end=False):
        p=[re.sub(r'[^a-z0-9]','',q.lower()) for q in ph.split()]; h=[i for i in range(len(s.key)-len(p)+1) if s.key[i:i+len(p)]==p]
        if len(h)<=k: raise KeyError(ph)
        return s.words[h[k]+len(p)-1][2] if end else s.words[h[k]][1]
if __name__=='__main__':
    S=Scene(); print(round(S.dur,2)); print(' '.join(f'{w}@{a:.2f}' for w,a,b in S.words))
