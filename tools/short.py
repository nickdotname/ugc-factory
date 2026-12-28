"""Tall Shorts (1080 x 1920, under 60 seconds) cut from a video's own scenes. Every frame is drawn again with a tall camera, so nothing is cropped from the wide video.
short.py VIDEO NAME sheet OUT.png [every]    small stills
short.py VIDEO NAME words                    length and captions
short.py VIDEO NAME                          draws it, mixes it, and packs it under 10 MB into build/VIDEO/NAME-short.mp4
The cuts are in videos/VIDEO/shorts.py (videos/starter/shorts.py explains the fields). The scenes' sounds must exist (make.py sound)."""
import sys,os,re,glob,subprocess
import video; VID,name=sys.argv[1:3]; video.use(VID)
import kit; from parts import *
from clock import S
import importlib.util; _s=importlib.util.spec_from_file_location('video_shorts',os.path.join(video.folder(),'shorts.py')); _m=importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); SHORTS=_m.SHORTS
kit.labels=lambda im,T,L: im        # the wide video's own words are drawn again below
kit.small=lambda im,q,k=1.: im
class Tall(Film2):
    """k: share of the wide picture's width that stays in view; cx, cy: where to look, in half widths and half heights of the wide picture"""
    fr=dict(k=.56,cx=0.,cy=-.15); u=0.; lt=0.
    def __init__(s,W=1080,H=1920,ss_=2):
        super().__init__(W,H,ss_); s.R.par['lw']=1.75*3840/2160*1.05
    def go(s,w,e,t,f,extra=(),sun=True,roll=0,**kw):
        g=lambda v: v(s.lt,s.u) if callable(v) else v
        k,cx,cy=(float(g(s.fr.get(q,d))) for q,d in(('k',.56),('cx',0.),('cy',-.15))); ty=math.tan(math.radians(f)/2); tx=ty*16/9; hx=tx*k; hy=hx*s.H/s.W
        P=persp(f,s.asp,.05,600); P[0,0]=1/hx; P[1,1]=1/hy; P[0,2]=cx*tx/hx; P[1,2]=cy*ty/hy
        R=s.R; R.objs=w.objs; R.set_light(**w.light); ob=[Obj(R,m,cast=c) for m,c in extra if m.n]
        im=R.render(lookat(e,t,roll=roll),P,np.asarray(e,float),extra=ob,sun=sun,**{**w.kw,**kw,**s.fr.get('kw',{})}); [release(o) for o in ob]; return im
class Cut:
    def __init__(s,name):
        d=SHORTS[name]; s.name=name; s.d=d; s.seg=[]; t=0.
        for q in d['seg']: L=q['b']-q['a']+q.get('hold',0); s.seg.append(dict(q,t0=t,t1=t+L)); t+=L
        at=lambda v: s.seg[v[0]]['t0']+v[1] if isinstance(v,tuple) else v; s.lab=[(at(a),at(b_),l,o) for a,b_,l,o in d.get('lab',())]; s.dur=t; s.N=round(t*24); s.words=s._words()
    def at(s,t): return next((q for q in s.seg if q['t0']<=t<q['t1']),s.seg[-1])
    def _words(s):
        out=[]
        for q in s.seg:
            if q.get('quiet'): continue
            W=S(q['n']).words
            for w,a,b_ in W:
                if a>=q['a']-.06 and b_<=q['b']+.12 and a<q['b']-.05: out.append([w,q['t0']+a-q['a'],q['t0']+min(b_,q['b'])-q['a']])
        # write numbers the way people read them
        cl=lambda x: re.sub(r'[^a-z0-9\-]','',x.lower()); keep=s.d.get('caps',())
        o=[];i=0; rep=[([cl(x) for x in k.split()],v) for k,v in s.d.get('say',{}).items()]
        while i<len(out):
            for k,v in rep:
                if [cl(w[0]) for w in out[i:i+len(k)]]==k: 
                    pu=re.search(r'[.,:?!]+["”]?$',out[i+len(k)-1][0]); vs=v.split(' '); a,b_=out[i][1],out[i+len(k)-1][2]
                    for j,x in enumerate(vs): o.append([x+(pu.group(0) if pu and j==len(vs)-1 and not x.endswith(pu.group(0)) else ''),a+(b_-a)*j/len(vs),a+(b_-a)*(j+1)/len(vs)])
                    i+=len(k); break
            else:
                w=out[i][0]; w=w.lower() if len(re.sub(r'[^A-Za-z]','',w))>1 and w.upper()==w and re.sub(r'[^A-Za-z]','',w) not in keep else w
                if w.lower()=='i': w='I'
                o.append([w,out[i][1],out[i][2]]); i+=1
        if o: o[0][0]=o[0][0][0].upper()+o[0][0][1:]
        for i in range(1,len(o)):
            if o[i-1][0].rstrip('"”')[-1:] in '.?!' and not o[i-1][0].endswith('...'): o[i][0]=o[i][0][0].upper()+o[i][0][1:]
        return o
    def chunks(s):
        """one short line at a time: whole phrases where they fit, never left hanging on a small word"""
        weak={'a','an','the','of','in','to','and','was','is','at','it','that','so','for','with','from','his','its','or','as','but','on','be','were','more','two','three','because','who','until','her','he','you'}
        cln=lambda x: re.sub(r'[^A-Za-z0-9\']','',x).lower(); mx=s.d.get('wide',18); G=[];c=[]
        for i,w in enumerate(s.words):
            if c and w[1]-c[-1][2]>.7: G.append(c); c=[]
            c.append(w)
            if re.search(r'[.?!:]["”]?$',w[0]) and not w[0].endswith('...'): G.append(c); c=[]
        if c: G.append(c)
        out=[]
        for g in G:
            n=len(g); best=[(0,None)]+[(1e9,None)]*n
            for j in range(1,n+1):
                for i in range(max(0,j-5),j):
                    q=g[i:j]; L=len(' '.join(x[0] for x in q)); 
                    if L>mx and j-i>1: continue
                    c=(max(0,13-L)/4)**2+1.2; dur=q[-1][2]-q[0][1]; c+=6*max(0,.55-dur)
                    if j<n and cln(q[-1][0]) in weak and not re.search(r'[,.]',q[-1][0][-1]): c+=5
                    if j<n and re.search(r'(,|\.\.\.)$',q[-1][0]): c-=2.5
                    c+=sum(7 for x in q[:-1] if re.search(r'(,|\.\.\.)["”]?$',x[0]))
                    if best[i][0]+c<best[j][0]: best[j]=(best[i][0]+c,i)
            j=n; r=[]
            while j: i=best[j][1]; r.append(g[i:j]); j=i
            out+=r[::-1]
        return out
# ---------------------------------------------------------------- words on screen
YEL=(255,214,61,255); WHT=(255,250,240,255); INKC=(30,18,30,255)
def fit(d,s_,w,size,maxw):
    while size>20 and font(w,size).getlength(s_)>maxw: size-=2
    return size
def caption(im,cut,t):
    if not hasattr(cut,'C'): cut.C=cut.chunks()
    C=cut.C; i=next((i for i,c in enumerate(C) if c[0][1]-.06<=t<(min(C[i+1][0][1]-.06,c[-1][2]+.55) if i+1<len(C) else c[-1][2]+.55)),None)
    if i is None: return im
    c=C[i]
    if cut.at(t) is not cut.at(max(0,c[-1][1])) : return im
    H,W=im.shape[:2]; q=W/1080; I=Image.fromarray(im).convert('RGBA'); O=Image.new('RGBA',I.size,(0,0,0,0)); d=ImageDraw.Draw(O)
    ws=[re.sub(r'\.\.\.$','',x[0]).replace('"','').rstrip(',') for x in c]; ws=[x.rstrip('.') for x in ws]; tx=' '.join(ws); sz=fit(d,tx,'700',int(84*q),int(800*q)); f=font('700',sz); sp=f.getlength(' '); X=(W-f.getlength(tx))/2; y=int(cut.at(t).get('capy',cut.d.get('capy',1345))*q)
    k=back((t-c[0][1]+.06)/.16); y+=int(14*q*(1-min(k,1)))
    for j,(x,w) in enumerate(zip(ws,c)):
        on=w[1]-.08<=t<(c[j+1][1]-.08 if j+1<len(c) else 1e9); d.text((X,y),x,font=f,fill=YEL if on else WHT,stroke_width=max(1,int(11*q)),stroke_fill=INKC,anchor='ls'); X+=f.getlength(x)+sp
    for j,(x,w) in enumerate(zip(ws,c)): pass
    I.alpha_composite(O); return np.array(I.convert('RGB'))
def plate(im,lines,y,k,sizes,cols,x=.5,anchor='ms',maxw=860):
    """big words with an outline, popping in; y is the baseline of the first line, in 1080 wide units"""
    if k<=.02: return im
    H,W=im.shape[:2]; q=W/1080; I=Image.fromarray(im).convert('RGBA'); O=Image.new('RGBA',I.size,(0,0,0,0)); d=ImageDraw.Draw(O); yy=y*q
    for i,(tx,s_,c) in enumerate(zip(lines,sizes,cols)):
        z=fit(d,tx,'700' if s_>=60 else '600',max(8,int(s_*q*min(k,1.12))),int(maxw*q)); d.text((W*x,yy),tx,font=font('700' if s_>=60 else '600',z),fill=c,stroke_width=max(1,int((.13 if s_>=60 else .16)*z)),stroke_fill=INKC,anchor=anchor)
        if i+1<len(lines): yy+=(sizes[i+1]*(1.16 if sizes[i+1]>=60 else 1.42))*q
    if k<1: O.putalpha(O.getchannel('A').point(lambda v:int(v*max(0,min(1,k*1.4)))))
    I.alpha_composite(O); return np.array(I.convert('RGB'))
def endcard(im,cut,t):
    """where to find the rest"""
    a=cut.dur-cut.d.get('card',2.9); 
    if t<a: return im
    k=back((t-a)/.3); H,W=im.shape[:2]; q=W/1080; I=Image.fromarray(im).convert('RGBA'); O=Image.new('RGBA',I.size,(0,0,0,0)); d=ImageDraw.Draw(O); w_,h_=int(820*q),int(250*q); cx,cy=W//2,int(cut.d.get('cardy',395)*q-(1-min(k,1))*60*q); b0=(cx-w_//2,cy-h_//2,cx+w_//2,cy+h_//2)
    d.rounded_rectangle(b0,int(36*q),fill=(30,18,30,235),outline=YEL,width=max(1,int(5*q))); r=int(50*q); px=b0[0]+int(105*q); d.ellipse((px-r,cy-r,px+r,cy+r),fill=YEL); d.polygon([(px-r*.32,cy-r*.5),(px-r*.32,cy+r*.5),(px+r*.55,cy)],fill=INKC)
    x=b0[0]+int(190*q); d.text((x,cy-int(68*q)),'Full video on our channel',font=font('600',int(38*q)),fill=YEL,anchor='lm')
    for i,l in enumerate(cut.d.get('full',())[:2]): z=fit(d,l,'700',int(56*q),int(600*q)); d.text((x,cy+int((-4+66*i)*q)),l,font=font('700',z),fill=WHT,anchor='lm')
    if k<1: O.putalpha(O.getchannel('A').point(lambda v:int(v*max(0,min(1,k*1.5)))))
    I.alpha_composite(O); return np.array(I.convert('RGB'))
def words(im,cut,t):
    for a,b_,lines,opt in cut.lab:
        if a<=t<b_: 
            k=back((t-a)/.25)*(1-ss(b_-.14,b_,t)) if a>0 else 1-ss(b_-.14,b_,t); n=len(lines); im=plate(im,lines,opt.get('y',330),k,opt.get('sizes',[104]+[54]*(n-1)),opt.get('cols',[YEL]+[WHT]*(n-1)),maxw=opt.get('maxw',860))
    im=caption(im,cut,t); return endcard(im,cut,t)
# ---------------------------------------------------------------- one frame
def picture(F,cut,t):
    q=cut.at(t); R=video.scene(q['n']); T=min(q['a']+t-q['t0'],R.dur-1e-3); i=max(k for k,x in enumerate(R.shots) if x[0]<=T+1e-6); a=R.shots[i][0]; b_=R.shots[i+1][0] if i+1<len(R.shots) else R.dur
    F.lt,F.u=T-a,(T-a)/(b_-a); F.fr={**dict(k=.56,cx=0.,cy=-.15),**cut.d.get('fr',{}).get(R.shots[i][1].__name__,{})}; return np.ascontiguousarray(R.frame(F,T+1e-4))
def frame(F,cut,t): return words(picture(F,cut,t),cut,t)
def sound(cut):
    """the finished sound of each piece without its music, and one song under the whole Short"""
    import soundfile as sf,pyloudnorm as pyln; from mixer import scene,limit,loud,db; from synth import SR,hp; from paths import SONGS; from scipy.ndimage import uniform_filter1d
    N=int(round(cut.N/24*SR)); o=np.zeros((N,2)); vo=np.zeros(N); c={}
    for q in cut.seg:
        if q['n'] not in c: s,v,a,fx,dem,mu,Q=scene(q['n']); c[q['n']]=(a+fx+dem,v)
        x,v=c[q['n']]; a=int(q['a']*SR); n=int((q['t1']-q['t0'])*SR); y=x[a:a+n].copy(); f=int(.02*SR); y[:f]*=np.linspace(0,1,f)[:,None]; y[-2*f:]*=np.linspace(1,0,2*f)[:,None]; i=int(q['t0']*SR); y=y[:N-i]; o[i:i+len(y)]+=y; vo[i:i+len(y)]+=v[a:a+len(y)]
    if cut.d.get('song'):
        so,at=cut.d['song']; f=os.path.join(SONGS,so+'.wav')
        if os.path.exists(f):
            x,_=sf.read(f,start=int(at*SR),frames=N,always_2d=True); x=hp(x,42); r=np.sqrt(uniform_filter1d((x**2).mean(1),3*SR)); x*=(10**(-28.5/20)/np.maximum(r**.6*np.sqrt((x**2).mean())**.4,1e-3))[:,None]; env=np.clip(uniform_filter1d(np.abs(vo),SR//4)/.03,0,1)[:len(x)]; x*=(1-.36*env)[:,None]; g=np.ones(len(x)); [g.__setitem__(slice(int(cut.seg[i]['t0']*SR),int(cut.seg[i]['t1']*SR)),.05) for i in cut.d.get('hush',())]; x*=uniform_filter1d(g,SR//3)[:,None]; w=min(len(x),SR//2); x[-w:]*=np.linspace(1,0,w)[:,None]; o[:len(x)]+=x
        else: print('NO SONG',so)
    G=1.
    for _ in range(4): y=limit(o*G,.84); G*=10**(np.clip(-14.5-loud(y),-30,30)/20)
    y=limit(o*G,.84); w=int(.12*SR); y[-w:]*=np.linspace(1,0,w)[:,None]; sf.write(video.build(f'{cut.name}-short.wav'),y,SR,subtype='PCM_24'); print(f'sound {loud(y):.1f} LUFS')
if __name__=='__main__':
    cut=Cut(name); m=sys.argv[3] if len(sys.argv)>3 else 'all'; D=video.build('short-'+name); LW=1.75*3840/2160*1.05
    if m=='words': print(f'{cut.dur:.2f} s'); print(' | '.join(' '.join(w[0] for w in c) for c in cut.chunks()))
    elif m=='sheet':
        F=Tall(270,480,2); F.R.par['lw']=1.75*3840/540*.5; ev=float(sys.argv[5]) if len(sys.argv)>5 else 2.; o=[np.pad(frame(F,cut,t),((2,2),(2,2),(0,0))) for t in np.arange(.05,cut.dur,ev)]; k=8; o+=[np.zeros_like(o[0])]*((-len(o))%k); Image.fromarray(np.concatenate([np.concatenate(o[i:i+k],1) for i in range(0,len(o),k)])).save(sys.argv[4]); print('saved',sys.argv[4])
    elif m=='piece':
        a,b,o=int(sys.argv[4]),int(sys.argv[5]),sys.argv[6]; F=Tall(); p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','11','-threads','1','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-f','mp4',o+'.part'],stdin=subprocess.PIPE)
        for i in range(a,b): p.stdin.write(np.ascontiguousarray(frame(F,cut,i/24+1e-4)).tobytes())
        p.stdin.close(); assert p.wait()==0; os.rename(o+'.part',o)
    else:
        from concurrent.futures import ThreadPoolExecutor
        if cut.dur>=59.5: sys.exit(f'{cut.dur:.1f} s is too long: keep Shorts under a minute')
        os.makedirs(D,exist_ok=True); J=[(a,min(a+120,cut.N),os.path.join(D,f'p_{a:05d}.mp4')) for a in range(0,cut.N,120)]
        def run(j):
            if os.path.exists(j[2]): return 0
            r=subprocess.run([sys.executable,__file__,VID,name,'piece',str(j[0]),str(j[1]),j[2]],capture_output=True,text=True,env=dict(os.environ,LP_NUM_THREADS='1',OMP_NUM_THREADS='1')); print(j[:2],'drawn' if r.returncode==0 else 'FAILED '+r.stderr[-900:],flush=True); return r.returncode
        with ThreadPoolExecutor(int(os.environ.get('WORKERS',os.cpu_count() or 4))) as x:
            if any(x.map(run,J)): sys.exit(1)
        sound(cut); l=video.build(f'{name}-short.txt'); open(l,'w').write(''.join(f"file '{j[2]}'\n" for j in J)); out=video.build(f'{name}-short.mp4'); br=min(12000,int(9.45e6*8/1000/cut.dur-134)); C='-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -pix_fmt yuv420p -movflags +faststart'.split()
        for p in '12': subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',l,'-i',video.build(f'{name}-short.wav'),'-map','0:v','-c:v','libx264','-profile:v','high','-preset','slow','-tune','animation','-b:v',f'{br}k','-maxrate',f'{br*3}k','-bufsize',f'{br*4}k','-g','96','-pass',p,'-passlogfile',video.build(f'{name}-pass')]+C+(['-an','-f','mp4','/dev/null'] if p=='1' else ['-map','1:a','-c:a','aac','-b:a','128k','-shortest',out]),check=True)
        print(out,f'{cut.dur:.1f} s, {os.path.getsize(out)/1e6:.1f} MB')
