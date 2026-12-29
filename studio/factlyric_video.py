#!/usr/bin/env python3
"""Style `factlyric` (2026-12-24, Dylan: "some that start as like information or something off putting that goes into lyrics"): a deadpan
explainer about something true and slightly gross about your body, from frame 0, whose last sentence runs into the hook of the song, so the
lyric finishes the explanation. The same place then acts the lyrics out, and the words are things in it.

    python studio/factlyric_video.py SONG_DIR SEED OUT.mp4
    python studio/factlyric_video.py SONG_DIR SEED SHEET.png --frames auto | 0,3.5,12        (seconds)
    python studio/factlyric_video.py SONG_DIR SEED MIX.wav --sound

A film is a script (studio/factlyric/scripts.py: what is said, its sources, the sung words) and one world file of the same name
(studio/factlyric/worlds/<name>.py: a distance field in GLSL and `at(t)`, the uniforms of a moment). This file does the rest: the reading's
times, the words as solid letters (a distance field a row, uWords), the ray marcher's light, soft focus, captions, sound. No graphics card
(studio/gl.py): 720 x 1280 with two exposures a picture, drawn up to 1080 x 1920, 30 a second. The voice is read once (factlyric_read.py).

Knob: script (SUBJECT). A script belongs to one song and one stretch of it; on another song it exits 3. Only words of
studio/lyrics_confirmed.json are printed (rows_of checks), swear words as f***."""
import importlib, json, os, random, re, shutil, subprocess, sys, tempfile
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gl, knobs as K, lyrics, turn_video as T
from factlyric import scripts as SC

W, H, FPS, SR = 1080, 1920, 30, T.SR
w, h = [int(x) for x in os.environ.get('CQ_FACT_SIZE', '720x1280').split('x')]
SUB = int(os.environ.get('CQ_FACT_SUB', '2')); GAP = .10                 # GAP: from the last spoken word to the first sung one
FONTS = os.path.join(os.path.dirname(HERE), 'fonts'); SMALL = os.path.join(FONTS, 'Inter-SemiBold.otf')
CW, CH, PX, SPREAD = 1024, 208, 132, 40.0                              # a row of the atlas, the size of its letters, how far its distances reach (pixels)
MASK = {'fuck': 'f***'}


def mask(x): return re.sub(r'[A-Za-z]+', lambda m: MASK.get(m.group(0).lower(), m.group(0)), x)


class Reading:
    """The film's clock: when every word is said and sung, the beats, and D, where the song comes in."""
    def __init__(self, sid, song_dir):
        s = SC.S[sid]; self.sid = sid; d = os.path.join(HERE, 'factlyric', 'reads', sid); self.lines, self.clips = [], []
        with open(d + '.json', encoding='utf-8') as f: kept = json.load(f)
        if [l['text'] for l in kept['lines']] != s['lines']: print('skip: the reading of %s is not of these words; run studio/factlyric_read.py' % sid); sys.exit(3)
        self.engine = kept['engine']; y = T.pcm(d + '.ogg'); t = .06; gaps = s.get('gaps') or [.09] * len(s['lines'])
        for l, g in zip(kept['lines'], gaps):
            a = max(0, l['words'][0][1] - .04); b = min(l['dur'], l['words'][-1][2] + .12); q = y[int((l['at'] + a) * SR):int((l['at'] + b) * SR)].copy(); f = int(.02 * SR); q[-f:] *= np.linspace(1, 0, f)
            ws = [(x, u - a + t, v - a + t) for x, u, v in l['words']]; self.clips.append((t, q)); self.lines.append((t, ws[-1][2], l['text'], ws)); t = ws[-1][2] + g
        self.D = self.lines[-1][1] + GAP; self.off = s['sung'] - self.D; self.dur = round((s['end'] - self.off) * FPS) / FPS
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: self.song = json.load(f)
        self.beats = [b - self.off for b in self.song['beat_times'] if -2 < b - self.off < self.dur + 2]; self.rows = rows_of(sid, song_dir, self.off)

    def word(self, i, x): k = lyrics.norm(x); return next(b for a, b, _c in self.lines[i][3] if lyrics.norm(a) == k)

    def sung(self, x, n=0): return [t for hf in self.rows for r in hf['rows'] for a, t in r if lyrics.norm(a) == lyrics.norm(x)][n]

    def beat(self, t):
        """(seconds since the last beat, seconds to the next, its number)"""
        i = max(0, int(np.searchsorted(self.beats, t + 1e-6)) - 1); return t - self.beats[i], self.beats[min(i + 1, len(self.beats) - 1)] - t, i

    def captions(self):
        out = []
        for t0, t1, _x, ws in self.lines:
            rows, cur = [], []
            for a, b, _c in ws:
                if cur and (len(' '.join(x[0] for x in cur)) + 1 + len(a) > 13 or len(cur) == 3 or re.search(r'[,.?!]$', cur[-1][0])): rows.append(cur); cur = []
                cur.append((a, b))
            rows.append(cur)
            for j, r in enumerate(rows): out.append([r[0][1], rows[j + 1][0][1] if j + 1 < len(rows) else t1 + .14, re.sub(r'(?<!\.)[,.]$|\.\.\.$', '', ' '.join(x[0] for x in r))])
        out[0][0] = 0.0
        for a, b in zip(out, out[1:]): a[1] = min(a[1], b[0]) if b[0] - a[1] > .35 else b[0]
        return out


def rows_of(sid, song_dir, off):
    """[{t0, t1, rows: [[(word, film time)]]}]: the script's rows on the times the words are sung. Dies when they are not the confirmed ones."""
    s = SC.S[sid]; got = lyrics.words(song_dir, s['sung'] - .1, s['end'] + .3); it = iter(got); out = []
    for hf in s['rows']:
        rows = []
        for r in hf:
            row = []
            for x in r.split():
                g = next(it, None)
                if g is None or lyrics.norm(g[0]) != lyrics.norm(x): sys.exit('%s: "%s" is not the confirmed word there (%s)' % (sid, x, g))
                row.append((x, max(0, g[1] - off)))
            rows.append(row)
        out.append(dict(t0=rows[0][0][1], rows=rows))
    if next(it, None): sys.exit('%s: confirmed words are missing from the rows' % sid)
    for a, b in zip(out, out[1:]): a['t1'] = max(a['rows'][-1][-1][1] + .1, b['t0'] - .14)
    out[-1]['t1'] = s['end'] - off - s.get('clear', .35); return out


class Letters:
    """Every row of sung words as a distance field in one tall texture, and which rows stand where at a moment."""
    def __init__(self, R, font, wide, big, lead, drops):
        from PIL import Image, ImageDraw, ImageFont
        fnt = lambda k: ImageFont.truetype(os.path.join(FONTS, font), k); self.R, self.drops = R, drops; tiles = []; self.h = []
        for hf in R.rows:
            rs = []
            for r in hf['rows']:
                text = mask(' '.join(a for a, _t in r)); f = fnt(PX); n = f.getlength(text)
                if n > CW - 90: f = fnt(int(PX * (CW - 90) / n)); n = f.getlength(text)
                im = Image.new('L', (CW * 2, CH * 2), 0); ImageDraw.Draw(im).text((CW - n, CH), text, font=fnt(f.size * 2), fill=255, anchor='lm'); a = np.asarray(im)
                d = cv2.distanceTransform((a < 128).astype('u1'), cv2.DIST_L2, 5) - cv2.distanceTransform((a >= 128).astype('u1'), cv2.DIST_L2, 5)
                tiles.append(np.clip(cv2.resize(cv2.GaussianBlur(d.astype('f4'), (0, 0), 1.2), (CW, CH), interpolation=cv2.INTER_AREA) / 2, -SPREAD, SPREAD))
                ends = [(r[k][1], f.getlength(mask(' '.join(a for a, _t in r[:k + 1]))) - n / 2 + 5) for k in range(len(r))]
                rs.append(dict(i=len(tiles) - 1, n=n, size=min(big, wide / n * 100), ends=ends, t=r[0][1]))
            tall = sum(x['size'] for x in rs) * lead; y = tall
            for x in rs: y -= x['size'] * lead / 2; x['y'] = y; y -= x['size'] * lead / 2
            self.h.append(dict(t0=hf['t0'], t1=hf['t1'], rows=rs, tall=tall))
        self.atlas = np.vstack(tiles); self.n = len(tiles)

    def at(self, t):
        """uRowA (tile, how far it is shown in pixels, height of its middle, size of 100 pixels), uRowB (up 0..1, half its width in pixels, stretch, age) for up to 6 rows."""
        A, B = np.zeros((6, 4), 'f4'), np.zeros((6, 4), 'f4'); k = 0
        for g in self.h:
            if not g['t0'] - .05 <= t < g['t1'] + .13: continue
            away = np.clip((t - g['t1']) / .12, 0, 1)
            for j, r in enumerate(g['rows']):
                a = t - r['t'] + .04
                if a <= 0 or k > 5: continue
                spring = 1 + .30 * np.exp(-a * 9) * np.sin(a * 26); cut = -r['n'] / 2 - 8; prev = cut
                for tt, e in r['ends']:
                    if t >= tt - .04: cut = prev + (e - prev) * min(1, (t - tt + .04) / .07)
                    prev = e
                up = min(1, a / .13); pop = self.drops and j            # where the first row comes down from above, the ones under it grow in their place
                A[k] = r['i'], cut + (60 if cut >= r['ends'][-1][1] - 1 else 0), r['y'], r['size'] * (.35 + .65 * up if pop else 1); B[k] = (1 if pop else up) * (1 - away ** 2), r['n'] / 2, spring, a; k += 1
        return dict(uRowA=A, uRowB=B, uRows=k)


class Screen:
    def __init__(self, world, R):
        d = os.path.join(HERE, 'factlyric'); self.R, self.world = R, world; self.L = Letters(R, world.FONT, world.WIDE, world.BIG, world.LEAD, getattr(world, 'DROPS', False))
        with open(os.path.join(d, 'common.glsl')) as f: src = '#version 330\n' + f.read().replace('ATLAS_N', '%d.' % self.L.n)
        with open(os.path.join(d, 'light.glsl')) as f: self.sh = gl.Shader(src + world.GLSL + f.read(), (w, h))
        self.sh.set(uWords=self.L.atlas); yy, xx = np.mgrid[0:H, 0:W].astype('f4'); self.vig = (1 - .26 * np.clip(((xx / W - .5) / .62) ** 2 + ((yy / H - .5) / .66) ** 2, 0, 1.4))[..., None]

    def one(self, t, jit):
        u, look = self.world.at(t); s = self.sh; u = dict(u, uJit=jit, uT=t, **self.L.at(t))
        for k, v in u.items():
            if k not in s.prog: continue
            if np.ndim(v) == 2: s.prog[k].write(np.asarray(v, 'f4').tobytes())
            elif np.ndim(v) == 1: s.prog[k].value = tuple(float(x) for x in v)
            else: s.prog[k].value = int(v) if k == 'uRows' else float(v)
        s.fbo.use(); s.vao.render(s._mgl.TRIANGLE_STRIP); a = np.frombuffer(s.fbo.read(components=4, dtype='f2'), np.float16).reshape(h, w, 4)[::-1].astype('f4')
        return np.nan_to_num(a, nan=0, posinf=9, neginf=0), look

    def draw(self, t):
        acc = 0; J = [(.25, .125), (-.25, -.125), (.125, -.375), (-.125, .375)]
        for k in range(SUB): a, look = self.one(min(max(t + (k + .5 - SUB / 2) / SUB * .25 / FPS, 0), self.R.dur - 1e-3), J[k % 4]); a[..., :3] = np.minimum(a[..., :3], 7); acc = acc + a
        a = acc / SUB; L, z = a[..., :3], a[..., 3]; q = h / 1280
        if look.get('dof'):
            f = look['focus']; near = look.get('near', 0); far = look.get('far', 0)             # everything between focus-near and focus+far stays sharp
            e = np.where(z < f - near, (f - near) / np.maximum(z, .05) - 1, np.where(z > f + far, 1 - (f + far) / np.maximum(z, .05), 0)); coc = cv2.GaussianBlur(np.clip(e * look['dof'] * 15 * q, 0, 15 * q).astype('f4'), (0, 0), 2.4 * q); out = L
            for r in (3, 7, 14):
                r2 = max(1, r * q); n = int(r2) * 2 + 1; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)).astype('f4'); b = cv2.filter2D(L, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT); m = np.clip((coc - r2 * .45) / (r2 * .55), 0, 1)[..., None]; out = out * (1 - m) + b * m
            L = out
        s = cv2.resize(L, (w // 4, h // 4), interpolation=cv2.INTER_AREA); hot = np.maximum(s - .9, 0) + .06 * s
        g = sum(cv2.GaussianBlur(hot, (0, 0), r * q) * k for r, k in ((3, .22), (11, .26), (34, .30))); L = L + cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)
        L = cv2.resize(L, (W, H), interpolation=cv2.INTER_CUBIC); L = np.maximum(L + .35 * (L - cv2.GaussianBlur(L, (0, 0), 1.6)), 0) * self.vig * look.get('gain', 1)
        L = np.clip((L * (2.51 * L + .03)) / (L * (2.43 * L + .59) + .14), 0, 1) ** (1 / 1.82); m = L.mean(-1, keepdims=True); L = np.clip(m + (L - m) * look.get('sat', 1.12), 0, 1)
        r = np.random.RandomState(int(t * FPS) + 5); L = L + cv2.resize(r.normal(0, 1, (H // 2, W // 2)).astype('f4'), (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * .010
        return np.ascontiguousarray(np.clip(L[..., ::-1], 0, 1).astype('f4') * 255)


# ---- the sound ------------------------------------------------------------------------------------------------------
def effects(events, dur, seed=3):
    r = np.random.RandomState(seed); n = int((dur + 1) * SR); out = np.zeros((n, 2), 'f4')
    def add(t, y, g=1., pan=0.):
        i = int(t * SR); y = y[max(0, -i):]; i = max(i, 0); y = y[:max(0, n - i)]; out[i:i + len(y), 0] += y * g * np.sqrt((1 - pan) / 2) * 1.41; out[i:i + len(y), 1] += y * g * np.sqrt((1 + pan) / 2) * 1.41
    def x_(s): return np.arange(int(s * SR)) / SR
    def nz(s, lo, hi): y = T.low(T.low(r.normal(0, 1, int(s * SR)), hi), lo, 1, 'high'); return y / (np.abs(y).max() + 1e-9)
    for kind, t, a in events:
        pan = r.uniform(-.5, .5)
        if kind == 'click': x = x_(.09); add(t, nz(.09, 900, 6000) * np.exp(-x * 90) + .5 * np.sin(2 * np.pi * 210 * x) * np.exp(-x * 60), .55 * a); add(t + .055, nz(.09, 1500, 8000) * np.exp(-x * 140), .30 * a)
        elif kind == 'pop': x = x_(.10); f = r.uniform(420, 760); add(t, np.sin(2 * np.pi * (f * x + f * 4.5 * x * x)) * np.exp(-x * 38) * np.minimum(1, x / .003), .20 * a, pan)
        elif kind == 'squelch': x = x_(.22); add(t, nz(.22, 300, 1800) * np.exp(-((x - .07) / .05) ** 2) * (.6 + .4 * np.sin(2 * np.pi * 47 * x)), .24 * a, pan)
        elif kind == 'drip': x = x_(.16); add(t, np.sin(2 * np.pi * (900 * x + 2600 * x * x)) * np.exp(-x * 34) * np.minimum(1, x / .002), .22 * a, pan)
        elif kind == 'gulp': x = x_(.34); add(t, np.sin(2 * np.pi * (190 * x - 160 * x * x)) * np.exp(-((x - .1) / .07) ** 2) + .25 * nz(.34, 200, 900) * np.exp(-((x - .16) / .05) ** 2), .55 * a)
        elif kind == 'whoosh': x = x_(.7); add(t - .3, nz(.7, 200, 3000) * np.where(x < .3, (x / .3) ** 2, np.exp(-(x - .3) * 9)), .26 * a, pan)
        elif kind == 'splash': x = x_(.8); add(t, nz(.8, 500, 7000) * np.exp(-x * 7) * np.minimum(1, x / .01) + .7 * np.sin(2 * np.pi * (110 * x - 40 * x * x)) * np.exp(-x * 11), .36 * a, pan)
        elif kind == 'trickle':                                    # running water until a (seconds)
            for q in np.arange(t, a, .055): x = x_(.06); f = r.uniform(700, 2300); add(q + r.uniform(0, .04), np.sin(2 * np.pi * (f * x + 5000 * x * x)) * np.exp(-x * 60), .030, r.uniform(-.6, .6))
        elif kind == 'room': m = x_(a - t); add(t, T.low(r.normal(0, 1, len(m)), 300) * np.minimum(1, m / .3) * np.minimum(1, (a - t - m) / .1), .010)
    return out


def sound(R, events, song_dir, out):
    """The voice in front, the song far away under it (its low end), the film's own noises; from D the song, at full."""
    n = int(R.dur * SR); song = np.zeros((n, 2), 'f4'); x = T.pcm(os.path.join(song_dir, 'master.ogg'), max(0, R.off), R.dur + .1, 2)[:n]; song[:len(x)] = x; t = np.arange(n) / SR; D = R.D
    far = T.low(song, 210, 4) * (np.interp(t, [0, .4, D - .25, D - .02], [.7, 1, 1, 0]) * .42)[:, None]; full = song * np.interp(t, [D - .012, D, R.dur - .12, R.dur - .01], [0, 1, 1, 0])[:, None]
    v = np.zeros(n, 'f4')
    for a, y in R.clips: i = int(a * SR); y = y[:n - i]; v[i:i + len(y)] += y
    v = T.low(v, 80, 2, 'high'); v = v + .30 * T.low(T.low(v, 2200, 1, 'high'), 5200, 1); g = np.sqrt(T.low(v * v, 12, 1).clip(1e-8)); v = v / np.maximum(g / .10, 1) ** .5; i = int(D * SR)
    V = np.stack([v, v], -1); V *= 10 ** ((-15.0 - T.loud(V[:i])) / 20); full *= 10 ** ((-11.5 - T.loud(full[i:])) / 20)
    y = V + far + full + effects(events, R.dur)[:n] * .8; y = np.tanh(y * .98) / .98 * .94
    import soundfile as sf
    sf.write(out, y, SR); return dict(voice=round(T.loud(y[:i]), 1), song=round(T.loud(y[i:]), 1), peak=round(float(np.abs(y).max()), 2))


def main():
    a = sys.argv[1:]; song_dir, seed, out = a[0], int(a[1]), os.path.abspath(a[2]); slug = os.path.basename(os.path.normpath(song_dir)); rng = random.Random(seed * 7919 + 377)
    ids = [x for x in SC.DRAWN if SC.S[x]['song'] == slug]
    if not ids or (K.FORCED.get('script') and K.FORCED['script'] not in ids): print('skip: no factlyric script sings from %s' % slug); sys.exit(3)
    sid = K.pick('script', ids, rng); S = SC.S[sid]; R = Reading(sid, song_dir); world = importlib.import_module('factlyric.worlds.' + sid).World(R); tmp = tempfile.mkdtemp(prefix='factlyric-')
    credit = '%s / %s' % (R.song['title'].lower(), R.song.get('artist', 'Close Quarters').lower())
    if '--sound' in a: print(sound(R, world.sfx, song_dir, out)); return
    scr, words = Screen(world, R), T.Words(R.captions(), 1330); print('%s %.2f s, the song at %.2f (%.2f in it)' % (sid, R.dur, R.D, S['sung']), flush=True)

    def picture(t):
        img = scr.draw(t); words.draw(img, t); words.put(img, words.plate(credit, 34, SMALL), W / 2, getattr(world, 'CREDIT', 1476), .85, shade=.75 if hasattr(world, 'CREDIT') else .45); return np.clip(img, 0, 255).astype(np.uint8)
    if '--frames' in a:
        x = a[a.index('--frames') + 1]; ts = [R.dur * (i + .02) / 24 for i in range(24)] if x == 'auto' else [min(float(q), R.dur - .02) for q in x.split(',')]; th = []
        for t in ts: im = cv2.resize(picture(t), (270, 480) if len(ts) > 8 else (360, 640) if len(ts) > 2 else (720, 1280), interpolation=cv2.INTER_AREA); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); th.append(im)
        c = 8 if len(ts) > 8 else min(4, len(ts)); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)])); return
    import time
    wav = os.path.join(tmp, 'mix.wav'); vid = os.path.join(tmp, 'v.mp4'); lv = sound(R, world.sfx, song_dir, wav); print('sound', lv, flush=True); n = int(round(R.dur * FPS)); t0 = time.time()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-vf', 'scale=in_range=full:out_range=limited:out_color_matrix=bt709', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'),
                            '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', vid], stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(picture(i / FPS).tobytes())
        if i % 60 == 0: print('picture %d of %d, %.0f s' % (i, n, time.time() - t0), flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-500:])
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as f: json.dump(dict(K.record(), plan=dict(t0=round(R.off, 3), t1=round(R.off + R.dur, 3), script=sid, drop=round(R.D, 3), dur=round(R.dur, 2), voice=R.engine, levels=lv, src=S['src'])), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, '%.1f s, drawn in %.0f s' % (R.dur, time.time() - t0))


if __name__ == '__main__': main()
