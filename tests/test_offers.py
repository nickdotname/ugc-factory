import json

from src.offers import RULES, offer_for, with_offer

RACES = "17841454673847359"
CAP = "same mower, same grass\n\N{HEADPHONE} Talk \u2013 @close__quarters #algorithms #lawnmower"


def on(tmp_path, mode):
    data = json.loads(RULES.read_text())
    for page in data["more"]:
        page["mode"] = mode
    path = tmp_path / "rules.json"
    path.write_text(json.dumps(data))
    return path


def test_only_these_videos_on_this_page_and_only_while_it_works(tmp_path):
    rules = on(tmp_path, "on")
    line, comment = offer_for(RACES, CAP, "a", rules)
    assert "Clean Up - Vacuum Simulator" in line and "CLEAN UP" in line and "CLEAN UP" in comment
    assert offer_for(RACES, "pool\n#algorithms #poolrobot", "a", rules) is None
    assert offer_for("1", CAP, "a", rules) is None
    assert offer_for(RACES, CAP, "a", on(tmp_path, "test")) is None
    assert offer_for(RACES, CAP, "a", tmp_path / "gone.json") is None


def test_the_other_cleaning_races_offer_it_in_their_own_words(tmp_path):
    from src.captions import strip_asks

    rules = on(tmp_path, "on")
    for tag in ("#windowcleaning", "#poolcleaning", "#streetsweeper", "#combineharvester"):
        for k in range(12):
            line, comment = offer_for(RACES, f"x\n\N{HEADPHONE} Talk #algorithms {tag}", str(k), rules)
            assert "Clean Up - Vacuum Simulator" in line and "CLEAN UP" in line and "CLEAN UP" in comment
            assert "drive one" not in line and strip_asks(line) == line
    assert offer_for(RACES, "x\n#algorithms #coding #simulation", "a", rules) is None


def test_the_hook_stays_first_and_the_song_stays():
    out = with_offer(CAP, "LINE").split("\n")
    assert out[0] == "same mower, same grass" and "LINE" in out and out[-1].startswith("\N{HEADPHONE}")



def test_two_comments_go_out_the_song_then_the_game(tmp_path, monkeypatch):
    from src.publishers import instagram
    from tests.fakes import FakeResponse, FakeSession
    from tests.test_publisher_instagram import happy, make, request

    monkeypatch.setattr(instagram, "offer_for", lambda *a: ("line", "the game"))
    session = happy(FakeSession())
    session.route("POST", "/media-9/comments", FakeResponse(200, {"id": "c"}))
    publisher, _ = make(tmp_path, session)
    publisher.create_post(request(first_comment="the song"))
    publisher.publish_due()
    said = [c.kwargs["data"]["message"] for c in session.calls if c.url.endswith("/media-9/comments")]
    assert said == ["the song", "the game"]
