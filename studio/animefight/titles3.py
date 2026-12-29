"""Words over the frames of tesla.py, then the song (Talk, 6.6 s on; no words are sung on screen: it has no confirmed lyrics)."""
import sys,io,os,subprocess,cv2,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from PIL import Image,ImageDraw,ImageFont
U=os.environ.get('UGC') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
FT=U+'/fonts/Anton-Regular.ttf'; T0=6.6; END=396; DARK=(14,8,30)
def text(s,size,fill=(255,255,255),edge=(12,8,26),sk=.16,wmax=930,shadow=None):
    f=ImageFont.truetype(FT,size)
    while f.getlength(s)>wmax: size-=4; f=ImageFont.truetype(FT,size)
    W=int(f.getlength(s))+160; H=int(size*1.5)+40; im=Image.new('RGBA',(W+int(H*sk),H)); d=ImageDraw.Draw(im); sw=max(5,size//13)
    if shadow: d.text((W//2+size//14,H//2+size//14),s,font=f,anchor='mm',fill=shadow+(255,),stroke_width=sw,stroke_fill=shadow+(255,))
    d.text((W//2,H//2),s,font=f,anchor='mm',fill=fill+(255,),stroke_width=sw,stroke_fill=edge+(255,)); return np.asarray(im.transform(im.size,Image.AFFINE,(1,sk,-sk*H*.5,0,1,0),Image.BICUBIC))
def put(fr,a,cx,cy,sc=1,al=1,rot=0):
    h,wd=a.shape[:2]; M=cv2.getRotationMatrix2D((wd/2,h/2),rot,sc); M[0,2]+=cx-wd/2; M[1,2]+=cy-h/2; o=cv2.warpAffine(a,M,(1080,1920)).astype(np.float32); m=o[...,3:]/255*al; return (o[...,2::-1]*m+fr*(1-m)).astype(np.uint8)
eo=lambda x,p=3:1-(1-max(0,min(1,x)))**p
def eq(t,size,fill,edge=(.05,.03,.12)):
    f=plt.figure(figsize=(12,3),dpi=100); x=f.text(.5,.5,t,fontsize=size,color=fill,ha='center',va='center',math_fontfamily='dejavuserif'); x.set_path_effects([pe.withStroke(linewidth=size*.16,foreground=edge)]); b=io.BytesIO(); f.savefig(b,transparent=True); plt.close(f); a=np.asarray(Image.open(io.BytesIO(b.getvalue())).convert('RGBA')); ys,xs=np.nonzero(a[...,3]); return a[max(0,ys.min()-6):ys.max()+6,max(0,xs.min()-6):xs.max()+6]
def bar(s,col,size=92):
    f=ImageFont.truetype(FT,size)
    while f.getlength(s)>800: size-=4; f=ImageFont.truetype(FT,size)
    W=int(f.getlength(s))+150; H=int(size*1.45); im=Image.new('RGBA',(W+60,H+24)); d=ImageDraw.Draw(im); k=H*.22
    d.polygon([(30+k+12,18),(W+30+12,18),(W+30-k+12,H+18),(30+12,H+18)],fill=DARK+(255,)); d.polygon([(30+k,4),(W+30,4),(W+30-k,H+4),(30,H+4)],fill=col+(255,)); d.text((W/2+30,H/2+4),s,font=f,anchor='mm',fill=(255,255,255,255),stroke_width=5,stroke_fill=DARK+(255,)); return np.asarray(im)
EC,TC=(196,112,24),(86,66,226); gold,vio='#ffd268','#cfc2ff'
C=[(5,50,bar('THOMAS EDISON',EC),eq(r'$1879$',50,gold),-1),(56,87,bar('NIKOLA TESLA',TC),eq(r'$1888$',50,vio),1),(94,131,bar('DIRECT CURRENT',EC),eq(r'$V = I\,R$',76,gold),-1),(161,203,bar('ALTERNATING CURRENT',TC),eq(r'$v(t) = V_0\,\sin(\omega t)$',60,vio),1),(208,226,bar('TESLA COIL',TC),None,1)]
Z1=text("WHO'S NEXT?",190,(255,255,255),(86,66,226),wmax=900,shadow=DARK); Z2=text("TALK",104,(255,214,120),DARK,sk=0); Z3=text("CLOSE QUARTERS",58,(255,255,255),DARK,sk=0)
def dress(fr,g):
    for a,b,n,e,s in C:
        if a<=g<b:
            k=eo((g-a)/4.5); o=max(0,1-(b-g)/2.5); fr=put(fr,n,540+s*(1-k)*900-s*o**2*900,300)
            if e is not None and g>=a+3: fr=put(fr,e,540-s*o**2*900,300+n.shape[0]/2+34+e.shape[0]*.64,(.7+.3*eo((g-a-3)/4))*1.28)
    if g>=364:
        u=g-364; fr=put(fr,Z1,540,330,1+.7*max(0,1-u/4))
        if u>=6: fr=put(fr,Z2,540,510,1,eo((u-6)/5)); fr=put(fr,Z3,540,610,1,eo((u-6)/5))
    if g>=END-3: fr=(fr*(1-(g-(END-4))/4*.5)).astype(np.uint8)
    return fr
def frame(src,g): return cv2.resize(cv2.imread(f'{src}/m{g:04d}.jpg'),(1080,1920))
if __name__=='__main__':
    src,dst=sys.argv[1:3]
    if len(sys.argv)>3:
        F=[int(g) for g in sys.argv[3].split(',')]; R=[cv2.resize(dress(frame(src,g),g),(270,480)) for g in F]
        while len(R)%7: R.append(R[0]*0)
        cv2.imwrite(dst,np.vstack([np.hstack(R[i:i+7]) for i in range(0,len(R),7)]),[cv2.IMWRITE_JPEG_QUALITY,85]); sys.exit()
    p=subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 24 -i - -ss {T0} -t {END/24} -i {U}/studio/songs/talk/master.ogg -af afade=t=in:d=0.04,afade=t=out:st={END/24-.4}:d=0.4 -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t {END/24} {dst}",shell=True,stdin=subprocess.PIPE)
    for g in range(END): p.stdin.write(dress(frame(src,g),g).tobytes())
    p.stdin.close(); sys.exit(p.wait())
