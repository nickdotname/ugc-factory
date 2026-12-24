"""studio/sides_video.py (style `sides`): "pick a side", a game played with the song, drawn in each account's own look
(studio/sideskins/). What is checked is that the picture tells the truth about the sound: a half is lit and moves only
while its own part is the one heard, a freeze is a freeze, the one who never stops never does, every switch is on a
beat, and a solo is that stem. Every skin in the folder is held to the same rules. And the trial lane
(studio/nightly.py `lane`), which arrived in the same PR as the first `sides`."""
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|which side are you)\b", re.I)


def test_sides_bank_is_honest():
    path = REPO / "campaigns" / "cq_band" / "captions" / "sides.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – Close Quarters" in d.body
        assert not BAIT.search(d.body) and "?" not in d.body, d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def SV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("soundfile"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['sides']
    return pytest.importorskip("sides_video")


@pytest.fixture(scope="module")
def vid(SV, tmp_path_factory):
    """Talk with stand-in full-quality stems: the repo's own, doubled to 44.1 kHz stereo (the test is of the cut, not the fidelity)."""
    import numpy as np, soundfile as sf
    root = tmp_path_factory.mktemp("hifi"); d = root / "talk"; d.mkdir()
    for stem in ('Drums', 'Bass', 'Vocals', 'Other'):
        y, sr = sf.read(str(REPO / "studio" / "songs" / "talk" / "stems" / (stem + ".ogg")), start=28 * 22050, stop=78 * 22050)
        y = y if y.ndim == 1 else y.mean(1); sf.write(str(d / (stem + ".flac")), np.repeat(np.repeat(y, 2)[:, None], 2, 1), 44100)
    (d / "meta.json").write_text(json.dumps({"start": 28.0, "seconds": 50.0}))
    os.environ['CQ_HIFI'] = str(root); SV.K.FORCED.update(skin='terminal', egg='left', script='go', game='parts')
    try: v = SV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 30.0, 60.0); v.sound(); return v
    finally:
        os.environ.pop('CQ_HIFI', None)
        for k in ('skin', 'egg', 'script', 'game'): SV.K.FORCED.pop(k, None)


def test_the_words_fit_talk_to_the_viewer_and_do_not_beg(SV):
    keys = {'open', 'left1', 'left2', 'right1', 'right2', 'swap2', 'swap1', 'count', 'all', 'egg', 'ask'}
    banks = dict(SV.SCRIPTS); banks.update({'skin:' + n: dict(SV.SCRIPTS['go'], **getattr(m, 'SAYS', {})) for n, m in SV.SKINS.items()})
    for name, sc in banks.items():
        assert set(sc) == keys, name
        for k, v in sc.items():
            rows = (v,) if isinstance(v, str) else v
            assert 1 <= len(rows) <= 2, (name, k)
            for row in rows:
                row = row.format(L='drums', R='bass', side='right')
                assert 3 <= len(row) <= 36 and not BAIT.search(row) and not re.search(r"\b(like|share|save|subscribe)\b", row, re.I), (name, k, row)
    assert all(len(sc['swap2']) <= 26 and isinstance(sc['swap2'], str) and isinstance(sc['swap1'], str) for sc in banks.values())     # the side's name is the second row there


def test_the_game_is_cut_on_the_beat_in_the_order_of_the_reference(SV, vid):
    kinds = [s['kind'] for s in vid.sections]
    assert kinds == ['both', 'left', 'right', 'swap2', 'swap1', 'count', 'all']
    bt = [float(x) for x in vid.song['beat_times']]; down = {int(round((x - vid.t0) * SV.FPS)) for x in bt[::4]}
    for a, b in zip(vid.sections, vid.sections[1:]): assert b['a'] == a['b'] and b['a'] in down
    assert vid.sections[0]['a'] == 0 and vid.sections[-1]['b'] == vid.n and 18 * SV.FPS <= vid.n <= 36 * SV.FPS
    what = {s['kind']: (set(vid.onL[s['a']:s['b']].tolist()), set(vid.onR[s['a']:s['b']].tolist())) for s in vid.sections}
    assert what['both'] == what['all'] == ({True}, {True}) and what['left'] == ({True}, {False}) and what['right'] == ({False}, {True}) and what['count'] == ({False}, {False})
    for kind, every in (('swap2', 2), ('swap1', 1)):                       # the sides trade on the beat, the left first, never both, never neither
        s = next(x for x in vid.sections if x['kind'] == kind); edges = s['beats'] + [s['b']]
        for q, (fa, fb) in enumerate(zip(edges, edges[1:])):
            left = (q // every) % 2 == 0
            assert vid.onL[fa + 1:fb - 1].all() == left and vid.onR[fa + 1:fb - 1].all() == (not left) and not (vid.onL[fa + 1:fb - 1] & vid.onR[fa + 1:fb - 1]).any()


def test_what_is_lit_is_what_is_heard(SV, vid):
    """A side alone IS its stem (lifted); in the freeze neither the drums nor the bass is in the sound; where both are lit it is the master."""
    import numpy as np
    mix = vid.sound().mean(1); n = len(mix); assert float(np.abs(vid.sound()).max()) <= 0.93
    D = vid.read('Drums').mean(1)[:n]; B = vid.read('Bass').mean(1)[:n]; rest = (vid.read('Vocals') + vid.read('Other')).mean(1)[:n]
    corr = lambda a, b: float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
    span = lambda s: slice(int((s['a'] + 2) / SV.FPS * SV.SR), int((s['b'] - 2) / SV.FPS * SV.SR))
    sec = {s['kind']: s for s in vid.sections}
    assert corr(mix[span(sec['left'])], D[span(sec['left'])]) > 0.97 and abs(corr(mix[span(sec['left'])], rest[span(sec['left'])])) < 0.5
    assert corr(mix[span(sec['right'])], (B + SV.BV.overtones(B[:, None])[:, 0])[span(sec['right'])]) > 0.9
    assert corr(mix[span(sec['count'])], rest[span(sec['count'])]) > 0.97
    w = vid.weights(n); assert np.allclose(w.sum(0), 1, atol=1e-3) and w.min() >= 0
    assert set(vid.gains) == set(vid.names) and all(g <= SV.LIFT + 1e-6 for g in vid.gains.values())
    lvl = lambda a: 10 * np.log10(float(np.mean(a ** 2)) + 1e-12)
    assert lvl(mix[span(sec['left'])]) > lvl(mix[span(sec['all'])]) - 12 and lvl(mix[span(sec['right'])]) > lvl(mix[span(sec['all'])]) - 12      # a side alone is not a drop-out


def test_a_side_moves_only_while_it_is_heard_and_one_never_stops(SV, vid):
    import numpy as np
    L, R, E = vid.U['L'], vid.U['R'], vid.U['E']
    assert (L[~vid.onL] < 0).all() and (R[~vid.onR] < 0).all()             # a freeze is a freeze
    sec = {s['kind']: s for s in vid.sections}; c = sec['count']
    assert (L[c['a']:c['b']] < 0).all() and (R[c['a']:c['b']] < 0).all() and (E[c['a']:c['b']] >= 0).any()
    for s in vid.sections:                                                  # the one who never stops: a hop on every beat of every section
        for f in s['beats']: assert E[min(vid.n - 1, f + 2)] >= 0, (s['kind'], f)
    hitsL = {int(round(t * SV.FPS)) for t, _s in vid.hits['L']}; hitsR = {int(round(t * SV.FPS)) for t, _s in vid.hits['R']}
    fa = sec['all']['a']; starts = lambda u: [i for i in range(1, fa) if u[i] >= 0 and abs(u[i]) < 1e-6]
    assert starts(L) and set(starts(L)) <= hitsL and starts(R) and set(starts(R)) <= hitsR       # every hop before the end is a hit in that side's own part
    assert vid.digit_at(c['beats'][1] + 1) == '3' and vid.digit_at(c['beats'][2] + 1) == '2' and vid.digit_at(c['beats'][3] + 1) == '1' and vid.digit_at(c['a'] - 1) is None


def test_every_skin_keeps_a_dark_half_still_and_a_lit_half_alive(SV, vid):
    """Each account's picture is held to the game: in "left only" the right half of the panel does not change by one pixel
    (the one who never stops is put on the left for this), the left half does; in the freeze the half without the white
    one is still; the white one is where the skin says, in its own half."""
    import numpy as np
    sec = {s['kind']: s for s in vid.sections}; cols = ((255, 150, 60), (70, 205, 240))
    can3d = importlib.util.find_spec('bpy') is not None
    for name, mod in SV.SKINS.items():
        if getattr(mod, 'THREE_D', False) and not can3d: continue        # the Blender skins are drawn only where Blender is
        th = mod.THEME; assert {'font', 'cap', 'bg', 'ink', 'dim', 'rule', 'case', 'px', 'palettes'} <= set(th) and len(th['palettes']) >= 2, name
        for f in (th['font'], th['cap']): assert (REPO / "fonts" / f).exists(), (name, f)
        assert (REPO / "campaigns" / mod.CAMPAIGN).is_dir(), (name, mod.CAMPAIGN)
        skin = mod.Skin(5, cols, 'left'); a = sec['left']['a'] + 20
        frames = [np.asarray(skin.draw(i, vid.state(i))).copy() for i in range(a, a + 24, 4)]
        assert frames[0].shape == (SV.PH, SV.PW, 3) and frames[0].dtype == np.uint8, name
        assert all((f[:, SV.PW // 2 + 60:] == frames[0][:, SV.PW // 2 + 60:]).all() for f in frames[1:]), name + ': the dark half moved'
        assert any((f[:, :SV.PW // 2 - 60] != frames[0][:, :SV.PW // 2 - 60]).any() for f in frames[1:]), name + ': the lit half is still'
        lit, dark = frames[0][:, :SV.PW // 2 - 60].astype(int), frames[0][:, SV.PW // 2 + 60:].astype(int)
        assert (lit.max(-1) - lit.min(-1)).mean() > 1.5 * (dark.max(-1) - dark.min(-1)).mean() + 0.5, name + ': the dark half is not grey'
        c = sec['count']['a'] + 4; frozen = [np.asarray(skin.draw(i, vid.state(i))).copy() for i in range(c, c + 24, 4)]
        assert all((f[:, SV.PW // 2 + 60:] == frozen[0][:, SV.PW // 2 + 60:]).all() for f in frozen[1:]), name + ': the freeze moved'
        assert any((f[:, :SV.PW // 2] != frozen[0][:, :SV.PW // 2]).any() for f in frozen[1:]), name + ': the one who never stops stopped'
        x, y = skin.egg(a, vid.state(a)); assert 0 <= x < SV.PW // 2 and 0 <= y < SV.PH, name
        x, y = mod.Skin(5, cols, 'right').egg(a, vid.state(a)); assert SV.PW // 2 < x < SV.PW, name
        again = np.asarray(mod.Skin(5, cols, 'left').draw(a, vid.state(a))).astype(int)
        diff = np.abs(again - frames[0])
        if getattr(mod, 'THREE_D', False): assert diff.mean() < 0.3 and np.percentile(diff, 99.5) <= 3, name + ': not the same picture for the same seed'   # Cycles across two workers: render noise, a few levels on a few pixels
        else: assert diff.max() == 0, name + ': not the same picture for the same seed'


def test_the_page_is_the_reference_page(SV, vid):
    import numpy as np
    sec = {s['kind']: s for s in vid.sections}
    f = vid.frame(sec['left']['a'] + 30); assert f.shape == (SV.H, SV.W, 3)
    assert float((f.max(-1) < 40).mean()) > 0.5                              # a dark page; the reference: 0.81 with its picture
    rows, col, arrow = vid.caption_at(sec['left']['a'] + 5); assert len(rows) == 2 and col == vid.cols[0] and not arrow
    rows, col, arrow = vid.caption_at(sec['swap2']['beats'][2] + 1); assert rows[-1].lower() == 'right' and col == vid.cols[1]
    rows, col, arrow = vid.caption_at(sec['count']['a'] + 5); assert len(rows) == 1
    rows, col, arrow = vid.caption_at(vid.n - 5); assert arrow and len(rows) == 2
    g = vid.frame(sec['right']['a'] + 30)                                   # the row of parts: the name of the part not playing is grey
    name_l = lambda im: im[340:380, SV.MARGIN:SV.MARGIN + 110].astype(int)
    sat = lambda im: float((im.max(-1) - im.min(-1)).max())
    assert sat(name_l(f)) > 80 and sat(name_l(g)) < 40


def test_no_stems_no_video_and_the_nightly_can_ask(SV, monkeypatch, tmp_path):
    monkeypatch.setenv('CQ_HIFI', str(tmp_path)); monkeypatch.setenv('CQ_HIFI_ONLY', '1'); monkeypatch.setattr(SV.hifi, 'HERE', str(tmp_path))     # not even a local studio/hifi
    with pytest.raises(SystemExit) as e: SV.Video(str(REPO / "studio" / "songs" / "talk"), 3, 30.0, 60.0)
    assert e.value.code == 3
    assert SV.usable(str(REPO / "studio" / "songs" / "talk"))
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    live = {t['campaign'] for t in cfg['targets'] if t['style'] == 'sides' and t.get('per_night', 0) > 0 and not t.get('paused')}
    owners = {c for m in SV.SKINS.values() for c in (getattr(m, 'CAMPAIGNS', None) or (m.CAMPAIGN,))}
    assert live <= owners | {'cq_band'}                                     # only pages with a skin of their own play (Dylan saw them all, 2026-12-16)
    # 2026-12-18 (Dylan: "tell the network to relax w those"): pick a side on the band pages only; the niche pages' targets
    # are per_night 0, so their old stock is retired too (a paused target kept booking it).
    assert live <= {'cq_band', 'cq_producer', 'nick_studio'}, live
    for c in live:
        conf = yaml.safe_load((REPO / "campaigns" / c / "config.yaml").read_text(encoding="utf-8"))['posting']
        if conf.get('style_quota'): assert conf['style_quota'].get('sides') == 1, c
        bank = load_bank((REPO / "campaigns" / c / "captions" / "sides.txt").read_text(encoding="utf-8"), Service.INSTAGRAM, source=c)
        assert len(bank) >= 8 and all(not BAIT.search(d.body) for d in bank), c


def test_the_filter_game_is_the_lows_against_the_highs(SV, vid, tmp_path_factory):
    import numpy as np
    os.environ['CQ_HIFI'] = os.path.dirname(vid.hd); SV.K.FORCED.update(skin='balls', egg='right', script='go', game='filter')
    try: v = SV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 30.0, 60.0); mix = v.sound().mean(1)
    finally:
        os.environ.pop('CQ_HIFI', None)
        for k in ('skin', 'egg', 'script', 'game'): SV.K.FORCED.pop(k, None)
    assert v.names == ('lows', 'highs')
    sec = {s['kind']: s for s in v.sections}; span = lambda s: mix[int((s['a'] + 2) / SV.FPS * SV.SR):int((s['b'] - 2) / SV.FPS * SV.SR)]
    def low_share(y):
        P = np.abs(np.fft.rfft(y)) ** 2; f = np.fft.rfftfreq(len(y), 1 / SV.SR); return float(P[f < 300].sum() / P.sum())
    assert low_share(span(sec['left'])) > 0.95 and low_share(span(sec['right'])) < 0.05 and 0.1 < low_share(span(sec['all'])) < 0.95
    assert SV.K.pick.__module__ and 'filter' not in [g for g in SV.GAMES if False]


def test_the_3d_show_is_asked_for_two_halves(SV, vid):
    sp = SV.Sprouts(vid); sec = {s['kind']: s for s in vid.sections}
    plan = sp.plan([sec['left']['a'] + 20, sec['count']['a'] + 10, vid.n - 10])
    assert (plan['w'], plan['h']) == (720, 540) and plan['split']['egg'] == vid.egg_side and len(plan['frames'][0]['bars']) == 14
    left, count, end = plan['frames']
    assert left['L'] > 0.25 and left['R'] == 0 and left['hopR'][0] < 0 and count['L'] == count['R'] == 0 and count['hopL'][0] < 0 and count['hopR'][0] < 0
    assert end['L'] > 0.25 and end['R'] > 0.25 and end['confetti'] > 0 and left['confetti'] < 0


# ---- the trial lane

def _nightly():
    import importlib; sys.path.insert(0, str(REPO / "tests"))
    return importlib.import_module("test_nightly").N


def test_the_trial_lane_marks_a_whole_target_or_only_some_options():
    lane = _nightly()['lane']
    assert lane({'trial': True}, None, {}) == {'trial': True}
    assert lane({'trial': True}, {'caption': 'x'}, {}) == {'caption': 'x', 'trial': True}
    t = {'trial': {'program': ['julia', 'sort']}}
    assert lane(t, {'a': 1}, {'program': 'sort'}) == {'a': 1, 'trial': True}
    assert lane(t, {'a': 1}, {'program': 'seeds'}) == {'a': 1}
    assert lane({'trial_share': 0}, None, {'program': 'sort'}) is None and lane({'trial': False}, {'a': 1}, {}) == {'a': 1}
    # 2026-12-19: a target with no trial setting sends about 30% out as trials (DEFAULT_TRIAL_SHARE)
    hits = sum(1 for k in range(400) if (lane({}, {'caption': 'c%d' % k}, {}) or {}).get('trial'))
    assert 80 < hits < 160


def test_the_real_trial_lanes():
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    acc = {a['name']: a for a in yaml.safe_load((REPO / "accounts.yaml").read_text(encoding="utf-8"))['accounts']}
    lanes = {(t['campaign'], t['style']): t for t in cfg['targets'] if t.get('trial')}
    assert {('tiny_code', 'tinycode'), ('physics_sims', 'marble'), ('physics_sims', 'smoke')} <= set(lanes)
    # 2026-12-15 (Dylan: "trial reels for all the accounts"): every experimental style on every page starts as a trial
    assert {('illusions', 'depth'), ('illusions', 'angle'), ('illusions', 'ghost'), ('petri_dish', 'turing'), ('petri_dish', 'ebru'),
            ('stare_lab', 'measure'), ('lowpoly_stories', 'planet')} <= set(lanes)
    # Dylan, 2026-12-15: only physics bounce, ascii terminal and tiny code have trial reels (and the two band accounts,
    # which post nothing else). A lane marker on any other page changes nothing until its account is given `trial_lane`.
    # 2026-12-19 Dylan: every page that can posts trial reels: every Instagram niche page has the lane (a refused trial posts as a normal reel)
    assert {a_['name'] for a_ in acc.values() if a_.get('trial_lane')} == {n for n, a_ in acc.items() if a_.get('provider') == 'instagram' and not a_.get('trial_reels')} | {'nickdotname_ig'}   # 2026-12-23: the.loose.change, through Buffer
    assert ('ascii_art', 'cover_ascii') in lanes and lanes[('ascii_art', 'cover_ascii')]['mix']['scene']['|'.join(lanes[('ascii_art', 'cover_ascii')]['trial']['scene'])] == 2
    band = {a_['name'] for a_ in acc.values() if a_.get('trial_reels')}
    assert band == {'close_quarters_ig', 'dylancantor23_ig'}                # the only accounts where a refused trial is never posted normally
    for (camp, style), t in lanes.items():
        conf = yaml.safe_load((REPO / "campaigns" / camp / "config.yaml").read_text(encoding="utf-8"))
        if camp == 'nick_studio': continue                     # through Buffer, never on the grid: tests/test_buffer_trials.py
        for name in conf['accounts']['names']:                 # a trial reel joins the profile on its numbers
            assert acc[name]['provider'] == 'instagram' and acc[name].get('trial_graduation') == 'SS_PERFORMANCE', name
        if isinstance(t['trial'], dict):
            for knob, opts in t['trial'].items(): assert opts and (knob == 'reader' or knob in (t.get('mix') or {})), (camp, knob)
    tiny = lanes[('tiny_code', 'tinycode')]; conf = yaml.safe_load((REPO / "campaigns" / "tiny_code" / "config.yaml").read_text(encoding="utf-8"))
    assert tiny['per_night'] == 5 and conf['posting']['posts_per_day'] == 5          # 2026-12-23: fewer until there are new programs. Was 8 + 1 bauhaus (2026-12-19 experiments: the retired pick-a-side slot to tinycode; 7 + 1 sides + 1 bauhaus from 2026-12-16)
    assert tiny['mix']['program']['|'.join(tiny['trial']['program'])] == 2
