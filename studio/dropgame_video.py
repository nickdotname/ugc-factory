#!/usr/bin/env python3
"""@8bit.tests, style `dropgame` (2026-12-30, Dylan: "just the vocals and then the beat comes in"): PAUSE WHEN IT PLUGS IN.
The kickgame party (studio/kickgame_video.py). The voice alone, small, as from a phone, and the jack swings: a few times it is in for two
or three frames and the whole record cuts through; pause there and you got it. On the bar line it goes in for good, which is not a catch
(Dylan: too easy), so the words then only ask DID YOU GET IT? The record plays untouched from there to the end.

    python studio/dropgame_video.py studio/songs/<song> SEED OUT.mp4 [--frames 0,60,190]"""
import math, os, random, subprocess, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz')]
import kickgame_video as KG
from kickgame_video import FPS, XC, WHITE, GOLD, MINT
# beats of the song: where the voice starts alone, where the record comes in (a bar line), where it ends; then the quick ones, in beats from the start
SPOTS = {'wont-be-the-same-again': (98, 112, 130, {2: 3, 6: 3, 9: 2, 11: 2}), 'suspended': (88, 104, 128, {2: 3, 6: 3, 9: 2, 13: 2}), 'subway-maintenance': (88, 96, 108, {1: 3, 3: 3, 5: 2, 6.5: 2}),
         'talk': (45, 56, 78, {2: 3, 5: 3, 7: 2, 9: 2}), 'silver-and-gold': (106, 116, 138, {2: 3, 4: 3, 6: 2, 8: 2})}
WORD = {'plug': ('IT PLUGS IN', 'PLUGGED IN'), 'needle': ('IT DROPS', 'DROPPED'), 'switch': ('IT FLIPS ON', 'FLIPPED ON'), 'fuse': ('IT CONNECTS', 'CONNECTED')}


class Video(KG.Video):
    def __init__(s, d, seed):
        a, b, c, quick = SPOTS[os.path.basename(d.rstrip('/'))]; s_t = KG._jload(os.path.join(d, 'song.json')); import beat as audio; T = lambda q: audio.time_of_beat(s_t, q)
        super().__init__(d, seed, T(a)); s.t0, s.t1 = T(a), T(c); s.n = int(round((s.t1 - s.t0) * FPS)); s.final = T(b) - s.t0; s.final_f = int(round(s.final * FPS)); s.spb = (T(b) - T(a)) / (b - a); s.beats = b - a
        s.events = sorted([(k * s.spb, 'hit', 1, v) for k, v in quick.items()] + [(k * s.spb, 'trap', 1, 1) for k in (-1, 4, 7.5) if k not in quick and k < b - a - 2]); s.theta = KG.motion(s.events, s.final, s.n); s.hitf = [(int(round(t * FPS)), v) for t, k, _, v in s.events if k == 'hit']; s.on = np.array([i >= s.final_f or any(a <= i < a + v for a, v in s.hitf) for i in range(s.n)]); s.level_at = (0, 99, 99)
        ks = [t for t in KG.low_hits(d, s.songj, s.t0, s.t1) if t >= s.final - .05] or [s.final]; s.kicks_f = sorted({max(s.final_f, int(round(t * FPS))) for t in ks} | {s.final_f}); s.on_until = {i: i - max(k for k in s.kicks_f if k <= i) for i in range(s.final_f, s.n)}; s.on_until.update({i: i - a for a, v in s.hitf for i in range(a, a + v)})

    def small(s, i):
        import pix8; real = pix8.title; won = i >= s.final_f; q = i / FPS / s.spb
        def t(c, w, x, y, sc, *a, **k):                                     # the party's own words, swapped for this game's
            if w == 'NO SOUND': w = 'VOCALS ONLY'; k['plate'] = (90, 60, 20)
            if sc == 3 or y in (108, 119) and x == XC: return 0
            return real(c, w, x, y, sc, *a, **k)
        pix8.title = t
        try: c = super().small(i)
        finally: pix8.title = real
        if won: real(c, 'DID YOU', XC, 58, 3, WHITE, (200, 200, 230)); real(c, 'GET IT?', XC, 82, 3, (255, 236, 150), GOLD); real(c, 'IT %s %d TIMES BEFORE THIS' % (WORD[s.device][1], len(s.hitf)), XC, 110, 1, WHITE, plate=(20, 14, 34))
        elif s.on[i]: real(c, 'YOU', XC, 58, 3, WHITE, MINT); real(c, 'GOT IT!', XC, 82, 3, WHITE, MINT); real(c, 'PAUSED RIGHT ON IT', XC, 110, 1, WHITE, plate=(20, 14, 34))
        else: real(c, 'PAUSE WHEN', XC, 58, 3, WHITE, (200, 200, 230)); real(c, WORD[s.device][0], XC, 82, 3, (255, 236, 150), GOLD); real(c, 'VOCALS ONLY. CATCH THE FULL SONG', XC, 110, 1, WHITE, plate=(20, 14, 34))
        return np.clip(c, 0, 255)

    def sound(s, out):
        from scipy.signal import butter, sosfiltfilt
        sr = sf.info(s.master).samplerate; n = int((s.t1 - s.t0) * sr); y, _ = sf.read(s.master, start=int(s.t0 * sr), frames=n, dtype='float32', always_2d=True); off = float(s.songj.get('stems_start_sec') or 0)
        v = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', '%.4f' % (s.t0 - off), '-t', '%.4f' % (n / sr), '-i', os.path.join(s.song_dir, 'stems', 'Vocals.ogg'), '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4'); v = sosfiltfilt(butter(2, (320, 4200), 'band', fs=sr, output='sos'), v); k = int((s.final - .004) * sr); v = v / (np.abs(v[:k]).max() + 1e-6) * .5; v = np.stack([v, v], 1)
        g = np.zeros(len(y)); g[k:] = 1; g[k - 150:k] = np.linspace(0, 1, 150)
        for a, d in s.hitf: i0, i1 = int((a / FPS - .005) * sr), int((a + d) / FPS * sr); g[i0 - 150:i0] = np.linspace(0, 1, 150); g[i0:i1] = 1; q = np.arange(min(int(.45 * sr), k - 150 - i1)); g[i1:i1 + len(q)] = np.exp(-q / sr / .12)
        m = y * .89 * g[:, None] + np.pad(v, ((0, max(0, len(y) - len(v))), (0, 0)))[:len(y)] * (1 - g[:, None]); e = int(.3 * sr); m[-e:] *= np.linspace(1, 0, e)[:, None]; m[:400] *= np.linspace(0, 1, 400)[:, None]
        w = out[:-4] + '.kick.wav'; sf.write(w, np.clip(m, -1, 1), sr); a = out[:-4] + '.m4a'; subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', w, '-c:a', 'aac', '-b:a', '256k', a], check=True); os.remove(w); return a


if __name__ == '__main__': v = Video(sys.argv[1], int(sys.argv[2])); print('pulses', [round((k - v.final_f) / FPS / v.spb, 1) for k in v.kicks_f]); v.render(sys.argv[3])
