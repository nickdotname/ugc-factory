"""Lyrics and the title over the frames; then the song."""
import json,sys,glob,os,subprocess,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
import os; U=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/'; NOWORDS=os.environ.get('NOWORDS')=='1'; T0=42.21; FT=U+'fonts/Anton-Regular.ttf'
L=json.load(open(U+'studio/songs/wont-be-the-same-again/lines.json')); w=[(a.strip(),t) for e,l in L[:7] for a,t in l]
G="Yeah, you keep on|thinking about me|Yeah you|won't catch me|in my feels.|Yeah, this shit|won't be|the same|again.|Fuck that.|No, you can't|keep looking|at that shit|I don't give|two fucks|about that.|I don't give|two fucks|about this"
P=[];i=0
for g in G.split('|'):
    assert w[i][0]==g.split()[0]; P.append([g.replace(',','').strip('.').upper(),w[i][1]]); i+=len(g.split())
for a,b in zip(P,P[1:]+[['',55.3]]): a.append(min(b[1],a[1]+1.15))
def text(s,size,fill=(255,255,255),edge=(12,8,26),sk=.16,wmax=930,shadow=None):
    f=ImageFont.truetype(FT,size)
    while f.getlength(s)>wmax: size-=4; f=ImageFont.truetype(FT,size)
    W=int(f.getlength(s))+160; H=int(size*1.5)+40; im=Image.new('RGBA',(W+int(H*sk),H)); d=ImageDraw.Draw(im); sw=max(5,size//13)
    if shadow: d.text((W//2+size//14,H//2+size//14),s,font=f,anchor='mm',fill=shadow+(255,),stroke_width=sw,stroke_fill=shadow+(255,))
    d.text((W//2,H//2),s,font=f,anchor='mm',fill=fill+(255,),stroke_width=sw,stroke_fill=edge+(255,)); return np.asarray(im.transform(im.size,Image.AFFINE,(1,sk,-sk*H*.5,0,1,0),Image.BICUBIC))
def put(fr,a,cx,cy,sc=1,al=1,rot=0):
    h,wd=a.shape[:2]; M=cv2.getRotationMatrix2D((wd/2,h/2),rot,sc); M[0,2]+=cx-wd/2; M[1,2]+=cy-h/2; o=cv2.warpAffine(a,M,(1080,1920)).astype(np.float32); m=o[...,3:]/255*al; return (o[...,2::-1]*m+fr*(1-m)).astype(np.uint8)
RED=(232,24,36)
def clean(s): return s.replace('FUCKS','F***S').replace('FUCK','F***').replace('SHIT','S***')
TX={}
for s,a,b in P:
    if s=='FUCK THAT': TX[s]=text(clean(s),250,(255,255,255),RED,shadow=(12,8,26))
    elif s=='AGAIN': TX[s]=text(clean(s),230,(255,255,255),RED,shadow=(12,8,26))
    else: TX[s]=text(clean(s),112)
t1=text("WON'T BE THE",150,(255,255,255),(12,8,26),wmax=900); t2=text("SAME AGAIN",236,(255,255,255),RED,wmax=960,shadow=(12,8,26)); t3=text("CLOSE QUARTERS",74,(255,214,120),(12,8,26),sk=.0)
eo=lambda x,p=3:1-(1-max(0,min(1,x)))**p
def dress(fr,g):
    t=T0+g/24
    for s,a,b in ([] if NOWORDS else P):
        if a-.02<=t<b-.02 and not 308<=g<311:
            u=(t-a)*24; big=s in('FUCK THAT','AGAIN'); fr=put(fr,TX[s],540,1420 if not big else (1500 if s=='AGAIN' else 1385),(1+.45*max(0,1-u/3.2))*(1+.004*u),1,2.2 if big else 0)
    if g>=338:
        q=g-338; k=eo(q/5); fr=put(fr,t1,540-(1-k)*700,470,1); k=eo((q-2)/5)
        if q>=2: fr=put(fr,t2,540+(1-k)*800,655,1+.002*q)
        if q>=7: fr=put(fr,t3,540,850,1,eo((q-7)/5))
    if g>=357: fr=(fr*(1-(g-356)/4*.55)).astype(np.uint8)
    return fr
if __name__=='__main__':
    src,dst=sys.argv[1:3]
    if len(sys.argv)>3:
        R=[cv2.resize(dress(cv2.imread(f'{src}/m{int(g):04d}.jpg'),int(g)),(330,587)) for g in sys.argv[3].split(',')]
        while len(R)%6:R.append(R[0]*0)
        cv2.imwrite(dst,np.vstack([np.hstack(R[i:i+6]) for i in range(0,len(R),6)])); sys.exit()
    p=subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 24 -i - -ss {T0} -t 15 -i {U}studio/songs/wont-be-the-same-again/master.ogg -af afade=t=in:d=0.04,afade=t=out:st=14.6:d=0.4 -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t 15 {dst}",shell=True,stdin=subprocess.PIPE)
    for g in range(360): p.stdin.write(dress(cv2.imread(f'{src}/m{g:04d}.jpg'),g).tobytes())
    p.stdin.close(); print(p.wait())
