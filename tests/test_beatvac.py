"""The vacuum race run by the song (studio/beatvac_video.py): the same push for everyone, on the hit, and a mix that is the race."""
import importlib, os, random, re, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
import beatrooms as BR


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def _video(music, room, song, t0, seed=1):
    for m in ('numpy', 'cv2', 'PIL', 'librosa', 'soundfile'): pytest.importorskip(m)
    M = importlib.import_module('beatvac_video'); M.K.FORCED.clear(); M.K.FORCED.update(music=music, room=room)
    try: return M, M.Video(os.path.join(REPO, 'studio', 'songs', song), seed, t0, t0 + 21.5)
    finally: M.K.FORCED.clear()


def test_wired_paused_and_captioned():
    assert "VISUAL['beatvac'] = 'beatvac_video.py'" in _rd('studio', 'nightly.py') and '|beatvac)' in _rd('.github', 'workflows', 'studio.yml')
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


def test_every_drum_hit_is_the_same_push_for_all_and_the_hit_after_the_stop_wins():
    M, v = _video('push', 'kitchen', 'subway-maintenance', 28.6); D = v.dist
    assert v.gap > 2 and D[-1] == 1 and D[-2] < 1 and all(b >= a for a, b in zip(D, D[1:]))
    assert all(abs(f / 30 - t) <= 1 / 60 + 1e-6 for f, _, t in v.hits)                                 # a push starts on the frame nearest its hit
    still = [i for i in range(1, v.land) if D[i] - D[i - 1] < 1e-6]; F = [f for f, _, _ in v.hits]
    assert all(max(f for f in F if f <= i) <= i - 7 for i in still) and all(D[f] > D[f - 1] for f in F if f <= v.land)         # nothing moves between hits, everything on one
    assert [q for q in range(v.land - 40, v.land) if q in still] == list(range(v.land - 40, v.land))                                # frozen before the end
    a, b = v.where(0, v.land), v.where(0, v.land + 50); assert a == b                                   # and nobody creeps on after it


def test_a_part_is_silent_exactly_while_its_machine_finds_nothing():
    M, v = _video('parts', 'rehearsal', 'full-ride', 50.7); np = M.np; ev = [f for f, _, _ in v.hits if f < v.land]
    assert sorted(v.skins) == sorted(M.PARTS) and len(ev) == len(v.gains[0])
    for j, (P, S) in enumerate(v.runs):
        s = [int(v.dist[f - 1] * v.end) if f else 0 for f in ev] + [v.end]
        for k, (a, b) in enumerate(zip(s, s[1:])):
            got = float(S[min(b, len(S) - 1)] - S[min(a, len(S) - 1)])
            if got == 0: assert v.gains[j][k] == 0
            if v.gains[j][k] == 0: assert got * v.floor.sum() < .07 * 7 * (b - a) + 1
    hop = v.hits[1][2] - v.hits[0][2]; none = ''.join('.' if max(g[k] for g in v.gains) < .1 else 'x' for k in range(len(ev))); assert max(map(len, re.findall(r'\.+', none)), default=0) * hop <= .8
    assert all(v.loud(j, v.land) == 1 for j in range(4))


def test_what_was_missed_is_only_lit_when_the_race_is_over():
    src = _rd('studio', 'beatvac_video.py'); assert 'if end and not won: g = self.left(j)' in src and 'near = end and j == self.second' in src and 'if near: self.rings' in src


def test_the_bits_that_decide_it_can_be_seen():
    """The winner's last spot and every spot the runner-up misses hold a whole loop, the same one in all four rooms."""
    M, v = _video('push', 'kitchen', 'subway-maintenance', 28.6); np = M.np; big = {(int(y), int(x)) for x, y, s, *_ in v.crumbs if s > .62}
    left = M.V.missed(v.floor, v.runs[v.win][0], int(v.dist[v.land - 1] * v.end))
    for cells, spots in (left, v.over[v.second]):
        assert spots
        for x, y, *_ in spots: assert any(cells[c] for c in big if max(abs(c[0] - y), abs(c[1] - x)) <= 4)
