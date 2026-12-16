"""`tinycode` (campaign tiny_code): Two tiny programs side by side, each in its own editor over its own square, as on the page: six lines of numpy and the
sunflower head they draw. The left one reads `k` (the drums), the right one `b` (the bass); a program whose part is not
heard gets zeros and its head lies grey in an empty square. The programs shown are the programs run, so the one who never
stops is in the code too: one line more in one editor (`k[w] = beat`), one white seed in its head."""
import math, os, random, re
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'tiny_code'
THEME = dict(font='Montserrat-ExtraBold.ttf', wt=None, cap='Montserrat-ExtraBold.ttf', cwt=None, bg=(8, 8, 8), ink=(235, 236, 242), dim=(120, 124, 136), rule=(40, 44, 56), case='lower', px=1,
             palettes={'syntax': ((255, 121, 198), (130, 200, 255)),      # the editor's own two: the pink of t, k, N and the blue of the functions
                       'number': ((255, 184, 108), (126, 231, 135)),      # the orange of the numbers, the green of "running"
                       'neon': ((70, 240, 225), (255, 222, 84))})         # two stops of the neon cosine palette the pictures are coloured with
# the members are seeds and the rule is in the code: the last two captions say so
SAYS = dict(open=('pick a side.', 'your code only runs when lit.'), egg=('one seed on the {side}', 'never stopped.'), ask=('line 2 gave it away.', 'did you read the code?'))

MONO = next(p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', os.path.join(REPO, 'fonts', 'DejaVuSansMono.ttf'), os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')) if os.path.exists(p))
INK, NUM, FN, VAR, GUT, PANE = (230, 232, 240), (255, 184, 108), (130, 200, 255), (255, 121, 198), (70, 76, 90), (18, 20, 26)      # tinycode_video.py's editor
NS = dict(arange=np.arange, sqrt=np.sqrt, exp=np.exp)


class Skin:
    """Two editors over two squares. Each square is what its editor's program draws, run every frame with the hop of
    every seed in `k` (left) or `b` (right): zeros while its part is not heard."""
    N = 144; S = 500; PY, PH_ = 6, 222; SY = 238; X0 = (20, 560); SCALE = 204.0; RAD = 8.6; LH = 34

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); N = self.N; self.want = 1 if egg_side == 'right' else 0
        i = np.arange(N); z0 = np.sqrt(i / N) * np.exp(1j * i * 2.39996)
        self.w = r.choice([int(j) for j in i if 0.62 < abs(z0[j]) < 0.9 and z0[j].imag > 0.15 and abs(z0[j].real) < 0.6])      # the white seed: upper half of its head, far enough out to travel
        self.lag = (i * 4) // N                                                     # the hop runs from the middle of a head to its rim: four frames
        self.var = ('k', 'b'); self.code = []; self.prog = []
        for side in (0, 1):
            v = self.var[side]; lines = ['i = arange(N)'] + (['%s[w] = beat' % v] if side == self.want else []) + ['r = sqrt(i / N)', 'r *= 1 + .15 * %s' % v, 'a = i * 2.39996 + .3 * %s' % v, 'z = r * exp(1j * a)']
            self.code.append(lines); self.prog.append(compile('\n'.join(lines), v, 'exec'))
        self.f_code = ImageFont.truetype(MONO, 28); self.f_ui = ImageFont.truetype(MONO, 20)
        self.panes = [[self.pane(side, s) for s in (0, 1, 2)] for side in (0, 1)]    # an editor: asleep, running, running with its variable lit
        rim = np.sqrt(i / N)[:, None]
        self.tint = [np.array(c, np.float32)[None] * (0.74 + 0.26 * rim) + 255 * 0.16 * (1 - rim) for c in cols]      # a head in its colour, paler towards the middle
        self.grey = [tuple(int(v * (0.62 + 0.26 * q)) for v in OFF) for q in rim[:, 0]]
        bg = np.zeros((PH, PW, 3), np.uint8); bg[:] = THEME['bg']
        for x0 in self.X0:
            bg[self.SY:self.SY + self.S, x0:x0 + self.S] = (11, 12, 16); cv2.rectangle(bg, (x0, self.SY), (x0 + self.S - 1, self.SY + self.S - 1), (40, 44, 56), 2)      # the empty square of the page
        self.bg = bg; self._txt = {}; self._at = (None, None)

    def pane(self, side, state):
        """One editor, 500 wide. state 0: its part is not heard (all of it grey); 1: running; 2: a hit, the variable lit."""
        im = Image.new('RGB', (self.S, self.PH_), PANE if state else (13, 14, 18)); d = ImageDraw.Draw(im); f = self.f_code; col = self.cols[side]; v = self.var[side]
        for j, line in enumerate(self.code[side]):
            y = 10 + j * self.LH; d.text((10, y), '%d' % (j + 1), font=f, fill=GUT if state else (40, 44, 54)); x = 50
            for tok in re.findall(r"\d*\.?\d+j?|[A-Za-z_]+|\s+|.", line):
                c = INK
                if tok[:1].isdigit() or tok[:1] == '.' and tok[1:2].isdigit(): c = NUM
                elif tok in NS: c = FN
                elif tok in ('N', 'w', 'beat'): c = VAR
                elif tok == v: c = col
                if not state: c = (56, 60, 72)
                elif tok == v and state == 2:                                       # the part pushes this variable: light it (the page lights `k` on every kick)
                    d.rounded_rectangle((x - 3, y - 1, x + f.getlength(tok) + 3, y + self.LH - 3), 5, fill=col); c = PANE
                d.text((x, y), tok, font=f, fill=c); x += f.getlength(tok)
        return np.asarray(im)

    def text(self, s, col):
        key = (s, col)
        if key not in self._txt:
            if len(self._txt) > 600: self._txt.clear()
            im = Image.new('RGB', (int(self.f_ui.getlength(s)) + 2, 26), THEME['bg']); ImageDraw.Draw(im).text((0, 1), s, font=self.f_ui, fill=col); self._txt[key] = np.asarray(im)
        return self._txt[key]

    def heads(self, i, st):
        """[(x, y, hop) per seed] for the two heads at frame i: each editor's program, run."""
        if self._at[0] != i:
            out = []; beat = height(at(st, 'E', i))
            for side in (0, 1):
                hop = np.array([height(at(st, 'LR'[side], i, lag)) if st['on'][side] else 0.0 for lag in range(4)], np.float64)[self.lag]      # dark: zeros at once, the late seeds too
                ns = dict(NS, N=self.N, w=self.w, beat=beat); ns[self.var[side]] = hop; exec(self.prog[side], ns); z = ns['z']
                out.append((self.X0[side] + self.S / 2 + self.SCALE * z.real, self.SY + self.S / 2 - self.SCALE * z.imag, hop))
            self._at = (i, out)
        return self._at[1]

    def draw(self, i, st):
        img = self.bg.copy(); S = self.S; heads = self.heads(i, st); half = PW // 2
        for side in (0, 1):
            lit = np.zeros((PH // 4, half // 4, 3), np.uint8); ox = side * half      # each half glows on its own: no light leaks into a dark one
            on = st['on'][side]; fl = st['flash'][side]; x0 = self.X0[side]; X, Y, hop = heads[side]; name = st['names'][side]
            img[self.PY:self.PY + self.PH_, x0:x0 + S] = self.panes[side][(2 if fl > 0.6 else 1) if on else 0]
            if on: img[self.SY:self.SY + S, x0:x0 + S] = 0                              # a running program draws on black
            cs = np.clip(self.tint[side] * (0.78 + 0.14 * fl + 0.08 * hop[:, None]), 0, 255).astype(np.int32) if on else None
            for j in sorted(range(self.N), key=lambda j: side == self.want and j == self.w):      # the white seed last: nothing over it
                egg = side == self.want and j == self.w; rad = self.RAD * (1 + 0.45 * hop[j]) * (1.12 if egg else 1); p = (int(X[j] * 16), int(Y[j] * 16))
                c = (255, 255, 255) if egg else (tuple(int(v) for v in cs[j]) if on else self.grey[j])
                cv2.circle(img, p, int(rad * 16), c, -1, cv2.LINE_AA, 4)
                if on or egg: cv2.circle(lit, (int((X[j] - ox) / 4), int(Y[j] / 4)), 3 if egg else 2 + int(1.6 * hop[j]), (130, 130, 130) if egg else shade(c, 0.5 + 0.34 * fl), -1)
            a = self.text('%s.py · %s' % (name, 'running' if on else 'waiting'), (126, 231, 135) if on else (74, 78, 92)); img[self.SY + S + 14:self.SY + S + 40, x0 + 2:x0 + 2 + a.shape[1]] = a
            if on or side == self.want: img[:, ox:ox + half] = cv2.add(img[:, ox:ox + half], cv2.resize(cv2.GaussianBlur(lit, (0, 0), 4), (half, PH), interpolation=cv2.INTER_LINEAR))     # the page's glow
            b = self.text('%s = %.2f' % (self.var[side], fl if on else 0.0), self.cols[side] if on else (74, 78, 92)); img[self.SY + S + 14:self.SY + S + 40, x0 + S - 2 - b.shape[1]:x0 + S - 2] = b
        confetti(img, st, self.cols, self.seed, size=6)
        return img

    def egg(self, i, st):
        X, Y, hop = self.heads(i, st)[self.want]
        return (int(X[self.w]), int(Y[self.w] - self.RAD * (1 + 0.45 * hop[self.w]) * 1.12))
