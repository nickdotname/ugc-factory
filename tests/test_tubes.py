"""studio/tubes_video.py (physics.bounce.lab, style `tubes`): the tubes are the song's own melody, and nothing else plays."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]


def test_tubes_is_wired_and_plays_only_the_song():
    src = (REPO / 'studio' / 'tubes_video.py').read_text()
    assert 'tinysoundfont' not in src and 'TUNES' not in src            # one song a video, no piano (Dylan, 2026-12-19)
    assert "VISUAL['tubes'] = 'tubes_video.py'" in (REPO / 'studio' / 'nightly.py').read_text()
    assert 'tubes' in (REPO / '.github' / 'workflows' / 'studio.yml').read_text()
    html = (REPO / 'studio' / 'animkit' / 'skills' / 'marble' / 'tubes.html').read_text()
    assert "hf-seek" in html and "side = -side" in html                 # seekable, and the run switches sides
