#!/usr/bin/env python3
"""@situationship.notes, the show "help me text him back" (style `reply_date`, 2026-12-24): he texted, she has not answered, and
what the top comment says is what she sends. The next card shows it sent, and what he said back.

    python studio/reply_date_video.py SONG_DIR SEED OUT.mp4 [--frames 0] [--day N] [--state FILE]
    python studio/reply_date_video.py --sent "the comment" --him "his answer" --note "..." --drafts "a|b"      # the next day's card

One plain still card, the page's own (studio/text_date_video.py: its gradients, face, column and shadow): nothing moves, no song
name, no end card. The story so far is studio/notes/help_state.json, one entry a day. The comment is picked and pasted by a
person, cleaned by typed_in.py, shown with no username; his answers are written by us. Everybody in it is made up.
"""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import text_date_video as D, typed_in                       # the page's bank, handle, looks, inks and faces
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
T, K = D.T, D.T.K
STATE = os.path.join(HERE, 'notes', 'help_state.json')
TITLE, LAST = 'help me text him back', "whatever the top comment says,\ni'm sending."
SECONDS = 10.0


def load(path=STATE):
    s = json.load(open(path, encoding='utf-8'))
    for k, e in enumerate(s['days']):
        if e['day'] != k + 1 or bool(e['sent']) != (k > 0) or len(e['drafts']) != 2: raise SystemExit('state: day %d is not right' % (k + 1))
        if e['sent'] and typed_in.clean(e['sent'], 60) != e['sent']: raise SystemExit('state: day %d was not cleaned' % (k + 1))
    return s


def add(sent, him, note, drafts, path=STATE):
    s = load(path); lines = [typed_in.clean(x, m) for x, m in ((sent, 60), (him, 60), (note, 70))]; d = [typed_in.clean(x, 22) for x in drafts.split('|')]
    if len(d) != 2: raise SystemExit('--drafts "one|two"')
    e = dict(day=len(s['days']) + 1, sent=lines[0], him=lines[1], note=lines[2], drafts=d); s['days'].append(e)
    with open(path, 'w', encoding='utf-8') as f: json.dump(s, f, indent=2); f.write('\n')
    return e


class Video(T.Video):
    def __init__(self, song_dir, seed, t0, day=None, path=STATE):
        days = load(path)['days']; self.e = days[(day or len(days)) - 1]
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t0 + SECONDS; self.n = int(round(SECONDS * T.FPS)); r = random.Random(seed * 9973 + 5)
        K.pick('day', [self.e['day']], r); looks = ['ember', 'flamingo', 'mauve']         # the page's gradients white text reads on
        self.look = K.pick('look', looks, r, weights=[3, 2, 2]); self.ink = 'white'; self.face = K.pick('face', ['round'], r); self.kind = 'friend'; self.card = None
        self.caption = '%s, day %d' % (TITLE, self.e['day'])

    def rows(self):
        """[(text, size, struck, space above)], top to bottom."""
        e = self.e; out = [('%s. day %d' % (TITLE, e['day']), 50, False, 0)]
        if e['sent']: out += [('i sent: \u201c%s\u201d' % e['sent'], 66, False, 64)]
        out += [('he said:' if e['sent'] else 'he texted:', 60, False, 60), ('\u201c%s\u201d' % e['him'], 108, False, 4), (e['note'].replace('. ', '.\n'), 60, False, 40)]
        out += [(d, 72, True, 64 if k == 0 else 14) for k, d in enumerate(e['drafts'])]
        return out + [(LAST, 74, False, 72)]

    def draw_card(self):
        if self.card is not None: return self.card
        wide = T.SAFE_X[1] - T.SAFE_X[0]; mid = sum(T.SAFE_X) / 2; squeeze = 1.0
        file, weight, _, _ = T.FACES[self.face]
        while True:                                                         # the whole card a little smaller until it fits the band
            laid, y = [], 0
            for text, size, struck, above in self.rows():
                f = T.ImageFont.truetype(os.path.join(T.REPO, 'fonts', file), int(size * squeeze)); f.set_variation_by_axes([weight]); y += above * squeeze
                for row in T.wrap(text, f, wide): y += f.size * 1.16; laid.append((row, f, struck, y - f.size * .30))
            if y <= T.SAFE_Y[1] - T.SAFE_Y[0] or squeeze < .6: break
            squeeze -= .03
        top = (T.SAFE_Y[0] + T.SAFE_Y[1] - y) / 2; g = self.gradient(); ink = Image.new('L', (T.W, T.H), 0); d = ImageDraw.Draw(ink)
        for row, f, struck, base in laid:
            a = 200 if struck else 255; d.text((mid, top + base), row, font=f, fill=a, anchor='ms')
            if struck: w = f.getlength(row) / 2 + 14; yy = top + base - f.size * .25; d.line([mid - w, yy, mid + w, yy], fill=255, width=max(6, f.size // 10))
        sh = np.asarray(ink.filter(ImageFilter.GaussianBlur(7)), np.float32)[..., None] / 255; a = np.asarray(ink, np.float32)[..., None] / 255
        self.card = np.clip(g * (1 - T.SHADOW * np.roll(sh, 4, 0)) * (1 - a) + 255 * a, 0, 255).astype(np.uint8); self.bottom = top + y
        return self.card

    def plan(self): return dict(caption=self.caption, kind=self.kind, day=self.e['day'], sent=self.e['sent'])


def main():
    A = sys.argv; opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
    if '--sent' in A: print('added', add(opt('--sent'), opt('--him', ''), opt('--note', ''), opt('--drafts', ''), opt('--state', STATE))); return
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 30.0
    Video(A[1], int(A[2]), t0, int(opt('--day', 0)) or None, opt('--state', STATE)).render(A[3])


if __name__ == '__main__': main()
