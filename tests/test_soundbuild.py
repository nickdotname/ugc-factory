"""studio/soundbuild_video.py (sonic.dancer, 2026-12-25): a machine built part by part, and every stage sounds like itself."""
import json, os, re, sys
from pathlib import Path
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
np = pytest.importorskip('numpy'); pytest.importorskip('scipy')
import soundbuild_stories as B
import soundbuild_video as X

PER = 60 / 110
lay = lambda st: X.lay_out(st, PER, lambda i, t: X.guess(t))
FILMS = sorted(B.STORIES)


@pytest.mark.parametrize('st', FILMS)
def test_the_plan(st):
    p = lay(st); q = p['shots']; assert 70 <= p['dur'] <= 98 and q[0]['t0'] == 0 and all(a['t1'] == b['t0'] for a, b in zip(q, q[1:]))
    on = lambda t: abs((t - p['drop']) / PER - round((t - p['drop']) / PER)) < .05
    assert all(on(s['t0']) for s in q if s['t0'] >= p['drop']) and round((p['open'] - p['drop']) / PER) % 8 == 0 and p['open'] == pytest.approx(q[-1]['t0'], abs=.01)      # the record opens on a phrase, where the last look begins
    assert all(c['t1'] <= p['drop'] and c['stage'] in X.STAGES for c in p['cues']) and max(s['t1'] - s['t0'] for s in q) < 8.5
    assert not [w for w in p['words'] if w['t1'] > p['dur']] and X.groups(p['words'])[0]['t0'] == 0


@pytest.mark.parametrize('st', FILMS)
def test_the_words(st):
    s = B.STORIES[st]; t = ' '.join(e[1] for _, _, *ev in s['shots'] for e in ev if e[0] == 'say'); assert 160 <= len(t.split()) <= 210 and t.startswith(s['title'])
    assert not re.search(r'\b(like|share|tag|follow|subscribe|comment|edison|scott)\b', t.lower()); assert max(len(q.split()) for q in re.split(r'[.?!]', t)) <= 14
    assert all(len(x['card'].split()) <= 2 for _, x, *_ in s['shots'] if x.get('card')) and all(len(g['t']) <= 20 for g in X.groups(lay(st)['words']))


@pytest.mark.parametrize('st', FILMS)
def test_every_shot_is_staged(st):
    src = Path(REPO, 'studio', 'soundbuild', B.STORIES[st]['film'] + '.py').read_text(); table = src[src.index('SHOTS ='):]
    for n, x, *_ in B.STORIES[st]['shots']: assert re.search(r'\b%s=' % n, table), n; [X.foley(f[1]) for f in x.get('fx', ())]


def test_another_reading_moves_no_cut():
    """A voice 15% slower with its own pauses: same shots, same song, every line starts where it did, and letters stay close to the words."""
    p = json.loads(json.dumps(lay('phonograph'))); r = np.random.default_rng(2); reads = []
    for i, at, dur in p['voices']:
        ws = [w for w in p['words'] if at - .01 <= w['t0'] < at + dur + .01]; j = r.uniform(0, .04, len(ws)); reads.append((dur * 1.15 + .1, [(w['w'], (w['t0'] - at) * 1.15 + .05 + q, (w['t1'] - at) * 1.15 + .05 + q) for w, q in zip(ws, j)]))
    n, tempo, off = X.refit(p, reads); assert all(n[k] == p[k] for k in ('shots', 'cues', 'fx', 'drop', 'dur', 'n')) and len(n['voices']) == len(p['voices'])
    assert all(1 < t < 1.3 for t in tempo.values()) and max(off.values()) < .12 and len(n['words']) == len(p['words'])
    with pytest.raises(SystemExit): X.refit(p, [(3 * d, [(w, 3 * a, 3 * b) for w, a, b in ws]) for d, ws in reads])


def test_the_stages_sound_like_the_stages():
    """Paper alone is far quieter than with the horn; the weight runs away and the brake ends at the right speed; a cylinder has no deep bass and no air."""
    sr = X.SR; r = np.random.default_rng(1); t = np.arange(sr * 4) / sr; v = np.sin(2 * np.pi * 220 * t) + .4 * np.sin(2 * np.pi * 1300 * t) + .05 * r.standard_normal(len(t)); rms = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()))
    for s in X.STAGES: y = X.stage_sound(s, v, 2.0); assert len(y) == 2 * sr and np.isfinite(y).all()
    assert rms(X.stage_sound('horn', v, 2.0)) - rms(X.stage_sound('whisper', v, 2.0)) > 9
    f = X.speeds('faster', 3 * sr); b = X.speeds('brake', 3 * sr); w = X.speeds('wobble', 3 * sr); assert f[-1] > 1.8 and (np.diff(f) > 0).all() and b[0] > 1.8 and abs(b[-1] - 1) < .02 and w.max() > 1.15 and w.min() < .85
    c = X.cylinder(np.stack([r.standard_normal(sr * 2)] * 2, 1))[:, 0]; S = np.abs(np.fft.rfft(c)) ** 2; q = np.fft.rfftfreq(len(c), 1 / sr); m = lambda a, z: 10 * np.log10(S[(q >= a) & (q < z)].mean()); assert m(500, 2500) - m(20, 100) > 25 and m(500, 2500) - m(7000, 12000) > 15


def test_the_groove_is_the_song():
    fine, rows = X.the_line(os.path.join(REPO, 'studio', 'songs', 'prologue'), 'phonograph'); assert 0 <= fine.min() and fine.max() <= 1 and len(rows) == 30 * 2048 and fine.std() > .05


def test_it_waits_for_dylan():
    import yaml, cast
    t = [t for t in yaml.safe_load(Path(REPO, 'studio', 'nightly.yaml').read_text())['targets'] if t['style'] == 'soundbuild']; assert len(t) == 1 and t[0]['paused'] and t[0]['per_night'] == 0
    me = cast.PAGES['soundbuild']; n = me['roles']['n']['id']; assert not me['live'] and n not in {next(iter(p['roles'].values()))['id'] for k, p in cast.PAGES.items() if k != 'soundbuild'}
    assert 20 <= len(json.loads(Path(REPO, 'studio', 'reply_context.json').read_text())['soundbuild']) <= 260 and Path(REPO, 'campaigns', 'vintage_archive', 'captions', 'soundbuild.txt').read_text().count('---') >= 3
