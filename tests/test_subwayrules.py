"""nyc.daily.aesthetic's `subwayrules` (studio/subway3d_video.py, 2026-12-25): the train and the song are one clock, only confirmed words are
shown, and it never runs in the nightly."""
import json, os, re, subprocess, sys
import numpy as np, pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(REPO, 'studio'); SONG = os.path.join(ST, 'songs', 'subway-maintenance')
sys.path.insert(0, ST); sys.path.insert(0, os.path.join(ST, 'subway3d'))
import film as F


def test_doors_stops_and_the_ceiling_are_on_the_songs_beats():
    b = np.array(json.load(open(os.path.join(SONG, 'song.json')))['beat_times'])
    for t in (F.OPEN, F.POP, F.IN, F.SHUT, F.LOOK, F.STOP): assert np.abs(b - (84.119 - F.SHUT + t)).min() < .02, t
    for t in (F.PA, F.GO): assert np.abs(b - (F.LINE - F.PA + t)).min() < .02, t
    assert F.N == round(F.DUR * 30) and 15 <= F.DUR <= 25
    assert 'N = %d;' % F.N in open(os.path.join(REPO, '.github', 'workflows', 'subway_try.yml')).read()


def test_the_words_on_the_sign_are_the_confirmed_line_when_it_is_sung():
    said = [w for l in json.load(open(os.path.join(SONG, 'lines.json'))) for w in l[1]] if isinstance(json.load(open(os.path.join(SONG, 'lines.json'))), list) else []
    for w, t in F.SUNG.items(): assert [w, t] in [list(x) for x in said], w
    assert F.PA < F.WORD['that'] and F.WORD['is'] < F.GO and abs(F.WORD['under'] - F.GO) < .1 and F.WORD['maintenance'] < F.SPLAT < F.DUR


def test_cuts_run_forward_and_the_first_picture_is_the_face():
    at = [c[1] for c in F.CUTS]; assert at == sorted(at) and F.shot(0)[0] == 'glass' and F.shot(F.DUR - .01)[0] == 'back' and min(np.diff(at + [F.DUR])) > .6
    src = open(os.path.join(ST, 'subway3d', 'film.py')).read(); assert all('def s_%s(' % c[0] in src for c in F.CUTS)


def test_no_operator_on_any_sign():
    for f in ('car.py', 'film.py'): assert not re.search(r"'[^']*\b(MTA|METROCARD|OMNY)\b[^']*'", open(os.path.join(ST, 'subway3d', f)).read())


def test_paused_and_never_in_the_nightly():
    t = [x for x in yaml.safe_load(open(os.path.join(ST, 'nightly.yaml')))['targets'] if x.get('style') == 'subwayrules']; assert len(t) == 1 and t[0]['paused'] and t[0]['per_night'] == 0


def test_only_its_own_song():
    pytest.importorskip('cv2'); r = subprocess.run([sys.executable, os.path.join(ST, 'subway3d_video.py'), os.path.join(ST, 'songs', 'talk'), '1', '/tmp/x.mp4'], capture_output=True); assert r.returncode == 3, r.stderr
