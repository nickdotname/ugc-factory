"""Draws the nightly lyric film: studio/materials/film.py with a scene of its own for every bar (the props it needs compiled in, a place) and
words that act. A scene's shader is made when it is first seen and let go when it has passed."""
import math, os
import numpy as np, cv2
from materials import film as F
from . import stage as S
HERE = os.path.dirname(os.path.abspath(__file__)); _rd = lambda n: open(os.path.join(HERE, n), encoding='utf-8').read()
NP = 4                                                                  # props in one scene at most, and one kind that rains

def glsl(kinds, rain, world):
    """The props pass for one scene: only what it shows, each in its own slot."""
    o = ''.join('#define K_%s\n' % k for k in sorted({k for k in kinds + [rain] if k})) + _rd('props.glsl').replace('void prop(int i,vec3 q,float x,inout vec3 h);', '')
    o += 'uniform vec4 uPA[5]; uniform vec4 uPQ[5]; uniform mat3 uPM[5];\n'                # place and size; squash and the number that moves it; how it is turned
    b = ''
    for i, k in enumerate(kinds):
        b += '{ vec3 d=p-uPA[%d].xyz; float s=uPA[%d].w; if(s>.004){ vec3 z=uPQ[%d].xyz; float b=length(d)-1.45*s*max(z.x,max(z.y,z.z)); if(b>.25){ if(b<r.x) r=vec3(b,0,0); } else { vec3 h=vec3(9.,0,0); %s((d*uPM[%d])/(s*z),uPQ[%d].w,h); float m=h.x*s*min(z.x,min(z.y,z.z)); if(m<r.x) r=vec3(m,h.y,%d.); } } }\n' % (i, i, i, k, i, i, 80 + i)
    if rain:                                                            # one prop many times over, falling through a grid; none lands on their faces
        b += '''if(uPA[4].w>.004){ const float C=1.55; vec3 w=p+vec3(0,uPA[4].y,uPA[4].z); vec3 i=floor(w/C), q=w-(i+.5)*C; float a=h1(i.x*7.+i.y*31.+i.z*3.), e=h1(i.x*13.+i.y*5.+i.z*17.); vec3 m=.75-abs(q); float g=min(m.x,min(m.y,m.z))+.06;
  float cx=(i.x+.5)*C, cz=(i.z+.5)*C-uPA[4].z; float D=g; if(abs(cx)>1.3||abs(cz)>1.3){ if(cz<2.4&&a<.72){ q-=vec3(a-.36,e-.5,.5*(a+e)-.4)*.42; mat2 u=rot((uT*2.+a*20.)*uPA[4].x), v=rot(e*6.+uT*1.5); q.xz=u*q.xz; q.xy=v*q.xy; vec3 h=vec3(9.,0,0); float s=uPA[4].w; %s(q/s,uPQ[4].w,h); D=min(g,h.x*s*.95); if(h.x*s*.95<r.x&&D==h.x*s*.95) r=vec3(D,h.y,84.); } } if(D<r.x) r=vec3(max(D,.02),0,0); }\n''' % rain
    o += 'void props(vec3 p,inout vec3 r){\n' + b + '}\nvec3 propL(vec3 p,int i){ if(i>3){ return mod(p+vec3(0,uPA[4].y,uPA[4].z),1.55)-.775; } return (p-uPA[i].xyz)*uPM[i]; }\n'
    return o + ('#undef G\n' + _rd('worlds.glsl') if world else '')


class Words(F.Words):
    """The same card, but a word that means something does it: it falls off, shakes, spins, swells."""
    def __init__(s, cards, times): super().__init__(cards, times); [p.update(fx=c.get('fx', {}).get(p['i'])) for c in s.cards for p in c['P']]; [d.update(way=c.get('way', 'pop')) for d, c in zip(s.cards, cards)]
    def field(s, t, beat):
        m = np.zeros((s.CH, s.CW), np.uint8); g = np.zeros((s.CH, s.CW), np.uint8); hit = False
        for c in s.cards:
            if not (c['t0'] - .06 <= t < c['out'] + .12): continue
            for n, p in enumerate(c['P']):
                a = t - s.times[p['i']] + .05
                if a <= 0: continue
                e = max(0., t - c['out']); q = min(1, a / .11); u = 1 - q; way = c['way']; sg = (-1) ** n; k = p['k'] * (1 + .13 * math.sin(max(0, a - .09) * 26) * math.exp(-max(0, a - .09) * 11)); y = p['cy'] + 6 * math.sin(t * 14.24 + n) * (1 - .4 * p['big']); x = p['x']; r = 1.6 * math.sin(t * 7.12 + n * 1.7)
                if way == 'pop': k *= 1 + .34 * u * u; y += 80 * u * u; r += 9 * u * sg
                elif way == 'slam': k *= 1 + 1.3 * u * u; r += 14 * u * sg
                elif way == 'side': x += sg * 520 * u * u; r += 22 * u * sg
                else: y -= 150 * u * u; r -= 12 * u * sg
                k *= 1 + .05 * beat * p['big']; f = p['fx']; b = a - .16
                if f and b > 0:
                    v = min(1, b / .5); v = v * v * (3 - 2 * v)
                    if f == 'fall': d = max(0, b - .12); y += min(700, 1500 * d * d); r += 70 * d * sg
                    elif f == 'up': y -= 24 * v; k *= 1 + .06 * v; r += 6 * math.sin(b * 9)
                    elif f == 'shake': x += 9 * math.sin(b * 71) * math.exp(-b * 1.2); y += 7 * math.sin(b * 83 + 1) * math.exp(-b * 1.2); r += 3 * math.sin(b * 60) * math.exp(-b)
                    elif f == 'grow': k *= 1 + .09 * v + .03 * math.sin(b * 12)
                    elif f == 'spin': r += 360 * v
                    elif f == 'flip': k *= max(.06, abs(math.cos(math.pi * v)))
                    elif f == 'sway': r += 11 * math.sin(b * 6.5); y += 10 * math.sin(b * 4)
                    elif f == 'beat': k *= 1 + .16 * beat
                    elif f == 'slam': y += 16 * math.exp(-b * 9) * math.sin(b * 60); r += -7 * v
                    elif f == 'lean': r += 7 * math.sin(b * 14); x += 26 * math.sin(b * 7)
                if e: w = e / .12; r += 40 * w * sg; k *= max(.02, 1 - w * w)
                h, w_ = p['im'].shape; k = min(k, (s.CW - 120) / (w_ - 40)); lo = 60 - s.PX + (w_ - 40) * k / 2; x = min(max(x, lo), s.CW - 2 * s.PX - lo); x += s.PX; y += s.PY
                if y > s.CH + 200: continue
                M = cv2.getRotationMatrix2D((w_ / 2, h / 2), r, k); M[0, 2] += x - w_ / 2; M[1, 2] += y - h / 2; wa = cv2.warpAffine(p['im'], M, (s.CW, s.CH), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); np.maximum(m, wa, out=m); g[wa > 40] = 255 if p['big'] else 90; hit = True
        if not hit or m.max() < 128: return None                          # a word shrunk to nothing has no edge to measure from: the whole card would fill
        b = (m > 127).astype(np.uint8); fr = m.astype(np.float32) / 255 - .5; d = cv2.distanceTransform(1 - b, cv2.DIST_L2, 5) - cv2.distanceTransform(b, cv2.DIST_L2, 5); d = np.where(np.abs(d) <= 1.01, -fr, d - np.sign(d) * .5); d = cv2.GaussianBlur(d, (0, 0), 1.1); g = cv2.dilate(g, np.ones((25, 25), np.uint8))
        return np.stack([d, g / 255.], -1).astype('f4')


class Film(F.Film):
    KIND = dict(vinyl=6, stitch=1, sushi=2, chalk=3, lava=4, xray=5, balloon=6, circuit=7, felt=8)      # how a new scene comes in: the material's own way (materials/seam.glsl)
    def __init__(s, stage, mat, ss=1.):
        super().__init__(stage, stage.words, ss); s.words = Words(stage.cards(stage.words), [w[1] for w in stage.words]); s.name = mat; s.base = [F.Mat(mat, ss, *s._src(None))] ; s.base.append(None); s.live = {}
    def _src(s, sh):
        k, rn, w, ball = ([], None, 0, True) if sh is None else (sh.kinds, sh.rain, sh.world, sh.ball)
        return glsl(k, rn, w), '#define PROPS\n' + ('#define GWORLD\n#define WORLD %d\n' % w if w else '') + ('' if ball else '#define NOBALL\n')
    def shot(s, i, slot):
        if i not in s.live:
            for k in [k for k, (m, q) in s.live.items() if q == slot]: m = s.live.pop(k)[0]; m.cone.prog.release(); m.geo.prog.release()
            if s.base[slot] is None: b = s.base[0]; s.base[1] = F.Mat(s.name, s.ss, *s._src(None))
            s.live[i] = (F.Mat(s.name, s.ss, *s._src(s.m.shots[i]), like=s.base[slot]), slot)
        return s.live[i][0]
    def frame(s, t):
        """The picture at t, BGR uint8."""
        u = s.uniforms(t); i, j, p = s.m.at(t); L = []; ids = [i] if j is None else [i, j]; tex = dict(uTxt=s.txt)
        u.update(uKind=s.KIND[s.name] if j is not None else 0, uP=p, uN=len(ids))
        if j is None or not s.m.shots[j].ball: u['uA2'] = np.array([540., 1000.])       # where a scene blows up from when no ball is there; set before anything is masked by it
        for n, k in enumerate(ids):
            slot = s.live[k][1] if k in s.live else (1 - s.live[ids[1 - n]][1] if len(ids) > 1 and ids[1 - n] in s.live else k % 2)
            v = s.m.place(k, t); L.append(s.shot(k, slot).draw(dict(u, uMine=n, uS=v['uS'], uPA=v['PA'], uPQ=v['PQ'], uPM=v['PM']), tex))
        u['uR'] = (s.comp.w, s.comp.h)
        if 'uGlow' in s.comp.prog: u['uGlow'] = [S.GLOW.get(s.name, 0.)] * 10
        s.comp(u, {'uL%d' % n: (L[n] if n < len(L) else s.blank) for n in range(10)}); s.fx(dict(uR=(s.comp.w, s.comp.h)), dict(uI=s.comp.tex[0])); a = s.fx.read(); g = a[:, :, 3]; im = a[:, :, :3]
        if g.max() > .01:
            q = cv2.resize(im * g[..., None], (F.W // 4, F.H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), 5) * .55 + cv2.GaussianBlur(q, (0, 0), 22) * .6; im = im + cv2.resize(q, (im.shape[1], im.shape[0]))
        if im.shape[0] != F.H: im = cv2.resize(im, (F.W, F.H), interpolation=cv2.INTER_AREA)
        return (np.clip(im, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8)
