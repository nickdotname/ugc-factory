#!/usr/bin/env python3
"""Style `inphone` (2026-12-28, a sample for @situationship.notes, posts nothing): the things that live in your phone, in glossy 3D, talk about the text
nobody answered; the answer is a line of the song. The ray marcher, the light and the solid letters are factlyric's; the cast is ours.

    python studio/inphone_video.py SONG_DIR SEED OUT.mp4 [--part 0/3]      python ... SHEET.png --frames auto | 0,3.5       python ... MIX.wav --sound
    python studio/inphone_video.py SONG_DIR SEED OUT.mp4 --join part0.mp4,part1.mp4

No song name and no end card in the picture (rule of the notes pages); the caption credits the song. Voices: studio/inphone/read.py (free)."""
import json, os, subprocess, sys, time
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('CQ_FACT_SIZE', '1080x1920')                    # drawn at its real size: nothing is blown up
import lyrics, turn_video as T, factlyric_video as F
from factlyric import scripts as SC
from inphone import waiting

W, H, FPS, SR = F.W, F.H, F.FPS, T.SR
TITLE = ['your text', '9 hours later']; SUNG, END = 59.55, 67.86
SC.S['waiting'] = dict(song='subway-maintenance', sung=59.59, end=END, clear=.34, rows=[["I'm the", 'main show,'], ['yeah I show up', 'to the set late.'], ['Take your', 'girl home'], ["while you're just", 'tryna get laid.'], ["Yeah I'm talking", 'out of nothing.'], ["I'm down in", 'the dumps'], ["while I'm", 'simply bluffing.']])
# who, name of the moment, seconds of quiet before it, the words
LINES = [('hey', 'driving', .75, "He's probably just driving."), ('double', 'double', 1.10, "Hi! I'm the double text."), ('hey', 'ohno', .30, 'Oh, no.'), ('double', 'know', .22, 'I know.'), ('hey', 'typing', .85, "He's typing! He's typing!"), ('double', 'stopped', 1.15, 'He stopped.')]
WAIT = .95                                                               # from the last word to the song


class Film:
    def __init__(self, song_dir):
        p = os.path.join(HERE, 'inphone', 'reads', 'waiting.json'); kept = {}
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f: kept = json.load(f)
        t = 0.; self.lines, self.clips, self.starts, self.who = [], [], {}, {'hey': [], 'double': []}
        for who, name, gap, text in LINES:
            t += gap; self.starts[name] = t; r = kept.get(name)
            ws = [(a, t + b, t + c) for a, b, c in r['words']] if r else [(w, t + .26 * i, t + .26 * i + .22) for i, w in enumerate(text.split())]
            if r: self.clips.append((t - r['lead'], T.pcm(os.path.join(HERE, 'inphone', 'reads', name + '.flac')), name))
            self.lines.append((ws[0][1], ws[-1][2], text, ws)); self.who[who] += [b for _a, b, _c in ws]; t = ws[-1][2]
        self.D = round((t + WAIT) * FPS) / FPS; self.off = SUNG - self.D; self.dur = round((END - self.off) * FPS) / FPS
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: self.song = json.load(f)
        self.beats = [b - self.off for b in self.song['beat_times'] if -2 < b - self.off < self.dur + 2]; self.rows = F.rows_of('waiting', song_dir, self.off)

    sung, beat = F.Reading.sung, F.Reading.beat
    def words_of(self, who): return self.who[who]
    def captions(self): return [[a - .03, b + .22, x] for a, b, x, _w in self.lines]


def tags():
    from PIL import Image, ImageDraw, ImageFont
    out = []
    for text, size in waiting.TAGS:
        im = Image.new('L', (1024, 512), 0); f = ImageFont.truetype(os.path.join(F.FONTS, 'Montserrat-ExtraBold.ttf'), size); d = ImageDraw.Draw(im); rows = text.split('\n')
        for i, r in enumerate(rows):
            g, n = f, d.textlength(r, font=f)
            if n > 960: g = ImageFont.truetype(f.path, int(size * 960 / n))
            d.text((512, 256 + (i - (len(rows) - 1) / 2) * size * 1.06), r, font=g, fill=255, anchor='mm')
        out.append(np.asarray(im))
    return np.vstack(out)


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
    for a, q, _name in R.clips: q = q / 10 ** ((T.loud(q) + 16.0) / 20); i = max(0, int(a * SR)); q = q[:n - i]; v[i:i + len(q)] += q
    v = T.low(v, 80, 2, 'high'); wet = np.zeros(n, 'f4')
    for d, g in ((.013, .20), (.023, .16), (.037, .11), (.053, .08)): k = int(d * SR); wet[k:] += v[:-k] * g          # a small hard room
    V = np.stack([v + wet, v + wet], -1); song = T.pcm(os.path.join(song_dir, 'master.ogg'), R.off, R.dur + .1, 2)[:n]; i = int(R.D * SR); w = np.arange(len(song)) / SR; full = song * np.interp(w, [R.D - .010, R.D, R.dur - .05, R.dur - .005], [0, 1, 1, 0])[:, None]; full *= 10 ** ((-11.5 - T.loud(full[i:])) / 20); y[i:] *= .5; y[:len(full)] += full; y += V; y = np.tanh(y * .98) / .98 * .94
    import soundfile as sf
    sf.write(out, y, SR); return dict(voice=round(T.loud(y[:i]), 1), song=round(T.loud(y[i:]), 1), peak=round(float(np.abs(y).max()), 2), D=R.D, dur=R.dur)


def main():
    a = sys.argv[1:]; song_dir, out = a[0], os.path.abspath(a[2]); R = Film(song_dir); world = waiting.World(R)
    if '--sound' in a: print(sound(R, world.sfx, song_dir, out)); return
    if '--join' in a:
        parts = a[a.index('--join') + 1].split(','); lst, wav = out + '.txt', out + '.wav'; print(sound(R, world.sfx, song_dir, wav))
        with open(lst, 'w') as f: f.write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-maxrate', '24M', '-bufsize', '48M', '-pix_fmt', 'yuv420p', '-r', '30', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True); os.remove(lst); os.remove(wav); return
    scr = F.Screen(world, R); scr.sh.set(uTags=tags()); caps = T.Words([], 1500); lines = R.captions(); big = os.path.join(F.FONTS, 'Montserrat-ExtraBold.ttf'); go = world.fall - .25

    def picture(t):
        img = scr.draw(t); back = R.dur - .20
        k = max(1 - np.clip((t - go) / .12, 0, 1), np.clip((t - back) / .18, 0, 1))
        if k > 0:
            for i, x in enumerate(TITLE): caps.put(img, caps.plate(x, 104, big, 940), W / 2, 560 + 124 * i, k, shade=.55)
        for s, e, x in lines:
            if s <= t < e: caps.put(img, caps.plate(x, 74, big, 900), W / 2, 1480, 1, 1 + .06 * max(0, 1 - (t - s) / .1), shade=.62)
        return np.clip(img, 0, 255).astype(np.uint8)
    if '--frames' in a:
        x = a[a.index('--frames') + 1]; ts = [R.dur * (i + .02) / 24 for i in range(24)] if x == 'auto' else [min(float(q), R.dur - .02) for q in x.split(',')]; th = []
        for t in ts: im = cv2.resize(picture(t), (270, 480) if len(ts) > 8 else (405, 720) if len(ts) > 2 else (1080, 1920), interpolation=cv2.INTER_AREA); th.append(im)
        c = 8 if len(ts) > 8 else min(4, len(ts)); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)]), [1, 95]); print('D %.2f dur %.2f' % (R.D, R.dur), {k: round(v, 2) for k, v in R.starts.items()}); return
    n = int(round(R.dur * FPS)); k, m = [int(x) for x in a[a.index('--part') + 1].split('/')] if '--part' in a else (0, 1); lo, hi = n * k // m, n * (k + 1) // m; t0 = time.time()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-vf', 'scale=in_range=full:out_range=limited:out_color_matrix=bt709', '-c:v', 'libx264', '-crf', '9', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        enc.stdin.write(picture(i / FPS).tobytes())
        if (i - lo) % 30 == 0: print('picture %d of %d, %.0f s' % (i - lo, hi - lo, time.time() - t0), flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')


if __name__ == '__main__': main()
