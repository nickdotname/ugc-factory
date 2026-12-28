"""THE FROG GAME and the streetlights film: the plans land where the songs do, and the page of `jump` is untouched without an episode."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(HERE, 'studio'), os.path.join(HERE, 'studio', 'animkit', 'skills', 'jump')]
import build_jump, frog_video as F, lights_video as L, pagetake as PT
from frog.episodes import CAPTION, E


def test_he_eats_on_the_drop():
    for n, ep in E.items():
        song = PT.song_of(os.path.join(HERE, 'studio', 'songs', ep['song'])); a, at, sp = F.plan(song, ep); dn = song.get('downbeats') or song.get('downbeat_times') or song['beat_times'][::4]
        assert min(abs(a + at(40) - d) for d in dn) < .06 and 18 < sp['dur'] < 35 and CAPTION[n]
        # level 1's eight jumps are `jump`'s own ten-times ladder; later levels write their own way (tests/test_frog.py)
        J = sp['jumps']; assert n != 1 or len(J) == 8 and all(x['t1'] == y['t0'] for x, y in zip(J, J[1:])) and J[-1]['t1'] == sp['pop'] and all(0 < j['hold'] < .8 for j in J)
        assert 'fl' not in ' '.join(ep['say'].values()) and 'fi' not in ' '.join(ep['say'].values())      # the pixel font reads them as an A


def test_an_episode_goes_into_the_page_and_jump_stays_without_one():
    assert 'EP = {' not in build_jump.page() and '@@' not in build_jump.page()
    p = build_jump.page('frog1'); assert 'EP = {' in p and 'FROG.lick' in p


def test_the_last_lamp_is_a_bar_line():
    song = PT.song_of(os.path.join(HERE, 'studio', 'songs', L.FILM['song'])); b = song['beat_times']; dn = song.get('downbeats') or song.get('downbeat_times') or b[::4]
    a = min(dn, key=lambda x: abs(x - L.FILM['start'])); i = min(range(len(b)), key=lambda k: abs(b[k] - a)); assert min(abs(b[i + 32] - d) for d in dn) < .06
