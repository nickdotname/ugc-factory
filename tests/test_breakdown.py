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
    lv = {'Drums': (bleed, -20.0), 'Bass': (loud, -20.0), 'Vocals': (loud, -20.0), 'Other': (np.full(60, -32.0), -32.0)}
    assert not BV.playing(lv, 'Drums', 0, 30) and BV.playing(lv, 'Drums', 30, 60)       # 10 dB under itself: bleed, not drums
    assert not BV.playing(lv, 'Other', 0, 60)                                           # a part the song never really has
    assert BV.playing(lv, 'Bass', 0, 60)
    rests = np.full(20, -20.0); rests[::6] = -34.0                                      # a part that breathes is still playing
    assert BV.playing(dict(lv, Bass=(rests, -20.0)), 'Bass', 0, 20)
    gone = np.full(20, -20.0); gone[8:] = -34.0                                         # one that leaves half way is not
    assert not BV.playing(dict(lv, Bass=(gone, -20.0)), 'Bass', 0, 20)
    sec = [('FULL', 30, 34), ('DRUMS', 34, 40), ('BASS', 40, 46), ('FULL', 46, 52)]
    assert BV.fits(lv, sec) and not BV.fits(lv, [(m, a - 30, b - 30) for m, a, b in sec])


def test_fixations_drums_are_out_where_the_first_sample_called_them_drums(BV):
    lv = BV.levels(str(REPO / "studio" / "songs" / "fixation"))
    assert not BV.playing(lv, 'Drums', 40, 55)              # the stretch of the turned-down `sides` sample: bleed
    assert BV.playing(lv, 'Drums', 70, 110)                 # where the kit is in


def test_songs_with_no_kit_or_no_bass_never_get_a_breakdown(BV):
    import numpy as np
    for slug in ('epilogue-dismissal', 'passage-waiting', 'recess-rewind'):             # the instrumentals: their "drums" are bleed all the way through
        lv = BV.levels(str(REPO / "studio" / "songs" / slug)); n = len(lv['Drums'][0])
        assert not any(BV.playing(lv, 'Drums', t, t + 6) and BV.playing(lv, 'Bass', t, t + 6) for t in range(0, n - 6, 2)), slug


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
    quiet = BV.lines_for(dict(four=False, between=False, with_kick=0.0), [])
    assert 'every beat' not in ' '.join(quiet['DRUMS'][0]) and 'hats' not in ' '.join(quiet['DRUMS'][1])          # said only where it was measured
    assert 'around the kick' not in ' '.join(quiet['BASS'][1]) and 'with the kick' not in ' '.join(quiet['BASS'][1])
    # the reference's voice (2026-12-16, after "the text is still very AI"): a caption is a sentence said to the viewer, not
    # a label: no row announces the part (the label over the picture does that), and none is a clipped fragment
    for ff in (dict(four=True, between=True, with_kick=0.0), dict(four=False, between=False, with_kick=0.9)):
        for rows in BV.lines_for(ff, ['DRUMS', 'BASS', 'VOCALS']).values():
            for a, b in rows:
                assert not re.match(r"(Start with|Now only|Then the)\b", a) and len((a + ' ' + b).split()) >= 7, (a, b)
    for ask in BV.ASKS.values(): assert ask.endswith('?') and ask.count('\n') == 1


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
    os.environ['CQ_HIFI'] = str(root); BV.K.FORCED.update(order='drums-bass-vocals', look='stage', mode='breakdown')
    try: return BV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 52.0, 80.0)
    finally: os.environ.pop('CQ_HIFI', None); BV.K.FORCED.pop('order', None); BV.K.FORCED.pop('look', None); BV.K.FORCED.pop('mode', None)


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
            stem = vid.read(name)[int(fa / BV.FPS * BV.SR):int(fb / BV.FPS * BV.SR)]
            if name == 'Bass' and mode == 'BASS': stem = stem + BV.overtones(stem)      # the bass alone carries overtones made from itself (a phone cannot play 40 Hz)
            c = corr(got, stem[2000:len(stem) - 2000].mean(1)[:len(got)])
            if name == BV.STEM[mode]: assert c > 0.99, (mode, name, c)
            else: assert abs(c) < 0.5, (mode, name, c)
        assert vid.gains[mode] <= BV.LIFT + 1e-6


def test_the_bass_alone_can_be_heard_on_a_phone(BV, vid):
    """2026-12-16 ("fix the bass part"): Talk's bass stem is 92% under 320 Hz. The overtones are made from the stem alone."""
    import numpy as np
    from scipy import signal as sg
    y = vid.read('Bass'); o = BV.overtones(y)
    hi = lambda x: float(np.mean(sg.sosfilt(sg.butter(4, 160, btype='high', fs=BV.SR, output='sos'), x, axis=0) ** 2))
    before, after = hi(y) / float(np.mean(y ** 2)), hi(y + o) / float(np.mean((y + o) ** 2))
    assert after > before + 0.1 and after > 0.25, (before, after)                   # a real share of it is now where a phone speaker works
    lo = sg.sosfilt(sg.butter(4, 120, btype='low', fs=BV.SR, output='sos'), o, axis=0)
    assert float(np.mean(lo ** 2)) < 0.05 * float(np.mean(o ** 2))                  # and nothing is added down low, where the bass already is
    assert float(np.abs(BV.overtones(np.zeros_like(y))).max()) < 1e-6               # silence in, silence out: it comes from the stem only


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


def test_the_band_page_makes_one_a_night_and_it_is_never_cut(BV):
    import yaml
    from src.descriptions import load_bank
    from src.platforms import Service
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    (t,) = [t for t in cfg['targets'] if t['campaign'] == 'cq_band' and t['style'] == 'breakdown']
    assert t['per_night'] == 1 and t.get('paused')        # 2026-12-18: close__quarters to one post a day, the cutout (Muse audit, Dylan approved)
    conf = yaml.safe_load((REPO / "campaigns" / "cq_band" / "config.yaml").read_text(encoding="utf-8"))
    assert conf['selection']['style_quota'].get('breakdown', 0) == 0 and conf['posting']['posts_per_day'] == sum(conf['selection']['style_quota'].values())
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "'breakdown'" in re.search(r"^WHOLE = \{([^}]*)\}", src, re.M).group(1) and "VISUAL['breakdown'] = 'breakdown_video.py'" in src
    path = REPO / "campaigns" / "cq_band" / "captions" / "breakdown.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path)); assert len(bank) >= 8
    for d in bank:
        assert "{name} – Close Quarters" in d.body and not BAIT.search(d.body) and "?" not in d.body and len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5
    wf = (REPO / ".github" / "workflows" / "studio.yml").read_text(encoding="utf-8")
    assert 'python -m venv "$HOME/.sep"' in wf and 'CQ_SEPARATOR=' in wf            # the separator never shares the renderers' packages


def test_the_other_orders_and_the_3d_look_use_the_same_cut(BV, vid, tmp_path_factory):
    hd = os.path.dirname(vid.hd); os.environ['CQ_HIFI'] = hd
    try:
        for order in BV.ORDERS:
            BV.K.FORCED.update(order=order, look='stage', mode='breakdown'); v = BV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 52.0, 80.0)
            assert [m for m, _a, _b in v.sections][1:-1] == [x.upper() for x in order.split('-')]
        BV.K.FORCED.update(order='drums-bass-vocals', look='stage', mode='breakdown'); v = BV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 52.0, 80.0)
    finally:
        os.environ.pop('CQ_HIFI', None); BV.K.FORCED.pop('order', None); BV.K.FORCED.pop('look', None); BV.K.FORCED.pop('mode', None)
    plan = v.plan3d([0, v.sections[1][1] + 40, v.sections[2][1] + 60, v.n - 20])
    assert (plan['w'], plan['h']) == (720, 540) and all(set(f) == {'i', 'accent', 'light', 'hop', 'sway', 'up', 'bass', 'drum', 'voice', 'cam', 'bars', 'confetti'} for f in plan['frames'])
    assert all(len(f['bars']) == BV.BARS and 0 <= min(f['bars']) and max(f['bars']) <= 1 for f in plan['frames'])
    assert [f['confetti'] >= 0 for f in plan['frames']] == [False, False, False, True]              # confetti only when everything is back
    drums, bass = plan['frames'][1], plan['frames'][2]
    assert drums['bass'] == 0 and drums['voice'] == 0 and abs(drums['cam'][0]) < 0.06 and drums['cam'][1] > 0.9     # only the drums play, the camera is on the kit (a slow drift aside)
    assert bass['drum'] == 0 and bass['hop'][0] < 0 and abs(bass['cam'][0] - BV.STAND['BASS']) < 0.06                # nobody jumps to a bass alone
    assert sum(bass['bars'][:5]) > 2 * sum(bass['bars'][-5:])                                                        # and the wall shows what is heard: low notes, on the left


def test_nightly_only_offers_songs_the_breakdown_can_take_apart(BV):
    """2026-12-16: nightly offered Notta Problem, the renderer exited 3 and the band's page got no breakdown that night."""
    songs = REPO / "studio" / "songs"
    ok = {p.name for p in songs.iterdir() if (p / "song.json").exists() and BV.usable(str(p))}
    assert 'talk' in ok and 'notta-problem' not in ok and len(ok) >= 6
    sys.path.insert(0, str(REPO / "studio"))
    src = (REPO / "studio" / "nightly.py").read_text()
    assert "if style == 'breakdown' and not breakdown_ok(sd)" in src


# ---- the takes (2026-12-16, Dylan: "all of these Mackey styled posts need to be varying and experiment as well")
def _take(BV, vid, mode, look='stage', order='drums-bass-vocals'):
    os.environ['CQ_HIFI'] = os.path.dirname(vid.hd)
    try:
        BV.K.FORCED.update(order=order, look=look, mode=mode)
        return BV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 52.0, 80.0)
    finally:
        os.environ.pop('CQ_HIFI', None)
        for k in ('order', 'look', 'mode'): BV.K.FORCED.pop(k, None)


def test_every_take_is_cut_on_bar_lines_and_its_words_are_the_pages(BV, vid):
    import random
    from PIL import ImageDraw, Image
    T = BV.T; d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    assert T.MODES[0] == 'breakdown' and set(T.MODES) == {'breakdown', 'build', 'strip', 'filter', 'room', 'solo', 'swap'}
    for mode in T.MODES[1:]:
        for order in BV.ORDERS:
            for seed in range(4):
                for v in T.takes(mode, order, 1.97, random.Random(seed)):
                    assert v[-1]['heard'] == T.ALL and not v[-1]['fx'] or mode == 'room'     # every take ends on the whole song
                    for sp in v:
                        assert set(sp['heard']) <= set(T.ALL) and sp['n'] >= 1
                        for a, b in sp['lines']:
                            assert not BAIT.search(a + ' ' + b) and len((a + ' ' + b).split()) >= 5, (mode, a, b)
                            assert d.textlength(a, font=vid.f_cap) <= BV.W - 2 * BV.MARGIN and d.textlength(b, font=vid.f_cap) <= BV.W - 2 * BV.MARGIN, (a, b)
        for key in BV.ASKS:
            q = T.ask(mode, key, 'Bass'); assert q.count('\n') == 1 and not BAIT.search(q) and '{' not in q
            assert all(d.textlength(r, font=vid.f_cap) <= BV.W - 2 * BV.MARGIN for r in q.split('\n')), q
    v = _take(BV, vid, 'build'); bt = [float(x) for x in v.song['beat_times']]; down = {int(round((x - v.t0) * BV.FPS)) for x in bt[::4]}
    assert v.take == 'build' and [sp['heard'] for sp in v.spec][0] == ('Drums',)
    for (_m, a, b), (_m2, a2, _b2) in zip(v.sections, v.sections[1:]): assert a2 == b and a2 in down
    assert 15 * BV.FPS <= v.n <= 27 * BV.FPS


def test_a_take_sounds_like_its_parts_and_nothing_else(BV, vid, tmp_path):
    import numpy as np
    corr = lambda x, y: float(np.corrcoef(x, y)[0, 1])
    for mode in ('build', 'swap', 'solo'):
        v = _take(BV, vid, mode); mix = v.sound(str(tmp_path / (mode + '.wav'))); assert float(np.abs(mix).max()) <= 0.93
        for (key, fa, fb), sp in zip(v.sections, v.spec):
            if set(sp['heard']) == set(BV.T.ALL): continue
            a, b = int(fa / BV.FPS * BV.SR), int(fb / BV.FPS * BV.SR); want = sum(v.read(s)[a:b] for s in sp['heard'])
            if 'Bass' in sp['heard'] and 'Drums' not in sp['heard']: want = want + BV.overtones(v.read('Bass')[a:b])
            assert corr(mix[a + 2000:b - 2000].mean(1), want[2000:-2000].mean(1)) > 0.99, (mode, sp['label'])
            for s in BV.T.ALL:                                                       # a part not in the label is not in the sound
                if s not in sp['heard']: assert abs(corr(mix[a + 2000:b - 2000].mean(1), v.read(s)[a + 2000:b - 2000].mean(1))) < 0.5, (mode, sp['label'], s)


def test_the_filter_and_the_rooms_are_really_heard(BV, vid):
    import numpy as np
    from scipy import signal as sg
    hi = lambda x: float(np.mean(sg.sosfilt(sg.butter(4, 2000, btype='high', fs=BV.SR, output='sos'), x, axis=0) ** 2))
    lo = lambda x: float(np.mean(sg.sosfilt(sg.butter(4, 150, btype='low', fs=BV.SR, output='sos'), x, axis=0) ** 2))
    v = _take(BV, vid, 'filter'); mix = v.sound(None); (_k, a0, b0), (_k1, a1, b1), (_k2, a2, b2) = v.sections[:3]
    S = lambda a, b: mix[int(a / BV.FPS * BV.SR):int(b / BV.FPS * BV.SR)]
    full, lp, hp = S(a0, b0), S(a1, a1 + (b1 - a1) // 3), S(a2 + (b2 - a2) * 2 // 3, b2)
    assert hi(lp) < 0.02 * hi(full) and lo(hp) < 0.05 * lo(full)                 # the low-pass shuts the top, the high-pass the bottom
    assert v.label_take(a1 + 5)[0].startswith('LOW-PASS  1') and 'KHZ' in v.label_take(b1 - 2)[0]
    v = _take(BV, vid, 'room'); mix = v.sound(None); seg = {sp['fx'][1]: S(a, b) for (_k, a, b), sp in zip(v.sections, v.spec) if sp['fx']}
    assert hi(seg['wall']) < 0.01 * hi(seg['club']) and lo(seg['phone']) < 0.05 * lo(seg['car'])     # through a wall: no top; a phone: no bottom
    assert [sp['scene'] for sp in v.spec][-1] == 'bedroom' and 'look' not in BV.K.CHOSEN


def test_the_picture_of_a_take_follows_what_is_heard(BV, vid):
    import numpy as np
    v = _take(BV, vid, 'swap', look='car')
    for (key, a, b), sp in zip(v.sections, v.spec):
        st = v.state_take((a + b) // 2); heard = {BV.T.NAME[s] for s in sp['heard']}
        assert st['heard'] == heard
        if 'Drums' not in sp['heard']: assert st['kick'] == 0 and st['drum'] == 0
        if 'Bass' not in sp['heard']: assert st['bass'] == 0 and st['sway'] == 0
    f = v.frame(v.sections[1][1] + 30); assert f.shape == (BV.H, BV.W, 3) and float((f.max(-1) < 40).mean()) > 0.6
    plan = v.plan_jam([v.sections[0][1] + 20, v.sections[1][1] + 20])
    assert plan['frames'][0]['on'] == [True, False] and plan['frames'][1]['on'] == [False, True]      # the drummer's half, then the bassist's
    assert all(f_['u']['E'] >= 0 for f_ in plan['frames'])                                              # the voice is in both: the white one hops


def test_the_takes_are_live_and_judged_as_experiments(BV):
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    for t in [t for t in cfg['targets'] if t['style'] == 'breakdown']:
        assert t.get('experiment') and 'mode' not in (t.get('mix') or {}) and 'look' not in (t.get('mix') or {})   # live 2026-12-17
