"""Whether two finished videos look like the same video, from eight tiny frames of each.

A page may show a video that looks like one it already showed only a week or more later (Dylan, 2026-12-26: "we should
space out copies way more than we have been ... almost a week later or more"). A subject name alone cannot say which those
are: two ``fight`` videos of one line-up run in different arenas, two ``cover_ascii`` tunnels are the same picture. So
nightly keeps a print of every video (`print` in recipes.json, studio/look.py) and booking compares prints (src/cli.py).

Pure and standard-library only. A print is ``FRAMES`` frames of 9 x 16 pixels, four bits a channel, packed as text (~2 KB).
"""

from __future__ import annotations

import base64
import binascii
import colorsys
import zlib
from functools import lru_cache
from statistics import median

FRAMES, WIDTH, HEIGHT = 8, 9, 16
_FRAME = WIDTH * HEIGHT * 3
#: Two videos of one style and subject whose pictures and whose colours are nearer than these are one video to a viewer. Measured
#: 2026-12-26 on 104 pairs looked at by eye. Pictures: the two L trains .20, copies of the ascii covers, drains and clocks .02 to
#: .36, the same idea in another arena mostly over it. Colours: copies .00 to .26; a dish of sand and a dish of pink, or one
#: program in two palettes, .36 and up.
COPY, SAME_COLOURS = 0.36, 0.33
#: Nearer than this it is one film made twice, whatever its style: for a clip whose recipe was lost, so its style is not known.
SAME_FILM = 0.02
#: Days before a page shows the same-looking video again.
SPACING_DAYS = 7


def pack(rgb: bytes) -> str:
    """The print of FRAMES raw RGB frames of WIDTH x HEIGHT, '' when there are not that many bytes."""
    if len(rgb) != FRAMES * _FRAME:
        return ""
    half = bytes((rgb[k] & 0xF0) | (rgb[k + 1] >> 4) for k in range(0, len(rgb), 2))
    return base64.b64encode(zlib.compress(half, 9)).decode("ascii")


@lru_cache(maxsize=4096)
def _frames(text: str) -> tuple[tuple[int, ...], ...]:
    try:
        half = zlib.decompress(base64.b64decode(text, validate=True))
    except (ValueError, binascii.Error, zlib.error):
        return ()
    if len(half) * 2 != FRAMES * _FRAME:
        return ()
    flat = [v for b in half for v in ((b & 0xF0) + 8, ((b & 0x0F) << 4) + 8)]
    return tuple(tuple(flat[k * _FRAME:(k + 1) * _FRAME]) for k in range(FRAMES))


@lru_cache(maxsize=4096)
def _detail(text: str) -> float:
    """How much there is to see: the mean distance of a pixel from its frame's own middle colour."""
    total = 0.0
    for frame in _frames(text):
        for c in range(3):
            plane = frame[c::3]
            mid = median(plane)
            total += sum(abs(v - mid) for v in plane)
    return total / (FRAMES * _FRAME)


@lru_cache(maxsize=65536)
def distance(a: str, b: str) -> float | None:
    """0 for the same pictures, about 1 for unrelated ones. Each frame is held against the nearest frame of the other video,
    so two loops of one scene that start at different moments still match. None when either print cannot be read."""
    fa, fb = _frames(a), _frames(b)
    if not fa or not fb:
        return None
    table: list[list[float]] = [[sum(abs(p - q) for p, q in zip(x, y)) / _FRAME for y in fb] for x in fa]
    near: float = (sum(min(row) for row in table) + sum(min(col) for col in zip(*table))) / (2 * FRAMES)
    return near / ((_detail(a) + _detail(b)) / 2 + 4)


_HUES = 12


@lru_cache(maxsize=4096)
def _colours(text: str) -> tuple[tuple[float, ...], float]:
    """The share of each of _HUES hues in the film's colour (each pixel split between the two it lies between), and how much
    colour there is at all (0 to 1). No shares when it is as good as grey."""
    share, total, pixels = [0.0] * _HUES, 0.0, 0
    for frame in _frames(text):
        for k in range(0, _FRAME, 3):
            r, g, b = frame[k] / 255, frame[k + 1] / 255, frame[k + 2] / 255
            pixels += 1
            strength = max(r, g, b) - min(r, g, b)
            if strength < 0.12:
                continue
            at = colorsys.rgb_to_hsv(r, g, b)[0] * _HUES
            low, part = int(at) % _HUES, at - int(at)
            share[low] += strength * (1 - part)
            share[(low + 1) % _HUES] += strength * part
            total += strength
    much = total / max(1, pixels)
    return (tuple(v / total for v in share) if much > 0.01 else ()), much


def recoloured(a: str, b: str) -> float:
    """How different the colours of two films are: 0 the same, 1 none in common."""
    (x, much_x), (y, much_y) = _colours(a), _colours(b)
    if x and y:
        return 1 - sum(map(min, x, y))
    return 1.0 if max(much_x, much_y) > 0.03 else 0.0


def same(a: str, b: str) -> bool:
    """Whether the two prints are one video to a viewer: the same pictures in the same colours. False when either is missing."""
    d = distance(a, b) if a and b else None
    return d is not None and d <= COPY and recoloured(a, b) <= SAME_COLOURS


def same_film(a: str, b: str) -> bool:
    """Whether two prints are one film rendered twice (2026-12-24: the studio ran twice in a night). Far stricter than `same`:
    it is asked of clips nobody knows the style of, where two cards of one text page (.02 to .06 apart) must not count;
    scripts/print_orphans.py gives a second render its twin's own print, so the pair is 0 apart."""
    d = distance(a, b) if a and b else None
    return d is not None and d <= SAME_FILM and recoloured(a, b) <= SAME_FILM
