import sys,os
sys.stdout.reconfigure(line_buffering=True); R=''+__import__('os').getcwd()+'/studio'; sys.path[:0]=[R+'/doubling',R]
import knobs as K, importlib, json
from PIL import Image
m,c=sys.argv[1].split('.'); song=sys.argv[2]; fr=[int(x) for x in sys.argv[3].split(',')]; sys.argv=['x']
v=getattr(importlib.import_module(m),c)(R+'/songs/'+song,int(os.environ.get('SEED','3')),float(os.environ.get('T0','0.5')),60); print(v.n,v.land,v.at[:2],K.record()['knobs'],v.facts)
ims=[]
for f in fr:
    f=f if f>=0 else v.n+f; import time; t=time.time(); ims.append(Image.fromarray(v.picture(f))); print(f, round(time.time()-t,1), flush=True)
C=int(os.environ.get('COLS','6')); q=float(os.environ.get('Q','.34')); a,b=int(1080*q),int(1920*q); w=Image.new('RGB',(a*min(C,len(ims)),b*((len(ims)+C-1)//C)))
for k,i in enumerate(ims): w.paste(i.resize((a,b),Image.LANCZOS),(a*(k%C),b*(k//C)))
w.save(''+os.environ['SHEET']+'')
