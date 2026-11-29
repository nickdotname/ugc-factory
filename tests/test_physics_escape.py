"""physics.bounce.lab's `escape` scene: its caption bank, and the low-pass that opens as the rings break."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end)\b", re.I)


def test_escape_has_its_own_honest_bank() -> None:
    path = REPO / "campaigns" / "physics_sims" / "captions" / "physics-escape.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5
        # the ring count is drawn per video (1,000-1,500): no caption may name one
        assert not re.search(r"\d,\d{3}|\b1500\b|\b1000\b", d.body.split("\n")[0]), d.body


def _centroid(x, sr):
    import numpy as np
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return float((np.fft.rfftfreq(len(x), 1 / sr) * spec).sum() / spec.sum())


def test_the_filter_opens_with_the_rings_and_ends_dry() -> None:
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    pytest.importorskip("cv2")
    pytest.importorskip("soundfile")
    sys.path.insert(0, str(REPO / "studio"))
    pv = pytest.importorskip("physics_video")
    sr = 44100
    y = np.random.default_rng(1).standard_normal((sr * 4, 2)).astype(np.float32) * 0.1
    opened = np.clip(np.linspace(-0.1, 1.3, len(y)), 0, 1)                 # shut, opening, then fully open
    out = pv.sweep_lowpass(y, sr, opened)
    early, late = _centroid(out[sr // 4: sr // 2, 0], sr), _centroid(out[-sr // 4:, 0], sr)
    assert early < 900 < 9000 < late, (early, late)
    assert np.allclose(out[-sr // 8:], y[-sr // 8:], atol=1e-5)               # fully open is the song untouched
    assert np.sqrt((out[: sr // 4] ** 2).mean()) < np.sqrt((y[: sr // 4] ** 2).mean())
