"""The archive cluster's formats after docs/brain/reviews/2026-11-26/archive.md: glitch.archive as the NASA + own-footage

page, fact reels of at most 12 s, liminal tapes with something wrong in the room, and the caption banks."""
import ast, json, os, re, sys

import pytest
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.path.join(REPO, 'studio')
sys.path.insert(0, STUDIO); sys.path.insert(0, os.path.join(STUDIO, 'mathviz'))


def _read(path, *a, **k):
    """A file's text, closed after (the suite fails on unclosed files)."""
    with open(path, *a, **k) as fh:
        return fh.read()

NIGHTLY = yaml.safe_load(_read(os.path.join(STUDIO, 'nightly.yaml')))['targets']
BAIT = re.compile(r"\b(comment|tag a|tag your|tag someone|like this|follow|share this|send this|save this|drop your|be honest)\b", re.I)


def target(camp, style):
    return next(t for t in NIGHTLY if t['campaign'] == camp and t['style'] == style)


def bank(camp):
    text = _read(os.path.join(REPO, 'campaigns', camp, 'captions.txt'), encoding='utf-8')
    return [b.strip().split('\n')[0] for b in text.split('\n---\n') if b.strip()]


def script_defs(name):
    """A studio script's top-level imports, functions and UPPER_CASE constants, without running it (they parse argv)."""
    src = _read(os.path.join(STUDIO, name)); ns = {'__name__': name[:-3] + '_defs', '__file__': os.path.join(STUDIO, name)}
    for node in ast.parse(src).body:
        keep = isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)) or (
            isinstance(node, ast.Assign) and all(n.id.isupper() for t in node.targets
                                                  for n in (t.elts if isinstance(t, ast.Tuple) else [t]) if isinstance(n, ast.Name)))
        if not keep: continue
        try: exec(compile(ast.Module([node], []), name, 'exec'), ns)
        except (NameError, KeyError, ImportError): pass
    return ns


# ---------------------------------------------------------------- glitch.archive
class TestGlitch:
    G = None

    @classmethod
    def setup_class(cls):
        cls.G = pytest.importorskip('glitch_video')

    def test_sources_are_nasa_and_our_own_footage(self):
        G = self.G
        # band (2026-12-07, Dylan): the band's own Paris video, moshed into blocks and face-checked, at most 1 in 4 (test_cover_art.py)
        assert set(G.THEMES) == {'space', 'rocket', 'nyc', 'band'} and G.OWN == ('space',)
        ok = dict(asset='x.mp4', title='Launch Replays of Antares Rocket with Cygnus OA-8 from Wallops.webm', key='k', query='q')
        assert G.usable(dict(ok, theme='space'))
        for theme in ('archive', 'silent', 'water', 'nature', 'city', 'toons', 'nyc_now'):
            assert not G.usable(dict(ok, theme=theme)), theme
        assert G.usable(dict(ok, theme='nyc', source='own'))                       # Nick's own clips
        assert not G.usable(dict(ok, theme='nyc', source='commons'))               # an old New York film is not ours

    def test_every_space_clip_has_a_short_readable_name(self):
        G = self.G
        idx = json.loads(_read(os.path.join(STUDIO, 'footage', 'index.json')))['clips']
        names = {G.name(e) for e in idx if e.get('theme') == 'space' and G.usable(e)}
        assert 'Antares launch, NASA' in names and 'Artemis II launch, NASA' in names
        for n in names: assert 6 <= len(n) <= 42 and '.webm' not in n and 'SVS' not in n, n
        assert G.name(dict(theme='rocket', asset='a.mp4')) == 'Rocket League, our clip'

    def test_mosh_is_a_transition_by_default_and_duotone_off(self):
        G = self.G
        assert G.MODES == ['transition', 'bed', 'full'] and G.TRANSITION == 15   # half a second at 30 fps
        # 2026-12-08: `full` (one long melt, the reference pages' look) leads; `bed` only when forced (the band)
        assert G.MODE_ODDS[G.MODES.index('full')] > G.MODE_ODDS[G.MODES.index('transition')] > G.MODE_ODDS[G.MODES.index('bed')] == 0
        assert hasattr(G.Video, 'full_step') and G.FULL_CLEAN <= 30
        assert G.TONE_ODDS[G.TONES.index('duotone')] == 0
        assert G.MIN_SHOT >= 60 and G.FIRST_SHOT >= G.MIN_SHOT                  # shots of 2 s and more; the first longer
        t = target('glitch_archive', 'glitch')
        for old in ('water', 'nature', 'city', 'archive', 'mixed'): assert old in t['retire']['source']
        assert 'duotone' in t['retire']['tone'] and t['join'] <= 20


def test_glitch_captions_name_no_old_films_and_ask_nothing():
    lines = bank('glitch_archive')
    assert len(lines) >= 12
    for ln in lines:
        assert not BAIT.search(ln), ln
        assert not re.search(r'public domain|old reel|archive|creek|tape', ln, re.I), ln


# ---------------------------------------------------------------- fact reels (nostalgia, psychedelic.station)
def _specs():
    import glob
    for f in sorted(glob.glob(os.path.join(STUDIO, 'carousels', '**', '*.json'), recursive=True)):
        if os.path.basename(f) in ('posted.json', 'reeled.json'): continue
        sp = json.loads(_read(f))
        if sp.get('slides') and sp.get('theme') != 'band': yield sp


def test_fact_reels_are_twelve_seconds_at_most_with_two_slides():
    F = script_defs('post_factreel.py')
    assert F['MAX_S'] <= 12 and F['SLIDES'] == 2
    n = 0
    for sp in _specs():
        for part in (1, 2):
            for pointer in (True, False):
                cards, dur = F['plan_cards'](sp, part, pointer)
                facts = [c for c in cards[1:] if 'carousel' not in c[3]]
                assert dur <= 12.0 and 1 <= len(facts) <= 2, (sp['slug'], part, dur)
                assert cards[0][0] == 0 and cards[-1][1] == dur                 # headline from frame 0, nothing after the last card
                for c in facts: assert c[1] - c[0] >= F['read_time'](c[3]) - 0.01   # the reading-time rule holds
                if not pointer: assert not any('carousel' in c[3] for c in cards), sp['slug']
                n += 1
        one = F['plan_cards'](sp, 1, False)[0]; two = F['plan_cards'](sp, 2, False)[0]
        told = [c[3] for c in one[1:]]
        assert two[1][3] not in told                                            # part 2 picks up where part 1 stopped
    assert n


def test_a_reel_points_at_a_carousel_only_when_it_is_up():
    F = script_defs('post_factreel.py')
    F['posted'] = [dict(slug='a', account='nostalgia_ig', post='p1')]
    assert F['carousel_up']('a', 'nostalgia_ig')                              # posted (its outbox item may be archived)
    assert not F['carousel_up']('a', 'psychedelic_station_ig') and not F['carousel_up']('b', 'nostalgia_ig')


def test_fact_reels_per_day_count_a_rolling_window(tmp_path):
    """2026-12-06: psychedelic.station gets one fact reel a day (PER_DAY). The two runs fall on different UTC dates,
    so what counts is the outbox's fact reels for the account in the last 20 hours."""
    import datetime, json
    F = script_defs('post_factreel.py')
    assert F['PER_DAY'].get('psychedelic_station_ig') == 1 and 'nostalgia_ig' not in F['PER_DAY']
    (tmp_path / 'outbox').mkdir(); now = datetime.datetime.now(datetime.timezone.utc)
    def item(n, ch, url, hours):
        (tmp_path / 'outbox' / ('igo-%d.json' % n)).write_text(json.dumps(dict(channel_id=ch, video_url=url,
            created_at=(now - datetime.timedelta(hours=hours)).isoformat())))
    item(1, '7', 'https://x/render-factreels-2026-12-06/a.mp4', 3)      # tonight's first run
    item(2, '7', 'https://x/render-factreels-2026-12-05/b.mp4', 30)     # yesterday's: outside the window
    item(3, '7', 'https://x/render-psy_station-2026-12-06/c.mp4', 2)    # a visualiser, not a fact reel
    item(4, '8', 'https://x/render-factreels-2026-12-06/d.mp4', 1)      # another account
    F['REPO'] = str(tmp_path)
    assert F['made_lately']('7') == 1 and F['made_lately']('8') == 1 and F['made_lately']('9') == 0


# ---------------------------------------------------------------- liminal tapes (nostalgia.hub.vhs)
def _liminal_consts():
    tree = ast.parse(_read(os.path.join(STUDIO, 'liminal_video.py'))); out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('RETIRED', 'PLACES', 'LINES', 'OUT'):
            out[node.targets[0].id] = eval(compile(ast.Expression(node.value), 'liminal_video.py', 'eval'), {})   # literals and list arithmetic only
    return out


def test_retired_rooms_cannot_be_drawn():
    L = _liminal_consts()
    retired = set(target('nostalgia', 'liminal')['retire']['place'])
    assert {'office', 'parking', 'pool', 'school', 'hotel'} <= retired and retired <= set(L['RETIRED'])
    assert not set(L['PLACES']) & retired                                       # not even a free (explore) video draws one


def test_every_tape_line_is_second_person_and_true_of_the_blackout():
    L = _liminal_consts()
    assert set(L['LINES']) == set(L['PLACES'])
    for place, lines in L['LINES'].items():
        for ln in lines:
            assert re.search(r"\byou", ln), ln
            assert re.search(r'lights (go|cut) out|power cuts out|screen goes black', ln), ln
            assert not BAIT.search(ln) and '?' not in ln, ln
    assert min(L['OUT']) < 0.1 and L['OUT'][-1] == 1.0                            # dark, then back on


def test_nostalgia_and_psy_caption_banks():
    for ln in bank('nostalgia'):
        assert re.search(r"\b(you|your)", ln, re.I), ln
        assert not BAIT.search(ln) and '?' not in ln, ln
    drugs = script_defs('post_factreel.py')['DRUGS']
    for camp in ('psy_station', 'nostalgia', 'glitch_archive'):
        text = _read(os.path.join(REPO, 'campaigns', camp, 'captions.txt'), encoding='utf-8')
        assert not drugs.search(text) and not re.search(r'trip|\bhigh\b|stoned|microdos|shroom', text, re.I), camp
        # no stale per-song copy of an old bank overrides the campaign's (src/cli.py _creative_bank_path)
        assert not os.path.exists(os.path.join(REPO, 'campaigns', camp, 'creatives', 'talk', 'captions.txt')), camp



# ---------------------------------------------------------------- 2026-11-28 pass (video-level review)
def test_fact_reels_keep_coming_without_the_carousel_job():
    """The carousel job is off: specs that never became carousels still get reels, part 1s first, and part 2s go out in
    the order their part 1 did best. The drug list no longer catches the CIA stories that have no drug in them."""
    import glob
    F = script_defs('post_factreel.py')
    files = [f for f in glob.glob(os.path.join(STUDIO, 'carousels', '**', '*.json'), recursive=True) if os.path.basename(f) not in ('posted.json', 'reeled.json')]
    F['specs'] = {sp['slug']: next(f for f in files if json.loads(_read(f)).get('slug') == sp['slug']) for sp in _specs()}
    F['_VIEWS'] = {'p-chuck': 244, 'p-aim': 7}
    F['posted'] = [dict(slug='aim', account='nostalgia_ig', post='c1'), dict(slug='chuck-e-cheese', account='nostalgia_ig', post='c2')]
    F['reeled'] = [dict(slug='aim', part=1, account='nostalgia_ig', post='p-aim'),
                   dict(slug='chuck-e-cheese', part=1, account='nostalgia_ig', post='p-chuck')]
    F['count'] = {'aim': 1, 'chuck-e-cheese': 1}
    q = [k[2] for k in F['queue']('nostalgia_ig')]
    assert q.index('chuck-e-cheese') < q.index('aim')                           # the part 1 people watched comes back first
    assert q[0] not in ('aim', 'chuck-e-cheese')                                # unreeled specs before any part 2
    psy = [k[2] for k in F['queue']('psychedelic_station_ig')]
    assert 'tunguska' in psy and 'kryptos' in psy                               # never a carousel; a CIA code, not a drug
    assert 'bicycle-day' not in psy and 'huxley' not in psy                     # still off: LSD stories
    assert not F['DRUGS'].search('A code outside CIA headquarters')


def test_ascii_menu_follows_the_posts():
    ns = {}
    for line in _read(os.path.join(STUDIO, 'ascii_video.py')).splitlines():
        if line.startswith(('SCENES =', 'WEIGHTS =')): exec(line, ns)
    w = dict(zip(ns['SCENES'], ns['WEIGHTS']))
    t = target('ascii_art', 'ascii')
    for s in t['retire']['scene']: assert w[s] == 0, s                          # retired scenes: not even an explore video
    assert min(w['subway'], w['galaxy']) > 0 == w['court'] == w['wild']         # 2026-12-27: subway and galaxy carry it
    assert t['retire']['cut'] == ['short']                                      # the 10-20 s builds, not the 6-9 s loop


def test_cinema_opens_on_neither_abstract_nor_stage_films():
    src = _read(os.path.join(STUDIO, 'cinema_video.py'))
    stage = re.compile(re.search(r'STAGE = re\.compile\(r"(.*?)"', src).group(1), re.I)
    for t in ('A Trip To The Moon George Méliès', 'The Haunted Castle', 'Le Monstre', 'The Impossible Voyage'): assert stage.search(t), t
    for t in ('Nosferatu_DVD_quality', 'The Lost World 1925', 'The Crowd (1928)'): assert not stage.search(t), t
    assert "['launch', 'machine', 'orbit', 'comedy'], r, weights=[5, 4, 2, 1]" in src   # bright sources first (2026-12-02); dream is off


def test_cinema_plays_bright_footage_with_a_plain_title():
    """2026-12-02 (Dylan): ascii.cinema.tty moved to bright, one-big-subject footage. Its titles say what and whose."""
    pytest.importorskip("numpy"); pytest.importorskip("cv2")
    import numpy as np
    M = pytest.importorskip('cinema_video')
    sat = dict(title='Ultimate Saturn V Launch w Enhanced Sound', source='nasa', theme='space')
    assert M.film_name(sat) == 'saturn_v_launch' and M.on_screen(sat) == 'Saturn V launch, NASA'
    art = dict(title="Artemis II’s SLS rocket lifted off from Launch Pad 39B", source='commons', theme='space')
    assert M.on_screen(art) == 'Artemis II launch, 2026, NASA'
    assert M.on_screen(dict(title='Big Train, The (Part I)', source='prelinger', theme='archive')) == 'The Big Train, Prelinger Archives'
    assert M.on_screen(dict(title='Nosferatu_DVD_quality', source='silent', theme='silent', year=1922)) == 'Nosferatu, 1922'
    assert M.usable(dict(title='Big Trains Rolling', theme='archive', source='prelinger', query='railroad'), 'machine')
    assert not M.usable(dict(title='Air Force jet fighter', theme='bright', source='prelinger', query='jet airliner'), 'machine')
    assert 'dream' not in M.REELS
    n = 60; s = dict(n=n, bad=np.zeros(n, bool), con=np.full(n, 0.25), subj=np.full(n, 0.5), lum=np.full(n, 0.45))
    assert M.readable(dict(theme='bright'), s)
    assert not M.readable(dict(theme='bright'), dict(s, lum=np.full(n, 0.18)))          # a dark print: a murky blob in type
    assert not M.readable(dict(theme='silent'), dict(s, con=np.full(n, 0.18)))          # silent prints clear a higher bar
    t = target('ascii_cinema', 'cinema')
    assert t['retire']['reel'] == ['dream']
    src = _read(os.path.join(STUDIO, 'cinema_video.py'))
    assert "self.new = self.reel == 'machine'" in src               # the subject-mask look is the machine reel's only (Dylan's split)
    assert "weights=[5, 1] if self.new else [1, 3]" in src           # launch, orbit, comedy keep main's glyph odds
    assert 'onnxruntime' in _read(os.path.join(os.path.dirname(STUDIO), 'studio', 'requirements.txt'))


def test_a_fact_reel_in_the_lab_keeps_the_lights_on():
    src = _read(os.path.join(STUDIO, 'liminal_video.py'))
    assert "if place == 'lab' and not _cards.CARDS: lit = .45 * lit" in src



@pytest.mark.parametrize('mod', ['glitch_video', 'cinema_video'])
def test_footage_renderers_never_reuse_a_shown_stretch(mod, monkeypatch):
    """studio/used.py: a stretch this account showed is skipped, a wholly shown clip is skipped, the record is in seconds
    of the source file (the clip's index `start` added)."""
    pytest.importorskip("numpy"); pytest.importorskip("cv2")       # studio packages: not in the posting-core CI job
    import random
    import numpy as np
    M = pytest.importorskip(mod)
    s = dict(n=300, mot=np.linspace(1, 2, 300), bad=np.zeros(300, bool))       # liveliest at the end
    lead = (0,) if mod == 'glitch_video' else ()
    free = M.best_window(s, 60, random.Random(1), *lead)
    assert free >= 230
    off = M.best_window(s, 60, random.Random(1), *lead, [(200, 300)])           # the end was shown: an earlier stretch
    assert off is not None and off + 60 <= 200
    assert M.best_window(s, 60, random.Random(1), *lead, None) is None          # the whole clip was shown
    e = dict(asset='x.mp4', key='commons:File:X.webm', start=100.0)
    monkeypatch.setattr(M, 'USED', {'keys': {'commons:File:X.webm': 1}, 'segments': {'commons:File:X.webm': [[102.0, 104.0]]}})
    monkeypatch.setitem(M._FPS, 'x.mp4', 30.0)
    assert M.avoid(e) == [(60.0, 120.0)]                                        # 2-4 s into this clip
    monkeypatch.setattr(M, 'USED', {'keys': {'commons:File:X.webm': 1}})
    assert M.avoid(e) is None and M.avoid(dict(e, key='other')) == []
