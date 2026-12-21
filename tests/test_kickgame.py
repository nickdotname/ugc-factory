"""studio/kickgame_video.py (@8bit.tests, style `kickgame`): PAUSE ON THE KICK. The device is in its socket only on the
song's real kicks (a few frames each), never on frame 0, stops short on the traps, and the win holds at the end."""
import os
import re
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
BAIT = re.compile(r"\b(comment|tag|follow|link in bio|save|like this|share this|watch (till|to) the end)\b", re.I)


def KG():
    sys.argv = ['kickgame']
    import kickgame_video
    return kickgame_video


def test_plan_hits_only_real_kicks_and_levels_speed_up():
    V = KG(); gspb = 0.5
    kicks = [(1 + b) * gspb for b in range(0, 26)] + [(1 + 17.5) * gspb, (1 + 21.5) * gspb]   # four on the floor, two off-beat
    snares = [(1 + b) * gspb for b in range(1, 26, 2)]
    for speed in V.SPEEDS:
        ev, final, levels = V.plan(sorted(kicks), snares, gspb, 6, speed)
        hits = [e for e in ev if e[1] == 'hit']; traps = [e for e in ev if e[1] == 'trap']
        assert all(min(abs(h[0] - k) for k in kicks) < 1e-9 for h in hits)             # every hit is a real kick
        assert all(min(abs(t[0] - k) for k in kicks) > 0.1 for t in traps)              # a trap is never on a kick
        assert min(e[0] for e in ev) >= 0.45 * gspb                                     # frame 0 is the challenge
        per = {lv: [h[0] for h in hits if h[2] == lv] for lv in (1, 2, 3)}
        assert all(per.values()) and traps and all(t[2] == 3 for t in traps)
        gaps = {lv: min(b - a for a, b in zip(v, v[1:])) if len(v) > 1 else 99 for lv, v in per.items()}
        assert gaps[1] >= 3.5 * gspb and gaps[2] < gaps[1] and gaps[3] <= gaps[2]       # bar, then beat, then tighter
        dw = [h[3] for h in hits]; assert max(dw) <= 3 and min(dw) >= 1
        assert abs(final - 25 * gspb) < 1e-9 and all(e[0] < final for e in ev)


def test_motion_is_in_only_on_hits():
    V = KG(); gspb = 0.5
    kicks = [(1 + b) * gspb for b in range(0, 26)]
    ev, final, _ = V.plan(kicks, [], gspb, 6, 'rush')
    n = int(round((final + 1.5) * V.FPS)); th = V.motion(ev, final, n)
    on = {i for i, x in enumerate(th) if abs(x) < 1e-6}
    want = set()
    for t, kind, _lv, d in ev:
        f = int(round(t * V.FPS))
        if kind == 'hit': want |= set(range(f, f + d))
        else: assert abs(th[f]) >= V.MISS_DEG - 1e-6                                  # a trap stops just short
    ff = int(round(final * V.FPS)); want |= set(range(ff, n))
    assert on == want and 0 not in on
    assert n - ff >= int(1.5 * V.FPS)                                                   # the win holds ~1.5 s
    for t, kind, _lv, d in ev:                                                          # the frames either side miss visibly
        f = int(round(t * V.FPS))
        if kind == 'hit': assert abs(th[f - 1]) > 3 and abs(th[f + d]) > 3


def test_wired_and_no_bait():
    import importlib.util
    src = (REPO / 'studio' / 'nightly.py').read_text()
    assert "VISUAL['kickgame'] = 'kickgame_video.py'" in src and "'kickgame': 'device'" in src
    for name in ('WHOLE', 'OWN_CREDIT', 'OWN_SOUND'):
        line = next(l for l in src.splitlines() if l.startswith(name + ' = '))
        assert "'kickgame'" in line, name
    cfg = yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text(encoding='utf-8'))
    t = [x for x in cfg['targets'] if x['style'] == 'kickgame']
    assert len(t) == 1 and t[0]['campaign'] == 'pixel_tests' and not t[0].get('paused') and t[0]['per_night'] == 1
    bank = (REPO / 'campaigns' / 'pixel_tests' / 'captions' / 'kickgame.txt').read_text()
    hooks = [b.strip().splitlines()[0] for b in bank.split('---') if b.strip()]
    assert len(hooks) >= 6 and not any(BAIT.search(h) for h in hooks)
    assert all('🎧 {name}' in b for b in bank.split('---') if b.strip())
    V = KG()
    for s in list(V.SUB.values()) + list(V.LEVEL_NAME.values()):
        assert (len(s) * 6 - 1) <= 250                                                 # fits the 270 px canvas at scale 1
    assert "'kickgame'" in (REPO / 'scripts' / 'dash_data.py').read_text()


def test_renders_a_frame_from_the_song():
    for m in ('numpy', 'cv2', 'scipy', 'soundfile', 'librosa'): pytest.importorskip(m)
    V = KG()
    V.K.FORCED.update(device='plug', duo='santa')
    try: v = V.Video(str(REPO / 'studio' / 'songs' / 'talk'), 5, 40.0)
    finally: V.K.FORCED.clear()
    assert 12 * V.FPS <= v.n <= 25 * V.FPS
    assert not v.is_on(0) and v.level(0) == 1 and v.won(v.n - 1)
    f0, fh = v.small(0), v.small(v.hit_frames[0])
    assert f0.shape == (480, 270, 3) and (abs(f0 - fh).mean() > 5)                     # the party on is plainly another picture
    import numpy as np
    g = v.gain(48000, int((v.t1 - v.t0) * 48000))
    t = [e[0] for e in v.events if e[1] == 'hit'][3]
    assert g[int((t + 0.01) * 48000)] > 0.99 and g[int((t - 0.1) * 48000)] < 0.5        # full on the kick, muffled before
