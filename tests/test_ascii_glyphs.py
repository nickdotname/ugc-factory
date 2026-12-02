"""The shape letters (studio/asciiviz/glyphs.py): each cell's letter follows the shape of the light in it."""
import os, sys
import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("PIL")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'studio', 'asciiviz'))


def _font():
    for root in (os.path.join(HERE, '..', 'fonts'), '/usr/share/fonts', '/Library/Fonts'):
        for d, _, fs in (os.walk(root) if os.path.isdir(root) else ()):
            if 'DejaVuSansMono-Bold.ttf' in fs: return os.path.join(d, 'DejaVuSansMono-Bold.ttf')
    pytest.skip('no DejaVu Sans Mono Bold')


@pytest.fixture(scope='module')
def shapes():
    import glyphs
    return glyphs.Shapes(_font(), 12, 22)


def letters(shapes, grey, rows, cols):
    shapes.prev = None
    return np.array(list(shapes.chars))[shapes.pick(shapes.sample(grey, rows, cols))]


def test_black_is_empty_and_white_is_heavy(shapes):
    out = letters(shapes, np.zeros((66, 48), np.float32), 3, 4)
    assert (out == ' ').all()
    out = letters(shapes, np.ones((66, 48), np.float32), 3, 4)
    assert all(shapes.ink[shapes.idx[c]] > 0.25 for c in out.ravel())


def test_an_edge_picks_a_letter_of_that_shape(shapes):
    top = np.zeros((22, 12), np.float32); top[:7] = 1          # light only at the top of the cell
    bottom = np.zeros((22, 12), np.float32); bottom[-7:] = 1   # light only at the bottom
    t, b = letters(shapes, top, 1, 1)[0, 0], letters(shapes, bottom, 1, 1)[0, 0]
    assert t in "'`\"^~-*" and b in "_.,", (t, b)


def test_a_still_picture_keeps_its_letters(shapes):
    rng = np.random.default_rng(1); grey = rng.random((220, 240)).astype(np.float32)
    shapes.prev = None
    a = shapes.pick(shapes.sample(grey, 10, 20)).copy()
    b = shapes.pick(shapes.sample(np.clip(grey + rng.normal(0, 0.01, grey.shape).astype(np.float32), 0, 1), 10, 20))
    assert (a == b).mean() > 0.95


def test_no_dollar_sign(shapes):
    assert '$' not in shapes.chars
