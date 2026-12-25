"""When everything happens, for the drawing and the sound alike. No Blender, no audio here: the song's own beat grid (song.json) and,
for circle, the hits measured in the separated drums (circle_hits.json, written by sound.py on a runner)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SONGS = os.path.join(os.path.dirname(HERE), 'songs'); FPS = 30
# beat: where the film starts, counted in song.json's beats. circle starts 2.5 beats into a bar of that grid: the snares sit on its 7th and
# 15th sixteenth, so the song's real bar (kick on one, snare on two and four) starts there.
# places starts 3 beats into a bar of its grid for the same reason: the song's kick stops for four beats in the kitchen and comes back at the last doorway.
FILMS = dict(places=dict(song='talk', beat=33 * 4 + 3, bars=10), circle=dict(song='hair-of-the-dog', beat=16 * 4 + 2.5, bars=12))


def grid(film):
    """t0 in the song, and the film's own time of every sixteenth (bars*16 + 1 of them)."""
    f = FILMS[film]; bt = np.array(json.load(open(os.path.join(SONGS, f['song'], 'song.json')))['beat_times']); g = np.interp(f['beat'] + np.arange(f['bars'] * 16 + 1) / 4, np.arange(len(bt)), bt); return float(g[0]), g - g[0]


FRAMES = {k: int(round(grid(k)[1][-1] * FPS)) for k in FILMS}


def hits():
    """circle: {kick|snare|hh: [{t: film time, step: sixteenth, off: ms from the grid, s: strength}]}, as measured in the separated drums."""
    return json.load(open(os.path.join(HERE, 'circle_hits.json')))
