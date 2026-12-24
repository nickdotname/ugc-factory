"""studio/eleven.py and the casting table without ElevenLabs or GitHub: a fake API that "reads" tones with character times and
a fake branch. What must hold: nothing is bought twice, no limit is passed, the key is never printed, and any trouble means the
free voice for the whole video."""
import pytest
pytest.importorskip("numpy"); pytest.importorskip("soundfile")
import base64, io, json, os, subprocess, sys, urllib.error
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'studio'))
import cast, eleven as E, voice as V
from tests.conftest import needs_ffmpeg
pytestmark = needs_ffmpeg
KEY = 'sk_never_print_me'


class World:
    """ElevenLabs and api.github.com."""
    def __init__(self): self.files, self.used, self.limit, self.reads, self.fail, self.branch, self.days = {}, 1000, 40000, [], None, False, 10

    def http(self, url, body=None, headers=None, method=None, timeout=60):
        no = lambda c, t=b'': urllib.error.HTTPError(url, c, 'x', {}, io.BytesIO(t))
        if 'subscription' in url: return dict(character_count=self.used, character_limit=self.limit, next_character_count_reset_unix=E.time.time() + 86400 * self.days), {}
        if 'with-timestamps' in url:
            if self.fail: raise no(self.fail, b'bad key ' + KEY.encode())
            # a direction is billed, not spoken
            full = body['text']; self.reads.append(full); n = E.cost(full, body['model_id']); t = E.re.sub(r'\[[^\]]*\] ?', '', full); self.used += n; per = .06; sr = 44100
            y = np.concatenate([np.zeros(int(per * 8 * sr)) if c == '\n' else np.zeros(int(per * sr)) if c == ' ' else .3 * np.sin(np.arange(int(per * sr)) * .05) for c in t]); at, s, e = 0, [], []
            for c in t: d = per * 8 if c == '\n' else per; s.append(at); at += d; e.append(at)
            mp3 = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-f', 'mp3', '-'], input=y.astype('float32').tobytes(), capture_output=True).stdout
            return dict(audio_base64=base64.b64encode(mp3).decode(), alignment=dict(characters=list(t), character_start_times_seconds=s, character_end_times_seconds=e)), {'character-cost': str(n)}
        p = url.split('/repos/a/b/')[1]
        if p.startswith('git/trees/'):
            if not self.branch: raise no(404)
            return dict(tree=[dict(path=k, sha=k, type='blob') for k in self.files]), {}
        if p.startswith('git/blobs/'): return dict(content=self.files[p[10:]]), {}
        if p in ('git/trees', 'git/commits'): return dict(sha='x'), {}
        if p == 'git/refs': self.branch = True; return {}, {}
        if p.startswith('contents/'):
            if not self.branch: raise no(404)
            self.files[p[9:]] = body['content']; return dict(content=dict(sha=p[9:])), {}
        raise AssertionError(url)


@pytest.fixture
def world(monkeypatch, tmp_path):
    w = World(); monkeypatch.setattr(E, '_http', w.http); monkeypatch.setattr(E, 'LOCAL', str(tmp_path / 'c')); monkeypatch.setattr(E, 'STORE', None); monkeypatch.setattr(E.time, 'sleep', lambda s: None)
    for k, v in dict(ELEVENLABS_API_KEY=KEY, GITHUB_TOKEN='t', GITHUB_REPOSITORY='a/b', CQ_ELEVEN_PAGES='blox').items(): monkeypatch.setenv(k, v)
    V._BOOK.clear(); yield w; V._BOOK.clear()


LINES = [('n', 'In this town you are born small.', 'am_puck', 1.18), ('n', 'Then you grow.', 'am_puck', 1.18), ('blue', 'Are you okay, bro?', 'am_eric', 1.0), ('n', 'He was not.', 'am_puck', 1.18)]


def test_a_read_is_paid_once_even_by_another_machine(world, tmp_path, monkeypatch):
    v = cast.CHRIS; _p, d, w = E.read('one two three. four', v, page='blox'); assert [x[0] for x in w] == ['one', 'two', 'three.', 'four'] and d > .5
    E.read('one two three. four', v, page='blox'); assert len(world.reads) == 1
    monkeypatch.setattr(E, 'LOCAL', str(tmp_path / 'elsewhere')); monkeypatch.setattr(E, 'STORE', None); monkeypatch.delenv('ELEVENLABS_API_KEY')
    E.read('one two three. four', v, page='blox'); assert len(world.reads) == 1                       # from the branch, without a key
    assert E.key_of('a', v) != E.key_of('a', v, 'lively') != E.key_of('a', cast.ED)


def test_a_booked_video_speaks_with_the_paid_voices_at_the_renderers_speeds(world):
    assert V.book('blox', LINES) and V.engine() == 'eleven' and len(world.reads) == 2                  # one take a voice, not one a line
    p, d, w = V.speak(LINES[1][1], voice='am_puck', speed=1.18); assert [x[0] for x in w] == ['Then', 'you', 'grow.']
    import soundfile as sf
    assert sf.info(p).samplerate == V.SR and abs(sf.info(p).duration - d) < .01 and 0 <= w[0][1] < .15 and w[-1][2] <= d + .001
    d2 = V.speak(LINES[1][1], voice='am_puck', speed=1.18 * 1.15)[1]; assert abs(d / d2 - 1.15) < .05   # faster, and not bought again
    assert len(world.reads) == 2 and V.book('blox', LINES) and len(world.reads) == 2


@pytest.mark.parametrize('trouble', ['no key', 'api down', 'month', 'plan', 'night', 'page', 'reserve', 'no ledger', 'off'])
def test_any_trouble_is_the_free_voice_for_the_whole_video(world, monkeypatch, capsys, trouble):
    if trouble == 'no key': monkeypatch.delenv('ELEVENLABS_API_KEY')
    if trouble == 'api down': world.fail = 500
    if trouble == 'month': world.used = cast.MONTH - 5; world.days = 0
    if trouble == 'plan': world.limit = 1010; world.days = 0
    if trouble == 'night': monkeypatch.setattr(cast, 'NIGHT', 10)
    if trouble == 'page': monkeypatch.setitem(cast.PAGES['blox'], 'night', 10)
    if trouble == 'reserve': world.used = cast.MONTH - cast.SHOW_DAY * 10
    if trouble == 'no ledger': monkeypatch.delenv('GITHUB_TOKEN'); monkeypatch.delenv('GH_TOKEN', raising=False)
    if trouble == 'off': monkeypatch.setenv('CQ_ELEVEN_PAGES', ''); monkeypatch.setitem(cast.PAGES['blox'], 'live', False); monkeypatch.setitem(cast.PAGES['blox'], 'trial', None)
    assert V.book('blox', LINES) is False and V.engine() == 'free' and not world.reads
    out = capsys.readouterr(); assert KEY not in out.out + out.err


def test_a_second_voice_that_fails_takes_the_first_one_with_it(world, monkeypatch):
    real = world.http
    def half(url, body=None, headers=None, method=None, timeout=60):
        if cast.WARREN['id'] in url: raise OSError('gone')
        return real(url, body, headers, method, timeout)
    monkeypatch.setattr(E, '_http', half); assert V.book('blox', LINES) is False and not V._BOOK


def test_the_show_may_use_its_reserve(world):
    world.used = cast.MONTH - cast.SHOW_DAY * 10; assert E.guard('show', 500) >= 0
    with pytest.raises(E.Unavailable): E.guard('blox', 100)


def test_tags_are_not_words_and_silences_are_capped():
    t = '[dry] a bc'; al = dict(characters=list(t), character_start_times_seconds=[i * .1 for i in range(len(t))], character_end_times_seconds=[i * .1 + .1 for i in range(len(t))])
    assert [w for w, _s, _e in E.words_of(al)] == ['a', 'bc']
    sr = 48000; tone = lambda s: .3 * np.sin(np.arange(int(s * sr)) * .05).astype('float32'); y = np.concatenate([tone(.5), np.zeros(sr, 'float32'), tone(.5)])
    z, w = E.tighten(y, sr, [('a', 0, .5), ('b', 1.5, 2.0)], .25); assert abs(len(z) / sr - 1.25) < .03 and abs(w[1][1] - .75) < .03


def test_the_casting_table():
    assert not any(p['live'] for p in cast.PAGES.values())                                              # until Dylan has heard them
    for name, p in cast.PAGES.items():
        assert p['night'] <= cast.NIGHT and p['roles'] and p['mood'] in E.MOODS and p['model'] in cast.CREDITS
        for v in p['roles'].values(): assert v['why'] and .9 <= v['tempo'] <= 1.3 and len(v['id']) == 20
    assert len({v['id'] for v in cast.PAGES['show']['roles'].values()}) == 1                             # Dylan: the show has one narrator
    first = {(p['account'], next(iter(p['roles'].values()))['id']) for n, p in cast.PAGES.items() if n not in ('history', 'houses')}      # `history` (2026-12-23): a series on what.if.town with a teller of its own, asked for
    assert cast.PAGES['history']['roles']['n']['id'] != cast.PAGES['blox']['roles']['n']['id']
    assert len(first) == len({a for a, _ in first}) == len({i for _, i in first})                        # one narrator a page, no two pages alike
    assert cast.SHOW_DAY * 31 < cast.MONTH


def test_runner_ups_are_drawn_for_trials_and_scored_for_what_was_heard(monkeypatch):
    """2026-12-22 (Dylan): the runner-up voices go out as trial reels first; the show has no trial lane."""
    import knobs as K
    lines = [('n', 'one day every door opened', 'af_heart', 1.0)]
    assert V.trial_roles('show', lines) is None and set(p for p in cast.PAGES if cast.PAGES[p].get('trial')) == {'blox', 'trip', 'mind'}
    for want in ('free', 'eleven'):
        monkeypatch.setattr(K, 'FORCED', {'reader': want}); monkeypatch.setattr(K, 'CHOSEN', {}); monkeypatch.setattr(K, 'MENU', {})
        r = V.trial_roles('blox', lines); assert (r is None) == (want == 'free') and K.CHOSEN['reader'] == want and K.MENU['reader'] == ['free', 'eleven']
    assert r['n'] is cast.LAWRENCE and r['n']['id'] != cast.PAGES['blox']['roles']['n']['id']
    monkeypatch.delenv('ELEVENLABS_API_KEY', raising=False); monkeypatch.delenv('CQ_ELEVEN_PAGES', raising=False); monkeypatch.setattr(E, 'held', lambda *a, **k: False)
    assert V.book('blox', lines) is False and K.CHOSEN['reader'] == 'free'
