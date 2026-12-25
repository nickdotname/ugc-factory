"""The bio-link numbers are asked for every three hours, not at every run (Cloudflare's daily list allowance)."""
import json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dash_data as dd  # noqa: E402


def test_taps_are_asked_for_every_three_hours(monkeypatch):
    asked = []
    monkeypatch.setattr(dd, '_get', lambda url: asked.append(url) or json.dumps({'2026-12-25': {}, 'last': {}}))
    first = dd.taps({})
    assert len(asked) == 1
    kept = dict(accounts=[dict(name=n, **r) for n, r in first.items()])
    assert dd.taps(kept) == first and len(asked) == 1
    old = (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat(timespec='seconds')
    for a in kept['accounts']: a['taps_at'] = old
    dd.taps(kept)
    assert len(asked) == 2
