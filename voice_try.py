"""Narrator auditions for the show (2026-12-22): one storyteller, quick, alive, a real rise and fall. Every voice is invented from words or is a stock voice of the model; nobody is copied.
argv[1]: design_N | custom_X | chatter. Prints what a listener would notice: words a second, the pitch's middle and its swing."""
import sys, os, time, traceback, json, numpy as np, soundfile as sf, torch
M = sys.argv[1]; os.makedirs('out', exist_ok=True); T0 = time.time(); torch.set_num_threads(4)
def log(s): print('%5.0f s  %s' % (time.time() - T0, s), flush=True); open('out/%s.txt' % M, 'a').write('%5.0f s  %s\n' % (time.time() - T0, s))
P = ["This is Close Quarters. They have thirty days to hit a thousand followers, before their landlord turns their practice space into a pickleball court.",
     "So they print a hundred and ten flyers, and tape them up all over town. And by six p.m., the band has one new follower.",
     "It's Gary. The landlord."]
DESIGN = {
 'design_1': "A man in his early twenties, American, telling his friends a story he can't believe is true. Quick, playful, conversational, bright mid-range voice. Big rises and falls in pitch, stresses the funny words, speeds up through the setup and slows down for the punchline. Close to the microphone, natural breaths, a smile in the voice. Never an announcer.",
 'design_2': "Young American male YouTube storyteller, about 22, warm slightly raspy mid voice, fast and energetic, very expressive intonation, sounds amused and invested, leans on key words, short pauses before reveals. Casual, like a voice note to a friend.",
 'design_3': "A dry, witty American guy in his twenties narrating a mock-epic about two broke musicians. Brisk pace, lively melodic intonation, conspiratorial, hushes his voice for secrets and lifts it for surprises. Clear, close, modern, unpolished in a human way.",
}
def f0(y, sr):
    import librosa
    y = librosa.resample(y, orig_sr=sr, target_sr=16000); f, v, _ = librosa.pyin(y, fmin=65, fmax=380, sr=16000); f = f[np.isfinite(f)]; return [int(np.percentile(f, p)) for p in (10, 50, 90)]
def tidy(y, sr): k = np.nonzero(np.abs(y) > .012)[0]; return y[max(0, k[0] - int(.03 * sr)):k[-1] + int(.10 * sr)]
try:
    takes = 2
    if M.startswith('design'):
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.float32); say = lambda t: m.generate_voice_design(text=t, language='English', instruct=DESIGN[M])
    elif M.startswith('custom'):
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cpu', dtype=torch.float32); say = lambda t: m.generate_custom_voice(text=t, language='English', speaker=M.split('_')[1], instruct="Tell it like a wild true story to a friend: quick, playful, big rises and falls in pitch, lean on the funny words, slow down right before the reveal.")
    else:
        from chatterbox.tts import ChatterboxTTS
        m = ChatterboxTTS.from_pretrained('cpu'); say = lambda t: ([m.generate(t, exaggeration=.75, cfg_weight=.35, temperature=.85).squeeze().numpy()], m.sr)
    log('ready')
    for k in range(takes):
        torch.manual_seed(11 + 100 * k); w, sr = say(' '.join(P)); y = tidy(np.asarray(w[0], 'float32').reshape(-1), sr); f = 'out/%s_%d.wav' % (M, k); sf.write(f, y, sr); n = len(' '.join(P).split()); log('take %d  %.1f s  %.2f words/s  pitch %s' % (k, len(y) / sr, n / (len(y) / sr), f0(y, sr)))
except Exception: log(traceback.format_exc()[-1800:])
