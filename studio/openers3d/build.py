#!/usr/bin/env python3
"""Draws an opener's clip and packs it: python studio/openers3d/build.py NAME [--size 70] [--samples 28] [--out DIR] (needs bpy; CQ_BPY: another Python that has it).

DIR/NAME/ gets a.mp4 (the set), m.mp4 (where the film shows), d.mp4 (what flies on: colour times alpha on the left, alpha on the right) and clip.json."""
import json, glob, os, re, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))


def spec(name):
    with open(os.path.join(HERE, 'scenes', name + '.py')) as fh: s = fh.read()
    names, vals = re.search(r'^PRE, TAIL, DEBRIS, SHUTTER = (.*)$', s, re.M).group(0).split(' = '); return dict(zip(('pre', 'tail', 'debris'), (int(x) for x in vals.split(', ')[:3])))


def pack(frames, out, crf):
    h, w = frames[0].shape[:2]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (w, h), '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', str(crf), '-preset', 'slow', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('pack failed')


def even(a): return a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2]


def main():
    a = sys.argv; name = a[1]; arg = lambda k, d: a[a.index(k) + 1] if k in a else d; S = spec(name); work = arg('--work', tempfile.mkdtemp(prefix='opener3d-')); out = os.path.join(arg('--out', os.path.join(HERE, 'clips')), name); os.makedirs(out, exist_ok=True)
    if '--packonly' not in a: subprocess.run([os.environ.get('CQ_BPY') or sys.executable, '-W', 'ignore', os.path.join(HERE, 'set3d.py'), name, work, '--size', arg('--size', '70'), '--samples', arg('--samples', '28')], check=True)
    rd = lambda n, k, how=1: cv2.imread(os.path.join(work, '%s_%03d.png' % (n, k)), how); N = S['pre'] + S['tail']
    pack([even(rd('a', k)) for k in range(N)], os.path.join(out, 'a.mp4'), 14)
    m = [even(cv2.imread(p)) for p in sorted(glob.glob(os.path.join(work, 'm_*.png')))]
    if m: pack(m, os.path.join(out, 'm.mp4'), 12)
    d = []
    for k in range(S['pre'], S['pre'] + S['debris']): x = even(rd('d', k, -1)); al = np.repeat(x[..., 3:], 3, 2); d.append(np.hstack([(x[..., :3].astype(np.float32) * al / 255 + .5).astype(np.uint8), al]))
    if d: pack(d, os.path.join(out, 'd.mp4'), 14)
    c = dict(S); q = {}
    for p in glob.glob(os.path.join(work, 'geo_*.json')): q.update(json.load(open(p)))
    if q: c['quads'] = [q[str(k)] for k in range(N)]
    if os.path.exists(os.path.join(work, 'hit.json')): c['hit'] = json.load(open(os.path.join(work, 'hit.json')))
    with open(os.path.join(out, 'clip.json'), 'w') as fh: json.dump(c, fh, separators=(',', ':'))
    print('packed', out, {f: os.path.getsize(os.path.join(out, f)) for f in sorted(os.listdir(out))})


if __name__ == '__main__': main()
