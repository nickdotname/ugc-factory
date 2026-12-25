"""The YouTube half of the connect page: which secret a channel's token goes to, and that every slot reaches the jobs."""
from __future__ import annotations

import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import connect_pickup as cp  # noqa: E402

CHANNELS = json.loads((ROOT / 'cqconnect' / 'youtube.json').read_text())['channels']


def test_each_channel_has_a_slot_of_its_own():
    assert len({c['id'] for c in CHANNELS}) == len({c['secret'] for c in CHANNELS}) == len(CHANNELS)
    for c in CHANNELS:
        assert re.fullmatch(r'UC[\w-]{22}', c['id']) and '.' not in c['handle']
        for job in ('publish', 'topup', 'metrics'):
            assert '%s: ${{ secrets.%s }}' % (c['secret'], c['secret']) in (ROOT / '.github/workflows' / (job + '.yml')).read_text()


def test_a_known_channel_is_saved_and_a_stranger_is_dropped(monkeypatch):
    saved = {}
    monkeypatch.setattr(cp, 'set_secret', lambda name, value: saved.__setitem__(name, value))
    item = dict(kind='youtube', token='t', client_id='i', client_secret='s', channel_id='UC' + 'x' * 22)
    cp.save_youtube(item)
    assert saved == {}
    cp.save_youtube(dict(item, channel_id=CHANNELS[0]['id']))
    assert saved == {'YT_CLIENT_ID': 'i', 'YT_CLIENT_SECRET': 's', CHANNELS[0]['secret']: 't'}


def _fake_cloudflare(monkeypatch, drop_policy=False):
    import cloudflare_setup as cf
    app = dict(id='A', aud='x', domain=cf.DASHBOARD, session_duration='24h', name='dashboard', type='self_hosted',
               policies=[dict(id='P', precedence=1, name='two people', decision='allow', include=[{'email': {'email': 'a'}}])])
    calls = []

    def call(method, path, body=None, kind='application/json'):
        calls.append((method, path, body))
        if path == '/accounts': return [dict(id='acc')]
        if path.endswith('/workers/scripts'): return [dict(id='other'), dict(id='page')]
        if path.endswith('/other/settings'): return dict(bindings=[])
        if path.endswith('/page/settings'): return dict(bindings=[dict(name=n) for n in (cf.STORE, 'META_APP_SECRET', 'YT_CLIENT_SECRET')])
        if path.endswith('/access/apps'): return [app]
        if path.endswith('/access/apps/A'):
            if method == 'PUT':
                sent = json.loads(body); app.update(session_duration=sent['session_duration'])
                assert sent['policies'] == [{'id': 'P', 'precedence': 1}] and 'aud' not in sent
                if drop_policy: app['policies'] = []
            return json.loads(json.dumps(app))
        return None
    monkeypatch.setattr(cf, 'call', call)
    monkeypatch.setenv('CLOUDFLARE_API_TOKEN', 't'); monkeypatch.setenv('YT_CLIENT_SECRET', 'hush')
    return cf, app, calls


def test_the_cloudflare_job_deploys_and_lengthens_the_sign_in(monkeypatch, capsys):
    cf, app, calls = _fake_cloudflare(monkeypatch)
    assert cf.main() == 0 and app['session_duration'] == cf.MONTH
    assert any(p.endswith('/page/content') and b'connect/yt' in b for _, p, b in calls if b)
    assert 'hush' not in capsys.readouterr().out


def test_a_lost_sign_in_rule_fails_the_job(monkeypatch):
    cf, _, _ = _fake_cloudflare(monkeypatch, drop_policy=True)
    assert cf.main() == 1
