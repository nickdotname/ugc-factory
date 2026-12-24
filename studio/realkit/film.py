"""What the two photographed formats share on our side of Blender: asking it for shots, and the finishing (scale, grain, words)."""
import json, os, shutil, subprocess, sys, tempfile, importlib.util
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); W, H = 1080, 1920


class Film:
    """Blender's pictures by name. The job and its shots go to one Blender process; pictures are kept in CQ_SHOTS (or a temp folder) and
    a shot already there is not taken again. CQ_BPY: another Python that has bpy."""
    def __init__(self, scene, job, shots):
        keep = os.environ.get('CQ_SHOTS'); self.dir = keep or tempfile.mkdtemp(prefix='realkit_'); os.makedirs(self.dir, exist_ok=True); self.temp = not keep; self.cache = {}
        if os.environ.get('CQ_DRAFT'): shots = [(*s[:-2], 50 if s[-2] == 100 else 34, 6) for s in shots]      # a quick look at the plan: small and rough
        todo = [s for s in shots if not os.path.exists(self.path(s[0]))]; self.seconds = 0.0
        if todo:
            py = os.environ.get('CQ_BPY') or sys.executable
            if py == sys.executable and importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
            p = os.path.join(self.dir, 'job.json')
            with open(p, 'w') as fh: json.dump(dict(job, out=self.dir, shots=todo), fh)
            with subprocess.Popen([py, os.path.join(HERE, scene), p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as q:
                tail = []
                for ln in q.stdout:
                    tail = (tail + [ln])[-30:]
                    if ln.startswith('total'): self.seconds = float(ln.split()[1]); print('blender: ' + ln.strip(), flush=True)
            if q.returncode or any(not os.path.exists(self.path(s[0])) for s in todo): print(''.join(tail)); sys.exit('realkit: Blender failed')

    def path(self, name): return os.path.join(self.dir, name + '.png')

    def raw(self, name):
        if name not in self.cache:
            if len(self.cache) > 24: self.cache.pop(next(iter(self.cache)))
            self.cache[name] = cv2.imread(self.path(name))[..., ::-1]
        return self.cache[name]

    def __getitem__(self, name):
        a = self.raw(name); return a if a.shape[1] == W else crisp(cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC))

    def __del__(self):
        if getattr(self, 'temp', False): shutil.rmtree(self.dir, ignore_errors=True)


def crisp(a, k=.55): return cv2.addWeighted(a, 1 + k, cv2.GaussianBlur(a, (0, 0), 1.3), -k, 0)


_G = {}


def breathe(img, i, n, kick=0.0, zoom=.022):
    """The camera is held by someone: it leans in a little and back over the video (closed at the ends), a hair on the kick; film grain."""
    u = i / n; z = 1.012 + zoom * .5 * (1 - np.cos(2 * np.pi * u)) + .004 * float(kick); dx, dy = 3.2 * np.sin(2 * np.pi * 2 * u), 2.4 * np.sin(2 * np.pi * 3 * u)
    M = np.float32([[z, 0, W / 2 * (1 - z) + dx], [0, z, H / 2 * (1 - z) + dy]]); o = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if 'g' not in _G: g = np.random.default_rng(3).standard_normal((H + 64, W + 64)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .8); _G['g'] = np.round(g / g.std() * 2.6).astype(np.int16)
    r = np.random.default_rng(i // 2); y, x = r.integers(0, 64, 2); g = _G['g'][y:y + H, x:x + W, None]; return np.clip(o.astype(np.int16) + g, 0, 255).astype(np.uint8)


def font(name, size, wght=None):
    if (name, size, wght) not in _G:
        f = ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)
        if wght:
            try: ax = f.get_variation_axes(); f.set_variation_by_axes([wght if b'eight' in (a['name'] if isinstance(a['name'], bytes) else a['name'].encode()) else a['default'] for a in ax])
            except Exception: pass
        _G[name, size, wght] = f
    return _G[name, size, wght]


def words(img, lines, credit, alpha=1.0, y=232, size=74, arrow=None, cy=1500):
    """One or two short lines, white with a soft shadow, and the song small at the foot."""
    lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); f = font('Montserrat-ExtraBold.ttf', size)
    while max(f.getlength(t) for t in lines) > 940: size -= 2; f = font('Montserrat-ExtraBold.ttf', size)
    for k, t in enumerate(lines): d.text((W / 2, y + k * size * 1.2), t, font=f, fill=int(255 * alpha), anchor='mm')
    if credit: d.text((W / 2, cy), credit, font=font('DejaVuSansMono-Bold.ttf', 26), fill=235, anchor='mm')
    m = np.asarray(lay, np.float32) / 255; o = img.astype(np.float32)
    for a, b in ((max(0, y - 110), min(H, int(y + len(lines) * size * 1.2 + 60))), (cy - 60, cy + 60)):
        s = np.clip(cv2.GaussianBlur(m[a:b], (0, 0), 11) * 1.5, 0, 1) * .62 + cv2.GaussianBlur(m[a:b], (0, 0), 2.5) * .25; o[a:b] = o[a:b] * (1 - np.clip(s, 0, .85))[..., None]; o[a:b] = o[a:b] * (1 - m[a:b, :, None]) + np.array([255, 252, 246], np.float32) * m[a:b, :, None]
    return o.astype(np.uint8)
