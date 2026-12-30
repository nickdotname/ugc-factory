"""No song has its singer taken out unless somebody talks; the three songs without one stay in (Dylan, 2026-12-29)."""
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding="utf-8") as fh:
        return fh.read()


def test_stare_and_afterglow_play_the_song_itself():
    src = _rd("studio", "stare_video.py")
    body = src[src.index("def sound("):src.index("def frame(")]
    assert "master" in body and "stems_of" not in body
    assert "'instrumental'" not in src and "'instrumental'" not in _rd("studio", "afterglow_video.py")


def test_split_ones_are_not_booked_and_the_songs_are_not_filtered():
    assert 'get("audio") == "instrumental"' in _rd("src", "cli.py")
    assert "_sung" not in _rd("studio", "nightly.py")
