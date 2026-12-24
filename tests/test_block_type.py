"""studio/text_video.py's `block` setting (2026-12-16, a type experiment for the notes pages after a picture Dylan sent):
narrow grotesque, every row pulled out to both edges, soft, on one flat colour. One card in three since 2026-12-20."""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def TV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['text']
    return pytest.importorskip("text_video")


def make(TV, seed, **kn):
    TV.K.FORCED.update(kn)
    try: return TV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 30.0, 39.0)
    finally: TV.K.FORCED.clear()


def test_the_block_is_justified_whole_and_inside_the_column(TV):
    import numpy as np
    for seed, paper in ((3, 'white'), (10, 'black'), (17, 'tint'), (24, 'white'), (31, 'tint')):
        v = next(v for v in (make(TV, s, set='block', paper=paper) for s in range(seed, seed + 40)) if not v.roster)      # a list is always a plain card
        assert v.set == 'block'; card = v.draw_card().astype(int); x0, y0, col, hgt, rows = v.block_box
        assert [w for r in rows for w in r] == v.text.replace(' / ', ' ').split()          # the thought as written, nothing added, dropped or reordered
        assert 2 <= len(rows) <= 8 and TV.SAFE_Y[0] <= y0 and y0 + hgt <= TV.SAFE_Y[1] + 8
        paper_rgb = card[5, 5]; ink = np.abs(card - paper_rgb).sum(2) > 150
        assert not ink[:, :x0].any() and not ink[:, x0 + col:].any() and not ink[:y0].any() and not ink[y0 + hgt:].any()
        assert (card[:y0] == paper_rgb).all()                                              # one flat colour, no gradient
        f, size, _ = v.block_rows()
        for k, row in enumerate(rows):
            base = y0 + 4 + size * 0.725 + k * size * TV.BLOCK_PITCH
            band = ink[int(base - size * 0.5):int(base)]; xs = np.where(band.any(0))[0]
            assert xs.min() <= x0 + 12                                                     # every row starts at the left edge
            if len(row) > 1: assert xs.max() >= x0 + col - 12, (row, xs.max())             # and a row of several words ends at the right one


def test_block_is_one_card_in_three_never_a_list_and_its_font_is_ours_to_ship(TV):
    vs = [make(TV, seed) for seed in range(1, 301)]; sets = [v.set for v in vs if not v.roster]
    assert set(sets) == {'card', 'block'} and 0.25 < sets.count('block') / len(sets) < 0.42       # Dylan, 2026-12-20: an experiment beside the plain card, not its replacement
    assert all(v.set == 'card' for v in vs if v.roster)
    assert (REPO / 'fonts' / 'LiberationSans-Regular.ttf').exists()
    lic = (REPO / 'fonts' / 'OFL-LiberationSans.txt').read_text()
    assert 'SIL Open Font License' in lic and 'Liberation' in lic
