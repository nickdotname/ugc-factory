"""THE FROG GAME: an episode's clock and words hold together (no numpy, nothing drawn)."""
import json, os, sys
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); STUDIO = os.path.join(ROOT, 'studio'); sys.path.insert(0, STUDIO)
from frog.episodes import CAPTION, E, NEXT


@pytest.mark.parametrize('n', sorted(E))
def test_episode(n):
    ep = E[n]; song = json.loads(__import__('pathlib').Path(os.path.join(STUDIO, 'songs', ep['song'], 'song.json')).read_text(encoding='utf-8'))
    assert os.path.exists(os.path.join(STUDIO, 'animkit', 'skills', 'jump', 'frog%d.js' % n)) and '{name}' in CAPTION[n] and n not in NEXT
    assert all(0 <= q <= ep['beats'] for _, q, _ in ep['fx'])
    end = ep['from'] + ep['beats'] * 60 / song['tempo']
    assert not any(a < end and ep['from'] < b for a, b in song.get('not_music', []))


def test_every_level_has_its_own_song(): assert len({e['song'] for e in E.values()}) == len(E)


def test_level_2_eats_on_the_drop():
    ep = E[2]; b = json.loads(__import__('pathlib').Path(os.path.join(STUDIO, 'songs', ep['song'], 'song.json')).read_text(encoding='utf-8'))['beat_times']; dn = b[::4]
    a = b.index(min(dn, key=lambda x: abs(x - ep['from']))); assert abs(b[a + 44] - 25.92) < .05      # where the song comes in (ring_video.DROPS)
