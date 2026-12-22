"""studio/sandart_video.py and studio/soapfilm_video.py (digital.petri.dish experiments, 2026-12-16): coloured sand
(rake, pendulum, chladni) and a soap film. The physics holds, the scenes keep their plans, and the wiring keeps them
paused trial experiments with neutral words."""
import importlib, math, os, random, re, sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("numba")
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))
BAD = re.compile(r"\?|comment|tag |follow|like if|wait for|watch till|share|save this|link in bio|part 2", re.I)


@pytest.fixture()
def SA(monkeypatch):
    monkeypatch.setenv('CQ_KNOBS', '')
    import knobs
    importlib.reload(knobs)
    import sandart_video
    return importlib.reload(sandart_video)


class Stub:
    """What a scene reads off its Video."""
    def __init__(self, SA, spb=0.49, seconds=17.0, seed=3):
        self.spb = spb; self.n = int(seconds * SA.FPS); self.seed = seed
        self.beat_frames = [i * spb * SA.FPS for i in range(int(seconds / spb) + 1)]
        self.kicks = self.beat_frames[::2]; self.light = SA.Light(SA.S)
        self.kick = np.zeros(self.n + 900); self.bass = np.full(self.n, 0.5)
        self.palette = 'pastel'; self.slug = 'talk'; self.t0 = 23.0


def test_rake_moves_only_what_the_comb_has_passed(SA):
    v = Stub(SA)
    rk = SA.Rake(v, random.Random(4))
    assert rk.strokes[0][0] < 0 < rk.strokes[0][1]                         # frame 0 is mid-stroke: the comb is in the tray
    assert 8.0 <= v.n / SA.FPS <= 16.6
    srcy, rel, dd, passed = rk.stroke_maps(0, 0.0, 0.0)                     # front at the centre, stroke going down (+y)
    ahead = ~passed
    assert np.allclose(srcy[ahead], rk.Y[ahead])                            # ahead of the comb nothing has moved
    on_tine = passed & (dd < 0.5)
    assert np.allclose(rk.Y[on_tine] - srcy[on_tine], rk.z, rtol=0.05)      # on a tine the sand came from z behind
    far = passed & (dd > rk.pitch * 0.45)
    assert (rk.Y[far] - srcy[far]).max() < rk.z * 0.35                      # between tines it hardly moves
    assert rel[on_tine].mean() < -3                                         # the tines leave grooves


def test_rake_ends_after_four_strokes_and_a_quarter_turn(SA):
    v = Stub(SA)
    rk = SA.Rake(v, random.Random(4))
    assert len(rk.strokes) == 4 and [s[2] for s in rk.strokes] == [1, -1, 1, -1]   # back and forth
    assert rk.turn[0] == pytest.approx(rk.strokes[1][1]) and rk.turn[1] == pytest.approx(rk.strokes[2][0])
    rk.state(v.n / SA.FPS)
    assert rk.k_done == 3 and rk._turned
    assert rk.comb(v.n / SA.FPS, None) is None                              # lifted away at the end


def test_the_pendulum_lays_sand_and_keeps_it(SA):
    h = np.zeros((120, 120)); cr = np.zeros_like(h); cg = np.zeros_like(h); cb = np.zeros_like(h)
    for k in range(40):
        SA._deposit(h, cr, cg, cb, 30.0 + k, 60.0, 2.4, 10.0, 0.9, 0.2, 0.3)
    assert h.sum() == pytest.approx(400.0, rel=1e-6)
    assert cr[60, 50] > 0.85 and cg[60, 50] < 0.25                          # the line is the sand's colour


def test_the_pendulum_stays_inside_and_dies_down(SA):
    for fig in ('rosette', 'lissajous', 'star'):
        import knobs; knobs.FORCED['figure'] = fig
        v = Stub(SA)
        p = SA.Pendulum(v, random.Random(2))
        c = SA.S / 2
        rs = [math.hypot(*(np.array(p.pos(t)) - c)) for t in np.arange(-p.pre, p.T_draw, 0.01)]
        assert max(rs) < SA.RM - 15, fig
        assert max(rs[-200:]) < 0.25 * max(rs), fig
        knobs.FORCED.pop('figure')


def test_chladni_modes_are_square_symmetric_with_still_lines(SA):
    for n, m, s in SA.MODES:
        u = SA.mode_field(n, m, s, 120)
        assert np.allclose(u, u.T, atol=1e-5) or np.allclose(u, -u.T, atol=1e-5)
        assert np.allclose(u, u[::-1, :], atol=1e-5)                        # left-right and up-down symmetric
        assert (np.abs(u) < 0.03).mean() > 0.01                              # there are nodal lines to settle on
    assert len(set(SA.MODES)) == len(SA.MODES)


def test_chladni_sand_gathers_on_the_still_lines(SA, monkeypatch):
    monkeypatch.setenv('CQ_CHLADNI_NOTES', '0')
    v = Stub(SA)
    c = SA.Chladni(v, random.Random(1))
    au, _, _ = c.field(c.modes[0])
    ix = np.clip((c.p[:, 0] * c.N).astype(int), 0, c.N - 1); iy = np.clip((c.p[:, 1] * c.N).astype(int), 0, c.N - 1)
    assert np.median(au[iy, ix]) < 0.12 < np.median(au)                     # settled grains sit where the plate is still
    mods = [m[0] ** 2 + m[1] ** 2 for m in c.modes]
    assert mods[-1] == max(mods)                                            # the last figure is the most complex
    assert len(c.modes) == len(c.bars) + 1 and len(c.notes) == len(c.modes)


def test_soap_film_colours_are_the_physics():
    import soapfilm_video as SF
    lut = SF.film_lut()
    lum = lut.mean(1)
    assert lum[:15].max() < 0.01                                             # black film: thinner than ~15 nm reflects nothing
    assert lum[100] > 5 * lum[10]                                            # silver-white by ~100 nm
    # first-order colours: ~300 nm is a vivid hue, not grey
    c = lut[300]; assert c.max() > 2 * c.min() + 1e-6
    # at a few micrometres the orders wash out towards white (the spread of the channels shrinks)
    spread = lambda a: (a.max(1) - a.min(1)) / (a.mean(1) + 1e-9)
    assert spread(lut[1400:1600]).mean() < spread(lut[200:500]).mean()


def test_lines_and_captions_are_neutral():
    import satisfy_video
    bank = satisfy_video.lines_bank()
    for scene in ('rake', 'pendulum', 'chladni', 'film'):
        assert bank.get(scene), scene
        for line in bank[scene]: assert len(line) <= 60 and not BAD.search(line), line
    cap = os.path.join(REPO, 'campaigns', 'petri_dish', 'captions')
    for name in ('sandart-rake', 'sandart-pendulum', 'sandart-chladni', 'soapfilm'):
        txt = open(os.path.join(cap, name + '.txt'), encoding='utf-8').read()
        blocks = [b.strip() for b in txt.split('---') if b.strip()]
        assert len(blocks) >= 4, name
        for b in blocks:
            first, footer = b.split('\n')[0], b.split('\n')[-1]
            assert not BAD.search(first), first
            assert footer.startswith('🎧 {name} – @close__quarters #'), footer
    kw = yaml.safe_load(open(os.path.join(REPO, 'campaigns', 'petri_dish', 'keywords.yaml')))
    for k in ('sandart-rake', 'sandart-pendulum', 'sandart-chladni', 'soapfilm'):
        assert kw.get(k), k


def test_wired_as_live_experiments():
    src = open(os.path.join(REPO, 'studio', 'nightly.py')).read()
    assert "VISUAL['sandart'] = 'sandart_video.py'" in src and "VISUAL['soapfilm'] = 'soapfilm_video.py'" in src
    cfg = yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml')))
    for style in ('sandart', 'soapfilm'):
        mine = [t for t in cfg['targets'] if t.get('style') == style]
        assert len(mine) == 1, style
        t = mine[0]
        assert t['campaign'] == 'petri_dish' and not t.get('paused') and t['trial'] is True and t['experiment'] is True      # live 2026-12-16 (Dylan saw the samples)
    # 2026-12-22 Muse builder: soapfilm off (294 median, n=3), its slot to sandart (2,251)
    per = {t['style']: t['per_night'] for t in cfg['targets'] if t.get('style') in ('sandart', 'soapfilm')}
    assert per == {'sandart': 2, 'soapfilm': 0}
    sand = next(t for t in cfg['targets'] if t.get('style') == 'sandart')
    assert set(sand['retire']['scene']) == {'pendulum', 'chladni'}                     # rake only until the other two read on a phone
    q = yaml.safe_load(open(os.path.join(REPO, 'campaigns', 'petri_dish', 'config.yaml')))['selection']['style_quota']
    assert q['sandart'] == 2 and 'soapfilm' not in q   # a 0 in style_quota would end the quota loop (cli._quota_picks breaks)
    import opener
    for style in ('sandart', 'soapfilm'):
        assert opener.menu(style)[0] == 'none' and len(opener.menu(style)) >= 3
    dash = open(os.path.join(REPO, 'scripts', 'dash_data.py')).read()
    assert "'sandart':" in dash and "'soapfilm':" in dash


@pytest.mark.parametrize('scene', ['rake', 'pendulum'])
def test_a_frame_renders(monkeypatch, tmp_path, scene):
    monkeypatch.setenv('CQ_KNOBS', '{"scene": "%s"}' % scene)
    import knobs; importlib.reload(knobs)
    import sandart_video; importlib.reload(sandart_video)
    v = sandart_video.Video(os.path.join(REPO, 'studio', 'songs', 'talk'), 5, 23.0, 40.0)
    f = v.frame(0)
    assert f.shape == (1920, 1080, 3)
    dish = f[400:1400, 60:1020].astype(float)
    assert dish.std() > 12                                                   # something to see on frame 0
