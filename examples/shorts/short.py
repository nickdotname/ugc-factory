"""Tall Shorts cut from the echo video. Every frame is drawn again from the scene code with a tall camera.
python3 short.py sheet NAME out.png every [t0 t1]   |  render NAME f0 f1 out.mp4  |  still NAME t out.png"""
import sys,importlib,math,re,subprocess,json,os
import kit; from kit import *
from edl import SHORTS
FPSO=24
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
_reel={}
def reel(n):
    if n not in _reel: _reel[n]=importlib.import_module(f'scene{n}').REEL
    return _reel[n]
kit.labels=lambda im,T,L: im        # the wide video's own words are drawn again below
kit.small=lambda im,q,k=1.: im
# ---------------------------------------------------------------- the clock
class Cut:
    def __init__(s,name):
        d=SHORTS[name]; s.name=name; s.d=d; s.seg=[]; t=0.
        for q in d['seg']: L=q['b']-q['a']+q.get('hold',0); s.seg.append(dict(q,t0=t,t1=t+L)); t+=L
        at=lambda v: s.seg[v[0]]['t0']+v[1] if isinstance(v,tuple) else v; s.lab=[(at(a),at(b_),l,o) for a,b_,l,o in d.get('lab',())]; s.dur=t; s.N=round(t*FPSO); s.words=s._words()
    def at(s,t): return next((q for q in s.seg if q['t0']<=t<q['t1']),s.seg[-1])
    def _words(s):
        out=[]
        for q in s.seg:
            if q.get('quiet'): continue
            if q['n']==1: W=[(w['word'],w['start'],w['end']) for w in json.load(open("scene-01.json"))['words']]
            else: W=[tuple(w) for w in TL[q['n']].words]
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
    x=b0[0]+int(190*q); d.text((x,cy-int(68*q)),'Full video on our channel',font=font('600',int(38*q)),fill=YEL,anchor='lm'); d.text((x,cy-int(4*q)),'What Does a Room',font=font('700',int(56*q)),fill=WHT,anchor='lm'); d.text((x,cy+int(62*q)),'Actually Sound Like?',font=font('700',int(56*q)),fill=WHT,anchor='lm')
    if k<1: O.putalpha(O.getchannel('A').point(lambda v:int(v*max(0,min(1,k*1.5)))))
    I.alpha_composite(O); return np.array(I.convert('RGB'))
def words(im,cut,t):
    for a,b_,lines,opt in cut.lab:
        if a<=t<b_: 
            k=back((t-a)/.25)*(1-ss(b_-.14,b_,t)) if a>0 else 1-ss(b_-.14,b_,t); n=len(lines); im=plate(im,lines,opt.get('y',330),k,opt.get('sizes',[104]+[54]*(n-1)),opt.get('cols',[YEL]+[WHT]*(n-1)),maxw=opt.get('maxw',860))
    im=caption(im,cut,t); return endcard(im,cut,t)
# ---------------------------------------------------------------- one frame
def shot_at(n,T):
    R=reel(n)
    if n==1:
        t=importlib.import_module('scene1').old(T); f=next((f for a,b_,f in fm.SHOTS if a<=t<b_),None); a,b_=next(((a,b_) for a,b_,f in fm.SHOTS if a<=t<b_),(0,1)); return ('hello0' if 14.9<=T<17.3 else f.__name__),t-a,(t-a)/(b_-a)
    i=max(k for k,q in enumerate(R.shots) if q[0]<=T+1e-6); a=R.shots[i][0]; b_=R.shots[i+1][0] if i+1<len(R.shots) else R.dur; return R.shots[i][1].__name__ if R.shots[i][1].__name__!='<lambda>' else f'l{i}',T-a,(T-a)/(b_-a)
def picture(F,cut,t):
    q=cut.at(t); u=t-q['t0']; T=q['a']+u; n=q['n']
    for p in q.get('pic',()):            # the picture may come from another moment than the words
        if p[0]<=u<p[1]: n=p[2]; T=p[3]+(p[4]-p[3])*(u-p[0])/(p[1]-p[0])
    T=min(T,reel(n).dur-1e-3); nm,lt,uu=shot_at(n,T+1e-4); F.lt,F.u=lt,uu; fr=dict(k=.56,cx=0.,cy=-.15); fr.update(cut.d.get('fr',{}).get(nm,{})); F.fr=fr; F.shot=nm; cut.hook(F,n,T,t) if hasattr(cut,'hook') else None
    return np.ascontiguousarray(reel(n).frame(F,T+1e-4))
def frame(F,cut,t): return words(picture(F,cut,t),cut,t)
import talleq
if __name__=='__main__':
    m,name=sys.argv[1:3]; cut=Cut(name)
    if m=='words': print(round(cut.dur,2),'s'); print(' | '.join(' '.join(w[0] for w in c) for c in cut.chunks())); sys.exit()
    if m=='sheet':
        F=Tall(270,480,2); F.R.par['lw']=1.75*3840/540*.5; ev=float(sys.argv[4]); a=float(sys.argv[5]) if len(sys.argv)>5 else .05; b_=float(sys.argv[6]) if len(sys.argv)>6 else cut.dur; o=[]
        for t in np.arange(a,min(b_,cut.dur-.01),ev):
            im=Image.fromarray(frame(F,cut,t)); d=ImageDraw.Draw(im); d.text((4,2),f'{t:.1f} {F.shot}',font=font('600',13),fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0)); o.append(np.array(im))
        c=7; o+=[np.zeros_like(o[0])]*((-len(o))%c); Image.fromarray(np.concatenate([np.concatenate(o[i:i+c],1) for i in range(0,len(o),c)])).save(sys.argv[3])
    elif m=='still': F=Tall(); Image.fromarray(frame(F,cut,float(sys.argv[3]))).save(sys.argv[4])
    elif m=='render':
        f0,f1,out=int(sys.argv[3]),min(int(sys.argv[4]),cut.N),sys.argv[5]; F=Tall(); W,H=1080,1920
        p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','10','-g','48','-threads','1','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-f','mp4',out+'.part'],stdin=subprocess.PIPE)
        for i in range(f0,f1): p.stdin.write(np.ascontiguousarray(frame(F,cut,i/FPSO)).tobytes())
        p.stdin.close(); assert p.wait()==0; os.rename(out+'.part',out)
