"""The 2026-12-21 formats for the winning pages: cane (digital.petri.dish), hollow and spinodd (rotation.illusions)."""
import os, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
HOME = {'cane': 'petri_dish', 'hollow': 'illusions', 'spinodd': 'illusions'}


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


@pytest.mark.parametrize('style', sorted(HOME))
def test_wired_and_captioned(style):
    assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in _rd('studio', 'nightly.py')
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == style]
    assert len(mine) == 1 and mine[0]['campaign'] == HOME[style] and mine[0]['trial'] is True
    blocks = _rd('campaigns', HOME[style], 'captions', style + '.txt').strip().split('\n---\n')
    assert len(blocks) >= 5
    for b in blocks:
        hook, credit = b.strip().split('\n')
        assert '?' not in hook and 'comment' not in hook and credit.startswith('🎧 {name} – @close__quarters #')
    assert yaml.safe_load(_rd('campaigns', HOME[style], 'keywords.yaml'))[style]


def test_the_cane_plays_one_film_and_ends_where_it_began():
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('numba'); pytest.importorskip('librosa')
    import cane_video as C
    for roll in C.ROLLS:
        a, b, c = (C.picture(roll, C.CLAYS['candy'], u).astype(float) for u in (0.0, 0.3, 0.9999))
        assert np.abs(a - b).mean() > 3 and np.abs(a - c).mean() < 1.5, roll


def test_one_animal_turns_the_wrong_way_and_the_loop_closes():
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('librosa')
    import spinodd_video as S
    v = S.Video.__new__(S.Video); v.size = 8; v.way = 1; v.odd = (3, 4); v.rev = 2.0; v.ph = np.random.default_rng(1).random((8, 8))
    step = lambda c, r: (v.angle(c, r, 1) - v.angle(c, r, 0) + 60) % 120 - 60
    back = [(c, r) for c in range(8) for r in range(8) if step(c, r) < 0]
    assert back == [(3, 4)]
    assert all(abs((v.angle(c, r, 60) - v.angle(c, r, 0) + 60) % 120 - 60) < 1e-6 for c in range(8) for r in range(8))
    src = _rd('studio', 'spinodd_video.py')
    assert src.count("answer=") == 1                      # kept for us in the recipe, never drawn


def test_end_card_leaves_short_loops_and_these_pages_alone():
    src = _rd('studio', 'nightly.py'); own = src[src.index('OWN_CREDIT = {'):].split('}')[0]
    for style in ('illusion', 'measure', 'satisfy', 'cane', 'hollow', 'spinodd'): assert "'%s'" % style in own
    assert 'd >= END_CARD_MIN' in src
