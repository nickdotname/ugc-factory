"""Takes of a script by the free storyteller (Chatterbox, stock voice), for a person or a script to choose from. On a runner only.

    python read.py OUT PACK [TAKES]        lines.json: {pack: [paragraph, ...]}; OUT/PACK_<paragraph>_<take>.wav + PACK.json (words with times, pitch, pace)"""
import sys, os, json, difflib, numpy as np, soundfile as sf, torch
out, pack = sys.argv[1:3]; takes = int(sys.argv[3]) if len(sys.argv) > 3 else 6; os.makedirs(out, exist_ok=True); torch.set_num_threads(4)
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
import librosa
m = ChatterboxTTS.from_pretrained('cpu'); asr = WhisperModel('small.en', compute_type='int8')
SET = [(.45, .5, .7), (.6, .4, .75), (.55, .35, .8), (.7, .4, .8), (.5, .6, .65), (.65, .3, .75), (.8, .35, .8), (.4, .4, .7)]
norm = lambda s: ''.join(c for c in s.lower() if c.isalpha() or c == ' ').split()
rows = []
for i, text in enumerate(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lines.json')))[pack]):
    for k in range(takes):
        torch.manual_seed(31 + 100 * k + i); e, c, t = SET[k % len(SET)]; y = m.generate(text, exaggeration=e, cfg_weight=c, temperature=t).squeeze().numpy().astype('f4'); f = '%s_%02d_%d.wav' % (pack, i, k); sf.write(os.path.join(out, f), y, m.sr)
        ws = [(x.word.strip(), round(x.start, 3), round(x.end, 3)) for s in asr.transcribe(os.path.join(out, f), word_timestamps=True, language='en')[0] for x in s.words]
        f0, _, _ = librosa.pyin(librosa.resample(y, orig_sr=m.sr, target_sr=16000), fmin=60, fmax=380, sr=16000); f0 = f0[np.isfinite(f0)]; ok = difflib.SequenceMatcher(None, norm(text), norm(' '.join(w[0] for w in ws))).ratio()
        rows.append(dict(f=f, i=i, take=k, set=[e, c, t], ok=round(ok, 2), dur=round(len(y) / m.sr, 2), pitch=[int(np.percentile(f0, p)) for p in (10, 50, 90)] if len(f0) else [], words=ws)); print(rows[-1], flush=True)
json.dump(rows, open(os.path.join(out, pack + '.json'), 'w'))
