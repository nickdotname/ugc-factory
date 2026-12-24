import sys,os,json;sys.path[:0]=['studio/tricks','studio']
import numpy as np, hifi
if len(sys.argv)>1: [hifi.ensure(*x) for x in (("fixation",96,110),("subway-maintenance",54,62))]; sys.exit()
import garble as G, soundfile as sf, torch
from transformers import WhisperProcessor, WhisperForConditionalGeneration as WG
from scipy import signal as sg
P=WhisperProcessor.from_pretrained('openai/whisper-small.en'); M=WG.from_pretrained('openai/whisper-small.en').eval()
LINES=["can't go outside, it be freezing","stuck in my own head like it's treason","they only visit me when I'm sleeping","talking to me on my shoulder like damn it's a demon","fillin' the void like a heathen","still thinkin' bout stress while I'm breathing","don't even know what's the reason","walk to the Uber, talking about the next date","got a full platter, yeah I'm eating from the best plate","I'm the main show, yeah I show up to the set late","yeah I'm talking out of nothing","I'm down in the dumps while I'm simply bluffing"]
def feats(y): x=sg.resample_poly(y/np.abs(y).max()*.7,160,441).astype(np.float32); return P(np.pad(x,8000),sampling_rate=16000,return_tensors='pt').input_features
def hear(y):
    with torch.no_grad(): f=feats(y); g=M.generate(f,max_new_tokens=40); free=P.batch_decode(g,skip_special_tokens=True)[0].strip(); enc=M.get_encoder()(f)
    sc=[]
    for l in LINES:
        ids=P.tokenizer(' '+l[0].upper()+l[1:]+'.',return_tensors='pt').input_ids
        with torch.no_grad(): lg=M(encoder_outputs=enc,decoder_input_ids=ids[:,:-1]).logits.log_softmax(-1)
        t=ids[0,1:]; k=2; sc.append(float(lg[0,range(len(t)),t][1:-1].mean()))
    return free,np.array(sc)
W=(('fixation',107.72,109.36,0),('fixation',103.5,105.72,1),('fixation',96.7,98.05,2),('fixation',98.05,100.5,3),('fixation',100.5,102.0,4),('subway-maintenance',54.7,57.0,7),('subway-maintenance',59.5,61.85,9),('subway-maintenance',57.0,59.5,8))
clips=[]
rng=np.random.default_rng(0); null=hear(rng.normal(0,.1,44100*2))[1]
for slug,a,b,c in W:
    d='studio/hifi/'+slug; m=json.load(open(d+'/meta.json')); y,sr=sf.read(d+'/Vocals.flac',always_2d=True); i=int((a-m['start'])*sr); v=y[i:i+int((b-a)*sr)].mean(1); O,_=sf.read(d+'/Other.flac',always_2d=True); pcs=G.chord(O)
    def show(tag,z): f,s=hear(z); s=s-null; r=int((s>s[c]).sum())+1; print('  %-14s rank of the true line %2d of 12, ahead by %.2f | hears: %s'%(tag,r,s[c]-np.delete(s,c).max(),f[:70]),flush=True); return r
    print(LINES[c]); show('voice',v)
    for n,sm,h in ((6,32,0),(8,32,0),(8,50,2),(10,50,0),(10,50,3),(12,50,3),(16,50,4)): show('%d/%d/%d'%(n,sm,h),G.garble(v,n,pcs,sm,h)[0])
