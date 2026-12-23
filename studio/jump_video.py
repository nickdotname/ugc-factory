#!/usr/bin/env python3
"""retro.vibes.arcade `jump` (2026-12-23): an original game with one button, and every jump is ten times as high as the last:
a table (1 m), a roof (10 m), a tower (100 m), the clouds (1 km), a jet (10 km), space (100 km), a satellite (1,000 km), and at
10,000 km the animal goes through the sky of the level, stands on top of it, sees the box it lives in, and falls all the way
back to the garden, where the video starts again.

    python studio/jump_video.py SONG_DIR SEED OUT.mp4 [--frames auto|1.5,3 --sheet X.png]      (CQ_WINDOW="t0,t1")

studio/animkit/skills/jump/jump.html (three.js, 540 x 960 with a console's 15-bit colours, hard pixels). The world is one
world at its true size, so the zoom out is real; the heights are true (sources in the page's header). Every landing is on a
beat, the big ones on bar lines. Why: invented games people half believe in are what game pages went viral with in late 2025
(Bird Game 3: millions of views, https://vc.ru/social/2643291), and "where does this end" is a reason to stay.
Knobs: hero (frog, chicken, penguin, pig), light (day, dusk, morning), start (garden, beach, market, farm), beyond (the
other levels, a gumball machine, a giant of the same animal who is playing), line."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'jump', 'build_jump.py')
STARTS = ['garden', 'beach', 'market', 'farm']                 # each has its own 1 m and 10 m landing (START in jump.html)
BEYOND = ['levels', 'gumballs', 'giant']                     # what is on the other side of the sky
LINES = ['every jump is\n10x higher', 'one button.\n10x higher every time', 'jump 8 breaks the game', 'how high does\nthis game go?']


def plan(song, t0):
    """Landings on beats: two short jumps, then one a bar (half a bar when the song is slow), out through the sky, and the fall onto a bar line."""
    dn = song.get('downbeats') or song.get('downbeat_times') or song['beat_times'][::4]; t0 = min(t0, max(dn[0], song['beat_times'][-1] - 30)); a = next(x for x in dn if x >= t0 - .02); b = [x - a for x in song['beat_times'] if x >= a - 1e-3]; spb = (b[32] - b[0]) / 32
    big = 4 if spb < .56 else 2 if spb > .8 else 3; small = 2 if spb < .8 else 1; pop, fall = max(4, round(4.6 / spb / 2) * 2), max(2, round(2.0 / spb))
    at, jumps, hs = 0, [], [0] + [10 ** k for k in range(8)]
    for k in range(8): n = small if k < 2 else big; jumps.append(dict(t0=b[at], t1=b[at + n], h0=hs[k], h1=hs[k + 1])); at += n
    end = b[at + pop + fall]; return a, dict(jumps=jumps, pop=b[at], fall=b[at + pop], land=end, dur=round(end + 1.0, 3), beats=[round(x, 3) for x in b if x < end + 3])


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); r = random.Random(seed * 7919 + 1010); song = PT.song_of(song_dir); a, sp = plan(song, PT.window_start())
    hero = K.pick('hero', ['frog', 'chicken', 'penguin', 'pig'], r); sp.update(hero=hero, light=K.pick('light', ['day', 'dusk', 'morning'], r), start=K.pick('start', STARTS, r), beyond=K.pick('beyond', BEYOND, r), line=K.pick('line', LINES, r), title=song['title'], seed=seed % 89 + 1)
    p = dict(scenes=[dict(name='jump', t0=0, t1=sp['dur'])], start=a, dur=sp['dur'], beats=sp['beats']); PT.run_html('jump', BUILD, sp, p, song_dir, out, dict(what='%s, %s, %s: %s' % (hero, sp['start'], sp['beyond'], sp['line'].replace('\n', ' '))))


if __name__ == '__main__': main()
