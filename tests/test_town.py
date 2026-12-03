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
    assert len(bank) >= 30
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
    assert T.HOOK_MIN * T.FPS <= v.steps[0] <= 1.2 * T.FPS                    # the rule is acted out from the opening second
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
    v = T.Video.__new__(T.Video); v.story = T.stories()['drop']; v.name = 'drop'; v.st = v.story; v.steps = [70, 140]; v.payoff = 300; v.voice = 'off'; v.voices = []
    rec = v.record()
    assert rec['plan']['caption'] == v.story['premise'] and rec['plan']['engine'] == 'town'


def test_nightly_never_gives_a_story_the_six_second_loop():
    from tests.test_nightly import N
    assert N['cuts_for']('lowpoly') == ['tight']
    with open(os.path.join(REPO, 'studio', 'nightly.py')) as fh:
        assert re.search(r"^VISUAL\['lowpoly'\] = 'town_video.py'", fh.read(), re.M)


def test_sound_design_lands_on_the_events():
    """studio/lowpoly/sfx.py: a whoosh peaks on each cut, a thud on each landing, nothing where nothing happens, and the
    song is ducked only around the sounds."""
    sys.path.insert(0, os.path.join(REPO, 'studio', 'lowpoly'))
    import numpy as np
    import sfx
    fps, n = 30, sfx.SR * 6
    fx, env = sfx.track(dict(rule='flood', cuts=[60], labels=[30, 120], steps=[30, 120], hits=[90], pops=[], payoff=150), fps, n, seed=1)
    a = np.abs(fx[:, 0]); win = lambda f: a[int((f / fps - 0.05) * sfx.SR):int((f / fps + 0.12) * sfx.SR)].max()
    assert np.isfinite(fx).all() and fx.shape == (n, 2)
    assert win(60) > 0.1 and win(90) > 0.1 and win(30) > 0.1                   # cut, landing, label + splash
    assert a[int(0.0 * sfx.SR):int(0.8 * sfx.SR)].max() < 1e-3                  # silence before the first event
    assert env.max() <= 1.0 and env[int(0.5 * sfx.SR)] < 0.05
    fx2, _ = sfx.track(dict(rule='flood', cuts=[60], labels=[30, 120], steps=[30, 120], hits=[90], pops=[], payoff=150), fps, n, seed=1)
    assert np.array_equal(fx, fx2)                                              # seeded: the same video, the same sound


def test_labels_and_whips_reach_the_sound_and_the_picture():
    v = T.Video.__new__(T.Video); v.steps = [12, 90]; v.payoff = 300; v.events = dict(cuts=[90, 300], whips=[[90, 1], [300, -1]], hits=[100])
    ev = v.sound_events()
    assert ev['labels'] == [12, 90, 300] and ev['hits'] == [100]
    import numpy as np
    img = np.zeros((40, 60, 3), np.float32); img[:, 30] = 255
    assert not np.array_equal(v.whip(90, img), img) and np.array_equal(v.whip(97, img), img)


def test_say_lines_match_their_steps_and_labels_read_aloud():
    for name, s in T.stories().items():
        if s.get('say'): assert len(s['say']) == len(s['steps']), name
    v = T.Video.__new__(T.Video)
    v.st = dict(steps=['0:10', 'x5', '"i\'m not mad"', 'mom: 1'])
    assert v.step_lines() == ['', '5 times', "i'm not mad", 'mom, 1']           # clock times are not read; quotes dropped
    v.st = T.keep_steps(T.stories()['carsrain'], 2)
    assert v.step_lines() == ['ten seconds in', 'one minute']                      # say: is thinned with the steps


def test_the_voice_is_always_on_and_step_lines_fit_between_steps(tmp_path, monkeypatch):
    import voice
    calls = []
    def speak(text, voice=None, speed=1.0, out_wav=None, tail=0.25):
        calls.append(text); return out_wav, len(text) * 0.06 / speed, []
    monkeypatch.setattr(voice, 'speak', speak)
    v = T.Video.__new__(T.Video); v.vdir = str(tmp_path)
    v.st = T.stories()['shower']; v.steps = [20, 100, 190, 280]; v.payoff = 370
    v.voices = [('p.wav', 0.1, 2.6), ('q.wav', 12.4, 1.5)]
    v.speak_steps()
    spoken = v.voices[2:]
    assert spoken and all(o >= 0.1 + 2.6 for _w, o, _d in spoken)                  # never over the premise
    nxt = v.steps[1:] + [v.payoff]
    for _w, o, d in spoken:
        k = max(j for j, f in enumerate(v.steps) if f / T.FPS <= o)
        assert o + d <= nxt[k] / T.FPS                                             # finished before the next step lands
    src = open(os.path.join(REPO, 'studio', 'town_video.py')).read()
    assert "K.pick('voice', ['on'], r)" in src


def test_effects_duck_under_the_voice():
    sys.path.insert(0, os.path.join(REPO, 'studio', 'lowpoly'))
    import sfx
    m = sfx.voice_mask(sfx.SR * 3, [(1.0, 2.0)])
    assert m[int(1.5 * sfx.SR)] == 1.0 and m[int(0.5 * sfx.SR)] == 0.0 and 0 < m[int(2.1 * sfx.SR)] < 1
