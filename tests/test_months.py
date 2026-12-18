"""studio/roachrace/sim.py (algorithm.races `months`): 10 traps take 11 roaches, one each but one taking two, on beats."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'studio' / 'roachrace'))
import sim


def test_race_has_one_winner():
    beats = [k * 0.49 for k in range(64)]
    for seed in range(20):
        P = sim.plan(seed, beats, 31.5)
        dead = [v for e in P['events'] for v in e['victims']]
        assert len(P['events']) == 10 and len(dead) == 11 and len(set(dead)) == 11 and P['winner'] not in dead
        assert sum(len(e['victims']) == 2 for e in P['events']) == 1
        assert all(any(abs(e['t'] - b) < 1e-9 for b in beats) for e in P['events'])
        assert sim.alive_at(P, 31.4) == [P['winner']]


def test_wired():
    src = (REPO / 'studio' / 'nightly.py').read_text()
    assert "VISUAL['months'] = 'months_video.py'" in src
    assert 'months' in (REPO / '.github' / 'workflows' / 'studio.yml').read_text()
