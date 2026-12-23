"""studio/listen_video.py (retro.vibes.arcade, style `listen`): the song on every retro device.
Sections on bars, every device's audio processed as intended, frames at 1080 x 1920 with the words in the safe area,
clean captions; with Blender on the host, one real frame of every set."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)
np = pytest.importorskip("numpy")


@pytest.fixture(scope="module")
def LV():
    pytest.importorskip("librosa"); pytest.importorskip("cv2"); pytest.importorskip("scipy"); pytest.importorskip("soundfile")
    for p in ("studio", "studio/mathviz", "studio/listen"): sys.path.insert(0, str(REPO / p))
    return pytest.importorskip("listen_video")


def make(LV, seed=5, **kn):
    LV.K.FORCED.update(kn)
    LV.K.CHOSEN.clear()
    try: return LV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 23.0, 49.0)
    finally: LV.K.FORCED.clear()


def band_share(y, sr, lo, hi):
    S = np.abs(np.fft.rfft(y.mean(1))); f = np.fft.rfftfreq(len(y), 1 / sr)
    return S[(f >= lo) & (f < hi)].sum() / S.sum()


def test_devices_sound_like_devices(LV):
    import soundfile as sf
    fx = LV.fx
    y, sr = sf.read(str(REPO / "studio" / "songs" / "talk" / "master.ogg"), start=int(30 * 44100), stop=int(34 * 44100), dtype='float32', always_2d=True)
    out = {d: fx.process(d, y, sr, 3) for d in fx.DEVICES}
    for d, z in out.items():
        assert z.shape == y.shape and np.isfinite(z).all() and np.abs(z).max() <= 1.0, d
        assert abs(np.sqrt((z ** 2).mean()) / np.sqrt((y ** 2).mean()) - 1) < 0.35, d          # levels matched: the cut is the change, not volume
    clean_lo, clean_hi = band_share(y, sr, 20, 200), band_share(y, sr, 6000, 20000)
    for d in ('radio', 'phone', 'handheld', 'gramophone'):                                      # band-limited: almost no bass
        assert band_share(out[d], sr, 20, 150) < 0.4 * clean_lo, d
    assert band_share(out['car'], sr, 20, 200) > 1.15 * clean_lo                                # the bass boost
    assert band_share(out['vinyl'], sr, 8000, 20000) < band_share(out['now'], sr, 8000, 20000)  # warm: highs rolled off
    for d in ('boombox', 'jukebox', 'radio', 'handheld'):                                       # mono
        z = out[d][int(0.5 * sr):]; assert np.abs(z[:, 0] - z[:, 1]).mean() < 0.02 * np.abs(z).mean() + 1e-4, d
    assert np.allclose(out['now'], np.clip(y, -1, 1), atol=1e-4)                               # "now" is the master untouched
    f, db = fx.curve('radio', sr); assert db[np.argmin(np.abs(f - 1000))] > db[np.argmin(np.abs(f - 60))] + 20


def test_sections_on_bars_and_each_processed(LV):
    v = make(LV, mode='tour', bars='2', count='6')
    assert 4 <= len(v.sections) <= 6 and v.sections[0]['start'] == 0 and v.sections[-1]['end'] == v.n
    devs = [s['dev'] for s in v.sections]; assert len(set(devs)) == len(devs)
    spb = 60 / v.song['tempo']
    for s in v.sections:
        assert abs((s['t1'] - s['t0']) - 8 * spb) < 0.25 * spb                                   # two bars each
        b = LV.audio.beat_of_time(v.song, s['t0']); assert abs(b / 4 - round(b / 4)) < 0.02       # starts on a downbeat
    assert v.audio.shape[0] == int(round((v.te - v.ts) * v.sr)) and v.bands.shape == (v.n, 8)
    # the sections differ in spectrum the way their devices do
    sr = v.sr; seg = {s['dev']: v.audio[int(s['start'] / 30 * sr) + 2000:int(s['end'] / 30 * sr) - 2000] for s in v.sections}
    if 'handheld' in seg and 'car' in seg: assert band_share(seg['handheld'], sr, 20, 200) < 0.5 * band_share(seg['car'], sr, 20, 200)


def test_decades_run_oldest_to_newest(LV):
    v = make(LV, seed=8, mode='decades')
    years = [LV.DEVICES[s['dev']]['year'] for s in v.sections]; assert years == sorted(years)


def test_frame_size_and_words_in_safe_area(LV):
    v = make(LV, mode='tour', hud='eq')
    raw = np.full((LV.RH, LV.RW, 3), 0, np.uint8)
    f = v.frame(5, raw); assert f.shape == (LV.H, LV.W, 3)
    rows = np.nonzero((f.max(2) > 40).any(1))[0]
    assert rows.min() >= LV.SAFE_TOP and rows.max() < LV.SAFE_BOTTOM


def test_videos_vary(LV):
    seen = {k: set() for k in ('count', 'light', 'grade', 'title', 'first')}; places = set(); orders = set()
    for seed in range(1, 25):
        v = make(LV, seed=seed)
        for k in seen: seen[k].add(LV.K.CHOSEN.get(k))
        places |= {(s['dev'], s['place']) for s in v.sections}; orders.add(tuple(s['dev'] for s in v.sections))
        assert len(v.sections) <= int(LV.K.CHOSEN['count'])
        assert all(s['place'] in LV.PLACES.get(s['dev'], ['']) for s in v.sections)
    for k in ('light', 'grade', 'title'): assert len(seen[k] - {None}) == 3, (k, seen[k])
    assert len(seen['first'] - {None}) >= 4 and len(orders) >= 20
    assert {('vinyl', 'store'), ('boombox', 'court'), ('walkman', 'park'), ('car', 'sunset')} <= places


def test_live_on_the_page():
    import yaml
    t = [t for t in yaml.safe_load(open(REPO / "studio" / "nightly.yaml"))['targets'] if t.get('style') == 'listen']
    assert t and not t[0].get('paused') and t[0]['campaign'] == 'retro_arcade' and t[0].get('per_night') == 0
    cfg = yaml.safe_load(open(REPO / "campaigns" / "retro_arcade" / "config.yaml"))
    assert 'listen' not in cfg['selection']['style_quota']      # 0 a night since 2026-12-23: its stock only fills a short day
    q = cfg['selection']['style_quota']; assert sum(n for s, n in q.items() if s != 'insides') == cfg['posting']['posts_per_day']      # insides: one film a story, it takes a turn (2026-12-23)


def test_captions_clean():
    txt = (REPO / "campaigns" / "retro_arcade" / "captions" / "listen.txt").read_text()
    assert not BAIT.search(txt) and txt.count('{name}') >= 5


def test_every_set_renders_one_frame(tmp_path):
    pytest.importorskip("bpy")
    import json, subprocess
    names = ['vinyl', 'boombox', 'walkman', 'car', 'jukebox', 'handheld']; n = 2 * len(names)
    plan = dict(w=108, h=192, fps=30, seed=1, n=n, frames=[2 * j for j in range(len(names))],
                sections=[dict(set=s, start=2 * j, end=2 * j + 2, shot=0) for j, s in enumerate(names)],
                feats=dict(kick=[0.5] * n, rms=[0.5] * n, beat=[0.1 * i for i in range(n)], bands=[[0.5] * 8] * n))
    (tmp_path / 'plan.json').write_text(json.dumps(plan))
    r = subprocess.run([sys.executable, str(REPO / 'studio' / 'listen' / 'render.py'), str(tmp_path / 'plan.json'), str(tmp_path)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-1500:]
    from PIL import Image
    for j in range(len(names)):
        im = np.asarray(Image.open(tmp_path / ('%05d.png' % (2 * j))).convert('RGB'))
        assert im.shape == (192, 108, 3) and im.std() > 8, names[j]                  # something is there, not a flat colour
