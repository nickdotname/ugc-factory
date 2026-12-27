#!/usr/bin/env python3
"""Raise a creature, one day (@digital.petri.dish, style `creature`): a jelly thing that eats whatever the top comment says, and is changed by it.
The things, the words and the state are studio/creature.py; the drawing is studio/shaders/creature.glsl (round cones, ray marched) over
creature_water.glsl.

    CQ_CREATURE='{...}' python studio/creature_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

CQ_CREATURE is creature.coming(state), from nightly.py; without it, day 1. Day 1: the egg opens on a beat, it swims, eats its own egg, is still
hungry, and asks. Every other day: the comment, quoted, and the thing in it (its letters, if there is no picture of it) sinking in; three bites on
beats, the change, a lap to show it, and the question again, with a thought bubble that goes through very different things so that anybody sees that
anything can be said. The rule stands under the picture from frame 0. The creature follows a spring towards marks set on beats; its tail is a chain
that lags behind the head; the heart is on the kick. Knob: water (which dish light; never the ones nearest its own colour)."""
from onewait import *
import creature as C
import gl

WORLD_W, WORLD_H, U, CAM = 3.6, 6.4, 300.0, 11.0
WATERS = {   # top, low, sand
    'lagoon': ((.36, .86, .84), (.02, .30, .42), (.86, .80, .62)), 'dusk': ((.98, .62, .56), (.30, .10, .36), (.86, .62, .62)),
    'violet': ((.66, .60, 1.0), (.14, .10, .42), (.70, .64, .92)), 'sun': ((1.0, .84, .46), (.62, .26, .14), (.98, .82, .56))}
RULE = 'It does whatever the top comment says.'      # 2026-12-27 (Dylan: "the pet shouldn't just keep eating it should have to do more"); day 1 said eats
DREAMS = ['pizza', 'guitar', 'moon', 'sock', 'cactus', 'car', 'donut', 'bell', 'fish', 'brick', 'light bulb', 'cloud', 'key', 'ice cream', 'bowling ball', 'burger']      # what it thinks of: food, and very much not food
SOFT = ('ice cube', 'marshmallow', 'hot pepper', 'carrot', 'lemon', 'pillow', 'sock', 'cloud', 'rock', 'water', 'garlic', 'onion', 'cheese', 'egg')              # drawn with their parts melted together
LETTERS = 'BagelFatOne-Regular.ttf'
P2 = lambda x, y: (W / 2 + x * U, H / 2 - y * U)
v3 = lambda *a: np.array(a, np.float64)


def unit(v): return v / max(np.linalg.norm(v), 1e-9)


class Glsl(gl.Shader):
    """gl.Shader with alpha, drawn into a corner of its buffer (only the part of the picture Nub is in)."""
    def rgba(self, w, h, **u):
        self.set(uR=(w, h), **u); self.fbo.use(); self.fbo.viewport = (0, 0, w, h); self.fbo.clear(); self.vao.render(self._mgl.TRIANGLE_STRIP)
        return np.frombuffer(self.fbo.read(viewport=(0, 0, w, h), components=4, dtype='f2'), np.float16).reshape(h, w, 4)[::-1].astype(np.float32)

    def prims(self, parts):
        n = 112; A, B, K_ = np.zeros((n, 4), 'f4'), np.zeros((n, 4), 'f4'), np.zeros((n, 4), 'f4'); assert len(parts) <= n, len(parts)
        for i, (a, ra, b, rb, col, kind) in enumerate(parts): A[i] = (*a, ra); B[i] = (*b, rb); K_[i] = (*col, kind)
        for k, v in (('uA', A), ('uB', B), ('uK', K_)):
            u = self.prog[k]; u.write(v[:u.array_length].tobytes())


# ---------------------------------------------------------------- food: (from, r, to, r, colour, kind), about one unit across

def kid_parts(t=0.0, cap=True, cross=False):
    """A toy of a boy: big head, red shirt, propeller hat, both arms up and waving. t: seconds."""
    G, S = 2, 3; ball = lambda x, y, z, q, c, k=G: (v3(x, y, z), q, v3(x, y, z), q, c, k); rod = lambda a, q, b, s, c, k=G: (v3(*a), q, v3(*b), s, c, k)
    sk, red, blue, dark, hair, white = (.98, .74, .56), (.93, .20, .16), (.16, .34, .86), (.10, .07, .12), (.42, .22, .12), (.98, .96, .92); w = math.sin(t * 9); o = []
    for s in (-1, 1):
        kick = .05 * math.sin(t * 7 + (s > 0) * math.pi); o += [rod((s * .075, -.27, 0), .072, (s * .10, -.43, kick), .062, blue), rod((s * .10, -.43, kick), .05, (s * .10, -.50, kick), .045, sk), rod((s * .10, -.55, kick + .03), .055, (s * .12, -.55, kick + .11), .05, white)]
        el, ha = ((s * .24, -.20, .10), (s * -.06, -.12, .20)) if cross else ((s * .27, -.02 + .02 * w * s, .02), (s * (.34 + .05 * w), .20 + .03 * w * s, .04)); o += [rod((s * .13, -.08, 0), .062, el, .055, red), rod(el, .045, ha, .045, sk), ball(*ha, .062, sk)]
    o += [rod((0, -.06, 0), .125, (0, -.24, 0), .14, red), ball(0, .17, 0, .235, sk), ball(-.225, .15, 0, .05, sk), ball(.225, .15, 0, .05, sk), ball(0, .13, .235, .032, (.96, .62, .48)), *[ball(s * .085, .20, .195, .036, dark) for s in (-1, 1)], *[ball(s * .15, .10, .165, .045, (1., .52, .50), S) for s in (-1, 1)]]
    if cross: o += [rod((-.045, .045, .20), .014, (.045, .045, .20), .014, dark), *[rod((s * .13, .29, .17), .016, (s * .05, .255, .20), .016, hair) for s in (-1, 1)]]
    else: o += [rod((s * .075, .085, .19), .017, (s * .03, .045, .215), .024, (.55, .06, .10)) for s in (-1, 1)] + [rod((-.03, .045, .215), .024, (.03, .045, .215), .024, (.55, .06, .10))]
    o += [rod((-.10, .33, -.06), .13, (.10, .33, -.06), .13, hair)] + ([rod((-.12, .36, .10), .05, (.10, .38, .10), .05, hair)] if not cap else cap_parts(v3(0, .30, 0), .245, t)); return o


def mom_parts(t=0.0):
    """His mother: the same toy, grown up, arms crossed, not pleased."""
    G, S = 2, 3; ball = lambda x, y, z, q, c, k=G: (v3(x, y, z), q, v3(x, y, z), q, c, k); rod = lambda a, q, b, s, c, k=G: (v3(*a), q, v3(*b), s, c, k)
    sk, dress, dark, hair, lips = (.98, .74, .56), (.52, .22, .62), (.10, .07, .12), (.42, .22, .12), (.86, .12, .24); tap = .012 * math.sin(t * 8); o = [rod((0, -.10, 0), .15, (0, -.50, 0), .27, dress), rod((0, .02, 0), .07, (0, .06, 0), .07, sk)]
    for s in (-1, 1): o += [rod((s * .15, -.05, 0), .065, (s * .27, -.20, .10), .06, dress), rod((s * .27, -.20, .10), .05, (s * -.08, -.17 + tap * s, .22), .048, sk)]
    o += [ball(0, .25, 0, .215, sk), ball(0, .22, .215, .028, (.96, .62, .48)), *[ball(s * .08, .275, .18, .034, dark) for s in (-1, 1)], *[rod((s * .135, .375, .14), .016, (s * .04, .325, .185), .018, hair) for s in (-1, 1)], *[ball(s * .14, .19, .15, .038, (1., .52, .50), S) for s in (-1, 1)]]
    o += [rod((s * .05, .125, .185), .018, (0, .145, .20), .020, lips) for s in (-1, 1)] + [rod((-.11, .42, -.05), .13, (.11, .42, -.05), .13, hair), ball(0, .58, -.06, .10, hair), *[rod((s * .19, .36, -.05), .085, (s * .21, .16, -.05), .06, hair) for s in (-1, 1)], *[ball(s * .215, .13, .03, .026, (1., .84, .3)) for s in (-1, 1)]]; return o


def cap_parts(c, q, t, up=None, side=None, fwd=None):
    """The propeller hat, on a head of radius q whose crown is above c."""
    up, side, fwd = up if up is not None else v3(0, 1, 0), side if side is not None else v3(1, 0, 0), fwd if fwd is not None else v3(0, 0, 1); C_ = [(1., .80, .10), (.93, .20, .16), (.16, .34, .86)]; o = []
    for k, a in enumerate(np.linspace(0, 2 * math.pi, 6, endpoint=False)): d = side * math.cos(a) + fwd * math.sin(a); o.append((c + d * q * .52 + up * q * .16, q * .40, c + d * q * .10 + up * q * .46, q * .38, C_[k % 3], 2))
    o += [(c + side * s_ * q * .34 + fwd * q * .80 + up * q * .10, q * .13, c + side * s_ * q * .05 + fwd * q * 1.02 + up * q * .06, q * .13, C_[1], 2) for s_ in (-1, 1)]; top = c + up * q * .84; o.append((top, q * .07, top + up * q * .28, q * .06, C_[1], 2)); a = t * 11; e = top + up * q * .30
    for s, cc in ((-1, C_[0]), (1, C_[1])): o.append((e, q * .07, e + (side * math.cos(a) + fwd * math.sin(a)) * s * q * .62 + up * q * .05, q * .14, cc, 2))
    return o


def food_parts(f):
    if f == 'kid': return kid_parts()
    r = random.Random(f); G, S = 2, 3; ball = lambda x, y, z, q, c, k=G: (v3(x, y, z), q, v3(x, y, z), q, c, k); rod = lambda a, q, b, s, c, k=G: (v3(*a), q, v3(*b), s, c, k)
    leaf = (.20, .62, .20)
    if f == 'algae': return [ball(.24 * math.cos(a) * s, .24 * math.sin(a) * s, .1 * math.cos(a * 3), .15, (.08, .82, .40)) for s, m in ((1.25, 8), (.55, 4)) for a in np.linspace(0, 2 * math.pi, m, endpoint=False)]
    if f == 'hot pepper': return [rod((-.28, .26, 0), .19, (-.05, -.02, 0), .17, (.93, .10, .06)), rod((-.05, -.02, 0), .17, (.24, -.22, 0), .10, (.93, .10, .06)), rod((.24, -.22, 0), .10, (.44, -.22, 0), .015, (.93, .10, .06)), rod((-.33, .34, 0), .13, (-.36, .40, 0), .08, leaf), rod((-.36, .40, 0), .05, (-.30, .60, 0), .04, leaf)]
    if f == 'coffee bean': return [rod((-.10, -.12, 0), .29, (.10, .12, 0), .29, (.42, .22, .12)), rod((-.20, -.22, .25), .045, (-.03, .03, .30), .045, (.17, .08, .05), S), rod((-.03, .03, .30), .045, (.20, .22, .25), .045, (.17, .08, .05), S)]
    if f == 'marshmallow': return [rod((-.12, -.11, z), .22, (.12, -.11, z), .22, (1., .93, .95), S) for z in (-.08, .08)] + [rod((-.12, .13, z), .22, (.12, .13, z), .22, (1., .80, .87), S) for z in (-.08, .08)]
    if f == 'blueberry': return [ball(0, 0, 0, .40, (.22, .30, .80))] + [rod((.13 * math.cos(a), .30 + .05 * math.sin(a), .22), .05, (.21 * math.cos(a), .40 + .07 * math.sin(a), .22), .02, (.13, .17, .50), S) for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)]
    if f == 'lemon': return [rod((-.11, 0, 0), .31, (.11, 0, 0), .31, (1., .87, .12)), rod((.33, 0, 0), .16, (.50, 0, 0), .06, (1., .87, .12)), rod((-.33, 0, 0), .15, (-.46, 0, 0), .06, (.96, .84, .15)), rod((-.46, .02, 0), .05, (-.62, .20, 0), .09, leaf)]
    if f == 'carrot': return [rod((-.16, .16, 0), .20, (.32, -.32, 0), .04, (1., .48, .08))] + [rod((-.27, .27, 0), .05, (-.36 + d, .56 - d * .3, 0), .04, leaf) for d in (-.20, 0, .18)]
    if f == 'potato': return [rod((-.14, -.04, 0), .30, (.15, .07, 0), .27, (.78, .58, .36), S)] + [ball(x, y, z, .035, (.42, .28, .16), S) for x, y, z in ((-.2, .06, .27), (.12, .17, .24), (.24, -.06, .24), (-.05, -.18, .25))]
    if f == 'noodles':
        q = [v3(.34 * math.cos(a) * (1 - .0 * a), .30 * math.sin(a * 1.0) - .02 * a, .10 * math.sin(a * 2.3)) * (1.15 - a / 26) for a in np.linspace(0, 15.5, 34)]; return [(q[i], .062, q[i + 1], .062, (1., .84, .44), G) for i in range(33)]
    if f == 'mushroom': return [rod((0, -.36, 0), .13, (0, .02, 0), .11, (.97, .92, .82), S)] + [rod((x, .10, z), .19, (x * .4, .19, z * .4), .22, (.90, .16, .14)) for x, z in ((-.22, 0), (.22, 0), (0, .16), (-.12, .1), (.12, .1))] + [ball(x, y, z, .055, (1., .97, .92), S) for x, y, z in ((-.24, .18, .20), (.02, .30, .29), (.26, .20, .18), (.08, .09, .36))]
    if f == 'kelp': return [rod((0, -.45 + .15 * i, 0), .045, (.07 * math.sin(i + 1.), -.30 + .15 * i, 0), .045, (.24, .46, .12)) for i in range(6)] + [rod((0, -.35 + .14 * i, 0), .05, (s * .30, -.18 + .14 * i, .04), .085, (.42, .68, .16)) for i in range(5) for s in (-1, 1)]
    if f == 'strawberry': return [rod((0, .08, 0), .30, (0, -.30, 0), .10, (.96, .16, .24))] + [rod((0, .33, .05), .05, (.26 * math.cos(a), .36 + .05 * math.sin(a), .12 + .14 * math.sin(a)), .035, leaf) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)] + [ball(x, y, math.sqrt(max(.02, (.30 + (y - .08) * .42) ** 2 - x * x)), .026, (1., .85, .45), S) for x, y in ((-.15, .12), (.02, .18), (.17, .08), (-.07, -.03), (.09, -.08), (-.02, -.20), (-.2, 0))]
    if f == 'beetroot': return [rod((0, .06, 0), .32, (0, -.10, 0), .24, (.62, .08, .36)), rod((0, -.26, 0), .12, (.05, -.56, 0), .012, (.62, .08, .36))] + [rod((0, .33, 0), .045, (d, .62, 0), .07, c) for d, c in ((-.18, leaf), (0, (.62, .10, .34)), (.18, leaf))]
    if f == 'star': return [rod((0, 0, 0), .20, (.40 * math.sin(a), .40 * math.cos(a), 0), .085, (1., .80, .22)) for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)]
    if f == 'popcorn': return [ball(r.uniform(-.26, .26), r.uniform(-.22, .24), r.uniform(-.05, .16), r.uniform(.12, .19), (1., .95, .78) if i % 3 else (1., .84, .42), S) for i in range(12)]
    if f == 'ice cube': t = lambda x, y, z: (x * .8 + z * .6, y * .92 - (z * .8 - x * .6) * .39, (z * .8 - x * .6) * .92 + y * .39); return [rod(t(-.21, y, z), .09, t(.21, y, z), .09, (.66, .90, 1.)) for y in (-.21, -.07, .07, .21) for z in (-.21, -.07, .07, .21)]
    red, gold, steel, wood, white, pink, dark, blue = (.92, .14, .12), (1., .78, .18), (.70, .75, .84), (.80, .48, .20), (.98, .96, .92), (1., .50, .70), (.14, .12, .18), (.18, .42, .95); ring = lambda R_, q, c, k=G, n=14, sy=1., z=0., cy=0.: [rod((R_ * math.cos(a), cy + R_ * sy * math.sin(a), z), q, (R_ * math.cos(a + 2 * math.pi / n), cy + R_ * sy * math.sin(a + 2 * math.pi / n), z), q, c, k) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]; slab = lambda hw, hh, z, q, c, k=G, cx=0., cy=0., n=4: [rod((cx - hw, cy + y, z), q, (cx + hw, cy + y, z), q, c, k) for y in np.linspace(-hh, hh, n)]
    if f == 'hot sauce': return [rod((0, -.30, 0), .20, (0, .05, 0), .20, red), rod((0, .05, 0), .18, (0, .30, 0), .07, red), rod((0, .34, 0), .08, (0, .48, 0), .07, leaf), rod((-.07, -.16, .16), .10, (.07, -.16, .16), .10, white, S)]
    if f == 'garlic': return [rod((x, -.12, z), .19, (x * .3, .12, 0), .12, white, S) for x, z in ((-.17, 0), (.17, 0), (0, .15), (-.1, .1), (.1, .1))] + [rod((0, .15, 0), .10, (.05, .50, 0), .05, white, S)]
    if f == 'onion': return [rod((0, -.05, 0), .36, (0, .08, 0), .28, (.62, .20, .50)), rod((0, .25, 0), .12, (.03, .52, 0), .03, (.80, .55, .40)), rod((0, -.38, 0), .06, (0, -.46, 0), .03, white, S)]
    if f == 'spoon': return [rod((.02, .02, 0), .05, (.32, -.46, 0), .06, steel), rod((-.22, .36, 0), .17, (-.12, .20, 0), .16, steel), rod((-.22, .37, .12), .10, (-.14, .24, .12), .10, (.46, .52, .64))]
    if f == 'key': return ring(.17, .065, gold, cy=.28) + [rod((0, .10, 0), .06, (0, -.48, 0), .06, gold), rod((0, -.44, 0), .05, (.18, -.44, 0), .05, gold), rod((0, -.28, 0), .05, (.14, -.28, 0), .05, gold)]
    if f == 'magnet': return [rod((.28 * math.cos(a), .10 + .28 * math.sin(a), 0), .115, (.28 * math.cos(a + .32), .10 + .28 * math.sin(a + .32), 0), .115, red) for a in np.linspace(0, math.pi - .32, 9)] + [rod((s * .28, .10, 0), .115, (s * .28, -.16, 0), .115, red) for s in (-1, 1)] + [rod((s * .28, -.24, 0), .12, (s * .28, -.38, 0), .12, steel) for s in (-1, 1)]
    if f == 'coin': return slab(.05, .28, 0, .14, gold, n=6) + slab(.24, .10, 0, .14, gold) + ring(.36, .06, (1., .88, .36), z=.06, n=18) + [rod((0, -.14, .16), .05, (0, .14, .16), .05, (.86, .56, .08))]
    if f == 'donut': return ring(.27, .15, (.86, .60, .32), S) + ring(.27, .135, pink, z=.05) + [rod((.27 * math.cos(a) - .03, .27 * math.sin(a), .19), .018, (.27 * math.cos(a) + .03, .27 * math.sin(a) + .03 * math.sin(a * 5), .19), .018, c) for a, c in zip(np.linspace(.2, 6.2, 11), [white, blue, gold] * 4)]
    if f == 'candy': return [rod((-.13, 0, 0), .20, (.13, 0, 0), .20, pink), *[rod((x - .04, -.17, .10), .035, (x + .04, .17, .10), .035, white) for x in (-.12, .04, .18)]] + [rod((s * .30, 0, 0), .04, (s * .50, y, 0), .10, pink) for s in (-1, 1) for y in (-.13, .13)]
    if f == 'ice cream': return [rod((0, -.52, 0), .03, (0, .0, 0), .21, wood, S), ball(-.14, .16, 0, .20, pink), ball(.14, .16, 0, .20, (.62, .90, .72)), ball(0, .36, .02, .20, white), ball(0, .56, .05, .07, red)]
    if f == 'cherry': return [ball(-.20, -.20, 0, .19, red), ball(.20, -.26, .03, .19, red), rod((-.20, -.05, 0), .025, (.06, .40, 0), .025, leaf), rod((.20, -.10, 0), .025, (.06, .40, 0), .025, leaf), rod((.08, .40, 0), .05, (.32, .44, 0), .09, leaf)]
    if f == 'light bulb': return [ball(0, .14, 0, .33, (1., .90, .36)), rod((0, -.05, 0), .22, (0, -.20, 0), .15, (1., .90, .36))] + [rod((-.08, y, 0), .085, (.08, y, 0), .085, steel) for y in (-.30, -.38, -.46)]
    if f == 'whole moon':
        R0 = random.Random(5); c = (.93, .91, .82); out = [ball(0, 0, 0, .56, c, S)]
        for _ in range(26):
            a, b = R0.uniform(-1.25, 1.25), R0.uniform(-1.2, 1.2); q = R0.choice((.04, .05, .07, .10, .13)); d = v3(math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)); e = d * (.56 - q * .80); out.append((e, q, e, q, (.72, .70, .66) if q > .06 else (.80, .78, .72), S))
        return out
    if f == 'moon': return [rod((.10 + .32 * math.cos(a), .36 * math.sin(a), 0), .05 + .12 * math.sin((a - 1.1) / 4.1 * math.pi), (.10 + .32 * math.cos(a + .34), .36 * math.sin(a + .34), 0), .05 + .12 * math.sin((a + .34 - 1.1) / 4.1 * math.pi), (1., .92, .60)) for a in np.linspace(1.1, 4.86, 12)]
    if f == 'candle': return [rod((0, -.38, 0), .19, (0, .06, 0), .19, white, S), rod((0, .24, 0), .02, (0, .30, 0), .02, dark, S), rod((0, .36, 0), .085, (.02, .58, 0), .015, (1., .66, .14)), rod((.13, .10, .13), .05, (.13, -.12, .13), .05, white, S)]
    if f == 'water': return [rod((0, -.12, 0), .30, (0, .48, 0), .02, (.30, .66, 1.)), rod((-.12, -.20, .24), .04, (-.16, -.05, .22), .04, white)]
    if f == 'fish': o = (1., .52, .10); return [rod((-.16, 0, 0), .22, (.18, 0, 0), .13, o), rod((.24, 0, 0), .06, (.46, .20, 0), .09, o), rod((.24, 0, 0), .06, (.46, -.20, 0), .09, o), rod((-.05, .16, 0), .08, (.10, .32, 0), .04, o), ball(-.24, .06, .18, .065, white), ball(-.26, .06, .235, .035, dark), rod((-.04, -.17, .10), .035, (-.04, .17, .10), .035, white)]
    if f == 'drum': return slab(.22, .10, 0, .16, red, n=3) + ring(.32, .045, gold, cy=.18, sy=.34, n=16) + ring(.32, .045, gold, cy=-.20, sy=.34, n=16) + slab(.20, .04, .02, .06, white, S, cy=.18, n=3) + [rod((-.30, .60, .1), .03, (.02, .26, .25), .045, wood), rod((.36, .58, .1), .03, (.12, .26, .25), .045, wood)]
    if f == 'guitar': return [rod((-.22, -.26, 0), .23, (-.20, -.24, 0), .23, (.95, .50, .12)), ball(-.02, -.03, 0, .17, (.95, .50, .12)), ball(-.14, -.17, .17, .09, dark, S), rod((.02, .02, .06), .05, (.38, .42, .06), .045, (.34, .18, .10)), rod((.38, .42, .06), .08, (.48, .54, .06), .07, (.34, .18, .10)), rod((-.30, -.35, .22), .02, (-.20, -.45 + .22, .24), .02, white)]
    if f == 'bell': return [rod((0, .20, 0), .18, (0, -.14, 0), .29, gold), ball(0, .42, 0, .07, gold), ball(0, -.42, 0, .09, (.86, .56, .08))] + ring(.33, .06, gold, cy=-.24, sy=.25, n=14)
    if f == 'headphones': return [rod((.34 * math.cos(a), .02 + .38 * math.sin(a), 0), .055, (.34 * math.cos(a + .32), .02 + .38 * math.sin(a + .32), 0), .055, dark) for a in np.linspace(0, math.pi - .32, 9)] + [rod((s * .34, .02, 0), .13, (s * .34, -.22, 0), .13, (.55, .30, .95)) for s in (-1, 1)] + [rod((s * .24, .0, .02), .09, (s * .24, -.20, .02), .09, dark, S) for s in (-1, 1)]
    if f == 'flower': return [ball(.24 * math.cos(a), .16 + .24 * math.sin(a), 0, .13, pink) for a in np.linspace(0, 2 * math.pi, 7, endpoint=False)] + [ball(0, .16, .08, .14, gold, S), rod((0, .0, -.1), .035, (.02, -.56, -.1), .035, leaf), rod((.02, -.40, -.1), .04, (.22, -.28, -.1), .08, leaf)]
    if f == 'cactus': g = (.26, .66, .30); return [rod((0, -.18, 0), .16, (0, .36, 0), .15, g), rod((.12, .0, 0), .08, (.30, .02, 0), .08, g), rod((.30, .02, 0), .08, (.30, .22, 0), .08, g), rod((-.12, .10, 0), .07, (-.28, .12, 0), .07, g), rod((-.28, .12, 0), .07, (-.28, .32, 0), .07, g), rod((0, -.30, 0), .23, (0, -.46, 0), .17, wood, S), ball(.05, .52, 0, .07, pink)]
    if f == 'rock': return [rod((-.16, -.10, 0), .26, (.14, -.12, .04), .28, (.56, .58, .64), S), ball(-.02, .12, 0, .24, (.62, .64, .70), S), ball(.24, .02, 0, .17, (.52, .54, .60), S)]
    if f == 'brick': return slab(.32, .13, .0, .075, (.76, .28, .18), S, n=5) + slab(.32, .13, .10, .075, (.76, .28, .18), S, n=5) + [ball(x, 0, .15, .055, (.42, .12, .08), S) for x in (-.2, 0, .2)]
    if f == 'bowling ball': return [ball(0, 0, 0, .42, (.30, .14, .60))] + [ball(x, y, .37, .05, dark, S) for x, y in ((-.02, .22), (.12, .20), (.06, .08))]
    if f == 'car': return slab(.32, .06, 0, .12, blue, cy=-.08, n=2) + [rod((-.14, .12, 0), .15, (.12, .12, 0), .15, blue), rod((-.13, .13, .08), .10, (.10, .13, .08), .10, (.75, .92, 1.)), ball(.40, -.07, .08, .05, gold)] + [ball(x, -.24, .08, .12, dark, S) for x in (-.24, .24)] + [ball(x, -.24, .16, .055, steel) for x in (-.24, .24)]
    if f == 'pea': return [ball(0, 0, 0, .30, (.42, .82, .22)), rod((-.05, .28, 0), .03, (.10, .42, 0), .03, leaf)]
    if f == 'pillow': return [rod((-.24, y, 0), .15, (.24, y, 0), .15, white, S) for y in (-.14, 0, .14)] + [ball(x, y, 0, .07, white, S) for x in (-.40, .40) for y in (-.28, .28)]
    if f == 'sock': return [rod((-.10, .40, 0), .15, (-.10, -.12, 0), .16, blue, S), rod((-.10, -.14, 0), .17, (.24, -.24, 0), .14, blue, S), rod((-.14, .44, .02), .16, (-.06, .44, .02), .16, white, S), ball(.27, -.25, .03, .14, white, S)]
    if f == 'cloud': return [ball(x, y, z, q, white, S) for x, y, z, q in ((-.30, -.06, 0, .18), (-.10, .10, 0, .24), (.14, .06, .05, .22), (.32, -.08, 0, .16), (0, -.10, .08, .20))]
    if f == 'pizza': return [rod((x, .24, 0), .07, (0, -.46, 0), .03, (1., .80, .30)) for x in np.linspace(-.27, .27, 7)] + [rod((-.32, .30, 0), .09, (.32, .30, 0), .09, wood, S)] + [ball(x, y, .06, .075, red) for x, y in ((-.13, .10), (.13, .12), (.01, -.12))]
    if f == 'burger': return [rod((-.20, .16, z), .17, (.20, .16, z), .17, (.90, .58, .24), S) for z in (0, .08)] + [rod((-.32, .03, .06), .06, (.32, .03, .06), .06, (.40, .80, .26)), rod((-.28, -.07, .06), .085, (.28, -.07, .06), .085, (.38, .20, .12), S), rod((-.31, .0, .08), .035, (.31, -.02, .08), .035, gold), rod((-.24, -.21, .04), .11, (.24, -.21, .04), .11, (.90, .58, .24), S)] + [ball(x, y, .25, .022, white, S) for x, y in ((-.18, .22), (0, .26), (.17, .21), (-.08, .17), (.09, .16))]
    if f == 'cheese': return [rod((-.30 + .6 * u, -.20, z), .08, (-.30 + .6 * u, -.14 + .34 * u, z), .08, (1., .80, .20)) for u in np.linspace(0, 1, 7) for z in (0, .10)] + [ball(x, y, .16, r_, (.88, .60, .08), S) for x, y, r_ in ((.18, .0, .07), (-.02, -.12, .055), (.22, -.17, .045))]
    if f == 'egg': return [rod((0, -.08, 0), .32, (0, .16, 0), .24, white, S)]
    raise KeyError(f)


def letters(word, col):
    """A word nobody drew a picture for: its letters, fat and a little crooked, premultiplied, on the canvas of the other sprites."""
    s = 720; r = random.Random(word); w = word.upper(); rows = [w]
    if len(w) > 7 and ' ' in w: k = min((i for i, c in enumerate(w) if c == ' '), key=lambda i: abs(i - len(w) / 2)); rows = [w[:k], w[k + 1:]]
    z = 250
    while z > 40 and max(font(LETTERS, z).getlength(t) + 8 * len(t) for t in rows) > 660: z -= 4
    f = font(LETTERS, z); a = Image.new('L', (s, s), 0); e = Image.new('L', (s, s), 0); tint = np.zeros((s, s, 3), np.float32); hues = [tuple(x * .6 + .4 for x in col), tuple(x * .25 + .75 for x in col)]
    for j, t in enumerate(rows):
        x = s / 2 - (f.getlength(t) + 8 * len(t)) / 2; y = s / 2 + (j - (len(rows) - 1) / 2) * z * .98
        for i, ch in enumerate(t):
            g = f.getlength(ch) + 8
            if ch != ' ':
                L = Image.new('L', (int(z * 1.9),) * 2, 0); E = L.copy(); c = L.size[0] / 2; ImageDraw.Draw(L).text((c, c), ch, font=f, fill=255, anchor='mm'); ImageDraw.Draw(E).text((c, c), ch, font=f, fill=255, anchor='mm', stroke_width=max(4, z // 16)); an = r.uniform(-11, 11); at = (int(x + g / 2 - c), int(y + r.uniform(-.05, .05) * z - c))
                L, E = L.rotate(an, Image.BICUBIC), E.rotate(an, Image.BICUBIC); a.paste(255, at, L); e.paste(255, at, E); m = Image.new('L', (s, s), 0); m.paste(255, at, L); tint[np.asarray(m) > 0] = hues[i % 2]
            x += g
    A, E_ = np.asarray(a, np.float32) / 255, np.asarray(e, np.float32) / 255; hm = cv2.GaussianBlur(A, (0, 0), 9) * 26; lit = np.clip(relief(hm, .30), .72, 1.4)[..., None]; c = np.clip(tint * lit, 0, 1); c = np.clip(c + .5 * np.clip(lit - 1.22, 0, 1), 0, 1)
    out = c * A[..., None] + np.array([.10, .07, .16]) * (E_ * (1 - A))[..., None]; return np.dstack([out, np.maximum(E_, A)]).astype(np.float32)


# ---------------------------------------------------------------- the video

class Video(Base):
    STYLE, SECS, AFTER = 'creature', (13.6, 16.6), 2

    def plan(self, r):
        x = self.x = json.loads(os.environ.get('CQ_CREATURE') or 'null') or C.coming(dict(days=[])); self.day = x['day']; m = self.meal = x['meal']
        self.old = C.body(x['before']); self.new, self.did = C.eat(self.old, m) if m else (self.old, ''); hue = C.GROUPS[m['group']][1] if m else None; self.crumb = (.98, .93, .84)
        far = lambda w: sum(abs(a * .6 + b * .4 - c) for a, b, c in zip(WATERS[w][0], WATERS[w][1], self.new['color']))
        self.water = K.pick('water', sorted(WATERS, key=far)[-2:] if m else ['lagoon'], r); self.rnd = random.Random(self.seed + 1)
        at = lambda s: min(self.B, key=lambda f: abs(f - s * FPS)); beats = lambda f, k: self.B[min(len(self.B) - 1, self.B.index(f) + k)]; T = self.T = {}
        if not m: T['open'] = at(1.45); T['meal'] = at(4.4); T['bite'] = [beats(T['meal'], k) for k in (1, 2, 3)]; T['gulp'] = beats(T['bite'][2], 1); T['still'] = beats(T['gulp'], 2); T['pop'] = None; T['ask'] = at(8.3)
        else: T['open'] = None; T['bite'] = [at(s) for s in (1.95, 2.45, 2.95)]; T['gulp'] = at(3.45); T['pop'] = at(4.4); T['ask'] = at(9.0)
        self.kid = bool(m and m.get('thing') == 'kid')
        if self.kid: T['bite'] = [at(2.3)] * 3; T['gulp'] = at(2.9); T['pop'] = at(3.4); T['ask'] = at(11.0); T['burp'] = at(6.4); T['mom'] = at(8.6)
        step = 1 if (self.B[-1] - self.B[0]) / (len(self.B) - 1) > 12.5 else 2; self.turns = [f for f in self.B if f > T['ask']][::step]          # the thought bubble turns over at most 2.4 times a second
        had = {q['thing'] for q in x['before'] + ([m] if m else []) if q.get('thing')}; self.dream = [d for d in DREAMS if d not in had]; random.Random(self.day).shuffle(self.dream)
        self.dream = ['pizza', 'guitar', 'moon', 'sock', 'cactus', 'car', 'donut', 'bell'] if not m else self.dream[:8]; self.facts = dict(creature=dict(day=x['day'], meal=m), song=self.slug)
        self.sh = Glsl(open(os.path.join(HERE, 'shaders', 'creature.glsl')).read(), (W, H)); self.wsh = gl.Shader(open(os.path.join(HERE, 'shaders', 'creature_water.glsl')).read(), (W // 2, H // 2))
        if m and m.get('thing') == 'kid': self.dream = ['car', 'donut', 'guitar', 'key', 'ice cream', 'moon', 'sock', 'pizza']            # drive off, give her something, sing, hide, bribe him
        self.food = {f: self.sprite(f) for f in self.dream}
        if m: self.food['meal'] = self.sprite(m['thing']) if m.get('thing') else letters(m['name'], C.HUES[hue or 'yellow']); self.crumb = tuple(food_parts(m['thing'])[0][4]) if m.get('thing') else C.HUES[hue or 'yellow']
        if self.kid: self.kids = [self.sprite_of(kid_parts(j / 8 * 2 * math.pi / 9)) for j in range(8)]; self.sulk = [self.sprite_of(kid_parts(j / 8 * 2 * math.pi / 9, False, True)) for j in range(4)]; self.crumb = (1., .86, .4); self.mum = [self.sprite_of(mom_parts(j / 4 * 2 * math.pi / 8), 500) for j in range(4)]
        self.egg = self.shell(); self.beat = [max([math.exp(-(i - f) / 6.) for f in self.B if 0 <= i - f < 40] or [0.]) for i in range(int(self.n))]
        self.walk(); self.bubbles()

    # -- how it moves: a spring towards marks on beats, worked out once for every frame, so any frame can be drawn alone
    def walk(self):
        T, n = self.T, self.n; H0 = .52 * self.old['size']; marks = []                                      # frame, where, how fast, what it looks at
        cam = v3(0, .1, 6)
        if T['open'] is not None:
            o = T['open']; marks += [(0, v3(0, .38, 0), 5, cam), (o, v3(0, .85, .6), 7.5, cam), (o + 16, v3(-.95, .55, -.6), 5, None), (o + 34, v3(-.2, -.75, -1.6), 5, None), (o + 52, v3(1.0, -.1, -.4), 5, None), (o + 70, v3(.15, .35, 2.2), 5.5, cam), (T['meal'], v3(0, .55, .5), 5, 'food')]
        else:
            p = T['pop']; marks += [(0, v3(-.35 if self.kid else 0, .02, .2), 5, 'thought' if self.kid else 'above'), (T['bite'][0] - 12, v3(0, .35, .4), 6, 'thought' if self.kid else 'food'), (T['gulp'], v3(0, .35, .6), 5, cam), (p, v3(0, .5, 1.5), 8, cam), (p + 30, v3(-.9, .55, -.4), 5, None), (p + 48, v3(-.1, -.7, -1.4), 5, None), (p + 66, v3(.95, .1, -.3), 5, None), (p + 84, v3(.1, .35, 1.8), 5.5, cam)]
        if 'still' in T: marks += [(T['still'], v3(0, .30, 1.2), 5, cam)]
        after = [f for f in self.bars if f > T['ask'] + 60]; T['lunge'] = after[1] if len(after) > 2 else after[0]
        k = [f for f in self.bars if f > T['ask'] + 20 and abs(f - T['lunge']) > 40][:4]; marks += [(T['ask'], v3(-.40, .02, .2), 5, 'thought')] + [(f, v3(-.40 + .08 * (j % 2), -.04 + .12 * (j % 2), .3 + .5 * (j % 2)), 5, cam if j % 2 == 0 else 'thought') for j, f in enumerate(k)] + [(T['lunge'] - 7, v3(-.55, -.14, 0), 7, 'thought'), (T['lunge'], v3(.62, .62, .5), 9, 'thought'), (T['lunge'] + 18, v3(-.05, .20, 1.3), 5, cam), (T['lunge'] + 40, v3(-.40, .02, .2), 5, 'thought')]          # it goes for the thought itself, which pops
        marks.sort(key=lambda m: m[0]); z = self.new['zoom']; pos, vel = marks[0][1].copy(), v3(0, 0, 0); look = v3(0, 0, 6); yaw = pit = rol = 0.; N = 8
        dirs = [v3(0, -1, -.35) for _ in range(N)]; self.pose = []; ph = 0.; idle = 0.; sq = 0.; sqv = 0.
        for f in range(-40, n):
            i = max(f, 0); m = [q for q in marks if q[0] <= i][-1]; w = m[2] * (.85 + .15 * z); goal = m[1] + v3(.05 * math.sin(f * .05), .07 * math.sin(f * .083), 0)
            S = self.old if T['pop'] is None or i < T['pop'] else self.new; two = T['pop'] is not None and i < T['pop'] - 8; lim = (1.62 if two else 1.86) * (CAM - goal[2]) / CAM - .52 * S['size'] * (1 + .22 * S['fat']) * (1.86 if S['horns'] else 1.62); goal[1] = min(goal[1], lim)      # never up into the words
            if self.kid and i >= T['mom'] - 6: goal = goal * v3(.8, .6, .4) + v3(0, -.80, 0)                              # small, and under her
            inside = T['open'] is not None and i < T['open']
            if inside: goal = m[1] + v3(.02 * math.sin(f * .9) * self.beat[i], 0, 0)
            if T['pop'] and T['gulp'] + 6 < i < T['pop']: goal = goal + v3(.05 * math.sin(f * 2.4), .03 * math.sin(f * 3.1), 0)          # something is happening in there
            acc = w * w * (goal - pos) - 1.35 * w * vel; vel = vel + acc / FPS; pos = pos + vel / FPS; spd = float(np.linalg.norm(vel))
            if i in self.B and f >= 0: vel = vel + v3(0, .55, 0) * (.6 if inside else 1); sqv -= 1.6
            sqv += (-90 * sq - 9 * sqv) / FPS; sq += sqv / FPS
            tgt = m[3]
            if isinstance(tgt, str): tgt = v3(0, -.35, 1.4) if tgt == 'food' else v3(.95, 1.0, 1.6) if tgt == 'thought' else v3(0, self.falls(i) + .1, 1.6)
            if tgt is None: tgt = pos + vel * 2 + v3(0, 0, 2.2)
            look = look + (tgt - look) * .22; g = unit(look - pos); ty = math.atan2(g[0], max(g[2], .25)); tp = math.asin(max(-1, min(1, g[1])))
            swim = min(1., spd / 2.4); ty = ty * (.45 + .35 * swim) + .32 * max(-1, min(1, vel[0] / 2)); yaw += (max(-1.15, min(1.15, ty)) - yaw) * .20; pit += (max(-.6, min(.6, tp * .55)) - pit) * .20
            curious = .16 * math.sin(i * .10) if i >= T['ask'] else 0; rol += (-.22 * max(-1.5, min(1.5, vel[0])) + curious + .07 * math.sin(math.pi * self.phase(i)) - rol) * .16
            ph += (.16 + .26 * swim) * z; back = unit(v3(0, -.80, -.72) * (1.15 - .75 * swim) - vel * .42); prev = back
            for j in range(N):
                dirs[j] = unit(dirs[j] + (prev - dirs[j]) * (.42 - .025 * j)); prev = dirs[j]
            amp = .16 + .34 * swim + .10 * self.beat[i]; chain = []
            for j in range(N):
                side = unit(np.cross(dirs[j], v3(0, 0, 1) if abs(dirs[j][2]) < .9 else v3(0, 1, 0))); chain.append(unit(dirs[j] + side * amp * (j / 5.) * math.sin(ph - j * .75)))
            if f < 0: continue
            e = look - pos; lx = max(-1, min(1, math.atan2(e[0], max(e[2], .3)) - yaw)); ly = max(-1, min(1, math.asin(max(-1, min(1, unit(e)[1]))) - pit)); self.pose.append(dict(pos=pos.copy(), rot=(yaw, pit, rol), chain=chain, look=(lx * .9, ly * .9), swim=swim, ph=ph, sq=sq, inside=inside))

    def falls(self, i):
        """Where the meal is: sinking in from the top, already in the picture at frame 0, then in its hands."""
        u = ease(i / max(1., self.T['bite'][0] - 8.)); return 1.02 + (self.pose[min(i, len(self.pose) - 1)]['pos'][1] - .64 - 1.02 if self.pose else -1.3) * u

    def phase(self, i):
        k = sum(b <= i for b in self.B); return k + (i - (self.B[k - 1] if k else 0)) / max(1, (self.B[k] if k < len(self.B) else self.n) - (self.B[k - 1] if k else 0))

    def shape(self, i):
        """The body at frame i: yesterday's, then today's with a spring past it from the pop on."""
        if self.kid:
            g, e = self.T['gulp'] - 12, self.T['burp']; u = 0. if i < g else 1 - math.exp(-.16 * (i - g)) * math.cos(.42 * (i - g)); u = u if i < e else math.exp(-.22 * (i - e)) * math.cos(.5 * (i - e)); f = .92 * u + (.05 * math.sin(i * .55) if g + 20 < i < e else 0); return dict(self.old, fat=max(0., self.old['fat'] + f), cap=int(i >= e), clear=self.old['clear'] + .0)
        if self.T['pop'] is None or i < self.T['pop']: return self.old
        t = (i - self.T['pop']) / FPS; u = 1 - math.exp(-6 * t) * math.cos(11 * t); out = {}
        for k, a in self.old.items():
            b = self.new[k]; q = max(0., u) if k not in ('color', 'glow', 'clear', 'spots', 'stripes', 'stars', 'metal') else min(1., max(0., u))
            out[k] = tuple(x + (y - x) * q for x, y in zip(a, b)) if k == 'color' else (b if k in ('horns', 'spikes', 'legs', 'eyes', 'puffs', 'leaves') else a + (b - a) * q)
        out['new'] = max(0., u); return out

    def draw_nub(self, i, extra=1.0):
        """(premultiplied rgba, x0, y0) in pixels of the frame."""
        q, b = self.pose[i], self.shape(i); u = b.get('new', 1.); grown = lambda k: u if b[k] != self.old[k] else 1.
        col = np.array(b['color']); H0 = .52 * b['size'] * (1 + .22 * b['fat']) * extra; sq = q['sq'] * (.5 + .5 * b['zoom']); y, p, r = q['rot']
        cy, sy, cp, sp, cr, sr = math.cos(y), math.sin(y), math.cos(p), math.sin(p), math.cos(r), math.sin(r)
        R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
        c = q['pos']; L = lambda x, y_, z: c + R @ (v3(x * (1 - sq * .5), y_ * (1 + sq), z) * H0); base, skin, hard = [], [], []; add = lambda to, a, ra, d, rb, cc=(0, 0, 0), k=0: to.append((a, ra * H0, d, rb * H0, cc, k)); kick = float(self.kick[min(i, len(self.kick) - 1)])
        add(base, L(0, .08, 0), .98, L(0, -.12, .05), 1.0); fat = b['fat']; curl = .12 if q['inside'] else 1.
        rad = [1.0, .60 + .84 * fat, .54 + .70 * fat, .34 + .24 * fat, .20, .14, .10, .07]; gap = [.92 + .12 * fat, .40, .42, .36 * b['tail'], .38 * b['tail'], .38 * b['tail'], .38 * b['tail']]
        N_ = [L(0, -.15, -.12)]
        for j, g in enumerate(gap): N_.append(N_[-1] + q['chain'][j] * g * H0 * curl)
        for j in range(1, 7): add(base, N_[j], rad[j], N_[j + 1], rad[j + 1])
        tip = np.clip(col * .75 + np.array([.30, .05, .12]), 0, 1); add(hard, N_[7], .13, N_[7], .13, tuple(tip), 2); side = R @ v3(1, 0, 0); fwd = R @ v3(0, 0, 1); up = R @ v3(0, 1, 0); bt = self.beat[i]; odd = int(self.phase(i)) % 2; tipc = tuple(tip); hold = 1. if i < self.T['gulp'] and i > (self.T['meal'] + 5 if self.T['open'] is not None else self.T['bite'][0] - 14) else 0.
        for s in (-1, 1):                                                                 # two nubs for arms: up on the beat, one then the other
            lift = (.62 * bt if (s > 0) == bool(odd) else .1 * bt) - .30 + .25 * math.sin(q['ph'] + s); a = N_[1] + side * s * (.50 + .36 * fat) * H0 + fwd * .22 * H0; add(skin, a, .19, a + (side * s * (.50 - .42 * hold) + up * (lift * (1 - .7 * hold) + .10 * hold) + fwd * (.22 + .50 * hold)) * H0, .15 if not q['inside'] else .01)
            sway = .10 * math.sin(i * .13 + s) - .5 * sq; t0, t1 = L(s * .30, .86, .05), L(s * (.52 + sway * s), 1.36 + .14 * kick, .02); add(skin, t0, .10, t1, .05); add(hard, t1, .12 + .03 * kick, t1, .12 + .03 * kick, tipc, 2)
            for k in range(b['horns'] // 2):
                g = grown('horns'); w = (.97, .92, .80); g = g if k or self.old['horns'] == 0 else 1.; v = 1 - .30 * k; hx, hy = (.60, .58) if not k else (.86, .24); m = L(s * (hx + .34 * g * (1 + .3 * k)), hy + .42 * g * v * (1 - .5 * k), .10); add(hard, L(s * hx, hy, .10), .22 * v, m, .15 * v * max(g, .3), w, 2); add(hard, m, .15 * v * max(g, .3), L(s * (hx + .26 * g * (1 + 1.2 * k)), hy + .95 * g * v * (1 - .3 * k), .14), .02, (.55, .20, .16), 2)
            for k in range(b['legs']):
                g = grown('legs'); st = math.sin(q['ph'] * 1.6 + k * 2.1 + (s > 0) * math.pi); o = N_[2 + min(k, 2)] + side * s * (.40 + .3 * fat - .06 * k) * H0 - up * .12 * H0; kn = o + (side * s * (.42 + .08 * st) - up * (.12 + .08 * st) + fwd * .20 * st) * H0 * g; ft = kn + (side * s * .12 - up * .50 + fwd * .22 * st) * H0 * g; add(skin, o, .16, kn, .12); add(skin, kn, .12, ft, .11); add(hard, ft + fwd * .06 * H0, .15, ft + fwd * .16 * H0, .14, (.36, .19, .12), 2)
            if b['frills'] > .02:
                for k in range(3):
                    a0 = .75 - .55 * k; wv = .10 * math.sin(i * .16 + k * .8 + s) + .12 * bt; a = L(s * .86, .10 + .28 * a0, -.25); m = L(s * (.86 + .42 * b['frills']), .16 + .62 * a0 + wv, -.30); e = L(s * (.86 + .78 * b['frills']), .24 + 1.05 * a0 + wv * 2, -.22); pk = (1., .30, .50); add(hard, a, .13, m, .12, pk, 1); add(hard, m, .12, e, .08, pk, 1)
            if b['fins'] > .02:
                for k in range(4):
                    a = N_[1] + (side * s * (.52 + .4 * fat) - fwd * .1) * H0; an = .75 - .42 * k + .30 * math.sin(q['ph'] * .8 + s); e = a + (side * s * math.cos(an) + up * math.sin(an) - fwd * .25) * H0 * 1.0 * b['fins']; add(hard, a, .10, e, .20, (.22, .62, .30) if k % 2 else (.36, .78, .36), 1)
        for k in range(b['spikes']):
            an = math.radians(-75 + 150 * k / max(1, b['spikes'] - 1)); g = grown('spikes'); add(hard, L(.88 * math.sin(an), .10 + .84 * math.cos(an), -.22), .17, L(1.42 * g * math.sin(an), .10 + 1.40 * g * math.cos(an), -.34), .015, (1., .62, .05), 2)
        for k in range(b['puffs']):
            an = math.radians(-64 + 128 * k / max(1, b['puffs'] - 1)); g = grown('puffs')
            for d in range(3): o = L(1.03 * math.sin(an) + .10 * math.cos(d * 2.1 + k), .10 + 1.02 * math.cos(an) + .10 * math.sin(d * 2.1 + k), -.05 - .06 * d); add(hard, o, .15 * g, o, .15 * g, (1., .95, .80) if d else (1., .86, .48), 3)
        for k in range(b['leaves']):                                                      # a tuft on the crown
            g = grown('leaves'); an = math.radians((k - (b['leaves'] - 1) / 2) * 30); o = L(.20 * math.sin(an), .92, -.05); m = o + (side * math.sin(an) * .30 + up * .34) * H0 * g; e = o + (side * math.sin(an) * .85 + up * (.70 - .30 * abs(math.sin(an)) + .06 * bt)) * H0 * g; cc = (.26, .70, .24) if k % 2 else (.42, .84, .28); add(hard, o, .06, m, .13 * g, cc, 1); add(hard, m, .13 * g, e, .03, cc, 1)
        if b.get('cap'):
            g = min(1., (i - self.T['burp']) / 7.) if self.kid else 1.; g = 1 + .5 * (1 - g); hard += cap_parts(L(0, .80, .02), .80 * H0 * g, i / FPS, up, side, fwd)
        if b['ears'] > .02:
            for s in (-1, 1): g = b['ears']; o = L(s * (.78 + .24 * g), .60 + .20 * g, -.12) + side * s * .05 * bt * H0; add(skin, o, .36 * g, o, .36 * g); f_ = o + fwd * .22 * H0; add(hard, f_, .20 * g, f_, .20 * g, (1., .55, .60), 1)
        if b['fins'] > .02:
            for k in (-1, 0, 1): add(hard, N_[6], .07, N_[7] + (q['chain'][6] * .45 + side * .34 * k) * H0 * b['fins'], .10, (.30, .70, .33), 1)
        ey = .285 * b['eye']; E_ = [(*L(s * .42, .12, .80), ey * H0) for s in (-1, 1)]
        if b['eyes'] > 2: E_ += [(*L(s * .36, .66, .60), .17 * (b['eye'] * .5 + .5) * H0 * max(.01, grown('eyes'))) for s in (-1, 1)]
        parts = base + skin + hard; pts = np.array([(*a, ra) for a, ra, *_ in parts] + [(*d, rb) for _, _, d, rb, *_ in parts] + E_); k = CAM / (CAM - pts[:, 2]); X, Y, Q = pts[:, 0] * k, pts[:, 1] * k, pts[:, 3] * k * 1.05 + .05
        x0, x1 = max(0, int((X - Q).min() * U + W / 2)), min(W, int((X + Q).max() * U + W / 2)); y0, y1 = max(0, int(H / 2 - (Y + Q).max() * U)), min(H, int(H / 2 - (Y - Q).min() * U)); w, h = x1 - x0, y1 - y0
        if w < 4 or h < 4: return None
        T = self.T; chew = any(0 <= i - f < 12 for f in T['bite']); near = min([abs(i - f) for f in T['bite']] + [99]); hatch = T['open'] is not None and 0 <= i - T['open'] < 26
        ask = i >= T['ask']; mo = .05
        k_ = i - T['bite'][0] if self.kid else -99
        if -12 <= k_ < 6: mo = .62 * ease((k_ + 12) / 6.) * (1 - ease(k_ / 6.))
        elif self.kid and 6 <= i - T['mom'] < 60: mo = .34 + .03 * math.sin(i * .9)
        elif self.kid and 0 <= i - T['burp'] < 12: mo = .55 * (1 - (i - T['burp']) / 12.)
        elif self.kid and T['burp'] - 16 <= i < T['burp']: mo = .02
        elif near < 5: mo = .30 * (1 - near / 5)
        elif 0 <= i - T['lunge'] < 8: mo = .32
        elif 'still' in T and T['still'] <= i < T['ask']: mo = .16 + .12 * bt                      # still hungry
        elif chew: mo = .06 + .05 * abs(math.sin(i * .9))
        elif hatch or (T['pop'] and 0 <= i - T['pop'] < 24): mo = .24
        elif ask: mo = .10 + .13 * bt
        elif T['pop'] and T['gulp'] <= i < T['pop']: mo = .03
        lid = 0.
        for f in (20, 95, 150, 215, 268, 330, 372, 430): lid = max(lid, 1 - abs(i - f - 2) / 3.) if not (hatch or near < 5) else lid
        happy = 1. if (chew and near > 3) or T['gulp'] <= i < T['gulp'] + 18 else .0; gl_ = T['gulp']; full = 0. if i < gl_ or self.kid else min(1., (i - gl_) / 8.) * max(0., 1 - max(0, i - gl_ - 45) / 60.)
        fc = self.crumb; tum = N_[1] * .6 + N_[2] * .4 + fwd * .1 * H0; self.tum = (N_[1] * .45 + N_[2] * .55 + fwd * .3 * H0, H0)
        self.sh.prims(parts); self.sh.set(uNB=len(base), uNS=len(base) + len(skin), uN=len(parts), uC=((x0 + w / 2 - W / 2) / U, (H / 2 - y0 - h / 2) / U), uSpan=(w / U, h / U), uHead=(*c, H0), uNE=len(E_), uLook=q['look'], uLid=max(0., lid), uPupil=(1.13 if ask else 1.) + .05 * kick, uHappy=happy)
        ee = np.zeros((8, 4), 'f4'); ee[:len(E_)] = E_; ue = self.sh.prog['uE']; ue.write(ee[:ue.array_length].tobytes()); self.sh.prog['uM'].write(R.astype('f4').tobytes())
        a = self.sh.rgba(w, h, uCol=col, uBelly=np.clip(col * .55 + .50, 0, 1), uSss=np.clip(col * .8 + np.array([.22, .06, .10]), 0, 1.1), uMouth=(.17 + mo * .25, mo, .55 if mo < .2 else .15, 1.), uSpots=b['spots'], uStripes=b['stripes'], uGlow=b['glow'] * (.34 if b['spots'] > .5 else 1.), uClear=b['clear'], uStars=b['stars'], uMetal=b['metal'], uT=i / FPS, uBeat=kick,
                         uHeart=(*(N_[1] + (fwd * .30 + up * .10) * H0), (.19 + .06 * kick) * H0), uFood=(*tum, .30 * H0 * full), uFoodC=fc); return a, x0, y0, L(0, .92, .12), r, H0

    def sprite(self, f, s=360): parts = food_parts(f); return self.sprite_of(parts, s, len(parts) if f in SOFT else 0)

    def sprite_of(self, parts, s=360, soft=0):
        self.sh.prims(parts); self.sh.set(uNB=soft, uNS=soft, uN=len(parts), uC=(0, 0), uSpan=(1.42, 1.42), uHead=(0, 50, 0, 1), uNE=0, uLook=(0, 0), uLid=0, uPupil=1, uHappy=0); self.sh.prog['uM'].write(np.eye(3, dtype='f4').tobytes())
        return self.sh.rgba(s * 2, s * 2, uCol=(1, 1, 1), uBelly=(1, 1, 1), uSss=(.25, .2, .2), uMouth=(0, 0, 0, 0), uSpots=0, uStripes=0, uGlow=0., uClear=0, uStars=0, uMetal=0, uT=0, uBeat=.4, uHeart=(0, 50, 0, .1), uFood=(0, 50, 0, 0), uFoodC=(0, 0, 0))

    def shell(self):
        """(top, bottom, inside) of the egg, premultiplied, on one 560 x 700 canvas; the crack is a zigzag at 45% of its height."""
        h, w = 700, 560; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X = (xx - w / 2) / 232; Y = (h / 2 - yy) / 300; X = X * (1 + .16 * Y); r2 = X * X + Y * Y; Z = np.sqrt(np.clip(1 - r2, 0, 1)); al = np.clip((1 - np.sqrt(r2)) * 232, 0, 1)
        lit = .52 + .55 * np.clip(-.45 * X + .62 * Y + .62 * Z, 0, 1); col = np.stack([.98 * lit, .93 * lit, .84 * lit], -1); r = np.random.default_rng(4)
        for _ in range(46): x, y, q = r.uniform(-.9, .9), r.uniform(-.9, .9), r.uniform(.025, .075); m = np.clip(1.5 - np.hypot((X - x) / max(.3, math.sqrt(max(0, 1 - x * x))), Y - y) / q, 0, 1)[..., None]; col = col * (1 - .55 * m) + np.array([.30, .62, .62]) * lit[..., None] * .55 * m
        col += (.5 * np.clip((-.30 * X + .55 * Y + .74 * Z - .955) / .03, 0, 1))[..., None]; k = np.arange(w); zz = 330 + 26 * (2 * np.abs(((k / 62.) % 1) - .5) * 2 - 1) + 7 * np.sin(k * .19); d = yy - zz[None]
        top, bot = np.clip(.5 - d, 0, 1) * al, np.clip(d + .5, 0, 1) * al; edge = np.clip(1 - np.abs(d) / 7, 0, 1)[..., None]; col = col * (1 - edge) + np.array([1., .98, .93]) * edge; ins = np.clip(1.06 - np.hypot((xx - w / 2) / 222, (yy - 350) / 52), 0, .06) / .06
        P = lambda c, a: np.dstack([c * a[..., None], a]).astype(np.float32); return P(col, top), P(col, bot), P(np.full((h, w, 3), (.42, .34, .30), np.float32), np.clip(ins, 0, 1))

    # -- putting it together
    def put(self, img, s, x, y, k=1.0, rot=0.0, piv=None):
        """A premultiplied sprite with its pivot (default: centre) at x, y."""
        h, w = s.shape[:2]; px, py = piv or (w / 2, h / 2)
        if k <= .01: return
        M = cv2.getRotationMatrix2D((px, py), rot, k); cs = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]) @ M.T; x0, y0 = np.floor(cs.min(0)).astype(int); x1, y1 = np.ceil(cs.max(0)).astype(int); M[:, 2] -= (x0, y0); s = cv2.warpAffine(s, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_AREA if k < .6 and not rot else cv2.INTER_LINEAR); self.over(img, s, int(round(x - px + x0)), int(round(y - py + y0)))

    def over(self, img, s, x, y):
        h, w = s.shape[:2]; a, b, c, d = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if a < c and b < d: q = s[b - y:d - y, a - x:c - x]; t = img[b:d, a:c]; t *= 1 - q[..., 3:]; t += q[..., :3]

    def bubbles(self):
        r = self.rnd; self.bub = [(r.randrange(-200, self.n), r.uniform(-1.8, 1.8), r.uniform(-3.4, 1), r.uniform(5, 15), r.uniform(.6, 1.2), None) for _ in range(34)]; T = self.T
        for f in self.B: p = self.pose[min(f, self.n - 1)]; self.bub += [(f, p['pos'][0] + r.uniform(-.3, .3), p['pos'][1] - r.uniform(.4, 1.), r.uniform(6, 17), r.uniform(.8, 1.7), 60) for _ in range(2 + 2 * (p['swim'] > .5))]
        for f in [q for q in (T['open'], T['pop'], T['gulp'] + 10, T['lunge'] + 6) if q]: p = self.pose[f]['pos']; self.bub += [(f, p[0] + r.uniform(-.6, .6), p[1] + r.uniform(-.7, .5), r.uniform(8, 30), r.uniform(1., 2.6), 70) for _ in range(26 if f != T['gulp'] + 10 else 5)]
        s = 64; yy, xx = np.mgrid[0:s, 0:s] / (s / 2 - .5) - 1; d = np.hypot(xx, yy); a = np.clip((1 - d) * 18, 0, 1) * (.10 + .75 * np.clip(d, 0, 1) ** 5); hi = np.clip(1.6 - np.hypot(xx + .36, yy + .40) / .13, 0, 1); a = np.clip(a + .95 * hi, 0, 1); self.bs = np.dstack([a * .92, a, a, a]).astype(np.float32)
        self.chips = [[(r.uniform(-1, 1), r.uniform(-.2, 1.2), r.uniform(-9, 9), r.uniform(9, 24)) for _ in range(9)] for _ in range(5)]

    def bits(self, img, f, i, x, y, col, k, spread=1.0):
        """Crumbs from (x, y) in pixels, k frames after frame f."""
        t = i - f
        if not 0 <= t < 34: return
        for vx, vy, sp, s in self.chips[k % 5]:
            X, Y = x + vx * 330 * spread * (1 - math.exp(-t / 12.)), y - vy * 260 * spread * (1 - math.exp(-t / 12.)) + .30 * t * t; an = sp * t / 20.; pts = np.array([(X + s * q * math.cos(an + g), Y + s * q * math.sin(an + g)) for g, q in ((0, 1), (1.9, .8), (3.3, 1.1), (4.8, .7))]); a = min(1., (34 - t) / 10.)
            x0, y0 = np.floor(pts.min(0)).astype(int) - 1; x1, y1 = np.ceil(pts.max(0)).astype(int) + 2; m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round((pts - (x0, y0)) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3); m = m.astype(np.float32)[..., None] / 255 * a; self.over(img, np.dstack([m * np.array(col, np.float32) * (.8 + .2 * math.sin(an)), m]).astype(np.float32), x0, y0)

    def bitten(self, s, n):
        """A sprite after n bites, taken from the top (0 to 3)."""
        if not n: return s
        s = s.copy(); h, w = s.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); al = s[..., 3].max(1) > .1; t, b = np.flatnonzero(al)[[0, -1]]; g = b - t; m = np.ones((h, w), np.float32)
        for k in range(n):
            for q in (-.36, -.12, .12, .36): m *= np.clip(np.hypot(xx - w * (.5 + q + .04 * (k % 2)), yy - (t + g * (.10 + .34 * k + .10 * abs(q)))) - g * .25, 0, 1)
        return s * m[..., None]

    def dark(self, i):
        """0 day .. 1 night: it swallowed the moon."""
        return ease((i - self.T['bite'][2]) / 12.) * (1 - .30 * ease((i - self.T['pop']) / 10.)) if self.meal and self.meal.get('thing') in C.NIGHT and i >= self.T['bite'][2] else 0.

    def picture(self, i):
        T, q = self.T, self.pose[i]; top, low, sand = WATERS[self.water]; nt = self.dark(i); top, low, sand = [tuple(a + (b * z - a) * nt for a, b in zip(c, (.10, .16, .40))) for c, z in ((top, 1.), (low, .30), (sand, .9))]; k = float(self.kick[min(i, len(self.kick) - 1)]); b = self.shape(i); c = q['pos']
        bg = self.wsh.render(uT=i / FPS, uBeat=k, uLight=1. - .22 * b['glow'], uTop=top, uLow=low, uSand=sand, uShadow=(c[0], c[2] - .4, .55 + .45 * max(0, 1 - (c[1] + 1) / 3)), uCam=(0, 0)); img = cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR)
        for f, x, y, r, v, life in self.bub:
            t = i - f
            if t < 0 or (life and t > life): continue
            Y = y + v * t / FPS
            if Y > 3.4: continue
            px, py = P2(x + .05 * math.sin(t * .13 + x * 9), Y); a = min(1., t / 4.) * (min(1., (life - t) / 12.) if life else .55); s = cv2.resize(self.bs, (max(4, int(2 * r)),) * 2, interpolation=cv2.INTER_AREA) * a; self.over(img, s, int(px - r), int(py - r))
        if self.kid and i >= T['mom'] - 4:                                        # she fills the water behind it, and he sits on her shoulder
            u = 1 - math.exp(-(i - T['mom'] + 4) / 11.); y = 2250 - 1290 * u + 10 * math.sin(i * .06); far = np.array(low, np.float32) * .55 + np.array(top, np.float32) * .30; g = self.mum[(i // 5) % 4]; g = np.dstack([g[..., :3] * .76 + far * .24 * g[..., 3:], g[..., 3]]); self.put(img, g, W / 2 + 20, y, 1.72, 1.2 * math.sin(i * .05))
            g = self.sulk[(i // 4) % 4]; g = np.dstack([g[..., :3] * .74 + far * .26 * g[..., 3:], g[..., 3]]); self.put(img, g, W / 2 - 395, y - 330, .62, 4)
        nub = self.draw_nub(i); egg = T['open'] is not None; o = T['open']; ex, ey = P2(0, -.62)
        if egg and i < o + 60: dy = 0 if i < o else .55 * (i - o) ** 1.6; tl = 5.5 * self.beat[i] * (1 if int(self.phase(i)) % 2 else -1) if i < o else (i - o) * 1.1; self.put(img, self.egg[2], ex, ey + dy, 1, tl, (280, 600))
        if nub:
            a, x0, y0, crown, rol, H0 = nub; g = b['glow'] * (.55 + .35 * k)
            if g > .02:                                                    # the light it gives the water
                big = np.zeros((H // 8, W // 8, 3), np.float32); h, w = a.shape[:2]; m = cv2.resize(a[..., 3], (max(1, w // 8), max(1, h // 8)), interpolation=cv2.INTER_AREA); yy, xx = y0 // 8, x0 // 8; m = m[:H // 8 - yy, :W // 8 - xx]; big[yy:yy + m.shape[0], xx:xx + m.shape[1]] = m[..., None] * np.array(b['color'], np.float32); big = cv2.GaussianBlur(big, (0, 0), 7) * .5 + cv2.GaussianBlur(big, (0, 0), 22) * .9; img += cv2.resize(big, (W, H), interpolation=cv2.INTER_LINEAR) * g
            self.over(img, a, x0, y0)
        if egg:
            tl = 5.5 * self.beat[i] * (1 if int(self.phase(i)) % 2 else -1)
            if i < o + 60: dy = 0 if i < o else .55 * (i - o) ** 1.6; self.put(img, self.egg[1], ex, ey + dy, 1, tl if i < o else (i - o) * 1.1, (280, 600))
            if i < o: self.put(img, self.egg[0], ex, ey - 150 - 40 * self.beat[i], 1, tl * 1.3, (280, 600))                       # frame 0: two eyes between the halves
            elif i < T['meal']:                                           # the top of the egg is its hat
                cx, cy = P2(crown[0] * CAM / (CAM - crown[2]), crown[1] * CAM / (CAM - crown[2])); self.put(img, self.egg[0], cx, cy + 6, .76 * CAM / (CAM - c[2]), math.degrees(rol) * 1.0 + 9 * math.sin(i * .21), (280, 330))
            elif i < T['gulp']:                                          # it takes it off and eats it
                u = ease((i - T['meal']) / 10.); cx, cy = P2(crown[0] * CAM / (CAM - crown[2]), crown[1] * CAM / (CAM - crown[2])); fx, fy = P2(c[0], c[1] - .60); n = sum(i >= f for f in T['bite']); self.put(img, self.bitten(self.egg[0], n) if n < 3 else self.egg[0] * 0, cx + (fx - cx) * u + 300 * math.sin(math.pi * u), cy + 6 + (fy - cy - 6) * u, .76 - .10 * u, -360 * u, (280, 200))
            fx, fy = P2(c[0], c[1] - .45); self.bits(img, o, i, *P2(0, .1), (.98, .93, .84), 4, 1.7)
            for j, f in enumerate(T['bite']): self.bits(img, f, i, fx, fy, (.98, .93, .84), j)
        elif self.kid:
            t = i - T['bite'][0]; j = self.kids[int(i * .30 * 8 / (2 * math.pi) * 1.0) % 8]; mx, my = P2(c[0], c[1] - .16)
            if t < 0: u = ease(i / float(T['bite'][0] - 7)); q = ease((t + 7) / 7.); x = 850 - 120 * u; y = 690 + 60 * u + 16 * math.sin(i * .12); self.put(img, j, x + (mx - x) * q, y + (my - y) * q, .74 - .38 * q, 10 * math.sin(i * .13))
            elif T['gulp'] - 4 <= i < T['burp']:                              # in there, fine, waving
                p, h0 = self.tum; k_ = CAM / (CAM - p[2]); x, y = P2(p[0] * k_, p[1] * k_); a = ease((i - T['gulp'] + 4) / 8.); y += 10 * math.sin(i * .3); r_ = h0 * U * k_ * 1.02; s = j * (.93 * a); self.put(img, s, x, y + 4, r_ / 360 * 1.0, 8 * math.sin(i * .2) + math.degrees(-c[0]) * .1)
                q = int(r_ * 1.05); yy, xx = np.mgrid[-q:q, -q:q].astype(np.float32) / q; d = np.hypot(xx, yy); col = np.array(b['color'], np.float32); al = np.clip((1 - d) * 14, 0, 1) * (.16 + .55 * d ** 3) * a; hi = np.clip(1.4 - np.hypot(xx + .42, yy + .46) / .16, 0, 1) * .75 * a; al2 = np.clip(al + hi, 0, 1); self.over(img, np.dstack([al[..., None] * (1 - hi[..., None]) * col * 1.05 + hi[..., None], al2]).astype(np.float32), int(x - q), int(y - q))
            elif i >= T['burp']:                                             # out again, without his hat, and not happy about it
                t = i - T['burp']; s0 = self.sulk[(i // 4) % 4]; u = 1 - math.exp(-t / 9.); x = mx - 300 * u; y = my - 60 * u - max(0, t - 18) ** 1.7 * 1.3 + 9 * math.sin(i * .12)
                if y > -300 and i < T['mom'] - 2: z = .22 + .34 * u; self.put(img, s0, x, y, z, 7 * math.sin(i * .09)); self.put(img, cv2.resize(self.bs, (460, 460), interpolation=cv2.INTER_LINEAR), x, y, z * 1.0 * 1.35)
                self.bits(img, T['burp'], i, mx, my, (.9, 1., 1.), 2)
        elif i < T['gulp']:
            n = sum(i >= f for f in T['bite']); fx, fy = P2(c[0] * ease(i / T['bite'][0]), self.falls(i)); word = not self.meal.get('thing')
            if n < 3: self.put(img, self.bitten(self.food['meal'], n), fx, fy - 8 * self.beat[i] + (-40 + 185 * ease(i / T['bite'][0]) if self.meal.get('thing') == 'whole moon' else 0), 1.2 if self.meal.get('thing') == 'whole moon' else .86 if word else .70, (3 if word else 9) * math.sin(i * .15))
            for j, f in enumerate(T['bite']): self.bits(img, f, i, fx, fy - 60, self.crumb, j)
        else: self.bits(img, T['pop'], i, *P2(c[0], c[1]), tuple(min(1., x * 1.15) for x in self.new['color']), 4, 1.8)
        if T['ask'] + 6 <= i < T['lunge'] + 6: self.thought(img, i, T['ask'] + 6)
        elif i >= T['lunge'] + 46: self.thought(img, i, T['lunge'] + 46)
        img = (np.clip(img, 0, 1) ** .96 * 255 + self.grain(i)).clip(0, 255).astype(np.uint8); return self.words(img, i)

    def thought(self, img, i, f):
        """The thought bubble: another thing every beat, food and not food."""
        u = 1 - math.exp(-.22 * (i - f)) * math.cos(.35 * (i - f)); x, y = P2(.98, -.02) if self.kid else P2(.84, .98); R_ = 150 if self.kid else 176; bob = 8 * math.sin(i * .07); p = self.pose[i]['pos']; ax, ay = P2(p[0] + .55, p[1] + .62)
        def disc(cx, cy, q, a):
            q = max(1., q); x0, y0 = int(cx - q) - 2, int(cy - q) - 2; k = int(2 * q) + 5; yy, xx = np.mgrid[0:k, 0:k].astype(np.float32); m = np.clip(q - np.hypot(xx + x0 - cx, yy + y0 - cy), 0, 1) * a; self.over(img, np.dstack([m, m, m, m]).astype(np.float32), x0, y0)
        for k, t in enumerate((.12, .42)): disc(ax + (x - ax) * t, ay + (y - ay) * t + bob * t, (13 + 11 * k) * min(1., u), .95)
        for a in np.linspace(0, 2 * math.pi, 9, endpoint=False): disc(x + math.cos(a + i * .004) * R_ * .62 * u, y + bob + math.sin(a + i * .004) * R_ * .58 * u, R_ * .44 * u, 1.)
        disc(x, y + bob, R_ * .74 * u, 1.); k = sum(q <= i for q in self.turns); t = i - (self.turns[k - 1] if k else f); self.put(img, self.food[self.dream[k % len(self.dream)]], x, y + bob, .40 * min(1., u) * (1 - .45 * math.exp(-t / 2.2)), 8 * math.sin(i * .12))

    def grain(self, i):
        if not hasattr(self, '_g'): self._g = np.random.default_rng(1).normal(0, 1.1, (H + 64, W + 64, 1)).astype(np.float32)
        x, y = (i * 37) % 64, (i * 53) % 64; return self._g[y:y + H, x:x + W]                                       # a breath of it, against banding

    def says(self, i):
        """The headline at frame i: (words, the frame it came up on)."""
        T, m = self.T, self.meal
        if self.kid and i < T['ask']:
            for f, t in ((T['mom'] + 4, 'He came back\nwith his mom.'), (T['burp'] + 4, 'It kept the hat.'), (T['pop'], 'He is fine.'), (T['bite'][0] + 3, 'Whole.')):
                if i >= f: return t, f
        if i >= T['ask']: return ('What does it do?' if m else 'What does it eat first?'), T['ask']
        if not m:
            for k, t in (('still', 'Still hungry.'), ('bite', 'It ate its own egg.'), ('open', 'It just hatched.')):
                f = T[k][0] if k == 'bite' else T[k]
                if i >= f: return t, f
            return 'Something is hatching.', 0
        if i >= T['pop']: return self.did, T['pop']
        return ('Top comment:\n\u201c%s\u201d' % m['said'] if m['said'] else 'No comment was picked.\nIt chose: %s' % m['name']), 0

    def words(self, img, i):
        im = Image.fromarray(img); d = ImageDraw.Draw(im); ink = tuple(int(255 * .32 * c) for c in WATERS[self.water][1]); t, f = self.says(i); u = 1 if f == 0 else ease((i - f + 3) / 7.); s = int(82 * (.80 + .20 * u))
        d.text((W / 2, 262), 'DAY %d' % self.day, font=font(LETTERS, 68), fill=(255, 222, 74), anchor='mm', stroke_width=7, stroke_fill=ink); d.multiline_text((W / 2, 318), t, font=fit(t, LETTERS, s, 900), fill=(255, 255, 255), anchor='ma', align='center', spacing=-14, stroke_width=8, stroke_fill=ink)
        d.text((W / 2, 1412), RULE, font=fit(RULE, LETTERS, 50, 860), fill=(255, 222, 74), anchor='mm', stroke_width=7, stroke_fill=ink)
        return np.asarray(self.sign(im, d))

    def sign(self, im, d):
        d.text((W / 2, 1486), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 26, 780), fill=(240, 240, 244), anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0)); return im


if __name__ == '__main__': main(Video)
