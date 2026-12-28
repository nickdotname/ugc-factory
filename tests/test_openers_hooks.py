"""The cold openers' switch and every gags verse's hook line: no numpy here, so the tests job always runs them (the rest is in test_openers3d.py)."""
import json, os
import pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.path.join(REPO, "studio")
NAMES = ("glass", "phone", "balloon", "dominoes")


def load(*path):
    with open(os.path.join(S, *path), encoding="utf-8") as fh: return json.load(fh)


def secs(name): return load("openers3d", "clips", name, "clip.json")["pre"] / 30


def test_nightly_has_the_knob_and_it_is_off():
    with open(os.path.join(S, "nightly.yaml"), encoding="utf-8") as fh: T = yaml.safe_load(fh)["targets"]
    T = [t for t in T if t["style"] in ("cutout", "gags", "lyricmat")]; assert len(T) >= 3
    for t in T: assert set(t["dice"]["opener"]) == {"none", *NAMES}
    # Dylan's yes changes the numbers here: then half of them and no more
    for t in T: assert t["dice"] == T[0]["dice"] and t["dice"]["opener"]["dominoes"] == 0      # one line switches them all
    for t in T: d = t["dice"]["opener"]; assert d["none"] >= sum(v for k, v in d.items() if k != "none")


GAGS = [(slug, v) for slug, vs in load("gags.json").items() for v in vs if v.get("live")]
OFF_GRID = {"manuscript": 157.10}      # song.json has no beats: the drum hit measured on the stem


@pytest.mark.parametrize("slug,v", GAGS, ids=[v["key"] for _, v in GAGS])
def test_every_live_gags_verse_has_its_hook(slug, v):
    """The line the switch lands on: words of the live verse (Dylan has passed those), as they are sung there, on a beat, with enough film after it."""
    W = [w for _, ws in load("songs", slug, "lines.json") for w in ws]
    norm = lambda x: "".join(c for c in x.lower() if c.isalnum()); h = v["hook"]; line = [norm(w) for w in v["hook_line"].split()]
    k = next(i for i, (_, t) in enumerate(W) if abs(t - h) < .015); assert [norm(w) for w, _ in W[k:k + len(line)]] == line and len(line) >= 5
    last = next(t for w, t in W if t >= h and norm(w) == norm(v["last"]))
    assert v["t0"] <= h and W[k + len(line) - 1][1] <= last and v["t1"] - h >= 7      # inside the film, all of the line, 7 s left
    beats = [OFF_GRID[v["key"]]] if v["key"] in OFF_GRID else load("songs", slug, "song.json")["beat_times"]
    assert min(abs(b - h) for b in beats) <= .10
    assert v["opener"] in NAMES and v["opener"] != "dominoes" and secs(v["opener"]) + v["t1"] - h < 25.0 - .2
