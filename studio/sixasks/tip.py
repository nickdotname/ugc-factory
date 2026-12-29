#!/usr/bin/env python3
"""One ask, before and after: 7 seconds of the pizza street, the change on the song's hit (tips.json). tip.py NAME,NAME PARTS OUT"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import film as Fm, lens
T = json.load(open(H + '/tips.json')); FPS = 30; SW = 14
for name in sys.argv[1].split(','):
    t = T[name]; a, m, b = t['frames']; P, O = sys.argv[2:4]; os.makedirs(O, exist_ok=True); g = lambda i, v: cv2.imread('%s/f_%05d_%d.jpg' % (P, i, v))[..., ::-1].astype(np.float32) / 255
    h, w = g(a, t['old']).shape[:2]; k = w / 1080; n = b - a
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(FPS), '-i', '-', '-ss', str(t['at']), '-t', str(n / FPS), '-i', '%s/../songs/%s/master.ogg' % (H, t['song']), '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-maxrate', '20M', '-bufsize', '30M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.05' % (n / FPS - .05), '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', '-movflags', '+faststart', '%s/%s.mp4' % (O, name)], stdin=subprocess.PIPE)
    for i in range(a, b):
        gr = lambda x, v: lens.grain(x, i, k) if v == 6 else x
        x = gr(g(i, t['new']), t['new']) if i >= m else g(i, t['old'])
        if m <= i < m + SW:
            old = g(i, t['old']); u = (i - m + 1) / SW; u = u * u * (3 - 2 * u); X = -40 * k + (w + 80 * k) * u; q = np.arange(w)[None, :, None]; c = np.clip(X - q, 0, 1); x = x * c + old * (1 - c); d = np.abs(q - X) / k; x = x + np.exp(-(d / 4.5) ** 2) * 1.2 + np.exp(-d / 26) * .30
        im = Image.fromarray(np.rint(np.clip(x, 0, 1) * 255).astype(np.uint8)); s = (i - m) / FPS
        if i < m: Fm.text(im, (540, 420), t['top'], 70, k); Fm.text(im, (540, 520), t['ask'][0], 70, k, Fm.YEL, alpha=min(1, max(0, (i - a - 24) / 5)))
        else:
            Fm.text(im, (540, 400), t['ask'][1], 58, k, Fm.YEL)
            for j, l in enumerate(t['say']): Fm.text(im, (540, 500 + 92 * j), l, 74, k, alpha=min(1, max(0, (s - .25 - .55 * j) / .15)))
            Fm.text(im, (540, 1440), 'comment PIZZA for all 6 prompts', 46, k, alpha=min(1, max(0, (s - 2.6) / .2)), font='Inter-SemiBold.otf')
        Fm.text(im, (540, 1520), t['name'] + ' \u00b7 @close__quarters', 34, k, alpha=.85, font='Inter-SemiBold.otf')
        p.stdin.write(np.asarray(im).tobytes())
    p.stdin.close(); assert p.wait() == 0; print('@', name, 'done')
