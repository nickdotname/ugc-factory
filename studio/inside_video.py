#!/usr/bin/env python3
"""nostalgia.hub.vhs `inside` (2026-12-23): a paper plane is thrown in a bedroom at night, flies into a toy, and there is a
whole world in there, with another toy at its far end, and another in that. The last one opens on the bedroom it left, at the
moment it was thrown, so the video has no end.

    python studio/inside_video.py SONG_DIR SEED OUT.mp4 [--frames 0,40,90] [--small]      (CQ_WINDOW="t0,t1")

One camera, no cuts: every window is a real hole into the next set (studio/inside/render.py), every way through lands on a
bar line. Eight sets modelled in felt, card, wood and sweets (studio/inside/worlds.py), nothing real or branded, lit and
rendered in Blender's Cycles. Something is hidden in every one of them (knob `hunt`); the video never says where.
Why (what nostalgia pages go viral with, 2026-12): the everyday detail of a childhood room (the Korean car reel past 100 M,
"POV: you woke in 2007" 6 M: https://www.koreajoongangdaily.com, 'I can practically smell the quince') and, on this
network, one thing to look for. Knobs: route (the four worlds), hunt, line, pals (three palettes a world)."""
import json, os, random, shutil, subprocess, sys, tempfile, threading, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT

W, H, FPS = 1080, 1920, 24
PLACES = ['globe', 'weather', 'lunch', 'tank', 'book', 'space', 'play']
HUNT = {'duck': 'a yellow duck', 'sock': 'one red sock', 'key': 'a red key'}
LINES = {'hunt': ['{x} is hiding\nin every toy', 'every toy has\n{x} in it'],
         'home': ['every toy you lost\nis inside another one', 'you threw it in 1999.\nit never landed', "it's bigger\non the inside", 'where the toys go\nwhen you grow up']}


def bars(song, t0):
    """The bar lines from t0 on, and the beats, in seconds from the first bar line."""
    b = song['beat_times']; t0 = min(t0, max(b[0], b[-1] - 24)); dn = song.get('downbeats') or song.get('downbeat_times') or b[::4]; dn = [x for x in dn if x >= t0 - .02]; a = dn[0]
    return a, [x - a for x in dn], [x - a for x in b if x >= a - 1e-6]


def plan(song, seed, r, small=False):
    t0, dn, beats = bars(song, PT.window_start()); bar = (dn[min(8, len(dn) - 1)] - dn[0]) / min(8, len(dn) - 1); step = min((.5, 1, 1.5, 2), key=lambda k: abs(k * bar - 2.75)); T = step * bar      # a world lasts one bar, one and a half, or two
    grid = [min(beats, key=lambda x: abs(x - k * T)) for k in range(7)]
    route = K.pick('route', PLACES, r); rest = [p for p in PLACES if p != route]; r.shuffle(rest); way = [route] + rest[:3]                                   # the knob is the first world (frame 0 shows it); the others are drawn
    if os.environ.get('CQ_INSIDE'): way = os.environ['CQ_INSIDE'].split(',')
    n = len(way); hunt = K.pick('hunt', list(HUNT), r); kind = K.pick('words', ['hunt', 'hunt', 'home'], r); line = r.choice(LINES[kind]).format(x=HUNT[hunt])
    x = [grid[k + 1] - T * .28 for k in range(n + 1)]; x = [min(beats, key=lambda b: abs(b - v)) for v in x]; x = [(round(v * FPS) + .5) / FPS for v in x]        # ways through, on beats (the first comes sooner), and between two frames
    half = max(beats[1] - beats[0], min(beats, key=lambda b: abs(b - (x[-1] + T * .55)))); dur = round(half * FPS) / FPS; home = dict(world='bedroom', pal=r.randrange(3), seed=seed % 9973, spot=r.randrange(3))
    segs = [dict(home, t0=-(dur - x[n]), t1=x[0])] + [dict(world=w, pal=r.randrange(3), seed=seed % 9973 + 17 * (k + 1), t0=x[k], t1=x[k + 1], spot=r.randrange(3)) for k, w in enumerate(way)] + [dict(home, t0=x[n], t1=dur)]
    w, h, spp = (360, 640, 8) if small else (int(os.environ.get('CQ_IN_W', 540)), int(os.environ.get('CQ_IN_W', 540)) * 16 // 9, int(os.environ.get('CQ_IN_SPP', 4)))
    return dict(w=w, h=h, fps=FPS, spp=spp, minutes=float(os.environ.get('CQ_IN_MIN', 60)), dur=dur, beats=beats[:80], seed=seed % 9973, hunt=hunt, segs=segs, line=line, font=os.path.join(HERE, 'animkit', 'kit', 'fonts', 'none') and _font()), t0


def _font(): return next((p for p in (os.path.join(REPO, 'fonts', 'Inter-Bold.otf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if os.path.exists(p)), None)


class Finish:
    """Puts the two worlds of a window together, then the lens: glow, a dark edge, grain, the words."""
    def __init__(self, P, title):
        self.P = P; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.hypot((xx / W - .5) * .9, (yy / H - .5)); self.vig = (1 - .42 * np.clip(d - .30, 0, 1) ** 1.3)[..., None]
        rg = np.random.default_rng(P['seed']); self.grain = [cv2.resize(rg.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H))[..., None] * .009 for _ in range(5)]
        self.text = self.words(P['line'], title)

    def words(self, line, title):
        f = os.path.join(REPO, 'fonts', 'Fraunces.ttf'); f = f if os.path.exists(f) else _font(); im = Image.new('RGBA', (W, H)); sh = Image.new('L', (W, H)); d, s = ImageDraw.Draw(im), ImageDraw.Draw(sh); F = ImageFont.truetype(f, 82)
        for k, row in enumerate(line.split('\n')): p = (W / 2, 300 + 94 * k); s.text(p, row, font=F, fill=255, anchor='mm', stroke_width=12); d.text(p, row, font=F, fill=(255, 251, 240, 255), anchor='mm')
        for x, c, F in ((96, '♪', ImageFont.truetype(os.path.join(REPO, 'fonts', 'LiberationSans-Regular.ttf'), 34)), (122, title, ImageFont.truetype(_font(), 30))): s.text((x, 1480), c, font=F, fill=230, anchor='ls', stroke_width=5); d.text((x, 1480), c, font=F, fill=(255, 251, 240, 235), anchor='ls')       # Inter has no note sign
        a = np.asarray(im, np.float32) / 255; return cv2.GaussianBlur(np.asarray(sh, np.float32) / 255, (0, 0), 11)[..., None] * .62, a[..., :3], a[..., 3:]

    def over(self, x, img):
        """Lays a world over the one behind it. A few samples leave the edge of the hole speckled: the edge is smoothed, and its colour is taken from the solid side."""
        raw = x[..., 3]
        if raw.min() > .99: return x[..., :3]
        al = cv2.GaussianBlur(cv2.medianBlur((raw * 255).astype(np.uint8), 5).astype(np.float32) / 255, (0, 0), 1.0)[..., None]; g = cv2.GaussianBlur(np.dstack([x[..., :3] * raw[..., None], raw]), (0, 0), 2.2)
        rgb = np.where(raw[..., None] > .97, x[..., :3], g[..., :3] / (g[..., 3:] + 1e-4)); return rgb * al + img * (1 - al)

    def frame(self, i, d):
        def rd(tag): p = os.path.join(d, '%05d_%s.png' % (i, tag)); x = cv2.imread(p, -1) if os.path.exists(p) else None; return None if x is None else cv2.cvtColor(x, cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255
        img = np.zeros((self.P['h'], self.P['w'], 3), np.float32)
        for x in [y for y in (rd('c'), rd('b'), rd('a')) if y is not None]: img = self.over(x, img)       # the farthest world first, each seen through the hole in the one before
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4); img = np.clip(img, 0, 1); soft = cv2.GaussianBlur(img, (0, 0), 1.4); img = img + .55 * (img - soft); lum = img.mean(-1, keepdims=True); img = np.clip(lum + (img - lum) * 1.18, 0, 1); img = np.clip(img * 1.05 - .014, 0, 1); small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hot = np.clip(small.max(-1, keepdims=True) - .72, 0, 1) * 2.4
        img = img + cv2.resize(cv2.GaussianBlur(small * hot, (0, 0), 14), (W, H)) * .55; img = img * self.vig + self.grain[i % 5]; s, c, al = self.text; img = img * (1 - s); img = img * (1 - al) + c * al; return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)


def draw(P, tmp, done=lambda i: None):
    py = os.environ.get('CQ_BPY') or sys.executable; pj = os.path.join(tmp, 'plan.json'); json.dump(P, open(pj, 'w'))
    p = subprocess.Popen([py, os.path.join(HERE, 'inside', 'render.py'), pj, tmp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); log = []
    for ln in p.stdout:
        if ln.startswith('@@done'): done(ln.split())
        elif ln.startswith('built'): print(ln.strip(), flush=True)
        else: log.append(ln)
    if p.wait(): sys.exit('the worlds did not render:\n' + ''.join(log[-25:]))


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); song = PT.song_of(song_dir); r = random.Random(seed * 7919 + 1999); small = '--small' in sys.argv; P, t0 = plan(song, seed, r, small); n = int(round(P['dur'] * FPS))
    print('inside:', ' > '.join('%s@%.2f' % (s['world'], max(0, s['t0'])) for s in P['segs']), '| %.1f s | %s | %r' % (P['dur'], P['hunt'], P['line']), flush=True); fin = Finish(P, song['title'] + ' · @close__quarters'); tmp = tempfile.mkdtemp(prefix='inside-')
    if '--frames' in sys.argv:
        v = sys.argv[sys.argv.index('--frames') + 1]; P['frames'] = sorted({min(n - 1, int(x)) for x in v.split(',')}); tic = time.time(); draw(P, tmp, lambda q: print(q[1:], flush=True)); ims = [Image.fromarray(fin.frame(i, tmp)).resize((432, 768), Image.LANCZOS) for i in P['frames']]; c = min(5, len(ims)); sh = Image.new('RGB', (432 * c, 768 * ((len(ims) + c - 1) // c)))
        for k, im in enumerate(ims): sh.paste(im, (432 * (k % c), 768 * (k // c)))
        sh.save(out); shutil.rmtree(tmp); print('sheet', out, K.record()['knobs']); return
    if os.environ.get('CQ_IN_PART'):                              # "0/2": only that share of the frames, as a silent piece (for a sample drawn in two goes)
        a, b = (int(x) for x in os.environ['CQ_IN_PART'].split('/')); P['frames'] = list(range(n * a // b, n * (a + 1) // b))
    draw(P, tmp, lambda q: int(q[1]) % 24 == 0 and print(*q[1:], flush=True)); vid = os.path.join(tmp, 'v.mp4')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in P.get('frames') or range(n): ff.stdin.write(fin.frame(i, tmp).tobytes())
    ff.stdin.close(); ff.wait()
    if P.get('frames'): shutil.copy(vid, out); shutil.copy(os.path.join(tmp, 'seen.json'), out[:-4] + '.json'); shutil.rmtree(tmp); return
    PT.mux(vid, song_dir, t0, n / FPS, out); seen = json.load(open(os.path.join(tmp, 'seen.json'))); rec = K.record()
    json.dump(dict(rec, plan=dict(t0=t0, t1=t0 + n / FPS, route=[s['world'] for s in P['segs']], seen={k: [v[0], v[-1]] for k, v in seen.items()}, line=P['line'].replace('\n', ' '))), open(out[:-4] + '.json', 'w'), ensure_ascii=False); shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % (n / FPS), seen and {k: len(v) for k, v in seen.items()})


if __name__ == '__main__': main()
