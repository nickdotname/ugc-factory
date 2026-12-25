#!/usr/bin/env python3
"""Style `proof3d` (2026-12-25, Dylan on maths for @how.does.that: "much more high quality like the more recent content ... but honestly even
better", "explains something w the song in the back"): one maths idea proved by a toy you could hold, one unbroken Blender picture, no algebra
and no voice. The song is the only thing that talks.

    python studio/proof3d_video.py SONG_DIR SEED OUT.mp4            (needs the pictures: CQ_FRAMES=folder of 00000.png ...)
    python studio/proof3d_video.py SONG_DIR SEED MIX.wav --sound
    python studio/proof3d_video.py SONG_DIR SEED SHEET.jpg --frames auto | 0,120,300        (from CQ_FRAMES; it draws nothing itself)

Topic `wheels`: "why don't square wheels work?" / "wrong road." Geometry and clock: proof3d/wheels.py (its check() proves the claim before
anything is made). The toys: proof3d/scene.py, about a minute a picture of Cycles, so .github/workflows/proof3d_try.yml draws them in parts
and the nightly cannot. One film belongs to one stretch of one song; on another song this exits 3."""
import json, os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'proof3d'))
import turn_video as T
import wheels as W
SONG, LAND, FPS, SR = 'myth-of-sisyphus', 40.283, 30, T.SR


def clock(song_dir):
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: s = json.load(f)
    b = s['beat_times']; i = min(range(len(b)), key=lambda j: abs(b[j] - LAND)); return s, W.film_of(b, i - 16, i, i + 28), b[i - 16]


def knock(r, k):
    """A wooden wheel's flat side on the road, and the bowl answering."""
    x = np.arange(int(.45 * SR)) / SR; n = T.low(r.normal(0, 1, len(x)), 1800, 2); f = r.uniform(.96, 1.04)
    y = 1.0 * np.sin(2 * np.pi * (74 * f * x + 2.2 * (1 - np.exp(-x * 30)))) * np.exp(-x * 17) + .45 * np.sin(2 * np.pi * 212 * f * x) * np.exp(-x * 42) + .5 * n / np.abs(n).max() * np.exp(-x * 90) + .10 * np.sin(2 * np.pi * 1870 * f * x) * np.exp(-x * 14)
    return y * np.minimum(1, x / .001) * k


def slop(r):
    x = np.arange(int(.5 * SR)) / SR; y = T.low(T.low(r.normal(0, 1, len(x)), 2600, 2), 500, 2, 'high'); y /= np.abs(y).max(); out = y * np.exp(-((x - .12) / .07) ** 2) * .5
    for _ in range(4): a = r.uniform(.08, .3); q = np.maximum(x - a, 0); out += .35 * np.sin(2 * np.pi * (r.uniform(700, 1500) * q + 2600 * q * q)) * np.exp(-q * 45) * (x > a)
    return out


def sound(song_dir, out):
    """The song from start to end; before the landing it is lifted a little and the wheel knocks on every second beat; from the landing it is alone."""
    import soundfile as sf
    _s, F, t0 = clock(song_dir); n = int(F.dur * SR); y = T.pcm(os.path.join(song_dir, 'master.ogg'), t0, F.dur + .1, 2)[:n].copy(); t = np.arange(n) / SR; i = int((F.D - .02) * SR); r = np.random.RandomState(5)
    a, b = T.loud(y[:i]), T.loud(y[i:]); up = 10 ** (min(3., max(0, b - 5.5 - a)) / 20); y *= np.interp(t, [0, F.D - .05, F.D - .012], [up, up, 1])[:, None]; fx = np.zeros((n, 2), 'f4')
    for k, h in enumerate(F.thuds):
        for q, g, late in ((knock(r, 1.), .30 if k < len(F.thuds) - 1 else .22, 0), (slop(r), .10, .03)):
            j = int((h + late) * SR); m = min(len(q), n - j); fx[j:j + m] += (q[:m] * g)[:, None]
    y = y * 10 ** ((-11.3 - T.loud(y[i:])) / 20) + fx; y *= np.interp(t, [0, .012, F.dur - .05, F.dur - .004], [0, 1, 1, 0])[:, None]; y = np.tanh(y * .95) / .95 * .93; sf.write(out, y, SR)
    return dict(before=round(T.loud(y[:i]), 1), after=round(T.loud(y[i:]), 1), whole=round(T.loud(y), 1), peak=round(float(np.abs(y).max()), 2))


def credit(title):
    """The song's name as a transparent picture of the film's size."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    f = ImageFont.truetype(os.path.join(os.path.dirname(HERE), 'fonts', 'Inter-SemiBold.otf'), 34); im = Image.new('RGBA', (1080, 1920)); sh = Image.new('RGBA', im.size); ImageDraw.Draw(sh).text((540, 1478), title, font=f, fill=(30, 0, 40, 190), anchor='mm'); im = sh.filter(ImageFilter.GaussianBlur(5)); ImageDraw.Draw(im).text((540, 1476), title, font=f, fill=(255, 255, 255, 235), anchor='mm'); return im


def main():
    a = sys.argv[1:]; song_dir, out = a[0], os.path.abspath(a[2])
    if os.path.basename(os.path.normpath(song_dir)) != SONG: print('skip: proof3d is made for %s' % SONG); sys.exit(3)
    if '--sound' in a: print(sound(song_dir, out)); return
    fr = os.environ.get('CQ_FRAMES')
    if not fr or not os.path.isdir(fr): print('skip: no pictures (CQ_FRAMES); proof3d_try.yml draws them'); sys.exit(3)
    s, F, t0 = clock(song_dir); W.check(F); n = round(F.dur * FPS); tmp = tempfile.mkdtemp(prefix='proof3d-'); c = os.path.join(tmp, 'credit.png'); credit('%s / %s' % (s['title'].lower(), s.get('artist', 'Close Quarters').lower())).save(c)
    if '--frames' in a:
        from PIL import Image
        x = a[a.index('--frames') + 1]; ids = [round(n * k / 24) for k in range(24)] if x == 'auto' else [min(int(q), n - 1) for q in x.split(',')]; k = min(8, len(ids)); im = Image.new('RGB', (k * 270, -(-len(ids) // k) * 480)); m = Image.open(c)
        for j, q in enumerate(ids): p = Image.open(os.path.join(fr, '%05d.png' % q)).convert('RGB').resize((1080, 1920)); p.paste(m, (0, 0), m); im.paste(p.resize((270, 480), Image.LANCZOS), (j % k * 270, j // k * 480))
        im.save(out, quality=90); return
    miss = [q for q in range(n) if not os.path.exists(os.path.join(fr, '%05d.png' % q))]
    if miss: sys.exit('missing pictures: %s' % miss[:20])
    wav = os.path.join(tmp, 'mix.wav'); lv = sound(song_dir, wav); print('sound', lv)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(fr, '%05d.png'), '-i', c, '-i', wav, '-filter_complex', '[0]scale=1080:1920:flags=lanczos,noise=alls=3:allf=t[a];[a][1]overlay=0:0:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]', '-map', '[v]', '-map', '2:a', '-frames:v', str(n), '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-maxrate', '16M', '-bufsize', '32M',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True)
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as f: json.dump(dict(knobs=dict(topic='wheels'), plan=dict(t0=round(t0, 3), t1=round(t0 + F.dur, 3), drop=round(F.D, 3), dur=F.dur, levels=lv)), f)
    print('done', out, F.dur)


if __name__ == '__main__': main()
