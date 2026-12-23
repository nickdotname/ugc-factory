"""studio/bandworlds_video.py (close__quarters, 2026-12-23): one take, a new material a bar, the footage itself on the drop."""
import json, os, sys

import pytest
np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('numba'); pytest.importorskip('soundfile')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio')); SONGS = os.path.join(REPO, 'studio', 'songs')


@pytest.fixture(scope='module')
def B():
    import bandworlds_video; return bandworlds_video


def test_only_songs_they_filmed_themselves_dancing_to(B):
    assert B.usable(os.path.join(SONGS, 'fixation')) and B.usable(os.path.join(SONGS, 'wont-be-the-same-again')) and not B.usable(os.path.join(SONGS, 'talk'))


@pytest.mark.parametrize('slug', ['fixation', 'wont-be-the-same-again', 'full-ride'])
def test_a_plan_is_one_unbroken_take_with_one_real_bar_and_no_material_twice_running(B, slug):
    clips = {c['id']: c for c in B.LIB.index()['clips']}
    for seed in range(4):
        v = B.Video(os.path.join(SONGS, slug), seed, 40. * seed)
        assert 10 < v.t1 - v.t0 < 18 and v.n % 2 == 0 and len(v.mats) == v.n
        assert v.mats.count('real') == 1 and 0 < v.mats.index('real') < v.n - 1
        assert all(a != b for a, b in zip(v.mats, v.mats[1:] + v.mats[:1]))
        for c, sh in v.cast:                                       # inside what was filmed, from the first bar to the last
            assert clips[c['id']]['offset'] <= v.t0 + sh and v.t1 + sh <= clips[c['id']]['offset'] + clips[c['id']]['frames'] / clips[c['id']]['fps']
        assert v.cast[0][1] == 0 and all(abs(sh / v.bar - round(sh / v.bar)) < .03 for _c, sh in v.cast)   # one in time with his words, the other on the beat
        assert len({c['who'] for c, _ in v.cast}) == len(v.cast)
        a, b = v.cam(0.), v.cam(v.N / B.FPS); assert np.allclose(a, b, atol=6.0)      # the camera ends where it began


def test_it_is_a_paused_trial_on_the_band_page_only():
    yaml = pytest.importorskip('yaml'); t = [x for x in yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml')))['targets'] if x['style'] == 'bandworlds']
    assert t and all(x['campaign'] == 'cq_band' and x.get('trial') for x in t)


def test_every_track_belongs_to_a_clip_and_covers_it():
    idx = {c['id']: c for c in json.load(open(os.path.join(REPO, 'studio', 'lofi', 'index.json')))['clips']}; d = os.path.join(REPO, 'studio', 'bandworlds', 'track')
    for n in os.listdir(d): assert len(np.load(os.path.join(d, n))['pose']) == idx[n[:-4]]['frames'], n
