#!/usr/bin/env python3
"""Style `seesound` (2026-12-25, after a pedals-and-oscilloscope reel Dylan sent; he put it on @how.does.that: "explanation stuff is for how does
that"): one instrument, one thing done to it, and a scope that draws exactly what you are hearing, for someone who has never touched music gear.

    python studio/seesound_video.py SONG_DIR SEED OUT.mp4      (needs CQ_PICTURES=film.mp4 of seesound_try.yml; CQ_GUITAR, CQ_MASTER: see sound.py)
    python studio/seesound_video.py SONG_DIR SEED SHEET.jpg --frames auto | 0,120,300

Film `late`: chorus, echo and reverb are the same trick, a copy of the sound that comes late. seesound/sound.py makes every effect out of that one
line, seesound/scope.py draws the glass from the same arrays, seesound/scene.py is the desk. It belongs to the first 20 bars of one song, where the
guitar is alone for 16 bars before the band; on another song this exits 3. The band's part is the record itself, untouched."""
import json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'seesound'))
import sound as S
SONG, FPS, W, H = 'wont-be-the-same-again', 30, 1080, 1920; N = int(np.ceil(S.T_END * FPS)); WHITE, GOLD, TEAL = (255, 255, 255), (255, 190, 60), (60, 240, 215); B = S.BAR
FONT = os.path.join(os.path.dirname(HERE), 'fonts', 'Poppins-Bold.ttf'); SMALL = os.path.join(os.path.dirname(HERE), 'fonts', 'Inter-SemiBold.otf')
# (from, to, lines; a line is [(words, colour), ...]). Every one stays 0.7 s or more; gold is always the guitar, teal always its copy.
SAY = [(0, S.HOOK[1], [[('chorus', TEAL)]]), (S.HOOK[1], S.HOOK[2], [[('echo', TEAL)]]), (S.HOOK[2], S.HOOK[3], [[('reverb', TEAL)]]), (S.HOOK[3], 2.5 * B, [[('all the ', WHITE), ('same trick', TEAL)]]),
       (2.5 * B + .02, S.T_COPY - .03, [[('one ', WHITE), ('guitar', GOLD)]]), (S.T_COPY + .05, S.T_FLANGE - .05, [[('plus a ', WHITE), ('copy', TEAL)]]),
       (S.T_FLANGE + .1, S.T_FLANGE + 1.65, [[('play it ', WHITE), ('late', TEAL)]]), (S.T_FLANGE + 1.7, S.T_CHORUS - .05, [[('a ', WHITE), ('flanger', TEAL)]]),
       (S.T_CHORUS + .15, S.T_CHORUS + 1.65, [[('a bit ', WHITE), ('later', TEAL)]]), (S.T_CHORUS + 1.7, S.T_SLAP - .05, [[('chorus', TEAL)]]),
       (S.T_SLAP + .15, S.T_SLAP + 1.65, [[('later', TEAL)]]), (S.T_SLAP + 1.7, S.T_ECHO - .05, [[('slapback', TEAL)]]),
       (S.T_ECHO + .15, S.T_ECHO + 1.25, [[('later still', TEAL)]]), (S.T_ECHO + 1.3, S.T_STOP1 - .03, [[('echo', TEAL)]]), (S.T_STOP1, S.T_HALL + .95, [[('guitar', GOLD), (' stops', WHITE)], [('copy', TEAL), (" doesn't", WHITE)]]),
       (S.T_HALL + 1.0, S.T_HALL + 3.1, [[('now ', WHITE), ('more copies', TEAL)]]), (S.T_HALL + 3.15, S.T_STOP2 - .03, [[('thousands', TEAL)]]), (S.T_STOP2, S.T_BAND - .06, [[('reverb', TEAL)]]),
       (S.T_BAND + 1.0, S.T_BAND + 3.35, [[('all of it is', WHITE)], [('a ', WHITE), ('late copy', TEAL)]])]
NOTE = (S.T_COPY - .85, S.T_FLANGE + 1.6, 'real guitar take. the effects are code.')
CREDIT = (S.T_BAND + 3.6, S.T_END + 1, "Won't Be the Same Again\nClose Quarters")


def layer(lines, size=128, y=330, font=FONT):
    """Words as a transparent picture, with a soft dark edge so they read on window and wall alike."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    im, sh = Image.new('RGBA', (W, H)), Image.new('L', (W, H)); d, q = ImageDraw.Draw(im), ImageDraw.Draw(sh); step = size * 1.08; y0 = y - step * (len(lines) - 1) / 2
    for k, l in enumerate(lines):
        s = size
        while True:
            f = ImageFont.truetype(font, int(s)); w = sum(f.getlength(t) for t, _ in l)
            if w <= 860 or s < 30: break
            s *= .96
        x = 520 - w / 2 if w > 780 else 540 - w / 2
        for t, c in l: d.text((x, y0 + k * step), t, font=f, fill=(*c, 255), anchor='lm'); q.text((x, y0 + k * step + 4), t, font=f, fill=255, anchor='lm', stroke_width=5); x += f.getlength(t)
    a = np.maximum(np.asarray(sh.filter(ImageFilter.GaussianBlur(5)), 'f4') * .62, np.asarray(sh.filter(ImageFilter.GaussianBlur(26)), 'f4') * .60); a = np.minimum(a, 255); o = Image.fromarray(np.dstack([np.zeros((H, W, 3), 'u1'), a.astype('u1')]), 'RGBA'); o.alpha_composite(im); return np.asarray(o, 'f4') / 255


class Words:
    def __init__(self):
        self.L = [(a, b, layer(l, 128 if len(l) == 1 else 112)) for a, b, l in SAY]; self.L.append((NOTE[0], NOTE[1], layer([[(NOTE[2], WHITE)]], 38, 432, SMALL))); a, b, c = CREDIT; self.L.append((a, b, layer([[(l, WHITE)] for l in c.split('\n')], 58, 340, SMALL)))

    def on(self, pic, t):
        """pic: h x w x 3, 0..1 sRGB. A word is whole on its first picture (it lands with the sound) and leaves in 60 ms."""
        for a, b, l in self.L:
            if not a - 1e-6 <= t < b: continue
            k = min(1., (b - t) / .06); soft = l is self.L[-1][2] or l is self.L[-2][2]; k *= min(1., (t - a) / .25) if soft else 1; q = l[..., 3:] * k; pic = pic * (1 - q) + l[..., :3] * q
        return pic


def grab(path, ids=None):
    """Pictures of the drawn film as 1080 x 1920 floats, one after another."""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', 'scale=1080:1920:flags=lanczos:in_color_matrix=bt709,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE); i = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        if ids is None or i in ids: yield i, np.frombuffer(b, 'u1').reshape(H, W, 3).astype('f4') / 255
        i += 1


def main():
    a = sys.argv[1:]; song, out = a[0], os.path.abspath(a[2])
    if os.path.basename(os.path.normpath(song)) != SONG: print('skip: seesound is made for %s' % SONG); sys.exit(3)
    film = os.environ.get('CQ_PICTURES')
    if not film or not os.path.exists(film): print('skip: no pictures (CQ_PICTURES); seesound_try.yml draws them'); sys.exit(3)
    K = Words()
    if '--frames' in a:
        from PIL import Image
        x = a[a.index('--frames') + 1]; ids = [round((N - 1) * k / 23) for k in range(24)] if x == 'auto' else [int(q) for q in x.split(',')]; c = min(8, len(ids)); im = Image.new('RGB', (c * 270, -(-len(ids) // c) * 480))
        for i, p in grab(film, set(ids)):
            for j in [j for j, q in enumerate(ids) if q == i]: im.paste(Image.fromarray((np.clip(K.on(p, i / FPS), 0, 1) * 255).astype('u1')).resize((270, 480), Image.LANCZOS), (j % c * 270, j // c * 480))
        im.save(out, quality=90); return
    import soundfile as sf
    s = S.build(song); j = json.load(open(os.environ.get('CQ_SCOPE', os.path.join(HERE, 'seesound', 'data', 'film.json'))))
    if not np.allclose(j.get('mark', [0]), S.mark(s), atol=2e-3): sys.exit('the scope was drawn from another guitar than this one: set CQ_GUITAR for scope.py and for this alike')
    wav = os.path.join(tempfile.mkdtemp(prefix='seesound-'), 'mix.wav'); sf.write(wav, s['mix'], S.SR, subtype='PCM_24')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-vf', 'noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-maxrate', '18M', '-bufsize', '36M', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], stdin=subprocess.PIPE); n = 0
    for i, q in grab(film): p.stdin.write((np.clip(K.on(q, i / FPS), 0, 1) * 255 + .5).astype('u1').tobytes()); n += 1
    p.stdin.close(); p.wait(); assert n == N, '%d pictures, not %d' % (n, N)
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as f: json.dump(dict(knobs=dict(film='late'), plan=dict(t0=0., t1=round(S.T_END, 3), drop=round(S.T_BAND, 3), dur=round(S.T_END, 3))), f)
    print('done', out, n)


if __name__ == '__main__': main()
