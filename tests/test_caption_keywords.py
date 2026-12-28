"""Search keyword lines (the kw caption A/B) and the five-hashtag cap (src/captions.py), 2026-11-30.

Instagram caps hashtags at five per post (caption and first comment together, December 2025) and search reads plain
caption words, so niche posts carry a keyword line on a 1:1:1 none / line / brackets A/B that studio/learn.py scores.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from src import cli
from src.ports import SystemClock
from src.captions import (
    KW_MODES,
    MAX_HASHTAGS,
    cap_hashtags,
    cap_post,
    count_hashtags,
    format_keywords,
    keyword_key,
    load_keywords,
    pick_keywords,
    with_keywords,
)
from src.descriptions import parse_bank
from src.models import DEFAULT_CREATIVE
from src.queue import load_history, load_queue

from tests.conftest import needs_ffmpeg
from tests.test_end_to_end import campaign, render_args  # noqa: F401  (fixtures)

REPO = Path(__file__).resolve().parent.parent
CAMPAIGNS = REPO / "campaigns"
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|link in bio)\b", re.I)
HYPE = re.compile(r"\b(viral|insane|crazy|mind ?blowing|must see|fyp|for you|trending|best ever)\b", re.I)
#: The band's own accounts and the text pages get no keyword lines (their posts are the band / the line itself).
NO_KEYWORDS = ("cq_band", "cq_producer", "nick_studio", "closequarters", "clubs",
               "notes_app", "notes_her", "notes_him", "notes_date", "notes_college")


# ------------------------------------------------------------------ the cap


def test_cap_keeps_the_first_five_hashtags() -> None:
    assert cap_hashtags("hi #a #b #c #d #e #f #g\nline #h") == "hi #a #b #c #d #e\nline"
    text = "no tags, an email a@b.c and C#"
    assert cap_hashtags(text) == text


def test_caption_and_first_comment_share_five() -> None:
    caption, comment = cap_post("song #a #b #c", "credit #d #e #f #g")
    assert caption == "song #a #b #c" and comment == "credit #d #e"
    assert count_hashtags(caption) + count_hashtags(comment) == MAX_HASHTAGS
    caption, comment = cap_post("x #1 #2 #3 #4 #5 #6", "#more #tags")
    assert caption == "x #1 #2 #3 #4 #5" and comment is None     # a comment that was only tags is dropped
    assert cap_post("x #a", None) == ("x #a", None)
    assert cap_post("x", "song credit") == ("x", "song credit")


def _bank_files() -> list[Path]:
    return sorted(
        p for p in CAMPAIGNS.glob("**/*.txt")
        if "captions" in p.name or p.parent.name == "captions"
    )


@pytest.mark.parametrize("path", _bank_files(), ids=lambda p: str(p.relative_to(CAMPAIGNS)))
def test_no_bank_line_carries_more_than_five_hashtags(path: Path) -> None:
    for d in parse_bank(path.read_text(encoding="utf-8")):
        assert count_hashtags(d.body) <= MAX_HASHTAGS, (path.name, d.body[-120:])


def test_no_first_comment_or_fact_reel_goes_over_five() -> None:
    import yaml

    for config in CAMPAIGNS.glob("*/config.yaml"):
        cfg = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
        for line in (cfg.get("funnel") or {}).get("first_comment") or []:
            assert count_hashtags(str(line)) <= MAX_HASHTAGS, (config.parent.name, line)
    source = (REPO / "studio" / "post_factreel.py").read_text(encoding="utf-8")
    looks = re.search(r"LOOKS = \{(.*?)\}\n", source, re.S)
    assert looks
    for tags in re.findall(r"'(#[^']*)'", looks.group(1)):
        assert count_hashtags(tags) <= MAX_HASHTAGS, tags


def test_the_instagram_publisher_holds_and_comments_within_the_cap(tmp_path: Path) -> None:
    from datetime import datetime, timezone

    from src.platforms import Service
    from src.publishers.base import PublishRequest
    from src.publishers.instagram import InstagramPublisher

    from src.logging import get_logger

    pub = InstagramPublisher("t", get_logger(command="test"), outbox_dir=tmp_path)
    request = PublishRequest(
        channel_id="1", service=Service.INSTAGRAM, video_url="https://x.test/v.mp4",
        text="line #a #b #c #d", first_comment="credit #e #f",
        scheduled_for=datetime(2026, 12, 1, 17, tzinfo=timezone.utc),
    )
    post = pub.create_post(request)
    held = pub.outbox.load(post.post_id)
    assert held is not None
    assert held["caption"] == "line #a #b #c #d" and held["first_comment"] == "credit #e"


# ------------------------------------------------------------------ keyword lines


def test_keyword_line_modes() -> None:
    terms = ("fluid simulation", "vorticity", "satisfying")
    assert format_keywords(terms, "line") == "fluid simulation · vorticity · satisfying"
    assert format_keywords(terms, "brackets") == "[fluid simulation] [vorticity] [satisfying]"
    assert format_keywords(terms, "none") == ""


def test_keyword_line_sits_after_the_main_line_and_before_the_hashtags() -> None:
    body = "the vortices peel off on the beat\n🎧 Talk – @close__quarters #fluiddynamics #physics"
    assert with_keywords(body, "a · b · c") == (
        "the vortices peel off on the beat\na · b · c\n🎧 Talk – @close__quarters #fluiddynamics #physics"
    )
    # A card line first (text pages): still before the tag line.
    assert with_keywords("card\nbank line\ncredit #x", "k") == "card\nbank line\nk\ncredit #x"
    # No hashtags: straight after the first line.
    assert with_keywords("one\ntwo", "k") == "one\nk\ntwo"
    assert with_keywords("one", "k") == "one\nk"
    assert with_keywords("one", "") == "one"


def test_kw_is_about_one_in_three_on_its_own_dice() -> None:
    lines = [("a", "b", "c"), ("d", "e", "f")]
    picks = [pick_keywords(lines, f"item-{i}") for i in range(3000)]
    counts = Counter(mode for mode, _ in picks)
    assert set(counts) == set(KW_MODES)
    assert all(850 < n < 1150 for n in counts.values()), counts
    assert pick_keywords(lines, "same") == pick_keywords(lines, "same")
    for mode, line in picks[:200]:
        assert (line == "") == (mode == "none")
        assert mode != "brackets" or line.startswith("[")
        assert mode != "line" or " · " in line


def test_keyword_key_prefers_the_scene_then_the_style_then_nothing() -> None:
    bank = {"earth": [("x", "y", "z")], "earth-quakes": [("q", "r", "s")], "ascii-court": [("t", "u", "v")]}
    assert keyword_key("earth", {"scene": "quakes"}, bank) == "earth-quakes"
    assert keyword_key("earth", {"scene": "iss"}, bank) == "earth"
    assert keyword_key("ascii", {"scene": "court"}, bank) == "ascii-court"
    assert keyword_key("ascii", {"scene": "wild"}, bank) is None      # no line written for another picture
    assert keyword_key(None, {}, bank) is None


def test_load_keywords_refuses_bad_lines(tmp_path: Path) -> None:
    (tmp_path / "keywords.yaml").write_text("fluid:\n  - [one, two]\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_keywords(tmp_path)
    (tmp_path / "keywords.yaml").write_text("fluid:\n  - ['#tag', two, three]\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_keywords(tmp_path)
    (tmp_path / "keywords.yaml").write_text("fluid:\n  - [one, two, three]\n", encoding="utf-8")
    assert load_keywords(tmp_path) == {"fluid": [("one", "two", "three")]}


KEYWORD_FILES = sorted(CAMPAIGNS.glob("*/keywords.yaml"))


def test_keyword_banks_exist_for_niche_accounts_only() -> None:
    have = {p.parent.name for p in KEYWORD_FILES}
    assert {"physics_sims", "earth_data", "ascii_art", "illusions", "algo_races", "rocket_league"} <= have
    assert not have & set(NO_KEYWORDS)


@pytest.mark.parametrize("path", KEYWORD_FILES, ids=lambda p: p.parent.name)
def test_keyword_banks_are_plain_search_terms(path: Path) -> None:
    bank = load_keywords(path.parent)
    assert bank
    for key, lines in bank.items():
        for terms in lines:
            text = " ".join(terms)
            assert not BAIT.search(text) and not HYPE.search(text), (key, terms)
            assert text == text.lower(), (key, terms)
            assert len(set(terms)) == len(terms), (key, terms)
            assert len(format_keywords(terms, "brackets")) <= 110, (key, terms)


#: Words that name ONE subject: a line under any key that is not that subject's must not use them (the scene-bank
#: rule from test_cli_style_captions: earth.data.live once said "orbiting us" on an earthquake video). A plain-style
#: key (`earth`, `illusion`) can land on any of its scenes, so it may use none of them.
#: campaign -> {subject: (keys it belongs to, words)}
SUBJECTS: dict[str, dict[str, tuple[tuple[str, ...], tuple[str, ...]]]] = {
    "physics_sims": {
        "ball": (("physics-rings", "physics-circle", "physics-square", "physics-escape"),
                 ("ball", "bounc", "gravity")),
        "rings": (("physics-rings", "physics-escape"), ("ring",)),
        "circle": (("physics-circle",), ("circle",)),
        "square": (("physics-square",), ("square",)),
        "fluid": (("fluid",), ("fluid", "wind", "air", "vortex", "aerodynamic", "cfd", "lattice")),
        "stopit": (("stopit",), ("low poly", "3d animation", "loop", "procedural")),
    },
    "earth_data": {
        "flights": (("earth-flights",), ("flight", "air traffic", "ads-b", "airplane", "aviation")),
        "quakes": (("earth-quakes",), ("earthquake", "usgs", "seism")),
        "satellites": (("earth-satellites", "earth-iss"), ("satellite", "orbit", "space")),
        "iss": (("earth-iss",), ("iss", "space station")),
        "fires": (("earth-fires",), ("wildfire", "fire map", "active fire", "firms", "modis")),
        "aurora": (("earth-aurora",), ("aurora", "northern lights", "geomagnetic")),
        "fireballs": (("earth-fireballs",), ("fireball", "meteor", "bolide", "asteroid")),
        "storms": (("earth-storms",), ("hurricane", "storm", "typhoon", "cyclone")),
        "daylight": (("earth-daylight",), ("daylight", "sunrise", "day length", "length of day")),
    },
    "ascii_art": {
        "letters": (("ascii-wild", "cover_ascii-narcissus", "cover_ascii-snowdrop", "cover_ascii-violet", "cover_ascii-daffodil", "ascii-goldfish", "ascii-galaxy", "ascii-aurora", "ascii-daisies",
                     "ascii-planet", "ascii-boulder", "ascii-jelly"), ("ascii", "text art", "typography")),
        "pixel": (("ascii-bridge", "ascii-court", "ascii-hoops", "ascii-subway"), ("pixel", "isometric")),
        "court": (("ascii-court",), ("tennis",)),
        "hoops": (("ascii-hoops",), ("basketball",)),
        "subway": (("ascii-subway",), ("subway",)),
        "bridge": (("ascii-bridge",), ("bridge",)),
        "koi": (("ascii-goldfish",), ("koi", "fish")),
        "galaxy": (("ascii-galaxy",), ("galaxy",)),
        "aurora": (("ascii-aurora",), ("aurora",)),
        "flowers": (("cover_ascii-narcissus", "cover_ascii-snowdrop", "cover_ascii-violet", "cover_ascii-daffodil", "ascii-daisies",), ("flower", "dais")),
        "raymarch": (("ascii-planet", "ascii-boulder", "ascii-jelly"), ("raymarch", "3d")),
    },
    "algo_races": {
        "sorts": (("race-sorts", "sinksort", "socks"), ("sort",)),
        "paths": (("race-paths", "mazerun", "mazedash"), ("maze", "path")),
        "lookup": (("race-paths", "mazerun", "mazedash", "phonebook"), ("search",)),
        "pi": (("race2-pi",), ("pi", "archimedes")),
        "primes": (("race2-primes",), ("prime", "sieve")),
    },
    "ascii_cinema": {
        "silent": (("cinema-comedy", "cinema-dream"), ("silent", "early cinema", "old comedy")),
        "comedy": (("cinema-comedy",), ("comedy",)),
        "launch": (("cinema-launch",), ("rocket", "launch", "saturn")),
        "orbit": (("cinema-orbit",), ("earth from space", "space footage")),
        "space": (("cinema-launch", "cinema-orbit"), ("nasa",)),
        "machine": (("cinema-machine",), ("train", "industrial", "machine", "prelinger")),
    },
    "glitch_archive": {
        "space": (("glitch-space",), ("nasa", "space")),
        "rocket": (("glitch-rocket",), ("rocket league",)),
        "nyc": (("glitch-nyc",), ("nyc", "new york")),
    },
    "illusions": {
        "spin": (("illusion-cloud", "illusion-shadow"), ("spinning", "ambiguous rotation", "bistable illusion")),
        "wheel": (("illusion-wheel",), ("wheel", "stroboscopic")),
        "necker": (("illusion-necker",), ("necker", "ambiguous figure", "bistable perception")),
        "walker": (("illusion-walker",), ("walker", "biological motion")),
        "ames": (("illusion-ames",), ("ames", "trapezoid")),
        "group": (("illusion-group",), ("gestalt", "pattern")),
    },
    "stare_lab": {
        "stare": (("stare", "stare-colour", "stare-spiral", "stare-chaser", "afterglow"), ("stare",)),
        "afterimage": (("stare-colour", "stare-chaser", "afterglow"), ("afterimage",)),
        "spiral": (("stare-spiral",), ("spiral", "motion aftereffect", "waterfall")),
        "chaser": (("stare-chaser",), ("lilac", "chaser")),
        "munker": (("hue-munker",), ("munker",)),
        "confetti": (("hue-confetti",), ("confetti",)),
        "bezold": (("hue-bezold",), ("bezold", "assimilation")),
        "measure": (("measure", "measure-mullerlyer", "measure-ebbinghaus", "measure-ponzo", "measure-jastrow",
                     "measure-cafewall", "measure-hering", "measure-grey"), ("geometric", "size illusion")),
        "mullerlyer": (("measure-mullerlyer",), ("muller",)),
        "ebbinghaus": (("measure-ebbinghaus",), ("ebbinghaus",)),
        "ponzo": (("measure-ponzo",), ("ponzo",)),
        "jastrow": (("measure-jastrow",), ("jastrow",)),
        "cafewall": (("measure-cafewall",), ("cafe wall",)),
        "hering": (("measure-hering",), ("hering",)),
        "grey": (("measure-grey",), ("gray", "brightness")),
    },
    "nostalgia": {
        "backrooms": (("liminal-backrooms",), ("backrooms",)),
        "playplace": (("liminal-playplace",), ("playplace", "ball pit")),
        "rink": (("liminal-rink",), ("rink",)),
        "lab": (("liminal-lab",), ("computer lab", "school")),
        "mall": (("liminal-mall",), ("mall",)),
    },
    "pixel_tests": {
        "pause": (("tests8-pause",), ("reaction", "timing")),
        "cups": (("tests8-cups",), ("shell game", "cup")),
        "memory": (("tests8-memory",), ("memory",)),
        "count": (("tests8-count",), ("count", "firework")),
    },
    "psy_station": {
        "bryce": (("psy-bryce",), ("ray tracing", "3d render", "cgi")),
        "julia": (("psy-julia",), ("julia", "fractal")),
        "kaleido": (("psy-kaleido",), ("kaleidoscope",)),
        "tunnel": (("psy-tunnel",), ("tunnel",)),
        "voronoi": (("psy-voronoi",), ("voronoi",)),
        "moire": (("psy-moire",), ("moire",)),
        "collage": (("collage",), ("collage",)),
        "visualizer": (("psy", "psy-bryce", "psy-julia", "psy-kaleido", "psy-tunnel", "psy-voronoi", "psy-moire"),
                       ("visualizer",)),
    },
    "rocket_league": {"montage": (("rocket-montage",), ("montage",))},
    "nyc_daily": {
        "meme": (("nyc-meme",), ("meme",)),
        "walk": (("nyc-walk",), ("walk", "vibes")),
    },
    "math_time": {
        "fourier": (("math-fourier",), ("fourier", "square wave")),
        "integral": (("math-integral",), ("integral", "riemann sum", "area under")),
        "derivative": (("math-derivative",), ("derivative", "slope")),
        "calculus": (("math-integral", "math-derivative"), ("calculus",)),
        "zeta": (("math-zeta",), ("zeta", "riemann hypothesis", "number theory")),
        "fold": (("math-fold",), ("fold", "exponential")),
    },
}


@pytest.mark.parametrize("slug", sorted(SUBJECTS))
def test_keyword_lines_never_name_a_subject_the_video_does_not_have(slug: str) -> None:
    bank = load_keywords(CAMPAIGNS / slug)
    subjects = SUBJECTS[slug]
    for key in subjects.values():
        for k in key[0]:
            if not k.endswith(("-grey", "-necker", "-walker", "-square")) and "-" in k:
                assert k in bank or k.split("-")[0] in bank, (slug, k)
    for key, lines in bank.items():
        allowed = {w for keys, words in subjects.values() if key in keys for w in words}
        for terms in lines:
            text = " ".join(terms)
            for name, (keys, words) in subjects.items():
                if key in keys:
                    continue
                for word in words:
                    if word in allowed:
                        continue
                    assert not re.search(rf"(?<![a-z]){re.escape(word)}", text), (slug, key, terms, name, word)


def test_every_keyword_key_matches_a_style_the_campaign_makes() -> None:
    """A key nobody's recipe can reach is a typo (it would silently never post)."""
    for path in KEYWORD_FILES:
        styles = {str(e.get("style")) for e in (json.loads((path.parent / "recipes.json").read_text())
                                                 .get("nightly") or []) if e.get("style")} \
            if (path.parent / "recipes.json").is_file() else set()
        # a style nightly.yaml makes for this campaign counts too: a new style has keys before its first recipe
        styles |= {str(t.get("style")) for t in (yaml.safe_load((CAMPAIGNS.parent / "studio" / "nightly.yaml").read_text()).get("targets") or [])
                   if t.get("campaign") == path.parent.name and (t.get("per_night") or 0) > 0}
        for key in load_keywords(path.parent):
            style = key.split("-")[0]
            assert style in styles or style in {"measure", "hue", "stare", "physics"}, (path.parent.name, key)


# ------------------------------------------------------------------ render


@needs_ffmpeg
def test_render_adds_the_keyword_line_and_records_kw(campaign: Path, monkeypatch) -> None:  # noqa: F811
    # render seeds its picks from the date; pin a day whose draw uses all three clips (2026-12-01's drew hook_00 twice)
    monkeypatch.setattr(SystemClock, "now", lambda self: datetime(2026, 11, 30, 20, 0, tzinfo=timezone.utc))
    (campaign / "recipes.json").write_text(json.dumps({"nightly": [
        {"creative": DEFAULT_CREATIVE, "clip": "hook_00.mp4", "style": "fluid", "knobs": {}},
        {"creative": DEFAULT_CREATIVE, "clip": "hook_01.mp4", "style": "physics", "knobs": {"scene": "rings"}},
        {"creative": DEFAULT_CREATIVE, "clip": "hook_02.mp4", "style": "physics", "knobs": {"scene": "pendulum"}},
    ]}), encoding="utf-8")
    (campaign / "captions.txt").write_text(
        "\n\n---\n\n".join(f"caption number {i}\n🎧 credit #one #two #three #four #five #six #seven"
                           for i in range(8)),
        encoding="utf-8",
    )
    (campaign / "keywords.yaml").write_text(
        "fluid:\n  - [fluid simulation, wind tunnel, airflow]\n"
        "physics-rings:\n  - [ball escape, rotating rings, bouncing ball]\n",
        encoding="utf-8",
    )
    assert cli.cmd_render(render_args(), {}) == 0
    items = {i.parts["hook"]: i for i in load_queue(campaign / "queue.json").items}
    assert set(items) == {"hook_00.mp4", "hook_01.mp4", "hook_02.mp4"}
    expect = {"hook_00.mp4": ("fluid simulation", "wind tunnel", "airflow"),
              "hook_01.mp4": ("ball escape", "rotating rings", "bouncing ball")}
    for hook, item in items.items():
        lines = item.caption.split("\n")
        assert count_hashtags(item.caption) <= MAX_HASHTAGS, item.caption
        assert lines[0].startswith("caption number")
        if hook not in expect:
            assert item.caption_knobs == {}                 # pendulum: no line was written for it
            assert len(lines) == 2
            continue
        mode = item.caption_knobs["kw"]
        assert mode in KW_MODES
        if mode == "none":
            assert len(lines) == 2
        else:
            assert lines[1] == format_keywords(expect[hook], mode)
            assert lines[2].startswith("🎧 credit #one")
    history = {e.hook: e for e in load_history(campaign / "history.json").entries}
    for hook, item in items.items():
        assert history[hook].caption_knobs == item.caption_knobs
        assert history[hook].caption.startswith("caption number")
        assert "·" not in history[hook].caption and "[" not in history[hook].caption   # the bank body, for cooldowns


def test_learn_scores_caption_knobs(tmp_path: Path, monkeypatch) -> None:
    import datetime
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("learn_kw", REPO / "studio" / "learn.py")
    assert spec and spec.loader
    learn = importlib.util.module_from_spec(spec)
    sys.modules["learn_kw"] = learn
    spec.loader.exec_module(learn)
    camp = tmp_path / "campaigns" / "kwcamp"
    camp.mkdir(parents=True)
    now = datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc)
    posts, entries = {}, []
    for i in range(12):
        pid = f"p{i}"
        mode = KW_MODES[i % 3]
        posts[pid] = {"post_id": pid, "sent_at": "2026-12-01T17:00:00+00:00",
                      "metrics": [{"type": "views", "value": 100 + (200 if mode == "line" else 0) + i}]}
        entries.append({"hook": f"h{i}", "creative": "talk", "caption": "c", "timestamp": "2026-12-01T00:00:00Z",
                        "post_ids": {"acct": pid}, "caption_knobs": {"kw": mode}})
    (camp / "posts.json").write_text(json.dumps({"posts": posts}))
    (camp / "history.json").write_text(json.dumps({"entries": entries}))
    (camp / "recipes.json").write_text(json.dumps({"nightly": []}))
    monkeypatch.setattr(learn, "REPO", str(tmp_path))
    out, _ = learn.learn("kwcamp", datetime.timezone.utc, now)
    assert set(out["stats"]["knob:kw"]) == set(KW_MODES)
    assert out["weights"]["knob:kw"]["line"] > out["weights"]["knob:kw"]["none"]
