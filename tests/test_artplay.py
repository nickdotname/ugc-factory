"""zoom.into.art games (studio/artplay_video.py, 2026-12-08): reveal, puzzle, restyle, swap."""
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
STUDIO = REPO / "studio"
PLAYS = ("reveal", "puzzle", "restyle", "swap")


def test_artplay_is_wired_beside_the_dives():
    plan = yaml.safe_load((STUDIO / "nightly.yaml").read_text(encoding="utf-8"))
    by = {t["style"]: t for t in plan["targets"] if t["campaign"] == "museum_zoom"}
    assert by["artplay"]["per_night"] == 1 and by["zoom"]["per_night"] == 0 and "gags" not in by      # 2026-12-24: the lyric films moved to psychedelic.station
    film = next(t for t in plan["targets"] if t["style"] == "gags" and t["campaign"] == "cq_band"); assert film["per_night"] == 1 and film["trial"] is True and not any(t["style"] in ("gags", "lyricmat") and t["campaign"] != "cq_band" for t in plan["targets"])      # 2026-12-27: lyric films only on close__quarters
    cfg = yaml.safe_load((REPO / "campaigns" / "museum_zoom" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["selection"]["style_quota"] == {"madeof": 1, "artplay": 1} and cfg["posting"]["posts_per_day"] == 2  # 2026-12-22: spot off (median 41). Before: 2026-12-22 experiments: artplay 2 -> 3
    src = (STUDIO / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['artplay'] = 'artplay_video.py'" in src and "'artplay': 'play'" in src and "'artplay', 'rocket'" in src


def test_every_play_has_captions_and_hooks_without_bait():
    video = (STUDIO / "artplay_video.py").read_text(encoding="utf-8")
    assert "PLAYS = ['reveal', 'puzzle', 'restyle', 'swap']" in video
    for name in ("artplay",) + tuple("artplay-" + p for p in PLAYS):
        bank = (REPO / "campaigns" / "museum_zoom" / "captions" / (name + ".txt")).read_text(encoding="utf-8")
        blocks = [b for b in bank.split("---") if b.strip()]
        assert len(blocks) >= 3 and all("{name}" in b and b.count("#") <= 5 for b in blocks)
        assert not any(w in bank.lower() for w in ("comment", "tag a", "like if", "follow for"))
    hooks = video[video.index("HOOKS = {"):video.index("STYLES = [")].lower()
    assert not any(w in hooks for w in ("comment", "tag a", "like if", "follow"))


def test_restyles_and_colour_trade_keep_the_picture_size():
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    sys.path.insert(0, str(STUDIO)); sys.path.insert(0, str(STUDIO / "mathviz"))
    import artplay_video as A
    rng = np.random.default_rng(1)
    a = (rng.random((120, 90, 3)) * 255).astype(np.uint8); a[:60] = (200, 60, 40)
    b = np.zeros((100, 140, 3), np.uint8); b[..., 2] = 220; b[50:] = (20, 160, 90)
    for kind, _label in A.STYLES:
        out = A.restyle(a, kind, 3)
        assert out.shape == a.shape and out.dtype == np.uint8 and np.abs(out.astype(int) - a.astype(int)).mean() > 1, kind
    t = A.trade(a, b)
    assert t.shape == a.shape and abs(float(t[..., 0].mean()) - float(b[..., 0].mean())) < abs(float(a[..., 0].mean()) - float(b[..., 0].mean()))


def test_the_plate_shortens_names_at_a_word_and_the_note_has_a_glyph():
    """2026-12-08: the song line drew an empty box (Figtree has no note) and two paintings' names were cut mid-word."""
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); PIL = pytest.importorskip("PIL")
    from PIL import Image, ImageDraw, ImageFont
    sys.path.insert(0, str(STUDIO))
    import artplay_video as A
    f = ImageFont.truetype(str(REPO / "fonts" / "Figtree.ttf"), 29); d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    long = "Lunch at the Restaurant Fournaise and a Great Many Other Words"
    got = A.Video.cut(d, long, f, 300)
    assert got.endswith("…") and d.textlength(got, font=f) <= 300 and long.startswith(got[:-1]) and got[:-1].split()[-1] in long.split()
    assert A.Video.cut(d, "The Dancer", f, 300) == "The Dancer"
    src = (STUDIO / "artplay_video.py").read_text(encoding="utf-8")
    assert "self.credit = '♪" not in src and "f_note" in src            # the note is drawn in a font that has it
    note = ImageFont.truetype(str(REPO / "fonts" / "DejaVuSansMono-Bold.ttf"), 26)
    assert note.getmask("\u266a").getbbox() != ImageFont.truetype(str(REPO / "fonts" / "DejaVuSansMono-Bold.ttf"), 26).getmask("\uffff").getbbox()


def test_the_guessing_plays_never_name_the_painting():
    src = (STUDIO / "artplay_video.py").read_text(encoding="utf-8")
    assert "guess = self.play in ('reveal', 'puzzle')" in src and "if i >= self.name_at and not guess:" in src
    for f in ("artplay", "artplay-reveal", "artplay-puzzle"):
        assert "name is at the end" not in (REPO / "campaigns" / "museum_zoom" / "captions" / (f + ".txt")).read_text(encoding="utf-8")


def test_the_picture_fills_the_phone_and_is_a_painting():
    """2026-12-22: it hung in a small frame on a flat wall, and a bronze Buddha went out as "the same painting"."""
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("librosa")
    sys.path.insert(0, str(STUDIO)); sys.path.insert(0, str(STUDIO / "mathviz"))
    import artplay_video as A
    pic = np.full((600, 500, 3), 90, np.uint8); pic[200:300, 380:440] = np.random.default_rng(1).integers(0, 255, (100, 60, 3), dtype=np.uint8)
    out = A.cover(pic, A.W, A.H); assert out.shape == (A.H, A.W, 3) and out.std() > 5          # the crop keeps the busy part, right of the middle
    assert A.is_painting({"kind": "oil on canvas"}) and A.is_painting({"kind": "painting"})
    assert not A.is_painting({"kind": "bronze"}) and not A.is_painting({"kind": None})
    a, b = np.zeros((90, 60, 3), np.uint8), np.full((90, 60, 3), 200, np.uint8)
    assert A.Video.wipe(a, b, 0) is a and A.Video.wipe(a, b, 1) is b and 0 < A.Video.wipe(a, b, .5).mean() < 200
