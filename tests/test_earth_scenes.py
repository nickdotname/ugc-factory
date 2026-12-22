"""earth.data.live's added scenes (studio/earth_scenes.py, studio/earthdata.py; 2026-12-19): fires, aurora, fireballs,
storms, daylight. What the fetchers keep, what the numbers on screen are counted from, and that a night is spread
over the scenes."""
import datetime as dt, gzip, json, re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)
NEW = ("fires", "aurora", "fireballs", "storms", "daylight")


def _sample(name):
    with gzip.open(REPO / "studio" / "earthdata" / "sample" / (name + ".json.gz"), "rt", encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def ED():
    sys.path.insert(0, str(REPO / "studio"))
    return pytest.importorskip("earthdata")


@pytest.fixture(scope="module")
def X():
    pytest.importorskip("numpy"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("earth_scenes")


@pytest.fixture(scope="module")
def EV(X):
    pytest.importorskip("librosa"); pytest.importorskip("PIL"); pytest.importorskip("sgp4")
    return pytest.importorskip("earth_video")


# ------------------------------------------------------------------ what the fetchers keep
def test_fires_csv_is_read_row_by_row(ED):
    raw = (b"latitude,longitude,brightness,scan,track,acq_date,acq_time,satellite,confidence,version,bright_t31,frp,daynight\n"
           b"-12.5,131.2,330.1,1,1,2026-12-18,0412,T,87,6.1NRT,290,45.2,D\n"
           b"5.25,20.5,310.0,1,1,2026-12-18,35,A,12,6.1NRT,290,8.0,N\n"
           b"bad,row\n")
    j = ED.fires(raw, "https://example/modis-c6.1/x.csv")
    assert j["instrument"] == "MODIS" and len(j["fires"]) == 2
    first = j["fires"][0]                                                        # sorted by time: 00:35 before 04:12
    assert first[:2] == [5.25, 20.5] and first[3:] == [8.0, 12, 0]
    assert dt.datetime.fromtimestamp(first[2], dt.timezone.utc) == dt.datetime(2026, 12, 18, 0, 35, tzinfo=dt.timezone.utc)
    assert j["first"] == first[2] and j["last"] == j["fires"][1][2]
    assert ED.fires(raw.replace(b",87,", b",h,"), "https://example/suomi-npp-viirs-c2/x.csv")["fires"][1][4] == 90


def test_aurora_grid_and_kp(ED, monkeypatch):
    monkeypatch.setattr(ED, "get", lambda url, tries=1: b'[["time_tag","Kp","a_running","station_count"],["2026-12-19 12:00:00.000","2.33","9","8"],["2026-12-19 15:00:00.000","1.00","4","8"]]')
    coords = [[lon, lat, 0] for lon in range(360) for lat in range(-90, 91)]
    coords[360 * 0 + 181 * 10 + 90 + 67] = [10, 67, 42]                          # lon 10, lat 67
    j = ED.aurora(json.dumps({"Observation Time": "2026-12-19T19:23:00Z", "Forecast Time": "2026-12-19T20:27:00Z", "coordinates": coords}).encode())
    assert j["cells"] == 360 * 181 and len(j["grid"]) == 181 and len(j["grid"][0]) == 360
    assert j["grid"][67 + 90][10] == 42 and j["forecast"] == "2026-12-19T20:27:00Z"
    assert j["kp"] == {"time": "2026-12-19 15:00:00", "kp": 1.0}                 # the newest row, not the largest
    assert ED.kp(b'[{"time_tag":"2026-12-19T15:00:00","Kp":3.0}]') == {"time": "2026-12-19 15:00:00", "kp": 3.0}
    assert ED.kp(b'{"oops": 1}') is None
    assert ED.count("aurora.json", json.dumps(dict(j, grid=[[0] * 360] * 181)).encode()) == 0   # an all-zero map is refused


def test_fireballs_signs_and_gaps(ED):
    raw = json.dumps({"fields": ["date", "energy", "impact-e", "lat", "lat-dir", "lon", "lon-dir", "alt", "vel"], "data": [
        ["2013-02-15 03:20:33", "37500", "440", "54.8", "N", "61.1", "E", "23.3", "18.6"],
        ["2020-01-01 00:00:00", "5.0", "0.2", "10.0", "S", "20.0", "W", None, None],
        ["2021-01-01 00:00:00", "5.0", "0.2", None, None, None, None, None, None]]}).encode()
    b = ED.fireballs(raw)["balls"]
    assert len(b) == 2 and b[0][1:4] == [54.8, 61.1, 440.0] and b[1][1:4] == [-10.0, -20.0, 0.2] and b[1][5] is None


def test_storm_tracks_skip_the_units_line(ED):
    raw = (b"SID,SEASON,NUMBER,BASIN,SUBBASIN,NAME,ISO_TIME,NATURE,LAT,LON,WMO_WIND,USA_WIND\n"
           b" ,Year, , , , , , ,degrees_north,degrees_east,kts,kts\n"
           b"2026001N10100,2026,1,WP,MM,TEST,2026-01-01 00:00:00,TS,10.0,100.0, ,35\n"
           b"2026001N10100,2026,1,WP,MM,TEST,2026-01-01 03:00:00,TS,10.5,100.5, , \n"
           b"2020001N10100,2020,1,NA,MM,OLD,2020-01-01 00:00:00,TS,10.0,-50.0, ,35\n"
           b"2020001N10100,2020,1,NA,MM,OLD,2020-01-01 03:00:00,TS,10.0,-50.5, ,40\n")
    j = ED.storms(raw)
    assert [s["name"] for s in j["storms"]] == ["TEST"]                          # the 2020 storm is older than STORM_DAYS
    assert j["storms"][0]["pts"][0][1:] == [10.0, 100.0, 35] and j["storms"][0]["pts"][1][3] is None


def test_the_real_copies_are_whole(ED):
    for name in ED.EXTRA:
        with gzip.open(Path(ED.SAMPLE) / (name + ".gz"), "rb") as fh: raw = fh.read()
        assert ED.count(name, raw) >= 100, name
        assert name in ED.SOURCES and all(u.startswith("https://") for u in ED.SOURCES[name])
    f = _sample("fires"); assert f["instrument"] == "MODIS" and all(len(r) == 6 and -90 <= r[0] <= 90 for r in f["fires"])
    b = _sample("fireballs")["balls"]; big = max(b, key=lambda r: r[3])
    assert dt.datetime.fromtimestamp(big[0], dt.timezone.utc).date() == dt.date(2013, 2, 15) and big[3] > 400   # Chelyabinsk
    s = _sample("storms"); assert s["newest"] == max(x["pts"][-1][0] for x in s["storms"])


# ------------------------------------------------------------------ what the numbers are computed from
def test_daylight_matches_the_almanac(X):
    d = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)
    for lat, lon, want in ((51.507, -0.128, 7 * 60 + 50), (64.147, -21.943, 4 * 60 + 8), (40.713, -74.006, 9 * 60 + 15), (1.29, 103.85, 12 * 60 + 3)):
        mins, rise, sset = X.daylight(lat, lon, d)
        assert abs(mins - want) <= 4, (lat, mins, want)
        assert abs((sset - rise) - mins) < 1
    assert X.daylight(69.65, 18.96, d) == (0, None, None)                         # Tromso: polar night
    assert X.daylight(69.65, 18.96, dt.datetime(2026, 6, 21, tzinfo=dt.timezone.utc))[0] == 1440
    rise = X.daylight(51.507, -0.128, d)[1]; assert abs(rise - (8 * 60 + 4)) <= 4   # London, 08:04 UTC
    assert X.hm(248) == "4 h 08 min" and X.clock_of(1445) == "00:05"


def test_countries_from_natural_earth(X):
    C = X.Countries.get()
    for lat, lon, want in ((35.69, 139.75, "Japan"), (48.86, 2.35, "France"), (-29.6, 28.2, "Lesotho"), (-25.0, 134.0, "Australia"), (38.9, -77.0, "United States")):
        assert C.name(lat, lon) == want
    assert C.name(0.0, -140.0) is None and C.name(-40.0, 90.0) is None           # open ocean
    assert {"DR Congo", "South Sudan", "Central African Republic", "United States"} <= set(C.names)   # abbreviations written out


def test_bend_puts_the_biggest_on_kicks(X):
    import numpy as np
    t = np.array([10.0, 20.0, 30.0, 40.0, 50.0, 60.0]); size = np.array([1.0, 9.0, 2.0, 8.0, 0.5, 0.7])
    clock, on = X.bend(300, [60, 120, 180, 240], t, size, 5.0, 65.0, 5.0, last=280)
    assert sorted(on.values()) == [1, 3] and all(abs(clock[f] - t[b]) < 1e-6 for f, b in on.items())
    assert (np.diff(clock) >= 0).all() and clock[0] == 5.0 and clock[280] == 65.0 and clock[299] == 65.0


def test_fire_counts_are_the_files(X):
    """The counter's last number and the top three are counted from the file: the detections of 30+ confidence in the
    24 hours up to the newest one."""
    import numpy as np
    rows = [r for r in _sample("fires")["fires"] if r[4] < 0 or r[4] >= X.FIRE_CONF]
    last = max(r[2] for r in rows); day = [r for r in rows if r[2] >= last - 86400]
    assert 100 < len(day) <= len(rows)
    c = X.Countries.get().at(np.array([r[0] for r in day]), np.array([r[1] for r in day]))
    assert (c >= 0).mean() > 0.9                                                 # nearly every detection falls in a country


# ------------------------------------------------------------------ the scenes draw, and say only what the data says
@pytest.mark.parametrize("scene", NEW)
def test_scene_draws_and_counts(EV, X, scene, monkeypatch):
    import numpy as np
    monkeypatch.setenv("CQ_EARTH_SAMPLE", "1"); monkeypatch.setattr(EV.earthdata, "pull", lambda: {})
    EV.K.FORCED.update(scene=scene, hook="fact", opener="none")
    try: v = EV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 32.0)
    finally: EV.K.FORCED.clear()
    assert v.scene == scene and v.src and not BAIT.search(v.hook_text())
    f0 = v.frame(0); f1 = v.frame(v.n - 1)
    assert f0.shape == (EV.H, EV.W, 3) and np.abs(f1.astype(int) - f0.astype(int)).mean() > 0.2
    hook = v.hook_text()
    if scene == "fires":
        rows = [r for r in _sample("fires")["fires"] if r[4] >= X.FIRE_CONF]; last = max(r[2] for r in rows)
        assert v.total == sum(r[2] >= last - 86400 for r in rows) == v.done      # every detection painted by the last frame
        assert v.top[0][1] >= v.top[-1][1] > 0 and "24 hours" in hook
    if scene == "aurora":
        g = _sample("aurora")["grid"]
        assert v.peak == max(max(r) for r in (g[91:] if v.pole == "north" else g[:90]))
        for p in v.a_cities: assert p["chance"] == g[int(round(p["lat"])) + 90][int(round(p["lon"])) % 360]
        assert v.pname in ("night", "marble")
    if scene == "fireballs":
        n = len(_sample("fireballs")["balls"])
        assert v.total == v.done and (v.total == n if v.span == "all" else 0 < v.total < n) and format(v.total, ",") in hook
    if scene == "storms":
        assert v.total == len(v.S) > 0 and all(s["peak"] >= X.STORM_KT for s in v.S)
        assert all(s["done"] == len(s["t"]) for s in v.S)                         # every track drawn to its end
    if scene == "daylight":
        mins = [p["mins"] for p in v.stops]
        assert mins == sorted(mins) and 4 <= len(mins) <= 7 and str(len(mins)) in hook
        for p in v.stops: assert p["mins"] == X.daylight(p["lat"], p["lon"], v.date)[0]


def test_old_scenes_ask_new_questions(EV, monkeypatch):
    """Satellites about one group and quakes about one city count only that (needs the day's files: skipped without)."""
    files = {n: str(Path(EV.earthdata.CACHE) / n) for n in ("tle.txt", "quakes.json")}
    if not all(EV.usable(p) for p in files.values()): pytest.skip("no tle.txt / quakes.json in the cache")
    monkeypatch.setattr(EV.earthdata, "pull", lambda: dict(files))
    EV.K.FORCED.update(scene="satellites", group="starlink", hook="fact", opener="none")
    try: v = EV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 32.0)
    finally: EV.K.FORCED.clear()
    assert v.focus == 0 and format(v.counts[0], ",") in v.hook_text() and 0 < v.counts[0] < v.total
    EV.K.FORCED.update(scene="quakes", floor="4.5", region="world", hook="fact", opener="none")
    try: v = EV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 38.0)
    finally: EV.K.FORCED.clear()
    assert (v.qm >= 4.5).all() and "M4.5+" in v.hook_text()


# ------------------------------------------------------------------ the night, the captions
def test_a_night_is_spread_over_the_scenes():
    yaml = pytest.importorskip("yaml")
    with open(REPO / "studio" / "nightly.yaml") as fh: cfg = yaml.safe_load(fh)
    with open(REPO / "campaigns" / "earth_data" / "config.yaml") as fh: conf = yaml.safe_load(fh)
    mine = [t for t in cfg["targets"] if t["campaign"] == "earth_data" and not t.get("paused")]
    earth = next(t for t in mine if t["style"] == "earth")
    mix = earth["mix"]["scene"]
    assert max(mix.values()) <= 2 and earth["per_night"] in (0, sum(mix.values()))      # 0 since 2026-12-21: `fits` has its slot
    named = {s for k in mix for s in k.split("|")}
    assert set(NEW) == named and not named & set(earth["retire"]["scene"])        # 2026-12-21: one globe a night, from the new scenes
    assert conf["selection"]["style_quota"] == {t["style"]: t["per_night"] for t in mine if t["per_night"]}
    assert sum(t["per_night"] for t in mine) == conf["posting"]["posts_per_day"]


def test_every_new_scene_has_captions_and_keywords():
    yaml = pytest.importorskip("yaml")
    with open(REPO / "campaigns" / "earth_data" / "keywords.yaml") as fh: kw = yaml.safe_load(fh)
    for scene in NEW:
        text = (REPO / "campaigns" / "earth_data" / "captions" / ("earth-%s.txt" % scene)).read_text(encoding="utf-8")
        blocks = [b.strip() for b in text.split("\n---\n") if b.strip()]
        assert len(blocks) >= 8 and len({b.split("\n")[0] for b in blocks}) == len(blocks), scene
        for b in blocks:
            assert not BAIT.search(b) and "{name}" in b and "right now" not in b.lower(), (scene, b)
        assert len(kw["earth-" + scene]) >= 2
