"""The show (@the.loose.change): what an episode in studio/show/episodes.py has to hold before it is read or drawn."""
import json, os, re, sys
from pathlib import Path

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))
from show import episodes as EP  # noqa: E402

PAGE = Path(ROOT, "studio/animkit/skills/clay/clay.html").read_text(encoding="utf-8")
KEY = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())  # noqa: E731

SAY = lambda line: line.replace("{n}", "three hundred and twelve").replace("{m}", "three hundred and eleven")  # noqa: E731


DAYS = EP.E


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
    assert votes == (["A", "B", "how"] if day < 3 or day >= 6 else ["ask", "how"]) and len(EP.VOTE[day]) == len(votes) - 1
    moments = {m["id"]: m["slug"] for m in json.loads(Path(ROOT, "studio/punchlines.json").read_text(encoding="utf-8"))["moments"]}
    songs = [para for para in DAYS[day] if para[0] == "song"]
    assert len(songs) == 1 and all(i in moments for i in songs[0][1])
    words = sum(len(line.split()) for line, _ in shots(day) if line)
    lo, hi = (180, 235) if day < 6 else (180, 290)      # from day 6 (Dylan, 2026-12-27: "more to actually happen") up to about 80 s, a new picture every 1.5 s
    assert lo <= words <= hi, "a minute of telling; from day 6 up to about 80 s"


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
                assert c == "{n}" or spoken.count(KEY(word)) == int(nth or 1), ("said twice: word#2 is the second time", line, c)


@pytest.mark.parametrize("day", sorted(DAYS))
def test_the_page_can_draw_every_shot(day):
    for _, x in shots(day):
        if "prop" in x:
            kind = x["prop"].split(":")[0]
            assert "k === '%s'" % kind in PAGE or "\n  %s(q" % kind in PAGE, x["prop"]
        if "cam" in x:
            assert re.search(r"\b%s: \[\[" % x["cam"], PAGE), x["cam"]
        for who, (act, *_) in (x.get("cast") or {}).items():
            assert who in ("red", "blue", "gary") + (("mrs", "groom", "dead") if EP.SHOW.get(day, {}).get("extra") else ()) and "a === '%s'" % act in PAGE, act


def test_the_day_opens_on_the_count_it_was_left_at():
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import show_video as SV
    SV.DAY = 2
    assert SV.fill("{m}", 340) == str(EP.WAS[2])
    SV.DAY = 1
    assert SV.fill("{m}", 312) == "311"


@pytest.mark.parametrize("day", sorted(d for d in EP.E if d >= 3))
def test_a_stranger_gets_the_stakes_first_and_one_question_last(day):
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import show_video as SV
    SV.DAY = day
    said = [SV.say(line, 312) for line, _ in shots(day) if line]
    if day >= 6:      # the debt and the corner first; two choices and what a like does last
        first = " ".join(line for line, _ in EP.E[day][0])
        assert len(first.split()) <= 24 and "landlord" in first and "like and comment" not in " ".join(said[:-1])
        assert "like and comment gives the band one dollar" in said[-1] and EP.CAPTION[day].startswith("Follow @close__quarters") and "Tomorrow" in " ".join(said[-5:]) and not re.search(r"[{}]", " ".join(said))
        return
    top = " ".join(said[:len(EP.E[day][0])])
    assert SV.words_of(31 - day) + " days" in " ".join(said[:2])
    assert SV.words_of(31 - day) + " days" in top
    assert "thousand followers" in top and "landlord" in top and "practice room" in top
    assert "?" in EP.VOTE[day][0] and "top comment" in said[-1] and not re.search(r"[{}]", " ".join(said))
    assert EP.CAPTION[day].startswith("Follow @close__quarters") and "%d days" % (31 - day) in EP.CAPTION[day] and "top comment" in EP.CAPTION[day]


def test_a_short_or_torn_picture_is_caught(tmp_path):
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import shutil, subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    import show_video as SV
    make = lambda name, vf: subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=0x0d0e12:s=108x192:r=30:d=1", "-vf", vf, "-pix_fmt", "yuv420p", str(tmp_path / name)], check=True)  # noqa: E731
    make("ok.mp4", "null"); make("torn.mp4", "drawbox=y=150:h=42:color=black:t=fill:enable='between(n,10,12)'")
    assert SV.faults(str(tmp_path / "ok.mp4"), 30) == ""
    assert "30 of 40" in SV.faults(str(tmp_path / "ok.mp4"), 40)
    assert "torn" in SV.faults(str(tmp_path / "torn.mp4"), 30)


def test_a_bad_stretch_is_drawn_again_in_halves(tmp_path, monkeypatch):
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import types
    import show_video as SV
    asked = []

    def run(cmd, **_):
        if cmd[0] == sys.executable:
            sp = json.loads(Path(cmd[2]).read_text(encoding="utf-8")); asked.append((round(sp["from"] * 30), round(sp["span"] * 30))); Path(sp["out"]).write_text("x")
        return types.SimpleNamespace(stdout="", stderr="")
    monkeypatch.setattr(SV.subprocess, "run", run); monkeypatch.setattr(SV, "faults", lambda path, want: "torn" if want == 50 and len(asked) == 1 else "")
    SV.draw_part(dict(dur=200 / 30), 1, str(tmp_path))
    assert asked == [(50, 50), (50, 25), (75, 25)]


def test_a_song_that_starts_too_late_gets_a_lead_in_on_the_beat(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy"); sf = pytest.importorskip("soundfile")
    import show_video as SV
    sr, beats = 8000, [.3 + .5 * k for k in range(80)]
    y = np.zeros(sr * 40)
    for b in beats:
        y[int(b * sr):int(b * sr) + 40] = .5
    sf.write(str(tmp_path / "master.wav"), y, sr)
    monkeypatch.setattr(SV.VO, "stems_of", lambda d: None)
    f, stems, start = SV.lead_in(str(tmp_path), -7.0, 30.0, str(tmp_path), beats)
    z = sf.read(f)[0]; on = np.nonzero(np.diff((z > .2).astype(int)) == 1)[0] / sr
    assert start == 0 and stems is None and len(z) / sr >= 30
    assert np.allclose(np.diff(on), .5, atol=.01) and min(abs(on - 7.3)) < .01
    assert SV.lead_in(str(tmp_path), 3.0, 30.0, str(tmp_path), beats)[2] == 3.0


def test_a_pose_the_runner_always_tears_is_held_over(tmp_path):
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import shutil, subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    import show_video as SV

    def make(name, when):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=0x0d0e12:s=108x192:r=30:d=1", "-vf",
                        "drawbox=y=150:h=42:color=black:t=fill:enable='%s'" % when, "-pix_fmt", "yuv420p", str(tmp_path / name)], check=True)
        return str(tmp_path / name)
    for when in ("between(n,10,11)", "lt(n,2)", "gte(n,28)"):
        f = make("a.mp4", when); assert SV.torn(f)[0]
        assert SV.mend(f) and SV.faults(f, 30) == ""
        os.remove(f)
    assert not SV.mend(make("b.mp4", "between(n,5,20)")), "half a second is not one pose"


def test_the_light_that_is_squeezed_is_opened_again():
    """clay.html squeezes the light before a pixel's samples are averaged; without the other half the picture is grey."""
    assert PAGE.count("gl_FragColor.rgb /= 1. + max(") == 1 and PAGE.count("a /= max(1. - max(") == 1
    assert "was = 'a = a * 1.02;'" in PAGE and PAGE.count("a = a * 1.02;") == 2      # the line it opens before is still there
    assert "dFdx(cl)" not in PAGE, "bumps from dFdx(height) come out in 2x2 blocks"


def test_a_swear_in_the_song_is_printed_with_stars():
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import show_video as SV
    assert [SV.clean(w) for w in ("bitch", "fuckin'", "Shit", "cool", "degrees")] == ["b****", "f***in'", "S***", "cool", "degrees"]


def test_all_clay_shares_one_shader():
    assert "m.customProgramCacheKey = () => 'clay';" in PAGE, "a program a lump runs a big set out of memory"
