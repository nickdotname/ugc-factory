"""The `medium` style (studio/medium_video.py): wired and paused, every world captioned, the dive through the fruit joins up, the sleeper rests on the ground."""
import os, random, sys, types

import pytest
np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('moderngl'); yaml = pytest.importorskip('yaml')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
WORLDS = ('oil', 'fruit', 'ink', 'kitchen', 'dunes', 'walk')


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def video(n=400, land=236):
    v = types.SimpleNamespace(seed=6, n=n, land=land, B=[round(k * 14.75) for k in range(28)], kick=np.zeros(n), rng=random.Random(6)); v.knob = lambda name, o, w=None: o[0]; return v


def test_wired_paused_and_captioned():
    t = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'medium']; assert len(t) == 1 and t[0]['campaign'] == 'psy_station' and t[0]['paused'] is True
    n = _rd('studio', 'nightly.py'); assert "VISUAL['medium']" in n and "medium='scene'" in n; keys = yaml.safe_load(_rd('campaigns', 'psy_station', 'keywords.yaml'))
    for w in ('',) + tuple('-' + w for w in WORLDS):
        blocks = _rd('campaigns', 'psy_station', 'captions', 'medium%s.txt' % w).strip().split('\n---\n'); assert len(blocks) >= 4 and keys['medium' + w]
        for b in blocks: hook, credit = b.strip().split('\n'); assert '?' not in hook and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    for w in WORLDS: assert "'%s'" % w in _rd('studio', 'medium_video.py') and os.path.exists(os.path.join(REPO, 'studio', 'media', w + '.py'))


def test_the_dive_joins_up_and_ends_where_it_began():
    from media.fruit import Fruit
    f = Fruit(video()); s = [f.deep(k / 30) for k in range(400)]; assert abs(s[0] - s[-1]) < .02 and max(s) == pytest.approx(3, abs=.02) and np.abs(np.diff(s)).max() < .08
    # on the two sides of a doorway we are as far from the next fruit as the last step makes us
    k = next(k for k in range(1, 236) if int(s[k]) > int(s[k - 1])); a, b = f.look((k - 1) / 30), f.look(k / 30); assert a['uDist'] < .4 and b['uDist'] > 4 and (a['uS'] + 1) % 3 == b['uS']


def test_the_sleeper_lies_on_the_ground_however_it_turns():
    from media.dunes import body
    for t in np.linspace(0, 1, 9): c = body(t, .5); assert min((c[:, 2] - c[:, 6]).min(), (c[:, 5] - c[:, 6]).min()) == pytest.approx(0, abs=1e-4)
