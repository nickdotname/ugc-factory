"""retro.vibes.arcade `arcade3d`: every world is there and complete, the beat plan holds on every stretch of every song, and nothing goes live by itself."""
import glob, json, os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import arcade3d_video as A, sfx
W = os.path.join(REPO, 'studio', 'animkit', 'skills', 'worlds')
SONGS = sorted(glob.glob(os.path.join(REPO, 'studio', 'songs', '*', 'song.json')))


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f: return f.read()


@pytest.mark.parametrize('path', SONGS, ids=lambda p: p.split(os.sep)[-2])
def test_plan_holds_everywhere(path):
    song = json.loads(read(path))
    for t0 in range(0, 300, 9):
        a, b = A.plan(song, t0)
        assert a >= 0 and b[0] == 0 and len(b) == A.BEATS + 4 and all(y > x for x, y in zip(b, b[1:])) and 11 < b[A.BEATS] < 23, (t0, b[A.BEATS])


def test_every_world_has_its_page_its_own_machine_and_sounds():
    assert len(A.WORLDS) >= 5 and set(A.WORLDS) == {os.path.basename(f)[:-3] for f in glob.glob(W + '/*.js')} - {'kit'}
    eras = []
    for n, w in A.WORLDS.items():
        page = read(W, n + '.js'); eras.append(re.search(r'Object\.assign\(ERA, \{([^}]*)\}', page).group(1))
        assert '\nrun((t, q)' in page and 'S.say.hook' in page and 'S.title' in page and len(w['hooks']) == 3 and len(w['looks']) == 2
        assert all(f[0] in sfx.NAMES and 0 <= f[1] < A.BEATS for f in w['fx'])
        assert not re.search(r'Math\.random|Date\.now|performance\.now', page + read(W, 'kit.js'))        # a frame depends on its time only
    assert len(set(eras)) == len(eras)


def test_words_are_clean():
    words = ' '.join(h for w in A.WORLDS.values() for h in w['hooks']) + read(REPO, 'campaigns', 'retro_arcade', 'captions', 'arcade3d.txt')
    assert not re.search(r'comment|tag a|like if|follow|nintendo|playstation|sega|xbox', words.lower())


def test_paused_and_no_old_scene_is_booked():
    yaml = pytest.importorskip('yaml')
    t = [x for x in yaml.safe_load(read(REPO, 'studio', 'nightly.yaml'))['targets'] if x['style'] == 'arcade3d']
    assert len(t) == 1 and t[0]['paused'] is True and t[0]['require'] == ['world'] and 'audio' not in t[0]
