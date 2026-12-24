"""ascii.cinema.tty's `stunt`: old enough, sourced, landing on bar lines, and never the plain film."""
import json, os, re, sys

import pytest
np = pytest.importorskip("numpy"); cv2 = pytest.importorskip("cv2"); pytest.importorskip("librosa")
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', 'studio/mathviz', 'studio/spheres', 'studio/coverviz'): sys.path.insert(0, os.path.join(REPO, p))
with open(os.path.join(REPO, 'studio', 'stunts', 'stunts.json')) as fh: S = json.load(fh)


def make(monkeypatch, key, song='fixation', w=(27, 58)):
    monkeypatch.setenv('CQ_KNOBS', json.dumps({'stunt': key}))
    import importlib, knobs, onewait, drop, stunt_video
    for m in (knobs, onewait, drop, stunt_video): importlib.reload(m)
    return stunt_video.Video(os.path.join(REPO, 'studio', 'songs', song), 1, *w)


def test_every_stunt_is_old_enough_and_sourced():
    doc = open(os.path.join(REPO, 'docs', 'brain', 'styles.md'), encoding='utf-8').read()
    for k, s in S.items():
        assert s['year'] <= 1930 and int(s['published'][:4]) <= 1930, k
        assert '`%s`' % s['ident'] in doc and re.search(r'^\| %s \|.*https?://|^\| %s \|.*above' % (k, k), doc, re.M), k
        assert max(map(len, s['line'].split('\n'))) <= 24 and s['fact'].count('\n') <= 1, k


def test_the_cuts_hold_every_frame_they_say():
    for k, s in S.items():
        c = cv2.VideoCapture(os.path.join(REPO, 'studio', 'stunts', k + '.mp4'))
        assert (int(c.get(3)), int(c.get(4))) == (640, 1440), k
        assert abs(int(c.get(7)) - (s['cut'][1] - s['cut'][0])) <= 1 and s['cut'][0] < s['hit'] < s['cut'][1], k


@pytest.mark.parametrize('key', sorted(S))
def test_it_lands_on_bar_lines(monkeypatch, key):
    v = make(monkeypatch, key)
    assert v.land in v.bars and v.again in v.bars and 3 * 30 <= v.land <= 6.2 * 30
    assert abs(v.when(v.land)[0] - S[key]['hit']) < .01 and abs(v.when(v.again)[0] - S[key]['hit']) < .01
    assert v.v1 < v.v0 + .02 and 10 <= v.n / 30 <= 18
    assert v.when(0)[0] >= S[key]['cut'][0]


def test_it_is_letters_not_film(monkeypatch):
    """The same frame, the letters' own ink taken out, has the film's shapes but not its pixels: fine detail is glyphs."""
    v = make(monkeypatch, 'wall'); o = v.frame(0)
    assert o.shape == (1920, 1080, 3) and o.dtype == np.uint8
    g = o[700:1300, 100:980].astype(np.float32).mean(-1); fine = g - cv2.GaussianBlur(g, (0, 0), 6)
    assert fine.std() > .25 * g.std()


def test_paused_with_captions():
    with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: T = [t for t in yaml.safe_load(fh)['targets'] if t['style'] == 'stunt']
    assert [t['campaign'] for t in T] == ['ascii_cinema']
    for k in S:
        t = open(os.path.join(REPO, 'campaigns', 'ascii_cinema', 'captions', 'stunt-%s.txt' % k), encoding='utf-8').read().split('\n---\n')
        assert len(t) >= 4 and all('{name}' in b and '@close__quarters' in b for b in t), k
    sys.path.insert(0, REPO); from src.cli import BANK_KNOBS
    assert 'stunt' in BANK_KNOBS                       # else every one gets the general lines
