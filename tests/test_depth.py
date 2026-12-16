"""studio/depth_video.py: the hidden shape must not tear the picture. On 2026-12-16 a posted "7" showed a band of torn
slivers as tall as the shape (cliff edges: the row skipped D px on the way up and repeated D px on the way down, and
both seams echoed every repeat to the right edge). The height map's sides are now sloped and the copy blends on slopes."""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def DV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['depth']
    return pytest.importorskip("depth_video")


def test_no_shape_has_a_cliff(DV):
    import numpy as np
    for P in (112, 128):
        D = round(P * 0.2)
        for shape in DV.SHAPES:
            for kind in ('mesa', 'dome'):
                z = DV.height(DV.shape_mask(shape, DV.W // 2 + 30, DV.HS // 2, 560), kind, D)
                step = float(np.abs(np.diff(P - D * z, axis=1)).max())
                assert step <= 0.9, (shape, kind, step)                       # the repeat never changes by a pixel from one column to the next
                assert z.max() > 0.6 and (z[z > 0] >= 0.02).all()             # still clearly raised, and the page itself exactly flat


def test_the_picture_holds_the_shape_and_cancels(DV):
    import numpy as np, cv2
    for kind, shape in (('mesa', '7'), ('dome', 'star')):
        DV.K.FORCED.update({'shape': shape, 'kind': kind, 'texture': 'confetti', 'repeat': '120', 'pulse': 'off'})
        try: v = DV.Video(str(REPO / "studio" / "songs" / "notta-problem"), 316125, 101.28, 123.57)
        finally: DV.K.FORCED.clear()
        assert v.cancel_zero == 0.0                                           # off the shape, a copy one repeat over lies exactly on the picture
        # the depth as two eyes find it: at each point, the shift near P at which the picture matches itself
        g = cv2.cvtColor(v.S, cv2.COLOR_RGB2GRAY).astype(np.float32); best = np.zeros(g.shape, np.float32); err = np.full(g.shape, 1e9, np.float32)
        for s in range(v.P - v.D - 2, v.P + 3):
            d = cv2.boxFilter(np.abs(g - np.roll(g, s, 1)), -1, (15, 15)); m = d < err; err[m] = d[m]; best[m] = s
        x0 = v.P + 10
        assert np.corrcoef(((v.P - best) / v.D)[:, x0:].ravel(), v.z[:, x0:].ravel())[0, 1] > 0.9
        # no torn column: next-door columns never differ more than the plain texture's own next-door columns do
        tex = np.abs(np.diff(v.S[:, :v.P].astype(int), axis=1)).sum(2).mean(0).max()
        pic = np.abs(np.diff(v.S.astype(int), axis=1)).sum(2).mean(0).max()
        assert pic <= tex * 1.15, (kind, pic, tex)


def test_the_old_cliff_kinds_are_retired():
    import yaml
    y = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text()); T = y['targets'] if isinstance(y, dict) else y
    for t in T:
        if t.get('style') == 'depth': assert set(t.get('retire', {}).get('kind', [])) == {'flat', 'round'}
