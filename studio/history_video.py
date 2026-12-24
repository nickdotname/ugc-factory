#!/usr/bin/env python3
"""what.if.town, "What if <a moment of history> ran on <our song>?" (style `history`, 2026-12-23): vinyl-toy history in Blender.

    python studio/history_video.py SONG_DIR SEED OUT.mp4                         the whole film on this machine (hours: Cycles)
    python studio/history_video.py SONG_DIR SEED X --plan DIR                    voice, timing, sound: DIR/plan.json + sound.m4a
    python studio/history_video.py SONG_DIR SEED X --draw DIR PART PARTS         that part of the frames -> DIR/f/00000.jpg
    python studio/history_video.py SONG_DIR SEED OUT.mp4 --join DIR              frames + sound -> the film
    python studio/history_video.py SONG_DIR SEED SHEET.jpg --frames 1.0,4.2      stills (no voice needed), or --frames auto
    CQ_KNOBS='{"story":"troy"}' forces the story. CQ_HISTORY_SCALE (.6 = 648 x 1152), CQ_HISTORY_SPP.

Why: Dylan, 2026-12-23, on a reel of toy history with house music: "what if town could post some stuff like this too", and
that some of the page's stories be "very focused on the music ... like it becomes important to the plot". So the song is IN the
story: its own stems are the speaker in the horse, muffled by the wood until the belly opens, and the kick moves every cone,
flame and dancer. Scripts: studio/history_stories.py. Toys, sets, stagings: studio/history/. Notes: docs/brain/research/what-if-history.md."""
import glob, json, math, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K
import history_stories as H

W, HT, FPS, SR = 1080, 1920, 30, 48000
SCALE = float(os.environ.get('CQ_HISTORY_SCALE') or .6)
FREE = 'am_puck'                                 # Kokoro, when the paid voice does not come
DROPS = {'talk': 17.09, 'wont-be-the-same-again': 27.64, 'fixation': 60.06, 'myth-of-sisyphus': 40.04, 'prologue': 69.28, 'suspended': 80.05, 'hair-of-the-dog': 70.92, 'notta-problem': 63.07}                          # the downbeat where the song comes in, measured in its stems (drums and bass +10 dB, nobody sings for 6 s after it)
QUIET_UNTIL = {'talk': 1.35}                     # the first note


def clean(x): return re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', '', x)).strip()


# ---- timing -------------------------------------------------------------------------------------------------------------------
def guess(text):
    """Word times when nobody has read it yet (stills, tests)."""
    t, out = 0.0, []
    for w in clean(text).split(): d = .13 + .034 * len(w); out.append((w, round(t, 3), round(t + d, 3))); t += d + (.22 if w[-1] in '.?!:' else .02)
    return t, out


def lay_out(story, per, read):
    """-> the plan: beats with their shots on the song's half beats, words, and where the drop falls."""
    half = per / 2; t = 0.0; beats, voices, words = [], [], []; drop = None
    for i, (shot, text, x) in enumerate(H.STORIES[story]['beats']):
        d, ws = read(i, text); step = per if x.get('drop') else half
        a = math.ceil(round(t / step, 3)) * step if i else 0.0
        if beats: beats[-1]['t1'] = round(a, 4)
        lead = x.get('pause', 0) + .05; src = clean(text).split(); at = a + lead; voices.append((i, round(at, 3), d))
        if x.get('drop'): drop = a
        for k, w in enumerate(ws): words.append(dict(w=src[k] if len(src) == len(ws) else w[0], t0=round(at + w[1], 3), t1=round(at + w[2], 3), b=i))
        if x.get('dropword'): drop = min((w['t0'] for w in words if w['b'] == i and x['dropword'] in w['w'].upper()), default=a); drop = round(drop / per) * per
        t = at + (ws[-1][2] if ws else d) + .10 + x.get('hold', 0); beats.append(dict(shot=shot, bed=x.get('bed', 'drop'), t0=round(a, 4), say=round(at, 3), text=clean(text)))
        if x.get('hit'): h = min((w['t0'] for w in words if w['b'] == i and x['hit'] in w['w'].upper()), default=a); beats[-1]['hit'] = round(round(h / per) * per, 4)
        for q in ('stack', 'card'):
            if x.get(q): beats[-1][q] = x[q]
        if x.get('cap'): beats[-1]['cap'] = x['cap']          # where this shot's words stand (never on a mouth or a hand)
        if x.get('before'): beats[-1]['before'] = x['before']
    dur = math.ceil(round(t / half, 3)) * half; beats[-1]['t1'] = round(dur, 4); return dict(story=story, per=per, drop=round(drop or 0, 4), dur=round(dur, 4), beats=beats, words=words, voices=voices)


# ---- the song as the horse's own sound -----------------------------------------------------------------------------------------
# each bed: (drums+bass gain, their low-pass in Hz, the rest's gain, its low-pass, does the kick move things)
BEDS = {'pre': (1.0, 0, 1.0, 0, 1.0), 'drop': (1.0, 0, 1.0, 0, 1.0), 'knock': (0, 0, 1.3, 2600, 0), 'wood': (.95, 260, .40, 900, .55), 'near': (.95, 950, .55, 2400, .85), 'loud': (1.0, 6500, .95, 9000, 1.0), 'hush': (0, 0, 1.0, 900, 0), 'far': (.42, 300, .22, 1200, .35), 'quiet': (0, 0, 1.4, 2600, 0), 'stop': (0, 0, 0, 0, 0)}


def low(y, hz):
    import numpy as np
    n = len(y); f = np.fft.rfftfreq(n, 1 / SR); return np.fft.irfft(np.fft.rfft(y, axis=0) * (1 / np.sqrt(1 + (f / hz) ** 6))[:, None], n, axis=0)


def stem(song_dir, names):
    import numpy as np
    out = None
    for n in names:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(song_dir, 'stems', n + '.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True); y = np.frombuffer(r.stdout, 'f4').reshape(-1, 2); out = y.copy() if out is None else out[:min(len(out), len(y))] + y[:min(len(out), len(y))]
    return out


def bed(plan, song_dir):
    """The song under the film, bar for bar on the film's beat, each place with its own wall between us and the speaker.
    -> (stereo samples, the kick 0-1 a frame, the rest's level 0-1 a frame)"""
    import numpy as np
    slug = os.path.basename(os.path.normpath(song_dir)); per, D = plan['per'], plan['drop']; at = DROPS[slug]; first = QUIET_UNTIL.get(slug, 0.0); N = int(plan['dur'] * SR) + SR; db, ot = stem(song_dir, ['Drums', 'Bass']), stem(song_dir, ['Other']); dr = stem(song_dir, ['Drums'])
    phrase = 16 * per; out = np.zeros((N, 2)); kick, mid = np.zeros(int(plan['dur'] * FPS) + 2), np.zeros(int(plan['dur'] * FPS) + 2); cut = lambda y, s, n: np.pad(y[max(0, s):max(0, s) + n], ((max(0, -s), 0), (0, 0)))[:n]
    dl = np.abs(low(dr[int(at * SR) - SR:int((at + 40) * SR)], 130)).max(1); top = np.percentile(dl, 99.3)
    parts = []
    for b in plan['beats']: parts += [dict(bed=b['before'], t0=b['t0'], t1=D), dict(bed=b['bed'], t0=D, t1=b['t1'])] if b.get('before') else [dict(bed='pre', t0=b['t0'], t1=b['hit'], D=b['hit']), dict(bed=b['bed'], t0=b['hit'], t1=b['t1'], D=b['hit'])] if b.get('hit') else [b]
    for b in parts:
        gd, ld, go, lo, k = BEDS[b['bed']]; a, z = int(b['t0'] * SR), int(b['t1'] * SR); n = z - a + int(.03 * SR); rel = b['t0'] - b.get('D', D); groove = at + (rel % phrase if rel < 0 else rel); real = at + rel if at + rel >= first else first + (rel % phrase); groove = real if b['bed'] == 'pre' else groove; src = groove if b['bed'] in ('drop', 'loud', 'far') else real; y = np.zeros((n, 2))
        if gd: q = cut(db, int(groove * SR) - SR // 10, n + SR // 10); q = np.pad(q, ((0, n + SR // 10 - len(q)), (0, 0))); y += gd * (low(q, ld) if ld else q)[SR // 10:]
        if go: q = cut(ot, int(src * SR) - SR // 10, n + SR // 10); q = np.pad(q, ((0, n + SR // 10 - len(q)), (0, 0))); y += go * (low(q, lo) if lo else q)[SR // 10:]
        r = int(.012 * SR); y[:r] *= np.linspace(0, 1, r)[:, None]; e = int(.03 * SR); y[-e:] *= np.linspace(1, 0, e)[:, None]
        if b['bed'] == 'hush': y *= np.interp(np.arange(n) / n, [0, .6, .97, 1], [1, 1, .15, 0])[:, None]
        out[a:a + n] += y[:max(0, N - a)]
        for f in range(int(round(b['t0'] * FPS)), min(len(kick), int(round(b['t1'] * FPS)))):
            s = int((groove - at + 1 + f / FPS - b['t0']) * SR); q = dl[max(0, s):s + SR // FPS]; kick[f] = k * min(1, float(q.max()) / top) if len(q) and k else 0
        q = np.abs(y).mean(1)
        for f in range(int(round(b['t0'] * FPS)), min(len(mid), int(round(b['t1'] * FPS)))): s = int((f / FPS - b['t0']) * SR); mid[f] = float(q[max(0, s):s + SR // FPS].mean()) if s < len(q) else 0
    for f in range(1, len(kick)): kick[f] = max(kick[f], kick[f - 1] * .80)
    mid = np.convolve(mid, np.ones(3) / 3, 'same'); mid = np.clip(mid / (np.percentile(mid, 97) + 1e-9), 0, 1); return out[:int(plan['dur'] * SR)], kick, mid


def effects(plan):
    """The things in the picture that make a sound: [(name, at, gain)] for studio/sfx.py."""
    sys.path.insert(0, os.path.join(HERE, 'history')); import cues
    return cues.sounds(plan)


def make_plan(song_dir, seed, story, d, voiced=True):
    import numpy as np, soundfile as sf
    song = json.load(open(os.path.join(song_dir, 'song.json'))); per = 60 / float(song['tempo']); os.makedirs(d, exist_ok=True); beats = H.STORIES[story]['beats']; wavs = {}
    if voiced:
        import voice
        ok = voice.book('history', [('n', b[1], FREE, 1.15) for b in beats])
        if not ok and os.environ.get('CQ_NEED_ELEVEN'): sys.exit('history: the paid voice did not come')
        def read(i, text): p = os.path.join(d, 'say%02d.wav' % i); w, s, ws = voice.speak(text if ok else clean(text), voice=FREE, speed=1.15, out_wav=p); wavs[i] = w; return s, ws
    else: read = lambda i, text: guess(text)
    plan = lay_out(story, per, read); y, kick, mid = bed(plan, song_dir); n = int(round(plan['dur'] * FPS)); plan.update(n=n, song=os.path.basename(os.path.normpath(song_dir)), seed=seed, credit='%s – %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')), kick=[round(float(v), 3) for v in kick[:n]], mid=[round(float(v), 3) for v in mid[:n]], mouth=[0.0] * n, reader='none')
    if voiced:
        import voice, sfx
        plan['reader'] = voice.engine(); lev = np.zeros(int(plan['dur'] * SR) + SR)
        for i, at, _ in plan['voices']: v, r = sf.read(wavs[i]); v = np.interp(np.arange(int(len(v) * SR / r)) * r / SR, np.arange(len(v)), v); a = int(at * SR); lev[a:a + len(v)] += v[:len(lev) - a]
        m = np.array([np.sqrt((lev[int(f / FPS * SR):int((f + 1) / FPS * SR)] ** 2).mean()) for f in range(n)]); m = np.clip(m / (np.percentile(m[m > .01], 90) if (m > .01).any() else 1), 0, 1); plan['mouth'] = [round(float(v), 3) for v in m]
        s = os.path.join(d, 'song.wav'); sf.write(s, np.clip(y, -1, 1), SR); a = voice.mix(s, [(wavs[i], at, dur) for i, at, dur in plan['voices']], os.path.join(d, 'mix.m4a'), duck_db=-7.0)
        a = sfx.lay(a, sfx.track(effects(plan), plan['dur'], os.path.join(d, 'sfx.wav')), os.path.join(d, 'laid.wav'), db=-8); sfx.master(a, os.path.join(d, 'sound.m4a'))
    json.dump(plan, open(os.path.join(d, 'plan.json'), 'w')); return plan


# ---- pictures --------------------------------------------------------------------------------------------------------------------
def draw(d, frames, scale=SCALE, spp=None):
    """Blender in its own process (its numpy and ours do not mix)."""
    env = dict(os.environ, CQ_HISTORY_SCALE=str(scale), **({'CQ_HISTORY_SPP': str(spp)} if spp else {}))
    r = subprocess.run([os.environ.get('CQ_BPY') or sys.executable, os.path.join(HERE, 'history', 'render.py'), os.path.join(d, 'plan.json'), os.path.join(d, 'raw'), ','.join(map(str, frames))], env=env)
    if r.returncode: sys.exit('history: Blender stopped (%d)' % r.returncode)


def font(px):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(REPO, 'fonts', 'TitanOne-Regular.ttf'), px)


WEAK = {'a', 'an', 'the', 'and', 'or', 'of', 'to', 'in', 'on', 'it', 'is', 'was', 'were', 'so', 'but', 'their', 'own', 'this', "that's", 'if', 'they', 'with', "she's", 'for', 'as', 'then', 'opens', 'can', 'out', 'up'}


def groups(words):
    """The spoken words a phrase at a time: whole clauses cut into pieces of up to four short words and 17 letters; a small word
    never stands alone (Dylan's page is read in half a second a card: "OWN" or "THE" says nothing)."""
    pure = lambda w: re.sub(r"[^a-z']", '', w['w'].lower()); clauses = [[]]
    for w in words:
        if clauses[-1] and (clauses[-1][-1]['b'] != w['b'] or clauses[-1][-1]['w'][-1] in '.,?!:'): clauses.append([])
        clauses[-1].append(w)
    out = []
    for c in clauses:
        best = None
        for m in range(1 << max(0, len(c) - 1)):         # every way to cut the clause; the cheapest wins
            cuts = [0] + [k + 1 for k in range(len(c) - 1) if m >> k & 1] + [len(c)]; ps = [c[a:b] for a, b in zip(cuts, cuts[1:])]; cost = 0.0
            for q in ps: n = len(' '.join(x['w'] for x in q)); cost += 1.0 + 9 * max(0, n - 17) + 6 * max(0, len(q) - 4) + (8 if all(pure(x) in WEAK for x in q) else 0) + (1.1 if pure(q[-1]) in WEAK and q is not ps[-1] else 0) + (.7 if n < 7 and len(c) > 1 else 0) + .05 * abs(n - 12)
            if best is None or cost < best[0]: best = (cost, ps)
        for q in best[1]: out.append(dict(t=' '.join(x['w'] for x in q).upper().replace('…', '').rstrip('.,:'), t0=q[0]['t0'], t1=q[-1]['t1'], b=q[0]['b'], big=any(len(x['w'].strip('".,?!:…')) > 1 and x['w'].strip('".,?!:…').isupper() for x in q)))
    for a, b in zip(out, out[1:]): a['t1'] = b['t0'] if b['t0'] - a['t1'] < .45 else a['t1'] + .2
    if out: out[-1]['t1'] += .25; out[0]['t0'] = 0.0          # frame 0 is the cover: it has words
    return out


def word_card(text, big, px=None):
    """Cream letters with a thick dark edge standing on a coloured block shadow. -> RGBA"""
    import numpy as np
    from PIL import Image, ImageDraw
    px = px or (138 if big else 118)
    while True:
        f = font(px); x0, y0, x1, y1 = f.getbbox(text)
        if x1 - x0 < 900 or px < 60: break
        px -= 6
    p = 40; im = Image.new('RGBA', (x1 - x0 + 2 * p, y1 - y0 + 2 * p + 14)); d = ImageDraw.Draw(im); o = (p - x0, p - y0)
    for k in range(14, 0, -1): d.text((o[0], o[1] + k), text, font=f, fill='#26120a', stroke_width=15, stroke_fill='#26120a')
    d.text(o, text, font=f, fill='#26120a', stroke_width=15, stroke_fill='#26120a'); d.text((o[0], o[1] + 6), text, font=f, fill='#b4622a' if big else '#c9a878'); d.text(o, text, font=f, fill='#ffc83d' if big else '#fff6e2'); return np.array(im)


def song_card(plan):
    """The song, small, while the party goes on behind it: a record, title, band, where to hear it. -> RGBA"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    w, h, p = 820, 216, 26; im = Image.new('RGBA', (w + 2 * p, h + 2 * p)); d = ImageDraw.Draw(im); d.rounded_rectangle((p, p + 10, p + w, p + h + 10), 34, fill='#26120a'); d.rounded_rectangle((p, p, p + w, p + h), 34, fill='#fff6e2', outline='#26120a', width=7)
    # a drawn record, not the album's cover: that is a photo of the band, and this page never shows the band (CLAUDE.md)
    c = (p + 108, p + 108); [d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=f, outline=o, width=2) for r, f, o in ((84, '#17110f', '#26120a'), (72, '#17110f', '#4a3a34'), (60, '#17110f', '#4a3a34'), (48, '#17110f', '#4a3a34'), (34, '#17808a', '#17808a'), (7, '#fff6e2', '#fff6e2'))]
    F = lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s); title, band = plan['credit'].split(' – '); x = p + 220; f = 66
    while F('TitanOne-Regular.ttf', f).getlength(title) > 560: f -= 3
    d.text((x, p + 62), title, font=F('TitanOne-Regular.ttf', f), anchor='lm', fill='#b4341f'); d.text((x, p + 120), band, font=F('Montserrat-ExtraBold.ttf', 36), anchor='lm', fill='#26120a'); d.text((x, p + 168), 'out now on Spotify + Apple Music', font=F('Montserrat-ExtraBold.ttf', 28), anchor='lm', fill='#6b4a38'); return np.array(im)


def cover_at(plan):
    """Seconds: the frame where the whole question stands over the payoff (Instagram's cover is a moment of the video)."""
    b = next(q for q in plan['beats'] if q.get('stack')); return round(b['t1'] - .12, 3)


def paste(img, card, cx, cy, s=1.0, rot=0.0):
    import cv2, numpy as np
    h, w = card.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, s); M[:, 2] += (cx - w / 2, cy - h / 2); c = card.astype('f4'); c[..., :3] *= c[..., 3:] / 255; q = cv2.warpAffine(c, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR); return img * (1 - q[..., 3:] / 255) + q[..., :3]


def finish(raw, i, plan, cards):
    """Bloom, a little warmth and corners, grain, the words and the credit over a raw picture (RGB) -> 1080 x 1920."""
    import cv2, numpy as np
    x = cv2.resize(raw, (W, HT), interpolation=cv2.INTER_LANCZOS4).astype('f4'); sh = cv2.GaussianBlur(x, (0, 0), 1.6); x = np.clip(x + .55 * (x - sh), 0, 255); s = cv2.resize(x, (W // 6, HT // 6), interpolation=cv2.INTER_AREA); g = np.maximum(0, s - 205) * 1.4; g = cv2.GaussianBlur(g, (0, 0), 5) * .7 + cv2.GaussianBlur(g, (0, 0), 20) * .9; x = 255 - (255 - x) * (255 - np.clip(cv2.resize(g, (W, HT)), 0, 255)) / 255
    l = x.mean(2, keepdims=True); x = np.clip(l + (x - l) * 1.16, 0, 255); x = x - 9 * np.sin(x / 255 * 2 * np.pi)
    yy, xx = np.mgrid[-1:1:HT * 1j, -1:1:W * 1j]; x *= (1 - .30 * np.clip(xx ** 2 * .55 + yy ** 2 * .6 - .25, 0, 1))[..., None]; r = np.random.default_rng(i); x += cv2.resize(r.normal(0, 3.2, (HT // 2, W // 2)).astype('f4'), (W, HT))[..., None]; t = i / FPS
    for t0, t1, ls in cards['stack']:                # the question builds up a line at a time and stands: that frame is the cover
        if t0 <= t < t1:
            for a, c, y in ls:
                if t >= a - .02: k = min(1, (t - a + .04) / .13); x = paste(x, c, W / 2, y, (.72 + .28 * (1 + 2.6 * (k - 1) ** 3 + 1.6 * (k - 1) ** 2)) * (1 + .03 * plan['kick'][min(i, plan['n'] - 1)]))
    if cards['song'] and cards['song'][0] <= t: a, z, c = cards['song']; k = min(1, (t - a) / .28); o = max(0, (t - z) / .26); x = paste(x, c, W / 2, 1440 + 620 * (1 - (1 + 2.6 * (k - 1) ** 3 + 1.6 * (k - 1) ** 2)) + 620 * o * o)
    for g_, c in cards['words']:
        if g_['t0'] - .02 <= t < g_['t1']: k = min(1, (t - g_['t0'] + .04) / .13); s = .72 + .28 * (1 + 2.6 * (k - 1) ** 3 + 1.6 * (k - 1) ** 2); x = paste(x, c, W / 2, cards['y'].get(g_['b'], 1415), s * (1 + .05 * plan['kick'][min(i, plan['n'] - 1)]), g_['r'])
    if not (cards['song'] and cards['song'][0] <= t): x = paste(x, cards['credit'], W / 2, 276)
    return np.clip(x, 0, 255).astype('u1')


def cards_of(plan):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 28); im = Image.new('RGBA', (900, 60)); d = ImageDraw.Draw(im); d.text((450, 30), plan['credit'], font=f, anchor='mm', fill=(255, 246, 226, 225), stroke_width=3, stroke_fill=(30, 14, 8, 200)); r = random.Random(4); gs = groups(plan['words'])
    for g in gs: g['r'] = r.uniform(-3, 3)
    for g, nx in zip(gs, gs[1:] + [None]): g['t1'] = min(g['t1'], plan['beats'][g['b']]['t1'], nx['t0'] - .02 if nx else 1e9)     # no word stands over a cut, nor two at once
    stack, song, st = [], None, {i for i, b in enumerate(plan['beats']) if b.get('stack')}
    for i in st:
        b = plan['beats'][i]; ws = [w for w in plan['words'] if w['b'] == i]; k, y, ls = 0, 1262, []
        for q, l in enumerate(b['stack']): z = q == len(b['stack']) - 1; c = word_card(l, q > 0, 140 if z else 118 if q else 100); hh = c.shape[0] - 80; ls.append((ws[-1 if z else min(k, len(ws) - 1)]['t0'] if q else 0.0, c, y + hh / 2)); y += hh + 14; k += len(l.split())       # the last line lands on its last word, with the drop
        stack.append((b['t0'], b['t1'], ls))
    if plan['beats'][-1].get('card'): z = plan['dur']; song = (z - plan['beats'][-1]['card'], z - .36, song_card(plan))
    return dict(stack=stack, song=song, words=[(g, word_card(g['t'], g['big'])) for g in gs if g['b'] not in st], credit=np.array(im), y={i: b['cap'] for i, b in enumerate(plan['beats']) if b.get('cap')})


def encode(d, frames, out, plan):
    """Finished frames into a silent mp4."""
    import cv2
    cards = cards_of(plan); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, HT), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '17'), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-g', '30', out], stdin=subprocess.PIPE)
    for i in frames: p.stdin.write(finish(cv2.imread(os.path.join(d, 'raw', '%05d.png' % i))[..., ::-1], i, plan, cards).tobytes())
    p.stdin.close(); p.wait()


def join(parts, sound, out):
    # drawn at crf 17 the grain makes 33 Mbit/s, 133 MB a film: GitHub refuses it and Instagram squeezes it anyway. Once more, held to 14.
    l = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False); l.write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts)); l.close()
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', l.name, '-i', sound, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-maxrate', '14M', '-bufsize', '28M', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-g', '30', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True); os.unlink(l.name)
    if r.returncode: sys.exit('history: mux failed: ' + r.stderr[-600:])


def sheet(d, plan, times, out, scale):
    import cv2, numpy as np
    fr = [min(plan['n'] - 1, int(round(t * FPS))) for t in times]; draw(d, sorted(set(fr)), scale); cards = cards_of(plan); ims = [cv2.resize(finish(cv2.imread(os.path.join(d, 'raw', '%05d.png' % i))[..., ::-1], i, plan, cards), (432, 768), interpolation=cv2.INTER_AREA) for i in fr]; k = min(5, len(ims)); ims += [np.zeros_like(ims[0])] * (-len(ims) % k); cv2.imwrite(out, np.vstack([np.hstack(ims[j:j + k]) for j in range(0, len(ims), k)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); a = sys.argv[4:]; story = K.pick('story', H.ready(), random.Random(seed * 7919 + 5)); mode = a[0] if a else ''
    if H.STORIES[story]['song'] != os.path.basename(os.path.normpath(song_dir)): print('history: %s belongs to the song %s' % (story, H.STORIES[story]['song'])); sys.exit(3)
    if mode == '--plan': p = make_plan(song_dir, seed, story, a[1], voiced='--silent' not in a); print(json.dumps({k: p[k] for k in ('dur', 'drop', 'n', 'reader', 'beats')}, indent=1)); return
    if mode == '--draw':
        d, i, n = a[1], int(a[2]), int(a[3]); plan = json.load(open(os.path.join(d, 'plan.json'))); fr = list(range(plan['n'] * i // n, plan['n'] * (i + 1) // n)); draw(d, fr); encode(d, fr, os.path.join(d, 'part%02d.mp4' % i), plan); return
    d = a[1] if mode == '--join' else tempfile.mkdtemp(prefix='history-')
    if mode == '--frames':
        plan = make_plan(song_dir, seed, story, d, voiced=False) if '--with' not in a else json.load(open(os.path.join(a[a.index('--with') + 1], 'plan.json'))); d2 = d; json.dump(plan, open(os.path.join(d2, 'plan.json'), 'w'))
        ts = [b['t0'] + (b['t1'] - b['t0']) * .6 for b in plan['beats']] if a[1] == 'auto' else [float(x) for x in a[1].split(',')]; sheet(d2, plan, ts, out, float(os.environ.get('CQ_HISTORY_SCALE') or .4)); shutil.rmtree(d, ignore_errors=True); return
    if mode != '--join': plan = make_plan(song_dir, seed, story, d); draw(d, range(plan['n'])); encode(d, range(plan['n']), os.path.join(d, 'part00.mp4'), plan)
    plan = json.load(open(os.path.join(d, 'plan.json'))); join(sorted(glob.glob(os.path.join(d, 'part*.mp4'))), os.path.join(d, 'sound.m4a'), out); at = DROPS[plan['song']]
    if plan['reader'] != 'eleven': K.CHOSEN['voice'] = plan['reader']
    rec = K.record(); json.dump(dict(rec, plan=dict(t0=at, t1=at + plan['dur'] - plan['drop'], story=story, reader=plan['reader'], drop=plan['drop'], cover_at=cover_at(plan), shots=[(b['shot'], b['t0'], b['t1']) for b in plan['beats']])), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    if mode != '--join': shutil.rmtree(d, ignore_errors=True)
    print('done', out, '%.1f s' % plan['dur'])


if __name__ == '__main__': main()
