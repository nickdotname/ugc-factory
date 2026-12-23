"""psychedelic.station's cut-paper gags (studio/paper_video.py): the parts that need no Blender."""
import importlib.util, os, re, sys
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, 'studio'))
SONGS = os.path.join(ROOT, 'studio', 'paper', 'songs')
SCRIPTS = [f for f in os.listdir(SONGS) if f.endswith('.py') and f != '__init__.py']


class Mod:                                                  # the script's own constants, without its import of bpy
    def __init__(s, f):
        src = open(os.path.join(SONGS, f), encoding='utf-8').read(); s.T0, s.DUR = map(float, re.search(r'^T0, DUR = ([\d.]+), ([\d.]+)', src, re.M).groups())
        s.WORDS = re.search(r"^WORDS = '([^']+)'", src, re.M)[1].split(); s.SPAN = tuple(map(float, re.search(r'^SPAN = \(([\d.]+), ([\d.]+)\)', src, re.M).groups()))


@pytest.mark.parametrize('f', SCRIPTS)
def test_the_script_matches_the_songs_words(f):
    import paper_video as P
    m = Mod(f); t = P.times_of(os.path.join(ROOT, 'studio', 'songs', f[:-3].replace('_', '-')), m)
    assert len(t) == len(m.WORDS) and t == sorted(t) and 0 <= t[0] and t[-1] < m.DUR and 13 <= m.DUR <= 18


def test_a_song_without_a_script_is_not_offered():
    import paper_video as P
    a, b = P.gag_stretch('wont-be-the-same-again'); assert 13 < b - a < 18 and P.gag_stretch('talk') is None
    src = open(os.path.join(ROOT, 'studio', 'nightly.py'), encoding='utf-8').read()          # a script, not a module: read it
    assert "VISUAL['paper'] = 'paper_video.py'" in src and all(re.search(r'^%s = \{[^}]*\'paper\'' % k, src, re.M) for k in ('WHOLE', 'OWN_CREDIT', 'SUBJECT'))


def test_the_target_waits_for_dylan():
    yaml = pytest.importorskip('yaml'); t = [x for x in yaml.safe_load(open(os.path.join(ROOT, 'studio', 'nightly.yaml')))['targets'] if x['style'] == 'paper']
    assert len(t) == 1 and t[0]['campaign'] == 'psy_station' and t[0]['paused']
    assert len(open(os.path.join(ROOT, 'campaigns', 'psy_station', 'captions', 'paper.txt'), encoding='utf-8').read().split('---')) >= 4
