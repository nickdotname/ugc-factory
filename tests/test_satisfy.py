"""studio/satisfy_video.py (digital.petri.dish, style `satisfy`): the dish simulation keeps its material, heals, loops,
and its words and wiring follow the network's rules."""
import importlib, math, os, re, sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("numba")
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))


@pytest.fixture()
def SV(monkeypatch):
    monkeypatch.setenv('CQ_KNOBS', '')
    import knobs
    importlib.reload(knobs)
    import satisfy_video
    return importlib.reload(satisfy_video)


def polar(SV, level=30.0):
    rr = (np.arange(SV.NR) + 0.5) * SV.DR
    h = np.full((SV.NR, SV.NT), level, np.float64)
    return rr, h, np.zeros_like(h)


def volume(SV, rr, h):
    return float((h * rr[:, None] * SV.DR * SV.DT).sum())


def test_scoop_and_drop_keep_the_material(SV):
    rr, h, loose = polar(SV)
    v0 = volume(SV, rr, h)
    taken = SV._carve(h, loose, rr, 200.0, 40.0, 1.0, 0.0, 84.0, 62.0, 6.0, 30.0, 10.0)
    assert taken > 1e5
    assert volume(SV, rr, h) == pytest.approx(v0 - taken, rel=1e-6)
    SV._mound(h, loose, rr, -150.0, -120.0, 66.0, taken, 3.3)
    assert volume(SV, rr, h) == pytest.approx(v0, rel=1e-6)


def test_the_stylus_and_slumping_keep_the_material(SV):
    rr, h, loose = polar(SV)
    v0 = volume(SV, rr, h)
    for k in range(40):
        SV._plough(h, loose, rr, 150 + 3 * k, 60.0, 12.0, 8.0, 10.0)
    assert volume(SV, rr, h) == pytest.approx(v0, rel=1e-6)
    assert h.min() < 15 and h.max() > 31                                  # a trench, and berms beside it
    prof = np.full((SV.NR, SV.NT), 30.0)
    SV._relax(h, loose, rr, prof, SV.REPOSE, 6)
    assert volume(SV, rr, h) == pytest.approx(v0, rel=1e-4)


def test_the_ball_keeps_the_sand(SV):
    h = np.full((300, 300), 20.0)
    for x in range(60, 240, 2):
        SV._stamp_xy(h, float(x), 150.0, 18.0, 11.0)
    assert h.sum() == pytest.approx(300 * 300 * 20.0, rel=1e-9)
    assert h[150, 150] < 13 and h.max() > 21


def test_a_pass_of_the_comb_fills_all_but_settle_of_a_dent(SV):
    rr, h, loose = polar(SV)
    prof = np.full((SV.NR, SV.NT), 30.0)
    h[200:220, 100:140] = 20.0                                             # a dent 10 deep
    c = np.full(SV.NR, 100.0)
    SV._sweep(h, loose, c, prof, 150, 151, rr, 0.5)                        # the bar crosses columns 150..0
    assert np.allclose(h[200:220, 100:140], 25.0)                          # half of it is left
    h[300, 50] = 45.0                                                      # a lump is scraped into the pile
    before = c[300]
    SV._sweep(h, loose, c, prof, 150, 151, rr, 0.5)
    assert h[300, 50] == pytest.approx(30.0) and c[300] > before


class Stub:
    """What a scene reads off its Video."""
    def __init__(self, SV, spb=0.49, seconds=15.0):
        self.spb = spb; self.n = int(seconds * SV.FPS)
        self.beat_frames = [i * spb * SV.FPS for i in range(int(seconds / spb))]
        self.kicks = self.beat_frames[::2]; self.light = SV.Light(SV.S)
        self.kick = np.zeros(self.n); self.bass = np.full(self.n, 0.5)


@pytest.mark.parametrize('disturb, pattern, acts', [('scoop', 'rings', 'one'), ('swirl', 'rings', 'one'), ('pour', 'rings', 'one'),
                                                    ('stamp', 'petals', 'two'), ('poke', 'star', 'one'), ('scoop', 'petals', 'two')])
def test_groove_heals_to_its_first_state_by_the_last_frame(SV, monkeypatch, disturb, pattern, acts):
    monkeypatch.setenv('CQ_KNOBS', '{"disturb": "%s", "material": "lava", "bar": "comb", "pattern": "%s", "acts": "%s"}' % (disturb, pattern, acts))
    import knobs; importlib.reload(knobs); SV.K = knobs
    import random
    v = Stub(SV)
    g = SV.Groove(v, random.Random(5))
    turn_frames = g.rev / 2 * SV.FPS
    assert abs(v.n / turn_frames - round(v.n / turn_frames)) < 0.02         # whole (half) turns: the loop closes
    assert 8.0 <= v.n / SV.FPS <= 16.6
    assert (g.act2 is not None) == (acts == 'two') and knobs.CHOSEN['acts'] == acts     # the tool comes back once, and it is recorded as made
    g.step_to(int((g.tb + 0.6) * SV.FPS))
    assert np.abs(g.h - g.prof2).max() > 5                          # something happened
    g.step_to(v.n - 1)
    assert np.abs(g.h - g.prof2).max() < 1.0                        # and the dish is perfect again
    # the tool is entering at both ends at the same place: the end runs into frame 0
    a, _ = g.tool_at(0.0); b, _ = g.tool_at(v.n / SV.FPS)
    assert a is not None and b is not None and math.hypot(a[0] - b[0], a[1] - b[1]) < 1.0


def test_every_material_has_odds_and_a_stamp_reads_as_a_shape(SV):
    assert set(SV.MATERIAL_ODDS) == set(SV.MATERIALS) and SV.MATERIAL_ODDS['black'] == 0
    for name in SV.STAMPS:
        d = SV.stamp_sdf(name); inside = (d < 0).mean()
        assert 0.15 < inside < 0.75 and d[0, 0] > 0 and d[-1, -1] > 0, name      # a shape, clear of its box's corners


def test_sisyphus_lands_a_petal_on_every_beat(SV):
    import random
    v = Stub(SV, spb=0.6)
    s = SV.Sisyphus(v, random.Random(2))
    c = SV.S / 2
    for k in range(s.P + 1):
        x, y = s.ball_at(s.t_start + k * s.D)
        assert math.hypot(x - c, y - c) < 1e-6                              # at the centre on each beat
    assert s.t_start <= 0.05 and s.P >= 8


def test_ferro_is_a_mirror_at_both_ends(SV):
    import random
    v = Stub(SV)
    f = SV.Ferro(v, random.Random(1))
    assert f.gain(0) == 0 and f.gain(v.n - 1) < 0.02
    assert max(f.gain(i) for i in range(v.n)) > 0.5


def test_top_lines_are_neutral_and_short(SV):
    bank = SV.lines_bank()
    for scene in SV.SCENES:
        assert bank.get(scene), scene
    bad = re.compile(r"\?|comment|tag |follow|like if|wait for|watch till|share|save this|link", re.I)
    for lines in bank.values():
        for line in lines:
            assert len(line) <= 60 and not bad.search(line), line


def test_wired_into_nightly_the_opener_and_the_dashboard():
    assert "VISUAL['satisfy'] = 'satisfy_video.py'" in open(os.path.join(REPO, 'studio', 'nightly.py')).read()
    cfg = yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml')))
    mine = [t for t in cfg['targets'] if t.get('style') == 'satisfy']
    assert mine and all(t['campaign'] == 'petri_dish' and t['per_night'] > 0 for t in mine)
    import opener
    assert opener.menu('satisfy')[0] == 'none' and len(opener.menu('satisfy')) >= 3
    src = open(os.path.join(REPO, 'scripts', 'dash_data.py')).read()
    assert "'satisfy':" in src
    for scene in ('groove', 'ferro', 'sisyphus'):
        assert os.path.exists(os.path.join(REPO, 'campaigns', 'petri_dish', 'captions', 'satisfy-%s.txt' % scene))
