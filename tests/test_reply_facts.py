"""studio/reply_facts.py: a reply only says what is true of the video it is under (2026-12-26, Dylan: "it still seems to
not understand the video. B8 is not the corner")."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "studio"))
import replies as R          # noqa: E402
import reply_facts as F      # noqa: E402

GENERAL = json.loads((ROOT / "studio" / "reply_context.json").read_text(encoding="utf-8"))
SPIN = {"style": "oddone", "knobs": {"kind": "spin", "level": "three", "field": "scatter"}, "plan": {"caption": "one guy turns the wrong way", "answer": "G2, C6, E2"}}


def post(style, knobs=None, plan=None):
    return F.Post(style, {"style": style, "knobs": knobs or {}, "plan": plan or {}}, GENERAL)


def answer(p, comment, *model, monkeypatch):
    """What is sent when the model says each of `model` in turn."""
    said = iter(model + ("SKIP",)); asked = []
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: asked.append(prompt) or next(said))
    return R.ai_reply("tests8_ig", "a caption", comment, "Talk", "1", "k", about=p, song=False), asked


def test_the_grid_is_the_one_that_was_drawn():
    p = F.Post("oddone", SPIN, GENERAL)
    assert "level 1 has columns A to H and rows 1 to 10" in p.about and "level 3 has columns A to J" in p.about
    bars = post("oddone", {"kind": "bars", "level": "three"})
    assert "columns A to J and rows 1 to 13" in bars.about and "columns A to H and rows 1 to 10" in post("oddone", {"kind": "clocks"}).about
    assert "reply_facts.grid(kind, n)" in (ROOT / "studio" / "oddone_video.py").read_text(encoding="utf-8")    # one table for both


def test_where_a_square_is():
    said, true, on = F.where(SPIN, "B8")
    assert on and "column 2 from the left and row 8 from the top" in said and "not a corner" in said and "corner" not in true and "edge" not in true
    assert "corner" in F.where(SPIN, "a1")[1]
    assert "corner" not in F.where(SPIN, "H10")[1]                           # a corner on level 1 only
    assert "Only level 3 has" in F.where(SPIN, "J5")[0]
    assert not F.where(SPIN, "K4")[2] and F.squares("8b") == [("B", 8)] and F.squares("a 10/10 video") == []


def test_b8_is_not_the_corner(monkeypatch):
    p = F.Post("oddone", SPIN, GENERAL)
    got, asked = answer(p, "B8", "the forbidden corner piece. bold choice", "B8. no explanation", monkeypatch=monkeypatch)
    assert got == "B8. no explanation" and "corner" in asked[1].rsplit("Your last try", 1)[1]
    for bad in ("the forbidden corner piece. bold choice", "top row believer", "living on the edge", "row 3 loyalist", "level 4 will fix you", "C4 is right there",
                "the green one has feelings", "nope, bold though", "E7 is feeling rebellious today", "B8 looks suspicious", "getting warmer"):
        assert answer(p, "B8", bad, bad, monkeypatch=monkeypatch)[0] is None, bad
    for good in ("bottom left, no explanation", "second column ok", "just B8", "B8 ok"):
        assert answer(p, "B8", good, monkeypatch=monkeypatch)[0] == good, good
    assert answer(p, "K4", "K4 with confidence", monkeypatch=monkeypatch) == (None, [])      # no such square: saying anything would judge it
    assert answer(p, "is the corner one up to something", "that corner has a lawyer", monkeypatch=monkeypatch)[0]    # they said corner


def test_answers_never_reach_the_model():
    about = [F.Post("oddone", SPIN, GENERAL).about, post("mystery", {"thing": "octopus"}).about, post("reveal", {"country": "Chile"}).about,
             post("marble", {"animal": "duck"}).about, post("missed", {"act": "sofa", "change": "kitchen-sea"}, {"answer": 4, "count": 5, "caption": "dont lose the fish"}).about,
             post("follow", {"thing": "disco"}, {"answer": 3}).about, post("depth", {"shape": "bolt"}).about]
    for secret in ("G2", "C6", "E2", "octopus", "Chile", "duck", "sofa", "sea", "bolt"):
        assert all(secret not in a for a in about), secret
    race = post("vacuum", {"winner": "greedy", "lineup": "greedy+nearest+rows+spiral"}, {"winner": "greedy"}).about
    assert "winner" not in race and "neat rows from a map" in race and race.index("dirtiest") < race.index("spiral")       # by name, not by place
    assert "scatter" not in about[0] and "three" not in about[0].replace("three levels", "")                                # our own words for looks stay ours


def test_other_formats_say_what_is_there(monkeypatch):
    assert "Left is the drums, right is the bass" in post("sides", {"game": "parts"}, {"sides": ["drums", "bass"]}).about
    assert "blue" in post("mazedash", {}, {"lineup": ["left", "right", "dfs", "coin"]}).about
    assert "how many they counted" in post("tests8", {"test": "count"}).about and "swings back" in post("illusion", {"kind": "ames"}).about
    assert "he has work" in post("notes_her", {}, {"caption": "a handprint. he has work"}).about
    assert "montserrat" not in post("producer", {}, {"caption": "montserrat"}).about                                        # a font, not words on screen
    race = post("vacuum")
    assert answer(race, "why did you miss a spot", "top left. it haunts me", "it haunts me", monkeypatch=monkeypatch)[0] == "it haunts me"
    assert answer(race, "why did the orange one give up", "orange has a family to think about", monkeypatch=monkeypatch)[0]


def test_a_skip_is_never_posted():
    assert R.clean_ai("“ok” SKIP") is None and R.clean_ai("SKIP.") is None        # went out on digital.petri.dish on 2026-12-26
    assert R.clean_ai("you can't skip leg day") == "you can't skip leg day"


def test_most_posts_have_their_facts():
    outbox = [json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "outbox").glob("igo-*.json")]
    new = [o for o in outbox if o.get("media_id") and str(o.get("published_at")) > "2026-11-26"]
    if len(new) < 100: pytest.skip("not enough posts here")
    known = R.post_context()
    assert sum(str(o["media_id"]) in known for o in new) > 0.8 * len(new)            # 98% on 2026-12-26, 74% before


def test_a_hand_posted_file_says_its_style():
    assert F.style_of("band/bandtake_talk.mp4", GENERAL) is None or "bandtake" in GENERAL
    assert F.style_of("samples/bodybeat-wink.mp4", GENERAL) == "bodybeat" and F.style_of("x/lowpoly.mp4", GENERAL) == "lowpoly"
    assert F.style_of("raceway.mp4", GENERAL) is None and F.style_of("", GENERAL) is None


def test_a_reply_never_says_where_the_odd_one_is(monkeypatch):
    """2026-12-26, rotation.illusions: "they're blending in by hanging out with the text", when the odd boat is never near the text."""
    boats = post("spinodd", plan={"line": "One of these boats is turning the wrong way."})
    for bad in ("they’re blending in by hanging out with the text", "he's hiding by the title", "the odd one is right next to the words", "it's just sitting there"):
        assert F.places_it(bad), bad
        assert answer(boats, "is it the one up there", bad, monkeypatch=monkeypatch)[0] is None
    for good in ("you counted out loud, didn't you", "you sound extremely sure. illusions beware", "that's a bold E7, not even a hesitation", "take your time, it's friday"):
        assert not F.places_it(good), good
    assert answer(boats, "how many are there", "you counted out loud, didn't you", monkeypatch=monkeypatch)[0] == "you counted out loud, didn't you"
    assert answer(post("plow"), "where is the green one", "he's hiding from his boss", monkeypatch=monkeypatch)[0]          # only in a hunt


def test_a_film_made_by_hand_has_its_own_facts(tmp_path):
    (tmp_path / "outbox").mkdir(); (tmp_path / "studio").mkdir()
    (tmp_path / "studio" / "reply_videos.json").write_text(json.dumps({"igo-11111111": "a pigeon after his bagel"}), encoding="utf-8")
    for n, more in (("1", {}), ("2", {"about": "a door that is a fridge"}), ("3", {}), ("4", {"style": "plow"})):
        d = {"id": "igo-%s-0" % (n * 8), "media_id": n, "video_url": "x", **more}
        (tmp_path / "outbox" / ("igo-%s.json" % n)).write_text(json.dumps(d), encoding="utf-8")
    known = F.posts(str(tmp_path), GENERAL)
    assert known["1"].about == "a pigeon after his bagel" and known["2"].about == "a door that is a fridge"
    assert "3" not in known and known["4"].about.startswith("snow plows")


def test_the_films_own_sentences():
    films = json.loads((ROOT / "studio" / "reply_videos.json").read_text(encoding="utf-8"))
    ids = {f.name[:12] for f in (ROOT / "outbox").glob("igo-*.json")}
    assert all(len(k) == 12 and k.startswith("igo-") and 20 < len(v) < 400 for k, v in films.items())
    if len(ids) > 100: assert len(set(films) & ids) > 0


def test_a_dish_says_how_its_lines_are_made():
    star = post("satisfy", {"scene": "groove", "pattern": "star"}).about
    assert "computer simulation" in star and "zigzags because the comb slides in and out" in star and "zigzag" not in post("satisfy", {"scene": "groove", "pattern": "rings"}).about
