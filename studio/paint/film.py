"""Paint an episode (2026-12-21): the filmed acts -> brush strokes (brush.c), the drawings over them (inserts.py), the subtitles and
the end card on top (drawn here, after the paint, so the words stay sharp) -> one silent H.264 file.

    film(acts, out, lines, inserts, end, total, title, credit, tint)
acts: [(mp4, place)], filmed back to back. A machine without a C compiler gets the frames as filmed, unpainted (it says so)."""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
# what each place's shadows are painted with: two colours (there is no black in these), and how far the mids are lifted
SHADE = {'room': ((84, 30, 96), (22, 84, 100)), 'forest': ((38, 44, 128), (18, 116, 92)), 'desert': ((118, 40, 92), (44, 44, 128)), 'rooftop': ((64, 32, 128), (20, 76, 136)),
         'lake': ((24, 60, 130), (20, 118, 116)), 'cave': ((76, 32, 128), (18, 86, 128)), 'beach': ((26, 64, 134), (64, 42, 126)), 'space': ((72, 32, 136), (24, 62, 148)), 'doors': ((112, 44, 112), (52, 56, 132)),
         'hole': ((96, 40, 84), (30, 52, 124)), 'table': ((116, 48, 72), (44, 52, 124)), 'lilliput': ((40, 62, 132), (26, 108, 108))}
LIFT = .7


def brush_bin():
    """Compile brush.c once per machine -> the program, or None without a compiler."""
    out = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'cq-brush-%d' % int(os.path.getmtime(os.path.join(HERE, 'brush.c'))))
    if os.path.exists(out): return out
    tmp = '%s.%d' % (out, os.getpid())
    for cc in ('gcc', 'cc', 'clang'):
        try: r = subprocess.run([cc, '-O3', '-march=native', '-ffast-math', '-o', tmp, os.path.join(HERE, 'brush.c'), '-lm'], capture_output=True, text=True)
        except OSError: continue
        if r.returncode == 0: os.replace(tmp, out); return out
        print('brush.c:', r.stderr[-300:], file=sys.stderr)
    return None


def brush_args(place, seed=1, strength=1.0):
    a, b = SHADE.get(place, SHADE['forest'])
    return [str(W), str(H), '%g' % strength, str(seed), ','.join(map(str, a + b)), '%g' % LIFT]


def ttf(name):
    """A page font (woff2 in the animation kit) as a ttf PIL can open; Poppins Bold from the repo when it can't be read."""
    from fontTools.ttLib import TTFont
    out = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'cq-%s.ttf' % name)
    if not os.path.exists(out):
        with TTFont(os.path.join(HERE, '..', 'animkit', 'kit', 'fonts', name + '.woff2')) as f: f.flavor = None; f.save(out + '.%d' % os.getpid())
        os.replace(out + '.%d' % os.getpid(), out)
    return out


class Words:
    """Subtitles and the end card as premultiplied layers: the duo in white Poppins, the spirit in italic serif in its own light."""
    def __init__(self, tint):
        from PIL import ImageFont
        fb = os.path.join(HERE, '..', '..', 'fonts', 'Poppins-Bold.ttf')
        try: self.serif, self.sans = ttf('Newsreader-500-normal'), ttf('poppins-latin-600-normal')
        except Exception as exc:                                              # no brotli: the repo's own Poppins for both
            print('film: subtitle fonts (%s), using Poppins Bold' % exc, file=sys.stderr); self.serif = self.sans = fb
        self.f = lambda p, s: ImageFont.truetype(p, s); self.tint = tint; self.memo = {}

    def layer(self, text, who):
        """-> (alpha float h x w x 1, colour rgb float, y0) for one phrase."""
        if (text, who) in self.memo: return self.memo[(text, who)]
        import numpy as np
        from PIL import Image, ImageDraw, ImageFilter
        sp = who == 'SPIRIT'; size = 66 if sp else 54; f = self.f(self.serif if sp else self.sans, size); lines, cur = [], ''
        for w in text.split():
            t = (cur + ' ' + w).strip()
            if cur and f.getlength(t) > 800: lines.append(cur); cur = w
            else: cur = t
        lines.append(cur); lh = round(size * 1.2); h = lh * len(lines) + 80; m = Image.new('L', (W, h), 0); d = ImageDraw.Draw(m)
        for i, l in enumerate(lines): d.text(((W - f.getlength(l)) / 2, 34 + i * lh), l, font=f, fill=255)
        if sp: m = m.transform(m.size, Image.AFFINE, (1, .2, -.2 * h / 2, 0, 1, 0), Image.BICUBIC)      # the serif leans: our font has no italic
        sh = np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255 * .95
        # a soft dark band behind the words: over the black hole's white disc the thin serif could not be read (2026-12-21)
        sh = np.maximum(sh, np.minimum(1, np.asarray(m.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(20)), np.float32) / 255 * 1.5) * .72)
        a = np.asarray(m, np.float32) / 255; c = np.array(self.tint if sp else (255, 255, 255), np.float32)
        alpha = np.maximum(a, sh)[..., None]; rgb = a[..., None] * c
        self.memo[(text, who)] = (alpha, rgb, 1395 - h); return self.memo[(text, who)]

    def put(self, fr, text, who, k):
        import numpy as np
        a, c, y = self.layer(text, who); z = fr[y:y + a.shape[0]].astype(np.float32); fr[y:y + a.shape[0]] = np.clip(z * (1 - a * k) + c * k, 0, 255).astype(np.uint8)

    def end(self, fr, title, credit, k):
        import cv2
        import numpy as np
        from PIL import Image, ImageDraw
        if not hasattr(self, 'card'):
            m = Image.new('RGB', (W, 260), 0); d = ImageDraw.Draw(m); s = 84
            while self.f(self.serif, s).getlength(title) > 900: s -= 2
            f = self.f(self.serif, s); d.text(((W - f.getlength(title)) / 2, 20), title, font=f, fill=(255, 255, 255)); g = self.f(self.sans, 38); d.text(((W - g.getlength(credit)) / 2, 165), credit, font=g, fill=tuple(self.tint)); self.card = np.asarray(m)
        cv2.addWeighted(fr, 1 - .72 * k, np.full_like(fr, (12, 8, 40)), .72 * k, 0, dst=fr); fr[800:1060] = cv2.add(fr[800:1060], cv2.convertScaleAbs(self.card, alpha=k))


def sub_at(lines, t):
    for l in lines:
        for s in l['subs']:
            if s['t0'] <= t < s['t1']: return s['text'].lstrip('.').strip() or s['text'], l['who'], min(1, (t - s['t0']) / .08 + .35, (s['t1'] - t) / .1 + .2)
    return None


def film(acts, out, lines, inserts, end, total, title, credit, tint, seed=1, crf=19):
    import cv2
    import numpy as np
    from paint import inserts as I
    brush = brush_bin(); words = Words(tint); n, size, total_f = 0, W * H * 3, round(total * FPS)
    if not brush: print('film: no C compiler, the frames go out unpainted', file=sys.stderr)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', str(crf), '-preset', 'veryfast',
                            '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i, (mp4, place) in enumerate(acts):
        dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', mp4, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-'], stdout=subprocess.PIPE)
        src = subprocess.Popen([brush] + brush_args(place, seed + i), stdin=dec.stdout, stdout=subprocess.PIPE) if brush else dec
        if brush: dec.stdout.close()
        while n < total_f:
            b = src.stdout.read(size)
            if len(b) < size: break
            fr = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(); t = n / FPS
            for a, z, name in inserts:
                if a <= t < z: fr = I.over(fr, name, (t - a) / (z - a), t - a, I.ease(0, .35, t - a) * (1 - I.ease(z - a - .3, z - a, t - a)))
            s = sub_at(lines, t)
            if s and t < end: words.put(fr, *s)
            if t >= end: words.end(fr, title, credit, I.ease(0, .5, t - end) * (1 if total - t > .3 else max(0.0, (total - t) / .3)))
            enc.stdin.write(fr.tobytes()); n += 1
        src.stdout.close(); src.wait(); dec.wait()
    enc.stdin.close(); enc.wait()
    if enc.returncode or n < total_f - 6: raise RuntimeError('film: %d of %d frames, encoder %s' % (n, total_f, enc.returncode))
    return n
