import sys,subprocess,numpy as np
f=sys.argv[1]; w,h=108,192
raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','scale=108:192','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
v=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3).astype(float); lum=v@[.2126,.7152,.0722]
print('frames',len(v),'mean luma %.0f, first %.0f'%(lum.mean(),lum[0].mean()))
d=np.abs(np.diff(lum,axis=0)).mean((1,2)); print('mean change/frame %.2f; still frames(<.3): %d; quietest second %.2f'%(d.mean(),(d<.3).sum(),min(d[i:i+30].mean() for i in range(0,len(d)-30,5))))
# flashes: whole-picture and per block (24x24) reversals of >=10% relative luminance, 1 s windows
L=(v/255)**2.2@[.2126,.7152,.0722]
def fl(x,th=.10):
    # count opposing swings
    ev=[];lo=hi=x[0];dir=0
    for i,a in enumerate(x):
        if dir<=0 and a-lo>=th and lo<.8: ev.append(i);dir=1;hi=a
        elif dir>=0 and hi-a>=th and a<.8: ev.append(i);dir=-1;lo=a
        lo=min(lo,a) if dir<=0 else lo; hi=max(hi,a) if dir>=0 else hi
        if dir==1: hi=max(hi,a); lo=a
        if dir==-1: lo=min(lo,a); hi=a
    return ev
B=L.reshape(len(L),24,8,12,9).mean((2,4)); worst=0
E=[[fl(B[:,i,j]) for j in range(12)] for i in range(24)]
for s in range(0,len(L)-30,5):
    c=np.array([[sum(s<=e<s+30 for e in E[i][j])/2 for j in range(12)] for i in range(24)]); worst=max(worst,(c>3).mean())
print('largest share of the picture over 3 flashes in any second: %.1f%% (limit 25%%)'%(100*worst)); print('whole picture: flashes', len(fl(L.mean((1,2))))/2)
R=[]
for s in range(0,len(L)-30,5):
    c=np.array([[sum(s<=e<s+30 for e in E[i][j])/2 for j in range(12)] for i in range(24)]); R.append((round((c>3).mean()*100,1),s/30, np.argwhere(c>3).mean(0).round(0).tolist() if (c>3).any() else ''))
print('worst seconds', sorted(R,reverse=True)[:8]); print('share by window', [r[0] for r in R][::3])
