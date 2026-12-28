#!/usr/bin/env python3
"""glitch.archive.exe, style `bytes`: a famous photograph is a JPEG; every beat ONE byte of the file is changed.

    python studio/bytes_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")

2026-12-22. The page's glitches were footage melted by an effect, and nobody waits for an effect (space: 26 posts, median
94, best 167). This one is a real experiment you watch happen: the picture is encoded as an ordinary baseline JPEG, on each
beat one byte of its data is overwritten with another value, and the damaged file is opened again by an ordinary decoder
(libjpeg, through OpenCV). Nothing is drawn on: what you see is what the file now says. A JPEG stores each block of colour as
the difference from the one before and packs them in codes of varying length, so one wrong byte shifts everything after it:
that is why the tear starts at a row and runs to the bottom. The screen shows the byte's true address, its old and new
value, and how many bytes of how many have been changed. On a bar line every byte is put back and the photograph is whole.

What is on screen is counted, never invented: `edits` holds (offset, old, new) for every change; tests/test_bytes.py
decodes the file again from them. Pictures (knob `photo`): NASA photographs and paintings in the public domain, from
studio/coverart (index.json has source and licence). Never the band's cover, never a real person's face.

Flashing: one change a beat, two beats apart above 150 bpm, drawn as a sweep down the picture: under 3 a second.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import coverart

W, H, FPS = 1080, 1920, 30
MONO = os.path.join(REPO, 'fonts', 'JetBrainsMono-Bold.ttf')
# picture -> (what it is called on screen, focus x, y, zoom): the crop to 9:16. Each is in studio/coverart/index.json.
PHOTOS = {
    'blue_marble': ('The Blue Marble, Apollo 17, 1972', .5, .5, .0),
    'earthrise': ('Earthrise, Apollo 8, 1968', .55, .5, 1.0),
    'great_wave': ('The Great Wave, Hokusai, c. 1831', .28, .5, 1.0),
    'irises': ('Irises, Van Gogh, 1890', .5, .5, 1.0),
    'scream': ('The Scream, Munch, 1893', .55, .5, 1.0),
    'wheat_cypresses': ('Wheat Field with Cypresses, 1889', .82, .5, 1.0),
    'starry_night': ('Starry Night Over the Rhône, 1888', .5, .5, 1.0),
    'water_lilies': ('Bridge over a Pond of Water Lilies', .5, .5, 1.0),
    # 2026-12-27: NASA pictures of one whole thing (studio/coverart.py fetches them; on the menu once the file is there)
    'jupiter': ('Jupiter, Cassini, 2000', .5, .5, .0),
    'saturn': ('Saturn, Cassini, 2004', .5, .5, .0),
    'moon_man': ('Buzz Aldrin on the Moon, 1969', .5, .5, 1.0),
    'bootprint': ('Bootprint on the Moon, 1969', .5, .5, 1.0),
}
# earthrise: mostly black sky, so mostly plain bands. 2026-12-27: the Blue Marble did 1,524, three paintings 152 to 177 (n = 4): the space
# pictures lead and the paintings stay in as the control
WEIGHTS = {'blue_marble': 6, 'earthrise': 0, 'great_wave': 2, 'irises': 1, 'scream': 2, 'wheat_cypresses': 1, 'starry_night': 2, 'water_lilies': 1, 'jupiter': 6, 'saturn': 4, 'moon_man': 6, 'bootprint': 4}
PHOTOS = {k: v for k, v in PHOTOS.items() if os.path.exists(os.path.join(coverart.PICS, k + '.jpg'))}
ROWS = [.50, .72, .40, .60, .30, .52, .22, .44, .66, .16, .36, .10, .28, .48, .06]    # where each hit tears: closer and closer to the top
AFTER = 2.6                              # at least this many seconds of the whole picture at the end
MOST = 14.5                              # seconds
SWEEP = 9                                # frames a change takes to run down the picture


def crop(key):
    """The picture at 1080 x 1920 (BGR). blue_marble keeps its whole disc on its own black."""
    _, fx, fy, zoom = PHOTOS[key]; im = cv2.imread(coverart.path(key)); h, w = im.shape[:2]
    if not zoom:
        s = 1.12 * W / w; im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        x = (im.shape[1] - W) // 2; im = im[:, x:x + W]; out = np.zeros((H, W, 3), np.uint8); y = (H - im.shape[0]) // 2
        out[max(y, 0):max(y, 0) + min(H, im.shape[0])] = im[max(-y, 0):max(-y, 0) + H]
        return out
    cw = min(w, h * W / H) / zoom; ch = cw * H / W
    x, y = int(np.clip(fx * w - cw / 2, 0, w - cw)), int(np.clip(fy * h - ch / 2, 0, h - ch))
    return cv2.resize(im[y:y + int(ch), x:x + int(cw)], (W, H), interpolation=cv2.INTER_CUBIC)


def scan_start(data):
    """Where the picture data begins: the byte after the start-of-scan header."""
    k = data.index(b'\xff\xda'); return k + 2 + int.from_bytes(data[k + 2:k + 4], 'big')


def decode(data):
    im = cv2.imdecode(np.frombuffer(bytes(data), np.uint8), cv2.IMREAD_COLOR)
    return im if im is not None and im.shape[:2] == (H, W) else None


def torn(a, b):
    """The first row where two pictures differ clearly (H if they do not)."""
    d = cv2.reduce(cv2.absdiff(a, b).reshape(H, -1), 1, cv2.REDUCE_AVG, dtype=cv2.CV_32F).ravel(); k = np.nonzero(d > 2.5)[0]
    return int(k[0]) if len(k) else H


def detail(g):
    return float(np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean())


def change(data, pic, lo, clean, at, r, tries=26, used=()):
    """One byte of `data`, somewhere near offset `at`, that visibly damages the picture. -> (offset, old, new, picture, row)."""
    best = None
    for _ in range(tries):
        o = int(np.clip(at + r.gauss(0, .012) * len(data), lo + 64, len(data) - 64)); old, new = data[o], r.randrange(0, 255)
        if new == old or o in used or 255 in (old, data[o - 1]): continue               # 0xFF starts a marker: leave the file's structure alone
        t = bytearray(data); t[o] = new; im = decode(t)
        if im is None: continue
        row = torn(im, pic)
        if row >= H - 40: continue
        small = lambda a: cv2.resize(a[row:], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA).astype(np.float32)
        g, c, was = small(im), small(clean), small(pic)
        if float((np.abs(g - 128).max(-1) < 4).mean()) > .2: continue         # the decoder gave up: plain grey
        # the best damage still shows the picture: its drawing kept (not washed to white or sunk to black), its colours not
        kept = min(1.0, detail(g) / (detail(c) + 1e-3)); lum = g.mean(); wrong = np.abs(g - c).mean() / 90
        score = min(1.0, np.abs(g - was).mean() / 45) * (.15 + kept) * (.4 + min(1.0, wrong)) * (1 if 40 < lum < 200 else .5)
        if best is None or score > best[0]: best = (score, o, old, new, im, row)
    return best and best[1:]


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed)
        song = self.song = json.load(open(os.path.join(song_dir, 'song.json'))); self.tempo = song.get('tempo') or 120
        self.key = K.pick('photo', list(PHOTOS), random.Random(seed * 7919), weights=[WEIGHTS[k] for k in PHOTOS])
        b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; T = lambda b: float(audio.time_of_beat(song, b))
        bars = max(2, int(min(t1 - t0 + .1, MOST) / (240 / self.tempo)))
        self.t0, self.t1 = T(b0), T(b0 + 4 * bars); self.n = int(round((self.t1 - self.t0) * FPS))
        whole = next(k for k in range(1, bars + 1) if self.t1 - T(b0 + 4 * (bars - k)) >= AFTER or k == bars - 1)
        fr = lambda b: int(round((T(b) - self.t0) * FPS))
        self.D = fr(b0 + 4 * (bars - whole)); step = 2 if self.tempo > 150 else 1
        self.hits = [fr(b) for b in range(b0, b0 + 4 * (bars - whole), step)]
        a = audio.load(self.slug, self.t0, self.t1); self.kick = audio.hits(a['kicks'], a['n'], 6.0)
        self.clean = crop(self.key); ok, buf = cv2.imencode('.jpg', self.clean, [cv2.IMWRITE_JPEG_QUALITY, 88])
        self.file = bytes(buf); self.clean = decode(self.file); lo = self.lo = scan_start(self.file)
        # which offset draws which row: a few changes to the intact file, measured
        self.edits, self.pics, self.rows = [], [self.clean], [0]; table = [(0, lo)]
        for f in np.linspace(.03, .97, 26):
            t = bytearray(self.file); o = int(lo + f * (len(t) - lo))
            while 255 in (t[o], t[o - 1]): o += 1
            t[o] ^= 0x55; im = decode(bytes(t).replace(b'\xff\xff', b'\xff\x00') if t[o] == 255 else t)
            if im is not None and torn(im, self.clean) < H: table.append((torn(im, self.clean), o))
        table = sorted(table); ys, os_ = np.array([y for y, _ in table]), np.array([o for _, o in table])
        data = bytearray(self.file)
        for k, _ in enumerate(self.hits):
            row = ROWS[k] if k < len(ROWS) else r.uniform(.05, .6)
            used = {e[0] for e in self.edits if e}
            got = change(data, self.pics[-1], lo, self.clean, float(np.interp(row * H, ys, os_)), r, used=used) or change(data, self.pics[-1], lo, self.clean, r.uniform(lo, len(data)), r, 40, used)
            if not got: self.edits.append(None); self.pics.append(self.pics[-1]); self.rows.append(H); continue
            o, old, new, im, y = got; data[o] = new; self.edits.append((o, old, new)); self.pics.append(im); self.rows.append(y)
        F = lambda s: ImageFont.truetype(MONO, s)
        self.big, self.mid, self.small, self.tag = F(52), F(40), F(30), F(38)
        self.credit = '%s \u2014 close quarters' % song.get('title', self.slug).lower()

    def at(self, i):
        """(how many changes have been made by frame i, frames since the last)."""
        k = sum(h <= i for h in self.hits); return k, i - self.hits[k - 1]

    def picture(self, i):
        if i >= self.D:                                                       # every byte put back: healed from the top down
            f = i - self.D; y = int(H * min(1, (f + 1) / SWEEP)); im = self.clean.copy()
            if y < H: im[y:] = self.pics[-1][y:]; im[max(0, y - 14):y] = 255
            return im
        k, f = self.at(i); top = self.rows[k]; y = top + int((H - top) * min(1, (f + 1) / SWEEP)) if i else H
        im = self.pics[k].copy()
        if y < H: im[y:] = self.pics[k - 1][y:]; im[max(top, y - 10):y] = 255
        return im

    def frame(self, i):
        im = self.picture(i)
        z = 1.0 + .05 * i / self.n + .012 * float(self.kick[min(i, len(self.kick) - 1)])
        cy = H / 2; im = cv2.warpAffine(im, np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * cy]]), (W, H), flags=cv2.INTER_LINEAR)
        im = Image.fromarray(im[..., ::-1].copy()); d = ImageDraw.Draw(im, 'RGBA')
        def line(y, text, font, fill=(255, 255, 255), pad=16):
            w = d.textlength(text, font=font); a, b = font.getmetrics()
            d.rectangle([60 - pad, y - 8, 60 + w + pad, y + a + b + 6], fill=(8, 9, 14, 225)); d.text((60, y), text, font=font, fill=fill)
        whole = i >= self.D; k, f = self.at(i); n = sum(e is not None for e in self.edits[:k]); size = format(len(self.file), ',')
        line(264, 'every byte put back' if whole else 'this photo is a file.' if self.key in ('blue_marble', 'earthrise') else 'this painting is a file.', self.big)
        line(346, PHOTOS[self.key][0] if whole else 'each %s, one byte of it changes.' % ('beat' if len(self.hits) < 2 or self.tempo <= 150 else 'second beat'), self.mid)
        if not whole and self.edits[k - 1]:                                   # the byte itself, at the row it tore
            o, old, new = self.edits[k - 1]; y = int(np.clip(cy + (self.rows[k] - cy) * z - 66, 440, 1330))
            t = '0x%06X  %02X' % (o, old); w = d.textlength(t + ' > %02X' % new, font=self.tag)
            d.rectangle([44, y, 60 + w + 16, y + 60], fill=(255, 230, 60, 255)); d.text((60, y + 5), t, font=self.tag, fill=(10, 10, 14))
            d.text((60 + d.textlength(t, font=self.tag), y + 5), ' > %02X' % new, font=self.tag, fill=(205, 20, 30))
        line(1408, '0 bytes wrong' if whole else '%d of %s bytes wrong' % (n, size), self.big, (120, 255, 170) if whole else (255, 230, 60))
        d.text((60, 1500), self.credit, font=self.small, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    def record(self):
        e = coverart.entry(self.key)
        return dict(K.record(), plan=dict(t0=round(self.t0, 2), t1=round(self.t1, 2), photo=self.key, title=e['title'], licence=e['licence'],
                                          bytes=len(self.file), edits=[x for x in self.edits if x]))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640), Image.LANCZOS), (360 * j, 0))
            sheet.save(out); print('sheet', out, 'frames', self.n, 'whole at', self.D, 'hits', len(self.hits)); return
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('encode failed')
        audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh)
        print('done', out, K.record()['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
