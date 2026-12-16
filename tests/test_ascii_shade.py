"""The lit-render-to-letters core (studio/coverviz/shade.py) and the 3D it draws from (studio/coverviz/sdf.py), built
2026-12-16 after Dylan: "Other ascii accounts are way more high quality than ours and that's not ok"."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("PIL")

STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO / "coverviz")); sys.path.insert(0, str(STUDIO))


@pytest.fixture()
def shade():
    import ink, shade as S
    ink.CW, ink.CH = 9, 16
    S.glyphs(9, 16).prev = None
    return S


def test_the_ramp_is_ordered_by_measured_ink_and_has_no_words(shade):
    g = shade.glyphs(9, 16)
    ramp = "".join(g.chars[g.ramp])
    assert ramp[0] == " " and len(ramp) >= 9
    assert np.all(np.diff(g.cover[g.ramp]) > 0)                       # each step really is heavier in this font
    assert not any(c.isalpha() for c in ramp) and "$" not in ramp


def test_black_is_empty_and_light_fills_heavier(shade):
    R, C = 4, 8
    for v, want in ((0.0, " "), (1.0, None)):
        img = np.full((R * 3, C * 2, 3), v, np.float32)
        ch, col = shade.letters(img, outline=False, hold=0)
        if want == " ": assert (ch == " ").all()
        else: assert np.isin(ch, ["#", "@"]).mean() > .9 and col.min() > 200   # white light: the heaviest marks, near white
    ramp = np.repeat(np.linspace(0, .6, C * 2)[None, :, None], R * 3, 0).repeat(3, 2).astype(np.float32)
    shade.glyphs(9, 16).prev = None
    ch, _ = shade.letters(ramp, outline=False, hold=0)
    g = shade.glyphs(9, 16); ink = {c: g.cover[k] for k, c in enumerate(g.chars)}
    row = [ink[c] for c in ch[1]]
    assert row[-1] > row[1] and row[0] == 0                           # more light, more ink


def test_a_depth_edge_becomes_a_stroke_in_its_direction(shade):
    R, C = 6, 12
    depth = np.full((R * 3, C * 2), 5.0, np.float32); depth[:, C:] = np.inf      # a wall ends at a vertical line
    img = np.zeros((R * 3, C * 2, 3), np.float32); img[:, :C] = .5
    ch, _ = shade.letters(img, depth, hold=0)
    assert (ch[:, C // 2 - 1:C // 2 + 1] == "|").any()


def test_dot_grid_marks_every_cell(shade):
    img = np.random.default_rng(1).random((30, 20, 3)).astype(np.float32) * .3
    ch, col = shade.letters(img, cell=(10, 10), marks="-·•●●")
    assert ch.shape == (10, 10) and (ch != " ").all() and col.max(-1).min() >= 12


def test_sdf_finds_a_sphere_and_its_normal():
    import ink, sdf
    ink.CW, ink.CH = 9, 16
    eye, rays = sdf.camera(10, 20, (0, 0, -5), (0, 0, 0), 40)
    f = lambda p: sdf.sphere(p, (0, 0, 0), 1)
    far, p, on = sdf.march(f, eye, rays)
    assert on[15, 20] and abs(far[15, 20] - 4) < .05 and not on[0, 0]
    n = sdf.normal(f, p)
    assert np.allclose(np.linalg.norm(n, axis=-1), 1, atol=1e-3) and (n[:, 2] < .05).all()
    lit = sdf.shadow(f, p, n, (0, 0, -1))
    assert lit.min() > .9                                             # the side facing the light is not in shadow
    d = sdf.lazy(p, sdf.sphere(p, (0, 0, 0), 2), f)                   # a bound changes nothing near the shape
    assert np.allclose(d, f(p), atol=1e-5)
