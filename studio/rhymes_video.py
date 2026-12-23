#!/usr/bin/env python3
"""rhymes: a verse of ours on one page, every rhyme lit in the colour of its sound (close__quarters, dylancantor23; 2026-12-22).

    python studio/rhymes_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1": the verse nearest to it)
    python studio/rhymes_video.py SONG_DIR SEED SHEET.png --frames 0,60,120

The whole verse is on the page from frame 0, set as a solid block of type. As each word is sung it goes from grey to
ink; when a rhyme lands, that syllable is struck in its sound's colour and a line runs to it from the last one. The one
thing to wait for is the page itself: at the end the plain words fade and what is left is the shape of the rhyme scheme.

What is true: the rhymes are marked by hand in VERSES (n{...} = sound n), on words that are timed to the singing; a
verse is only used if every line of it passes studio/sync_check.py's gate (`ready`), and the numbers on screen are counts
of those marks. The words are the song's own. The sound is the master, untouched.
Knobs: verse (the freshness subject), look (paper | night | board), ask (the opening line), thread (arcs | straight).
"""
import json, math, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import knobs as K
import sync_check

W, H, FPS = 1080, 1920, 30
ANTON = os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'); FIG = os.path.join(REPO, 'fonts', 'Figtree.ttf')
X0, X1, Y0, Y1 = 70, 1010, 400, 1390           # the block of type
# (song, first word's time) and the words as sung, n{...} round each rhyming sound. Two marks side by side are one rhyme of two words ("soar free").
VERSES = {
    'birdie': ('hair-of-the-dog', 39.8, """Hair of the dog 2{bright} and 1{early,} getting the worm take 2{flight} and 3{soar} 3{free}
        Ahead of the nest like a 1{birdie,} are y'all bitches ready for 201{30?} I promise I ain't showin' no 1{mercy,}
        spread like a dandelion, 2{might} 3{roar} 3{see?} Revealin' wisdom but my 3{course} 3{free,} take your girl, she ride like a 3{horsie}"""),
    'thunder': ('prologue', 140.4, """I feel like I'm str1{uggling} Spend the day together End the night no c1{uddling} Go take a bowl and leave just to rub in it
        I just be t2{earing,} cr3{y}ing, f1{umbling,} Hands to the mic I just be f2{earing} and l3{y}ing and m1{umbling}
        Feel like I'm up in the sk3{y} and it's th1{undering} Took an extra piece of the p3{ie} and my stomach was gr1{umbling}"""),
    'doit': ('prologue', 188.9, """I always go 1{through} 1{with} 1{it} Go 1{through} 1{with} 1{it} Your music is trash, buddy, why you purs1{uing} 1{it?}
        Feel like I'm half past gone, I'm l1{osing} 1{it} Up in the sky, daily like I'm a st1{ewardess} Holding a mighty quarter, I'm a 1{do-a-flip}
        Heads or tails either way we c1{ool} 1{with} 1{it} You don't know my methods, look at me f1{oolin'} 1{it}
        Feel like I'm George the way I've been b1{oolin} 1{shit} While you makin' up crap, who you f1{oolin'} 1{bitch?}"""),
    'blame': ('suspended', 14.3, """dealt with the shit by myself and made am1{ends.} Now you coming back trying to rem2{ain} fr1{iends.}
        Story repeats itself, it's always the s2{ame} 1{end.} Trippin' lookin' at the wall and the st2{ained} b1{ends.}
        F2{ame} t1{ends} to watch your br2{ain} and gives you an ins2{ane} l1{ens.} Thats just what they cl2{aim.}
        Text sent, can you remind me your n2{ame?} I'm sorry, I'll take the bl2{ame.} I'm sorry, but it's just all the s2{ame.}"""),
    'shoulder': ('notta-problem', 119.9, """Steal your heart and put it on my sh1{oulder,} now I'm 1{older,} I'm b1{older,} you really can't be c1{older.}
        Aw shit, I'm just a tw2{it,} I'm in so deep I could never adm2{it} 2{it,} gotta om2{it} 2{it} from my fucking m3{ind,}
        girl, do you fucking m3{ind?} I'm trying, w4{iring,} shit, downright consp4{iring,} is your bedroom h4{iring?}"""),
    'healing': ('myth-of-sisyphus', 164.83, """I can't l1{ie,} But whenever you n2{eeded} att3{ention} and n2{eeded} a friend with aff3{ection,}
        I came with a light in my 1{eye,} Yeah, I brought you the bright in the sk1{y,} For Emma, I started to cr1{y,}
        I thought I was h4{ealing} and d4{ealing} my f4{eelings,} but r4{eeling} in traces of gu1{ise,} Of guilt and dem1{ise,}"""),
    'treason': ('fixation', 96.7, """They only visit me when I'm sl1{eeping,} talking to me on my shoulder like damn its a d1{emon}
        Fillin' the void like a h1{eathen} don't even know whats the r1{eason} Stuck in my own head like it's tr1{eason,}
        still thinkin' bout stress while I'm br1{eathing} Can't go outside it be fr1{eezing,} the voices get loud in my mind, they be f1{eeding,} they be f1{eeding}"""),
}
LOOKS = {'paper': dict(bg=(244, 238, 222), dim=(196, 189, 172), ink=(26, 24, 30), on=(26, 24, 30), cols=[(255, 226, 40), (255, 128, 178), (96, 214, 255), (140, 230, 110)]),
         'night': dict(bg=(13, 12, 18), dim=(66, 64, 78), ink=(238, 236, 244), on=(13, 12, 18), cols=[(255, 96, 56), (92, 208, 255), (255, 214, 64), (196, 132, 255)]),
         'board': dict(bg=(22, 62, 54), dim=(74, 110, 100), ink=(236, 240, 228), on=(16, 40, 36), cols=[(255, 224, 120), (255, 158, 148), (150, 214, 255), (206, 238, 140)])}
ASKS = {'colour': 'ONE COLOR = ONE RHYME', 'shape': 'THE SHAPE OF A VERSE', 'verse': 'THE RHYMES IN THIS VERSE'}


def ease(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
bare = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())


def parse(text):
    """[(word, [(piece, sound 0..4)])]: sound 0 is plain."""
    out = []
    for tok in text.split():
        pieces, i = [], 0
        for m in re.finditer(r'(\d)\{([^}]*)\}', tok):
            if m.start() > i: pieces.append((tok[i:m.start()], 0))
            pieces.append((m.group(2), int(m.group(1)))); i = m.end()
        if i < len(tok): pieces.append((tok[i:], 0))
        out.append((''.join(p for p, _s in pieces), pieces))
    return out


def ready(name, songs=os.path.join(HERE, 'songs')):
    """The verse's words with their times, or None when they are not the song's words or a line of it is not proven in sync."""
    slug, t0, text = VERSES[name]; d = os.path.join(songs, slug); words = parse(text)
    timed = [(w, float(t)) for _e, ws in sync_check.load_lines(d) for w, t in ws if float(t) >= t0 - 0.02][:len(words)]
    if [bare(w) for w, _t in timed] != [bare(w) for w, _p in words]: return None
    ts = [t for _w, t in timed]
    if any(b - a < 0.005 for a, b in zip(ts, ts[1:])): return None                # an untrusted line comes with every word at one time
    return [(w, p, t) for (w, p), t in zip(words, ts)]


def verses_of(slug): return [n for n in sorted(VERSES) if VERSES[n][0] == slug and ready(n)]


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.song = json.load(open(os.path.join(song_dir, 'song.json'))); r = random.Random(seed)
        names = verses_of(self.slug)
        if not names: print('not rendered: no marked verse of %s is ready' % self.slug); sys.exit(3)
        self.name = K.pick('verse', names, r); self.look = LOOKS[K.pick('look', sorted(LOOKS), r)]; self.ask = ASKS[K.pick('ask', sorted(ASKS), r)]; self.arcs = K.pick('thread', ['arcs', 'straight'], r, weights=[2, 1])
        self.words = ready(self.name); bt = [float(x) for x in self.song['beat_times']]; first, last = self.words[0][2], self.words[-1][2]
        self.t0 = max([x for x in bt[::4] if x <= first - 0.05] or [first - 0.3]); self.t0 = self.t0 if first - self.t0 < 1.3 else max(x for x in bt if x <= first - 0.05)
        if first - self.t0 > 3: self.t0 = first - 0.3                              # Notta Problem's measured beats stop at 86 s
        after = [x for x in bt if x >= last + 2.6]; self.t1 = after[0] if after else last + 3.0; self.n = int(round((self.t1 - self.t0) * FPS))
        self.land = int((last + 0.55 - self.t0) * FPS)                              # when the plain words start to go
        self.layout(); self.marks(); self.title = self.song.get('title', self.slug)
        self.used = sorted({m['s'] for m in self.rh}); self.total = len(self.rh)
        self.f_ask = self.fit(self.ask, 900, 92); self.f_small = ImageFont.truetype(FIG, 34); self.f_small.set_variation_by_axes([700]); self.f_n = ImageFont.truetype(ANTON, 52)
        L = self.look; self.base = np.empty((H, W, 3), np.float32); self.base[:] = L['bg']; g = np.random.default_rng(seed).normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        self.base += cv2.resize(cv2.GaussianBlur(g, (0, 0), 1.2), (W, H))[..., None] * 5

    def fit(self, text, width, most):
        s = most
        while ImageFont.truetype(ANTON, s).getlength(text) > width: s -= 2
        return ImageFont.truetype(ANTON, s)

    def layout(self):
        """Rows that each fill the measure, their type sized to fit: the row length that fills the block best."""
        f = ImageFont.truetype(ANTON, 100); ws = [w.upper() for w, _p, _t in self.words]; best = None
        for target in np.arange(900, 2200, 20):
            rows, cur, wid = [], [], 0.0
            for k, w in enumerate(ws):
                l = f.getlength(w) + 24
                if cur and wid + l / 2 > target: rows.append(cur); cur, wid = [], 0.0
                cur.append(k); wid += l
            if cur: rows.append(cur)
            size = [min(170, 100 * (X1 - X0) / f.getlength(' '.join(ws[k] for k in row))) for row in rows]
            tall = sum(s * 1.16 for s in size)
            if tall <= Y1 - Y0 and size[-1] < 165 and (best is None or (min(size), tall) > best[0]): best = ((min(size), tall), rows, size)
        _score, rows, size = best; y = Y0 + (Y1 - Y0 - sum(s * 1.16 for s in size)) / 2; self.pieces = []; self.rowof = {}
        for j, (row, s) in enumerate(zip(rows, size)):
            ft = ImageFont.truetype(ANTON, int(s)); line = ' '.join(ws[k] for k in row); x = X0; cy = y + s * 0.58
            for k in row:
                self.rowof[k] = j
                ps = self.words[k][1]
                for c, (txt, snd) in enumerate(ps):
                    t = txt.upper(); w = ft.getlength(t); self.pieces.append(dict(k=k, t=t, s=snd, x=x, w=w, cy=cy, f=ft, z=s, open=c == 0, close=c == len(ps) - 1)); x += w
                x += ft.getlength(' ')
            y += s * 1.16

    def marks(self):
        """The rhymes: marked pieces, two in a row of one sound on one line drawn as one."""
        self.rh = []; T = [t for _w, _p, t in self.words]
        for p in self.pieces:
            if not p['s']: continue
            k = p['k']; m = self.rh[-1] if self.rh else None
            lead = ''.join(q for q, _s in self.words[k][1]).upper().index(p['t']) / max(1, len(self.words[k][0])); end = T[k + 1] if k + 1 < len(T) else T[k] + 0.4
            t = T[k] + min(0.25, (end - T[k]) * lead * 0.8)                            # the syllable, inside its word
            if m and m['s'] == p['s'] and m['k1'] == k - 1 and self.words[k][1][0][1] == p['s'] and self.words[k - 1][1][-1][1] == p['s']:
                m['k1'] = k; m['ps'].append(p); continue
            self.rh.append(dict(s=p['s'], k0=k, k1=k, ps=[p], f=(t - self.t0) * FPS))
        for m in self.rh: a, b = m['ps'][0], m['ps'][-1]; m['at'] = ((a['x'] + b['x'] + b['w']) / 2 if a['cy'] == b['cy'] else a['x'] + a['w'] / 2, a['cy'])

    def struck(self, d, m, u, end):
        """The highlighter over one rhyme, drawn left to right."""
        L = self.look; col = L['cols'][(m['s'] - 1) % 4]; pop = 1 + 0.30 * math.exp(-max(0, u) * 0.35)
        runs = [m['ps']] if len({p['cy'] for p in m['ps']}) == 1 else [[p] for p in m['ps']]          # two words on one row: one stroke
        for run in runs:
            p, z = run[0], run[-1]; q = ease((u + 1) / 4); h = p['z'] * 0.53 * pop; j = p['z'] * 0.03; lp, rp = p['z'] * (0.06 if p['open'] else 0.004), p['z'] * (0.06 if z['close'] else 0.004)
            a, b = p['x'] - lp, p['x'] - lp + (z['x'] + z['w'] - p['x'] + lp + rp) * q
            if q > 0: d.polygon([(a, p['cy'] - h + j), (b, p['cy'] - h), (b, p['cy'] + h - j), (a, p['cy'] + h)], fill=col)

    def frame(self, i):
        L = self.look; mix = lambda a, b, q: tuple(int(x + (y - x) * q) for x, y in zip(a, b)); tease = 1 - ease((i - 9) / 12); end = ease((i - self.land) / 16)
        im = Image.fromarray(np.clip(self.base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); T = self.t0 + i / FPS
        # the lines from rhyme to rhyme, under everything
        prev = {}; under = Image.new('RGBA', (W, H), L['bg'] + (0,)); du = ImageDraw.Draw(under)
        for m in self.rh:
            u = i - m['f']; on = u >= -1
            if m['s'] in prev and (on or tease > 0):
                a, b = prev[m['s']]['at'], m['at']; q = 1.0 if tease > 0 and not on else ease((u + 2) / 7); bow = (70 + 0.22 * abs(b[1] - a[1])) * (1 if (m['s'] % 2) else -1) if self.arcs == 'arcs' else 0
                pts = [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * ((a[0] + b[0]) / 2 + bow) + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * (a[1] + b[1]) / 2 + t * t * b[1]) for t in np.linspace(0, q, 26)]
                alpha = int(255 * (tease if not on else 1) * (0.6 + 0.4 * max(end, tease))); wd = int(9 + 6 * max(end, tease)); c = L['cols'][(m['s'] - 1) % 4] + (alpha,)
                du.line(pts, fill=c, width=wd, joint='curve')
            prev[m['s']] = m
        im.paste(under.convert('RGB'), (0, 0), under.getchannel('A'))
        lit = {}
        for m in self.rh:
            u = i - m['f']
            if u >= -1: self.struck(d, m, u, end)
            elif tease > 0: self.struck(d, m, 60, 0) if tease > 0.5 else None
            for k in range(m['k0'], m['k1'] + 1): lit[id(m)] = u >= -1 or tease > 0.5
        litp = {id(p) for m in self.rh if lit[id(m)] for p in m['ps']}
        for p in self.pieces:
            t = self.words[p['k']][2]; sung = ease((T - t) * 12 + 0.3)
            if id(p) in litp: c = L['on']
            else: c = mix(L['dim'], L['ink'], sung); c = mix(c, mix(L['bg'], L['dim'], 0.42), end)
            d.text((p['x'], p['cy'] - p['z'] * 0.03), p['t'], font=p['f'], fill=c, anchor='lm')
        # what it is, and the count of each sound
        got = [m for m in self.rh if i >= m['f'] - 1]; head = self.ask if end < 0.5 else '%d RHYMES. %s' % (self.total, {1: 'ONE SOUND.', 2: 'TWO SOUNDS.', 3: 'THREE SOUNDS.', 4: 'FOUR SOUNDS.'}[len(self.used)])
        f = self.f_ask if end < 0.5 else self.fit(head, 900, 92); d.text((540, 318), head, font=f, fill=L['ink'], anchor='mm')
        w = 118; x = 540 - w * len(self.used) / 2 + w / 2
        for s in self.used:
            c = L['cols'][(s - 1) % 4]; mine = [m for m in got if m['s'] == s]; k = len(mine); pop = 6 * math.exp(-(i - mine[-1]['f']) * 0.3) if mine else 0
            d.rounded_rectangle((x - 48 - pop, 1428 - pop, x + 48 + pop, 1492 + pop), 12, fill=c if k else L['dim']); d.text((x, 1458), str(k), font=self.f_n, fill=L['on'], anchor='mm'); x += w
        d.text((540, 1546), '%s  –  Close Quarters' % self.title, font=self.f_small, fill=L['ink'], anchor='mm')
        # the page takes the hit: a small punch and tilt on every rhyme, the other way each time
        last = [k for k, m in enumerate(self.rh) if i >= m['f']]; k = last[-1] if last else -1
        if k < 0: return np.asarray(im)
        e = math.exp(-(i - self.rh[k]['f']) * 0.22); M = cv2.getRotationMatrix2D((540, 900), 0.9 * e * (1 if k % 2 else -1), 1 + 0.035 * e)
        return cv2.warpAffine(np.asarray(im), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) if e > 0.02 else np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS), (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', round(self.t0, 2), round(self.t1, 2), 'land', self.land, self.total); return
        tmp = out[:-4] + '.part.mp4'; dur = self.n / FPS
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-ss', '%.3f' % self.t0, '-t', '%.3f' % dur, '-i', os.path.join(self.song_dir, 'master.ogg'),
                              '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.2f:d=0.4' % (dur - 0.4), '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        if p.returncode: sys.exit('encode failed')
        os.replace(tmp, out)
        json.dump(dict(K.record(), plan=dict(caption='the rhymes in this verse, in color', window=[round(self.t0, 2), round(self.t1, 2)], rhymes=self.total, sounds=len(self.used), own_credit=True)), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (20.0, 40.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
