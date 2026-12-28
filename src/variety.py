"""What keeps a page from looking the same day after day: one set of rules for the nightly render and for booking.

Pure and standard-library only: ``studio/nightly.py`` uses it to decide how many videos each style makes tonight and
which subject they may not show, ``src/cli.py`` to decide which styles fill the day and which clip follows which.
docs/brain/learning.md "Variety" explains the rules; docs/brain/reviews/2026-12-23-sameness.md is why they exist.
"""

from __future__ import annotations

import ast
import colorsys
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import median
from typing import Any, Callable, Iterable, Mapping, Sequence

#: Days a subject (studio/nightly.py SUBJECT) rests before a page shows it again, as far as its other subjects allow.
#: It is also what limits a style: with 2 subjects it gets 2 posts in REST_DAYS, with 5 it gets 5.
REST_DAYS = 7
#: The repo's own line between Instagram's first small audience and the next (studio/EXPERIMENTS.md "sent on").
SENT_ON = 800.0
#: A style is a winner on fewer views than that when it does this many times what the page's other styles do.
WINNER_RATIO, WINNER_MIN_VIEWS = 2.0, 300.0
#: A style is judged, and held to its week, once this many of its posts have been counted: a new format gets its reading first.
COUNTED = 3


# --- which knob says what a video is about -----------------------------------------------------------------------

def read_subjects(source: str) -> dict[str, str]:
    """studio/nightly.py's SUBJECT out of its source text: the literal, and every later ``SUBJECT.update(style='knob')``
    and ``SUBJECT['style'] = 'knob'`` (2026-12-23: booking read the literal only, so the 20 newest styles had no
    same-subject guard at all)."""
    out: dict[str, str] = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id == "SUBJECT":
                value = _literal(node.value)
                if isinstance(value, dict):
                    out.update({str(k): str(v) for k, v in value.items()})
            elif (
                isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == "SUBJECT"
            ):
                key, value = _literal(target.slice), _literal(node.value)
                if isinstance(key, str) and isinstance(value, str):
                    out[key] = value
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if (
                isinstance(call.func, ast.Attribute) and call.func.attr == "update"
                and isinstance(call.func.value, ast.Name) and call.func.value.id == "SUBJECT"
            ):
                for kw in call.keywords:
                    value = _literal(kw.value)
                    if kw.arg and isinstance(value, str):
                        out[kw.arg] = value
    return out


def _literal(node: ast.AST) -> Any:
    try:
        return ast.literal_eval(node)
    except ValueError:
        return None


# --- how often a style may come round ------------------------------------------------------------------------------

def winner(views: Sequence[float], others: Sequence[float]) -> bool:
    """Whether people are being shown a style on its page now (`views`: its latest counted posts, `others`: the rest of the
    page's): a median past SENT_ON, or WINNER_RATIO times the others'. A winner keeps the slots set for it by hand and its
    subjects rest three days, as before: the pages that feel the same are the ones where nothing is being shown to
    anybody, and physics.bounce.lab's rings (1,358-6,948 views on six of the last seven) are not to be cut for being rings."""
    if len(views) < COUNTED:
        return False
    mid = median(views)
    return mid >= SENT_ON or (mid >= WINNER_MIN_VIEWS and bool(others) and mid >= WINNER_RATIO * median(others))


def latest_views(
    posts: Iterable[Mapping[str, Any]], recipes: Iterable[Mapping[str, Any]], live: Mapping[str, tuple[str, Sequence[str]]],
    today: date, last: int = 10, days: int = 28,
) -> dict[str, list[float]]:
    """style -> the views of its latest posts, newest first, a day old at least (``posts``: one page's part of
    cqdash/data.json). ``live``: style -> (its subject knob, the subjects it can still show): a post of a subject that has
    been retired says nothing about what the style makes now."""
    clip = {(e.get("creative"), e.get("clip")): e for e in recipes if e.get("clip")}
    first, until = (today - timedelta(days=days)).isoformat(), (today - timedelta(days=1)).isoformat()
    out: dict[str, list[float]] = {}
    for p in sorted(posts, key=lambda p: str(p.get("posted") or ""), reverse=True):
        views, day = (p.get("m") or {}).get("views"), str(p.get("posted") or "")[:10]
        entry = clip.get((p.get("creative"), p.get("clip")))
        if views is None or entry is None or not first <= day <= until:
            continue
        style = str(entry.get("style"))
        knob, subjects = live.get(style, ("", ()))
        if subjects and str((entry.get("knobs") or {}).get(knob)) not in subjects:
            continue
        if len(out.setdefault(style, [])) < last:
            out[style].append(float(views))
    return out


def allowance(subjects: int, weekly: Any = None, free: bool = False) -> int | None:
    """How many posts a style gets in REST_DAYS: ``weekly:`` on its nightly.yaml target when set, else one for each
    subject it has. None: no limit (``free``: a winner or a style too new to judge; one with no subject knob; one whose
    menu is not known yet)."""
    if weekly is not None:
        return max(0, int(weekly))
    return None if free or subjects <= 0 else subjects


def shared_slot(key: str) -> tuple[str, ...]:
    """The styles a ``style_quota`` key names: one, or several that share its slots and take turns ("boarding|socks|crossing")."""
    return tuple(s.strip() for s in key.split("|"))


#: Days between two posts of one style that shares a slot, however few of its partners have a video ready.
TURN_DAYS = 4


def turns(styles: Sequence[str], last: Mapping[str, str]) -> list[str]:
    """Styles that share a slot, whose turn it is first: never shown, then shown longest ago (``last``: style -> ISO day);
    level, in the order they are written."""
    return sorted(styles, key=lambda s: last.get(s, ""))


@dataclass(frozen=True)
class Style:
    """One style of a page, for `spread`."""

    base: int                       # the posts a day set for it by hand
    seen: int = 0                   # its posts in the last REST_DAYS
    allowed: int | None = None      # `allowance`: its own slots stop here
    subjects: int | None = None     # what it may grow to on slots others gave up: one post a subject a week; None: `allowed`, or no limit
    hard: bool = False              # `weekly:` was set by hand: over it only when the page has nothing else at all
    extra: bool = True              # may take a slot another style gave up (not a one-off film or a planned one)
    stock: int | None = None        # clips it has ready (booking), None: not a limit (tonight's renders)


def spread(styles: Mapping[str, Style], posts: int | None = None) -> dict[str, int]:
    """How many posts each style gets for one day: the hand-set numbers, less what is over a style's allowance, the
    freed slots given to the page's other styles, and never fewer in all than the hand-set numbers would have given
    (``posts``: than that many, when booking has a day to fill and some style has no clip ready).

    1. a style over its allowance gives its slots up;
    2. each freed slot goes to the style with the most of its allowance left, at most one extra a style;
    3. still short: slots go back to the styles that gave them up, the least over their allowance first;
    4. still short (a style with `weekly:`, or an empty stock): one more extra for any style;
    5. and a `weekly:` style is used again only when nothing else is left."""
    def most(s: Style, n: int) -> int:
        return n if s.stock is None else min(n, s.stock)

    goal = sum(s.base for s in styles.values()) if posts is None else posts
    out = {
        k: most(s, s.base if s.allowed is None else min(s.base, max(0, s.allowed - s.seen))) for k, s in styles.items()
    }

    def grows_to(s: Style) -> int | None:
        return s.allowed if s.subjects is None or s.allowed is not None else s.subjects

    def load(k: str) -> float:
        s = styles[k]
        top = grows_to(s)
        per_week = top if top is not None else max(1, s.base) * REST_DAYS
        return (s.seen + out[k]) / max(per_week, 0.5)

    def fill(may: Mapping[str, int]) -> None:
        while sum(out.values()) < goal:
            free = [k for k, top in may.items() if out[k] < most(styles[k], top)]
            if not free:
                return
            out[min(free, key=lambda k: (load(k), out[k]))] += 1

    def room(s: Style) -> int:
        top = grows_to(s)
        return s.base + 1 if top is None else min(s.base + 1, max(0, top - s.seen))

    live = {k: s for k, s in styles.items() if s.base > 0}
    fill({k: room(s) for k, s in live.items() if s.extra})
    fill({k: s.base for k, s in live.items() if not s.hard})
    fill({k: s.base + 1 for k, s in live.items() if s.extra and not s.hard})
    fill({k: s.base + 2 for k, s in live.items() if s.extra and not s.hard})
    fill({k: s.base for k, s in live.items()})
    return out


def since(today: date, days: int = REST_DAYS) -> str:
    """The first date (ISO) that still counts as the last ``days`` days on ``today``."""
    return (today - timedelta(days=days - 1)).isoformat()


# --- what a video looks like ---------------------------------------------------------------------------------------

_HUES = ((15, "red"), (45, "orange"), (70, "yellow"), (160, "green"), (200, "teal"), (250, "blue"), (292, "purple"),
         (345, "pink"), (361, "red"))


def colour_of(rgb: bytes) -> str:
    """The dominant colour family of some pixels (packed RGB) and how bright they are: 'purple dark', 'green mid',
    'grey bright' (hardly any colour), 'mixed dark' (a rainbow: no family has 40% of the colour). '' for no pixels."""
    n = len(rgb) // 3
    if not n:
        return ""
    weight: Counter[str] = Counter()
    luma = 0.0
    coloured = 0
    for k in range(0, n * 3, 3):
        r, g, b = rgb[k], rgb[k + 1], rgb[k + 2]
        luma += 0.299 * r + 0.587 * g + 0.114 * b
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.22 or v < 0.14:
            continue
        coloured += 1
        weight[next(name for top, name in _HUES if h * 360 < top)] += int(1000 * s * v)
    luma /= n
    light = "dark" if luma < 75 else "bright" if luma > 160 else "mid"
    if coloured < 0.12 * n:
        return f"grey {light}"
    name, top = weight.most_common(1)[0]
    return f"{name if top >= 0.4 * sum(weight.values()) else 'mixed'} {light}"


def same_colour(a: str, b: str) -> bool:
    """Two videos that read as one colour: the same family, and for greys the same brightness too (a white page after a
    black one is a change; dark purple after purple is not)."""
    if not a or not b:
        return False
    fa, fb = a.split(" ")[0], b.split(" ")[0]
    return a == b if fa == "grey" else fa == fb


def cast_of(spec: Any, knobs: Mapping[str, Any]) -> str:
    """nightly.yaml ``cast:`` on a target: who is in its videos when it is the same company every time ('dolls'), or
    ``{knob: {option: name}}`` when only some of its videos have them. '' when nobody in particular."""
    if isinstance(spec, str):
        return spec
    if isinstance(spec, Mapping):
        for knob, names in spec.items():
            name = names.get(str(knobs.get(str(knob)))) if isinstance(names, Mapping) else None
            if name:
                return str(name)
    return ""


@dataclass(frozen=True)
class Look:
    """What a viewer would recognise in a clip."""

    style: str = ""
    subject: str = ""
    colour: str = ""
    cast: str = ""


def clash(a: Look, b: Look, style: int = 2) -> int:
    """How much two posts next to each other look like the same video again: the same scene or the same cast weighs
    most, then the colour, then the style (``style``: more than the colour on a page that never runs one twice in a row)."""
    return (
        (8 if a.subject and a.subject == b.subject else 0)
        + (6 if a.cast and a.cast == b.cast else 0)
        + (4 if same_colour(a.colour, b.colour) else 0)
        + (style if a.style and a.style == b.style else 0)
    )


def alternate(styles: Sequence[str], may: Callable[[int, int], bool]) -> list[int]:
    """An order for a day's posts with no style twice in a row, or as near to it as swaps get: ``styles`` is what each slot
    holds now ('' = something else, next to anything), and the answer says which of them goes in each slot. ``may(k, slot)``:
    whether post k can go out at that slot. Posts trade places two at a time, the best trade first, so a day that is fine is
    left alone and few posts move."""
    order = list(range(len(styles)))

    def runs(o: Sequence[int]) -> int:
        return sum(1 for a, b in zip(o, o[1:]) if styles[a] and styles[a] == styles[b])

    now = runs(order)
    while now:
        best: tuple[int, list[int]] | None = None
        for i in range(len(order)):
            for j in range(i + 1, len(order)):
                if styles[order[i]] == styles[order[j]] or not (may(order[i], j) and may(order[j], i)):
                    continue
                new = order[:]
                new[i], new[j] = new[j], new[i]
                left = runs(new)
                if left < now and (best is None or left < best[0]):
                    best = left, new
        if best is None:
            return order
        now, order = best
    return order


def returns(keys: Sequence[tuple[date, str]], days: int, last: int = 14) -> float | None:
    """The share of the last ``last`` posts whose key (style, scene or colour) the page had shown in the ``days`` days
    before them. ``keys``: (day, key) for each post, oldest first; posts with no key are left out. None: none has one."""
    rows = [(k, d, v) for k, (d, v) in enumerate(keys) if v][-last:]
    if not rows:
        return None
    hits = sum(any(v == v2 and (d - d2).days <= days for d2, v2 in keys[:k]) for k, d, v in rows)
    return hits / len(rows)


def distinct(values: Iterable[str]) -> int:
    return len({v for v in values if v})
