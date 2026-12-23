"""sonic.dancer's `surround`: what the ears do is what the page says it does."""
import sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[1]
for p in ('studio', 'studio/surround', 'studio/crowd'): sys.path.insert(0, str(REPO / p))
np = pytest.importorskip('numpy'); pytest.importorskip('scipy'); pytest.importorskip('soundfile')
import ears as E  # noqa: E402


@pytest.fixture(scope='module')
def ears(): return E.Ears()


def itd(y, lo, hi):
    """Microseconds the left ear is behind the right one, in a band."""
    n = 1 << 18; f = np.fft.rfftfreq(n, 1 / E.SR); L, R = np.fft.rfft(y[:, 0], n), np.fft.rfft(y[:, 1], n); X = L * np.conj(R) * ((f > lo) & (f < hi)); c = np.fft.irfft(np.r_[X, np.zeros(7 * (n // 2), complex)], 8 * n); c = np.r_[c[-480:], c[:480]]; return (np.argmax(c) - 480) / 8 / E.SR * 1e6


def test_the_ears_agree_with_a_sphere(ears):
    x = np.random.default_rng(1).normal(0, .1, E.SR // 2)
    for az in (15, 30, 45, 60, 90):
        y = ears.render(x, az, 0); assert abs(itd(y, 1500, 5000) - E.woodworth(az)) < 60, az
        z = ears.render(x, -az, 0); assert np.allclose(z[:, ::-1], y, atol=2e-3)                              # left is the mirror of right
        assert 10 * np.log10((y[:, 1] ** 2).sum() / (y[:, 0] ** 2).sum()) > 2                                  # the near ear is the louder one
    y = ears.render(x, 0, 0); assert np.allclose(y[:, 0], y[:, 1], atol=1e-4)


def test_a_sound_goes_round_without_a_click(ears):
    t = np.arange(E.SR) / E.SR; y = ears.render(.3 * np.sin(2 * np.pi * 300 * t).astype(np.float32), np.linspace(0, 360, E.SR // E.HOP + 2), 0)[3000:-3000]
    assert np.abs(np.diff(y, 2, axis=0)).max() < .3 * (2 * np.pi * 300 / E.SR) ** 2 * 3


def test_the_places_and_the_plans():
    pytest.importorskip('cv2')
    import surround_video as S, parts as P
    assert len(S.PLACE) == 20 == len(set(S.PLACE.values())) and {k.rstrip('0123456789') for k in S.PLACE} == set(P.KIND) == set(S.FEW) == set(S.SPIN)
    assert all(-40 <= e <= 88 for _a, e in S.PLACE.values())                                                  # nothing under the lowest direction measured
    for g, plans in S.PLANS.items():
        for bpm in (105, 111, 122, 137, 157, 162, 170): assert any(15 <= sum(s[1] for s in p) * 240 / bpm <= 28.0 for p in plans), (g, bpm)
    for p in S.PLANS['point']: assert p[-1][0] == 'dark'                                                       # the last one is never shown


def test_the_two_versions_are_one_mix_at_one_loudness():
    pytest.importorskip('cv2')
    import os, surround_video as S
    os.environ['CQ_SURROUND_DRAFT'] = '1'; os.environ['CQ_KNOBS'] = '{"game": "count"}'; os.environ['CQ_WINDOW'] = '40,60'
    try: R = S.Show(str(REPO / 'studio' / 'songs' / 'full-ride'), 5)
    finally: [os.environ.pop(k) for k in ('CQ_SURROUND_DRAFT', 'CQ_KNOBS', 'CQ_WINDOW')]
    m = [v for _k, v in R.match]; assert max(m) - min(m) < .3 and R.split_err < -15
    for k, s in enumerate(R.sec):
        if s['mode'] in ('few', 'all'):                                                                       # the number on the wall is how many directions there are
            i = int((s['t0'] + 3 * R.spb) * E.SR / E.HOP); dirs = {(round(float(R.az[p][i]) % 360, 1), round(float(R.el[p][i]), 1)) for p in R.P}; assert len(dirs) == R.count(k) == int(R.words(k, 0)[0])
