"""The breakdown's other takes on a song (knob `mode`, studio/breakdown_video.py): the same page, a different thing done to
the sound. Each is heard, never faked: a part is in the sound only where its full-quality stem is, a filter or a room is
the master put through that filter or that room here, in code.

    breakdown  (breakdown_video.py itself) the full mix, each part alone in turn, everything back
    build      one part, then a second on top, then the rest, then the full mix: the song built up
    strip      the full mix, then a part taken away every couple of bars until one is left, then everything back
    filter     the master through a low-pass that opens from 150 Hz to the top, then a high-pass that closes from the
               bottom up to 2.5 kHz, then the full mix at once (the label shows the cutoff as it moves)
    room       the same song in four places, the last one the studio: a phone speaker, through a wall from the next room,
               in a car, on a club system, then as mixed (EQ, a little saturation and reverb, in code; `ROOM_FX`)
    solo       one part alone for a long stretch, then everything drops in
    swap       the voice over only the drums, then over only the bass, then over the rest of the band, then the record

A take is a list of sections: dict(n=bars, heard=stems in the sound (ALL: the master), need=the stems that must be
playing there (default: heard; `strip` keeps a quiet rest of the band in without asking it to play), fx=None | ('lp'|'hp', f0, f1) |
('room', name), lead=the stem whose colour the moment takes (None: white), label=the mode label, scene=the room's
picture (room only), lines=[(row 1, row 2), ...]). The lines are plain sentences to the viewer in the page's voice,
a few versions of each picked by the video's seed; none asks for a comment, a tag, a follow or a like.
"""
import math, random
import numpy as np

SR = 44100
ALL = ('Drums', 'Bass', 'Vocals', 'Other')
MODES = ['breakdown', 'build', 'strip', 'filter', 'room', 'solo', 'swap']
NAME = {'Drums': 'DRUMS', 'Bass': 'BASS', 'Vocals': 'VOCALS', 'Other': 'REST'}
LABEL = {'Drums': 'DRUMS', 'Bass': 'BASS', 'Vocals': 'VOCALS', 'Other': 'THE REST'}
WORD = {'Drums': 'drums', 'Bass': 'bass', 'Vocals': 'voice', 'Other': 'rest of the band'}
ROOMS = [('PHONE SPEAKER', 'phone', 'phone'), ('THROUGH THE WALL', 'wall', 'door'), ('IN THE CAR', 'car', 'car'), ('CLUB SYSTEM', 'club', 'stage')]
LP = (150.0, 18000.0); HP = (20.0, 2500.0)                     # the filter's sweeps, Hz

# The opening question, by take, under the same three keys as the breakdown's (`ask` is the page's freshness subject)
ASKS = {
    'build':  {'moving': 'At which part does this\nsong start to move you?', 'apart': 'Which part makes this\nsong feel finished?', 'nod': 'How many parts does it\ntake before you nod?'},
    'strip':  {'moving': 'How much of this song\ncan you take away?', 'apart': 'Which part would you\nmiss first?', 'nod': 'Can you keep nodding\nwhile the parts go?'},
    'filter': {'moving': 'How much of a song do\nyou need to hear?', 'apart': 'Where does this song\nlive, low or high?', 'nod': 'When does your head\nstart going?'},
    'room':   {'moving': 'Same song, five rooms.\nWhere does it hit hardest?', 'apart': 'Where does this song\nsound best to you?', 'nod': 'Which room gets your\nhead going first?'},
    'solo':   {'moving': 'Could you move to\njust the {p}?', 'apart': 'How long can you listen\nto only the {p}?', 'nod': 'Can you hear the whole\nsong in the {p}?'},
    'swap':   {'moving': 'What is this voice\nreally singing over?', 'apart': 'Same voice, other\nparts. Which one fits?', 'nod': 'Does the voice change\nwhen the band does?'},
}


def _one(rng, *opts):
    return rng.choice(opts)


def phrase(stems):
    """'the drums', 'the drums and the bass', 'the drums, the bass and the rest of the band'."""
    w = ['the ' + WORD[s] for s in stems]
    return w[0] if len(w) == 1 else ', '.join(w[:-1]) + ' and ' + w[-1]


def label(stems):
    if set(stems) == set(ALL): return 'FULL MIX'
    return ' + '.join(LABEL[s] for s in stems)


def takes(mode, order, bar, rng, have_other=True):
    """The take's sections, in bars, as a list of variants to try in turn (the first whose parts all play is cut). `order`
    is the breakdown's knob (`drums-bass-vocals`...): which part leads. `rng` picks the lines and the rooms' order."""
    near = lambda sec, lo, hi: int(min(hi, max(lo, round(sec / bar))))
    o = [s.capitalize() for s in order.split('-')]               # ['Drums', 'Bass', 'Vocals']
    out = []
    if mode == 'build':
        for other in ((True, False) if have_other else (False,)):
            two = near(4.0, 1, 3) if other else near(5.9, 2, 3)          # without the rest of the band, a step lasts longer
            seq = o[:2] + (['Other'] if other else [])
            secs, on = [], []
            for k, s in enumerate(seq):
                on = on + [s]
                if k == 0:
                    lines = [_one(rng, ('Start with only %s.' % phrase([s]), 'Everything else is built on this.'),
                                       ('Just %s for now.' % phrase([s]), 'Nothing else has come in yet.'))]
                elif s == 'Other':
                    lines = [_one(rng, ('Now everything else comes in,', 'the parts that hold the chords.'),
                                       ('Then the rest of the band', 'fills in the space above it.'))]
                else:
                    lines = [_one(rng, ('Now %s comes in' % phrase([s]), 'on top of %s.' % phrase(on[:-1])),
                                       ('Add %s' % phrase([s]), 'and hear the space fill up.'))]
                secs.append(dict(n=two, heard=tuple(on), lead=s, label=label(on), lines=lines))
            last = [s for s in ALL if s not in on]
            secs.append(dict(n=near(7.8, 3, 4), heard=ALL, lead=None, label='FULL MIX',
                             lines=[_one(rng, ('Last in: %s.' % phrase(last[:1] or ['Vocals']), 'Now it is the whole song.'),
                                             ('Put the last piece in', 'and that is the record.')),
                                    _one(rng, ('That is the whole thing.', 'Every part you just heard.'),
                                             ('Same song from the start,', 'now with everything in it.'))]))
            out.append(secs)
    elif mode == 'strip':
        two = near(4.0, 1, 3)
        for other in ((True, False) if have_other else (False,)):
            gone = o[2]; keep = [s for s in ALL if s != gone]
            secs = [dict(n=two, heard=ALL, lead=None, label='FULL MIX', lines=[])]
            secs.append(dict(n=two, heard=tuple(keep), need=tuple(s for s in keep if other or s != 'Other'), lead=gone, label='NO %s' % LABEL[gone],
                             lines=[_one(rng, ('Take %s away' % phrase([gone]), 'and the rest still holds up.'),
                                             ('First %s goes.' % phrase([gone]), 'Listen to what is left.'))]))
            if other:
                secs.append(dict(n=two, heard=tuple(o[:2]), lead=o[1], label=label(o[:2]),
                                 lines=[_one(rng, ('Now only %s.' % phrase(o[:2]), 'This is the floor of the song.'),
                                                 ('Down to %s' % phrase(o[:2]), 'and nothing on top of them.'))]))
            secs.append(dict(n=two, heard=(o[0],), lead=o[0], label=label([o[0]]),
                             lines=[_one(rng, ('Just %s left.' % phrase([o[0]]), 'The rest was built on this.'),
                                             ('One part left standing:', 'just %s, nothing else.' % phrase([o[0]])))]))
            secs.append(dict(n=near(5.9, 2, 3) if other else near(7.8, 3, 4), heard=ALL, lead=None, label='FULL MIX',
                             lines=[_one(rng, ('Now put it all back', 'and hear how much was gone.'),
                                             ('And everything at once.', 'Same song you started with.'))]))
            out.append(secs)
    elif mode == 'filter':
        out.append([dict(n=near(2.2, 1, 2), heard=ALL, lead=None, label='FULL MIX', lines=[]),
                    dict(n=near(7.8, 3, 4), heard=ALL, lead='Bass', fx=('lp',) + LP, label='LOW-PASS',
                         lines=[_one(rng, ('Only the lows get through.', 'The filter opens bar by bar.'),
                                         ('This is the song', 'with its top cut off.')),
                                _one(rng, ('More of the highs get in', 'until nothing is cut.'),
                                         ('Wider and wider', 'until it is the whole song.'))]),
                    dict(n=near(5.9, 2, 3), heard=ALL, lead='Vocals', fx=('hp',) + HP, label='HIGH-PASS',
                         lines=[_one(rng, ('Now cut it from the bottom.', 'The weight goes first.'),
                                         ('Now the lows go instead', 'and the floor drops out.')),
                                _one(rng, ('Thinner and thinner,', 'only the top is left.'),
                                         ('Just air and edges now.', 'Wait for it.'))]),
                    dict(n=near(5.9, 2, 3), heard=ALL, lead=None, label='FULL MIX',
                         lines=[_one(rng, ('And then nothing is cut.', 'That is the whole song.'),
                                         ('Everything at once.', 'Hear how wide it is now.'))])])
    elif mode == 'room':
        rooms = list(ROOMS); rng.shuffle(rooms)
        say = {'phone': [('On a phone speaker', 'the bass is almost gone.'), ('This is how most people', 'hear a song for the first time.')],
               'wall':  [('From the next room', 'you only get the kick and the bass.'), ('Through a wall', 'the low end is all that is left.')],
               'car':   [('In the car', 'the low end fills the seats.'), ('Windows up, late drive,', 'the bass gets louder.')],
               'club':  [('On a club system', 'the room becomes part of the song.'), ('In a big room', 'you feel the kick before you hear it.')]}
        secs = [dict(n=near(3.9, 1, 2), heard=ALL, lead=None, fx=('room', key), label=lab, scene=scene, lines=[_one(rng, *say[key])]) for lab, key, scene in rooms]
        secs.append(dict(n=near(5.9, 2, 3), heard=ALL, lead=None, label='AS MIXED', scene='bedroom',
                         lines=[_one(rng, ('And this is how it', 'sounded in the studio.'), ('As it was mixed,', 'on the speakers it was made on.'))]))
        out.append(secs)
    elif mode == 'solo':
        s = o[0]
        out.append([dict(n=near(9.8, 3, 5), heard=(s,), lead=s, label=label([s]),
                         lines=[_one(rng, ('Only %s,' % phrase([s]), 'for longer than feels normal.'), ('Stay with %s.' % phrase([s]), 'Everything else is coming.')),
                                _one(rng, ('Listen to how much', 'is already in this one part.'), ('Hear where it pushes', 'and where it leaves space.'))]),
                    dict(n=near(7.8, 3, 4), heard=ALL, lead=None, label='FULL MIX',
                         lines=[_one(rng, ('And then everything', 'drops in at once.'), ('There it is.', 'The rest of the song, all at once.'))])])
    elif mode == 'swap':
        beds = [s for s in o if s != 'Vocals']
        for other in ((True, False) if have_other else (False,)):
            two = near(4.0, 1, 3) if other else near(5.9, 2, 3)
            seq = beds + (['Other'] if other else [])
            say = {'Drums': _one(rng, ('The voice over just the drums.', 'Nothing tells you the key.'), ('Only the voice and the drums.', 'It turns into a chant.')),
                   'Bass': _one(rng, ('The same voice over the bass.', 'Now the notes under it matter.'), ('Voice and bass, nothing else.', 'Hear the two lines lean on each other.')),
                   'Other': _one(rng, ('Now over the rest of the band.', 'Chords, but no low end.'), ('The voice with the chords only.', 'It floats with nothing under it.'))}
            secs = [dict(n=two, heard=('Vocals', s), lead=s, label='VOCALS + %s' % LABEL[s], lines=[say[s]]) for s in seq]
            secs.append(dict(n=near(5.9, 2, 3) if other else near(7.8, 3, 4), heard=ALL, lead=None, label='FULL MIX',
                             lines=[_one(rng, ('Now all of it together.', 'This is the one on the record.'), ('And the band it was made for.', 'Every part at once.'))]))
            out.append(secs)
    else:
        raise ValueError(mode)
    for v in out:
        for sec in v: sec.setdefault('fx', None); sec.setdefault('scene', None)
    return out


def ask(mode, key, lead):
    return ASKS[mode][key].replace('{p}', WORD.get(lead, 'drums'))


# ---------------------------------------------------------------- the sound
def cutoff(fx, u):
    """The filter's cutoff (Hz) at u (0..1) through its section: a log sweep, slow at first."""
    _k, f0, f1 = fx; u = min(1.0, max(0.0, u))
    return f0 * (f1 / f0) ** (u ** 1.35)


def _biquads(kind, f):
    """Two biquads (RBJ), Q 0.54 and 1.3: 24 dB an octave with a small bump at the cutoff, like a DJ mixer's filter."""
    out = []
    for q in (0.54, 1.3):
        w = 2 * math.pi * min(f, 0.45 * SR) / SR; al = math.sin(w) / (2 * q); c = math.cos(w)
        if kind == 'lp': b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
        else: b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
        a = [1 + al, -2 * c, 1 - al]
        out.append([b[0] / a[0], b[1] / a[0], b[2] / a[0], 1.0, a[1] / a[0], a[2] / a[0]])
    return np.array(out)


def sweep(y, fx, block=256):
    """y (n, 2) through a filter whose cutoff moves (cutoff) across it, block by block, its state carried over."""
    from scipy import signal as sg
    n = len(y); out = np.zeros_like(y); zi = np.zeros((2, 2, y.shape[1]))
    for s in range(0, n, block):
        sos = _biquads(fx[0], cutoff(fx, (s + block / 2) / n))
        out[s:s + block], zi = sg.sosfilt(sos, y[s:s + block], axis=0, zi=zi)
    return out


def _f(y, kind, f, order=4):
    from scipy import signal as sg
    return sg.sosfiltfilt(sg.butter(order, f, btype=kind, fs=SR, output='sos'), y, axis=0)


def reverb(y, secs, wet, seed=1, pre=0.0, hp=None):
    """A room's tail: decaying noise (a different one each side) convolved with the sound. Made here, no samples."""
    from scipy import signal as sg
    r = np.random.default_rng(seed); n = int(secs * SR); t = np.arange(n) / SR
    ir = r.normal(0, 1, (n, 2)) * np.exp(-6.9 * t / secs)[:, None]
    ir /= np.sqrt(np.sum(ir ** 2, 0, keepdims=True)); p = int(pre * SR)
    tail = np.stack([sg.fftconvolve(y[:, c], ir[:, c])[:len(y)] for c in range(2)], 1)
    if p: tail = np.concatenate([np.zeros((p, 2)), tail[:-p]])
    if hp: tail = _f(tail, 'high', hp, 2)
    return (1 - wet) * y + wet * tail * (np.sqrt(np.mean(y ** 2)) / (np.sqrt(np.mean(tail ** 2)) + 1e-9))


def room(y, name, full):
    """The master as heard in a place. `full`: the full mix's RMS here, which each place is set against."""
    y = y.astype(np.float64); mono = y.mean(1, keepdims=True) * np.ones((1, 2))
    if name == 'phone':          # a phone's speaker: nothing under ~400 Hz, a hard bump round 2 kHz, mono, a little crunch
        x = _f(_f(mono, 'high', 420), 'low', 7500); x = x + 0.8 * _f(x, 'band', [1400, 3600], 2)
        x = np.tanh(2.2 * x / (np.percentile(np.abs(x), 99.5) + 1e-9)); lvl = 0.72
    elif name == 'wall':         # the next room: the wall takes everything but the low end; the room it is in rings
        x = _f(mono, 'low', 210) + 0.03 * _f(mono, 'band', [500, 1500], 2); x = reverb(x, 0.6, 0.45, seed=2); lvl = 0.62
    elif name == 'car':          # a car: the cabin lifts the lows, the highs are soft, the speakers are close and narrow
        mid = y.mean(1, keepdims=True); side = (y[:, :1] - y[:, 1:]) / 2; x = np.concatenate([mid + 0.4 * side, mid - 0.4 * side], 1)
        x = x + 1.3 * _f(x, 'low', 95, 2); x = _f(x, 'low', 8500, 2); x = reverb(x, 0.16, 0.18, seed=3); lvl = 0.95
    elif name == 'club':         # a club system: more sub, a big room, the whole thing pushed
        x = y + 0.7 * _f(y, 'low', 75, 2); x = reverb(x, 1.7, 0.32, seed=4, pre=0.025, hp=220)
        x = np.tanh(1.6 * x / (np.percentile(np.abs(x), 99.5) + 1e-9)); lvl = 0.98
    else:
        raise ValueError(name)
    return (x * (lvl * full / (np.sqrt(np.mean(x ** 2)) + 1e-9))).astype(np.float32)


def hz(f):
    return '%d HZ' % (int(round(f / 10.0)) * 10) if f < 1000 else '%.1f KHZ' % (f / 1000.0)
