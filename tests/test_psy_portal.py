"""The portal field of psy_video.py (studio/psy_portal.py, 2026-12-08): sharp, full size, a walker, no words."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "studio"))


def _portal(subject="walker"):
    import psy_portal as P
    col = lambda t: np.array([0.5 + 0.5 * np.cos(6.283 * (t + k)) for k in (0.0, 0.33, 0.67)], np.float32)
    return P, P.Portal(6, col, list(range(0, 300, 15)), 300, 4, subject)


def test_portal_is_full_size_bold_and_loops():
    P, p = _portal("none")
    a, b = p.frame(0), p.frame(150)
    assert a.shape == (P.H, P.W, 3) and a.dtype == np.float32 and 0 <= a.min() and a.max() <= 1
    lum = a.mean(-1)
    assert (lum < 0.08).mean() > 0.15 and (lum > 0.5).mean() > 0.05          # black and bright bands, not a soft wash
    assert np.abs(a - b).mean() > 0.05                                       # it moves
    assert np.abs(p.frame(300) - a).mean() < 0.01                            # a whole number of rings: the end meets the start


def test_walker_is_a_dark_figure_above_the_credit():
    P, p = _portal("walker")
    _, q = _portal("none")
    d = np.abs(p.frame(40) - q.frame(40)).sum(-1) > 0.2
    ys, xs = np.nonzero(d)
    assert 700 < ys.min() < 1000 and ys.max() < 1470                         # head under the centre, feet above the song credit
    assert abs(xs.mean() - P.W / 2) < 40 and 150 < xs.max() - xs.min() < 420


def test_portal_is_on_the_menu_with_a_caption_bank_and_no_hook():
    src = (REPO / "studio" / "psy_video.py").read_text(encoding="utf-8")
    assert "'portal'" in src and "plan['hook'] = '' if plan['field'] == 'portal'" in src and "CQ_CARDS" in src
    bank = (REPO / "campaigns" / "psy_station" / "captions" / "psy-portal.txt").read_text(encoding="utf-8")
    blocks = [b for b in bank.split("---") if b.strip()]
    assert len(blocks) >= 4 and all("{name}" in b and b.count("#") <= 5 for b in blocks)
    assert not any(w in bank.lower() for w in ("comment", "tag a", "like if", "follow for"))
