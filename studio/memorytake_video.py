#!/usr/bin/env python3
"""Style `memorytake` (nostalgia.hub.vhs, 2026-12-20, paused until Dylan has seen the sample): the one-take music video
in the page's OWN PS2-sims suburb (studio/animkit/skills/sims/memorytake.html, built on nostalgia.html's house, street,
kid and sky). ONE camera move through a childhood day, in order: the bedroom in the morning, the hall, the kitchen at
noon, the living room with the TV on, the backyard at golden hour (swing set, sandbox, doghouse), the street when the
lamps come on, the mall at night. Each change of place is a stunt landing on a downbeat: a whip pan, a push through the
doorway, a barrel roll, a crane up over the roof (always into the mall, down through its skylight), an orbit round the
kid. The sun moves with the take, the kid (in the network's Santa or elf hat) dances on the beat in every place, and the
page's own finish holds throughout: drawn at 360 x 640 with the 15-bit dither and hard pixels, a light tape pass (chroma
bleed, a head-switch tear, a tracking band rolling through as the camera lands), the camcorder stamp running from 7:31 AM
to the night with the date, a blinking ▶ PLAY, a POV line at the top, "song – <title>" over the last 2 s (as `memory`).
No pool and no school: the 2026-11-25 review retired both on this page (they did a fifth of its best).

    python studio/memorytake_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1")
    python studio/memorytake_video.py SONG_DIR SEED X --frames auto --sheet OUT.png
    CQ_TAKE_ROUTE="bedroom,kitchen,street,mall" CQ_TAKE_STUNTS="push,whip"

Knobs: open (the first place; SUBJECT), pace (five / six places), duo (the kid's hat), line (the POV line), credit."""
import os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K
import pagetake as PT

ORDER = ['bedroom', 'hallway', 'kitchen', 'living', 'backyard', 'street', 'mall']
WORLDS = {w: {} for w in ORDER}
WORLDS['hallway']['tight'] = True; WORLDS['kitchen']['tight'] = True
STUNTS = {'whip': 0.4, 'push': 0.55, 'roll': 0.62, 'loop': 1.0, 'orbit': 1.0}
OPEN = ['bedroom', 'hallway', 'kitchen']
LINES = ["POV: a whole summer day, 2003", "POV: it's the last saturday of summer break", "POV: you're 9 and the day lasts forever",
         "POV: summer 2004. no phone, no plans", "POV: one day of summer break, start to finish"]
DATES = ['AUG 31 2003', 'JUL 17 2004', 'AUG 14 2002', 'JUN 26 2004']
BUILDER = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_memorytake.py')


def day_route(n, opening, rng):
    """The opening place, then n-1 of the places after it in the day, in the day's order (fewer if the day runs out)."""
    later = ORDER[ORDER.index(opening) + 1:]
    return [opening] + sorted(rng.sample(later, min(n - 1, len(later))), key=ORDER.index)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    t0 = PT.window_start(); r = random.Random(seed * 6151 + 433)
    opening = K.pick('open', OPEN, r)
    pace = K.pick('pace', sorted(PT.PACES), r)
    duo = K.pick('duo', ['santa', 'elf', 'santa', 'elf', 'none'], r)
    line = K.pick('line', LINES, r)
    credit = K.pick('credit', ['end', 'none'], r)
    song = PT.song_of(song_dir); fr, fs = PT.forced_lists()
    p = PT.plan(song, t0, PT.PACES[pace], r, opening, WORLDS, STUNTS, forced_route=fr or day_route(PT.PACES[pace], opening, r), forced_stunts=fs)
    sc = p['scenes']
    for i in range(1, len(sc)):                    # into the mall: always the crane up over the roofs and down through its skylight
        if sc[i]['name'] == 'mall' and sc[i]['stunt'] != 'loop':
            sc[i]['stunt'] = 'loop'; sc[i]['sd'] = min(STUNTS['loop'], 0.45 * (sc[i - 1]['t1'] - sc[i - 1]['t0']))
    sp = PT.base_spec(song, p, seed)
    sp.update(duo=duo, line=line, date=r.choice(DATES), song=song.get('title', '') if credit == 'end' else '', mb=6)
    PT.run_html('memorytake', BUILDER, sp, p, song_dir, out)


if __name__ == '__main__':
    main()
