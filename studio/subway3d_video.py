#!/usr/bin/env python3
"""Style `subwayrules` (2026-12-25, Dylan on the L and 7 films: "I think stuff like that could be a lot better"): the rules every New Yorker knows,
played out by clay-like passengers in a train of our own. Rule 1: never get in the empty car.

    python studio/subway3d_video.py SONG_DIR SEED OUT.mp4            (needs the pictures: CQ_FRAMES = a folder of 00000.png ...)
    python studio/subway3d_video.py SONG_DIR SEED MIX.wav --sound
    python studio/subway3d_video.py SONG_DIR SEED SHEET.jpg --frames auto | 0,120,300        (from CQ_FRAMES; it draws nothing itself)

The train is the song's transport (90.00 a minute, nine bars, studio/subway3d/film.py has the clock): heard through a wall of coats in the packed car,
all of it when the empty car's doors shut on the bass drop (84.119 s in the song), dead when the train is held, and then the voice in the ceiling is the
singer: "that station is under maintenance" (105.452 s; the words confirmed by Dylan, 2026-12-23), with the band back on "under", as the train
runs through the closed station. The people and the car: studio/subway3d (Blender, Cycles), drawn in parts by .github/workflows/subway_try.yml; the
nightly cannot. Belongs to one song; on another it exits 3."""
import json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'subway3d'))
import film as F
import turn_video as T
SONG, FPS, SR, B = 'subway-maintenance', 30, T.SR, F.BEAT
DROP, LINE = 84.119, F.LINE                                              # in the song: the bass drop under SHUT, the bar that sits on PA
RULE = ('nyc rule #1:', 'never get in', 'the empty car')


def sound(song_dir, out):
    import soundfile as sf
    n = int(F.DUR * SR); S = lambda s: int(round(s * SR)); t = np.arange(n) / SR; mix = np.zeros((n, 2)); fx = np.zeros((n, 2)); r = np.random.RandomState(7); m = os.path.join(song_dir, 'master.ogg')
    a = T.pcm(m, DROP - F.SHUT, F.STOP, 2)[:S(F.STOP)].astype(float); ref = float(np.sqrt(np.mean(a[S(F.SHUT):] ** 2))); at = t[:len(a)]
    x = lambda *k: np.interp(at, *zip(*k))[:, None]
    ir = r.normal(0, 1, (S(1.6), 2)) * np.exp(-np.arange(S(1.6)) / SR * 4.2)[:, None]; from_ = T.low(a, 500, 2, 'high')[:S(F.OPEN)]; from scipy.signal import fftconvolve
    wet = np.stack([fftconvolve(from_[:, j], ir[:, j])[:len(a)] for j in (0, 1)], 1); wet = np.vstack([wet, np.zeros((len(a) - len(wet), 2))]) if len(wet) < len(a) else wet; wet *= ref / (np.sqrt(np.mean(wet[:S(F.OPEN)] ** 2)) + 1e-9)
    coats, door = T.low(a, 420, 2), T.low(T.low(a, 2600, 2), 160, 1, 'high'); v0, v1 = F.BAR, 1.5 * F.BAR
    mix[:len(a)] = coats * x((0, .75), (v0 - .02, .75), (v0 + .05, .2), (v1 - .04, .2), (v1 + .02, .75), (F.OPEN, .75), (F.OPEN + .4, .3), (F.SHUT - .02, .3), (F.SHUT, 0)) + wet * x((v0 - .04, 0), (v0 + .10, .40), (v1 - .1, .40), (v1 + .05, .0)) + door * x((0, .16), (v0, .16), (v0 + .05, .30), (v1 - .02, .30), (v1 + .02, .16), (F.OPEN, .16), (F.OPEN + .4, .5), (F.SHUT - .30, .6), (F.SHUT - .03, .12), (F.SHUT, 0)) + a * x((F.SHUT - .008, 0), (F.SHUT, 1), (F.STOP - .006, 1), (F.STOP, 0))
    tt = lambda d: np.arange(S(d)) / SR
    def put(at_, y, k, pan=0.):
        i = max(0, S(at_)); y = np.asarray(y)[:n - i]; k = k * ref
        if y.ndim == 1: fx[i:i + len(y), 0] += y * k * min(1, 1 - pan); fx[i:i + len(y), 1] += y * k * min(1, 1 + pan)
        else: fx[i:i + len(y)] += y * k
    def nz(d, lo, hi): y = T.low(T.low(r.normal(0, 1, S(d)), hi, 2), lo, 2, 'high'); return y / np.abs(y).max()
    # the voice in the ceiling: the singer alone, small and tin, with the car round it
    V = T.pcm(os.path.join(song_dir, 'stems', 'Vocals.ogg'), LINE, F.GO - F.PA + .02, 2).astype(float).mean(1); V = T.low(T.low(V, 3300, 3), 480, 3, 'high'); V = np.tanh(V / (np.abs(V).max() + 1e-9) * 3.2) * .55; k = S(.021); E = V.copy(); E[k:] += .34 * V[:-k]; k = S(.057); E[k:] += .20 * V[:-k]; q = np.ones(len(E)); q[:S(.01)] = np.linspace(0, 1, S(.01)); q[-S(.03):] = np.linspace(1, 0, S(.03)); put(F.PA, E * q, 2.5)
    c = T.pcm(m, LINE + F.GO - F.PA, F.DUR - F.GO + .01, 2)[:n - S(F.GO)].astype(float); f = S(.004); c[:f] *= np.linspace(0, 1, f)[:, None]; i = S(F.GO); mix[i:i + len(c)] += c * np.interp(np.arange(len(c)) / SR + F.GO, [F.SPLAT + .02, F.SPLAT + .10], [1, 0])[:, None]; mix[i:i + len(c)] += (T.low(c, 420, 2) * .75 + T.low(T.low(c, 2600, 2), 160, 1, 'high') * .16) * np.interp(np.arange(len(c)) / SR + F.GO, [F.SPLAT + .02, F.SPLAT + .10], [0, 1])[:, None]
    # wheels: a rail joint on every beat, and the rumble
    for b in range(int(F.DUR / B)):
        q = b * B
        if F.STOP - .1 < q < F.GO - .1: continue
        k = .42 if q < F.OPEN else 0 if q < F.SHUT else .13
        for d in (0, .115): u = tt(.12); put(q + d, (np.sin(2 * np.pi * 88 * u + 3 * np.exp(-u * 60)) * np.exp(-u * 34) + .30 * nz(.12, 900, 4200) * np.exp(-u * 60)) * (1 if not d else .7), k)
    run = T.low(r.normal(0, 1, (n, 2)), 170, 2); run /= np.sqrt(np.mean(run ** 2)); fx += run * ref * np.interp(t, [0, F.OPEN - .5, F.OPEN, F.SHUT, F.SHUT + .5, F.STOP - .5, F.STOP, F.GO - .5, F.GO, F.DUR], [.16, .16, .0, 0, .05, .05, 0, 0, .10, .10])[:, None]
    # skin on glass, and off it
    def squeak(at_, d, f0, f1, k): u = tt(d); ph = 2 * np.pi * (f0 * u + (f1 - f0) * u * u / (2 * d)); put(at_, np.sin(ph + 1.6 * np.sin(2 * np.pi * 31 * u)) * (.6 + .4 * np.sin(2 * np.pi * 43 * u)) * np.sin(np.pi * u / d) ** .8, k)
    squeak(.55, .16, 620, 880, .22); squeak(.80, .12, 760, 560, .16); squeak(1.98, .30, 520, 1250, .26); u = tt(.08); put(2.30, np.sin(2 * np.pi * (300 * u + 3800 * u * u)) * np.exp(-u * 40), .55)
    for j in (1.5 * F.BAR, 1.5 * F.BAR + B):                                # mm-mm, says everybody
        for d, f0 in ((0.05, 128), (.30, 104)): u = tt(.22); y = sum(np.sin(2 * np.pi * f0 * w * h * u + h) / h ** 1.3 for w in (1, 1.26, .75, 1.52) for h in range(1, 5)); put(j + d, y * np.sin(np.pi * u / .22) ** .7, .16)
    # doors: our own two notes, a roll, a slam on the drop
    for d, f0 in ((0, 587), (.22, 440)): u = tt(.7); put(F.OPEN + d, (np.sin(2 * np.pi * f0 * u) + .3 * np.sin(4 * np.pi * f0 * u)) * np.exp(-u * 6), .42)
    u = tt(.34); put(F.OPEN + .02, nz(.34, 300, 2600) * np.sin(np.pi * u / .34) ** .6, .30); put(F.SHUT - .28, nz(.28, 300, 2600) * (tt(.28) / .28) ** 1.4, .45); u = tt(.2); put(F.SHUT, np.sin(2 * np.pi * 72 * u + 5 * np.exp(-u * 45)) * np.exp(-u * 20), 1.1)
    u = tt(.10); put(F.POP, np.sin(2 * np.pi * (260 * u + 5200 * u * u)) * np.exp(-u * 32), 1.0); put(F.POP, nz(.10, 700, 5000) * np.exp(-u * 60), .5)
    def step(at_, k, pan=0.): u = tt(.09); put(at_, np.sin(2 * np.pi * 130 * u + 2 * np.exp(-u * 70)) * np.exp(-u * 50) + .5 * nz(.09, 600, 3500) * np.exp(-u * 70), k, pan)
    for j in range(1, 4): step(F.POP + j * B / 2, .60, -.3 + .2 * j)
    step(F.IN + .32, .8)
    for j in range(4): step(5.5 * F.BAR + (j + .5) * B / 2, .42)
    for j in (F.SNIFF + .02, F.SNIFF + B / 2): u = tt(.19); put(j - .06, nz(.19, 1300, 5200) * (u / .19) ** 1.5 * np.minimum(1, (.19 - u) / .015), .85)
    def blub(at_, k): 
        for q in range(3): u = tt(.09); put(at_ + q * .085, np.sin(2 * np.pi * ((240 + 60 * q) * u + 2600 * u * u)) * np.sin(np.pi * u / .09), k)
    blub(F.LOOK + .30, .42); blub(F.SPLAT + .45, .42)
    def fly(a_, b_, k): u = tt(b_ - a_); f0 = 172 + 26 * np.sin(2 * np.pi * .9 * u) + 12 * np.sin(2 * np.pi * 2.3 * u); ph = 2 * np.pi * np.cumsum(f0) / SR; pan = np.sin(2 * np.pi * .55 * u); y = sum(np.sin(h * ph) / h for h in range(1, 7)) * (.45 + .55 * np.sin(2 * np.pi * .7 * u) ** 2) * np.minimum(1, np.minimum(u, u[-1] - u) / .15); put(a_, np.stack([y * (1 - .6 * pan), y * (1 + .6 * pan)], 1), k)
    fly(F.LOOK + .1, F.LOOK + 2 * B, .10); fly(F.STOP + .3, F.PA + .6, .13)
    # held: brakes, couplings, the hum of a train that does nothing
    u = tt(.5); put(F.STOP - .42, (np.sin(2 * np.pi * (1850 - 500 * u) * u) + .5 * np.sin(2 * np.pi * (2790 - 700 * u) * u)) * np.sin(np.pi * u / .5) ** 2, .16); u = tt(.5); put(F.STOP, np.sin(2 * np.pi * 70 * u + 6 * np.exp(-u * 40)) * np.exp(-u * 18), 1.5); put(F.STOP + .03, nz(.5, 2500, 9000) * np.exp(-u * 7), .5)
    d = F.GO - F.STOP; u = tt(d); hum = sum(k_ * np.sin(2 * np.pi * f_ * u + p_) for f_, k_, p_ in ((60, .5, 0), (120, .8, 1), (240, .55, 2), (360, .3, .4), (600, .12, 1.4))) + .22 * nz(d, 300, 2600); put(F.STOP, hum * np.minimum(1, np.minimum(u / .12, (d - u) / .05)), .10)
    for j in (1.67, 2.0, 2.67, 3.0): u = tt(.12); put(F.STOP + j * B + .20, .8 * nz(.12, 250, 1500) * np.exp(-u * 45) + np.sin(2 * np.pi * 170 * u) * np.exp(-u * 40), .62, .4)
    u = tt(.05); put(F.PA - .52, nz(.05, 900, 3000) * np.exp(-u * 60), .7); put(F.PA - .45, nz(.45, 700, 3200), .035)
    for d, f0 in ((0, 587), (.18, 440)): u = tt(.42); put(F.PA - .42 + d, T.low(np.sin(2 * np.pi * f0 * u) + .4 * np.sin(6 * np.pi * f0 * u), 2600) * np.exp(-u * 9), .30)
    # through the closed station: every column a breath of air. Then his face
    for j in range(5): u = tt(.24); put(F.GO + .02 + j * B / 2, nz(.24, 250, 1800) * np.sin(np.pi * u / .24) ** 2, .30, .4)
    u = tt(.25); put(F.SPLAT, np.sin(2 * np.pi * 105 * u + 4 * np.exp(-u * 40)) * np.exp(-u * 20) + .7 * nz(.25, 300, 2200) * np.exp(-u * 40), 1.3); squeak(F.SPLAT + .38, .36, 900, 480, .20)
    y = mix + fx; y *= np.interp(t, [0, .008, F.DUR - .02, F.DUR - .001], [0, 1, 1, .0])[:, None]; y *= 10 ** ((-12.6 - T.loud(y)) / 20); y = np.tanh(y * .95) / .95 * .92; sf.write(out, y, SR)
    p = lambda a_, b_: round(T.loud(y[S(a_):S(b_)]), 1); return dict(coats=p(0, F.OPEN), song=p(F.SHUT, F.STOP), held=p(F.STOP + .3, F.PA - .5), ceiling=p(F.PA, F.GO), back=p(F.GO, F.DUR), whole=p(0, F.DUR), peak=round(float(np.abs(y).max()), 2))


def plates(title):
    """The rule (up to the doors) and the song's name, as clear pictures of the film's size."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    f = lambda k, s: ImageFont.truetype(os.path.join(os.path.dirname(HERE), 'fonts', k), s); out = []
    for rows in ([(RULE[0], f('Inter-Bold.otf', 54), 196, (255, 210, 48)), (RULE[1], f('Inter-Bold.otf', 92), 280, (255, 255, 255)), (RULE[2], f('Inter-Bold.otf', 92), 380, (255, 255, 255))], [(title, f('Inter-SemiBold.otf', 34), 1476, (255, 255, 255))]):
        sh = Image.new('RGBA', (1080, 1920)); d = ImageDraw.Draw(sh); [d.text((540, y + 3), s, font=k, fill=(8, 6, 20, 235), anchor='mm', stroke_width=3, stroke_fill=(8, 6, 20, 235)) for s, k, y, _c in rows]; im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), sh.filter(ImageFilter.GaussianBlur(3))); d = ImageDraw.Draw(im); [d.text((540, y), s, font=k, fill=c + (255,), anchor='mm') for s, k, y, c in rows]; out.append(im)
    return out


def main():
    a = sys.argv[1:]; song_dir, out = a[0], os.path.abspath(a[2])
    if os.path.basename(os.path.normpath(song_dir)) != SONG: print('skip: subwayrules is made for %s' % SONG); sys.exit(3)
    if '--sound' in a: print(sound(song_dir, out)); return
    fr = os.environ.get('CQ_FRAMES')
    if not fr or not os.path.isdir(fr): print('skip: no pictures (CQ_FRAMES); subway_try.yml draws them'); sys.exit(3)
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: s = json.load(f)
    rule, credit = plates('%s / %s' % (s['title'].lower(), s.get('artist', 'Close Quarters').lower())); have = lambda q: os.path.join(fr, '%05d.png' % q)
    if '--frames' in a:
        from PIL import Image
        x = a[a.index('--frames') + 1]; ids = [round(F.N * k / 24) for k in range(24)] if x == 'auto' else [min(int(q), F.N - 1) for q in x.split(',')]; k = min(8, len(ids)); w = 270 if len(ids) > 3 else 720; h = w * 16 // 9; im = Image.new('RGB', (k * w, -(-len(ids) // k) * h))
        for j, q in enumerate(ids):
            p = Image.open(have(q)).convert('RGB').resize((1080, 1920), Image.LANCZOS); p.paste(credit, (0, 0), credit)
            if q < F.OPEN * FPS: p.paste(rule, (0, 0), rule)
            im.paste(p.resize((w, h), Image.LANCZOS), (j % k * w, j // k * h))
        im.save(out, quality=90); return
    miss = [q for q in range(F.N) if not os.path.exists(have(q))]
    if miss: sys.exit('missing pictures: %s' % miss[:20])
    tmp = tempfile.mkdtemp(prefix='subway-'); c, d, wav = [os.path.join(tmp, x) for x in ('rule.png', 'credit.png', 'mix.wav')]; rule.save(c); credit.save(d); lv = sound(song_dir, wav); print('sound', lv)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(fr, '%05d.png'), '-i', c, '-i', d, '-i', wav, '-filter_complex', "[0]scale=1080:1920:flags=lanczos,unsharp=5:5:.35,noise=alls=3:allf=t[a];[a][1]overlay=0:0:format=gbrp:enable='lt(t,%.3f)'[b];[b][2]overlay=0:0:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]" % (F.OPEN - .01), '-map', '[v]', '-map', '3:a', '-frames:v', str(F.N), '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-maxrate', '16M', '-bufsize', '32M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True)
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as f: json.dump(dict(knobs=dict(rule='empty'), plan=dict(t0=round(DROP - F.SHUT, 3), t1=round(DROP - F.SHUT + F.STOP, 3), again=[LINE, round(LINE + F.DUR - F.PA, 3)], drop=round(F.SHUT, 3), dur=round(F.DUR, 3), levels=lv)), f)
    print('done', out, F.DUR)


if __name__ == '__main__': main()
