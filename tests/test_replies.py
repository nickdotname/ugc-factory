"""studio/replies.py: which comments get an answer, what it says, and the caps."""
import datetime as dt
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("replies", Path(__file__).resolve().parent.parent / "studio" / "replies.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


@pytest.mark.parametrize("text", [
    "what song is this", "What's the song?", "song?", "Song name pls", "track id", "id?", "sauce?",
    "omg what song is this", "whats this song called", "who made this beat", "who sings this",
    "what's the name of this song", "need this song", "shazam couldn't find it", "which track is this?",
    "who is the artist?", "como se llama la cancion", "qual o nome da música?", "quelle chanson ?",
    "where can i find this song", "this goes hard what's the song",
])
def test_song_questions(text):
    assert R.is_song_question(text)


@pytest.mark.parametrize("text", [
    "", "this song is fire 🔥", "love this song", "what a song", "what a beat!!", "who asked", "who cares",
    "the music in this slaps", "🔥🔥🔥", "this is so cool", "first", "what is this garbage song?",
    "follow me", "beautiful edit", "nice", "who is this?", "link?", "I love the band",
])
def test_not_song_questions(text):
    assert not R.is_song_question(text)


def test_reply_wording():
    a = R.reply_for("math_ig", "Talk", "123")
    assert "Talk" in a and "@close__quarters" in a
    assert R.reply_for("math_ig", "Talk", "123") == a                      # the same comment, the same words
    assert len({R.reply_for("math_ig", "Talk", str(i)) for i in range(50)}) > 2
    assert "@close__quarters" in R.reply_for("math_ig", None, "9")
    own = R.reply_for("close_quarters_ig", "Talk", "5")
    assert "Talk" in own and "@close__quarters" not in own                 # the band doesn't tag itself
    for i in range(30):
        for acc in ("math_ig", "close_quarters_ig"):
            t = R.reply_for(acc, "Talk", str(i)).lower()
            assert "comment" not in t and "tag" not in t and "follow" not in t   # no engagement bait


class FakeGraph:
    def __init__(self, comments, now):
        self.comments, self.now, self.posted = comments, now, []

    def __call__(self, method, path, token, **params):
        if method == "GET" and path.endswith("/media"):
            uid = path.split("/")[0]
            if uid != R.ACCOUNTS["math_ig"][0]:
                return {"data": []}
            return {"data": [{"id": "m1", "comments_count": len(self.comments), "timestamp": self.now.isoformat()}]}
        if method == "GET" and path.endswith("/comments"):
            return {"data": self.comments}
        if method == "POST" and path.endswith("/replies"):
            self.posted.append((path.split("/")[0], params["message"]))
            return {"id": "r"}
        raise AssertionError(path)


def test_run_answers_questions_only_within_caps(tmp_path, monkeypatch):
    now = dt.datetime(2026, 11, 23, 16, 0, tzinfo=dt.timezone.utc)
    ts = (now - dt.timedelta(minutes=30)).isoformat()
    comments = [
        {"id": "c1", "text": "what song is this", "username": "someone", "timestamp": ts},
        {"id": "c2", "text": "🎧 Talk – @close__quarters", "username": "math.explainers", "timestamp": ts},  # our own first comment
        {"id": "c3", "text": "this is fire", "username": "someone2", "timestamp": ts},
        {"id": "c4", "text": "song?", "username": "someone3", "timestamp": ts,
         "replies": {"data": [{"username": "math.explainers"}]}},                                         # answered already
        {"id": "c5", "text": "song name?", "username": "a", "timestamp": ts},
        {"id": "c6", "text": "track id", "username": "b", "timestamp": ts},
        {"id": "c7", "text": "who made this beat", "username": "c", "timestamp": ts},                     # over PER_RUN
        {"id": "c8", "text": "what song", "username": "d", "timestamp": (now - dt.timedelta(days=5)).isoformat()},  # too old
    ]
    fake = FakeGraph(comments, now)
    monkeypatch.setattr(R, "graph", fake)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {"m1": "Talk"})
    monkeypatch.setattr(R, "PER_RUN", 3); monkeypatch.setattr(R, "MAX_AGE", dt.timedelta(days=3))   # the caps this test was written for
    monkeypatch.setenv("IG_TOKEN", "x")

    assert R.run(now=now) == R.PER_RUN
    assert [c for c, _ in fake.posted] == ["c1", "c5", "c6"]
    assert all("Talk" in m for _, m in fake.posted)

    state = json.loads((tmp_path / "state.json").read_text())
    raw = json.dumps(state)
    assert "someone" not in raw and "what song" not in raw                  # no usernames or comment text kept
    assert "m1" not in state["seen"]                                         # c7 is held, so the post is read again

    fake.posted.clear()
    assert R.run(now=now + dt.timedelta(minutes=15)) == 1                    # the held question, nothing twice
    assert [c for c, _ in fake.posted] == ["c7"]
    fake.posted.clear()
    assert R.run(now=now + dt.timedelta(minutes=30)) == 0


def test_hourly_cap(tmp_path, monkeypatch):
    now = dt.datetime(2026, 11, 23, 16, 0, tzinfo=dt.timezone.utc)
    ts = (now - dt.timedelta(minutes=5)).isoformat()
    fake = FakeGraph([{"id": "c%d" % i, "text": "song?", "username": "u%d" % i, "timestamp": ts} for i in range(40)], now)
    monkeypatch.setattr(R, "graph", fake)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {})
    monkeypatch.setenv("IG_TOKEN", "x")
    total = sum(R.run(now=now + dt.timedelta(minutes=5 * k)) for k in range(6))
    assert total == R.PER_HOUR


def test_no_permission_stops_quietly(tmp_path, monkeypatch):
    def denied(*a, **k):
        raise R.NoPermission("needs instagram_manage_comments")
    monkeypatch.setattr(R, "graph", denied)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setenv("IG_TOKEN", "x")
    assert R.run() == 0


def test_every_account_with_its_own_token_is_read_with_it():
    """accounts.yaml is the source of truth for which slot opens which account; replies.py must agree, or the
    shared IG_TOKEN is tried on an account it cannot read (toon, zoom, date, lowpoly, college until 2026-11-26)."""
    import yaml
    accounts = {a["name"]: a for a in yaml.safe_load(
        (Path(__file__).resolve().parent.parent / "accounts.yaml").read_text(encoding="utf-8"))["accounts"]}
    for name, (uid, handle) in R.ACCOUNTS.items():
        assert name in accounts, name
        assert accounts[name]["channel_id"] == uid, name
        slot = accounts[name]["api_key_secret"]
        if slot == "IG_TOKEN":
            assert name not in R.TOKENS, name
        elif slot.startswith("IG_TOKEN"):
            assert R.TOKENS.get(name) == slot, (name, slot)


def test_page_tokens_are_used_for_the_accounts_they_cover(tmp_path, monkeypatch, capsys):
    now = dt.datetime(2026, 11, 23, 16, 0, tzinfo=dt.timezone.utc)
    seen = {}

    def graph(method, path, token, **params):
        if method == "GET" and path.endswith("/media"):
            seen[path.split("/")[0]] = token
            return {"data": []}
        raise AssertionError(path)

    monkeypatch.setattr(R, "graph", graph)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {})
    monkeypatch.setenv("IG_TOKEN", "shared")
    monkeypatch.setenv("IG_TOKEN_7", "toon-tok")
    monkeypatch.setenv("IG_PAGE_TOKENS", json.dumps({R.ACCOUNTS["eyetrick_ig"][0]: "page-tok"}))
    for slot in ("IG_TOKEN_2", "IG_TOKEN_3", "IG_TOKEN_4", "IG_TOKEN_5", "IG_TOKEN_6", "IG_TOKEN_8",
                 "IG_TOKEN_9", "IG_TOKEN_10", "IG_TOKEN_11"):
        monkeypatch.delenv(slot, raising=False)
    assert R.run(now=now) == 0
    assert seen[R.ACCOUNTS["eyetrick_ig"][0]] == "page-tok"
    assert seen[R.ACCOUNTS["toon_ig"][0]] == "toon-tok"
    assert seen[R.ACCOUNTS["math_ig"][0]] == "shared"
    assert R.ACCOUNTS["zoom_ig"][0] not in seen                      # no IG_TOKEN_8: skipped, not tried with IG_TOKEN
    out = capsys.readouterr().out.splitlines()[-1]
    assert out.startswith("replies: read 0 posts on") and "skipped" in out and "zoom.into.art" in out


def test_model_replies_follow_the_rules():
    assert R.clean_ai("SKIP") is None
    assert R.clean_ai("he has a family to think about") == "he has a family to think about"
    for stock in ("glad you love it! cool tech", "right? the vibes just hit different", "appreciate you 🙏", "earth never fails to amaze"):
        assert R.clean_ai(stock) is None                                      # 2026-12-24: the phrases every page was using
    assert R.clean_ai("follow for more!") is None                             # no engagement bait
    assert R.clean_ai("tag a friend who needs this") is None
    assert R.clean_ai("check @someone out") is None                           # the only @ is the band's
    assert R.clean_ai("it's Talk by @close__quarters 🎧", song=True)
    assert R.clean_ai("it's Talk by @close__quarters 🎧", song=False) is None
    assert R.clean_ai("#music vibes") is None and R.clean_ai("x" * 200) is None
    assert R.clean_ai("e2 spotted! you're sharp, almost missed that one") is None and R.clean_ai("e6 nailed it!") is None
    assert R.clean_ai("e6 huh? nice eye, that one always trips people up") is None and R.clean_ai("keep those guesses coming") is None
    assert R.clean_ai("love this 🎧") == "love this"
    assert R.clean_ai("``` ╔══╗ hey ```") is None and R.clean_ai('print("hi")') is None
    p = R.ai_prompt("math_ig", "a cube", "how does this work", "Talk", "four vacuums race", ["ha, no"])
    assert "four vacuums race" in p and "ha, no" in p
    assert "SKIP" in p and "@close__quarters" not in p and "right or wrong" in p and "whether you are a bot" in p
    assert R.song_credit("math_ig", "Talk") == "🎧 the song is Talk by @close__quarters"
    assert "EDUCATION" in R.song_credit("close_quarters_ig", "Talk")


def test_model_replies_are_capped_and_never_instant(tmp_path, monkeypatch):
    now = dt.datetime(2026, 12, 16, 16, 0, tzinfo=dt.timezone.utc)
    old = (now - dt.timedelta(minutes=30)).isoformat()
    comments = [{"id": "k%d" % i, "text": "this is so satisfying %d" % i, "username": "u%d" % i, "timestamp": old} for i in range(40)]
    comments.append({"id": "new", "text": "love this", "username": "v", "timestamp": (now - dt.timedelta(minutes=2)).isoformat()})
    comments.append({"id": "rude", "text": "this is trash", "username": "w", "timestamp": old})
    fake = FakeGraph(comments, now)
    calls = []
    monkeypatch.setattr(R, "graph", fake)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {"m1": "Talk"})
    monkeypatch.setattr(R, "ai_reply", lambda a, cap, text, title, cid, key, **kw: calls.append(cid) or "haha right")
    monkeypatch.setenv("IG_TOKEN", "x"); monkeypatch.setenv("OPENAI_API_KEY", "k")
    sent = R.run(now=now)
    assert sent == min(R.PER_RUN, R.AI_PER_HOUR)
    assert "new" not in calls and "rude" not in calls                      # too fresh / rude never go to the model
    assert all(R.asked(c) for c in calls)                                     # only the sampled share is asked about
    for k in range(1, 8):
        R.run(now=now + dt.timedelta(minutes=15 * k))
    assert len(fake.posted) <= R.AI_PER_HOUR * 2 + 1
    assert "this is so satisfying" not in (tmp_path / "state.json").read_text()


def test_no_model_key_means_song_answers_only(tmp_path, monkeypatch):
    now = dt.datetime(2026, 12, 16, 16, 0, tzinfo=dt.timezone.utc)
    ts = (now - dt.timedelta(minutes=30)).isoformat()
    fake = FakeGraph([{"id": "a", "text": "love this", "username": "u", "timestamp": ts}], now)
    monkeypatch.setattr(R, "graph", fake)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {})
    monkeypatch.setenv("IG_TOKEN", "x"); monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert R.run(now=now) == 0 and not fake.posted


def test_a_refused_shared_token_does_not_stop_pages_with_their_own(tmp_path, monkeypatch):
    """2026-12-17: the shared IG_TOKEN lacked instagram_manage_comments and the run stopped at the first page, so 8bit.tests
    (its own token, IG_TOKEN_3) was never read."""
    seen = []
    def graph(method, path, token, **k):
        seen.append(token)
        if token == "shared": raise R.NoPermission("needs instagram_manage_comments")
        return {"data": []}
    monkeypatch.setattr(R, "graph", graph)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {})
    monkeypatch.setattr(R, "page_tokens", lambda: {})
    monkeypatch.setenv("IG_TOKEN", "shared"); monkeypatch.setenv("IG_TOKEN_3", "own3")
    R.run()
    assert "own3" in seen and seen.count("shared") == 1


def test_never_answers_itself():
    """2026-12-20 (Dylan: "some of the accounts are now replying to themselves"): a comment by one of our pages, told by
    username or by from{id}, or with no author at all, is never answered."""
    import importlib, sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio'))
    R = importlib.import_module('replies')
    uid, handle = R.ACCOUNTS['toon_ig']
    assert R.ours({'username': handle}, uid)
    assert R.ours({'username': 'Close__Quarters'}, uid)
    assert R.ours({'from': {'id': uid}}, uid)
    assert R.ours({'from': {'id': R.ACCOUNTS['math_ig'][0]}}, uid)
    assert R.ours({'text': '🎧 Talk – @close__quarters'}, uid)          # no author: left alone
    assert not R.ours({'username': 'someone.else', 'from': {'id': '123', 'username': 'someone.else'}}, uid)


def test_pause_game_wins_are_cheered(tmp_path, monkeypatch):
    """A wordless comment on PAUSE ON THE KICK is a screenshot of the winning frame (2026-12-21)."""
    now = dt.datetime(2026, 12, 22, 1, 0, tzinfo=dt.timezone.utc)
    ts = (now - dt.timedelta(minutes=30)).isoformat()
    comments = [{"id": "p%d" % i, "username": "u%d" % i, "timestamp": ts} for i in range(5)] + [
        {"id": "t1", "text": "Klarte det", "username": "u9", "timestamp": ts}]
    uid, posted, asked = R.ACCOUNTS["tests8_ig"][0], [], []

    def graph(method, path, token, **params):
        if path.endswith("/media"):
            return {"data": [{"id": "m1", "comments_count": 6, "timestamp": ts, "caption": "one pause #8bit #pauseit"}] if path.startswith(uid) else []}
        if path.endswith("/comments"):
            return {"data": comments}
        posted.append(params["message"])
        return {"id": "r"}

    def ai(account, caption, comment, title, cid, key, game=None, **kw):
        asked.append((comment, bool(game)))
        return "you did it"
    monkeypatch.setattr(R, "graph", graph); monkeypatch.setattr(R, "ai_reply", ai)
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json"))
    monkeypatch.setattr(R, "song_titles", lambda: {"m1": "Passage (Waiting)"})
    for k in ("IG_TOKEN", "IG_TOKEN_3", "OPENAI_API_KEY"):
        monkeypatch.setenv(k, "x")
    R.run(now=now)
    wins = [m for m in posted if m != "you did it"]
    assert len(wins) == len(set(wins)) == 5 and all("Passage (Waiting) by @close__quarters" in w for w in wins)
    assert asked == [("Klarte det", True)]
    assert json.loads((tmp_path / "state.json").read_text())["wins"] == {"m1": 5}


def test_verdicts_only_in_pause_games():
    game = R.game_of("a few frames #pauseit")
    assert game and R.game_of("find the odd one #braintest") is None
    assert R.clean_ai("nailed it, the party lives", game=game) and R.clean_ai("nailed it") is None
    assert R.clean_ai("follow for more", game=game) is None
    assert all(R.clean_ai(w, game=game) for w in game["wins"])                # no asks, short enough
    assert "do not say whether it is right" in R.ai_prompt("tests8_ig", "x", "y", "Talk")
    assert "cheer the win" in R.ai_prompt("tests8_ig", "x", "y", "Talk", game=game)


def test_own_account_only_trial_reels(tmp_path, monkeypatch):
    """2026-12-22 (Dylan): on @dylancantor23 only the trial reels we posted are answered, never his own posts."""
    now = dt.datetime(2026, 12, 22, 16, 0, tzinfo=dt.timezone.utc)
    ts = (now - dt.timedelta(minutes=30)).isoformat(); posted = []; read = []
    box = tmp_path / "outbox"; box.mkdir()
    for i, d in enumerate([{"media_id": "trial1", "trial": True}, {"media_id": "normal1", "trial": False},
                           {"media_id": "refused1", "trial": True, "trial_refused": True}]):
        (box / ("igo-%d.json" % i)).write_text(json.dumps(d))

    def graph(method, path, token, **params):
        if path.endswith("/media"):
            if path.split("/")[0] != R.ACCOUNTS["dylancantor23_ig"][0]: return {"data": []}
            return {"data": [{"id": m, "comments_count": 1, "timestamp": ts} for m in ("his_own", "trial1", "normal1", "refused1")]}
        if path.endswith("/comments"):
            read.append(path.split("/")[0])
            return {"data": [{"id": "c_" + path.split("/")[0], "text": "what song is this", "username": "x", "timestamp": ts}]}
        posted.append(path.split("/")[0]); return {"id": "r"}

    monkeypatch.setattr(R, "graph", graph); monkeypatch.setattr(R, "REPO", str(tmp_path))
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json")); monkeypatch.setenv("IG_TOKEN", "x")
    assert R.run(now=now) == 1
    assert posted == ["c_trial1"] and read == ["trial1"]


def test_a_generic_answer_is_tried_once_more_then_left_unsent(monkeypatch):
    said = iter(["glad you love it!", "he was tired", "FINE"])
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: next(said))
    assert R.ai_reply("races_ig", "c", "why did the orange one give up", "Talk", "1", "k", song=False) == "he was tired"
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: "appreciate you")
    assert R.ai_reply("races_ig", "c", "why did the orange one give up", "Talk", "1", "k") is None      # no stock thank-you
    assert R.ai_reply("races_ig", "c", "🔥🔥", "Talk", "1", "k") is None                          # only emoji: nothing to answer


def test_the_song_line_comes_once_a_post(tmp_path, monkeypatch):
    now = dt.datetime(2026, 12, 24, 16, 0, tzinfo=dt.timezone.utc); ts = (now - dt.timedelta(minutes=30)).isoformat()
    fake = FakeGraph([{"id": "s%d" % i, "text": "why is row %d moving" % i, "username": "u%d" % i, "timestamp": ts} for i in range(4)], now)
    monkeypatch.setattr(R, "graph", fake); monkeypatch.setattr(R, "ask_model", lambda prompt, key: "that row has places to be")
    monkeypatch.setattr(R, "STATE", str(tmp_path / "state.json")); monkeypatch.setattr(R, "song_titles", lambda: {"m1": "Talk"})
    monkeypatch.setenv("IG_TOKEN", "x"); monkeypatch.setenv("OPENAI_API_KEY", "k")
    R.run(now=now)
    assert len(fake.posted) == 4 and sum("🎧" in str(m) for m in fake.posted) == 0     # 2026-12-29: only the passive pages name it in a chat


def test_the_model_is_told_what_the_video_is():
    about = json.loads((Path(__file__).resolve().parent.parent / "studio" / "reply_context.json").read_text(encoding="utf-8"))
    assert all(20 < len(v) < 260 for v in about.values()) and "missed spot" in about["vacuum"]
    assert len(R.post_context()) > 500


def test_reels_of_his_face_are_his_to_answer(tmp_path, monkeypatch):
    (tmp_path / "outbox").mkdir()
    for k, about in (("a", "Dylan of Close Quarters, filmed on a boat"), ("b", "a synth pattern on a grid"), ("c", None)):
        (tmp_path / "outbox" / ("igo-%s.json" % k)).write_text(json.dumps({"media_id": k, "trial": True, "about": about}), encoding="utf-8")
    monkeypatch.setattr(R, "REPO", str(tmp_path))
    assert R.trial_ids() == {"b", "c"}


def test_passive_pages_name_the_song_every_time_in_changing_words():
    """2026-12-28, Dylan: "make sure we still respond w the song name"."""
    assert R.SONG_ALWAYS <= set(R.ACCOUNTS) and "tests8_ig" in R.SONG_ALWAYS and not R.SONG_ALWAYS & (R.BAND | R.TRIALS_ONLY)
    got = {R.song_credit("tests8_ig", "Talk", str(i), again=True) for i in range(9)}
    assert len(got) == 3 and all(t.startswith("🎧") and "Talk" in t and "@" not in t for t in got)
    assert R.song_credit("tests8_ig", "Talk") == "🎧 the song is Talk by @close__quarters"


def test_the_answer_comes_before_the_song(monkeypatch):
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: "he has a family to think about")
    for song in (True, "again"):
        got = R.ai_reply("races_ig", "c", "why did the orange one give up", "Talk", "1", "k", song=song)
        assert got.startswith("he has a family to think about 🎧") and "Talk" in got
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: "SKIP")
    assert R.ai_reply("races_ig", "c", "why did the orange one give up", "Talk", "1", "k", song="again") is None    # nothing to say: no song on its own


def test_replies_people_called_ai_are_not_sent(monkeypatch):
    """2026-12-28: "The pattern makes no sense its not possible" -> "chaos has its own logic if you squint hard enough" -> "ai response" (6 likes)."""
    for bad in ("chaos has its own logic if you squint hard enough", "that\u2019s a bold claim for column five, i\u2019ll allow it", "straight to the midfield, no hesitation", "row 4 truthers will not rest",
                "going for the surgical strike, bold move", "classic midfield optimism", "calculated. spreadsheet brain activated", "e4 just radiates main character energy", "putting it all on the line for E4. respect"):
        assert R.clean_ai(bad) is None, bad
    for good in ("the dish spins and the comb slides in and out, thats what makes the zigzag", "i know. it bugs me too", "same", "E4 ok", "you sure", "he was tired"):
        assert R.clean_ai(good) == good, good
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: "CALLED" if "CALLED or FINE" in prompt else "my couch agrees")
    assert R.ai_reply("petri_ig", "c", "this makes no sense", "Talk", "1", "k", about="a dish") is None        # the second look says no
    monkeypatch.setattr(R, "ask_model", lambda prompt, key: "FINE" if "CALLED or FINE" in prompt else "the dish turns under the comb")
    assert R.ai_reply("petri_ig", "c", "this makes no sense", "Talk", "1", "k", about="a dish that turns under a comb", song=False) == "the dish turns under the comb"


def test_a_request_gets_a_yes_and_a_compliment_a_thank_you():
    """2026-12-29, Dylan: "we need to respond like a human. Like 'on it!'"."""
    for c in ("Do Bensonhurst", "do astoria next", "can you do the bronx", "you should do williamsburg", "part 2 pls"):
        assert R.plain_reply(c, "1") in ("on it", "on it!"), c
    assert R.plain_reply("Do Queens", "2", ["on it", "on it!"]) not in ("on it", "on it!", None)      # not the same words twice under a post
    for c in ("this is so cool", "amazing"): assert R.plain_reply(c, "1") in R.THANKS, c
    for c in ("do you even live here", "do it", "what song", "E4", "make sense", "my ex next door", "what comes next", "love this song"): assert R.plain_reply(c, "1") is None, c


def test_we_do_not_promise_a_stranger_something_awful(monkeypatch):
    monkeypatch.setattr(R, "ask_model", lambda p, k: "NO")
    assert not R.fine_to_promise("do a school shooting", "k")
    monkeypatch.setattr(R, "ask_model", lambda p, k: "YES.")
    assert R.fine_to_promise("do bensonhurst", "k")


def test_the_model_picks_a_line_and_never_writes_one(monkeypatch):
    """2026-12-29: in its own words it answered "everyone in bushwick is from ohio" with "lmao at this ohioness"."""
    say = lambda c, v, **k: (monkeypatch.setattr(R, "ask_model", lambda p, key: v), R.ai_reply("nyc_ig", "c", c, "Talk", "1", "k", about="a couch", song=False, **k))[1]
    assert say("everyone in bushwick is from ohio", "1") == R.SAY[0] and say("everyone in bushwick is from ohio", "2.") == R.SAY[1]
    assert say("everyone in bushwick is from ohio", "1", said=[R.SAY[0]]) == R.SAY[1]                       # not the same line twice under a post
    for v in ("0", "lmao at this ohioness", "999", "SKIP"): assert say("everyone in bushwick is from ohio", v) is None, v
    for c in ("is this ai", "ai slop", "are you a bot", "trump would love this"): assert say(c, "1") is None, c
    assert R.AGREES < set(R.SAY)
    monkeypatch.setattr(R, "ask_model", lambda p, key: p); seen = []
    monkeypatch.setattr(R, "ask_model", lambda p, key: seen.append(p) or "0")
    R.ai_reply("tests8_ig", "c", "its the one at the top", "Talk", "1", "k", about="a puzzle", song=False)
    assert "ur right" not in seen[0] and "so true" not in seen[0]                                            # a puzzle: nothing that says right or wrong


def test_the_dm_word_is_left_to_the_dm_tool():
    k = R.KEYWORDS["him_ig"]
    assert all(k.match(w) for w in ("PIZZA", "pizza!", "Prompts pls")) and not any(k.match(w) for w in ("pizza place looks real", "i want pizza now"))
