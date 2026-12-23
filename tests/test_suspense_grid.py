"""corner / claw: a late section of a song whose counted beats stop early still gets a grid (Notta Problem failed a night, 2026-12-23)."""
import glob, json, os, sys
STUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio')
sys.path.insert(0, STUDIO)
import pytest
S = pytest.importorskip('suspense_video')


def test_every_section_of_every_song_has_a_landing():
    for f in glob.glob(os.path.join(STUDIO, 'songs', '*', 'song.json')):
        with open(f, encoding='utf-8') as h: song = json.load(h)
        for x in song['sections']:
            a, beats, land = S.grid(song, x['start'], 15.6)
            assert abs(land - 15.6) < 4 and beats[-1] > land, (song['slug'], x['id'])
