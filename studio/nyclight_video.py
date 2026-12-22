#!/usr/bin/env python3
"""nyc.daily.aesthetic, style `nyclight`: tonight's sunset in New York, over the city going from day to night.

    python studio/nyclight_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]     (CQ_WINDOW="t0,t1"; CQ_DATE=2026-12-22)

2026-12-21, for a page that has to be New York, modern and different every day. The time on the card is the subject: it
is different every day by itself, it is true (studio/sunclock.py computes it for the date printed above it), and the
season is something the whole city complains about together. Four shots of today's New York (footage theme nyc_now,
Pexels licence, places only; Nick's own when labelled), cut on the song's downbeats, in the order the light goes: the
sunset (frame 0), dusk, night, the next day. The time stays; the small line under it changes on each cut: when it is, two computed facts (the
change since last week, the days until the next whole-hour sunset, or the length of the day), then a closing line.

Only clips known to be New York are used: a place in studio/nyc/places.json, or a New York name in the title. A clip's
seconds are shown once on the account (studio/used.py, `segments`); with nothing unseen left for a slot it exits 3.
Knobs: order (which fact comes first), closer (the last line; one bank for days getting longer, one for shorter),
face (round / serif). The date is tomorrow in New York (a night's videos post the next day) unless CQ_DATE says so.
"""
import datetime as dt, json, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import footage, sunclock
import used as _used

W, H, FPS, SKIP = 1080, 1920, 30, 3
MIN_SHOT = 2.1                                   # seconds: a shot is never shorter
ORDER = ('sunset', 'dusk', 'night', 'day')         # the sunset is frame 0; the last shot is the next morning, which runs back into it
NEAR = {'day': ('day', 'snow'), 'sunset': ('sunset',), 'dusk': ('dusk', 'night', 'sunset'), 'night': ('night', 'dusk')}   # what may stand in a slot, best first
MOOD = [('sunset', r'sunset|golden hour|sundown'), ('dusk', r'dusk|twilight|blue hour|evening'), ('night', r'night|after dark'),
        ('day', r'day|sunny|autumn|snow|winter|morning|overcast|sunrise|dawn')]
CLOSERS = {
    'longer': ["we're so back", 'hang in there', 'the worst of it is behind us', 'keep the lamp on a little longer', "it's coming back, i promise",
               'someday we will eat dinner outside', 'every night from here gets shorter', 'one walk home at a time',
               'somewhere under all this is june'],
    'shorter': ['go outside while it lasts', 'take the long way home', 'cancel something and go look', 'the good jacket is almost back',
                'we had a good run', 'sit on the stoop a little longer', 'soup season is a state of mind', 'one more rooftop', 'nobody be sad about it'],
}
FACES = {'round': ('Figtree.ttf', 800, 700), 'serif': ('Fraunces.ttf', 700, 600)}


def nyc(e, places):
    p = places.get(e['asset'])
    if p is not None: return not p.get('skip')
    return bool(footage.NYC_WORDS.search(e.get('title', ''))) and footage.fits(e)


def mood(e, places):
    """day / sunset / dusk / night / snow of a clip: what places.json says, else its title, else None (left out)."""
    m = (places.get(e['asset']) or {}).get('mood')
    if m: return m
    return next((n for n, pat in MOOD if re.search(pat, e.get('title', ''), re.I)), None)


def cuts(downs, first, total):
    """Four shots on downbeats, none under MIN_SHOT: [(start, end)] in seconds, from the downbeats of the stretch."""
    out = [0.0]
    for d in downs:
        if d - out[-1] >= MIN_SHOT and len(out) < 5: out.append(d)
    return list(zip(out, out[1:])) if len(out) == 5 and out[-1] <= total else None


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = self.r = random.Random(seed)
        self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        day = os.environ.get('CQ_DATE'); self.day = dt.date.fromisoformat(day) if day else dt.datetime.now(sunclock.NY).date() + dt.timedelta(days=1)
        b0 = int(np.ceil(audio.beat_of_time(self.song, t0) / 4 - 1e-6)) * 4
        self.t0 = float(audio.time_of_beat(self.song, b0))
        downs = [float(audio.time_of_beat(self.song, b0 + 4 * k)) - self.t0 for k in range(1, 24)]
        self.shots = cuts(downs, 0, 18.0)
        if not self.shots: sys.exit('no four shots on this song\'s bars')
        self.t1 = self.t0 + self.shots[-1][1]; self.n = int(round(self.shots[-1][1] * FPS))
        fs = sunclock.facts(self.day); byid = dict(fs); ids = list(byid)
        lead = K.pick('order', ids, r, weights=[{'back': 3, 'week': 3, 'light': 1}[i] for i in ids]); rest = [i for i in ids if i != lead]
        second = max(rest, key=lambda i: {'back': 2, 'week': 1, 'light': 0}[i])
        side = 'longer' if sunclock.longer(self.day) else 'shorter'; K.MENU['closer'] = CLOSERS[side]
        close = K.pick('closer', CLOSERS[side], r)
        self.lines = ['sunset in new york', byid[lead], byid[second], close]
        self.big = sunclock.clock(sunclock.minutes(sunclock.sunset(self.day)))
        self.date = self.day.strftime('%B ').lower() + str(self.day.day)
        self.face = K.pick('face', sorted(f for f in FACES if os.path.exists(os.path.join(REPO, 'fonts', FACES[f][0]))), r)
        self.pickclips(); self.cards = {}

    def pickclips(self):
        with open(os.path.join(HERE, 'nyc', 'places.json'), encoding='utf-8') as fh: places = json.load(fh)['clips']
        U = _used.load(); lib = [e for e in footage.pull(('nyc_now',)) if nyc(e, places)]
        lib += [e for e in footage.pull(('nyc',), assets=[c['asset'] for c in footage.index().get('clips', []) if c.get('theme') == 'nyc' and c.get('source') == 'own'] or ['-']) if e['asset'] in places and nyc(e, places)]
        self.clips = []; taken = set()
        for slot, (a, b) in zip(ORDER, self.shots):
            need = b - a + 0.1; got = None
            for m in NEAR[slot]:
                c = [e for e in lib if mood(e, places) == m and e['key'] not in taken]; self.r.shuffle(c)
                c.sort(key=lambda e: -int((places.get(e['asset']) or {}).get('hero', 1)))                       # frames worth stopping for first
                top = c[:6]; self.r.shuffle(top)
                for e in top + c[6:]:
                    st = float(e.get('start') or 0); cap = cv2.VideoCapture(os.path.join(footage.CACHE, e['asset']))
                    fps = cap.get(cv2.CAP_PROP_FPS) or 30; dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps; cap.release()
                    w = _used.free(U, e['key'], st, st + dur - 0.05, need)
                    if w: got = (e, w[0] - st, fps, need); break
                if got: break
            if not got: print('skip: no unseen New York clip left for the %s shot: fetch more (footage theme nyc_now)' % slot, flush=True); sys.exit(SKIP)
            self.clips.append(got); taken.add(got[0]['key'])
        self.cap = None

    def still(self, k, u):
        """The k-th shot at u seconds, filled to the frame with a slow push in."""
        e, off, fps, need = self.clips[k]
        if self.cap is None or self.cap[0] != k:
            c = cv2.VideoCapture(os.path.join(footage.CACHE, e['asset'])); c.set(cv2.CAP_PROP_POS_FRAMES, int(off * fps)); self.cap = [k, c, -1, None]
        want = int(u * fps)
        while self.cap[2] < want:
            ok, f = self.cap[1].read()
            if not ok: break
            self.cap[2] += 1; self.cap[3] = f
        f = self.cap[3]; h, w = f.shape[:2]; z = max(W / w, H / h) * (1.02 + 0.05 * u / need)
        M = np.float32([[z, 0, W / 2 - z * w / 2], [0, z, H / 2 - z * h / 2]])
        g = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)[..., ::-1] / 255
        g = np.clip(0.5 + (g - 0.5) * 1.08, 0, 1)
        return g

    def ttf(self, size, big=False):
        name, wb, ws = FACES[self.face]; f = ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)
        if self.face == 'serif': f.set_variation_by_axes([{b'Weight': wb if big else ws}.get(a['name'], a['default']) for a in f.get_variation_axes()])
        elif wb: f.set_variation_by_axes([wb if big else ws])
        return f

    def card(self, k):
        """The words over shot k: (rgb 0-1, alpha, shade) layers, drawn once."""
        if k in self.cards: return self.cards[k]
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); x = W / 2
        fb = self.ttf(330 if self.face == 'round' else 340, True); fs = self.ttf(58 if self.face == 'round' else 60)
        d.text((x, 560), self.date, font=fs, fill=255, anchor='ms')
        d.text((x, 850), self.big, font=fb, fill=255, anchor='ms')
        size = 58 if self.face == 'round' else 60; f = fs
        while f.getlength(self.lines[k]) > 850: size -= 2; f = self.ttf(size)
        d.text((x, 960), self.lines[k], font=f, fill=255, anchor='ms')
        fc = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Figtree.ttf'), 28); fc.set_variation_by_axes([600])
        d.text((x, 1470), '%s \u2014 Close Quarters' % self.song.get('title', self.slug), font=fc, fill=210, anchor='ms')
        a = np.asarray(im, np.float32) / 255
        sh = np.asarray(im.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255
        self.cards[k] = (a[..., None], (0.55 * np.clip(sh * 1.7, 0, 1))[..., None]); return self.cards[k]

    def frame(self, i):
        t = i / FPS; k = max(j for j, (a, _b) in enumerate(self.shots) if a <= t + 1e-6)
        g = self.still(k, t - self.shots[k][0]); a, sh = self.card(k)
        g = g * (1 - sh); g = g * (1 - a) + 0.985 * a
        return np.clip(g * 255, 0, 255).astype(np.uint8)

    def record(self):
        seg = [[e['key'], round(float(e.get('start') or 0) + off, 2), round(float(e.get('start') or 0) + off + need, 2)] for e, off, _f, need in self.clips]
        return dict(K.record(), footage=sorted({s[0] for s in seg}), segments=seg, plan=dict(t0=self.t0, t1=self.t1, date=self.day.isoformat(), sunset=self.big, lines=self.lines))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)), (360 * j, 0))
            sheet.save(out); print('sheet', out, self.record()['knobs'], self.lines, self.shots); return
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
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
    w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
