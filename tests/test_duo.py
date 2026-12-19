"""The duo's shared drawings (studio/duo.py): the hat and characters for renderers that do not draw with cairo."""
import os, sys
import pytest

np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('PIL')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio'))
import duo


def test_kinds_alternate_and_none_is_empty():
    assert duo.kinds('santa', 3) == ['santa', 'elf', 'santa'] and duo.kinds('elf') == ['elf', 'santa']
    assert duo.kinds('none') == [] and duo.kinds('') == []
    assert duo.PICK == ['santa', 'elf', 'none'] and duo.ODDS == [2, 2, 1]   # on four videos in five


def test_hat_sits_above_the_head_in_his_colour():
    for kind, chan in (('santa', 0), ('elf', 2)):
        im = np.zeros((200, 200, 3), np.uint8)
        duo.hat_cv(im, 100, 120, 30, 0, kind)
        ys, xs = np.nonzero(im.sum(2))
        assert ys.min() < 120 - 30 and ys.max() < 120                   # all of it over the head's middle, some above its top
        on = im[im.sum(2) > 0].astype(int)
        strong = on[np.abs(on[:, 0] - on[:, 2]) > 60]                    # the coloured cone (not the white fur)
        assert len(strong) > 200 and (strong[:, chan] > strong[:, 2 - chan]).all()


def test_stamps_work_on_float_layers_and_at_the_edge():
    f = np.zeros((120, 120, 3), np.float32)
    duo.ball_cv(f, 60, 70, 20, 'elf', 12); assert f.max() > 200 and f.dtype == np.float32
    edge = np.zeros((60, 60, 3), np.uint8)
    duo.head_cv(edge, 2, 3, 20, 'santa'); duo.ball_cv(edge, 400, 400, 20, 'santa'); duo.hat_cv(edge, 30, 30, 20, 0, 'nobody')   # clipped, off, unknown: no error
    assert edge.any()


def test_avatar_and_sticker_are_rgba_cutouts():
    a = duo.avatar('santa', 64); s = duo.sticker(150)
    assert a.mode == 'RGBA' and a.size == (64, 64) and a.getpixel((0, 0))[3] == 0 and a.getpixel((32, 40))[3] == 255
    assert s.mode == 'RGBA' and s.size[0] == 150 and s.getpixel((0, 0))[3] == 0
    px = np.asarray(s).astype(int); solid = px[px[..., 3] > 200]
    assert ((solid[:, 0] > 180) & (solid[:, 2] < 90)).sum() > 100 and ((solid[:, 2] > 180) & (solid[:, 0] < 90)).sum() > 100   # a red one and a blue one


def test_box_person_stands_on_the_ground_with_a_hat():
    for kind in ('santa', 'elf'):
        boxes = duo.box_person(kind, 1.8)
        assert min(lo[1] for lo, hi, c in boxes) == 0 and max(hi[1] for lo, hi, c in boxes) > 1.8      # feet on y = 0, the hat above the head
        assert all(all(a < b for a, b in zip(lo, hi)) for lo, hi, c in boxes)
        assert duo.WHO[kind]['main'] in [c for _, _, c in boxes] and duo.FUR in [c for _, _, c in boxes]
