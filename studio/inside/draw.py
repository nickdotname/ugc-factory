"""Draws it with OpenGL, many moments and lights to a picture: the average of e.g. 16 quick drawings, each with its own instant (motion blur), its own point of the lens (depth of field),
its own spot of the big lamp (soft shadows) and its own piece of sky (the dark between the blocks), its own shift under the pixel (clean edges)."""
import numpy as np, moderngl
from inside import scene as Z, story as S
from inside.scene import unit, lin
GL = """
uniform sampler2DShadow uS1, uS2; uniform mat4 uL1, uL2; uniform vec3 uEye, uSun, uSky, uW; uniform vec2 uRes; out vec4 o;
float sh(sampler2DShadow s, mat4 m, vec3 p, vec3 n, vec3 l, float px) { vec3 q = (m * vec4(p + n * .014, 1.)).xyz * .5 + .5; if (abs(q.x - .5) > .495 || abs(q.y - .5) > .495) return 1.; float a = 0.; float r = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) * 6.28; mat2 M = mat2(cos(r), sin(r), -sin(r), cos(r)); for (int i = 0; i < 4; i++) { float k = float(i) * 2.4; a += texture(s, vec3(q.xy + M * vec2(cos(k), sin(k)) * sqrt(float(i) + .5) * px, q.z - .0009)); } return a * .25; }
float soft(vec3 r, vec3 l, vec2 s, float e) { vec3 b = normalize(cross(l, vec3(0., 0., 1.))), c = cross(b, l); float k = dot(r, l); if (k <= 0.) return 0.; vec2 q = abs(vec2(dot(r, b), dot(r, c)) / k); vec2 v = smoothstep(s + e, s - e, q); return v.x * v.y; }
vec3 room(vec3 d) { float h = d.z; return uW * mix(.62, 1.30, smoothstep(-.35, .75, h)) + vec3(.02) ; }
vec3 env(vec3 r, float e) { vec3 c = room(r) * .85; c += vec3(5.2, 5.0, 4.7) * soft(r, normalize(vec3(-.62, .10, .78)), vec2(.34, .42), .04 + e); c += vec3(2.2, 2.3, 2.6) * soft(r, normalize(vec3(.80, -.55, .42)), vec2(.12, .60), .04 + e); c += vec3(1.4) * soft(r, normalize(vec3(.1, .9, .35)), vec2(.7, .10), .05 + e); return c; }
vec3 shade(vec3 p, vec3 n, vec3 c, float rough, float metal, float sss, float glow) {
  vec3 v = normalize(uEye - p); float nl = dot(n, uSun), a = sh(uS1, uL1, p, n, uSun, .0011), b = sh(uS2, uL2, p, n, uSky, .0016); vec3 key = vec3(2.35, 2.22, 2.05); vec3 r = reflect(-v, n); float f0 = mix(.045, .75, metal), fr = f0 + (1. - f0) * pow(1. - max(dot(n, v), 0.), 5.) * (1. - rough * .7);
  float df = max(nl, 0.) * a; df = mix(df, smoothstep(-.6, 1., nl) * mix(a, 1., .35), sss); float ao = b * max(dot(n, uSky), 0.) * 2.;
  if (metal > .5) { float st = .5 + .5 * sin(p.y * 3. + p.z * 2.); vec3 e = mix(vec3(.30, .31, .34), vec3(1.05, 1.06, 1.10), smoothstep(-.35, .75, r.z + .25 * st)); e = mix(e, room(r), .30) + env(r, .06) * .32; e *= .92 + .10 * sin(p.z * 90.) * .12; return e * c * mix(.45, 1., b) * 1.05 + key * pow(max(dot(n, normalize(uSun + v)), 0.), 120.) * a * .5; }          // brushed steel
  vec3 k = c * (1. - metal) * (key * df * .62 + ao * (vec3(.42) + uW * .55) + (vec3(.08) + uW * .13) * (1. + .6 * max(-n.z, 0.))); k += c * c * sss * .22 * (1. - metal); k += env(r, rough * .4) * fr * 1.35 * mix(vec3(1.), c, metal) * mix(.35, 1., b) ; vec3 h = normalize(uSun + v); k += key * pow(max(dot(n, h), 0.), mix(700., 60., rough)) * a * mix(1.2, .25, rough); return k + c * glow * 1.5; }
vec3 tone(vec3 x) { x *= .86; vec3 a = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); return pow(clamp(a, 0., 1.), vec3(1. / 2.2)); }
"""
BV = """#version 330
in vec3 n; in vec3 s; in vec3 c; in vec3 h; in vec4 q; in vec4 k; uniform mat4 uM; uniform float uFlip; out vec3 vp, vn, vc; out float vg; vec3 tr(vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void main() { float r = min(.045, min(h.x, min(h.y, h.z)) * .62); vp = c + tr((h - r) * s + r * n); vn = tr(n); if (uFlip > .5) { vp.z = -vp.z; vn.z = -vn.z; } vc = k.rgb; vg = k.a; gl_Position = uM * vec4(vp, 1.); }"""
BF = "#version 330\nin vec3 vp, vn, vc; in float vg; uniform float uFlip;" + GL + "void main() { if (uFlip > .5 && vp.z > 0.) discard; vec3 p = vp, n = normalize(vn); if (uFlip > .5) { p.z = -p.z; n.z = -n.z; } o = vec4(shade(p, n, vc, .12, 0., .5, vg), 1.); }"
KV = "#version 330\nin vec3 p; in vec3 n; in vec4 k; uniform mat4 uM; uniform float uFlip; out vec3 vp, vn, vq; out vec4 vk; void main() { vp = p; vn = n; vk = k; if (uFlip > .5) { vp.z = -vp.z; vn.z = -vn.z; } gl_Position = uM * vec4(vp, 1.); }"
KF = "#version 330\nin vec3 vp, vn; in vec4 vk; uniform float uFlip;" + GL + "void main() { if (uFlip > .5 && vp.z > 0.) discard; vec3 p = vp, n = normalize(vn); if (uFlip > .5) { p.z = -p.z; n.z = -n.z; } if (dot(n, uEye - p) < 0.) n = -n; float m = vk.a; o = vec4(shade(p, n, vk.rgb, m > .5 ? .16 : .22, m, 0., 0.), 1.); }"
RV = "#version 330\nin vec3 p; uniform mat4 uM; out vec3 vp; void main() { vp = p; gl_Position = uM * vec4(p, 1.); }"
RF = "#version 330\nin vec3 vp; uniform sampler2D uMir; uniform float uSpin; uniform vec3 uLab;" + GL + """
void main() { float r = length(vp.xy), a = atan(vp.y, vp.x) - uSpin; vec3 v = normalize(uEye - vp), n = vec3(0., 0., 1.);
  if (vp.z < -.2) { float d = length(vp.xy); vec3 c = uW * .92; float b = sh(uS2, uL2, vp, n, uSky, .003), s = sh(uS1, uL1, vp, n, uSun, .002); vec3 k = c * (vec3(1.45) * s * .52 + b * 2. * max(uSky.z, 0.) * .36 + .22); vec3 g = room(vec3(0., .3, .25)); o = vec4(mix(k, g, smoothstep(4.2, 9., length(vp.xy - uEye.xy) - 5.2)), 1.); return; }
  bool lab = r < 1.02; float gr = sin(r * 190.) * .5 + .5, band = smoothstep(.02, .0, abs(fract(r * 2.9 + .13) - .5) - .47); vec3 rad = vec3(vp.xy / max(r, 1e-3), 0.); n = lab ? n : normalize(n + rad * (.055 * sin(r * 190.)) * (1. - band)); vec3 c = lab ? uLab : vec3(.012, .012, .016);
  if (lab) { c = mix(c, c * .55, smoothstep(.012, .0, abs(r - .93) - .008)); c = mix(c, vec3(.95), step(abs(sin(a * .5)), .10) * step(.45, r) * step(r, .86)); if (r < .07) c = vec3(.02); }
  float rough = lab ? .45 : .22; vec3 k = shade(vp, n, c, rough, 0., 0., 0.); vec2 u = gl_FragCoord.xy / uRes; vec3 m = vec3(0.); for (int i = -2; i <= 2; i++) m += texture(uMir, u + vec2(0., float(i)) * .0035 * (lab ? 2. : 1.) + n.xy * .05).rgb; m /= 5.; vec4 mm = texture(uMir, u + n.xy * .05); float fr = .05 + .95 * pow(1. - max(dot(n, v), 0.), 5.); k += m * (lab ? .10 : .30 + fr) * .8;
  vec3 t = normalize(vec3(-vp.y, vp.x, 0.)); vec3 h = normalize(uSun + v); float an = pow(max(0., 1. - pow(dot(h, rad), 2.)), 90.); if (!lab) k += vec3(.30, .29, .32) * an * sh(uS1, uL1, vp, vec3(0., 0., 1.), uSun, .0011) * (.5 + .5 * gr); o = vec4(k, 1.); }"""
DV = "#version 330\nin vec3 n; in vec3 s; in vec3 c; in vec3 h; in vec4 q; uniform mat4 uM; vec3 tr(vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); } void main() { float r = min(.045, min(h.x, min(h.y, h.z)) * .62); gl_Position = uM * vec4(c + tr((h - r) * s + r * n), 1.); }"
D2 = "#version 330\nin vec3 p; uniform mat4 uM; void main() { gl_Position = uM * vec4(p, 1.); }"
QV = "#version 330\nin vec2 p; out vec2 u; void main() { u = p * .5 + .5; gl_Position = vec4(p, .99999, 1.); }"
QF = "#version 330\nin vec2 u; uniform vec3 uF, uR, uU; uniform vec2 uT;" + GL + "void main() { vec2 q = u * 2. - 1.; o = vec4(room(normalize(uF + uR * q.x * uT.x + uU * q.y * uT.y)), 1.); }"
AF = "#version 330\nin vec2 u; uniform sampler2D uC; out vec4 o; void main() { o = vec4(min(texture(uC, u).rgb, vec3(6.)), 1.); }"
TF = "#version 330\nin vec2 u; uniform sampler2D uC; uniform float uN;" + GL + "void main() { vec3 c = texture(uC, u).rgb / uN; vec2 q = u * 2. - 1.; c *= 1. - .16 * smoothstep(.6, 1.5, length(q * vec2(.8, .9))); o = vec4(tone(c), 1.); }"


def block():
    """a box with round edges: directions n and which side s of the box each corner of the net belongs to"""
    g = [(-1, -1), (-.414, -1), (0, -1), (0, 1), (.414, 1), (1, 1)]; N, Sg, F = [], [], []
    for ax in range(3):
        for sd in (-1, 1):
            o = len(N)
            for a, sa in g:
                for b, sb in g: v = np.zeros(3); s = np.zeros(3); v[ax], v[(ax + 1) % 3], v[(ax + 2) % 3] = sd, a, b; s[ax], s[(ax + 1) % 3], s[(ax + 2) % 3] = sd, sa, sb; N.append(unit(v)); Sg.append(s)
            for i in range(5):
                for j in range(5): p = o + i * 6 + j; F += [[p, p + 6, p + 7], [p, p + 7, p + 1]]
    return np.concatenate([np.array(N), np.array(Sg)], 1).astype('f4'), np.array(F, 'i4')


def knife_mesh():
    """a cook's knife: the edge's middle at the origin, the point towards +y, the edge down. rows: place, normal, colour + metal"""
    out, F, o = [], [], 0
    def grid(P, col, metal):
        nonlocal o
        a, b = P.shape[:2]; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); n = unit(np.cross(du, dv)); out.append(np.concatenate([P.reshape(-1, 3), n.reshape(-1, 3), np.tile([*col, metal], (a * b, 1))], 1)); i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); p = (o + i * b + j).ravel(); F.append(np.concatenate([np.stack([p, p + 1, p + b + 1], 1), np.stack([p, p + b + 1, p + b], 1)])); o += a * b
    y = np.linspace(-1.25, 1.55, 90); u = (y + 1.25) / 2.8; low = .30 * np.clip((u - .62) / .38, 0, 1) ** 2.2; top = .74 - .44 * np.clip((u - .45) / .55, 0, 1) ** 1.9; th = .034 * (1 - .55 * u)
    for s in (-1, 1): v = np.linspace(0, 1, 14); prof = np.where(v < .22, v / .22 * .55, .55 + .45 * (v - .22) / .78); grid(np.stack([np.stack([s * th * p, y, low + (top - low) * w], 1) for w, p in zip(v, prof)], 1), (.80, .82, .86), 1.)
    grid(np.stack([np.stack([-th, y, top], 1), np.stack([th, y, top], 1)], 1), (.80, .82, .86), 1.)
    def tube(ys, rx, rz, zc, col, metal): a = np.linspace(0, 2 * np.pi, 33); c, s = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6; grid(np.stack([np.stack([rx * k, ys, zc + rz * m], 1) for k, m in zip(c, s)], 1), col, metal)
    t = np.linspace(0, 1, 9); tube(-1.42 + .20 * t, .075 + 0 * t, .20 + .10 * t ** 2, .50 + 0 * t, (.80, .82, .86), 1.); t = np.linspace(0, 1, 40); e = np.sqrt(np.clip(1 - np.maximum(0, (.06 - t) / .06) ** 2, 0, 1)); tube(-2.95 + 1.55 * t, .10 * e + .002, (.185 - .035 * np.sin(np.pi * t)) * e + .002, .49 - .05 * (1 - t) ** 2, lin('#1b1420'), 0.)
    for yy in (-2.55, -2.15, -1.72):
        for s in (-1, 1): a = np.linspace(0, 2 * np.pi, 25); grid(np.stack([np.stack([np.full(25, s * .104), yy + r * np.cos(a), .475 + r * np.sin(a)], 1) for r in (.001, .042)], 1), lin('#e0b050'), 1.)
    return np.concatenate(out).astype('f4'), np.concatenate(F).astype('i4')


class World:
    def __init__(s, W=1080, H=1920):
        try: s.x = moderngl.create_standalone_context(backend='egl')
        except Exception: s.x = moderngl.create_standalone_context()
        c = s.x; s.W, s.H = W, H; P = lambda v, f: c.program(vertex_shader=v, fragment_shader=f); E = '#version 330\nvoid main() {}'; s.P = dict(b=P(BV, BF), k=P(KV, KF), r=P(RV, RF), bg=P(QV, QF), add=P(QV, AF), tone=P(QV, TF), db=P(DV, E), dk=P(D2, E))
        s.t = c.texture((W, H), 4, dtype='f2'); s.f = c.framebuffer([s.t], c.depth_renderbuffer((W, H))); s.m = c.texture((W // 2, H // 2), 4, dtype='f2'); s.fm = c.framebuffer([s.m], c.depth_renderbuffer((W // 2, H // 2))); s.m.repeat_x = s.m.repeat_y = False; s.a = c.texture((W, H), 4, dtype='f4'); s.fa = c.framebuffer([s.a]); s.o = c.texture((W, H), 3, dtype='f1'); s.fo = c.framebuffer([s.o]); s.sh = []
        for q in (2048, 1024): d = c.depth_texture((q, q)); d.compare_func = '<='; d.filter = (moderngl.LINEAR, moderngl.LINEAR); s.sh.append((d, c.framebuffer(depth_attachment=d)))
        V, F = block(); vb, ib = c.buffer(V.tobytes()), c.buffer(F.tobytes()); s.I = c.buffer(reserve=14 * 4 * 1200, dynamic=True); s.vb = c.vertex_array(s.P['b'], [(vb, '3f 3f', 'n', 's'), (s.I, '3f 3f 4f 4f/i', 'c', 'h', 'q', 'k')], ib); s.vdb = c.vertex_array(s.P['db'], [(vb, '3f 3f', 'n', 's'), (s.I, '3f 3f 4f 16x/i', 'c', 'h', 'q')], ib)
        s.KV, F = knife_mesh(); s.K = c.buffer(reserve=s.KV.nbytes, dynamic=True); ib = c.buffer(F.tobytes()); s.vk = c.vertex_array(s.P['k'], [(s.K, '3f 3f 4f', 'p', 'n', 'k')], ib); s.vdk = c.vertex_array(s.P['dk'], [(s.K, '3f 28x', 'p')], ib)
        R = 2.75; a = np.linspace(0, 2 * np.pi, 181); ring = lambda r, z: np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1); q = [np.zeros((181, 3)), ring(R, 0.), ring(R, -.07), ring(R - .02, -.10)]; tri = []
        for u, v in zip(q, q[1:]):
            for i in range(180): tri += [u[i], v[i], v[i + 1], u[i], v[i + 1], u[i + 1]]
        g = 40.; z = -.32; tri += [(-g, -g, z), (g, -g, z), (g, g, z), (-g, -g, z), (g, g, z), (-g, g, z)]; rb = c.buffer(np.array(tri, 'f4').tobytes()); s.vr = c.vertex_array(s.P['r'], [(rb, '3f', 'p')]); s.vdr = c.vertex_array(s.P['dk'], [(rb, '3f', 'p')]); qb = c.buffer(np.float32([-1, -1, 1, -1, -1, 1, 1, 1]).tobytes()); s.q = {k: c.vertex_array(s.P[k], [(qb, '2f', 'p')]) for k in ('bg', 'add', 'tone')}

    def light(s, d, w): a = unit(np.cross([0, 1., .01], d)); b = np.cross(d, a); M = np.eye(4); M[:3, :3] = [a / w, b / w, -np.asarray(d) / 14.]; return M.T.astype('f4').tobytes()

    def draw(s, t, n=16, shutter=.5):
        """the picture at second t: n drawings over `shutter` of a frame"""
        c = s.x; H2 = lambda i, b: sum(((i // b ** k) % b) / b ** (k + 1) for k in range(10)); s.fa.use(); s.fa.clear(0, 0, 0, 0)
        for i in range(n):
            a1, a2, a3, a4 = (H2(i + 1, 2), H2(i + 1, 3), H2(i + 1, 5), H2(i + 1, 7)); I, w, spin, (kp, kq) = Z.scene(min(t + (i + .5) / n * shutter / 30, S.DUR - 1e-4)); eye, at, fov = Z.camera(t); f = unit(at - eye); r = unit(np.cross(f, [0, 0, 1.])); u = np.cross(r, f); foc = np.linalg.norm(at - eye); ap = .045 * np.sqrt(a1); e2 = eye + r * ap * np.cos(6.283 * a2) + u * ap * np.sin(6.283 * a2); f2 = unit(eye + f * foc - e2); r2 = unit(np.cross(f2, [0, 0, 1.])); u2 = np.cross(r2, f2)
            ta = np.tan(np.radians(fov) / 2); asp = s.W / s.H; V = np.eye(4); V[:3, :3] = [r2, u2, -f2]; V[:3, 3] = -V[:3, :3] @ e2; Q = np.zeros((4, 4)); Q[0, 0] = 1 / (ta * asp); Q[1, 1] = 1 / ta; Q[2, 2] = -(60.5) / 59.5; Q[2, 3] = -2 * 60 * .5 / 59.5; Q[3, 2] = -1; Q[0, 2] = -(a3 - .5) * 2 / s.W; Q[1, 2] = -(a4 - .5) * 2 / s.H; M = (Q @ V).T.astype('f4').tobytes()
            sun = unit(np.array([-.50, -.10, .86]) + .16 * np.array([a3 - .5, a4 - .5, 0]) * 2); z_ = np.sqrt(a4 * .94 + .06); q_ = 6.283 * a1; sky = np.array([np.sqrt(1 - z_ ** 2) * np.cos(q_), np.sqrt(1 - z_ ** 2) * np.sin(q_), z_]); I = I[:1200].astype('f4'); m = len(I); K = s.KV.copy(); K[:, :3] = Z.turn(kq, s.KV[:, :3].astype(float)) + kp; K[:, 3:6] = Z.turn(kq, s.KV[:, 3:6].astype(float)); s.K.write(K.tobytes())
            if m: s.I.write(I.tobytes())
            L = [s.light(sun, 4.2), s.light(sky, 4.6)]; c.enable(moderngl.DEPTH_TEST)
            for (d, fb), l in zip(s.sh, L):
                fb.use(); fb.clear(depth=1.); s.P['db']['uM'].write(l); s.P['dk']['uM'].write(l); s.vdk.render(); s.vdr.render()
                if m: s.vdb.render(instances=m)
            s.sh[0][0].use(0); s.sh[1][0].use(1); U = dict(uS1=0, uS2=1, uMir=2, uC=3, uEye=tuple(e2), uSun=tuple(sun), uSky=tuple(sky), uW=tuple(w), uLab=tuple(np.clip(w * .8 + .02, 0, 1)), uSpin=spin, uF=tuple(f2), uR=tuple(r2), uU=tuple(u2), uT=(ta * asp, ta), uN=float(n))
            for p in s.P.values():
                for k, v in U.items():
                    if k in p: p[k].value = v
                for k, l in (('uM', M), ('uL1', L[0]), ('uL2', L[1])):
                    if k in p and p is not s.P['db'] and p is not s.P['dk']: p[k].write(l)
            for fb, flip in ((s.fm, 1.), (s.f, 0.)):
                fb.use(); fb.clear(0, 0, 0, 0); [p.__setitem__('uRes', (float(fb.width), float(fb.height))) for p in (s.P['r'],)]; s.P['b']['uFlip'].value = s.P['k']['uFlip'].value = flip
                if m: s.vb.render(instances=m)
                s.vk.render()
                if not flip: s.m.use(2); s.vr.render(); c.depth_func = '<='; s.q['bg'].render(moderngl.TRIANGLE_STRIP); c.depth_func = '<'
            s.fa.use(); c.disable(moderngl.DEPTH_TEST); c.enable(moderngl.BLEND); c.blend_func = moderngl.ONE, moderngl.ONE; s.t.use(3); s.q['add'].render(moderngl.TRIANGLE_STRIP); c.disable(moderngl.BLEND)
        s.fo.use(); s.a.use(3); s.q['tone'].render(moderngl.TRIANGLE_STRIP); return np.frombuffer(s.fo.read(components=3, alignment=1), np.uint8).reshape(s.H, s.W, 3)[::-1].copy()
