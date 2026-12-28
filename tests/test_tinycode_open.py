"""tinycode: there is a picture in the square on frame 0, whatever the program and the opener (2026-12-22: a third of the page's
videos opened on an empty box, or showed the picture for 6 frames and took it away)."""
import os, sys
import pytest

for lib in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(lib)
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(REPO, 'studio', 'mathviz'), os.path.join(REPO, 'studio')]
import yaml
import tinycode_video as T

SONG = os.path.join(REPO, 'studio', 'songs', 'talk')
with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as fh:
    OFF = set(next(t for t in yaml.safe_load(fh)['targets'] if t['style'] == 'tinycode')['retire']['program'])


def video(**knobs):
    T.K.FORCED.clear(); T.K.FORCED.update(knobs)
    try: return T.Video(SONG, 5, 30.0, 45.0)
    finally: T.K.FORCED.clear()


@pytest.mark.skipif(not os.path.exists(os.path.join(SONG, 'master.ogg')), reason='no song files')
@pytest.mark.parametrize('program', sorted(set(T.PROGRAMS) - OFF))
def test_every_live_program_draws_something_on_frame_0(program):
    v = video(program=program, trail='0.0', glow='0.6', palette='neon', opener='live'); c = v.canvas(0)
    assert (c.max(-1) > 40).mean() > 0.05 and c.mean() > 8, program


@pytest.mark.skipif(not os.path.exists(os.path.join(SONG, 'master.ogg')), reason='no song files')
@pytest.mark.parametrize('kind', ['none', 'live', 'fast'])
def test_the_square_is_never_blank_while_the_program_types(kind):
    v = video(program='plasma', opener=kind, credit='persistent', layout='editor')
    for i in (0, 8, 20, 50):
        f = v.frame(i); assert f[v.cy:v.cy + v.S, (T.W - v.S) // 2:(T.W + v.S) // 2].mean() > 40, (kind, i)
    assert (v.typed(0) >= len(v.code)) == (kind == 'none') or v.land == 0


def test_the_knot_never_closes_on_itself():
    import math
    for k in (0.0, 0.3, 0.6, 1.0):
        ns = dict(T.NS, t=0.0, k=k, b=0.0, N=600); exec(T.PROGRAMS['knot'], ns); assert math.gcd(int(ns['p']), int(ns['q'])) == 1
