"""`daw` (campaign cq_producer): The producer's session, split in two: a DRUMS track and a BASS track, each a header (name, M, S, meter), its clip under the playhead and a bank of meters. A muted track is grey and stopped."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, height, at, shade, confetti

CAMPAIGN = 'cq_producer'
# The page of the producer videos (studio/lyric_video.py story_frame): near-black, the track names in a heavy sans, and
# each palette is the drums' and the bass's colours from one of its three track palettes (plan_story `pals`).
THEME = dict(font='Montserrat-ExtraBold.ttf', wt=None, cap='Figtree.ttf', cwt=800, bg=(12, 13, 17), ink=(240, 240, 245), dim=(150, 158, 172), rule=(44, 47, 58), case=None, px=1,
             palettes={'coral': ((255, 92, 120), (110, 170, 255)), 'gold': ((255, 210, 60), (90, 220, 160)), 'ember': ((255, 150, 80), (120, 190, 255))})
# Said the way the account's videos label what is playing ("DRUMS ONLY", "FULL MIX", "ALL BACK IN").
SAYS = dict(open=('Two tracks. Pick one.', 'Yours only plays when it is lit.'), left1=('Left track, solo.', 'Only the {L}.'), left2=('Right track is muted.', 'Nothing moves there.'),
            right1=('Mute the left.', 'Right track, your {R}.'), right2=('That was the easy part.', 'Now they trade.'), swap2='Swap solo every two beats.', swap1='Now every beat.',
            count='Mute everything.', all='FULL MIX.', egg=('One meter on the {side}', 'never got muted.'), ask=('Was it moving', 'while all of it was muted?'))


class Skin:
    """The producer's session, split in two: a DRUMS track and a BASS track, each a header (name, M, S, meter), its clip
    under the playhead and a bank of meters. A track that is heard is in its colour: its clip shows the bar being played
    (a spike where each of its hits is, the playhead crossing it as it sounds), its meters jump on its hits and ride its
    level, S is lit when it is alone. A muted track is grey with a lit M, its playhead back at the start, its meters down.
    One meter is white and jumps on every beat, muted or not."""
    BG = (12, 13, 17); X = ((12, 528), (552, 1068)); HEAD = (14, 104); CLIP = (140, 420); BRIDGE = (436, 798)
    NCOL, NSEG, SEG, PITCH = 11, 15, 16, 22
    PANEL, SLOT, GREY, WAVE_ON, WAVE_OFF, CLIP_OFF = (30, 32, 40), (52, 55, 64), (110, 114, 124), (18, 19, 24), (44, 46, 54), (64, 67, 76)

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); F = lambda name, size: ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)
        self.f_name = F('Montserrat-ExtraBold.ttf', 40); self.f_btn = F('Montserrat-ExtraBold.ttf', 28); self.f_mono = F('DejaVuSansMono-Bold.ttf', 20)
        self.meters = []
        for side in (0, 1):
            x0, x1 = self.X[side]; step = (x1 - x0 - 32 + 10) / self.NCOL
            for k in range(self.NCOL):
                self.meters.append(dict(side=side, x=int(round(x0 + 16 + k * step)), w=int(step) - 10, gain=r.uniform(0.5, 1.0), lag=r.choice([0, 0, 1, 1, 2]), ride=r.uniform(0.25, 0.6), egg=False))
        want = 1 if egg_side == 'right' else 0
        e = [m for m in self.meters if m['side'] == want][7 if want else 3]; e.update(egg=True, gain=0.52, lag=0, ride=0.0); self.e = e
        base = Image.new('RGB', (PW, PH), self.BG); d = ImageDraw.Draw(base)
        for side in (0, 1):
            x0, x1 = self.X[side]; w = x1 - x0
            for q in range(4):                                                  # the ruler over the clip: one bar, its four beats
                d.text((x0 + 8 + q * (w - 8) / 4, self.CLIP[0] - 25), '1' if q == 0 else '1.%d' % (q + 1), font=self.f_mono, fill=(110, 116, 128))
            d.rounded_rectangle([x0, self.BRIDGE[0], x1, self.BRIDGE[1]], radius=12, fill=(20, 22, 28))
        self.base = np.asarray(base).copy(); self._heads = {}; self._pages = {}; self._tl = None

    # ---- the song's time, read once from the hop phases: where every frame is in beats, and each side's hits
    def _time(self, st):
        if self._tl is not None: return
        def starts(a):
            a = np.asarray(a, np.float32); prev = np.concatenate([[-1.0], a[:-1]])
            return np.where((a >= 0) & ((prev < 0) | (a < prev)))[0]
        E = np.asarray(st['u']['E']); n = len(E); b = starts(E); f = np.arange(n, dtype=np.float64)
        if len(b) >= 2:
            pos = np.interp(f, b, np.arange(len(b))); gap0, gap1 = float(b[1] - b[0]), float(b[-1] - b[-2])
            pos = np.where(f < b[0], (f - b[0]) / gap0, np.where(f > b[-1], len(b) - 1 + (f - b[-1]) / gap1, pos))
        else: pos = f / 15.0
        self.pos = np.maximum(pos, 0.0); self.hits = []
        for key in ('L', 'R'):
            r = random.Random(self.seed * 131 + len(key) + ord(key)); self.hits.append([(float(self.pos[j]), r.uniform(0.62, 1.0)) for j in starts(st['u'][key]) if j < n])
        self._tl = True

    @staticmethod
    def level(u):
        """How far up a meter is at hop phase u: there on the hit, falling back until the hop is over."""
        return (1.0 - u) ** 1.15 if 0.0 <= u <= 1.0 else 0.0

    def lit(self, m, i, st):
        """How many of a meter's segments are lit (0 = the track is muted)."""
        if m['egg']: return 1 + int(round((self.NSEG - 1) * m['gain'] * self.level(at(st, 'E', i))))
        if not st['on'][m['side']]: return 0
        v = max(self.level(at(st, 'LR'[m['side']], i, m['lag'])), m['ride'] * st['level'][m['side']])
        return 1 + int(round((self.NSEG - 1) * m['gain'] * min(1.0, v)))

    # ---- the still parts, drawn once each
    def _head(self, side, state, name):
        """A track's header: colour strip, name, M and S (M lit when muted, S when it plays alone). The right one is mirrored."""
        key = (side, state)
        if key not in self._heads:
            x0, x1 = self.X[side]; w = x1 - x0; h = self.HEAD[1] - self.HEAD[0]; live = state != 'off'; col = tuple(self.cols[side])
            im = Image.new('RGB', (w, h), self.BG); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], radius=12, fill=self.PANEL)
            tw = d.textlength(name, font=self.f_name); ink = (240, 240, 245) if live else self.GREY
            if side == 0: d.rectangle([0, 0, 12, h - 1], fill=col if live else (70, 72, 80)); d.text((28, 20), name, font=self.f_name, fill=ink); bx = 250
            else: d.rectangle([w - 13, 0, w - 1, h - 1], fill=col if live else (70, 72, 80)); d.text((w - 28 - tw, 20), name, font=self.f_name, fill=ink); bx = w - 250 - 116
            for k, (txt, on, lc) in enumerate((('M', not live, (255, 186, 40)), ('S', state == 'solo', (80, 170, 255)))):
                x = bx + k * 64; d.rounded_rectangle([x, 23, x + 52, 67], radius=8, fill=lc if on else self.SLOT)
                d.text((x + 26 - d.textlength(txt, font=self.f_btn) / 2, 27), txt, font=self.f_btn, fill=(20, 20, 24) if on else (150, 154, 164))
            mx = w - 30 if side == 0 else 14; d.rectangle([mx, 12, mx + 16, h - 13], fill=(16, 17, 22))
            self._heads[key] = (np.asarray(im).copy(), mx)
        return self._heads[key]

    def _page(self, side, bar, live, name):
        """A track's clip for one bar: its colour and '<part>.wav' when it plays (grey when muted), the waveform dark inside
        it: a spike where each of its hits in this bar is (the drums short, the bass ringing on). A bar with none of its own
        (the track is muted through it) keeps the first bar's, so a muted clip never changes."""
        own = [(p - 4 * bar, a) for p, a in self.hits[side] if 4 * bar <= p < 4 * bar + 4]
        if not own: bar = 0; own = [(p, a) for p, a in self.hits[side] if p < 4] or [(q, 0.9 - 0.2 * (q % 2)) for q in ((0, 1, 2, 2.5, 3) if side == 0 else (0, 1.5, 2.5))]
        key = (side, bar, live)
        if key not in self._pages:
            x0, x1 = self.X[side]; w = x1 - x0; h = self.CLIP[1] - self.CLIP[0]; col = tuple(self.cols[side]); out = []
            for hot in ((0.0, 1.0) if live else (0.0,)):                        # hot: the clip as a hit lights it
                body = tuple(int(c + (255 - c) * 0.45 * hot) for c in col) if live else self.CLIP_OFF; wave = self.WAVE_ON if live else self.WAVE_OFF
                im = Image.new('RGB', (w, h), self.BG); d = ImageDraw.Draw(im)
                d.rounded_rectangle([0, 0, w - 1, h - 1], radius=10, fill=shade(body, 0.82) if live else body); d.rounded_rectangle([0, 0, w - 1, 30], radius=10, fill=body)
                d.rectangle([0, 14, w - 1, 26], fill=body); d.text((12, 1), '%s.wav' % name.lower(), font=self.f_mono, fill=wave)
                mid = (28 + h) / 2; amp = (h - 44) / 2; r = random.Random(self.seed * 977 + side * 31 + bar); rate, hold = (6.5, 0.02) if side == 0 else (2.4, 0.12)
                for x in range(5, w - 4, 3):
                    q = 4.0 * (x - 4) / (w - 8); v = 0.05
                    for p, a in own:
                        dq = q - p
                        if dq >= 0: v = max(v, a * math.exp(-rate * max(0.0, dq - hold)))
                    v *= amp * (0.5 + 0.5 * r.random())
                    d.line([x, mid - v, x, mid + v], fill=wave, width=2)
                for q in (1, 2, 3):
                    xq = 4 + q * (w - 8) / 4; d.line([xq, 26, xq, h - 1], fill=(0, 0, 0), width=1)
                out.append(np.asarray(im).copy())
            self._pages[key] = out
        return self._pages[key]

    def top(self, m, n):
        """The y of the top of a meter with n segments lit."""
        return self.BRIDGE[1] - 14 - (max(1, n) - 1) * self.PITCH - self.SEG

    def draw(self, i, st):
        self._time(st); img = self.base.copy(); j = min(max(i, 0), len(self.pos) - 1); bar = int(self.pos[j] // 4); frac = (self.pos[j] % 4.0) / 4.0
        for side in (0, 1):
            x0, x1 = self.X[side]; w = x1 - x0; on = st['on'][side]; fl = float(st['flash'][side]) if on else 0.0; name = st['names'][side].upper()
            head, mx = self._head(side, 'off' if not on else 'on' if st['on'][1 - side] else 'solo', name); img[self.HEAD[0]:self.HEAD[1], x0:x1] = head
            if on:                                                              # the track's own meter, in the header
                lv = min(1.0, max(float(st['level'][side]), 0.0)); mh = int((self.HEAD[1] - self.HEAD[0] - 26) * lv)
                if mh: cv2.rectangle(img, (x0 + mx, self.HEAD[1] - 13 - mh), (x0 + mx + 16, self.HEAD[1] - 13), (90, 220, 120) if lv < 0.8 else (250, 200, 70), -1)
            page = self._page(side, bar, on, name); y0, y1 = self.CLIP
            img[y0:y1, x0:x1] = page[0] if fl < 0.03 else cv2.addWeighted(page[0], 1 - 0.8 * fl, page[1], 0.8 * fl, 0)
            # the playhead: across the bar as it plays; back at the start, grey, on a muted track
            px = int(x0 + 4 + frac * (w - 8)) if on else x0 + 4; pc = (255, 255, 255) if on else (120, 124, 134)
            cv2.line(img, (px, y0 - 4), (px, y1 - 1), pc, 4 if on else 3); cv2.fillPoly(img, [np.array([(px - 12, y0 - 14), (px + 12, y0 - 14), (px, y0 + 4)], np.int32)], pc, cv2.LINE_AA)
            col = self.cols[side]; lo = shade(col, 0.17) if on else (30, 32, 40)
            for m in self.meters:
                if m['side'] != side: continue
                n = self.lit(m, i, st); yb = self.BRIDGE[1] - 14
                for s in range(self.NSEG):
                    if s < n: c = (250, 250, 250) if m['egg'] else shade(col, 0.66 + 0.34 * s / (self.NSEG - 1) + 0.12 * fl)
                    else: c = (70, 72, 80) if (s == 0 and not on) else lo
                    cv2.rectangle(img, (m['x'], yb - s * self.PITCH - self.SEG), (m['x'] + m['w'], yb - s * self.PITCH), c, -1)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        return (int(self.e['x'] + self.e['w'] / 2), int(self.top(self.e, self.lit(self.e, i, st))))
