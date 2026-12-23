#!/usr/bin/env python3
"""bandworlds: the two of them dancing in one take while the world is made again out of something else on every bar (close__quarters only).

    python studio/bandworlds_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1": where in the song to look first)
    python studio/bandworlds_video.py SONG_DIR SEED SHEET.png --frames 0,60,120

The band's own dance footage (studio/lofi/index.json) never stops and is never cut: on each bar line a hand touches off a change
and they, and everywhere they are, turn into thick oil paint, leaded glass, embroidery, plasticine, cut paper, neon tubes or a
woodblock print. On the drop the made world breaks to pieces and they are simply there, in the room it was filmed in; then it
starts again. The last bar turns back into the first picture, so it loops.

What was measured before this was made: the best posts this page has had (707, 350, 346 views) were the two of them, really there;
everything that put them in front of moving colours sits at ~100-120. Here they are the picture, and there is a next one to wait for.

Honest things: the one in front is in time with his own words (his clip lies where it was filmed in the song); the other one's take
is moved by whole bars, so he is on the beat. Bodies and faces are theirs: a material gets the pixels and nothing is reshaped. The
room on the drop is the footage's own wall and floor, painted in where the cut-out has no picture.
Words (knob `words`: sung): the sung words in handfuls, large, over their heads and behind them, made of what the world is made of
(bandworlds/words.py). Only lines the band has confirmed are ever printed (studio/lyrics.py); CQ_LYRICS_DRAFT=1 shows the machine's own
for a sample. `take`: film: not the dance but the band's own video for the song (bandworlds/film.json, mvcut.py): its shots and its cuts as
they are, a new stuff at every cut, the places of Paris painted, sewn and leaded behind them (places.py).
Knobs: opens (the first material: the freshness subject), pal (the colours of the places), walk (how the camera goes), drop.
Pieces: bandworlds/people.py (cut-outs, pins on the body), stuff.py (materials), sets.py (places), stage.py (camera), turns.py (changes).
Exits 3: no footage of this song long enough. numpy, OpenCV and numba only; about a second of work a frame on one core."""
import copy, json, math, os, random, shutil, subprocess, sys, tempfile
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K
import used
import lofi_lib as LIB
import lyrics
from bandworlds import people as P, stuff as S, sets as Q, stage as G, turns as T, words as D, places as Pl
W, H, FPS = 1080, 1920, 30
MATS = ['oil', 'glass', 'thread', 'clay', 'paper', 'neon', 'wood']; TOP, JACKET, LEGS, HAIR, WOOL, SKIN = P.TOP, P.JACKET, P.LEGS, P.HAIR, P.WOOL, P.SKIN
# cloth only, one colour each, so the two read apart from each other and from the place
CLOTH = dict(oil=dict(a=((.62, .16, .18), (.93, .86, .70)), b=((.13, .28, .60), (.80, .52, .22))), glass=dict(a=((.08, .46, .36), (.88, .58, .16)), b=((.74, .13, .14), (.30, .34, .74))), thread=dict(a=((.80, .24, .24), (.86, .80, .66)), b=((.88, .56, .20), (.25, .50, .46))),
             clay=dict(a=((.24, .30, .66), (.95, .88, .74)), b=((.93, .42, .28), (.42, .28, .52))), paper=dict(a=((.20, .24, .52), (.96, .90, .78)), b=((.08, .50, .54), (.90, .50, .34))))
DARK = {SKIN: S.INKS[SKIN], HAIR: S.INKS[HAIR], WOOL: S.INKS[WOOL], P.CAP: S.INKS[P.CAP]}
INKS = dict(a=dict(DARK) | ({TOP: ((.80, .27, .20), (.56, .15, .15)), JACKET: ((.36, .50, .36), (.18, .30, .26)), LEGS: ((.93, .86, .68), (.76, .64, .45))}), b=dict(DARK) | ({TOP: ((.30, .46, .40), (.16, .29, .28)), JACKET: ((.82, .30, .21), (.58, .16, .16)), LEGS: ((.89, .70, .40), (.70, .47, .25))}))
TUBES = dict(a=dict(S.TUBE) | ({TOP: (1., .28, .35), JACKET: (.45, .40, 1.), HAIR: (1., .22, .62), P.CAP: (.25, .6, 1.)}), b=dict(S.TUBE) | ({TOP: (.15, .9, 1.), JACKET: (.10, .75, .95), HAIR: (1., .50, .15), LEGS: (.75, .35, 1.)}))


# seconds of a take that are never used (a raised finger in glass reads as another one)
AVOID = {'fixation_a1': [(86.5, 88.1)]}
# shots of the band's video that another one stands in for, from so many seconds into it (one bends down against the other; both hands up, a finger each),
# and shots with a finger up
INSTEAD = {'pla_f': ('pla_b', 0.), 'pla_n': ('pla_j', .63)}; FINGERS = {'pla_h', 'pla_j', 'pla_l'}; FINE = ('thread', 'oil', 'neon')      # FINE: stuffs in which a hand keeps all its fingers


# fingers in the air: only in a stuff in which a hand keeps all its fingers (FINE), never one flat shape against a face
RAISED = {'fixation_b1': [(102.5, 103.2)], 'fixation_a1': [(84.4, 85.2)]}


def bars_of(song):
    """The bar lines. Where the song's own Ableton project is known its grid is used: it never slips (Fixation's measured beats do, at 0:85)."""
    if song.get('project_offset_sec') is not None and song.get('project_fit'): bar = 240. / round(float(song['tempo']) * 2) * 2 * float(song.get('project_scale') or 1); o = float(song['project_offset_sec']); k = math.ceil(-o / bar); return [o + bar * i for i in range(k, k + 200)], bar
    b = [float(x) for x in song.get('beat_times') or []]; return b[::4], float(np.median(np.diff(b))) * 4 if len(b) > 8 else 0.


def bass(path, t0, t1):
    """How loud the low end is in each stretch, dB."""
    import soundfile as sf
    x, sr = sf.read(path, start=int(t0 * 44100), stop=int(t1 * 44100), always_2d=True); x = x.mean(1); n = max(1, sr // 150); c = np.cumsum(np.insert(x, 0, 0)); return (c[n:] - c[:-n]) / n, sr


def length(bar): return int(np.clip(2 * round(14.5 / bar / 2), 6, 8))      # bars in a video: an even number, 12-16 s


def usable(song_dir):
    """Whether there is a long enough take of one of them to this song, with its joints found (track.py)."""
    slug = os.path.basename(os.path.normpath(song_dir)); bars, bar = bars_of(json.load(open(os.path.join(song_dir, 'song.json'))))
    return bool(bar) and any(sum(c['offset'] < b < c['offset'] + c['frames'] / c['fps'] - .1 for b in bars) > length(bar) and not c.get('outdoors') and os.path.exists(os.path.join(P.HERE, 'track', c['id'] + '.npz')) for c in LIB.clips_for(slug))


DRAFT = os.environ.get('CQ_LYRICS_DRAFT') == '1'               # samples for the band to check: the words as the machine heard them


def spoiled(c, a, b): return any(a < y and b > x for x, y in AVOID.get(c['id'], ()))


def measures(cid):
    """Running sums over a clip's frames: face not seen, arm out on the left, on the right, both hands folded low, face turned away."""
    d = np.load(os.path.join(P.HERE, 'track', cid + '.npz')); p = d['pose'].astype(float) / [8, 8, 100]; hip = p[:, 23:25, :2].mean(1); sz = np.linalg.norm(p[:, 11:13, :2].mean(1) - hip, axis=1) + 1; f = d['face'].astype(float) / 8; e = (f[:, 33] + f[:, 263]) / 2; turned = (d['seen'] <= 50) | (np.linalg.norm(f[:, 33] - f[:, 263], axis=1) < .40 * np.linalg.norm(f[:, 10] - f[:, 152], axis=1)); low = (np.linalg.norm(p[:, 15:17, :2] - hip[:, None] - [0, 20], axis=2) < .42 * sz[:, None]).all(1)
    return np.vstack([np.zeros(5), np.cumsum(np.stack([d['seen'] <= 50, d['side'][:, 0] > 14, d['side'][:, 1] > 14, low, turned], 1).astype(float), 0)])


class Video:
    def __init__(s, song_dir, seed, t0):
        s.dir, s.seed, s.slug = song_dir, seed, os.path.basename(os.path.normpath(song_dir)); s.song = json.load(open(os.path.join(song_dir, 'song.json'))); r = random.Random(seed); s.master = os.path.join(song_dir, 'master.ogg')
        opens = K.pick('opens', MATS, r); s.pal = int(K.pick('pal', [0, 1, 2], r)); s.walk = K.pick('walk', ['sway', 'orbit', 'push'], r); s.drop = K.pick('drop', ['late', 'middle'], r); s.said = K.pick('words', ['none', 'sung'], r, weights=[1, 0])
        got = s.find(t0, r)
        if not got: print('not rendered: no stretch of %s with enough footage' % s.slug); sys.exit(3)
        s.cast, s.bars, s.n, s.real, s.left, s.front = got; s.t0, s.t1 = s.bars[0], s.bars[-1]; s.N = int(round((s.t1 - s.t0) * FPS)); s.cut = [int(round((b - s.t0) * FPS)) for b in s.bars]; s.bar = (s.t1 - s.t0) / s.n
        rest = [m for m in MATS if m != opens]; r.shuffle(rest)                          # light and dark places take turns as far as they can
        dark = {'glass', 'thread', 'neon'}; seq = [opens]
        while rest: seq.append(rest.pop(next((i for i, m in enumerate(rest) if (m in dark) != (seq[-1] in dark)), 0)))
        seq = (seq * 2)[:s.n - 1]; s.mats = seq[:s.real] + ['real'] + seq[s.real:]; 
        up = lambda j: any(s.bars[j] + sh < y and s.bars[j + 1] + sh > x for c, sh in s.cast for x, y in RAISED.get(c['id'], ()))
        for j in range(s.n):
            if up(j) and s.mats[j] not in (*FINE, 'real'):
                i = next((i for i in range(s.n) if s.mats[i] in FINE and not up(i)), None)
                if i is not None: s.mats[i], s.mats[j] = s.mats[j], s.mats[i]
        K.CHOSEN['opens'] = s.mats[0]
        s.people = P.People(); s.sets, s.done = {}, {}; s.layout(); s.nearer = [s.nearest(j) for j in range(s.n)]; s.write()
        if s.said != 'none' and not s.cards:                                              # nothing the band has confirmed here: the video without words, and it says so
            print('no confirmed words in this stretch (studio/lyrics_confirmed.json): made without'); s.said = 'none'; K.drop('words'); s.layout()

    def find(s, t0, r):
        """The stretch: whole bars inside one take where the faces are seen and no arm is cut off in the middle of the picture (an arm that
        leaves the phone's picture must do it at the edge of ours, or behind the other one), near the asked-for time, fresh for this account.
        Then the other one: his own take, whole bars away. Returns the cast [(clip, seconds away)], the bars, how many, which is real, who stands left, who in front."""
        clips = [c for c in LIB.clips_for(s.slug) if not c.get('outdoors') and os.path.exists(os.path.join(P.HERE, 'track', c['id'] + '.npz'))]; bars, bar = bars_of(s.song)
        if not clips or not bar: return None
        U = used.load(); end = lambda c: c['offset'] + (c['frames'] - 1) / c['fps']; M = {c['id']: measures(c['id']) for c in clips}; found = []
        def mean(c, a, b): z = M[c['id']]; k0, k1 = int((a - c['offset']) * c['fps']), int((b - c['offset']) * c['fps']); return (z[k1] - z[k0]) / (k1 - k0)      # unseen face, cut on the left, cut on the right, hands folded low
        for c in clips:
            for i, n in [(i, n) for n in sorted({length(bar), 6}) for i in range(len(bars) - n)]:
                a, b = bars[i], bars[i + n]
                if spoiled(c, a, b): continue
                if a < c['offset'] + .02 or b > end(c) - .05: continue
                m = mean(c, a, b); f = mean(c, a, a + 1.); f0 = mean(c, a, a + .4); own = 1.2 * (n < length(bar)) + s.silent(a, b) + abs(a - t0) / 60 + 3 * m[0] + m[4] + 1.5 * f[4] + 2 * f0[4] + 1.5 * m[3] + (1.5 * used.overlap(U, c['id'], a, b) / (b - a) if U else 0); best = None
                for d in clips:
                    if d['who'] == c['who']: continue
                    for q in range(-80, 81):
                        sh = q * bar; p0, p1 = a + sh, b + sh
                        if p0 < d['offset'] + .02 or p1 > end(d) - .05 or spoiled(d, p0, p1): continue
                        o = mean(d, p0, p1); g = mean(d, p0, p0 + 1.); base = 2.5 * o[0] + o[4] + g[4] + 1.5 * o[3] + .005 * abs(q) + .25 * r.random()
                        for left in (0, 1):
                            for front in (0, 1): z = [m, o]; inner = lambda w: z[w][2 if w == left else 1]; k = base + 3 * inner(front) + .6 * inner(1 - front); best = min(best or (1e9,), (k, d['id'], sh, left, front))
                alone = 4. if any(d['who'] != c['who'] for d in clips) else 0.; found.append((own + (best[0] if best else alone), c['id'], i, best, n))
        if not found: return None
        _, cid, i, o, n = min(found, key=lambda f: f[0]); by = {c['id']: c for c in clips}; B = bars[i:i + n + 1]; cast = [(by[cid], 0.)] + ([(by[o[1]], o[2])] if o else [])
        x, sr = bass(s.master, B[0], B[-1]); lv = [10 * math.log10(float(np.mean(x[int((p - B[0]) * sr):int((q - B[0]) * sr)] ** 2)) + 1e-9) for p, q in zip(B, B[1:])]; at = range(n - 3, n - 1) if s.drop == 'late' else range(n // 2 - 1, n // 2 + 1); real = max(at, key=lambda j: lv[j] - lv[j - 1])
        return cast, B, n, real, (o[3] if o else 0), (o[4] if o else 0)

    def silent(s, a, b, mid=.5):
        """What a stretch costs when words are wanted: the share of its bars in which none may be printed."""
        if s.said == 'none': return 0.
        if not hasattr(s, '_w'): W_ = lyrics.words(s.dir, 0, 1e4, DRAFT); s._w = np.array([w[1] for w in W_]); s._new = [True] + [p[0][-1] in ',.?!' or w[0][0].isupper() or w[1] - p[1] > .8 for p, w in zip(W_, W_[1:])]
        i = int(np.searchsorted(s._w, a - .05)); mid = mid * (i < len(s._w) and not s._new[i])                 # better to come in at the start of a phrase
        return mid + 4. * float(np.mean([not ((s._w >= t) & (s._w < t + 2)).any() for t in np.arange(a, b - 1, 1.)]))

    def write(s):
        """The words of this stretch in handfuls, and the box above their heads they hang in."""
        s.cards = lyrics.cards(lyrics.words(s.dir, s.t0, s.t1, DRAFT), s.t1) if s.said != 'none' else []; s.sheets, s.ink = {}, {}; s.box = (112, 256, 968, 618)

    def said_at(s, mat, t, beat):
        """The words on screen at song time t, made of `mat`."""
        i = next((i for i, c in enumerate(s.cards) if c[0] - .07 <= t < c[1]), None)
        if i is None: return []
        if (i, mat) not in s.sheets: s.sheets[i, mat] = D.Sheet(s.cards[i], mat, s.pal if mat != 'real' else int(getattr(s, 'place', '') in ('arc', 'bas')), s.room(i))
        return s.sheets[i, mat].put(t, beat, s.ink)

    def over_pieces(s, f, t, since):
        """What is sung while the last world flies apart stays in front of its pieces."""
        w = s.said_at('real', s.t0 + t, t / s.bar * 4) if since < .62 else []; return G.front(f, w, s.cam(t)) if w else f

    def room(s, i):
        """The box handful i hangs in: down to the hair of whoever gets highest while it is up, so that no letter is behind a head."""
        if not hasattr(s, 'rooms'): s.rooms = {}
        if i not in s.rooms:
            here = getattr(s, 'now', None); y = 1e9
            for T in np.arange(s.cards[i][0], s.cards[i][1], .1):
                t = float(np.clip(T - s.t0, 0, (s.N - 1) / FPS)); s.to(t); cm = s.cam(t); A, B = [np.vstack([G.place((W / 2, H / 2), (W, H), d, cm), [0, 0, 1]]) for d in (1., .55)]
                for n, (c, sh) in enumerate(s.cast):
                    k = s.when(c, sh, s.t0 + t); f = P.frame(c['id'], k); p, fc, seen = s.people.track(c['id'])
                    if f is None: continue
                    a = np.asarray(f.getchannel('A')); h, w = a.shape; x = float(p[k - 1, :11, 0].mean()); r = .75 * float(np.median(np.linalg.norm(fc[:, 10] - fc[:, 152], axis=1))); col = a[:int(p[k - 1, 0, 1]) + 1, max(0, int(x - r)):int(x + r) + 1]; on = np.nonzero((col > 128).sum(1) > 3)[0]
                    if len(on): y = min(y, (np.linalg.inv(B) @ A @ np.vstack([s.at(n, t), [0, 0, 1]]) @ [x * W / w, on[0] * H / h, 1])[1])
            if here is not None: s.to(here)
            s.rooms[i] = (s.box[0], s.box[1], s.box[2], int(np.clip(y - 14, s.box[1] + 150, s.box[3] + 40)))
        return s.rooms[i]

    def to(s, t): s.now = t                                                          # (the film also has to turn to its shot of that moment)

    def nearest(s, j):
        """Who is drawn in front in bar j: as planned, unless his arm is cut off on the side where the other stands; then it goes behind him."""
        if len(s.cast) < 2: return 0
        cut = []
        for i, (c, sh) in enumerate(s.cast): z = measures(c['id']); k0, k1 = s.when(c, sh, s.bars[j]) - 1, s.when(c, sh, s.bars[j + 1]) - 1; cut.append((z[k1] - z[k0])[2 if i == s.left else 1] / max(1, k1 - k0))
        return s.front if cut[s.front] <= cut[1 - s.front] + .1 else 1 - s.front

    def when(s, c, sh, t): return int(np.clip(math.floor((t + sh - c['offset']) * c['fps'] + 1e-6) + 1, 1, c['frames']))

    def layout(s):
        """Where each stands and how big: from the size of their chests, so both are the same height as they are in life."""
        s.pos, s.off = [], []; two = len(s.cast) > 1; mid = []; s.lower = int(s.said != 'none')
        for c, sh in s.cast:
            p = s.people.track(c['id'])[0]; a, b = s.when(c, sh, s.t0), s.when(c, sh, s.t1); q = p[a - 1:b] * [2, 2, 1]; sz = float(np.median(np.linalg.norm((q[:, 11, :2] + q[:, 12, :2] - q[:, 23, :2] - q[:, 24, :2]) / 2, axis=1))); mid.append((q, sz, float(np.median(q[:, 11:13, 0])), float(np.median(q[:, 0, 1]))))
        left = s.left
        for i, (q, sz, x, y, *_ ) in enumerate(mid):
            k = ((610 if two else 660) if not s.lower else 545) / sz * (1.10 if i == s.front else .92); k = float(np.clip(k, .72, 1.45)); X = {(1, 1): 345, (1, 0): 735, (0, 1): 262, (0, 0): 818}[(int(i == s.front), int(i == left))] if two else 540      # the one in front stands nearer the middle, so an arm that leaves his picture leaves ours too
            Y = ((640 if i == s.front else 545) if two else 600) + s.lower * (240 if two else 200); dy = Y - y * k
            if s.lower: fh = float(np.median(np.linalg.norm(s.people.track(s.cast[i][0]['id'])[1][:, 10] - s.people.track(s.cast[i][0]['id'])[1][:, 152], axis=1))) * 2; top = (float(np.quantile(q[:, 0, 1], .06)) - 1.02 * fh) * k; dy = max(dy, min(610 - top, dy + 190))      # the highest he gets still leaves the words to be read
            if dy + H * k < H + 110: dy = H + 110 - H * k
            s.pos.append(np.array([[k, 0, X - x * k], [0, k, dy]])); c, sh = s.cast[i]; h = s.people.track(c['id'])[0][:, :13, 0]; h = (h[:, :11].mean(1) * .6 + h[:, 11:].mean(1) * .4) * 2; g = np.exp(-np.linspace(-2, 2, 17) ** 2); h = np.convolve(np.pad(h, 8, 'edge'), g / g.sum(), 'valid'); s.off.append(-.7 * k * (h - x))

    def at(s, i, t):
        """Where he is laid at t (seconds from the start): his own place, the picture following him a little as he wanders, so the other stays in sight."""
        c, sh = s.cast[i]; x = (s.t0 + t + sh - c['offset']) * c['fps']; M = s.pos[i].copy(); M[0, 2] += float(np.interp(x, np.arange(len(s.off[i])), s.off[i])); return M

    def painted(s, mat, i, k):
        c, sh = s.cast[i]; key = (mat, c['id'], k)
        if key not in s.done:
            if len(s.done) > 14: s.done.pop(next(iter(s.done)))
            f = s.people.get(c['id'], k); w = c['who']
            if mat in CLOTH: top, legs = CLOTH[mat][w]; f = S.dress(f, {(JACKET if (f.kind == JACKET).sum() > 5000 else TOP): (top, .72), LEGS: (legs, .55 if mat != 'glass' else .9)})
            o = S.neon(f, TUBES[w]) if mat == 'neon' else S.wood(f, INKS[w] if not c.get('film') or w == 'a' else INKS[w] | {JACKET: ((.33, .45, .64), (.17, .23, .40))}) if mat == 'wood' else S.PAINT[mat](f)
            if mat in ('paper', 'clay', 'thread', 'oil', 'glass'): o = Q.shadowed(o, dict(paper=20, clay=30, thread=9, oil=16, glass=14)[mat])
            p = Q.Piece(o, (0, 0), 1.); s.done[key] = (fade(p.pic), p.add)
        return s.done[key]

    def filmed(s, i, t):
        """The footage itself, as it is: ten pictures a second (in-betweens made by optical flow tore the arms). Only the exposure is lifted."""
        c, sh = s.cast[i]; k = s.when(c, sh, t); key = ('film', c['id'], k)
        if key not in s.done:
            if len(s.done) > 14: s.done.pop(next(iter(s.done)))
            z = cv2.resize(s.people.get(c['id'], k).raw, (W, H), interpolation=cv2.INTER_CUBIC); a = np.clip(S.blur(z[..., 3] / 255, 2.2) * 1.7 - .66, 0, 1); im = P.tone(1 - (1 - np.clip(z[..., :3] / 255, 0, 1)) ** (c.get('lift', 1.) ** .6)); im = np.clip(im + .45 * (im - S.blur(im, 2.4)), 0, 1); s.done[key] = fade(Q.Piece(Q.shadowed((im, a), 46), (0, 0), 1.).pic)
        return s.done[key]

    def cam(s, t):
        """One path through the whole video, whole turns of it in its length, so the end meets the start."""
        b = t / s.bar; p = (b * 4) % 1; k = math.exp(-p * 5); w = math.pi * b; tw = 2 * w / s.n * 2
        if s.walk == 'sway': x, y, z, r = 85 * math.sin(w), 18 * math.sin(2 * w), 1.09 - .07 * math.cos(w), .020 * math.sin(w + .6)
        elif s.walk == 'orbit': x, y, z, r = 95 * math.sin(w), 34 * math.cos(w), 1.10 + .06 * math.sin(tw), .026 * math.sin(tw)
        else: x, y, z, r = 60 * math.sin(tw), 14 * math.sin(w), 1.11 - .10 * math.cos(w), .018 * math.sin(tw + 1)
        return x, y, z + .016 * k, r

    def set_of(s, mat):
        if mat not in s.sets:
            for m in list(s.sets)[:-1]: s.sets.pop(m)
            s.sets[mat] = Q.BUILD[mat](random.Random(s.seed * 7 + MATS.index(mat) if mat in MATS else 1), s.pal); s.sets[mat] = calm(s.sets[mat]) if s.said != 'none' else s.sets[mat]
        return s.sets[mat]

    def picture(s, mat, t, src=None, j=0):
        """The world `mat` at t seconds; src: the footage's own time where it is not t (the first bar seen from the last)."""
        t_ = t if src is None else src; cm = s.cam(t); real = mat == 'real'; q = t_ if real else math.floor(t_ * 15 + 1e-6) / 15; who = []
        for i in sorted(range(len(s.cast)), key=lambda i: i == s.nearer[j]):
            c, sh = s.cast[i]; pic, add = (s.filmed(i, s.t0 + t_), None) if real else s.painted(mat, i, s.when(c, sh, s.t0 + t_)); who.append((pic, s.at(i, t_), add))
        f = G.look(s.set_of(mat), who, q, q / s.bar * 4, cm, s.said_at(mat, s.t0 + t_, t_ / s.bar * 4))
        if mat in ('neon', 'glass'): g = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32); g = S.blur(np.clip(g - 110, 0, None), 9) * (.55 if mat == 'neon' else .42); f = cv2.add(f, cv2.resize(np.clip(g, 0, 255).astype(np.uint8), (W, H)))
        s.cm = cm; return f

    def spot(s, t, i=0):
        """The hand that moves most at t, on the screen."""
        c, sh = s.cast[i]; k = s.when(c, sh, s.t0 + t) - 1; p = s.people.track(c['id'])[0][:, 15:17, :2]; a, b = p[max(0, k - 2)], p[min(len(p) - 1, k + 1)]; h = int(np.linalg.norm(b - a, axis=1).argmax()); z = s.at(i, t) @ np.array([*np.clip(p[k, h], [20, 20], [520, 900]) * 2, 1.]); M = G.place((W / 2, H / 2), (W, H), 1., s.cam(t)); z = M @ np.array([*z, 1.]); return np.clip(z, [60, 300], [W - 60, H - 240])

    def cover(s, mat, t, src=None):
        """Where the two are on the screen, 0-1, soft."""
        t_ = t if src is None else src; m = np.zeros((H, W, 3), np.uint8); M = np.vstack([G.place((W / 2, H / 2), (W, H), 1., s.cam(t)), [0, 0, 1]])
        for i, (c, sh) in enumerate(s.cast):
            pic = s.filmed(i, s.t0 + t_) if mat == 'real' else s.painted(mat, i, s.when(c, sh, s.t0 + t_))[0]; G.over(m, np.dstack([np.full_like(pic[..., :3], 255), np.where(pic[..., 3] > 200, 255, 0).astype(np.uint8)]), (M @ np.vstack([s.at(i, t_), [0, 0, 1]]))[:2])
        return S.blur(m[..., 0].astype(np.float32) / 255, 6)

    def frame(s, i):
        j = next(k for k in range(s.n) if i < s.cut[k + 1]); t = i / FPS; mat = s.mats[j]; since = t - s.cut[j] / FPS; out = None; tail = s.N / FPS - t; L = T.LONG
        if j and since < (L if mat != 'real' else .8) - 1e-6:
            old = s.mats[j - 1]
            if mat == 'real':
                if getattr(s, '_b', (0,))[0] != j: s._b = (j, T.Break(s.picture(old, s.cut[j] / FPS, j=j - 1), s.spot(s.cut[j] / FPS), s.seed))
                out = s.over_pieces(s._b[1].draw(s.picture('real', t, j=j), since + .035), t, since)
            else:
                if getattr(s, '_o', (0,))[0] != j: s._o = (j, T.order(mat, s.spot(s.cut[j] / FPS, j % len(s.cast)), s.seed + j))
                new = s.picture(mat, t, j=j); out = T.turn(mat, s.picture(old, t, j=j - 1), new, s._o[1], (since + .034) / L, s.cover(mat, t))
        elif j == s.n - 1 and tail <= L + 1e-6:                                             # back into the first picture, with the steps that led up to it
            m0 = s.mats[0]
            if getattr(s, '_o', (0,))[0] != 'end': s._o = ('end', T.order(m0, s.spot(s.N / FPS - L), s.seed + 99))
            src = -tail; new = s.picture(m0, t, src); out = T.turn(m0, s.picture(mat, t, j=j), new, s._o[1], 1 - (tail - 1 / FPS) / L, s.cover(m0, t, src))
        if out is None: out = s.picture(mat, t, j=j)
        return s.sign(out)

    def sign(s, f):
        if not hasattr(s, '_c'):
            from PIL import Image, ImageDraw, ImageFont
            ft = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 32); a, e = Image.new('L', (W, 80)), Image.new('L', (W, 80)); x = '%s  –  Close Quarters' % s.song.get('title', s.slug)
            for im, sw in ((a, 0), (e, 4)): ImageDraw.Draw(im).text((W / 2, 40), x, font=ft, fill=255, anchor='mm', stroke_width=sw, stroke_fill=255)
            s._c = np.asarray(a, np.float32)[..., None] / 255, S.blur(np.asarray(e, np.float32), 3)[..., None] / 255 * .62
        a, e = s._c; y0 = 1430 if s.lower else 236; g = f[y0:y0 + 80].astype(np.float32); g = g * (1 - e) + np.array([22, 16, 26]) * e; f[y0:y0 + 80] = (g * (1 - a) + np.array([255, 250, 240]) * a).astype(np.uint8); return f

    def record(s):
        if s.said == 'sung': return dict(s.record_(), words=[' '.join(w for w, _ in c[2]) for c in s.cards], words_confirmed=not DRAFT)
        return s.record_()

    def record_(s):
        seg = [[c['id'], round(s.t0 + sh, 2), round(s.t1 + sh, 2)] for c, sh in s.cast]
        return dict(K.record(), plan=dict(caption='', window=[round(s.t0, 2), round(s.t1, 2)], materials=s.mats, people=[c['who'] for c, _ in s.cast], own_credit=True, footage=[c['id'] for c, _ in s.cast], trial=True), footage=sorted({c['id'] for c, _ in s.cast}), segments=seg)


def calm(pieces):
    """Nothing flies in front of words: what crossed close to the lens passes behind them."""
    for p in pieces: p.depth = .5 if 1.2 < p.depth < 1.4 else p.depth
    return pieces


class Film(Video):
    """The band's own video (studio/bandworlds/film.json): its own shots, its own cuts, every shot in another stuff, a long one changing again
    on the bar. The place stands under the material's own sky, the words hang between the place and the two of them."""
    def find(s, t0, r):
        F = P.film(); shots = [h for h in F['shots'] if all(os.path.exists(os.path.join(P.HERE, 'track', w['clip'] + '.npz')) for w in h['who'])] if F.get('song') == s.slug else []; _, bar = bars_of(s.song); U = used.load(); key = 'mv:' + F.get('video', ''); found = []
        for i, h in enumerate(shots):
            run = [h]
            for g in shots[i + 1:]:
                if abs(g['t0'] - run[-1]['t1']) > .08: break
                run.append(g)
            for n in (8, 7):                                                                # ends on one of the video's own cuts where it can
                e = h['t0'] + n * bar
                if e > run[-1]['t1'] + .1: continue
                take = [g for g in run if g['t0'] < e - .3]; found.append((abs(h['t0'] - t0) / 8 + .6 * (min(abs(g['t1'] - e) for g in run) > .15) - .4 * len({g['place'] for g in take}) + s.silent(h['t0'], e, .1) + (2 * used.overlap(U, key, h['t0'], e) / (e - h['t0']) if U else 0) + .3 * (n < 8), h['t0'], n, take))
        if not found: return None
        _, a, n, take = min(found, key=lambda f: f[:2]); by = {c['id']: c for c in F['clips']}; s.key = key; s.scene = []; s.whole = n
        for g in take:                                                                    # a long shot is remade on its bars
            z = min(g['t1'], a + n * bar); m = max(1, int((z - g['t0']) / bar + .25)); o, skip = INSTEAD.get(g['id'], (g['id'], 0.)); u = next(h for h in shots if h['id'] == o); s.scene += [dict(shot=u, up=o in FINGERS and not skip and j == 0, a=g['t0'] + j * bar, cast=[(by[w['clip']], u['t0'] + skip - g['t0']) for w in u['who']]) for j in range(m)]
        B = [c['a'] for c in s.scene] + [a + n * bar]; N = len(s.scene); full = [j for j in range(N) if B[j + 1] - B[j] > 1.1 and s.scene[j]['shot']['place'] != 'bas']; mid = [j for j in full if .3 * N < j < .85 * N] or [j for j in full if 0 < j < N - 1] or [N // 2]; best = [j for j in mid if s.scene[j]['shot']['place'] == 'pla'] or mid; return s.scene[0]['cast'], B, N, r.choice(best), 0, 0

    def layout(s):
        s.n_ = s.n; s.bar = (s.t1 - s.t0) / s.whole; seq = [m for m in s.mats if m != 'real']; s.mats = []; i = 0
        for j in range(s.n):
            if j == s.real: s.mats.append('real')
            else: s.mats.append(seq[i % len(set(seq))]); i += 1
        for j, c in enumerate(s.scene):                                                   # the one place filmed at night is always the neon one
            if c['shot']['place'] == 'bas' and s.mats[j] not in ('real', 'neon'):
                near = [i for i in range(s.n) if s.mats[i] == 'neon' and s.scene[i]['shot']['place'] != 'bas']; i = min(near, key=lambda i: abs(i - j)) if near else None
                if i is not None: s.mats[i] = s.mats[j]
                s.mats[j] = 'neon'
        for j, c in enumerate(s.scene):                                                   # plasticine needs a face to model: only where theirs are sharp (the plaza)
            if s.mats[j] == 'clay' and c['shot']['place'] != 'pla':
                i = next((i for i in range(1, s.n) if s.scene[i]['shot']['place'] == 'pla' and s.mats[i] not in ('real', 'clay')), None)
                s.mats[j] = s.mats[i] if i is not None else next(m for m in ('oil', 'thread', 'wood') if m not in (s.mats[j - 1], s.mats[(j + 1) % s.n]))
                if i is not None: s.mats[i] = 'clay'
        for j, c in enumerate(s.scene):
            if c['up'] and s.mats[j] not in (*FINE, 'real'): s.mats[j] = next(m for m in FINE if m not in (s.mats[j - 1], s.mats[(j + 1) % s.n]))
        if 'opens' in K.CHOSEN: K.CHOSEN['opens'] = s.mats[0]
        for j in range(1, s.n):
            if s.mats[j] == s.mats[j - 1] and s.scene[j]['shot']['place'] != 'bas': s.mats[j] = next(m for m in seq if m not in (s.mats[j - 1], s.mats[(j + 1) % s.n], 'neon', 'clay'))
        if s.mats[-1] == s.mats[0]: s.mats[-1] = next(m for m in MATS if m not in (s.mats[0], s.mats[-2]))
        for c in s.scene:
            s.cast = c['cast']; s.left = 0; s.pos, s.off = [], []; s.lower = 1; who = c['shot']['who']; tall = max(w['h'] for w in who); place = c['shot']['place']; far = tall < 330 and not all(w['cut'] for w in who) or place == 'bas'
            size = ((H + 30 - (1010 if place == 'bas' else 830 if far else 850 if place == 'arc' else 800)) / tall) * (.97 if far else 1.); g = np.exp(-np.linspace(-2, 2, 13) ** 2); g /= g.sum()       # one scale for both: they stay as tall next to each other as they are
            for i, w in enumerate(who):
                k = size / w['s'] / 2; X = ((285, 795) if not far else (330, 750))[i]; p, fc, seen = s.people.track(w['clip']); hx = np.where(seen > .5, fc[:, [33, 263, 152], 0].mean(1), p[:, :11, 0].mean(1)) * 2; n = len(hx); hx = np.array([np.median(hx[max(0, a - 3):a + 4]) for a in range(n)]); x = float(np.median(hx)); foot = 1920 if w['cut'] else 1880; dy = (H + 30 if w['cut'] or far else H - 10) - foot * k; s.pos.append(np.array([[k, 0, X - x * k], [0, k, dy]])); s.off.append(-.85 * k * (np.convolve(np.pad(hx, 6, 'edge'), g, 'valid') - x))
            c['pos'], c['off'] = s.pos, s.off
        s.use(0)

    def to(s, t): s.now = t; s.use(next((k for k in range(s.n) if t * FPS < s.cut[k + 1]), s.n - 1))

    def use(s, j): c = s.scene[j]; s.cast, s.pos, s.off, s.place = c['cast'], c['pos'], c['off'], c['shot']['place']

    def nearest(s, j):
        """Whoever is larger in the picture stands nearer."""
        w = s.scene[j]['shot']['who']; return int(w[1]['h'] > w[0]['h'])

    def set_of(s, mat):
        key = (mat, s.place)
        if key not in s.sets:
            for m in list(s.sets)[:-1]: s.sets.pop(m)
            s.sets[key] = calm(Pl.build(mat, s.place, random.Random(s.seed * 7 + (MATS.index(mat) if mat in MATS else 1)), s.pal))
        return s.sets[key]

    def picture(s, mat, t, src=None, j=0):
        for i, c in enumerate(s.cards):                                                   # measured before the shot is set: it looks at other shots
            if c[0] - .07 <= s.t0 + t < c[1]: s.room(i)
        s.use(j); return super().picture(mat, t, src, j)

    def frame(s, i):
        j = next(k for k in range(s.n) if i < s.cut[k + 1]); t = i / FPS; mat = s.mats[j]; since = t - s.cut[j] / FPS; same = j and s.scene[j]['shot'] is s.scene[j - 1]['shot']; L = T.LONG if same else .24
        if j and since < (L if mat != 'real' else .8) - 1e-6:
            if mat == 'real':
                if getattr(s, '_b', (0,))[0] != j: old = s.picture(s.mats[j - 1], s.cut[j] / FPS, j=j - 1); s._b = (j, T.Break(old, np.array([W / 2, 1000.]), s.seed))
                return s.sign(s.over_pieces(s._b[1].draw(s.picture('real', t, j=j), since + .035), t, since))
            old = s.picture(s.mats[j - 1], t, j=j - 1); new = s.picture(mat, t, j=j); s.use(j)
            if getattr(s, '_o', (0,))[0] != j: s._o = (j, T.order(mat, s.spot(s.cut[j] / FPS, j % 2), s.seed + j))
            return s.sign(T.turn(mat, old, new, s._o[1], (since + .034) / L, s.cover(mat, t)))
        return s.sign(s.picture(mat, t, j=j))

    def record_(s): return dict(K.record(), plan=dict(caption='', window=[round(s.t0, 2), round(s.t1, 2)], materials=s.mats, shots=[c['shot']['id'] for c in s.scene], people=['a', 'b'], own_credit=True, footage=['montage'], trial=True), footage=[s.key], segments=[[s.key, round(s.t0, 2), round(s.t1, 2)]])


def video(song_dir, seed, t0):
    """The dance take or the band's own video, as the knob `take` says (the video only for a song that has one)."""
    slug = os.path.basename(os.path.normpath(song_dir)); has = P.film().get('song') == slug
    return Film(song_dir, seed, t0) if K.pick('take', ['dance', 'film'] if has else ['dance'], random.Random(seed + 1), weights=[1, 0] if has else [1]) == 'film' else Video(song_dir, seed, t0)


def fade(pic):
    """An arm that left the phone's picture thins out at the side, never a straight cut."""
    n = 46; k = np.clip(np.minimum(np.arange(W), np.arange(W)[::-1]) / n, 0, 1); pic = pic.copy(); pic[..., 3] = (pic[..., 3] * k[None]).astype(np.uint8); return pic


FF = ['ffmpeg', '-loglevel', 'error', '-y']
def part(a):
    """One bar, drawn by one process, kept at near-lossless quality until the end."""
    args, j, tmp = a; cv2.setNumThreads(1); s = video(*args); out = os.path.join(tmp, '%02d.mp4' % j)
    p = subprocess.Popen(FF + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '8', '-pix_fmt', 'yuv444p', out], stdin=subprocess.PIPE)
    for i in range(s.cut[j], s.cut[j + 1]): p.stdin.write(s.frame(i).tobytes())
    p.stdin.close(); p.wait(); print('bar', j, s.mats[j], flush=True); return out if not p.returncode else None


def main():
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else random.Random(int(sys.argv[2])).uniform(0, 170); args = (sys.argv[1], int(sys.argv[2]), t0); out = sys.argv[3]; s = video(*args)
    print(s.slug, 'bars', [round(b, 2) for b in s.bars], s.mats, [(c['id'], round(x, 2)) for c, x in s.cast], K.record()['knobs'], [' '.join(w for w, _ in c[2]) for c in s.cards], flush=True)
    if '--frames' in sys.argv:
        fs = [min(int(x), s.N - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = [cv2.resize(s.frame(f), (432, 768), interpolation=cv2.INTER_AREA) for f in fs]; n = 6; ims += [ims[0] * 0] * (-len(ims) % n if len(ims) > n else 0); n = min(n, len(ims)); cv2.imwrite(out, np.vstack([np.hstack(ims[a:a + n]) for a in range(0, len(ims), n)])[..., ::-1]); print('sheet', out); return
    import multiprocessing as mp
    tmp = tempfile.mkdtemp(prefix='bandworlds-'); n = max(1, min(int(os.environ.get('CQ_JOBS') or os.cpu_count() or 2), 4)); [P.frame(c['id'], 5) for c, _ in s.cast]       # fetched once, before the others look
    try:
        with mp.get_context('spawn').Pool(n, maxtasksperchild=2) as pool: parts = pool.map(part, [(args, j, tmp) for j in range(s.n)], 1)
        if not all(parts): sys.exit('a bar failed')
        open(os.path.join(tmp, 'l.txt'), 'w').write(''.join("file '%s'\n" % p for p in parts)); part_ = out[:-4] + '.part.mp4'; d = s.N / FPS
        subprocess.run(FF + ['-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'l.txt'), '-ss', '%.3f' % s.t0, '-t', '%.3f' % d, '-i', s.master, '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.01,afade=t=out:st=%.3f:d=0.02' % (d - .02), '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'medium'), '-crf', os.environ.get('CQ_CRF', '19'),
                             '-maxrate', os.environ.get('CQ_MAXRATE', '12M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '24M'), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', part_], check=True); os.replace(part_, out); json.dump(s.record(), open(out[:-4] + '.json', 'w'))
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print('done', out)


if __name__ == '__main__': main()
