#!/usr/bin/env python3
"""Style `headvoice` (2026-12-25, paused until Dylan has seen the film): "voice in our heads", the daily series of @psychedelic.station.

    python studio/headvoice_video.py SONG_DIR SEED OUT.mp4                         (knob `ep`; exit 3 when SONG_DIR is not the episode's song)
    python studio/headvoice_video.py SONG_DIR SEED SHEET.jpg --frames auto|1,3.5 [--big]
    python studio/headvoice_video.py SONG_DIR SEED SHEET.jpg --frames auto --aloud "her words" [--gran shake|nod|...]    (tomorrow's film before its voices exist)

studio/headvoice/: episodes.py the plot as data, room.py the chapel and its light, art.py the ink, voice/epN the reading (read.py). A film without a
reading is laid out with guessed times and has no voices: for stills only. The song plays once without a jump, from a loudspeaker in the chapel at
first and all round you by the end; its swell lands on `hit`."""
import json, math, os, random, re, subprocess, sys, tempfile, time
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as KN
from headvoice import episodes as EP, room as Q, sky as SKY, encore as EN
import lyrics as LY
from headvoice.art import *
from tale_video import pcm, low, loud, SR, FPS

SAY = dict(priest='#FFF1D0', red='#FF9A85', blue='#8FD6FF', inner='#FBE7FF', gran='#FFC4EE'); clean = lambda w: re.sub(r"[^a-z0-9']", '', w.lower().replace('\u2019', "'"))
OPEN = {**{c: (.92, .92) for c in 'a'}, **{c: (.5, 1.12) for c in 'e'}, **{c: (.36, 1.18) for c in 'iy'}, **{c: (.8, .58) for c in 'o'}, **{c: (.36, .45) for c in 'uwq'}, **{c: (0., .9) for c in 'mbp'}, **{c: (.12, .95) for c in 'fv'}}


# ---- what grandma does: u 0..1 through it -> how her painted face changes ---------------------------------------------
PAINTED = dict(mood=.75, brow=.15, lid=.14, lx=0., ly=.05, cheek=.7, pupil=.35)
def env(u, a=.12, b=.86): return ease(ramp(u, 0, a)) * (1 - ease(ramp(u, b, 1)))
def shake(u, t):
    """No. She looks down at them first, then slowly: left, right, left, right, and she is a painting again."""
    e = env(u, .10, .90); v = clamp((u - .10) / .78); s = -sin(v * 2 * pi * 2) * (1 - .25 * v) * (0 < v < 1); return dict(turn=1.05 * s, dx=13 * s, tilt=-4 * s, lx=-.55 * s * e, ly=.05 + .55 * e * (1 - ease(v * 3)) + .15 * e, lid=.14 + .30 * e, brow=.15 + .75 * e, mood=.75 - 1.05 * e)
def nod(u, t): e = env(u); return dict(dy=9 * e * sin(u * 6 * pi), ly=.05 + .5 * e * sin(u * 6 * pi), brow=.15 + .5 * e, mood=.75 + .2 * e)
def laugh(u, t): e = env(u); return dict(dy=-8 * e * abs(sin(t * 11)), tilt=5 * e * sin(t * 2.6), lid=.14 + .8 * e, mood=1., brow=.15 + .7 * e, say=(.75 * e * (.55 + .45 * abs(sin(t * 11))), 1.1))
def wink(u, t): e = env(u, .25, .7); return dict(tilt=5 * e, mood=.75 + .25 * e, wink=e, brow=.15 + .3 * e)
def gasp(u, t): e = env(u, .06, .85); return dict(brow=.15 + 1.2 * e, lid=.14 - .14 * e, pupil=.35 - .3 * e, dy=-8 * e, say=(.9 * e, .55), mood=.2)
def eyeroll(u, t): e = env(u); return dict(lx=1. * e * sin(u * 2 * pi), ly=.05 - .95 * e, lid=.14 + .22 * e, mood=.75 - 1. * e, brow=.15 + .3 * e, tilt=-4 * e)
def proud(u, t): e = env(u); return dict(dy=-10 * e, tilt=-3 * e, lid=.14 + .75 * e, mood=1., cheek=.7 + .3 * e)
def peer(u, t): e = env(u); return dict(ly=.05 + .9 * e, lid=.14 + .2 * e, dy=8 * e, mood=.75 - .75 * e)
def gone(u, t): return dict(gone=True)
def away(u, t): return dict(gone=True)
GRAN = dict(away=away, shake=shake, nod=nod, laugh=laugh, wink=wink, gasp=gasp, eyeroll=eyeroll, proud=proud, look=peer, gone=gone)


# ---- the reading -----------------------------------------------------------------------------------------------------
class Reading:
    """Every line cut out of the one conversation, at the quietest point beside its border, and laid on the film with the episode's own silences."""
    def __init__(s, vd, lines, lead=.12):
        s.lines, s.clips, s.shapes, t = [], [], {}, lead; d = None
        if vd and os.path.exists(os.path.join(vd, 'read.json')):
            with open(os.path.join(vd, 'read.json')) as f: d = json.load(f)
            y = pcm(os.path.join(vd, 'read.mp3')); n = SR // 100; e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); e = np.convolve(e, np.ones(4) / 4, 'same'); cut = [0.]
            if len(d['segments']) != len(lines): sys.exit('the kept reading has %d lines, the episode %d' % (len(d['segments']), len(lines)))
            for a, b in zip(d['segments'], d['segments'][1:]): j = int(a[1] * 100); lo = j - 10; cut.append((lo + int(np.argmin(e[lo:j + 16]))) / 100)
            cut.append(len(y) / SR)
        s.voiced = bool(d)
        for i, (who, text, _how, gap) in enumerate(lines):
            ws, keys = [], []
            if d:
                a, b, i0, i1 = d['segments'][i]; word, on, tag = '', None, 0
                for ch, x, z in zip(d['chars'][i0:i1] + ' ', d['at'][i0:i1] + [b], d['end'][i0:i1] + [b]):
                    if ch == '[': tag = 1
                    if not tag:
                        if ch == ' ':
                            if re.search(r'\w', word): ws.append((word, on, end))
                            word, on = '', None
                        else: on = x if on is None else on; word += ch; end = z if ch.isalnum() else end; keys.append((x, z, ch.lower()))
                    if ch == ']': tag = 0
                if [clean(w[0]) for w in ws] != [clean(w) for w in text.split()]: sys.exit('line %d was read as %s' % (i, ws))
                q = e[int(cut[i] * 100):int(cut[i + 1] * 100)]; on_ = np.where(q > .05 * q.max())[0]; c0 = max(cut[i], min(ws[0][1], cut[i] + on_[0] / 100) - .05); last = [j for j in on_ if j / 100 + cut[i] < ws[-1][2] + .35][-1]; c1 = min(cut[i + 1], max(cut[i] + last / 100 + .10, ws[-1][2]))
                v = y[int(c0 * SR):int(c1 * SR)].copy(); m = int(.008 * SR); v[:m] *= np.linspace(0, 1, m); m = int(.05 * SR); v[-m:] *= np.linspace(1, 0, m); v *= 10 ** (min(24, {'inner': -17.5, 'priest': -18.}.get(who, -18.) - loud(np.stack([np.pad(v, (0, SR // 2))] * 2, -1))) / 20)      # every line as loud as the next, whispered or not
                s.clips.append((who, t, v)); off = t - c0; dur = c1 - c0; ws = [(w, x + off, z + off) for w, x, z in ws]; keys = [(x + off, z + off, c) for x, z, c in keys]
            else:
                x = t
                for w in text.split(): n = .10 + .062 * len(w) + (.45 if w.endswith('...') else 0); ws.append((w, x, x + n * .9)); keys += [(x + n * .8 * j / len(w), x + n * .8 * (j + 1) / len(w), c.lower()) for j, c in enumerate(w)]; x += n + .05
                dur = x - t
            s.lines.append(dict(who=who, text=text, a=t, b=t + dur, words=ws)); s.shapes.setdefault(who, []).extend(keys); t += dur + gap
        s.end = t; s.env = {}
        for who, a, v in s.clips:
            n = SR // 100; q = np.sqrt((v[:len(v) // n * n].reshape(-1, n) ** 2).mean(1)); o = s.env.setdefault(who, np.zeros(9000)); j = int(a * 100); o[j:j + len(q)] = np.clip(q / (np.percentile(q, 88) + 1e-6), 0, 1.15)

    def mouth(s, who, T):
        """(how open, how wide): the letter being said, no wider than the voice is loud."""
        O = W_ = n = 0
        for dt in (-.045, 0, .045):
            c = next((c for a, b, c in s.shapes.get(who, ()) if a <= T + .03 + dt < b), None)
            if c and c.isalpha(): o, w = OPEN.get(c, (.30, 1.0)); O += o; W_ += w; n += 1
        if not n: return 0., 1.
        g = float(s.env[who][min(int((T + .02) * 100), 8999)]) if who in s.env else .9; return O / 3 * clamp(1.5 * g, 0, 1.05), W_ / n


class Film:
    def __init__(s, ep, song_dir, data=None):
        s.ep, s.d = ep, data or EP.E[ep]; d = s.d; s.dir = song_dir; s.R = R = Reading(None if data else os.path.join(HERE, 'headvoice', 'voice', 'ep%d' % ep), d['lines'], d.get('lead', .12)); s.L = R.lines; s.dur = round((s.L[-1]['b'] + .3 + d['tail']) * FPS) / FPS
        with open(os.path.join(song_dir, 'song.json')) as f: s.song = json.load(f)
        s.hit = s.at(d['hit']); s.shots = [(s.at(a), [(s.at(x), np.array(c, 'f8')) for x, c in cams], o) for a, cams, o in d['shots']]; s.hold = [(s.at(a), s.at(b)) for a, b in d['hold']]; s.t0 = max(0., d['swell'] - s.hit) if 'rap' not in d else d['rap']['intro']
        s.rap = None
        if 'rap' in d: s.verse()
        s.trip = [(s.at(a), v, n) for a, v, n in d['trip']]; s.room = [(s.at(a), v, n) for a, v, n in d['room']]; s.gran = [(s.at(a), g, n) for a, g, n in d['gran']]; s.tracks = {}
        for a, who, ch in d['act']:
            for key, v in ch.items(): s.tracks.setdefault((who, key), []).append((s.at(a), v))
        for v in s.tracks.values(): v.sort()
        y = s.music(1)[:, 0] if s.rap else pcm(os.path.join(song_dir, 'master.ogg'), s.t0, s.dur + 1); n = SR // 100; e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); e = np.convolve(np.pad(e, (20, 20), 'edge'), np.hanning(41) / np.hanning(41).sum(), 'valid'); s.lev = np.clip(e / (np.percentile(e, 97) + 1e-6), 0, 1); s.caps = s.captions()

    def at(s, a):
        """'L9:just-.15' -> seconds."""
        m = re.fullmatch(r'(?:(end)|S(\d+\.?\d*)|L(\d+)(\.end|:[a-z\']+)?|(\d*\.?\d+))([+-]\d*\.?\d+)?', a)
        if not m: raise ValueError(a)
        end, song, i, part, num, off = m.groups()
        if end: v = s.dur
        elif song: v = s.hit + float(song) - s.d['swell']                                  # 'S59.6': that second of the song, after the drop
        elif num: v = float(num)
        else: l = s.L[int(i)]; v = l['a'] if not part else l['b'] if part == '.end' else next(x for w, x, _ in l['words'] if clean(w) == part[1:])
        return max(0., v + float(off or 0))

    # ---- the verse she raps (`rap`) ---------------------------------------------------------------------------------
    def verse(s):
        """The confirmed words of the verse on their proven times, in handfuls, and her mouth on them."""
        import sync_check
        r = s.d['rap']; a, b = r['words']; W = LY.words(s.dir, a, b + .35); s.rap = [w for w in W if w[1] < b]
        if not s.rap or not all(w[2] for w in s.rap) or not sync_check.window_ok(s.dir, a, b): sys.exit('the times of this verse are not proven')
        y = pcm(os.path.join(s.dir, 'stems', 'Vocals.ogg'), 0, b + 2); n = SR // 100; q = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); s.rapenv = np.clip(q / np.percentile(q[int(a * 100):int(b * 100)], 85), 0, 1.15); s.rapkeys = []
        for w, z in zip(s.rap, [x[1] for x in s.rap[1:]] + [b + .1]): e = min(z, w[1] + .11 * len(w[0])); s.rapkeys += [(w[1] + (e - w[1]) * j / len(w[0]), w[1] + (e - w[1]) * (j + 1) / len(w[0]), c.lower()) for j, c in enumerate(w[0])]
        s.rapcards = LY.cards(s.rap, b + .1, 4, 17)

    def sung(s, T): return s.d['swell'] + T - s.hit

    def rapmouth(s, T):
        t = s.sung(T) + .02; O = W_ = n = 0
        for dt in (-.03, 0, .03):
            c = next((c for a, b, c in s.rapkeys if a <= t + dt < b), None)
            if c and c.isalpha(): o, w = OPEN.get(c, (.34, 1.0)); O += o; W_ += w; n += 1
        if not n: return 0., 1.
        return min(1., O / 3 * clamp(1.8 * float(s.rapenv[min(int(t * 100), len(s.rapenv) - 1)]), .25, 1.15)), W_ / n

    def music(s, ch):
        """The song under this film: its own quiet beginning up to `quiet`, silence, and the verse from the drop on."""
        n = int((s.dur + 1) * SR); q = int(s.at(s.d['rap']['quiet']) * SR); h = int(s.hit * SR); o = np.zeros((n, ch), 'f4'); m = os.path.join(s.dir, 'master.ogg'); r = lambda *a: pcm(m, *a, ch).reshape(-1, ch)
        a = r(s.t0, q / SR + .1)[:q]; f = int(.5 * SR); a[-f:] *= np.linspace(1, 0, f)[:, None]; o[:len(a)] = a; b = r(s.d['swell'], s.dur - s.hit + .5); e = int(.004 * SR); b[:e] *= np.linspace(0, 1, e)[:, None]; o[h:h + len(b)] += b[:n - h]; return o

    def levat(s, T): return float(s.lev[min(int(T * 100), len(s.lev) - 1)])

    def captions(s):
        o = []
        for l in s.L:
            cur, G = [], []
            for w in l['words']:
                if cur and (k.width(' '.join(x[0] for x in cur + [w]), WORDS, 84) > 900 or cur[-1][0][-1] in '.,?!' and (l['who'] != 'red' or s.ep > 1)): G.append(cur); cur = []
                cur = cur + [w]
            G.append(cur)
            for i, g in enumerate(G): o.append(dict(who=l['who'], a=g[0][1] - .04, b=G[i + 1][0][1] - .04 if i + 1 < len(G) else l['b'] + .35, text=' '.join(x[0] for x in g), words=g))
        for x, y in zip(o, o[1:]): x['b'] = min(x['b'], y['a'])
        s.big = [dict(a=s.hit + a - s.d['swell'] - .03, b=s.hit + b - s.d['swell'], words=[(re.sub(r'(?i)fuck', 'f***', w), s.hit + t - s.d['swell']) for w, t in ws]) for a, b, ws in s.rapcards] if s.rap else []
        for x, y in zip(s.big, s.big[1:]): x['b'] = min(x['b'], y['a'])
        return o

    def world(s, T): return T - sum(max(0., min(T, b) - a) for a, b in s.hold)

    def pose(s, who, T):
        o = {}
        for (w, key), v in s.tracks.items():
            if w != who: continue
            x = REST[key]
            for a, y in v:
                if T < a and a > 0: break
                u = 1. if a <= 0 else ramp(T, a, a + (.26 if key in ('turn', 'tilt', 'dx', 'dy', 'plead', 'cup') else .16)); x = lerp(x, y, back(u, 1.4) if key in ('tilt', 'brow', 'dy', 'turn') else ease(u))
            o[key] = x
        if s.rap and 'bob' in s.d and s.at(s.d['bob'][0]) <= T < s.at(s.d['bob'][1]) and who in s.d['bob'][2:]: b = (s.sung(T) - 54.12) * 1.5; o['dy'] = o.get('dy', 0) + 15 * (1 - ease((b % 1) / .8)); o['tilt'] = o.get('tilt', 0) + 4 * sin(pi * b)       # they cannot help it
        if who == 'red' and o.get('sweat'): o['dx'] = o.get('dx', 0) + 1.1 * o['sweat'] * sin(T * 27)            # he is shaking a little
        return o

    def state(s, T):
        i = max(j for j, q in enumerate(s.shots) if q[0] <= T + 1e-6); a, cams, o = s.shots[i]; t = s.world(T); c = cams[0][1]
        for (x, p), (y, q) in zip(cams, cams[1:]):
            if T >= x: u = ramp(T, x, y); c = p + (q - p) * (ease(u) if len(cams) > 2 else .5 * u + .5 * ease(u))
        c = c + np.array([5 * sin(t * .8), 4 * sin(t * 1.1 + 1), 0, .25 * sin(t * .6)]) * (0 if o.get('real') else 1); k0 = k1 = 0.; w = 1.
        for x, v, n in s.trip:
            if T >= x: k0, k1, w = (k1 if x > 0 or not s.rap else v), v, ramp(T, x, x + n)
        fl = {}
        for x, v, n in s.room:
            for key, y in v.items():
                if T >= x: fl[key] = lerp(fl.get(key, 0.), y, ease(ramp(T, x, x + n)))
        inner = float(s.R.env['inner'][min(int(T * 100), 8999)]) if 'inner' in s.R.env else 0.; lev = float(s.lev[min(int((t if any(x <= T < y for x, y in s.hold) else T) * 100), len(s.lev) - 1)]); real = o.get('real'); kk = lerp(k0, k1, ease(w)); dm = 0.
        if 'dim' in o: x, y = map(s.at, o['dim']); dm = ease(ramp(T, x, y))
        if o.get('card'): dm = .55 if not s.d.get('card') else .12
        g = dict(PAINTED); extra = {}
        for x, name, n in s.gran:
            if x <= T < (s.at(s.d['back']) if name == 'away' else x + n) or name == 'gone' and T >= x: extra = GRAN[name]((T - x) / n, T); g.update({q: v for q, v in extra.items() if q in REST or q == 'wink'})
        st = 'steal' in s.d and T >= s.at(s.d['steal']); g['elf'] = st
        say = {w_: s.R.mouth(w_, T) for w_ in ('red', 'blue', 'priest')}; say['gran'] = extra.get('say', (0., 1.)); P = {w_: s.pose(w_, T) for w_ in ('red', 'blue', 'priest')}; say.update({w_: (max(say[w_][0], P[w_]['gape']), lerp(say[w_][1], .95, P[w_]['gape'])) for w_ in P if P[w_].get('gape')}); talk = {w_: say[w_][0] for w_ in ('red', 'blue', 'priest')}
        for w_ in P: P[w_]['brow'] = P[w_].get('brow', 0) + .22 * talk[w_]; P[w_]['dy'] = P[w_].get('dy', 0) - 5 * talk[w_]
        if real: k0 = k1 = 0.; w = 1.; fl = {}; kk = 0.
        return dict(t=t, cam=tuple(c), trip=k0, trip1=k1, wave=w, swell=0. if real else lev * (.35 + .65 * kk), soft=o.get('soft', 0) if o.get('focus') != 'gran' else max(o.get('soft', 0), 9 * dm), far=o.get('far', 0), nofig=bool(o.get('nofig')), focus=o.get('focus', 'pair'), red=P['red'], blue=P['blue'], pri=P['priest'],
                    gran=g, say=say, rings=1., frozen=any(x <= T < y for x, y in s.hold), gone=bool(extra.get('gone')) and not real or 'creak' in s.d and T >= s.at(s.d['creak']) + .95, lean=0 if real else 1.25 * max(0, kk - .2) + .5 * inner * kk, lamp=dm, dim=dm, flowers=fl, priest=True, bare=st, arms=bool(o.get('arms')), **s.box(T, o), since=a, sky=bool(o.get('sky')), clear=bool(o.get('clear')), pews=bool(o.get('pews')))

    def box(s, T, o):
        """The casket: how much the lid jumps at each knock, how far it opens, how far his hat is out."""
        if not o.get('box'): return dict(box=False)
        kn = max([math.exp(-(T - s.at(a)) * 11) * abs(math.cos((T - s.at(a)) * 26)) for a in s.d['knocks'] if T >= s.at(a)] + [0.]); c = T - s.at(s.d['creak']) + s.d.get('creaked', 0)
        if o.get('shut'): return dict(box=True, knock=0., lift=0., hatout=0.)
        return dict(box=True, knock=kn, lift=ease(ramp(c, 0, 1.1)), hatout=back(ramp(c, 1.0, 1.45)) if c > 1. else 0.)

    def surf(s, p, T, st):
        """Grandma goes past on an aeroplane: once across the chapel, once close to us; or she waits there for them (hover)."""
        c = dict(Q.GRAN, hat='elf') if st['bare'] else Q.GRAN
        for a, n, how in s.d.get('surf', ()):
            u = (T - s.at(a)) / n
            if not 0 <= u <= 1: continue
            near = how == 'near'; d = -1 if near else 1; z = 1.55 if near else .92; X = 540 + d * (u - .5) * (2500 if near else 1750); Y = (900 if near else 800) - 210 * sin(pi * u) * (1 if not near else .5) + 14 * sin(T * 9); lean = d * (-13 * cos(pi * u) if not near else 7 - 12 * u); say = (.42 + .3 * abs(sin(T * 8)), 1.1); face = dict(turn=.55, lx=.8)
            if how == 'hover': t = T - s.at(a); d = -1; z = 1.12; X = 640 + 900 * (1 - ease(ramp(t, 0, .55))); Y = 730 + 16 * sin(T * 6); lean = 5 * sin(T * 3) - 8 * (1 - ease(ramp(t, 0, .7))); say = s.R.mouth('gran', T); face = dict(turn=.35, lx=.7, ly=.5)
            if how != 'hover':
                for i in range(7): q = ((T * 1.9 + i * .37) % 1); yy = Y - 260 * z + 95 * i * z; p.poly([(X - d * (420 + 330 * q) * z, yy), (X - d * (760 + 330 * q) * z, yy + 6)], False).line('#FFFFFF', 7 * z, .5 * (1 - q))
            with p.at(X, Y, lean, z * d, z):
                w = sin(T * 7); SKY.plane(p, T, [(0, c, {**PAINTED, 'mood': 1., 'lid': .30, 'brow': .9, 'cheek': 1., 'tilt': 4 * w, **face}, say, .92)])
                q = Pen
                sleeve(p, (-96, 96), (-200, 60), (-290, -30 + 16 * w), 62, Q.GRAN['coat'], Q.GRAN['skin'], .9, -60, 1); sleeve(p, (96, 96), (200, 70), (296, -10 - 16 * w), 62, Q.GRAN['coat'], Q.GRAN['skin'], .9, 60, -1)

    def fly(s, T, st):
        """The three of them outside. He screams, then he does not want it to end."""
        i = max(j for j, q in enumerate(s.shots) if q[0] <= T + 1e-6); a, n = s.d['loop']; a = s.at(a); u = clamp((T - a) / n); loop = u * u * (3 - 2 * u); joy = ease(ramp(T, a - .3, a + .8)); up = dict(turn=.45, lx=.8, sweat=0.)
        red = {**up, 'mood': -.6 + 1.6 * joy, 'brow': 1.2, 'pupil': .5 * joy, 'lid': 0., 'knit': .8 * (1 - joy), 'tilt': -6}; blue = {**up, 'mood': -.8 + 1.8 * joy, 'brow': 1.3, 'pupil': .4 * joy, 'lid': 0., 'knit': .9 * (1 - joy), 'tilt': -9}
        sr = max(s.R.mouth('red', T), (.85 * joy * (.7 + .3 * abs(sin(T * 9))), 1.1)); sb = ((.8 - .1 * joy) * (.8 + .2 * abs(sin(T * 11))), 1.); sg = max(s.R.mouth('gran', T), (.5 * joy, 1.1))
        return SKY.fly(T, T - s.shots[i][0], float(s.lev[min(int(T * 100), len(s.lev) - 1)]), [(-330, dict(Q.BLUE, hat='none'), blue, sb, .66), (-60, Q.RED, red, sr, .66), (235, dict(Q.GRAN, hat='elf'), {**PAINTED, **up, 'mood': 1., 'lid': .2, 'brow': .9, 'cheek': 1.}, sg, .72)], loop)

    def draw(s, T):
        st = s.state(T); do = next(o for x, _c, o in reversed(s.shots) if x <= T + 1e-6).get('do')
        if do and do != 'hill': EN.SCENES[do](s, T, st)
        img = EN.hill(s, T, st) if do == 'hill' else s.fly(T, st) if st['sky'] else Q.paint(st)
        if 'shade' in st: x = np.arange(W, dtype='f4')[None, :, None]; img = img * (1 - .42 * np.exp(-((x - st['shade']) / 260) ** 2))               # her shadow going over them
        if st.get('shake'): img = cv2.warpAffine(img, np.float32([[1.03, 0, -16], [0, 1.03, -28 + st['shake']]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        if s.d.get('surf') and not st['sky'] and st['trip1'] > 0:
            q = Pen(); s.surf(q, T, st); img = k.over(img, q.layer())
        p = Pen(); s.print(p, T); img = k.over(img, p.layer()); return (np.clip(img * k.paper(3, .020, .010), 0, 1) * 255).astype(np.uint8)

    def print(s, p, T):
        """Everything written: the hook, the words by who says them, the last question, the song."""
        d = s.d; h = s.at(d['hook']); card = next((q for q in s.shots if q[2].get('card')), None)
        if T < h - .1 and not d.get('said'):
            q = 1 - ease(ramp(T, h - .35, h - .1)); a, b, c = d.get('hooks', EP.HOOK)
            for tx, y, z, col in ((a, 262, 92, CREAM), (b, 352, 92, CREAM), (c, 440, 74, '#FFD84A')): z = min(z, 940 / k.width(tx, WORDS, 1)); title(p, tx, 540, y, z, col, WORDS, 24, q)
        for c in s.caps:
            if not c['a'] <= T < c['b']: continue
            z = min(84, 940 / k.width(c['text'], WORDS, 1)); u = ramp(T, c['a'], c['a'] + .12)
            if c['who'] == 'inner': s.inner(p, c, T); continue
            with p.at(540, 1500, 0, .88 + .12 * back(u)): title(p, c['text'], 0, 0, z, SAY[c['who']], WORDS, 25)
        for tx, a, b, y, z in d.get('said', ()):                                              # what they wrote, as they wrote it
            a, b = s.at(a), s.at(b)
            if a <= T < b:
                u = back(ramp(T, a, a + .22)) if a > 0 else 1.; u *= 1 - ease(ramp(T, b - .16, b)); fire = tx.endswith('\U0001F525'); tx = tx.rstrip('\U0001F525 '); R = k.wrap(tx, WORDS, z, 800); n = max(k.width(r, WORDS, z) for r in R); v = 1.16 * z
                with p.at(540, y, (-1.6, 1.2)[len(tx) > 20], u):
                    f = 74 if fire else 0; m = n + 84 + f; hh = v * len(R) + 40; box(p, -m / 2, -hh / 2, m, hh, CREAM, 30, 11); p.poly([(-m / 2 + 60, hh / 2 - 4), (-m / 2 + 52, hh / 2 + 38), (-m / 2 + 118, hh / 2 - 4)], False).both(CREAM, INK, 11); p.box(-m / 2 + 56, hh / 2 - 22, 66, 18).fill(CREAM)
                    for i, r in enumerate(R): p.text(r, -f / 2, -hh / 2 + 20 + v * (i + .80), z, WORDS, INK)
                    if fire:
                        with p.at(m / 2 - 70, hh / 2 - 34, 3 * sin(T * 7), 1.): p.soft([(0, 0), (-32, -16), (-34, -50), (-14, -78), (-8, -58), (4, -104), (30, -60), (36, -28), (24, -6)]).both('#F0812E', INK, 7); p.soft([(2, -4), (-14, -18), (-8, -40), (4, -60), (18, -34), (16, -14)]).fill('#FFD84A')
        if d.get('said') and T < s.at(d['said'][0][2]):
            q = 1 - ease(ramp(T, s.at(d['said'][0][2]) - .16, s.at(d['said'][0][2])))
            for tx, y, col in ((d['hooks'][0], 262, CREAM), (d['hooks'][1], 346, '#FFD84A')): title(p, tx, 540, y, min(84, 940 / k.width(tx, WORDS, 1)), col, WORDS, 24, q)
        for c in s.big:                                                                     # the verse: the same letters, bigger, each word as she says it
            if c['a'] <= T < c['b']:
                tx = ' '.join(w for w, _ in c['words']); z = min(136, 960 / k.width(tx, WORDS, 1)); x = 540 - k.width(tx, WORDS, z) / 2
                for w, t in c['words']:
                    n = k.width(w, WORDS, z); u = ramp(T, t - .03, t + .10)
                    if u > 0:
                        with p.at(x + n / 2, 1500, 0, .72 + .28 * back(u, 2.4)): title(p, w, 0, 0, z, '#FFFFFF' if T < t + .22 else SAY['gran'], WORDS, 27)
                    x += n + k.width(' ', WORDS, z)
        if card and T >= card[0] + .25:
            q = back(ramp(T, card[0] + .25, card[0] + .55)); a, b, c = d.get('end', EP.END)
            cy = d.get('card', 0)
            with p.at(540, 1290 + cy, -1.2, q):
                box(p, -470, -150, 940, 268, CREAM, 34, 11); z = min(108, 820 / k.width(a, WORDS, 1)); p.text(a, 0, -44, z, WORDS, INK); p.poly([(-330, 72), (330, 72)], False).line(INK, 13)
                if (T * 1.1) % 1 < .55: p.box(-322, -14, 9, 72).fill('#DE342C')
            u = ease(ramp(T, card[0] + .7, card[0] + .95)); title(p, b, 540, 1492 + cy, 68, '#FFD84A', WORDS, 23, u); title(p, c, 540, 1568 + cy, 68, '#FFD84A', WORDS, 23, u)
        title(p, '%s / close quarters' % s.song['title'].lower(), 540, 1650, 31, CREAM, SMALL, 9)

    def inner(s, p, c, T):
        """The voice: no box and no ink, thin slanted letters that float in light, each a little late."""
        tx = c['text'].lower(); f = 'Fraunces-Italic.ttf'; z = min(128, 900 / k.width(tx, f, 1, .03)); w = k.width(tx, f, z, .03 * 1); x = 540 - (k.width(tx, f, z) + .03 * z * (len(tx) - 1)) / 2; out_ = 1 - ease(ramp(T, c['b'] - .2, c['b'])); a0 = ease(ramp(T, c['a'], c['a'] + .3)) * out_; glow(p, 540, 1470, w * .72 + 130, '#2A0F4A', .85 * a0, 165)
        for i, ch in enumerate(tx):
            u = ease(ramp(T, c['a'] + .018 * i, c['a'] + .30 + .018 * i)) * out_; y = 1496 + 11 * sin(T * 2.6 - i * .42) + 26 * (1 - u); n = k.glyph(f, ch)[0] * z
            for w_, col, al in ((30, '#C86BFF', .20), (15, '#FF9BE0', .32)): p.letters(ch, x, y, z, f, 'l'); p.line(col, w_, al * u)
            p.letters(ch, x, y, z, f, 'l'); p.line('#3A1458', 5, u, keep=True); p.fill('#FFFFFF', u); x += n + .03 * z
        if c is next(q for q in s.caps if q['who'] == 'inner'): title(p, '(inside their heads)', 540, 1364, 40, '#E9C8FF', SMALL, 10, a0)

    # ---- sound -------------------------------------------------------------------------------------------------------
    def sound(s, wav):
        from scipy.signal import fftconvolve
        n = int(s.dur * SR); t = np.arange(n) / SR; fit = lambda y: np.pad(y[:n], ((0, max(0, n - len(y))), (0, 0))); song = fit(pcm(os.path.join(s.dir, 'master.ogg'), s.t0, s.dur + .1, 2)); r = np.random.RandomState(1); m = int(1.7 * SR)
        ir = r.standard_normal((m, 2)) * np.exp(-np.arange(m) / SR * 4.0)[:, None]; ir[:int(.012 * SR)] = 0; ir = low(ir.astype('f4'), 5200, 1); ir /= np.sqrt((ir ** 2).sum(0)); rev = lambda y: np.stack([fftconvolve(y if y.ndim == 1 else y[:, c], ir[:, c]) for c in (0, 1)], 1)[:n].astype('f4')
        box_ = low(low(song.mean(1), 2600), 190, 2, 'high'); far = box_[:, None] * .75 + .6 * rev(box_); far = far * (np.sqrt((song ** 2).mean()) / (np.sqrt((far ** 2).mean()) + 1e-9)); K = np.zeros(n)   # the loudspeaker in the corner -> all round you
        for x, v, d in s.trip: K = K + (v - K) * np.clip((t - x) / max(d, .05), 0, 1)
        for a, _c, o in s.shots:
            if o.get('real'): b = next((q[0] for q in s.shots if q[0] > a), s.dur); K = K * (1 - np.interp(t, [a - .05, a, b - .05, b], [0, 1, 1, 0]))
        if s.rap: return s.mixed(wav, n, t, rev)
        w = np.clip((K - .15) / .6, 0, 1)[:, None]; mus = far * np.sqrt(1 - w) + song * np.sqrt(w); base = loud(mus[:int(s.hit * SR)]); talk = np.zeros(n)
        for l in s.L: talk = np.maximum(talk, np.interp(t, [l['a'] - .22, l['a'] - .02, l['b'] + .02, l['b'] + .45], [0, 1, 1, 0]))
        lift = 1 - np.interp(t, [s.hit - .05, s.hit], [0, 1]); lv = -17.5 * lift + (1 - lift) * (-15.5 - (loud(mus[int(s.hit * SR):int((s.hit + 2.6) * SR)]) - base)); duck = np.where(lift > .5, 8.5, 13.5); g = lv - base - duck * talk
        for i, l in enumerate(s.L):
            if l['who'] == 'inner': g = g - 3 * np.interp(t, [l['a'] - .25, l['a'], l['b'], l['b'] + .4], [0, 1, 1, 0])
        mus = mus * (10 ** (g / 20))[:, None]; mus *= np.interp(t, [0, .25, s.dur - .35, s.dur], [0, 1, 1, 0])[:, None]; v = np.zeros((n + 2 * SR, 2), 'f4')
        for j, (who, a, y) in enumerate(s.R.clips):
            i = int(a * SR)
            if who == 'inner': q = int(.011 * SR); v[i:i + len(y), 0] += y; v[i + q:i + q + len(y), 1] += y * .9
            else: v[i:i + len(y)] += y[:, None] * .95; b = np.stack([fftconvolve(y, ir[:, c]) for c in (0, 1)], 1); b = b[:len(v) - i]; v[i:i + len(b)] += b * (.32 if who == 'priest' or j == 1 else .10)
        v = low(v[:n], 85, 2, 'high'); v = v * 10 ** ((-15.5 - loud(v)) / 20); y = mus + v + s.effects(n); y = y * 10 ** ((-14.3 - loud(y)) / 20); y = np.where(np.abs(y) > .7, np.sign(y) * (.7 + .22 * np.tanh((np.abs(y) - .7) / .22)), y)
        import soundfile as sf
        sf.write(wav, y, SR); D = lambda a, b, x: round(loud(x[int(a * SR):int(b * SR)]), 1); return dict(all=round(loud(y), 1), peak=round(float(np.abs(y).max()), 2), under=[(l['who'], D(l['a'], l['b'] + .3, v) - D(l['a'], l['b'] + .3, mus)) for l in s.L], reveal=D(s.hit, s.hit + 2.6, mus))

    def mixed(s, wav, n, t, rev):
        """A film with a verse in it: before the drop the song's own beginning out of the chapel's loudspeaker, under the voices; from the drop on the song
        as it is on the record, at one level to the end. The voices after it stand on top of it, nothing is taken away from under them."""
        import soundfile as sf
        song = s.music(2)[:n]; h = int(s.hit * SR); pre = np.zeros((n, 2), 'f4'); pre[:h] = song[:h]; m = low(low(pre.mean(1), 3400), 150, 2, 'high'); pre = m[:, None] * .75 + .5 * rev(m); pre[h:] = 0; e = int(.03 * SR); pre[h - e:h] *= np.linspace(1, 0, e)[:, None]; talk = np.zeros(n)
        for l in s.L: talk = np.maximum(talk, np.interp(t, [l['a'] - .22, l['a'] - .02, l['b'] + .02, l['b'] + .45], [0, 1, 1, 0]))
        q = int(s.at(s.d['rap']['quiet']) * SR); pre *= (10 ** ((-18.5 - loud(pre[:q]) - 6 * talk) / 20))[:, None]; rec = song.copy(); rec[:h] = 0; rec *= 10 ** ((-14.0 - loud(rec[h:])) / 20); v = np.zeros((n + 2 * SR, 2), 'f4')
        for who, a, y in s.R.clips: i = int(a * SR); late = a > s.hit; y = y * 10 ** ((8. if late else 3.2) / 20); v[i:i + len(y)] += y[:, None] * .95; b = rev(np.pad(y, (0, SR)))[:len(v) - i]; v[i:i + len(b)] += b * (.30 if who == 'priest' else .12) * (0 if late else 1)
        v = low(v[:n], 85, 2, 'high'); fx = s.effects(n); y = rec + pre + v + fx; y *= np.interp(t, [0, .02, s.dur - .3, s.dur], [0, 1, 1, 0])[:, None]; y = np.where(np.abs(y) > .8, np.sign(y) * (.8 + .17 * np.tanh((np.abs(y) - .8) / .17)), y); sf.write(wav, y, SR)
        D = lambda a, b, x: round(loud(x[int(a * SR):int(b * SR)]), 1); return dict(all=round(loud(y), 1), before=D(0, s.hit, y), verse=D(s.hit, s.hit + 15, y), end=D(s.hit + 15, s.dur, y), peak=round(float(np.abs(y).max()), 2), over=[(l['who'], D(l['a'], l['b'] + .3, v) - D(l['a'], l['b'] + .3, rec + pre)) for l in s.L])

    def effects(s, n):
        """The flowers' breath, the hum when the room changes, a frame creaking as she turns."""
        r = np.random.RandomState(4); o = np.zeros((n + 3 * SR, 2), 'f4'); band = lambda y, a, b: low(low(y, b), a, 1, 'high')
        def add(t, y, g, pan=0.): i = max(0, int(t * SR)); y = y[:len(o) - i]; o[i:i + len(y), 0] += y * g * (1 - pan) ** .5; o[i:i + len(y), 1] += y * g * (1 + pan) ** .5
        X = lambda d: np.arange(int(d * SR), dtype='f4') / SR; N = lambda x: r.normal(0, 1, len(x)).astype('f4'); near = [(a, next((b[0] for b in s.shots if b[0] > a), s.dur)) for a, c, q in s.shots if q.get('soft') and q.get('focus') != 'gran']
        if s.room:
            t = 0.
            while t < s.dur:                                                       # with the drawing's own breath: 2.6 s, in for .38 of it
                w = s.world(t); u = w % 2.6
                if u < 1 / 60 and s.room[0][0] - .4 <= t and not s.state(t).get('flowers', {}).get('breath', 0) == 0 or t == 0. and s.room[0][0] == 0:
                    l = 1. if any(a - .3 <= t < b for a, b in near) else .30; x = X(.98); add(t, band(N(x), 500, 2600) * np.sin(pi * x / .98) ** 1.4, .10 * l); x = X(1.5); add(t + 1.0, band(N(x), 260, 1300) * np.sin(pi * np.minimum(1, x / 1.5) ** .6) ** 1.2, .13 * l)
                t += 1 / 60
        for a, v, d in s.trip:
            if d > .5: x = X(2.2); add(a - .1, (np.sin(2 * pi * (66 * x + 9 * x * x)) + .5 * np.sin(2 * pi * (99 * x + 14 * x * x))) * np.sin(pi * x / 2.2) ** 2, .07); add(a - .1, band(N(x), 900, 7000) * np.sin(pi * x / 2.2) ** 3, .022)
        for (a, _c, q), z in zip(s.shots, [x[0] for x in s.shots[1:]] + [s.dur]):                   # the engine and the wind, outside
            if q.get('sky'): x = X(z - a); e = np.interp(x, [0, .25, z - a - .06, z - a], [0, 1, 1, 0]); add(a, (np.sign(np.sin(2 * pi * np.cumsum(96 + 10 * np.sin(2 * pi * .35 * x)) / SR)) * .22 + band(N(x), 300, 2600) * .5) * e, .085)
        for a in s.d.get('knocks', ()):                                                          # knuckles on wood, from inside
            x = X(.5); add(s.at(a), (np.sin(2 * pi * (92 * x - 30 * x * x)) * np.exp(-x * 17) * 1.2 + band(N(x), 180, 900) * np.exp(-x * 42) * 1.5), .62)
        for a, kind, g in s.d.get('fx', ()):                                                     # day 3's own noises
            a = s.at(a)
            if kind == 'bang': x = X(.9); add(a, np.sin(2 * pi * (70 * x - 20 * x * x)) * np.exp(-x * 9) * 1.1 + band(N(x), 200, 3000) * np.exp(-x * 22) * 1.3, g)
            elif kind == 'ball': x = X(.32); add(a, np.sin(2 * pi * (118 * x + 26 * np.exp(-x * 40))) * np.exp(-x * 20) + band(N(x), 500, 2400) * np.exp(-x * 90) * .9 + .25 * np.sin(2 * pi * 880 * x) * np.exp(-x * 34), g)
            elif kind == 'whoosh': x = X(.9); u = x / .9; add(a, band(N(x), 300, 4200) * np.sin(pi * u ** .7) ** 2.4, g)
            elif kind == 'air': x = X(2.7); u = x / 2.7; add(a, (band(N(x), 160, 900) * .8 + .5 * np.sin(2 * pi * (58 * x))) * np.sin(pi * u) ** .8, g)
            elif kind == 'heart': [add(a + d, np.sin(2 * pi * (54 * X(.4) - 22 * X(.4) ** 2)) * np.exp(-X(.4) * 12), g * z) for d, z in ((0, 1.), (.24, .7))]
            elif kind == 'gasp': x = X(1.0); u = x / 1.0; e = np.minimum(1, u * 7) * (1 - u) ** 1.4; add(a, sum(band(N(x), f * .86, f * 1.16) * z for f, z in ((520, 1.), (980, .9), (2500, .55))) * e, g)
            elif kind == 'slam': x = X(1.3); add(a, np.sin(2 * pi * (62 * x + 5 * np.exp(-x * 30))) * np.exp(-x * 6) * 1.2 + band(N(x), 150, 5200) * np.exp(-x * 13) + .22 * np.sign(np.sin(2 * pi * 173 * x)) * np.exp(-x * 9), g)
            elif kind == 'tap': x = X(.35); add(a, np.sin(2 * pi * 140 * x) * np.exp(-x * 34) + band(N(x), 700, 3800) * np.exp(-x * 60) * .7, g)
            elif kind == 'feedback': x = X(.42); add(a, np.sin(2 * pi * (1480 * x + 90 * x * x)) * np.sin(pi * x / .42) ** 1.5, g)
            elif kind == 'bonk': x = X(.8); add(a, sum(np.sin(2 * pi * f * x) * np.exp(-x * d) * z for f, d, z in ((392, 7, .8), (1048, 10, .5), (1733, 14, .3))) + np.sin(2 * pi * (110 * x)) * np.exp(-x * 20), g)
            elif kind == 'squeak': x = X(.5); f = 900 + 500 * np.sin(2 * pi * 3.2 * x); add(a, np.sin(2 * pi * np.cumsum(f) / SR) * np.sin(pi * x / .5) ** 1.5, g)
        if 'creak' in s.d and 'creaked' not in s.d:
            x = X(1.15); f = 150 + 130 * x + 28 * np.sin(2 * pi * 2.3 * x); add(s.at(s.d['creak']), band(np.sign(np.sin(2 * pi * np.cumsum(f * (1 + .07 * N(x))) / SR)) * (np.sin(2 * pi * 23 * x) > -.3), 400, 3000) * np.sin(pi * x / 1.15) ** .6, .10); x = X(.2); add(s.at(s.d['creak']) + 1.0, np.sin(2 * pi * (300 * x + 900 * x * x)) * np.exp(-x * 16), .14)
        for a, name, d in s.gran:
            if name == 'away':
                for b, m, how in s.d.get('surf', ()):
                    if how == 'hover': continue
                    x = X(m + .3); u = x / (m + .3); e = np.sin(pi * np.minimum(1, u)) ** 2.2; f = (118 if how == 'out' else 150) * (1.18 - .36 * u); add(s.at(b) - .1, (np.sign(np.sin(2 * pi * np.cumsum(f) / SR)) * .5 + band(N(x), 300, 3000) * .5) * e, .16 if how == 'out' else .24, .5 * (1 if how == 'out' else -1) * 0)
            if name == 'shake':
                for i in range(4): x = X(.30); f = 210 + 40 * (i % 2); y = np.sign(np.sin(2 * pi * np.cumsum(f * (1 - .5 * x) * (1 + .05 * N(x))) / SR)) * (np.sin(2 * pi * 31 * x) > .2); add(a + d * (.12 + .195 * i), band(y, 500, 3200) * np.sin(pi * x / .30), .05, .3 * (-1) ** i)
        return o[:n]


FILM = None
def _one(i): return cv2.imencode('.png', FILM.draw(i / FPS), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes()


def main():
    global FILM
    a = sys.argv[1:]; song_dir, seed, out = a[0].rstrip('/'), int(a[1]), os.path.abspath(a[2]); opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d; ep = int(KN.pick('ep', [str(e) for e in sorted(EP.E)], random.Random(seed))); data = EP.aloud(opt('--aloud'), opt('--gran', 'shake')) if '--aloud' in a else None; d = data or EP.E[ep]
    if os.path.basename(song_dir) != d['song']: print('skip: this episode is set to', d['song']); sys.exit(3)
    FILM = F = Film(ep, song_dir, data); x = opt('--frames')
    if x:
        big = '--big' in a; ts = [s[0] + (b - s[0]) * u for s, b in zip(F.shots, [q[0] for q in F.shots[1:]] + [F.dur]) for u in (.02, .5, .95)] if x == 'auto' else [float(v) for v in x.split(',')]; th = []; b0 = time.time()
        for t in ts: im = cv2.resize(F.draw(int(t * FPS + 1e-6) / FPS), (540, 960) if big else (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (0, 0, 0), 3); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (255, 255, 255), 1); th.append(im)
        c = min(len(ts), 4 if big else 9); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)]), [cv2.IMWRITE_JPEG_QUALITY, 88] if out.endswith('g') and 'jp' in out[-4:] else []); print('%.1f s, hit %.2f, song from %.2f, %.2f s a picture' % (F.dur, F.hit, F.t0, (time.time() - b0) / len(ts)), [(round(l['a'], 2), round(l['b'], 2), l['text']) for l in F.L]); return
    if not F.R.voiced: sys.exit('no reading of this episode yet (studio/headvoice/read.py): stills only')
    import multiprocessing as mp
    tmp = tempfile.mkdtemp(prefix='hv-'); wav = os.path.join(tmp, 'm.wav'); lv = F.sound(wav); print('sound', lv, flush=True); n = int(round(F.dur * FPS)); b0 = time.time(); cv2.setNumThreads(1); Q.wall()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'png', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % F.dur, '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with mp.get_context('fork').Pool(int(os.environ.get('CQ_JOBS') or os.cpu_count())) as pool:
        for b in pool.imap(_one, range(n), 4): p.stdin.write(b)
    p.stdin.close()
    if p.wait(): sys.exit('encode failed')
    os.remove(wav); os.rmdir(tmp)
    with open(os.path.splitext(out)[0] + '.json', 'w') as f: json.dump(dict(KN.record(), plan=dict(t0=round(F.t0, 3), t1=round(F.t0 + F.dur, 3), dur=round(F.dur, 2), hit=round(F.hit, 2), levels=lv, **(dict(verse=[F.d['swell'], round(F.sung(F.dur), 2)]) if F.rap else {}))), f)
    print('done', out, '%.1f s of film in %.0f s' % (F.dur, time.time() - b0))


if __name__ == '__main__': main()
