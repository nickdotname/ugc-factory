"""Clock for video 3 (piano keys), scene 1: every shot and sound hangs off a word."""
import json,re,sys,os,numpy as np
V_=os.path.dirname(os.path.abspath(__file__))+'/voice/'; SR=48000
ORDER=['v3-1a','v3-1b','v3-1c','v3-1d','v3-1e']
LEAD=1.75; GAP={'v3-1b':6.75,'v3-1c':2.75,'v3-1d':.65,'v3-1e':.60}; TAIL=2.2
ROOM={}
class Scene:
    def __init__(s):
        import soundfile as sf
        t=LEAD; s.words=[]; s.chunks=[]
        for n in ORDER:
            t+=GAP.get(n,0); W=json.load(open(V_+n+'.json')); L=sf.info(V_+n+'.wav').duration if os.path.exists(V_+n+'.wav') else W[-1][2]+.12; s.chunks.append((n,V_+n+'.wav',t,L)); s.words+=[(w,a+t,b+t) for w,a,b in W]; t+=L
        s.dur=round((t+TAIL)*24)/24; s.key=[re.sub(r'[^a-z0-9]','',w[0].lower()) for w in s.words]
        s.demo=s.chunks[0][2]+s.chunks[0][3]+.12; s.growl=s.chunks[1][2]+s.chunks[1][3]+.10
    def w(s,ph,k=0,end=False):
        p=[re.sub(r'[^a-z0-9]','',q.lower()) for q in ph.split()]; h=[i for i in range(len(s.key)-len(p)+1) if s.key[i:i+len(p)]==p]
        if len(h)<=k: raise KeyError(ph)
        return s.words[h[k]+len(p)-1][2] if end else s.words[h[k]][1]
if __name__=='__main__':
    S=Scene(); print('dur',round(S.dur,2),'demo %.2f growl %.2f'%(S.demo,S.growl)); print(' '.join(f'{w}@{a:.2f}' for w,a,b in S.words))
