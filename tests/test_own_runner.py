"""The heavy pages render on studio runs of their own (2026-12-20)."""
import os
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def test_own_runner_campaigns_exist_and_are_dispatched():
    yaml = pytest.importorskip('yaml')
    cfg = yaml.safe_load(_rd('studio', 'nightly.yaml'))
    own = cfg.get('own_runner') or []
    assert 'lowpoly_stories' in own
    camps = {t['campaign'] for t in cfg['targets']}
    assert set(own) <= camps
    for c in own:
        assert os.path.exists(os.path.join(REPO, 'campaigns', c, 'config.yaml'))
    pub = _rd('.github', 'workflows', 'publish.yml')
    assert "own_runner" in pub and 'studio.yml --ref main -f campaign="$c"' in pub
    assert '11:30) gh workflow run render.yml' in pub
    assert "camp in set(cfg.get('own_runner') or [])" in _rd('studio', 'nightly.py')
