"""studio/csviz/portrait.py (fourier.reveal `portrait`): works are in the art library and the line tour is sane."""
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def test_works_listed_in_the_art_library():
    works = json.loads((REPO / 'studio' / 'csviz' / 'portraits.json').read_text())
    lib = {w['key']: w for w in json.loads((REPO / 'studio' / 'art' / 'index.json').read_text())['works']}
    for w in works:
        assert w['key'] in lib and w['who']
        face = REPO / 'studio' / 'csviz' / 'faces' / w['key'].replace(':', '_')
        assert face.with_suffix('.png').exists() and Path(str(face) + '_crop.jpg').exists()
        x0, y0, x1, y1 = w['crop']; assert 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1


def test_line_tour_on_a_drawing():
    np = pytest.importorskip('numpy'); cv2 = pytest.importorskip('cv2'); pytest.importorskip('skimage')
    import sys; sys.path.insert(0, str(REPO / 'studio' / 'csviz')); import lineart
    img = np.full((400, 300, 3), 230, np.uint8)
    cv2.circle(img, (150, 160), 90, (20, 20, 20), 6); cv2.line(img, (60, 340), (240, 340), (20, 20, 20), 6)
    z, jump, crop = lineart.path(img, (0, 0, 1, 1), n=4096)
    z2, j2 = lineart.from_drawing(str(next((REPO / 'studio' / 'csviz' / 'faces').glob('*[0-9].png'))), n=4096)
    assert len(z2) == 4096 and 0 < j2.mean() < 0.6
    assert len(z) == 4096 and jump.dtype == bool and 0 < jump.mean() < 0.5
