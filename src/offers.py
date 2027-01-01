"""The line under a post that offers what a comment brings by DM (cqdm/rules.json, `ask`).

Added when the post goes out, so posts already queued carry it too, and only while that page's DM rule is `on`: a post
never offers something nobody sends. Which posts: those whose caption has one of the rule's `tags`.
2026-12-30, Dylan: the vacuum, mower and plow videos of @algorithm.races and the game Clean Up - Vacuum Simulator.
2026-12-31, Dylan: its window, pool, street sweeper and harvest videos too (`also`, in words that do not say the game has them).
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path
from typing import Any

RULES = Path(__file__).resolve().parents[1] / "cqdm" / "rules.json"


def offer_for(channel_id: Any, caption: str | None, post_id: str = "", rules: Path = RULES) -> tuple[str, str] | None:
    """(line for the caption, second comment), or None. The same post always gets the same words."""
    try:
        data = json.loads(rules.read_text(encoding="utf-8"))
        for page in [data, *data.get("more", [])]:
            if str(page.get("ig_id")) != str(channel_id) or page.get("mode") != "on":
                continue
            for rule in page["rules"]:
                first = rule.get("ask")
                for ask in [first, *first.get("also", [])] if first else []:  # `also`: other videos, other words
                    if {t.lower() for t in ask["tags"]} & set((caption or "").lower().split()):
                        turn = zlib.crc32(str(post_id).encode())
                        return ask["caption"][turn % len(ask["caption"])], ask["comment"][turn % len(ask["comment"])]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError):
        return None  # a post never fails over its offer
    return None


def with_offer(caption: str, line: str) -> str:
    """The line on its own, right above the song credit; at the end when there is none."""
    lines = caption.split("\n")
    at = next((i for i, x in enumerate(lines) if x.startswith("\N{HEADPHONE}")), None)
    if at is None:
        return f"{caption.rstrip()}\n\n{line}"
    return "\n".join([*lines[:at], "", line, "", *lines[at:]])
