"""The Facebook test: what it picks, that nothing goes out before Dylan's yes or twice, and that it stays apart from Instagram."""
from __future__ import annotations

import json, re, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest, yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import connect_pickup as cp  # noqa: E402
import fb_mirror as fb  # noqa: E402

NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)                 # 7 am in New York
CFG = dict(live=True, days=14, slots=['13:00', '20:00'], pages=[dict(page='dish', ig_id='1', name='Dish')])


def _post(i, views, what='groove · scoop · sand · rings', style='satisfy', hours=48, **kw):
    return dict(dict(id='p%d' % i, handle='dish', status='published', posted=(NOW - timedelta(hours=hours)).isoformat(), style=style, what=what, song='Talk',
                     caption='line %d\n[some] [keywords]\n🎧 Talk – @close__quarters #one #two #three #four' % i, video='https://x/%d.mp4' % i, m=dict(views=views)), **kw)


def _plan(posts, sent=(), preview=0, now=NOW):
    return fb.plan(list(sent), posts, CFG, now, preview, exists=lambda u: True)


# ---- what it picks

def test_only_proven_videos_that_stand_alone():
    posts = [_post(1, 5000), _post(2, 9000, hours=3), _post(3, 900), _post(4, 8000, style='sides'), _post(5, 8000, what=None), _post(6, 8000, handle='other')]
    assert [p['id'] for p in fb.candidates(posts, 'dish', NOW)] == ['p1']


def test_a_dish_waits_a_week_and_a_material_two_posts():
    posts = [_post(1, 9000), _post(2, 8000, 'groove · scoop · sand'), _post(3, 7000, 'groove · swirl · sand'), _post(4, 6000, 'groove · scoop · pink'), _post(5, 5000, 'a · b', 'rink')]
    got = _plan(posts)
    assert [g['source'] for g in got] == ['p1', 'p4', 'p5', 'p3']      # the second sand is the same dish; the swirl, sand too, waits for two others
    later = _plan(posts, got, now=NOW + timedelta(days=8))
    assert later[0]['source'] == 'p2'


def test_two_a_day_for_two_weeks_and_then_it_ends():
    posts = [_post(i, 9000 - i, 'k%d · x · m%d' % (i, i)) for i in range(60)]
    assert len(_plan(posts, preview=99)) == 28
    first = _plan(posts)[:1]
    assert _plan(posts, first, now=NOW + timedelta(days=15)) == []


def test_the_caption_has_no_instagram_handle_no_link_and_three_tags():
    text = fb.words(_post(1, 1))
    assert text == 'line 1\n🎧 Talk by Close Quarters, from the album EDUCATION\n#one #two #three'
    assert fb.words(_post(1, 1, caption='🎧 only a credit')) == ''
    assert fb.words(_post(1, 1, caption='line\n#a #b #c #simulation')).endswith('\n#a #b #simulation')


def test_a_file_that_is_gone_is_passed_over():
    got = fb.plan([], [_post(1, 9000), _post(2, 8000, 'groove · scoop · pink')], CFG, NOW, 1, exists=lambda u: '1.mp4' not in u)
    assert [g['source'] for g in got] == ['p2']


# ---- sending

class Facebook:
    """Enough of the Graph API to post to."""

    def __init__(self, monkeypatch, tmp_path):
        self.calls, self.public, self.uploaded, self.refuse, self.drop_finish = [], [], [], None, False
        monkeypatch.setenv('FB_TOKEN', 'SECRET')
        monkeypatch.setattr(fb, 'call', self.call); monkeypatch.setattr(fb.clock, 'sleep', lambda s: None)
        monkeypatch.setattr(fb.requests, 'get', lambda *a, **k: self)
    # the file's download
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def raise_for_status(self): pass
    def iter_content(self, n): yield b'0' * 10

    def call(self, method, url, token, **kw):
        self.calls.append((method, url, token)); data = kw.get('data')
        if url == 'me/accounts':
            assert token == 'SECRET'
            return dict(data=[dict(id='77', name='Dish', tasks=['CREATE_CONTENT'], access_token='PAGE', followers_count=3, instagram_business_account=dict(id='1'))])
        assert token == 'PAGE'
        if self.refuse and self.refuse in url: raise fb.Refused('no (code 200)')
        if url == '77/video_reels' and data['upload_phase'] == 'start': return dict(video_id=str(500 + len(self.uploaded)))
        if url.startswith(fb.UPLOAD):
            assert kw['headers'] == {'offset': '0', 'file_size': '10'}; self.uploaded.append(url[len(fb.UPLOAD):]); return dict(success=True)
        if url == '77/video_reels':
            assert data['video_state'] == 'PUBLISHED'; self.public.append(data['video_id'])
            if self.drop_finish: self.drop_finish = False; raise ConnectionError('ReadTimeout')
            return dict(success=True)
        if url.endswith('/video_insights'):
            return dict(data=[dict(name='blue_reels_play_count', values=[dict(value=1234)]), dict(name='post_video_avg_time_watched', values=[dict(value=7000)]),
                              dict(name='post_video_likes_by_reaction_type', values=[dict(value=dict(REACTION_LIKE=2, REACTION_LOVE=1))]), dict(name='something_new', values=[])])
        if kw.get('params', {}).get('fields') == 'permalink_url': return dict(permalink_url='/reel/%s/' % url)
        done = url in self.public
        return dict(status=dict(video_status='ready' if done else 'upload_complete', uploading_phase=dict(status='complete'), publishing_phase=dict(status='complete' if done else 'not_started')))


@pytest.fixture
def face(monkeypatch, tmp_path): return Facebook(monkeypatch, tmp_path)


def _due(n=1): return [dict(fb.item(_post(i, 5000, 'k%d · x · m%d' % (i, i)), 'dish', NOW - timedelta(minutes=5))) for i in range(n)]


def test_uploading_makes_nothing_public(face):
    posts = _due()
    assert fb.upload(posts, CFG, NOW) == 0
    assert posts[0]['status'] == 'uploaded' and posts[0]['video_id'] == '500' and face.public == []
    assert fb.publish(posts, CFG, NOW) == 0
    assert posts[0]['status'] == 'published' and face.public == ['500'] and posts[0]['link'].endswith('/reel/500/')
    fb.upload(posts, CFG, NOW); fb.publish(posts, CFG, NOW)
    assert face.public == ['500'] and face.uploaded == ['500']


def test_an_answer_that_never_came_is_asked_for_not_posted_again(face):
    posts = _due(); fb.upload(posts, CFG, NOW); face.drop_finish = True
    assert fb.publish(posts, CFG, NOW) == 1 and posts[0]['status'] == 'uploaded'
    assert fb.publish(posts, CFG, NOW + timedelta(minutes=30)) == 0
    assert posts[0]['status'] == 'published' and face.public == ['500']


def test_a_refusal_is_dropped_after_three_tries_and_the_next_one_still_goes(face):
    posts = _due(); face.refuse = 'video_reels'
    for _ in range(3): assert fb.upload(posts, CFG, NOW) == 1
    assert posts[0]['status'] == 'dropped' and 'code 200' in posts[0]['error']
    face.refuse = None; posts += _due()
    assert fb.upload(posts, CFG, NOW) == 0 and posts[1]['status'] == 'uploaded'


def test_a_slot_long_gone_is_not_sent(face):
    posts = _due(); fb.upload(posts, CFG, NOW + timedelta(hours=7))
    assert posts[0]['status'] == 'dropped' and face.uploaded == []


def test_a_token_never_reaches_an_error(monkeypatch):
    class R:
        status_code = 400
        def json(self): return dict(error=dict(message='bad token SECRET', code=190))
    monkeypatch.setattr(fb.requests, 'request', lambda *a, **k: R())
    with pytest.raises(fb.Refused) as e: fb.call('GET', 'me', 'SECRET')
    assert 'SECRET' not in str(e.value) and '190' in str(e.value)


def test_numbers(face):
    posts = [dict(p, status='published', video_id='5', published=NOW.isoformat()) for p in _due()]; cfg = json.loads(json.dumps(CFG))
    assert fb.numbers(posts, cfg, NOW) == 0
    assert posts[0]['m'] == dict(views=1234, watch_ms=7000, likes=3) and cfg['pages'][0]['followers'] == 3


@pytest.mark.parametrize('over,verdict', [(7, 'add pages'), (4, 'two more weeks'), (2, 'stop')])
def test_the_verdict(over, verdict):
    posts = [dict(fb.item(_post(i, 5000), 'dish', NOW), status='published', published=(NOW - timedelta(days=3)).isoformat(), m=dict(views=2000 if i < over else 100)) for i in range(28)]
    assert fb.report(posts, [], CFG, NOW)['dish']['verdict'] == verdict
    assert fb.report(posts[:10], [], CFG, NOW)['dish']['verdict'] == 'too early'


# ---- apart from Instagram, and off until it is switched on

def test_nothing_is_sent_while_it_is_off(monkeypatch, tmp_path, capsys):
    off = tmp_path / 'c.json'; off.write_text(json.dumps(dict(CFG, live=False))); posts = tmp_path / 'p.json'; posts.write_text(json.dumps(_due()))
    monkeypatch.setattr(fb, 'CONFIG', off); monkeypatch.setattr(fb, 'POSTS', posts); monkeypatch.setattr(fb, 'call', lambda *a, **k: pytest.fail('asked Facebook'))
    for do in ('plan', 'upload', 'publish'): assert fb.main([do]) == 0
    assert json.loads(posts.read_text())[0]['status'] == 'queued'


def test_it_shares_nothing_with_the_instagram_publisher():
    for f in list((ROOT / 'src').rglob('*.py')) + [ROOT / 'accounts.yaml', ROOT / '.github/workflows/publish.yml']: assert 'FB_TOKEN' not in f.read_text()
    flow = (ROOT / '.github/workflows/fb_mirror.yml').read_text()
    assert 'IG_TOKEN' not in flow and yaml.safe_load(flow)['concurrency']['group'] == 'fb-mirror'
    up, out = flow.index('fb_mirror.py upload'), flow.index('fb_mirror.py publish')
    assert up < flow.index('facebook: uploaded') < out                  # the ids are on main before anything is public


def test_the_pages_are_ours():
    ids = {str(a['channel_id']): a.get('handle') for a in yaml.safe_load((ROOT / 'accounts.yaml').read_text())['accounts']}
    for p in json.loads((ROOT / 'cqconnect/facebook.json').read_text())['pages']: assert ids[p['ig_id']] == p['page']


def test_the_connect_page_asks_only_for_page_permissions():
    code = (ROOT / 'cqconnect/worker.js').read_text()
    asked = re.search(r"FB_SCOPES = '([^']+)'", code)[1].split(',')
    assert set(fb.NEEDS) <= set(asked) and 'read_insights' in asked and not [s for s in asked if s.startswith('instagram')]
    assert "set_secret('FB_TOKEN'" in Path(cp.__file__).read_text()


def test_the_connect_page_keeps_a_token_only_when_it_can_post(tmp_path):
    """Runs the worker itself, with Facebook played by a function."""
    js = tmp_path / 't.mjs'; (tmp_path / 'worker.mjs').write_text((ROOT / 'cqconnect/worker.js').read_text())
    js.write_text('''
import w from './worker.mjs'; import fs from 'fs';
const pem = fs.readFileSync(%s, 'utf8'); const kv = new Map();
const env = { META_APP_SECRET: 's', CONNECT_KV: { get: async (k) => kv.get(k) ?? null, put: async (k, v) => { kv.set(k, v); }, list: async () => ({ keys: [] }) } };
let perms, tasks;
globalThis.fetch = async (u) => { u = String(u); const j = (b) => new Response(JSON.stringify(b));
  if (u.endsWith('public.pem')) return new Response(pem);
  if (u.endsWith('facebook.json')) return j({ pages: [{ ig_id: '1', name: 'Dish' }] });
  if (u.includes('/oauth/access_token')) return j({ access_token: 'TOKEN' });
  if (u.includes('/me/permissions')) return j({ data: perms.map((p) => ({ permission: p, status: 'granted' })) });
  if (u.includes('/me/accounts')) return j({ data: [{ tasks, instagram_business_account: { id: '1' } }] });
  throw new Error(u); };
const go = async (path) => { const r = await w.fetch(new Request('https://connect.example' + path), env); return [r.status, await r.text()]; };
const [, first] = await go('/connect/fb'); const state = decodeURIComponent(first.match(/state=([^"&]+)/)[1]);
const back = '/connect/callback?code=c&state=' + encodeURIComponent(state); const out = {};
perms = ['pages_show_list']; tasks = ['CREATE_CONTENT']; out.noPermission = [(await go(back))[0], kv.size];
perms = ['pages_manage_posts']; tasks = ['ANALYZE']; out.noPage = [(await go(back))[0], kv.size];
tasks = ['CREATE_CONTENT']; const ok = await go(back); out.good = [ok[0], [...kv.keys()].some((k) => k.startsWith('item:')), JSON.stringify([...kv.values()]).includes('TOKEN'), ok[1].includes('TOKEN')];
out.privacy = (await go('/connect/privacy'))[1].includes('Facebook');
console.log(JSON.stringify(out));
''' % json.dumps(str(ROOT / 'cqconnect/public.pem')))
    r = subprocess.run(['node', str(js)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == dict(noPermission=[400, 0], noPage=[400, 0], good=[200, True, False, False], privacy=True)
