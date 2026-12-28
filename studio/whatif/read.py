"""read.py OUTDIR VOICE SPEED < lines: one wav a line and words.json (the free Kokoro voice, on the CPU)"""
import soundfile as sf,numpy as np,json,sys
from kokoro_onnx import Kokoro
from faster_whisper import WhisperModel
k=Kokoro('model_quantized.onnx','voices.bin'); W=WhisperModel('small.en',device='cpu',compute_type='int8')
L=json.load(open(sys.argv[1])); out=[]
for i,l in enumerate(L['lines']):
    a,sr=k.create(l['say'],voice=L['voice'],speed=l.get('speed',L['speed'])); q=np.abs(a)>.012; a=a[max(0,q.argmax()-600):len(a)-q[::-1].argmax()+700]
    # a pause inside a line is held to .22 s
    e=np.convolve(np.abs(a),np.ones(480)/480,'same')<.006; keep=np.ones(len(a),bool); j=0
    while j<len(a):
        if e[j]:
            n=j
            while n<len(a) and e[n]: n+=1
            m=int(L.get('gap',.22)*sr)
            if n-j>m and n<len(a) and j>0: keep[j+m//2:n-(m-m//2)]=False
            j=n
        else: j+=1
    a=a[keep]; b=np.interp(np.arange(0,len(a)/sr,1/16000),np.arange(len(a))/sr,a).astype('float32'); s,_=W.transcribe(b,word_timestamps=True)
    ws=[(x.word.strip(),round(float(x.start),2),round(float(x.end),2)) for g in s for x in g.words]; sf.write(f"{sys.argv[2]}/{l['id']}.wav",a,sr)
    out.append(dict(id=l['id'],dur=round(len(a)/sr,3),words=ws)); print(l['id'],round(len(a)/sr,2),' '.join(f'{w}@{s}' for w,s,_ in ws))
json.dump(out,open(sys.argv[2]+'/words.json','w'))
