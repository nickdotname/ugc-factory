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


@pytest.fixture()
def L(): import lyrics; return lyrics


def test_no_word_is_printed_that_the_band_has_not_confirmed(L, tmp_path):
    f = tmp_path / 'c.json'; d = os.path.join(SONGS, 'wont-be-the-same-again'); f.write_text(json.dumps({'songs': {}}))
    assert L.words(d, 140, 154, path=str(f)) == [] and L.words(d, 140, 154, draft=True, path=str(f))
    f.write_text(json.dumps({'songs': {'wont-be-the-same-again': [{'from': 144.2, 'to': 147.9, 'text': "Yeah, it's a brand new night, there's hearts out for the stealing, let's get leaving"}]}}))
    W = L.words(d, 140, 154, path=str(f)); assert [w[0] for w in W][:4] == ['Yeah,', "it's", 'a', 'brand'] and all(144 < w[1] < 147.9 for w in W)      # the right words, at the sung times, and nothing outside
    assert [w[1] for w in W] == sorted(w[1] for w in W)


def test_a_misheard_or_missing_word_gets_its_place_between_its_neighbours(L):
    H = [['I', 1., True], ['stuck', 1.4, True], ['awake', 2., True]]; e = {'from': .9, 'to': 3.}
    assert [w[1] for w in L.right(dict(e, text='I\'m stuck awake'), H)] == [1., 1.4, 2.]
    t = [w[1] for w in L.right(dict(e, text='I stuck wide awake'), H)]; assert t[:2] == [1., 1.4] and 1.4 < t[2] < t[3] == 2.


def test_handfuls_are_short_and_keep_every_word_in_order(L):
    W = L.words(os.path.join(SONGS, 'wont-be-the-same-again'), 140, 154, draft=True); C = L.cards(W, 154)
    assert [w for c in C for w, _ in c[2]] == [w[0] for w in W] and all(len(c[2]) <= 5 for c in C) and all(a[1] <= b[0] + 1e-6 for a, b in zip(C, C[1:]))


def test_the_film_keeps_the_videos_own_cuts(B, monkeypatch):
    monkeypatch.setitem(B.K.FORCED, 'take', 'film'); monkeypatch.setattr(B.K, 'DICE', {}); clips = {c['id']: c for c in B.P.film()['clips']}
    for seed, t in ((5, 74), (7, 86)):
        v = B.video(os.path.join(SONGS, 'wont-be-the-same-again'), seed, t); assert isinstance(v, B.Film) and v.mats.count('real') == 1 and 11 < v.t1 - v.t0 < 14
        for a, b, c in zip(v.mats, v.mats[1:], v.scene[1:]): assert a != b
        for c in v.scene:
            assert not c['up'] or v.mats[v.scene.index(c)] in (*B.FINE, 'real')
            assert v.mats[v.scene.index(c)] != 'clay' or c['shot']['place'] == 'pla'
            assert c['shot']['id'] not in B.INSTEAD and (c['shot']['place'] != 'bas' or v.mats[v.scene.index(c)] in ('neon', 'real'))
            for d, sh in c['cast']: assert d['id'] in clips and c['a'] + sh >= d['offset'] - .06


def test_a_raised_finger_is_left_out_or_drawn_with_the_whole_hand(B):
    for seed in range(6):
        v = B.Video(os.path.join(SONGS, 'fixation'), seed, 30. * seed)
        for c, sh in v.cast:
            for x, y in B.RAISED.get(c['id'], ()):
                for m, a, b in zip(v.mats, v.bars, v.bars[1:]): assert not (a + sh < y and b + sh > x) or m in (*B.FINE, 'real'), (seed, m)
        for c, sh in v.cast: assert not B.spoiled(c, v.t0 + sh, v.t1 + sh)


def test_every_track_belongs_to_a_clip_and_covers_it():
    idx = {c['id']: c for f in ('lofi/index.json', 'bandworlds/film.json') for c in json.load(open(os.path.join(REPO, 'studio', *f.split('/'))))['clips']}; d = os.path.join(REPO, 'studio', 'bandworlds', 'track')
    for n in os.listdir(d): assert len(np.load(os.path.join(d, n))['pose']) == idx[n[:-4]]['frames'], n


def test_every_confirmed_handful_can_be_read():
    """No handful of confirmed words is on screen for less than a quarter of a second (2026-12-23: lines with unproven word times gave none)."""
    import json, os, sys
    st = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio'); sys.path.insert(0, st)
    import lyrics as L
    songs = json.load(open(L.FILE, encoding='utf-8'))['songs']; assert songs
    for slug, entries in songs.items():
        for e in entries:
            cards = L.cards(L.words(os.path.join(st, 'songs', slug), e['from'], e['to'] + .3), e['to'])
            assert cards and all(b - a > .2 for a, b, _ in cards), (slug, [c for c in cards if c[1] - c[0] <= .2])


def test_a_handful_never_runs_over_a_phrase_or_a_line(L):
    """Dylan, 2026-12-23: "France, | I'm stuck": a new line starts a new handful, and place names are not torn apart."""
    d = os.path.join(SONGS, 'wont-be-the-same-again'); C = [' '.join(w for w, _ in c[2]) for a, b in ((73.73, 85.73), (85.73, 99.45)) for c in L.cards(L.words(d, a, b), b)]
    assert 'Tour de France,' in C and 'Close Quarters' in C and any(c.startswith("I'm stuck") for c in C) and "it's just" in C
    assert not any(w[-1] in ',.?!' for c in C for w in c.split()[:-1])


def test_a_word_said_twice_is_printed_twice_and_none_is_lost(L):
    for slug, es in json.load(open(L.FILE, encoding='utf-8'))['songs'].items():
        for e in es: assert [w[0] for w in L.right(e, L.heard(os.path.join(SONGS, slug)))] == e['text'].split()
