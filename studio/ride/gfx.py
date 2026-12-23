"""A small forward renderer on moderngl (EGL, software Mesa on the runners): sun with soft shadows, sky, fog, a point light,
headlights, a mirror for wet or waxed floors, and a dozen procedural materials so scenery costs no textures.

Units are metres, y up, the ride goes towards -z. Every colour handed in is an sRGB triple in 0..1."""
import numpy as np, moderngl, cv2

MATTE, GLOW, FOIL, WAFFLE, PLY, GRIP, GLOSS, ROAD, SNOW, FACADE, SHELF, TILES, NEON, BRICK, GRASS = range(15)

COMMON = """#version 330
uniform mat4 uVP; uniform vec4 uClip;
"""
VS = COMMON + """
in vec3 p; in vec3 n; in vec2 uv; in vec3 c; in float m;
in vec4 i0; in vec4 i1; in vec4 i2; in vec4 ic;   // instance: three rows of the matrix; colour + material (-1: the mesh's own)
out vec3 W; out vec3 N; out vec2 U; out vec3 C; flat out float M; out vec3 L;
void main() {
  mat3 A = mat3(vec3(i0.x,i1.x,i2.x), vec3(i0.y,i1.y,i2.y), vec3(i0.z,i1.z,i2.z)); vec3 s = vec3(dot(A[0],A[0]), dot(A[1],A[1]), dot(A[2],A[2]));
  W = A * p + vec3(i0.w, i1.w, i2.w); N = A * (n / max(s, vec3(1e-9))); U = uv; C = c * ic.rgb; M = ic.a >= 0. ? ic.a : m; L = p;
  gl_Position = uVP * vec4(W, 1.); gl_ClipDistance[0] = dot(uClip, vec4(W, 1.));
}"""
VS_DEPTH = COMMON + """
in vec3 p; in vec4 i0; in vec4 i1; in vec4 i2;
void main() { vec4 q = vec4(p, 1.); gl_Position = uVP * vec4(dot(i0,q), dot(i1,q), dot(i2,q), 1.); }"""
FS_DEPTH = "#version 330\nvoid main() {}"
FS = """#version 330
in vec3 W; in vec3 N; in vec2 U; in vec3 C; flat in float M; in vec3 L; out vec4 o;
uniform vec3 uEye, uSun, uSunC, uSkyT, uSkyH, uGnd, uFogC; uniform float uFog, uT, uBeat, uNight, uAmb; uniform mat4 uSM; uniform sampler2DShadow uShadow;
uniform vec3 uLamp, uLampC; uniform vec3 uCar, uCarD; uniform float uHead; uniform sampler2D uMirror; uniform vec2 uRes; uniform float uMir;
float h1(float x) { return fract(sin(x * 127.1) * 43758.5453); }
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
vec3 sky(vec3 d) { float y = clamp(d.y, -1., 1.); vec3 s = mix(uSkyH, uSkyT, pow(clamp(y * 1.5, 0., 1.), .6)); return y < 0. ? mix(uSkyH, uGnd, clamp(-y * 3., 0., 1.)) : s; }
vec3 studio(vec3 d) {                     // what shiny things see: softboxes
  vec3 s = sky(d) * .75; float b = smoothstep(.08, .0, abs(d.y - .55 + .12 * sin(atan(d.x, d.z) * 3.))) * 1.9 + smoothstep(.10, .0, abs(d.x - .35)) * 1.1 * step(0., d.y) + smoothstep(.05, .0, abs(d.y + .12)) * .5;
  return s + mix(vec3(b), b * uSunC, .35) * mix(1., .55, uNight); }
float shade() { vec4 q = uSM * vec4(W + normalize(N) * .03, 1.); vec3 s = q.xyz / q.w * .5 + .5; if (s.x < .0 || s.x > 1. || s.y < 0. || s.y > 1. || s.z > 1.) return 1.;
  float a = 0.; for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) a += texture(uShadow, vec3(s.xy + vec2(x, y) * .00075, s.z - .0012)); return a / 9.; }
void main() {
  int m = int(M + .5); vec3 n = normalize(N), v = normalize(uEye - W); if (dot(n, v) < 0. && m != 0) n = -n; vec3 a = lin(C); float spec = .06, gl = 24.; vec3 e = vec3(0); float refl = 0.; float wrap = .15;
  float dist = length(uEye - W);
  if (m == 1) { e = a * 2.2; a *= .1; }
  else if (m == 2) { refl = .62; spec = 1.1; gl = 70.; wrap = .3; n = normalize(n + .05 * vec3(sin(L.y * 19. + L.x * 7.), sin(L.x * 17.), 0.)); }
  else if (m == 3) {                      // waffle: a grid of wells, syrup in some of them
    vec2 g = abs(fract(U * 5.2) - .5); float d = max(g.x, g.y); float ridge = smoothstep(.30, .40, d); vec2 id = floor(U * 5.2); float syr = step(.62, h2(id));
    a = mix(mix(lin(vec3(.80, .50, .20)), lin(vec3(.50, .23, .05)), syr), lin(vec3(.97, .75, .40)), ridge); a *= .88 + .24 * vn(U * 40.); vec2 t = (fract(U * 5.2) - .5); float w = smoothstep(.26, .33, d) - smoothstep(.36, .43, d);
    if (abs(n.z) > .5 || abs(n.y) > .5) n = normalize(n + (g.x > g.y ? vec3(-sign(t.x), 0, 0) : vec3(0, -sign(t.y), 0)) * w * .9); spec = mix(.08, 1.2, syr * (1. - ridge)); gl = 50.; e = a * .16; }
  else if (m == 4) {                      // seven plies of maple, some of them dyed
    float k = floor((U.y + .5) * 7.); vec3 w = lin(vec3(.93, .75, .50)); a = k == 1. ? lin(vec3(.93, .24, .26)) : k == 3. ? lin(vec3(.12, .55, .80)) : k == 5. ? lin(vec3(.98, .78, .16)) : w; a *= .85 + .2 * vn(vec2(U.x * 30., U.y * 60.)); }
  else if (m == 5) { float g = h2(floor(U * 260.)); a = lin(C) * (.7 + .6 * g); e = vec3(.35) * step(.985, g) * (dist < 14. ? 1. : 0.); spec = .12; }
  else if (m == 6) { spec = .7; gl = 60.; refl = .14; wrap = .25; }
  else if (m == 7) {                      // tarmac: U.x across in metres, U.y along
    float g = vn(W.xz * 14.) * .5 + vn(W.xz * 60.) * .5; a *= .75 + .5 * g; float x = abs(U.x);
    float mark = (smoothstep(.09, .06, abs(x - 3.25)) + step(x, .07) * step(fract(U.y / 5.), .5)) * smoothstep(.25, .4, vn(W.xz * 5.) + .25); a = mix(a, lin(vec3(.95, .90, .75)), clamp(mark, 0., 1.) * .85);
    float pud = smoothstep(.42, .62, vn(W.xz * .55 + 3.)); refl = uMir * mix(.30, .75, pud); spec = .25; n = normalize(n + mix(.045, .014, pud) * vec3(vn(W.xz * 3.) - .5, 0, vn(W.zx * 2.) - .5)); }
  else if (m == 8) { a *= .92 + .12 * vn(W.xz * 3.); float s = step(.992, h2(floor(W.xz * 45.))) * step(dist, 16.); e = vec3(.7) * s; wrap = .45; }
  else if (m == 9) {                      // a building: U in metres on the wall
    vec2 g = vec2(1.7, 2.6), id = floor(U / g), f = fract(U / g); float w = step(.24, f.x) * step(f.x, .78) * step(.26, f.y) * step(f.y, .80) * step(.5, U.y / g.y); float on = step(1. - mix(.12, .46, uNight), h2(id + floor(C.r * 91.)));
    vec3 lit = mix(lin(vec3(1., .74, .38)), lin(vec3(.62, .82, 1.)), step(.8, h2(id * 3.1 + 7.))) * (.55 + .8 * h2(id * 1.7)); vec3 dark = mix(lin(vec3(.35, .48, .62)), lin(vec3(.05, .06, .12)), uNight);
    float bar = step(.49, f.x) * step(f.x, .53); a = mix(a * (.9 + .15 * vn(U * 3.)), dark * (1. - bar), w); e = w * on * lit * (1. - bar) * mix(.5, 1.5, uNight); spec = w * .5; refl = w * .25 * (1. - on); }
  else if (m == 10) {                     // supermarket shelves: U in metres
    float row = floor(U.y / .62), fy = fract(U.y / .62); float wd = .16 + .16 * h1(row * 7.3 + floor(U.x / 2.6) * 3.7); float k = floor(U.x / wd), fx = fract(U.x / wd); vec2 id = vec2(floor(k / 5.) + floor(U.x / 2.6) * 57., row);
    float r = h2(id), tall = .50 + .34 * h2(id + 9.); vec3 p1 = .5 + .5 * cos(6.283 * (r + vec3(.0, .33, .67))); vec3 pc = lin(mix(p1, vec3(.98, .90, .80), .42)); float inn = smoothstep(.0, .06, fx) * smoothstep(1., .94, fx);
    float lab = step(.22, fx) * step(fx, .78) * step(.18, fy) * step(fy, tall * .72); vec3 lc = mix(vec3(.95), lin(p1.zxy), step(.5, h2(id + 4.)));
    float item = step(.10, fy) * step(fy, tall) * inn * step(.035, h2(vec2(k, row))); vec3 back = lin(vec3(.30, .31, .37)) * (.4 + .6 * fy); a = mix(back, mix(pc * (.75 + .4 * fx), lc, lab * .8), item); a = mix(a, lin(vec3(.93, .93, .95)), step(fy, .09)); 
    float tag = step(fy, .075) * step(.35, fract(U.x / .7)) * step(fract(U.x / .7), .6); a = mix(a, lin(vec3(1., .82, .2)), tag); e = a * .16; spec = item * .3; }
  else if (m == 11) { vec2 g = floor(W.xz / 1.1); float k = mod(g.x + g.y, 2.); a = mix(lin(vec3(.90, .87, .84)), lin(C), k); vec2 f = fract(W.xz / 1.1); float gr = step(f.x, .015) + step(f.y, .015); a *= 1. - .3 * min(gr, 1.); refl = uMir * .30; spec = .3; gl = 90.; }
  else if (m == 12) { e = lin(C) * (1.75 + .7 * uBeat) ; a = vec3(.02); }
  else if (m == 13) { vec2 q = U / vec2(.62, .24); q.x += .5 * mod(floor(q.y), 2.); vec2 f = fract(q); float mo = step(f.x, .06) + step(f.y, .12); a = mix(a * (.75 + .5 * h2(floor(q))), lin(vec3(.80, .76, .70)), min(mo, 1.) * .6); }
  else if (m == 14) { a *= .7 + .6 * vn(W.xz * 7.) ; }
  float nl = dot(n, uSun), sh = nl > -.2 ? shade() : 0.; float dif = clamp((nl + wrap) / (1. + wrap), 0., 1.) * mix(sh, 1., wrap * .25);
  vec3 amb = mix(uGnd, mix(uSkyH, uSkyT, .5), n.y * .5 + .5) * uAmb + .03; vec3 c = a * (amb + uSunC * dif);
  vec3 h = normalize(uSun + v); c += uSunC * sh * spec * pow(max(dot(n, h), 0.), gl);
  vec3 ld = uLamp - W; float d2 = dot(ld, ld); vec3 l = ld / sqrt(d2 + 1e-4); vec3 lc = uLampC / (1. + d2 * .10); c += lc * (a * clamp(dot(n, l) * .7 + .3, 0., 1.) + spec * pow(max(dot(n, normalize(l + v)), 0.), gl));
  if (uHead > 0.) { vec3 q = W - uCar; float d = length(q); vec3 k = q / d; float cone = smoothstep(.80, .97, dot(k, uCarD)); c += uHead * cone / (1. + d * d * .02) * vec3(1., .90, .70) * (a * (clamp(dot(n, -k), 0., 1.) * .8 + .25) ); }
  float fr = pow(1. - max(dot(n, v), 0.), 4.);
  if (m == 7 || m == 11) { if (refl > 0.) { vec2 s = gl_FragCoord.xy / uRes; s.x += (n.x) * .6; s.y += n.z * .6; vec3 r = (texture(uMirror, s).rgb * 2. + texture(uMirror, s + vec2(.0004, .0022)).rgb + texture(uMirror, s - vec2(.0004, .0022)).rgb + texture(uMirror, s + vec2(.0009, -.0009)).rgb + texture(uMirror, s + vec2(-.0009, .0009)).rgb) / 6.; c = mix(c, r * r * 1.15, clamp(refl + fr * .3 * uMir, 0., .9)); } }
  else if (refl > 0.) { vec3 r = studio(reflect(-v, n)); if (m == 2) c = c * .42 + r * mix(vec3(1.), a * 2.2, .80) * (.75 + .5 * fr); else c += r * (refl + fr * .4) * .6; }
  else c += fr * .10 * mix(uSkyH, uSunC, .3);
  c += e; float f = 1. - exp(-pow(dist * uFog, 1.6)); c = mix(c, uFogC, f * (m == 1 || m == 12 ? .5 : 1.));
  c = c * 1.05; c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); o = vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), 1.);
}"""
VS_SKY = "#version 330\nin vec2 q; out vec2 s; void main() { s = q; gl_Position = vec4(q, .99999, 1.); }"
FS_SKY = """#version 330
in vec2 s; out vec4 o; uniform vec3 uX, uY, uZ, uSkyT, uSkyH, uGnd, uSun, uSunC, uFogC; uniform float uNight, uT, uSunSize;
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
void main() { vec3 d = normalize(uZ + s.x * uX + s.y * uY); vec3 c = mix(uFogC, uSkyT, pow(clamp(d.y * 1.5, 0., 1.), .6)); float g = max(dot(d, uSun), 0.);
  c += uSunC * (smoothstep(uSunSize, uSunSize + .0012, g) * 1.4 + pow(g, 40.) * .22 * (1. - uNight * .6)); vec2 p = d.xz / max(d.y + .12, .05); float cl = vn(p * 1.3 + uT * .03) * .6 + vn(p * 3.1 - uT * .02) * .4;
  c = mix(c, mix(uSkyH * 1.25 + .06, uSunC * .5, .25), smoothstep(.50, .85, cl) * smoothstep(.02, .3, d.y) * mix(.75, .22, uNight)); vec2 q = d.xy / max(abs(d.z), .1) * 90.; c += step(.9965, h2(floor(q))) * uNight * smoothstep(.05, .3, d.y) * .7;
  c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); o = vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), 1.); }"""


def lin(c): return tuple(float(x) ** 2.2 for x in (hexc(c) if isinstance(c, str) else c))
def hexc(s): s = s.lstrip('#'); return tuple(int(s[k:k + 2], 16) / 255 for k in (0, 2, 4))


# ------------------------------------------------------------------ matrices
def T(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = (x, y, z); return m
def S(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.0])
def R(axis, a):
    c, s = np.cos(a), np.sin(a); m = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]; m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def between(a, b, r):
    """A unit cylinder (y 0..1, radius 1) laid from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = max(np.linalg.norm(d), 1e-6); y = d / L; x = np.cross(y, (0, 0, 1) if abs(y[2]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); z = np.cross(x, y)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * r, d, z * r, a; return m
def look(eye, at, up=(0, 1, 0)):
    z = np.asarray(eye, float) - at; z /= np.linalg.norm(z); x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = x, y, z; m[:3, 3] = -m[:3, :3] @ np.asarray(eye, float); return m
def persp(fovy, asp, n, f): t = np.tan(fovy / 2); m = np.zeros((4, 4)); m[0, 0] = 1 / (t * asp); m[1, 1] = 1 / t; m[2, 2] = -(f + n) / (f - n); m[2, 3] = -2 * f * n / (f - n); m[3, 2] = -1; return m
def ortho(r, n, f): m = np.eye(4); m[0, 0] = m[1, 1] = 1 / r; m[2, 2] = -2 / (f - n); m[2, 3] = -(f + n) / (f - n); return m


# ------------------------------------------------------------------ simple solids: (pos, normal, uv, colour, material)
def pack(p, n, uv=None, c=(1, 1, 1), m=0):
    p = np.asarray(p, 'f4'); k = len(p); c = np.broadcast_to(np.asarray(c, 'f4'), (k, 3)); m = np.broadcast_to(np.asarray(m, 'f4'), (k,))
    return np.concatenate([p, np.asarray(n, 'f4'), np.zeros((k, 2), 'f4') if uv is None else np.asarray(uv, 'f4'), c, m[:, None]], 1).astype('f4')
def grid(P, N, U=None, c=(1, 1, 1), m=0):
    """A sheet of (rows, cols) points as triangles."""
    a, b, cc, d = (slice(None, -1), slice(None, -1)), (slice(None, -1), slice(1, None)), (slice(1, None), slice(1, None)), (slice(1, None), slice(None, -1))
    f = lambda A: np.stack([A[a], A[b], A[cc], A[a], A[cc], A[d]], 2).reshape(-1, A.shape[-1]); return pack(f(np.asarray(P, float)), f(np.asarray(N, float)), None if U is None else f(np.asarray(U, float)), c, m)
def box(c=(1, 1, 1), m=0):
    """1 x 1 x 1 on the origin; uv in face units."""
    out = []
    for ax in range(3):
        for s in (-1, 1):
            u, v = [(2, 1), (0, 2), (0, 1)][ax]; q = np.zeros((4, 3)); q[:, ax] = s * .5; q[:, u] = [-.5, .5, .5, -.5]; q[:, v] = [-.5, -.5, .5, .5]; n = np.zeros((4, 3)); n[:, ax] = s; uv = np.stack([q[:, u] + .5, q[:, v] + .5], 1); i = [0, 1, 2, 0, 2, 3]; out.append(pack(q[i], n[i], uv[i], c, m))
    return np.concatenate(out)
def lathe(prof, seg=20, c=(1, 1, 1), m=0):
    """Turned round y: prof = [(radius, y)], bottom to top."""
    p = np.asarray(prof, float); d = np.gradient(p, axis=0); nr, ny = d[:, 1], -d[:, 0]; L = np.maximum(np.hypot(nr, ny), 1e-9); nr, ny = nr / L, ny / L; a = np.linspace(0, 2 * np.pi, seg + 1)
    P = np.stack([np.outer(p[:, 0], np.cos(a)), np.repeat(p[:, 1:2], seg + 1, 1), np.outer(p[:, 0], np.sin(a))], -1); N = np.stack([np.outer(nr, np.cos(a)), np.repeat(ny[:, None], seg + 1, 1), np.outer(nr, np.sin(a))], -1); U = np.stack(np.meshgrid(a / 6.2832, p[:, 1]), -1); return grid(P, N, U, c, m)
def ball(seg=20): t = np.linspace(-np.pi / 2, np.pi / 2, seg // 2 + 1); return lathe(np.stack([np.cos(t), np.sin(t)], 1), seg)
def tube(seg=14): return np.concatenate([lathe([(1, 0), (1, 1)], seg), lathe([(0, 1), (1, 1)], seg) * 1, lathe([(1, 0), (0, 0)], seg)])
def moved(v, M, c=None, m=None):
    v = v.copy(); A = np.asarray(M)[:3, :3]; v[:, :3] = v[:, :3] @ A.T + np.asarray(M)[:3, 3]; n = v[:, 3:6] @ np.linalg.inv(A); v[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    if c is not None: v[:, 8:11] = c
    if m is not None: v[:, 11] = m
    return v


class Mesh:
    def __init__(self, g, v): self.n = len(v); self.v = g.ctx.buffer(v.astype('f4').tobytes()); self.i = g.ctx.buffer(reserve=64 * 64, dynamic=True); self.g = g; self._vao()
    def _vao(self):
        x = self.g.ctx; self.vao = x.vertex_array(self.g.prog, [(self.v, '3f 3f 2f 3f 1f', 'p', 'n', 'uv', 'c', 'm'), (self.i, '4f 4f 4f 4f/i', 'i0', 'i1', 'i2', 'ic')]); self.dep = x.vertex_array(self.g.pdep, [(self.v, '3f 36x', 'p'), (self.i, '4f 4f 4f 16x/i', 'i0', 'i1', 'i2')])
    def fill(self, rows):
        b = np.asarray(rows, 'f4').tobytes()
        if len(b) > self.i.size: self.i.release(); self.i = self.g.ctx.buffer(reserve=len(b) * 2, dynamic=True); self._vao()
        self.i.write(b); self.k = len(rows)


class GL:
    def __init__(self, W=1080, H=1920, samples=4):
        import gl as base
        self.ctx = x = base.context(); self.W, self.H = W, H; self.prog = x.program(vertex_shader=VS, fragment_shader=FS); self.pdep = x.program(vertex_shader=VS_DEPTH, fragment_shader=FS_DEPTH); self.psky = x.program(vertex_shader=VS_SKY, fragment_shader=FS_SKY)
        self.sky = x.vertex_array(self.psky, [(x.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')), '2f', 'q')])
        self.ms = x.framebuffer([x.renderbuffer((W, H), 4, samples=samples)], x.depth_renderbuffer((W, H), samples=samples)); self.out = x.framebuffer([x.renderbuffer((W, H), 4)])
        self.sdep = x.depth_texture((2048, 2048)); self.sdep.compare_func = '<='; self.sdep.filter = (x.LINEAR, x.LINEAR); self.sdep.repeat_x = self.sdep.repeat_y = False; self.sfb = x.framebuffer(depth_attachment=self.sdep)
        w, h = W // 2, H // 2; self.mt = x.texture((w, h), 4); self.mt.repeat_x = self.mt.repeat_y = False; self.mfb = x.framebuffer([self.mt], x.depth_renderbuffer((w, h))); self.unit = {}
        for k, v in dict(ball=ball(22), box=box(), tube=tube(14)).items(): self.unit[k] = Mesh(self, v)

    def mesh(self, v): return Mesh(self, v)

    def _set(self, p, **u):
        for k, v in u.items():
            if k in p:
                if isinstance(v, np.ndarray) and v.shape == (4, 4): p[k].write(v.T.astype('f4').tobytes())
                else: p[k].value = v

    def draw(self, items, cam, env, mirror=False):
        """items: {mesh: [(matrix, colour, material or None)]}; cam: eye, at, fov, roll; env: the light. Returns uint8 HxWx3."""
        x = self.ctx; batch = []
        for me, rows in items.items():
            me.fill([np.concatenate([M[:3].ravel(), c, [-1 if m is None else m]]) for M, c, m in rows]); batch.append(me)
        sun = np.array(env['sun'], float); sun /= np.linalg.norm(sun); mid = np.array(env['focus'], float); r = env.get('reach', 17.0); SM = ortho(r, 1, 90) @ look(mid + sun * 45, mid, (0, 1, .01) if abs(sun[1]) < .95 else (0, 0, 1))
        x.enable(x.DEPTH_TEST); x.disable(x.CULL_FACE); self.sfb.use(); self.sfb.clear(depth=1.0); self._set(self.pdep, uVP=SM)
        for me in batch: me.dep.render(instances=me.k)
        up = np.array([np.sin(cam.get('roll', 0)), np.cos(cam.get('roll', 0)), 0]); V = look(cam['eye'], cam['at'], up); P = persp(cam['fov'], self.W / self.H, .15, 260); u = {k: tuple(lin(env[k])) for k in ('uSkyT', 'uSkyH', 'uGnd', 'uFogC')}
        u.update(uSun=tuple(sun), uSunC=tuple(np.array(lin(env['sunc'])) * env['power']), uFog=env['fog'], uT=env['t'], uBeat=env['beat'], uAmb=env.get('amb', .95), uNight=env['night'], uSM=SM, uLamp=tuple(env['lamp']), uLampC=tuple(np.array(lin(env['lampc'])) * env['lampp']), uCar=tuple(env.get('car', (0, 0, 0))), uCarD=tuple(env.get('card', (0, 0, -1))), uHead=env.get('head', 0.0), uSunSize=env.get('sunsize', .9975))
        self.sdep.use(0); self.mt.use(1); self._set(self.prog, uShadow=0, uMirror=1, **u); fl = env.get('floor', 0.0)
        def once(fb, V, P, eye, clip, res, mir):
            fb.use(); fb.clear(0, 0, 0, 1, depth=1.0); t = np.tan(cam['fov'] / 2); q = V[:3, :3]; asp = self.W / self.H; self._set(self.psky, uX=tuple(q[0] * t * asp), uY=tuple(q[1] * t), uZ=tuple(-q[2]), **u); x.disable(x.DEPTH_TEST); self.sky.render(x.TRIANGLE_STRIP); x.enable(x.DEPTH_TEST)
            self._set(self.prog, uVP=P @ V, uEye=tuple(eye), uClip=clip, uRes=res, uMir=mir)
            for me in batch: me.vao.render(instances=me.k)
        if mirror:
            F = np.diag([1, -1, 1, 1.0]); F[1, 3] = 2 * fl; e2 = np.array(cam['eye'], float); e2[1] = 2 * fl - e2[1]; x.enable_direct(0x3000); once(self.mfb, V @ F, P, e2, (0, 1, 0, -fl - .02), (self.W / 2, self.H / 2), 0.0); x.disable_direct(0x3000)
        once(self.ms, V, P, cam['eye'], (0, 0, 0, 1), (self.W, self.H), 1.0 if mirror else 0.0); x.copy_framebuffer(self.out, self.ms)
        return np.frombuffer(self.out.read(components=3), np.uint8).reshape(self.H, self.W, 3)[::-1]


def bloom(im, amount=.5, level=.72):
    """What is brighter than `level` spills over its neighbours."""
    s = cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; k = np.clip((s.max(2, keepdims=True) - level) / (1 - level), 0, 1); s = s * k
    b = cv2.GaussianBlur(s, (0, 0), 5) * .8 + cv2.resize(cv2.GaussianBlur(cv2.resize(s, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 7), (s.shape[1], s.shape[0])) * .9
    return cv2.add(im, cv2.resize(np.clip(b * 255 * amount, 0, 255).astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR))
