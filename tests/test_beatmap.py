"""studio/beatmap.py: the beat grid in each song.json, and a tempo given by hand (2026-12-23: Subway Maintenance, 90, was stored as 119)."""
import json, sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("soundfile")
STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))


def test_a_tempo_given_by_hand_finds_the_beat_and_not_the_sixteenth_beside_it():
    import beatmap as B
    s = 60 / 90.0; at = lambda q: 0.12 + np.array([b * 4 * s + x * s / 4 for b in range(40) for x in q])
    snares = at([4, 12]); main = np.sort(np.r_[at([0, 3, 8, 10]), snares])          # kicks off the beat too; the backbeat says which sixteenth is the beat
    bpm, ph, R, med = B.fit16(main, snares, 90.0)
    assert abs(bpm - 90) < .011 and R > .95 and med < 2 and min((ph - 0.12) % s, (0.12 - ph) % s) < .005
    assert B.fit(main, 119.29)[2] < .35                                              # the search round the stored guess never sees it


@pytest.mark.parametrize("song", sorted(p.parent.name for p in STUDIO.glob("songs/*/song.json")))
def test_a_song_on_a_grid_has_even_beats_at_its_own_tempo(song):
    j = json.loads((STUDIO / "songs" / song / "song.json").read_text(encoding="utf-8")); fit = j.get("beat_fit") or {}
    if fit.get("method") != "grid": return                                           # followed beat by beat: uneven by design
    d = np.diff(j["beat_times"]); assert np.abs(d - 60 / j["tempo"]).max() < .003 and fit["R"] >= .35
    assert abs(j["offset_sec"] - j["beat_times"][0]) < .001


def test_subway_maintenance_is_at_90_to_the_end():
    j = json.loads((STUDIO / "songs" / "subway-maintenance" / "song.json").read_text(encoding="utf-8"))
    assert j["tempo"] == 90.0 and j["beat_times"][-1] > 175
