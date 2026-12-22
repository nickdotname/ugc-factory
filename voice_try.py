"""One model per job: the same lines read by each, to pick a new narrator by ear. Invented voices only (no real person cloned)."""
import os, sys, time, traceback, numpy as np, soundfile as sf
os.makedirs('out', exist_ok=True); M = sys.argv[1]; T0 = time.time()
TOWN = ["In this town, gravity quits at noon. For one minute.", "Everybody ties their shoes to something heavy. Everybody except Kevin.", "Kevin... Kevin's on the roof of the bank. Hi, Kevin!"]
STAR = ["Does anything matter, if the last star goes out?", "After the stars, there's just me. And I get so quiet, you could hear a thought from a billion years ago.", "Yours, maybe. It was about lunch."]
def save(n, parts, sr, gap=.32):
    y = np.concatenate([np.concatenate([np.asarray(p, 'float32').reshape(-1), np.zeros(int(gap * sr), 'float32')]) for p in parts]); y = y / max(1e-6, np.abs(y).max()) * .9
    sf.write('out/%s.wav' % n, y, sr); os.system('ffmpeg -v error -y -i out/%s.wav -af loudnorm=I=-16:TP=-1.5 -b:a 160k out/%s.mp3 && rm out/%s.wav' % (n, n, n)); log('%s %.1f s of speech' % (n, len(y) / sr))
def log(s): print('%6.0f s  %s' % (time.time() - T0, s), flush=True); open('out/%s.log.txt' % M, 'a').write('%6.0f s  %s\n' % (time.time() - T0, s))
D = {'kid': ('male, seventeen, American, telling his friend a ridiculous story at lunch, trying not to laugh, quick and natural, casual, a little breathy', TOWN),
     'deadpan': ('young American man, early twenties, dry deadpan internet storyteller, close to the microphone, conversational, tired and amused, small pauses', TOWN),
     'spirit': ('an ancient, enormous, gentle being; very deep, slow, warm and intimate male voice, almost a whisper, amused, with long breaths', STAR),
     'spirit_f': ('an ageless woman, low, smoky and close, slow, kind and slightly dangerous, as if telling a secret at night', STAR)}
try:
    import torch; torch.set_num_threads(4); torch.manual_seed(7)
    if M == 'kokoro':
        sys.path.insert(0, 'studio'); import voice
        for n, v, L in (('kid', 'am_puck', TOWN), ('spirit', 'am_onyx', STAR)): save('kokoro_' + n, [sf.read(voice.speak(x, voice=v)[0])[0] for x in L], 24000)
    elif M == 'design':
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32); log('loaded')
        for n, (ins, L) in D.items(): w, sr = m.generate_voice_design(text=' '.join(L), language='English', instruct=ins); save('qwen_' + n, [w[0]], sr)
    elif M == 'custom':
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cpu', dtype=torch.float32); log('loaded')
        for n, sp, ins, L in (('ryan', 'Ryan', 'telling a friend a ridiculous story, amused, conversational', TOWN), ('aiden', 'Aiden', 'dry, deadpan, casual, a little tired', TOWN), ('ryan_star', 'Ryan', 'very slow, deep, quiet, intimate, full of wonder', STAR)):
            w, sr = m.generate_custom_voice(text=' '.join(L), language='English', speaker=sp, instruct=ins); save('qwen_' + n, [w[0]], sr)
    else:
        from chatterbox.tts import ChatterboxTTS
        m = ChatterboxTTS.from_pretrained(device='cpu'); log('loaded')
        for n, ex, cfg, L in (('town', .7, .4, TOWN), ('star', .4, .3, STAR)): save('chatterbox_' + n, [m.generate(x, exaggeration=ex, cfg_weight=cfg).squeeze().numpy() for x in L], m.sr)
except Exception: log(traceback.format_exc()[-1500:])
