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
    # 2026-12-08: built, and off until Dylan has said yes to the samples
    assert band.get("paused") and set(cover["retire"]["scene"]) == CV.BAND and "band" in glitch["retire"]["source"]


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
        assert f.exists(), f
        for block in [b.strip() for b in f.read_text(encoding="utf-8").split("\n---") if b.strip()]:
            assert "{name}" in block and block.count("#") <= 5
            assert not any(x in block.lower() for x in bait)
            if band: assert block.startswith("ASCII cover art for {name} — Close Quarters")
            else: assert "in ASCII" in block.splitlines()[0]
            assert " us " not in f" {block.lower()} " and "our " not in block.lower()
    f = REPO / "campaigns" / "cq_band" / "captions" / "cover_band.txt"
    assert f.read_text(encoding="utf-8").startswith("ASCII cover art for {name} — Close Quarters")


def test_code_scenes_show_their_own_draw_function():
    import page, importlib
    for name in ("lighthouse", "tunnel", "record", "starry", "wave", "earthrise", "dance", "picture"):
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
    for name in ("lighthouse", "tunnel", "record"):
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
    assert t["per_night"] == 2
    cfg = yaml.safe_load((REPO / "campaigns" / "ascii_art" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["selection"]["style_quota"] == {"ascii": 3, "cover_ascii": 2}
    for scene in CA.PIECES:
        assert (REPO / "campaigns" / "ascii_art" / "captions" / f"cover_ascii-{scene}.txt").exists()
