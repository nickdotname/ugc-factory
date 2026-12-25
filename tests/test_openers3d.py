"""The cold openers (studio/openers3d): paused by default, whole clips, the switch on the word, the record kept true."""
import json, os, random, subprocess, sys
import numpy as np, pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.path.join(REPO, "studio"); sys.path.insert(0, S)
cv2 = pytest.importorskip("cv2"); pytest.importorskip("scipy")
import knobs as K
from openers3d import build, join as J, sound
SONG = os.path.join(S, "songs", "subway-maintenance")


def test_paused_until_asked(monkeypatch):
    monkeypatch.setattr(K, "FORCED", {}); monkeypatch.setattr(K, "DICE", {})
    assert {J.ask(s) for s in range(200)} == {"none"}
    monkeypatch.setattr(K, "DICE", {"opener": {"none": 3, "glass": 1, "phone": 1, "balloon": 1, "dominoes": 0}}); got = [J.ask(s) for s in range(400)]
    assert .4 < got.count("none") / 400 < .6 and set(got) == {"none", *J.NAMES} - {"dominoes"}


def test_nightly_has_the_knob_and_it_is_off():
    with open(os.path.join(S, "nightly.yaml"), encoding="utf-8") as fh: T = yaml.safe_load(fh)["targets"]
    T = [t for t in T if t["style"] in ("cutout", "gags", "lyricmat")]; assert len(T) >= 3
    for t in T: assert set(t["dice"]["opener"]) == {"none", *J.NAMES}
    # Dylan's yes changes the numbers here: then half of them and no more
    for t in T: assert t["dice"] == T[0]["dice"] and t["dice"]["opener"]["dominoes"] == 0      # one line switches them all
    for t in T: d = t["dice"]["opener"]; assert d["none"] >= sum(v for k, v in d.items() if k != "none")


@pytest.mark.parametrize("name", J.NAMES)
def test_clip_is_whole(name):
    i = J.info(name); s = build.spec(name); assert {k: i[k] for k in s} == s and 1.8 <= i["pre"] / 30 <= 3.0
    c = J.Clip(name); w, h = c.a[0].shape[1], c.a[0].shape[0]; assert abs(w / h - 9 / 16) < .01 and w >= 700
    if c.way == "screen":
        assert len(i["quads"]) == i["pre"]; q = np.array(i["quads"][-1][4])[:, :2]      # at the end the screen has come to fill the picture, near enough to be let go
        Q = np.array(i["quads"])[:, :, :, :2]; A = .5 * np.abs(sum(Q[..., k, 0] * Q[..., (k + 1) % 4, 1] - Q[..., (k + 1) % 4, 0] * Q[..., k, 1] for k in range(4))); A = A.ravel(); assert (A[1:] / A[:-1]).max() < 1.25 and (A[1:] / A[:-1]).min() > .8      # it never jumps between two moments
        assert np.abs(q - [[0, 0], [1, 0], [1, 1], [0, 1]]).max() < .12
    if c.way != "splash": assert len(c.m) >= i["pre"]


@pytest.mark.parametrize("name", J.NAMES)
def test_no_flicker(name):
    """No picture that goes light and dark three times a second over a quarter of itself."""
    g = [cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (18, 32), interpolation=cv2.INTER_AREA).astype(float) / 255 for a in J.Clip(name).a]; g = np.stack(g); worst = 0
    for a in range(0, len(g) - 30, 5):
        d = np.diff(g[a:a + 30:2], axis=0); d[np.abs(d) < .10] = 0; flips = np.zeros(g.shape[1:]); last = np.zeros(g.shape[1:])
        for x in np.sign(d): flips += (x != 0) & (last != 0) & (x != last); last = np.where(x != 0, x, last)
        worst = max(worst, float((flips >= 6).mean()))
    assert worst < .25


def test_the_song_is_thin_and_then_whole():
    y = np.random.default_rng(1).standard_normal((48000 * 5, 2)) * .15; k = int(2.5 * 48000)
    for n in J.NAMES:
        z = sound.mix(n, y.copy(), 2.5); assert z.shape == y.shape and np.abs(z).max() <= 1
        hi = lambda q: sound.rms(sound.band(q, 5500, None, 4)); assert hi(z[24000:k - 24000]) < .4 * hi(z[k + 60000:-4800])      # no highs before, all of them after
    H, t = sound.domino_times(); assert len(H) == 13 and t == sorted(t) and abs(t[-1] + 1.10) < 1e-6


def test_onset_stays_near_the_word():
    for w in (54.75, 59.59): assert abs(J.onset(SONG, w) - w) <= .12


@pytest.fixture
def film(tmp_path):
    def make(n, t0=54.7):
        p = str(tmp_path / "f.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=270x480:rate=30", "-frames:v", str(n), p], check=True)
        with open(p[:-4] + ".json", "w") as fh: json.dump(dict(knobs=dict(opener="balloon"), plan=dict(t0=t0, t1=t0 + n / 30)), fh)
        return p
    return make


def test_put(film, monkeypatch):
    monkeypatch.setenv("CQ_PRESET", "ultrafast"); p = film(20); assert J.put(p, SONG, "balloon", 54.7, 54.90)
    r = json.load(open(p[:-4] + ".json")); o = r["plan"]["opener"]; pre = J.info("balloon")["pre"]; f0 = round((o["switch"] - 54.7) * 30)
    assert o["name"] == "balloon" and abs(o["switch"] - J.onset(SONG, 54.90)) < .018 and abs(r["plan"]["t0"] - (o["switch"] - pre / 30)) < .002
    assert int(cv2.VideoCapture(p).get(cv2.CAP_PROP_FRAME_COUNT)) == pre + 20 - f0


def test_too_long_goes_out_plain(film, monkeypatch):
    monkeypatch.setitem(K.CHOSEN, "opener", "balloon"); p = film(700); was = os.path.getsize(p); assert not J.put(p, SONG, "balloon", 54.7, 54.75)
    assert os.path.getsize(p) == was and json.load(open(p[:-4] + ".json"))["knobs"]["opener"] == "none" and K.CHOSEN["opener"] == "none"


def test_the_switch_is_on_a_line_worth_quoting():
    import lyrics as LY
    assert J.hook("subway-maintenance", 54.7, 69.9) == 59.59 and J.hook("subway-maintenance", 60, 69.9) is None and J.hook("talk", 0, 200) is None
    for slug, es in json.load(open(LY.FILE, encoding="utf-8"))["songs"].items():
        for e in es:
            for h in e.get("hooks") or (): assert any(abs(w[1] - h) < .02 for w in LY.right(e, LY.heard(os.path.join(S, "songs", slug)))), (slug, h)      # on the start of a confirmed word


def test_lyricmat_opens_on_the_whole_first_card():
    """After a cold open the first card is there to be read at once; without one the words come as they are sung."""
    from lyricmat import stage
    W = [("I'm", 0.), ("the", .16), ("main", .30), ("show,", .60), ("yeah,", .84), ("I", .96), ("show", 1.12), ("up", 1.34), ("late", 2.0)]
    a, b = (stage.Stage(list(W), {8}, 2.0, .4, 6.0, 3, lead=x) for x in (True, False)); assert a.first == b.first > 1
    assert all(t < 0 for _, t in a.words[:a.first]) and a.words[a.first:] == b.words[b.first:] and b.words[1][1] == .16


def test_glass_words_are_tall():
    assert J.two_rows("I'M CRYING") == ["I'M", "CRYING"] and J.two_rows("ARC DE TRIOMPHE") == ["ARC DE", "TRIOMPHE"] and J.two_rows("SO MUCH") == ["SO MUCH"] and J.hooks("wont-be-the-same-again") == [86.71]


GAGS = [(slug, v) for slug, vs in json.load(open(os.path.join(S, "gags.json"), encoding="utf-8")).items() for v in vs if v.get("live")]
OFF_GRID = {"manuscript": 157.10}      # song.json has no beats: the drum hit measured on the stem


@pytest.mark.parametrize("slug,v", GAGS, ids=[v["key"] for _, v in GAGS])
def test_every_live_gags_verse_has_its_hook(slug, v):
    """The line the switch lands on: words of the live verse (Dylan has passed those), as they are sung there, on a beat, with enough film after it."""
    song = os.path.join(S, "songs", slug); W = [w for _, ws in json.load(open(os.path.join(song, "lines.json"), encoding="utf-8")) for w in ws]
    norm = lambda x: "".join(c for c in x.lower() if c.isalnum()); h = v["hook"]; line = [norm(w) for w in v["hook_line"].split()]
    k = next(i for i, (_, t) in enumerate(W) if abs(t - h) < .015); assert [norm(w) for w, _ in W[k:k + len(line)]] == line and len(line) >= 5
    last = next(t for w, t in W if t >= h and norm(w) == norm(v["last"]))
    assert v["t0"] <= h and W[k + len(line) - 1][1] <= last and v["t1"] - h >= 7      # inside the film, all of the line, 7 s left
    beats = [OFF_GRID[v["key"]]] if v["key"] in OFF_GRID else json.load(open(os.path.join(song, "song.json"), encoding="utf-8"))["beat_times"]
    assert min(abs(b - h) for b in beats) <= .10
    assert v["opener"] in J.NAMES and v["opener"] != "dominoes" and J.secs(v["opener"]) + v["t1"] - h < J.LONGEST - .2


def test_a_gags_film_without_a_hook_or_a_clip_goes_out_plain(monkeypatch, tmp_path):
    import gags_video as G
    monkeypatch.setattr(K, "FORCED", {}); monkeypatch.setattr(K, "DICE", {"opener": {"phone": 1}}); monkeypatch.setattr(J, "fine", lambda n: n)
    v = dict(key="x", t0=1., hook=2., opener="glass"); assert G.opener_of(1, v) == "glass" == K.CHOSEN["opener"]      # the verse says which
    assert G.opener_of(1, dict(v, hook=None)) == "none" == K.CHOSEN["opener"]
    monkeypatch.setattr(K, "FORCED", {"opener": "phone"}); assert G.opener_of(1, v) == "phone"
    monkeypatch.setattr(J, "CLIPS", str(tmp_path)); assert G.opener_of(1, v) == "none" == K.CHOSEN["opener"]
    monkeypatch.setattr(K, "DICE", {}); monkeypatch.setattr(K, "FORCED", {}); assert G.opener_of(1, v) == "none"


def test_a_failing_opener_leaves_the_film_as_it_was(film, monkeypatch):
    p = film(20); was = open(p, "rb").read(); monkeypatch.setattr(J, "Clip", lambda n: sys.exit("broken")); assert not J.put(p, SONG, "phone", 54.7, 54.9)
    assert open(p, "rb").read() == was and json.load(open(p[:-4] + ".json"))["knobs"]["opener"] == "none" and sorted(os.listdir(os.path.dirname(p))) == ["f.json", "f.mp4"]


def test_the_film_runs_up_to_the_switch(film, monkeypatch):
    """What the film had before the line plays on the phone; frame `pre` of the video is the film's frame at the line."""
    monkeypatch.setattr(J, "onset", lambda s, t: t); monkeypatch.setattr(J, "film_frames", lambda p, first: ((np.full((J.H, J.W, 3), k, np.uint8)) for k in range(first, 60)))
    monkeypatch.setattr(J.Clip, "frame", lambda c, k, f: f); pre = J.info("phone")["pre"]
    got = J.put(film(60), SONG, "phone", 54.7, 55.7, stills=[0, pre - 30, pre - 29, pre - 1, pre]); assert [int(got[k][0, 0, 0]) for k in sorted(got)] == [0, 0, 1, 29, 30]


def test_glass_word_is_gone_before_the_next_words():
    font = os.path.join(REPO, "fonts", "Anton-Regular.ttf"); w = J.Word(["GO"], font, 900, [.5, .5], .42, out=.15); a = np.full((J.H, J.W, 3), 90, np.uint8)
    assert (w.draw(a, .3) != a).any() and (w.draw(a, .57) == a).all() and np.abs(w.draw(a, .56).astype(int) - a).max() < 12
