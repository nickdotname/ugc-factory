"""The DMV: a round hall whose queue goes up the wall and across the ceiling. Everybody has the same eyes."""
import numpy as np
from kit import *
import cast as C_
from cast import Guy
from dinner import Folk, family
from barber import cast as barbers
from network import sam

CYAN, CYAN2, MAG, BUTTER, INK, PALE = rgb('#18c4dc'), rgb('#0c7fa8'), rgb('#ee2a8c'), rgb('#ffe07a'), rgb('#141040'), rgb('#eafaf2')
EYES = rgb('#f0a818'); RR, CZ = 3.3, 3.3                      # everybody's iris; the hall's radius and the height of its middle


def hair_man(p):
    """Parted on the side by somebody who was in a hurry."""
    d = ell(p, (0, .18, .46), (.95, 1.04, .86)); d = np.maximum(d, -(p[..., 2] - (.50 - .70 * (p[..., 1] + .52)))); d = np.maximum(d, -(p[..., 1] + .90))
    for a, b, r in (((.42, -.62, 1.02), (-.60, -.62, .72), .17), ((.45, -.35, 1.22), (-.70, -.30, .92), .20), ((.45, .0, 1.30), (-.72, .10, 1.0), .20)): d = su(d, cap(p, a, b, r, r * .7), .10)
    return d
class Man(Folk):
    def cloth(s, X, C): a = np.arctan2(X[..., 0], -X[..., 1]); C = mix(C, MAG, ((np.abs(a) < .13) & (X[..., 2] > .85))[..., None]); return mix(C, PALE, (np.abs(np.abs(a) - .20) < .05)[..., None])
def everyone():
    """name -> person; the clerk is each of them in turn."""
    f = family(); o = dict(man=Man(name='man4', skin=rgb('#e8ab84'), blush=rgb('#d9826a'), hair=rgb('#5a3a24'), sheen=rgb('#c08a4a'), coat=BUTTER, coat2=PALE, coatd=rgb('#c99a1e'), hairf=hair_man, bag=.9, stub=.3, head=(1, 1, 1.05)), gran=f['gran'], mom=f['mom'], dad=f['dad'], barber=barbers()[1], kid=sam(), guy=Guy())
    for p in o.values(): p.L = dict(p.L, iris=EYES)
    return o


def one(p, h=.5, C=MAG, E=.9, R=None):
    """The number 1. It is always the number 1."""
    k = h; return join([box((0, .03, 0), (.62 * k, .03, .72 * k), INK, .7, sub=3), box((.04 * k, -.012, 0), (.095 * k, .012, .46 * k), C, .5, E), box((-.09 * k, -.012, .34 * k), (.12 * k, .012, .075 * k), C, .5, E), box((.04 * k, -.012, -.44 * k), (.27 * k, .012, .075 * k), C, .5, E, D=(1, 0, 0))]).at(R, p)


class Hall:
    def __init__(s, y0=-5.5, y1=15.):
        nt, ny = 128, 110; th = np.linspace(0, 2 * np.pi, nt, endpoint=False); y = np.linspace(y0, y1, ny); T, Y = np.meshgrid(th, y, indexing='ij'); X = np.stack([RR * np.sin(T), Y, CZ - RR * np.cos(T)], -1).reshape(-1, 3); t, yy = T.ravel(), Y.ravel(); ck = (np.floor(t / (2 * np.pi / 24)) + np.floor(yy / .84)) % 2 == 0; C = np.where(ck[:, None], CYAN * .95, mix(CYAN2, INK, .25)); q = np.abs((t + np.pi / 24 * 0) % (np.pi / 2) - np.pi / 4) < .045; C[q] = BUTTER; C = C * (1 + .10 * noise(X, 2.3))[:, None]; D = np.stack([np.cos(t), .35 + 0 * t, np.sin(t)], 1); i, j = np.meshgrid(np.arange(nt), np.arange(ny - 1), indexing='ij'); a, b = i * ny + j, ((i + 1) % nt) * ny + j; F = np.concatenate([np.stack([a, b, b + 1], -1).reshape(-1, 3), np.stack([a, b + 1, a + 1], -1).reshape(-1, 3)]); s.tube = Mesh(X, F, C, unit(D), 1.05, .05)
        r = np.linspace(.0, RR, 12)[:, None]; b = np.linspace(0, 2 * np.pi, 60, endpoint=False)[None]; X = np.stack([r * np.sin(b), y1 + 0 * r * b, CZ - r * np.cos(b)], -1).reshape(-1, 3); s.end = Mesh(X, grid_faces(12, 60, True), mix(MAG, BUTTER, sm(2.4, .4, np.hypot(X[:, 0], X[:, 2] - CZ))[:, None]), (1, 0, .3), 1., .8)
        o = []
        for k in range(9): a = k * 2.399 + .8; yy = 2.6 + 1.25 * k; o.append(one((1.75 * np.sin(a), yy, CZ + .3 - 1.75 * np.cos(a)), .42, [MAG, BUTTER][k % 2], 1.2, rot('y', -.5 * np.sin(a))))
        for k in range(5): yy = 1.0 + 2.6 * k; th = np.linspace(0, 2 * np.pi, 56); o.append(tube(np.stack([(RR - .10) * np.sin(th), yy + 0 * th, CZ - (RR - .10) * np.cos(th)], 1), .045, BUTTER, 6, .5, E=1.8, caps=False))
        s.signs = join(o)
    @staticmethod
    def seat(th, y, turn=0.):
        """Where somebody stands who has come round to the angle th: feet on the wall, head to the middle."""
        c, q = np.cos(th), np.sin(th); R = np.array([[c, 0, -q], [0, 1, 0], [q, 0, c]]); return R @ rot('z', turn), np.array([RR * q, y, CZ - RR * c])
    def pose(s): return [s.tube, s.end, s.signs]


def desk(z=1.0):
    o = [box((0, 0, z - .04), (1.30, .36, .045), BUTTER, .9, D=(1, 0, 0), sub=6), box((0, .02, z * .46), (1.22, .30, z * .46), MAG * .9, .95, sub=6), box((0, -.29, z * .50), (.9, .012, z * .30), rgb('#a8146a'), .8, sub=4)]
    o += [box((-.95, .05, z + .02 + .022 * i), (.16, .11, .010), [PALE, BUTTER, PALE][i % 3], .5, D=(1, 0, 0)) for i in range(7)]; return join(o)
def licence(face, k=1.):
    """A small card with somebody's face on it, looking along -y."""
    o = [box((0, .012, 0), (.30, .010, .19), PALE, .5, .12, D=(1, 0, 0), sub=3), box((0, .0, .155), (.30, .004, .035), CYAN2, .4, .1, D=(1, 0, 0)), box((-.15, .0, -.02), (.115, .004, .135), BUTTER * .9, .4, .1)] + [box((.13, -.002, .07 - .055 * i), (.11 - .02 * (i % 2), .004, .010), INK, .3, D=(1, 0, 0)) for i in range(4)]; f = Mesh(face.V * (.115, .035, .115) + [-.15, -.022, -.01], face.F, face.C, face.D, face.S * .8, face.E); return join(o + [f]).at(None, k=k)
def camera(on=0.):
    return join([box((0, 0, 0), (.16, .13, .12), INK, .6, sub=2), tube([(0, -.12, 0), (0, -.24, 0)], (.085, .095), CYAN2, 16, .5), ball((0, -.235, 0), (.075, .03, .075), mix(CYAN, PALE, on), 16, .4, .3 + 4 * on), box((0, -.02, .16), (.10, .06, .045), BUTTER, .5, .2 + 5 * on)] + [tube([(0, 0, -.12), (.32 * np.cos(a), .32 * np.sin(a), -1.35)], .016, INK, 6, .4) for a in (.4, 2.5, 4.6)])
def chair4(): return join([box((0, 0, .46), (.24, .24, .035), MAG, .7, D=(1, 0, 0), sub=3), box((0, .24, .78), (.24, .03, .26), MAG, .7, sub=3)] + [tube([(x, y, .45), (x * 1.1, y * 1.1, 0)], .016, PALE, 6, .4) for x in (-.2, .2) for y in (-.2, .2)])
def ticket(): return join([box((0, 0, 0), (.055, .004, .075), PALE, .4, .15), box((.004, -.006, 0), (.009, .002, .045), MAG, .25, .5), box((.004, -.006, -.042), (.026, .002, .007), MAG, .25, .5), box((-.008, -.006, .034), (.013, .002, .007), MAG, .25, .5)])


# ---- sung words, as painted letters ----------------------------------------------------------------------------------------
_W = {}
def word(txt, C=rgb('#ffffff'), back=INK):
    """A word as a solid thing, 1 high, its middle at 0, read from -y; an ink shadow stands behind it. -> mesh, width"""
    if (txt, tuple(C)) in _W: return _W[txt, tuple(C)]
    import os
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import gaussian_filter
    from skimage.measure import marching_cubes
    n = 46; f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'Inter-Bold.otf'), n); x0, y0, x1, y1 = f.getbbox(txt); a, d = f.getmetrics(); W = x1 - x0 + 16; H = a + d + 16; im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).text((8 - x0, 8), txt, font=f, fill=255); m = np.asarray(im, 'f4') / 255; o = []
    for g, y, col, e in ((m, 0., C, .95), (np.clip(gaussian_filter(m, 3.4) * 9, 0, 1), .13, back, 0.)):
        v = np.zeros((W, 7, H), 'f4'); v[:, 2:5] = gaussian_filter(g, .6)[::-1].T[:, None]; V, F, _, _ = marching_cubes(v, .5); V = (V - [W / 2, 3, H * .47]) / n; V[:, 1] = V[:, 1] * .8 + y; o.append(Mesh(V, F[:, ::-1], col, (1, 0, .15), .20, e))
    r = _W[txt, tuple(C)] = (join(o), (x1 - x0) / n); return r
