"""studio/town_video.py (@what.if.town, 2026-12-01 rebuild): the story bank is well formed and true to itself, steps land
on beats with room for the hook and the payoff, a short clip keeps a story's first and last steps, and the post's caption
opens on the premise. Blender is not needed: the picture is studio/lowpoly/town.py's, run only in the studio job."""

import pytest

pytest.importorskip("numpy")              # the studio's own packages (studio/requirements.txt); the posting-core CI job has none

import os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))
T = pytest.importorskip("town_video")

RULES = {'grow': {'car', 'person', 'tree', 'house'}, 'clone': {'person', 'car'}, 'rain': {'car', 'house', 'tree', 'person'},
         'float': {None}, 'flood': {None}, 'snow': {None}, 'stack': {None}, 'vanish': {None}}
KINDS = {'people', 'cars', 'trees', 'houses'}
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow for|share this|link in bio)\b", re.I)


def test_every_story_is_well_formed():
    bank = T.stories()
    assert len(bank) >= 20
    for name, s in bank.items():
        assert s['rule'] in RULES and s.get('subject') in RULES[s['rule']], name
        assert s['premise'].startswith('what if '), name                        # the cover asks the question
        assert 3 <= len(s['steps']) <= 5 and len(s['values']) == len(s['steps']) + 1, name
        assert s['payoff'] and not BAIT.search(s['premise'] + ' ' + s['payoff'] + ' ' + ' '.join(s['steps'])), name
        if s['rule'] in ('float', 'vanish'):
            assert s['values'][0] is None and set(s['values'][1:]) <= KINDS and len(set(s['values'][1:])) == len(s['steps']), name
        else:
            assert all(b >= a for a, b in zip(s['values'], s['values'][1:])), name     # every step makes it more so


def test_counts_in_labels_match_what_is_shown():
    """A label that names a count says the count the picture shows (the clone/rain/stack value after that step)."""
    for name, s in T.stories().items():
        if s['rule'] not in ('clone', 'rain', 'stack', 'snow'): continue
        for label, v in zip(s['steps'], s['values'][1:]):
            nums = [float(x) for x in re.findall(r'(?<![:\d])(\d+(?:\.\d+)?)(?![:\d])', label)]
            if s['rule'] == 'snow' and nums: assert nums[-1] == v, (name, label, v)
            elif name in ('nights', 'parking') and nums: assert nums[-1] == v, (name, label, v)
            elif name == 'upward' and nums: assert nums[0] == v, (name, label, v)


def test_keep_steps_keeps_first_and_last_and_their_values():
    s = T.stories()['honk']
    k2 = T.keep_steps(s, 2)
    assert k2['steps'] == [s['steps'][0], s['steps'][-1]] and k2['values'] == [s['values'][0], s['values'][1], s['values'][-1]]
    k3 = T.keep_steps(s, 3)
    assert len(k3['steps']) == 3 and k3['steps'][0] == s['steps'][0] and k3['steps'][-1] == s['steps'][-1]
    assert len(k3['values']) == 4 and k3['values'][-1] == s['values'][-1]
    assert T.keep_steps(s, 9) == s


def _plan(n, spb_frames, story='honk', voices=None):
    v = T.Video.__new__(T.Video)
    v.n = n; v.beats = [(b, f) for b, f in enumerate(range(4, n, spb_frames))]; v.story = T.stories()[story]; v.name = story
    v.voices = voices or []
    v.plan_steps(T.HOOK_MIN)
    return v


@pytest.mark.parametrize('n,spb', [(300, 15), (450, 17), (540, 14), (330, 21)])
def test_steps_land_on_beats_with_room_for_hook_and_payoff(n, spb):
    v = _plan(n, spb)
    beats = {f for _b, f in v.beats}
    assert v.steps and all(f in beats for f in v.steps) and v.payoff in beats
    assert v.steps[0] >= T.HOOK_MIN * T.FPS                                   # the premise has the screen to itself first
    assert n - v.payoff >= T.PAYOFF_MIN * T.FPS - 1                           # the payoff is held
    gaps = [b - a for a, b in zip(v.steps + [v.payoff], (v.steps + [v.payoff])[1:])]
    assert min(gaps) >= int(T.STEP_MIN * T.FPS * 0.8)
    assert len(v.st['steps']) == len(v.steps) and len(v.st['values']) == len(v.steps) + 1
    assert v.st['steps'][-1] == v.story['steps'][-1]                         # a short clip still reaches the last step


def test_a_ten_second_clip_still_tells_the_story():
    v = _plan(300, 15)
    assert len(v.steps) >= 3


def test_caption_opens_on_the_premise():
    """src/cli.py puts plan.caption first for TEXT_CARD_STYLES; the town page's premise is its card."""
    from src import cli
    assert 'lowpoly' in cli.TEXT_CARD_STYLES
    v = T.Video.__new__(T.Video); v.story = T.stories()['drop']; v.name = 'drop'; v.st = v.story; v.steps = [70, 140]; v.payoff = 300
    rec = v.record()
    assert rec['plan']['caption'] == v.story['premise'] and rec['plan']['engine'] == 'town'


def test_nightly_never_gives_a_story_the_six_second_loop():
    from tests.test_nightly import N
    assert N['cuts_for']('lowpoly') == ['tight']
    with open(os.path.join(REPO, 'studio', 'nightly.py')) as fh:
        assert re.search(r"^VISUAL\['lowpoly'\] = 'town_video.py'", fh.read(), re.M)
