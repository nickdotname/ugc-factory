#!/usr/bin/env python3
"""zoom.into.art, style `detail`: a famous painting with something hiding in it, and a camera that goes and finds it.

    python studio/detail_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/detail_video.py SONG_DIR SEED SHEET.png --frames 0,90,200     (a contact sheet; CQ_KNOBS='{"work":"pearl"}')

Why (review 2026-12-21): the page's dives (studio/zoom_video.py) pick their spot by computer, a face or the busiest
patch, so "look at the bottom left corner" often led to nothing worth seeing, and then held still. Here every stop is
chosen by hand and says one checked fact (studio/detail/works.json, with the source): Holbein's skull, the two people
in van Eyck's mirror, the trapeze artist's green shoes in Manet's bar.

The claim is on frame 0 over the painting; the camera flies from stop to stop, landing on the song's bar lines (beats
where the bars are long), each with one line; then the whole work with its name, and the last 9 frames fade into frame
0. The Ambassadors has a `turn`: the smear on its floor is squeezed along its own length, on screen, until it is the
skull Holbein drew it from (an affine un-stretch: what you see from beside the panel, less the perspective).
Knob: work. The pictures are public-domain files from Wikimedia Commons (studio/detail/fetch.py), kept in the
art-library release (studio/art.py `details`)."""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import art

W, H, FPS = 1080, 1920, 30
CY = 800.0                                    # where a stop's centre sits on screen: the line of words is under it
FADE = 9
HOOK, STOP, END = 2.6, 3.0, 2.8               # seconds each part wants, before it is put on the beat
# the skull: the smear's axis, how far it is squeezed along it and the turn that stands it up; centre as shares of the picture
SKULL = dict(x=.475, y=.88, ang=-25.0, k=6.4, rot=-48.0, px=0.62 / 3840)


def works():
    with open(os.path.join(HERE, 'detail', 'works.json')) as f: return json.load(f)['works']


def path_of(key): return os.path.join(art.CACHE, 'detail_%s.jpg' % key)


def ready(key):
    """The painting's file, from the art-library release if it is not here yet; None when the library has no such work."""
    p = path_of(key)
    if not os.path.exists(p):
        os.makedirs(art.CACHE, exist_ok=True)
        subprocess.run(['gh', 'release', 'download', art.RELEASE, '-R', art.REPO, '-p', os.path.basename(p), '-D', art.CACHE, '--skip-existing'], capture_output=True)
    return p if os.path.exists(p) else None


def timeline(beats, n, stops):
    """Frames where the hook's hold ends (the first flight lands there) and each later stop lands, then the end card's,
    each on a bar line when one is within 0.7 s of where it is wanted, else on the nearest beat. beats: [(number, frame)]."""
    scale = min(1.0, (n / FPS - 0.3) / (HOOK + STOP * stops + END)); out, t = [], HOOK * scale
    for j in range(stops + 1):
        want = t * FPS
        bars = [f for b, f in beats if b % 4 == 0 and abs(f - want) <= 0.7 * FPS]
        c = bars or [f for _, f in beats if abs(f - want) <= 0.5 * FPS] or [want]
        out.append(int(round(min(c, key=lambda f: abs(f - want))))); t += STOP * scale
    return out


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def ease(u): u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed); all_ = works()
        key = K.pick('work', [w['key'] for w in all_], r); self.work = w = next(x for x in all_ if x['key'] == key)
        p = ready(key)
        if not p: print('skip: the art library has no %s yet: run the art workflow' % key, flush=True); sys.exit(3)
        want = HOOK + STOP * len(w['stops']) + END
        if t1 - t0 < want * 0.75: print('skip: %.1f s is too short' % (t1 - t0), flush=True); sys.exit(3)
        a = audio.load(self.slug, t0, min(t1, t0 + want)); n = a['n']
        self.kick = audio.hits(a['kicks'], n, 7.0) if len(a.get('kicks', [])) else np.zeros(n)
        self.cuts = timeline([(b, f) for b, f in a['beats'] if f >= 0], n, len(w['stops']))
        self.n = n; self.t0, self.t1 = t0, t0 + n / FPS
        img = cv2.imread(p, cv2.IMREAD_COLOR); self.ih, self.iw = img.shape[:2]
        self.pyr = [img]
        while max(self.pyr[-1].shape[:2]) > 700: self.pyr.append(cv2.pyrDown(self.pyr[-1]))
        # the opening view fills the screen: the picture's height a little over the space between Instagram's bars
        s0 = min(self.ih / 1640.0, self.iw / W)
        x0 = min(max(w['at'][0] * self.iw, W / 2 * s0), self.iw - W / 2 * s0)
        self.home = self.cam(x0, self.ih / 2 if self.ih / s0 <= 1800 else w['at'][1] * self.ih, s0)
        self.views = [self.home]
        for st in w['stops']:
            if st.get('turn') == 'skull':
                k = SKULL; s = k['px'] * self.iw; a_ = math.radians(k['ang'])
                u = np.array([math.cos(a_), math.sin(a_)]); v = np.array([-u[1], u[0]]); q = math.radians(k['rot'])
                B = np.stack([v * s, -u * s * k['k']], 1) @ np.array([[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]])
                self.views.append((np.array([k['x'] * self.iw, k['y'] * self.ih]), B))
            else: self.views.append(self.cam(st['x'] * self.iw, st['y'] * self.ih, st['w'] * self.iw / W))
        se = max(self.iw / 1000.0, self.ih / 1150.0); self.views.append(self.cam(self.iw / 2, self.ih / 2, se))   # the whole work, for its name
        sm = self.pyr[-1]; s = max(W / sm.shape[1], H / sm.shape[0]) * 1.1
        bg = cv2.resize(sm, None, fx=s, fy=s); y0, x0 = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2
        self.bg = cv2.GaussianBlur(bg[y0:y0 + H, x0:x0 + W], (0, 0), 38).astype(np.float32) * 0.38
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters'))
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        self.shade = 1 - 0.62 * np.clip((yy - 1080) / 260, 0, 1) * np.clip((1720 - yy) / 160, 0, 1)            # the words' own dark

    @staticmethod
    def cam(x, y, s): return np.array([x, y], float), np.eye(2) * s

    def between(self, a, b, u, dip=0.0):
        """The view u of the way from a to b: the turn, the two scales (in log) and the centre each go their own smooth
        way; `dip` lifts the camera back in the middle of a flight so both ends are seen to be one picture."""
        def parts(B):
            U, S, Vt = np.linalg.svd(B); R = U @ Vt; return math.atan2(R[1, 0], R[0, 0]), Vt.T @ np.diag(S) @ Vt
        (ca, Ba), (cb, Bb) = a, b; ta, Pa = parts(Ba); tb, Pb = parts(Bb)
        d = (tb - ta + math.pi) % (2 * math.pi) - math.pi; t = ta + d * u
        def logm(P): e, V = np.linalg.eigh(P); return V @ np.diag(np.log(e)) @ V.T
        e, V = np.linalg.eigh(logm(Pa) * (1 - u) + logm(Pb) * u); P = V @ np.diag(np.exp(e + dip * math.sin(math.pi * u))) @ V.T
        return ca + (cb - ca) * u, np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]) @ P

    def view(self, i):
        """The camera at frame i, and which part we are in (0 the hook, 1.. the stops, last the name)."""
        j = sum(1 for c in self.cuts if i >= c); turn = lambda q: 0 < q <= len(self.work['stops']) and 'turn' in self.work['stops'][q - 1]
        c, B = self.views[j]; since = (i - (self.cuts[j - 1] if j else 0)) / FPS
        if j < len(self.views) - 1:                                                 # never still: a slow push all through the hold
            B = B * (1 - 0.05 * min(1.0, since / 3.2) if j else 1 - 0.035 * since / 3.0)
        cam = (c, B); nxt = j + 1
        if nxt < len(self.views):
            fly = int((0.95 if turn(nxt) else 0.62) * FPS); start = self.cuts[j] - fly
            if i >= start:
                far = np.linalg.norm(self.views[nxt][0] - c) / (W * min(np.linalg.svd(B)[1].max(), np.linalg.svd(self.views[nxt][1])[1].max()))
                cam = self.between(cam, self.views[nxt], ease((i - start + 1) / fly), 0.0 if turn(nxt) or turn(j) or nxt == len(self.views) - 1 else min(0.9, 0.16 * far))
        return cam, j

    def picture(self, cam):
        c, B = cam; s = np.linalg.svd(B)[1]; ss = 2 if s.max() > 1.6 * s.min() else 1  # squeezed one way: drawn at twice the size, so the long way does not alias
        lvl = max(0, min(len(self.pyr) - 1, int(math.floor(math.log2(max(1.0, s.min() / ss * (1.6 if ss > 1 else 1.0)))))))
        src = self.pyr[lvl]; f = 2.0 ** lvl; A = B / ss
        o = c - A @ np.array([W / 2 * ss, CY * ss]); M = np.c_[A, o] / f
        size = (W * ss, H * ss)
        pic = cv2.warpAffine(src, M, size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP if s.max() < 1 else cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        ins = cv2.warpAffine(np.full(src.shape[:2], 255, np.uint8), M, size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
        if ss > 1: pic = cv2.resize(pic, (W, H), interpolation=cv2.INTER_AREA); ins = cv2.resize(ins, (W, H), interpolation=cv2.INTER_AREA)
        m = ins.astype(np.float32)[..., None] / 255
        return self.bg * (1 - m) + pic.astype(np.float32) * m

    def words(self, im, txt, y, size, u=1.0):
        """Up to three centred lines ending near y, popping in over u."""
        d = ImageDraw.Draw(im); f = font('Montserrat-ExtraBold.ttf', size); rows, cur = [], ''
        for w in txt.split():
            t = (cur + ' ' + w).strip()
            if f.getlength(t) <= 860 or not cur: cur = t
            else: rows.append(cur); cur = w
        rows.append(cur); ws = txt.split()
        if len(rows) > 1:                                                           # the same number of lines, as even as they can be: no lonely last word
            from itertools import combinations
            cut = lambda q: [' '.join(ws[a:b]) for a, b in zip((0,) + q, q + (len(ws),))]
            rows = min((cut(q) for q in combinations(range(1, len(ws)), len(rows) - 1)), key=lambda rs: max(f.getlength(r) for r in rs))
        y -= int(size * 0.6 * (len(rows) - 1)); y += int(18 * (1 - u))
        for r in rows:
            d.text((W / 2, y), r, font=f, fill=(255, 255, 255), anchor='mm', stroke_width=5, stroke_fill=(12, 10, 12)); y += int(size * 1.2)

    def raw(self, i):
        cam, j = self.view(i); k = float(self.kick[min(i, self.n - 1)])
        cam = (cam[0], cam[1] / (1 + 0.012 * k)); img = self.picture(cam) * self.shade
        im = Image.fromarray(np.clip(img[..., ::-1], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); w = self.work
        away = j < len(self.cuts) and j > 0 and i >= self.cuts[j] - int(0.4 * FPS)          # the line goes as the camera leaves
        if j == 0: self.words(im, w['hook'], 1300, 78)
        elif j <= len(w['stops']) and not away: self.words(im, w['stops'][j - 1]['say'], 1330, 64, ease((i - self.cuts[j - 1]) / 5))
        elif j > len(w['stops']):
            d.text((W / 2, 1385), w['title'], font=self.fitted('Fraunces.ttf', 64, w['title']), fill=(250, 246, 236), anchor='mm', stroke_width=3, stroke_fill=(12, 10, 12))
            s = '%s, %s · %s' % (w['artist'], w['date'], w['museum'])
            d.text((W / 2, 1442), s, font=self.fitted('Figtree.ttf', 32, s), fill=(226, 220, 208), anchor='mm', stroke_width=2, stroke_fill=(12, 10, 12))
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        d.text((W / 2, 1492), self.credit, font=ImageFont.truetype(sans, 26) if os.path.exists(sans) else font('Figtree.ttf', 26), fill=(214, 208, 198), anchor='mm', stroke_width=2, stroke_fill=(12, 10, 12))
        return np.asarray(im)

    @staticmethod
    def fitted(name, size, s, w=900):
        while font(name, size).getlength(s) > w: size -= 2
        return font(name, size)

    def frame(self, i):
        o = self.raw(i); tail = self.n - i
        if tail > FADE: return o
        if not hasattr(self, '_f0'): self._f0 = self.raw(0).astype(np.float32)
        a = (FADE + 1 - tail) / (FADE + 1); return (o * (1 - a) + self._f0 * a).astype(np.uint8)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, i in enumerate(fs): sheet.paste(Image.fromarray(self.frame(i)).resize((360, 640), Image.LANCZOS), (360 * j, 0))
            sheet.save(out); print('sheet', out, self.work['key'], self.n, 'frames, cuts', self.cuts); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), footage=['detail:' + self.work['key']]), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'], '%.1f s' % (self.n / FPS))


if __name__ == '__main__':
    w_ = os.environ.get('CQ_WINDOW'); t0_, t1_ = (float(x) for x in w_.split(',')) if w_ else (30.0, 48.0)
    Video(sys.argv[1], int(sys.argv[2]), t0_, t1_).render(sys.argv[3])
