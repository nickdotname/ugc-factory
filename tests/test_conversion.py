"""Conversion (2026-12-07): views into listeners.

The song credit on screen (studio/credit.py, the `credit` knob), the hook preference in nightly's section choice, the
learner's `fans` measure (follows and profile visits), the per-post fan figures the Instagram publisher asks for, the
daily repost-by-hand list (scripts/repost_list.py) and the Spotify Canvas loops (studio/canvas.py)."""

import ast, datetime, json, os, random, sys
from datetime import timedelta, timezone

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("PIL")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.path.join(ROOT, 'studio')
sys.path.insert(0, STUDIO); sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import credit  # noqa: E402
import knobs as K  # noqa: E402

SONG = os.path.join(STUDIO, 'songs', 'wont-be-the-same-again')


@pytest.fixture
def forced():
    keep = dict(K.FORCED)

    def force(**kn):
        K.FORCED.clear(); K.FORCED.update({k: str(v) for k, v in kn.items()})
    yield force
    K.FORCED.clear(); K.FORCED.update(keep)


# ------------------------------------------------------------------------------------------------- the credit knob
def test_text_pages_have_no_credit_knob():
    for s in credit.TEXT_STYLES:
        assert credit.menu(s) == []
        c = credit.Credit(s, 1, 200, SONG)
        assert not c.active and c.small(0) and not c.card_on(199)
    assert credit.menu('fluid') == ['persistent', 'end', 'both', 'none']
    for s in credit.TAGGED: assert credit.menu(s) == ['persistent', 'both', 'tag']      # 2026-12-27: the pages with the audience always name the band, from the first second


def test_the_tag_names_the_bands_page_in_about_half_of_a_tagged_style(forced):
    forced()
    for s in credit.TAGGED:
        got = [credit.Credit(s, k, 300, SONG).mode for k in range(300)]
        assert 0.4 < got.count('tag') / 300 < 0.6, s
    line = '\u266a Talk \u2014 Close Quarters'; got = [credit.handle(k, line) for k in range(300)]
    assert set(got) == {line, '\u266a Talk \u2014 @close__quarters'} and 0.4 < sum('@' in g for g in got) / 300 < 0.6
    forced(credit='tag'); c = credit.Credit('hue', 5, 300, SONG)
    assert c.artist == '@close__quarters' and c.card_on(299) and not c.card_on(0)
    im, (x, _y) = c.card(); assert x >= 60 and x + im.width <= 1020


def test_modes(forced):
    n = 300
    forced(credit='persistent'); c = credit.Credit('fluid', 5, n, SONG)
    assert all(c.small(i) for i in range(n)) and not any(c.card_on(i) for i in range(n))
    forced(credit='end'); c = credit.Credit('fluid', 5, n, SONG)
    assert not any(c.small(i) for i in range(n)) and c.card_on(n - 1) and not c.card_on(0)
    forced(credit='both'); c = credit.Credit('fluid', 5, n, SONG)
    assert c.small(0) and not c.small(n - 1) and c.card_on(n - 1)
    forced(credit='none'); c = credit.Credit('fluid', 5, n, SONG)
    assert not any(c.small(i) or c.card_on(i) for i in range(n))


def test_card_fades_out_by_the_last_frame_so_a_loop_has_no_seam(forced):
    forced(credit='end'); c = credit.Credit('harmo', 3, 240, SONG)
    assert c.alpha(239) <= 0.1 and c.alpha(c.start) < 0.2 and max(c.alpha(i) for i in range(240)) == 1.0
    assert c.start >= 240 - credit.END_S * credit.FPS - 1
    short = credit.Credit('harmo', 3, 180, SONG)                   # a 6 s loop: the card is at most 40% of it
    assert 180 - short.start <= 0.4 * 180


@pytest.mark.parametrize('style', ['tinycode', 'earth', 'physics', 'reveal', 'stopit', 'lowpoly', 'harmo', 'satisfy', 'alife', 'glitch', 'fluid', 'psy', 'nyc', 'ascii', 'retro'])
@pytest.mark.parametrize('slug', ['wont-be-the-same-again', 'evil-close-quarters', 'subway-maintenance', 'epilogue-dismissal'])
def test_card_sits_inside_instagrams_safe_area(forced, style, slug):
    forced(credit='end'); c = credit.Credit(style, 1, 300, os.path.join(STUDIO, 'songs', slug))
    im, (x, y) = c.card()
    assert x >= 40 and x + im.width <= 930 and y >= 250 and y + im.height <= 1512      # x 40: tinycode's own text column; 1512: physics, under its two result lines


def test_card_names_the_song_in_its_own_case():
    t, a = credit.song_of(SONG)
    assert t == "Won't Be the Same Again" and a == 'Close Quarters'


def test_card_has_no_ask():
    src = open(os.path.join(STUDIO, 'credit.py')).read().lower()
    code = [l for l in src.split('\n') if 'd.text(' in l]
    for bad in ('listen', 'link in bio', 'follow', 'comment', 'stream'):
        assert not any(bad in l for l in code)


def test_own_dice_leave_the_other_knobs_alone(forced):
    forced()
    a = random.Random(9); first = [a.random() for _ in range(3)]
    b = random.Random(9); credit.Credit('fluid', 9, 300, SONG); second = [b.random() for _ in range(3)]
    assert first == second


class _Fake:
    def __init__(self, song_dir, seed, t0, t1):
        self.n = 120; self.credit = 'x credit'; self.seen = []

    def frame(self, i):
        self.seen.append(self.credit)
        return np.zeros((1920, 1080, 3), np.uint8)


def _fake():
    return credit.attach(type('V', (_Fake,), {}), 'fluid')


def test_attach_switches_the_renderers_own_credit(forced):
    forced(credit='end'); V = _fake(); v = V(SONG, 4, 0, 4)
    frames = [v.frame(i) for i in range(v.n)]
    assert set(v.seen) == {''} and frames[0].max() == 0 and frames[-12].max() > 0
    forced(credit='persistent'); v = V(SONG, 4, 0, 4)
    frames = [v.frame(i) for i in range(v.n)]
    assert set(v.seen) == {'x credit'} and all(f.max() == 0 for f in frames)
    forced(credit='both'); v = V(SONG, 4, 0, 4)
    [v.frame(i) for i in range(v.n)]
    assert v.seen[0] == 'x credit' and v.seen[-1] == ''
    assert K.CHOSEN.get('credit') == 'both'


def test_a_style_without_a_credit_gets_the_small_line(forced):
    forced(credit='persistent')
    c = credit.Credit('nyc', 1, 100, SONG, own=False)
    assert c(np.zeros((1920, 1080, 3), np.uint8), 10)[1440:1500].max() > 0


@pytest.mark.parametrize('name', ['tinycode', 'illusion', 'satisfy', 'physics', 'earth', 'fluid', 'stare', 'hue', 'reveal', 'zoom', 'toon', 'town', 'nyc', 'glitch'])
def test_every_active_picture_renderer_is_wired(name):
    src = open(os.path.join(STUDIO, name + '_video.py')).read()
    assert '_credit.attach(Video' in src


def test_engines_and_psy_are_wired():
    for p in ('psy_video.py', 'asciiviz/engine.py', 'pixelviz/engine.py'):
        assert 'import credit' in open(os.path.join(STUDIO, p)).read()
    for p in ('text_video.py', 'type_video.py', 'mathviz/kit.py'):     # the text cards (no extra); type and the math
        src = open(os.path.join(STUDIO, p)).read()                     # engine draw their credit inline, pages full of type: no card, only (the races) the band's page in the line
        assert '_credit.attach' not in src and '_credit.Credit(' not in src


def test_cardless_styles_never_get_a_card(forced):
    forced()
    for seed in range(40):
        c = credit.Credit('math', seed, 300, SONG)
        assert c.mode in ('persistent', 'none')
        c = credit.Credit('math', seed, 300, SONG, switch=False)       # inline and cardless: nothing to choose
        assert not c.active


def test_the_card_takes_the_small_credits_place_and_stays_one_line(forced):
    forced(credit='end')
    for style, look in credit.LOOK.items():
        if not look.get('line', True): continue
        im, (x, y) = credit.Credit(style, 1, 300, SONG).card()
        assert im.height <= 50, style                                   # one line: no taller than a credit row and a bit
        want = look.get('cy', look.get('top', 0) + im.height / 2)
        assert abs(y + im.height / 2 - want) <= 1, style


# ------------------------------------------------------------------------------------------------- hook preference
def _nightly():
    src = open(os.path.join(STUDIO, 'nightly.py')).read()
    ns = {'__name__': 'nightly_defs', '__file__': os.path.join(STUDIO, 'nightly.py')}
    for node in ast.parse(src).body:
        keep = isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)) or (
            isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in node.targets))
        if not keep: continue
        try: exec(compile(ast.Module([node], []), 'nightly.py', 'exec'), ns)
        except NameError: pass
    return ns


def test_hookiness_prefers_the_chorus_and_ignores_instrumentals():
    N = _nightly()
    song = json.load(open(os.path.join(SONG, 'song.json')))
    sec = {s['id']: (s['start'], s['end']) for s in song['sections']}
    assert N['hookiness'](SONG, sec['s01']) > N['hookiness'](SONG, sec['s04'])
    inst = os.path.join(STUDIO, 'songs', 'recess-rewind')
    assert N['hookiness'](inst, (30.0, 45.0)) == 0.0
    assert 0 < N['HOOK_W'] <= 0.5                                       # modest: a lean, not a rule


# ------------------------------------------------------------------------------------------------- the learner
def test_fans_measure_and_a_missing_one_is_neutral():
    import learn
    assert abs(sum(s for _, s in learn.MIX) - 1.0) < 1e-9 and dict(learn.MIX)['fans'] > 0
    base = [dict(type='views', value=200), dict(type='reach', value=100)]
    assert learn.numbers(dict(metrics=base))['fans'] is None
    n = learn.numbers(dict(metrics=base + [dict(type='follows', value=3), dict(type='profileVisits', value=10)]))
    assert n['fans'] == pytest.approx((3 + learn.VISIT * 10) / 100)
    assert 'fans' in learn.NAMES


def test_learner_ranks_a_post_that_made_fans_higher(tmp_path, monkeypatch):
    import learn
    from tests.test_learn import NOW, campaign, post
    a = post(500, watch=3.0); b = post(500, watch=3.0)
    b['metrics'].append(dict(type='follows', value=6))
    a['metrics'].append(dict(type='follows', value=0))
    rows = [('c%d.mp4' % k, {'look': 'fans' if k % 2 else 'plain'}, (b if k % 2 else a)) for k in range(12)]
    campaign(tmp_path, rows); monkeypatch.setattr(learn, 'REPO', str(tmp_path))
    res, _ = learn.learn('c', datetime.timezone.utc, NOW)
    w = res['weights']['knob:look']
    assert w['fans'] > w['plain']


# ------------------------------------------------------------------------------------------------- fan figures from Instagram
def test_fan_figures_are_kept_and_a_refusing_account_is_not_asked_forever(tmp_path):
    from tests.test_publisher_instagram import CHANNEL, FakeResponse, FakeSession, happy
    from tests.test_instagram_review import _two_published
    from src.publishers import instagram as ig

    def insights(call):
        m = call.kwargs["params"]["metric"]
        if "follows" in m: return FakeResponse(200, {"data": [{"name": "follows", "values": [{"value": 4}]},
                                                               {"name": "profile_visits", "values": [{"value": 9}]}]})
        return FakeResponse(200, {"data": [{"name": "views", "values": [{"value": 12}]}]})
    session = happy(FakeSession()); session.route("GET", "/media-9/insights", insights)
    rows = _two_published(tmp_path, session).fetch_post_metrics(CHANNEL)
    got = {r.type: r.value for r in rows[0].metrics}
    assert got['follows'] == 4 and got['profileVisits'] == 9 and got['views'] == 12

    def refuse(call):
        if "follows" in call.kwargs["params"]["metric"]:
            return FakeResponse(400, {"error": {"message": "(#100) metric follows is not supported for this media product type", "code": 100}})
        return FakeResponse(200, {"data": [{"name": "views", "values": [{"value": 12}]}]})
    session = happy(FakeSession()); session.route("GET", "/media-9/insights", refuse)
    pub = _two_published(tmp_path / 'b', session)
    for _ in range(3): rows = pub.fetch_post_metrics(CHANNEL)
    assert all(any(r.type == 'views' for r in p.metrics) for p in rows)
    asked = [c for c in session.calls_to("/media-9/insights") if "follows" in c.kwargs["params"]["metric"]]
    assert len(asked) == ig.FAN_TRIES


# ------------------------------------------------------------------------------------------------- repost list
def test_repost_list_ranks_fans_first_and_skips_the_band_accounts(tmp_path):
    import repost_list as R
    now = datetime.datetime(2026, 12, 7, 15, tzinfo=timezone.utc)
    y = '2026-12-06T18:00:00Z'
    row = lambda acc, m, at=y, st='published': dict(account=acc, handle=acc, status=st, posted=at, m=m, song='Talk', video='https://v/%s.mp4' % acc)
    rows = [row('a_ig', dict(views=5000, shares=1)), row('b_ig', dict(views=800, shares=2, follows=3)),
            row('close_quarters_ig', dict(views=9000, follows=9)), row('c_ig', dict(views=100)), row('d_ig', dict(views=90)),
            row('e_ig', dict(views=80)), row('f_ig', {}, st='pending'), row('g_ig', dict(views=70), at='2026-12-01T18:00:00Z')]
    items = R.write(rows, str(tmp_path), now)
    names = [e['handle'] for e in items]
    assert names[0] == 'b_ig' and 'close_quarters_ig' not in names and 'f_ig' not in names and 'g_ig' not in names
    md = (tmp_path / 'repost.md').read_text()
    assert 'https://v/b_ig.mp4' in md and 'trial reel' in md
    assert json.loads((tmp_path / 'repost.json').read_text())['posts'][0]['follows'] == 3


def test_repost_list_survives_no_data(tmp_path):
    import repost_list as R
    assert R.write([], str(tmp_path)) == [] and 'Nothing yet' in (tmp_path / 'repost.md').read_text()


# ------------------------------------------------------------------------------------------------- Spotify Canvas
def test_canvas_loop_lengths_fit_spotify():
    import canvas
    for _, slug, song in canvas.song_list():
        L = canvas.loop_frames(song, 7.5) / canvas.FPS
        assert 3.0 <= L <= 8.0, slug
    assert canvas.OUT_H <= 1080 and canvas.OUT_H >= 720 and abs(canvas.OUT_W / canvas.OUT_H - 9 / 16) < 0.01
    assert len(canvas.song_list()) == 15


def test_canvas_pulse_repeats_over_whole_beats():
    import canvas
    spb = 0.5; L = int(round(16 * spb * canvas.FPS))
    p = canvas.pulse(spb, 2 * L)
    assert np.allclose(p[:L], p[L:2 * L]) and p.max() <= 0.6 + 1e-9
