"""ascii.terminal.dreams' captions follow what the video is made of (2026-11-29: "watch the letters move with the kick"
went out under a voxel tennis court). Scenes drawn in letters take captions/ascii.txt; each pixel world (court, bridge,
hoops, subway: studio/ascii_video.py PIXEL) takes its own captions/ascii-<scene>.txt; a clip with no recipe takes the
song's bank, which says only what is true of both."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

from src import cli
from src.config import CampaignConfig
from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
CDIR = REPO / "campaigns" / "ascii_art"
LETTERS = re.compile(r"\b(letters?|ascii|characters?|text|type|monospace|punctuation|columns?)\b")
PIXELS = re.compile(r"\b(pixels?|voxels?|blocks?|sprites?)\b")


def _renderer() -> tuple[list[str], dict[str, int]]:
    tree = ast.parse((REPO / "studio" / "ascii_video.py").read_text(encoding="utf-8"))
    vals = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("SCENES", "PIXEL")}
    return vals["SCENES"], vals["PIXEL"]


def _firsts(path: Path) -> list[str]:
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8, path
    return [d.body.split("\n")[0].lower() for d in bank]


def test_every_pixel_world_has_its_own_bank_and_never_says_letters() -> None:
    scenes, pixel = _renderer()
    assert set(pixel) == {"bridge", "court", "hoops", "subway"} and set(pixel) <= set(scenes)
    own = {"court": ("tennis", "rally", "shot is struck"), "subway": ("train", "rider"), "bridge": ("diver", "bridge", "river"),
           "hoops": ("bounce of the ball", "bench", "two on two")}
    for scene in pixel:
        for line in _firsts(CDIR / "captions" / f"ascii-{scene}.txt"):
            assert not LETTERS.search(line), (scene, line)
            for other in set(pixel) - {scene}:                               # nothing from another world
                assert not any(w in line for w in own[other]), (scene, line, other)


def test_letter_scenes_share_a_bank_that_never_says_pixels_or_shows_code() -> None:
    scenes, pixel = _renderer()
    for scene in set(scenes) - set(pixel):
        assert not (CDIR / "captions" / f"ascii-{scene}.txt").exists(), scene   # all letter scenes read ascii.txt
    for line in _firsts(CDIR / "captions" / "ascii.txt"):
        assert not PIXELS.search(line), line
        # layout 'clean' has no code panel, and only boulder and jelly are raymarched 3D; no planet any more
        assert not re.search(r"underneath|scrolling|editor|pause it|raymarch|3d|planet|eighty|@, #", line), line


def test_banks_for_clips_without_a_recipe_say_only_what_both_kinds_show() -> None:
    for path in [CDIR / "captions.txt", *sorted((CDIR / "creatives").glob("*/captions.txt"))]:
        for line in _firsts(path):
            assert not LETTERS.search(line) and not PIXELS.search(line), (path, line)


def test_a_clip_takes_the_bank_of_its_scene(tmp_path, monkeypatch) -> None:
    campaigns = tmp_path / "campaigns"
    (campaigns / "fix" / "captions").mkdir(parents=True)
    monkeypatch.setattr(cli, "CAMPAIGNS_DIR", campaigns)
    for name in ("ascii", "ascii-court"):
        (campaigns / "fix" / "captions" / f"{name}.txt").write_text("x\n{name}\n", encoding="utf-8")
    (campaigns / "fix" / "recipes.json").write_text(json.dumps({"nightly": [
        {"creative": "talk", "clip": "hook_01.mp4", "style": "ascii", "knobs": {"scene": "court"}},
        {"creative": "talk", "clip": "hook_02.mp4", "style": "ascii", "knobs": {"scene": "galaxy"}},
    ]}), encoding="utf-8")
    config = CampaignConfig.model_validate({
        "slug": "fix", "timezone": "America/New_York", "creatives": [{"name": "talk", "title": "Talk"}],
        "composition": {"bodies_per_video": 0},
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"}, "notify": {"webhook_secret": "DISCORD_WEBHOOK"},
    })
    assert cli._clip_banks(config, campaigns / "fix") == {"talk": {"hook_01.mp4": "ascii-court", "hook_02.mp4": "ascii"}}


def test_ascii_cinema_never_promises_black_and_white_or_rockets() -> None:
    """Its look is paper, green phosphor or amber, and its reel comedy, dream or a launch."""
    text = (REPO / "campaigns" / "ascii_cinema" / "captions.txt").read_text(encoding="utf-8").lower()
    assert "black and white" not in text and "rocket" not in text
