"""Pixel world: a tennis court. Two players (or four) rally, and every shot is struck on a hit from the song (the kick
and the snare, a third of a second apart at least); the ball bounces on the far side between hits, its shadow runs
along the court, and a little crowd watches from the bench.

Each seed builds its own court (2026-11-29: the same clay court from the same corner every time read as a rerun):
the surface (clay, grass, a blue hard court, or an indoor hall), the players' kit, the crowd, and the rally itself
(baseline, cross-court, serve-and-volley, or doubles). The engine adds the camera's corner and zoom."""
import math
import numpy as np
from vox import *

NAME, PLACE = 'MATCH POINT', 'a tennis court, every shot on the beat'
NX, NY, NZ = 64, 44, 20
OX, OY = 115, 182
FOCUS = [(31, 22, 4), (9, 22, 3), (54, 22, 3)]
CLAY_Z = 1                            # the playing surface (whatever it is made of)
AX, BX = 7.5, 55.5                    # where the two players stand (baselines)
NETX = 31
LOOK = {}                             # this seed's court, set by the engine through vary() before build

# surface: (court colour, surround colour, line colour, material, texture)
SURFACES = {'clay': ((184, 98, 66), (184, 98, 66), (236, 232, 222), CLAY, 9),
            'grass': ((92, 150, 70), (78, 132, 62), (240, 242, 236), GRASS, 7),
            'hard': ((50, 96, 158), (64, 128, 92), (240, 240, 240), CLAY, 4),
            'indoor': ((44, 86, 150), (150, 110, 70), (236, 236, 236), WOOD, 4)}
KITS = [((196, 70, 60), (230, 230, 230)), ((235, 235, 235), (40, 40, 52)), ((60, 110, 200), (236, 236, 236)),
        ((240, 200, 60), (40, 40, 52)), ((60, 160, 110), (236, 236, 236)), ((30, 30, 36), (230, 230, 230)),
        ((236, 120, 170), (236, 236, 236))]
RALLIES = ['baseline', 'crosscourt', 'volley', 'doubles']


def vary(pick):
    """This seed's court: pick(name, options) is the engine's per-seed draw."""
    look = dict(surface=pick('court_surface', sorted(SURFACES)), rally=pick('court_rally', RALLIES),
                kit=pick('court_kit', [str(k) for k in range(len(KITS))]), crowd=pick('court_crowd', ['2', '4', '6']))
    look['indoor'] = look['surface'] == 'indoor'
    return look


def build(rng):
    surf = LOOK.get('surface', 'clay'); top, around, L, mat, tex = SURFACES[surf]; indoor = surf == 'indoor'
    w = World(NX, NY, NZ, seed=int(rng.integers(1 << 30)))
    X, Y, Z = w.grid()
    w.put(Z == 0, DIRT, (104, 80, 58) if not indoor else (70, 60, 56), 8)
    w.put((Z == 1), GRASS if not indoor else WOOD, (66, 112, 58) if not indoor else (120, 88, 58), 12 if not indoor else 6)
    surround = (X >= 4) & (X < 60) & (Y >= 4) & (Y < 40) & (Z == CLAY_Z)
    w.put(surround, mat, around, tex)
    if surf == 'grass':                                                        # mown stripes
        w.put(surround & ((X // 4) % 2 == 0), GRASS, tuple(c * 0.9 for c in around), tex)
    inside = (X >= 8) & (X <= 55) & (Y >= 8) & (Y <= 35) & (Z == CLAY_Z)
    if top != around: w.put(inside, mat, top, tex)
    def line(m): w.put(m & (Z == CLAY_Z), LINE, L, 4)
    line(((X == 8) | (X == 55)) & (Y >= 8) & (Y <= 35))
    line(((Y == 8) | (Y == 35) | (Y == 12) | (Y == 31)) & (X >= 8) & (X <= 55))
    line(((X == 18) | (X == 45)) & (Y >= 12) & (Y <= 31))
    line((Y == 21) & (X >= 18) & (X <= 45))
    # the net, its white band and posts
    w.put((X == NETX) & (Y >= 6) & (Y <= 37) & (Z >= 2) & (Z <= 3) & ((Y + Z) % 2 == 0), NET, (40, 40, 48), 4)
    w.put((X == NETX) & (Y >= 6) & (Y <= 37) & (Z == 4), LINE, (240, 240, 236), 3)
    w.put((X == NETX) & ((Y == 5) | (Y == 38)) & (Z >= 2) & (Z <= 4), WOOD, (60, 60, 66), 4)
    if indoor:
        # a hall, cut open: two tall walls at the back with a band of windows and banners, lamps along the top
        back = ((X <= 2) & (Y <= 43)) | ((Y <= 2) & (X <= 63))
        w.put(back & (Z >= 2) & (Z <= 15), STONE, (196, 196, 204), 5)
        w.put(back & (Z >= 2) & (Z <= 4), DARK, (36, 70, 128), 4)              # the dark kickboard round the floor
        for k in range(6, 60, 9):
            w.box(k, k + 5, 0, 3, 9, 13, DARK, (250, 232, 180), 4)              # high windows, lit
        for k in range(6, 40, 9):
            w.box(0, 3, k, k + 5, 9, 13, DARK, (250, 232, 180), 4)
        w.box(14, 26, 2, 3, 5, 8, DARK, [(200, 60, 60), (60, 110, 200), (240, 200, 60)][int(rng.integers(3))], 4)   # a banner
        w.put(back & (Z == 15), FENCE, (120, 126, 136), 3)
        for k in range(8, 60, 12):
            w.box(k, k + 2, 3, 4, 15, 16, SPLASH, (255, 244, 200), 2)          # lamps
    else:
        # chain-link fence round the court, with a solid top rail and posts every eight
        ring = ((X == 2) | (X == 61)) & (Y >= 2) & (Y <= 41) | ((Y == 2) | (Y == 41)) & (X >= 2) & (X <= 61)
        front = ((X == 61) | (Y == 41)) & ring                                 # the near sides stay low so the court shows
        tall = np.where(front, 3, 9)
        mesh = ring & (Z >= 2) & (Z <= tall) & (((X + Y + Z) % 2) == 0)
        fence = (96, 102, 112) if surf != 'grass' else (52, 84, 60)
        w.put(mesh, FENCE, fence, 6)
        w.put(ring & (Z == tall + 1), FENCE, tuple(c + 24 for c in fence), 4)
        w.put(ring & (Z >= 2) & (Z <= tall + 1) & (((X % 8) == 2) & ((Y == 2) | (Y == 41)) | ((Y % 8) == 2) & ((X == 2) | (X == 61))), FENCE, (130, 134, 142), 4)
    # the umpire's chair and a bench by the net
    w.box(30, 33, 39, 40, 2, 5, WOOD, (112, 82, 54), 6); w.box(30, 33, 38, 40, 5, 6, WOOD, (128, 94, 62), 6)
    w.box(36, 44, 38, 39, 2, 3, WOOD, (120, 88, 58), 6); w.box(36, 44, 39, 40, 3, 4, WOOD, (104, 76, 50), 6)
    w.box(20, 23, 38, 40, 2, 3, DARK, (70, 120, 160), 6)                       # a cooler of balls
    if not indoor:
        # hedges and trees outside the fence, placed per seed
        w.put(((X <= 1) | (X >= 62) | (Y <= 1) | (Y >= 42)) & (Z >= 2) & (Z <= 3) & ((X * 7 + Y * 3) % 5 != 0), LEAF, (64, 110, 56), 16)
        spots = [(4, 4), (58, 3), (60, 40), (3, 41), (20, 2), (44, 2), (2, 22)]
        for k in rng.choice(len(spots), int(rng.integers(2, 6)), replace=False):
            tx, ty = spots[int(k)]
            w.tree(tx, ty, 2, r=float(rng.uniform(2.6, 3.6)), trunk=int(rng.integers(2, 5)))
    w.shadows()
    return w

def setup(E, rng):
    """The rally: one shot on each kick or snare at least 0.42 s after the last; the sides take turns. Who strikes it,
    and from where, is the seed's rally: baseline (both at the back), crosscourt (corner to corner), volley (the far
    player comes in to the net after the serve) or doubles (each side's back player and net player take turns)."""
    cand = sorted(set(int(f) for f in list(E['kicks']) + list(E['snares'])))
    hits = []
    for f in cand:
        if not hits or f - hits[-1] >= 13: hits.append(f)
    if len(hits) < 4: hits = [int(round(f)) for _, f in E['beats'] if f >= 0][::2]
    rally = LOOK.get('rally', 'baseline')
    kit = KITS[int(LOOK.get('kit', 0)) % len(KITS)]; other = KITS[(int(LOOK.get('kit', 0)) + 3) % len(KITS)]
    # players: (side, home x, home y, shirt, legs)
    P = [(0, AX, 22.0) + kit, (1, BX, 22.0) + other]
    if rally == 'doubles': P += [(0, 24.0, 15.0) + kit, (1, 38.0, 29.0) + other]
    shots = []
    for k, f in enumerate(hits):
        side = k % 2; n = k // 2
        if rally == 'crosscourt': y = (12.5 if (k // 2) % 2 == 0 else 31.5) + float(rng.uniform(-1.5, 1.5))
        else: y = float(rng.uniform(11, 32))
        who, x = side, (AX if side == 0 else BX)
        if rally == 'volley' and side == 1 and k > 1: x = 40.0 + float(rng.uniform(-1, 2))     # in at the net after the serve
        if rally == 'doubles' and n % 2 == 1: who, x = side + 2, (24.0 if side == 0 else 38.0)
        shots.append((f, who, y, x))
    E['players'] = P; E['shots'] = shots
    E['crowd'] = [(36 + 2 * k, 39, (int(rng.integers(60, 230)), int(rng.integers(60, 230)), int(rng.integers(60, 230))))
                  for k in range(int(LOOK.get('crowd', 4)))]

def player_at(E, who, i):
    """Where a player is at frame i: running between their own shots, eased; at home before the first."""
    own = [(f, x, y) for f, w, y, x in E['shots'] if w == who]
    home = E['players'][who]
    if not own: return home[1], home[2]
    if i <= own[0][0]: return own[0][1], own[0][2]
    for (f0, x0, y0), (f1, x1, y1) in zip(own, own[1:]):
        if f0 <= i < f1:
            u = (i - f0) / (f1 - f0); u = u * u * (3 - 2 * u); return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
    return own[-1][1], own[-1][2]

def ball(E, i):
    """Where the ball is: flying from the last shot to the next one, bouncing once on the receiver's side (a volley at
    the net is taken in the air)."""
    S = E['shots']; P = E['players']
    for (f0, w0, y0, x0), (f1, w1, y1, x1) in zip(S, S[1:]):
        if f0 <= i < f1:
            u = (i - f0) / (f1 - f0)
            xa = x0 + (1.5 if P[w0][0] == 0 else -1.5); xb = x1 + (1.5 if P[w1][0] == 0 else -1.5)
            x = xa + (xb - xa) * u; y = y0 + (y1 - y0) * u
            if abs(x1 - NETX) < 12: z = CLAY_Z + 2.4 + 4.0 * u * (1 - u)          # into a volley: no bounce
            else:
                ub = 0.68                                                      # the bounce, on the receiver's side
                if u < ub: v = u / ub; z = CLAY_Z + 1 + 1.4 * (1 - v) + 7.0 * v * (1 - v)
                else: v = (u - ub) / (1 - ub); z = CLAY_Z + 1 + 1.4 * v + 5.0 * v * (1 - v)
            return x, y, z, (f0, i - f0)
    return None

def dynamic(cv, i, E):
    kick = float(E['kick'][i])
    for who, (side, _, _, shirt, legs) in enumerate(E['players']):
        x, y = player_at(E, who, i)
        xs, ys, zs, cs = person(x, y, CLAY_Z + 1, shirt, 0.0, legs=legs)
        cv.draw(xs, ys, zs, cs, PERSON)
        last = max((f for f, w, _, _ in E['shots'] if w == who and f <= i), default=-99)
        sw = i - last
        if 0 <= sw < 6:                                                    # the racket swings through on the shot
            rx = x + (1 if side == 0 else -1); ry = y + (1.2 - 0.4 * sw)
            cv.draw([rx], [ry], [CLAY_Z + 2], [[40, 40, 44]], PERSON)
            if sw < 3: cv.draw([rx + (0.6 if side == 0 else -0.6)], [ry], [CLAY_Z + 3], [[255, 250, 210]], SPLASH, faces=(1,))
        cv.shadow_at(x, y, CLAY_Z + 2, CLAY_Z, size=1)
    for (cx, cy, shirt) in E['crowd']:
        xs, ys, zs, cs = person(cx, cy, 4, shirt, 0.5 * kick)
        cv.draw(xs, ys, zs, cs, PERSON)
    b = ball(E, i)
    if b:
        x, y, z, _ = b
        cv.shadow_at(x, y, z, CLAY_Z, size=0, strength=0.5)
        cv.draw([x], [y], [z], [[226, 232, 80]], BALL)
    return dict(shots=sum(1 for f, _, _, _ in E['shots'] if f <= i))

def stats(i, E, info, voxels):
    return 'voxels %s   rally %d shots   kicks %d' % (format(voxels, ','), info['shots'], int((E['kicks'] <= i).sum()))

WEATHER = ('clear', 'rain')        # snow would hide the court's surface, which is the picture
FILE = 'court.py'
CODE = '''def world():
    # a SURFACE court, drawn block by block
    w = World(64, 44, 20)
    w.put(z == 1, SURFACE)
    for line in baselines + sidelines + service_lines:
        w.put(line, LINE)
    w.net(x=31, height=4)
    w.fence(mesh=lambda x, y, z: (x + y + z) % 2 == 0)
    return w.shadows(sun=(1.5, 0.45))

def rally(song):
    # one shot on every kick or snare, at least 0.42 s apart
    shots = thin(kicks(song) + snares(song), gap=0.42)
    return [(t, k % 2) for k, t in enumerate(shots)]   # RALLY

def ball(t):
    a, b = shot_before(t), shot_after(t)
    u = (t - a.t) / (b.t - a.t)
    if u < 0.68:                          # over the net
        return lerp(a.pos, bounce, u / 0.68), arc(u / 0.68, 7)
    return lerp(bounce, b.pos, (u - 0.68) / 0.32), arc(u, 5)

def frame(i):
    hop = 2 * kick(i)
    players.run_to(ball(i + lead))
    sparks(tops, snare(i))
    return draw_iso(world, players, ball(i), hop)
'''


def code():
    """The code panel, saying which court this one is."""
    surf = LOOK.get('surface', 'clay'); rally = LOOK.get('rally', 'baseline')
    mat = {'clay': 'CLAY', 'grass': 'GRASS', 'hard': 'ACRYLIC', 'indoor': 'MAPLE'}[surf]
    return CODE.replace('a SURFACE court', 'an indoor court' if surf == 'indoor' else 'a %s court' % surf) \
               .replace('SURFACE)', mat + ')').replace('# RALLY', '# %s rally' % rally)
