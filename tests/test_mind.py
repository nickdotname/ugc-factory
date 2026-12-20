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
SCENES = {'room', 'brain', 'receptor', 'molecule', 'meters', 'stat', 'eeg', 'notes', 'popout', 'magnets', 'layout', 'pattern', 'end'}
SCIENCE = {'brain', 'receptor', 'molecule', 'meters', 'eeg', 'magnets', 'layout', 'pattern'}      # always a claim: always a source
STORY_STATS = {'?', 'FEELING ≠ FACT', '1846 → NOW'}                                               # stat cards that are a question or a turn, not a claim
PLACES = {'couch', 'bedroom', 'desk', 'kitchen', 'street', 'ward'}
ACTS = {'sit', 'stand', 'lie', 'wake', 'walk', 'talk', 'read', 'laptop', 'phone', 'panic', 'comfort', 'wave', 'fly', 'jerk', 'flinch', 'think'}
FX = {'colour', 'letters', 'notes', 'zzz', 'figure', 'shapes', 'tetris', 'trail', 'breathe', 'dim', 'blur', 'pulse', 'glow', 'voice', 'fade'}
REGIONS = {'visual', 'prefrontal', 'dlpfc', 'mpfc', 'temporal', 'fusiform', 'amygdala', 'striatum', 'broca', 'touch', 'brainstem', 'rhinal', 'dmn', 'all'}
MOLS = {'serotonin', 'psilocin', 'psilocybin', 'dmt', 'dopamine', 'caffeine', 'propofol', 'melatonin'}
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
    assert set(S.KINDS) == {'mind', 'drug'}
    assert all(t['kind'] in S.KINDS for t in S.TOPICS.values())
    assert len(S.of_kind('mind')) >= 8 and 2 <= len(S.of_kind('drug')) <= 3
    assert set(S.of_kind('drug')) == {'lsd', 'psilocybin'}
    for name, t in S.TOPICS.items():
        assert t.get('next') in S.TOPICS and t['next'] != name, name
        assert re.fullmatch(r'#[0-9a-f]{6}', t['accent']), name


@pytest.mark.parametrize('name', sorted(S.TOPICS))
def test_script_shape(name):
    T = S.TOPICS[name]; beats = T['beats']
    assert 22 <= len(beats) <= 32, (name, len(beats))
    assert beats[0].get('title') and beats[0]['clock'], name                   # the hook, with the day's first time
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
        assert 70 <= sp['dur'] <= 105, (name, sp['dur'])
        assert sp['beats'][-1]['t1'] == pytest.approx(sp['dur'])
        assert all(b['clock'] for b in sp['beats'])                            # the clock carries forward
        assert sp['kind'] == S.TOPICS[name]['kind'] and sp['series'].endswith('PART %d' % (1 + [n for n in S.TOPICS if S.TOPICS[n]['kind'] == sp['kind']].index(name)))


def test_kind_share_and_dice(monkeypatch):
    mv = pytest.importorskip('mind_video')
    K = mv.K
    monkeypatch.setattr(K, 'FORCED', {}); monkeypatch.setattr(K, 'EXCLUDE', {}); monkeypatch.setattr(K, 'DICE', {})
    kinds = [mv.choose(random.Random(s))[0] for s in range(800)]
    share = kinds.count('drug') / len(kinds)
    assert 0.17 < share < 0.33, share                                          # mind 3 : drug 1
    for s in range(200):
        kind, topic, _ = mv.choose(random.Random(s))
        assert S.TOPICS[topic]['kind'] == kind
    monkeypatch.setattr(K, 'DICE', {'kind': {'mind': 1, 'drug': 0}})           # nightly.yaml dice: drug 0 turns it off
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


def test_registered():
    nightly = (Path(ROOT) / 'studio' / 'nightly.py').read_text(encoding='utf-8')
    assert "VISUAL['mind'] = 'mind_video.py'" in nightly and "'mind'}      # styles choreographed" in nightly
    assert "OWN_CREDIT = {'mind'," in nightly and "SUBJECT = {'mind': 'topic'," in nightly
    yml = pytest.importorskip('yaml')
    cfg = yml.safe_load((Path(ROOT) / 'studio' / 'nightly.yaml').read_text(encoding='utf-8'))
    t = [x for x in cfg['targets'] if x.get('style') == 'mind']
    assert len(t) == 1 and t[0]['campaign'] == 'psy_station' and t[0]['paused'] is True and t[0]['per_night'] == 1
    assert t[0]['dice'] == {'kind': {'mind': 3, 'drug': 1}}
    assert 'mind' in (Path(ROOT) / '.github' / 'workflows' / 'studio.yml').read_text(encoding='utf-8').split('tripintro|memory|tubes|blox|onetake|lyricworld|')[1][:6]
    assert "'mind': ['topic', 'kind', 'pace']" in (Path(ROOT) / 'scripts' / 'dash_data.py').read_text(encoding='utf-8')
