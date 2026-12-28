"""One clock for picture and sound. Scenes are chunks of narration with gaps for the demos; every shot and effect hangs off a word.
Uses the recorded voice in V when it is there, otherwise an estimate of how long the words take."""
import json,re,os,glob
D=os.path.dirname(os.path.abspath(__file__))+'/'; TXT=json.load(open(D+'directions.json'))['scenes']
# length of each demo gap, in the order they come, with the moments inside it that picture and sound share
GAPS={2:[dict(L=3.6,clap=.5,echo=1.1),dict(L=3.9,clap=.5),dict(L=6.6,big=.5,small=4.3)],
 3:[dict(L=5.6,clap=1.0,echo=1.5,show=4.2)],
 4:[dict(L=6.2,clap=.9),dict(L=11.6,fast=.3,slow=4.6),dict(L=8.0,pop=1.0)],
 5:[dict(L=12.0,a=.3,b=6.8,c=9.7),dict(L=9.0,a=.4,b=2.6,c=6.3)],
 6:[dict(L=6.4),dict(L=8.4,up=2.0,down=6.6),dict(L=9.6,door=4.6)],
 7:[dict(L=6.4,one=.4,two=2.6),dict(L=7.4,c=(.4,2.0,3.6,5.2),d=(.133,.25,.40,.60)),dict(L=7.6),dict(L=10.0,say=.4,cut=9.2)],
 8:[dict(L=9.0),dict(L=10.6,a=.3,b=3.7,c=7.1),dict(L=10.4,t=(.3,2.7,5.1,7.5))],
 9:[dict(L=6.4,pop=.9),dict(L=17.0,two=.5,fifty=3.2,more=6.2,voice=8.6)],
 10:[dict(L=7.4),dict(L=15.0,clap=.35)]}
LEAD={n:.5 for n in range(2,11)}; LEAD.update({4:.6,6:.6,9:.2,10:.4}); BETWEEN=.42; TAIL={n:.55 for n in range(2,11)}; TAIL.update({7:.0,10:0.})
def clean(s): return re.sub(r'\s+',' ',re.sub(r'\[[^\]]*\]','',s)).strip()
def est(s):
    out=[];t=0.
    for w in clean(s).split(' '):
        d=.13+.052*len(re.sub(r'\W','',w)); out.append([w,round(t,3),round(t+d,3)]); t+=d+.03
        if w.endswith('...'): t+=.42
        elif w[-1] in '.?!' or w[-2:] in('."',): t+=.40
        elif w[-1] in ',:': t+=.18
    return [[w,round(a*.84,3),round(b_*.84,3)] for w,a,b_ in out]
def rec(n,name):
    """(wav, words) for a recorded chunk, or None"""
    j=glob.glob(D+f'voice/{name}.json')
    return (j[0][:-5]+'.wav',json.load(open(j[0]))) if j else None
class Scene:
    def __init__(s,n):
        s.n=n; s.words=[]; s.gaps=[]; s.chunks=[]; t=LEAD[n]; gi=0; prev=None
        for it in TXT[str(n)]:
            if isinstance(it,str):
                g=dict(GAPS[n][gi]); gi+=1; g['t0']=t+.05; g['t1']=t+.05+g['L']; s.gaps.append(g); t=g['t1']; prev='g'
            else:
                if prev=='v': t+=BETWEEN
                r=rec(n,it[0]); W=r[1] if r else est(it[1]); a0=W[0][1]; W=[(w,a-(0 if r else 0),b) for w,a,b in W]; s.chunks.append((it[0],r[0] if r else None,t)); s.words+=[(w,a+t,b+t) for w,a,b in W]; t=s.words[-1][2]+.12; prev='v'
        s.dur=t+TAIL[n]; s.key=[re.sub(r"[^a-z0-9]",'',w[0].lower()) for w in s.words]
    def w(s,ph,k=0,end=False):
        """start (or end) of the k-th time a phrase is said"""
        p=[re.sub(r"[^a-z0-9]",'',q.lower()) for q in ph.split()]; hits=[i for i in range(len(s.key)-len(p)+1) if s.key[i:i+len(p)]==p]
        if len(hits)<=k: raise KeyError((s.n,ph,' '.join(s.key)[:3000]))
        return s.words[hits[k]+len(p)-1][2] if end else s.words[hits[k]][1]
    def g(s,i,k='t0'): v=s.gaps[i]; return v[k] if k in('t0','t1') else (v['t0']+v[k] if not isinstance(v[k],tuple) else tuple(v['t0']+q for q in v[k]))
S={n:Scene(n) for n in range(2,11)}
if __name__=='__main__':
    print({n:round(q.dur,1) for n,q in S.items()},'total',round(99.5+sum(q.dur for q in S.values()),1), 'recorded',sum(c[1] is not None for q in S.values() for c in q.chunks))
