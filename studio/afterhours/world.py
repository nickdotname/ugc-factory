"""Draws the print as a place: OpenGL (Mesa's software one is enough), one picture of colours and one of distances, then the ink lines, the paper and the sky."""
import os, sys
import numpy as np, moderngl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); from afterhours import geo, faces

WAVE = """
uniform float uAe, uR, uYc, uT, uTrem, uRide, uBig;
float rel(float y) { return y - uYc; }
float Rad(float y) { float q = rel(y); return uR * mix(1., .50, smoothstep(14., 75., q)) * (1. + .05 * sin(y * .31) + .03 * sin(y * .83 + 1.)); }
float Aend(float y) { float q = rel(y); float a = uAe - radians(mix(62., 95., uRide)) * smoothstep(6., 62., q) + radians(20.) * smoothstep(0., -8., q); a += radians(7.) * sin(y * .55 + .7) + radians(4.) * sin(y * 1.37); return a + uTrem * .012 * sin(uT * 23. + y * 2.) + uTrem * .02 * sin(uT * 2.1 + y * .3); }
vec3 place(float a, float y, float h) {      // a: round the wave from the trough (0), up the left wall, over; h: in from the skin
  float R = Rad(y), r = R * (1. - .20 * smoothstep(2.4, 5.6, a));
  if (a < 0.) { float x = -a * R; return vec3(x, y, h + .22 * smoothstep(0., 6., x) * (sin(x * .55 + y * .20 + uT * 1.3) + .6 * sin(y * .47 - x * .3 + uT)) - .02 * x); }
  r -= h; return vec3(-1.04 * r * sin(a), y, R - r * cos(a)); }
"""
FRAG_HEAD = """#version 330
layout(location=0) out vec4 o; layout(location=1) out vec4 g;
uniform float uK, uNight; uniform vec3 uEye, uSun; uniform vec3 uFwd;
float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float fb(vec2 p) { return .5 * vn(p) + .3 * vn(p * 2.1 + 3.) + .2 * vn(p * 4.3 + 7.); }
vec3 C(int r, int gg, int b) { return vec3(r, gg, b) / 255.; }
float aa(float e, float x) { float w = fwidth(x) * .8 + 1e-5; return smoothstep(e - w, e + w, x); }
void put(vec3 c, float id, vec3 n, vec3 p) { o = vec4(c, 1.); g = vec4(id, dot(p - uEye, uFwd), n.x + 2. * n.z, n.y - n.z); }
"""
SHEET = ("""#version 330
in vec2 q; out vec3 vp; out vec3 vn_; out vec2 ay;
uniform mat4 uM; uniform float uBack;""" + WAVE + """
vec3 at(vec2 q) { float y = uYc - 14. + 130. * q.y * q.y + 14. * q.y; float ae = Aend(y); float a = q.x < .32 ? -5.5 * pow(1. - q.x / .32, 1.6) : ae * (q.x - .32) / .68;
  if (uBack > .5) { float u = q.x; float a0 = min(ae - .02, 1.75); vec3 c = place(a0, y, -.30); float R = Rad(y); return u < .4 ? place(mix(ae, a0, u / .4), y, -.30 * smoothstep(0., .25, u)) : vec3(c.x - (u - .4) / .6 * 60., y, mix(c.z, -1., smoothstep(0., .55, (u - .4) / .6))); }
  return place(a, y, 0.); }
void main() { vec3 p = at(q); vec3 a = at(q + vec2(.002, 0.)) - p, b = at(q + vec2(0., .002)) - p; vn_ = normalize(cross(b, a)); vp = p; float ae = Aend(p.y); ay = vec2(q.x < .32 ? -5.5 * pow(1. - q.x / .32, 1.6) : ae * (q.x - .32) / .68, ae); gl_Position = uM * vec4(p, 1.); }
""", FRAG_HEAD + """
in vec3 vp; in vec3 vn_; in vec2 ay; uniform float uBack, uRide, uFlow, uT, uYc;
void main() {
  float a = ay.x, y = vp.y; float n = fb(vec2(a * 1.1, y * .22) + 3.);
  float w = mix(y * .62 + 1.1 * sin(a * .9 + y * .13) + .9 * n, (y - uFlow) * .085 + a * 1.75 + 1.3 * fb(vec2(a * 1.5, (y - uFlow) * .10)), uRide);
  float f = sin(w * 3.1) + .55 * sin(w * 7.3 + a * .7 + 1.) + .25 * sin(w * 13.1 + 2.);
  vec3 dk = mix(C(30, 58, 98), C(14, 34, 88), uK), md = mix(C(92, 138, 172), C(30, 98, 178), uK), lt = mix(C(196, 214, 208), C(120, 206, 220), uK), wh = mix(C(243, 234, 214), C(255, 244, 226), uK);
  vec3 c = dk; float m1 = aa(-.10, f), m2 = aa(.62, f); c = mix(c, md, m1); c = mix(c, lt, m2);
  c = mix(c, dk * .72, (1. - smoothstep(0., .035, abs(f - .62) - fwidth(f))) * .8); c = mix(c, md * .85, .35 * m1 * (1. - m2) * smoothstep(.2, -.3, f));
  if (uBack > .5) { c = mix(c, md, .25); }
  else {
    float e = ay.y - a, l = fb(vec2(a * 5., y * 1.7)); float lace = aa(.52 + .55 * smoothstep(.10, .42, e), l + .12 * sin(y * 9.) * .3); c = mix(c, wh, lace * step(0., a));                                    // foam hanging from the edge
    float st = fb(vec2(a * 9., (y - uFlow) * .22 + 7.)), sp = aa(.70 - .02 * uRide, st) * uRide; c = mix(c, wh, sp * step(.0, a));                                                                               // foam torn along the tube
    float tr = aa(.745, fb(vec2(vp.x * .9, y * .55 - uT * .15))) * smoothstep(.9, .2, abs(a + .2)) ; c = mix(c, wh, tr * (1. - uRide)); }
  vec3 N = normalize(vn_); float sh = mix(.80, 1.05, smoothstep(-.3, .5, dot(N, uSun))); c *= sh; c *= 1. - .10 * vn(vec2(vp.x * 14., vp.y * .7 + vp.z)) ;
  float far = clamp(length(vp - uEye) / 110., 0., 1.); c = mix(c, mix(C(150, 170, 178), C(226, 120, 74), uK), .55 * far * far);
  put(c, 2. + uBack, N, vp); }
""")
CLAW = ("""#version 330
in vec3 q; in vec3 n; in vec3 k; in float off; out vec3 vp; out vec3 vn_; out float s; flat out float id; out float hh;
uniform mat4 uM;""" + WAVE + """
void main() { float y = q.x + off; vec3 l = q; float wr = k.z * 6.28; float tip = k.x;
  float big = uBig; l.y *= big; l.z *= big; l.y += tip * tip * (.10 * sin(uT * 2.3 + wr) + uTrem * .035 * sin(uT * 27. + wr * 3.)); l.z += tip * tip * .10 * sin(uT * 1.9 + wr * 2.);
  float R = Rad(y), ae = Aend(y), a = ae + l.y / R; vec3 p = place(a, y, l.z); vp = p; float sa = sin(a), ca = cos(a); vec3 T = vec3(-ca, 0., sa), U = vec3(sa, 0., ca); vn_ = normalize(vec3(0., 1., 0.) * n.x + T * n.y + U * n.z); s = tip; hh = n.z; id = 20. + k.y + floor(off) * 7.; gl_Position = uM * vec4(p, 1.); }
""", FRAG_HEAD + """
in vec3 vp; in vec3 vn_; in float s; flat in float id; in float hh;
void main() { vec3 N = normalize(vn_); vec3 wh = mix(C(246, 238, 219), C(255, 246, 230), uK), sh = mix(C(168, 194, 204), C(150, 190, 226), uK), dp = mix(C(98, 140, 170), C(74, 116, 196), uK); float l = dot(N, uSun) + .15 * sin(id) ; vec3 c = mix(dp, sh, aa(-.62, l)); c = mix(c, wh, aa(-.12, l)); c *= .97 + .05 * vn(gl_FragCoord.xy * .25); put(c, id, N, vp); }
""")
THING = ("""#version 330
in vec3 p; in vec3 n; in vec3 col; in vec3 loc; in vec2 mi; uniform mat4 uM; out vec3 vp; out vec3 vn_; out vec3 c_; out vec3 l_; flat out vec2 m_;
void main() { vp = p; vn_ = n; c_ = col; l_ = loc; m_ = mi; gl_Position = uM * vec4(p, 1.); }
""", FRAG_HEAD + """
in vec3 vp; in vec3 vn_; in vec3 c_; in vec3 l_; flat in vec2 m_; uniform sampler2DArray uFace; uniform vec4 uWho;
void main() { vec3 N = normalize(vn_); if (dot(N, vp - uEye) > 0.) N = -N; vec3 c = c_; int m = int(m_.x + .5); vec3 l = l_;
  if (m == 1) { vec2 q = vec2(atan(l.x, l.z) * 1.9, l.y * 9.); vec2 i = floor(q), f = fract(q) - .5; float d = length(f); vec3 wv = mix(c * 1.9 + .10, vec3(.86, .88, .84), .55); float mk = 1. - aa(.17, d); mk = max(mk, 1. - aa(.02, abs(d - .33) - .015)); c = mix(c, wv, mk * .75); c = mix(c, c * .72, .5 * aa(.6, fb(l.xy * vec2(2., 7.)))); }
  if (m == 2) { vec3 hair = vec3(.105, .14, .20); float lx = l.x, ly = l.y, lz = l.z; float side = aa(.0, -(ly - .16 + .34 * smoothstep(-.2, .7, lz))); float top = aa(.62 + .1 * ly, lz); vec3 sk = c; c = mix(c, hair, side * (1. - top * aa(-.55, ly))); c = mix(c, mix(sk, hair, .22), top * side * aa(-.55, ly)); int w = int(m_.y / 20.); float layer = w == 1 ? uWho.x : w == 2 ? uWho.y : w == 3 ? uWho.z : uWho.w; if (ly > .05) { vec4 t = texture(uFace, vec3(lx * .5 + .5, .5 - lz * .5, layer)); c = mix(c, t.rgb, t.a * smoothstep(.05, .2, ly)); } }
  if (m == 3) { float gr = fb(vec2(l.x * 6., l.y * .55) + l.z * 3.); c *= .84 + .32 * gr; c = mix(c, c * .62, (1. - aa(.035, abs(fract(l.x * 3.5 + .5) - .5))) * step(l.z, 1.5) * .8); }
  if (m == 5) { c *= .86 + .28 * fb(vec2(l.x * 2., l.y * 3.)); }
  if (m == 4) { vec3 wt = C(250, 232, 206), rd = C(226, 58, 40); if (l.x > 1.5) c = mix(rd, C(250, 150, 96), .5 + .5 * sin(l.y * 30.)); else { c = mix(rd, wt, aa(.15, -.35 - l.y + .25 * l.x)); vec2 q = vec2(l.x * 17., l.y * 5.); q.x += .5 * mod(floor(q.y), 2.); vec2 f = fract(q) - vec2(.2, .5); float sc = abs(length(f * vec2(1., .9)) - .5); c = mix(c, c * .70, (1. - aa(.06, sc)) * step(.27, l.x)); c = mix(c, c * .6, (1. - aa(.012, abs(l.x - .25 - .05 * cos(l.y * 2.))))); vec2 e = vec2((l.x - .135) * 3.6, (l.y - .22) * 1.0); float d = length(e); c = mix(c, vec3(1., .98, .92), 1. - aa(.20, d)); c = mix(c, vec3(.05, .07, .1), 1. - aa(.115, d)); c = mix(c, vec3(1.), 1. - aa(.03, length(e - vec2(-.03, .05)))); } }
  float li = dot(N, uSun); vec3 cool = mix(vec3(.66, .74, .88), vec3(.62, .60, .92), uK), warm = mix(vec3(1.02, 1., .97), vec3(1.16, 1.02, .90), uK); if (m == 2 || m == 6) { cool = mix(vec3(.74, .78, .87), vec3(.70, .68, .90), uK); warm = vec3(1.02, 1., .985); }          // skin stays the paper's own tone, whatever the sky does
  c *= mix(cool, warm, aa(-.05, li)); if (m != 2 && m != 6) c *= mix(vec3(1.), vec3(1.10, 1.04, .98), aa(.62, li)); c *= .97 + .05 * vn(gl_FragCoord.xy * .25); put(c, 3000. + m_.y * 3., N, vp); }
""")
DOTS = ("""#version 330
in vec3 p; in vec4 b; uniform mat4 uM; out vec3 vp; out vec3 vn_; flat out float id;
void main() { vp = p * b.w + b.xyz; vn_ = p; id = 9000. + float(gl_InstanceID % 97); gl_Position = uM * vec4(vp, 1.); }
""", FRAG_HEAD + """
in vec3 vp; in vec3 vn_; flat in float id; void main() { vec3 N = normalize(vn_); vec3 c = mix(mix(C(150, 184, 200), C(140, 170, 226), uK), mix(C(247, 240, 224), C(255, 248, 234), uK), aa(-.35, dot(N, uSun))); put(c, id, N, vp); }
""")
POST = ("""#version 330
in vec2 p; out vec2 uv; void main() { uv = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }
""", """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uC, uG; uniform vec2 uRes; uniform vec3 uFwd, uRgt, uUp; uniform float uTan, uAsp, uK, uDim, uT, uPx, uHz; uniform vec3 uEye;
float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
float fb(vec2 p) { return .5 * vn(p) + .3 * vn(p * 2.1 + 3.) + .2 * vn(p * 4.3 + 7.); }
vec3 C(int r, int g, int b) { return vec3(r, g, b) / 255.; }
float fuji(float x) { float d = abs(x); return .182 * exp(-pow(max(d - .016, 0.) * 6.2, .92)) + .006 * vn(vec2(x * 40., 1.)) * smoothstep(0., .06, d) - .010; }
vec3 sky(vec3 d) { float az = atan(d.x, d.y), el = atan(d.z, length(d.xy)); float px = uPx * uTan * 2. / uRes.y; float gr = vn(vec2(az * 9. + .8 * sin(el * 14.), el * 160.)) ;
  vec3 day = mix(C(196, 184, 156), C(231, 218, 186), smoothstep(.0, .42, el)); day = mix(day, C(150, 143, 130), .55 * smoothstep(.16, .0, el)); day *= .975 + .04 * gr;
  vec3 eve = mix(C(255, 190, 96), C(236, 92, 48), smoothstep(.02, .55, el)); eve = mix(eve, C(142, 34, 58), smoothstep(.5, 1.35, el)); eve *= .97 + .05 * gr;
  vec2 sp = vec2((az - .50) * cos(el), el - .36); float sd = length(sp) - .20; eve = mix(eve, C(255, 238, 196), smoothstep(px, -px, sd)); eve = mix(eve, C(120, 24, 40), .6 * smoothstep(2.4 * px, 0., abs(sd)));
  vec3 c = mix(day, eve, uK); float x = az - .10, f = fuji(x), e = f - el; float cap = .104 + .013 * sin(x * 120.) + .022 * vn(vec2(x * 90., 3.)); vec3 mt = mix(mix(C(74, 96, 118), C(120, 140, 150), smoothstep(.10, .0, el)), mix(C(150, 40, 34), C(196, 74, 40), smoothstep(.12, .0, el)), uK); mt = mix(mt, mix(C(246, 240, 226), C(255, 232, 206), uK), smoothstep(-px, px, el - cap));
  c = mix(c, mt, smoothstep(-px, px, e)); c = mix(c, C(20, 36, 58), .9 * smoothstep(3. * px, 1. * px, abs(e)) * step(-.004, el));
  if (el < uHz) { float q = (uHz - el); vec3 dk = mix(C(40, 74, 112), C(18, 44, 104), uK), md = mix(C(120, 154, 176), C(214, 108, 74), uK); float s = sin(1.6 / (q + .012) + 5. * vn(vec2(az * 14., q * 30.)) + uT); c = mix(dk, md, smoothstep(-.1, .1, s) * smoothstep(.16, .02, q)); } return c; }
void main() { vec4 g = texture(uG, uv); vec2 q = uv * 2. - 1.; vec3 d = normalize(uFwd + uRgt * q.x * uTan * uAsp + uUp * q.y * uTan); vec3 c = g.x < .5 ? sky(d) : texture(uC, uv).rgb;
  // ink: where the thing, its distance or its slope changes
  float wob = .75 + .6 * vn(uv * uRes / (uPx * 26.)); vec2 e = uPx * 1.35 * wob / uRes; float ink = 0.; float z0 = g.x < .5 ? 400. : g.y; float cr = 0.;
  for (int i = 0; i < 8; i++) { float a = float(i) * .7853982; vec4 h = texture(uG, uv + e * vec2(cos(a), sin(a))); float z1 = h.x < .5 ? 400. : h.y; float z = min(z0, z1); float fade = clamp(26. / z, .16, 1.); if (abs(h.x - g.x) > .5) ink += fade * ((h.x > 1.5 && h.x < 3.5 && g.x > 1.5 && g.x < 3.5) ? .3 : 1.); else if (abs(z1 - z0) > .05 * z + .02) ink += fade; cr += step(.62, length(h.zw - g.zw)) * step(3000., g.x) * step(3000., h.x) * (g.x > 8900. ? 0. : 1.); }
  float I = clamp(ink * .42, 0., 1.); I = max(I, clamp(cr * .30, 0., .85)); vec3 inkc = mix(C(24, 42, 70), C(16, 20, 62), uK); c = mix(c, inkc, I);
  // the paper
  vec2 pp = uv * uRes / uPx; float fib = fb(pp * vec2(.05, .35)) * .5 + fb(pp * vec2(.5, .06) + 9.) * .5; c *= .955 + .085 * fib; c = mix(c, C(236, 222, 190), .045);
  c *= mix(vec3(1.), vec3(.15, .25, .60), uDim); float v = length(q * vec2(.72, .62)); c *= 1. - .20 * smoothstep(.55, 1.1, v); o = vec4(c, 1.); }
""")


class World:
    def __init__(s, W=1080, H=1920, ss=1.5):
        try: s.x = moderngl.create_standalone_context(backend='egl')
        except Exception: s.x = moderngl.create_standalone_context()
        c = s.x; s.W, s.H, s.w, s.h = W, H, int(W * ss) // 2 * 2, int(H * ss) // 2 * 2; s.px = s.h / 1920.
        s.tc, s.tg = c.texture((s.w, s.h), 4, dtype='f1'), c.texture((s.w, s.h), 4, dtype='f4'); s.tg.filter = (moderngl.NEAREST, moderngl.NEAREST); s.tc.repeat_x = s.tc.repeat_y = s.tg.repeat_x = s.tg.repeat_y = False; s.fb = c.framebuffer([s.tc, s.tg], c.depth_renderbuffer((s.w, s.h))); s.to = c.texture((s.w, s.h), 3, dtype='f1'); s.fo = c.framebuffer([s.to])
        s.P = {k: c.program(vertex_shader=v[0], fragment_shader=v[1]) for k, v in dict(sheet=SHEET, claw=CLAW, thing=THING, dots=DOTS, post=POST).items()}
        a, b = 170, 420; u = np.stack(np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing='ij'), -1).reshape(-1, 2).astype('f4'); s.sheet = c.vertex_array(s.P['sheet'], [(c.buffer(u.tobytes()), '2f', 'q')], c.buffer(geo.grid(a, b, False).astype('i4').tobytes()))
        s.L = 24.; R, F = geo.claws(s.L); s.off = c.buffer(reserve=4 * 8, dynamic=True); s.claw = c.vertex_array(s.P['claw'], [(c.buffer(R.tobytes()), '3f 3f 3f', 'q', 'n', 'k'), (s.off, '1f/i', 'off')], c.buffer(F.tobytes()))
        m = geo.ball((0, 0, 0), 1., 22); s.dv, s.di = c.buffer(m.V.astype('f4').tobytes()), c.buffer(m.F.astype('i4').tobytes()); s.db = c.buffer(reserve=16 * 4000, dynamic=True); s.dots = c.vertex_array(s.P['dots'], [(s.dv, '3f', 'p'), (s.db, '4f/i', 'b')], s.di)
        s.quad = c.vertex_array(s.P['post'], [(c.buffer(np.float32([-1, -1, 1, -1, -1, 1, 1, 1]).tobytes()), '2f', 'p')]); s.vb = s.ib = None; T = faces.sheet(); s.face = c.texture_array((T.shape[2], T.shape[1], T.shape[0]), 4, T.tobytes()); s.face.build_mipmaps(); s.face.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); s.names = faces.NAMES

    def draw(s, S, meshes, dots=None):
        """S: the state (uniforms by name, eye, R = rows right, up, forward, fov) -> the picture at full size, uint8 rgb, top row first"""
        c = s.x; eye = np.asarray(S['eye'], float); r, u, f = S['cam']; ta = np.tan(np.radians(S['fov']) / 2); asp = s.w / s.h; n_, f_ = .05, 600.; V = np.eye(4); V[:3, :3] = [r, u, -f]; V[:3, 3] = -V[:3, :3] @ eye; Q = np.zeros((4, 4)); Q[0, 0] = 1 / (ta * asp); Q[1, 1] = 1 / ta; Q[2, 2] = -(f_ + n_) / (f_ - n_); Q[2, 3] = -2 * f_ * n_ / (f_ - n_); Q[3, 2] = -1; M = (Q @ V).T.astype('f4').tobytes()
        base = dict(uK=0., uNight=0., uEye=tuple(eye), uFwd=tuple(f), uRgt=tuple(r), uUp=tuple(u), uSun=tuple(geo.unit(np.array(S.get('sun', (.55, -.45, .70))))), uTan=ta, uAsp=asp, uRes=(s.w, s.h), uPx=s.px, uDim=0., uT=0., uAe=3.6, uR=8., uYc=0., uTrem=0., uRide=0., uFlow=0., uBig=1., uHz=0., uBack=0., uWho=(0, 0, 0, 0)); base.update({k: v for k, v in S.items() if k.startswith('u')})
        for p in s.P.values():
            for k, v in base.items():
                if k in p: p[k].value = v
            if 'uM' in p: p['uM'].write(M)
        s.fb.use(); s.fb.clear(0, 0, 0, 0); c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.CULL_FACE); s.sheet.render(); s.P['sheet']['uBack'].value = 1.; s.sheet.render()
        k0 = np.floor((base['uYc'] - 14) / s.L); s.off.write((np.arange(6, dtype='f4') + np.float32(k0)) * np.float32(s.L)); s.claw.render(instances=6)
        if meshes:
            R, F = geo.pack(meshes); b, i = R.tobytes(), F.tobytes(); vb, ib = c.buffer(b), c.buffer(i); s.face.use(3); s.P['thing']['uFace'].value = 3; va = c.vertex_array(s.P['thing'], [(vb, '3f 3f 3f 3f 2f', 'p', 'n', 'col', 'loc', 'mi')], ib); va.render(); va.release(); vb.release(); ib.release()
        if dots is not None and len(dots): d = np.asarray(dots, 'f4')[:4000]; s.db.write(d.tobytes()); s.dots.render(instances=len(d))
        s.fo.use(); c.disable(moderngl.DEPTH_TEST); s.tc.use(0); s.tg.use(1); s.P['post']['uC'].value = 0; s.P['post']['uG'].value = 1; s.quad.render(moderngl.TRIANGLE_STRIP); a = np.frombuffer(s.fo.read(components=3, alignment=1), np.uint8).reshape(s.h, s.w, 3)[::-1]
        import cv2; return cv2.resize(a, (s.W, s.H), interpolation=cv2.INTER_AREA) if (s.w, s.h) != (s.W, s.H) else a.copy()
