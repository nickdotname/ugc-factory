"""Evil Close Quarters opens with a plane, not music (Dylan, 2026-12-27): no video starts there."""
import json, pathlib, sys
import pytest

S = pathlib.Path(__file__).resolve().parents[1] / 'studio'


def test_the_plane_is_marked_and_refused():
    song = json.loads((S / 'songs' / 'evil-close-quarters' / 'song.json').read_text(encoding='utf-8')); assert song['not_music'] == [[0, 11.55]] and song['sections'][0]['start'] >= 11.5
    pytest.importorskip('librosa'); pytest.importorskip('soundfile'); sys.path.insert(0, str(S / 'mathviz')); import beat
    with pytest.raises(SystemExit): beat.music_only(song, 0.0, 16.0)
    beat.music_only(song, 11.3, 30.0); beat.music_only({'title': 'x'}, 0, 9)
