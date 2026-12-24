"""The arcade show (@retro.vibes.arcade, studio/quest): what an episode has to hold before it is read or drawn."""
import json, os, re, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))
np = pytest.importorskip("numpy"); pytest.importorskip("soundfile")      # the light test job has neither: studio-tests runs these
import cast, quest_video as Q, sfx  # noqa: E402,E401
from quest import episodes as EP  # noqa: E402

PAGE = os.path.join(ROOT, "studio", "animkit", "skills", "quest")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f: return f.read()


def lines(ep): return [(l, x) for p in ep["script"] if p[0] != "song" for l, x in p]


@pytest.mark.parametrize("day", EP.E)
def test_an_episode_stands_alone(day):
    ep = EP.E[day]; words = " ".join(l for l, _ in lines(ep)); first = " ".join(l for l, _ in ep["script"][0])
    assert "1998" in first and "lives" in first and "start over" in first                       # who, how long, or else
    assert not re.search(r"\b(dylan|nick|gary|pickleball|follow|like|tag|share)\b", (words + ep["title"] + EP.CAPTION.get(day, "").replace("@close__quarters", "")).lower())
    assert [x["vote"] for _, x in lines(ep) if "vote" in x] == ["A", "B"] and len(ep["vote"]) == 2 and "comments" in words
    assert 110 <= len(Q.spoken(words).split()) <= 180 and 0 < ep["lives"] <= 3
    assert sum(p[0] == "song" for p in ep["script"]) == 1                                       # the cheat code


@pytest.mark.parametrize("day", EP.E)
def test_the_pictures_are_there(day):
    ep = EP.E[day]; js = read(PAGE, "quest.js") + read(PAGE, ep["level"] + ".js"); at = set(re.findall(r"^AT\.(\w+) = ", js, re.M))
    song = next(p for p in ep["script"] if p[0] == "song")
    for x in [x for _, x in lines(ep)] + [song[2]]:
        assert x["at"] in at and len(x.get("cues", [])) >= max([int(n) + 1 for n in re.findall(r"\bc\((\d)\)", re.search(r"^AT\.%s = .*$" % x["at"], js, re.M).group(0))] or [0]), x["at"]
        assert all(n in sfx.NAMES for n, _, _ in x.get("fx", []))
    assert {"score", "desk", "freeze"} <= {x["at"] for _, x in lines(ep)} | {song[2]["at"]} or day != 1
    assert not re.search(r"Math\.random|Date\.now|performance\.now", js)                          # a frame depends on its time only


@pytest.mark.parametrize("day", [d for d in EP.E if os.path.exists(os.path.join(ROOT, "studio/quest/voice/day%d/read.json" % d))])
def test_the_reading_is_todays_words_and_fits(day):
    vdir = os.path.join(ROOT, "studio/quest/voice/day%d" % day); V = json.loads(read(vdir, "read.json"))
    assert [v["lines"] for v in V] == Q.script(day)
    line = next(p[1] for p in EP.E[day]["script"] if p[0] == "song"); m = next(m for m in json.loads(read(ROOT, "studio/punchlines.json"))["moments"] if m["id"] == line)
    m = dict(m, words=[(w.strip(".,"), m["hit"] + .2 * i) for i, w in enumerate(m["line"].split())])
    P = Q.layout(EP.E[day], {tuple(v["lines"]): v for v in V}, m, lambda w: (np.zeros(int(48000 * (next(v for v in V if v["wav"] == w)["heard"][-1][2] + .1))), 48000))
    assert 35 <= P["dur"] <= 55 and all(b["t0"] >= a["t0"] and abs(b["t0"] - a["t1"]) < .02 for a, b in zip(P["shots"], P["shots"][1:]))
    assert "1998" in " ".join(r["text"] for r in P["rows"]) and "nineteen" not in " ".join(r["text"] for r in P["rows"])


def test_nothing_is_live():
    assert cast.PAGES["quest"]["live"] is False and not re.search(r"style:\s*quest", read(ROOT, "studio", "nightly.yaml"))
