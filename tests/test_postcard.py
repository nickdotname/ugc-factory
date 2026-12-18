"""nyc.daily.aesthetic's postcard style (studio/postcard_render.py): live as the page's only style."""
import importlib.util, pathlib, random, re
import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("postcard_render", REPO / "studio" / "postcard_render.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_postcards_are_the_page():
    t = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text())["targets"]
    nyc = {x["style"]: x for x in t if x.get("campaign") == "nyc_daily"}
    assert not nyc["postcard"].get("paused") and nyc["postcard"]["per_night"] == 2 and nyc["postcard"].get("require") == ["format"]
    assert nyc["nycfeel"].get("paused")
    cfg = yaml.safe_load((REPO / "campaigns" / "nyc_daily" / "config.yaml").read_text())
    assert cfg["selection"]["style_quota"] == {"postcard": 2, "nycroute": 1}   # 2026-12-18: + the route map (Dylan saw it)


def test_ready_moments_and_captions():
    m = _mod()
    src = (REPO / "studio" / "planet" / "moments.py").read_text()
    for name in m.READY:
        assert re.search(r"['\"]%s['\"]" % name, src), name
    txt = (REPO / "campaigns" / "nyc_daily" / "captions" / "postcard.txt").read_text()
    assert txt.count("{name}") >= 10 and not re.search(r"\b(comment|tag a|follow|like if|share this)\b", txt, re.I)
