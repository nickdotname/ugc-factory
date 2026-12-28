"""Pictures: stills, sheets of small stills, and full scenes in 5 second pieces drawn side by side"""
import sys,os,subprocess,time,glob
import video
cmd,VID=sys.argv[1:3]; ARG=sys.argv[3:]
def ffm(out,W,H,small=False): return subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','20' if small else '11','-g','48','-threads','1','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-f','mp4',out],stdin=subprocess.PIPE)
if cmd=='example':
    from paths import EXAMPLES; E=os.path.join(EXAMPLES,VID); n=ARG[0]; sys.path[:0]=[E]+[os.path.join(EXAMPLES,'echo')]*(VID!='echo'); import importlib
    mod={'echo':f'scene{n}','four-shapes':'v2s1' if n=='1' else f'v3s{n}','synth-keys':f'k{n}'}[VID]; M=importlib.import_module(mod); from kit import *
    w=int(ARG[3]) if len(ARG)>3 else 1280; C=getattr(importlib.import_module('v3'),'Film3',Film2) if VID=='four-shapes' else Film2; R=getattr(M,'REEL',None) or M.R(M.SH); Image.fromarray(R.frame(C(w,w*9//16,2),float(ARG[1]))).save(ARG[2]); print('saved',ARG[2]); sys.exit()
video.use(VID); n=int(ARG[0])
if cmd=='redo':
    a,b=float(ARG[1])*24,float(ARG[2])*24
    for f in glob.glob(video.build(n,'p_*.mp4')):
        k=int(os.path.basename(f)[2:7])
        if k<b and k+120>a: os.remove(f); print('forgot',os.path.basename(f))
    sys.exit()
if cmd=='render' and ARG[1:2]!=['piece']:
    from concurrent.futures import ThreadPoolExecutor
    from clock import S
    J=[]
    for n in map(int,ARG): N=round(S(n).dur*24); os.makedirs(video.build(n),exist_ok=True); J+=[(n,a,min(a+120,N)) for a in range(0,N,120)]
    def run(j):
        n,a,b=j; o=video.build(n,f'p_{a:05d}.mp4')
        if os.path.exists(o): return 0
        t=time.time(); r=subprocess.run([sys.executable,__file__,'render',VID,str(n),'piece',str(a),str(b),o],capture_output=True,text=True,env=dict(os.environ,LP_NUM_THREADS='1',OMP_NUM_THREADS='1')); print(f'scene {n} {a/24:.0f}-{b/24:.0f} s: took {time.time()-t:.0f} s','' if r.returncode==0 else 'FAILED\n'+r.stderr[-1200:],flush=True); return r.returncode
    with ThreadPoolExecutor(int(os.environ.get('WORKERS',os.cpu_count() or 4))) as x: bad=sum(map(bool,x.map(run,J)))
    print('all drawn' if not bad else f'{bad} pieces failed'); sys.exit(bool(bad))
from parts import *
R=video.scene(n)
if cmd=='render':
    a,b,o=int(ARG[2]),int(ARG[3]),ARG[4]; W,H=int(os.environ.get('WIDTH',1920)),0; H=W*9//16; F=Film2(W,H,2); p=ffm(o+'.part',W,H,W<1000)
    for i in range(a,b): p.stdin.write(np.ascontiguousarray(R.frame(F,i/24+1e-4)).tobytes())
    p.stdin.close(); assert p.wait()==0; os.rename(o+'.part',o)
elif cmd=='still': w=int(ARG[3]) if len(ARG)>3 else 1920; Image.fromarray(R.frame(Film2(w,w*9//16,2),float(ARG[1]))).save(ARG[2]); print('saved',ARG[2])
else:
    a=ARG[2:]; w=int(os.environ.get('WIDTH',640)); F=Film2(w,w*9//16,2); o=[]
    if not a or a[0]=='mid': k=int(a[1]) if len(a)>1 else 1; L=[q[0] for q in R.shots]+[R.dur]; Ts=[L[i]+(L[i+1]-L[i])*(j+.6)/(k+.2) for i in range(len(L)-1) for j in range(k)]
    elif a[0]=='every': Ts=list(np.arange(float(a[2]) if len(a)>2 else 0,min(R.dur-.02,float(a[3])) if len(a)>3 else R.dur-.02,float(a[1])))
    else: Ts=[float(x) for x in a]
    for T in Ts: im=Image.fromarray(R.frame(F,T)); ImageDraw.Draw(im).text((6,4),f'{T:.2f}',font=font('600',18),fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0)); o.append(np.array(im))
    c=3 if len(o)>4 else 2 if len(o)>1 else 1; o+=[np.zeros_like(o[0])]*((-len(o))%c); Image.fromarray(np.concatenate([np.concatenate(o[i:i+c],1) for i in range(0,len(o),c)])).save(ARG[1]); print('saved',ARG[1],len(Ts),'stills')
