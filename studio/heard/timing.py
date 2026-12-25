"""When everything happens, for the drawing and the sound alike. No Blender, no audio here: the song's own beat grid (song.json) and,
for circle, the hits measured in the separated drums (circle_hits.json, written by sound.py on a runner)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SONGS = os.path.join(os.path.dirname(HERE), 'songs'); FPS = 30
FILMS = dict(places=dict(song='talk', bar=33, bars=10), circle=dict(song='hair-of-the-dog', bar=17, bars=12))


def grid(film):
    """t0 in the song, and the film's own time of every sixteenth (bars*16 + 1 of them)."""
    f = FILMS[film]; bt = np.array(json.load(open(os.path.join(SONGS, f['song'], 'song.json')))['beat_times']); b = bt[f['bar'] * 4:f['bar'] * 4 + f['bars'] * 4 + 1]
    return float(b[0]), np.interp(np.arange(f['bars'] * 16 + 1) / 4, np.arange(len(b)), b - b[0])


FRAMES = {k: int(round(grid(k)[1][-1] * FPS)) for k in FILMS}


def hits():
    """circle: [(film time, bar, step, strength)] for kick, snare and hat."""
    p = os.path.join(HERE, 'circle_hits.json'); return json.load(open(p)) if os.path.exists(p) else None
