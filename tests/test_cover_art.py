"""ASCII cover art (studio/cover_video.py, studio/coverviz/) and the band-on-niche-pages rule (Dylan, 2026-12-07):
band pieces only processed, capped at 1 in 4 on ascii.cinema.tty and glitch.archive.exe, face-checked."""
import ast, json, os, subprocess, sys, tempfile
from pathlib import Path

import pytest
import yaml

np = pytest.importorskip("numpy")          # studio tests: the posting core's CI job has no numpy / cv2 / PIL
pytest.importorskip("cv2")
pytest.importorskip("PIL")

REPO = Path(__file__).resolve().parents[1]
STUDIO = REPO / "studio"
sys.path.insert(0, str(STUDIO / "coverviz")); sys.path.insert(0, str(STUDIO))


def _nightly_fn(name):
    """One function from studio/nightly.py (it parses argv at import, so it is not imported)."""
    src = (STUDIO / "nightly.py").read_text(encoding="utf-8")
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)
    ns: dict = {}
    exec(compile(ast.Module([node], []), "nightly.py", "exec"), ns)
    return ns[name]


def _targets(campaign, style):
    cfg = yaml.safe_load((STUDIO / "nightly.yaml").read_text(encoding="utf-8"))
    return [t for t in cfg["targets"] if t["campaign"] == campaign and t["style"] == style]


# ---------------------------------------------------------------- the cap

def test_cap_blocks_a_second_band_piece_within_four():
    capped = _nightly_fn("capped")
    cap = {"scene": {"options": ["education", "dance"], "every": 4}}
    assert capped(cap, [{"scene": "wave"}, {"scene": "dance"}, {"scene": "starry"}], []) == {"scene": ["education", "dance"]}
    assert capped(cap, [{"scene": "dance"}, {"scene": "wave"}, {"scene": "starry"}, {"scene": "earthrise"}], []) == {}
    assert capped(cap, [{"scene": "wave"}], [{"scene": "education"}]) == {"scene": ["education", "dance"]}
    assert capped(None, [{"scene": "dance"}], []) == {}


def test_cap_counts_over_any_window_never_more_than_one_in_four():
    capped = _nightly_fn("capped")
    cap = {"source": {"options": ["band"], "every": 4}}
    seq = []
    for k in range(40):                                     # a renderer that would always pick band when allowed
        off = capped(cap, seq, [])
        seq.append({"source": "space" if off else "band"})
    for k in range(len(seq) - 3):
        assert sum(e["source"] == "band" for e in seq[k:k + 4]) <= 1


def test_nightly_yaml_caps_band_pieces_on_both_niche_pages():
    import cover_video as CV
    (cover,) = _targets("ascii_cinema", "cover")
    assert cover["cap"]["scene"]["every"] >= 4 and set(cover["cap"]["scene"]["options"]) == CV.BAND
    (glitch,) = _targets("glitch_archive", "glitch")
    assert glitch["cap"] == {"source": {"options": ["band"], "every": 4}}
    (cinema,) = _targets("ascii_cinema", "cinema")
    assert cinema["per_night"] == 0 and not cinema.get("keep_stock")     # the old format is retired, stock too
    (band,) = _targets("cq_band", "cover_band")
    assert band["per_night"] >= 1
    # 2026-12-08: Dylan saw the samples and said yes: on, under the cap
    # 2026-12-18: close__quarters went to one post a day (the cutout, Muse audit, Dylan approved): cover_band paused, stock kept
    assert band.get("paused") and not (set((cover.get("retire") or {}).get("scene", ())) & CV.BAND) and "band" not in glitch["retire"]["source"]


def test_knobs_exclude_redraws_from_the_rest():
    code = ("import random, knobs as K\n"
            "got = {K.pick('scene', ['a', 'band1', 'band2', 'b'], random.Random(s), weights=[1, 50, 50, 1]) for s in range(60)}\n"
            "print(sorted(got)); print(K.record()['menu']['scene'])")
    env = dict(os.environ, CQ_EXCLUDE=json.dumps({"scene": ["band1", "band2"]}), CQ_KNOBS=json.dumps({"scene": "band1"}))
    out = subprocess.run([sys.executable, "-c", code], cwd=STUDIO, env=env, capture_output=True, text=True, check=True).stdout.splitlines()
    assert out[0] == "['a', 'b']"
    assert out[1] == "['a', 'band1', 'band2', 'b']"                # the whole menu is still recorded


# ---------------------------------------------------------------- the pieces

def test_band_pieces_are_flagged_and_the_band_account_gets_only_band():
    import cover_video as CV, cover_band_video as CB, picture
    assert CV.BAND == {"dance", "education", "paris"}
    assert set(CB.PIECES) <= CV.BAND
    for k, (mod, band, _w) in CV.PIECES.items():
        if mod == "picture": assert bool(picture.PIECES[k].get("band")) == band
    assert all(not picture.PIECES[k].get("band") for k in picture.PIECES if k not in CV.BAND)


def test_every_live_piece_has_a_caption_bank_without_bait():
    import cover_video as CV
    bait = ("comment", "tag a friend", "like if", "follow for", "share this", "save this")
    for scene, (_m, band, w) in CV.PIECES.items():
        if not w: continue
        f = REPO / "campaigns" / "ascii_cinema" / "captions" / f"cover-{scene}.txt"
        if not f.exists(): f = REPO / "campaigns" / "ascii_art" / "captions" / f"cover_ascii-{scene}.txt"      # a scene only ascii.terminal.dreams shows (2026-12-23)
        assert f.exists(), f
        for block in [b.strip() for b in f.read_text(encoding="utf-8").split("\n---") if b.strip()]:
            assert "{name}" in block and block.count("#") <= 5
            assert not any(x in block.lower() for x in bait)
            if band: assert block.startswith("ASCII cover art for {name} — Close Quarters")
            else: assert "in ASCII" in block or "letters" in block or "ascii" in block.lower()
            assert " us " not in f" {block.lower()} " and " our " not in f" {block.lower()} "
    f = REPO / "campaigns" / "cq_band" / "captions" / "cover_band.txt"
    assert f.read_text(encoding="utf-8").startswith("ASCII cover art for {name} — Close Quarters")


def test_code_scenes_show_their_own_draw_function():
    import page, importlib
    for name in ("lighthouse", "tunnel", "record", "starry", "wave", "earthrise", "rally", "saturn", "station", "crossing", "spill", "dragon", "nighttrain", "horizon", "burn", "donut", "cube", "glass", "launch", "narcissus", "snowdrop", "violet", "daffodil", "unsort", "dance", "picture"):
        M = importlib.import_module(name)
        code = page.source(M)
        assert any(l.startswith("def draw") for l in code)
        assert max(len(l) for l in code) <= 72                      # fits the editor panel on a phone
        assert len(page.running_lines(code)) >= 10


def test_a_code_scene_draws_a_frame(tmp_path):
    out = tmp_path / "s.png"
    env = dict(os.environ, CQ_KNOBS='{"scene": "wave", "opener": "none"}', CQ_WINDOW="23.4,30")
    r = subprocess.run([sys.executable, str(STUDIO / "cover_video.py"), str(STUDIO / "songs" / "talk"), "3", str(out), "--frames", "0,60"],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    from PIL import Image
    im = np.asarray(Image.open(out).convert("RGB")).astype(float)
    assert im.shape == (640, 720, 3) and im[90:370].mean() > 8                      # the art is not empty


def test_opener_and_wiring():
    import opener
    assert opener.menu("cover")[0] == "none" and "typed" in opener.menu("cover")
    src = (STUDIO / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['cover'] = 'cover_video.py'" in src and "VISUAL['cover_band'] = 'cover_band_video.py'" in src
    assert "'cover': ['scene']" in (REPO / "scripts" / "dash_data.py").read_text(encoding="utf-8")
    cfg = yaml.safe_load((REPO / "campaigns" / "cq_band" / "config.yaml").read_text(encoding="utf-8"))
    (band,) = _targets("cq_band", "cover_band")                 # the quota holds a slot for it only once it is switched on
    assert cfg["selection"]["style_quota"].get("cover_band", 0) == (0 if band.get("paused") else 1)


def test_cover_art_index_records_a_licence_for_every_picture():
    idx = json.loads((STUDIO / "coverart" / "index.json").read_text(encoding="utf-8"))
    for e in idx["pictures"]:
        assert e["licence"] and e["page"] and e["title"]
        assert e.get("band") or "Public" in e["licence"]


# ---------------------------------------------------------------- the face check

def _with_face():
    from PIL import Image
    f = Image.open(STUDIO / "band" / "dylan_01.png").convert("RGBA")
    bg = Image.new("RGBA", f.size, (30, 30, 30, 255)); bg.alpha_composite(f)
    return np.asarray(bg.convert("RGB"))


def test_facecheck_finds_a_real_face_and_not_noise():
    import facecheck
    assert facecheck.faces(_with_face())
    assert not facecheck.faces((np.random.default_rng(0).random((640, 640, 3)) * 255).astype(np.uint8))


def test_facecheck_share_on_videos(tmp_path):
    import facecheck, cv2
    face = cv2.resize(_with_face(), (540, 652))
    def video(path, frame):
        w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (540, 960))
        for k in range(60):
            img = np.zeros((960, 540, 3), np.uint8); img[150:802] = frame
            w.write(cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
        w.release()
    video(tmp_path / "face.mp4", face)
    block = cv2.resize(cv2.resize(face, (540 // 40, 652 // 40), interpolation=cv2.INTER_AREA), (540, 652), interpolation=cv2.INTER_NEAREST)
    video(tmp_path / "blocks.mp4", block)
    assert facecheck.share(str(tmp_path / "face.mp4"), n=6) > facecheck.MAX_SHARE
    assert facecheck.ok(str(tmp_path / "blocks.mp4"))


def test_glitch_band_source_is_processed_and_checked():
    src = (STUDIO / "glitch_video.py").read_text(encoding="utf-8")
    assert "'band'" in src and "BAND_BLOCK" in src and "facecheck.share(out)" in src
    import importlib.util
    spec = importlib.util.spec_from_file_location("gv_consts", STUDIO / "glitch_video.py")
    tree = ast.parse(src)
    blk = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "BAND_BLOCK")
    assert min(ast.literal_eval(blk.value)) >= 32                     # blocks big enough that a face is a few squares


def test_fine_scenes_fill_the_frame_on_a_120_letter_grid(tmp_path):
    """The 3D code scenes (space.py): 120 x 60 letters, most of the art lit, on both ASCII pages."""
    import importlib, cover_ascii_video as CA, cover_video as CV
    assert set(CA.PIECES) <= set(CV.PIECES) and not (set(CA.PIECES) & CV.BAND)
    for name in ("lighthouse", "tunnel", "record", "rally", "saturn", "station"):
        assert importlib.import_module(name).GRID == (60, 120)
    out = tmp_path / "s.png"
    env = dict(os.environ, CQ_KNOBS='{"scene": "tunnel", "opener": "none"}', CQ_WINDOW="23.4,30")
    r = subprocess.run([sys.executable, str(STUDIO / "cover_ascii_video.py"), str(STUDIO / "songs" / "talk"), "3", str(out), "--frames", "0,60"],
                       env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-800:]
    from PIL import Image
    im = np.asarray(Image.open(out).convert("RGB")).astype(float)
    assert (im[60:360].max(-1) > 40).mean() > 0.12                                  # letters over most of the art, not a dark frame
    (t,) = _targets("ascii_art", "cover_ascii")
    assert t["per_night"] >= 1                                   # how many is the daily review's call, not this test's
    cfg = yaml.safe_load((REPO / "campaigns" / "ascii_art" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["selection"]["style_quota"]["cover_ascii"] >= 1
    for scene in CA.PIECES:
        assert (REPO / "campaigns" / "ascii_art" / "captions" / f"cover_ascii-{scene}.txt").exists()


def test_the_rally_is_hit_on_the_beat_and_the_moon_crosses_the_planet():
    """2026-12-09 hero scenes: a thing that moves through the picture. The ball is at a baseline on every hit and over
    the net between; the moon is drawn in front of the planet at one point of its orbit and hidden behind at another."""
    import importlib, ink, page
    ink.CW, ink.CH = 9, 16
    beat = np.linspace(40, 56, 16 * 30)
    s = page.Ctx(R=60, C=120, title="t", n=len(beat), fps=30, dur=16.0, seed=3, kick=np.zeros(len(beat)), snare=np.zeros(len(beat)),
                 bass=np.zeros(len(beat)), pulse=np.zeros(len(beat)), beat=beat, strength=0, t0=0.0)
    R = importlib.import_module("rally"); R.setup(s)
    assert R.step == 1                                                          # 60 bpm here: a hit on every beat
    for b in (40.0, 41.0, 42.0):
        assert abs(abs(R.flight(b)[2]) - (R.LONG - .4)) < 1e-6                  # at a baseline on the beat
    assert abs(R.flight(40.5)[2]) < 1e-6 and R.flight(40.5)[1] > 1.07           # over the net, above the tape, half a beat later
    assert R.flight(40.0)[2] * R.flight(41.0)[2] < 0                            # and at the other end a beat on
    ch, col = R.draw(100)
    yellow = (col[..., 0] > 200) & (col[..., 1] > 230) & (col[..., 2] < 120)
    lines = col.min(-1) > 170                                                   # 2026-12-16: lit white paint, not '#' fills
    assert 1 <= yellow.sum() <= 40 and lines.sum() > 300                       # one small yellow thing, and the court's lines
    M = importlib.import_module("saturn"); M.setup(s)
    import space
    far, _ = space.ball(M.eye, M.rays, (0, 0, 0), M.BIG)
    north = np.isfinite(far) & (np.arange(60)[:, None] < np.where(np.isfinite(far).any(1))[0].mean() - 2)   # the planet's upper half: no ring, no storm
    seen = []
    for i in range(0, len(beat), 6):
        ch, col = M.draw(i)
        seen.append(int(((col.min(-1) > 200) & north).sum()))
    assert max(seen) >= 6 and min(seen) == 0                                    # white on the planet's face as it crosses, nothing when it is behind
    ch, col = M.draw(0)
    lit = [c for c in ".:-=+*#%@" if (ch == c).sum() > 8]
    assert len(lit) >= 7                                                        # day to night in a ramp, not two tones


def test_the_station_board_counts_the_bars_until_the_train_is_in():
    """2026-12-09: the train comes in, waits with its doors open and leaves; the board over the platform reads the
    bars left from the song's own beat grid, then DOORS OPEN, then STAND CLEAR."""
    import importlib, ink, page
    ink.CW, ink.CH = 9, 16
    n = 15 * 30; beat = np.linspace(40, 40 + 15 * 2, n)                          # 120 bpm
    s = page.Ctx(R=60, C=120, title="t", n=n, fps=30, dur=15.0, seed=3, kick=np.zeros(n), snare=np.zeros(n), bass=np.zeros(n),
                 pulse=np.zeros(n), beat=beat, strength=0, t0=0.0)
    T = importlib.import_module("station"); T.setup(s)
    text = lambda i: " ".join("".join(r) for r in T.draw(i)[0])
    assert "NEXT TRAIN  3 BARS" in text(0) and "NEXT TRAIN  1 BAR " in text(int(.30 * n))
    assert "DOORS OPEN" in text(int(.5 * n)) and "STAND CLEAR" in text(int(.9 * n))
    fronts = [T.train(u)[0] for u in np.linspace(0, 1, 60)]
    assert all(a >= b - 1e-6 for a, b in zip(fronts, fronts[1:])) and 10 < fronts[0] < 25 and fronts[-1] < -80   # in sight at frame 0 (2026-12-27), out past us
    assert T.train(.5) == (T.STOP, 1) and T.train(.2)[1] == 0                   # doors open only at the stop


def test_the_dot_grid_fills_every_cell_and_the_spill_keeps_every_letter():
    """2026-12-10: crossing is a solid picture (a mark and a colour in every cell, a cab only on the fourth bar);
    spill moves letters, it never loses one (on the page + in the air + on the heap stays the same)."""
    import importlib, ink, page
    n = 16 * 15; beat = np.linspace(32, 48, n)                                   # four bars in 8 s
    mk = lambda R, C: page.Ctx(R=R, C=C, title="t", n=n, fps=30, dur=n / 30, seed=3, kick=np.zeros(n), snare=np.zeros(n), bass=np.zeros(n),
                               pulse=np.zeros(n), beat=beat, strength=0, t0=0.0)
    X = importlib.import_module("crossing"); assert X.CELL == (10, 10) and X.BACKING > 0.2
    ink.CW, ink.CH = X.CELL; X.setup(mk(*X.GRID))
    ch, col = X.draw(int(n * 0.3))
    assert (ch != " ").all() and (col.max(-1) > 8).mean() > 0.97                 # a mark everywhere, almost no black
    yellow = lambda c: int(((c[..., 0] > 200) & (c[..., 1] > 150) & (c[..., 2] < 80) & (np.arange(96)[:, None] > 28) & (np.arange(96)[:, None] < 46)).sum())
    assert yellow(X.draw(int(n * 9 / 16))[1]) > 150 and yellow(col) < 60       # the cab's body is there in its own bar only (the clip opens 5 beats in, 2026-12-27)
    P = importlib.import_module("spill"); ink.CW, ink.CH = P.CELL; P.setup(mk(*P.GRID))
    start = int(P.there.sum()); P.draw(n - 1)
    assert int(P.there.sum()) + len(P.loose) + int((P.heap != " ").sum()) == start and int((P.heap != " ").sum()) > 300
    assert (P.heap[:20] == " ").all()                                            # the heap is at the bottom
    a = P.draw(40)[0].copy(); P.draw(n - 1); assert (P.draw(40)[0] == a).all()   # asking for an earlier frame reruns to the same picture


def test_the_dragon_doubles_on_the_even_beats_and_never_crosses_itself():
    """2026-12-10: a fold every two beats, the count under the picture says so, and the finished curve visits no
    segment twice (a dragon curve touches itself at corners but never crosses)."""
    import importlib, ink, page
    n = 15 * 30; beat = np.linspace(40, 66, n)
    s = page.Ctx(R=96, C=108, title="t", n=n, fps=30, dur=15.0, seed=3, kick=np.zeros(n), snare=np.zeros(n), bass=np.zeros(n),
                 pulse=np.zeros(n), beat=beat, strength=0, t0=0.0)
    D = importlib.import_module("dragon"); ink.CW, ink.CH = D.CELL; D.setup(s)
    assert D.where(40.0) == (D.FIRST, 0.0) and D.where(42.0)[0] == D.FIRST + 1 and D.where(41.0)[0] == D.FIRST and 0 < D.where(41.0)[1] < 1
    assert D.where(90.0) == (D.LAST, 1.0) and D.count(0) == "FOLD = 4   segments 16"
    arm = np.round(D.curve(8, 1.0), 6); seg = {frozenset((complex(a), complex(b))) for a, b in zip(arm[:-1], arm[1:])}
    assert len(arm) == 2 ** 9 + 1 and len(seg) == 2 ** 9 and np.allclose(np.abs(np.diff(arm)), 1)
    ch, col = D.draw(n - 1)
    assert (ch == "\u25cf").sum() > 1500 and len({tuple(c) for c in (col[ch == "\u25cf"] // 64).astype(int)}) >= 6   # a rainbow, not one colour


def test_the_two_ascii_pages_never_draw_the_same_scene():
    """2026-12-15 (Dylan): ascii.terminal.dreams and ascii.cinema.tty were posting the same scenes from the same renderer.
    Every scene terminal's cover_ascii draws is retired on cinema's cover target, and cinema still has pictures left."""
    import os, re, yaml
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = open(os.path.join(root, 'studio', 'cover_ascii_video.py'), encoding='utf-8').read()
    terminal = set(re.findall(r"'(\w+)'", re.search(r"PIECES = \{k: CV\.PIECES\[k\] for k in \(([^)]*)\)", src).group(1)))
    assert len(terminal) >= 10
    cfg = yaml.safe_load(open(os.path.join(root, 'studio', 'nightly.yaml'), encoding='utf-8'))
    cinema = next(t for t in cfg['targets'] if t['campaign'] == 'ascii_cinema' and t['style'] == 'cover')
    assert terminal <= set(cinema['retire']['scene'])
    cover = open(os.path.join(root, 'studio', 'cover_video.py'), encoding='utf-8').read()
    body = cover[cover.index('PIECES = {'):]; body = body[:body.index('\n}')]
    every = set(re.findall(r"^\s*'(\w+)':|, '(\w+)': \(", body, re.M)) ; every = {a or b for a, b in every}
    left = every - set(cinema['retire']['scene'])
    assert terminal <= every and len(left - {'education', 'dance', 'paris'}) >= 8, sorted(left)



def test_the_bowling_pins_and_the_ball_are_there_at_frame_0():
    """2026-12-27: before the first strike the pins were drawn as already hit, so the clip opened on an empty lane."""
    import importlib, page
    n = 300; beat = np.linspace(44, 64, n)
    s = page.Ctx(R=60, C=120, title="t", n=n, fps=30, dur=10.0, seed=3, kick=np.zeros(n), snare=np.zeros(n), bass=np.zeros(n), pulse=np.zeros(n), beat=beat, strength=0, t0=0.0)
    B = importlib.import_module("bowling"); B.setup(s); drawn = []
    pin, ball = B.pin, B.ball
    try:
        B.pin = lambda *a, **k: drawn.append(("pin", a[4])); B.ball = lambda *a, **k: drawn.append(("ball", 0)); B.draw(0)
    finally: B.pin, B.ball = pin, ball
    assert drawn.count(("pin", 0)) == 20 and ("ball", 0) in drawn         # ten upright, each with its reflection
