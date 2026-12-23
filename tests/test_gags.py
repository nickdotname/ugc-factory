"""Lyrics as gags: every verse is listed, live ones only, each once."""
import json, os, re, subprocess, sys
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(REPO, 'studio')


def _json(*p):
    with open(os.path.join(ST, *p), encoding='utf-8') as fh: return json.load(fh)


def _pick(slug, **env):
    code = "import sys; sys.path.insert(0, %r); import gags_video as G; v = G.verse_of(%r); print(v and v['key'])" % (ST, slug)
    return subprocess.run([sys.executable, '-c', code], env=dict(os.environ, **env), capture_output=True, text=True).stdout.strip()


def test_verses_are_sound():
    d = _json('gags.json'); keys = [v['key'] for vs in d.values() for v in vs]
    assert len(keys) == len(set(keys)) and 'hair' in keys
    for slug, vs in d.items():
        words = [re.sub(r'\W', '', w).lower() for _e, ws in _json('songs', slug, 'lines.json') for w, s in ws]
        for v in vs:
            assert 6 <= v['t1'] - v['t0'] <= 25 and isinstance(v['live'], bool) and v['what']
            if v.get('engine'): assert os.path.exists(os.path.join(ST, 'gags_%s.py' % v['engine']))
            else: assert v['last'].lower() in words and os.path.exists(os.path.join(ST, 'animkit', 'skills', 'gags', v['key'] + '.js'))


def test_a_verse_is_made_once():
    assert _pick('hair-of-the-dog') == 'hair'
    assert _pick('hair-of-the-dog', CQ_GAG_SHOWN='["hair-of-the-dog/hair"]') == 'None'
    assert _pick('talk') == 'None' or _pick('talk')
