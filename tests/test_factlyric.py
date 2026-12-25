"""The `factlyric` style (studio/factlyric_video.py): wired and paused as trial reels, every script sourced, short and clean, the reading of today's words,
only confirmed lyrics in the rows, swear words masked."""
import importlib, json, os, re, sys

import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from factlyric import scripts as SC


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def test_wired_paused_and_captioned():
    n = _rd('studio', 'nightly.py'); assert "VISUAL['factlyric'] = 'factlyric_video.py'" in n and "factlyric='script'" in n and "'factlyric': 60" in n
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'factlyric']; assert [t['campaign'] for t in mine] == ['psy_station'] and mine[0]['trial'] is True
    for name in ['factlyric'] + ['factlyric-' + s for s in SC.DRAWN]:
        blocks = _rd('campaigns', 'psy_station', 'captions', name + '.txt').strip().split('\n---\n'); assert len(blocks) >= 4
        for b in blocks: hook, credit = b.strip().split('\n'); assert credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
        assert yaml.safe_load(_rd('campaigns', 'psy_station', 'keywords.yaml'))[name]
    assert 20 <= len(json.loads(_rd('studio', 'reply_context.json'))['factlyric']) <= 260


@pytest.mark.parametrize('sid', sorted(SC.S))
def test_a_script_is_short_sourced_and_lands_on_its_hook(sid):
    s = SC.S[sid]; text = ' '.join(s['lines']); assert 22 <= len(text.split()) <= 35 and s['fact'] and s['src'] and all(len(x) == 2 and 'http' in x[1] for x in s['src'])
    assert not re.search(r'comment|tag a|follow|like if|wait for|anus|doctor|cure|treat', text.lower())
    norm = lambda x: re.sub(r'[^a-z ]', '', x.lower()); sung = norm(' '.join(r for hf in s['rows'] for r in hf)); assert sung.startswith(norm(s['hook'])) and len(s['hook'].split()) >= 6


@pytest.mark.parametrize('sid', SC.DRAWN)
def test_the_reading_and_the_words(sid):
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('scipy'); import shutil
    d = json.loads(_rd('studio', 'factlyric', 'reads', sid + '.json')); assert [l['text'] for l in d['lines']] == SC.S[sid]['lines'] and d['credits'] <= 110
    if not shutil.which('ffmpeg'): pytest.skip('no ffmpeg')
    import factlyric_video as V
    song = os.path.join(REPO, 'studio', 'songs', SC.S[sid]['song']); R = V.Reading(sid, song)               # rows_of exits on a word that is not the confirmed one
    assert 7 <= R.D <= 12.5 and 18 <= R.dur <= 24.5 and abs(R.rows[0]['t0'] - R.D) < .08; ts = [t for hf in R.rows for r in hf['rows'] for _w, t in r]; assert ts == sorted(ts)
    w = importlib.import_module('factlyric.worlds.' + sid).World(R)
    for t in np.arange(0, R.dur, .11):
        u, look = w.at(float(t)); assert all(np.all(np.isfinite(np.asarray(v, float))) for v in u.values()), t
        assert 'uWater' in u                                       # left out it is 0: a sea through the ground
    a, b = w.at(0.)[0]['uCam'], w.at(R.dur - 1e-3)[0]['uCam']; loop = np.array([getattr(w, 'LOOP', 0.), 0, 0]); assert np.linalg.norm(np.asarray(a) + loop - np.asarray(b)) < .1        # the end runs into the start


def test_swearing_is_masked():
    pytest.importorskip('cv2'); pytest.importorskip('scipy'); import factlyric_video as V
    assert V.mask('a fuck,') == 'a f***,' and V.mask('crying,') == 'crying,'
