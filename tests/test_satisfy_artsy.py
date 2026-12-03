"""The satisfying pass on the artsy pages (docs/brain/research/satisfying-artsy.md, 2026-12-02)."""
import os
import sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "studio"))
sys.path.insert(0, os.path.join(REPO, "studio", "mathviz"))


def test_tinycode_new_programs_fit_the_editor_and_run():
    pytest.importorskip("PIL")
    import tinycode_video as T
    for name in ("tiles", "seeds"):
        lines = T.PROGRAMS[name].split("\n")
        assert len(lines) <= 9 and max(len(l) for l in lines) <= 36, name
        for t in (0.0, 2.0, 9.0):                       # before, during and after the process
            ns = dict(T.NS, t=t, k=0.5, b=0.2, N=60000)
            exec(compile(T.PROGRAMS[name], name, "exec"), ns)
            assert ("F" in ns) or all(k in ns for k in ("x", "y", "c"))


def test_tinycode_tiles_end_in_order():
    """After the wave every tile is the right way round: the picture is the ordered diamond lattice."""
    import tinycode_video as T
    run = lambda t: (lambda ns: (exec(compile(T.PROGRAMS["tiles"], "tiles", "exec"), ns), ns)[1])(dict(T.NS, t=t, k=0.0, b=0.0, N=10))
    late, early = run(20.0)["F"], run(0.0)["F"]
    g = np.linspace(0, 12, 1000); u, v = np.meshgrid(g, g); i, j = u // 1, v // 1
    ordered = np.abs((u % 1 - .5) * (-1) ** (i + j) - v % 1 + .5) < .1
    assert (late == ordered).mean() > 0.999 and (early == ordered).mean() < 0.97


@pytest.mark.parametrize("vessel", ["flask", "bottle", "guitar", "bulb"])
def test_pour_fills_exactly_and_never_spills(vessel):
    import pour_sim
    n = 200; env = np.zeros(n); env[::15] = 1
    p = pour_sim.Pour(vessel, "neon", env, set(range(0, n, 60)), n, 5)
    for i in range(n):
        p.advance(i)
        assert not ((p.L > 0) & ~p.allowed).any()        # paint only inside the vessel or in the stream above its mouth
    assert p.poured == p.cap and p.fill() == 1.0 and p.full_at is not None and p.full_at <= n - 30


def test_psy_mandala_loops_back_to_frame_zero():
    import psy_satisfy
    col = lambda t: np.clip(np.stack([np.asarray(t, np.float32)] * 3, -1) % 1, 0, 1)
    m = psy_satisfy.Mandala(6, col, [15 * k for k in range(40)], 300, 3)
    assert np.allclose(m.drift(0), 0)
    a, b = m.frame(0, 0.0, 0.0), m.frame(299, 0.0, 0.0)
    assert a.shape == (960, 540, 3) and np.abs(a - b).mean() < 0.02
    assert np.abs(m.frame(m.whole + 20, 0.0, 0.0) - a).mean() > 0.02     # and something else in the middle


def test_psy_pour_ends_on_its_strokes():
    import psy_satisfy
    col = lambda t: np.clip(np.stack([np.asarray(t, np.float32)] * 3, -1) % 1, 0, 1)
    p = psy_satisfy.Pour(6, col, [15 * k for k in range(40)], 360, 3)
    kinds = [o["k"] for o in p.ops]
    assert kinds[:3] == ["drop"] * 3 and kinds[-2:] == ["tine", "tine"] and p.done < 360
    assert p.frame(0, 0.0, 0.0).shape == (960, 540, 3)


def test_fluid_pour_opener_never_says_navier_stokes():
    import opener
    o = opener.Opener("fluid", 1, obstacle="guitar", scene="pour")
    assert o.text("typed") == "$ pour --paint --into guitar"
    assert "navier" in opener.Opener("fluid", 1, obstacle="guitar", scene="tunnel").text("typed")


def test_new_caption_banks_are_there():
    for path in ("campaigns/physics_sims/captions/fluid-pour.txt", "campaigns/psy_station/captions/psy-mandala.txt",
                 "campaigns/psy_station/captions/psy-pour.txt"):
        text = open(os.path.join(REPO, path), encoding="utf-8").read()
        blocks = [b.strip() for b in text.split("\n---\n") if b.strip()]
        assert len(blocks) >= 8 and all("{name}" in b for b in blocks)
        assert "navier" not in text.lower() and "comment" not in text.lower() and "tag a friend" not in text.lower()
