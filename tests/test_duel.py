"""studio/duel_video.py (earth.data.live, style `duel`): the US map duels; every number from a sourced data file."""
import json, re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)
DATA = REPO / "studio" / "data" / "duel"


def test_data_files_are_sourced_and_complete():
    states = json.loads((REPO / "studio" / "data" / "us_states.json").read_text())["states"]
    assert len(states) == 51
    files = sorted(DATA.glob("*.json")); assert len(files) >= 3
    for f in files:
        d = json.loads(f.read_text())
        assert d["kind"] in ("duel", "most") and d["source"] and d["source_short"] and d["dates"], f.name
        tables = [d["counts"]] if d["kind"] == "most" else [d["counts"][s["key"]] for s in d["sides"]]
        for t in tables:
            assert set(t) == set(states), f.name
            assert all(isinstance(v, int) and v >= 0 for v in t.values()), f.name
    np_ = json.loads((DATA / "national_parks.json").read_text())["counts"]
    assert np_["CA"] == 9 and np_["AK"] == 8 and np_["UT"] == 5 and sum(np_.values()) == 65   # 61 parks in states, 4 cross a line


@pytest.fixture(scope="module")
def DV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("duel_video")


@pytest.mark.parametrize("pair", ["pharmacy", "national_parks"])
def test_frames_and_reveal(DV, pair):
    DV.K.FORCED.update(pair=pair, palette="paper", order="suspense", credit="persistent")
    try: v = DV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 44.0)
    finally: DV.K.FORCED.clear()
    assert 12 * DV.FPS <= v.n <= 21 * DV.FPS
    assert all(0 <= t < v.reveal for c, t in v.at.items() if v.mode == "duel")
    assert v.reveal <= v.n - 3 * DV.FPS
    assert set(v.at) == set(v.codes)
    f = v.frame(v.reveal + 12); assert f.shape == (DV.H, DV.W, 3)
    if pair == "pharmacy":
        w, a, b = v.result(); assert (a, b) == (25, 26) and w == "walgreens"
    for line in (REPO / "campaigns" / "earth_data" / "captions" / "duel.txt").read_text().split("---"):
        assert not BAIT.search(line)
