#!/usr/bin/env python3
"""One question, held for fifteen seconds (2026-12-22). Two styles share the page studio/animkit/skills/suspense/:

  corner  nostalgia.hub.vhs    a screensaver logo on a bedroom television, the two of them on the rug: will it hit the corner?
  claw    retro.vibes.arcade   a claw machine full of plush Dylans and Nicks, three coins: will it hold on?

    CQ_SUSPENSE=claw python studio/suspense_video.py SONG_DIR SEED OUT.mp4 [--frames 1,5,9 --sheet X.png]     (CQ_WINDOW="t0,t1")
    (corner_video.py and claw_video.py set the style; those are what nightly.py calls)

Why: both pages were at 13 and 121 median with scenes where nothing is at stake; what the network's big posts share is one thing to
wait for (the odd one out, the loop that closes, the race). corner is honest: the logo moves at one constant speed, its two bounce
times drift together by the same amount every pass, so each miss is nearer than the last and the last pass meets the corner on a
bar line. In claw the first grab slips at once, the second lets go over the glass, the third is dropped into the chute on a bar line.
Knobs: room / which corner (corner), prize and order (claw), line."""
import math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'suspense', 'build_suspense.py')
LINES = {'corner': ['will it hit the corner?', 'nobody move', 'friday night, 2003', "don't blink"],
         'claw': ['three coins. will it hold on?', 'last three coins. go', "it's always the last coin", 'please. just this once']}


def grid(song, t0, want):
    """Beats from t0 on, and the bar line nearest `want` seconds in (every fourth beat from the first)."""
    t0 = min(t0, max(song['beat_times'][0], song['beat_times'][-1] - want - 8))      # a song whose counted beats stop early (Notta Problem, 88 s): the latest stretch that has them (2026-12-23: claw failed a night)
    b = [x for x in song['beat_times'] if x >= t0 - .01]; dn = [x for x in (song.get('downbeats') or song.get('downbeat_times') or b[::4]) if x >= b[0] + 4]
    a = b[0]; land = min(dn, key=lambda x: abs(x - a - want)); return a, [round(x - a, 3) for x in b if x < land + 8], land - a


def corner(song, seed, r):
    room = K.pick('room', ['bedroom', 'basement', 'attic'], r); cor = K.pick('corner', ['tl', 'tr', 'bl', 'br'], r); t0, beats, land = grid(song, PT.window_start(), 13.6); spb = beats[1] - beats[0]
    n = min((2, 3, 4, 6, 8), key=lambda k: abs(k * spb - 1.95)); tx = n * spb; ty = tx * (1 + 1 / 20); N = 40 + ('r' in cor); M = 40 + ('b' in cor)
    hits = [(round(land - k * (tx + ty) / 2, 3), round(max(0, 1 - .17 * k), 2)) for k in range(1, 7) if land - k * tx > .6]
    return dict(mode='corner', room=room, land=round(land, 4), dur=round(land + 2.6, 3), beats=beats, hits=hits, path=dict(tx=round(tx, 5), ty=round(ty, 5), x0=N - land / tx, y0=M - land / ty, ex=N % 2, ey=M % 2)), t0, dict(corner=cor)


def claw(song, seed, r):
    lead = K.pick('prize', ['red', 'blue'], r); other = 'blue' if lead == 'red' else 'red'; t0, beats, land = grid(song, PT.window_start(), 15.6); q = lambda t: min(beats, key=lambda b: abs(b - t))
    def play(a, x, z, who, ry, x0=0, far=0.0, win=False, fall=0.0, sl=.4):
        d, g = a + 1.05, a + 1.95; u = g + .28; top = u + .95; end = top + (1.5 if win else 1.35)
        f = land if win else q(fall); return dict(t0=a, tD=d, tG=g, tU=u, tT=top, tL=end if not win else land - .9, tF=round(f, 3), tE=round(f + (.35 if win else .75), 3), x=x, z=z, x0=x0, who=who, ry=ry, far=far, win=win, sl=sl, xs=x + (-.86 - x) * far, zs=z + (.55 - z) * far)
    p1 = play(.25, .72, .30, other, -.25, x0=.1, fall=3.55, sl=.35); a2 = p1['tF'] + .75; p2 = play(a2, .15, .42, lead, .1, far=.62, fall=a2 + 4.35, sl=.8); a3 = p2['tF'] + .7; p3 = play(a3, .62 if seed % 2 else .55, .05, lead, -.1, win=True)
    if p3['tT'] > land - 1.6:                                          # a short bar: the first grab goes and the other two keep their time
        raise SystemExit(3)
    return dict(mode='claw', land=round(land, 4), dur=round(land + 2.4, 3), beats=beats, plays=[p1, p2, p3]), t0, dict(prize=lead)


def main(style):
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); r = random.Random(seed * 7919 + 613); song = PT.song_of(song_dir)
    sp, t0, extra = {'corner': corner, 'claw': claw}[style](song, seed, r); sp.update(line=K.pick('line', LINES[style], r), title=song['title'], seed=seed % 97)
    p = dict(scenes=[dict(name=style, t0=0, t1=sp['dur'])], start=t0, dur=sp['dur'], beats=sp['beats'])
    PT.run_html(style, BUILD, sp, p, song_dir, out, dict(extra, land=sp['land'], what=sp['line']))


if __name__ == '__main__': main(os.environ.get('CQ_SUSPENSE', 'corner'))
