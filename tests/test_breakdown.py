"""studio/breakdown_video.py (@close__quarters, style `breakdown`): a song taken apart one part at a time. What is checked
is what Dylan caught in the style before it (2026-12-15: "the 'drums' doesn't even include drums"): a part is soloed
only where it is really playing, the sound of a solo IS that stem, every cut is on a bar line, and the lines say only
what was measured."""
import json
import os
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


@pytest.fixture(scope="module")
def BV():
    np = pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("soundfile")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['breakdown']
    return pytest.importorskip("breakdown_video")


def test_a_stem_plays_only_against_its_own_loud_level(BV):
    import numpy as np
    loud = np.full(60, -20.0); bleed = np.r_[np.full(30, -30.0), np.full(30, -20.0)]
    lv = {'Drums': (bleed, -20.0), 'Bass': (loud, -20.0), 'Vocals': (loud, -20.0), 'Other': (np.full(60, -36.0), -36.0)}
    assert BV.playing(lv, 'Drums', 0, 30) == 0.0 and BV.playing(lv, 'Drums', 30, 60) == 1.0     # 10 dB under itself: bleed, not drums
    assert BV.playing(lv, 'Other', 0, 60) == 0.0                                                # a part the song never really has
    assert BV.playing(lv, 'Bass', 0, 60) == 1.0


def test_fixations_drums_are_out_where_the_first_sample_called_them_drums(BV):
    lv = BV.levels(str(REPO / "studio" / "songs" / "fixation"))
    assert BV.playing(lv, 'Drums', 40, 55) < 0.3            # the stretch of the turned-down `sides` sample: a few loud seconds of bleed, far from the 0.9 a solo needs
    assert BV.playing(lv, 'Drums', 70, 110) > 0.9           # where the kit is in


def test_facts_are_measured(BV):
    beats = [k * 0.5 for k in range(16)]; kicks = [(b, 1.0) for b in beats]; hats = [(b + 0.25, 0.6) for b in beats]
    f = BV.facts(kicks, hats, [(b + 0.25, 1.0) for b in beats], beats)
    assert f['four'] and f['between'] and f['with_kick'] == 0.0
    f = BV.facts(kicks[::2], [(b, 0.6) for b in beats], [(b, 1.0) for b in beats[::2]], beats)
    assert not f['four'] and not f['between'] and f['with_kick'] == 1.0
    for ff in (dict(four=True, between=True, with_kick=0.0), dict(four=False, between=False, with_kick=0.9)):
        for rows in BV.lines_for(ff, ['DRUMS', 'BASS', 'VOCALS']).values():
            for a, b in rows:
                assert len(a) <= 34 and len(b) <= 44 and not BAIT.search(a + ' ' + b)
    assert BV.lines_for(dict(four=False, between=False, with_kick=0.0), [])['DRUMS'][0][0] != 'The kick lands on every beat.'


def test_no_full_quality_stems_no_video(BV, monkeypatch, tmp_path):
    monkeypatch.setenv('CQ_HIFI', str(tmp_path)); monkeypatch.setenv('CQ_HIFI_ONLY', '1')       # none there, and none may be made
    with pytest.raises(SystemExit) as e: BV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 52.0, 80.0)
    assert e.value.code == 3


@pytest.fixture(scope="module")
def vid(BV, tmp_path_factory):
    """Talk with stand-in full-quality stems: the repo's own, doubled to 44.1 kHz stereo (the test is of the cut, not the fidelity)."""
    import numpy as np, soundfile as sf
    root = tmp_path_factory.mktemp("hifi"); d = root / "talk"; d.mkdir()
    for stem in ('Drums', 'Bass', 'Vocals', 'Other'):
        y, sr = sf.read(str(REPO / "studio" / "songs" / "talk" / "stems" / (stem + ".ogg")), start=48 * 22050, stop=98 * 22050)
        y = y if y.ndim == 1 else y.mean(1); sf.write(str(d / (stem + ".flac")), np.repeat(np.repeat(y, 2)[:, None], 2, 1), 44100)
    (d / "meta.json").write_text(json.dumps({"start": 48.0, "seconds": 50.0}))
    os.environ['CQ_HIFI'] = str(root)
    try: return BV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 52.0, 80.0)
    finally: os.environ.pop('CQ_HIFI', None)


def test_every_cut_is_on_a_bar_line_and_the_order_is_the_story(BV, vid):
    modes = [m for m, _a, _b in vid.sections]
    assert modes[0] == 'FULL' and modes[-1] == 'FULL' and modes[1:3] == ['DRUMS', 'BASS'] and set(modes[1:-1]) <= {'DRUMS', 'BASS', 'VOCALS'}
    bars = [round(x * BV.FPS) for x in ()]
    bt = [float(x) for x in vid.song['beat_times']]; down = {int(round((x - vid.t0) * BV.FPS)) for x in bt[::4]}
    for (_m, a, _b), (_m2, a2, _b2) in zip(vid.sections, vid.sections[1:]): assert a2 == _b and a2 in down
    assert vid.sections[0][1] == 0 and vid.sections[-1][2] == vid.n and 18 * BV.FPS <= vid.n <= 27 * BV.FPS


def test_a_solo_is_that_stem_and_nothing_else(BV, vid, tmp_path):
    import numpy as np
    mix = vid.sound(str(tmp_path / "s.wav")); assert float(np.abs(mix).max()) <= 0.93
    corr = lambda x, y: float(np.corrcoef(x, y)[0, 1])
    for mode, fa, fb in vid.sections:
        if mode == 'FULL': continue
        a, b = int(fa / BV.FPS * BV.SR) + 2000, int(fb / BV.FPS * BV.SR) - 2000; got = mix[a:b].mean(1)
        for name in ('Drums', 'Bass', 'Vocals'):
            c = corr(got, vid.read(name)[a:b].mean(1))
            if name == BV.STEM[mode]: assert c > 0.99, (mode, name, c)
            else: assert abs(c) < 0.5, (mode, name, c)
        assert vid.gains[mode] <= BV.LIFT + 1e-6


def test_the_picture_follows_only_the_part_being_heard(BV, vid):
    for mode, a, b in vid.sections:
        st = vid.state((a + b) // 2)
        if mode == 'DRUMS': assert not st.get('bass') and not st.get('voice') and st['tag'][0] == 'DRUMS'
        if mode == 'BASS': assert not st.get('drum') and not st.get('kick') and not st.get('voice') and st['tag'][0] == 'BASS'
        if mode == 'VOCALS': assert not st.get('drum') and not st.get('bass') and st['tag'][0] == 'VOCALS'
    (r1, r2), _c = vid.caption_at(5); assert '?' in r1 + r2                    # it opens on the question
    z, x, _y = vid.cam_at((vid.sections[1][1] + vid.sections[1][2]) // 2); assert z > 1.15 and abs(x - 180) < 1


def test_the_page_is_dark_and_the_words_fit(BV, vid):
    import numpy as np
    from PIL import ImageDraw, Image
    f = vid.frame(vid.sections[2][1] + 60)
    assert f.shape == (BV.H, BV.W, 3) and float((f.max(-1) < 40).mean()) > 0.6          # the reference: 0.81
    d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    for rows in list(vid.lines.values()) + [[tuple(a.split('\n'))] for a in BV.ASKS.values()]:
        for a, b in rows:
            assert d.textlength(a, font=vid.f_cap) <= BV.W - 2 * BV.MARGIN and d.textlength(b, font=vid.f_cap) <= BV.W - 2 * BV.MARGIN, (a, b)


def test_stems_that_do_not_add_up_are_refused(BV):
    import numpy as np, hifi
    rng = np.random.default_rng(1); parts = {s: rng.normal(0, 0.1, (4000, 2)) for s in hifi.STEMS}; master = sum(parts.values())
    g, left = hifi.fit(master, {s: v * 0.5 for s, v in parts.items()})             # the separator normalised them: one gain puts them back
    assert abs(g - 2.0) < 1e-6 and left < -100
    g, left = hifi.fit(master, dict(parts, Drums=rng.normal(0, 0.1, (4000, 2))))    # one stem is not the song
    assert left > hifi.WORST


def test_a_stems_folder_must_cover_the_stretch(BV, vid):
    import hifi
    assert hifi.covers(vid.hd, vid.t0, vid.t1) and not hifi.covers(vid.hd, 40.0, 60.0) and not hifi.covers(vid.hd, 90.0, 110.0)

