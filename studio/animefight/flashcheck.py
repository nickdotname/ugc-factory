import subprocess,numpy as np,sys
def run(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','fps=30,scale=9:16:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    v=np.frombuffer(r,np.uint8).reshape(-1,16,9,3)/255.; v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); L=v@[.2126,.7152,.0722]
    n=len(L); T=np.zeros(L.shape,int); ext=L[0].copy(); d=np.zeros(L[0].shape,int)
    for i in range(1,n):
        x=L[i]; up=(x-ext>=.1)&(ext<.8)&(d<=0); dn=(ext-x>=.1)&(x<.8)&(d>=0)
        T[i]=np.where(up,1,0)-np.where(dn,1,0); d=np.where(up,1,np.where(dn,-1,d)); ext=np.where(up|dn,x,np.where(d>0,np.maximum(ext,x),np.where(d<0,np.minimum(ext,x),ext)))
    u=(T>0).mean((1,2)); q=(T<0).mean((1,2)); k=np.ones(3); U=np.convolve(u,k,"same"); Q=np.convolve(q,k,"same"); ev=[]
    for i in range(n):
        s=1 if U[i]>=.25 and U[i]>=Q[i] else -1 if Q[i]>=.25 else 0
        if s and (not ev or ev[-1][1]!=s): ev.append((i,s))
    print("  over at:", sorted({round(a[0]/30,1) for a in ev if sum(1 for e in ev if a[0]<=e[0]<a[0]+30)>5}))
    m=max([sum(1 for e in ev if a[0]<=e[0]<a[0]+30) for a in ev] or [0]); print("  together: %d swings, most in one second %d (limit 6)"%(len(ev),m), "biggest %.0f%%"%(max(U.max(),Q.max())*100))
    c=np.cumsum(np.abs(T),0); w=c.copy(); w[30:]-=c[:-30]
    a=(w>6).mean((1,2)); b=(w>=6).mean((1,2)); i=a.argmax(); print(f,'worst share >3 flashes/s: %.0f%% at %.1fs; frames over 25%%: %d'%(a[i]*100,i/30,(a>.25).sum()),'| >=3: %.0f%%'%(b.max()*100)); return i
for f in sys.argv[1:]: run(f)
