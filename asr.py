import sys,os,json;sys.path[:0]=['studio/tricks','studio']
import garble as G, numpy as np, hifi, soundfile as sf
from faster_whisper import WhisperModel
from scipy import signal as sg
M=WhisperModel('small.en',device='cpu',compute_type='int8')
def hear(y): 
    x=sg.resample_poly(y/np.abs(y).max()*.7,160,441).astype(np.float32); s,_=M.transcribe(np.pad(x,8000),beam_size=5,temperature=0); return ' '.join(q.text.strip() for q in s)
for slug,a,b in (('fixation',107.72,109.36),('fixation',103.5,105.72),('fixation',96.7,98.05),('subway-maintenance',54.7,57.0),('subway-maintenance',59.5,61.85)):
    d=hifi.ensure(slug,a-1,b+1); m=json.load(open(d+'/meta.json')); y,sr=sf.read(d+'/Vocals.flac',always_2d=True); i=int((a-m['start'])*sr); v=y[i:i+int((b-a)*sr)].mean(1); O,_=sf.read(d+'/Other.flac',always_2d=True)
    print(slug,a,'CLEAN |',hear(v),flush=True); pcs=G.chord(O)
    for n in (5,6,7,8,10,12,16): g,E,f=G.garble(v,n,pcs); print('  ',n,'bands |',hear(g),'|',[round(x) for x in f],flush=True)
    import shutil; shutil.rmtree(d)
