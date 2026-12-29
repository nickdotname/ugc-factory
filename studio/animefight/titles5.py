"""Words over a short fight and its song; everything it needs is in films.json."""
import os,sys,json,subprocess,cv2,numpy as np
from titles3 import U,text,put,eo,eq,bar,DARK
H=os.path.dirname(os.path.abspath(__file__)); F=json.load(open(H+'/films.json'))[os.environ['FILM']]
END,T0,song=F['frames'],F['t0'],F['song']
C=[(a,b,bar(n,tuple(col)),eq(f,s,fc) if f else None,side) for a,b,n,col,f,s,fc,side in F['bars']]
Z1=text("WHO'S NEXT?",190,(255,255,255),tuple(F['accent']),wmax=900,shadow=DARK); Z2=text(F['title'],104,(255,214,120),DARK,sk=0); Z3=text("CLOSE QUARTERS",58,(255,255,255),DARK,sk=0)
def dress(fr,g):
    for a,b,n,e,s in C:
        if a<=g<b:
            k=eo((g-a)/4.5); o=max(0,1-(b-g)/2.5); fr=put(fr,n,540+s*(1-k)*900-s*o**2*900,300)
            if e is not None and g>=a+3: fr=put(fr,e,540-s*o**2*900,300+n.shape[0]/2+34+e.shape[0]*.64,(.7+.3*eo((g-a-3)/4))*1.28)
    if g>=F['end_at']:
        u=g-F['end_at']; fr=put(fr,Z1,540,330,1+.7*max(0,1-u/4))
        if u>=6: fr=put(fr,Z2,540,510,1,eo((u-6)/5)); fr=put(fr,Z3,540,610,1,eo((u-6)/5))
    if g>=END-3: fr=(fr*(1-(g-(END-4))/4*.5)).astype(np.uint8)
    return fr
def frame(src,g): return cv2.resize(cv2.imread(f'{src}/m{g:04d}.jpg'),(1080,1920))
if __name__=='__main__':
    src,dst=sys.argv[1:3]
    if len(sys.argv)>3:
        L=[int(g) for g in sys.argv[3].split(',')]; R=[cv2.resize(dress(frame(src,g),g),(270,480)) for g in L]
        while len(R)%7: R.append(R[0]*0)
        cv2.imwrite(dst,np.vstack([np.hstack(R[i:i+7]) for i in range(0,len(R),7)]),[cv2.IMWRITE_JPEG_QUALITY,85]); sys.exit()
    d=END/24; p=subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 24 -i - -ss {T0} -t {d} -i {U}/studio/songs/{song}/master.ogg -af {F.get('gain','')}afade=t=in:d=0.04,afade=t=out:st={d-.4}:d=0.4 -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t {d} {dst}",shell=True,stdin=subprocess.PIPE)
    for g in range(END): p.stdin.write(dress(frame(src,g),g).tobytes())
    p.stdin.close(); sys.exit(p.wait())
