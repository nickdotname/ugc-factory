#!/usr/bin/env python3
"""Style `inphone` (2026-12-28, a sample for @situationship.notes, posts nothing): the things that live in your phone, in glossy 3D, talk about the text
nobody answered; the answer is a line of the song. The ray marcher, the light and the solid letters are factlyric's; the cast is ours.

    python studio/inphone_video.py FILM OUT.mp4 [--part 0/3]      python ... FILM SHEET.jpg --frames auto | 0,3.5       python ... FILM MIX.wav --sound
    python studio/inphone_video.py FILM OUT.mp4 --join part0.mp4,part1.mp4        FILM: waiting (@situationship.notes), chair (@dining.hall.philosopher)

No song name and no end card in the picture (rule of the notes pages); the caption credits the song. Voices: studio/inphone/read.py (free)."""
import json, os, subprocess, sys, time
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('CQ_FACT_SIZE', '1080x1920')                    # drawn at its real size: nothing is blown up
import lyrics, turn_video as T, factlyric_video as F
from factlyric import scripts as SC
from inphone import waiting, chair

W, H, FPS, SR = F.W, F.H, F.FPS, T.SR
FILMS = {'waiting': waiting, 'chair': chair}


class Film:
    """A film's clock. Its module says SONG, SUNG and END (seconds of the song), ROWS (what is printed of it), LINES (who, a name for the moment, the quiet
    before it, the words), WAIT (from the last word to the song), TITLE. The voices are in studio/inphone/reads/<film>-<moment>.flac and <film>.json."""
    def __init__(self, sid):
        M = self.M = FILMS[sid]; self.sid = sid; SC.S[sid] = dict(song=M.SONG, sung=M.SUNG + .04, end=M.END, clear=.34, rows=M.ROWS); song_dir = self.song_dir = os.path.join(HERE, 'songs', M.SONG); LINES = M.LINES
        p = os.path.join(HERE, 'inphone', 'reads', sid + '.json'); kept = {}
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f: kept = json.load(f)
        t = 0.; self.lines, self.clips, self.starts, self.who = [], [], {}, {}
        for who, name, gap, text in LINES:
            t += gap; self.starts[name] = t; r = kept.get(name)
            ws = [(a, t + b, t + c) for a, b, c in r['words']] if r else [(w, t + .26 * i, t + .26 * i + .22) for i, w in enumerate(text.split())]
            if r: self.clips.append((t - r['lead'], T.pcm(os.path.join(HERE, 'inphone', 'reads', sid + '-' + name + '.flac')), name))
            self.lines.append((ws[0][1], ws[-1][2], text, ws)); self.who[who] = self.who.get(who, []) + [b for _a, b, _c in ws]; t = ws[-1][2]
        self.D = round((t + M.WAIT) * FPS) / FPS; self.off = M.SUNG - self.D; self.dur = round((M.END - self.off) * FPS) / FPS
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: self.song = json.load(f)
        self.beats = [b - self.off for b in self.song['beat_times'] if -2 < b - self.off < self.dur + 2]; self.rows = F.rows_of(sid, song_dir, self.off)

    sung, beat = F.Reading.sung, F.Reading.beat
    def words_of(self, who): return self.who.get(who, [])
    def captions(self): return [[a - .03, min(b + .22, n[0] - .03), x] for (a, b, x, _w), n in zip(self.lines, self.lines[1:] + [(self.D - .05,)])]


def tags(TAGS):
    from PIL import Image, ImageDraw, ImageFont
    out = []
    for text, size in TAGS:
        im = Image.new('L', (1024, 512), 0); f = ImageFont.truetype(os.path.join(F.FONTS, 'Montserrat-ExtraBold.ttf'), size); d = ImageDraw.Draw(im); rows = text.split('\n')
        for i, r in enumerate(rows):
            g, n = f, d.textlength(r, font=f)
            if n > 960: g = ImageFont.truetype(f.path, int(size * 960 / n))
            d.text((512, 256 + (i - (len(rows) - 1) / 2) * size * 1.06), r, font=g, fill=255, anchor='mm')
        out.append(np.asarray(im))
    return np.vstack(out)


def one_triangle(sh):
    """One triangle over the whole picture: along the seam of the usual two, Mesa's software renderer loses single pixels (dots on a diagonal)."""
    sh.vao = sh.ctx.vertex_array(sh.prog, [(sh.ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4')), '2f', 'p')])


def sound(R, sfx, song_dir, out):
    """The room, the voices, and from D the song: untouched and at full level."""
    n = int(R.dur * SR); y = np.zeros((n, 2), 'f4'); r = np.random.RandomState(4); x_ = lambda s: np.arange(int(s * SR)) / SR
    def add(t, a, g=1., pan=0.): i = max(0, int(t * SR)); a = a[:max(0, n - i)]; y[i:i + len(a), 0] += a * g * (1 - pan); y[i:i + len(a), 1] += a * g * (1 + pan)
    def nz(s, lo, hi): q = T.low(T.low(r.normal(0, 1, int(s * SR)), hi), lo, 1, 'high'); return q / (np.abs(q).max() + 1e-9)
    old = [e for e in sfx if e[0] in ('squelch', 'whoosh')]; y += F.effects(old, R.dur)[:n] * .8; m = x_(R.D); add(0, (T.low(r.normal(0, 1, len(m)), 260) * .012 + .0035 * np.sin(2 * np.pi * 120 * m)) * np.minimum(1, (R.D - m) / .1))
    for kind, t, a in sfx:
        if kind == 'tick': x = x_(.05); add(t, nz(.05, 1800, 7000) * np.exp(-x * 130), .075 * a, -.4)
        elif kind == 'thud': x = x_(.4); add(t, np.sin(2 * np.pi * (120 * x - 90 * x * x)) * np.exp(-x * 13) + .4 * nz(.4, 200, 1500) * np.exp(-x * 40), .50 * a, .25)
        elif kind == 'blip': x = x_(.09); add(t, np.sin(2 * np.pi * (620 + 60 * (int(t * 10) % 3)) * x) * np.exp(-x * 45) * np.minimum(1, x / .003), .13 * a)
        elif kind == 'ding': x = x_(1.); add(t, (np.sin(2 * np.pi * 1318 * x) + .5 * np.sin(2 * np.pi * 2637 * x)) * np.exp(-x * 6) * np.minimum(1, x / .002), .16 * a)
        elif kind == 'slide': x = x_(.4); add(t, nz(.4, 150, 1400) * np.sin(np.pi * np.minimum(1, x / .4)) ** 2, .20 * a)
    v = np.zeros(n, 'f4')
    for a, q, _name in R.clips: h = SR // 50; b = np.sqrt((q[:len(q) // h * h].reshape(-1, h) ** 2).mean(1)); q = q * .125 / np.sqrt((b[b > b.max() * .2] ** 2).mean()); i = max(0, int(a * SR)); q = q[:n - i]; v[i:i + len(q)] += q
    v = T.low(v, 80, 2, 'high'); wet = np.zeros(n, 'f4')
    for d, g in ((.013, .20), (.023, .16), (.037, .11), (.053, .08)): k = int(d * SR); wet[k:] += v[:-k] * g          # a small hard room
    V = np.stack([v + wet, v + wet], -1); song = T.pcm(os.path.join(song_dir, 'master.ogg'), R.off, R.dur + .1, 2)[:n]; i = int(R.D * SR); w = np.arange(len(song)) / SR; full = song * np.interp(w, [R.D - .010, R.D, R.dur - .05, R.dur - .005], [0, 1, 1, 0])[:, None]; full *= 10 ** ((-11.5 - T.loud(full[i:])) / 20); y[i:] *= .5; y[:len(full)] += full; y += V; y = np.tanh(y * .98) / .98 * .94
    import soundfile as sf
    sf.write(out, y, SR); return dict(voice=round(T.loud(y[:i]), 1), song=round(T.loud(y[i:]), 1), peak=round(float(np.abs(y).max()), 2), D=R.D, dur=R.dur)


def over(parts, new, out):
    """The parts of an earlier run with some frames drawn again: every file of `new` is called A-B.mp4 and holds the frames A to B-1."""
    swap = {}
    for p in new:
        lo = int(os.path.basename(p).split('-')[0]); c = cv2.VideoCapture(p); i = 0
        while True:
            ok, x = c.read()
            if not ok: break
            swap[lo + i] = x; i += 1
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-vf', 'scale=in_range=full:out_range=limited:out_color_matrix=bt709', '-c:v', 'libx264', '-crf', '9', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE); n = 0
    for p in parts:
        c = cv2.VideoCapture(p)
        while True:
            ok, x = c.read()
            if not ok: break
            enc.stdin.write(swap.get(n, x).tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print('frames', n, 'drawn again', len(swap)); return out


def main():
    a = sys.argv[1:]; out = os.path.abspath(a[1]); R = Film(a[0]); M = R.M; song_dir = R.song_dir; world = M.World(R)
    if '--sound' in a: print(sound(R, world.sfx, song_dir, out)); return
    if '--join' in a:
        parts = a[a.index('--join') + 1].split(',')
        if '--over' in a: parts = [over(parts, a[a.index('--over') + 1].split(','), out + '.over.mp4')]
        lst, wav = out + '.txt', out + '.wav'; print(sound(R, world.sfx, song_dir, wav))
        with open(lst, 'w') as f: f.write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-maxrate', '24M', '-bufsize', '48M', '-pix_fmt', 'yuv420p', '-r', '30', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True); os.remove(lst); os.remove(wav)
        if '--over' in a: os.remove(parts[0])
        return
    scr = F.Screen(world, R); one_triangle(scr.sh); scr.sh.set(uTags=tags(M.TAGS)); caps = T.Words([], 1500); lines = R.captions(); SUB = F.SUB; big = os.path.join(F.FONTS, 'Montserrat-ExtraBold.ttf'); go = world.title_off

    def picture(t):
        F.SUB = SUB * 3 if any(a <= t <= b for a, b in world.fast) else SUB      # more exposures where things fly, so that they blur instead of doubling
        img = scr.draw(t); back = R.dur - .20
        k = max(1 - np.clip((t - go) / .12, 0, 1), np.clip((t - back) / .18, 0, 1))
        if k > 0:
            for i, x in enumerate(M.TITLE): caps.put(img, caps.plate(x, M.TITLE_SIZE, big, 960), W / 2, M.TITLE_Y + 124 * i, k, shade=.55)
        for s, e, x in lines:
            if s <= t < e: caps.put(img, caps.plate(x, 78, big, 940), W / 2, M.CAP_Y, 1, 1 + .06 * max(0, 1 - (t - s) / .1), shade=.62)
        return np.clip(img, 0, 255).astype(np.uint8)
    if '--frames' in a:
        x = a[a.index('--frames') + 1]; ts = [R.dur * (i + .02) / 24 for i in range(24)] if x == 'auto' else [min(float(q), R.dur - .02) for q in x.split(',')]; th = []
        for t in ts: im = cv2.resize(picture(t), (270, 480) if len(ts) > 8 else (405, 720) if len(ts) > 2 else (1080, 1920), interpolation=cv2.INTER_AREA); th.append(im)
        c = 8 if len(ts) > 8 else min(4, len(ts)); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)]), [1, 95]); print('D %.2f dur %.2f' % (R.D, R.dur), {k: round(v, 2) for k, v in R.starts.items()}); return
    n = int(round(R.dur * FPS)); k, m = [int(x) for x in a[a.index('--part') + 1].split('/')] if '--part' in a else (0, 1); lo, hi = n * k // m, n * (k + 1) // m; lo, hi = [int(x) for x in a[a.index('--range') + 1].split('-')] if '--range' in a else (lo, hi); t0 = time.time()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-vf', 'scale=in_range=full:out_range=limited:out_color_matrix=bt709', '-c:v', 'libx264', '-crf', '9', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        enc.stdin.write(picture(i / FPS).tobytes())
        if (i - lo) % 30 == 0: print('picture %d of %d, %.0f s' % (i - lo, hi - lo, time.time() - t0), flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')


if __name__ == '__main__': main()
