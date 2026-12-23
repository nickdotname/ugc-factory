"""sonic.dancer (campaign vintage_archive, 2026-12-18): `feel` and `bassspot` show true numbers."""
import sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[1]
for p in ('studio', 'studio/mathviz', 'studio/csviz'): sys.path.insert(0, str(REPO / p))


def test_the_page_posts_the_theory_styles_and_the_crowd():
    import yaml
    cfg = yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text())
    live = {t['style']: t['per_night'] for t in cfg['targets'] if t['campaign'] == 'vintage_archive' and t.get('per_night') and not t.get('paused')}
    assert live == {'feel': 1, 'bassspot': 1, 'spots': 1, 'crowd': 1, 'surround': 1}
    conf = yaml.safe_load((REPO / 'campaigns' / 'vintage_archive' / 'config.yaml').read_text())
    assert conf['selection']['style_quota'] == {'crowd': 1, 'spots': 1, 'surround': 1, 'feel': 1, 'bassspot': 1} and conf['posting']['posts_per_day'] == 3


def test_the_bass_field_beam_runs_down_the_middle():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('scipy')
    import bassspot_video as B
    F = B.field(55.0, 8.0, 8.0, 0.45)
    assert F.shape == (B.GRID, B.GRID)
    assert np.allclose(F, F[:, ::-1], atol=1e-6)                 # two speakers placed symmetrically: a symmetric field
    mid = F[int(B.GRID * 0.5), B.GRID // 2]; assert mid > np.median(F)   # equal distance from both: they add up


def test_bass_note_finds_a_sine():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('scipy')
    import bassspot_video as B
    sr = 22050; t = np.arange(sr * 4) / sr
    y = (0.5 * np.sin(2 * np.pi * 61.7 * t) + 0.1 * np.sin(2 * np.pi * 900 * t)).astype(np.float32)
    assert abs(B.bass_note(y[:, None], sr) - 61.7) < 1.0
    assert B.note_of(55.0) == 'A1'


def test_feel_pairs_are_real_tempos():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi')
    import feel_video as F
    p = F.fk(F.MOVES['shuffle'][0], 1.0)
    lens = np.hypot(*(p['le'] - p['ls'])); assert abs(lens - F.L['ua']) < 1e-6     # limbs keep their length in every pose
    src = (REPO / 'studio' / 'feel_video.py').read_text()
    assert "tempo < 115" in src and "tempo * 2, tempo, 'EVERY 8TH NOTE'" in src and "tempo, tempo / 2, 'EVERY BEAT', 'EVERY OTHER BEAT'" in src


def test_the_two_tempos_are_a_double_and_named_notes_are_right():
    pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('scipy'); pytest.importorskip('soundfile')
    import feel_video as F, bassspot_video as B
    assert F.bpm_pair(221.08) == ('221', '110.5') and F.bpm_pair(122.0) == ('122', '61')      # it said 221 against 111
    assert B.pitch(61.2) == '61 Hz (B1)' and B.pitch(37.9) == '38 Hz'                         # between two notes: no name


def test_frame_zero_is_the_whole_page():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('scipy'); pytest.importorskip('librosa')
    import feel_video as F, bassspot_video as B
    song = str(REPO / 'studio' / 'songs' / 'wont-be-the-same-again')
    for R in (F.Run, B.Run):
        run = R(song, 5, 40.0); a, b, z = (run.picture(i) for i in (0, 40, run.n - 1))
        assert (a > 200).mean() > 0.8 * (b > 200).mean() > 0 and (z > 200).mean() > 0.7 * (b > 200).mean()   # it opened and closed on black


def test_the_two_dancers_take_turns():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('librosa')
    import feel_video as F
    run = F.Run(str(REPO / 'studio' / 'songs' / 'talk'), 5, 40.0)
    at = lambda share: run.picture(int(np.searchsorted(run.bpos, run.nb * share)))[700:1200].astype(int).max(2)
    left = lambda p: (p[:, 90:520] > 150).sum(); right = lambda p: (p[:, 650:990] > 150).sum()
    first, second, both, a, b = at(2 / run.nb), at(7 / run.nb), at(.40), at(.58), at(.70)                # a bar of A from frame 0, a bar of B, then both
    for x, y in ((first, second), (a, b)): assert left(x) > 5 * right(x) and right(y) > 5 * left(y)
    assert min(left(both), right(both)) > 200


def test_the_bass_is_there_at_once_and_then_gone():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('scipy'); pytest.importorskip('librosa')
    import bassspot_video as B
    run = B.Run(str(REPO / 'studio' / 'songs' / 'talk'), 5, 40.0); at = lambda b: run.value(run.pos(b)[0])
    assert at(0) > .9 and at(7) < .3 and at(run.nb - 1) > .9


def test_places_drew_the_filters_it_plays():
    np = pytest.importorskip('numpy'); pytest.importorskip('cairocffi'); pytest.importorskip('scipy'); pytest.importorskip('soundfile')
    import places_video as P
    y = np.random.default_rng(1).normal(0, .16, (P.SR * 2, 2)); at = lambda db, hz: float(np.interp(hz, P.F, db))
    db = {k: P.heard(y, k, np.random.default_rng(2))[1] for k in P.P}
    assert at(db['phone'], 60) < -40 < at(db['phone'], 3000) and at(db['car'], 6000) < -35 < at(db['car'], 100) and not db['studio'].any()
    for k in P.P: assert db[k][(P.F > 250) & (P.F < 9000)].max() > -3                # something a phone can play, everywhere
    assert all(set(o) == set(P.P) and o[-1] == 'studio' for o in P.ORDERS.values())
