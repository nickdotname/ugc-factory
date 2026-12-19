"""low.end.logic (campaign vintage_archive, 2026-12-18): `feel` and `bassspot` show true numbers."""
import sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[1]
for p in ('studio', 'studio/mathviz', 'studio/csviz'): sys.path.insert(0, str(REPO / p))


def test_the_page_posts_the_two_theory_styles_only():
    import yaml
    cfg = yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text())
    live = {t['style']: t['per_night'] for t in cfg['targets'] if t['campaign'] == 'vintage_archive' and t.get('per_night') and not t.get('paused')}
    assert live == {'feel': 2, 'bassspot': 1}
    conf = yaml.safe_load((REPO / 'campaigns' / 'vintage_archive' / 'config.yaml').read_text())
    assert conf['selection']['style_quota'] == {'feel': 2, 'bassspot': 1} and conf['posting']['posts_per_day'] == 3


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
