"""nyc.daily.aesthetic's `nycmore` (studio/nycmore_video.py, 2026-12-25): both films stand on the song's own beats, end where they begin, and are never made by the nightly run."""
import json, os, sys
import numpy as np, pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
from nycmore import times as T
sys.path.insert(0, os.path.join(REPO, 'studio', 'nycmore'))
import plan


def beats(slug):
    with open(os.path.join(REPO, 'studio', 'songs', slug, 'song.json'), encoding='utf-8') as f: return np.array(json.load(f)['beat_times'])


@pytest.mark.parametrize('name', sorted(T.FILMS))
def test_every_beat_of_the_film_is_a_beat_of_the_song(name):
    M = T.FILMS[name]; b = beats(M.SONG)[M.BEAT0:M.BEAT0 + M.BEATS + 1]; mine = b[0] + np.arange(M.BEATS + 1) * M.SPB; assert len(b) == M.BEATS + 1
    assert 15 <= M.N / T.FPS <= 28
    if name == 'pigeon': assert np.median(np.abs(mine - b)) < .03 and abs(mine[-1] - b[-1]) < .05
    else: assert np.median(np.abs(mine - b)[:M.STOP]) < .05 and abs(mine[M.STOP] - 113.15) < .08 and abs(mine[M.DROP] - 127.20) < .05      # its quiet bars have no drums to follow: the two places that count, measured on the master


def test_the_big_moments_are_on_beats():
    P, F = T.Pigeon.EVENTS, T.Ferry.EVENTS
    assert all(float(P[k]).is_integer() for k in ('drop', 'tower', 'tower2', 'cab', 'arch', 'flatiron', 'pop', 'blimp', 'ring')) and P['drop'] % 4 == P['pop'] % 4 == P['ring'] % 4 == 0
    assert F['stop'] % 4 == F['drop'] % 4 == F['photo'] % 4 == 0


@pytest.mark.parametrize('name', sorted(T.FILMS))
def test_the_noises_fit_and_stay_under_the_song(name):
    pytest.importorskip('scipy'); n = 48000 * 27; y = T.FILMS[name].noises(n); assert y.shape == (n, 2) and np.isfinite(y).all() and .2 < np.abs(y).max() < 2.5


def test_the_song_is_left_alone(tmp_path):
    pytest.importorskip('scipy'); sf = pytest.importorskip('soundfile'); import shutil, subprocess
    if not shutil.which('ffmpeg'): pytest.skip('ffmpeg')
    import nycmore_video as V
    class Quiet(T.Pigeon): noises = staticmethod(lambda n: np.zeros((n, 2)))
    d = os.path.join(REPO, 'studio', 'songs', 'talk'); i = V.sound(Quiet, d, str(tmp_path / 'a.wav')); y, sr = sf.read(tmp_path / 'a.wav')
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % i['t0'], '-i', d + '/master.ogg', '-t', '%.4f' % (len(y) / sr), '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout; o = np.frombuffer(p, 'f4').reshape(-1, 2)[:len(y)]
    n = min(len(y), len(o)) - 1000; a, b = y[1000:n].ravel(), o[1000:n].ravel(); g = (a @ b) / (b @ b); assert np.abs(a - g * b).max() < 2e-3          # the master times one number, nothing else


def test_what_a_push_asks_for():
    p = plan.plan('film pigeon 75 18'); j = json.loads(p['jobs']); assert p['what'] == 'film' and len(j) == 5 and sorted(int(x) for q in j for x in q.split(',')) == list(range(T.Pigeon.N)) and (p['scale'], p['spp']) == ('75', '18')
    p = plan.plan('patch 123 ferry 84-90 75 18'); assert p['old'] == '123' and p['film'] == 'ferry' and p['scale'] == '75' and sum(len(q.split(',')) for q in json.loads(p['jobs'])) == 7
    assert plan.plan('stills pigeon 0,45 50 12')['what'] == 'stills' and plan.plan('docs: a word')['what'] == 'none'


def test_booked_by_hand_until_dylan_has_seen_them():
    yaml = pytest.importorskip('yaml')
    with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as f: t = [x for x in yaml.safe_load(f)['targets'] if x.get('style') == 'nycmore']
    assert len(t) == 1 and t[0]['per_night'] == 0 and t[0]['campaign'] == 'nyc_daily'


def test_the_ways_close_and_the_camera_keeps_him_in_the_picture():
    pytest.importorskip('bpy')
    from nycmore import errand as E
    a, b = E.bird_state(0), E.bird_state(E.BEATS - 1e-6); assert np.linalg.norm(a[0] - b[0]) < .02 and np.linalg.norm(E.cam_state(0)[0] - E.cam_state(E.BEATS - 1e-6)[0]) < .02
    for x in np.arange(0, E.BEATS, .25): assert np.linalg.norm(E.cam_state(x)[0] - E.bird_state(x)[0]) > 1.5
