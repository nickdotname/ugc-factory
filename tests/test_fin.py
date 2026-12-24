"""The second evolution film (studio/fin_video.py): the same bones all the way, honest labels, nobody's skin, no jumps."""
import importlib, os, sys
import numpy as np, pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
for m in ('cv2', 'PIL', 'librosa'): pytest.importorskip(m)
F = importlib.import_module('fin_video')
KEYS = [s[0] for s in F.STAGES]


def film(bpb=14.75):
    v = F.Fin.__new__(F.Fin); v.B = [bpb * k for k in range(60)]; v.kinds = [int(round(float(F.POSES[k](0.)['web'][1]))) for k in KEYS]; return v


def test_stages_have_a_pose_a_place_and_a_source():
    assert set(F.POSES) == set(F.WORLD) == set(KEYS) and len(F.STARTS) == len(KEYS) and F.STARTS[KEYS.index('bat')] == F.Fin.DROP * 4
    assert all(s[3] for s in F.STAGES[:-1]); a = [s[1] for s in F.STAGES if s[1] >= 0]; assert a == sorted(a, reverse=True)
    for w in F.WORLD.values(): assert w[0] in F.KEY


def test_cousins_carry_no_date_and_say_so():
    assert [s[0] for s in F.STAGES if s[1] < 0] == ['bat', 'whale', 'horse'] and F.COUSIN == 'a cousin, not an ancestor'


def test_every_frame_is_whole_and_nothing_jumps():
    v = film(); last = None
    for i in range(0, 708):
        L, p, j, u, b = v.limb(i); assert np.isfinite(L.A).all() and np.isfinite(L.B).all() and np.isfinite(L.map).all() and (L.r > 0).all()
        X = np.r_[L.SA[:3], L.SB[:3]]; assert last is None or np.abs(X - last).max() < .30, (i, KEYS[j]); last = X


def test_one_bone_two_bones_and_the_right_number_of_toes():
    for k, n in dict(eight=8, five=5, paw=5, bat=5, whale=5, grip=5, hand=5).items():
        p = F.POSES[k](F.STARTS[KEYS.index(k)] + 1.); L = F.Limb(p, ((0, 0.), (0, 0.), 1.)); assert (L.sr[:3].min(1) > .002).all() and sum(L.sr[F.DG + 4 * d, 0] > .004 for d in range(8)) == n, k
    L = F.Limb(F.POSES['horse'](33.), ((0, 0.), (0, 0.), 1.)); assert sum(L.sr[F.DG + 4 * d + 1, 0] > .01 for d in range(8)) == 1      # one toe


def test_a_name_only_stands_beside_its_own_limb():
    v = film()
    for i in range(708):
        j, u = v.stage(v.beat(i)); k, al = v.label(i)
        if al > 0: assert (k == j and u >= .85) or (k == j - 1 and u <= .15)


def test_the_hand_is_a_glove_and_a_sleeve():
    L = F.Limb(F.POSES['hand'](41.), ((0, 0.), (0, 0.), 1.)); g, s = np.array(F.GLOVE), np.array(F.SLEEVE)
    for c in L.col[:, :3]: t = np.dot(c - g, s - g) / np.dot(s - g, s - g); assert np.abs(g + (s - g) * t - c).max() < 1e-6 and -1e-6 <= t <= 1 + 1e-6
    assert (L.col[:, 3] == 0).all()


def test_captions():
    with open(os.path.join(REPO, 'campaigns', 'petri_dish', 'captions', 'evolution-fin.txt'), encoding='utf-8') as fh: B = fh.read().strip().split('\n---\n')
    assert len(B) >= 4 and all('{name}' in b and 'comment' not in b and '?' not in b for b in B)


def test_its_captions_are_its_own():
    with open(os.path.join(REPO, 'src', 'cli.py'), encoding='utf-8') as fh: assert '"film")' in [l for l in fh if l.startswith('BANK_KNOBS')][0].split('#')[0]
