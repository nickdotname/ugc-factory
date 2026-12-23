# when is each word of one sung line said? CTC letters (the model studio/force_align.py uses) laid along the vocal stem
import sys, json, numpy as np, torch, torchaudio, librosa
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
N='facebook/wav2vec2-large-960h-lv60-self'; P=Wav2Vec2Processor.from_pretrained(N); M=Wav2Vec2ForCTC.from_pretrained(N).eval(); V=P.tokenizer.get_vocab(); I={v:k for k,v in V.items()}; out={}
def emis(a,b):
    y,_=librosa.load('studio/songs/subway-maintenance/stems/Vocals.ogg',sr=16000,offset=a,duration=b-a); y=(y-y.mean())/(y.std()+1e-7)
    with torch.no_grad(): return M(torch.tensor(y)[None]).logits.log_softmax(-1)
def lay(text,a,b):
    E=emis(a,b); w=text.upper().split(); tk=[V[c] for c in '|'.join(w)]; al,sc=torchaudio.functional.forced_align(E,torch.tensor([tk]),blank=V['<pad>']); sp=torchaudio.functional.merge_tokens(al[0],sc[0],blank=V['<pad>']); r=[];k=0
    for x in w: s=sp[k:k+len(x)]; r.append([x,round(a+s[0].start*.02,2),round(a+s[-1].end*.02,2),round(float(np.mean([q.score for q in s])),2)]); k+=len(x)+1
    return dict(words=r,total=round(float(sc.sum()),1))
def greedy(a,b): q=emis(a,b)[0].argmax(-1).tolist(); return ''.join(I[c] for i,c in enumerate(q) if c!=V['<pad>'] and (i==0 or q[i-1]!=c)).replace('|',' ')
for a,b in ((106.0,111.0),(106.3,110.95)): out['%s-%s'%(a,b)]={t:lay(t,a,b) for t in ('that station is under maintenance','that station is under')}
for a,b in ((106,111),(108.9,111),(110.8,114),(114,119)): out['heard %s-%s'%(a,b)]=greedy(a,b)
out['control: known line']=lay("I'd rather go back to",99.4,101.0)
json.dump(out,open(sys.argv[1],'w'),indent=1); print(json.dumps(out,indent=1))
