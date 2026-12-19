"""The duo: two drawn characters who appear across the network's videos (Dylan, 2026-12-18: "use these two in most of the
content across the accounts just in different styles... two guys wearing Santa/elf hats, red and blue", after the
EDUCATION cover art).

They are characters, never people: a red one in a floppy Santa hat and a blue one in a pointed elf hat, each in a shirt
of his colour open over a white one. No faces from photos, no likeness: a renderer draws them in its own style (neon
line, chibi, low poly, sims). This module holds the palette and a cairo hat any 2D style can put on a head.

    duo.hat(c, x, y, r, tilt_deg, 'santa' | 'elf', line=None, alpha=1.0)    # (x, y) the head's centre, r its radius
"""
import math

RED, RED_DARK = (222, 52, 44), (150, 26, 24)
BLUE, BLUE_DARK = (44, 150, 238), (22, 84, 160)
BLUE_BAND = (150, 214, 255)
FUR = (246, 244, 240)
WHO = {'santa': dict(main=RED, dark=RED_DARK), 'elf': dict(main=BLUE, dark=BLUE_DARK)}


def _rgb(col, a): return (col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, a)


def hat(c, x, y, r, tilt=0.0, kind='santa', line=None, alpha=1.0, lw=None):
    """A hat sitting on a head of radius r centred at (x, y), tilted by `tilt` degrees (+ = toward screen right).
    santa: a soft red cone flopping to one side, white fur brim, white pompom. elf: a tall blue cone, a light-blue band,
    a white pompom on the tip. `line` outlines it (a neon style passes its line colour)."""
    lw = lw or max(1.5, r * 0.12)
    c.save(); c.translate(x, y); c.rotate(math.radians(tilt))
    brim_y = -r * 0.62; bw = r * 1.08
    if kind == 'santa':
        c.move_to(-bw * 0.95, brim_y)
        c.curve_to(-bw * 0.7, brim_y - r * 1.25, bw * 0.4, brim_y - r * 1.55, bw * 1.35, brim_y - r * 0.55)   # flops right
        c.curve_to(bw * 1.1, brim_y - r * 0.75, bw * 0.75, brim_y - r * 0.55, bw * 0.95, brim_y)
        c.close_path(); c.set_source_rgba(*_rgb(RED, alpha)); c.fill_preserve()
        if line: c.set_source_rgba(*_rgb(line, alpha)); c.set_line_width(lw); c.stroke()
        else: c.new_path()
        tip = (bw * 1.38, brim_y - r * 0.5)
    else:
        c.move_to(-bw * 0.9, brim_y); c.curve_to(-bw * 0.6, brim_y - r * 1.2, -bw * 0.1, brim_y - r * 1.9, bw * 0.15, brim_y - r * 2.25)
        c.curve_to(bw * 0.35, brim_y - r * 1.6, bw * 0.75, brim_y - r * 0.9, bw * 0.9, brim_y); c.close_path()
        c.set_source_rgba(*_rgb(BLUE, alpha)); c.fill_preserve()
        if line: c.set_source_rgba(*_rgb(line, alpha)); c.set_line_width(lw); c.stroke()
        else: c.new_path()
        c.move_to(-bw * 0.55, brim_y - r * 0.62); c.line_to(bw * 0.55, brim_y - r * 0.62)                    # the light band
        c.set_source_rgba(*_rgb(BLUE_BAND, alpha)); c.set_line_width(r * 0.28); c.stroke()
        tip = (bw * 0.15, brim_y - r * 2.25)
    # fur brim and pompom
    c.save(); c.translate(0, brim_y); c.scale(1, 0.32); c.arc(0, 0, bw, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*_rgb(FUR, alpha)); c.fill()
    c.arc(tip[0], tip[1], r * 0.26, 0, 2 * math.pi); c.fill()
    c.restore()
