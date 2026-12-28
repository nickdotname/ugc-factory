"""Speech recognition as a second pair of ears. words.py VIDEO N ... checks the finished sound of a scene against the script."""
import sys,os,re,difflib,glob,numpy as np
from paths import ROOT
_r=None
def hear(x,sr):
    global _r
    if _r is None:
        A=os.path.join(ROOT,'models','sherpa-onnx-whisper-base.en','base.en-')
        if not os.path.exists(A+'tokens.txt'): sys.exit('The word checker is not here yet: run bash setup.sh words')
        import sherpa_onnx as S; _r=S.OfflineRecognizer.from_whisper(encoder=A+'encoder.int8.onnx',decoder=A+'decoder.int8.onnx',tokens=A+'tokens.txt',num_threads=4)
    from scipy.signal import resample_poly
    s=_r.create_stream(); s.accept_waveform(16000,resample_poly(x,1,sr//16000).astype('f4')); _r.decode_stream(s); return s.result.text
def norm(t): return [q for q in (re.sub(r"[^a-z0-9]",'',w.lower()) for w in re.sub(r'\[.*?\]|-',' ',t).split()) if q]
def diff(a,b): return [(' '.join(a[i:j]) or '-',' '.join(b[k:l]) or '-') for o,i,j,k,l in difflib.SequenceMatcher(None,a,b,False).get_opcodes() if o!='equal']
def compare(text,x,sr): return diff(norm(text),norm(hear(np.r_[np.zeros(sr//10),x,np.zeros(sr//10)],sr)))
if __name__=='__main__':
    import video,soundfile as sf; video.use(sys.argv[1]); from clock import S
    for n in map(int,sys.argv[2:]):
        s=S(n)
        if not s.real: print(f'scene {n}: some lines are not recorded yet, so there is nothing to check'); continue
        z,sr=sf.read(video.build(f'sound_{n}.wav')); z=z.mean(1); W=s.words; h=''; c=W[0][1]-.15
        for i in range(len(W)):                      # up to 20 seconds at a time, cut in the longest pauses
            last=i==len(W)-1; gap=99 if last else W[i+1][1]-W[i][2]
            if last or (gap>.3 and W[i+1][1]-c>12) or W[i+1][1]-c>20: e=W[i][2]+min(.15,gap/2); h+=' '+hear(z[int(max(0,c)*sr):int(e*sr)],sr); c=None if last else W[i+1][1]-min(.15,gap/2)
        d=diff(norm(' '.join(w[0] for w in W)),norm(h)); print(f'scene {n}: {len(W)} words. Script against what was heard:',d or 'the same')
