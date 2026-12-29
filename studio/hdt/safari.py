"""You build an animal so tall, its brain runs out of blood: the giraffe film in a real savanna (metres, last sun of the day), the hide going see-through where the story needs it.
python safari.py --frames 0,40,90 --scale 50 --spp 16 --out DIR      python safari.py --graphics (labels and the height line as numbers for score.py: safari_gfx.json)
Times: safari.json. The set: savanna.py. The animal: giraffe_real.py, giraffe_inside.py."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from giraffe_inside import *
HERE = os.path.dirname(os.path.abspath(__file__)); GFX = '--graphics' in sys.argv; GFX and sys.argv.remove('--graphics'); A = args(); J = json.load(open(os.path.join(HERE, 'safari.json'))); D = J['drop']; END = J['frames'] / FPS; at = lambda s: D + s - J['at']
F, still = frames(A.frames); ARGV = sys.argv[1:]
def w(i, word, n=0): return [a for t, a, b in J['words'][i] if t.lower().strip('.,?!') == word][n]
P0 = [p[0][1] for p in J['words']]
C_ = dict(heart=w(0, 'so', 1) - .06, twice=w(0, 'twice') - .05, ankle=P0[1] - .06, sock=w(1, 'so') - .04, thirst=P0[2] - .06, split=w(2, 'so') - .04, flood=P0[3] - .06, valve=w(3, 'so') - .04, bones=P0[4] - .06, nerve=P0[5] - .06, tongue=P0[6] - .06, hot=P0[7] - .06, patch=w(7, 'so') - .04, night=P0[8] - .06, birth=w(8, 'it', 1) - .06, drop=P0[9] - .06, up=P0[10] - .06, song=D - .02, plate=at(57.00), show=at(59.52))
SH = [('tall', -1.)] + sorted(C_.items(), key=lambda q: q[1]); NM = [a for a, _ in SH]; kit.CUTS |= {int(math.ceil(a * FPS - 1e-6)) for _, a in SH[1:]}; LEN = {a[0]: b[1] - max(0, a[1]) for a, b in zip(SH, SH[1:] + [('', END)])}
def shot(t): k = [s for s in SH if round(t * FPS + .49) >= math.ceil(s[1] * FPS - 1e-6)][-1]; return k[0], t - max(0, k[1])
XS = ('heart', 'twice', 'ankle', 'flood', 'valve', 'bones', 'nerve'); BLANK = NM[:NM.index('patch')]; NOON = {}
REST = [LEG[k][4] for k in Rig.KEYS]; PITCH0 = 0.
def nz(t, f, s): return sum(math.sin(2 * math.pi * f * k * t + s * 7.1 + k * 2.3) / k for k in (1, 1.7, 2.9)) / 2
HEAD = lambda a=0., dx=0., dz=0., dy=0., yaw=0.: T(NH + V(dx, dy, dz)) @ R('z', yaw) @ R('y', a)
IDLE = lambda t: dict(earturn=(.25 * nz(t, .55, 1) + .5 * bump(t % 3.1, 1.0, 1.1, 1.2, 1.4), -.2 + .25 * nz(t, .5, 2) - .5 * bump(t % 4.3, 2.0, 2.1, 2.25, 2.45)), tail=.45 * nz(t, .45, 3), tailb=.15 * nz(t, .3, 4))
BLINK = lambda t, x: math.exp(-((t - x) / .055) ** 2)


# ---------- how it walks: both legs of a side almost together, the neck swinging against them
def gait(t, v=1.05, T_=1.35, stance=.64, lift=.20, k=1.):
    """-> how far the body has gone, feet over the ground (from the body's place), foot angles, body bob, neck nod."""
    st = v * T_ * stance; feet, toe = [], []
    for i, o in enumerate((.12, .62, .0, .50)):                                  # f-, f+, h-, h+
        ph = (t / T_ + o) % 1
        if ph < stance: s = ph / stance; x, z, a = st * (.5 - s), 0., max(0, (s - .80) / .20) * .55
        else: s = (ph - stance) / (1 - stance); e = s * s * (3 - 2 * s); x, z, a = st * (e - .5), lift * math.sin(math.pi * s) ** 1.2 * (1 + .25 * (i > 1)), .55 * (1 - s) ** 2 + .75 * math.sin(math.pi * s) - .25 * s * (s > .6)
        feet.append(REST[i] + V(x * k, 0, z * k)); toe.append(a * k)
    c = 2 * math.pi * t / T_; return v * t, feet, toe, .030 * math.cos(2 * c + .6) * k, .055 * math.sin(2 * c + 1.2) * k


# ---------- the grown animal
def big(t):
    n, u = shot(t); L = LEN[n]; p = dict(lids=.26 + .7 * (BLINK(t % 2.7, 1.3) if n not in ('flood', 'birth') else 0), **IDLE(t)); early = n in BLANK
    if early: p.update(horn=0., mane=.12)
    if n == 'tall':
        g = float(keys(u, [(0, .0), (.10, -.02), (.80, 1.035, 'o'), (1.10, 1.0)])); e = ss(w(0, 'brain') + .10, w(0, 'blood') + .30, t); leg = mix(.60, 1, g); lo = (1 - leg) * (1.70 - .215); wob = ring(u - .72, 2.0, 2.4) * .22; hd = NB - V(0, 0, lo) + (NH - NB) * mix(.52, 1., g) + V(wob, 0, 0); sway = .05 * math.sin(3.1 * u) * e
        p.update(body=T(0, 0, -lo) @ R('x', sway * .3), leg=leg, neckfat=mix(1.30, 1, g), head=T(hd + V(.42 * e, sway, -.62 * e * e)) @ R('y', wob * .6 + .85 * e), t0=1.05, t1=.9, i_brain=1., i_skull=1., i_netneck=1., i_nethead=1., lids=mix(.24, .80, e), cross=.55 * ss(.1, .6, e), gaze=(0, -.35 * e), w_art=mix(1, .4, e), i_art=1., i_vein=1., i_neck=1., pale=e, earup=-.5 * e)
        if t < w(0, 'its') - .14: p.update({k: 0. for k in p if k.startswith('i_')})      # nothing shows through the short neck of the first frames
    pul = lambda f=1.9: (max(0, math.sin(2 * math.pi * t * f)) ** 3, (t * f / 2) % 1); full = {'i_' + k: 1. for k in ('bones', 'bonesf', 'musclef', 'neck', 'skull', 'brain', 'lung', 'muscle', 'legs', 'netneck', 'netbody', 'netleg', 'nethead', 'art', 'vein')}
    if n in ('heart', 'twice'):
        k = .45 * back((u - .08) / .25, 2.2) * (n == 'heart') + (.55 if n == 'heart' else 1.) * back((t - w(0, 'heart') + .28) / .28, 2.4); r = ss(.05, .85, u) if n == 'twice' else 0.; lo = 1 - r; pu, wa = pul(); p.update(full); p.update(i_heart=k, pump=pu * min(1, k), pulse=pu * r + .3 * min(1, k), wave=wa, head=T(NH + V(.42 * lo, 0, -.62 * lo * lo) + V(0, 0, .03 * ring(u - .8, 3, 4) * r)) @ R('y', .85 * lo), lids=mix(.98, .05, r), w_art=mix(.45, 1.15, r), i_art=1. if n == 'twice' else .20 * min(1, k), i_musclen=0., i_musclef=0., i_bonesf=0.)
    if n in ('ankle', 'sock'):
        s = ss(0, .9, u) if n == 'ankle' else 1 - ss(.05, L * .55, u); pu, wa = pul(); up_ = mix(-.05, 1.25, ss(.05, L * .6, u)); p.update(full, i_heart=1., pump=pu, pulse=pu, wave=wa, w_legs=1 + 1.0 * s, swell=lambda X: (.032 * s * (1 + .10 * math.sin(t * 13)) * np.exp(-((X[:, 2] - .30) / .17) ** 2) - (.007 * np.exp(-((X[:, 2] - up_) / .07) ** 2) if n == 'sock' else 0)) * (X[:, 2] < 1.4))
    if n in ('thirst', 'split', 'flood', 'valve'):
        q = ss(.10, 1.05, u) if n == 'thirst' else 1.; s = back((u - .12) / .34, 1.3) if n == 'split' else float(n in ('flood', 'valve')); reach = .06 * max(0, math.sin((u - 1.05) * 13)) * (n == 'thirst') * (u > 1.05); dz = -.05 * s; body = T(0, 0, dz) @ T(-.7, 0, 1.9) @ R('y', .03 * q + .28 * s) @ T(.7, 0, -1.9)
        hd = mix(NH, V(1.98, 0, 1.52), q) + V(.75, 0, .35) * math.sin(math.pi * q) * (n == 'thirst') - V(0, 0, reach); hd = mix(hd, V(2.02, 0, .82), s); lap = .015 * math.sin(t * 9) * (n in ('flood', 'valve')); ft = [REST[i] + V(.34 * s, y * .84 * s, 0) for i, y in ((0, -1), (1, 1))] + REST[2:]; toe = [-.25 * s] * 2 + [0, 0]
        p.update(body=body, head=T(hd + V(0, 0, lap)) @ R('y', .62 * q + .16 * s), feet=ft, toe=toe, t0=1.05, t1=.75, lids=.30, tail=.6 * math.sin(t * 2.2))
        if n in ('flood', 'valve'):
            fl = ss(.05, 1.0, u) if n == 'flood' else 1 - ss(L * .25, L * .60, u); v0 = w(3, 'valves') - .12; pk = ss(w(3, 'park') - .05, w(3, 'litre') + .25, t); pu, wa = pul(); p.update(full, i_heart=1., pump=pu, pulse=pu, wave=1 - wa, w_vein=1 + .75 * fl, w_art=1 + .3 * fl, pool=1.35 * pk, i_valve=[back((t - v0 - .10 * j) / .18, 2.2) if n == 'valve' else 0 for j in range(3)], red=fl, eyes=1 + .55 * fl, cross=.30 * fl, lids=mix(.30, .0, fl), swell=lambda X: .012 * fl * (1 + .15 * math.sin(t * 14)) * ((X[:, 0] > 1.4) & (X[:, 2] > 3.45)), i_nerve=0.)
    if n == 'bones': p.update({k: full[k] for k in full if k in ('i_bones', 'i_bonesf', 'i_musclef', 'i_skull', 'i_muscle', 'i_brain')}, i_neck=[back((t - w(4, 'seven') + .02 - .085 * j) / .16, 1.8) for j in range(7)], head=HEAD(.02 * nz(t, .3, 1), yaw=-.30 * ss(w(4, 'same') - .1, w(4, 'same') + .2, t)), gaze=(-.25 * ss(w(4, 'same') - .1, w(4, 'same') + .1, t), 0))
    if n == 'nerve': a, b = w(5, 'one'), w(5, 'metres'); pu, wa = pul(1.6); p.update({k: 1. for k in ('i_bones', 'i_neck', 'i_skull', 'i_brain', 'i_art', 'i_vein', 'i_legs')}, i_heart=1., i_muscle=1., pump=pu, pulse=.6 * pu, wave=wa, i_nerve=float(keys(t, [(a, .01), (w(5, 'throat') + .15, .04, 'l'), (w(5, 'by') + .05, .07), (w(5, 'heart') + .25, .52, 's'), (b + .1, 1., 's')])))
    if n == 'tongue': y = ss(w(6, 'half') - .2, w(6, 'half') + .15, t) * (1 - ss(w(6, 'purple') - .1, w(6, 'purple') + .35, t)); pl = pull(t); p.update(head=HEAD(-.16 * y + .05 + .10 * pl, .05 * y - .05 * pl, .01 * nz(t, .5, 2)), lids=.34 - .2 * y, gaze=(0, -.1))
    if n in ('hot', 'patch'): p.update(head=HEAD(.12 * (n == 'hot') + .02 * nz(t, .4, 1), .02 * nz(t, .3, 2), -.05 * (n == 'hot')), lids=.55 if n == 'hot' else .28, swell=lambda X: .006 * math.sin(t * 7) * (X[:, 2] > 1.5) * (X[:, 2] < 2.5))
    if n == 'patch': p.update(horn=back((u - .1) / .5, 2.), mane=mix(.12, 1., ss(.1, .8, u)), head=HEAD(.02 * nz(t, .4, 1), yaw=-.75 * ss(LEN['patch'] * .55, LEN['patch'] * .85, u)), lids=mix(.28, .48, ss(LEN['patch'] * .6, LEN['patch'] * .9, u)))
    if n == 'night': s = ss(w(8, 'naps') - .2, w(8, 'standing'), t); p.update(lids=mix(.15, .97, s), head=HEAD(.34 * s + .03 * math.sin(t * 2.2), 0, -.10 * s, 0, .25 * (1 - s)), tail=.1)
    if n == 'birth': e = ss(w(8, 'birth') - .12, w(8, 'birth') + .08, t); p.update(lids=mix(.80, .0, e), eyes=1 + .08 * e, head=HEAD(-.10 * e + .006 * math.sin(t * 46) * e), earup=.5 * e, earturn=(.6 * e, -.6 * e))
    if n in ('drop', 'up'): p.update(head=HEAD(.45 * ss(.6, 1.4, u) if n == 'drop' else .5, 0, 0, 0, -.5 if n == 'up' else 0), lids=.35)
    if n == 'song': x, ft, toe, bo, nod = gait(t - D, 1.22, 1.50); p.update(root=(x - 1.7), feet=ft, toe=toe, body=T(0, .035 * math.sin(2 * math.pi * (t - D) / 1.50), bo) @ R('y', .010 * math.sin(4 * math.pi * (t - D) / 1.50)), head=HEAD(.10 + nod * 1.3, .10 * math.sin(4 * math.pi * (t - D) / 1.50 + .4) * .6, nod))
    if n == 'plate': m = math.sin(2 * math.pi * (t - D) / .5); p.update(head=HEAD(-.22 + .05 * m, .10, .10 + .03 * m), lids=.40)
    if n == 'show': x, ft, toe, bo, nod = gait(t - D, .85, 1.5); p.update(root=.85 * (u - 1.95), feet=ft, toe=toe, body=T(0, 0, bo), head=HEAD(.04 + nod, 0, nod))
    if 'root' in p:                                                             # walking: everything is carried along
        x = p.pop('root'); M = T(x, 0, 0); p['body'] = M @ p['body']; p['head'] = M @ p['head']; p['feet'] = [f + V(x, 0, 0) for f in p['feet']]
    return p


# ---------- the calf: the same body at 0.42, a shorter neck, a bigger head, legs that are not sure
CS, CX = .415, -2.30
def calfp(t):
    n, u = shot(t); L = LEN[n]; p = dict(lids=.10 + .8 * BLINK(t % 1.9, .9), eyes=1.22, horn=.6, mane=.8, **IDLE(t * 1.4)); nk = lambda a=0., dx=0., dz=0.: T(NB + (NH - NB) * .86 + V(dx, 0, dz)) @ R('y', a) @ S(1.22)
    lie = lambda k: [REST[i] + V((.55 if i < 2 else -.50) * k, y * .42 * k, 0) for i, y in enumerate((-1, 1, -1, 1))]
    if n == 'up':
        g = float(keys(u, [(0, .0), (.22, .10), (.55, .62, 'b'), (.72, .34), (L * .52, .52), (L * .80, 1., 'b')])); sp = 1 - g; wo = (1 - ss(L * .75, L, u)) * .07 * math.sin(u * 15); ft = lie(sp); ft = [f + V(.05 * math.sin(u * 21 + i) * sp, .04 * math.sin(u * 17 + i * 2) * sp, 0) for i, f in enumerate(ft)]; p.update(body=T(0, wo, -1.18 * sp) @ R('x', wo * 1.2) @ R('y', .16 * sp * math.sin(u * 4.5)), feet=ft, head=nk(.35 * sp + .08 * math.sin(u * 8) * sp, .10 * sp, -1.18 * sp - .12 * sp) @ T(0, wo, 0))
    elif n == 'drop':
        k = clamp((t - w(9, 'two') + .02) / .46); li = ss(.94, 1.0, k); q = ring(t - w(9, 'two') - .44, 3.5, 6) * .16; p.update(body=T(0, 0, -1.18) @ R('y', .10 * (1 - li)), feet=[REST[i] + V((.55 if i < 2 else -.50) + (.25 if i < 2 else -.2) * (1 - li), y * .42 * li, 0) for i, y in enumerate((-1, 1, -1, 1))], head=nk(.75 * (1 - li) + .1, .25 * (1 - li) + .05, -1.42 - q), lids=mix(.7, .05, ss(.55, .85, t - w(9, 'two'))), fur=.6)
    elif t >= D:
        x, ft, toe, bo, nod = gait(t - D, 1.32 / CS, .92, .56, .30); p.update(feet=ft, toe=toe, body=T(0, .05 * math.sin(2 * math.pi * t / .92), bo * 2) @ R('x', .03 * math.sin(2 * math.pi * t / .92)), head=nk(.05 + nod * 2, 0, nod * 2))
    return p
def calf_at(t):
    n, u = shot(t); sx = CS * .95
    if n == 'drop': k = clamp((t - w(9, 'two') + .02) / .46); return None if t < w(9, 'two') - .22 else T(CX, -.10, mix(1.75, 0, k * k)) @ R('y', .30 * (1 - k)) @ S(CS)
    if n == 'up': return T(CX, -.10, 0) @ S(CS)
    if n == 'song': return T(-3.0 + 1.32 * (t - D), -1.55, 0) @ S(CS)
    if n == 'show': return T(-4.4 + 2.9 * (t - at(60.5)), -1.3, 0) @ S(CS) if t > at(60.5) else None
    return None


# ---------- one lens, one pair of hands
def pull(t): return ss(w(6, 'purple') - .05, w(6, 'purple') + .3, t)
def cam(t):
    n, u = shot(t); L = LEN[n]; k = clamp(u / L); e_ = k * k * (3 - 2 * k); m = lambda a, b, q=None: mix(np.array(a, float), np.array(b, float), e_ if q is None else q)
    if n == 'tall': g = float(keys(u, [(0, 0), (.10, 0), (.95, 1, 'o')])); e = ss(w(0, 'brain') - .1, w(0, 'blood') + .35, t); return m((3.4, -7.2, 1.35), (3.6, -13.8, 1.75), g) * (1 - e) + V(4.2, -5.6, 3.7) * e, m((.45, 0, 1.75), (.40, 0, 2.55), g) * (1 - e) + V(1.42, 0, 3.55) * e, mix(24, 23, g) , 2.0
    if n == 'heart': return m((1.9, -4.9, 2.35), (1.5, -4.0, 2.15)), m((.34, 0, 2.18), (.32, 0, 2.02)), 24, 1.6
    if n == 'twice': return m((1.7, -4.8, 2.3), (3.2, -7.4, 3.5), ss(0, .85, u)), m((.40, 0, 2.3), (.95, 0, 3.25), ss(0, .85, u)), 24, 1.8
    if n == 'ankle': return m((2.2, -3.6, .70), (1.7, -3.0, .55)), m((.28, 0, .62), (.36, 0, .48)), 25, 1.6
    if n == 'sock': return m((1.7, -3.0, .55), (2.6, -5.4, 1.35)), m((.36, 0, .48), (.15, 0, 1.15)), 26, 1.8
    if n == 'thirst': return m((4.6, -12.2, 1.9), (4.0, -8.8, 1.25), ss(.4, 1.3, u)), m((.95, 0, 2.45), (1.55, 0, 1.40), ss(.1, 1., u)), 25, 2.0
    if n == 'split': return m((4.6, -9.0, 1.15), (4.9, -8.0, .95)), m((1.18, 0, 1.30), (1.28, 0, 1.18)), 27, 1.8
    if n == 'flood': return m((4.0, -4.6, 1.35), (3.5, -3.1, .95)), m((2.05, 0, 1.0), (2.25, 0, .72)), 25, 1.4
    if n == 'valve': return m((3.0, -4.6, 1.7), (2.6, -3.8, 1.6)), m((1.62, 0, 1.45), (1.55, 0, 1.42)), 27, 1.5
    if n == 'bones': q = ss(w(4, 'same') - .2, w(4, 'same') + .15, t); return m((2.7, -5.9, 3.5), (3.1, -6.5, 3.5), q), m((1.02, 0, 3.28), (1.42, 0, 3.22), q), 25, 1.8
    if n == 'nerve': return m((2.7, -7.4, 3.3), (2.4, -7.8, 3.0)), m((.84, 0, 2.95), (.76, 0, 2.86)), 27.5, 2.0
    if n == 'tongue': return m((3.5, -3.4, 4.05), (3.3, -3.0, 3.95)), m((2.02, 0, 3.88), (2.08, 0, 3.87)), 31, 1.4
    if n == 'hot': return m((4.6, -13.6, 1.9), (4.2, -12.8, 1.9)), V(.36, 0, 2.45), 24, 2.4
    if n == 'patch': a = -1.24 + .30 * e_; return V(.2 + 13 * math.cos(a), 13 * math.sin(a), 1.7 - .4 * e_), V(.40, 0, 2.45), 24, 2.4
    if n == 'night': return m((4.6, -13.2, 1.5), (4.2, -12.0, 1.6)), m((.75, 0, 2.35), (.80, 0, 2.45)), 26, 1.6
    if n == 'birth': return m((4.6, -3.4, 4.15), (4.0, -2.7, 4.10)), V(1.66, 0, 3.98), 20, 1.4
    if n == 'drop': q = ss(w(9, 'two') - .02, w(9, 'two') + .46, t); sh = .05 * ring(t - w(9, 'two') - .44, 8, 7); return m((-.6, -12.4, 1.8), (-.5, -7.4, 1.0), q) + V(0, 0, sh), m((-.55, 0, 2.35), (-1.75, 0, .85), q) + V(0, 0, sh), 25, 2.0
    if n == 'up': return m((.25, -5.4, .75), (.0, -5.8, .95)), m((-1.85, 0, .68), (-2.0, 0, 1.0)), 25, 1.6
    if n == 'song': return m((4.2, -14.4, 1.25), (4.7, -14.0, 1.35)), m((-.15, 0, 2.75), (1.05, 0, 2.80)), 27, 2.2
    if n == 'plate': return m((5.6, -5.4, 3.7), (5.1, -4.8, 3.75)), m((1.95, 0, 4.35), (2.0, 0, 4.35)), 27, 1.8
    return m((.6, -30., 1.5), (.2, -28., 1.5)), m((-.1, 0, 3.9), (-.1, 0, 3.85)), 16, 4.
def cam2(t):
    e, a, fv, fs = cam(t); n, u = shot(t); d = np.linalg.norm(a - e); s = .0042 * d; h = [nz(t, .42, i + NM.index(n) * 3) * s for i in range(4)]; return e + V(h[0], 0, h[1]) * .8, a + V(h[2], 0, h[3]) * 1.1, fv, .006 * nz(t, .3, 9), d
def fstop(t): return cam(t)[3]


# ---------- the graphics: only numbers here, drawn thin and clean when the film is joined
def on(p, kind='w'):
    P = np.array([p], float); rg = Rig(); wt = rg.weigh(P)
    def f(t): q = big(t); return ap(q.get('head', T(NH)) @ T(-NH), P)[0] if kind == 'h' else ap(q.get('body', np.eye(4)), P)[0] if kind == 'b' else rg.warp(q, P, wt)[0]
    return f
def graphics():
    HP, atp, M = head_parts(); Q = []; h = Innards.HEART; g = lambda k: C_[k]; nk = lambda u, w_=0.: neck_c(np.array(u)) + V(.90, 0, -.44) * w_
    lab = lambda s, a, off, t0, t1, big_=0: Q.append((s, a, off, t0, t1, big_))
    lab('brain', on(atp(.045, 0, .07), 'h'), (-.36, .16), w(0, 'its') + .05, g('heart')); lab('heart  11 kg', on(h + V(.03, 0, 0), 'b'), (.34, -.24), w(0, 'heart') - .1, g('twice')); lab('2 x', on(nk(.55, .10)), (.32, -.10), w(0, 'twice') + .12, g('ankle'), 1); lab('tight skin', on(V(.47, -.24, .55)), (.30, .22), w(1, 'compression') - .1, g('thirst')); lab('1 m short', lambda t: ap(big(t)['head'] @ T(-NH), atp(.63, 0, -.07)[None])[0] - V(0, 0, .25), (-.34, -.16), w(2, 'reach') - .15, g('split')) if False else None
    lab('valves', on(nk(.55, .13)), (.36, .20), w(3, 'valves') - .05, w(3, 'park') - .08); lab('1 litre', on(nk(.60, .13)), (.36, .20), w(3, 'park') - .05, g('bones'), 1)
    for j in range(7): lab(str(j + 1), on(nk((j + .5) / 7, -.06)), (-.20, .03), w(4, 'seven') + .085 * j, g('nerve'), 2)
    lab('throat', on(atp(.05, 0, -.10), 'h'), (.30, -.16), w(5, 'throat') - .1, w(5, 'by')); lab('heart', on(h, 'b'), (.36, -.08), w(5, 'heart') - .1, w(5, 'four') - .05); lab('4.5 m', on(nk(.5, .12)), (.36, .10), w(5, 'four') - .02, g('tongue'), 1)
    out = {}
    for f in range(J['frames']):
        t = f / FPS; e, a, fv, ro, _ = cam2(t); z = a - e; z /= np.linalg.norm(z); x = np.cross(z, (0, 0, 1)); x /= np.linalg.norm(x); y = np.cross(x, z); hf = math.tan(math.radians(fv) / 2); c_, s_ = math.cos(ro), math.sin(ro)
        def pr(p): d = np.asarray(p) - e; u, v = d @ x / (d @ z) / hf, d @ y / (d @ z) / hf; return [round(540 + 960 * (u * c_ + v * s_), 1), round(960 - 960 * (-u * s_ + v * c_), 1)]
        G = []
        for s, an, off, t0, t1, b in Q:
            if t0 <= t < t1 and int(math.ceil(t0 * FPS)) <= f: p = pr(an(t)); G.append(['label', s, p, [p[0] + off[0] * 960, p[1] - off[1] * 960], round(min(1, (t - t0) / .28), 3), b])
        n, u = shot(t)
        if n == 'tall': top = NB[2] ; q = big(t); hz = ap(q['head'] @ T(-NH), atp(.03, 0, .30)[None])[0][2] if u < w(0, 'its') else None; 
        if n == 'tall' and hz: G.append(['height', pr((-1.75, 0, 0)), pr((-1.75, 0, hz)), [pr((-1.75, 0, k)) for k in range(1, int(hz) + 1)], '%.1f m' % (hz if hz < 4.6 else 4.5)])
        if n == 'drop' and t > w(9, 'two') - .1: k = clamp((t - w(9, 'two') + .02) / .46); G.append(['height', pr((-2.95, -.1, 0)), pr((-2.95, -.1, 2.0)), [pr((-2.95, -.1, 1.))], '2 m'])
        if n == 'thirst' and t > w(2, 'reach') - .15: q = ap(big(t)['head'] @ T(-NH), atp(.63, 0, -.09)[None])[0]; G.append(['gap', pr(q), pr((q[0], 0, .03))])
        if n == 'tongue' and w(6, 'half') + .2 < t < w(6, 'purple'): G.append(['span', pr((2.13, 0, 3.60)), pr((2.60, 0, 3.60)), '45 cm'])
        if G: out[f] = G
    json.dump(out, open(os.path.join(HERE, 'safari_gfx.json'), 'w')); print('graphics for', len(out), 'frames')
if GFX: graphics(); sys.exit()
if len({shot(f / FPS)[0] for f in F}) > 1:                                      # one process a shot: the set is laid out by chance and by what the shot needs, so it must never change inside one
    import subprocess
    G_ = []
    for f in F: G_[-1].append(f) if G_ and shot(G_[-1][0] / FPS)[0] == shot(f / FPS)[0] else G_.append([f])
    for q in G_: subprocess.run([sys.executable, os.path.abspath(__file__), '--frames', ','.join(map(str, q)) if still else '%d-%d' % (q[0], q[-1] + 1), '--scale', str(A.scale), '--spp', str(A.spp), '--out', A.out, '--blur', str(A.blur)], check=True)
    sys.exit()


# ================= the scene
from savanna import *
from screen import Screen
NF = sorted({g for x in F for g in (x - 1, x, x + 1)}); USED = {shot(f / FPS)[0] for f in F}
sc = begin(A.scale, A.spp, 0 if still and A.blur == .5 else A.blur); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.cycles.transparent_max_bounces = 24
AN = Animal('gi', 1000 if 'CQ_ROUGH' in os.environ else 260000); SUB = 1 if 'CQ_ROUGH' in os.environ else 4; IN = Innards(AN.g) if USED & {*XS, 'tall', 'sock'} else None; IN and IN.make('ins', IN.mats()); AN.g.cache(lambda t, P: AN.g.pose(big(t), P), F, SUB); IN and IN.cache(lambda t, P: IN.pose(big(t), P), F, SUB)
CALF = Animal('calf', 1000 if 'CQ_ROUGH' in os.environ else 150000, 23) if USED & {'drop', 'up', 'song', 'show'} else None
if CALF:
    CALF.g.cache(lambda t, P: CALF.g.pose(calfp(t), P), F, SUB)
    for o in (CALF.g.ob, CALF.fur, CALF.mane): place(o, F, calf_at)
    for d in (CALF.dial, CALF.hdial): d['paint'].default_value = 1.
def before(f):
    """What the frame needs that no cache holds: the hair."""
    t = f / FPS; x = shot(t)[0] in XS or (shot(t)[0] == 'tall' and XR(t) > .5); AN.fur.hide_render = AN.mane.hide_render = x
    if not x: AN.set_hair(big(t))
    if CALF: CALF.fur.hide_render = CALF.mane.hide_render = calf_at(t) is None; calf_at(t) is not None and CALF.set_hair(calfp(t))
def stepkeys(sock, fn, path='default_value'):
    pv = None
    for f in NF:
        v = fn(f / FPS)
        if f in kit.CUTS and pv is not None: setattr(sock, path, pv); sock.keyframe_insert(path, frame=f - .51); setattr(sock, path, v); sock.keyframe_insert(path, frame=f - .49)
        setattr(sock, path, v); sock.keyframe_insert(path, frame=f); pv = v
def XR(t): n, u = shot(t); return 1. if n in XS else ss(w(0, 'its') - .10, w(0, 'its') + .14, t) if n == 'tall' else 1 - ss(LEN['sock'] * .30, LEN['sock'] * .55, u) if n == 'sock' else 0.
def PAINT(t): n, u = shot(t); return ss(.0, LEN['patch'] * .70, u) if n == 'patch' else float(n not in BLANK)
def HEAT(t): n, u = shot(t); return ss(.0, .4, u) if n == 'hot' else 1 - ss(.05, LEN['patch'] * .65, u) if n == 'patch' else 0.
for d in (AN.dial, AN.hdial):
    for k, fn in (('xray', XR), ('paint', PAINT), ('heat', HEAT)): stepkeys(d[k], fn)

SUN = {'show': (4.2, 0.)}; el, az = SUN.get(next(iter(USED)), (8.5, 36.)) if len(USED) == 1 else (8.5, 36.)
ROUGH = 'CQ_ROUGH' in os.environ
W = build(sc, sun_el=el, sun_az=az, near=(-14, 14, -8, 26), wet=(2.75, -.3) if USED & {'thirst', 'split', 'flood', 'valve'} else None, dens=.03 if ROUGH else 1.); NIGHT = lambda t: float(shot(t)[0] in ('night', 'birth')); LAB = lambda t: XR(t)
if 'show' in USED:                                                              # the last shot stands against the sun: a big low disc straight behind her
    for o in bpy.data.objects:
        if o.name == 'disc': place(o, F, lambda t, M=np.array(o.matrix_world): T(0, 900, 95) @ S(5.2) @ T(-V(*(W['dir'] * 900))) if shot(t)[0] == 'show' else np.eye(4))
stepkeys(W['sun'], lambda t: .25 if NIGHT(t) else mix(8.5, 1.5, LAB(t)), 'energy'); stepkeys(W['sun'], lambda t: (.45, .60, 1.) if NIGHT(t) else (1., .66, .36), 'color'); stepkeys(W['bg'].inputs[1], lambda t: .016 if NIGHT(t) else mix(.085, .036, LAB(t)))
for h in W['haze']: stepkeys(h.inputs[1], lambda t: .016 if NIGHT(t) else mix(.085, .036, LAB(t)))
def lamp_(name, loc, to, col, size, fn):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o)
    def M(t): a, b = loc(t), to(t); q = (Vector(b) - Vector(a)).to_track_quat('-Z', 'Y').to_matrix(); m = np.eye(4); m[:3, :3] = np.array(q); m[:3, 3] = a; return m
    place(o, F, M); stepkeys(l, fn, 'energy'); return o
def mid(t): return cam(t)[1]
D_ = lambda t: float(np.linalg.norm(cam(t)[1] - cam(t)[0]))
lamp_('fill', lambda t: mid(t) + V(3.0, -D_(t) * .62 - 1.5, 2.6), mid, (1., .80, .62), 4., lambda t: 0 if NIGHT(t) else mix(8.5, 0, LAB(t)) * (D_(t) * .62 + 3) ** 2 * (0. if shot(t)[0] == 'show' else 1.))
lamp_('softbox', lambda t: mid(t) + V(2.2, -D_(t) * .55 - 1., 3.0), mid, (1., .95, .90), 2.4, lambda t: 13 * LAB(t) * (D_(t) * .55 + 3) ** 2)
lamp_('rimb', lambda t: mid(t) + V(-2.8, 3.8, 3.0), mid, (.55, .75, 1.), 2., lambda t: (110 if shot(t)[0] in ('flood', 'valve') else 380) * LAB(t)); lamp_('rimw', lambda t: mid(t) + V(3.6, 2.4, 1.2), mid, (1., .62, .35), 1.6, lambda t: 300 * LAB(t))
lamp_('moon', lambda t: mid(t) + V(-3.5, 1.5, 7.), mid, (.50, .66, 1.), 1.6, lambda t: (1500 if shot(t)[0] == 'night' else 900) * NIGHT(t)); lamp_('moonf', lambda t: mid(t) + V(5, -7, 3.), mid, (.42, .55, 1.), 5., lambda t: (620 if shot(t)[0] == 'night' else 300) * NIGHT(t))
nt = W['bg'].id_data                                                            # a blue night in place of the evening sky
src = W['bg'].inputs[0].links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; I_ = [i for i in mx.inputs if i.type == 'RGBA']; nt.links.new(src, I_[0]); I_[1].default_value = (.55, .85, 2.0, 1); nt.links.new([o for o in mx.outputs if o.type == 'RGBA'][0], W['bg'].inputs[0]); stepkeys(mx.inputs[0], NIGHT); stepkeys(W['airnight'].inputs[0], NIGHT)

# ---------- water
WAT = ('thirst', 'split', 'flood', 'valve'); PC = V(2.75, .05, 0)
if USED & set(WAT):
    a = np.linspace(0, 6.283, 120, endpoint=False); rad = 1 + .10 * np.sin(3 * a + 1) + .06 * np.sin(5 * a) + .03 * np.sin(11 * a); rg = np.array([0, .4, .8, 1.]); X = np.concatenate([np.c_[k * rad * np.cos(a) * 1.05, k * rad * np.sin(a) * 1.9, np.full(120, .028)] for k in rg]); q = [(i * 120 + j, i * 120 + (j + 1) % 120, (i + 1) * 120 + (j + 1) % 120, (i + 1) * 120 + j) for i in range(3) for j in range(120)]; wm = mat('water', C('1C1A12'), rough=.02, spec=.9, coat=1.); nt = wm.node_tree; N, Lk = nt.nodes.new, nt.links.new; tc = N('ShaderNodeTexCoord'); wv = N('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'; wv.inputs['Scale'].default_value = 2.6; mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (.10, .05, 0); Lk(tc.outputs['Object'], mp.inputs[0]); Lk(mp.outputs[0], wv.inputs[0]); stepkeys(wv.inputs['Phase Offset'], lambda t: -t * 7.); no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 5; Lk(tc.outputs['Object'], no.inputs[0]); ad = N('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; Lk(wv.outputs['Fac'], ad.inputs[0]); stepkeys(ad.inputs[1], lambda t: .55 if shot(t)[0] in ('flood', 'valve') or (shot(t)[0] == 'split' and shot(t)[1] > .5) else .0); Lk(no.outputs[0], ad.inputs[2]); bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .16; bu.inputs['Distance'].default_value = .02; Lk(ad.outputs[0], bu.inputs['Height']); Lk(bu.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); wo_ = mesh('water', X, q, mats=[wm]); place(wo_, F, lambda t: T(PC) if shot(t)[0] in WAT else None)
    rg = np.array([.93, 1.0, 1.05, 1.12, 1.25, 1.45]); zz = [.0, .030, .055, .058, .035, .004]; r_ = np.random.default_rng(2); X = np.concatenate([np.c_[k * rad * np.cos(a) * 1.05, k * rad * np.sin(a) * 1.9, z + r_.normal(0, .006, 120)] for k, z in zip(rg, zz)]); q = [(i * 120 + j, i * 120 + (j + 1) % 120, (i + 1) * 120 + (j + 1) % 120, (i + 1) * 120 + j) for i in range(5) for j in range(120)]; cl_ = np.concatenate([np.tile(np.array(C(h)), (120, 1)) for h in ('2A1C12', '35241A', '4A3222', '6A462E', '85593A', '9C6A42')]); mud = mesh('mud', X, q, cl_, [mat('mudm', rough=.92, spec=.12, bump=.6, bscale=26)]); place(mud, F, lambda t: T(PC) if shot(t)[0] in WAT else None)

# ---------- lunch and the tongue
TG0 = None
if 'tongue' in USED:
    HP, atp, M_ = head_parts(); TG0 = atp(.628, 0, -.070); BP = V(2.62, .0, 3.84); r = np.random.default_rng(6); pth = curve([(1.5, .25, -.60), (.55, .08, -.12), (.0, 0, .05), (-.30, -.04, .26)], 60); L_ = [tube(pth, np.linspace(.022, .006, 60) * (1 + .12 * np.sin(np.arange(60) * 2.1)), 10, C('6B5644'))]
    for i in range(64): p = pth[2 + int(i * .9)]; a = i * 2.4; d_ = V(-.15 + r.normal(0, .15), math.cos(a), math.sin(a)); lt = lathe([(.0042, 0), (.0028, .030), (.0004, .075)], 7); L_.append((ap(frame(p, d_, (1, 0, 0)), lt[0][:, [2, 0, 1]] * [1, 1, 1]), lt[1], C('D9CDB4')))
    for i in range(420): p = pth[r.integers(3, 60)] + r.normal(0, .035, 3); a = r.uniform(0, 6.283); lv, lf = leaf(.034, .012, 4, .2); L_.append((ap(frame(p, V(-.3, math.cos(a), math.sin(a)) + r.normal(0, .4, 3), r.normal(0, 1, 3) + V(0, 0, 1)), lv * r.uniform(.7, 1.4)), lf, np.array(C(('6E8438', '5C7330', '869A48')[i % 3])) * r.uniform(.8, 1.2)))
    br = mesh('branch', *merge(L_), [leafmat('branchm', .25, .5)]); place(br, F, lambda t: T(BP + V(.012 * nz(t, .8, 1), 0, .012 * nz(t, .7, 2)) - V(.16, 0, .02) * pull(t)) @ R('y', .04 * nz(t, .6, 3) + .22 * pull(t)) if shot(t)[0] == 'tongue' else None)
    TB = Body(); TN = 70; vv, ff, _ = tube(np.c_[np.linspace(0, 1, TN), np.zeros(TN), np.zeros(TN)], .02, 20, (1, 1, 1)); k_ = np.clip(vv[:, :1] * 3.2, 0, 1); TB.add('t', vv, ff, np.array(C('6E4A78')) * (1 - k_) + np.array(C('3A2A66')) * k_); TB.make('tongue', [mat('tonguem', rough=.24, coat=.8, sss=.0, bump=.5, bscale=170)])
    def tng(t, P):
        if shot(t)[0] != 'tongue': return P * 1e-4 - V(0, 0, 40)
        a = w(6, 'half') - .28; k = float(keys(t, [(a - .1, .02), (a, .02), (a + .45, 1., 'o'), (w(6, 'purple'), 1.), (w(6, 'purple') + .4, .42, 'i')])); wr = ss(a + .32, a + .66, t); H_ = big(t)['head'] @ T(-NH); e = ap(H_, TG0[None])[0]; tip = BP + V(-.20, -.01, .16) - V(.16, 0, .02) * pull(t); K = [e + V(-.12, 0, .03), e, mix(e, tip, .5) + V(0, 0, .035 * math.sin(t * 8) * (1 - wr) - .045), tip]; K += [tip + V(.03 + .042 * math.sin(x) * wr + .018 * (1 - wr) * x, .042 * (1 - math.cos(x)) * wr - .012 * x * wr, .012 * x) for x in np.linspace(.7, 6.0, 7)]
        c = curve(np.array(K), 260); m_ = max(3, int(259 * k)); c = c[np.linspace(0, m_, TN).astype(int)]; c = c + np.c_[np.zeros(TN), np.zeros(TN), np.linspace(0, 1e-5, TN)]; x = np.linspace(0, 1, TN); wi = .026 * (1 - .40 * x) * np.clip((1 - x) / .07, .12, 1) ** .5; tv, _, _ = tube(c + np.arange(TN)[:, None] * 1e-7, wi, 20); tv = tv.reshape(TN, 20, 3); m0 = tv.mean(1, keepdims=True); tv[..., 2] = m0[..., 2] + (tv[..., 2] - m0[..., 2]) * .55; return tv.reshape(-1, 3)
    TB.cache(tng, F, 4)

# ---------- small wet things: what leaks from the ankles, dust where the calf lands
if USED & {'ankle', 'sock'}:
    X, q = uv_sphere(1, 14, 10); pm = mat('plasma', C('B8242A'), rough=.05, coat=1., sss=.2)
    for i in range(70):
        o = mesh('leak', X * [.008, .008, .011], q, mats=[pm]); a = rng_a = np.random.default_rng(i).uniform(0, 6.283); lg = LEG[Rig.KEYS[i % 4]][3]; t0 = C_['ankle'] + .45 + i * .022; v = V(math.cos(a) * .5, math.sin(a) * .5, np.random.default_rng(i + 99).uniform(.2, .9)); z0 = .10 + .25 * ((i * 7) % 10) / 10
        def dr(t, a=a, lg=lg, t0=t0, v=v, z0=z0):
            n, u = shot(t); x = t - t0
            if n not in ('ankle', 'sock') or x < 0 or (n == 'sock' and u > .5): return None
            p = V(lg[0], lg[1], 0) + V(math.cos(a) * .085, math.sin(a) * .085, z0) + v * x + V(0, 0, -4.9 * x * x); return T(p) if p[2] > .0 else None
        place(o, F, dr)
if USED & {'drop', 'up'}:
    dm = fog(mat('dust', C('C79A6A'), rough=1., alpha=.10)); r = np.random.default_rng(3)
    for i in range(46):
        X, q = uv_sphere(1, 20, 14); o = mesh('dust', X * (1 + .12 * np.sin(X[:, :1] * 7 + i) * np.sin(X[:, 2:3] * 6)), q, mats=[dm]); a = r.uniform(0, 6.283); R_ = r.uniform(.3, 1.5); s_ = r.uniform(.10, .30)
        place(o, F, lambda t, a=a, R_=R_, s_=s_: (lambda x: T(CX + math.cos(a) * R_ * (1 - (1 - x) ** 3), -.1 + math.sin(a) * R_ * .7 * (1 - (1 - x) ** 3), .06 + .45 * x * s_ * 3) @ S(s_ * (.4 + 1.3 * x) * max(1e-3, 1 - x ** 3)) if shot(t)[0] in ('drop', 'up') and 0 < x < 1 else None)((t - w(9, 'two') - .44) / 1.5))
# ---------- somebody made of glass, with the same seven bones
if 'bones' in USED:
    hs, hd_ = coatmat('manhide'); hd_['xray'].default_value = 1.; P_ = [(ell((0, 0, 1.55), (.098, .078, .118)), (1, 1, 1), 0), (ell((.045, 0, 1.485), (.062, .056, .072)), (1, 1, 1), .04), (cap((-.015, 0, 1.28), (-.005, 0, 1.46), .056), (1, 1, 1), .05), (lens((-.01, -.21, 1.26), (-.01, .21, 1.26), .075, .10, .5, V(1, 0, 0)), (1, 1, 1), .06), (ell((0, 0, 1.02), (.125, .175, .28)), (1, 1, 1), .08), (chain([(-.01, -.225, 1.25), (-.03, -.275, 1.02), (.03, -.27, .80)], [.058, .044, .036]), (1, 1, 1), .035), (chain([(-.01, .225, 1.25), (-.03, .275, 1.02), (.03, .27, .80)], [.058, .044, .036]), (1, 1, 1), .035), (ell((0, 0, .80), (.12, .165, .14)), (1, 1, 1), .06), (cap((.095, 0, 1.54), (.112, 0, 1.515), .012, .014), (1, 1, 1), .012)]; v, f, c = sculpt(P_, (-.25, -.36, .72), (.25, .36, 1.72), .0085); mn = mesh('man', v, f, C('D8BC8C'), [hs]); L_ = []
    for i in range(7): g_ = .34; vv, ff, cc = sculpt([(ell((0, 0, 0), (.021, .025, .0095)), BONE, 0), (cap((-.015, 0, 0), (-.052, 0, -.010), .0065, .005), BONE, .006), (ell((-.004, .024, 0), (.012, .010, .008)), BONE, .006), (ell((-.004, -.024, 0), (.012, .010, .008)), BONE, .006)], (-.07, -.045, -.022), (.035, .045, .022), .0024); L_.append((vv + V(-.012 - .010 * math.sin(i / 6 * 3.1), 0, 1.300 + i * .0245), ff, cc))
    vv, ff, cc = sculpt([(ell((-.005, 0, 1.565), (.085, .068, .088)), BONE, 0), (ell((.045, 0, 1.485), (.045, .045, .055)), BONE, .02), (ell((.082, .032, 1.545), (.022, .019, .019)), BONE, None), (ell((.082, -.032, 1.545), (.022, .019, .019)), BONE, None), (ell((.09, 0, 1.512), (.016, .010, .016)), BONE, None)], (-.11, -.09, 1.40), (.12, .09, 1.68), .004); L_.append((vv, ff, cc)); mb = mesh('manbones', *merge(L_), [IN.ob.data.materials[0]]); HM = lambda t: (lambda k: T(2.05, -.35, 1.55 - 1.2 * (1 - k)) @ R('z', -2.15) @ S(1.22) if shot(t)[0] == 'bones' and k > 0 else None)(back((t - w(4, 'same') + .14) / .30, 1.2) if t > w(4, 'same') - .14 else 0); place(mn, F, HM); place(mb, F, HM)
# ---------- two lionesses in the dark
if 'night' in USED:
    P_ = [(ell((0, 0, 0), (.135, .11, .115)), C('B98B52'), 0), (ell((.115, 0, -.045), (.075, .062, .052)), C('CFA873'), .05), (ell((.185, 0, -.022), (.018, .026, .014)), C('2A1812'), .006), (cap((-.05, 0, -.03), (-.42, 0, -.16), .13, .17), C('B08449'), .08), (ell((-.95, 0, -.26), (.62, .16, .19)), C('8F6A3A'), .10), (ell((-.42, .09, .01), (.12, .05, .10)), C('9A7340'), .05), (ell((-.42, -.09, .01), (.12, .05, .10)), C('9A7340'), .05), (ell((-.45, 0, -.06), (.14, .12, .15)), C('B08449'), .06)] + [(ell((-.050, y * .098, .112), (.024, .046, .052)), C('6E4C2A'), .010) for y in (-1, 1)]; v, f, c = sculpt(P_, (-1.65, -.28, -.50), (.24, .28, .20), .013); fm_ = mat('lionm', rough=.8, sheen=.4, bump=.35, bscale=60); X, q = uv_sphere(.0155, 16, 12); em_ = mat('lioneye', C('101008'), rough=.05, emit=7., emitcol=(.75, 1., .45))
    for i, (x, y, z, a) in enumerate(((1.80, -4.7, .29, -2.45), (2.50, -3.9, .33, -2.65))):
        fn = lambda t, x=x, y=y, z=z, a=a, i=i: T(x + .30 * (1 - ss(0, 1.6, shot(t)[1])), y, z + .012 * nz(t, .4, i)) @ R('z', a) if shot(t)[0] == 'night' else None; place(mesh('lion', v, f, c, [fm_]), F, fn); place(mesh('leye', np.concatenate([X + V(.112, s * .052, .030) for s in (-1, 1)]), q + [tuple(b + len(X) for b in g) for g in q], mats=[em_]), F, fn)
# ---------- a flat-topped acacia to eat from
if 'plate' in USED:
    r = np.random.default_rng(12); tv, tp = acacia(9, 4.75); M_ = T(4.75, .45, -.25); mesh('eat', ap(M_, tv[0]), tv[1], tv[2], [bpy.data.materials['bark']]); tp = ap(M_, tp); sp_ = [mesh('esp%d' % i, *spray(r, 150, .34), [bpy.data.materials['leaves']]) for i in range(4)]; Q = np.concatenate([q + r.normal(0, 1, (16, 3)) * [.24, .24, .07] for q in tp]); scatter('eleaves', sp_, Q, r.uniform(0, 6.28, len(Q)), r.uniform(.6, 1.1, len(Q)), r.integers(0, 4, len(Q)), .25)

CMO = camera(F, cam2, 2.)
for f in NF: CMO.data.dof.aperture_fstop = fstop(f / FPS); CMO.data.dof.keyframe_insert('aperture_fstop', frame=f)
if t_ := [f for f in F if f / FPS >= D - .1]:
    SC = Screen(F, cam2, CMO, 'C21F0A', 'FFF1D6'); [n for n in SC.wm.node_tree.nodes if n.type == 'RGB'][0].outputs[0].default_value = (*C('6A1204'), 1); [setattr(SC.wm.node_tree.nodes['Principled BSDF'].inputs[k], 'default_value', v) for k, v in (('Coat Weight', 0.), ('Specular IOR Level', 0.), ('Roughness', 1.))]; [n for n in SC.we.node_tree.nodes if n.type == 'RGB'][0].outputs[0].default_value = (*C('FFF1D6'), 1); [SC.we.node_tree.links.remove(k) for k in list(SC.we.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].links)]; SC.wm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .10; SC.we.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1., .93, .80, 1); SC.we.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.3; bt = [at(x) for x in J['beats']]
    def pulse(t): i = int(np.searchsorted(bt, t)) - 1; return .5 + .5 * math.cos(2 * math.pi * (t - bt[i]) / (bt[i + 1] - bt[i])) if 0 <= i < len(bt) - 1 else 0.
    SC.sung(J['lines'], at, pulse, lambda t: .86 * cam2(t)[4])
linear(); draw(F, A.out, 'safari', still, before)
