"""Every plate the works need (GitHub Actions; ~5 minutes each on 4 cores): plates/<work>.jpg and, for each room, <room>_black / _white.jpg
(the strip the jars stand in).   python studio/madeof/plates.py OUT_DIR [SHARD OF]"""
import json, os, subprocess, sys
import cv2
D = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; sh, of = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (0, 1); os.makedirs(out, exist_ok=True)
with open(os.path.join(D, 'works.json'), encoding='utf-8') as f: W = json.load(f)['works']
jobs = [(r + '_' + p, r, 1.26, p) for r in ('morning', 'evening', 'studio') for p in ('black', 'white')]
for w in W: h, x = cv2.imread(os.path.join(D, 'scans', w['key'] + '.jpg')).shape[:2]; jobs.append((w['key'], w['room'], x / h, 'room'))
for n, r, a, p in jobs[sh::of]:
    t = os.path.join(out, n + '.png'); subprocess.run([sys.executable, os.path.join(D, 'plate.py'), t, r, '%.5f' % a, p, '1.5', '56'], check=True, stdout=subprocess.DEVNULL)
    im = cv2.imread(t, cv2.IMREAD_COLOR); os.remove(t)
    if p != 'room': im = im[1500:2460]
    cv2.imwrite(os.path.join(out, n + '.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 93]); print('plate', n, im.shape, flush=True)
