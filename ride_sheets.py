import sys,os
sys.path[:0]=['studio','studio/mathviz']; os.environ['CQ_SMALL']='1'
import ride_video as V, knobs as K
from PIL import Image
pg=sys.argv[1]; V.PAGE=pg; ids=list(V.bank(pg)); sh=Image.new('RGB',(216*8,384*len(ids))); g=None
for r,i in enumerate(ids):
    K.FORCED.clear(); K.FORCED['script']=i; v=V.Video('studio/songs/talk',3+r,30,44,g); v.build(); g=v.g; ks=[max(0,int(h*30)-9) for h in v.hits][:6]
    while len(ks)<6: ks.append(int(v.crash*30)+3)
    if len(v.hits)>6: ks[5]=int(v.hits[6]*30)-9
    for c,f in enumerate(ks+[int(v.punch*30)+22,v.n-1]): sh.paste(Image.fromarray(v.frame(f)).resize((216,384)),(216*c,384*r))
    print(i,'%.1fs'%(v.n/30),flush=True)
sh.save('out/all_%s.jpg'%pg)
