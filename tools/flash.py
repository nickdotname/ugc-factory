"""Checks for flashing the way the web accessibility rules count it. Over 25 percent of the picture flashing more than 3 times a second is too much."""
import sys,glob,subprocess,numpy as np
import video
def frames(f,w=192,h=108): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout,'u1').reshape(-1,h,w,3)/255.
def lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
video.use(sys.argv[1]); P=sorted(glob.glob(video.build(sys.argv[2],'p_*.mp4'))) or sys.exit('Render the scene first.')
X=np.concatenate([frames(f) for f in P]); L=(lin(X)*np.array((.2126,.7152,.0722))).sum(-1); R=lin(X)[...,0]
# WCAG general flash: a pair of opposite changes of 10% or more of full brightness where the darker one is under .80; count per second over 25% of the picture
def count(L,th=.10):
    n,h,w=L.shape; ref=L[0].copy(); d=np.zeros((h,w)); ev=np.zeros((n,h,w),bool); mx=L[0].copy(); mn=L[0].copy()
    for i in range(1,n):
        mx=np.maximum(mx,L[i]); mn=np.minimum(mn,L[i]); up=(L[i]-mn>=th)&(d<=0)&(mn<.8); dn=(mx-L[i]>=th)&(d>=0)&(L[i]<.8); ev[i]=up|dn; d=np.where(up,1,np.where(dn,-1,d)); mx=np.where(up|dn,L[i],mx); mn=np.where(up|dn,L[i],mn)
    return ev
ev=count(L); c=np.cumsum(ev,0); k=24; w=[(c[min(i+k,len(c)-1)]-c[i])/2 for i in range(0,len(c)-1,6)]
fr=[(np.mean(q>3)) for q in w]; print('frames',len(X),'worst share of the picture flashing more than 3 times in a second: %.1f%% at %.1f s'%(100*max(fr),np.argmax(fr)*.25)); s=[np.percentile(q,99) for q in w]; print('99th pct flashes/s',max(s)); sat=[(X[i][...,0]/(X[i].sum(-1)+1e-6)>=.8).mean() for i in range(0,len(X),24)]; print('share of very saturated red, max %.2f'%max(sat))
print('seconds and percent, where it is over 5:',[(round(i*.25,2),round(100*f)) for i,f in enumerate(fr) if f>.05]); sys.exit(int(max(fr)>.25))
