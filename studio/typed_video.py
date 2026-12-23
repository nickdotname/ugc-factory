#!/usr/bin/env python3
"""The text pages' two formats with one thing to wait for (2026-12-22): text that is being typed, on the song's beat.

    python studio/unsent_her_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")
    python studio/edit_him_video.py   SONG_DIR SEED OUT.mp4                          (and _him / _date / _college)

unsent   a chat. They wrote something; an answer is already half typed on frame 0. It is deleted. Another one is typed
         and deleted. What will actually be sent? It goes out on a bar line, and they write back.
edit     a note. Its lines are honest at the start and get corrected one at a time, a beat apart; the title goes last
         and turns the note round ("what i want in a guy" -> "tyler").

Why: a line on a still card does 85-216 views on these pages whatever it says; what breaks out on the network has ONE
thing to wait for. Here the wait is the joke. Keys land on the song's 16ths (or 32nds in a slow song), a delete starts on
a beat, the send and the title land on bar lines. No song name on the screen. The phone is ours: no app's bubbles, colours,
icons or fonts are copied, and the names are made up.

Bank: studio/notes/typed.json. Knobs: script (which one: the subject), look (one of the page's gradients), mode (unsent:
light or dark). plan.caption is what opens the post's caption: their message, or the note's first title."""
import json, math, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import text_video as T

PAGE, FORM = 'her', 'unsent'            # set by the wrappers (unsent_her_video.py, ...)
W, H, FPS = 1080, 1920, 30
CPS = 17.0                              # letters a second while typing: quick thumbs, still readable as it comes
LOOKS = {'her': ['rainbow', 'citrus', 'blush', 'sorbet'], 'him': ['meadow', 'lagoon', 'reef', 'cobalt'],
         'date': ['sunset', 'flamingo', 'ember', 'mauve'], 'college': ['mint', 'sky', 'tangerine', 'lilac']}   # each page's own (text_*_video.py)
MINE = {'her': (226, 62, 104), 'him': (24, 116, 196), 'date': (204, 48, 66), 'college': (96, 84, 206)}       # the page's own bubble
EDIT = re.compile(r'\[([^>\]]*)>([^\]]*)\]')
KEYS = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']


def bank(form, page):
    with open(os.path.join(HERE, 'notes', 'typed.json'), encoding='utf-8') as f: rows = json.load(f)[form][page]
    return {'%s%d' % (page, k + 1): r for k, r in enumerate(rows)}


def halves(row):
    """(words before, what is taken out, what goes in, words after) of an edited row."""
    m = EDIT.search(row); return row[:m.start()], m.group(1), m.group(2), row[m.end():]


def fig(size, weight=500):
    f = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Figtree.ttf'), size); f.set_variation_by_axes([weight]); return f


def wrap(text, f, width):
    rows, cur = [], ''
    for w in text.split(' '):
        t = (cur + ' ' + w) if cur else w
        if cur and f.getlength(t) > width: rows.append(cur); cur = w
        else: cur = t
    return rows + [cur]


class Clock:
    """The song's grid from the video's first frame: beats, bars, and the tick the keys fall on."""
    def __init__(self, song, t0):
        self.song = song; self.b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; self.t0 = self.at(self.b0)
        self.spb = 60 / song['tempo']; self.tick = min((self.spb / k for k in (2, 3, 4, 6, 8)), key=lambda s: abs(s - .115))
    def at(self, b): return float(audio.time_of_beat(self.song, b))
    def next(self, t, step=1):
        """The first beat (or bar line, step 4) at or after t seconds of the video."""
        k = 0
        while self.at(self.b0 + k) - self.t0 < t - 1e-3: k += step
        return self.at(self.b0 + k) - self.t0


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed)
        with open(os.path.join(song_dir, 'song.json')) as f: self.clock = c = Clock(json.load(f), t0)
        rows = bank(FORM, PAGE); self.id = K.pick('script', list(rows), r); self.s = rows[self.id]
        self.look = K.pick('look', LOOKS[PAGE], random.Random(seed * 31 + 7))
        if FORM == 'unsent': self.mode = K.pick('mode', ['light', 'dark'], random.Random(seed * 37 + 3), weights=[1, 1])
        self.t0 = c.t0; self.ev = []                                                  # (when it starts, what, ...)
        (self.plan_unsent if FORM == 'unsent' else self.plan_edit)()
        self.n = int(round(self.end * FPS)); self.t1 = self.t0 + self.n / FPS; self.cache = {}
        self.caption = self.s['them'] if FORM == 'unsent' else self.s['title']

    # ------------------------------------------------------------ when
    def typing(self, t, text, start=0):
        """Keys from t: [(time, letters on screen)], a few letters a tick; returns when the last one is down."""
        per = max(1, int(round(CPS * self.clock.tick))); k = start; ks = []
        while k < len(text): k = min(len(text), k + per); ks.append((t, k)); t += self.clock.tick
        return ks, ks[-1][0] if ks else t

    def wipe(self, t, n, down=0):
        """The delete key held from t: gone within a beat."""
        long = min(self.clock.spb, .55); m = max(1, int(long * FPS)); return [(t + q / FPS, int(round(n - (n - down) * (q + 1) / m))) for q in range(m)], t + long

    def plan_unsent(self):
        c, s = self.clock, self.s; self.keys = []; t = 0.0
        for j, d in enumerate(s['drafts']):
            half = int(len(d) * .45) if j == 0 else 0
            if j == 0: self.keys.append((-1.0, d, half))
            ks, done = self.typing(t + (c.tick if j == 0 else 0), d, half); self.keys += [(a, d, k) for a, k in ks]
            gone = c.next(done + .75); ks, t = self.wipe(gone, len(d)); self.keys += [(a, d, k) for a, k in ks]; t = c.next(t + .12)
        ks, done = self.typing(t, s['sent']); self.keys += [(a, s['sent'], k) for a, k in ks]
        self.send = c.next(done + .45); bar = c.next(done + .45, 4)
        if bar - done < 1.7: self.send = bar
        self.keys.append((self.send, '', 0)); self.dots = c.next(self.send + .7) if s['reply'] else None
        self.back = c.next(self.dots + .9) if s['reply'] else self.send
        self.end = c.next(self.back + 1.9, 4) if c.next(self.back + 1.9, 4) - self.back < 3.4 else c.next(self.back + 1.9)

    def plan_edit(self):
        c, s = self.clock, self.s; self.moves = []; t = c.next(1.9)
        for j, row in enumerate(s['rows'] + ['[%s>%s]' % (s['title'], s['turn'])]):
            last = j == len(s['rows']); a, old, new, z = halves(row)
            if last: t = c.next(t + .2, 4) if c.next(t + .2, 4) - t < 2.2 else c.next(t + .2)
            pick = t; cut = c.next(pick + (.55 if last else .3)); ks, done = self.typing(cut, new)
            self.moves.append(dict(pick=pick, cut=cut, keys=ks, done=done, title=last)); t = c.next(done + (.5 if new else .45))
        done = self.moves[-1]['done']; self.end = c.next(done + 2.2, 4) if c.next(done + 2.2, 4) - done < 3.8 else c.next(done + 2.2)

    # ------------------------------------------------------------ the phone
    def tones(self):
        if self.mode == 'dark': return dict(bg=(16, 16, 20), line=(44, 44, 52), them=(48, 48, 57), ink=(244, 244, 247), dim=(140, 140, 152), box=(30, 30, 36), keys=(25, 25, 30), key=(62, 62, 72), press=(120, 120, 134))
        return dict(bg=(250, 249, 247), line=(228, 226, 222), them=(230, 228, 224), ink=(22, 21, 26), dim=(138, 135, 140), box=(255, 255, 255), keys=(214, 212, 209), key=(253, 253, 252), press=(172, 168, 172))

    @staticmethod
    def tall(text, z): return len(wrap(text, fig(z, 500), 720)) * int(z * 1.18) + 52

    def size(self):
        """The largest type at which the whole chat stands above the writing box."""
        if not hasattr(self, '_size'):
            say = [self.s[k] for k in ('them', 'sent', 'reply') if self.s[k]]
            self._size = next((z for z in range(76, 49, -2) if 474 + sum(self.tall(t, z) + 30 for t in say) <= 1124), 50)
        return self._size

    def bubble(self, d, text, y, mine, c, shift=0):
        z = self.size(); f = fig(z, 500); rows = wrap(text, f, 720); w = max(f.getlength(r) for r in rows) + 84; h = self.tall(text, z)
        x = 990 - w if mine else 70; fill = MINE[PAGE] if mine else c['them']; y0 = y + shift
        d.rounded_rectangle((x, y0, x + w, y0 + h), 40, fill=fill)
        cx = x + w - 40 if mine else x                                                # the corner by the edge is square
        d.rectangle((cx, y0 + h - 40, cx + 40, y0 + h), fill=fill)
        for k, r in enumerate(rows): d.text((x + 42, y0 + 26 + int(z * 1.18) * k + int(z * .91)), r, font=f, fill=(255, 255, 255) if mine else c['ink'], anchor='ls')
        return y + h

    def chat(self, state):
        text, k, sent, dots, back, blink, press = state; c = self.tones(); im = Image.new('RGB', (W, H), c['bg']); d = ImageDraw.Draw(im); s = self.s
        # the top: a round initial in the page's own colours, the name we gave them
        ini = Image.fromarray(np.clip(self.wash(150, 150), 0, 255).astype(np.uint8)); m = Image.new('L', (600, 600), 0); ImageDraw.Draw(m).ellipse((0, 0, 599, 599), fill=255)
        im.paste(ini, (70, 236), m.resize((150, 150), Image.LANCZOS)); d.text((145, 314), re.sub(r'[^a-z]', '', s['who'].lower())[:1], font=fig(84, 800), fill=(255, 255, 255), anchor='mm')
        d.text((252, 311), s['who'], font=fig(68, 800), fill=c['ink'], anchor='lm'); d.line((0, 424, W, 424), fill=c['line'], width=3)
        y = self.bubble(d, s['them'], 474, False, c) + 30
        if sent is not None:
            y = self.bubble(d, s['sent'], y, True, c, shift=int(150 * (1 - sent) ** 2)) + 30
        if back: self.bubble(d, s['reply'], y, False, c)
        elif dots is not None:
            d.rounded_rectangle((70, y, 250, y + 100), 40, fill=c['them'])
            for q in range(3): u = 6 * (q == dots); d.ellipse((108 + 40 * q, y + 40 - u, 130 + 40 * q, y + 62 - u), fill=c['ink'] if q == dots else c['dim'])
        # the box you write in, and the keys
        f = fig(62, 500); full = wrap(text, f, 700) if text else ['']; left = k; rows = []
        for r in full: rows.append(r[:max(0, left)]); left -= len(r) + 1
        lines = max(1, len([1 for j, r in enumerate(rows) if j == 0 or r])); h = 62 + 76 * lines; y1 = 1262; y0 = y1 - h
        d.rounded_rectangle((60, y0, 890, y1), 48, fill=c['box'], outline=c['line'], width=4)
        for j in range(lines): d.text((104, y0 + 31 + 76 * j + 57), rows[j], font=f, fill=c['ink'], anchor='ls')
        if blink:
            x = 104 + f.getlength(rows[lines - 1]) + 5; yy = y0 + 31 + 76 * (lines - 1); d.rectangle((x, yy + 4, x + 6, yy + 70), fill=MINE[PAGE])
        on = k > 0; d.ellipse((914, y1 - 128, 1032, y1 - 10), fill=MINE[PAGE] if on else c['line']); q = (973, y1 - 69)
        d.polygon([(q[0] - 22, q[1] - 30), (q[0] + 34, q[1]), (q[0] - 22, q[1] + 30), (q[0] - 10, q[1])], fill=(255, 255, 255) if on else c['dim'])
        d.rectangle((0, 1300, W, H), fill=c['keys']); kf = fig(54, 500)
        for j, row in enumerate(KEYS):
            x0 = (W - len(row) * 104) / 2; yy = 1330 + 138 * j
            for a, ch in enumerate(row):
                d.rounded_rectangle((x0 + 104 * a + 6, yy, x0 + 104 * a + 98, yy + 116), 16, fill=c['press'] if ch == press else c['key']); d.text((x0 + 104 * a + 52, yy + 58), ch, font=kf, fill=c['ink'], anchor='mm')
        d.rounded_rectangle((976, 1330 + 276, 1070, 1330 + 392), 16, fill=c['press'] if press == '<' else c['key']); d.line((1006, 1664, 1042, 1664), fill=c['ink'], width=6); d.line((1022, 1648, 1006, 1664, 1022, 1680), fill=c['ink'], width=6, joint='curve')
        d.rounded_rectangle((250, 1744, 830, 1860), 16, fill=c['press'] if press == ' ' else c['key'])
        return np.asarray(im)

    def chat_state(self, i):
        t = i / FPS; text, k, was = '', 0, 0; press = None
        for a, d, q in self.keys:
            if a > t: break
            was = k if d == text else 0; text, k, at = d, q, a
        if t - at < .09 and k: press = text[k - 1] if k > was else '<'
        if k == 0: text = '' if t >= self.send else text
        sent = None if t < self.send else min(1.0, (t - self.send) * FPS / 6); back = bool(self.s['reply']) and t >= self.back
        dots = None if self.dots is None or t < self.dots or back else int((t - self.dots) / .16) % 4
        idle = t - at > .3; return text, k, sent, dots, back, (not idle or int(t / max(.3, self.clock.spb)) % 2 == 0), press

    # ------------------------------------------------------------ the note
    def wash(self, w, h):
        g = getattr(self, '_wash', None)
        if g is None:
            v = object.__new__(T.Video); v.look = self.look; g = self._wash = v.gradient()
        return g if (w, h) == (W, H) else cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA)

    def cells(self):
        """Where every row stands: room for its longer version, so nothing moves when a line is corrected."""
        if hasattr(self, '_cells'): return self._cells
        s = self.s; both = lambda row: (lambda a, o, n, z: (a + o + z, a + n + z))(*halves(row))
        for size in range(82, 43, -2):
            f, ft = fig(size, 500), fig(int(size * 1.32), 800); y = 330; out = []
            hgt = max(len(wrap(t, ft, 800)) for t in (s['title'], s['turn'])) * int(size * 1.32 * 1.14); out.append((y, ft, int(size * 1.32 * 1.14))); y += hgt + int(size * .75)
            for row in s['rows']: m = max(len(wrap(t, f, 750)) for t in both(row)); out.append((y, f, int(size * 1.2))); y += m * int(size * 1.2) + int(size * .62)
            if y <= 1450: break
        self.foot = y; self._cells = out; return out

    def note(self, state):
        c = self.cells(); im = Image.fromarray(np.clip(self.wash(W, H), 0, 255).astype(np.uint8)); s = self.s
        d = ImageDraw.Draw(im, 'RGBA'); y1 = max(1330, self.foot + 34); d.rounded_rectangle((66, 262, 1022, y1 + 10), 46, fill=(20, 10, 20, 46)); d.rounded_rectangle((60, 246, 1020, y1), 46, fill=(255, 254, 250, 255))
        ink = (24, 22, 28, 255); tint = MINE[PAGE] + (74,)
        for j, (how, k, blink) in enumerate(state):
            title = j == len(state) - 1; y, f, pitch = c[0] if title else c[j + 1]; a, old, new, z = ('', s['title'], s['turn'], '') if title else halves(s['rows'][j])
            mid = old if how in ('old', 'pick') else new[:k]; whole = a + mid + z; x0 = 116 if title else 168; rows = wrap(whole, f, 800 if title else 750); at = 0
            if not title: d.ellipse((116, y + pitch * .5 - 9, 134, y + pitch * .5 + 9), fill=MINE[PAGE] + (255,))
            for r, row in enumerate(rows):
                yy = y + pitch * r; lo, hi = max(len(a) - at, 0), min(len(a) + len(mid) - at, len(row))
                if how == 'pick' and hi > lo: d.rectangle((x0 + f.getlength(row[:lo]) - 5, yy + 2, x0 + f.getlength(row[:hi]) + 5, yy + pitch - 2), fill=tint)
                d.text((x0, yy + pitch * .77), row, font=f, fill=ink, anchor='ls')
                if blink and lo <= hi and (at + len(row) >= len(a) + len(mid) or r == len(rows) - 1) and at <= len(a) + len(mid):
                    x = x0 + f.getlength(row[:hi]) + 4; d.rectangle((x, yy + 4, x + 6, yy + pitch - 4), fill=MINE[PAGE] + (255,)); blink = False
                at += len(row) + 1
        return np.asarray(im)

    def note_state(self, i):
        t = i / FPS; out = []; now = max([j for j, m in enumerate(self.moves) if t >= m['pick']] or [-1])
        for j, m in enumerate(self.moves):
            if t < m['pick']: out.append(('old', 0, False)); continue
            if t < m['cut']: out.append(('pick', 0, False)); continue
            k = max([q for a, q in m['keys'] if a <= t] or [0]); idle = t > m['done'] + .3
            out.append(('new', k, j == now and (not idle or int((t - m['done']) / max(.3, self.clock.spb)) % 2 == 1)))
        return tuple(out)

    # ------------------------------------------------------------ the video
    def frame(self, i):
        key = self.chat_state(i) if FORM == 'unsent' else self.note_state(i)
        if key != self.cache.get('key'): self.cache = dict(key=key, im=self.chat(key) if FORM == 'unsent' else self.note(key))
        return self.cache['im']

    def record(self):
        hit = self.send if FORM == 'unsent' else self.moves[-1]['cut']
        return dict(K.record(), plan=dict(caption=self.caption, page=PAGE, t0=self.t0, t1=self.t1, hit=round(hit, 3)))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS), (360 * j, 0))
            sheet.save(out); print('sheet', out, self.record()['knobs'], self.record()['plan'], self.n, 'frames'); return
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
        print('done', out, K.record()['knobs'], '%.1f s' % (self.n / FPS))


def run(form, page):
    global FORM, PAGE
    FORM, PAGE = form, page; w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (20.0, 34.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
