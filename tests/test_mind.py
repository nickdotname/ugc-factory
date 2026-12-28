"""Style `mind` (@psychedelic.station): the scripts (studio/mind/scripts.py), the renderer's timing and knobs
(studio/mind_video.py), the shared sims kit (build_mind.py), and the drug kind's word rules: education only, so no dose,
amount, way to get or prepare anything, and no "try it"."""
import os, random, re, sys
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'studio'))
from mind import scripts as S  # noqa: E402

SIMS = Path(ROOT) / 'studio' / 'animkit' / 'skills' / 'sims'
BANKS = Path(ROOT) / 'campaigns' / 'psy_station' / 'captions'
SCENES = {'room', 'brain', 'receptor', 'molecule', 'meters', 'stat', 'eeg', 'notes', 'popout', 'magnets', 'layout', 'pattern', 'end', 'enzyme', 'twist', 'stamp'}
SCIENCE = {'brain', 'receptor', 'molecule', 'meters', 'eeg', 'magnets', 'layout', 'pattern', 'enzyme', 'twist', 'stamp'}      # always a claim: always a source
STORY_STATS = {'?', 'FEELING ≠ FACT', '1846 → NOW', 'SOLVED', 'MOSTLY SOLVED', 'IDEA, NOT FACT'}                                               # stat cards that are a question or a turn, not a claim
PLACES = {'couch', 'bedroom', 'desk', 'kitchen', 'street', 'ward'}
ACTS = {'sit', 'stand', 'lie', 'wake', 'walk', 'talk', 'read', 'laptop', 'phone', 'panic', 'comfort', 'wave', 'fly', 'jerk', 'flinch', 'think', 'sneeze'}
FX = {'colour', 'letters', 'notes', 'zzz', 'figure', 'shapes', 'tetris', 'trail', 'breathe', 'dim', 'blur', 'pulse', 'glow', 'voice', 'fade', 'fireflies', 'snow'}
REGIONS = {'visual', 'prefrontal', 'dlpfc', 'mpfc', 'temporal', 'fusiform', 'amygdala', 'striatum', 'broca', 'touch', 'brainstem', 'rhinal', 'dmn', 'all'}
MOLS = {'serotonin', 'psilocin', 'psilocybin', 'dmt', 'dopamine', 'caffeine', 'propofol', 'melatonin', 'propanethial', 'allicin', 'catechol', 'quinone', 'capsaicin', 'luciferin', 'mescaline', 'ketamine'}
# The drug kind's hard rules (and the network's: no engagement bait) as words that must never appear in its scripts or captions.
DRUG_BANNED = re.compile(r"\b(doses?|dosage|dosing|microdos\w*|mg|milligrams?|micrograms?|µg|ug|grams?|tabs?|hits?|gummies|buy\w*|bought|order\w*|dealers?|"
                         r"vendors?|plugs?|dark ?web|darknet|grow\w*|spores?|forag\w*|pick\w*|brew\w*|tea|recipe|price|cheap|how much|how to|where to|"
                         r"try\w*|take (it|some|one)|safe(ly)? to take|legal (high|alternative)|test kits?)\b", re.I)
BAIT = re.compile(r"\b(comment|tag (a|your)|follow|link in bio|save this|like (this|if))\b", re.I)


def texts(beat):
    out = list(beat['cap']) + [beat.get(k) or '' for k in ('big', 'sub', 'label', 'src')] + list(beat.get('text') or [])
    out += [b[0] for b in beat.get('bars') or []]
    return [str(x) for x in out if x]


def test_topics_and_kinds():
    assert set(S.KINDS) == {'mind', 'drug', 'mystery'} and S.KINDS[:2] == ('mind', 'drug')
    assert all(t['kind'] in S.KINDS for t in S.TOPICS.values())
    assert len(S.of_kind('mind')) >= 14 and len(S.of_kind('drug')) >= 6 and len(S.of_kind('mystery')) >= 6
    trippy = [n for n, t in S.TOPICS.items() if t.get('trippy')]
    assert len(trippy) >= 6 and all(S.TOPICS[n]['kind'] == 'mind' for n in trippy)
    assert {'lsd', 'psilocybin', 'dmt', 'mescaline', 'ketamine', 'patterns'} <= set(S.of_kind('drug'))
    for name, t in S.TOPICS.items():
        assert t.get('next') in S.TOPICS and t['next'] != name, name
        assert re.fullmatch(r'#[0-9a-f]{6}', t['accent']), name


@pytest.mark.parametrize('name', sorted(S.TOPICS))
def test_script_shape(name):
    T = S.TOPICS[name]; beats = T['beats']
    assert 22 <= len(beats) <= 32, (name, len(beats))
    assert beats[0].get('title') and beats[0]['clock'], name                   # the hook, with the day's first time
    if T['kind'] in ('mind', 'drug'): assert beats[0]['cap'][1].endswith('?'), (name, beats[0]['cap'])   # 2026-12-21: the hook is a heavy question
    assert beats[-1]['scene'] == 'end' and all(b['scene'] != 'end' for b in beats[:-1])
    clocks = [b['clock'] for b in beats if b['clock']]
    assert len(set(clocks)) >= 4, (name, clocks)                               # the story moves through the day
    rooms = [b for b in beats if b['scene'] == 'room']
    assert len(rooms) >= 6 and len(beats) - len(rooms) >= 8, name             # characters and science, cut together
    for b in beats:
        assert b['scene'] in SCENES, (name, b['scene'])
        l1, l2 = b['cap']
        assert l1.strip() and l2.strip() and len(l1) <= 30 and len(l2) <= 30, (name, b['cap'])
        if b['scene'] == 'room':
            assert b.get('place') in PLACES and b.get('act') in ACTS and b.get('who') in ('red', 'blue', 'both'), (name, b['cap'])
            assert set(b.get('fx') or []) <= FX, (name, b.get('fx'))
            assert b.get('cam', 'wide') in ('wide', 'close', 'face')
        if b['scene'] == 'brain': assert b.get('region') in REGIONS, (name, b.get('region'))
        if b['scene'] == 'molecule': assert set(re.split(r'[>|]', b['mol'])) <= MOLS, (name, b['mol'])
        if b['scene'] == 'enzyme': assert (not b.get('mol') or b['mol'] in MOLS) and (not b.get('make') or b['make'] in MOLS), (name, b['cap'])
        if b['scene'] in ('twist', 'stamp'): assert b.get('big'), (name, b['cap'])
        if b['scene'] == 'meters': assert all(0 <= x <= 1 and 0 <= y <= 1 for _, x, y in b['bars'])
        if b['scene'] in SCIENCE or (b['scene'] == 'stat' and b.get('big') not in STORY_STATS) or (b['scene'] == 'popout' and b.get('mode') == 'colour'):
            assert b.get('src'), ('a claim with no source chip', name, b['cap'])
        if b.get('src'): assert len(b['src']) <= 48 and b['src'] == b['src'].upper(), (name, b['src'])


@pytest.mark.parametrize('name', S.of_kind('drug'))
def test_drug_scripts_have_no_dose_amount_or_acquisition_words(name):
    for b in S.TOPICS[name]['beats']:
        for x in texts(b):
            assert not DRUG_BANNED.search(x), (name, x)
    words = ' '.join(x for b in S.TOPICS[name]['beats'] for x in texts(b)).lower()
    for risk in ('psychosis', 'illegal'):                                       # the real risks are always in
        assert risk in words, (name, risk)


@pytest.mark.parametrize('name', S.of_kind('drug'))
def test_drug_caption_banks_are_clean(name):
    text = (BANKS / ('mind-%s.txt' % name)).read_text(encoding='utf-8')
    assert not DRUG_BANNED.search(text.replace('{name}', '')), name


def test_caption_banks():
    for stem in ['mind'] + ['mind-%s' % n for n in S.TOPICS]:
        text = (BANKS / (stem + '.txt')).read_text(encoding='utf-8')
        recs = [r.strip() for r in text.split('\n---\n') if r.strip()]
        assert len(recs) >= 3, stem
        for r in recs:
            lines = r.splitlines()
            assert len(lines) == 2 and lines[1].startswith('🎧 {name} – @close__quarters'), (stem, r)
            assert not BAIT.search(r), (stem, r)


def test_plan_lengths():
    mv = pytest.importorskip('mind_video')
    grid = [round(0.5 * k, 3) for k in range(600)]                              # 120 bpm
    for name in S.TOPICS:
        sp = mv.spec_for(name, 'calm', grid, 20.0)
        durs = [b['t1'] - b['t0'] for b in sp['beats']]
        assert all(1.8 <= d <= 4.4 for d in durs), (name, durs)
        assert 70 <= sp['dur'] <= 89, (name, sp['dur'])                         # Instagram's ceiling here is 90 s
        assert sp['beats'][-1]['t1'] == pytest.approx(sp['dur'])
        assert all(b['clock'] for b in sp['beats'])                            # the clock carries forward
        assert sp['kind'] == S.TOPICS[name]['kind'] and sp['series'].endswith('PART %d' % (1 + [n for n in S.TOPICS if S.TOPICS[n]['kind'] == sp['kind']].index(name)))


def test_kind_share_and_dice(monkeypatch):
    mv = pytest.importorskip('mind_video')
    K = mv.K
    monkeypatch.setattr(K, 'FORCED', {}); monkeypatch.setattr(K, 'EXCLUDE', {}); monkeypatch.setattr(K, 'DICE', {})
    kinds = [mv.choose(random.Random(s))[0] for s in range(800)]
    share = kinds.count('drug') / len(kinds)
    assert 0.33 < share < 0.47, share                                          # mind 2 : drug 2 : mystery 1 (2026-12-20)
    assert 0.13 < kinds.count('mystery') / len(kinds) < 0.27
    minds = [t for s in range(3000) for k, t, _ in [mv.choose(random.Random(s))] if k == 'mind']
    trippy = sum(S.TOPICS[t].get('trippy', False) for t in minds) / len(minds)
    n_t = sum(1 for n in S.of_kind('mind') if S.TOPICS[n].get('trippy')); n_o = len(S.of_kind('mind')) - n_t
    want = 2 * n_t / (2 * n_t + n_o)                                           # trippy topics weighted x2
    assert abs(trippy - want) < 0.07, (trippy, want)
    for s in range(200):
        kind, topic, _ = mv.choose(random.Random(s))
        assert S.TOPICS[topic]['kind'] == kind
    monkeypatch.setattr(K, 'DICE', {'kind': {'mind': 1, 'drug': 0, 'mystery': 0}})   # nightly.yaml dice: 0 turns a kind off
    assert all(mv.choose(random.Random(s))[0] == 'mind' for s in range(300))
    monkeypatch.setattr(K, 'FORCED', {'kind': 'drug', 'topic': 'lsd'})        # even when forced
    kind, topic, _ = mv.choose(random.Random(3))
    assert kind == 'mind' and S.TOPICS[topic]['kind'] == 'mind'
    monkeypatch.setattr(K, 'DICE', {}); monkeypatch.setattr(K, 'FORCED', {'kind': 'mind', 'topic': 'psilocybin'})   # a topic of the other kind is redrawn
    kind, topic, _ = mv.choose(random.Random(4))
    assert kind == 'mind' and S.TOPICS[topic]['kind'] == 'mind'


def test_fit_px():
    pytest.importorskip('PIL')
    mv = pytest.importorskip('mind_video')
    short, long_ = mv.fit_px('hi', 900, 74), mv.fit_px('a very very long caption line', 900, 74, 30)
    assert short == 74 and long_ < 74


def test_page_shares_the_sims_kit(tmp_path):
    sys.path.insert(0, str(SIMS)); sys.path.insert(0, str(SIMS.parent.parent / 'kit'))
    bm = pytest.importorskip('build_mind')
    kit = bm.kit()
    assert 'function makeSim' in kit and 'function gameCam' in kit and 'end of the STYLE KIT' in kit
    html = (SIMS / 'mind.html').read_text(encoding='utf-8')
    assert html.count('/*@@SIMS_KIT@@*/') == 1 and 'function makeSim' not in html       # shared, not copied
    page = bm.page(tmp_path).read_text(encoding='utf-8')
    assert 'function makeSim' in page and '/*@@SIMS_KIT@@*/' not in page and '__SPEC__' in page
    for scene in SCENES - {'room'}:
        assert "'%s'" % scene in html, scene                                     # every scene has its drawing
    assert "SPEC.look === 'stick'" in html and 'function skDrawRoom' in html and 'function skFigure' in html   # the stick look
    for m in MOLS: assert re.search(r'\b%s: \{ a:' % m, html), m                  # every molecule has its structure
    for f in FX: assert f in html, f


def test_registered():
    nightly = (Path(ROOT) / 'studio' / 'nightly.py').read_text(encoding='utf-8')
    import re
    line = lambda n: re.search(r'^%s = \{[^\n]*' % n, nightly, re.M).group(0)
    assert "VISUAL['mind'] = 'mind_video.py'" in nightly and "'mind'" in line('WHOLE')
    assert "'mind'" in line('OWN_CREDIT') and "'mind': 'topic'" in line('SUBJECT')
    yml = pytest.importorskip('yaml')
    cfg = yml.safe_load((Path(ROOT) / 'studio' / 'nightly.yaml').read_text(encoding='utf-8'))
    t = [x for x in cfg['targets'] if x.get('style') == 'mind']
    assert len(t) == 1 and t[0]['campaign'] == 'psy_station' and not t[0].get('paused') and t[0]['per_night'] == 0   # live 2026-12-20, off 2026-12-28 (median 133)
    assert t[0]['dice'] == {'kind': {'mind': 2, 'drug': 2, 'mystery': 1}, 'stage': {'cards': 1, 'room': 0}, 'look': {'stick': 1, 'sims': 0}}      # stick figures since 2026-12-23: half the page's posts without the two dolls; the room staging waits for Dylan's look at the sample
    assert 'mind' in (Path(ROOT) / '.github' / 'workflows' / 'studio.yml').read_text(encoding='utf-8').split('tripintro|memory|tubes|blox|onetake|lyricworld|')[1][:6]
    assert re.search(r"^SPEAKS = \{[^}]*'mind'", nightly, re.M)
    assert re.search(r'style: \(lowpoly\|tripintro\|blox\|mind[|)]', (Path(ROOT) / '.github' / 'workflows' / 'studio.yml').read_text(encoding='utf-8'))   # Kokoro is installed
    assert "'mind': ['topic', 'kind', 'pace', 'voice', 'look']" in (Path(ROOT) / 'scripts' / 'dash_data.py').read_text(encoding='utf-8')
    camp = yml.safe_load((Path(ROOT) / 'campaigns' / 'psy_station' / 'config.yaml').read_text(encoding='utf-8'))
    assert camp['selection']['style_quota'].get('mind') is None and camp['video']['max_duration_sec'] >= 89


def fake_speak(per_char):
    """Kokoro stand-in: a read lasts per_char seconds a character at speed 1.1, less when faster."""
    def speak(beats, speed):
        mv = pytest.importorskip('mind_video')
        return [('beat%d.wav' % i, round(len(mv.say_text(b)) * per_char * 1.1 / speed, 3)) for i, b in enumerate(beats)]
    return speak


@pytest.mark.parametrize('name', sorted(S.TOPICS))
def test_voiced_plan_keeps_every_read_whole(name):
    mv = pytest.importorskip('mind_video')
    grid = [round(0.5 * k, 3) for k in range(600)]
    got = mv.voiced(name, 'calm', grid, 20.0, 'Talk — Close Quarters', fake_speak(0.062))
    assert got, name
    sp, lines = got
    assert sp['dur'] <= mv.TOTAL[1] + 0.5 and len(lines) == len(sp['beats'])
    secs = fake_speak(0.062)(S.TOPICS[name]['beats'], sp['voice']['speed'])
    for (wav, at), b, (_, n) in zip(lines, sp['beats'], secs):
        assert at == pytest.approx(b['t0'] + mv.LEAD) and at + n <= b['t1'] - 0.1, (name, b['cap'], at, n, b['t1'])
    assert [b['cap'] for b in sp['beats']] == [b['cap'] for b in S.TOPICS[name]['beats']]           # captions unchanged


def test_voiced_reads_faster_then_gives_up():
    mv = pytest.importorskip('mind_video')
    grid = [round(0.5 * k, 3) for k in range(600)]
    sp, _ = mv.voiced('schizophrenia', 'calm', grid, 20.0, '', fake_speak(0.08))
    assert sp['voice']['speed'] > mv.SPEEDS[0]
    assert mv.voiced('schizophrenia', 'calm', grid, 20.0, '', fake_speak(0.2)) is None                # cannot fit: voice off

    def broken(beats, speed): raise RuntimeError('kokoro could not speak')
    assert mv.voiced('flow', 'calm', grid, 20.0, '', broken) is None                                   # no narrator: voice off


def test_voice_knob_and_say_text():
    mv = pytest.importorskip('mind_video')
    src = Path(mv.__file__).read_text(encoding='utf-8')
    assert "K.pick('voice', ['on', 'off'], rng)" in src and "K.CHOSEN['voice'] = 'off'" in src
    assert mv.say_text({'cap': ['It switches on', '5-HT2A receptors']}) == 'It switches on five H T two A receptors.'
    assert mv.say_text({'cap': ['Fast 40 Hz waves', 'show up in front']}) == 'Fast 40 hertz waves show up in front.'
    assert mv.say_text({'cap': ['"It\'s 1:30??"', 'Felt like 20 minutes']}) == "It's 1:30? Felt like 20 minutes."
    for t in S.TOPICS.values():
        for b in t['beats']:
            assert not re.search(r'[~→≠₂"]', mv.say_text(b)), mv.say_text(b)


# ---------------------------------------------------------------------------------------------- kind mystery, look stick
BLUING_BANNED = re.compile(r"\b(magic|shrooms?|trip\w*|high|psychedelic|eat\w*|edible|forag\w*|pick\w*|harvest\w*|identif\w*|species of|grow\w*|spores?|dose\w*)\b", re.I)


@pytest.mark.parametrize('name', S.of_kind('mystery'))
def test_mystery_shape(name):
    T = S.TOPICS[name]; beats = T['beats']
    assert T['question'].endswith('?') and T['question'] == T['question'].upper() and len(T['question']) <= 42
    assert len(T['steps']) == 3 and all(len(x) <= 14 for x in T['steps'])
    order = [(b.get('solve') or b.get('hyp')) for b in beats if b.get('solve') or b.get('hyp')]
    assert order == [1, 2, 3], (name, order)                                   # the steps resolve in order, each once
    scenes = [b['scene'] for b in beats]
    assert scenes.count('twist') >= 1 and scenes.count('stamp') >= 1, name    # a twist; an honest hypothesis stamp
    assert beats[-2]['scene'] == 'stat' and 'SOLVED' in beats[-2]['big'], name   # the case closes before the end card
    st = __import__('mind_video').step_states(T, [dict(b) for b in beats])
    assert st[0]['steps'] == ['?', '?', '?'] and '?' not in st[-1]['steps']


def test_mystery_molecules_snap():
    snaps = [n for n in S.of_kind('mystery') if any(b['scene'] == 'molecule' and b.get('snap') for b in S.TOPICS[n]['beats'])]
    assert len(snaps) >= 5, snaps                                               # the chemistry cases build their molecule with a snap


def test_mystery_is_not_drug_content():
    for name in S.of_kind('mystery'):
        for b in S.TOPICS[name]['beats']:
            for x in texts(b):
                assert not BAIT.search(x), (name, x)
                if name == 'bluing': assert not DRUG_BANNED.search(x) and not BLUING_BANNED.search(x), x   # chemistry of bluing only
    bank = (BANKS / 'mind-bluing.txt').read_text(encoding='utf-8').replace('{name}', '')
    assert not DRUG_BANNED.search(bank) and not BLUING_BANNED.search(bank)
    assert not (BANKS / 'mind-mystery.txt').exists()                           # src/cli.py BANK_KNOBS: kind before topic


def test_look_knob(monkeypatch):
    mv = pytest.importorskip('mind_video')
    src = Path(mv.__file__).read_text(encoding='utf-8')
    assert "K.pick('look', list(LOOKS), rng, weights=[2, 1])" in src and "look=look" in src and "sp['look'] = look" in src
    assert mv.LOOKS == ('sims', 'stick')
    monkeypatch.setattr(mv.K, 'FORCED', {}); monkeypatch.setattr(mv.K, 'DICE', {}); monkeypatch.setattr(mv.K, 'EXCLUDE', {})
    looks = [mv.K.pick('look', list(mv.LOOKS), random.Random(s), weights=[2, 1]) for s in range(900)]
    assert 0.25 < looks.count('stick') / len(looks) < 0.42
    sys.path.insert(0, str(SIMS)); sys.path.insert(0, str(SIMS.parent.parent / 'kit'))
    bm = pytest.importorskip('build_mind')
    assert {'look', 'question', 'steps'} <= set(bm.DEFAULTS)                   # anim.build keeps only known fields


def test_non_drug_topics_pass_the_drug_word_filter():
    """2026-12-20: the trippy no-drug topics and their caption banks stay clear of the drug kind's banned words: no doses,
    getting, preparing or trying anything."""
    for name, t in S.TOPICS.items():
        if t['kind'] == 'drug' or not t.get('trippy'): continue
        for b in t['beats']:
            for x in texts(b):
                assert not DRUG_BANNED.search(x), (name, x)
        bank = (BANKS / ('mind-%s.txt' % name)).read_text(encoding='utf-8').replace('{name}', '')
        assert not DRUG_BANNED.search(bank), name


def test_dmt_explains_mao_only_as_why_it_works():
    words = ' '.join(x for b in S.TOPICS['dmt']['beats'] for x in texts(b)).lower()
    assert 'antidepressants' in words and 'serotonin syndrome' in words and 'fatal' in words   # the interaction risk is stated
    assert 'bladder' in ' '.join(x for b in S.TOPICS['ketamine']['beats'] for x in texts(b)).lower()
