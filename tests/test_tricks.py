"""sonic.dancer's `accel` and `unhear`: the sound does what the page says it does."""
import json, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[1]
for p in ('studio', 'studio/tricks', 'studio/crowd', 'studio/mathviz', 'studio/csviz'): sys.path.insert(0, str(REPO / p))
np = pytest.importorskip('numpy'); pytest.importorskip('scipy'); pytest.importorskip('soundfile'); pytest.importorskip('cv2')
import risset as R, garble as G  # noqa: E402
SONGS = REPO / 'studio' / 'songs'


def fake():
    """Four beats of clicks, a bass note a bar and a chord, 41 beats at 120."""
    n = 21 * R.SR; b = .05 + np.arange(41) * .5; rng = np.random.default_rng(1); d, a, o = (np.zeros((n, 2)) for _ in '123'); t = np.arange(n) / R.SR
    for k, x in enumerate(b[:40]): i = int(x * R.SR); m = 4000; d[i:i + m] += (rng.normal(0, .4, m) * np.exp(-np.arange(m) / 500))[:, None]
    a[:] = (.3 * np.sin(2 * np.pi * 55 * t))[:, None]; o[:] = (.2 * np.sin(2 * np.pi * 440 * t))[:, None]; return dict(Drums=d, Bass=a, Other=o), b


def test_every_copy_only_speeds_up_and_ends_where_the_next_began():
    c = R.Clock(72.); t = np.linspace(0, R.DUR, 200)
    for k in R.KS: assert (np.diff(c.bpm(k, t)) > 0).all() and abs(c.phase(k, R.T) - c.phase(k + 1, 0)) < 1e-6 and abs(c.bpm(k, R.T) / c.bpm(k + 1, 0) - 1) < 1e-9
    assert np.allclose(c.when(1, c.phase(1, t)), t); assert R.gain(R.MID) == 1 and R.gain(R.MID * 4) < 1e-9 and R.gain(R.MID / 4.01) == 0
    cuts = R.cuts(c); assert len(cuts) == 9 and all(1.2 < b - a < 2.9 for a, b in zip([0] + cuts, cuts + [R.DUR]))
    for x in cuts: p = float(c.phase(c.lead(min(x + .3, R.DUR)), x)); assert abs(p - round(p)) < 1e-6                 # the picture changes on a beat


def test_the_drums_after_ten_seconds_are_the_drums_at_the_start():
    parts, b = fake(); c = R.Clock(72.); y, log = R.make(parts, b, c, R.cuts(c), harmony=False); n = len(y); assert np.abs(y[:n // 2] - y[n // 2:]).max() < 1e-6 and np.abs(y).max() > .1
    f, m = R.tempo_of(y, 2.0); lead = float(c.bpm(c.lead(2.), 2.)); assert min(abs(f[np.argmax(m)] / lead / q - 1) for q in (.5, 1, 2, 4)) < .05       # measured from the sound


def test_the_whistles_are_only_tones_and_follow_the_voice():
    rng = np.random.default_rng(2); t = np.arange(R.SR) / R.SR; v = G.SND.band(rng.normal(0, .2, R.SR), 'band', [150, 6000]) * (.5 + .5 * np.sin(2 * np.pi * 3 * t)); y, E, f = G.garble(v, 10, [0, 4, 7], 50.)
    assert len(f) == 10 and (np.diff(f) > 0).all(); F = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2; q = np.fft.rfftfreq(len(y), 1 / R.SR); near = np.any([np.abs(q - x) < 80 for x in f], 0); assert F[near].sum() / F.sum() > .99
    assert np.array_equal(y, G.garble(v, 10, [0, 4, 7], 50.)[0])


def test_the_song_lists_are_true():
    import re, unhear_video as U
    src = (REPO / 'studio' / 'nightly.py').read_text(); have = lambda n: set(re.findall(r"'([a-z-]+)'", re.search(n + r' = \{(.*?)\}', src).group(1))); no, yes = have('NO_ACCEL'), have('HAS_LINE')
    for d in sorted(SONGS.iterdir()):
        s = json.loads((d / 'song.json').read_text()); assert (d.name in yes) == bool(U.lines(str(d))), d.name
        assert (d.name in no) == (R.find(str(d), s, 40.) is None), d.name


def test_only_confirmed_clean_words():
    import lyrics as LY, unhear_video as U
    for slug in ('fixation', 'subway-maintenance', 'wont-be-the-same-again'):
        ok = ' '.join(LY.norm(w) for e in LY.confirmed(slug) for w in e['text'].split())
        for a, b, w in U.lines(str(SONGS / slug)): x = [LY.norm(q) for q, _ in w]; assert ' '.join(x) in ok and not set(x) & U.BAD and all(a - 1e-6 <= t < b for _, t in w)


def test_one_a_night_and_enough_captions():
    import yaml
    T = {t['style']: t for t in yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text())['targets'] if t['campaign'] == 'vintage_archive'}; assert T['accel']['paused'] and T['unhear']['paused']      # 2026-12-27, Dylan: the song has to sound like the song
    for s in ('accel', 'unhear'): assert (REPO / 'campaigns' / 'vintage_archive' / 'captions' / (s + '.txt')).read_text().count('---') >= 3


def test_nothing_swaps_or_covers_the_trick():
    src = (REPO / 'studio' / 'nightly.py').read_text()
    for n in ('WHOLE', 'OWN_CREDIT', 'OWN_SOUND'): assert n + " |= {'accel', 'unhear'}" in src
