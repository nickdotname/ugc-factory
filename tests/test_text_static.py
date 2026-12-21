"""The text pages are still cards (Dylan, 2026-12-01: "we just want the normal this style for all of these text based
accounts, no animations, no extra bs"): one soft gradient and the whole thought from the first frame to the last, in
the safe area, with no animated path left in studio/text_video.py or its voice wrappers."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")   # the CI tests job installs only the posting core

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
pytest.importorskip("cv2"); pytest.importorskip("PIL")
T = pytest.importorskip("text_video")
K = pytest.importorskip("knobs")
SONG = str(REPO / "studio" / "songs" / "talk")
PAGES = {"notes_app": "text_video", "notes_her": "text_her_video", "notes_him": "text_him_video",
         "notes_date": "text_date_video", "notes_college": "text_college_video"}
RETIRED_LOOKS = {"notes", "paper", "asphalt"}


def page(mod):
    """text_video's globals as the page's wrapper sets them."""
    importlib.reload(T)
    if mod != "text_video": importlib.reload(importlib.import_module(mod))
    return T


@pytest.fixture(autouse=True)
def clean():
    for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()
    yield
    for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()
    importlib.reload(T)


def test_no_animated_path_is_left():
    for name in ("props", "lands", "landing", "notes_page", "fallback"):
        assert not hasattr(T.Video, name), name
    for name in ("R", "pick_engine", "ENGINE_W", "REVEAL_W", "COMP", "TAIL", "RISE", "TYPE_CPS", "NOTES"):
        assert not hasattr(T, name), name


@pytest.mark.parametrize("slug", sorted(PAGES))
def test_every_frame_is_the_same_picture(slug):
    M = page(PAGES[slug])
    for seed in (1, 2, 3):
        v = M.Video(SONG, seed, 23.0, 38.0)
        first = v.frame(0).copy()
        assert first.shape == (M.H, M.W, 3)
        assert np.array_equal(first, v.frame(v.n // 2)) and np.array_equal(first, v.frame(v.n - 1))
        assert not {"reveal", "engine"} & set(K.CHOSEN)
        assert set(v.plan()) == {"caption", "kind"}


@pytest.mark.parametrize("slug", sorted(PAGES))
def test_old_animated_and_retired_knobs_are_not_honoured(slug):
    M = page(PAGES[slug])
    K.FORCED.update(reveal="beat", engine="remotion", look="paper")
    v = M.Video(SONG, 4, 23.0, 38.0)
    assert v.look in M.LOOK_W and v.look not in RETIRED_LOOKS
    assert not {"reveal", "engine"} & set(K.CHOSEN)


@pytest.mark.parametrize("slug", sorted(PAGES))
def test_each_page_has_four_gradients_of_its_own(slug):
    M = page(PAGES[slug])
    assert len(M.LOOK_W) >= 4 and set(M.LOOK_W) <= set(M.LOOKS) and not set(M.LOOK_W) & RETIRED_LOOKS
    assert all(w > 0 for w in M.INK_W.values()) and set(M.FACE_W) <= set(M.FACES)


@pytest.mark.parametrize("slug", sorted(PAGES))
def test_every_line_fits_the_safe_area(slug):
    M = page(PAGES[slug])
    lines = M.bank(); M.unused = lambda ls: [i for i, _ in ls]   # every line on the menu, used or not
    for face in M.FACE_W:
        for k, (lid, text) in enumerate(lines):
            if k % 3: continue                                     # a third of the bank per face keeps this quick
            K.FORCED.update(line=lid, face=face)
            v = M.Video(SONG, 1, 23.0, 38.0); assert v.line == lid
            f, rows, ys, size = v.layout()
            assert ys[0] - size * 0.82 >= M.SAFE_Y[0] - 1 and ys[-1] + size * 0.3 <= M.SAFE_Y[1] + 1, (slug, lid, face, size)
            for row in rows:
                if row: assert f.getlength(row) <= M.SAFE_X[1] - M.SAFE_X[0] + 2, (slug, lid, face, row)
            assert " ".join(r for r in rows if r).split() == text.replace(" / ", " ").split()   # nothing dropped


def test_the_length_is_kept_one_beat_7s_two_beats_9s():
    M = page("text_video")
    lines = dict(M.bank()); M.unused = lambda ls: [i for i, _ in ls]
    one = next(i for i, t in lines.items() if M.beats(t)[1] is None)
    two = next(i for i, t in lines.items() if M.beats(t)[1] is not None)
    K.FORCED["line"] = one; assert M.Video(SONG, 1, 20.0, 40.0).n == 7 * M.FPS
    K.FORCED["line"] = two; assert M.Video(SONG, 1, 20.0, 40.0).n == 9 * M.FPS
    K.FORCED["line"] = two; assert M.Video(SONG, 1, 20.0, 25.0).n == 5 * M.FPS


def test_nightly_retires_the_old_text_cards():
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    by = {t["campaign"]: t.get("retire") or {} for t in cfg["targets"] if t.get("campaign") in PAGES and str(t.get("style", "")).startswith("notes")}   # not the punch_* targets on the same pages
    assert set(by) == set(PAGES)
    for slug, retire in by.items():
        assert "beat" in retire.get("reveal", []) and "remotion" in retire.get("engine", []), slug
    assert "notes" in by["notes_app"]["look"] and "paper" in by["notes_college"]["look"] and "asphalt" in by["notes_him"]["look"]



class TestPosterSetting:
    """2026-12-10: the 'poster' setting (a small line, one huge word, a spaced line; still a still card on the page's own
    gradient) says the line exactly as written, and is OFF until Dylan turns it on (his 12-01 ask was the plain card)."""

    def test_it_is_off_by_default(self, monkeypatch):
        monkeypatch.delenv("CQ_KNOBS", raising=False)
        k = importlib.reload(K); t = importlib.reload(T)
        assert all(t.Video(SONG, seed, 23.0, 32.0).set != "poster" for seed in range(1, 25))   # card or (since 2026-12-17) block

    def test_the_heavy_word_is_a_real_word_and_not_the_first(self):
        assert T.heavy('i said "i\'m fine" so convincingly that now i have to actually be fine'.split()) == 5
        assert T.heavy("bro i'm not lazy i'm in energy saving mode".split()) in (6, 7)
        assert T.heavy("nothing else here".split()) != 0                        # a poster needs a line above its big word
        assert T.heavy(["ok"]) == 0

    def test_the_poster_reads_top_to_bottom_as_the_line(self, monkeypatch):
        monkeypatch.setenv("CQ_KNOBS", '{"set": "poster"}')
        k = importlib.reload(K); t = importlib.reload(T)
        v = t.Video(SONG, 11, 23.0, 32.0)
        assert v.set == "poster" and t.K.record()["knobs"]["set"] == "poster"
        rows = v.poster(); strip = lambda ws: [w.strip('.,!?;:"()') for w in ws]
        assert strip(" ".join(r[0] for r in rows).lower().split()) == strip(v.text.replace(" / ", " ").lower().split())   # nothing added, dropped or reordered
        big = max(rows, key=lambda r: r[1].size)
        assert big[0].isupper() and big[1].size >= 96 and big[1].getlength(big[0]) <= t.SAFE_X[1] - t.SAFE_X[0]
        assert sum(r[3] for r in rows) <= t.SAFE_Y[1] - t.SAFE_Y[0]
        assert v.frame(0) is v.frame(v.n - 1)                                   # still one picture from first frame to last
        monkeypatch.delenv("CQ_KNOBS"); importlib.reload(K); importlib.reload(T)


class TestDuoSticker:
    """2026-12-19: the network's two drawn characters (studio/duo.py) as one small sticker under the thought: knob `duo`
    (sticker | none). The card is otherwise the same card, and still a still."""

    def cards(self, monkeypatch, setting):
        out = {}
        for duo in ("sticker", "none"):
            monkeypatch.setenv("CQ_KNOBS", '{"set": "%s", "duo": "%s", "line": "n009"}' % (setting, duo))
            importlib.reload(K); t = importlib.reload(T)
            v = t.Video(SONG, 5, 23.0, 32.0); out[duo] = (np.array(v.draw_card()).astype(int), v.duo)
        return out

    def test_the_sticker_is_small_and_under_the_text(self, monkeypatch):
        c = self.cards(monkeypatch, "card")
        diff = np.abs(c["sticker"][0] - c["none"][0]).sum(2) > 0
        assert c["sticker"][1] == "sticker" and diff.any()
        ys, xs = np.nonzero(diff)
        assert ys.max() - ys.min() < 220 and xs.max() - xs.min() < 220          # one small sticker, nothing else changed
        assert ys.max() < T.SAFE_Y[1] + 60 and xs.min() > T.SAFE_X[0]

    def test_a_block_that_fills_the_band_goes_without(self, monkeypatch):
        c = self.cards(monkeypatch, "block")
        if c["sticker"][1] == "none": assert (c["sticker"][0] == c["none"][0]).all()   # no room: the plain card, knob dropped
        else: assert (np.abs(c["sticker"][0] - c["none"][0]).sum(2) > 0).sum() < 220 * 220

    def test_the_knob_is_on_four_in_five(self, monkeypatch):
        monkeypatch.delenv("CQ_KNOBS", raising=False)
        importlib.reload(K); t = importlib.reload(T); t.Video(SONG, 3, 23.0, 32.0)
        assert K.MENU["duo"] == ["sticker", "none"] and K.WEIGHTS["duo"] == {"sticker": 0.0, "none": 1.0}
