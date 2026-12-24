"""studio/bodybeat_video.py (@8bit.tests, style `bodybeat`): every note on an attack of the song, four levels that climb, the part
moving on the note's own frame, and the wiring."""
import re, sys
from pathlib import Path
import pytest, yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
BAIT = re.compile(r"\b(comment|tag|follow|link in bio|save|like|share|send|watch (till|to) the end)\b|%", re.I)


def BB():
    for m in ("numpy", "cv2", "scipy", "soundfile", "librosa"): pytest.importorskip(m)
    sys.argv = ["bodybeat"]
    import bodybeat_video
    return bodybeat_video


def test_the_chart_uses_only_given_hits_and_climbs():
    B = BB()
    for bpm in (90, 122, 142, 157):
        spb = 60 / bpm; hits = {q: (q * spb / 4 + .004 * (q % 3), "hat" if q % 4 else "kick", .8) for q in range(400) if q % 4 != 3}
        notes, st, beats = B.chart(hits, spb, 3); times = {h[0] for h in hits.values()}
        assert notes and all(t in times for t, _l, _v in notes) and 15 <= beats * spb <= 25 and notes[0][0] <= 1.5
        rate = [sum(len(l) for t, l, v in notes if v == k) / ((st[k] - st[k - 1]) * spb) for k in (1, 2, 3, 4)]
        assert rate == sorted(rate) and rate[3] > 2.2 * rate[0]
        assert all(l != "LR" for _t, l, v in notes if v < 3) and any(l == "LR" for _t, l, v in notes if v == 3)
        assert not B.chart({}, spb)[0]                                               # no hit, no note


@pytest.mark.parametrize("song,at", [("hair-of-the-dog", 98.), ("full-ride", 40.)])
def test_notes_land_on_the_sound(song, at):
    """The song's own waveform, looked at another way than the renderer does: how loud the highs are, in 1 ms steps, and where that climbs
    fastest near each note. Against the frame the part moves on: 20 ms or less nearly always, and no lean to one side."""
    B = BB(); import numpy as np, soundfile as sf; from scipy.signal import butter, sosfiltfilt
    B.K.FORCED.update(body="cheeks")
    try: v = B.Video(str(REPO / "studio" / "songs" / song), 5, at)
    finally: B.K.FORCED.clear()
    sr = sf.info(v.master).samplerate; y, _ = sf.read(v.master, start=int(round(v.t0 * sr)), frames=int(v.T * sr), dtype="float32", always_2d=True)
    h = sosfiltfilt(butter(4, 2000, "high", fs=sr, output="sos"), y.mean(1)); w = int(.003 * sr); e = np.log(np.sqrt(np.convolve(h * h, np.ones(w) / w, "same")) + 1e-4)
    at_ms = lambda k: e[np.clip((np.asarray(k) * sr / 1000).astype(int), 0, len(e) - 1)]; err = []
    for t, _l, _v, f in v.notes:
        ms = np.arange(int(t * 1000) - 30, int(t * 1000) + 31); err.append(1000 * f / B.FPS - ms[int(np.argmax(at_ms(ms + 3) - at_ms(ms - 3)))])
    err = np.array(err); assert np.mean(np.abs(err) <= 20) >= .88 and abs(np.median(err)) < 6 and np.median(np.abs(err)) < 13
    assert v.notes[0][0] <= 1.5 and 15 <= v.T <= 25
    for s in "LR":                                                                   # the part snaps on the note's own frame, never before it
        for f in v.hits[s]: assert v.squeeze(s, f) == 1 and v.squeeze(s, f - 1) < .5
        assert v.squeeze(s, 0) == 0 and v.squeeze(s, v.n - 1) == 0
    for k in B.BODIES:
        a, b = np.full((180, 270, 3), -1, np.float32), np.full((180, 270, 3), -1, np.float32); getattr(B, "body_" + k)(a, 0, 0); getattr(B, "body_" + k)(b, 1, 0)
        d = np.abs(a - b).sum(2) > 0; assert d[:, :135].sum() > 3 * d[:, 135:].sum() > -1, k      # left moves on the left of the screen


def test_wired_paused_and_no_bait():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8"); assert "VISUAL['bodybeat'] = 'bodybeat_video.py'" in src and "bodybeat='body'" in src
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8")); t = [x for x in cfg["targets"] if x["style"] == "bodybeat"]
    assert len(t) == 1 and t[0]["campaign"] == "pixel_tests" and t[0]["per_night"] == 1
    blocks = [b.strip() for b in (REPO / "campaigns/pixel_tests/captions/bodybeat.txt").read_text(encoding="utf-8").split("---") if b.strip()]
    assert len(blocks) >= 6 and all("🎧 {name}" in b for b in blocks) and not any(BAIT.search(b.splitlines()[0]) for b in blocks)
    B = BB(); assert not any(BAIT.search(w) for r in B.BODIES.values() for w in r[:4]) and set(t[0]["dice"]["body"]) == set(B.BODIES)
