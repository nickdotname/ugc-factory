#!/usr/bin/env python3
"""retro.vibes.arcade, style `listen`: "this song on every retro device", a PS2-era 3D tour cut on bars.

    python studio/listen_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/listen_video.py SONG_DIR SEED SHEET.png --frames 20,140,250   (a contact sheet; --full also saves each frame)

Every two bars the song moves to another device, each in its own PS2-style set built in Blender
(studio/listen/rooms.py): a record player in a bedroom at night, a boombox on a stoop at dusk, a Walkman on a night
bus, a tape deck in a car in the rain, a jukebox in a diner, a handheld console on a bedroom floor. The audio of each
stretch is really processed to sound like that device (studio/listen/fx.py: EQ and band limits, saturation, wow and
flutter, crackle, hiss, bit crush, mono, a room), and a HUD panel draws the device's frequency response with the live
spectrum on it, so the EQ can be seen as well as heard. The devices move to the processed audio: VU needles, EQ bars,
speaker cones on the kicks, reels and platters turning.

The look (docs/brain/reviews/2026-12-16-retro-listen.md, the PS2 checklist): rendered at 432 x 768 with one sample a
pixel and no anti-aliasing, unlit materials of small muddy photo-like textures times baked vertex light, distance fog,
then studio/ps2look.py (bloom, 35% trails, a warm haze, ordered dither) and a smooth scale to 1080 x 1920, soft like a
PS2 on a TV.
No band, no footage, no logos: everything is ours.

Knobs: mode (tour: devices in a shuffled order / decades: oldest to newest), first (the cover's device), bars (2 or 1
a device), count (4-6 devices), light (night / golden / snow), grade (sa / vc / cold colour filter), title (every /
year / speakers wording), hud (eq / none). Each device's place is drawn per video (PLACES: vinyl bedroom or record
store, boombox stoop or court, Walkman bus or park, car rain or sunset) and written to the .json.
Exits 3 when the stretch holds fewer than four devices' worth of bars."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'listen'))
import beat as audio
import knobs as K
import credit as _credit
import ps2look
import fx
from pixel import G

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
RW, RH = 432, 768                     # PS2's 640 x 448, turned upright; shown smoothly scaled, like a PS2 on a TV
SAFE_TOP, SAFE_BOTTOM = 250, 1500

# the devices: their set in studio/listen/rooms.py, the words on screen, the year for the decades mode
DEVICES = {
    'gramophone': dict(say='ON A GRAMOPHONE', sub='1925 · 78 RPM · ACOUSTIC HORN', year=1925),
    'jukebox':  dict(say='ON A DINER JUKEBOX', sub='1956 · 150 HZ - 6 KHZ · ROOM', year=1956),
    'radio':    dict(say='ON AM RADIO', sub='1962 · 300 HZ - 3 KHZ · STATIC', year=1962),
    'vinyl':    dict(say='ON VINYL', sub='1977 · 40 HZ - 10 KHZ · CRACKLE', year=1977),
    'walkman':  dict(say='ON A WALKMAN', sub='1983 · 120 HZ - 9 KHZ · WOW + HISS', year=1983),
    'boombox':  dict(say='ON A BOOMBOX', sub='1986 · 200 HZ - 5 KHZ · DISTORTED', year=1986),
    'car':      dict(say='IN A CAR TAPE DECK', sub='1989 · +10 DB BASS · RAIN', year=1989),
    'handheld': dict(say='ON A HANDHELD', sub='1990 · 4-BIT · 400 HZ - 4 KHZ', year=1990),
    'discman':  dict(say='ON A DISCMAN', sub='1995 · CD · SKIP PROTECTION OFF', year=1995),
    'now':      dict(say='AND NOW', sub='2026 · THE MASTER, UNTOUCHED', year=2026),
}
READY = ['vinyl', 'boombox', 'walkman', 'car', 'jukebox', 'handheld']          # the sets that exist (rooms.SETS)
PLACES = {'vinyl': ['', 'store'], 'boombox': ['', 'court'], 'walkman': ['', 'park'], 'car': ['', 'sunset']}   # '' = the set's first place
# colour filters (studio/ps2look.Post): San Andreas' warm haze, Vice City's magenta night, a cold blue
GRADES = {'sa': dict(sat=1.1, contrast=1.05, haze=((255, 190, 120), 0.10)),
          'vc': dict(sat=1.22, contrast=1.06, haze=((235, 80, 200), 0.12), gain=(1.03, 0.96, 1.04)),
          'cold': dict(sat=0.95, contrast=1.07, haze=((90, 150, 255), 0.11), gain=(0.95, 1.0, 1.06))}


def font(size, name='Anton-Regular.ttf'):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def ptext(c, s, x, y, col, sc=1, align='l'):
    """Our 5x7 pixel font on the small (internal-size) picture."""
    s = s.upper(); w = (len(s) * 6 - 1) * sc
    x0 = int(x - w / 2) if align == 'c' else int(x - w) if align == 'r' else int(x)
    for j, ch in enumerate(s):
        g = G.get(ch, G.get(' ', '.' * 35))
        for k, v in enumerate(g):
            if v == '#':
                px, py = x0 + (j * 6 + k % 5) * sc, y + (k // 5) * sc
                if 0 <= py < c.shape[0] - sc and 0 <= px < c.shape[1] - sc: c[py:py + sc, px:px + sc] = col
    return w


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        self.mode = K.pick('mode', ['tour', 'decades'], r, weights=[3, 1])
        spb = 60.0 / song['tempo']
        self.bars = int(K.pick('bars', ['2', '1'], r, weights=[2, 1] if spb * 4 < 2.6 else [1, 2]))
        self.hud = K.pick('hud', ['eq', 'none'], r, weights=[4, 1])
        # 2026-12-16, Dylan: "let's make sure we vary them too". Every video draws its own: how many devices, the time
        # of day / weather, the colour filter, the title's wording, and (per device) which of its places it is in.
        self.count = int(K.pick('count', ['4', '5', '6'], r))
        self.light = K.pick('light', ['night', 'golden', 'snow'], r, weights=[3, 2, 1])
        self.grade = K.pick('grade', sorted(GRADES), r)
        self.wording = K.pick('title', ['every', 'year', 'speakers'], r)
        self.year = r.choice([1979, 1984, 1987, 1989, 1993, 1996])
        # the clip starts on a bar line and every device gets the same whole number of bars
        b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4)
        self.ts = audio.time_of_beat(song, b0)
        per = 4 * self.bars
        cuts = [b0]
        while audio.time_of_beat(song, cuts[-1] + per) <= t1 + 0.05 and len(cuts) <= self.count: cuts.append(cuts[-1] + per)
        if len(cuts) - 1 < 4: print('not rendered: %d devices fit %.1f-%.1f s' % (len(cuts) - 1, t0, t1)); sys.exit(3)
        self.te = audio.time_of_beat(song, cuts[-1]); self.n = n = int(round((self.te - self.ts) * FPS))
        self.t0, self.t1 = self.ts, self.te
        k = len(cuts) - 1
        pool = [d for d in READY]
        if self.mode == 'decades':
            K.drop('first')
            chosen = sorted(r.sample(pool, min(k - 1, len(pool))), key=lambda d: DEVICES[d]['year'])
            if 'now' in READY: chosen = chosen[:k - 1] + ['now']
            else: chosen = sorted(r.sample(pool, min(k, len(pool))), key=lambda d: DEVICES[d]['year'])
        else:
            first = K.pick('first', pool, r)                                       # the device on the cover: the learner compares
            rest = [d for d in pool if d != first]; r.shuffle(rest); chosen = [first] + rest
        while len(chosen) < k: chosen.append(chosen[len(chosen) % len(pool)])
        self.sections = []
        for j in range(k):
            a = int(round((audio.time_of_beat(song, cuts[j]) - self.ts) * FPS)); b = int(round((audio.time_of_beat(song, cuts[j + 1]) - self.ts) * FPS))
            self.sections.append(dict(dev=chosen[j], start=a, end=min(b, n) if j < k - 1 else n, shot=r.randrange(3), place=r.choice(PLACES.get(chosen[j], [''])),
                                      t0=audio.time_of_beat(song, cuts[j]), t1=audio.time_of_beat(song, cuts[j + 1])))
        self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_title = font(90); self.f_by = font(32); self.f_sub = font(40); self.f_dev = font(68); self.f_small = font(30, 'BarlowCondensed-Medium.ttf')
        self.f_credit = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 30) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else font(30)
        self.sound()
        self.post = ps2look.Post(bloom=0.75, thr=0.6, trails=0.35, bits=6, **GRADES[self.grade])
        self.curves = {s['dev']: fx.curve(s['dev'], self.sr, 48)[1] for s in self.sections}

    # ------------------------------------------------------------------ the sound
    def sound(self):
        """Every section processed as its device, joined with 30 ms crossfades; the per-frame features for the sets."""
        m = os.path.join(self.song_dir, 'master.ogg')
        info = sf.info(m); sr = self.sr = info.samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr) + int(0.02 * sr), dtype='float32', always_2d=True)
        if y.shape[1] == 1: y = np.repeat(y, 2, 1)
        out = np.zeros((int(round((self.te - self.ts) * sr)), 2), np.float32); xf = int(0.03 * sr)
        for j, s in enumerate(self.sections):
            a = int(round(s['start'] / FPS * sr)); b = int(round(s['end'] / FPS * sr)) if j < len(self.sections) - 1 else len(out)
            seg = fx.process(s['dev'], y[a:min(len(y), b + xf)], sr, self.seed * 7 + j)
            L = min(len(seg), len(out) - a)
            if j and xf:
                ramp = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
                seg[:xf] *= ramp; out[a:a + xf] *= (1 - ramp)
                out[a:a + L] += seg[:L]
            else: out[a:a + L] = seg[:L]
        fo = int(0.25 * sr); out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        self.audio = out
        self.bands, self.rms = fx.bands(out, sr, FPS, self.n)
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.beat = np.array([audio.beat_of_time(self.song, self.ts + i / FPS) - audio.beat_of_time(self.song, self.ts) for i in range(self.n)])

    # ------------------------------------------------------------------ Blender
    def start_blender(self, frames=None):
        self.tmp = tempfile.mkdtemp(prefix='listen-')
        plan = dict(w=RW, h=RH, fps=FPS, seed=self.seed, n=self.n, frames=frames,
                    light=self.light, sections=[dict(set=s['dev'], start=s['start'], end=s['end'], shot=s['shot'], place=s['place']) for s in self.sections],
                    feats=dict(kick=[round(float(x), 3) for x in self.kick], rms=[round(float(x), 3) for x in self.rms], beat=[round(float(x), 3) for x in self.beat],
                               bands=[[round(float(v), 3) for v in row] for row in self.bands]))
        json.dump(plan, open(os.path.join(self.tmp, 'plan.json'), 'w'))
        self.log = open(os.path.join(self.tmp, 'blender.log'), 'w')
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'listen', 'render.py'), os.path.join(self.tmp, 'plan.json'), self.tmp],
                                  stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)

    def next_picture(self):
        while True:
            line = self.p.stdout.readline()
            if not line:
                self.log.flush(); sys.exit('listen: Blender stopped:\n' + open(os.path.join(self.tmp, 'blender.log')).read()[-2000:])
            if line.startswith('@@done'):
                i = int(line.split()[1]); path = os.path.join(self.tmp, '%05d.png' % i)
                im = np.asarray(Image.open(path).convert('RGB')); os.remove(path)
                return i, im

    def finish_blender(self):
        if getattr(self, 'p', None):
            try: self.p.wait(timeout=30)
            except Exception: self.p.kill()
        shutil.rmtree(getattr(self, 'tmp', '') or '/nonexistent', ignore_errors=True)

    # ------------------------------------------------------------------ the picture
    def section_at(self, i):
        return next((s for s in self.sections if s['start'] <= i < s['end']), self.sections[-1])

    def hud_panel(self, c, i, s):
        """A game HUD: the device's EQ curve (its filters) and the live spectrum under it, in the bottom left."""
        x0, y0, w, h = (RW - 120) // 2, int(RH * 0.685), 120, 48
        box = c[y0:y0 + h, x0:x0 + w].astype(np.int16); c[y0:y0 + h, x0:x0 + w] = (box * 0.35 + np.array([8, 10, 30]) * 0.65).astype(np.uint8)
        c[y0, x0:x0 + w] = c[y0 + h - 1, x0:x0 + w] = (240, 220, 90); c[y0:y0 + h, x0] = c[y0:y0 + h, x0 + w - 1] = (240, 220, 90)
        ptext(c, 'EQ', x0 + 4, y0 + 4, (240, 220, 90))
        ptext(c, s['dev'][:9], x0 + w - 4, y0 + 4, (255, 255, 255), align='r')
        gx, gy, gw, gh = x0 + 4, y0 + 14, w - 8, h - 18
        for b in range(8):                                                         # the live spectrum
            lv = float(self.bands[i, b]); bh = int(lv * gh * 0.9)
            bx = gx + b * gw // 8
            col = np.array([60, 200, 255]) if b < 5 else np.array([255, 110, 200])
            c[gy + gh - bh:gy + gh, bx + 1:bx + gw // 8 - 1] = (col * 0.75).astype(np.uint8)
        db = np.clip(self.curves[s['dev']], -36, 14); prev = None
        for k, v in enumerate(db):                                                 # the device's response, 0 dB in the middle line
            x = gx + int(k * (gw - 1) / (len(db) - 1)); y = gy + int(gh * 0.3 - v / 36.0 * gh * 0.7)
            y = min(gy + gh - 1, max(gy, y))
            if prev is not None:
                for yy in range(min(prev[1], y), max(prev[1], y) + 1): c[yy, x] = (255, 255, 255)
            c[y, x] = (255, 255, 255); prev = (x, y)
        c[gy + int(gh * 0.3), gx:gx + gw:3] = (150, 150, 170)

    def small(self, i, raw):
        s = self.section_at(i)
        if i == s['start']: self.post.reset()
        c = self.post(raw).copy()
        if self.hud == 'eq': self.hud_panel(c, i, s)
        return c

    def words(self, big, i):
        im = Image.fromarray(big); d = ImageDraw.Draw(im); s = self.section_at(i)
        # the premise, all the way through: the song's name, then what this is
        y = SAFE_TOP + 30
        t = self.title.upper(); f = self.f_title
        while f.getlength(t) > W - 200 and f.size > 50: f = font(f.size - 6)
        self.shadowed(d, (W / 2, y + f.size * 0.5), t, f, (255, 226, 60), 7, (0, 0, 0)); y += f.size * 1.02
        self.shadowed(d, (W / 2, y + 17), 'BY CLOSE QUARTERS', self.f_by, (255, 255, 255), 4, (0, 0, 0)); y += 42
        tag = {'every': 'ON EVERY RETRO DEVICE', 'year': "BUT IT'S %d" % self.year, 'speakers': 'THROUGH EVERY SPEAKER YOU GREW UP WITH'}[self.wording]
        if self.mode == 'decades': tag = 'THROUGH THE DECADES'
        self.shadowed(d, (W / 2, y + 22), tag, self.f_sub, (120, 230, 255), 5, (0, 0, 0))
        # the device, popping in on its cut (GTA-style place name), lower third
        age = (i - s['start']) / FPS; info = DEVICES[s['dev']]
        pop = 1.0 + 0.25 * max(0.0, 1 - age / 0.18)
        f = font(int(self.f_dev.size * pop)); t = info['say']
        while f.getlength(t) > W - 200 and f.size > 40: f = font(f.size - 4)
        yd = 1230
        self.shadowed(d, (W / 2, yd), t, f, (255, 255, 255), 7, (0, 0, 0), drop=(150, 40, 200))
        self.shadowed(d, (W / 2, yd + 54), info['sub'], self.f_small, (255, 230, 120), 4, (0, 0, 0))
        n_dev = len(self.sections); j = self.sections.index(s)
        pips = '' if self.hud == 'eq' else ' '.join('■' if q <= j else '□' for q in range(n_dev))
        d.text((W / 2, yd + 125), pips, font=self.f_credit, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        if self.credit: d.text((W / 2, SAFE_BOTTOM - 20), self.credit, font=self.f_credit, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    @staticmethod
    def shadowed(d, xy, t, f, fill, stroke, sfill, drop=(0, 0, 0)):
        x, y = xy; o = max(4, f.size // 14)
        d.text((x + o, y + o), t, font=f, fill=drop, anchor='mm', stroke_width=stroke, stroke_fill=drop)
        d.text((x, y), t, font=f, fill=fill, anchor='mm', stroke_width=stroke, stroke_fill=sfill)

    def frame(self, i, raw=None):
        c = self.small(i, raw)
        return self.words(ps2look.to_screen(c, W, H), i)

    # ------------------------------------------------------------------ out
    def render(self, out):
        if '--frames' in sys.argv:
            fs = sorted(min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(','))
            self.start_blender(fs); got = {}
            for _ in fs:
                i, im = self.next_picture(); self.post.reset(); got[i] = self.frame(i, im)
            self.finish_blender()
            ims = [Image.fromarray(got[i]).resize((360, 640), Image.NEAREST) for i in fs]
            if '--full' in sys.argv:
                for i in fs: Image.fromarray(got[i]).save(out[:-4] + '_f%d.png' % i)
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], [(s['dev'], s['start'], s['end']) for s in self.sections]); return
        part = out[:-4] + '.part.mp4'; wav = out[:-4] + '.wav'
        sf.write(wav, self.audio, self.sr)
        self.start_blender(None)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '12M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '24M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for _ in range(self.n):
            i, im = self.next_picture(); p.stdin.write(self.frame(i, im).tobytes())
        p.stdin.close(); p.wait(); self.finish_blender()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), devices=[s['dev'] for s in self.sections], places=[s['place'] for s in self.sections]), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


_credit.attach(Video, 'listen')      # the `credit` knob: the song named small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (23.0, 47.0)
    Video(song_dir, seed, t0, t1).render(out)
