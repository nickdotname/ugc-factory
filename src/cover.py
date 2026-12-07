"""The cover frame: which moment of a video Instagram shows as its still (``thumb_offset``).

Without one Instagram uses frame 0, and frame 0 of our videos is usually the weakest picture in them: an opener
being typed into an empty terminal, a 3-2-1, a black fade-in, an empty maze or an unfilled outline. The cover is what
a Reel looks like everywhere it is not playing: the profile grid, the Reels tab, search results, an audio page's
grid and Explore tiles. So render picks one per video.

The pick is deliberately simple and needs no renderer to say anything: the video is sampled a few times a second as
tiny RGB frames (``FfmpegRenderer.cover_ms`` decodes them; this module only scores bytes), and the frame with the
most detail and contrast wins, in a settled stretch after the opener and before the payoff in the video's last 40%. A frame that is nearly black
or nearly white never wins, and neither does a flat one. When nothing qualifies (a very short or blank video) the answer is None, and Instagram
keeps frame 0, exactly as before.
"""

from __future__ import annotations

from typing import Sequence

#: The size frames are scored at: tiny is enough to tell a full picture from an empty one, and costs nothing.
SAMPLE_W, SAMPLE_H = 36, 64
#: Frames sampled per second of video.
SAMPLE_FPS = 2
#: Never a frame before this (the opener: what moves in the first 1.2 s, docs/brain/research/openers.md) ...
SKIP_HEAD_SEC = 1.5
#: ... or in the first fraction of the video (fade-ins), or past LAST_FRACTION of it: the end is where the reveal,
#: the answer, the winner or the end card sits, and a cover that gives the answer away kills the reason to watch.
#: Formats whose question lives only in the first second fix their own cover (``posting.cover_at_sec``).
HEAD_FRACTION, LAST_FRACTION = 0.15, 0.60
#: Mean brightness outside this range is a black or white frame, never a cover (our pages are often dark: a terminal,
#: dots on black, so only true black is ruled out here; an empty dark frame loses on MIN_SCORE instead).
MIN_MEAN, MAX_MEAN = 4.0, 250.0
#: A frame this flat (detail + contrast + colour) is empty, whatever its brightness.
MIN_SCORE = 6.0
#: Up to this much extra score for the last allowed frame over the first, so a near-tie goes to the later, fuller one.
LATER_LEAN = 0.15


def frame_score(frame: bytes | Sequence[int], width: int = SAMPLE_W, height: int = SAMPLE_H) -> float:
    """How much there is to see in one RGB frame (``width*height*3`` bytes, rgb24): mean absolute difference between
    neighbouring pixels of its grey (detail, edges, text), half its grey standard deviation (contrast) and half its
    colourfulness (Hasler and Suesstrunk's metric: a drawn picture beats the dim code or caption above it). 0 for a
    black or white frame."""
    n = width * height
    data = bytes(frame[:n * 3])
    if len(data) < n * 3 or n == 0:
        return 0.0
    r, g, b = data[0::3], data[1::3], data[2::3]
    px = [(299 * r[i] + 587 * g[i] + 114 * b[i]) / 1000 for i in range(n)]
    mean = sum(px) / n
    if not MIN_MEAN <= mean <= MAX_MEAN:
        return 0.0
    std = (sum((p - mean) ** 2 for p in px) / n) ** 0.5
    edges = 0.0
    count = 0
    for y in range(height):
        row = y * width
        for x in range(width - 1):
            edges += abs(px[row + x] - px[row + x + 1])
            count += 1
    for y in range(height - 1):
        row = y * width
        for x in range(width):
            edges += abs(px[row + x] - px[row + width + x])
            count += 1
    rg = [r[i] - g[i] for i in range(n)]
    yb = [(r[i] + g[i]) / 2 - b[i] for i in range(n)]
    m_rg, m_yb = sum(rg) / n, sum(yb) / n
    s_rg = (sum((v - m_rg) ** 2 for v in rg) / n) ** 0.5
    s_yb = (sum((v - m_yb) ** 2 for v in yb) / n) ** 0.5
    colour = (s_rg ** 2 + s_yb ** 2) ** 0.5 + 0.3 * (m_rg ** 2 + m_yb ** 2) ** 0.5
    return float(edges / max(count, 1) + 0.5 * std + 0.5 * colour)


def pick_cover(
    raw: bytes, duration_sec: float, *, fps: float = SAMPLE_FPS,
    width: int = SAMPLE_W, height: int = SAMPLE_H,
) -> int | None:
    """The cover's time in milliseconds, from ``raw``: consecutive ``width``x``height`` rgb24 frames sampled ``fps``
    times a second from the start of a ``duration_sec`` video. A frame scores as its weaker neighbour (a settled
    stretch), and near-ties go to the later frame (``LATER_LEAN``: most of our pictures build up, so later is fuller). None when no frame in the allowed stretch is worth showing (Instagram
    then keeps frame 0)."""
    size = width * height * 3
    if size <= 0 or fps <= 0 or duration_sec <= 0:
        return None
    first = max(SKIP_HEAD_SEC, HEAD_FRACTION * duration_sec)
    last = duration_sec * LAST_FRACTION
    scores = [frame_score(raw[i * size:(i + 1) * size], width, height) for i in range(len(raw) // size)]
    best: tuple[float, float] | None = None
    for i in range(len(scores)):
        t = i / fps
        if t < first or t > last:
            continue
        # A frame counts only as much as its weaker neighbour: a cover sits in a settled stretch, never on a cut or a
        # frame the picture is still arriving in (sampling is only accurate to half a sample).
        score = min(scores[max(i - 1, 0):i + 2])
        if score < MIN_SCORE:
            continue
        score *= 1 + LATER_LEAN * t / duration_sec
        if best is None or score > best[0]:
            best = (score, t)
    return None if best is None else int(round(best[1] * 1000))
