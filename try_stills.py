import sys,time;sys.path.insert(0,'studio')
import cv2,gags_materials as G
from materials import film as F, myth_of_sisyphus as m
w=G.words_of('studio/songs/myth-of-sisyphus',m.T0,m.T1); f=F.Film(m,w,float(sys.argv[1])); cr=F.credit('Myth of Sisyphus  ·  @close__quarters')
for a in sys.argv[2].split(','):
    n,t=a.split(':'); f.only=None if n=='-' else n; q=time.time(); im=cr(f.frame(float(t))); print(a,round(time.time()-q,2),flush=True); cv2.imwrite('out/%s_%05.2f.jpg'%('f' if n=='-' else n,float(t)),im,[1,90])
