#!/usr/bin/env python3
"""nostalgia.hub.vhs `lights` (2026-12-27): "be home before the streetlights come on". A boy on a bike at dusk; the lamps of his street come on
behind him, one a beat, and they catch up; his mother is on the porch; the last lamp is his own, and it comes on where the song drops.

    python studio/lights_video.py OUT.mp4 [--beats 0,8,31 --sheet X.png]

The page is studio/animkit/skills/lights/lights.js on the console kit. The song and its place are chosen by hand (FILM): 32 beats, then the drop.
Not a nightly style: one film, booked by hand, until Dylan has seen it."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pagetake as PT
BUILD = os.path.join(HERE, 'animkit', 'skills', 'lights', 'build.py')
FILM = dict(song='fixation', start=16.1, beats=42.5, say=dict(hook='be home before the<br>streetlights come on', mom='\u201cwash your hands.\u201d', late='he\u2019s grounded.'))


def main():
    out = os.path.abspath(sys.argv[1]); d = os.path.join(HERE, 'songs', FILM['song']); song = PT.song_of(d); bt = song['beat_times']; dn = song.get('downbeats') or song.get('downbeat_times') or bt[::4]
    a = min(dn, key=lambda x: abs(x - FILM['start'])); b = [round(x - a, 4) for x in bt if x >= a - 1e-3][:60]; at = lambda q: b[int(q)] + (q % 1) * (b[int(q) + 1] - b[int(q)]); dur = round(at(FILM['beats']), 3)
    if '--beats' in sys.argv: sys.argv += ['--frames', ','.join('%.3f' % at(float(q)) for q in sys.argv[sys.argv.index('--beats') + 1].split(','))]
    PT.run_html('lights', BUILD, dict(dur=dur, beats=b, seed=4, title='\u266a %s \u2014 Close Quarters' % song['title'], say=FILM['say']), dict(scenes=[dict(name='lights', t0=0, t1=dur)], start=a, dur=dur, beats=b), d, out, dict(what='be home before the streetlights come on'))


if __name__ == '__main__': main()
