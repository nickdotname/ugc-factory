"""Draws a materials film: for every frame the rig, the camera and the words of a staging module, then each material's two shader passes
(scene.glsl finds what a pixel sees; mats/<name>.glsl turns that into the stuff), then the seam between two materials. Mesa's llvmpipe is enough."""
import math, os, re, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import gl
from . import rig as R
W, H = 1080, 1920
FONTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'fonts')
_read = lambda *p: open(os.path.join(HERE, *p), encoding='utf-8').read()

class Pass:
    def __init__(s, frag, w, h, n=1, dtype='f2', like=None):
        c = gl.context(); s.w, s.h = w, h
        try: s.prog = c.program(vertex_shader=gl.VERT.replace('330', '430'), fragment_shader='#version 430\n' + frag)
        except Exception as e:
            L = frag.split('\n'); m = re.findall(r'0:(\d+)', str(e))[:4]; raise SystemExit(str(e)[:1500] + '\n' + '\n'.join('%s: %s' % (i, L[int(i) - 2][:300]) for i in m if int(i) - 2 < len(L)))
        b = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')); s.vao = c.vertex_array(s.prog, [(b, '2f', 'p')]); s.tex = like.tex if like else [c.texture((w, h), 4, dtype=dtype) for _ in range(n)]; s.fbo = like.fbo if like else c.framebuffer(color_attachments=s.tex)
        for t in s.tex: t.filter = (9728, 9728); t.repeat_x = t.repeat_y = False
    def __call__(s, u, tex):
        for k, v in u.items():
            if k in s.prog:
                m = s.prog[k]
                if isinstance(v, np.ndarray): m.write((v[:m.array_length] if v.ndim > 1 and k[:2] == 'uP' else v).astype('f4').tobytes())     # uP*: the driver keeps only the slots a scene uses
                else: m.value = v
        for i, (k, t) in enumerate(tex.items()):
            if k in s.prog: t.use(i); s.prog[k].value = i
        s.fbo.use(); s.fbo.clear(); s.vao.render(5); return s.tex
    def read(s, i=0): return np.frombuffer(s.tex[i].read(), np.float16).reshape(s.h, s.w, 4)[::-1].astype(np.float32)

class Mat:
    """One material: its look (mats/<name>.glsl has a WORLD part for the scene pass and a LOOK part)."""
    def __init__(s, name, ss=1., props='', defs2='', like=None):
        src = _read('mats', name + '.glsl'); defs, rest = src.split('//== WORLD'); world, look = rest.split('//== LOOK'); world, after = (world.split('//== AFTER') + [''])[:2]; s.name = name; seam = _read('seam.glsl'); w, h = int(W * ss), int(H * ss)
        com = '#define %s\n' % name.upper() + defs2 + defs
        sc = _read('scene.glsl').replace('//MASK', seam).replace('//WORLD', world).replace('//PROPS', props).replace('//AFTER', after)
        d = '\n'.join(l for l in (('' if 'define STEP' in defs else '#define STEP .92'), ('' if 'define FAR' in defs else '#define FAR 30.'), ('' if 'define LOCAL' in defs + world else '#define LOCAL(p,h) (p+vec3(0,0,uS))')) if l) + '\n'
        s.cone = Pass(com + d + '#define CONE\n' + sc, w // 8, h // 8, 3, 'f4', like and like.cone); s.geo = Pass(com + d + sc, w, h, 3, 'f4', like and like.geo); s.look = like.look if like else Pass(com + _read('look.glsl').replace('//MASK', seam) + look, w, h)
    def draw(s, u, tex):
        c = s.cone(dict(u, uConeOn=0., uR=(s.cone.w, s.cone.h)), tex); g = s.geo(dict(u, uR=(s.geo.w, s.geo.h)), dict(tex, uCone=c[0])); return s.look(dict(u, uR=(s.look.w, s.look.h)), dict(tex, gN=g[0], gL=g[1], gS=g[2]))[0]

class Words:
    """The words as a distance field on a card that hangs in the scene, laid out by hand in rows: [(word index, size, big), ...]."""
    PW, PH, PX, PY = 900, 560, 90, 70                                  # the card, and the room round it a word may bounce into
    CW, CH = PW + 2 * PX, PH + 2 * PY
    def __init__(s, cards, times):
        from PIL import Image, ImageDraw, ImageFont
        s.cards = []
        for c in cards:
            rows = []; f = os.path.join(FONTS, c.get('font', 'BagelFatOne-Regular.ttf'))
            for row in c['rows']:
                it = []
                for txt, i, big in row['w']:
                    ft = ImageFont.truetype(f, 200); b = ft.getbbox(txt); im = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40)); ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), txt, font=ft, fill=255); lim = ft.getbbox('HI'); it.append((np.array(im), i, big, b, lim))
                rows.append((it, row['h'], row.get('gap', .30)))
            y = 0; P = []
            for it, hh, gap in rows:
                k = hh / 150.; ws = [(a.shape[1] - 40) * k for a, *_ in it]; g = gap * hh * .9; tot = sum(ws) + g * (len(ws) - 1); q = min(1., (s.PW - 50) / tot); k *= q; g *= q; ws = [w * q for w in ws]; x = s.PW / 2 - tot * q / 2; hh *= q
                for (a, i, big, b, lim), w in zip(it, ws): P.append(dict(im=a, k=k, x=x + w / 2, base=y + hh, top=(b[1] - lim[1]) * k, h=(a.shape[0] - 40) * k, cap=hh, i=i, big=big)); x += w + g
                y += hh * 1.0 + 30
            hgt = y - 30; off = c.get('y', 0) + max(12, (s.PH - hgt) * c.get('v', .35))
            for p in P: p['cy'] = p['base'] - p['cap'] + p['top'] + p['h'] / 2 + off
            s.cards.append(dict(P=P, t0=min(times[p['i']] for p in P), out=c['out']))
        s.times = times
    def field(s, t, beat):
        m = np.zeros((s.CH, s.CW), np.uint8); g = np.zeros((s.CH, s.CW), np.uint8); any_ = False
        for c in s.cards:
            if not (c['t0'] - .06 <= t < c['out'] + .12): continue
            for n, p in enumerate(c['P']):
                a = t - s.times[p['i']] + .05
                if a <= 0: continue
                e = max(0., t - c['out']); q = min(1, a / .11); k = p['k'] * (1 + .34 * (1 - q) ** 2 + .13 * math.sin(max(0, a - .09) * 26) * math.exp(-max(0, a - .09) * 11)); y = p['cy'] + 80 * (1 - q) ** 2 + 6 * math.sin(t * 14.24 + n) * (1 - .4 * p['big']); x = p['x']; r = 9 * (1 - q) * (-1) ** n + 1.6 * math.sin(t * 7.12 + n * 1.7)
                k *= 1 + .05 * beat * p['big']
                if e: w = e / .12; r += 40 * w * (-1) ** n; k *= max(.02, 1 - w * w)          # they come up from below and shrink away on the spot: the credit above stays clear
                h, w_ = p['im'].shape; k = min(k, (s.CW - 120) / (w_ - 40)); x = min(max(x, 60 - s.PX + (w_ - 40) * k / 2), s.CW - s.PX - 60 - (w_ - 40) * k / 2); x += s.PX; y += s.PY; M = cv2.getRotationMatrix2D((w_ / 2, h / 2), r, k); M[0, 2] += x - w_ / 2; M[1, 2] += y - h / 2; wa = cv2.warpAffine(p['im'], M, (s.CW, s.CH), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); np.maximum(m, wa, out=m); g[wa > 40] = 255 if p['big'] else 90; any_ = True
        if not any_ or m.max() < 128: return None
        b = (m > 127).astype(np.uint8); fr = m.astype(np.float32) / 255 - .5; d = cv2.distanceTransform(1 - b, cv2.DIST_L2, 5) - cv2.distanceTransform(b, cv2.DIST_L2, 5); d = np.where(np.abs(d) <= 1.01, -fr, d - np.sign(d) * .5); d = cv2.GaussianBlur(d, (0, 0), 1.1); g = cv2.dilate(g, np.ones((25, 25), np.uint8))
        return np.stack([d, g / 255.], -1).astype('f4')

class Film:
    def __init__(s, stage, words, ss=1., only=None):
        s.m = stage; s.ss = ss; s.mats = {}; s.words = Words(stage.cards(words), [w[1] for w in words]); s.only = only
        c = gl.context(); s.txt = c.texture((Words.CW, Words.CH), 2, dtype='f4'); s.txt.filter = (9729, 9729); s.txt.repeat_x = s.txt.repeat_y = False
        s.comp = Pass(_read('comp.glsl').replace('//MASK', _read('seam.glsl')), int(W * ss), int(H * ss)); s.comp.tex[0].filter = (9729, 9729); s.fx = Pass(_read('fxaa.glsl'), int(W * ss), int(H * ss)); s.blank = c.texture((4, 4), 4, dtype='f2')
    def mat(s, n):
        if n not in s.mats: s.mats[n] = Mat(n, s.ss)
        return s.mats[n]
    def uniforms(s, t):
        m = s.m; J, HD, TR, FD, EY, MO = [], [], [], [], [], []
        for a in m.cast(t):
            j, h, tr, f = R.runner(*a['run'], a); J.append(j); HD.append(h); TR.append(tr); FD.append(f); EY.append(a.get('eyes', (0, 0, 0, 0))); MO.append(a.get('mouth', (.4, .6, 0, 0)))
        yaw, pit, dist, ty, roll, fl, tz = m.camera(t); B = R.ry(yaw) @ R.rx(-pit); f = B @ np.array([0, 0, -1.]); r = B @ np.array([1., 0, 0]); up = B @ np.array([0, 1., 0]); tgt = np.array([0, ty, tz]); co = tgt - f * dist; c, q = math.cos(roll), math.sin(roll); r, up = r * c + up * q, up * c - r * q
        ball = m.ball(t); beat = m.beat(t); w = s.words.field(t, beat); D = min(m.WORDS_AT, dist - 1.15); k = D / fl * 2 / H; hw, hh = Words.CW / 2 * k, Words.CH / 2 * k; sw = .13 * math.sin(t * 1.78), .10 * math.sin(t * 2.67 + 1); n = -f + r * sw[0] + up * (sw[1] + .12); n /= np.linalg.norm(n); wr = np.cross(up, n); wr /= np.linalg.norm(wr); wu = np.cross(n, wr); cy = (H / 2 - (m.WORDS_Y + Words.PH / 2)) * k; tc = co + f * D + r * (495 - W / 2) * k + up * cy
        if w is not None: w[:, :, 0] *= k; s.txt.write(np.ascontiguousarray(w[::-1]).tobytes())
        cf = np.stack
        u = dict(uT=t, uS=m.SPEED * t, uBeat=beat, uCo=co, uCr=r, uCu=up, uCf=f, uFl=fl, J=np.concatenate(J), HD=cf([h.T for h in HD]), TR=cf([h.T for h in TR]), FD=np.concatenate(FD), EY=np.array(EY), MO=np.array(MO), uBall=np.array(ball['at']), uRoll=ball['roll'], uBF=ball['face'].T, uBE=np.array(ball['eyes']), uCurl=R.curls(t), uTc=tc, uTr=wr, uTu=wu, uTn=n, uTs=(hw, hh), uTd=.075 if w is not None else 0., uConeOn=1.)
        px = lambda p: (lambda v: np.array([W / 2 + v.dot(r) / v.dot(f) * fl * H / 2, H / 2 + v.dot(up) / v.dot(f) * fl * H / 2]))(np.asarray(p, float) - co)
        u['uA0'] = px(J[0][1]); u['uA1'] = px(J[1][1]); u['uA2'] = px(ball['at'][:3]); return u
    def frame(s, t):
        """The picture at t, BGR uint8."""
        u = s.uniforms(t); seam = s.m.seam(t); tex = dict(uTxt=s.txt)
        if s.only: seam = dict(kind=0, p=0., mats=[s.only])
        u.update(uKind=seam['kind'], uP=seam['p'], uN=len(seam['mats'])); L = []
        for i, n in enumerate(seam['mats']): L.append(s.mat(n).draw(dict(u, uMine=i, uS=u['uS'] * (1. if n == 'vinyl' else getattr(s.m, 'FAST', 1.))), tex))
        u['uR'] = (s.comp.w, s.comp.h); u['uGlow'] = [s.m.GLOW.get(n, 0.) for n in seam['mats']] + [0.] * (10 - len(seam['mats'])) if 'uGlow' in s.comp.prog else None
        if u['uGlow'] is None: u.pop('uGlow')
        s.comp(u, {'uL%d' % i: (L[i] if i < len(L) else s.blank) for i in range(10)}); a = s.fx(dict(uR=(s.comp.w, s.comp.h)), dict(uI=s.comp.tex[0])) and s.fx.read(); g = a[:, :, 3]; im = a[:, :, :3]
        if g.max() > .01:                                                       # light spills from what glows
            q = cv2.resize(im * g[..., None], (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), 5) * .55 + cv2.GaussianBlur(q, (0, 0), 22) * .6; im = im + cv2.resize(q, (im.shape[1], im.shape[0]))
        im = np.clip(im, 0, 1) if im.max() > 1 else im
        if im.shape[0] != H: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
        return (np.clip(im, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8)

def credit(text):
    """The song and the band, small, at the top of every frame: light letters with a dark edge, readable on all nine."""
    from PIL import Image, ImageDraw, ImageFont
    ft = ImageFont.truetype(os.path.join(FONTS, 'Montserrat-ExtraBold.ttf'), 31); im = Image.new('L', (W, 70)); ed = Image.new('L', (W, 70)); w = ft.getlength(text)
    ImageDraw.Draw(im).text((495 - w / 2, 14), text, font=ft, fill=255); ImageDraw.Draw(ed).text((495 - w / 2, 14), text, font=ft, fill=255, stroke_width=5, stroke_fill=255); a = np.array(im, 'f4')[..., None] / 255; e = cv2.GaussianBlur(np.array(ed, 'f4'), (0, 0), 1.6)[..., None] / 255 * .78
    def put(f):
        s = f[196:266].astype('f4'); s = s * (1 - e) + np.array([26, 18, 24]) * e; f[196:266] = (s * (1 - a) + np.array([238, 248, 255]) * a).astype(np.uint8); return f
    return put
