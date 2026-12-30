#!/usr/bin/env python3
"""@ascii.terminal.dreams, style `lyricpic` (2026-12-30, Dylan: "what if the image gets made up of the lyrics?"): Myth of Sisyphus.
Each word pops up as it is sung, breaks into its own letters and flies into place, until the letters are a man pushing a boulder up a
hill. On "Rolling" the boulder gets away and he runs after it, all of it still made of the words, with the code that moves it underneath (the page always shows its code). The record plays whole.

    python studio/lyricpic_video.py studio/songs/myth-of-sisyphus SEED OUT.mp4 [--frames sec,sec]"""
import json, math, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sisyphus_code as SC                                                 # the panel under the picture shows this file, and this file is what moves the picture
W, H, FPS = 1080, 1920, 30; CW, CH = 13, 21; X0, Y0, COLS, ROWS = 20, 398, 80, 39; T0, T1, ROLL = 55.86, 70.12, 65.01; R = 200; SL = .40; PY = 1216
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'; COL = np.array([(0, 0, 0), (96, 226, 160), (240, 246, 255), (255, 176, 74), (120, 130, 220)], 'f4')      # ground, man, boulder, sky
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1., max(0., u)))


class Film:
    def __init__(s, d, seed):
        s.d = d; s.rg = np.random.default_rng(seed)
        with open(os.path.join(d, 'lines.json')) as f: L = json.load(f)
        clean = lambda w: re.sub('(?i)fuck', 'F***', w).upper().strip(',."'); s.words = [(clean(w), t) for _, l in L for w, t in l if T0 <= t < T1 - .15]; s.n = int((T1 - T0) * FPS); s.f = ImageFont.truetype(FONT, 21); s.at = {}
        with open(SC.__file__) as f: s.code = f.read().split('\n')
        txt = ' '.join(w for w, t in s.words if t < ROLL) + ' '; s.T = np.array([[txt[(r * 37 + c) % len(txt)] for c in range(400)] for r in range(200)])
        s.cx, s.cy = np.meshgrid(X0 + (np.arange(COLS) + .5) * CW, Y0 + (np.arange(ROWS) + .5) * CH); s.stars = s.rg.random((ROWS, COLS)) < .035
        k, b, _ = s.scene(0.); s.pre = [w for w in s.words if w[1] < ROLL - .35]; m = len(s.pre); q = s.rg.random((ROWS, COLS)); part = {1: (0, .2), 2: (.12, .34), 3: (.33, .66), 4: (.4, 1.)}; s.wi = np.zeros((ROWS, COLS), int)      # the hill first, then him, then "boulder"
        for z, (a, e) in part.items(): s.wi[k == z] = np.clip((a + (e - a) * q[k == z]) * m, 0, m - 1).astype(int)
        s.d0 = s.rg.uniform(.10, .34, (ROWS, COLS)); s.src = np.zeros((ROWS, COLS, 2)); s.big = [s.word(w) for w, _ in s.words]
        for i in range(m):
            a = np.argwhere(s.big[i][0] > 128); u = np.argwhere(s.wi == i)
            if len(u): p = a[s.rg.integers(0, len(a), len(u))]; o = s.big[i][1]; s.src[u[:, 0], u[:, 1]] = np.stack([p[:, 1] + o[0], p[:, 0] + o[1]], 1)

    def word(s, w):
        z = min(170, int(900 / (len(w) * .6))); f = ImageFont.truetype(FONT, z); x0, y0, x1, y1 = f.getbbox(w); im = Image.new('L', (x1 - x0 + 4, y1 - y0 + 4)); ImageDraw.Draw(im).text((2 - x0, 2 - y0), w, font=f, fill=255); return np.array(im), (510 - im.width // 2, 308 - im.height // 2)

    def glyph(s, ch):
        if ch not in s.at: im = Image.new('L', (CW + 2, CH + 5)); ImageDraw.Draw(im).text((1, 0), ch, font=s.f, fill=255); s.at[ch] = np.array(im, 'f4') / 255
        return s.at[ch]

    def limb(s, m, sh, a, b, r):
        a, b = np.array(a, float), np.array(b, float); v = b - a; u = np.clip(((s.cx - a[0]) * v[0] + (s.cy - a[1]) * v[1]) / (v @ v + 1e-6), 0, 1); d = np.hypot(s.cx - a[0] - u * v[0], s.cy - a[1] - u * v[1]); r = r * 1.22; q = d < r; m |= q; sh[q] = np.maximum(sh[q], 1.08 - .5 * (d[q] / r) ** 2)

    def man(s, t, gy):
        m = np.zeros((ROWS, COLS), bool); sh = np.zeros((ROWS, COLS)); J = lambda a, l, g: (a[0] + l * math.sin(g), a[1] + l * math.cos(g)); r = t - (ROLL - T0)
        if r < 0:                                                               # pushing: a slow, heavy step
            p = t * 2.1; push = SC.push(t); hip = (262 + push * .6, gy(262) - 176); neck = (352 + push, hip[1] - 128)
            for k in (0, math.pi): g = .55 * math.sin(p + k); knee = J(hip, 92, .35 + g * .5); f = knee[0] - 62 + 34 * math.sin(p + k), 0; f = (f[0], gy(f[0]) - 12); s.limb(m, sh, hip, knee, 25); s.limb(m, sh, knee, f, 20); s.limb(m, sh, f, (f[0] + 34, gy(f[0] + 34) - 12), 13)
            for dy in (-34, 34): el = (404 + push, neck[1] + 44 + dy * .4); s.limb(m, sh, (neck[0], neck[1] + 14), el, 18); s.limb(m, sh, el, (462 + push * .4, neck[1] + 34 + dy), 15)
            s.limb(m, sh, hip, neck, 31); s.limb(m, sh, (neck[0] + 34, neck[1] - 78), (neck[0] + 38, neck[1] - 82), 35); return m, sh
        u = min(1., r / .95); x = 262 + (800 - 262) * ease(u); lift = 90 * math.sin(math.pi * u) if u < 1 else 0; p = r * 13; bob = 12 * abs(math.sin(p)) if u >= 1 else 0; hip = (x, gy(x) - 172 - lift - bob); neck = (x - (52 if u >= 1 else 10), hip[1] - 132)
        for k in (0, math.pi):
            g = math.sin(p + k) if u >= 1 else .9 * (1 if k else -1); knee = J(hip, 90, -.25 - .85 * g); f = J(knee, 88, -.1 - .85 * g + .95 * max(0, math.cos(p + k) if u >= 1 else .7)); s.limb(m, sh, hip, knee, 25); s.limb(m, sh, knee, f, 19); s.limb(m, sh, f, (f[0] - 30, f[1] + 4), 13)
            a = -.2 + 1.0 * g if u >= 1 else 1.9 * (1 if k else -1); el = J((neck[0], neck[1] + 12), 66, a); h = J(el, 62, a - 1.0 if u >= 1 else a); s.limb(m, sh, (neck[0], neck[1] + 12), el, 18); s.limb(m, sh, el, h, 15)
        s.limb(m, sh, hip, neck, 31); s.limb(m, sh, (neck[0] - 24, neck[1] - 80), (neck[0] - 27, neck[1] - 82), 35); return m, sh

    def scene(s, t):
        """For every letter cell at t seconds: what it is part of, how bright, and which letter of the words stands in it."""
        r = t - (ROLL - T0); go = max(0., r); base = 1108 - 60 * ease(go / 1.2); gy = lambda x: SC.hill(x, base); trav = SC.roll(go); k = np.zeros((ROWS, COLS), int); b = np.zeros((ROWS, COLS)); rr, cc = np.mgrid[0:ROWS, 0:COLS]
        ox, oy = trav, -trav * SL; ch = s.T[(rr - int(round(oy / CH))) % 200, (cc - int(round(ox / CW))) % 400]; far = np.roll(s.stars, int(trav * .12 / CW), 1); k[far] = 4; b[far] = .5
        g = s.cy - gy(s.cx); q = g > -4; k[q] = 1; edge = np.clip(1 - g / 420, 0, 1); b[q] = (.22 + .55 * edge ** 1.6)[q]; b[q & (g < 24)] = 1.; b[g > 400] = 0; k[g > 400] = 0
        bump = np.sin((s.cx - ox) / 47.) + np.sin((s.cx - ox) / 19. + 1); b[q & (g > 24)] *= (.86 + .1 * bump)[q & (g > 24)]
        bx = 662 - 300 * ease(go / 1.1) + (3 * math.sin(t * 4.2) if go <= 0 else 0) - (10 * math.sin(min(1, max(0, r + .5) / .5) * math.pi) if r < 0 else 0); hop = 34 * abs(math.sin(go * 5.2)) if go > .5 else 0; by = gy(bx) - R * math.hypot(1, SL) - hop; dx, dy = (s.cx - bx) / R, (s.cy - by) / R; d2 = dx * dx + dy * dy; o = d2 < 1; k[o] = 3
        an = (trav / R) if go > 0 else -.12 * math.sin(t * 2.1); light, cr, lx, ly = SC.boulder(dx, dy, an); rock = .12 * np.sin(7 * lx + 3 * ly) * np.sin(6 * ly - 2 * lx + 1) + .10 * np.sin(13 * lx + 1) * np.sin(11 * ly); b[o] = np.clip(.20 + .82 * np.clip(light, 0, 1) + rock * 1.3, .13, 1.1)[o]
        b[o & cr] = .1; ch = np.where(o, s.T[np.round((ly + 2) * R / CH).astype(int) % 200, np.round((lx + 2) * R / CW).astype(int) % 400], ch)
        m, sh = s.man(t, gy); m = m & ~o if 0 < go < 1.2 else m; k[m] = 2; b[m] = sh[m]; return k, b, ch

    def panel(s, im, t, word, q):
        """The code, in an editor under the picture: the word being sung at the top, then the function at work, its lines lit one by one."""
        d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 27); d.rectangle((0, PY, W, H), fill=(15, 19, 29)); d.line((0, PY, W, PY), fill=(52, 60, 82), width=2); fit = lambda n: 24 + n * 16.25
        d.text((24, PY + 30), 'Myth of Sisyphus · Close Quarters', font=ImageFont.truetype(FONT, 25), fill=(178, 186, 208), anchor='lm')
        d.text((24, PY + 72), '>>> sing(', font=f, fill=(150, 160, 185), anchor='lm'); d.text((fit(9), PY + 72), '"%s"' % word, font=f, fill=(255, 176, 74), anchor='lm'); d.text((fit(11 + len(word)), PY + 72), ')', font=f, fill=(150, 160, 185), anchor='lm')
        at = {n: next(k for k, l in enumerate(s.code) if l.startswith('def ' + n)) for n in ('fly', 'push', 'roll', 'boulder')}; r = t - (ROLL - T0); steps = [(0, at['fly']), (6.4, at['push']), (ROLL - T0, at['roll']), (ROLL - T0 + 2.2, at['boulder'])]
        k = max(i for i, (a, _) in enumerate(steps) if t >= a); a, l0 = steps[k]; prev = steps[k - 1][1] if k else l0; top = prev + (l0 - prev) * ease((t - a) / .3); end = next((i for i in range(l0 + 1, len(s.code)) if not s.code[i].strip()), len(s.code)); body = [i for i in range(l0, end) if s.code[i].strip() and not s.code[i].strip().startswith('#')]; hot = body[int((t - a) * 5) % len(body)]
        for i, line in enumerate(s.code):
            y = PY + 118 + (i - top) * 37
            if y < PY + 100 or y > H + 20: continue
            if i == hot: d.rectangle((0, y - 18, W, y + 18), fill=(36, 48, 74))
            x = 0
            for w in re.findall(r'#.*|"[^"]*"|\w+|\s+|[^\w\s]', line):
                c = (112, 128, 158) if w[0] == '#' else (255, 176, 74) if w[0] == '"' else (255, 124, 150) if w in ('def', 'return', 'if') else (120, 200, 255) if w in ('sin', 'cos', 'pi', 'sqrt', 'clip', 'min', 'abs') else (170, 236, 190) if w[0].isdigit() else (226, 232, 246); d.text((fit(x), y), w, font=f, fill=c, anchor='lm'); x += len(w)

    def frame(s, i):
        t = i / FPS; T = T0 + t; k, b, ch = s.scene(t); im = np.zeros((H, W), 'f4'); cl = np.zeros((H, W, 3), 'f4'); col = COL[k]; out = np.full((H, W, 3), (7, 9, 16), 'f4'); built = T >= ROLL - .02
        def blit(x, y, g, c):
            x, y = int(x), int(y); h, w = g.shape
            if 0 <= x < W - w and 0 <= y < H - h: a = out[y:y + h, x:x + w]; np.maximum(a, g[..., None] * c, out=a)
        for r, c in np.argwhere(k > 0):
            g = s.glyph(ch[r, c]) if ch[r, c] != ' ' else None; x, y = X0 + c * CW - 1, Y0 + r * CH; a = b[r, c]; cc = col[r, c]
            solid = built or T - s.pre[min(s.wi[r, c], len(s.pre) - 1)][1] - s.d0[r, c] >= .42
            if solid and k[r, c] in (2, 3): v = out[y:y + CH, x + 1:x + 1 + CW]; np.maximum(v, cc * a * .34, out=v)
            if g is None: continue
            if not built:
                wd = min(s.wi[r, c], len(s.pre) - 1); u = (T - s.pre[wd][1] - s.d0[r, c]) / .42
                if u < 1:
                    blit(x, y, s.glyph('.'), cc * .42 * min(1, a + .3))
                    if u <= 0: continue
                    e = ease(u); x, y = SC.fly(u, s.src[r, c], (x, y)); a = 1.; cc = cc * e + 255 * (1 - e)
                elif u < 1.6: a = max(a, 1.25 - .4 * (u - 1))
            blit(x, y, g, cc * min(1.15, a))
        j = max([q for q, (_, w) in enumerate(s.words) if w <= T + .02] or [0]); g, o = s.big[j]; q = T - s.words[j][1]; nx = s.words[j + 1][1] if j + 1 < len(s.words) else T1; fade = 1. if q < .5 else max(0., 1 - (q - .5) / .25); c = COL[3] if q < .1 else COL[2]
        if fade > 0: blit(o[0], o[1] - int(14 * math.exp(-q * 18)), g.astype('f4') / 255, c * fade)
        out = np.minimum(out, 255); sm = Image.fromarray(out.astype(np.uint8));
        gl = cv2.resize(cv2.GaussianBlur(cv2.resize(out, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4), (W, H)); im = Image.fromarray(np.clip(out + gl * .35, 0, 255).astype(np.uint8)); s.panel(im, t, s.words[j][0], q); return np.array(im)


if __name__ == '__main__':
    F = Film(sys.argv[1], int(sys.argv[2])); out = sys.argv[3]
    if '--frames' in sys.argv: Image.fromarray(np.hstack([np.array(Image.fromarray(F.frame(int(float(x) * FPS))).resize((432, 768), Image.LANCZOS)) for x in sys.argv[-1].split(',')])).save(out); print(' '.join(w for w, _ in F.words)); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-ss', str(T0), '-t', '%.4f' % (F.n / FPS), '-i', os.path.join(F.d, 'master.ogg'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '18M', '-bufsize', '36M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'volume=-1dB,afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.25' % (F.n / FPS - .25), '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(F.n): p.stdin.write(F.frame(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
