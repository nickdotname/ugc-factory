"""All finished scenes into one video, with a small copy for phones. join.py VIDEO [UP_TO]"""
import sys,os,glob,subprocess,numpy as np,soundfile as sf,pyloudnorm as pyln
import video; V=sys.argv[1]; video.use(V)
from clock import S,starts
SR=48000; o,_=starts(); N=[n for n in o if len(sys.argv)<3 or n<=int(sys.argv[2])]; tot=o[N[-1]]+S(N[-1]).dur; a=np.zeros((int(round(tot*SR))+8*SR,2)); L=[]
for n in N:
    P=sorted(glob.glob(video.build(n,'p_*.mp4'))); need=-(-round(S(n).dur*24)//120)
    if len(P)!=need: sys.exit(f'Scene {n} has {len(P)} of {need} pieces. If its timing changed, use make.py redo, then render it again.')
    f=video.build(f'sound_{n}.wav'); os.path.exists(f) or sys.exit(f'Scene {n} has no sound yet.'); L+=P; x,_=sf.read(f); i=int(round(o[n]*SR)); a[i:i+len(x)]+=x[:len(a)-i]
a=a[:int(round(tot*SR))]; a[-SR//2:]*=np.linspace(1,0,SR//2)[:,None]; a=np.clip(a,-.89,.89); w=video.build('full.wav'); sf.write(w,a,SR,subtype='PCM_24'); l=video.build('list.txt'); open(l,'w').write(''.join(f"file '{f}'\n" for f in L)); out=video.build(V+'.mp4'); ph=video.build(V+'-phone.mp4')
c='-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart'.split(); br=min(8000,int(480e6*8/1000/tot)-330)          # stays under 500 MB
ff=lambda *q: subprocess.run(['ffmpeg','-y','-v','error',*map(str,q)],check=True)
ff('-f','concat','-safe',0,'-i',l,'-i',w,'-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-b:v',f'{br}k','-maxrate','13M','-bufsize','20M',*c,'-c:a','aac','-b:a','320k',out); ff('-i',out,'-vf','scale=1280:-2','-c:v','libx264','-preset','fast','-crf',25,*c,'-c:a','aac','-b:a','128k',ph)
print(f'{out}\n{ph}\n{int(tot//60)}:{tot%60:04.1f}, {pyln.Meter(SR).integrated_loudness(a):.1f} LUFS\nscene starts, for the chapters:',' '.join(f'{int(o[n]//60)}:{int(o[n]%60):02d}' for n in N))
