"""cutout's `line` words (2026-12-21): the sung line in pieces that fit two rows, instead of one word at a time."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _phrases():
    """The function alone: the renderer itself needs numpy, cv2 and the footage."""
    src = (ROOT / "studio" / "cutout_video.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "phrases")
    ns: dict = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "cutout", "exec"), ns)
    return ns["phrases"]


def test_a_line_comes_in_pieces_of_four_words_in_order():
    ws = [("Work", 1.0), ("all", 1.2), ("day", 1.4), ("so", 1.6), ("I", 1.8), ("can", 2.0), ("play", 2.2), ("all", 2.4), ("night.", 2.6)]
    ps = _phrases()([(3.0, ws)], 0, 10)
    assert [[w for w, _ in p[2]] for p in ps] == [["WORK", "ALL", "DAY", "SO"], ["I", "CAN", "PLAY", "ALL"], ["NIGHT"]]
    assert all(a[1] <= b[0] for a, b in zip(ps, ps[1:])) and ps[-1][1] == 2.6 + 0.9


def test_an_untrusted_line_is_spread_over_its_span():
    ps = _phrases()([(4.0, [(w, 2.0) for w in "one two three four five six seven eight".split()])], 0, 10)
    assert [p[0] for p in ps] == [2.0, 3.0]


def test_pieces_outside_the_window_are_left_out():
    assert _phrases()([(9.0, [("hello", 8.0)])], 0, 5) == []
