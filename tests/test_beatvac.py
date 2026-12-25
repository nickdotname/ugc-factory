"""The vacuum race on the song's grid (studio/beatvac_video.py): one constant speed, the master untouched, an honest count."""
import importlib, os, random, re, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
import beatrooms as BR


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def _video(room, song, t0, t1, seed=1):
    for m in ('numpy', 'cv2', 'PIL', 'librosa', 'soundfile'): pytest.importorskip(m)
    M = importlib.import_module('beatvac_video'); M.K.FORCED.clear(); M.K.FORCED.update(room=room)
    try: return M, M.Video(os.path.join(REPO, 'studio', 'songs', song), seed, t0, t1)
    finally: M.K.FORCED.clear()


def test_wired_paused_and_captioned():
    assert "VISUAL['beatvac'] = 'beatvac_video.py'" in _rd('studio', 'nightly.py')
    t, = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'beatvac']; assert t['campaign'] == 'algo_races' and t['trial'] and t['per_night'] == 1
    q = yaml.safe_load(_rd('campaigns', 'algo_races', 'config.yaml')); assert not t.get('paused') or 'beatvac' not in q['selection']['style_quota']
    blocks = _rd('campaigns', 'algo_races', 'captions', 'beatvac.txt').strip().split('\n---\n'); assert len(blocks) >= 5 and yaml.safe_load(_rd('campaigns', 'algo_races', 'keywords.yaml'))['beatvac']
    for b in blocks: hook, credit = b.strip().split('\n'); assert '?' not in hook and not re.search(r'comment|tag ', hook) and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    for room in BR.ROOMS:
        for f in ('_clean.jpg', '_dirty.jpg', '.json'): assert os.path.getsize(os.path.join(REPO, 'studio', 'beatvac', room + f)) > 9000


def test_the_table_is_what_the_machines_really_do():
    pytest.importorskip('cv2'); pytest.importorskip('librosa'); M = importlib.import_module('beatvac_video'); r = random.Random(2)
    for room in BR.ROOMS:
        R = BR.races(room); assert len(R) >= 8 and len({x[0] for x in R}) >= 2
        w, p, rest, side, E, share, spots = r.choice(R); _, S = M.smart(room, side); floor = M.V.free_map(room, 'beatvac')[1]
        assert len(S[w][1]) - 1 == E and S[w][1][-1] == 1 and abs(float(S[p][1][E]) - share) < 1e-3 and len(M.V.missed(floor, S[p][0], E)[1]) == spots and .985 <= share < 1


def test_one_constant_speed_on_the_songs_grid():
    M, v = _video('rehearsal', 'wont-be-the-same-again', 9, 36); np = M.np
    w = [v.way(i) for i in range(v.land + 1)]; assert np.ptp(np.diff(w)) < 1e-6 and w[-1] == v.end and w[0] < v.step + 1e-6           # no push, no hop, no stop
    for P, _ in v.runs: assert np.linalg.norm(np.diff(P, axis=0), axis=1).max() <= 1 / M.FINE + 1e-6
    assert max(M.jolt(P, v.step, v.land) for P, _ in v.runs) < .5
    beats = M.UNIT[v.room] / (v.step / M.FINE * 30) / (60 / v.song['tempo']); assert min(abs(beats - .5), abs(beats - .25)) < 1e-6
    end = M.audio.beat_of_time(v.song, v.t0 + v.land / 30) / 4; assert abs(end - round(end)) < 1e-3
    assert .6 * v.land / 30 <= v.facts['lift_at'] < v.land / 30


def test_the_song_is_the_master_and_nothing_else():
    src = _rd('studio', 'beatvac_video.py'); a = src[src.index('def whole('):src.index('audio.audio_clip = whole')]
    assert 'master.ogg' in a and "'-af'" not in a and 'filter' not in a and 'hifi' not in src


def test_what_was_missed_is_only_lit_when_the_race_is_over():
    src = _rd('studio', 'beatvac_video.py'); assert 'if end and not won: g = self.left(j)' in src and 'near = end and j == self.second' in src and 'if near: self.rings' in src


def test_the_bits_that_decide_it_can_be_seen():
    """The winner's last spot and every spot the runner-up misses hold a whole loop, the same one in all four rooms."""
    M, v = _video('kitchen', 'subway-maintenance', 47, 71); np = M.np; big = {(int(y), int(x)) for x, y, s, *_ in v.crumbs if s > .62}
    left = M.V.missed(v.floor, v.runs[v.win][0], int(v.end - 12 * v.step))
    for cells, spots in (left, v.over[v.second]):
        assert spots
        for x, y, *_ in spots: assert any(cells[c] for c in big if max(abs(c[0] - y), abs(c[1] - x)) <= 4)
