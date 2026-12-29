"""Draws The Eater with OpenGL (Mesa's software one is enough): glossy blocks in one soft key light with a real shadow, shade and borrowed colour from the neighbours' heights, two soft boxes in the reflections."""
import numpy as np, moderngl
from afterhours.geo import unit
from eater import film as Fm
LIGHT = """
uniform sampler2DShadow uSh; uniform sampler2D uH, uCb; uniform mat4 uL; uniform vec3 uEye, uSun; uniform vec4 uBlob; uniform float uDone, uB; uniform vec2 uN;
vec2 cell(vec2 p) { return (p / uB + uN * .5) / uN; }
float shadow(vec3 p, vec3 n) { vec4 q = uL * vec4(p + n * .012, 1.); vec3 s = q.xyz * .5 + .5; if (abs(s.x - .5) > .5 || abs(s.y - .5) > .5) return 1.; float a = 0.; vec2 e = vec2(1.6 / 3072.); float r = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) * 6.28; mat2 m = mat2(cos(r), sin(r), -sin(r), cos(r));
  for (int i = 0; i < 9; i++) { float k = float(i) * 2.399; a += texture(uSh, vec3(s.xy + m * vec2(cos(k), sin(k)) * sqrt(float(i) + .5) * e * 1.5, s.z - .0012)); } return a / 9.; }
vec3 bg(vec3 d) { vec3 broke = mix(vec3(.050, .012, .105), vec3(.008, .004, .032), smoothstep(-.02, .6, d.z)), good = mix(vec3(.80, .50, .055), vec3(.62, .36, .04), smoothstep(0., .6, d.z)); vec3 mid = mix(vec3(.010, .085, .30), vec3(.004, .030, .13), smoothstep(-.02, .6, d.z)); return uDone < .55 ? mix(broke, mid, smoothstep(.05, .55, uDone)) : mix(mid, good, smoothstep(.75, 1., uDone)); }
float box3(vec3 r, vec3 l, vec3 a, vec2 s) { vec3 b = normalize(cross(l, a)), c = cross(b, l); float k = dot(r, l); if (k <= 0.) return 0.; vec2 q = vec2(dot(r, b), dot(r, c)) / k; vec2 e = smoothstep(s, s * .62, abs(q)); return e.x * e.y; }
vec3 env(vec3 r, float rough) { vec3 c = mix(vec3(.05, .05, .09), vec3(.20, .22, .32), smoothstep(-.1, 1., r.z)); c += vec3(3.4, 3.2, 2.9) * box3(r, normalize(vec3(-.55, .35, .80)), vec3(0., 0., 1.), vec2(.42 + rough, .30 + rough)); c += vec3(.75, .95, 1.4) * box3(r, normalize(vec3(.80, -.45, .45)), vec3(0., 0., 1.), vec2(.30 + rough, .55 + rough)); return c; }
vec3 lit(vec3 p, vec3 n, vec3 c, float rough, float occ, vec3 borrow, float sss) {
  vec3 v = normalize(uEye - p); float nl = dot(n, uSun), sh = shadow(p, n); float df = mix(max(nl, 0.), smoothstep(-.45, 1., nl), sss) * mix(sh, 1., .15 * sss); vec3 key = vec3(1.62, 1.50, 1.32), fill = vec3(.22, .28, .42) * smoothstep(-.6, 1., dot(n, normalize(vec3(.7, -.6, .5)))), sky = mix(vec3(.11, .10, .18), vec3(.28, .31, .42), n.z * .5 + .5);
  vec3 o = c * (key * df + (fill + sky) * occ + borrow * (1. - .6 * n.z) * .9); vec3 r = reflect(-v, n); float fr = .04 + .96 * pow(1. - max(dot(n, v), 0.), 5.) * (1. - rough); o += env(r, rough) * fr * mix(.35, 1., occ) * 1.25 * mix(.45, 1., sh); vec3 h = normalize(uSun + v); float g = pow(max(dot(n, h), 0.), mix(420., 40., rough)); o += key * g * sh * mix(1.0, .22, rough); return o; }
vec3 film(vec3 x) { x *= 1.02; x = max(x, 0.); vec3 a = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); a = pow(clamp(a, 0., 1.), vec3(1. / 2.2)); float l = dot(a, vec3(.3, .59, .11)); return clamp(l + (a - l) * 1.07, 0., 1.); }
uniform vec2 uRes; out vec4 o;
void show(vec3 c, vec3 p) { float d = length(p - uEye); vec3 dir = (p - uEye) / d; c = mix(c, bg(dir), smoothstep(6.5, 14., d) * smoothstep(.45, .12, -dir.z)); vec2 q = gl_FragCoord.xy / uRes * 2. - 1.; c *= 1. - .24 * smoothstep(.55, 1.5, length(q * vec2(.8, .9))); o = vec4(film(c), 1.); }
"""
BV = """#version 330
in vec3 p; in vec3 n; in vec3 c; in vec3 h; in vec4 r; in vec4 k; uniform mat4 uM; out vec3 vp; out vec3 vl; flat out vec3 fh; flat out vec4 fr; flat out vec4 fk; out vec3 fn;
vec3 turn(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void main() { vec4 q = normalize(r); vl = p * h; fh = h; fr = q; fk = k; fn = n; vp = c + turn(q, vl); gl_Position = uM * vec4(vp, 1.); }"""
BF = """#version 330
in vec3 vp; in vec3 vl; flat in vec3 fh; flat in vec4 fr; flat in vec4 fk; in vec3 fn;""" + LIGHT + """
vec3 turn(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
void main() { float b = min(.013, fh.x * .4); vec3 q = vl - clamp(vl, -(fh - b), fh - b); vec3 n = normalize(q + fn * .0015); n = normalize(turn(fr, n));          // a round edge, worked out from how near it is
  float occ = 1.; vec3 bo = vec3(0.); float w = 0.; vec2 u = cell(vp.xy); for (int i = 0; i < 12; i++) { float a = float(i) * 2.399 + 1., R = (.7 + 1.05 * float(i) * .42); vec2 d = vec2(cos(a), sin(a)) * R / uN; float hh = texture(uH, u + d).r - vp.z; float s = hh / (R * uB); float k = clamp(s, 0., 1.4) / (1. + .15 * R); occ -= .085 * k; if (s > 0.) { bo += texture(uCb, u + d).rgb * k; w += 1.; } }
  float bl = length(vp.xy - uBlob.xy) / (uBlob.z * 1.15); occ *= 1. - .62 * exp(-bl * bl * 1.6) * exp(-uBlob.w * 1.6) * step(vp.z, uBlob.w + uBlob.z); occ = clamp(occ, .10, 1.); show(lit(vp, n, fk.rgb, .22, occ, bo * .16, 0.), vp); }"""
TV = """#version 330
in vec3 p; in vec3 n; in vec3 c; in vec3 l; in vec4 g; uniform mat4 uM; out vec3 vp; out vec3 vn; out vec3 vc; out vec3 vl; out vec4 vg; void main() { vp = p; vn = n; vc = c; vl = l; vg = g; gl_Position = uM * vec4(p, 1.); }"""
TF = """#version 330
in vec3 vp; in vec3 vn; in vec3 vc; in vec3 vl; in vec4 vg; uniform vec3 uGaze; uniform vec3 uRed;""" + LIGHT + """
void main() { vec3 n = normalize(vn), c = vc; float rough = vg.x, sss = .55; if (dot(n, vp - uEye) > 0.) n = -n;
  if (abs(vg.y) > .5) { vec3 l = normalize(vl); vec3 g = normalize(vec3(uGaze.x - vg.y * .13, 1., uGaze.y + .10)); float d = dot(l, g), w = fwidth(d); float pu = smoothstep(.885 - w, .885 + w, d); c = mix(c, vec3(.012, .010, .02), pu); vec3 g2 = normalize(g + vec3(-.16, 0., .20)); float d2 = dot(l, g2); c = mix(c, vec3(1.3), smoothstep(.985, .988, d2)); rough = .05; sss = .3; float lid = dot(l, normalize(vec3(vg.y * -.35 * smoothstep(.2, .5, uGaze.z), -.62, .80))) - mix(1.2, -.42, uGaze.z), lw = fwidth(lid); float s = smoothstep(-lw, lw, lid); c = mix(c, uRed * .86, s); c *= 1. - .6 * exp(-pow(lid / .035, 2.)) * step(.02, uGaze.z); rough = mix(rough, .30, s); }
  float occ = mix(.45, 1., smoothstep(-1., .35, n.z)); show(lit(vp, n, c, rough, occ, texture(uCb, cell(vp.xy)).rgb * .22 * (1. - n.z), sss), vp); }"""
DV = "#version 330\nin vec3 p; uniform mat4 uM; void main() { gl_Position = uM * vec4(p, 1.); }"
DB = """#version 330
in vec3 p; in vec3 c; in vec3 h; in vec4 r; uniform mat4 uM; vec3 turn(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); } void main() { gl_Position = uM * vec4(c + turn(normalize(r), p * h), 1.); }"""
SV = "#version 330\nin vec2 p; out vec2 q; void main() { q = p; gl_Position = vec4(p, .9999, 1.); }"
SF = "#version 330\nin vec2 q; uniform vec3 uF, uR, uU; uniform vec2 uT;" + LIGHT + "void main() { vec3 d = normalize(uF + uR * q.x * uT.x + uU * q.y * uT.y); if (d.z < -.02) { vec3 p = uEye + d * (-.12 - uEye.z) / d.z; show(vec3(.012, .009, .02), p); } else show(bg(d), uEye + d * 99.); }"


class World:
    def __init__(s, W=1080, H=1920, ss=2.):
        try: s.x = moderngl.create_standalone_context(backend='egl')
        except Exception: s.x = moderngl.create_standalone_context()
        c = s.x; s.W, s.H, s.w, s.h = W, H, int(W * ss) // 2 * 2, int(H * ss) // 2 * 2; s.t = c.texture((s.w, s.h), 3, dtype='f1'); s.fb = c.framebuffer([s.t], c.depth_renderbuffer((s.w, s.h))); s.sh = c.depth_texture((3072, 3072)); s.sh.compare_func = '<='; s.sh.filter = (moderngl.LINEAR, moderngl.LINEAR); s.sh.repeat_x = s.sh.repeat_y = False; s.fs = c.framebuffer(depth_attachment=s.sh)
        s.P = {k: c.program(vertex_shader=a, fragment_shader=b) for k, (a, b) in dict(b=(BV, BF), t=(TV, TF), s=(SV, SF), db=(DB, '#version 330\nvoid main() {}'), d=(DV, '#version 330\nvoid main() {}')).items()}
        V, N = [], []
        for a in range(3):
            for sg in (-1, 1):
                if a == 2 and sg < 0: pass
                n = np.zeros(3); n[a] = sg; u = np.roll(np.abs(n), 1); v = np.cross(n, u); q = [n - u - v, n + u - v, n + u + v, n - u + v]; V += [q[0], q[1], q[2], q[0], q[2], q[3]]; N += [n] * 6
        s.vb = c.buffer(np.concatenate([np.array(V), np.array(N)], 1).astype('f4').tobytes()); s.ib = c.buffer(reserve=14 * 4 * 60000, dynamic=True); s.ab = c.vertex_array(s.P['b'], [(s.vb, '3f 3f', 'p', 'n'), (s.ib, '3f 3f 4f 4f/i', 'c', 'h', 'r', 'k')]); s.adb = c.vertex_array(s.P['db'], [(s.vb, '3f 12x', 'p'), (s.ib, '3f 3f 4f 16x/i', 'c', 'h', 'r')])
        s.q = c.vertex_array(s.P['s'], [(c.buffer(np.float32([-1, -1, 1, -1, -1, 1, 1, 1]).tobytes()), '2f', 'p')]); s.th = c.texture((Fm.NX, Fm.NY), 1, dtype='f4'); s.tc = c.texture((Fm.NX, Fm.NY), 3, dtype='f4')
        for t in (s.th, s.tc): t.repeat_x = t.repeat_y = False

    def draw(s, S, I, H, C, body):
        import cv2
        c = s.x; eye = np.asarray(S['eye'], float); r, u, f = S['cam']; ta = np.tan(np.radians(S['fov']) / 2); asp = s.w / s.h; n_, f_ = .15, 60.; V = np.eye(4); V[:3, :3] = [r, u, -f]; V[:3, 3] = -V[:3, :3] @ eye; Q = np.zeros((4, 4)); Q[0, 0] = 1 / (ta * asp); Q[1, 1] = 1 / ta; Q[2, 2] = -(f_ + n_) / (f_ - n_); Q[2, 3] = -2 * f_ * n_ / (f_ - n_); Q[3, 2] = -1; M = (Q @ V).T.astype('f4').tobytes()
        sun = unit(np.array([-.52, .40, .78])); a = unit(np.cross([0, 1., 0], sun)); b = np.cross(sun, a); L = np.eye(4); L[:3, :3] = [a / 6.2, b / 6.2, -sun / 9.]; L = L.T.astype('f4').tobytes()
        s.th.write(cv2.GaussianBlur(H, (0, 0), .45).astype('f4').tobytes()); s.tc.write(cv2.GaussianBlur(C, (0, 0), .8).astype('f4').tobytes()); s.th.use(1); s.tc.use(2)
        E = [np.concatenate([V_, N_, np.broadcast_to(cc, V_.shape), V_ * 0 if e is None else e[0], np.tile([g, 0. if e is None else e[1][0], 0, 0], (len(V_), 1))], 1) for V_, F_, N_, cc, g, e in body]; o = np.cumsum([0] + [len(x) for x in E]); vb = c.buffer(np.concatenate(E).astype('f4').tobytes()); ib = c.buffer(np.concatenate([x[1] + o[i] for i, x in enumerate(body)]).astype('i4').tobytes()); eyes = [x[5][1] for x in body if x[5] is not None][0]
        at = c.vertex_array(s.P['t'], [(vb, '3f 3f 3f 3f 4f', 'p', 'n', 'c', 'l', 'g')], ib); ad = c.vertex_array(s.P['d'], [(vb, '3f 52x', 'p')], ib); I = I[:60000]; s.ib.write(I.tobytes())
        c.enable(moderngl.DEPTH_TEST); s.fs.use(); s.fs.clear(depth=1.); s.P['db']['uM'].write(L); s.P['d']['uM'].write(L); s.adb.render(instances=len(I)); ad.render()
        s.fb.use(); s.fb.clear(0, 0, 0); s.sh.use(0); U = dict(uSh=0, uH=1, uCb=2, uEye=tuple(eye), uSun=tuple(sun), uBlob=tuple(float(x) for x in S['blob']), uDone=S['done'], uB=float(Fm.B), uN=(float(Fm.NX), float(Fm.NY)), uRes=(float(s.w), float(s.h)), uGaze=(eyes[1][0], eyes[1][1], eyes[2]), uRed=tuple(Fm.RED), uF=tuple(f), uR=tuple(r), uU=tuple(u), uT=(ta * asp, ta))
        for k in 'bts':
            for a_, v in U.items():
                if a_ in s.P[k]: s.P[k][a_].value = v
            if 'uM' in s.P[k]: s.P[k]['uM'].write(M)
            if 'uL' in s.P[k]: s.P[k]['uL'].write(L)
        at.render(); s.ab.render(instances=len(I)); c.depth_func = '<='; s.q.render(moderngl.TRIANGLE_STRIP); c.depth_func = '<'
        [x.release() for x in (at, ad, vb, ib)]; a = np.frombuffer(s.fb.read(components=3, alignment=1), np.uint8).reshape(s.h, s.w, 3)[::-1]; return cv2.resize(a, (s.W, s.H), interpolation=cv2.INTER_AREA) if (s.w, s.h) != (s.W, s.H) else a.copy()
