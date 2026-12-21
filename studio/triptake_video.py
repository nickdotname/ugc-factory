#!/usr/bin/env python3
"""Style `triptake` (psychedelic.station, 2026-12-20, paused until Dylan has seen the sample): the one-take music video
in the page's OWN life-sim trip kit (studio/animkit/skills/sims/triptake.html, built on trip.html's kit). ONE camera
move through 5-6 of the page's places, the living room with the lava lamp, the funeral home (grandma sits up and waves
on the beat), the classroom, the dinner table, a bedroom, the street at night, each change of place a stunt (whip, push
through the back door, barrel roll, loop up over the cut-away walls, orbit round the duo) that lands on a downbeat.
The duo, Red in the Santa hat and Blue in the elf hat (the page's DUO look), dance on the beat in every place; the
song's title, band and album are a framed print, a hymn board, the chalkboard, a banner, a poster and a neon shop sign.
The trip's perception pass (breathing, drift, tracers, form constants, tunnel vision, a hue step on every beat) is
light in the first place and all the way on by the last; every stunt folds the picture into a kaleidoscope that opens
out on the landing. The game message box ('You take a huge hit / off to the DMT realm') opens it, as on the trips.
No voice; the song (nightly's `audio: instrumental` may swap the vocal out). The song card is nightly's end card.

    python studio/triptake_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1")
    python studio/triptake_video.py SONG_DIR SEED X --frames auto --sheet OUT.png
    CQ_TAKE_ROUTE="home,funeral,street" CQ_TAKE_STUNTS="push,loop"     (force a route / stunts)

Knobs: open (the first place; SUBJECT), pace (five / six places), duo (who leads: santa / elf), message (the opening box:
the old game lines or, twice as often, a question: QUESTIONS), wallpaper."""
import os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K
import pagetake as PT

WORLDS = {'home': {}, 'funeral': {}, 'classroom': {}, 'dinner': {}, 'bedroom': {}, 'street': dict(last=True)}
STUNTS = {'whip': 0.36, 'push': 0.5, 'roll': 0.62, 'loop': 0.9, 'orbit': 1.0}
LINES = [('You take a huge hit', 'off to the DMT realm'), ('Fun +1000', 'reality: loading...'), ('Third eye: OPEN', 'please do not disturb'),
         ('Vibes: maxed out', 'everything is music'), ('Reality -100', 'the walls are dancing')]
# 2026-12-21 (Dylan: "big heavy questions off the bat that draw the user in to stay"): the same game message box opening
# on a question (line 1 the question, short enough for the box: <= 17 characters; line 2 the game's dry answer). Together
# drawn twice as often as the old lines, so `message` learns which opening holds people.
QUESTIONS = [('Is this real?', 'the room says maybe'), ('Who is dancing?', 'you, or the song?'), ('Are you awake?', 'the walls are unsure'),
             ('Does it ever end?', 'one more room...'), ('Is this a replay?', 'it feels familiar')]
MESSAGES = LINES + QUESTIONS
MESSAGE_WEIGHTS = [3] + [1] * (len(LINES) - 1) + [2.8] * len(QUESTIONS)
PAPERS = ['teal', 'mustard', 'rose', 'sky']
BUILDER = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_triptake.py')


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    t0 = PT.window_start(); r = random.Random(seed * 7919 + 977)
    opening = K.pick('open', sorted(w for w in WORLDS if not WORLDS[w].get('last')), r)
    pace = K.pick('pace', sorted(PT.PACES), r)
    lead = K.pick('duo', ['santa', 'elf'], r)
    line = K.pick('message', [a + ' / ' + b for a, b in MESSAGES], r, weights=MESSAGE_WEIGHTS).split(' / ')
    paper = K.pick('wallpaper', PAPERS, r)
    song = PT.song_of(song_dir); fr, fs = PT.forced_lists()
    p = PT.plan(song, t0, PT.PACES[pace], r, opening, WORLDS, STUNTS, forced_route=fr, forced_stunts=fs)
    sp = PT.base_spec(song, p, seed)
    sp.update(lines=line, wallpaper=paper, duo=lead, hue0=round(r.random(), 2), wedges=r.choice([6, 8, 12]), scale=0.75, mb=4)
    if os.environ.get('CQ_TAKE_SCALE'): sp['scale'] = float(os.environ['CQ_TAKE_SCALE'])
    PT.run_html('triptake', BUILDER, sp, p, song_dir, out)


if __name__ == '__main__':
    main()
