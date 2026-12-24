"""The song card (the `songcard` knob): a small card over the last two and a half seconds, while the picture keeps moving.

    a drawn cover | the song's title | Close Quarters | out now on Spotify + Apple Music

2026-12-23, after @hummrmusic's product card (Dylan: virality AND conversion). It is burned in after the render, so it works
over any renderer, but only styles with a checked place in SPOTS get one: never on the thing the video is about, never on
"100% repaired", never on a puzzle's pieces, and inside Instagram's safe area (y 250-1500, x 60-930; the one exception is oddone, whose
card stands where its title was). Where it sits it covers the style's own small credit, or its title line has faded out under it
(FADES), and comes back for the loop.

- OFF until `songcard: {live: true}` in studio/nightly.yaml. Then one post in three (`share`) on the listed campaigns, on dice of
  its own (the video's seed), so no other knob comes out differently. Recorded as the knob `songcard` (on | off), only on
  videos that could have had one: learn.py compares like with like. It is NOT put on recipes.json's menu, so nightly.py does not lean on it.
- In and out on the song's beats: where the video starts in the song is found by laying its sound over the master (start_of).
  It is gone before the last 9 frames, where the renderers fade into frame 0, so a loop still closes.
- The picture is encoded once more, so a video that gets a card is first made at a much higher quality (FIRST_PASS).
- The cover is DRAWN: the real one is a photograph of the band, and niche pages never show the band.
- It states a fact. No "listen now", no "link in bio".

A sample:  python studio/songcard.py in.mp4 studio/songs/talk satisfy out.mp4
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
W, H = 1080, 1920
CW, CH, PAD = 780, 156, 72              # the card, and the room above and under it for its shadow and its way in
X0 = 150                                # its left edge: 150-930, centred on 540, clear of the buttons on the right
LAST = 3.0                              # never up earlier than this before the end
MIN_S = 8.0                             # a shorter video has none: the card would be a third of it
IN_S, OUT_S = 10 / 30.0, 10 / 30.0      # a title under it goes before the card comes, and is back only after the card has gone: never both to read at once
CLEAR = 9 / 30.0                        # gone before the loop fade
FIRST_PASS = dict(CQ_CRF='12', CQ_MAXRATE='40M', CQ_BUFSIZE='80M')
LINE = 'out now on Spotify + Apple Music'

# The card's top edge, per style, from the last frames of published videos (2026-12-23). A function gets the video's knobs.
TOP, FOOT = 238, 1344
SPOTS = {
    'satisfy':  lambda k: TOP if k.get('progress') == 'counter' else FOOT,      # with the counter, "100% repaired" is at the foot: the card takes the question's place
    'sandart':  FOOT, 'turing': FOOT,
    'wash':     lambda k: TOP if str(k.get('line')) in ('0', '3') else None,    # their counter is at the foot too; two of wash's lines and one of
    'rink':     lambda k: None if str(k.get('line')) == '1' else TOP,           # rink's are wider than the card, and would stick out on both sides
    'oddone':   TOP,                                                            # where its title was; the grid starts at y 500 and fills the rest
    'illusion': lambda k: FOOT if k.get('kind') in ('cloud', 'shadow', 'ames') else None,      # the walker's feet reach down to where the card would be
    'hollow':   FOOT, 'turbine': FOOT,
    'tinycode': 244,                                                            # its caption and the first line of code, never the picture
    'bauhaus':  FOOT,
}
# No place, on purpose: ghost (the last hidden word IS the song's title), lift (its closing line is the reveal), spinodd (six seconds, toys
# everywhere), kickgame, tests8, timing and bodybeat (still being played, or answered, at the end), freeze (not looked at yet).

LEFT = {'tinycode': 36}                                                         # its text starts at the left edge
# A title on a plain ground, wider than the card: the rows (y) that fade into the ground's own colour while the card is up.
FADES = {'satisfy': (246, 330), 'oddone': (184, 426)}


MEASURED = ('illusion',)                                                        # a tall shape (the dancer, the rocket) stands down where the card would be: looked at, video by video


def setting(cfg):
    return (cfg or {}).get('songcard') or {}


def env(cfg, campaign, style):
    """What nightly.py hands a render job: {} while the setting is off, or for a page or style without a card."""
    s = setting(cfg)
    if s.get('live') is not True or campaign not in (s.get('campaigns') or []) or style not in SPOTS: return {}
    return {'CQ_SONGCARD_SHARE': str(float(s.get('share', 1 / 3)))}


def pick(environ, style, seed, forced=None):
    """'on' | 'off', or None: this video is not part of it."""
    f = (forced or {}).get('songcard')
    if style in SPOTS and f in ('on', 'off'): return f
    if style not in SPOTS or not environ.get('CQ_SONGCARD_SHARE'): return None
    return 'on' if random.Random('songcard:%s' % seed).random() < float(environ['CQ_SONGCARD_SHARE']) else 'off'


def spot(style, knobs=None):
    s = SPOTS.get(style)
    return s(knobs or {}) if callable(s) else s


def ground(video, rows, at):
    """The plain colour beside a title, off one frame."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % at, '-i', video, '-frames:v', '1', '-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3)[rows[0]:rows[1], 4:28]
    return tuple(float(v) for v in np.median(a.reshape(-1, 3), axis=0))


# -- the song ---------------------------------------------------------------------------------------------------------
def _sound(path, sr=4000, ss=None):
    r = subprocess.run(['ffmpeg', '-v', 'error'] + (['-ss', '%.3f' % ss] if ss else []) + ['-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.float32)


def lay_over(clip, master, sr=4000):
    """(where in `master` the sound `clip` starts, seconds; how alike they are there, 0-1)."""
    n = len(clip)
    if n < sr or len(master) < n: return 0.0, 0.0
    size = 1 << int(math.ceil(math.log2(len(master) + n)))
    c = np.fft.irfft(np.fft.rfft(master, size) * np.conj(np.fft.rfft(clip, size)), size)[:len(master) - n + 1]
    e = np.concatenate([[0.0], np.cumsum(master.astype(np.float64) ** 2)]); e = np.sqrt(np.maximum(e[n:] - e[:-n], 1e-9))
    c = c / (e * (np.linalg.norm(clip) + 1e-9)); i = int(np.argmax(c))
    return i / sr, float(c[i])


def start_of(video, song_dir, dur):
    """The second of the song the video's last stretch belongs to, as the video's own start; None when its sound is not in the master."""
    m = next((p for p in (os.path.join(song_dir, 'master' + e) for e in ('.wav', '.flac', '.ogg')) if os.path.exists(p)), None)
    if not m: return None
    ss = max(0.0, dur - 7.0)
    at, like = lay_over(_sound(video, ss=ss)[:int(4000 * 6)], _sound(m))
    return at - ss if like >= 0.35 else None


def times(dur, beats=()):
    """(first frame moving, settled, starts to leave, gone) in seconds, or None when the video is too short. `beats` in video seconds."""
    if dur < MIN_S: return None
    latest = dur - CLEAR - OUT_S
    settle, leave = max(dur - LAST + IN_S, latest - 2.2), latest
    halves = sorted(list(beats) + [(a + b) / 2 for a, b in zip(beats, beats[1:])])
    for grid in (beats, halves):                                        # on the beats; in a slow song where no two fit, on the half beats
        fits = [(a, b) for a in grid for b in grid if a - IN_S >= dur - LAST and b <= latest and b - a >= 1.3]
        if fits: settle, leave = max(fits, key=lambda f: (f[1] - f[0], f[1])); break
    return settle - IN_S, settle, leave, leave + OUT_S


# -- the drawing ------------------------------------------------------------------------------------------------------
def _font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)
    if weight:
        try: f.set_variation_by_axes([weight])
        except Exception: pass
    return f


def cover(size=124):
    """EDUCATION, drawn: the painted wall and the white chalk line of the real cover, its name instead of its two people."""
    S = 496; r = random.Random(15); im = Image.new('RGB', (S, S), (44, 32, 40)); d = ImageDraw.Draw(im)
    inks = [(196, 52, 58), (226, 104, 48), (238, 178, 66), (122, 190, 92), (54, 150, 146), (72, 104, 178), (150, 72, 140), (228, 134, 156), (240, 226, 204)]
    for _ in range(1500):
        x, y, a, n = r.random() * S, r.random() * S, r.random() * math.pi, r.uniform(12, 44); w = r.randint(6, 15); c = r.choice(inks)
        k = r.uniform(.55, 1.0); c = tuple(int(v * k) for v in c); dx, dy = math.cos(a) * n / 2, math.sin(a) * n / 2
        d.line((x - dx, y - dy, x + dx, y + dy), fill=c, width=w)
    f = _font('Anton-Regular.ttf', 178); band = Image.new('L', (S, S), 0); b = ImageDraw.Draw(band)
    for word, y in (('EDU', 128), ('CATION', 344)):                     # the word itself, as big as the square lets it be
        g = f
        while g.getlength(word) > 410: g = _font('Anton-Regular.ttf', g.size - 4)
        b.text((S / 2, y), word, font=g, fill=255, anchor='mm')
    shade = Image.fromarray(cv2.GaussianBlur(cv2.dilate(np.asarray(band), np.ones((23, 23), np.uint8)), (0, 0), 7))
    im = Image.composite(Image.new('RGB', (S, S), (20, 15, 20)), im, shade.point(lambda v: int(v * .86)))
    im.paste((250, 247, 238), (0, 0), band); d = ImageDraw.Draw(im)
    pts = [(22, 26), (S - 24, 20), (S - 20, S - 24), (26, S - 20), (22, 26)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):                        # the chalk line, by hand
        q = [(ax + (bx - ax) * t / 14 + r.uniform(-3, 3), ay + (by - ay) * t / 14 + r.uniform(-3, 3)) for t in range(15)]
        d.line(q, fill=(250, 247, 238), width=8, joint='curve')
    return im.resize((size, size), Image.LANCZOS)


class Card:
    def __init__(self, title, artist='Close Quarters', left=X0, top=0, fades=None, colour=(0, 0, 0)):
        self.left, self.top = left, top; self.veil = None
        s = 3; w, h = CW + 2 * PAD, CH + 2 * PAD                       # drawn at three times the size, so its corners are smooth
        sh = Image.new('L', (w, h), 0); ImageDraw.Draw(sh).rounded_rectangle((PAD, PAD + 8, PAD + CW, PAD + CH + 8), 30, fill=150)
        sh = cv2.GaussianBlur(np.asarray(sh), (0, 0), 13)
        big = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(big); box = lambda i: tuple(v * s for v in (PAD + i, PAD + i, PAD + CW - i, PAD + CH - i))
        d.rounded_rectangle(box(0), 30 * s, fill=(74, 74, 84, 255)); d.rounded_rectangle(box(1.5), 28.5 * s, fill=(20, 20, 25, 255))
        plate = np.asarray(big.resize((w, h), Image.LANCZOS), np.float32) / 255
        self.base = np.zeros((h, w, 4), np.float32); self.base[..., 3] = sh / 255.0
        self._over(self.base, plate)
        ink = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(ink); x = PAD + 16 + 124 + 26; room = CW - 16 - 124 - 26 - 28
        size = 46
        while size > 28 and _font('Montserrat-ExtraBold.ttf', size).getlength(title) > room: size -= 1
        d.text((x, PAD + 42), title, font=_font('Montserrat-ExtraBold.ttf', size), fill=(255, 255, 255, 255), anchor='lm')
        d.text((x, PAD + 84), artist, font=_font('Figtree.ttf', 33, 600), fill=(226, 226, 232, 255), anchor='lm')
        d.text((x, PAD + 122), LINE, font=_font('Figtree.ttf', 30, 500), fill=(178, 178, 190, 255), anchor='lm')
        self._over(self.base, np.asarray(ink, np.float32) / 255)
        a = 124; m = Image.new('L', (a * 4, a * 4), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, a * 4 - 1, a * 4 - 1), 60, fill=255)
        art = np.dstack([np.asarray(cover(a), np.float32), np.asarray(m.resize((a, a), Image.LANCZOS), np.float32)]) / 255
        self.art = np.zeros((h, w, 4), np.float32); self.art[PAD + 16:PAD + 16 + a, PAD + 16:PAD + 16 + a] = art; self.art[..., :3] *= self.art[..., 3:]
        x0 = left - PAD; wide = lambda im: np.pad(im, ((0, 0), (max(0, x0), max(0, W - x0 - w)), (0, 0)))[:, max(0, -x0):][:, :W]     # as wide as the frame, so the veil fits
        self.base, self.art = wide(self.base), wide(self.art); self.mid = (left + 16 + a / 2.0, PAD + CH / 2.0); self.cx = left + CW / 2.0
        if fades:                                                       # the title's rows, soft at both ends
            y = np.arange(h, dtype=np.float32) + top - PAD
            v = np.clip(np.minimum(y - fades[0] + 8, fades[1] + 8 - y) / 8, 0, 1)
            self.veil = np.repeat(v[:, None, None], W, 1) * np.array([c / 255.0 for c in colour] + [1.0], np.float32)

    @staticmethod
    def _over(dst, src):
        """src (straight alpha) over dst (premultiplied), in place."""
        a = src[..., 3:]; dst *= 1 - a; dst[..., :3] += src[..., :3] * a; dst[..., 3:] += a

    def at(self, t, when, beats=(), rise=1):
        """The card at second t: RGBA bytes, straight alpha. rise: 1 comes up from below, -1 down from above."""
        t0, settle, leave, gone = when; h, w = self.base.shape[:2]
        if t < t0 or t >= gone: return np.zeros((h, w, 4), np.uint8)
        q = min(1.0, (t - t0) / (settle - t0)) if t < settle else min(1.0, (t - leave) / (gone - leave)) if t >= leave else None
        if q is None: p = v = 1.0
        elif t < settle: p, v = 1 - (1 - (max(0.0, q - .35) / .65 if self.veil is not None else q)) ** 3, min(1.0, q / .35)
        else: p, v = 1 - min(1.0, q / .6) ** 2, min(1.0, (1 - q) / .35)
        im = self.base; last = max([b for b in beats if b <= t + 1e-6], default=None)
        k = 1 + (.05 * math.exp(-(t - last) / .11) if last is not None and settle - .02 <= last else 0)      # the cover gives a little on each beat
        art = self.art
        if k > 1.002: art = cv2.warpAffine(art, np.float32([[k, 0, self.mid[0] * (1 - k)], [0, k, self.mid[1] * (1 - k)]]), (w, h), flags=cv2.INTER_LINEAR)
        im = im * (1 - art[..., 3:]); im[..., :3] += art[..., :3]; im[..., 3:] += art[..., 3:]
        if p < 1:
            z = .94 + .06 * p; M = np.float32([[z, 0, self.cx * (1 - z)], [0, z, h / 2 * (1 - z) + rise * 30 * (1 - p)]])
            im = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR) * min(1.0, p * 2)
        if self.veil is not None: im = im + self.veil * v * (1 - im[..., 3:])
        a = im[..., 3:]; rgb = np.where(a > 1e-4, im[..., :3] / np.maximum(a, 1e-4), 0)
        return (np.clip(np.dstack([rgb, a]), 0, 1) * 255 + .5).astype(np.uint8)


# -- burning it in ----------------------------------------------------------------------------------------------------
def _probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_packets,color_range,color_space,color_primaries,color_transfer', '-of', 'json', path], capture_output=True, text=True)
    s = json.loads(r.stdout)['streams'][0]; a, b = s['r_frame_rate'].split('/'); s['fps'] = float(a) / float(b); s['n'] = int(s['nb_read_packets']); return s


def plan(video, song_dir, info=None):
    s = info or _probe(video); dur = s['n'] / s['fps']
    if dur < MIN_S: return None
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: song = json.load(fh)
    t0 = start_of(video, song_dir, dur)
    beats = [] if t0 is None else [b - t0 for b in song.get('beat_times') or [] if 0 <= b - t0 <= dur]
    return dict(song=song, when=times(dur, beats), beats=beats, start=t0, dur=dur)


def clear(video, top, when):
    """Is the card's place empty (a dark ground) while it would be up? The last 60 rows are the style's own credit line."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % when[0], '-t', '%.3f' % (when[3] - when[0]), '-i', video, '-vf',
                        'fps=8,scale=%d:%d,crop=%d:%d:%d:%d' % (W, H, CW, CH - 60, X0, top), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    return a.size > 0 and all((f > 60).mean() < .003 for f in a.reshape(-1, CH - 60, CW))


def make(video, p, style, top):
    """This video's card."""
    f = FADES.get(style) if top == TOP else None
    return Card(p['song'].get('title', ''), p['song'].get('artist') or 'Close Quarters', LEFT.get(style, X0), top, f, ground(video, f, p['when'][0]) if f else (0, 0, 0))


def encode(src, out, info, quality, card=None, p=None):
    """src again at the quality it is posted in, with the card over it when there is one. True when it worked."""
    crf, rate, buf, preset = quality; cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src]; first = 0; count = 0
    if card is not None:
        fps, k = info['fps'], info['width'] / W; h, w = card.base.shape[:2]
        first = int(math.floor(p['when'][0] * fps)); count = min(info['n'], int(math.ceil(p['when'][3] * fps)) + 1) - first
        cmd += ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (w, h), '-r', info['r_frame_rate'], '-i', '-', '-filter_complex',
                "[1:v]setpts=PTS+%.6f/TB%s[c];[0:v][c]overlay=%d:%d:eof_action=pass:format=yuv420[v]" % (first / fps, '' if k == 1 else ',scale=iw*%.5f:-1' % k, 0, round((card.top - PAD) * k)), '-map', '[v]', '-map', '0:a?']
    for key, opt in (('color_range', '-color_range'), ('color_space', '-colorspace'), ('color_primaries', '-color_primaries'), ('color_transfer', '-color_trc')):
        if info.get(key) and info[key] not in ('unknown', 'reserved'): cmd += [opt, info[key]]
    cmd += ['-fps_mode', 'passthrough', '-c:v', 'libx264', '-preset', preset, '-crf', crf, '-maxrate', rate, '-bufsize', buf, '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', out]
    q = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(count): q.stdin.write(card.at((first + i) / info['fps'], p['when'], p['beats'], 1 if card.top > H / 2 else -1).tobytes())
    except BrokenPipeError: pass
    err = q.communicate()[1]
    if q.returncode: print('   song card: ffmpeg: ' + err.decode('utf-8', 'replace').strip()[-300:], flush=True)
    return q.returncode == 0 and os.path.exists(out) and _probe(out)['n'] == info['n']


def finish(out, song_dir, style, choice, quality):
    """After the render: the card burned in (choice 'on') and the knob written down. Returns True when the card is on the video.
    Whatever goes wrong the video stays as it was: a missing card is no reason to lose a post."""
    if choice not in ('on', 'off'): return False
    done = False; meta = out[:-4] + '.json'; tmp = out[:-4] + '.songcard.mp4'; p = None
    try:
        rec = {}
        if os.path.exists(meta):
            with open(meta, encoding='utf-8') as fh: rec = json.load(fh)
        info = _probe(out)
        top = spot(style, rec.get('knobs')); fits = top is not None and info['n'] / info['fps'] >= MIN_S
        if fits and (choice == 'on' or style in MEASURED): p = plan(out, song_dir, info)
        if fits and style in MEASURED: fits = clear(out, top, p['when'])      # asked of the `off` ones too, so the two are alike
        if fits and choice == 'on':
            done = encode(out, tmp, info, quality, make(out, p, style, top), p)
        if choice == 'on' and not done: ok = encode(out, tmp, info, quality)      # no card after all: down from the first pass's size
        else: ok = done
        if ok: os.replace(tmp, out)
        if rec and fits and (choice == 'off' or done):
            rec.setdefault('knobs', {})['songcard'] = choice
            if done: rec['songcard'] = dict(start=None if p['start'] is None else round(p['start'], 3), when=[round(x, 3) for x in p['when']])
            with open(meta, 'w', encoding='utf-8') as fh: json.dump(rec, fh, ensure_ascii=False)
    except (OSError, ValueError, KeyError, IndexError) as exc: print('   song card failed: %s: %s' % (type(exc).__name__, exc), flush=True)
    if os.path.exists(tmp): os.remove(tmp)
    return done


if __name__ == '__main__':
    src, song_dir, style, out = sys.argv[1:5]; info = _probe(src); p = plan(src, song_dir, info)
    if not p: sys.exit('too short for a card')
    top = spot(style, json.loads(os.environ.get('CQ_KNOBS') or '{}'))
    if top is None or (style in MEASURED and not clear(src, top, p['when'])): sys.exit('no place for a card on this one')
    if not encode(src, out, info, ('20', '8M', '16M', 'medium'), make(src, p, style, top), p): sys.exit(1)
    print('song card', out, 'starts at %s of the song; card %s of %.2f s' % (p['start'], [round(x, 2) for x in p['when']], p['dur']))
