"""studio/held_video.py: the real line, the real timetable, and a song that stops exactly where the train does."""
import re, sys
from pathlib import Path
import pytest
np = pytest.importorskip("numpy"); pytest.importorskip("soundfile"); pytest.importorskip("librosa")
import yaml
REPO = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(REPO / "studio"), str(REPO / "studio" / "mathviz")]
import held_video as H


@pytest.fixture(scope="module")
def ride(): return H.Ride(1)


def test_the_l_is_the_l(ride):
    tt, n = H.timetable(H.NIGHTS['L']['ends'], len(H.L))
    assert len(H.L) == 24 and n > 200 and tt[-1] == 37 and tt[ride.h] == 28 and H.L[ride.h][0] == 'Bedford Av'
    b = ride.bt; assert all(y - x >= 1 for x, y in zip(b, b[1:])) and all(x * 2 == int(x * 2) for x in b)


def test_the_clock_and_the_hold(ride):
    F = ride.spec['F']; a, z = (int(q * H.BEAT * H.FPS) + 1 for q in ride.held)
    assert F[0]['clock'] == 20 and len({f['x'] for f in F[a:z - 1]}) == 1 and F[z + 30]['x'] > F[z]['x'] and F[a]['clock'] > 0 > F[z]['clock']      # it stands still, and the clock passes zero meanwhile
    assert abs(ride.t0 + ride.held[0] * H.BEAT - H.NIGHTS['L']['resume']) < 1e-9      # the song goes on from the sample it stopped at
    on = (H.NIGHTS['L']['resume'] - H.PHASE) / H.BEAT; assert abs(on - round(on)) < .01
    assert [f['strike'] for f in F if 'strike' in f][0] == '28.7'


def test_wired_and_live():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['held'] = 'held_video.py'; WHOLE |= {'held'}" in src and re.search(r"OWN_SOUND \|= \{[^}]*'held'", src)
    assert re.findall(r"^(?:NIGHTS = \{|          )'(\w+)': dict\(line=", (REPO / "studio" / "held_video.py").read_text(encoding="utf-8"), re.M) == list(H.NIGHTS)
    t = [x for x in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if x["style"] == "held"]
    assert len(t) == 1 and t[0]["campaign"] == "nyc_daily" and not t[0].get("paused")
    cap = (REPO / "campaigns" / "nyc_daily" / "captions" / "held.txt").read_text(encoding="utf-8")
    assert len([b for b in cap.split('---') if b.strip()]) >= 4 and not re.search(r"comment|tag a|like if|follow|share", cap.lower())
