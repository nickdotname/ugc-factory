"""The scenery and the printed floors, one group per spread (painted for the press like cast.py)."""
import math
import numpy as np
from popup.press import Pen, INK, G1, G2, G3, CREAM, mix, smooth
from popup.cast import RED, BLUE, wool

PP = 330


def floor(fn, ppu=300):
    p = Pen((-1.75, -1.75, 1.75, 1.75), ppu); fn(p); p.rect(-1.70, -1.70, 3.4, 3.4).line(G2, .014, foil=1.); p.rect(-1.665, -1.665, 3.33, 3.33).line(G2, .006, foil=1.); return p


def hill(p, pts, col, line=INK, w=.012, **k): x0, x1 = pts[0][0], pts[-1][0]; p.poly(np.vstack([smooth(pts, False), [(x1, -.02), (x0, -.02)]])).both(col, line, w, **k)


# ---------------------------------------------------------------- A: cool
def a_floor(p):
    p.rect(-1.75, -1.75, 3.5, 3.5).fill(['#dff0f4', '#a9d3e4', '#5f9fc4']); p.ell(0, -.5, 1.5, .95).both({'r': ['#f4fcff', '#bfe4f0', '#8cc6de'], 'at': (0, -.4, 1.5)}, '#4a86ac', .014)
    for k in range(16): a = k * 2.4; p.blob([(math.cos(a) * r * 1.3, -.5 + math.sin(a + .3 * r) * r * .8) for r in (.5, .7, .95)], False).line('#ffffff', .010, a=.8)
    for k in range(60): x, y = ((k * .618) % 1) * 3.4 - 1.7, ((k * .755 + .3) % 1) * 3.4 - 1.7; p.star(x, y, .03 + .03 * (k % 3), 6, .25).fill('#ffffff', .8)


def a_sky():
    p = Pen((-1.74, -.02, 1.74, 2.93), PP); top = smooth([(-1.70, 2.0), (-1.55, 2.32), (-1.2, 2.38), (-.95, 2.66), (-.5, 2.66), (-.25, 2.86), (.25, 2.86), (.5, 2.68), (.95, 2.66), (1.2, 2.38), (1.55, 2.32), (1.70, 2.0)], False); s = np.vstack([top, [(1.70, 0), (-1.70, 0)]]); p.poly(s).both(['#3f7fa8', '#1d3f78', '#101f4c', '#0b1436'], w=.016); p.poly(s).clip()
    for j, (c, y) in enumerate((('#2f9c94', 1.75), ('#4fc7a0', 1.95), ('#8a6cc8', 2.18))): p.blob([(-1.8, y), (-1.0, y + .22), (-.2, y - .05), (.6, y + .25), (1.8, y + .02), (1.8, y + .14), (.6, y + .42), (-.2, y + .10), (-1.0, y + .36), (-1.8, y + .12)]).fill(c, .38)
    for k in range(46): p.star(((k * .618) % 1) * 3.2 - 1.6, 1.4 + ((k * .381 + .1) % 1) * 1.4, .022 + .02 * (k % 4 == 0), 4, .3).fill(G1, foil=1.)
    p.ell(1.05, 2.22, .20).gold(.010); p.ell(.98, 2.26, .17).fill('#101f4c')
    for x, h, w in ((-1.25, 1.35, .7), (1.2, 1.5, .75), (-.35, 1.2, .7), (.45, 1.35, .7)):
        p.poly([(x - w, 0), (x, h), (x + w, 0)]).both(['#3c6d9c', '#7ea9cc'], w=.012); p.poly([(x, h), (x + w * .42, h * .58), (x + w * .24, h * .64), (x + w * .1, h * .52), (x - w * .1, h * .62), (x - w * .25, h * .52), (x - w * .42, h * .58)]).fill('#ffffff'); p.poly([(x, h), (x + w, 0), (x + w * .25, 0)]).fill('#1d3f78', .35)
    p.unclip(); return p


def fir(p, x, y, h, w):
    p.rect(x - .035, y, .07, h * .2).both('#5e3417', w=.008)
    for k in range(4):
        a = y + h * (.12 + .20 * k); r = w * (1 - .21 * k); t = a + h * .36; p.poly([(x - r, a), (x - r * .5, a + .02), (x, a - .02), (x + r * .5, a + .02), (x + r, a), (x, t)]).both(['#0f4a4a', '#2c8472'], w=.010); p.poly([(x - r * .42, a + (t - a) * .58), (x, t), (x + r * .42, a + (t - a) * .58), (x + r * .2, a + (t - a) * .50), (x, a + (t - a) * .6), (x - r * .2, a + (t - a) * .48)]).fill('#f4fcff')


def a_trees():
    p = Pen((-1.72, -.02, 1.72, 2.1), PP); hill(p, [(-1.7, .55), (-1.1, .42), (-.4, .2), (0, .16), (.4, .2), (1.1, .42), (1.7, .55)], ['#a9d3e4', '#ffffff'])
    for x, y, h, w in ((-1.42, .40, 1.5, .27), (1.42, .40, 1.6, .27), (-1.02, .30, 1.05, .22), (1.0, .30, 1.1, .22)): fir(p, x, y, h, w)
    return p


def a_bank():
    p = Pen((-1.72, -.02, 1.72, .75), PP); hill(p, [(-1.7, .42), (-1.25, .36), (-.8, .16), (-.3, .10), (.3, .10), (.75, .18), (1.2, .30), (1.7, .5)], ['#8cc6de', '#e6f6fa', '#ffffff'])
    p.ell(-1.30, .33, .30, .33, 0, 180, True).both(['#b9dcea', '#ffffff'], w=.012); [p.ell(-1.30, .33, .30 * k, .33 * k, 0, 180).line('#7fb2cc', .007) for k in (.7, .4)]; p.arch(-1.30, .33, .15, .16).both('#1d3f78', w=.010); return p


def a_dial():
    """The thermostat's case (the wheel turns in front of it)."""
    p = Pen((-1.0, -.02, 1.0, 2.35), PP); p.poly([(-.30, 0), (.30, 0), (.20, .30), (.16, .75), (-.16, .75), (-.20, .30)]).gold(.014); p.ell(0, 1.35, .93).gold(.016); p.ell(0, 1.35, .86).both(['#5c0c1c', '#b8232e'], w=.012)
    for k in range(24): a = math.radians(15 * k); p.ell(.895 * math.cos(a), 1.35 + .895 * math.sin(a), .014).fill('#7c4a12')
    return p


def a_wheel():
    p = Pen((-.84, -.84, .84, .84), 430); p.ell(0, 0, .82).both({'r': ['#fffaf0', '#fbeecb', '#ecd29a'], 'at': (0, 0, .85)}, w=.012); p.ell(0, 0, .78).goldline(.012); p.ell(0, 0, .52).goldline(.010)
    for k in range(24):
        a = 15 * k; n = 56 + ((k * 2) % 48) if k < 12 else 56 + (k * 2) % 48; n = 56 + k; p.push(0, 0, -a)
        if k % 2 == 0: p.text(str(n), 0, .585, .115).fill('#8c1a26' if n > 70 else '#1f3f86')
        p.poly([(0, .735), (0, .775)], False).line(INK, .012); p.pop()
    for k in range(24): p.push(0, 0, -15 * k - 7.5).poly([(0, .75), (0, .775)], False).line(INK, .007).pop()
    p.ell(0, 0, .50).both({'r': ['#dff6fb', '#7cc4de', '#1f4f8c'], 'at': (0, 0, .5)}, w=.010)
    for k in range(6): p.push(0, 0, 60 * k); p.poly([(0, .06), (0, .45)], False).line('#ffffff', .030); [p.poly([(-.10 + .02 * j, .20 + .11 * j), (0, .13 + .11 * j), (.10 - .02 * j, .20 + .11 * j)], False).line('#ffffff', .022) for j in range(3)]; p.pop()
    p.ell(0, 0, .055).gold(.008); return p


def a_pointer(): p = Pen((-.12, -.16, .12, .14), 420); p.poly([(-.09, .10), (.09, .10), (0, -.13)]).gold(.012); p.ell(0, .05, .03).both(RED, w=.008); return p


def crank():
    p = Pen((-.1, -.06, .1, .46), 420); p.rect(-.028, 0, .056, .36, .02).gold(.010); p.ell(0, .37, .06).both(['#7c1220', '#e0444a'], w=.010); p.ell(0, 0, .04).gold(.008); return p


# ---------------------------------------------------------------- B: school
def b_floor(p):
    p.rect(-1.75, -1.75, 3.5, 3.5).fill(['#3c7a3c', '#7fb24a', '#a8c85a']); 
    for k in range(120): x, y = ((k * .618) % 1) * 3.4 - 1.7, ((k * .755 + .3) % 1) * 3.4 - 1.7; p.poly([(x - .02, y + .04), (x, y), (x + .02, y + .045)], False).line('#2c6432', .010, a=.7)
    p.poly([(-.32, .6), (.32, .6), (.62, -.6), (-.62, -.6)]).both(['#d9b98a', '#f0dcb4'], '#8a6a42', .012); [p.poly([(-.6 + .02 * j, -.55 + .13 * j), (.6 - .02 * j, -.55 + .13 * j)], False).line('#a88a5c', .008) for j in range(9)]
    p.rect(-1.75, -1.40, 3.5, .78).both(['#2a2a38', '#4a4858'], '#efe0b8', .026)
    for x in np.arange(-1.7, 1.7, .36): p.rect(x, -1.035, .20, .036).fill('#ffd65a')


def b_sky():
    p = Pen((-1.74, -.02, 1.74, 2.93), PP); top = smooth([(-1.70, 1.9), (-1.5, 2.25), (-1.1, 2.3), (-.9, 2.62), (-.4, 2.66), (-.1, 2.88), (.35, 2.82), (.6, 2.6), (1.0, 2.62), (1.25, 2.3), (1.6, 2.2), (1.70, 1.9)], False); s = np.vstack([top, [(1.70, 0), (-1.70, 0)]]); p.poly(s).both(['#ffd98a', '#f79a5a', '#d2566a', '#6c3a86'], w=.016); p.poly(s).clip()
    for k in range(24): p.push(0, 1.5, 15 * k).poly([(0, .3), (.13, 3), (-.13, 3)]).fill('#ffe9a8', .22).pop()
    for x, y, r in ((-1.2, 1.9, .2), (1.15, 1.75, .22), (.8, 2.35, .15), (-.65, 2.3, .15)): [p.ell(x + dx * r, y + dy * r, q * r).fill('#fff0dc', .92) for dx, dy, q in ((-1.1, -.2, .6), (0, .15, .9), (1.1, -.2, .65))]; p.rect(x - 1.6 * r, y - .8 * r, 3.3 * r, .45 * r, .1).fill('#ffdcb8', .95)
    hill(p, [(-1.8, .8), (-1.1, 1.0), (-.4, .75), (.4, .8), (1.1, 1.05), (1.8, .8)], ['#2f6e4a', '#6aa35a']); p.unclip(); return p


def brick(p, x0, y0, x1, y1, a='#8c2a24', b='#b8482f'):
    j = 0; y = y0
    while y < y1:
        x = x0 - (.06 if j % 2 else 0)
        while x < x1:
            k = (math.sin(x * 91 + y * 57) + 1) / 2; p.rect(x + .004, y + .004, .112, .047).fill(mix(a, b, k), .95); x += .12
        y += .055; j += 1


def b_school():
    p = Pen((-1.50, -.02, 1.50, 2.62), 380); body = [(-1.42, 0), (1.42, 0), (1.42, 1.30), (.55, 1.30), (.55, 1.50), (-.55, 1.50), (-.55, 1.30), (-1.42, 1.30)]
    p.poly(body).fill('#d9a27a', keep=True).clip(); brick(p, -1.45, 0, 1.45, 1.55); p.unclip(); p.poly(body).line(INK, .016)
    for s in (-1, 1): p.poly([(s * .50, 1.30), (s * 1.48, 1.30), (s * 1.28, 1.62), (s * .50, 1.62)]).both(['#1f3a5c', '#3d6a92'], w=.014); [p.poly([(s * .5, 1.30 + .08 * k), (s * (1.48 - .05 * k), 1.30 + .08 * k)], False).line('#14283f', .008) for k in range(1, 4)]
    p.poly([(-.66, 1.48), (.66, 1.48), (.0, 1.98)]).both(['#e9d5a4', '#fff3d2'], w=.016); p.poly([(-.50, 1.53), (.50, 1.53), (0, 1.90)]).goldline(.012)
    p.rect(-.17, 1.84, .34, .36).both(['#e9d5a4', '#fff3d2'], w=.014); p.arch(0, 1.90, .22, .26).cut(); p.poly([(-.25, 2.18), (.25, 2.18), (0, 2.50)]).both(['#1f3a5c', '#3d6a92'], w=.014); p.poly([(0, 2.50), (0, 2.60)], False).goldline(.02)
    for s in (-1, 1):
        for i in (0, 1):
            x = s * (.80 + .37 * i)
            for y, h in ((.16, .44), (.76, .40)):
                p.rect(x - .15, y - .02, .30, h + .04, .02).both('#fff3d2', w=.010); p.rect(x - .115, y + .015, .23, h - .03).cut(); p.rect(x - .115, y + h * .48, .23, .020).fill('#fff3d2'); p.rect(x - .010, y + .01, .020, h - .02).fill('#fff3d2'); p.rect(x - .17, y - .05, .34, .04).both('#e9d5a4', w=.008)
    p.rect(-.46, 0, .92, 1.16).both(['#e9d5a4', '#fff3d2'], w=.012); p.arch(0, 0, .62, .98).both('#5c0c1c', w=.012); p.arch(0, .02, .52, .90).cut()
    for x in (-.40, .40): p.rect(x - .05, 0, .10, 1.12).both(['#d9c08a', '#fffaf0', '#d9c08a'], ang=0, w=.010)
    return p


def b_board():
    p = Pen((-1.22, -.10, 1.22, .42), 420); p.blob([(-1.12, 0), (-1.18, .16), (-1.12, .33), (0, .37), (1.12, .33), (1.18, .16), (1.12, 0), (0, -.03)]).both(['#1c2f55', '#35558c'], line=G2, w=.026); p.text('EDUCATION', 0, .065, .205, track=.06).fill([G2, G1, '#fff6d8'], foil=.55); return p


def b_door(): p = Pen((-.01, 0, .27, .92), 420); p.poly([(0, 0), (.255, 0), (.255, .62), (.23, .74), (.14, .85), (0, .90)]).both(['#1b4a4c', '#2f8480'], w=.010); p.rect(.05, .08, .16, .26).line('#0f3436', .010); p.rect(.05, .42, .16, .24).line('#0f3436', .010); p.ell(.045, .40, .018).gold(.005); return p


def bell(): p = Pen((-.12, -.22, .12, .04), 480); p.blob([(-.02, 0), (.02, 0), (.055, -.06), (.06, -.13), (.10, -.18), (-.10, -.18), (-.06, -.13), (-.055, -.06)]).gold(.008); p.ell(0, -.19, .022).gold(.006); return p


def b_fence():
    p = Pen((-1.72, -.02, 1.72, .80), PP)
    for s in (-1, 1):
        p.blob([(s * .75, 0), (s * .74, .22), (s * .95, .34), (s * 1.2, .30), (s * 1.45, .42), (s * 1.70, .34), (s * 1.71, 0)]).both(['#1f5a34', '#5aa04a'], w=.012); [p.ell(s * (.85 + .12 * k), .12 + .07 * (k % 3), .028).both('#f2788a', w=.006) for k in range(7)]
        p.rect(s * .66 - .035, 0, .07, .62).both(['#4a2616', '#7b4425'], w=.010); p.ell(s * .66, .70, .075).both({'r': ['#fffbe0', '#ffd65a'], 'at': (s * .66, .71, .08)}, line=G3, w=.012)
    return p


def tick(): p = Pen((-.36, -.05, .52, .66), 420); p.blob([(-.28, .30), (-.18, .36), (-.04, .20), (.12, .42), (.42, .60), (.46, .55), (.18, .28), (.0, -.0), (-.08, .0)]).both(['#1c7a44', '#5fd07a'], w=.016); return p


def signpost(h, w=.06, col=('#5e3417', '#8a5228')): p = Pen((-.08, -.02, .08, h + .05), PP); p.rect(-w / 2, 0, w, h, .01).both(list(col), ang=0, w=.010); p.ell(0, h, .05).gold(.007); return p


def arrow(): p = Pen((-.10, -.44, 1.52, .44), 420); p.poly([(0, -.19), (.98, -.19), (.98, -.38), (1.45, 0), (.98, .38), (.98, .19), (0, .19)]).both(['#a01824', '#e0444a'], w=.020); p.poly([(.03, -.155), (1.015, -.155), (1.015, -.30), (1.39, 0), (1.015, .30), (1.015, .155), (.03, .155)]).line('#fff3d2', .018); p.text('RIGHT', .56, -.095, .205, track=.05).fill('#fff8e4'); return p


# ---------------------------------------------------------------- C: the lesson
def c_floor(p):
    p.rect(-1.75, -1.75, 3.5, 3.5).fill('#8a5228')
    for i in range(14):
        x = -1.75 + .25 * i; o = (i * .37) % 1; p.rect(x, -1.75, .25, 3.5).both(mix('#7a4420', '#b57a40', (i * .618) % 1), '#4a2616', .010)
        for k in range(4): p.poly([(x, -1.75 + (k + o) * 1.1), (x + .25, -1.75 + (k + o) * 1.1)], False).line('#4a2616', .010)
        for k in range(3): p.blob([(x + .06 + .06 * k, -1.7), (x + .07 + .05 * k, -.4), (x + .05 + .07 * k, 1.7)], False).line('#5e3417', .005, a=.6)


def c_wall():
    p = Pen((-1.72, -.02, 1.72, 2.80), PP); s = [(-1.68, 0), (1.68, 0), (1.68, 2.2), (.62, 2.2), (.55, 2.62), (0, 2.76), (-.55, 2.62), (-.62, 2.2), (-1.68, 2.2)]; p.poly(s).both(['#d8a23a', '#f2cf74', '#e9b84c'], w=.016); p.poly(s).clip()
    for x in np.arange(-1.6, 1.7, .2): [p.star(x + .1 * (j % 2), .7 + .17 * j, .030, 4, .35).fill('#c78a22', .8) for j in range(12)]
    p.rect(-1.7, 0, 3.4, .56).both(['#5e3417', '#8a5228'], w=.012); [p.rect(x, .08, .30, .38, .01).line('#3a1f0e', .012) for x in np.arange(-1.62, 1.6, .36)]; p.unclip()
    p.rect(-1.36, .60, 2.72, 1.50, .03).both(['#7a4420', '#c08850'], w=.016); p.rect(-1.27, .69, 2.54, 1.32).both(['#123a34', '#1f5a4c', '#174a40'], w=.012)
    for k in range(9): p.blob([(-1.2 + .27 * k, .8 + .1 * (k % 3)), (-.9 + .25 * k, 1.2), (-.95 + .27 * k, 1.8)], False).line('#ffffff', .05, a=.05)
    p.rect(-.6, .60, 1.2, .045).both('#c08850', w=.008); p.rect(-.3, .645, .13, .025).fill('#ffffff'); p.rect(.1, .645, .09, .025).fill('#f2788a')
    return p


def clock():
    p = Pen((-.50, -.50, .50, .50), 480); p.ell(0, 0, .47).gold(.014); p.ell(0, 0, .40).both({'r': ['#fffaf0', '#fbeecb'], 'at': (0, 0, .4)}, w=.010)
    for k in range(12): p.push(0, 0, -30 * k); p.text(str(k or 12), 0, .275, .085).fill(INK); p.pop()
    for k in range(60): p.push(0, 0, 6 * k).poly([(0, .375), (0, .392)], False).line(INK, .008).pop()
    return p


def hand(L, w): p = Pen((-.07, -.10, .07, L + .03), 480); p.poly([(-w, -.07), (w, -.07), (w * .8, L * .62), (w * 2.0, L * .66), (0, L), (-w * 2.0, L * .66), (-w * .8, L * .62)]).both('#8c1a26', w=.008); p.ell(0, 0, .035).gold(.006); return p


def concertina(ppu=300): p = Pen((-.10, -.10, .10, .10), ppu); p.rect(-.09, -.09, .18, .18).both(['#c22a34', '#e0686a'], w=.008); return p


def desk_front(): p = Pen((-.36, -.01, .36, .44), PP); p.rect(-.33, 0, .07, .40).both('#7a4420', w=.008); p.rect(.26, 0, .07, .40).both('#7a4420', w=.008); p.rect(-.33, .22, .66, .20, .01).both(['#a06a34', '#d29a58'], w=.012); p.ell(0, .32, .022).gold(.005); return p
def desk_top(): p = Pen((-.36, -.02, .36, .44), PP); p.rect(-.34, 0, .68, .42, .015).both(['#b57a40', '#e0ac6a'], w=.012); [p.blob([(-.3, .07 + .09 * k), (0, .09 + .09 * k), (.3, .06 + .09 * k)], False).line('#8a5228', .006) for k in range(4)]; return p


def props(k):
    """Small things at the front corners, close to the lens."""
    p = Pen((-.34, -.02, .34, 1.0), 420)
    if k == 'A': fir(p, 0, 0, .95, .30)
    elif k == 'B':
        p.rect(-.03, 0, .06, .5).both(['#4a2616', '#7b4425'], w=.010); p.rect(-.17, .48, .34, .24, .05).both(['#1f3f86', '#4a7ad0'], w=.012); p.rect(-.12, .60, .24, .03, .01).fill(INK); p.rect(.17, .55, .03, .20).both(RED, w=.008); p.ell(0, .02, .22, .13, 0, 180, True).both(['#1f5a34', '#5aa04a'], w=.010); [p.ell(-.15 + .1 * i, .07 + .03 * (i % 2), .035).both(c, w=.007) for i, c in enumerate(('#f2788a', '#ffd65a', '#f2788a', '#ffffff'))]
    elif k == 'C':
        for i, (w, c) in enumerate(((.30, '#8c1022'), (.26, '#1f3f86'), (.28, '#1b6b70'), (.22, '#c98407'))): p.rect(-w + .03 * (i % 2), .115 * i, 2 * w, .11, .02).both([mix(c, '#000', .2), c], w=.010); p.rect(-w * .7, .115 * i + .03, w * .25, .05).fill(G1, foil=1.); p.rect(w * .5, .115 * i + .03, w * .25, .05).fill(G1, foil=1.)
        p.ell(0, .57, .115, .105).both({'r': ['#ff9a8a', '#d2283c', '#8c1022'], 'at': (-.03, .60, .14)}, w=.012); p.blob([(0, .67), (.02, .73), (.0, .76)], False).line('#4a2616', .018); p.blob([(.02, .70), (.09, .76), (.12, .70)]).both('#5aa04a', w=.008)
    elif k in 'DE':
        for i, (x, h) in enumerate(((-.18, .42), (0, .62), (.18, .42))): p.rect(x - .045, .22, .09, h - .22 + .1, .01).both(['#e9d5b4', '#fffaf0', '#e0c8a0'], ang=0, w=.009); p.blob([(x, .33 + h), (x + .034, .22 + h), (x, .13 + h), (x - .034, .22 + h)]).both(['#ff8a2a', '#ffd65a', '#fffbe0'], line='#c8641a', w=.006)
        p.blob([(-.24, .26), (.24, .26), (.20, .20), (.05, .16), (.04, .08), (.15, .0), (-.15, .0), (-.04, .08), (-.05, .16), (-.20, .20)]).gold(.010)
    else:
        p.blob([(-.24, 0), (.24, 0), (.22, .10), (.10, .20), (.075, .48), (.16, .55), (-.16, .55), (-.075, .48), (-.10, .20), (-.22, .10)]).both(['#16244e', '#3f62b0'], line=G2, w=.016); p.ell(0, .68, .16).both({'r': ['#8aa8f0', '#2b56a8', '#14285a'], 'at': (-.04, .72, .2)}, w=.012); [p.ell(q * .055, .69, .022).fill('#fff') for q in (-1, 1)]; [p.ell(q * .055 + .006, .69, .010).fill(INK) for q in (-1, 1)]
    return p


def tab():
    p = Pen((-.20, -.36, .20, .42), 420); p.rect(-.12, 0, .24, .40).both('#efe2c4', w=.008); p.blob([(-.17, .02), (.17, .02), (.17, -.20), (.08, -.32), (-.08, -.32), (-.17, -.20)]).both(['#a01824', '#e0444a'], line=G2, w=.016); p.text('PULL', 0, -.115, .068, track=.06).fill('#fff3d2'); p.poly([(-.05, -.16), (.05, -.16), (0, -.245)]).fill(G1, foil=1.); return p


def desk_lid(): p = Pen((-.40, -.02, .40, .56), 420); p.rect(-.37, 0, .74, .52, .05).both(['#8c1022', '#d2283c'], w=.014); p.rect(-.335, .035, .67, .45, .035).line('#fff3d2', .012); p.text('NO', 0, .115, .29, track=.05).fill('#fff8e4'); return p


def stick(): p = Pen((-.02, -.66, .02, .02), PP); p.rect(-.010, -.65, .02, .66, .008).both('#c08850', w=.005); return p


# ---------------------------------------------------------------- D: obsession
def d_floor(p):
    p.rect(-1.75, -1.75, 3.5, 3.5).fill('#5c0c1c')
    for j in range(15):
        for i in range(15): x, y = -1.75 + .25 * i, -1.75 + .25 * j; (i + j) % 2 and p.rect(x, y, .25, .25).fill('#f3d9c4')
    p.blob([(0, -.95), (.75, -.2), (.6, .35), (.2, .35), (0, .1), (-.2, .35), (-.6, .35), (-.75, -.2)]).both(['#8c1022', '#e0444a'], line=G2, w=.03)


def heart(p, x, y, s): return p.poly([(x + s * .062 * 16 * math.sin(a) ** 3 / 1., y + s * .062 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in np.linspace(0, 2 * math.pi, 60)[:-1]])


def d_wall():
    p = Pen((-1.72, -.02, 1.72, 2.85), PP); s = np.vstack([smooth([(-1.68, 2.0), (-1.3, 2.35), (-.8, 2.45), (-.35, 2.70), (0, 2.78), (.35, 2.70), (.8, 2.45), (1.3, 2.35), (1.68, 2.0)], False), [(1.68, 0), (-1.68, 0)]]); p.poly(s).both(['#6e0f28', '#b52a4a', '#d2486a'], w=.016); p.poly(s).clip()
    for j in range(16):
        for i in range(18): heart(p, -1.7 + .2 * i + .1 * (j % 2), .1 + .18 * j, .055).fill('#8c1636', .75)
    p.unclip(); heart(p, 0, 1.62, .74).gold(.016); heart(p, 0, 1.62, .66).both(['#ff9a8a', '#ffe0c0'], w=.012)
    return p


def frame_():
    p = Pen((-.27, -.34, .27, .34), 420); p.ell(0, 0, .245, .315).gold(.012); p.ell(0, 0, .20, .265).both(['#1b6b70', '#7fcabc'], w=.010); [p.push(0, 0, 30 * k).ell(0, .0, .0001).fill(G2).pop() for k in range(1)]; [p.ell(.222 * math.cos(a), .290 * math.sin(a), .013).both('#fffaf0', w=.004) for a in np.linspace(0, 6.283, 17)[:-1]]; return p


def candles():
    p = Pen((-1.72, -.02, 1.72, .95), PP); p.rect(-1.68, 0, 3.36, .16).gold(.012)
    for k in range(13):
        x = -1.56 + .26 * k; h = .26 + .17 * abs(math.sin(k * 1.9)) + .10 * abs(x); p.rect(x - .045, .15, .09, h, .01).both(['#e9d5b4', '#fffaf0', '#e0c8a0'], ang=0, w=.009); p.blob([(x - .045, .15 + h), (x - .05, .06 + h), (x - .02, .12 + h)]).fill('#fffaf0'); p.blob([(x, .33 + h), (x + .034, .22 + h), (x, .165 + h), (x - .034, .22 + h)]).both(['#ff8a2a', '#ffd65a', '#fffbe0'], line='#c8641a', w=.006)
    return p


# ---------------------------------------------------------------- E: father
def e_floor(p):
    p.rect(-1.75, -1.75, 3.5, 3.5).fill('#2a2148')
    for j in range(14):
        for i in range(14): x, y = -1.625 + .25 * i, -1.625 + .25 * j; p.poly([(x, y - .125), (x + .125, y), (x, y + .125), (x - .125, y)]).both('#e6d8b8' if (i + j) % 2 else '#4a3a78', w=.006)
    p.rect(-.42, -1.75, .84, 3.5).both(['#7c1220', '#b8232e'], line=G2, w=.03)


GLASS = ('#e0344a', '#2b66c8', '#f2b41c', '#2aa06a', '#8a4ac8', '#f27a2a', '#3ac0d0')


def e_window():
    p = Pen((-1.60, -.02, 1.60, 2.92), 360); p.arch(0, 0, 3.0, 2.85, .35).both(['#5a5078', '#a99cc4'], w=.016); p.arch(0, .30, 2.2, 2.35, .35).both('#1a1430', w=.014)
    p.arch(0, .34, 2.12, 2.27, .35).clip(); p.rect(-1.2, .3, 2.4, 2.5).fill('#1a1430')
    for r0, r1, n, o in ((.0, .24, 1, 0), (.26, .50, 8, 0), (.53, .82, 12, 2), (.85, 1.25, 16, 4), (1.28, 1.8, 20, 1)):
        for k in range(n):
            a0, a1 = 360 * k / n + 1.6 / max(r1, .3), 360 * (k + 1) / n - 1.6 / max(r1, .3)
            if n == 1: p.ell(0, 1.55, r1).fill({'r': ['#fffbe0', '#ffd65a'], 'at': (0, 1.55, r1)}); continue
            q = [(r0 * math.cos(math.radians(a)), 1.55 + r0 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)] + [(r1 * math.cos(math.radians(a)), 1.55 + r1 * math.sin(math.radians(a))) for a in np.linspace(a1, a0, 6)]; c = GLASS[(k * 3 + o + n) % 7]; p.poly(q).fill([c, mix(c, '#ffffff', .12)])
    p.unclip(); p.ell(0, 1.55, .83).goldline(.02); p.arch(0, .30, 2.2, 2.35, .35).goldline(.024); return p


def e_arch(w, h, op, col):
    p = Pen((-w - .02, -.02, w + .02, h + .05), PP); p.poly([(-w, 0), (w, 0), (w, h * .80), (.35, h), (0, h + .02), (-.35, h), (-w, h * .80)]).both(col, w=.016)
    for s in (-1, 1):
        x = s * (op + (w - op) / 2); p.rect(x - .13, 0, .26, h * .52).both([mix(col[0], '#000', .2), mix(col[1], '#ffffff', .25), mix(col[0], '#000', .1)], ang=0, w=.012); p.rect(x - .18, h * .52, .36, .10, .02).gold(.010); p.rect(x - .18, 0, .36, .10, .02).gold(.010); p.ell(x, h * .70, .10).both(GLASS[1 if s > 0 else 0], line=G2, w=.02)
    p.arch(0, -.05, 2 * op, h * .86, .35).cut(); q = [(-op, 0)]; p.arch(0, -.05, 2 * op + .05, h * .86 + .03, .35).goldline(.026); p.arch(0, -.05, 2 * op, h * .86, .35).cut(); return p


def rays():
    p = Pen((-.90, -.90, .90, .90), 380)
    for k in range(24): p.push(0, 0, 15 * k); r = .86 if k % 2 == 0 else .68; p.poly([(-.07, .30), (.07, .30), (.012, r), (-.012, r)]).gold(.008); p.pop()
    p.ell(0, 0, .46).gold(.012); p.ell(0, 0, .40).both({'r': ['#fffbe0', '#ffe08a'], 'at': (0, 0, .4)}, w=.008); return p


# ---------------------------------------------------------------- F: the court
def f_floor(p):
    p.rect(-1.75, -1.75, 3.5, 3.5).fill('#efe0c0')
    for j in range(14):
        for i in range(14): (i + j) % 2 and p.rect(-1.75 + .25 * i, -1.75 + .25 * j, .25, .25).fill(['#16244e', '#24407c'])
    p.rect(-.55, -1.75, 1.1, 3.5).both(['#7c1220', '#c22a34'], line=G2, w=.034)


def f_castle():
    p = Pen((-1.72, -.02, 1.72, 2.94), PP); sky = np.vstack([smooth([(-1.68, 1.7), (-1.4, 2.0), (-.9, 2.1), (-.5, 2.4), (0, 2.55), (.5, 2.4), (.9, 2.1), (1.4, 2.0), (1.68, 1.7)], False), [(1.68, 0), (-1.68, 0)]]); p.poly(sky).both(['#5a7ac8', '#24356e', '#141f4c'], w=.014); p.poly(sky).clip(); [p.star(((k * .618) % 1) * 3.2 - 1.6, .9 + ((k * .381) % 1) * 1.6, .03, 4, .3).fill(G1, foil=1.) for k in range(40)]; p.unclip()
    def tower(x, w, h, c=('#b7a58c', '#f0e2c4'), roof=('#7c1220', '#c22a34')):
        p.rect(x - w / 2, 0, w, h).both([c[0], c[1], c[0]], ang=0, w=.012); [p.rect(x - w / 2 + .03 + .11 * i, .1 + .13 * j + .06 * (i % 2), .07, .03).fill('#a08c70', .6) for i in range(int(w / .11)) for j in range(int(h / .13))]
        [p.rect(x - w / 2 - .03 + i * (w + .06 - .07) / 3, h, .07, .07).both(c[1], w=.008) for i in range(4)]; p.rect(x - w / 2 - .03, h - .05, w + .06, .06).both(c[1], w=.008)
        p.poly([(x - w * .52, h + .05), (x + w * .52, h + .05), (x, h + .05 + w * 1.5)]).both(list(roof), w=.012); p.arch(x, h - .42, w * .32, .26).cut(); p.arch(x, h - .85, w * .28, .22).cut()
    p.rect(-1.5, 0, 3.0, 1.25).both(['#b7a58c', '#e6d6b4'], w=.012); [p.rect(-1.5 + .2 * i, 1.25, .11, .10).both('#e6d6b4', w=.008) for i in range(15)]
    for x, w, h in ((-1.35, .36, 1.45), (1.35, .36, 1.5), (-.92, .34, 1.8), (.92, .34, 1.85), (-.45, .36, 2.0), (.45, .36, 2.0)): tower(x, w, h, roof=('#1c2f6a', '#3f62b0') if abs(x) in (.92,) else ('#7c1220', '#c22a34'))
    return p


def f_curtain():
    p = Pen((-1.60, -.02, 1.60, 2.52), PP); p.poly([(-1.55, 0), (1.55, 0), (1.55, 2.1), (.8, 2.3), (0, 2.46), (-.8, 2.3), (-1.55, 2.1)]).both(['#7c1220', '#b8232e'], w=.014)
    p.blob([(-.95, -.3), (.95, -.3), (.80, .8), (.92, 1.5), (.55, 1.82), (0, 1.92), (-.55, 1.82), (-.92, 1.5), (-.80, .8)]).cut()
    for s in (-1, 1):
        for k in range(6): p.blob([(s * (1.0 + .10 * k), 2.1), (s * (1.0 + .085 * k), 1.2), (s * (.92 + .11 * k), .0)], False).line('#4a0814', .016, a=.75)
        p.poly([(s * .80, .95), (s * 1.55, .80)], False).line(G2, .05, foil=1.); p.ell(s * .86, .93, .06).gold(.010); p.blob([(s * .86, .9), (s * .80, .6), (s * .92, .6)]).gold(.010)
    for k in range(9): x = -1.36 + .34 * k; y = 2.10 + .30 * (1 - abs(x) / 1.55); p.ell(x, y - .06, .17, .20, 180, 360, True).both(['#7c1220', '#d2384a'], w=.010); p.ell(x, y - .06, .17, .20, 180, 360).goldline(.022)
    p.poly([(-1.55, 2.08), (-.8, 2.30), (0, 2.46), (.8, 2.30), (1.55, 2.08)], False).line(G2, .06, foil=1.); return p


def throne(): p = Pen((-.62, -.02, .62, 1.78), PP); p.blob([(-.52, 0), (.52, 0), (.50, 1.1), (.56, 1.35), (.3, 1.5), (0, 1.72), (-.3, 1.5), (-.56, 1.35), (-.50, 1.1)]).gold(.014); p.blob([(-.40, 0), (.40, 0), (.38, 1.05), (.25, 1.3), (0, 1.45), (-.25, 1.3), (-.38, 1.05)]).both(['#14285a', '#2b56a8'], w=.012); [p.star(x + .08 * (j % 2), .25 + .16 * j, .028, 4, .4).fill(G1, foil=1.) for x in (-.24, -.08, .08) for j in range(6)]; return p


def f_columns():
    p = Pen((-1.70, -.02, 1.70, 2.02), PP); p.rect(-1.66, 0, 3.32, .09).gold(.010)
    for s in (-1, 1):
        for x, h in ((1.45, 1.75), (1.02, 1.42)):
            x *= s; p.rect(x - .10, .0, .20, h).both(['#a8946c', '#fff3d8', '#b8a478'], ang=0, w=.012); [p.poly([(x + d, .14), (x + d, h - .06)], False).line('#a8946c', .008) for d in (-.05, 0, .05)]; p.rect(x - .15, h, .30, .09, .02).gold(.010); p.rect(x - .15, 0, .30, .12, .02).gold(.010); p.ell(x, h + .17, .085).both(['#7c1220', '#e0444a'], w=.010)
        c = BLUE if s > 0 else RED; x = s * 1.235; p.poly([(x - .11, 1.38), (x + .11, 1.38), (x + .11, .70), (x, .82), (x - .11, .70)]).both([mix(c, '#000', .3), c], line=G2, w=.016); p.star(x, 1.12, .065).fill(G1, foil=1.)
    return p


def dais_top(): p = Pen((0, 0, .80, .72), PP); p.rect(0, 0, .80, .72).both(['#5c0c1c', '#a81c30'], w=.010); p.rect(.0, .02, .78, .68).goldline(.014); return p
def dais_side(): p = Pen((0, 0, .72, .26), PP); p.rect(0, 0, .72, .26).gold(.010); return p
def dais_front(): p = Pen((-.82, -.01, .82, .27), PP); p.rect(-.80, 0, 1.6, .26).gold(.012); [p.star(-.7 + .2 * k, .13, .05, 4, .4).fill(RED) for k in range(8)]; return p


def playcard(kind, ppu=420):
    p = Pen((-.40, -.02, .40, 1.14), ppu); p.rect(-.38, 0, .76, 1.12, .07).both(['#f3e6c8', '#fffaf0'], w=.012); s, r = kind[-1], kind[:-1]; red = s in 'hd'; c = '#b8232e' if red else '#1c2336'
    def pip(x, y, z):
        if s == 'h': heart(p, x, y, z).fill(c)
        elif s == 'd': p.poly([(x, y - z), (x + z * .75, y), (x, y + z), (x - z * .75, y)]).fill(c)
        elif s == 's': p.push(x, y, 180); heart(p, 0, 0, z).fill(c); p.pop(); p.poly([(x - z * .3, y - z * 1.1), (x + z * .3, y - z * 1.1), (x, y)]).fill(c)
        else: [p.ell(x + dx * z, y + dy * z, z * .46).fill(c) for dx, dy in ((0, .5), (-.5, -.1), (.5, -.1))]; p.poly([(x - z * .3, y - z * 1.0), (x + z * .3, y - z * 1.0), (x, y + z * .2)]).fill(c)
    if s == 'j':
        p.rect(-.30, .10, .60, .92, .04).both(['#7c1220', '#c22a34'], line=G2, w=.016); [p.push(0, .56, 30 * k).poly([(0, .12), (.07, .7), (-.07, .7)]).fill('#f2b41c', .0).pop() for k in range(1)]
        p.rect(-.285, .115, .57, .89, .03).clip(); [p.push(0, .56, 24 * k).poly([(0, 0), (.13, 1), (-.13, 1)]).fill('#f2b41c', .9).pop() for k in range(15)]; p.unclip()
        for k, ch in enumerate('JOKER'): p.text(ch, -.341, .99 - .095 * k, .06).fill('#8c1022'); p.push(.341, .13 + .095 * k, 180); p.text(ch, 0, 0, .06).fill('#8c1022'); p.pop()
        return p
    p.text(r, -.27, .93, .12).fill(c); pip(-.27, .84, .045); p.push(.27, .19, 180); p.text(r, 0, 0, .12).fill(c); p.pop(); pip(0, .56, .20); p.rect(-.345, .035, .69, 1.05, .05).goldline(.010); return p


def ball(c): p = Pen((-.09, -.09, .09, .09), 520); p.ell(0, 0, .075).both({'r': [mix(c, '#ffffff', .5), c, mix(c, '#000000', .3)], 'at': (-.02, .025, .1)}, w=.009); p.star(0, 0, .035).fill('#fff3d2'); return p


# ---------------------------------------------------------------- the book and the room
def cover(): p = Pen((-1.83, -1.86, 1.83, 1.86), 160); p.rect(-1.82, -1.85, 3.64, 3.7, .04).fill(['#3a0c18', '#6e1424']); return p
def block(): p = Pen((0, -1.75, 1.75, 1.75), 160); p.rect(0.0, -1.75, 1.75, 3.5).fill('#efe2c4'); return p


def table():
    p = Pen((-7, -5, 7, 9), 90); p.rect(-7, -5, 14, 14).fill('#3a2216')
    for i in range(12):
        y = -5 + 1.17 * i; p.rect(-7, y, 14, 1.17).both(mix('#2c180e', '#55331d', (i * .618) % 1), '#120804', .03)
        for k in range(12): p.blob([(-7, y + .09 * k + .05), (-2 + k * .2, y + .09 * k + .05 + .04 * math.sin(k * 2.)), (3, y + .09 * k + .02), (7, y + .09 * k + .06)], False).line('#1c0e07', .014, a=.6)
    return p
