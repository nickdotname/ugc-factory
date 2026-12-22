#!/usr/bin/env python3
"""Style `bandtake` (close__quarters, 2026-12-21, paused until Dylan has seen the sample): the one-take music video he
asked for ("3D one-take music videos with crazy transitions through cool scenes" with the hat duo), in a look that is
the band's: EDUCATION is an album about school, so it is one school day (hallway, classroom, dorm, subway, rooftop)
that always ends on a stage. ONE camera move, every change of place a stunt landing on a downbeat; Red (Santa hat) and
Blue (elf hat) dance, and play where there is a show (Blue or Red on guitar, the other at the mic). The payoff is the
line, not a drop: each sung phrase is written on something in the place (a paper banner, the chalkboard, neon, the
train's sign, the screen behind the stage) and lights word by word as it is sung.
No blox characters (those are what.if.town's), no trip pass and no game boxes (psychedelic.station's).

    python studio/bandtake_video.py SONG_DIR SEED OUT.mp4                      (CQ_WINDOW="t0,t1")
    python studio/bandtake_video.py SONG_DIR SEED X --frames auto --sheet OUT.png
    CQ_TAKE_ROUTE="hallway,subway,stage" CQ_TAKE_STUNTS="push,loop" CQ_TAKE_SCALE=0.5

Only stretches whose words measure as in sync (nightly.py NEEDS_WORDS); with no lyrics it exits 3. The song's own
sound, vocals in. Knobs: open (the first place; SUBJECT), pace, duo (who sings), palette."""
import os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K
import pagetake as PT

WORLDS = {'hallway': {}, 'classroom': {}, 'dorm': {}, 'subway': {}, 'rooftop': {}, 'stage': dict(last=True)}
STUNTS = {'whip': 0.36, 'push': 0.5, 'roll': 0.62, 'loop': 0.9}         # no orbit: it swings behind the rooms' back walls
PALETTES = ['acid', 'edu', 'ember']
BUILDER = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_bandtake.py')


def route(n, opening, rng):
    """The opening place, others in any order, the stage always last."""
    mid = [w for w in sorted(WORLDS) if w not in (opening, 'stage')]; rng.shuffle(mid)
    return [opening] + mid[:n - 2] + ['stage']


def phrases(song_dir, start, dur, beats):
    import lyricworld_video as LW
    out = []
    for a, b, ws, _ in LW.read_phrases(song_dir, [b + start for b in beats], start, start + dur):
        if a - start < dur - 0.2: out.append(dict(t0=round(a - start, 3), t1=round(b - start, 3), words=[[w, round(t - start, 3)] for w, t in ws]))
    return out


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    if os.environ.get('CQ_LYRICS') == 'none': print('skip: no words that measure as in sync here'); sys.exit(3)
    t0 = PT.window_start(); r = random.Random(seed * 7919 + 613)
    opening = K.pick('open', sorted(w for w in WORLDS if not WORLDS[w].get('last')), r)
    pace = K.pick('pace', sorted(PT.PACES), r)
    lead = K.pick('duo', ['santa', 'elf'], r); palette = K.pick('palette', PALETTES, r)
    song = PT.song_of(song_dir); fr, fs = PT.forced_lists()
    p = PT.plan(song, t0, PT.PACES[pace], r, opening, WORLDS, STUNTS, forced_route=fr or route(PT.PACES[pace], opening, r), forced_stunts=fs)
    ph = phrases(song_dir, p['start'], p['dur'], p['beats'])
    if not ph: print('skip: nothing sung in this stretch'); sys.exit(3)
    sp = PT.base_spec(song, p, seed); sp.update(phrases=ph, duo=lead, palette=palette, scale=0.75, mb=4, credit='♪ %s / %s' % (song['title'].lower(), song.get('artist', 'Close Quarters').lower()))
    if os.environ.get('CQ_TAKE_SCALE'): sp['scale'] = float(os.environ['CQ_TAKE_SCALE'])
    PT.run_html('bandtake', BUILDER, sp, p, song_dir, out)


if __name__ == '__main__':
    main()
