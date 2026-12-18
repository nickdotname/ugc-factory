"""Find the odd one (rotation.illusions, after Dylan's 2026-12-17 reference): a lettered, numbered grid of glowing blob
faces, all doing one thing on the beat, one doing it differently. The question is on frame 0, a countdown ring runs,
then everything dims but the odd one, circled, and its square is named ("it's F7"). No "comment where it is":
the answer is in the video.

Puzzles (knob `ask`): chew (all chew with mouths open, one with its mouth shut), blink (all blink, one never does),
look (all look left, one looks right), sync (all bounce on the beat, one bounces off it)."""
import math
from core import *

COLS, ROWS = 9, 11
X0, Y0, DX, DY = 152, 530, 106, 106
PAL = [(178, 140, 255), (130, 236, 120), (255, 178, 64), (100, 200, 255), (255, 120, 190)]
ASKS = {
    'chew': ('WHO CHEWS WITH', 'ITS MOUTH SHUT?'),
    'blink': ('WHO NEVER', 'BLINKS?'),
    'look': ('WHO IS LOOKING', 'THE OTHER WAY?'),
    'sync': ('WHO IS', 'OFF THE BEAT?'),
}
REVEAL = 22.0


class Scene:
    beats = 32
    bloom = 0.5

    def __init__(self, r):
        import knobs as K
        self.ask = K.pick('ask', list(ASKS), r, weights=[3, 2, 2, 2])
        self.col = [[r.randrange(len(PAL)) for _ in range(COLS)] for _ in range(ROWS)]
        self.ph = [[r.random() for _ in range(COLS)] for _ in range(ROWS)]
        self.mouth = [[r.random() < 0.5 for _ in range(COLS)] for _ in range(ROWS)]     # resting mouth: open "o" or line
        # the odd one: away from the edges and the middle column, where the play button sits on a phone
        while True:
            self.tc, self.tr = r.randrange(1, COLS - 1), r.randrange(1, ROWS - 1)
            if self.tc != COLS // 2: break

    def face(self, c, x, y, col, b, odd, kick, dim):
        ask = self.ask
        bob = 0.0
        if ask == 'sync':
            ph = 0.5 if odd else 0.0
            bob = -14 * max(0.0, math.cos(math.pi * 2 * (b + ph))) ** 6
        y += bob
        a = 1.0 - 0.8 * dim
        # the head: a cloud (a wide dome with two side bumps), soft glow from the bloom pass
        c.save(); c.translate(x, y)
        c.new_path(); c.arc(0, 2, 36, math.pi, 2 * math.pi); c.arc(26, 14, 18, -math.pi / 2, math.pi / 2)
        c.line_to(-26, 32); c.arc(-26, 14, 18, math.pi / 2, 3 * math.pi / 2); c.close_path()
        fill(c, col, a)
        c.new_path(); c.arc(0, -10, 22, math.pi * 1.1, math.pi * 1.6); stroke(c, mixc(col, (255, 255, 255), 0.6), 4, 0.5 * a)
        # cheeks
        for s in (-1, 1): c.arc(s * 24, 14, 8, 0, 2 * math.pi); fill(c, (255, 120, 150), 0.55 * a)
        # eyes
        look = 0
        if ask == 'look': look = (3.5 if odd else -3.5)
        blink = 0.0
        if ask == 'blink' and not odd:
            t = (b * 0.5 + self.ph_now) % 1.0; blink = 1.0 if t < 0.07 else 0.0
        elif ask != 'blink':
            t = (b * 0.25 + self.ph_now) % 1.0; blink = 1.0 if t < 0.05 else 0.0
        for s in (-1, 1):
            if blink: c.move_to(s * 12 - 5, 4); c.line_to(s * 12 + 5, 4); stroke(c, (30, 24, 40), 3, a)
            else: c.arc(s * 12 + look, 4, 4.2, 0, 2 * math.pi); fill(c, (30, 24, 40), a)
        # mouth
        if ask == 'chew':
            chew = 0.5 + 0.5 * math.sin(2 * math.pi * (b * 1.0 + self.ph_now))
            if odd:                                       # shut: the line moves side to side, the jaw bobs
                c.move_to(-7 + 2 * chew, 20 + 2 * chew); c.line_to(7 + 2 * chew, 20 + 2 * chew); stroke(c, (30, 24, 40), 3, a)
            else:
                c.save(); c.translate(0, 20); c.scale(1.0, 0.3 + 0.9 * chew); c.arc(0, 0, 6.5, 0, 2 * math.pi); c.restore(); fill(c, (30, 24, 40), a)
        else:
            if self.m_now: c.save(); c.translate(0, 21); c.scale(1, 1.1); c.arc(0, 0, 5, 0, 2 * math.pi); c.restore(); fill(c, (30, 24, 40), a)
            else: c.move_to(-6, 21); c.line_to(6, 21); stroke(c, (30, 24, 40), 3, a)
        c.restore()

    def draw(self, c, b, f):
        kick = f['kick']
        rv = smooth(ramp(b, REVEAL, REVEAL + 0.8))
        # headings
        l1, l2 = ASKS[self.ask]
        text(c, l1, W / 2, 200, 'bold', 78, C['white'], track=1)
        text(c, l2, W / 2, 296, 'bold', 78, (244, 211, 105), track=1, scale=1 + 0.02 * kick)
        for i in range(COLS): text(c, 'ABCDEFGHI'[i], X0 + i * DX, Y0 - 78, 'semi', 32, C['grey'], 0.9)
        for j in range(ROWS): text(c, str(j + 1), X0 - 92, Y0 + j * DY + 6, 'semi', 32, C['grey'], 0.9)
        for j in range(ROWS):
            for i in range(COLS):
                odd = (i == self.tc and j == self.tr)
                self.ph_now, self.m_now = self.ph[j][i], self.mouth[j][i]
                self.face(c, X0 + i * DX, Y0 + j * DY, PAL[self.col[j][i]], b, odd, kick, 0 if odd else rv)
        # the clock: a ring that empties until the reveal
        left = 1 - clamp(b / REVEAL)
        if rv < 1:
            text(c, '%d' % math.ceil(left * 10) if left > 0 else '0', W / 2, 1712, 'bold', 40, C['white'], 1 - rv)
            c.new_path(); c.arc(W / 2, 1710, 36, -math.pi / 2, -math.pi / 2 + 2 * math.pi * left); stroke(c, (244, 211, 105), 5, 1 - rv)
        if rv > 0:
            x, y = X0 + self.tc * DX, Y0 + self.tr * DY
            c.arc(x, y + 6, 54 + 4 * kick, 0, 2 * math.pi * min(1, rv * 1.2)); stroke(c, (255, 255, 255), 5, rv)
            name = 'ABCDEFGHI'[self.tc] + str(self.tr + 1)
            pop = out_back(ramp(b, REVEAL + 0.4, REVEAL + 1.2))
            text(c, "it's " + name, W / 2, 1712, 'bold', 64, (244, 211, 105), pop, scale=0.8 + 0.2 * pop)
