"""clones and rhymes (close__quarters, 2026-12-22): what they show and say has to be true of the song."""
import os, sys

import pytest
np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('librosa')

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
SONGS = os.path.join(REPO, 'studio', 'songs')


@pytest.fixture()
def R(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['x']); import rhymes_video; return rhymes_video


@pytest.fixture()
def C(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['x']); import clones_video; return clones_video


def test_every_marked_verse_is_the_songs_own_words_in_sync(R):
    for name in R.VERSES: assert R.ready(name), name


def test_a_sound_is_marked_at_least_twice_and_the_marks_change_no_word(R):
    for name, (_slug, _t, text) in R.VERSES.items():
        words = R.parse(text); by = {}
        for w, ps in words:
            assert ''.join(p for p, _s in ps) == w and '{' not in w and '}' not in w
            for _p, s in ps:
                if s: by[s] = by.get(s, 0) + 1
        assert by and min(by.values()) >= 2 and max(by) <= 4, (name, by)


def test_a_verse_fits_the_page_and_ends_with_all_of_it_counted(R):
    for name in R.VERSES:
        slug = R.VERSES[name][0]; R.K.FORCED['verse'] = name
        try: v = R.Video(os.path.join(SONGS, slug), 3, 0, 20)
        finally: R.K.FORCED.pop('verse', None)
        assert v.name == name and 8 < v.n / R.FPS < 26
        assert all(p['x'] >= R.X0 - 1 and p['x'] + p['w'] <= R.X1 + 12 and R.Y0 <= p['cy'] <= R.Y1 for p in v.pieces)
        assert all(0 <= m['f'] < v.land for m in v.rh)


def test_the_clones_play_only_where_footage_and_parts_are(C):
    assert not C.usable(os.path.join(SONGS, 'talk'))                          # no footage of it
    d = os.path.join(SONGS, 'full-ride'); assert C.usable(d)
    song = C.json.load(open(os.path.join(d, 'song.json')))
    who, k, parts, secs, bt = C.find('full-ride', song, C.B.levels(d), 20.0, C.ORDERS['bass'])
    nb = 4 * sum(n for _h, n in secs)
    assert any(w == who and a <= bt[k] and bt[k + nb] <= b for w, a, b in C.spans('full-ride'))
    assert secs[0][0] is C.B.T.ALL and secs[-1][0] is C.B.T.ALL and [len(h) for h, _n in secs[1:-1]] == list(range(1, len(parts) + 1))
    assert parts[0] == 'Drums'


def test_they_are_on_the_band_pages_only_and_paused():
    yaml = pytest.importorskip('yaml')
    t = [x for x in yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml')))['targets'] if x['style'] in ('clones', 'rhymes')]
    assert t and {x['campaign'] for x in t} <= {'cq_band', 'cq_producer'}
