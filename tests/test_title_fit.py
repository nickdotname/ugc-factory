import os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio'))


def test_every_sandart_title_fits_the_screen():
    pytest.importorskip('numba'); pytest.importorskip('cv2')
    import sandart_video as V
    f = V.font('Figtree.ttf', 46)
    try: f.set_variation_by_axes([600])
    except Exception: pass
    for name, lines in V.lines_bank().items():
        for line in lines:
            assert max(f.getlength(x) for x in V.wrap(line, f).split('\n')) <= 1000, (name, line)
