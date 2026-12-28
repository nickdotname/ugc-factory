"""Drew, line by line. The voice key lives in the ugc-factory repository's secrets, so recording means pushing the lines to its branch youtube-voice-try; its own workflow records them and keeps them on the branch voice-cache.
  voice.py cost VIDEO           what is not recorded yet, and what it costs
  voice.py status VIDEO         credits spent today by every page together, and whether a recording is running
  voice.py send VIDEO --credits N [LINE ...]   SPENDS CREDITS. Only after your person said yes to N credits. Add --dry to try it without pushing
  voice.py fetch VIDEO [LINE ...]              brings the recordings home, levels them, and checks every word"""
import sys,os,re,json,glob,tempfile,subprocess,base64,math,datetime,numpy as np
import video
from repo import git,fetch,read,names,U
cmd,V=sys.argv[1:3]; A=sys.argv[3:]; video.use(V); BR='youtube-voice-try'; RATE=.20; DAY=3200; SR=48000
L=json.load(open(os.path.join(video.folder(),'lines.json'))); VO=os.path.join(video.folder(),'voice'); os.makedirs(VO,exist_ok=True); cost=lambda t: math.ceil(len(t)*RATE)
TIP=fetch('voice-cache'); CACHE=[f for f in names(TIP) if f.startswith('reads/')]
today=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'); spent=lambda day=None,page=None: sum(int(f.split('.')[-2]) for f in CACHE if (day is None or f.split('/')[1]==day) and (page is None or f.split('/')[2].startswith(page+'.')))
def kept():
    """every reading of ours that exists, by its text"""
    F=[f for f in CACHE if f.split('/')[2].startswith('youtube.')]; o={}
    if not F: return o
    r=git('cat-file','--batch',input=''.join(f'{TIP}:{f}\n' for f in F).encode()); i=0
    for f in F: j=r.index(b'\n',i); n=int(r[i:j].split()[-1]); d=json.loads(r[j+1:j+1+n]); o[d['text']]=d; i=j+1+n+1
    return o
def left(): return DAY-spent(today)
# ---- making a raw reading sit well: even out the level phrase by phrase, give sentence ends some air
def quiet(y,u,z):
    from scipy.ndimage import uniform_filter1d
    e=np.sqrt(np.maximum(uniform_filter1d(y**2,480),0)); a,b=max(0,int(u*SR)),min(len(y),int(z*SR)); th=max(.004,.03*np.percentile(e,95)); best=(a+int(np.argmin(e[a:b])),)*2; s=None
    for i in range(a,b,48):
        if e[i]<th: s=i if s is None else s
        elif s is not None:
            if i-s>best[1]-best[0]: best=(s,i)
            s=None
    if s is not None and b-s>best[1]-best[0]: best=(s,b)
    return best
def piece(mp3,words):
    from scipy.ndimage import uniform_filter1d
    y=np.frombuffer(subprocess.run(['ffmpeg','-nostdin','-v','error','-i',mp3,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'f4').astype(float); w=[[a,max(0,b-.03),c] for a,b,c in words]; seg=[];c=[]
    for q in w:
        c.append(q)
        if re.search(r'[.,?!]"?$',q[0]): seg.append(c);c=[]
    if c: seg.append(c)
    g=np.zeros(len(y))
    for i,c in enumerate(seg):
        a=0 if i==0 else int((seg[i-1][-1][2]+c[0][1])/2*SR); b=len(y) if i==len(seg)-1 else int((c[-1][2]+seg[i+1][0][1])/2*SR); x=y[int(c[0][1]*SR):int(c[-1][2]*SR)]; e=np.sqrt(np.maximum(uniform_filter1d(x**2,2400),0)); l=20*np.log10(np.sqrt((x[e>e.max()*.15]**2).mean())+1e-9); g[a:b]=np.clip(.47*(-17.5-l)+max(0,-27-l)*.4,-4,11)
    y=y*10**(uniform_filter1d(g,int(.12*SR))/20); ins=[]
    for k in range(len(w)-1):
        t=w[k][0]; need=.38 if re.search(r'[^.][.?!]"?$',t) else .32 if t.endswith('...') else 0
        if need: s,e=quiet(y,w[k][2]-.15,w[k+1][1]+.12); have=(e-s)/SR; ins+=[((s+e)//2,need-have,k+1)] if have<need-.03 else []
    out=[];last=0
    for at,gap,k in ins:
        s=y[last:at].copy(); s[-120:]*=np.linspace(1,0,120); s[:120]*=np.linspace(0,1,120); out+=[s,np.zeros(int(gap*SR))]; last=at
        for q in w[k:]: q[1]+=gap; q[2]+=gap
    s=y[last:].copy(); s[:120]*=np.linspace(0,1,120); out.append(s); y=np.concatenate(out)
    on=np.flatnonzero(np.sqrt(np.maximum(uniform_filter1d(y**2,480),0))>.004); a,b=max(0,on[0]-int(.03*SR)),min(len(y),on[-1]+int(.12*SR)); y=y[a:b]; y[:240]*=np.linspace(0,1,240); y[-480:]*=np.linspace(1,0,480); return y,[[p,q-a/SR,r-a/SR] for p,q,r in w]
def polish(name,d):
    import soundfile as sf,tempfile
    T=tempfile.mkdtemp(); open(T+'/a.mp3','wb').write(base64.b64decode(d['audio'])); y,w=piece(T+'/a.mp3',d['words']); sf.write(T+'/r.wav',y,SR,subtype='FLOAT')
    subprocess.run(['ffmpeg','-v','error','-y','-i',T+'/r.wav','-af','highpass=f=75,equalizer=f=250:t=q:w=1:g=-1,deesser=i=0.25,acompressor=threshold=0.12:ratio=2.2:attack=6:release=110,treble=f=9000:g=1','-c:a','pcm_f32le',T+'/p.wav'],check=True); x,_=sf.read(T+'/p.wav'); x=x*.115/np.sqrt((x[np.abs(x)>.02]**2).mean()); x=np.tanh(x*1.5)/1.5
    sf.write(os.path.join(VO,name+'.wav'),x,SR,subtype='PCM_24'); json.dump(w,open(os.path.join(VO,name+'.json'),'w')); return x
if cmd=='cost':
    K=kept(); N=[p for p in L if p['text'] not in K]
    for p in N: print(f"{p['name']}: {cost(p['text'])}")
    print(f"{len(L)} lines, {len(L)-len(N)} recorded, {len(N)} to go: about {sum(cost(p['text']) for p in N)} credits. Left today for every page together: {left()}")
elif cmd=='status':
    print(f'spent today by every page together: {spent(today)} of {DAY}, of which YouTube {spent(today,"youtube")}. The count starts again at 00:00 UTC (7 PM in New York in winter, 8 PM in summer).')
    r=subprocess.run(['gh','api','repos/nickdotname/ugc-factory/actions/workflows/youtube_voice_try.yml/runs?per_page=1','--jq','.workflow_runs[0]|[.status,.conclusion,.created_at,.display_title]|@tsv'],capture_output=True,text=True); print('last recording run:',r.stdout.strip() or 'could not look: '+r.stderr.strip()[:200])
elif cmd=='send':
    if '--credits' not in A: sys.exit('Say how many credits your person agreed to: --credits N')
    i=A.index('--credits'); ok=int(A[i+1]); only=A[:i]+A[i+2:]; dry='--dry' in only; only=[x for x in only if x!='--dry']; K=kept(); N=[p for p in L if p['text'] not in K and (not only or p['name'] in only)]; c=sum(cost(p['text']) for p in N)
    if not N: sys.exit('Nothing to record.')
    if c>ok: sys.exit(f'These lines cost about {c}, more than the {ok} agreed to.')
    if c>left(): sys.exit(f'These lines cost about {c}, and only {left()} are left today. Send fewer lines, or wait for the reset.')
    tip=fetch(BR); src=read(tip,'studio/youtube/read.py').decode(); m=re.search(r'CAP, TODAY, RATE = (\d+), (\d+),',src)
    if not m: sys.exit('read.py on '+BR+' has changed, so its limits have to be set by hand.')
    new={'studio/youtube/read.py':src.replace(m.group(0),f'CAP, TODAY, RATE = {spent(None,"youtube")+c}, {spent(today,"youtube")+c},'),'studio/youtube/pieces.json':json.dumps([dict(p) for p in N],indent=1,ensure_ascii=False)}
    with tempfile.TemporaryDirectory() as T:                # a commit on top of that branch, made without touching your files
        e={'GIT_INDEX_FILE':os.path.join(T,'index')}; git('read-tree',tip,env=e)
        for p,x in new.items(): b=git('hash-object','-w','--stdin',input=x.encode()).decode().strip(); git('update-index','--cacheinfo',f'100644,{b},{p}',env=e)
        tree=git('write-tree','--missing-ok',env=e).decode().strip()
    com=git('commit-tree',tree,'-p',tip,'-m',f'YouTube narrator: {video.name()}, {len(N)} lines').decode().strip(); print(git('diff-tree','--no-commit-id','-r','--name-only',com).decode().strip())
    if dry: print(f'dry run: {len(N)} lines, about {c} credits, nothing pushed'); sys.exit()
    git('push','-q','origin',f'{com}:refs/heads/{BR}'); print(f'sent {len(N)} lines, about {c} credits. Wait for the run to finish (voice.py status), then fetch.')
elif cmd=='fetch':
    K=kept(); got=0
    for p in L:
        if A and p['name'] not in A: continue
        if p['text'] not in K: print(p['name'],'is not recorded'); continue
        if not A and os.path.exists(os.path.join(VO,p['name']+'.wav')) and json.load(open(os.path.join(VO,p['name']+'.txt.json')))==p['text']: continue
        x=polish(p['name'],K[p['text']]); json.dump(p['text'],open(os.path.join(VO,p['name']+'.txt.json'),'w')); got+=1
        try: from words import compare; bad=compare(p['text'],x,SR)
        except SystemExit as e: bad=e
        print(p['name'],f'{len(x)/SR:.1f} s',bad or 'every word is there',flush=True)
    print(got,'fetched')
