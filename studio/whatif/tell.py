#!/usr/bin/env python3
"""The people of the `whatif` films tell their own story (2026-12-28, Dylan on the Kokoro narrator: "the voice isn't great"): Chatterbox, free,
in voices INVENTED the way studio/narrator.py does it (a reference clip from two or three averaged Kokoro voices, so it is nobody's).

    kokoro-onnx's python, where its model is:  tell.py --refs                    writes studio/voices/ref/tell_*.flac (kept in the repo)
    Chatterbox's python (a runner):            tell.py --read SCRIPT.json VOICE OUTDIR
SCRIPT.json: [{id, say: [a line, ...]}]. A block of lines is one breath and is cut apart on the word times afterwards, so that it is told, not assembled."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.dirname(HERE); sys.path.insert(0, ST); REF = os.path.join(ST, 'voices', 'ref')
# name: (Kokoro voices averaged, speed, semitones, what the reference says: its mood is what the reader copies), then the reader's settings
V = {
    'tired': (('af_heart', 'af_nicole', 'af_sarah'), .98, -.8, "So, yeah. I got home at like, eight. I haven't slept. I'm not even mad, honestly, I'm just... tired. Anyway. You asked how it went, so I'm gonna tell you how it went.", dict(ex=(.5, .6, .45, .55), cfg=(.4, .35, .45, .3), pace=3.1)),
    'gossip': (('af_bella', 'af_sky', 'af_nova'), 1.14, .5, "Oh my god, okay. Okay! So you're not gonna believe this, but I saw him, and he was literally just standing there, and I was like, are you serious right now? Wait, no, it gets worse.", dict(ex=(.7, .85, .75, .9), cfg=(.35, .3, .4, .35), pace=4.0)),
    'flat': (('af_kore', 'af_nicole', 'af_alloy'), .96, -2.2, "I mean, it was fine. It was a normal night, for him. I stood there. I ate a cracker. I thought about my life. And then I went home, because that's what you do.", dict(ex=(.35, .45, .4, .5), cfg=(.5, .45, .4, .5), pace=3.0)),
    'guy_dry': (('am_puck', 'am_michael', 'am_liam'), 1.0, .3, "Yeah, no, it was good. It was, like, a lot? But it was good. I don't know, man. I think I live there now. I haven't really checked. Anyway, that's not even the bad part.", dict(ex=(.5, .6, .55, .7), cfg=(.4, .35, .3, .35), pace=3.3)),
    'guy_soft': (('am_fenrir', 'am_echo', 'am_eric'), .94, -1.4, "So I just kind of went with it. I didn't want to be rude. And I'm sitting there, right, and I'm thinking, okay. This is how it happens. This is the story I tell people.", dict(ex=(.45, .55, .5, .65), cfg=(.4, .35, .35, .3), pace=2.9))}


def refs():
    import numpy as np, soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro('model_quantized.onnx', 'voices.bin')
    for n, (mix, sp, st, text, _r) in V.items():
        a, sr = k.create(text, voice=np.mean([k.get_voice_style(v) for v in mix], 0).astype('float32'), speed=sp); w = '/tmp/tell_%s.wav' % n; sf.write(w, a, sr); r = 2 ** (st / 12)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-af', 'asetrate=%d,aresample=24000,atempo=%.4f' % (sr * r, 1 / r), '-t', '10.4', '-c:a', 'flac', '-sample_fmt', 's16', os.path.join(REF, 'tell_%s.flac' % n)], check=True); os.remove(w); print(n, round(len(a) / sr, 1), 's')


def read(script, who, out):
    import soundfile as sf, narrator as N
    N.VOICES[who] = dict(V[who][4], ref='tell_' + who); os.makedirs(out, exist_ok=True); rec = []
    for b in json.load(open(script)):
        y, sr, words, notes = N.read(who, ' '.join(b['say']), log=lambda s: print(s, flush=True)); sf.write(os.path.join(out, '%s-%s.wav' % (who, b['id'])), y, sr); rec.append(dict(id=b['id'], say=b['say'], dur=round(len(y) / sr, 3), words=words, **notes))
    json.dump(rec, open(os.path.join(out, who + '.json'), 'w'), indent=0)


if __name__ == '__main__': refs() if sys.argv[1] == '--refs' else read(*sys.argv[2:5])
