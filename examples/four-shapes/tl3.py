"""Clock for video 2, scenes 2 to 10. Everything hangs off a word: S3[n].w('phrase')"""
import json,re,sys,os,numpy as np
V_=os.path.dirname(os.path.abspath(__file__))+'/voice/'
# scene: (lead, [(piece, gap before it)], tail). ROOM: extra silence after a word inside a piece
PLAN={2:(.55,[('2a',0),('2b',1.0),('2c',.65),('2d',.75)],1.0),
3:(.6,[('3a',0),('3b',.65),('3c',.7),('3d',.9),('3e',.6)],1.0),
4:(.5,[('4a',0),('4b',.65),('4c',.6),('4d',5.2),('4e',.8)],1.0),
5:(.6,[('5a',0),('5b',.9),('5c',.8),('5d',2.4),('5e',1.0)],1.7),
6:(.5,[('6a',0),('6b',.6),('6c',.7),('6d',1.0),('6e',1.0),('6f',.8)],1.0),
7:(.5,[('7a',0),('7b',.9)],1.0),
8:(.7,[('8a',0),('8b',.6),('8c',.9)],1.0),
9:(.6,[('9a',0),('9b',.6),('9c',.7),('9d',.9)],1.1),
10:(2.6,[('10a',0),('10b',1.5)],12.0)}
ROOM={('5d','tunnel.'):.9,('5d','spiral.'):.9,('6d','settles...'):1.9,('8b','INTO'):0.,('10a','there.'):.7,('2a','flickers.'):.5,('4a','too.'):.3,('5a','eight.'):.5,('5a','three.'):.5,('10b','on.'):.5}
class Sc:
    def __init__(s,n):
        import soundfile as sf
        lead,ps,tail=PLAN[n]; t=lead; s.n=n; s.words=[]; s.chunks=[]   # chunks: (file, from, to, at)
        for p,g in ps:
            t+=g; f=V_+'v2-'+p+'.wav'; W=json.load(open(V_+'v2-'+p+'.json')); L=sf.info(f).duration if os.path.exists(f) else W[-1][2]+.12; cut=[]; off=0.; T=[]
            for i,(w,a,b) in enumerate(W):
                T.append((w,a+off,b+off)); x=ROOM.get((p,w),0)
                if x and i+1<len(W): cut.append(((b+W[i+1][1])/2,x)); off+=x
            u=0.;at=t
            for c,x in cut: s.chunks.append((f,u,c,at)); at+=c-u+x; u=c
            s.chunks.append((f,u,L,at)); s.words+=[(w,a+t,b+t) for w,a,b in T]; t+=L+off
        s.dur=round((t+tail)*24)/24; s.key=[re.sub(r'[^a-z0-9]','',w[0].lower()) for w in s.words]
    def w(s,ph,k=0,end=False):
        p=[re.sub(r'[^a-z0-9]','',q.lower()) for q in ph.split()]; h=[i for i in range(len(s.key)-len(p)+1) if s.key[i:i+len(p)]==p]
        if len(h)<=k: raise KeyError(ph)
        return s.words[h[k]+len(p)-1][2] if end else s.words[h[k]][1]
_c={}
def S3(n):
    if n not in _c: _c[n]=Sc(n)
    return _c[n]
if __name__=='__main__':
    t=63.125
    for n in PLAN: S=S3(n); print('---',n,'at %d:%05.2f'%(t//60,t%60),'dur',S.dur); t+=S.dur; print(' '.join(f'{w}@{a:.1f}' for w,a,b in S.words))
    print('total',t)
