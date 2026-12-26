"""stillswim (eye.trick.lab, studio/stillswim_video.py): not one outline moves, the light goes round under three times a second, and what is left in
the picture (its motion energy) points the way the words and the bars say."""
import os, sys
import pytest
np = pytest.importorskip('numpy'); cv2 = pytest.importorskip('cv2'); pytest.importorskip('PIL'); pytest.importorskip('librosa'); pytest.importorskip('soundfile')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'studio'))
import stillswim_video as S

SONG = os.path.join(os.path.dirname(__file__), '..', 'studio', 'songs', 'prologue')


@pytest.fixture(scope='module')
def v():
    os.environ['CQ_KNOBS'] = '{"shoal": "ten"}'
    try: return S.Video(SONG, 5, 148.0, 166.0)
    finally: del os.environ['CQ_KNOBS']


def energy(v, i0, k, n=32):
    """Motion energy left against right round fish k over n frames: + is towards larger x."""
    x, y, L, _ = v.shoal[k]; F = []
    for i in range(i0, i0 + n):
        b, r = v.light(i); g = (b * (1 - v.rim) + r * v.rim) * v.M; F.append(cv2.GaussianBlur(g[int(y - .7 * L):int(y + .7 * L), max(0, int(x - L - 20)):int(x + L + 20)], (0, 0), 4))
    F = np.stack(F); F -= F.mean(0); q = np.abs(np.fft.fftn(F)) ** 2; s = np.sign(np.fft.fftfreq(n))[:, None, None] * np.sign(np.fft.fftfreq(F.shape[2]))[None, None] * q; return -s.sum() / np.abs(s).sum()


def test_the_outlines_never_move(v):
    out = lambda i: (np.abs(v.picture(i).astype(int) - v.bg.astype(int)).sum(2) > 0)
    M = v.M == 0; M[:470] = M[1480:] = False                 # the words are above and below
    assert all((out(i) & M).mean() < 1e-3 for i in (3, 11, v.cut[0] + 9, v.cut[1] + 9))


@pytest.mark.parametrize('song', ['subway-maintenance', 'prologue', 'evil-close-quarters', 'recess-rewind'])
def test_under_three_flashes_a_second(song): assert 1.2 <= 1 / S.Video(os.path.join(os.path.dirname(SONG), song), 5, 60.0, 86.0).per <= 2.85


def test_forwards_then_backwards(v):
    for k in range(4):
        f = v.shoal[k][3]; assert f * energy(v, 10, k) > .3 and f * energy(v, v.cut[0] + 2, k) < -.3
