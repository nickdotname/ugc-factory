#!/usr/bin/env python3
"""Stare tests: illusions that happen in your own eyes after you hold them still, to a song (a ready page:
stare.lab, paused until its Instagram account exists; see docs/brain/ready-pages.md).

    python studio/stare_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/stare_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Three kinds, all drawn here (no footage):
  colour  a landscape in opposite colours with a dot in the middle; on a beat it turns black and white, and for a few
          seconds you see it in colour (a negative afterimage). The grey picture is the real picture's lightness only.
  spiral  a spiral turning at a steady speed; on a beat a still landscape replaces it and seems to swell or shrink
          (the motion aftereffect, the "waterfall illusion").
  chaser  twelve soft discs round a cross, one missing at a time, the gap stepping round on every 16th note; held
          still, the discs fade and a disc of the opposite colour runs round (the "lilac chaser"). At the end the gap
          stops and every disc is back.
The landscapes (studio/stare/scenes.py) are drawn from shapes with a seed: lake at sunset, beach, balloons over
hills, autumn wood, tulip field, aurora, desert. Everything on screen is true of the picture (the grey one really is
grey; the chaser really has no green disc). The last 9 frames fade back into frame 0 so the reel loops. So the
first seconds are not a still in the feed, the picture starts 2.5 % large and settles to its size over the first
3.2 s (it is still for the rest of the stare, where the afterimage builds) and the dot swells a little on every kick.

Since 2026-12-19 (the niche's top stare reels run 60-75 s: a long quiet stare with the seconds counted down in large
digits; this page's own winner sat on a calm continuous sound and its losers put a rap vocal under "hold still"):
  length   long (weight 2): the stare runs to the first bar line 50-54 s in, then 9 s on the grey picture: ~60-63 s.
           short (weight 1): a bar line 8.5-10.5 s in, then 4.5 s: ~14 s. A song with less than a minute left after
           the window's start is taken from earlier; one shorter than that is rendered short (and recorded so).
           The renderer takes the seconds it needs from the window's START (CQ_WINDOW's end is not a limit).
  line     ONE calm instruction (LINES, turning with CQ_TURN like hue's question), shown for the first 5 s, then
           gone: the stare itself has nothing to read but the countdown, 150 px digits under the picture.
  payoff   the switch lands on a bar line; a short true line (PAYOFF) appears with it.
  sound    always the song WITHOUT its vocal (Drums + Bass + Other stems), the drums held low while you stare and
           let in at the switch, so the payoff is the first full hit. No stems: not rendered (exit 3).
Knobs (studio/knobs.py): kind, scene, spin (spiral in or out), length.
"""
import os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
from stare import scenes as S

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PW, PH = 900, 900                            # the picture: a square in the middle, clear of Instagram's top and bottom
PX, PY = (W - PW) // 2, 360                  # 360..1260 (1000 px at 400..1400 until 2026-12-19): room under it for 150 px countdown digits and the credit
COUNT_Y = 1352                               # the countdown's centre line
CX, CY = W // 2, PY + PH // 2                # the dot sits in the middle of the picture
BG = np.array((128, 128, 128), np.float32)   # mid grey round the picture, so nothing around it skews the afterimage
CHASER = {'lilac': ((236, 142, 236), 'green'), 'teal': ((60, 200, 200), 'pink'), 'gold': ((240, 200, 40), 'blue')}
# The one instruction, shown for the first seconds only. Calm, and none of them the losers' "stare long enough...".
# %s is the mark to look at (the dot, or the chaser's cross). A video takes the next one (CQ_TURN, nightly.py).
LINES = ['eyes on the %s.\nlet the count run out', 'rest your eyes\non the %s', 'look at the %s.\nonly the %s',
         'keep your gaze on the %s\nuntil zero', 'soften your eyes.\nstay on the %s', 'one %s. nothing else\nuntil the count ends',
         'hold the %s in view.\nblinking is fine', 'settle on the %s\nand wait for zero']
# What appears with the switch. Every line is true of the picture then on screen (grey; still).
PAYOFF = {'colour': ['this picture is grey.\nthe colour is yours', 'black and white now.\nyou are adding the colour',
                     'no colour on screen.\nonly in your eyes', 'grey pixels.\ncoloured by you',
                     'the colour you see\nis not in the picture', 'that colour is an afterimage.\nthe picture is grey',
                     'it went grey a moment ago.\nyou kept the colour'],
          'spiral': ['this picture is still.\nthe motion is yours', 'nothing here\nis moving now', 'a still picture.\nyour eyes are doing that',
                     'no pixel is moving.\nit drifts anyway', 'the drift is in your eyes.\nthe picture is still']}
LINE_SEC = 5.0                               # how long the instruction shows (it fades over the last half second)
LENGTHS = {'long': dict(switch=(50.0, 54.0), after=9.0, need=64.0), 'short': dict(switch=(8.5, 10.5), after=4.5, need=15.5)}
MAX_LEN = LENGTHS['long']['need']            # the most of a song one video takes


def turn_of(seed):
    """Which wording this video takes: the account's count of this style (CQ_TURN, nightly.py), else the seed."""
    try: return int(os.environ['CQ_TURN'])
    except (KeyError, ValueError): return int(seed)


def song_end(song_dir, song):
    """Where the song stops, in seconds (the master's length; the last beat when it cannot be read)."""
    for e in ('.ogg', '.flac', '.wav'):
        p = os.path.join(song_dir, 'master' + e)
        if os.path.exists(p):
            try:
                import soundfile as sf
                return float(sf.info(p).duration)
            except Exception: break
    bt = song.get('beat_times') or [s['end'] for s in song.get('sections', [])] or [0.0]
    return float(bt[-1])


def plan_window(length, t0, end):
    """(length, t0, t1): the stretch of the song a video of this length takes, from the window's start. A song with
    too little left after t0 is taken from earlier; one too short for the long form altogether comes out short."""
    for ln in ([length] if length == 'short' else ['long', 'short']):
        need = LENGTHS[ln]['need']
        if end >= need: s0 = max(0.0, min(t0, end - need)); return ln, s0, s0 + need
    return 'short', t0, min(end, t0 + LENGTHS['short']['need'])
SETTLE, ZOOM = 3.2, 0.025                    # the opening pull-back: seconds, and how much larger frame 0 is


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def opposite(rgb):
    """The same picture with its colours turned to their opposites and its lightness kept (so the grey that follows
    has the same light and dark): Lab with a and b negated and pushed a little further."""
    lab = cv2.cvtColor(rgb.astype(np.float32) / 255.0, cv2.COLOR_RGB2Lab)
    lab[..., 1] *= -1.35; lab[..., 2] *= -1.35
    lab[..., 0] = 22 + lab[..., 0] * 0.62          # a softer lightness range leaves room for the colour
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB) * 255, 0, 255).astype(np.float32)


def grey(rgb):
    lab = cv2.cvtColor(rgb.astype(np.float32) / 255.0, cv2.COLOR_RGB2Lab)
    L = 22 + lab[..., 0] * 0.62
    g = cv2.cvtColor(np.dstack([L, np.zeros_like(L), np.zeros_like(L)]), cv2.COLOR_Lab2RGB) * 255
    return np.clip(g, 0, 255).astype(np.float32)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        import json
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.stems_start = float(song.get('stems_start_sec') or 0)
        r = random.Random(seed)
        self.kind = K.pick('kind', ['colour', 'colour', 'spiral', 'chaser'], r)
        self.scene = K.pick('scene', sorted(S.SCENES), r, weights=[1 if s in ('aurora', 'desert', 'tulips') else 2 for s in sorted(S.SCENES)])
        self.spin = K.pick('spin', ['in', 'out'], r)
        want = K.pick('length', ['long', 'short'], r, [1, 1])   # 2026-12-19 Dylan: "some of Muse's advice and some of our own": even odds, the posts decide
        self.length, t0, t1 = plan_window(want, t0, song_end(song_dir, song))
        if self.length != want: K.CHOSEN['length'] = self.length       # the song had no minute to give: say what was made
        self.t0, self.t1 = t0, t1
        # only the knobs this kind shows are recorded (2026-11-28: the chaser recorded a scene and a stare length it never
        # used, the colour kind a spin; the learner scored them anyway). The dice are rolled either way, so nothing else moves.
        if self.kind != 'spiral': K.drop('spin')
        if self.kind == 'chaser': K.drop('scene')
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        self.kick = audio.hits(a['kicks'], n, 7.0)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())

        beats = [(b, int(round(f))) for b, f in a['beats'] if 0 <= f < n]; bf = [f for _, f in beats]
        L = LENGTHS[self.length]; lo, hi = L['switch']; after = L['after']       # what follows the stare needs its seconds
        fits = lambda f: f + after * FPS <= n
        ok = [f for b, f in beats if b % 4 == 0 and lo * FPS <= f <= hi * FPS and fits(f)]        # a bar line: the payoff lands on the one
        if not ok: ok = [f for f in bf if lo * FPS <= f <= hi * FPS and fits(f)]
        if not ok: ok = [f for f in bf if 7.5 * FPS <= f and fits(f)][-1:]
        if not ok: print('not rendered: %.1f s is too short to stare and then look (%s)' % ((t1 - t0), self.slug)); sys.exit(3)
        self.switch = ok[0]
        self.n = n = min(n, self.switch + int(round(after * FPS))); self.t1 = self.t0 + n / FPS
        self.end = n
        turn = turn_of(seed); mark = 'cross' if self.kind == 'chaser' else 'dot'
        line = LINES[turn % len(LINES)]; self.line = line % ((mark,) * line.count('%s'))
        self._turn = turn

        pic = S.draw(self.scene, PW, PH, seed)
        self.pic = pic.astype(np.float32); self.neg = opposite(pic); self.grey = grey(pic)
        self.dom = S.SCENES[self.scene][1]
        self.disc_name = K.pick('disc', sorted(CHASER), r) if self.kind == 'chaser' else None
        self.disc, self.ghost = CHASER[self.disc_name] if self.disc_name else (None, None)

        yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
        dx, dy = xx - PW / 2, yy - PH / 2
        self.rad = np.hypot(dx, dy); self.ang = np.arctan2(dy, dx)
        self.mask = np.clip((PW / 2 - 6 - self.rad) / 3.0, 0, 1)[..., None]       # the spiral's round edge

        # chaser: twelve blurred discs, drawn once each at full strength; a frame adds the eleven that are on
        if self.kind == 'chaser':
            self.discs = []
            for j in range(12):
                th = -np.pi / 2 + j * 2 * np.pi / 12
                m = np.zeros((PH, PW), np.float32)
                cv2.circle(m, (int(PW / 2 + 0.33 * PW * np.cos(th)), int(PH / 2 + 0.33 * PW * np.sin(th))), int(0.046 * PW), 1.0, -1, cv2.LINE_AA)
                self.discs.append(cv2.GaussianBlur(m, (0, 0), 0.017 * PW))
            sixteenth = self.spb / 4 * FPS
            while sixteenth < 2.6: sixteenth *= 2               # never faster than ~11 steps a second
            self.step = sixteenth
            self.beat0 = bf[0] if bf else 0

        bank = PAYOFF.get(self.kind)
        self.payoff = bank[self._turn % len(bank)] if bank else 'every disc is %s.\nthere was never a %s one' % (self.disc_name, self.ghost)
        self.f_count = font('DejaVuSansMono-Bold.ttf', 150)
        self.f_hook = font('Montserrat-ExtraBold.ttf', 60); self.f_mid = font('Figtree.ttf', 46); self.f_two = font('Montserrat-ExtraBold.ttf', 56)
        self.f_small = font('Figtree.ttf', 36); self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self._first = None

    def spiral(self, i):
        """A six-armed log spiral turning at one steady speed (adaptation needs steady motion, so not on the beat)."""
        w = 2 * np.pi * 0.55 * i / FPS * (1 if self.spin == 'out' else -1)
        v = np.sin(6 * self.ang + 9.0 * np.log(self.rad + 8.0) - 6 * w)
        v = np.clip(v * 3.0, -1, 1) * 0.5 + 0.5
        c1, c2 = np.array(self.dom, np.float32), np.array((250, 250, 245), np.float32)
        img = c2 * (1 - v[..., None]) + c1 * v[..., None]
        return img * self.mask + BG * (1 - self.mask)

    def chaser(self, i, gap=True):
        img = np.empty((PH, PW, 3), np.float32); img[:] = (176, 176, 176)
        miss = int((i - self.beat0) // self.step) % 12 if gap else -1
        cov = sum(d for j, d in enumerate(self.discs) if j != miss)
        col = np.array(self.disc, np.float32)
        return img * (1 - cov[..., None]) + col * cov[..., None]

    def picture(self, i):
        if self.kind == 'colour': return self.neg if i < self.switch else self.grey
        if self.kind == 'spiral': return self.spiral(i) if i < self.switch else self.pic
        return self.chaser(i, gap=i < self.switch)

    def draw(self, i, top=True):
        img = np.empty((H, W, 3), np.float32); img[:] = BG
        pic = self.picture(i); u = i / (SETTLE * FPS)
        if u < 1:                                                  # review 2026-11-26: 0-3 s must not be a still
            z = 1 + ZOOM * (1 - u * u * (3 - 2 * u)); M = cv2.getRotationMatrix2D((PW / 2, PH / 2), 0, z)
            pic = cv2.warpAffine(pic, M, (PW, PH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img[PY:PY + PH, PX:PX + PW] = pic
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        stare = i < self.switch
        # the fixation mark: a dot (or a cross for the chaser), and a thin ring that fills while you stare
        k = float(self.kick[min(i, self.n - 1)])
        if self.kind == 'chaser':
            d.line([(CX - 18, CY), (CX + 18, CY)], fill=(20, 20, 20), width=5); d.line([(CX, CY - 18), (CX, CY + 18)], fill=(20, 20, 20), width=5)
        else:
            rr = 9 + 4 * k                                         # swells on the kick; it stays where it is
            d.ellipse([CX - rr - 3, CY - rr - 3, CX + rr + 3, CY + rr + 3], fill=(255, 255, 255))
            d.ellipse([CX - rr, CY - rr, CX + rr, CY + rr], fill=(10, 10, 10))
        if stare:
            u = i / max(1, self.switch)
            d.arc([CX - 34, CY - 34, CX + 34, CY + 34], -90, -90 + 360 * u, fill=(255, 255, 255), width=3)
        ink, sub = (250, 250, 250), (225, 225, 225)
        if stare:
            # the one instruction, for the first seconds; then nothing to read but the count
            a = min(1.0, (LINE_SEC * FPS - i) / (0.5 * FPS))
            if a > 0:
                g = int(round(128 + (250 - 128) * a))                     # fades into the page's grey
                d.multiline_text((W / 2, 258), self.line, font=self.f_hook, fill=(g, g, g), anchor='mm', align='center', spacing=12)
            left = (self.switch - i) / FPS
            d.text((W / 2, COUNT_Y), '%d' % int(np.ceil(left)), font=self.f_count, fill=ink, anchor='mm')
        elif top:
            d.multiline_text((W / 2, 258), self.payoff, font=self.f_two, fill=ink, anchor='mm', align='center', spacing=12)
        d.text((W / 2, 1484), self.credit, font=self.f_credit, fill=sub, anchor='mm')   # inside Instagram's safe area
        return np.asarray(im)

    def sound(self, out):
        """The stretch without its vocal: Bass + Other, the drums at a quarter while you stare and whole from the switch
        (a 60 ms ramp into the bar line). Levelled by ONE gain for the whole clip (measured, to about -15 LUFS, into a
        limiter): a loudness filter that rides the level would lift the quiet stare and flatten the hit it is kept
        quiet for. False when the song has no stems here."""
        import voice
        st = voice.stems_of(self.song_dir)
        if not st: return False
        d = self.n / FPS; sw = self.switch / FPS; ss = max(0.0, self.t0 - self.stems_start)
        raw = out[:-4] + '.raw.wav'; cmd = ['ffmpeg', '-loglevel', 'error', '-y']
        for nme in ('Drums', 'Bass', 'Other'): cmd += ['-ss', '%.3f' % ss, '-t', '%.3f' % d, '-i', st[nme]]
        env = "volume='0.25+0.75*clip((t-%.3f)/0.06,0,1)':eval=frame" % (sw - 0.06)
        cmd += ['-filter_complex', '[0:a]%s[d];[d][1:a][2:a]amix=inputs=3:normalize=0[a]' % env, '-map', '[a]', '-ar', '48000', raw]
        if subprocess.run(cmd).returncode or not os.path.exists(raw): return False
        gain = max(-12.0, min(12.0, -15.0 - voice.loudness(raw)))
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw, '-af',
                            'volume=%.2fdB,alimiter=limit=0.84:level=disabled,afade=t=in:d=0.15,afade=t=out:st=%.3f:d=0.6' % (gain, max(0, d - 0.6)),
                            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out])
        os.remove(raw)
        return r.returncode == 0 and os.path.exists(out)

    def frame(self, i):
        tail = 9; o = self.draw(i, top=i < self.n - tail - 4)      # the last line clears just before the fade, so two lines never cross
        if i >= self.n - tail:
            if self._first is None: self._first = self.draw(0).astype(np.float32)
            a = (i - (self.n - tail) + 1) / (tail + 1)
            o = (o.astype(np.float32) * (1 - a) + self._first * a).astype(np.uint8)
        return o

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'switch', self.switch, 'window', (self.t0, self.t1), repr(self.line), repr(self.payoff)); return
        import voice
        if not voice.stems_of(self.song_dir):       # before any frame is drawn: this style never goes out with a vocal
            print('not rendered: no stems for an instrumental (%s)' % self.slug); sys.exit(3)
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'
        if not self.sound(aud): os.remove(tmp); sys.exit('instrumental mix failed')
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        import json
        rec = K.record(); rec['pictures'] = 'drawn in code (studio/stare/scenes.py)'
        rec['knobs']['audio'] = 'instrumental'; rec['menu']['audio'] = ['instrumental']      # always: nightly.py leaves this style's sound alone (OWN_SOUND)
        rec['plan'] = dict(t0=round(self.t0, 3), t1=round(self.t1, 3), switch=round(self.switch / FPS, 2))
        rec['lines'] = dict(line=self.line, payoff=self.payoff)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'stare')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 52.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
