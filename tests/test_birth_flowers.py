"""Birth flowers (studio/coverviz/bloom.py): held back, whole on a bar line, the line being typed is the part that grows."""
import inspect, sys
from pathlib import Path
import pytest, yaml

np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("numba")
REPO = Path(__file__).resolve().parents[1]; STUDIO = REPO / "studio"
for p in (STUDIO / "coverviz", STUDIO / "mathviz", STUDIO): sys.path.insert(0, str(p))
FLOWERS = {"narcissus": "DECEMBER", "snowdrop": "JANUARY", "violet": "FEBRUARY", "daffodil": "MARCH"}


def ctx(M, tempo=144.6, secs=15.4, start=48.0, lift=None):
    import ink, page
    ink.CW, ink.CH = M.CELL; n = int(secs * 30); z = np.zeros(n)
    return page.Ctx(R=M.GRID[0], C=M.GRID[1], title="t", n=n, fps=30, dur=secs, seed=3, kick=z, snare=z, bass=z, pulse=z, beat=start + np.arange(n) * tempo / 1800, strength=0, t0=0.0, lift=lift)


def test_one_month_at_a_time():
    import cover_video as CV
    t = next(x for x in yaml.safe_load((STUDIO / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if x["campaign"] == "ascii_art" and x["style"] == "cover_ascii")
    on = [k for k in FLOWERS if k not in t["retire"]["scene"]]
    assert len(on) <= 1 and all((CV.PIECES[k][2] > 0) == (k in on) for k in FLOWERS)
    if on: assert t["mix"]["scene"].get(on[0]) == 1


@pytest.mark.parametrize("name", sorted(FLOWERS))
@pytest.mark.parametrize("tempo", [110.0, 144.6, 180.0])
def test_whole_on_a_bar_line_and_typed_as_it_grows(name, tempo):
    import importlib, page
    M = importlib.import_module(name); s = ctx(M, tempo, min(15.4, 32 * 60 / tempo if tempo < 125 else 15.4)); M.setup(s); G = M.G; code = page.source(M)
    assert M.SIGN == (FLOWERS[name], name) and G.full % 4 == 0 and s.beat[0] < G.full < s.beat[-1] - 4
    for p in G.p.parts: assert "f.%s(" % p["kind"] in code[p["line"]], (p, code[p["line"]])              # the line on screen is the call that grew the part
    lines = [M.typing(i)[0] for i in range(s.n)]; assert lines == sorted(lines)                           # written top to bottom, never back
    petals = [p["beat"] for p in G.p.parts if p["kind"] == "petal"]; assert len(petals) == (3 if name == "snowdrop" else 5 if name == "violet" else 6) and max(petals) < G.full


def test_the_flower_waits_for_the_bar_where_the_song_lifts():
    import violet as M
    s = ctx(M, 180.0, 15.4, 48.0, lift=lambda b: 2.0 if b == 76 else 1.0); M.setup(s); assert M.G.full == 76


def test_the_first_frame_is_not_black_and_the_flower_is_the_brightest_thing():
    import narcissus as M
    s = ctx(M); M.setup(s); ch, col = M.draw(0); ch2, col2 = M.draw(330)
    assert col.max(-1).mean() > 25 and (ch != " ").mean() > .5 and ch.shape == M.GRID
    assert "".join(dict.fromkeys(c for r in ch2[::-1][:9] for c in r if c in "NARCIUS"))[:4] == "NARC"     # the stem reads from the ground up
