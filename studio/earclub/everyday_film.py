"""The two everyday sights as films. python everyday_film.py beds|tiles PICS_DIR SONG_DIR OUT.mp4 [--sheet FRAMES OUT.jpg]
PICS_DIR holds what everyday.py drew. The song is the master as it is. What is laid over the pictures: words, and the piece that moves (cut out of the
picture itself; the blanket is only moved and turned, the grey only moved along the floor)."""
import glob, json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import everyday_plan as PL
from everyday_plan import ease, land, FPS, BEAT
W, H = 1080, 1920; HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, '..', '..', 'fonts', 'Poppins-Bold.ttf')
rgb = lambda p: cv2.imread(p)[..., ::-1].astype(np.float32)


def words(text, size, y, x=W / 2, stroke=7):
    k = Image.new('RGBA', (W, H), (24, 16, 20, 0)); d = ImageDraw.Draw(k); f = ImageFont.truetype(FONT, size)
    for i, l in enumerate(text.split('\n')): d.text((x, y + i * size * 1.16), l, font=f, fill='white', anchor='mm', stroke_width=stroke, stroke_fill=(24, 16, 20))
    b = k.getbbox(); return np.asarray(k).astype(np.float32)[b[1]:b[3], b[0]:b[2]], b


def lay(f, card, u):
    if u <= 0: return
    a, (x0, y0, x1, y1) = card; m = a[..., 3:] / 255 * min(1, u); f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - m) + a[..., :3] * m


def film(path):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); w, h = [int(v) for v in subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path], text=True).strip().split(',')[:2]]
    while True:
        b = p.stdout.read(w * h * 3)
        if len(b) < w * h * 3: break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)


def fade(n, a, b, i=4, o=4): return 0 if n < a or n >= b else min(1 if a == 0 else (n - a + 1) / i, (b - n) / o, 1)


class Beds:
    def __init__(s, d):
        s.own, s.sw, s.bare = [rgb(f'{d}/beds_{k}.png') for k in ('own', 'swapped', 'bare')]; m = rgb(d + '/beds_mask.png') / 255; s.A, s.B = m[..., 0], m[..., 1]
        s.cat = [f for p in sorted(glob.glob(d + '/cat*.mp4')) for f in film(p)]; s.box = json.load(open(d + '/cat.json')); s.n = PL.BEDS['frames']; x0, y0, x1, y1 = s.box; e = np.zeros((y1 - y0, x1 - x0), np.float32); e[14:-14, 14:-14] = 1; s.edge = cv2.GaussianBlur(e, (0, 0), 5)[..., None]
        cen = lambda q: np.array([(q * np.arange(W)).sum(), (q * np.arange(H)[:, None]).sum()]) / q.sum(); s.c = cen(s.A), cen(s.B); s.turn = s.angle(); s.M = []
        for q in (s.A, s.B):      # the part of the picture that belongs to each bed's blanket: its top, its hanging sides, a little around
            D = (np.maximum(np.abs(s.own - s.bare).max(-1), np.abs(s.sw - s.bare).max(-1)) > 14).astype(np.uint8); D = cv2.morphologyEx(D, cv2.MORPH_OPEN, np.ones((3, 3))) | (q > .5); _, lab = cv2.connectedComponents(D); k = lab[int(s.c[0 if q is s.A else 1][1]), int(s.c[0 if q is s.A else 1][0])]; near = cv2.dilate((q > .5).astype(np.uint8), np.ones((81, 81)))
            s.M.append(cv2.GaussianBlur(cv2.dilate(((lab == k) & (near > 0)).astype(np.uint8), np.ones((9, 9))).astype(np.float32), (0, 0), 2.5)[..., None])
        s.red, s.blue = s.own * s.A[..., None], s.own * s.B[..., None]
        s.cards = [(0, 105, words('which blanket is longer?', 70, 225)), (152, 246, words('same blanket', 78, 225)), (282, 362, words('your brain stretches\nthe one going away', 66, 205)), (403, 499, words('which blanket is longer?', 70, 225)), (152, 362, words('Prologue: Before\nClose Quarters', 34, 945, 850, 4))]
        ov, _ = s.place('red', 1); print('red on blue: left bare %.2f%%, over the edge %.2f%%' % (100 * (s.B * (ov < .5)).sum() / s.B.sum(), 100 * (ov * (s.B < .5)).sum() / s.B.sum())); ov, _ = s.place('blue', 1); print('blue on red: left bare %.2f%%' % (100 * (s.A * (ov < .5)).sum() / s.A.sum()))

    def angle(s):
        best = None
        for t in np.arange(66, 74, .1):
            R = cv2.getRotationMatrix2D(tuple(map(float, s.c[0])), -t, 1); R[:, 2] += s.c[1] - s.c[0]; e = np.abs(cv2.warpAffine(s.A, R, (W, H)) - s.B).sum(); best = min(best or (e, t), (e, t))
        print('turn', best[1]); return best[1]

    def place(s, who, k):      # k: 0 at home, 1 on the other bed
        a, b = s.c if who == 'red' else s.c[::-1]; t = (-1 if who == 'red' else 1) * s.turn * k; R = cv2.getRotationMatrix2D((float(a[0]), float(a[1])), t, 1); d = b - a; n = np.array([-d[1], d[0]]) / np.hypot(*d); R[:, 2] += d * k + n * np.sin(np.pi * k) * (-46 if who == 'red' else -60)
        L, q = (s.red, s.A) if who == 'red' else (s.blue, s.B); return np.clip(cv2.warpAffine(q, R, (W, H), flags=cv2.INTER_LINEAR), 0, 1), np.maximum(cv2.warpAffine(L, R, (W, H), flags=cv2.INTER_LANCZOS4), 0)

    def ks(s, f): b = f / FPS / BEAT; g = lambda q: land((b - q[0]) / (q[1] - q[0])); return g(PL.RED) - g(PL.HOME), g(PL.BLUE) - g(PL.HOME)

    def moment(s, f):
        r, u = s.ks(f); near = lambda k: min(1, max(0, 1 - k / .035)); a_own, a_sw, b_own, b_sw = near(r), near(1 - u), near(u), near(1 - r) * (1 - near(u))
        x = s.bare.copy()
        for M, o, w in ((s.M[0], a_own, a_sw), (s.M[1], b_own, b_sw)): x += M * ((s.own - s.bare) * o + (s.sw - s.bare) * w)
        for who, k in (('blue', u), ('red', r)):
            if k <= 0: continue
            al, L = s.place(who, k); up = np.sin(np.pi * k); x0 = max(0, 1 - (1 - abs(2 * k - 1)) * 30)
            if up > .003: sh = cv2.GaussianBlur(cv2.warpAffine(al, np.float32([[1, 0, 30 * up + 3], [0, 1, 52 * up + 4]]), (W, H)), (0, 0), 15 * up + 2.5) * min(.5, up * 9); x *= (1 - sh * (1 - al))[..., None]
            elif who == 'red': sh = cv2.GaussianBlur(cv2.warpAffine(al, np.float32([[1, 0, 3], [0, 1, 4]]), (W, H)), (0, 0), 2.5) * .35; x *= (1 - sh * (1 - al))[..., None]
            x = x * (1 - al)[..., None] + L
        return x

    def frame(s, f):
        r0, u0 = s.ks(f); r1, u1 = s.ks(f + .5); fast = max(abs(r1 - r0), abs(u1 - u0)) > .002
        if not fast and getattr(s, 'last', (None,))[0] == (r0, u0): x = s.last[1].copy()
        else: x = np.mean([s.moment(f + q) for q in np.linspace(0, .5, 9)], 0) if fast else s.moment(f); s.last = ((r0, u0), x.copy())
        x0, y0, x1, y1 = s.box; c = s.cat[f].astype(np.float32); z = x[y0:y1, x0:x1]; q = s.bare[y0:y1, x0:x1]; fly = np.clip(np.abs(z - q).max(-1, keepdims=True) / 10 - .3, 0, 1); x[y0:y1, x0:x1] = z * (1 - s.edge * (1 - fly)) + c * s.edge * (1 - fly); return x


class Tiles:
    def __init__(s, d):
        s.n = PL.DUCK['frames']; s.film = d; s.pics = {}; P = json.load(open(d + '/tiles.json')); s.Hm, _ = cv2.findHomography(np.float32([p[:2] for p in P]), np.float32([p[2:] for p in P])); x = rgb(d + '/tiles_0.png'); s.a0 = s.poly(1, .06); s.b0 = s.poly(-2, .06); ga, gb = [np.array([x[..., c][m > .99].mean() for c in range(3)]) for m in (s.a0, s.b0)]; s.g = np.round((ga + gb) / 2); print('A in the shade', ga.round(2), 'B in the light', gb.round(2), '-> both', s.g)
        e = rgb(d + '/tiles_empty.png'); print('A without the duck', [round(float(e[..., c][s.a0 > .99].mean()), 1) for c in range(3)]); s.A = s.poly(1, .024); s.B = s.poly(-2, .024)
        s.cards = [(0, 110, words('these two tiles are\nthe same grey', 72, 215)), (162, 258, words('told you', 80, 240)), (300, 366, words('A was a white tile\nthe whole time', 72, 215)), (384, 455, words('now look again', 76, 240)), (461, 599, words('these two tiles are\nthe same grey', 72, 215)), (162, 366, words('Epilogue: Dismissal  ·  Close Quarters', 34, 1590, W / 2, 4))]

    def poly(s, j, inset, r=.03):      # a tile's top on the picture, j counted along the floor (B home -2, A 1)
        c = []; i = inset
        for cx, cy, a0 in ((1 - i - r, 1 - i - r, 0), (i + r, 1 - i - r, 90), (i + r, i + r, 180), (1 - i - r, i + r, 270)): c += [(cx + r * np.cos(np.radians(a0 + t)), j + cy + r * np.sin(np.radians(a0 + t))) for t in (0, 30, 60, 90)]
        q = cv2.perspectiveTransform(np.float32([c]), s.Hm)[0]; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(q * 64).astype(np.int32)], 255, cv2.LINE_AA, 6); s.at = q.mean(0); return m.astype(np.float32) / 255

    def pic(s, p):
        if not s.pics:
            for q in sorted(glob.glob(s.film + '/duck*.mp4')):
                for k, f in enumerate(film(q)): s.pics[int(os.path.basename(q)[4:8]) + k] = f
        return s.pics[p].astype(np.float32)

    def frame(s, f):
        x = s.pic(PL.pose_of(f)); inside = lambda a, b: min(1, max(0, (f - a) / (b - a)))
        aA = 1 - inside(PL.OUT[0], PL.OUT[0] + 10) + inside(PL.IN[1] - 10, PL.IN[1]); x = x * (1 - (s.A * aA)[..., None]) + s.g * (s.A * aA)[..., None]; x = x * (1 - s.B[..., None]) + s.g * s.B[..., None]
        k = land((f - PL.SLIDE[0]) / (PL.SLIDE[1] - PL.SLIDE[0])) - ease((f - PL.BACK[0]) / (PL.BACK[1] - PL.BACK[0])); s.poly(1, 0); pa = s.at.copy(); s.poly(-2, 0); pb = s.at.copy()
        if k > 0:
            j = -2 + 2.03 * k; m = s.poly(j, .02 * (1 - k)); pb = s.at.copy(); home = k > .999; up = min(1, 12 * k, 12 * (1 - k)); sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, -5 - 9 * up], [0, 1, 6 + 14 * up]]), (W, H)), (0, 0), 3 + 7 * up) * (.45 * up); x *= (1 - sh * (1 - m))[..., None]
            if up > 0: o = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) * up; o = o[..., None]; x = x * (1 - o) + np.array([255, 214, 40.]) * o
            x = x * (1 - m[..., None]) + s.g * m[..., None]
            if home and aA > 0: join = np.clip(s.poly(.5, .03) * 1, 0, 1)[..., None] * aA; x = x * (1 - join) + s.g * join
        u = 1 - fade(f, 160, 236, 5, 6)
        if u > 0:
            y = Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)); z = Image.new('L', (W, H)); d = ImageDraw.Draw(z); ft = ImageFont.truetype(FONT, 54)
            for p, l in ((pa, 'A'), (pb, 'B')): d.text((float(p[0]), float(p[1])), l, font=ft, fill=255, anchor='mm')
            z = np.asarray(z).astype(np.float32)[..., None] / 255 * u; x = x * (1 - z) + 20 * z
        return x


def main(kind, d, song, out, *more):
    s = (Beds if kind == 'beds' else Tiles)(d); start = (PL.BEDS if kind == 'beds' else PL.DUCK)['start']; sec = s.n / FPS
    def full(f):
        x = s.frame(f); x = x + .45 * (x - cv2.GaussianBlur(x, (0, 0), 1.1))
        for a, b, c in s.cards: lay(x, c, fade(f, a, b))
        return np.clip(x, 0, 255).astype(np.uint8)
    if more: q = [Image.fromarray(full(int(f))).resize((540, 960), Image.LANCZOS) for f in more[1].split(',')]; z = Image.new('RGB', (540 * min(4, len(q)), 960 * ((len(q) + 3) // 4))); [z.paste(p, (540 * (i % 4), 960 * (i // 4))) for i, p in enumerate(q)]; z.save(more[2], quality=93); return
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-ss', f'{start:.4f}', '-t', f'{sec:.4f}', '-i', song + '/master.ogg', '-af', f'afade=t=in:d=0.01,afade=t=out:st={sec - .03:.3f}:d=0.03', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                          '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(s.n): e.stdin.write(full(f).tobytes())
    e.stdin.close(); e.wait(); print(out, s.n, 'frames', round(sec, 2), 's')


if __name__ == '__main__': main(*sys.argv[1:])
