"""A whole episode read by one narrator, paragraph by paragraph: argv ENGINE PART/PARTS. Several takes each; the one kept is heard right, brisk and the most alive."""
import re, sys, os, time, traceback, json, difflib, numpy as np, soundfile as sf, torch
ENG, (PART, OF) = sys.argv[1], map(int, sys.argv[2].split('/')); os.makedirs('out', exist_ok=True); T0 = time.time(); torch.set_num_threads(4); TAG = 'd1_%s' % ENG
def log(s): print('%5.0f s  %s' % (time.time() - T0, s), flush=True); open('out/%s_%d.txt' % (TAG, PART), 'a').write('%5.0f s  %s\n' % (time.time() - T0, s))
import librosa
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from show_video import words_of
def f0(y, sr): y = librosa.resample(y, orig_sr=sr, target_sr=16000); f, v, _ = librosa.pyin(y, fmin=65, fmax=380, sr=16000); f = f[np.isfinite(f)]; f = f if len(f) else np.array([100.]); return [int(np.percentile(f, p)) for p in (10, 50, 90)]
def tidy(y, sr): k = np.nonzero(np.abs(y) > .012)[0]; return y[max(0, k[0] - int(.03 * sr)):k[-1] + int(.12 * sr)]
NUM = {'1000': 'one thousand', '1,000': 'one thousand', '30': 'thirty', '15': 'fifteen', '110': 'one hundred and ten', '311': 'three hundred and eleven', '312': 'three hundred and twelve', '$11': 'eleven dollars', '$50': 'fifty dollars', '-$50': 'negative fifty dollars', '40': 'forty', '29': 'twenty nine', '12': 'twelve', '$600': 'six hundred dollars', '$650': 'six hundred and fifty dollars', '-$650': 'negative six hundred and fifty dollars', '1': 'one', '2': 'two', '10': 'ten', '6': 'six'}
def spell(w):      # any other number the recogniser writes in digits: 688, $770, -$770
    q = re.fullmatch(r'(-?)(\$?)(\d[\d,]*)', w.strip('.,?!')); return w if not q else ' '.join(['negative'] * bool(q[1]) + [words_of(int(q[3].replace(',', '')))] + ['dollars'] * bool(q[2]))
norm = lambda s: ''.join(c for c in ' '.join(NUM.get(w.strip('.,?!'), None) or spell(w) for w in s.lower().split()) if c.isalpha())
try:
    ONLY = [int(x) for x in os.environ.get('ONLY', '').split('-') if x]      # paragraphs to read again, e.g. 5-7-9
    L = json.load(open(os.environ.get('SCRIPT', 'day1.json')))
    if ENG == 'chatter':
        from chatterbox.tts import ChatterboxTTS
        m = ChatterboxTTS.from_pretrained('cpu'); say = lambda t, k: ([m.generate(t, exaggeration=[.6, .75, .7, .85][k % 4], cfg_weight=[.4, .35, .3, .35][k % 4], temperature=.8).squeeze().numpy()], m.sr); takes = 4
    else:
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cpu', dtype=torch.float32); say = lambda t, k: m.generate_custom_voice(text=t, language='English', speaker=ENG, instruct="Tell it like a wild true story to a friend: quick, playful, big rises and falls in pitch, lean on the funny words, slow down right before the reveal."); takes = 3
    from faster_whisper import WhisperModel
    asr = WhisperModel('small.en', compute_type='int8'); log('ready')
    for i, lines in enumerate(L):
        if ONLY and i not in ONLY or (ONLY.index(i) if ONLY else i) % OF != PART: continue
        text = ' '.join(lines); n = len(text.split()); best = None
        for k in range(takes):
            torch.manual_seed(7 + 100 * k + i); w, sr = say(text, k); y = tidy(np.asarray(w[0], 'float32').reshape(-1), sr); f = 'out/%s_%02d.wav' % (TAG, i); sf.write(f + '.t.wav', y, sr)
            ws = [(x.word.strip(), round(x.start, 3), round(x.end, 3)) for s in asr.transcribe(f + '.t.wav', word_timestamps=True, language='en')[0] for x in s.words]; os.remove(f + '.t.wav')
            ok = difflib.SequenceMatcher(None, norm(text), norm(' '.join(x[0] for x in ws))).ratio(); p = f0(y, sr); rate = n / (len(y) / sr); sc = 6 * ok - (ok < .97) - .5 * (ok < .995) - .5 * abs(rate - 3.7) + .7 * min(1.2, np.log2(p[2] / p[0]))
            log('%d.%d  heard %.2f  %.2f words/s  pitch %s  = %.2f   %s' % (i, k, ok, rate, p, sc, ' '.join(x[0] for x in ws)))
            if best is None or sc > best[0]: best = (sc, y, ws, k)
        sf.write(f, best[1], sr); json.dump(dict(lines=lines, wav=os.path.basename(f), heard=best[2], take=best[3]), open('out/%s_%02d.json' % (TAG, i), 'w'))
except Exception: log(traceback.format_exc()[-1800:]); sys.exit(1)      # a paragraph is missing: the run says so
