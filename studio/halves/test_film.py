"""The rough test: python studio/halves/test_film.py OUT.mp4 [WIDTH] [PASSES] [SECONDS]; words over it as in the film. No song: only for looking."""
import os, subprocess, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import inside_video as T
from halves import story, draw


def size(x):
    for u, f, least in (('cm', 1e-2, .95), ('mm', 1e-3, .0995), ('µm', 1e-6, .95), ('nm', 1e-9, 0)):
        if x >= f * least: v = x / f; return ('%.0f' % v if v >= 9.95 else '%.1f' % v if v >= .95 else '%.2f' % v) + ' ' + u


def words(im, film, t):
    x = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_CUBIC).astype(np.float32); n = film.level(t); last = film.cut[n - 1] if n else -9.
    def lay(s, y, z=1.):
        if abs(z - 1) > 1e-3: s = cv2.warpAffine(s, np.float32([[z, 0, 540 * (1 - z)], [0, z, s.shape[0] / 2 * (1 - z)]]), (1080, s.shape[0]), flags=cv2.INTER_LINEAR)
        x[y:y + s.shape[0]] = x[y:y + s.shape[0]] * (1 - s[..., 3:]) + s[..., :3]
    for q in T.text([[str(n)]], 170, h=190): lay(q[0], 105, 1 + .14 * max(0, 1 - (t - last) / .14) ** 2)
    for q in T.text([['cut' if n == 1 else 'cuts']], 44, h=60): lay(q[0], 282)
    for q in T.text([size(film.size(t)).split()], 74, (255, 224, 70), h=96): lay(q[0], 338)
    if t < 3.1:
        for q in T.text([["What's", 'really'], ['inside', 'ice', 'cream?']], 92, h=230): lay(q[0], 440)
    a, b = (['strawberry', 'ice', 'cream'], ['fruit,', 'cream,', 'sugar']) if t < film.cut[story.BUBBLES - 1] else (['half', 'of', 'it', 'is', 'air'], ['the', 'holes', 'are', 'bubbles,', 'whipped', 'in'])
    tb = film.cut[story.BUBBLES - 1]; f = 1. if t < tb else min(1., (t - tb) / .12)
    if t > 3.3:
        for q in T.text([a], 72, h=96, shade=100): lay(q[0] * f, 1405)
        for q in T.text([b], 42, h=60, shade=100): lay(q[0] * f, 1500)
    return np.clip(x, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    out = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 540; n = int(sys.argv[3]) if len(sys.argv) > 3 else 12; dur = float(sys.argv[4]) if len(sys.argv) > 4 else 8.; H = W * 16 // 9; f = story.Film(dur); w = draw.World(W, H); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(f.N): p.stdin.write(cv2.resize(words(w.draw(f, i / 30, n), f, i / 30), (W, H), interpolation=cv2.INTER_AREA).tobytes())
    p.stdin.close(); p.wait()
