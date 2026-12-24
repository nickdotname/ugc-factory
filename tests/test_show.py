"""The show (@the.loose.change): what an episode in studio/show/episodes.py has to hold before it is read or drawn."""
import json, os, re, sys
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))
from show import episodes as EP  # noqa: E402

PAGE = Path(ROOT, "studio/animkit/skills/clay/clay.html").read_text(encoding="utf-8")
KEY = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())  # noqa: E731

SAY = lambda line: line.replace("{n}", "three hundred and twelve").replace("{m}", "three hundred and eleven").replace("{empty}", "six hundred and eighty-eight")  # noqa: E731


DAYS = {**{str(d): e for d, e in EP.E.items()}, **{"%d%s" % (d, s): e for d, b in EP.BOTH.items() for s, e in b.items()}}


def shots(day):
    for para in DAYS[day]:
        if para[0] == "song":
            for _, x in para[2] if isinstance(para[2], list) else [(0, para[2])]:
                yield None, x
        else:
            yield from para


@pytest.mark.parametrize("day", sorted(DAYS))
def test_an_episode_is_whole(day):
    votes = [x["vote"] for _, x in shots(day) if "vote" in x]
    assert votes == ["A", "B", "how"] and len(EP.VOTE[int(day.rstrip("AB"))]) == 2
    moments = {m["id"]: m["slug"] for m in json.loads(Path(ROOT, "studio/punchlines.json").read_text(encoding="utf-8"))["moments"]}
    songs = [para for para in DAYS[day] if para[0] == "song"]
    assert len(songs) == 1 and all(i in moments for i in songs[0][1])
    words = sum(len(line.split()) for line, _ in shots(day) if line)
    assert 180 <= words <= 235, "about a minute of telling"


@pytest.mark.parametrize("day", sorted(DAYS))
def test_every_cue_is_a_word_of_its_line(day):
    for line, x in shots(day):
        if line is None:
            continue
        said = {KEY(w) for w in line.replace("-", " ").split()}
        cues = [x["stamp"][2]] if "stamp" in x else []
        cues += x.get("cues", []) + [c for _, _, c in x.get("dm", [])] + ([x["count"]] if "count" in x else [])
        for c in cues:
            if isinstance(c, str):
                word, _, nth = c.partition("#")
                assert KEY(word) in said, (line, c)
                spoken = [KEY(w) for w in SAY(line).replace("-", " ").split()]
                assert c in ("{n}", "{empty}") or spoken.count(KEY(word)) == int(nth or 1), ("said twice: word#2 is the second time", line, c)


@pytest.mark.parametrize("day", sorted(DAYS))
def test_the_page_can_draw_every_shot(day):
    for _, x in shots(day):
        if "prop" in x:
            assert "k === '%s'" % x["prop"].split(":")[0] in PAGE, x["prop"]
        if "cam" in x:
            assert re.search(r"\b%s: \[\[" % x["cam"], PAGE), x["cam"]
        for who, (act, *_) in (x.get("cast") or {}).items():
            assert who in ("red", "blue", "gary") and "a === '%s'" % act in PAGE, act


def test_the_day_opens_on_the_count_it_was_left_at():
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import show_video as SV
    SV.DAY = 2
    assert SV.fill("{m}", 340) == str(EP.WAS[2])
    SV.DAY = 1
    assert SV.fill("{m}", 312) == "311"


def test_the_seats_say_the_true_number_whichever_way_it_goes():
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import show_video as SV
    SV.DAY = 3
    was = EP.WAS[3]
    for n, words in ((was, "nobody new"), (was + 1, "one new person sat"), (was + 4, "four new people sat"), (was - 1, "one person got up"), (was - 2, "two people got up")):
        assert words in SV.say("{arrive}", n)
    assert SV.fill("{empty} EMPTY", 312) == "688 EMPTY" and SV.say("{empty}", 312) == "six hundred and eighty-eight"
    for side in EP.BOTH[3].values():
        props = [x.get("prop", "") for para in side if para[0] != "song" for _, x in para]
        assert "hall:{n}" in props and "hall:{n};dogs" in props
        assert not re.search(r"[{}]", " ".join(SV.say(line, was) for para in side if para[0] != "song" for line, _ in para))
    assert "{n}" in EP.CAPTION[3] and EP.CAPTION[3].startswith("Follow @close__quarters")


def test_a_day_is_not_rendered_before_its_vote_is_read():
    for day, (side, w, l) in EP.WON.items():
        assert side in EP.BOTH[day] and w > l >= 0 and EP.E[day] is EP.BOTH[day][side]
    assert all(day in EP.WON or day not in EP.E for day in EP.BOTH)
