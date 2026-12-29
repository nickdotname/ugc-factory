"""What stands on the record at each moment: the song as a row of glossy blocks, one for each 16th of the piece that is left. Up to 9 cuts a block's four colours are how loud drums, bass,
the other instruments and the voice are in that 16th (the four stems, in dB); from 10 on its height is the record's own wave; from 16 on there is one block for each sample."""
import numpy as np
from inside import story as S
L, W_, C, CW = 2.75, .84, 16, 32
sm = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0., 1.)); mix = lambda a, b, k: a + (b - a) * k
unit = lambda v: np.asarray(v, float) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.; return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
STEMS = [lin(c) for c in ('#ff3d2e', '#7a2cff', '#ffb800', '#fff1dc')]                     # drums, bass, the rest, the voice
# a colour of the world and one for the wave in it, for every scale
WORLD = [('#ff8a5c', '#ffffff'), ('#f7b32b', 0), ('#8bcf3f', 0), ('#23b8a0', 0), ('#2f9bff', 0), ('#5a6bff', 0), ('#a35bff', 0), ('#ff5fa8', 0), ('#ff6a4d', 0), ('#ffa62e', 0), ('#19a974', '#ffe45c'), ('#1287c9', '#ff7a3d'), ('#4a45d6', '#ffd23d'), ('#8a35c9', '#5df2c2'), ('#d62f7f', '#ffe9a8'), ('#e8503a', '#7fe3ff'), ('#d98a00', '#6a3dff'), ('#3f9a3a', '#ff8fc7'), ('#0f8f95', '#ffcf4a'), ('#2a5fc4', '#ff6d5a'), ('#3a3f78', '#fff1dc'), ('#23263f', '#fff1dc')]
_D = {}


def data(n):
    """-> heights (columns, 4 colours), how much of the row each column is, wave or stems"""
    if n in _D: return _D[n]
    a, P = S.begin(n), S.size(n)
    if n <= 9:
        out = []
        for name in ('Drums', 'Bass', 'Other', 'Vocals'): y = _pcm(name); i = ((a + P * np.arange(C + 1) / C) * S.SR).astype(int); c = np.concatenate([[0], np.cumsum(y ** 2)]); out.append(np.sqrt((c[i[1:]] - c[i[:-1]]) / np.maximum(1, i[1:] - i[:-1])))
        d = 20 * np.log10(np.stack(out, 1) + 1e-6); h = np.clip((d + 46) / 38, 0, 1) ** 1.35 * [.52, .46, .40, .44] + .012; r = (h, np.ones(C) / C, False)
    else:
        y = _pcm('master'); k = S.samples(n); i0 = a * S.CD
        if k > CW: x = i0 + k * (np.arange(CW) + .5) / CW; v = np.interp(x, np.arange(len(y)), y); w = np.ones(CW) / CW
        else: m = max(1, int(np.floor(k + .02))) if n >= 19 else int(np.ceil(k - .05)); v = y[int(np.ceil(i0)):][:m]; w = np.minimum(1, np.maximum(0, k - np.arange(m))); w = np.ones(m) if n >= 19 else w; w = w / w.sum()
        g = np.abs(_pcm('master')[int(S.begin(10) * S.CD):][:1181]).max(); q = v / max(np.abs(v).max(), .25 * g) if len(v) > 2 else np.array([.55, -.15])[:len(v)] * 1.; h = np.zeros((len(v), 4)); h[:, 0] = .78 + .62 * q; r = (h, w, True)
    _D[n] = r; return r


_P = {}
def _pcm(name):
    if name not in _P: _P[name] = S.pcm('master.ogg' if name == 'master' else 'stems/%s.ogg' % name, S.START, S.WHOLE + .1, S.CD if name == 'master' else S.SR, 1)[:, 0]
    return _P[name]


def quat(ax, a): ax = unit(np.asarray(ax, float)); return np.array([*(ax * np.sin(a / 2)), np.cos(a / 2)])
def qmul(a, b): v = a[3] * b[:3] + b[3] * a[:3] + np.cross(a[:3], b[:3]); return np.array([*v, a[3] * b[3] - a[:3] @ b[:3]])
def turn(q, v): return v + 2 * np.cross(q[:3], np.cross(q[:3], v) + q[3] * v)


def row(n, x0, x1, t, phase=None, part=None, grow=1., split=0., old=None):
    """blocks of piece n standing between x0 and x1: rows of centre 3, half 3, quaternion 4, colour 3, glow"""
    h, w, wave = data(n); sz = {19: .74, 20: .42}.get(n, 1.); x0, x1 = (x0 + x1) / 2 - (x1 - x0) / 2 * sz, (x0 + x1) / 2 + (x1 - x0) / 2 * sz; e = x0 + (x1 - x0) * np.concatenate([[0], np.cumsum(w)]); out = []; c2 = lin(WORLD[min(n, 21)][1]) if wave else None; m = len(w)
    for i in range(m):
        a, b = e[i], e[i + 1]; g = min(.09 * (b - a), .05); hh = h[i] if old is None else mix(old[i], h[i], split); u = (i + .5) / m; lift = 0.; glow = 0.
        if phase is not None: d = (phase - u) * m; k = np.exp(-max(d, 0) / 2.2) if d > -.6 else 0.; lift = .11 * k; glow = .55 * k
        z = .0
        if wave: H = max(hh[0] * grow, .06); col = mix(c2, np.ones(3), .35 * (hh[0] - .78)) * (1 - .22 * (hh[0] < .78) * (.78 - hh[0]) / .62); out.append([(a + b) / 2, 0, H / 2 + lift, (b - a) / 2 - g / 2, W_ / 2, H / 2, 0, 0, 0, 1, *np.clip(col, 0, 1), glow])
        else:
            for j in range(4):
                H = max(hh[j] * grow, .012); out.append([(a + b) / 2, 0, z + H / 2 + lift * (1 + .25 * j), (b - a) / 2 - g / 2, W_ / 2, H / 2, 0, 0, 0, 1, *STEMS[j], glow]); z += H
    return np.array(out)


def move(I, q, p, c=(0, 0, 0)):
    """turn a group about c and carry it by p"""
    I = I.copy()
    for r in I: r[:3] = turn(q, r[:3] - c) + c + p; r[6:10] = qmul(q, r[6:10])
    return I


def knife(t):
    """-> place of the edge's middle, turn"""
    if t > S.SLAM - 2.2 * S.BEAT:                               # laid down like the arm of a record player: its point in the groove
        k = sm(S.SLAM - 2.2 * S.BEAT, S.SLAM - 1.25 * S.BEAT, t); w = .012 * np.sin((t - S.SLAM) * 14) * (t > S.SLAM); up = sm(S.DUR - .55, S.DUR - .05, t); p = mix(mix(UP, REST, k), UP, up); q = _slerp(_slerp(Q0, QREST, k), Q0, up); return p + [0, 0, w], q
    d = S.CUT - t; f = d[d >= 0].min() if (d >= 0).any() else 9.; b = (-d[d < 0]).min() if (d < 0).any() else 9.; z = min(TOPZ * sm(0, .11, f) if f < .4 else TOPZ, 9); z2 = TOPZ * sm(.07, .30, b); z = min(z, z2) if b < .32 else z; ant = .22 * np.exp(-((f - .17) / .06) ** 2); return np.array([0, -.10, .02 + z + ant]), quat((1, 0, 0), -.10 * z / TOPZ)


TOPZ = 1.48; UP = np.array([0, -.10, .02 + TOPZ]); Q0 = quat((1, 0, 0), -.10); QREST = qmul(quat((0, 0, 1), .98), quat((1, 0, 0), -.25)); REST = np.array([.05 + 1.5 * .83, -1.62 - 1.5 * .557, .12])
def _slerp(a, b, k):
    d = a @ b; b = b if d > 0 else -b; d = min(abs(d), 1.); w = np.arccos(d); return a if w < 1e-4 else (np.sin((1 - k) * w) * a + np.sin(k * w) * b) / np.sin(w)


def scene(t):
    n = S.level(t); out = []; tc = S.CUT[n - 1] if n else -9.; u = t - tc; world = mix(lin(WORLD[max(n - 1, 0)][0]), lin(WORLD[n][0]), sm(.05, .28, u)); spin = .5 * t
    if t < S.SLAM - .52:
        ph = ((t - tc) % S.size(n)) / S.size(n) if n <= 9 else None; right = n in S.RIGHT
        if n == 0: out.append(row(0, -L / 2, L / 2, t, ph))
        else:
            z = sm(.10, .42, u); s = 1 if right else -1; g = .07 * (1 - sm(.10, .3, u)); a, b = (0, L / 2) if right else (-L / 2, 0); x0, x1 = mix(a, -L / 2, z) + s * g * (z < 1), mix(b, L / 2, z) + s * g * (z < 1)
            if n < 21:
                po, wo, wv = data(n - 1); ps = data(n); same = len(ps[1]) == len(wo) and len(wo) % 2 == 0 and wv == ps[2]; old = np.repeat(po[len(wo) // 2:] if right else po[:len(wo) // 2], 2, 0) if same else None; r = row(n, x0, x1, t, ph if u > .02 else None, split=sm(.15, .42, u), old=old)
                if n >= 10: r[:, 2] += .035 * np.sin(np.arange(len(r)) * 1.3 - t * 40) * np.exp(-u * 2); r[:, 13] += .10
                out.append(r)
            if u < .75:                                         # the half that is not wanted
                h = row(n - 1, -L / 2, L / 2, t); keep = h[:, 0] < 0 if right else h[:, 0] > 0
                if n >= 20: keep = np.ones(len(h), bool) if n == 21 else h[:, 0] > 0
                h = h[keep]; v = max(0, u - .02); q = quat((.35, 1, .1 * s), -s * 5.2 * v); out.append(move(h, q, np.array([-s * (.07 + 4.6 * v), -2.4 * v, 3.4 * v - 7.5 * v * v]), h[:, :3].mean(0) if len(h) else (0, 0, 0)))
    else:                                                       # the needle is down: everything comes back, whole on the first beat, and the row plays
        v = t - S.SLAM; world = _music(t) if v >= 0 else world; r = row(0, -L / 2, L / 2, t, None); m = len(r); ph = v / S.WHOLE; col = np.repeat(np.arange(C), 4); rg = np.random.default_rng(2).random((m, 6)); k = np.clip((v + .52 - .16 * rg[:, 0]) / .36, 0, 1) ** 1.6; live = _live(max(v, 0))
        far = np.stack([(rg[:, 1] - .5) * 9, (rg[:, 2] - .3) * 8, 1 + 5 * rg[:, 3]], 1)
        z = np.zeros(C)
        for i in range(m):
            j = i % 4; c = col[i]; H = r[i, 5] * 2 * (.40 + 1.15 * live[j] * (1 - .45 * abs(np.sin(c * 1.7 + j * 2 + v * 3)))) ; r[i, 5] = H / 2; r[i, 2] = z[c] + H / 2; z[c] += H
            r[i, :3] = mix(far[i], r[i, :3], k[i]) + [0, 0, 1.2 * np.sin(np.pi * k[i]) * (k[i] < 1)]
            if k[i] < 1: r[i, 6:10] = quat(rg[i, 3:6] - .5, (1 - k[i]) * 7)
        out.append(r); spin = .5 * S.SLAM + (3.49 if v > 0 else .5) * v
        o = sm(S.DUR - .5, S.DUR - .04, t)
        if o > 0: b = row(0, -L / 2, L / 2, t); r[:, 2] = mix(r[:, 2], b[:, 2], o); r[:, 5] = mix(r[:, 5], b[:, 5], o); world = mix(world, lin(WORLD[0][0]), o)
    I = np.concatenate(out) if out else np.zeros((0, 14)); return I, world, spin, knife(t)


_LV = None
def _live(v):
    """how loud each stem is right now, 0..1"""
    global _LV
    if _LV is None: _LV = []
    if not _LV:
        for name in ('Drums', 'Bass', 'Other', 'Vocals'): y = _pcm(name); e = np.sqrt(np.convolve(y ** 2, np.ones(2400) / 2400, 'same'))[::400]; _LV.append(e / np.percentile(e, 95))
    return [float(np.clip(np.interp(v * 120, np.arange(len(e)), e), 0, 1.1)) for e in _LV]
MUSICAL = ['#ff5a3c', '#ffb000', '#1fb58f', '#2f8dff', '#c43cff']
def _music(t): b = (t - S.SLAM) / S.BEAT / 4; i = int(b) % 5; return mix(lin(MUSICAL[(i - 1) % 5 if b >= 1 else 0]), lin(MUSICAL[i]), sm(0, .18, (b % 1) * 4 * S.BEAT))


def camera(t):
    """eye, at, angle: three quarters from above; it leans in as the pieces get small, and goes round in the music"""
    n = S.level(t); tc = S.CUT[n - 1] if n else 0.; k = np.exp(-max(0, t - tc) / .07) * (n > 0) * (t < S.SLAM); az = -.72 + .10 * np.sin(t * .35); d = 9.7; el = .47; z = 1.02
    if t >= S.SLAM: v = t - S.SLAM; o = sm(S.DUR - .8, S.DUR, t); az = mix(az, -.62 + .30 * np.sin(v * .75), sm(0, 1.2, v)) ; az = mix(az, -.72, o); el = mix(.47, .47 + .16 * np.sin(v * .9), 1 - o); b = np.exp(-((v % S.BEAT) / .09)); d = 9.7 - .5 * sm(0, .5, v) * (1 - o) - .16 * b * (1 - o); z = mix(1.02, 1.10, sm(0, .5, v) * (1 - o))
    elif t > S.SLAM - 2.4 * S.BEAT: d = mix(9.7, 9.0, sm(S.SLAM - 2.4 * S.BEAT, S.SLAM - .3, t))
    if t < 1e-6: az = -.72
    at = np.array([.05, 0, z + .03 * k]); return at + d * np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]), at, 33. - .5 * k
