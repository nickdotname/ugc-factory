"""What every shot has: a camera, the song's beat, a narrator's mouth, dressed people."""
import math
import bpy
from kit import *
from sets import *
import cues


class Shot:
    def __init__(s, plan, beat, a, z):
        s.p, s.b, s.a, s.z, s.per = plan, beat, a, z, plan['per']; c = bpy.data.cameras.new('cam'); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 24; c.clip_end = 400; c.dof.use_dof = True; s.c = c; s.co = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(s.co); bpy.context.scene.camera = s.co; s.build()
    def draw(s, t, i):
        s.i = min(i, s.p['n'] - 1); s.t = t; s.u = (t - s.a) / max(.01, s.z - s.a); s.k = s.p['kick'][s.i]; s.mid = s.p['mid'][s.i]; s.m = s.p['mouth'][s.i]; s.beat = t / s.per; s.frame(t - s.a, s.u)
    def said(s, w, d=.5): return cues.said(s.p, s.b['shot'], w, d)
    def cam(s, eye, to, lens=30, focus=None, f=2.0, roll=0.0, shake=0.0):
        t = s.t; e = np.array(eye, float) + shake * .05 * np.array([math.sin(t * 61), math.sin(t * 47 + 1), math.sin(t * 53 + 2)]) + .012 * np.array([math.sin(t * 1.7), 0, math.sin(t * 2.3)]); o = np.array(to, float); s.c.lens = lens; s.c.dof.focus_distance = max(.2, float(np.linalg.norm(np.array(focus if focus is not None else to, float) - e))); s.c.dof.aperture_fstop = f; at(s.co, T(*e) @ frame_to(e - o) @ R('z', roll))
    def nod(s, amp=1.0, ph=0.0): b = s.beat + ph; return amp * math.exp(-(b % 1) / .30)
    def blink(s, seed=0.0): x = (s.t * .43 + seed) % 1.0; return 0.0 if x < .035 else 1.0
    def talk(s, wide=.7, smile=.6): return (min(1, s.m * 1.05) * .85, wide * (1 - .3 * math.sin(s.t * 13) ** 2), smile)


SK = dict(olive='#c98d62', deep='#8a5535', fair='#cf9a76', tan='#b97a50', brown='#9c6240', dark='#6b4028')
BRONZE, GOLD, TEAL, CREAM, RUST, OCHRE = '#c98b3e', '#f0c060', '#17808a', '#eadfc6', '#b3402a', '#d99a35'


def captain(**k):
    return Toy(**dict(dict(skin=SK['olive'], eye='#7a5220', brow='#2a1a10', browk=.04, nose=1.12, torso=linen(CREAM, '#1c7f86', '#d8a24a'), head=[helmet(BRONZE, GOLD, TEAL)], jaw=[beard('#2b1a10'), moustache('#2b1a10')], legs=dict(metal=BRONZE), cuff=BRONZE, cape='#17707c'), **k))
def greek(skin='tan', hair='#1d110c', bearded=True, plume=None, eye='#4a2c14'):
    return Toy(skin=SK[skin], eye=eye, brow=hair, torso=linen(CREAM, '#1c7f86', '#d8a24a'), head=[helmet(BRONZE, GOLD, plume)], jaw=[beard(hair, .17, .9)] if bearded else [], legs=dict(metal=BRONZE), cuff=BRONZE)
def trojan(skin='brown', hair='#24140c', col=RUST, style='curls', bearded=False, woman=False, phones=False, eye='#3b2413', nose=.95):
    return Toy(skin=SK[skin], eye=eye, brow=hair, nose=nose, torso=robe(col, GOLD) if woman else tunic(col, CREAM), head=[hair_cap(hair, style)] + ([headphones(GOLD)] if phones else []), jaw=[beard(hair, .15, .85)] if bearded else [], legs=None if woman else {}, cuff=BRONZE if not woman else None)
def dylan(): return Toy(skin=SK['fair'], eye='#5a3416', torso=tunic(RUST, CREAM), head=[party_hat('#c8202a')], legs={}, nose=.95)
def nick(): return Toy(skin=SK['fair'], eye='#4a6a80', torso=tunic('#2f5fa8', CREAM), head=[party_hat('#2358b8')], legs={}, nose=1.0)


def greeks():
    out = []
    for skin, hair, pl in (('olive', '#2b1a10', TEAL), ('tan', '#5a3a1c', None), ('brown', '#1a0f0a', '#efe3c4'), ('fair', '#7a4a20', TEAL)): out.append(extra(SK[skin], linen(CREAM, '#1c7f86', '#d8a24a', belt=False), [helmet(BRONZE, GOLD, pl)], [beard(hair, .15)] if hair != '#7a4a20' else []))
    return out
def trojans():
    out = []
    for skin, hair, col, st, w in (('brown', '#1a0f0a', RUST, 'curls', 0), ('olive', '#2b1a10', OCHRE, 'braid', 1), ('dark', '#120a08', '#c9582e', 'curls', 0), ('tan', '#5a2a14', '#8e2f3a', 'braid', 1), ('fair', '#6b3f1c', '#d9c08a', 'curls', 0), ('deep', '#170d09', '#e0b050', 'curls', 1)): out.append(extra(SK[skin], robe(col, GOLD) if w else tunic(col, CREAM), [hair_cap(hair, st)], legs=not w))
    return out


def ring_spots(n, cx, cy, r0, r1, a0=0, a1=TAU, seed=1, gap=.95, avoid=()):
    """Places for a crowd in a ring, no two closer than `gap`."""
    r = np.random.default_rng(seed); out = []
    for _ in range(n * 30):
        a, q = r.uniform(a0, a1), math.sqrt(r.uniform(r0 ** 2, r1 ** 2)); x, y = cx + q * math.cos(a), cy + q * math.sin(a)
        if all((x - u) ** 2 + (y - v) ** 2 > gap ** 2 for u, v, _z in out) and not any(ax0 < x < ax1 and ay0 < y < ay1 for ax0, ax1, ay0, ay1 in avoid): out.append((x, y, 0))
        if len(out) >= n: break
    return out
def box_spots(n, x0, x1, y0, y1, seed=1, gap=.95, z=0.0, avoid=()):
    r = np.random.default_rng(seed); out = []
    for _ in range(n * 40):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if all((x - u) ** 2 + (y - v) ** 2 > gap ** 2 for u, v, _z in out) and not any(ax0 < x < ax1 and ay0 < y < ay1 for ax0, ax1, ay0, ay1 in avoid): out.append((x, y, z))
        if len(out) >= n: break
    return out


class Beams:
    """Searchlights standing on places, swinging with the song."""
    def __init__(s, spots, cols, length=26, r1=2.2, name='beam'):
        s.p = []
        for i, q in enumerate(spots): n = '%s:%d' % (name, i % len(cols)); s.p.append((beam(n, cols[i % len(cols)], .16, r1, length), q, i, n))
    def frame(s, beat, k, on=1.0, swing=.35, aim=0.0):
        for o, q, i, n in s.p: a = swing * math.sin(beat * math.pi / 4 + i * 1.7); level(n, on * (.35 + .75 * k)); at(o, T(*q) @ R('y', a + aim * (1 if i % 2 else -1)) @ R('x', .18 * math.sin(beat * math.pi / 8 + i)))


DUSK = [(-1, '#c98a4a'), (-.02, '#ffd08a'), (.07, '#ffab62'), (.20, '#e07a5a'), (.36, '#5f8f98'), (.62, '#1f6f86'), (1, '#0f3f5c')]
NIGHT = [(-1, '#0c1c2c'), (-.02, '#2a6076'), (.12, '#154a62'), (.35, '#0b2c44'), (1, '#050f1e')]
DAWN = [(-1, '#d9a46a'), (-.02, '#fff0c4'), (.08, '#ffd79a'), (.22, '#f7b9a0'), (.45, '#8cc4cc'), (1, '#3f8fae')]
