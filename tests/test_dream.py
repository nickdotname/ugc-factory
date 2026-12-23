"""nostalgia.hub.vhs `dream` (studio/dream_video.py, studio/dream/scenes.py; 2026-12-08): liminal places, one push in."""
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
STUDIO = REPO / "studio"


def test_dream_and_defrag_are_off():
    plan = yaml.safe_load((STUDIO / "nightly.yaml").read_text(encoding="utf-8"))
    (t,) = [x for x in plan["targets"] if x["campaign"] == "nostalgia" and x["style"] == "dream"]
    assert t["per_night"] == 0                                             # 2026-12-20: 47 median (n=12), off; 1 from 2026-12-18, 2 from 12-17
    (defrag,) = [x for x in plan["targets"] if x["campaign"] == "nostalgia" and x["style"] == "defrag"]
    assert defrag["per_night"] == 0                                          # 2026-12-22: near-identical videos, skipped the most of the page
    (old,) = [x for x in plan["targets"] if x["campaign"] == "nostalgia" and x["style"] == "liminal"]
    assert old["per_night"] == 0                                             # the old tapes stay unbooked now auto_fill is on again
    cfg = yaml.safe_load((REPO / "campaigns" / "nostalgia" / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["selection"]["auto_fill"] is True and cfg["posting"]["posts_per_day"] == 5      # 2026-12-23 experiments: memory 3. Was 4: memory 2 + memorytake 1 + onenight 1 (2026-12-22; was 6 with defrag 2)
    src = (STUDIO / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['dream'] = 'dream_video.py'" in src and "'dream': 'scene'" in src


def test_every_scene_has_captions_without_bait():
    scenes = ("doorway", "hill", "pool")
    video = (STUDIO / "dream_video.py").read_text(encoding="utf-8")
    assert "SCENES = ['doorway', 'hill', 'pool']" in video
    built = (STUDIO / "dream" / "scenes.py").read_text(encoding="utf-8")
    for s in scenes: assert "scene == '%s'" % s in built
    for name in ("dream",) + tuple("dream-" + s for s in scenes):
        bank = (REPO / "campaigns" / "nostalgia" / "captions" / (name + ".txt")).read_text(encoding="utf-8")
        blocks = [b for b in bank.split("---") if b.strip()]
        assert len(blocks) >= 3 and all("{name}" in b and b.count("#") <= 5 for b in blocks)
        assert not any(w in bank.lower() for w in ("comment", "tag a", "like if", "follow for"))


def test_the_push_in_moves_and_keeps_the_credit_clear():
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    sys.path.insert(0, str(STUDIO)); sys.path.insert(0, str(STUDIO / "mathviz"))
    import dream_video as D
    v = D.Video.__new__(D.Video)                                             # a made-up still: no Blender in this test
    v.n, v.seed, v.credit, v.line = 90, 1, "song", ""
    from PIL import ImageFont
    v.font = ImageFont.load_default(); v.kick = np.zeros(90, np.float32)
    yy, xx = np.mgrid[0:2208, 0:1242].astype(np.float32)
    v.img = np.stack([xx / 1242, yy / 2208, 0.3 + 0 * xx], -1).astype(np.float32)
    v.far = (1 - yy / 2208).astype(np.float32); v.wet = (yy > 1500).astype(np.float32)
    v.X, v.Y = np.mgrid[0:D.H, 0:D.W].astype(np.float32)[::-1]
    v.glow = np.zeros_like(v.img); v.grain = [np.zeros((D.H // 2, D.W // 2), np.float32)] * 6
    a, b = v.frame(0), v.frame(89)
    assert a.shape == (D.H, D.W, 3) and a.dtype == np.uint8
    assert np.abs(a.astype(int) - b.astype(int)).mean() > 2                  # the picture has grown
    assert D.PUSH <= 1.15                                                    # within the still's 15% margin


def test_the_lines_speak_to_one_person_and_ask_for_nothing():
    """Dylan, 2026-12-08: "stuff like 'do you remember this from a dream'" over the picture."""
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    sys.path.insert(0, str(STUDIO)); sys.path.insert(0, str(STUDIO / "mathviz"))
    import dream_video as D
    assert set(D.LINES) == {"any"} | set(D.SCENES) and "do you remember this from a dream?" in D.LINES["any"]
    for lines in D.LINES.values():
        assert len(lines) >= 4
        for l in lines:
            assert l == l.lower() and len(l) <= 44, l
            assert not any(w in l for w in ("comment", "tag ", "follow", "like if", "share", "link in"))
    src = (STUDIO / "dream_video.py").read_text(encoding="utf-8")
    assert "K.pick('words', ['line', 'line', 'line', 'none']" in src
