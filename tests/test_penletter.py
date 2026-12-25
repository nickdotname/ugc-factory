"""The pen letter (studio/penletter_video.py): wired and paused, every letter keeps the page's rules, and a frame draws."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
STUDIO = REPO / "studio"
sys.path.insert(0, str(STUDIO))
OWN_FOLDER = "penletter"        # tests/conftest.py: its own ink.py, not another format's
LETTERS = sorted(p for p in (STUDIO / "penletter" / "letters").glob("*.py") if p.stem != "__init__")


def test_wired_and_paused():
    yaml = pytest.importorskip("yaml")
    ts = [t for t in yaml.safe_load((STUDIO / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if t.get("style") == "penletter"]
    assert [t["campaign"] for t in ts] == ["notes_her"] and all(t["per_night"] == 0 for t in ts)      # 2026-12-24: still cards only
    n = (STUDIO / "nightly.py").read_text(encoding="utf-8")
    for name in ("WHOLE", "OWN_SOUND", "OWN_CREDIT", "SUBJECT"):
        assert "'penletter'" in re.search(r"^%s = \{[^\n]*" % name, n, re.M).group(0), name
    text = (REPO / "campaigns" / "notes_her" / "captions" / "penletter.txt").read_text(encoding="utf-8")
    assert text.count("{name}") >= 4 and not re.search(r"\b(comment|follow|tag|save|share|link in bio)\b", text, re.I)


@pytest.mark.parametrize("p", LETTERS, ids=lambda p: p.stem)
def test_letters(p):
    slug = p.stem.replace("_", "-"); src = p.read_text(encoding="utf-8")
    assert (STUDIO / "songs" / slug / "song.json").exists()
    t0, t1 = (float(x) for x in re.search(r"^T0, T1 = ([\d.]+), ([\d.]+)", src, re.M).groups())
    assert 15 <= t1 - t0 <= 25
    written = " ".join(re.findall(r"\(['\"]([^'\"]+)['\"], \d+\.\d+\)", src)).lower()
    assert "emma" not in src.lower() and not re.search(r"\b(shit|fuck|bitch)", written)       # no names, no spelled-out swears on the page
    assert not re.search(r"close.?quarters|sisyphus", written)


def test_a_letter_goes_out_once():
    """Only the one function is loaded: importing nightly.py runs the whole night (it is a script)."""
    import ast, os
    src = (STUDIO / "nightly.py").read_text(encoding="utf-8")
    fn = next(x for x in ast.parse(src).body if isinstance(x, ast.FunctionDef) and x.name == "penletter_ok")
    ns = {"os": os, "HERE": str(STUDIO)}; exec(compile(ast.Module([fn], []), "nightly.py", "exec"), ns); ok = ns["penletter_ok"]
    assert ok("myth-of-sisyphus", []) and not ok("no-such-song", [])
    assert not ok("myth-of-sisyphus", [dict(style="penletter", song="myth-of-sisyphus")])


def test_the_loop_closes():
    """The last frame's sheet is the first frame's: same marks, and the pen already on its way in."""
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2")
    import shutil
    if not shutil.which("gcc"): pytest.skip("no compiler")
    sys.path.insert(0, str(STUDIO / "penletter"))
    import importlib, ink
    L = importlib.import_module("letters.myth_of_sisyphus"); f = ink.Film(L); n = round(L.dur * ink.FPS); a, b = f.frame(0).astype(int), f.frame(n - 1).astype(int)
    d = np.abs(a - b).mean(2)
    assert np.median(d) < 4 and d[:, :150].mean() < 6 and d[1300:, :600].mean() < 6      # away from the pen, which is moving
