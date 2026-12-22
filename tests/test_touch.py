"""studio/touch_video.py (@glitch.archive.exe, style `touch`): plain until a hand touches something, then a long glitch run
by the song. Each clip is shown once."""
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag|follow|link in bio|save|like this|share this|watch (till|to) the end)\b", re.I)


def test_clips_are_there_and_make_sense():
    clips = json.loads((REPO / 'studio' / 'touch' / 'clips.json').read_text(encoding='utf-8'))['clips']
    assert len({c['id'] for c in clips}) == len(clips) >= 2
    for c in clips:
        assert (REPO / 'studio' / 'touch' / c['asset']).exists()
        assert c['touch'] - c['from'] >= 1.0 and c['to'] - c['touch'] >= 0.6            # a plain second first, room for the tear after
        assert all(0 <= x <= 1 for x in c['at']) and c['storm'][1] - c['storm'][0] >= 1.5 and c['storm'][1] <= c['to']


def test_wired_and_no_bait():
    src = (REPO / 'studio' / 'nightly.py').read_text(encoding='utf-8')
    assert "VISUAL['touch'] = 'touch_video.py'" in src and "'touch': 'clip'" in src
    for name in ('WHOLE', 'OWN_CREDIT', 'OWN_SOUND', 'SHOWS_FOOTAGE'):
        assert "'touch'" in next(l for l in src.splitlines() if l.startswith(name + ' = ')), name
    cfg = yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text(encoding='utf-8'))
    t = [x for x in cfg['targets'] if x['style'] == 'touch']
    assert len(t) == 1 and t[0]['campaign'] == 'glitch_archive' and t[0]['per_night'] == 1
    bank = (REPO / 'campaigns' / 'glitch_archive' / 'captions' / 'touch.txt').read_text(encoding='utf-8')
    blocks = [b.strip() for b in bank.split('---') if b.strip()]
    assert len(blocks) >= 8 and not any(BAIT.search(b.splitlines()[0]) for b in blocks) and all('🎧 {name}' in b for b in blocks)


def test_plain_then_torn_then_home(monkeypatch):
    for m in ('numpy', 'cv2', 'scipy', 'soundfile', 'librosa', 'PIL'): pytest.importorskip(m)
    import numpy as np
    monkeypatch.syspath_prepend(str(REPO / 'studio')); monkeypatch.setattr(sys, 'argv', ['touch', '--frames'])
    import touch_video as V
    V.K.FORCED.update(clip='door', storm='14')
    try: v = V.Video(str(REPO / 'studio' / 'songs' / 'evil-close-quarters'), 3, 30.0, 46.0)
    finally: V.K.FORCED.clear()
    assert 40 <= v.T1 <= V.CLEAN and 12 * V.FPS <= v.n - v.T1 <= 17 * V.FPS
    first = np.asarray(v.picture(0)); src = v.A.f[v.A.touch].astype(np.float32)
    assert abs(first - v.A.f[v.A.touch - v.T1]).max() == 0
    for i in range(v.T1, v.T1 + 8): torn = v.picture(i)
    assert abs(torn - src).mean() > 8
    assert abs(v.home(torn, v.n - 1) - first).max() == 0                                  # the last frame is frame 0: it loops
