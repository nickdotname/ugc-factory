#!/usr/bin/env python3
"""sonic.dancer, "how do you ... without electricity?" (style `soundbuild`, 2026-12-25): a machine built part by part in Blender, and our song in it.

    python studio/soundbuild_video.py SONG_DIR SEED X --plan DIR [--silent]          voice, timing, sound: DIR/plan.json + sound.m4a
    python studio/soundbuild_video.py SONG_DIR SEED X --draw DIR PART PARTS          that part of the frames -> DIR/partNN.mp4
    python studio/soundbuild_video.py SONG_DIR SEED OUT.mp4 --join DIR               parts + sound -> the film
    python studio/soundbuild_video.py SONG_DIR SEED OUT.mp4 --revoice FILM.mp4 PLAN.json    another reading in a finished film: no picture is drawn, no cut moves
    python studio/soundbuild_video.py SONG_DIR SEED SHEET.jpg --frames 1.0,4.2 [--with DIR]      stills; auto = one a shot, sheet:0.3 = at 30% of that shot

After a reel Dylan sent (2026-12-24): a small problem, you are the one who solves it, every fix makes the next problem, the machine stands there at
the end. The mechanic only. Ours is about sound, so the sound is real: every stage plays the song's own stems through what that stage of the
machine would do to them (STAGES), the wiggle in the wax is that recording, and the needle follows it. Scripts: soundbuild_stories.py; pictures:
studio/soundbuild/ (kit.py, machine.py, one file a film). The voice is the free one (a timing guide) unless CQ_SOUNDBUILD_READER=eleven asks for page
`soundbuild` of studio/cast.py. Env: CQ_SB_SCALE (.6 = 648 x 1152), CQ_SB_SPP, CQ_BPY (another Python that has bpy)."""
import glob, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K
import soundbuild_stories as B

W, HT, FPS, SR = 1080, 1920, 24, 48000
SCALE = float(os.environ.get('CQ_SB_SCALE') or .6)
SLOW = 34.0                                      # the cutaways show the groove this many times slower than it was cut


# ---- timing -------------------------------------------------------------------------------------------------------------------
def guess(text):
    """Word times when nobody has read it yet (stills, tests)."""
    t, out = 0.0, []
    for w in text.split(): d = .13 + .034 * len(w); out.append((w, round(t, 3), round(t + d, 3))); t += d + (.22 if w[-1] in '.?!:' else .07 if w[-1] == ',' else .02)
    return t, out


def lay_out(story, per, read):
    """-> shots with their times, words, voices, song cues. read(i, text) -> (seconds, [(word, start, end)])"""
    st = B.STORIES[story]; t, i, drop = 0.0, 0, None; shots, voices, words, cues, fx = [], [], [], [], []
    for n, (name, x, *ev) in enumerate(st['shots']):
        a = t; t += .12 if n and ev[0][0] == 'say' and drop is None else 0; end = None
        if x.get('drop'): drop = a
        for e in ev:
            if e[0] == 'say':
                if drop is None and cues and cues[-1]['shot'] == name: t -= .40          # he starts over the last breath of the line
                at = t if drop is None or end is None else a + .30; d, ws = read(i, e[1]); src = e[1].split(); voices.append((i, round(at, 3), round(d, 3))); i += 1
                for k, w in enumerate(ws): words.append(dict(w=src[k] if len(src) == len(ws) else w[0], t0=round(at + w[1], 3), t1=round(at + w[2], 3), b=n))
                if end is None: t = at + (ws[-1][2] if ws else d) + .16
                elif at + d > end + .4: print('soundbuild: %s: the voice runs %.2f s over its shot' % (name, at + d - end))
            elif e[0] == 'song': cues.append(dict(stage=e[1], a=e[2], b=e[3], t0=round(t, 4), shot=name)); t += length(e[1], e[3] - e[2]) + .10; cues[-1]['t1'] = round(t - .10, 4)
            elif e[0] == 'hold': t += e[1]
            elif e[0] == 'beats': end = t + e[1] * per
        t = end if end is not None else math.ceil(t * FPS - 1e-6) / FPS
        shots.append(dict(shot=name, t0=round(a, 4), t1=round(t, 4), card=x.get('card'))); fx += [(s, round(a + q, 3), g) for q, s, g in x.get('fx', ())]
    n = int(round(t * FPS)); t = n / FPS; shots[-1]['t1'] = round(t, 4)
    return dict(story=st['film'], name=story, per=per, drop=round(drop, 4), open=round(drop + st['open'] * per, 4), dur=round(t, 4), n=n, shots=shots, words=words, voices=voices, cues=cues, fx=fx)


# ---- the sound of every stage ----------------------------------------------------------------------------------------------------
def band(y, lo, hi, order=4):
    from scipy import signal as Z
    return Z.sosfilt(Z.butter(order, [lo, min(hi, SR * .49)], 'bandpass', fs=SR, output='sos'), y, axis=0)
def peak(y, f, q, g):
    """One resonance: f Hz, g dB."""
    from scipy import signal as Z
    b, a = Z.iirpeak(f, q, fs=SR); return y + Z.lfilter(b, a, y, axis=0) * (10 ** (g / 20) - 1)
def level(y, db): r = np.sqrt((y ** 2).mean()) + 1e-9; return y * 10 ** (db / 20) / r
def squash(y, thr=.12, ratio=3.0):
    from scipy import signal as Z
    e = np.sqrt(np.maximum(1e-9, Z.filtfilt(*Z.butter(1, 12 / (SR / 2)), y ** 2))); return y * np.minimum(1, (e / thr) ** (1 / ratio - 1))
def warp(y, pos): return np.interp(pos, np.arange(len(y)), y, left=0, right=0)
def speeds(stage, n):
    """How fast the wax turns while it plays, one number a sample."""
    t = np.arange(n) / SR
    if stage == 'wobble': return 1 + .17 * np.sin(math.tau * 1.15 * t + .4) + .07 * np.sin(math.tau * 2.9 * t)
    if stage == 'faster': return .95 * 1.27 ** t
    if stage == 'brake': return 1 + .95 * np.exp(-np.maximum(0, t - .35) / .38)
    return np.ones(n)
def length(stage, src):
    """Seconds the listener hears for `src` seconds of the song."""
    if stage not in ('wobble', 'faster', 'brake'): return src
    c = np.cumsum(speeds(stage, int(src * 2 * SR))) / SR; return round(float(np.searchsorted(c, src)) / SR, 4)
def crackle(n, seed, rate=9, rpm=160):
    """Dust and the swish of a turning cylinder."""
    r = np.random.default_rng(seed); t = np.arange(n) / SR; h = band(r.standard_normal(n), 700, 4200, 2) * (.6 + .4 * np.sin(math.tau * rpm / 60 * t)); y = h * .05
    for k in r.integers(0, max(1, n - 200), int(n / SR * rate)): y[k:k + 90] += r.uniform(-1, 1) * r.uniform(.2, 1) * np.exp(-np.arange(min(90, n - k)) / 14.0)
    return y
def stage_sound(stage, v, dur, seed=3):
    """The sung line v (mono, SR) as this stage of the machine gives it back. -> mono, dur seconds"""
    n = int(dur * SR); rng = np.random.default_rng(seed); sp = speeds(stage, n); y = warp(v, np.cumsum(sp) - sp[0]) if stage in ('wobble', 'faster', 'brake') else v[:n].copy(); y = np.pad(y, (0, max(0, n - len(y))))[:n]; env = np.sqrt(np.maximum(0, np.convolve(y ** 2, np.ones(960) / 960, 'same')))
    if stage == 'paper': b = band(y, 180, 1500); buzz = band(np.sign(b) * np.maximum(0, np.abs(b) - .035) + .25 * np.abs(b) * rng.standard_normal(n), 300, 3200); o = level(y, -21) + level(buzz, -25)                          # the singer in the room, and the sheet rattling along
    elif stage == 'scratch': s = band(y + env * .9 * rng.standard_normal(n), 900, 5200); o = level(band(y, 200, 6000), -23) + level(s, -27)                                                         # the singer, and steel in wax
    elif stage == 'mess': o = sum(level(band(warp(v, (np.arange(n) + k * SR * .23) % len(v)), 350, 3000), -24 - k * .5) for k in range(6))                                                                                     # six turns on top of each other
    elif stage == 'clean': o = level(band(y, 200, 6500), -21.5) + level(band(env * rng.standard_normal(n), 1500, 5200), -34)
    elif stage == 'whisper': o = level(peak(band(y, 520, 2300), 1100, 4, 6), -33) + crackle(n, 5, 7) * .018                                                                               # paper alone: thin and far too quiet
    else: o = level(squash(peak(peak(band(y, 260, 3600), 620, 5, 5), 1500, 5, 4), .08), -20) + crackle(n, 7, 8) * .035                                                                              # through the horn
    f = int(.02 * SR); w = np.ones(n); w[:f] = np.linspace(0, 1, f); w[-f * 2:] = np.linspace(1, 0, f * 2); return o * w
STAGES = ('paper', 'scratch', 'mess', 'clean', 'whisper', 'horn', 'wobble', 'faster', 'brake')


def read_audio(p, a, b):
    import soundfile as sf
    from scipy import signal as Z
    with sf.SoundFile(p) as f: f.seek(int(a * f.samplerate)); y = f.read(int((b - a) * f.samplerate), dtype='float64', always_2d=True); r = f.samplerate
    return y if r == SR else Z.resample_poly(y, SR, r, axis=0)


def cylinder(y, seed=11):
    """The record as a good wax cylinder gives it: one channel, a narrow warm band, the horn's own voice, dust. Stereo in, stereo out."""
    m = y.mean(1); m = squash(peak(peak(band(m, 230, 3900, 3), 780, 3.5, 4), 2100, 4, 3), .10, 3.5); m = level(m, -15.5) + crackle(len(m), seed, 10) * .035; t = np.arange(len(m)) / SR; m = warp(m, np.arange(len(m)) + SR * .00035 * np.sin(math.tau * 2.67 * t)); return np.repeat(m[:, None], 2, 1)


def foley(name):
    r = np.random.default_rng(len(name)); n = int(SR * .5); t = np.arange(n) / SR
    if name == 'wood': y = np.sin(math.tau * 210 * t) * np.exp(-t / .03) + .6 * np.sin(math.tau * 470 * t) * np.exp(-t / .015) + .3 * r.standard_normal(n) * np.exp(-t / .004)
    elif name == 'clank': y = sum(np.sin(math.tau * f * t + f) * np.exp(-t / d) * g for f, d, g in ((740, .10, .5), (1730, .14, .4), (2890, .08, .3), (4210, .05, .2)))
    elif name == 'tick': y = np.sin(math.tau * 2300 * t) * np.exp(-t / .008) + .5 * r.standard_normal(n) * np.exp(-t / .003)
    elif name == 'shave': n = int(SR * 1.7); t = np.arange(n) / SR; y = band(r.standard_normal(n), 1200, 5000, 2) * np.sin(math.pi * t / 1.7) * (.6 + .4 * np.sin(math.tau * 2.67 * t)) * 1.2
    else: raise KeyError(name)
    return y / np.abs(y).max()


def sound(plan, song_dir, wavs, out):
    """Voice, stages, foley, then the song from its drop. -> also: per frame how loud the voice in the machine is, and the line itself for the groove."""
    import soundfile as sf, sfx
    st = B.STORIES[plan['name']]; N = int(plan['dur'] * SR) + SR; mix = np.zeros((N, 2)); lead = read_audio(os.path.join(song_dir, 'stems', 'Vocals.ogg'), st['phrase'], st['phrase'] + 12).mean(1); mach = np.zeros(N)
    for c in plan['cues']: a = int(c['t0'] * SR); y = stage_sound(c['stage'], lead[int(c['a'] * SR):], c['t1'] - c['t0']); mix[a:a + len(y)] += y[:, None]; mach[a:a + len(y)] += level(y, -20)
    d = int(plan['drop'] * SR); L = N - d; m = read_audio(os.path.join(song_dir, 'master.ogg'), st['drop'], st['drop'] + L / SR)[:L]; m = np.pad(m, ((0, L - len(m)), (0, 0))); wax = cylinder(m); full = m * (10 ** (-11.5 / 20) / (np.sqrt((m ** 2).mean()) + 1e-9)); o = np.clip((np.arange(L) / SR - (plan['open'] - plan['drop'])) / .10, 0, 1)[:, None]; pay = wax * (1 - o) + full * o; duck = np.ones(L); talk = np.zeros(N); room = band(np.random.default_rng(1).standard_normal(N), 90, 900, 2); mix += level(room, -58)[:, None]
    for i, at, dur in plan['voices']:
        if i in wavs: y, r = sf.read(wavs[i], dtype='float64'); from scipy import signal as Z; y = level(Z.resample_poly(y, SR, r), -18.5); a = int(at * SR); y = y[:N - a]; talk[a:a + len(y)] += y; q = a - d; q > 0 and duck.__setitem__(slice(q, q + len(y)), .36)
    s = int(.06 * SR); duck = np.convolve(np.pad(duck, s, 'edge'), np.ones(2 * s + 1) / (2 * s + 1), 'valid'); mix[d:] += pay * duck[:, None]; mach[d:] += level(wax[:, 0], -18)
    for name, at, g in plan['fx']: y = foley(name) * g * .16; a = int(at * SR); y = y[:N - a]; mix[a:a + len(y)] += y[:, None]
    mix += talk[:, None]; mix = mix[:int(plan['dur'] * SR)]; f = int(.35 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]; w = out[:-4] + '.wav'; sf.write(w, np.tanh(mix * .9), SR); sfx.master(w, out, lufs=-14.0, ceiling=.70); os.remove(w)
    hop = SR // FPS; e = np.sqrt([(mach[k * hop:(k + 1) * hop] ** 2).mean() for k in range(plan['n'])]); return np.clip(e / .16, 0, 1.4), lead


def the_line(song_dir, story, turns=30, rps=160 / 60, per_turn=2048):
    """The sung line as depth of cut, 0-1: `fine` for the cutaways, `row` a turn of the cylinder at a time (160 turns a minute, as they ran)."""
    from scipy import signal as Z
    st = B.STORIES[story]; y = read_audio(os.path.join(song_dir, 'stems', 'Vocals.ogg'), st['phrase'], st['phrase'] + turns / rps).mean(1); lo = Z.sosfiltfilt(Z.butter(3, [70, 900], 'bandpass', fs=SR, output='sos'), y); e = np.sqrt(np.convolve(lo ** 2, np.ones(4800) / 4800, 'same')) + .02; lo = lo / (e / .5 * .6 + .4 * e.max() / .5); lo = np.clip(.5 + lo * .5, 0, 1); n = turns * per_turn
    return lo[::6].astype('f4'), np.interp(np.linspace(0, len(lo) - 1, n), np.arange(len(lo)), lo).astype('f4')


def make_plan(song_dir, seed, story, d, voiced=True):
    st = B.STORIES[story]; song = json.load(open(os.path.join(song_dir, 'song.json'))); per = 60 / float(song['tempo']); os.makedirs(d, exist_ok=True); wavs = {}
    if voiced:
        import voice
        lines = [e[1] for _, _, *ev in st['shots'] for e in ev if e[0] == 'say']
        if os.environ.get('CQ_SOUNDBUILD_READER') == 'eleven' and not voice.book('soundbuild', [('n', l, st['voice'], st['speed']) for l in lines]): sys.exit('soundbuild: the paid voice did not come')
        def read(i, text): wavs[i], s, ws = voice.speak(text, voice=st['voice'], speed=st['speed'], out_wav=os.path.join(d, 'say%02d.wav' % i)); return s, ws
    else: read = lambda i, text: guess(text)
    plan = lay_out(story, per, read); env, _ = sound(plan, song_dir, wavs, os.path.join(d, 'sound.m4a')); fine, rows = the_line(song_dir, story); np.savez_compressed(os.path.join(d, 'line.npz'), fine=fine, rows=rows)
    plan.update(song=os.path.basename(os.path.normpath(song_dir)), seed=seed, credit='%s – %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')), env=[round(float(v), 3) for v in env], reader='none')
    if voiced: import voice; plan['reader'] = voice.engine()
    json.dump(plan, open(os.path.join(d, 'plan.json'), 'w')); return plan


def refit(plan, reads):
    """Another reading laid into a finished film: every line starts where the old one did and is stretched (at most a fifth slower, 1.3 x faster) to end where
    it ended, so cuts, song and pictures stay. reads[i] = (seconds, words). -> the new plan, {line: tempo}, {line: worst seconds between a word and its letters}"""
    p = json.loads(json.dumps(plan)); tempo, off = {}, {}; walls = sorted([c['t0'] for c in p['cues']] + [v[1] for v in p['voices']] + [p['dur']]); words, voices = [], []
    for i, at, dur in plan['voices']:
        old = [w for w in plan['words'] if at - .01 <= w['t0'] < at + dur + .01]; d, ws = reads[i]; a, z = old[0]['t0'], old[-1]['t1']; r = min(1.3, max(.8, (ws[-1][2] - ws[0][1]) / (z - a))); s = max(0.0, a - ws[0][1] / r); end = s + ws[-1][2] / r; wall = next(w for w in walls if w > at + .01)
        if end > wall + .15: sys.exit('soundbuild: line %d of the new reading ends %.2f s after the next thing starts; read it faster' % (i, end - wall))
        new = [dict(w=w[0], t0=round(s + w[1] / r, 3), t1=round(s + w[2] / r, 3), b=old[0]['b']) for w in ws]; tempo[i] = round(r, 3); voices.append((i, round(s, 3), round(d / r, 3))); words += new
        off[i] = round(max(abs(x['t0'] - y['t0']) for x, y in zip(new, old)), 3) if len(new) == len(old) else None
    p.update(voices=voices, words=words); return p, tempo, off


def revoice(song_dir, story, film, plan, out):
    """FILM with its voice read again (CQ_SOUNDBUILD_READER=eleven: by studio/cast.py's page `soundbuild`). The picture is copied as it is."""
    import voice
    st = B.STORIES[story]; d = tempfile.mkdtemp(prefix='soundbuild-'); lines = [e[1] for _, _, *ev in st['shots'] for e in ev if e[0] == 'say']; assert len(lines) == len(plan['voices']), 'the script has changed since this film'
    if os.environ.get('CQ_SOUNDBUILD_READER') == 'eleven' and not voice.book('soundbuild', [('n', l, st['voice'], st['speed']) for l in lines]): sys.exit('soundbuild: the paid voice did not come')
    clips = [voice.speak(l, voice=st['voice'], speed=st['speed'], out_wav=os.path.join(d, 'say%02d.wav' % i)) for i, l in enumerate(lines)]; p, tempo, off = refit(plan, [c[1:] for c in clips])
    wavs = {i: voice.faster(c, tempo[i], os.path.join(d, 'fit%02d.wav' % i))[0] for i, c in enumerate(clips)}; m = os.path.join(d, 'sound.m4a'); sound(p, song_dir, wavs, m); p['reader'] = voice.engine(); join([film], m, out, p['dur']); shutil.rmtree(d, ignore_errors=True)
    for i, l in enumerate(lines): print('%2d  tempo %.2f  letters off by %s s  %s' % (i, tempo[i], off[i], l))
    return p


# ---- words on the picture --------------------------------------------------------------------------------------------------------
def groups(words):
    """Two or three words at a time, never across a full stop or a shot."""
    out = []
    for w in words:
        g = out[-1] if out else None
        if g and g['b'] == w['b'] and g['w'][-1][-1] not in '.?!,' and len(' '.join(g['w'] + [w['w']])) <= 17 and len(g['w']) < 3: g['w'].append(w['w']); g['t1'] = w['t1']
        else: out.append(dict(w=[w['w']], t0=w['t0'], t1=w['t1'], b=w['b']))
    for a, b in zip(out, out[1:]): a['t1'] = b['t0'] if b['t0'] - a['t1'] < .5 else a['t1'] + .25
    if out: out[-1]['t1'] += .3; out[0]['t0'] = 0.0 if out[0]['t0'] < .5 else out[0]['t0']      # the question's first words are there on frame 0
    return [dict(t=' '.join(g['w']), t0=g['t0'], t1=g['t1']) for g in out]


_F = {}
def font(name, size):
    from PIL import ImageFont
    if (name, size) not in _F: _F[name, size] = ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)
    return _F[name, size]
def lettering(text, size, name='Montserrat-ExtraBold.ttf', col=(255, 252, 246)):
    """White letters with their own soft shadow -> premultiplied RGBA floats."""
    import cv2
    from PIL import Image, ImageDraw
    f = font(name, size)
    while f.getlength(text) > 940: size -= 2; f = font(name, size)
    w, h = int(f.getlength(text)) + 120, int(size * 1.9); m = Image.new('L', (w, h)); ImageDraw.Draw(m).text((w / 2, h / 2), text, font=f, fill=255, anchor='mm'); m = np.asarray(m, 'f4') / 255; s = np.clip(cv2.GaussianBlur(m, (0, 0), 9) * 1.5, 0, 1) * .62 + cv2.GaussianBlur(m, (0, 0), 2.5) * .3; return m, np.clip(s, 0, .88), np.array(col, 'f4')
def lay(x, L, cy, k=1.0):
    m, s, c = L; h, w = m.shape; y0, x0 = int(cy - h / 2), (W - w) // 2; a = x[y0:y0 + h, x0:x0 + w]; a *= 1 - s[..., None] * k; a += (c - a) * m[..., None] * k; return x
def cards_of(plan): return dict(words=[(g['t0'], g['t1'], lettering(g['t'], 66)) for g in groups(plan['words'])], cards=[(s['t0'] + (.9 if s['shot'] == 'hills' else .30), s['t1'], lettering(s['card'], 124, 'Anton-Regular.ttf', (255, 226, 170))) for s in plan['shots'] if s.get('card')], credit=lettering(plan['credit'], 27, 'DejaVuSansMono-Bold.ttf'))


_G = {}
def finish(raw, i, plan, cards):
    """Up to size, a breath of grain, a soft edge, the words."""
    import cv2
    t = i / FPS; x = cv2.resize(raw, (W, HT), interpolation=cv2.INTER_CUBIC).astype('f4'); x += (x - cv2.GaussianBlur(x, (0, 0), 1.7)) * .55
    if 'g' not in _G: g = np.random.default_rng(3).standard_normal((HT + 64, W + 64)).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), .8); _G['g'] = g / g.std() * 1.5; yy, xx = np.mgrid[0:HT, 0:W]; _G['v'] = (1 - .20 * np.clip(np.hypot((xx - W / 2) / W, (yy - HT / 2) / HT) - .32, 0, 1) ** 1.4 * 2).astype('f4')[..., None]
    r = np.random.default_rng(i); a, b = r.integers(0, 64, 2); x = x * _G['v'] + _G['g'][a:a + HT, b:b + W, None]
    for a, z, L in cards['words']:
        if a - 1e-6 <= t < z: lay(x, L, 1452); break
    for a, z, L in cards['cards']:
        if a <= t < z: lay(x, L, 330, min(1, (t - a) / .12))
    if t >= plan['drop']: lay(x, cards['credit'], 1560, min(1, (t - plan['drop']) / .3))
    return np.clip(x, 0, 255).astype('u1')


# ---- pictures ------------------------------------------------------------------------------------------------------------------
def draw(d, frames, scale=SCALE):
    r = subprocess.run([os.environ.get('CQ_BPY') or sys.executable, os.path.join(HERE, 'soundbuild', 'draw.py'), d, ','.join(map(str, frames))], env=dict(os.environ, CQ_SB_SCALE=str(scale)))
    if r.returncode: sys.exit('soundbuild: Blender stopped (%d)' % r.returncode)


def encode(d, frames, out, plan):
    import cv2
    cards = cards_of(plan); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, HT), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', '6.6M', '-bufsize', '9M', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-g', '24', out], stdin=subprocess.PIPE)
    for i in frames: p.stdin.write(finish(cv2.imread(os.path.join(d, 'raw', '%05d.png' % i))[..., ::-1], i, plan, cards).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('soundbuild: ffmpeg failed')


def shares(n, parts): return [list(range(n * i // parts, n * (i + 1) // parts)) for i in range(parts)]
def times(plan, ask):
    if ask == 'auto': return [q['t0'] + (q['t1'] - q['t0']) * .6 for q in plan['shots']]
    out = []
    for a in ask.split(','):
        if ':' in a: q = next(q for q in plan['shots'] if q['shot'] == a.split(':')[0]); out.append(q['t0'] + (q['t1'] - q['t0']) * float(a.split(':')[1]))
        else: out.append(float(a))
    return out


def sheet(d, plan, ts, out, scale):
    import cv2
    fr = [min(plan['n'] - 1, int(round(t * FPS))) for t in ts]; draw(d, sorted(set(fr)), scale); cards = cards_of(plan); ims = [cv2.resize(finish(cv2.imread(os.path.join(d, 'raw', '%05d.png' % i))[..., ::-1], i, plan, cards), (360, 640), interpolation=cv2.INTER_AREA) for i in fr]; k = min(6, len(ims)); ims += [np.zeros_like(ims[0])] * (-len(ims) % k); cv2.imwrite(out, np.vstack([np.hstack(ims[j:j + k]) for j in range(0, len(ims), k)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])


TAGS = 'h264_metadata=matrix_coefficients=6:colour_primaries=1:transfer_characteristics=1:video_full_range_flag=0'      # what ffmpeg made of our RGB (601 numbers, limited range), written down so that a player does not guess 709
def join(parts, wav, out, dur):
    l = out + '.txt'; open(l, 'w').write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts)); r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', l, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-bsf:v', TAGS, '-c:a', 'copy', '-t', '%.3f' % dur, '-movflags', '+faststart', out]); os.remove(l)
    if r.returncode: sys.exit('soundbuild: could not join the parts')


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); a = sys.argv[4:]; story = K.pick('story', sorted(B.STORIES), random.Random(seed)); mode = a[0] if a else ''
    if B.STORIES[story]['song'] != os.path.basename(os.path.normpath(song_dir)): print('soundbuild: %s belongs to the song %s' % (story, B.STORIES[story]['song'])); sys.exit(3)
    if mode == '--plan': p = make_plan(song_dir, seed, story, a[1], voiced='--silent' not in a); print(json.dumps({k: p[k] for k in ('dur', 'drop', 'open', 'n', 'reader')})); print('\n'.join('%-8s %6.2f %5.2f' % (q['shot'], q['t0'], q['t1'] - q['t0']) for q in p['shots'])); return
    if mode == '--draw': d, i, n = a[1], int(a[2]), int(a[3]); plan = json.load(open(os.path.join(d, 'plan.json'))); fr = shares(plan['n'], n)[i]; draw(d, fr); encode(d, fr, os.path.join(d, 'part%02d.mp4' % i), plan); return
    if mode == '--revoice': json.dump(revoice(song_dir, story, a[1], json.load(open(a[2])), out), open(out[:-4] + '-plan.json', 'w')); return
    d = a[1] if mode == '--join' else tempfile.mkdtemp(prefix='soundbuild-')
    if mode == '--frames':
        if '--with' in a: q = a[a.index('--with') + 1]; [shutil.copy(os.path.join(q, f), d) for f in ('plan.json', 'line.npz')]
        else: make_plan(song_dir, seed, story, d, voiced=False)
        plan = json.load(open(os.path.join(d, 'plan.json'))); sheet(d, plan, times(plan, a[1]), out, float(os.environ.get('CQ_SB_SCALE') or .3)); shutil.rmtree(d, ignore_errors=True); return
    if mode != '--join': make_plan(song_dir, seed, story, d); plan = json.load(open(os.path.join(d, 'plan.json'))); draw(d, range(plan['n'])); encode(d, range(plan['n']), os.path.join(d, 'part00.mp4'), plan)
    plan = json.load(open(os.path.join(d, 'plan.json'))); join(sorted(glob.glob(os.path.join(d, 'part*.mp4'))), os.path.join(d, 'sound.m4a'), out, plan['dur']); at = B.STORIES[story]['drop']; K.CHOSEN['voice'] = plan['reader']
    json.dump(dict(K.record(), plan=dict(t0=at, t1=at + plan['dur'] - plan['drop'], story=story, reader=plan['reader'], drop=plan['drop'], cover_at=round(plan['drop'] + 1.0, 3), shots=[(q['shot'], q['t0'], q['t1']) for q in plan['shots']])), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    if mode != '--join': shutil.rmtree(d, ignore_errors=True)
    print('done', out, '%.1f s' % plan['dur'])


if __name__ == '__main__': main()
