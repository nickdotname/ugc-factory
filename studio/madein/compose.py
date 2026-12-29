#!/usr/bin/env python3
"""Type and sound for a `made` film, over the pictures of film.py. No Blender here: a label can be reworded without drawing again.

    python studio/madein/compose.py PLACE FRAMES_DIR SONG.ogg OUT.mp4            FRAMES_DIR: 00000.png ...
    python studio/madein/compose.py PLACE FRAMES_DIR - SHEET_DIR --stills 3,120  only the type, over single frames"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from madein.timeline import FPS, Film, ease

FONTS = os.path.join(HERE, '..', '..', 'fonts'); SR = 48000; WHITE, GOLD = (255, 255, 255, 255), (255, 208, 120, 255); BIG, SMALL = 'Montserrat-ExtraBold.ttf', 'Inter-Bold.otf'; PLATES = {}


def even(t, most=19):
    import textwrap
    n = len(textwrap.wrap(t, most)); return textwrap.wrap(t, next(k for k in range(6, 99) if len(textwrap.wrap(t, k)) <= n and max(map(len, textwrap.wrap(t, k))) <= k))


def plate(rows):
    """Rows of (text, font, size, colour), centred, with a soft dark edge. Kept, so that nothing shimmers from frame to frame."""
    if rows in PLATES: return PLATES[rows]
    F = [ImageFont.truetype(os.path.join(FONTS, f), z) for _t, f, z, _c in rows]; w = int(max(f.getlength(r[0]) for f, r in zip(F, rows))) + 120; h = int(sum(r[2] * 1.16 for r in rows)) + 100; sh, ink = Image.new('L', (w, h), 0), Image.new('RGBA', (w, h), (0, 0, 0, 0)); a, b = ImageDraw.Draw(sh), ImageDraw.Draw(ink); y = 40
    for f, (t, _f, z, c) in zip(F, rows): a.text((w / 2, y), t, font=f, fill=255, anchor='mt', stroke_width=5); b.text((w / 2, y), t, font=f, fill=c, anchor='mt'); y += z * 1.16
    s = np.asarray(sh.filter(ImageFilter.GaussianBlur(10))).astype('f4') / 255; s = np.clip(s * 1.45, 0, 1) * .72; q = np.asarray(ink).astype('f4') / 255; al = q[..., 3:] + s[..., None] * (1 - q[..., 3:]); PLATES[rows] = np.concatenate([q[..., :3] * q[..., 3:], al], -1); return PLATES[rows]


def put(img, p, x, y, alpha=1., scale=1.):
    """The plate's top middle at x, y (parts of a pixel count)."""
    import cv2
    if alpha <= .003: return
    H, W = img.shape[:2]; h, w = p.shape[:2]; M = np.array([[scale, 0, x - w * scale / 2], [0, scale, y - 40 * scale]], 'f4'); x0, y0 = max(0, int(M[0, 2]) - 2), max(0, int(M[1, 2]) - 2); x1, y1 = min(W, int(M[0, 2] + w * scale) + 3), min(H, int(M[1, 2] + h * scale) + 3)
    if x1 <= x0 or y1 <= y0: return
    M[0, 2] -= x0; M[1, 2] -= y0; q = cv2.warpAffine(p, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR) * alpha; img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - q[..., 3:]) + q[..., :3] * 255


def crisp(im, much=.55):
    """A light sharpening of the drawn picture, before the type goes on: the denoiser and the lens leave it a little soft. Held back at strong edges, so no halos."""
    import cv2
    d = im - cv2.GaussianBlur(im, (0, 0), .9); return np.clip(im + much * d / (1 + np.abs(d) / 14), 0, 255)


def width(p): return p.shape[1] - 120


def letter(F, img, t):
    S = F.S; n = len(F.items); gone = 1 - ease(t, F.cover - .60, F.cover - .46)
    lead = S.get('lead')                                                     # the hook in type; the solid letters end the sentence
    if lead:
        # there from frame 0, and already there under the paper when the film comes round: the paper goes over it, not under it
        u = t - F.dur if t >= F.cover else t; a = 1 - ease(u, F.H[0] - 1.50, F.H[0] - 1.25); N = S['name']; _x, y, z = F.project(t, (N['at'][0], N['at'][1] + 9.5, 7)); y = 250. + (float(np.clip(y - 108, 250, 900)) - 250.) * float(ease(u, .85, 1.75)) if z > 0 and u > .3 else 250.; p = plate(((lead, BIG, 76, WHITE),))
        if t < F.cover: put(img, p, 540, y, a)
        else: import cv2; m = np.clip((cv2.GaussianBlur(img.min(-1), (0, 0), 6) - 165) / 35, 0, 1)[..., None]; q = img.copy(); put(q, p, 540, y, a); img[:] = q * (1 - m) + img * m
    if t >= F.cover: return
    b = F.back(t)
    for k, it in enumerate(F.items):
        x = t - F.H[k]; nxt = F.H[k + 1] if k + 1 < n else F.wide; e = F.cam(t); d = np.array([e[0][0] - e[1][0], e[0][1] - e[1][1]]); d /= np.linalg.norm(d) + 1e-9; foot = np.array([*(F.stand[k] + d * .60 * it['size']), .4]); go = F.H[k] + F.stay(nxt - F.H[k]); slow = go + .30 * (t - go) if go < t < nxt else t; X, Y, z = F.project(slow, foot)      # when the camera leaves, the words follow slowly: they can be read to the end
        if 0 <= x and z > 0:
            a = ease(x, .0, .10) * (1 - ease(t, nxt - .26, nxt - .10)); s = 1 + .16 * max(0, 1 - x / .13) ** 2
            if a > 0: p = plate(tuple((r, BIG, 72, WHITE) for r in even(it['text'])) + (('%s  %s' % (it['town'], it['year']), SMALL, 50, GOLD),)); w = width(p) / 2 + 48; put(img, p, float(np.clip(X, w, 1080 - w)), float(np.clip(Y + 34, 900, 1500 - p.shape[0] + 100)), a, s)
        a = ease(b, .80, 1.) * gone * (1 - ease(t, F.tip - .42, F.tip - .30) if k == n - 1 else 1)
        if a > 0: p = plate(((it['town'], SMALL, 38, WHITE), (it['year'], SMALL, 38, GOLD))); q = it.get('nudge', (0, 0)); w = width(p) / 2 + 22; put(img, p, float(np.clip(X + q[0], w, 1080 - w)), Y + 6 + q[1], a)


def pcm(p, ss=0, d=None, ch=2): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.6f' % ss, *(['-t', '%.6f' % d] if d else []), '-i', p, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, ch).copy()


def sound(F, song, wav):
    """The song exactly as it is on the record, from start to end; the one spoken line on top of its near-silent opening, over before the drums."""
    import soundfile as sf
    n = int(round(F.dur * SR)); y = pcm(song, F.T0, F.dur + .05)[:n]; V = F.S.get('voice'); k = int(.004 * SR); y[:k] *= np.linspace(0, 1, k)[:, None]; y[-k:] *= np.linspace(1, 0, k)[:, None]
    if V:
        v = pcm(os.path.join(HERE, 'reads', V['file']), ch=1)[:, 0]; h = SR // 50; r = np.sqrt((v[:len(v) // h * h].reshape(-1, h) ** 2).mean(1)); v *= 10 ** (V.get('db', -17) / 20) / np.sqrt((r[r > r.max() * .2] ** 2).mean()); i = int(V['at'] * SR); v = v[:n - i]; y[i:i + len(v)] += v[:, None]
    print('peak %.3f' % np.abs(y).max()); sf.write(wav, np.clip(y, -1, 1), SR, subtype='FLOAT')


def main():
    import cv2
    a = sys.argv[1:]; F = Film(a[0]); read = lambda f: cv2.cvtColor(cv2.imread(os.path.join(a[1], '%05d.png' % f)), cv2.COLOR_BGR2RGB).astype('f4'); full = lambda im: im if im.shape[1] == 1080 else cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_CUBIC)      # (only drafts are drawn smaller)
    if '--stills' in a:
        os.makedirs(a[3], exist_ok=True)
        for f in [int(x) for x in a[a.index('--stills') + 1].split(',')]: im = crisp(full(read(f))); letter(F, im, f / FPS); Image.fromarray(np.clip(im + .5, 0, 255).astype('u1')).save(os.path.join(a[3], '%05d.png' % f))
        return
    miss = [f for f in range(F.n) if not os.path.exists(os.path.join(a[1], '%05d.png' % f))]
    if miss: sys.exit('frames missing: %s' % miss[:20])
    wav = a[3] + '.wav'; sound(F, a[2], wav); e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', wav, '-vf', 'scale=in_range=full:out_range=limited:out_color_matrix=bt709', '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-maxrate', '34M', '-bufsize', '68M', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', a[3]], stdin=subprocess.PIPE)
    for f in range(F.n): im = crisp(full(read(f))); letter(F, im, f / FPS); e.stdin.write(np.clip(im + .5, 0, 255).astype('u1').tobytes())
    e.stdin.close(); os.remove(wav) if not e.wait() else sys.exit('encode failed')


if __name__ == '__main__': main()
