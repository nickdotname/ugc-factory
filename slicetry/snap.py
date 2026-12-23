# how long 24 frames take with 1, 2 and 4 Chromes; writes the best to /tmp/best
import sys,json,time,os
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'studio/animkit'; sys.path.insert(0,str(R/'kit'))
import anim
sp=json.load(open(sys.argv[1])); best=None
for w in ('auto',1,2,4):
    wk=Path('/tmp/wk'); t=[]
    for n in (6,30):
        anim.prepare(R/'skills/slice/slice.html',dict(spec=sp,files={}),n/30,wk,True); a=time.time(); r=anim.hyperframes('render',wk,'-o','/tmp/h.mp4','--fps',30,'-q','high','-w',w); t.append(time.time()-a)
    d=(t[1]-t[0])/24; print('workers',w,['%.1f'%x for x in t],'%.2f s a frame'%d,[l for l in r.stdout.splitlines() if 'orker' in l or 'capture' in l][:4],flush=True)
    if w!='auto' and (best is None or t[1]<best[0]): best=(t[1],w)
open('/tmp/best','w').write(str(best[1]))
