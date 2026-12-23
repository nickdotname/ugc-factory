import sys,os,json,time,subprocess,shutil; W=os.path.abspath('studio'); sys.path.insert(0,W)
if shutil.which('google-chrome'): os.environ.setdefault('HYPERFRAMES_BROWSER_PATH',shutil.which('google-chrome'))
if sys.argv[1]=='plan':
    _,_,place,song,seed,t0,d=sys.argv; os.environ['CQ_KNOBS']=json.dumps({'place':place}); import drops_video as D
    os.makedirs(d+'/data',exist_ok=True); spec,files,clock,info=D.plan(W+'/songs/'+song,int(seed),float(t0),d+'/data'); json.dump(dict(spec=spec,files=files,ts=clock.ts,song=song,info=info),open(d+'/plan.json','w')); print(spec['n'],'frames')
else:
    d,a,b=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); P=json.load(open(d+'/plan.json')); s=P['spec']; b=min(b,s['n']); s['at']=a; out='%s/p%04d.mp4'%(d,a)
    if os.path.exists(out) or a>=b: sys.exit()
    sj='%s/part%04d.json'%(d,a); json.dump(dict(spec=s,files=P['files'],dur=(b-a)/30,out=out),open(sj,'w')); t=time.time(); r=subprocess.run([sys.executable,W+'/animkit/skills/terra/build_terra.py',sj],capture_output=True,text=True); print(a,b,round(time.time()-t),'s',r.stdout[-300:],r.stderr[-300:],flush=True)
