"""Caption text rules shared by render and the Instagram publisher: the hashtag cap and search keyword lines.

**Hashtags.** Instagram takes at most five hashtags on a post or Reel (December 2025), and the caption and the first
comment share the five. ``cap_post`` keeps the caption's first five and gives the first comment only what is left.

**Keyword lines** (the ``kw`` caption knob, 2026-11-30). Instagram search reads the plain words of a caption, so a
niche post can carry a short line of the terms people search for (``fluid simulation · wind tunnel · airflow``). The
lines live in each campaign's ``keywords.yaml``, keyed by the clip's studio style or ``<style>-<knob value>`` for a
knob in ``KW_KNOBS`` (``physics-escape``, ``earth-quakes``, ``illusion-wheel``), and every line under a key must be
true of every video that key can land on. A clip whose recipe matches no key gets no line and no ``kw`` record.
``kw`` is an A/B: ``none`` (no line), ``line`` (terms joined by `` · ``) or ``brackets`` (``[a] [b] [c]``), drawn
1:1:1 on its own dice per video and recorded on the queue item and history entry (``caption_knobs``), which
studio/learn.py scores as ``knob:kw`` like any renderer knob.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

#: Instagram allows five hashtags on a post or Reel (since December 2025), caption and first comment together.
MAX_HASHTAGS = 5
HASHTAG = re.compile(r"(?<![\w#])#\w+")

#: The kw knob's options, drawn evenly.
KW_MODES: tuple[str, ...] = ("none", "line", "brackets")
#: Knobs a keyword key can be split by: `<style>-<value>` beats `<style>` for a clip whose recipe has that value.
KW_KNOBS: tuple[str, ...] = ("scene", "kind", "topic", "test", "reel", "source", "place", "field", "format")
KEYWORDS_FILE = "keywords.yaml"
#: A keyword line is 3-6 plain search terms.
KW_MIN_TERMS, KW_MAX_TERMS = 3, 6


def count_hashtags(text: str | None) -> int:
    return len(HASHTAG.findall(text or ""))


# 2026-12-20 (Muse's public review): "link in bio to stream" asks were still going out on ~60% of posts, from queue
# entries rendered before the 12-18 fix, and one first comment asked people to save the post. Any line asking for a
# bio click or a save is dropped from captions and first comments at the last step, whatever made the text.
ASK_LINE = re.compile(r"link in (?:our |the )?bio|linked in (?:our |the )?bio|\bsave (?:it|this)\b", re.I)


def strip_asks(text: str | None) -> str:
    """The text without any line that asks for a bio click or a save."""
    if not text:
        return text or ""
    lines = [l for l in text.split("\n") if not ASK_LINE.search(l)]
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def cap_hashtags(caption: str, limit: int = MAX_HASHTAGS) -> str:
    """The caption with only its first ``limit`` hashtags: the rest are dropped,
    and the spaces they leave are tidied, so a post is never refused for them."""
    caption = strip_asks(caption)
    seen = 0

    def keep(match: re.Match[str]) -> str:
        nonlocal seen
        seen += 1
        return match.group(0) if seen <= limit else ""

    out = HASHTAG.sub(keep, caption)
    if seen <= max(limit, 0):
        return caption
    return "\n".join(re.sub(r"[ \t]{2,}", " ", line).rstrip() for line in out.split("\n")).strip()


def cap_post(
    caption: str, first_comment: str | None, limit: int = MAX_HASHTAGS
) -> tuple[str, str | None]:
    """(caption, first comment) with at most ``limit`` hashtags between them: the caption keeps its first ``limit``,
    the comment gets what is left. A comment that was only hashtags is dropped (None)."""
    capped = cap_hashtags(caption, limit)
    first_comment = strip_asks(first_comment) or None
    if not first_comment:
        return capped, first_comment
    room = max(limit - count_hashtags(capped), 0)
    comment = cap_hashtags(first_comment, room)
    return capped, comment if comment.strip() else None


# ------------------------------------------------------------------ keyword lines


def load_keywords(campaign_dir: Path) -> dict[str, list[tuple[str, ...]]]:
    """key -> keyword lines (each a tuple of terms) from the campaign's keywords.yaml; empty when it has none.

    Raises ValueError for a line that is not 3-6 plain terms (no '#', no brackets, no '·'), so a bad file fails the
    tests rather than a post."""
    import yaml

    path = campaign_dir / KEYWORDS_FILE
    if not path.is_file():
        return {}
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: expected a mapping of key -> lines")
    out: dict[str, list[tuple[str, ...]]] = {}
    for key, lines in raw.items():
        got: list[tuple[str, ...]] = []
        for line in lines or []:
            terms = tuple(str(t).strip() for t in (line or []) if str(t).strip())
            if not KW_MIN_TERMS <= len(terms) <= KW_MAX_TERMS:
                raise ValueError(f"{path}: {key}: {list(terms)} needs {KW_MIN_TERMS}-{KW_MAX_TERMS} terms")
            if any(re.search(r"[#\[\]·\n]", t) for t in terms):
                raise ValueError(f"{path}: {key}: {list(terms)}: terms are plain words")
            got.append(terms)
        if got:
            out[str(key)] = got
    return out


def keyword_key(style: str | None, knobs: Mapping[str, Any] | None, bank: Mapping[str, Any]) -> str | None:
    """The keywords.yaml key a clip's lines come from: `<style>-<value>` for the first KW_KNOBS knob that has one,
    else `<style>`, else None (no line: never a line written for another picture)."""
    if not style:
        return None
    for knob in KW_KNOBS:
        value = (knobs or {}).get(knob)
        if value not in (None, "") and f"{style}-{value}" in bank:
            return f"{style}-{value}"
    return style if style in bank else None


def format_keywords(terms: Sequence[str], mode: str) -> str:
    """One keyword line in the given kw mode ('' for none)."""
    if mode == "line":
        return " · ".join(terms)
    if mode == "brackets":
        return " ".join(f"[{t}]" for t in terms)
    return ""


def pick_keywords(lines: Sequence[tuple[str, ...]], seed: str) -> tuple[str, str]:
    """(kw mode, the line to add) for one video, on dice of its own (seeded by the video's id, so it never moves the
    render's own random draws)."""
    # Two hashes of the id stand in for dice: `random` is only allowed in src/ports.py and src/vcs.py (tests/test_acceptance.py).
    def roll(salt: str, n: int) -> int:
        return int.from_bytes(hashlib.sha256(f"kw:{salt}:{seed}".encode()).digest()[:8], "big") % n
    mode = KW_MODES[roll("mode", len(KW_MODES))]
    terms = list(lines)[roll("line", len(lines))] if lines else ()
    return mode, format_keywords(terms, mode) if terms else ""


def with_keywords(text: str, line: str) -> str:
    """The caption with the keyword line after its main line and before any hashtags: just before the first line
    (after the first) that carries a hashtag, else straight after the first line."""
    if not line or not text.strip():
        return text
    lines = text.split("\n")
    at = next((i for i, ln in enumerate(lines) if i > 0 and HASHTAG.search(ln)), 1)
    return "\n".join([*lines[:at], line, *lines[at:]])
