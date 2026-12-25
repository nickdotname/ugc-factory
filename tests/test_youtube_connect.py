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
