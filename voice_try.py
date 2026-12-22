"""The Loose Change show, day 1: Red's and Blue's lines. Both voices are invented from a written description (no real person), then every line is said by the same voice (Qwen3-TTS Base, a clone of that invented sample)."""
import json, os, time, traceback, numpy as np, soundfile as sf, torch
os.makedirs('out', exist_ok=True); T0 = time.time(); torch.set_num_threads(4)
def log(s): print('%6.0f s  %s' % (time.time() - T0, s), flush=True); open('out/show1.log.txt', 'a').write('%6.0f s  %s\n' % (time.time() - T0, s))
try:
    from qwen_tts import Qwen3TTSModel
    L = json.load(open('show1.json')); blue_ref = "Okay, no, hang on. I had this whole plan, and it was a really good plan, and then you said the thing about the drums."
    d = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32); torch.manual_seed(11)
    w, sr = d.generate_voice_design(text=blue_ref, language='English', instruct='young American man, early twenties, slightly higher voice, earnest, worried and sincere, quick, conversational, close to the microphone, funny without trying')
    sf.write('out/show1_blue_ref.wav', w[0], sr); del d; log('blue designed')
    os.system('ffmpeg -v error -y -i ref/red.mp3 -ac 1 -ar 24000 red.wav')
    red_ref = "In this town, gravity quits at noon. For one minute. Everybody ties their shoes to something heavy. Everybody except Kevin. Kevin... Kevin's on the roof of the bank. Hi, Kevin!"
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.float32)
    P = {'red': m.create_voice_clone_prompt(ref_audio='red.wav', ref_text=red_ref), 'blue': m.create_voice_clone_prompt(ref_audio='out/show1_blue_ref.wav', ref_text=blue_ref)}; log('ready')
    from faster_whisper import WhisperModel
    asr = WhisperModel('small.en', compute_type='int8'); J = []
    for i, (who, text) in enumerate(L):
        best = None
        for take in range(3):                                   # up to three takes: the one the listener hears right, and not dragging
            torch.manual_seed(100 * take + i); w, sr = m.generate_voice_clone(text=text, language='English', voice_clone_prompt=P[who]); y = np.asarray(w[0], 'float32').reshape(-1)
            k = np.nonzero(np.abs(y) > .01)[0]; y = y[max(0, k[0] - int(.04 * sr)):k[-1] + int(.12 * sr)]
            f = 'out/show1_%02d_%s.wav' % (i, who); t = f[:-4] + '_t.wav'; sf.write(t, y, sr)
            ws = [(x.word.strip(), round(x.start, 3), round(x.end, 3)) for s in asr.transcribe(t, word_timestamps=True, language='en')[0] for x in s.words]
            norm = lambda s: ''.join(c for c in s.lower().replace('268', 'two hundred and sixty-eight').replace('1,000', 'a thousand').replace('30', 'thirty').replace('$11', 'eleven dollars').replace('11', 'eleven') if c.isalpha())
            import difflib; sc = difflib.SequenceMatcher(None, norm(text), norm(' '.join(x[0] for x in ws))).ratio() - .04 * abs(len(y) / sr - len(text) / 14)
            if best is None or sc > best[0]: best = (sc, y.copy(), ws)
            os.remove(t)
            if sc > .93: break
        sf.write(f, best[1], sr); J.append(dict(who=who, text=text, wav=os.path.basename(f), dur=round(len(best[1]) / sr, 3), heard=best[2], score=round(best[0], 3))); log('%s %.2f s %.2f %s' % (who, J[-1]['dur'], best[0], ' '.join(x[0] for x in best[2])))
    json.dump(J, open('out/show1.json', 'w'), indent=1)
except Exception: log(traceback.format_exc()[-1500:])
