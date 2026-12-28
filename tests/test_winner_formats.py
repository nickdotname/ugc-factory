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


def test_one_toy_turns_the_wrong_way_and_the_loop_closes():
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('numba'); pytest.importorskip('librosa')
    import spinodd_video as S
    for seed in range(6):
        v = S.Video.__new__(S.Video); v.seed = seed; v.field = S.FIELDS[seed % 3]; v.rev = 2.0; v.place(); n = len(v.at)
        assert 90 <= n <= 140
        step = [(v.angle(j, 1) - v.angle(j, 0) + 60) % 120 - 60 for j in range(n)]
        assert [j for j in range(n) if step[j] * v.way < 0] == [v.odd]
        assert all(abs((v.angle(j, 60) - v.angle(j, 0) + 60) % 120 - 60) < 1e-6 for j in range(n))
        x, y = v.at[v.odd]; assert 190 < x < 890 and S.SAFE[0] < y < S.SAFE[1]                  # clear of the words and of Instagram's bars
    assert _rd('studio', 'spinodd_video.py').count('answer=') == 1                               # kept for us in the recipe, never drawn


def test_the_wide_layout_is_the_only_one_and_the_new_programs_run():
    t = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'tinycode'][0]
    assert t['retire']['layout'] == ['editor']       # 2026-12-27 Dylan: full width from now on
    t = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'illusion' and t['campaign'] == 'illusions'][0]
    assert t['retire']['stage'] == ['lit']
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('PIL'); pytest.importorskip('librosa')
    import tinycode_video as T
    for name in ('city', 'sunrise', 'eye', 'cat'):
        code = T.PROGRAMS[name]; assert len(code.split('\n')) <= 10 and max(map(len, code.split('\n'))) <= 36, name
        for t_, k in ((0.0, 0.0), (1.5, 1.0), (6.0, 0.3)):
            ns = dict(T.NS, t=t_, k=k, b=0.0, N=60000); exec(code, ns); assert np.isfinite(np.asarray(ns['F'], float)).all(), name


def test_end_card_leaves_short_loops_and_these_pages_alone():
    src = _rd('studio', 'nightly.py'); own = src[src.index('OWN_CREDIT = {'):].split('}')[0]
    for style in ('illusion', 'measure', 'satisfy', 'cane', 'hollow', 'spinodd'): assert "'%s'" % style in own
    assert 'd >= END_CARD_MIN' in src


def test_a_target_can_lean_one_style_to_its_songs_and_the_answers_stay_uncovered():
    import re
    ts = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t.get('songs')]
    assert {t['style'] for t in ts} >= {'stare', 'hue'}
    for t in ts:
        have = {c['name'] for c in yaml.safe_load(_rd('campaigns', t['campaign'], 'config.yaml'))['creatives']}
        assert set(t['songs']) <= have and all(float(w) > 0 for w in t['songs'].values())
    src = _rd('studio', 'nightly.py'); assert "(t.get('songs') or {})" in src
    more = re.search(r'OWN_CREDIT \|= \{([^}]*)\}', src).group(1)
    for style in ('stopit', 'fluid', 'sandart', 'tinycode', 'physics'): assert "'%s'" % style in more
