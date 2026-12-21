#!/usr/bin/env python3
"""The song as the punchline (notes pages, 2026-12-21): a setup on the page's gradient card, and the sung line answers it.

    python studio/punch_her_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]     (and punch_him / punch_date / punch_college)

Why: Close Quarters is rock x rap. An EDM drop is a visual payoff, so code visuals carry it; a rap or rock hook is a line
or a feeling, and those songs break on short-form under relatable text posts where the line lands on the moment (meme
pages, labels' faceless pages). Dylan approved "make the song the punchline": each song's most quotable 10-15 s, and
on-screen text written so the sung line is the payoff.

The moments are data, in studio/punchlines.json: a sung line exactly as in the song's lines.json, `hit` (its first
attack measured in the vocal stem), where it ends, whether the audio around it is explicit, and per page the setups it
answers. Only lines that pass studio/sync_check.py are in it (tests/test_punchline.py).

The video: the setup sits on the card from frame 0 (the page's own gradients, inks and faces, the same still card as
studio/text_video.py, or its `block` setting); the audio window is cut so the line's first attack lands at `cue`
seconds (1.8-3 s, longer for a longer setup: time to read it; at least the moment's `min_cue`), and the video ends
1.5 s after the line. Vocals in (the master). Knob `react`, what the card does the frame the line hits: `punch` (a
hard 7 % punch-in, held), `lyric` (the sung line appears small under the setup), `none` (still). No song name, band or
end card on screen; the caption opens on the setup and keeps the bank's normal credit line.

Knobs: moment (which line: the subject, chosen by nightly.py off what the page posted recently, so learning can see
which lines work), setup (which wording of it), react, look, ink, face, set; `kind` (pov / reply / me / list /
statement) is read off the setup and recorded, not chosen. Exits 3 when the song has no moment for the page.
"""
import json, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import text_video as T
K = T.K

DATA = os.path.join(HERE, 'punchlines.json')
PAGE = 'her'                        # set by the page's wrapper (punch_her_video.py, ...): her, him, date, college
PAGES = ('her', 'him', 'date', 'college')
CUE = (1.8, 3.0)                    # where the line hits: never before the setup can be read, never a long wait (4 s until 2026-12-21: most setups sat at the cap)
READ = (0.7, 0.24)                  # seconds to read a setup: 0.7 s to find it, 0.24 s a word; setups are nine words at most
TAIL = 1.5                          # the video runs this long after the line
ZOOM = 1.07                         # react punch: how far the card punches in on the hit
REACT_W = {'punch': 2, 'lyric': 1, 'none': 1}
KINDS = ('pov', 'reply', 'me', 'list', 'statement')


def load():
    with open(DATA, encoding='utf-8') as f: return json.load(f)


def moments(page=None, slug=None, data=None):
    """The moments with setups for a page (and song), in file order."""
    ms = (data or load())['moments']
    return [m for m in ms if (slug is None or m['slug'] == slug) and (page is None or (m.get('setups') or {}).get(page))]


def setup_ids(m, page):
    return ['%s#%d' % (m['id'], k + 1) for k in range(len(m['setups'][page]))]


def kind_of(text):
    """What sort of setup a card is, read off its wording (recorded so the learner can compare them)."""
    low = text.strip().lower()
    if low.startswith('pov'): return 'pov'
    if re.search(r'^\s*\d+[.)]\s', low, re.M): return 'list'
    if re.search(r'(^|\n)\s*(me|him|her|my \w+)[^:\n]{0,40}:\s*$', low) or low.rstrip().endswith(':'): return 'reply'
    if low.startswith(('me ', 'my ', "me,")): return 'me'
    return 'statement'


def cue_for(setup, m):
    """Seconds into the video where the line's first attack lands: long enough to read the setup, at least the moment's
    min_cue (so the sung lead-in is heard; it may pass CUE), within CUE otherwise, and never before the song starts."""
    n = len(setup.replace('\n', ' ').split())
    c = max(min(CUE[1], max(CUE[0], READ[0] + READ[1] * n)), float(m.get('min_cue') or 0))
    return round(min(c, m['hit']), 2)


def used_ids(knob):
    """The values of a knob on this page's recorded videos, oldest first (campaigns/<page>/recipes.json)."""
    try:
        with open(T.RECIPES, encoding='utf-8') as f: rec = json.load(f)
    except (OSError, ValueError): return []
    return [(e.get('knobs') or {}).get(knob) for e in rec.get('nightly', []) if str(e.get('style', '')).startswith('punch')]


def freshest(ids, past):
    """ids never used first; if all were, the ones used longest ago."""
    left = [i for i in ids if i not in past]
    if left: return left
    last = {v: k for k, v in enumerate(past)}
    ids = sorted(ids, key=lambda i: last.get(i, -1))
    return ids[:max(1, len(ids) // 2)]


class Video(T.Video):
    def __init__(self, song_dir, seed, t0=None, t1=None):
        self.slug = os.path.basename(os.path.normpath(song_dir))
        ms = moments(PAGE, self.slug)
        if not ms:
            print('skip: %s has no punchline moment for the %s page' % (self.slug, PAGE)); sys.exit(3)
        r = random.Random(seed * 7919 + 11)
        ids = [m['id'] for m in ms]
        pool = ids if 'moment' in K.FORCED else freshest(ids, used_ids('moment'))
        mid = K.pick('moment', pool, r)
        K.MENU['moment'] = ids                                   # the whole song's menu is recorded, not just the fresh ones
        self.m = next(m for m in ms if m['id'] == mid)
        sids = setup_ids(self.m, PAGE)
        spool = sids if 'setup' in K.FORCED else freshest(sids, used_ids('setup'))
        self.setup = K.pick('setup', spool, r); K.MENU['setup'] = sids
        self.text = self.m['setups'][PAGE][int(self.setup.rsplit('#', 1)[1]) - 1]
        self.kind = kind_of(self.text); K.MENU['kind'] = list(KINDS); K.CHOSEN['kind'] = self.kind
        looks = sorted(T.LOOK_W); self.look = K.pick('look', looks, r, weights=[T.LOOK_W[k] for k in looks])
        inks = sorted(T.INK_W); self.ink = K.pick('ink', inks, r, weights=[T.INK_W[k] for k in inks])
        if self.ink == 'black' and self.look not in T.BLACK_OK: self.ink = 'white'; K.CHOSEN['ink'] = 'white'
        faces = sorted(T.FACE_W); self.face = K.pick('face', faces, r, weights=[T.FACE_W[k] for k in faces])
        self.set = K.pick('set', ['card', 'block'], random.Random(seed * 31 + 7), weights=[2, 1])
        if self.set == 'block': self.paper = K.pick('paper', ['white', 'black', 'tint', 'lime'], random.Random(seed * 37 + 3), weights=[3, 1, 1, 2])
        self.duo = 'none'
        reacts = sorted(REACT_W); self.react = K.pick('react', reacts, random.Random(seed * 53 + 5), weights=[REACT_W[k] for k in reacts])
        self.head, self.tail, self.gap = T.beats(self.text)
        self.written = '\n' in self.text.strip('\n') or ' / ' in self.text
        self.cue = cue_for(self.text, self.m)
        self.t0 = round(self.m['hit'] - self.cue, 3)
        self.t1 = round(self.m['t_end'] + TAIL, 3)
        self.n = int(round((self.t1 - self.t0) * T.FPS))
        self.hit_frame = int(round(self.cue * T.FPS))
        self.caption = ' '.join(self.text.replace(' / ', ' ').split())
        self.card = None; self.after = None

    # ---- the card after the hit
    def lyric_rows(self):
        """(font, rows, ys) for the sung line set small under the setup, or None when it would leave the safe band."""
        f, rows, ys, size = self.layout()
        file, weight, _, pitch = T.FACES[self.face]
        sz = max(40, int(size * 0.52)); lf = ImageFont.truetype(os.path.join(T.REPO, 'fonts', file), sz)
        if weight: lf.set_variation_by_axes([weight])
        text = '\u201c' + self.m['line'].lower().rstrip(',.') + '\u201d'
        lrows = T.wrap(text, lf, T.SAFE_X[1] - T.SAFE_X[0] - 60)
        top = ys[-1] + size * 0.95
        lys = [top + k * sz * pitch for k in range(len(lrows))]
        if lys[-1] + sz * 0.3 > T.SAFE_Y[1] + 120 or len(lrows) > 4: return None
        return lf, lrows, lys

    def after_card(self):
        if self.after is not None: return self.after
        base = self.draw_card()
        if self.react == 'lyric':
            got = self.lyric_rows() if self.set == 'card' else None
            if got is None:                                       # no room (or the block setting): it punches in instead
                self.react = 'punch'; K.CHOSEN['react'] = 'punch'
            else:
                lf, rows, ys = got
                im = Image.fromarray(base).convert('RGBA'); layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
                sh = Image.new('L', im.size, 0); ds = ImageDraw.Draw(sh); x = sum(T.SAFE_X) / 2
                for row, y in zip(rows, ys):
                    d.text((x, y), row, font=lf, fill=self.ink_rgb() + (235,), anchor='ms'); ds.text((x, y + 3), row, font=lf, fill=255, anchor='ms')
                out = np.asarray(im.convert('RGB')).astype(np.float32)
                if self.ink == 'white':
                    s = np.asarray(sh.filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255.0
                    out = out * (1 - T.SHADOW * s[..., None])
                lay = np.asarray(layer).astype(np.float32); a = lay[..., 3:4] / 255.0
                self.after = np.clip(out * (1 - a) + lay[..., :3] * a, 0, 255).astype(np.uint8); return self.after
        if self.react == 'punch':
            h, w = base.shape[:2]; ch, cw = int(round(h / ZOOM)), int(round(w / ZOOM))
            y0, x0 = (h - ch) // 2, (w - cw) // 2
            self.after = cv2.resize(base[y0:y0 + ch, x0:x0 + cw], (w, h), interpolation=cv2.INTER_CUBIC); return self.after
        self.after = base; return self.after

    def frame(self, i):
        return self.after_card() if (i >= self.hit_frame and self.react != 'none') else self.draw_card()

    def plan(self):
        return dict(caption=self.caption, kind=self.kind, t0=self.t0, t1=self.t1, cue=self.cue, hit=self.m['hit'],
                    moment=self.m['id'], line=self.m['line'], explicit=bool(self.m.get('explicit')), page=PAGE)

    def draw(self, tmp):
        """Two stills: the setup up to the hit frame, the reacted card after it (one still when react is none)."""
        if self.react == 'none': return T.Video.draw(self, tmp)
        a, b = tmp[:-4] + '.a.png', tmp[:-4] + '.b.png'
        Image.fromarray(self.draw_card()).save(a); Image.fromarray(self.after_card()).save(b)
        if self.react == 'none':
            os.remove(a); os.remove(b); return T.Video.draw(self, tmp)
        k = self.hit_frame
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-loop', '1', '-framerate', str(T.FPS), '-i', a, '-loop', '1', '-framerate', str(T.FPS), '-i', b,
                            '-filter_complex', '[0:v]trim=end_frame=%d,setpts=PTS-STARTPTS[x];[1:v]trim=end_frame=%d,setpts=PTS-STARTPTS[y];[x][y]concat=n=2:v=1[v]' % (k, self.n - k),
                            '-map', '[v]', '-frames:v', str(self.n), '-r', str(T.FPS),
                            '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-tune', 'stillimage', '-crf', os.environ.get('CQ_CRF', '18'),
                            '-x264-params', 'ipratio=10:aq-mode=0:mbtree=0', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp])
        os.remove(a); os.remove(b)
        if r.returncode: sys.exit('encode failed')

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for k, im in enumerate(ims): sheet.paste(im, (360 * k, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.plan(), 'frames', self.n, 'hit frame', self.hit_frame); return
        tmp = out[:-4] + '.part.mp4'
        self.draw(tmp); self.mux(tmp, out)


def run():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    Video(song_dir, seed).render(out)       # the moment sets its own window: CQ_WINDOW (nightly's stretch) is not used


if __name__ == '__main__':
    run()
