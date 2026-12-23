"""nyc.daily.aesthetic's postcard style (studio/postcard_render.py): live as the page's only style."""
import importlib.util, pathlib, random, re
import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("postcard_render", REPO / "studio" / "postcard_render.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_postcards_gave_their_slot_to_the_slice():
    t = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text())["targets"]
    nyc = {x["style"]: x for x in t if x.get("campaign") == "nyc_daily"}
    assert not nyc["postcard"].get("paused") and nyc["postcard"]["per_night"] == 0 and nyc["postcard"].get("require") == ["format"]
    assert nyc["nycfeel"].get("paused")
    cfg = yaml.safe_load((REPO / "campaigns" / "nyc_daily" / "config.yaml").read_text())
    assert cfg["selection"]["style_quota"] == {"held": 1, "nycdata": 1, "slice": 1} and cfg["posting"]["posts_per_day"] == 2   # 2026-12-23; 2026-12-21: the route map retired (a made-up map with real names)


def test_ready_moments_and_captions():
    m = _mod()
    src = (REPO / "studio" / "planet" / "moments.py").read_text()
    for name in m.READY:
        assert re.search(r"['\"]%s['\"]" % name, src), name
    txt = (REPO / "campaigns" / "nyc_daily" / "captions" / "postcard.txt").read_text()
    assert txt.count("{name}") >= 10 and not re.search(r"\b(comment|tag a|follow|like if|share this)\b", txt, re.I)


def _plan():
    spec = importlib.util.spec_from_file_location("postcard_plan", REPO / "studio" / "postcard_plan.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_plan_keeps_every_night_fresh():
    """2026-12-19, Dylan: "different everyday". Over a week of three videos a night: no lead twice in three nights,
    no two videos of a night alike, a moment that comes back has a higher turn (its next camera/hour), the fireworks
    only ever last and at most once a night, two moments of one set never in one video."""
    P = _plan(); hist = []
    leads = [m for m in P.READY if m not in P.FINALE]
    for night in range(7):
        vids = []
        for v in range(3):
            p = P.plan(1000 * night + v, {}, hist)
            assert p["shots"][0] == p["lead"] and p["lead"] not in P.FINALE and len(set(p["shots"])) == len(p["shots"]) >= 3
            assert all(m in P.READY for m in p["shots"])
            assert all(m not in P.FINALE for m in p["shots"][:-1])
            sets = [P.SETS.get(m, m) for m in p["shots"]]
            assert len(sets) == len(set(sets)) or len(P.READY) < 6
            for m in p["shots"]: assert p["turns"][m] == P.turn_of(m, hist)
            vids.append(p); hist.append(["d%d" % night, p["shots"]])
        assert len({tuple(v["shots"]) for v in vids}) == 3 and len({v["lead"] for v in vids}) == 3
        assert sum(1 for v in vids for m in v["shots"] if m in P.FINALE) <= 1
        if len(leads) >= 9:                                             # three leads a night: none of the last two nights'
            recent = [ms[0] for d, ms in hist[-9:-3]]
            assert not set(v["lead"] for v in vids) & set(recent)


def test_plan_spreads_the_body_shots():
    """The non-lead shots avoid what last night showed where the pool allows: with a dozen moments a video mostly
    shares at most two shots with any one video of the night before, and never repeats a recent video's run."""
    P = _plan()
    if len(P.READY) < 10: return
    over, n_ = 0, 0
    for trial in range(10):
        hist = []
        for night in range(6):
            prev = [set(ms) - P.FINALE for d, ms in hist if d == "d%d" % (night - 1)]
            for v in range(3):
                old = [set(ms) - P.FINALE for d, ms in hist[-9:]]
                p = P.plan(1000 * trial + 77 * night + v, {}, hist); hist.append(["d%d" % night, p["shots"]])
                assert set(p["shots"]) - P.FINALE not in old, p["shots"]
                for q in prev: n_ += 1; over += len(set(p["shots"]) & q) > 2
    assert over <= 0.08 * n_, (over, n_)


def test_plan_is_deterministic_and_reads_recipes():
    P = _plan()
    rec = [{"style": "postcard", "date": "2026-12-19", "plan": {"moments": ["train7", "coffee", "busker", "rooftop"]}},
           {"style": "nycroute", "date": "2026-12-19", "plan": {}}]
    h = P.history_of(rec)
    assert h == [["2026-12-19", ["train7", "coffee", "busker", "rooftop"]]]
    assert P.plan(5, {}, h) == P.plan(5, {}, h)
    assert P.plan(5, {}, h)["lead"] != "train7"
    assert P.plan(5, {"lead": "coffee"}, h)["lead"] == "coffee"


def test_nightly_gives_the_full_lead_menu():
    """nightly.py's fresh-subject rule needs postcard's `lead` on the menu (it never was: the renderer recorded no
    menu, so every lead was always 'fresh'), and the renderer needs the page's past (CQ_PC_PAST)."""
    src = (REPO / "studio" / "nightly.py").read_text()
    assert "menu = dict(menu, lead=_pp.leads())" in src and "CQ_PC_PAST" in src
    r = (REPO / "studio" / "postcard_render.py").read_text()
    assert "'menu': {'lead'" in r and "'shots': drawn" in r
