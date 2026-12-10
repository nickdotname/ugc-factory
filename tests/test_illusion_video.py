"""studio/illusion_video.py (@rotation.illusions): the 2026-12-02 kinds draw, stay true and keep the 5.5 s floor."""
import importlib, os, sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("PIL")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONG = os.path.join(ROOT, 'studio', 'songs', 'talk')
sys.path.insert(0, os.path.join(ROOT, 'studio'))


def video(monkeypatch, knobs, t0=23.0, t1=38.0):
    monkeypatch.setenv('CQ_KNOBS', knobs)
    import knobs as K
    importlib.reload(K)
    import illusion_video as iv
    iv = importlib.reload(iv)
    if not os.path.exists(os.path.join(SONG, 'master.ogg')):
        pytest.skip('song audio not in this checkout')
    return iv, iv.Video(SONG, 5, t0, t1)


@pytest.mark.parametrize('kind', ['axis', 'feet', 'pinna', 'binding'])
def test_new_kinds_draw_full_frames_and_loop(monkeypatch, kind):
    iv, v = video(monkeypatch, '{"kind": "%s"}' % kind)
    assert v.kind == kind and v.n >= 5.5 * iv.FPS                       # PR #222: never under 5.5 s
    assert abs(v.n - round(v.n / v.turn) * v.turn) <= 0.5               # whole turns (to the frame): seamless loop
    f = v.frame(v.marks[0] // 2)
    assert f.shape == (iv.H, iv.W, 3) and f[400:1400].std() > 10         # something is drawn
    rec = iv.K.record()['knobs']
    assert 'shape' not in rec and 'ask' not in rec
    assert ('palette' in rec) == (kind not in iv.NO_PALETTE)


def test_feet_move_at_one_steady_speed(monkeypatch):
    iv, v = video(monkeypatch, '{"kind": "feet"}')
    def left(i):                                                         # the blue foot's left edge, from its coverage
        img = np.zeros((iv.H, iv.W, 3), np.float32); v._feet(img, i)
        row = img[int(iv.CY - 95)]; blue = (row[:, 2] > 120) & (row[:, 0] < 60)
        return np.nonzero(blue)[0].min()
    xs = np.array([left(i) for i in range(0, v.n, 3)])
    assert xs.min() >= 89 and xs.max() + 176 <= 991                        # both blocks whole, inside the safe width, the whole clip
    steps = np.abs(np.diff(xs))
    assert (np.abs(steps - np.median(steps)) <= 1).mean() > 0.85            # one steady speed (bar the turn-rounds): the stepping is in the eye only


def test_pinna_squares_never_turn(monkeypatch):
    """Only the scale changes: the marked square stays on its radius."""
    iv, v = video(monkeypatch, '{"kind": "pinna"}')
    a, _, c = v.marks; seen = []
    for i in (a + 15, a + 15 + int(v.turn // 4)):                        # two different sizes
        img = np.zeros((iv.H, iv.W, 3), np.float32); v._pinna(img, i, lambda x, y: (int(round(x * 16)), int(round(y * 16))))
        red = np.argwhere((img[..., 0] > 200) & (img[..., 1] < 80)).astype(float)
        assert len(red)
        inner = red[np.hypot(red[:, 1] - iv.CX, red[:, 0] - iv.CY) < 300]     # the inner ring's marked square
        y, x = inner.mean(0); seen.append((np.arctan2(y - iv.CY, x - iv.CX), np.hypot(x - iv.CX, y - iv.CY)))
    assert abs(seen[0][0] - seen[1][0]) < 0.01 and abs(seen[0][1] - seen[1][1]) > 5


def test_binding_corners_hidden_until_shown(monkeypatch):
    iv, v = video(monkeypatch, '{"kind": "binding"}')
    P = lambda x, y: (int(round(x * 16)), int(round(y * 16)))
    img = np.zeros((iv.H, iv.W, 3), np.float32); v._binding(img, 0, P)
    corner = img[int(iv.CY - 360) - 40:int(iv.CY - 360) + 40, int(iv.CX) - 40:int(iv.CX) + 40]
    assert corner.max() == 0                                             # the top corner is under a page-black cover
    b, c = v.marks[1], v.marks[2]
    img = np.zeros((iv.H, iv.W, 3), np.float32); v._binding(img, (b + c) // 2, P)
    assert img[int(iv.CY - 420):int(iv.CY - 290), int(iv.CX) - 80:int(iv.CX) + 80].max() > 100   # uncovered: the corner shows


def test_lines_fit_and_ask_nothing(monkeypatch):
    for kind in ('axis', 'feet', 'pinna', 'binding', 'cloud', 'walker'):
        iv, v = video(monkeypatch, '{"kind": "%s"}' % kind)
        for i in range(0, v.n, 15):
            line = v.says(i).lower()
            assert not any(w in line for w in ('comment', 'tag ', 'like', 'follow', 'share'))
    bank = open(os.path.join(ROOT, 'campaigns', 'illusions', 'captions.txt')).read().lower()
    assert not any(w in bank for w in ('comment', 'tag a', 'like if', 'follow', 'share this'))


def test_shadow_silhouette_is_antialiased_without_holes(monkeypatch):
    iv, _ = video(monkeypatch, '{"kind": "shadow"}')
    r = np.random.default_rng(0); a = r.uniform(0, 2 * np.pi, 3000); rr = 200 * np.sqrt(r.uniform(0, 1, 3000))
    al = iv.silhouette(540 + rr * np.cos(a), 900 + rr * np.sin(a))
    assert al[900, 540] == 1.0 and al[900, 540 - 150] == 1.0             # solid inside
    assert ((al > 0.02) & (al < 0.98)).sum() > 200                       # a soft (anti-aliased) edge all round


@pytest.mark.parametrize('level', ['easy', 'hard', 'extreme'])
def test_the_dare_has_a_real_level_and_a_ring(monkeypatch, level):
    """2026-12-10 ("REVERSE THE SPIN / Level: Extreme"): the level is how fast it turns, the shape stands on 480 ring
    dots that keep their oval under either cue, the clip is still whole turns, and the other asks have no level."""
    iv, v = video(monkeypatch, '{"kind": "cloud", "ask": "dare", "shape": "dancer", "level": "%s"}' % level)
    assert v.level == level and abs(v.turn - iv.LEVELS[level] * v.spb * iv.FPS) < 1e-6
    assert iv.LEVELS['extreme'] < iv.LEVELS['hard'] < iv.LEVELS['easy']                # fewer beats a turn: faster: harder
    assert abs(v.n - round(v.n / v.turn) * v.turn) <= 0.5 and v.n >= 5.5 * iv.FPS
    assert len(v.pts) == 5200 + 480 and np.ptp(v.pts[-480:, 1]) < 1e-9 and v.pts[-480:, 1].max() < v.pts[:5200, 1].min()
    a, b, c = v.marks
    before = v.draw(a // 2); after = v.draw((a + b) // 2)
    assert np.abs(before[230:460].astype(int) - after[230:460].astype(int)).mean() > 2    # the dare's capitals, then the cue's line
    for i in ((a + b) // 2, (b + c) // 2):                                              # the ring is an oval, not a line, under both cues
        rows = np.where((v.draw(i)[1150:1500, 150:930].astype(int).sum(-1) > 250).any(1))[0]
        assert len(rows) and rows.max() - rows.min() > 60
    assert iv.K.record()['knobs']['level'] == level
    iv, w = video(monkeypatch, '{"kind": "cloud", "ask": "which", "shape": "dancer"}')
    assert w.level is None and len(w.pts) == 5200 and 'level' not in iv.K.record()['knobs']
