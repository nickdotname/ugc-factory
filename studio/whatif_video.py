#!/usr/bin/env python3
"""Style `whatif` (@nyc.daily.aesthetic): short told films about New York places, low-poly 3D, a flat narrator, every word on screen.
    python studio/whatif_video.py bushwick_guy OUT.mp4 [--at 0,1.2,3] [--from 0 --to 8]     a film; --at: stills into OUT (a folder); --from/--to: one part, no sound
A film is studio/whatif/<name>.json (what is said and when, the song's window) and animkit/skills/whatif/films/<name>.js (its shots). The sets and
people are shared: animkit/skills/whatif/kit.js. The reading is studio/whatif/reads/<name>/ (Kokoro, free), made by studio/whatif/read.py and kept.
The song's master plays at one level from the first frame to the last, never ducked; the voice is heard because it is mixed louder."""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; KIT = HERE / 'animkit' / 'kit'; SK = HERE / 'animkit' / 'skills' / 'whatif'; SR = 48000; SONGS = Path(os.environ.get('CQ_SONGS', HERE / 'songs'))


def load(name):
    F = json.loads((HERE / 'whatif' / f'{name}.json').read_text()); R = HERE / 'whatif' / 'reads' / name
    F['reads'] = {w['id']: w for w in json.loads((R / 'words.json').read_text() if (R / 'words.json').exists() else '[]')}; F['dir'] = R; b = F['beat']; t = 0.0; F['shots'] = []
    for s in F['film']:
        e = t + s['half'] * b / 2; F['shots'].append(dict(id=s['id'], at=round(t, 4), end=round(e, 4), clock=s.get('clock', ''))); s['at'] = t; t = e
    F['dur'] = t; F['drop_at'] = next(s['at'] for s in F['film'] if s['id'] == F['drop_shot']); F['song_from'] = F['drop'] - F['drop_at']; return F


def parts(F):
    """the song under the film: [film second, song second] for every piece. Without "song_cuts" it is one piece that puts F['drop'] on the drop shot. With it (seconds from the drop
    shot, and where in the song that piece starts) a quiet part of the same song can lead into the loud one: every cut is on the beat grid, nothing is turned up or down."""
    return [[max(0.0, round(F['drop_at'] + a, 4)), b - min(0.0, F['drop_at'] + a)] for a, b in F['song_cuts']] if F.get('song_cuts') else [[0.0, F['song_from']]]


def spec(F):
    says, cue = [], {}
    for s in F['film']:
        if not s['words']: continue
        W = F['reads'][s['id']]; t0 = s['at'] + s.get('late', .03); words = s['words']; starts = [w[1] for w in W['words']]
        # the typed words and the heard words can differ in number ("9:30"): then the typed ones are spread by their length
        if len(words) != len(starts):
            L = np.cumsum([0] + [len(w) + 1.5 for w in words]); starts = [W['dur'] * .94 * x / L[-1] for x in L[:-1]]; print('  words spread by length:', s['id'], len(words), len(W['words']))
        end = s['at'] + s['half'] * F['beat'] / 2; brk = s.get('break', 0); t1 = t0 + starts[brk] - .03 if brk else end      # a line in two breaths: the first half leaves when the second starts
        for i, (w, a) in enumerate(zip(words, starts)): says.append(dict(w=w.strip('*'), y=w.startswith('*'), at=round(t0 + a, 3), off=round(t1 if brk and i < brk else end, 3)))
        for k, i in s.get('cue', {}).items(): cue[k] = round(t0 - s['at'] + starts[i], 3)
    # the sung words, from confirmed lyrics: [[[word, song second], ...], song second it leaves]; "drop" is the song second of the drop shot
    for line, off in F.get('sung', ()):
        for w, a in line: says.append(dict(w=w.strip('*'), y=w.startswith('*'), s=1, at=round(F['drop_at'] + a - F['drop'], 3), off=round(F['drop_at'] + off - F['drop'], 3)))
    return dict(**F.get('extra', {}), look=F.get('look', ''), stop=F.get('stop', 99), comment=F.get('comment', ''), hits=[round(F['drop_at'] + a - F['drop'], 3) for a in F.get('hits', ())], drop_at=F['drop_at'], title=F['title'], big=F['big'], after=F.get('after', ''), credit=F['credit'], dur=F['dur'], shots=F['shots'], says=says, cue=cue)


def page(F, name, work):
    sys.path.insert(0, str(KIT)); import anim
    anim.prepare(SK / 'page.html', spec(F), F['dur'], work, True); [shutil.copy(SK / f, work / f) for f in ('kit.js', 'sets.js')]; shutil.copy(SK / 'films' / f'{F.get("js", name)}.js', work / 'film.js')


def sound(F, out):
    n = int(F['dur'] * SR); a, sr = sf.read(SONGS / F['song'] / 'master.ogg', dtype='float32', always_2d=True); m = np.zeros((n, 2), np.float32); P = parts(F); fade = int(.006 * SR)
    for k, (at, frm) in enumerate(P):               # pieces meet in a 6 ms crossfade
        j0 = max(0, int(round(at * SR)) - (fade if k else 0)); j1 = int(round(P[k + 1][0] * SR)) if k + 1 < len(P) else n; q = (np.arange(j0, j1) / SR - at + frm) * sr; x = np.stack([np.interp(q, np.arange(len(a)), a[:, c]) for c in range(2)], 1)
        if k: x[:fade] *= np.linspace(0, 1, fade)[:, None]
        if k + 1 < len(P): x[-fade:] *= np.linspace(1, 0, fade)[:, None]
        m[j0:j1] += x.astype('float32')
    song = m[:n] * 10 ** (F['song_db'] / 20); v = np.zeros(n, np.float32)
    for s in F['film']:
        if not s['words']: continue
        x, r = sf.read(F['dir'] / f"{s['id']}.ogg", dtype='float32'); x = np.interp(np.arange(0, len(x) / r, 1 / SR), np.arange(len(x)) / r, x); q = x[np.abs(x) > .02]; x *= 10 ** (s.get('db', F['voice_db']) / 20) / np.sqrt((q ** 2).mean()); j = int((s['at'] + s.get('late', .03)) * SR); x = x[:n - j]; v[j:j + len(x)] += x
    # a soft tap when a message arrives, never over the song's own part: "taps": [[film second, 1 hers / 0 theirs], ...]
    taps = np.zeros(n, np.float32)
    for at, own in F.get('taps', ()):
        q = np.arange(int(.09 * SR)) / SR; x = np.sin(2 * np.pi * ((520 if own else 760) * q + 1500 * q ** 2)) * np.exp(-q * 45) * np.minimum(1, q / .002) * .16; j = int(at * SR); taps[j:j + len(x)] += x[:n - j]
    tmp = Path(out).with_suffix('.v.wav'); sf.write(tmp, v, SR)
    # the voice only: no rumble, some presence, even loudness. The song is not touched by any of it.
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', tmp, '-af', f'highpass=f=85,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1:g=5,acompressor=threshold=0.08:ratio=4:attack=4:release=80:makeup=2,volume={F.get("voice_up", 3)}dB', '-f', 'f32le', '-ac', '1', '-'], capture_output=True, check=True).stdout; tmp.unlink()
    v = np.frombuffer(p, np.float32)[:n]; v = np.pad(v, (0, n - len(v))); v = v + taps; mix = song + v[:, None]; over = np.abs(mix).max(1) > .97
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
