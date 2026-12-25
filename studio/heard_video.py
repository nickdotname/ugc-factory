#!/usr/bin/env python3
"""Style `heard` (sonic.dancer, 2026-12-25, paused until Dylan has seen the samples): a song as something anyone gets in a second.

    python studio/heard_video.py SONG_DIR SEED OUT.mp4 [--raw drawn.mp4] [--sound mix.wav]      SHEET.png --frames 0,60,300 [--raw drawn.mp4]
    CQ_KNOBS='{"film":"places"}'    places: the bathroom at a party > the line for it > the kitchen > the front row, one walk, one song (Talk)
                                    circle: a bar is a turn; the kick pulls a triangle, the snare a line, the hats ring the rim (Hair of the Dog)

studio/heard/: timing (what happens when), places + people + kit and circle (Blender), draw (frames), places_sound and sound (what is heard).
Hours of drawing on two cores: .github/workflows/heard_try.yml shares it out and leaves <film>-raw.mp4 on branch heard-out; this file adds words,
glow and sound. Without --raw everything is drawn here. Each film belongs to one stretch of one song: on another song it exits 3."""
import json, os, random, subprocess, sys, tempfile
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'heard')]
import timing as T
W, H, FPS = 1080, 1920, 30; FONT = os.path.join(os.path.dirname(HERE), 'fonts', 'Montserrat-ExtraBold.ttf')
CREDIT = {k: '%s / close quarters' % json.load(open(os.path.join(T.SONGS, f['song'], 'song.json')))['title'].lower() for k, f in T.FILMS.items()}


def words(film):
    """(from, to, the words, y of the middle)."""
    B = T.grid(film)[1][::16]
    if film == 'places': return [(-1, B[2] - .25, 'the bathroom\nat a party', 330), (B[2] + .35, B[4] - .35, 'the line for it', 330), (B[4] + .05, B[6] - .35, 'the kitchen', 330), (B[6] + .02, B[7] + .9, 'front row', 330), (B[8] + .55, 99, 'which room\nare you?', 330)]
    return [(-1, B[2] - .12, 'the kick makes\na triangle', 330), (B[2] + .02, B[4] - .12, 'the snare\ncuts it', 330), (B[4] + .02, B[5] - .12, 'hats go round', 330), (B[5] + .02, B[7] - .1, 'now everybody', 330), (B[9] + .02, 99, 'still hear\nthe triangle?', 330)]


def label(s, size, shadow=.72):
    """Words as a picture with their own soft shadow (premultiplied, float)."""
    f = ImageFont.truetype(FONT, size); d = ImageDraw.Draw(Image.new('L', (8, 8))); L = s.split('\n'); lh = int(size * 1.08); w = int(max(d.textlength(x, f) for x in L)) + 160; h = lh * len(L) + 160; a = Image.new('L', (w, h)); d = ImageDraw.Draw(a)
    for i, x in enumerate(L): d.text((w / 2, 80 + lh * (i + .5)), x, 255, f, anchor='mm')
    sh = np.asarray(a.filter(ImageFilter.GaussianBlur(size * .16)), 'f4') / 255; s2 = np.roll(np.asarray(a.filter(ImageFilter.GaussianBlur(size * .035)), 'f4') / 255, 4, 0); return np.asarray(a, 'f4') / 255, np.clip(sh * 1.25 + s2 * .35, 0, 1) * shadow


class Finish:
    def __init__(self, film):
        self.film = film; self.w = [(a, b, label(s, 104), y) for a, b, s, y in words(film)]; self.c = label(CREDIT[film], 30, .5); y, x = np.mgrid[0:H, 0:W]; self.v = (1 - .16 * np.clip(np.hypot((x - W / 2) / (W * .75), (y - H / 2) / (H * .62)) - .55, 0, 1) ** 1.5)[..., None].astype('f4')

    def put(self, im, lab, cx, cy, k=1.0, s=1.0):
        a, sh = lab
        if s != 1: a, sh = (cv2.resize(q, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for q in (a, sh))
        h, w = a.shape; x, y = int(cx - w / 2), int(cy - h / 2); x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h); a, sh = (q[y0 - y:y1 - y, x0 - x:x1 - x, None] * k for q in (a, sh)); r = im[y0:y1, x0:x1]; im[y0:y1, x0:x1] = r * (1 - sh) * (1 - a) + 252 * a

    def frame(self, im, t):
        if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)
        im = im.astype('f4'); im += .35 * (im - cv2.GaussianBlur(im, (0, 0), 1.6)); s = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hot = np.clip(s - 178, 0, None) * 1.3; g = cv2.GaussianBlur(hot, (0, 0), 6) * .55 + cv2.GaussianBlur(hot, (0, 0), 22) * .45; g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * .34; im = np.clip(im, 0, 255); im = (255 - (255 - im) * (1 - np.clip(g, 0, 255) / 255)) * self.v
        for a, b, lab, y in self.w:
            i = min(1, max(0, (t - a) / .22)) if a >= 0 else 1; o = min(1, max(0, (b - t) / .16)); i, o = (x * x * (3 - 2 * x) for x in (i, o))
            if i * o > 0: self.put(im, lab, W / 2, y + 26 * (1 - i), i * o, .94 + .06 * i)
        self.put(im, self.c, W / 2, 1476, .82); return np.clip(im + .5, 0, 255).astype('u1')


def drawn(film, raw, frames=None):
    """The frames without words: from a drawn film, or drawn now."""
    if raw:
        c = cv2.VideoCapture(raw); n = 0
        while True:
            ok, im = c.read()
            if not ok: break
            if frames is None or n in frames: yield n, im
            n += 1
        return
    d = tempfile.mkdtemp(); fr = frames or list(range(T.FRAMES[film])); subprocess.run([os.environ.get('CQ_BPY', sys.executable), os.path.join(HERE, 'heard', 'draw.py'), film, d, '--frames', ','.join(map(str, fr)), '--scale', '30' if frames else '70', '--spp', '12' if frames else '20'], check=True, stdout=subprocess.DEVNULL)
    for f in fr: yield f, cv2.imread(os.path.join(d, '%05d.png' % f)); os.remove(os.path.join(d, '%05d.png' % f))


def sound(film, d):
    if film == 'places': import places_sound; places_sound.make(d); return d + '/places.wav'
    import hifi, sound as S; t0, g = T.grid('circle'); st = hifi.ensure(T.FILMS['circle']['song'], t0 - .5, t0 + g[-1] + .5)
    if not st or not os.path.isdir(st + '/kit'): print('heard: no separated drums here (heard_try.yml, "sound", makes the mix)'); sys.exit(3)
    S.circle(d, st); return d + '/circle.wav'


def main():
    a = sys.argv[1:]; opt = {a[i]: a[i + 1] for i in range(3, len(a) - 1) if a[i].startswith('--')}; song, seed, out = a[:3]; k = json.loads(os.environ.get('CQ_KNOBS') or '{}'); slug = os.path.basename(os.path.normpath(song)); fits = [f for f, v in T.FILMS.items() if v['song'] == slug]
    film = k.get('film') or (random.Random(int(seed)).choice(fits) if fits else None)
    if film not in fits: print('heard: no film for', slug); sys.exit(3)
    F = Finish(film)
    if '--frames' in opt:
        fr = [int(x) for x in opt['--frames'].split(',')]; cv2.imwrite(out, np.hstack([cv2.resize(F.frame(im, f / FPS), (405, 720), interpolation=cv2.INTER_AREA) for f, im in drawn(film, opt.get('--raw'), fr)])); return
    d = tempfile.mkdtemp(); w = opt.get('--sound') or sound(film, d); n = T.FRAMES[film]
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', w, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', os.environ.get('CQ_CRF', '18'), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-t', '%.4f' % (n / FPS), '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f, im in drawn(film, opt.get('--raw')): p.stdin.write(F.frame(im, f / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0; B = T.grid(film)[1][::16]
    json.dump(dict(style='heard', song=slug, seed=int(seed), knobs=dict(film=film), window=[round(T.grid(film)[0], 3), round(T.grid(film)[0] + B[-1], 3)], words=[x[2].replace('\n', ' ') for x in words(film)]), open(os.path.splitext(out)[0] + '.json', 'w'))


if __name__ == '__main__': main()
