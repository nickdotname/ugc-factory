#!/usr/bin/env python3
"""Style `whatif` (@nyc.daily.aesthetic): short told films about New York places, low-poly 3D, a flat narrator, every word on screen.
    python studio/whatif_video.py bushwick_guy OUT.mp4 [--at 0,1.2,3] [--from 0 --to 8]     a film; --at: stills into OUT (a folder); --from/--to: one part, no sound
A film is studio/whatif/<name>.json (what is said and when, the song's window) and animkit/skills/whatif/films/<name>.js (its shots). The sets and
people are shared: animkit/skills/whatif/kit.js. The reading is studio/whatif/reads/<name>/ (Kokoro, free), made by studio/whatif/read.py and kept.
The song's master plays at one level from the first frame to the last, never ducked; the voice is heard because it is mixed louder."""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; KIT = HERE / 'animkit' / 'kit'; SK = HERE / 'animkit' / 'skills' / 'whatif'; SR = 48000


def load(name):
    F = json.loads((HERE / 'whatif' / f'{name}.json').read_text()); R = HERE / 'whatif' / 'reads' / name
    F['reads'] = {w['id']: w for w in json.loads((R / 'words.json').read_text())}; F['dir'] = R; b = F['beat']; t = 0.0; F['shots'] = []
    for s in F['film']:
        e = t + s['half'] * b / 2; F['shots'].append(dict(id=s['id'], at=round(t, 4), end=round(e, 4), clock=s.get('clock', ''))); s['at'] = t; t = e
    F['dur'] = t; F['drop_at'] = next(s['at'] for s in F['film'] if s['id'] == F['drop_shot']); F['song_from'] = F['drop'] - F['drop_at']; return F


def spec(F):
    says, cue = [], {}
    for s in F['film']:
        W = F['reads'][s['id']]; t0 = s['at'] + s.get('late', .03); words = s['words']; starts = [w[1] for w in W['words']]
        # the typed words and the heard words can differ in number ("9:30"): then the typed ones are spread by their length
        if len(words) != len(starts):
            L = np.cumsum([0] + [len(w) + 1.5 for w in words]); starts = [W['dur'] * .94 * x / L[-1] for x in L[:-1]]; print('  words spread by length:', s['id'], len(words), len(W['words']))
        end = s['at'] + s['half'] * F['beat'] / 2; brk = s.get('break', 0); t1 = t0 + starts[brk] - .03 if brk else end      # a line in two breaths: the first half leaves when the second starts
        for i, (w, a) in enumerate(zip(words, starts)): says.append(dict(w=w.strip('*'), y=w.startswith('*'), at=round(t0 + a, 3), off=round(t1 if brk and i < brk else end, 3)))
        for k, i in s.get('cue', {}).items(): cue[k] = round(t0 - s['at'] + starts[i], 3)
    return dict(title=F['title'], big=F['big'], after=F.get('after', ''), credit=F['credit'], dur=F['dur'], shots=F['shots'], says=says, cue=cue)


def page(F, name, work):
    sys.path.insert(0, str(KIT)); import anim
    anim.prepare(SK / 'page.html', spec(F), F['dur'], work, True); [shutil.copy(SK / f, work / f) for f in ('kit.js', 'sets.js')]; shutil.copy(SK / 'films' / f'{F.get("js", name)}.js', work / 'film.js')


def sound(F, out):
    n = int(F['dur'] * SR); a, sr = sf.read(HERE / 'songs' / F['song'] / 'master.ogg', dtype='float32', always_2d=True); i = int(round(F['song_from'] * sr)); m = a[i:i + int(F['dur'] * sr) + 9]
    if sr != SR: m = np.stack([np.interp(np.arange(n) / SR, np.arange(len(m)) / sr, m[:, c]) for c in range(2)], 1)
    song = m[:n] * 10 ** (F['song_db'] / 20); v = np.zeros(n, np.float32)
    for s in F['film']:
        x, r = sf.read(F['dir'] / f"{s['id']}.ogg", dtype='float32'); x = np.interp(np.arange(0, len(x) / r, 1 / SR), np.arange(len(x)) / r, x); q = x[np.abs(x) > .02]; x *= 10 ** (s.get('db', F['voice_db']) / 20) / np.sqrt((q ** 2).mean()); j = int((s['at'] + s.get('late', .03)) * SR); x = x[:n - j]; v[j:j + len(x)] += x
    tmp = Path(out).with_suffix('.v.wav'); sf.write(tmp, v, SR)
    # the voice only: no rumble, some presence, even loudness. The song is not touched by any of it.
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', tmp, '-af', f'highpass=f=85,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1:g=5,acompressor=threshold=0.08:ratio=4:attack=4:release=80:makeup=2,volume={F.get("voice_up", 3)}dB', '-f', 'f32le', '-ac', '1', '-'], capture_output=True, check=True).stdout; tmp.unlink()
    v = np.frombuffer(p, np.float32)[:n]; v = np.pad(v, (0, n - len(v))); mix = song + v[:, None]; over = np.abs(mix).max(1) > .97
    if over.any():                                  # where the sum would clip, the voice gives way, not the song
        g = np.minimum(1, (.97 - np.abs(song).max(1)) / np.maximum(np.abs(v), 1e-6)); from scipy.ndimage import minimum_filter1d, uniform_filter1d; g = uniform_filter1d(minimum_filter1d(np.clip(g, .1, 1), 480), 480); mix = song + (v * g)[:, None]
    sf.write(out, np.clip(mix, -.99, .99), SR); rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); k = np.abs(v) > .03; print(f"song {rms(song):.1f} dB, voice where it speaks {rms(v[k]):.1f} dB, song under it {rms(song[k]):.1f} dB, clipped {int(over.sum())} samples (voice held)")


def main():
    name, out = sys.argv[1], Path(sys.argv[2]).resolve(); arg = lambda n, d=None: sys.argv[sys.argv.index('--' + n) + 1] if '--' + n in sys.argv else d; F = load(name); work = out.parent / f'.{name}.page'
    if '--sound' in sys.argv: sound(F, out); return
    page(F, name, work); node = ['node', KIT / 'shoot.mjs', work]
    if arg('at'): subprocess.run([*map(str, node), str(out), '--at', arg('at')], check=True); return
    if arg('to'): a = float(arg('from', 0)); subprocess.run([*map(str, node), str(out), '--from', str(a), '--dur', str(float(arg('to')) - a), '--pages', '2'], check=True); return
    v, w = out.with_suffix('.v.mp4'), out.with_suffix('.wav'); subprocess.run([*map(str, node), str(v), '--dur', str(F['dur']), '--pages', '2'], check=True); sound(F, w)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-i', w, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], check=True); v.unlink(); w.unlink()


if __name__ == '__main__': main()
