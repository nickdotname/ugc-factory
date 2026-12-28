"""Clock for video 3, scenes 2 to 10. S4(n).w('phrase'). Pieces that aren't recorded yet get estimated word times, so shots can be drawn early."""
import json,re,sys,os,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); V_=HERE+'/voice/v3-'
# scene: (lead, [(piece, gap before)], tail). A gap named by a demo: s.d['name'] is where that demo starts
PLAN={2:(.60,[('2a',0),('two',2.9),('2b',.0),('tape',5.3),('2c',.0),('2d',.75),('four',2.9),('2e',.0)],2.6),
3:(.60,[('3a',0),('ther',4.3),('3b',.0),('3c',.75),('3d',.65),('3e',.80)],1.3),
4:(.50,[('4a',0),('4b',.65),('keys',3.9),('4c',.0),('4d',.65),('plates',7.4),('4e',.0)],1.1),
5:(.50,[('5a',0),('slow',4.0),('5b',.0),('fast',8.2),('5c',.0),('5d',.80),('rand',3.5),('5e',.0)],1.2),
6:(.50,[('6a',0),('6b',.70),('carve',4.6),('6c',.0),('fold',4.6),('6d',.0),('guess',6.0),('6e',.0),('6f',.75)],1.1),
7:(.50,[('7a',0),('flat',3.3),('7b',.0),('three',5.0),('7c',.0),('7d',.70),('bongo',4.7)],.5),
8:(.50,[('8a',0),('8b',.65),('8c',.70),('lines',7.2),('8d',.0),('8e',.70)],1.1),
9:(.60,[('9a',0),('9b',.80),('9c',.70),('ther',5.2),('9d',.0)],2.0),
10:(.60,[('10a',0),('10b',.90),('piano',6.0),('10c',.0),('10d',.90)],13.0)}
ROOM={}
_all={p['name']:p['text'] for p in json.load(open(HERE+'/lines.json'))}
def est(p):
    t=re.sub(r'\[.*?\]','',_all['v3-'+p]).split(); W=[]; x=.12
    for w in t:
        q=re.sub(r'[^A-Za-z0-9]','',w); d=.075+.052*len(q)+(.10 if q.isdigit() else 0); W.append((w,x,x+d)); x+=d+.035+(.62 if w.endswith('...') else .42 if w[-1] in '.?!' or w.endswith('."') else .22 if w[-1]==',' else 0)
    return W,x-.3
class Sc:
    def __init__(s,n):
        import soundfile as sf
        lead,ps,tail=PLAN[n]; t=lead; s.n=n; s.words=[]; s.chunks=[]; s.d={}; s.real=True
        for p,g in ps:
            if not p[0].isdigit(): s.d[p]=t+.12; t+=g; continue
            t+=g; f=V_+p+'.wav'
            if os.path.exists(V_+p+'.json'): W=json.load(open(V_+p+'.json')); L=sf.info(f).duration if os.path.exists(f) else W[-1][2]+.12; f=f if os.path.exists(f) else None
            else: W,L=est(p); f=None; s.real=False
            s.chunks.append((f,0.,L,t)); s.words+=[(w,a+t,b+t) for w,a,b in W]; t+=L
        s.dur=round((t+tail)*24)/24; s.key=[re.sub(r'[^a-z0-9]','',w[0].lower()) for w in s.words]
    def w(s,ph,k=0,end=False):
        p=[re.sub(r'[^a-z0-9]','',q.lower()) for q in ph.split()]; h=[i for i in range(len(s.key)-len(p)+1) if s.key[i:i+len(p)]==p]
        if len(h)<=k: raise KeyError(ph)
        return s.words[h[k]+len(p)-1][2] if end else s.words[h[k]][1]
_c={}
def S4(n):
    if n not in _c: _c[n]=Sc(n)
    return _c[n]
if __name__=='__main__':
    t=58.625
    for n in PLAN: S=S4(n); print('---',n,'at %d:%05.2f'%(t//60,t%60),'dur %.2f'%S.dur,'REAL' if S.real else 'estimated',{k:round(v,2) for k,v in S.d.items()}); t+=S.dur; print(' '.join(f'{w}@{a:.1f}' for w,a,b in S.words)) if len(sys.argv)>1 and str(n) in sys.argv[1:] else None
    print('total %d:%04.1f'%(t//60,t%60))
