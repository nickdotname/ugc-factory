"""studio/town_video.py (@what.if.town, 2026-12-01 rebuild): the story bank is well formed and true to itself, steps land
on beats with room for the hook and the payoff, a short clip keeps a story's first and last steps, and the post's caption
opens on the premise. Blender is not needed: the picture is studio/lowpoly/town.py's, run only in the studio job."""

import pytest

pytest.importorskip("numpy")              # the studio's own packages (studio/requirements.txt); the posting-core CI job has none

import os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))
T = pytest.importorskip("town_video")

PROPS = {'coin', 'cash', 'vinyl', 'speaker', 'guitar', 'phone', 'headphones', 'box'}
RULES = {'grow': {'car', 'person', 'tree', 'house', 'speaker', 'phone', 'guitar', 'headphones', 'label'},
         'clone': {'person', 'crowd', 'car'}, 'rain': {'car', 'house', 'tree', 'person', 'gear'} | PROPS,
         'float': {None}, 'flood': {None}, 'snow': {None}, 'stack': {None, 'house', 'speaker', 'box', 'vinyl'}, 'vanish': {None},
         'counter': {None, 'coin', 'cash', 'phone', 'vinyl', 'none'}}
KINDS = {'people', 'cars', 'trees', 'houses'}
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow for|share this|link in bio|follow me|save this)\b", re.I)
NUM = re.compile(r'(?<![\w:.,])(\d[\d,]*)(?![\w:])')


def test_every_story_is_well_formed():
    bank = T.stories()
    assert len(bank) >= 30
    for name, s in bank.items():
        assert s['rule'] in RULES and s.get('subject') in RULES[s['rule']], name
        assert s['premise'].startswith('what if '), name                        # the cover asks the question
        assert 3 <= len(s['steps']) <= 5 and len(s['values']) == len(s['steps']) + 1, name
        assert s['payoff'] and not BAIT.search(' '.join([s['premise'], s['payoff'], s.get('say_payoff', '')] + s['steps'])), name
        assert s.get('flip') in (None, 'shrink', 'gone') and s.get('set') in (None, 'studio'), name
        assert s.get('pose') in (None, 'slump', 'cheer', 'shock'), name
        assert ('board' in s) == (s['rule'] == 'counter') and ('end' not in s or s['rule'] == 'counter'), name
        if s['rule'] in ('float', 'vanish'):
            assert s['values'][0] is None and set(s['values'][1:]) <= KINDS and len(set(s['values'][1:])) == len(s['steps']), name
        else:
            assert all(b >= a for a, b in zip(s['values'], s['values'][1:])), name     # every step makes it more so


def test_the_bank_is_about_making_and_marketing_music():
    """2026-12-06 Dylan: the page is music marketing and producing jokes; the general stories are retired, not deleted."""
    words = re.compile(r"stream|song|mix|beat|label|record|gig|producer|plugin|gear|guitar|speaker|master|follower|reverb|"
                       r"demo|sample|stems|pre-save|snippet|collab|drum|show|algorithm|client|gravity|exposure|play for free|ghost producer|tweak", re.I)
    for name, s in T.stories().items():
        assert words.search(s['premise']), name
    old = T.stories(T.RETIRED)
    assert len(old) >= 30 and 'honk' in old and 'honk' not in T.stories()
    assert os.path.basename(T.STORIES) == 'whatif.txt'


def test_counts_in_labels_match_what_is_shown():
    """A label that names a count says the count the picture shows (the clone/rain/stack value after that step; a ghost
    story shows you plus the ghosts)."""
    for name, s in T.stories().items():
        if s['rule'] not in ('clone', 'rain', 'stack', 'snow'): continue
        for label, v in zip(s['steps'], s['values'][1:]):
            nums = [float(x.replace(',', '')) for x in NUM.findall(label)]
            if nums: assert nums[-1] + (1 if name == 'ghost' else 0) == v, (name, label, v)


def test_money_on_screen_is_true():
    """Streaming pays the rights holder about $0.003-0.005 a stream (TuneCore 2026: $4.37 per 1,000); under 1,000 streams in
    12 months the biggest service pays nothing (its rule since April 2024). Every on-screen dollar follows from that."""
    bank = T.stories()
    s = bank['perstream']
    for label, dollars in zip(s['steps'], s['values'][1:]):
        n = float(label.split()[0].replace(',', '')) * (1e6 if 'million' in label else 1)
        assert 0.003 <= dollars / n <= 0.005, (label, dollars)
    assert s['end'].startswith('$%d' % (s['values'][-1] / 5)) and '$%d' % (s['values'][-1] / 5) in s['payoff']
    m = bank['minimum']
    assert m['values'][-1] < 1000 and m['end'].startswith('$0.00') and '1,000' in m['payoff']
    e = bank['ego']
    assert '10,000' in e['steps'][-1] and 0.003 <= 40 / 10000 <= 0.005 and '$40' in e['payoff']


def test_boards_format_their_numbers():
    import importlib.util
    v = T.stories()['perstream']; main, _, sub = v['board'].partition('|')
    assert main.strip().format(v=4000.0) == '$4,000' and sub.strip() == 'earned'
    assert T.stories()['bought']['board'].split('|')[0].strip().format(v=75000.4) == '75,000'


def test_keep_steps_keeps_first_and_last_and_their_values():
    s = T.stories()['cartest']
    k2 = T.keep_steps(s, 2)
    assert k2['steps'] == [s['steps'][0], s['steps'][-1]] and k2['values'] == [s['values'][0], s['values'][1], s['values'][-1]]
    k3 = T.keep_steps(s, 3)
    assert len(k3['steps']) == 3 and k3['steps'][0] == s['steps'][0] and k3['steps'][-1] == s['steps'][-1]
    assert len(k3['values']) == 4 and k3['values'][-1] == s['values'][-1]
    assert T.keep_steps(s, 9) == s


def _plan(n, spb_frames, story='cartest', voices=None):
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
    v.st = T.keep_steps(T.stories()['perstream'], 2)
    assert v.step_lines() == ['four dollars', 'four thousand dollars']             # say: is thinned with the steps


def test_the_voice_is_always_on_and_step_lines_fit_between_steps(tmp_path, monkeypatch):
    import voice
    calls = []
    def speak(text, voice=None, speed=1.0, out_wav=None, tail=0.25):
        calls.append(text); return out_wav, len(text) * 0.06 / speed, []
    monkeypatch.setattr(voice, 'speak', speak)
    v = T.Video.__new__(T.Video); v.vdir = str(tmp_path)
    v.st = T.stories()['reverb']; v.steps = [20, 100, 190, 280]; v.payoff = 370
    v.voices = [('p.wav', 0.1, 2.6), ('q.wav', 12.4, 1.5)]
    v.speak_steps()
    spoken = v.voices[2:]
    assert spoken and all(o >= 0.1 + 2.6 for _w, o, _d in spoken)                  # never over the premise
    nxt = v.steps[1:] + [v.payoff]
    for _w, o, d in spoken:
        k = max(j for j, f in enumerate(v.steps) if f / T.FPS <= o)
        limit = nxt[k] / T.FPS - (T.HUSH if k == len(v.steps) - 1 else 0)
        assert o + d <= limit + 1e-6                                               # finished before the next step (or the hush)
    src = open(os.path.join(REPO, 'studio', 'town_video.py')).read()
    assert "K.pick('voice', ['on'], r)" in src


def test_effects_duck_under_the_voice():
    sys.path.insert(0, os.path.join(REPO, 'studio', 'lowpoly'))
    import sfx
    m = sfx.voice_mask(sfx.SR * 3, [(1.0, 2.0)])
    assert m[int(1.5 * sfx.SR)] == 1.0 and m[int(0.5 * sfx.SR)] == 0.0 and 0 < m[int(2.1 * sfx.SR)] < 1


def test_the_hush_before_the_payoff():
    """0.4 s before the payoff the song drops out (a record scratch) and the step label clears; the payoff lands after."""
    sys.path.insert(0, os.path.join(REPO, 'studio', 'lowpoly'))
    import sfx
    g = sfx.hush_gain(sfx.SR * 6, (4.6, 5.0))
    assert g[int(4.8 * sfx.SR)] < 0.05 and g[int(5.05 * sfx.SR)] == 1.0 and g[int(4.0 * sfx.SR)] == 1.0
    fx, _ = sfx.track(dict(rule='counter', cuts=[], labels=[], steps=[30], hits=[40], pops=[], payoff=150, hit_kind='coin',
                           flip='shrink', hush=(4.6, 5.0)), 30, sfx.SR * 6, seed=2)
    a = abs(fx[:, 0])
    assert a[int(4.6 * sfx.SR):int(4.9 * sfx.SR)].max() > 0.1                        # the scratch
    assert a[int(5.05 * sfx.SR):int(5.6 * sfx.SR)].max() > 0.1                        # the boom and the deflating whistle
    src = open(os.path.join(REPO, 'studio', 'town_video.py')).read()
    assert 'hush=(self.payoff / FPS - HUSH, self.payoff / FPS)' in src and 0.25 <= T.HUSH <= 0.6


def _drawable(intro):
    """A minimal Video, enough to call words(): no Blender, no audio, no voice."""
    import numpy as np
    v = T.Video.__new__(T.Video)
    v.story = T.stories()['exposure']; v.name = 'exposure'; v.st = v.story
    v.light = 'dusk'
    v.intro = intro; v.intro_end = int(1.0 * T.FPS) if intro == 'town' else 0
    v.steps = [8, 100, 186, 255]; v.payoff = 341
    v.f_prem = T.font('Montserrat-ExtraBold.ttf', 66); v.f_label = T.font('Montserrat-ExtraBold.ttf', 92)
    v.f_pay = T.font('Montserrat-ExtraBold.ttf', 70); v.f_intro = T.font('Montserrat-ExtraBold.ttf', 104)
    v.f_credit = v.f_prem
    v.prem_rows = T.wrap(v.story['premise'].lower(), v.f_prem, T.W - 180)
    v.pay_rows = T.wrap(v.story['payoff'].lower(), v.f_pay, T.W - 220)
    v.credit = '♪ x — close quarters'
    return v


def _bright(frame, y0, y1):
    import numpy as np
    return int((frame[y0:y1].max(axis=2) > 170).sum())


def test_in_this_town_intro_cold_opens_then_reveals_the_premise():
    """intro=town opens on the 'in this town…' card with the premise hidden, then the premise takes the top and the
    card is gone by intro_end; the step pills wait out the cold open. intro=none leaves the premise up from frame 0."""
    import numpy as np
    bg = np.zeros((T.H, T.W, 3), np.uint8)
    top, card = (T.SAFE_TOP, T.SAFE_TOP + 300), (860, 1020)

    v = _drawable('town')
    f0 = v.words(0, __import__('PIL.Image', fromlist=['Image']).fromarray(bg.copy()))
    assert _bright(f0, *card) > 500 and _bright(f0, *top) < 50          # the card is up, the premise is not
    assert _bright(f0, 1180, 1360) < 50                                  # no step pill during the cold open
    fe = v.words(v.intro_end, __import__('PIL.Image', fromlist=['Image']).fromarray(bg.copy()))
    assert _bright(fe, *top) > 500 and _bright(fe, *card) < 50          # the premise has the top, the card is gone

    n = _drawable('none')
    assert n.intro_end == 0
    g0 = n.words(0, __import__('PIL.Image', fromlist=['Image']).fromarray(bg.copy()))
    assert _bright(g0, *top) > 500 and _bright(g0, *card) < 50          # premise up from frame 0, no cold-open card
