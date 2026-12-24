"""studio/opener.py: every active picture style tries openers of its own (knob `opener`), the text pages none."""
import importlib, os, random, re, sys

import pytest
np = pytest.importorskip("numpy")
import pytest
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))

TEXT = {'notes', 'notes_her', 'notes_him', 'notes_date', 'notes_college'}
BAND = {'band', 'producer', 'lofi', 'cursor', 'cutout', 'mv'}          # their first seconds are the faces and hook.py's lines
LATER = {'ascii', 'illusion', 'stare', 'hue', 'measure', 'lowpoly', 'town'}   # files other work had open on 2026-12-02
ASKED = {'missed', 'townlaw', 'drops', 'paper', 'seek', 'unsent_her', 'unsent_him', 'unsent_date', 'unsent_college', 'edit_her', 'edit_him', 'edit_date', 'edit_college', 'bytes', 'under', 'people', 'corner', 'claw', 'nycdata', 'slice', 'clones', 'rhymes', 'penletter', 'bytes', 'places', 'crowd', 'surround', 'drain', 'pentip', 'boss', 'onenight', 'skit', 'receipt', 'sign_her', 'sign_him', 'sign_date', 'sign_college', 'sinksort', 'downhill', 'dominoes', 'fits', 'timing', 'marblerace', 'mazerun', 'flight', 'cane', 'hollow', 'spinodd', 'detail', 'math3d', 'portrait', 'touch', 'kickgame', 'memory', 'postcard', 'angle', 'depth', 'turing', 'ebru', 'marble', 'smoke', 'planet', 'escalate', 'nycfeel', 'breakdown', 'ghost', 'still', 'lift', 'oddone', 'sides', 'strings', 'bauhaus', 'defrag', 'harmo', 'track', 'morph', 'brick', 'duel', 'hose', 'race2', 'fight', 'spot', 'years', 'listen', 'familiar', 'cs', 'arcade3d', 'nycroute', 'tripintro', 'feel', 'bassspot',
ASKED = {'follow', 'townlaw', 'drops', 'paper', 'seek', 'unsent_her', 'unsent_him', 'unsent_date', 'unsent_college', 'edit_her', 'edit_him', 'edit_date', 'edit_college', 'bytes', 'under', 'people', 'corner', 'claw', 'nycdata', 'slice', 'clones', 'rhymes', 'penletter', 'bytes', 'places', 'crowd', 'surround', 'drain', 'pentip', 'boss', 'onenight', 'skit', 'receipt', 'sign_her', 'sign_him', 'sign_date', 'sign_college', 'sinksort', 'downhill', 'dominoes', 'fits', 'timing', 'marblerace', 'mazerun', 'flight', 'cane', 'hollow', 'spinodd', 'detail', 'math3d', 'portrait', 'touch', 'kickgame', 'memory', 'postcard', 'angle', 'depth', 'turing', 'ebru', 'marble', 'smoke', 'planet', 'escalate', 'nycfeel', 'breakdown', 'ghost', 'still', 'lift', 'oddone', 'sides', 'strings', 'bauhaus', 'defrag', 'harmo', 'track', 'morph', 'brick', 'duel', 'hose', 'race2', 'fight', 'spot', 'years', 'listen', 'familiar', 'cs', 'arcade3d', 'nycroute', 'tripintro', 'feel', 'bassspot',
         'arcadetake', 'triptake', 'memorytake', 'onetake', 'blox', 'holo', 'mind', 'spirit', 'math', 'tubes', 'punch_her', 'punch_him', 'punch_date', 'punch_college'}         # their question is on frame 0 and the picture is choreographed to the beats: nothing to open with
ASKED |= {'inside', 'jump'}
ASKED |= {'journeys', 'rise', 'pangea'}      # 2026-12-24: a finger over the send button on frame 0
ASKED |= {'gags', 'clones', 'rhymes', 'wash', 'rink', 'turbine', 'vacuum', 'smash', 'mystery', 'blocks', 'doubling'}      # 2026-12-22: moving on frame 0, one line, a bar line to wait for
ASKED |= {'bandworlds'}      # 2026-12-23: the two of them, dancing, on frame 0
ASKED |= {'songcity', 'held'}      # 2026-12-22: the clock runs from frame 0
ASKED |= {'lyricmat'}      # 2026-12-23: running on frame 0
ASKED |= {'songcity', 'held'}      # 2026-12-22: the clock runs from frame 0
ASKED |= {'medium'}      # 2026-12-23: moving on frame 0, one line, the song's drop to wait for
ASKED |= {'shadowplay', 'mirrorshape'}      # 2026-12-24: the question or the two shapes on frame 0, the song's drop to wait for
ASKED |= {'freeze'}      # 2026-12-23: moving on frame 0, one line, the song's drop to wait for
ASKED |= {'burst'}      # 2026-12-23: moving on frame 0, one line, the song's drop to wait for
ASKED |= {'insides'}      # 2026-12-22: the machine is running on frame 0
ASKED |= {'spots', 'songcity', 'held'}      # 2026-12-22: the clock runs from frame 0
ASKED |= {'tale'}      # 2026-12-23: a story from frame 0
ASKED |= {'turn'}      # 2026-12-23: a fact told from frame 0
ASKED |= {'carts'}      # 2026-12-23: the game is being played on frame 0
NATIVE = {'peek', 'fast', 'live'}                                               # drawn by the renderer itself (tinycode)
ASKED |= {'mower', 'plow', 'league'}      # 2026-12-24: driving on frame 0, one line, a bar line to wait for
ASKED |= {'mower', 'plow'}      # 2026-12-24: driving on frame 0, one line, a bar line to wait for
ASKED |= {'stunt'}      # 2026-12-24: the moment before, on frame 0, one line, the song's drop to wait for
ASKED |= {'mazedash'}      # 2026-12-23: running from frame 0


def fresh(monkeypatch, forced=''):
    monkeypatch.setenv('CQ_KNOBS', forced)
    import knobs, opener
    importlib.reload(knobs)
    return importlib.reload(opener), knobs


def active_styles():
    cfg = yaml.safe_load(open(os.path.join(REPO, 'studio', 'nightly.yaml')))
    return {t['style'] for t in cfg['targets'] if not t.get('paused') and t.get('per_night', 0) > 0}


def test_every_active_picture_style_has_openers_of_its_own(monkeypatch):
    O, _ = fresh(monkeypatch)
    want = active_styles() - TEXT - BAND - LATER - ASKED
    assert want, 'nightly.yaml lists no active picture styles?'
    for s in sorted(want):
        m = O.menu(s)
        assert m and m[0] == 'none', s
        assert len(set(m) - {'none'}) >= 2, (s, m)


def test_text_pages_have_no_opener_and_record_no_knob(monkeypatch):
    O, K = fresh(monkeypatch, '{"opener": "typed"}')
    for s in TEXT:
        assert O.menu(s) == []
        op = O.Opener(s, 7)
        assert op.kind == 'none' and not op
        f = np.full((64, 36, 3), 90, np.uint8)
        assert op(f, 0) is f
    assert 'opener' not in K.record()['knobs']


def test_the_knob_is_recorded_on_its_own_dice(monkeypatch):
    O, K = fresh(monkeypatch)
    r1 = random.Random(5); a = K.pick('field', list('abcdef'), r1)
    op = O.Opener('fluid', 5, obstacle='guitar')
    rec = K.record()
    assert rec['knobs']['opener'] == op.kind and rec['menu']['opener'] == O.menu('fluid')
    r2 = random.Random(5)
    assert K.pick('field', list('abcdef'), r2) == a                     # the opener drew from no renderer rng
    kinds = {O.Opener('fluid', s).kind for s in range(60)}
    assert kinds == set(O.menu('fluid'))                                  # every option gets drawn


def frame_like():
    rng = np.random.default_rng(3)
    f = (rng.random((1920 // 4, 1080 // 4, 3)) * 200 + 20).astype(np.uint8)
    import cv2
    return cv2.resize(f, (1080, 1920), interpolation=cv2.INTER_NEAREST)


@pytest.mark.parametrize('style', sorted(set(__import__('opener').MENU)))
def test_every_opener_moves_by_frame_3_and_is_over_by_1_2_s(monkeypatch, style):
    f = frame_like()
    for kind in sorted(set(__import__('opener').MENU[style]) - {'none'} - NATIVE):
        O, _ = fresh(monkeypatch, '{"opener": "%s"}' % kind)
        op = O.Opener(style, 1, scene='sorts', count=1234, what='things', name='x.mp4', film='f')
        assert op.kind == kind
        a0, a3 = op(f, 0), op(f, 3)
        assert a0.shape == f.shape and a0.dtype == np.uint8
        assert (a0 != a3).any(axis=-1).sum() > 300, (style, kind)                          # something moved by frame 3
        assert a0.mean() > 0.5 * f.mean(), (style, kind)                                    # frame 0 is still the picture (a cover)
        assert op.max_f <= round(O.MAX_S * 30) == 36
        for i in (op.max_f, op.max_f + 5, 300):
            assert op(f, i) is f, (style, kind, i)                                          # untouched from 1.2 s on


def test_no_engagement_bait_in_opener_words(monkeypatch):
    O, _ = fresh(monkeypatch)
    words = repr(O.STYLE).lower() + open(os.path.join(REPO, 'studio', 'opener.py')).read().split('class Opener')[1].split('def wrap')[0].lower()
    for bad in ('watch till', 'wait for it', 'comment', 'tag a', 'follow for', 'like if', 'part 2'):
        assert bad not in re.sub(r'#.*', '', words), bad


def test_every_style_with_openers_is_wired_into_its_renderer():
    import opener
    src = open(os.path.join(REPO, 'studio', 'nightly.py')).read()
    scripts = dict(re.findall(r"'(\w+)': '(\w+_video\.py)'", src)) | dict(re.findall(r"\[\'(\w+)\'\] = '(\w+_video\.py)'", src))
    for style in opener.MENU:
        if style in ('race', 'tests8'):
            path = os.path.join(REPO, 'studio', 'mathviz', 'kit.py')       # race_video / tests8_video render through kit.render
        else:
            path = os.path.join(REPO, 'studio', scripts[style])
        assert 'opener' in open(path).read(), (style, path)
