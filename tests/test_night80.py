"""nostalgia.hub.vhs `night80`: every stretch of every song plans into whole bars, the stair the walker climbs is the one that was built, and it is wired and paused."""
import ast, glob, json, math, os, re, sys
import pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('librosa'); pytest.importorskip('soundfile')
import night80_video as V
SONGS = sorted(glob.glob(os.path.join(REPO, 'studio', 'songs', '*', 'song.json')))


@pytest.mark.parametrize('path', SONGS, ids=lambda p: p.split(os.sep)[-2])
def test_plan_is_whole_bars_and_ends_at_home(path):
    with open(path) as f: song = json.load(f)
    for length in (15, 20, 24):
        for t0 in range(0, 150, 13):
            n = int(length * V.FPS); up = np.linspace(.2, 1, n); s = V.plan(song, t0, t0 + length, up, up, V.WALK); spb = 60 / song['tempo']
            assert [x[0] for x in s[-2:]] == ['city', 'home'] and all(x[2] == y[1] for x, y in zip(s, s[1:])) and s[0][1] % 4 == 0 and s[-1][2] % 4 == 0
            assert len({x[0] for x in s}) == len(s) >= 5 and min((b - a) * spb for _, a, b in s) > 1.3, s


def test_the_sample_window_has_seven_shots_or_more_and_the_lift_on_the_drums():
    slug = 'wont-be-the-same-again'; t0, t1 = V.BEST[slug]; a = V.audio.load(slug, t0, t1); s = V.plan(a['song'], t0, t1, a['drums'], a['bass'], V.WALK); at = V.audio.time_of_beat(a['song'], s[-2][1])
    assert len(s) >= 7 and abs(at - 25.92) < .05 and 16 <= (s[-1][2] - s[0][1]) * 60 / a['song']['tempo'] <= 22


def test_every_place_is_built_and_the_stair_matches():
    with open(os.path.join(REPO, 'studio', 'night80', 'places.py'), encoding='utf-8') as fh: src = fh.read()
    built = {k.arg for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PLACES' for k in n.value.keywords}
    assert built == set(V.WALK) | {'city', 'home'} and 'for k in range(14)' in src and 'y += .31; z += .17' in src
    assert V.Video.tread(1.9) == pytest.approx(.15) and V.Video.tread(6.6) == pytest.approx(.15 + 14 * .17) and V.Video.tread(2 + 14 * .31 + 1.6 + .01) == pytest.approx(.15 + 15 * .17)


def test_the_walker_stands_on_the_ground():
    from night80.figure import figure
    for pose in ('side', 'back', 'stand'):
        for k in range(12):
            zs = [z for q in figure(pose, k / 12) for _, z in q]; assert -.09 < min(zs) < .05 and .97 < max(zs) < 1.02, (pose, k, min(zs))


def test_wired_paused_and_no_bait():
    with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: t = [x for x in yaml.safe_load(fh)['targets'] if x['style'] == 'night80']
    assert len(t) == 1 and t[0]['campaign'] == 'nostalgia' and t[0]['paused'] is True
    with open(os.path.join(REPO, 'campaigns', 'nostalgia', 'captions', 'night80.txt'), encoding='utf-8') as fh: cap = fh.read()
    assert len([b for b in cap.split('---') if b.strip()]) >= 4 and not re.search(r'comment|tag a|like if|follow|share', cap)
