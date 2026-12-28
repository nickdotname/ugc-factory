"""A small 3D stage seen from above, the same for every lane of a race: balls, boxes with round edges and round slabs, drawn by the thousand
(moderngl, gl.py), one sun with a shadow map, no perspective, so that all four lanes look the same. From boarding_video.py, for the races after it."""
import math
import numpy as np, cv2
import gl
from phonebook_video import look_at, ortho


VS = """#version 330
in vec3 p; in vec3 n; in vec4 a, b, c; in vec4 k; uniform mat4 VP; uniform mat4 SM; out vec3 wn, wp, sp, col; out float glow;
void main(){ vec4 q = vec4(p, 1.); vec3 w = vec3(dot(a, q), dot(b, q), dot(c, q)); mat3 R = transpose(mat3(a.xyz, b.xyz, c.xyz));
  wn = R * (n / vec3(a.x * a.x + b.x * b.x + c.x * c.x, a.y * a.y + b.y * b.y + c.y * c.y, a.z * a.z + b.z * b.z + c.z * c.z)); wp = w; vec4 s = SM * vec4(w, 1.); sp = s.xyz * .5 + .5; col = k.rgb; glow = k.a; gl_Position = VP * vec4(w, 1.); }"""
FS = """#version 330
in vec3 wn, wp, sp, col; in float glow; out vec4 o; uniform sampler2DShadow sh; uniform vec3 sun, view;
void main(){ vec3 N = normalize(wn); float v = 0.; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) v += texture(sh, vec3(sp.xy + vec2(i, j) * 1.0 / 1536., sp.z - .0014)); v /= 9.;
  float d = max(dot(N, sun), 0.); vec3 sky = mix(vec3(.36,.34,.36), vec3(.62,.67,.78), .5 + .5 * N.z); float low = mix(.62, 1., smoothstep(-.05, .75, wp.z)); vec3 H = normalize(sun + view);
  vec3 L = col * (sky * .66 * low + vec3(1.0,.93,.80) * d * v) + .10 * pow(max(dot(N, H), 0.), 30.) * v; o = vec4(mix(L, col, glow), 1.); }"""
VS0 = "#version 330\nin vec3 p; in vec4 a, b, c; uniform mat4 SM; void main(){ vec4 q = vec4(p, 1.); gl_Position = SM * vec4(dot(a, q), dot(b, q), dot(c, q), 1.); }"
SUN = np.float64((-.50, -.34, .86)); SUN /= np.linalg.norm(SUN)


def ball(e, nu, nv):
    """A ball (e=1) or a box with round edges (e small), half size 1."""
    if e < 1:                                                                    # few triangles, and where the edges are
        q = np.radians([4, 33, 57, 86]); u = np.concatenate([q + k * math.pi / 2 for k in range(4)] + [q[:1] + 2 * math.pi]); v = np.radians([-90, -60, -33, 33, 60, 90]); nu, nv = len(u) - 1, len(v) - 1
    else: u = np.linspace(-math.pi, math.pi, nu + 1); v = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
    U, V = np.meshgrid(u, v); f = lambda x, p: np.sign(x) * np.abs(x) ** p
    P = np.stack([f(np.cos(V), e) * f(np.cos(U), e), f(np.cos(V), e) * f(np.sin(U), e), f(np.sin(V), e)], -1); q = 2 - e; Q = np.stack([f(np.cos(V), q) * f(np.cos(U), q), f(np.cos(V), q) * f(np.sin(U), q), f(np.sin(V), q)], -1); Q /= np.linalg.norm(Q, axis=-1, keepdims=True) + 1e-9
    i = (np.arange(nu)[None] + (np.arange(nv) * (nu + 1))[:, None]).ravel(); return np.concatenate([P, Q], -1).reshape(-1, 6).astype(np.float32), np.stack([i, i + 1, i + nu + 1, i + 1, i + nu + 2, i + nu + 1], 1).astype(np.int32)


def drum(n):
    """A round slab, half height 1: its top, then its side."""
    a = np.linspace(0, 2 * math.pi, n + 1); c, s, o, z = np.cos(a), np.sin(a), np.ones(n + 1), np.zeros(n + 1); v = np.concatenate([np.stack([c, s, o, z, z, o], 1), np.stack([c, s, o, c, s, z], 1), np.stack([c, s, -o, c, s, z], 1), [[0, 0, 1, 0, 0, 1]]]).astype(np.float32); m = n + 1; i = np.arange(n)
    return v, np.concatenate([np.stack([np.full(n, 3 * m), i, i + 1], 1), np.stack([m + i, 2 * m + i, 2 * m + i + 1], 1), np.stack([m + i, 2 * m + i + 1, m + i + 1], 1)]).astype(np.int32)


class Stage:
    def __init__(self, size, ss, wide, at=(0, 0), tilt=.5, shadow=(1536, 1536)):
        import moderngl as m
        self.size = size; self.m = m; c = self.c = gl.context(); self.w, self.h = int(size[0] * ss), int(size[1] * ss); self.pr = c.program(vertex_shader=VS, fragment_shader=FS); self.p0 = c.program(vertex_shader=VS0, fragment_shader='#version 330\nvoid main(){}')
        self.ms = c.framebuffer([c.renderbuffer((self.w, self.h), 4, samples=4)], c.depth_renderbuffer((self.w, self.h), samples=4)); self.out = c.framebuffer([c.renderbuffer((self.w, self.h), 4)])
        self.dt = c.depth_texture(shadow); self.dt.compare_func = '<='; self.dt.filter = (m.LINEAR, m.LINEAR); self.sf = c.framebuffer(depth_attachment=self.dt); self.inst = c.buffer(reserve=1 << 20, dynamic=True); self.kind = {}
        for name, e, nu, nv in (('ball', 1.0, 14, 9), ('box', .22, 0, 0), ('cyl', 0, 40, 0)):
            v, t = ball(e, nu, nv) if nu != 40 else drum(40); vb, ib = c.buffer(v.tobytes()), c.buffer(t.tobytes()); fm = [(vb, '3f 3f', 'p', 'n'), (self.inst, '4f 4f 4f 4f/i', 'a', 'b', 'c', 'k')]
            self.kind[name] = [c.vertex_array(pr, fm, ib, skip_errors=True) for pr in (self.pr, self.p0)]
        cy = at[1]; TW, TH = size; d = np.float64((0, -math.sin(tilt), math.cos(tilt))); hw = wide / 2; hh = hw * TH / TW; f4 = lambda M: np.float32(M).T.tobytes()
        self.pr['VP'].write(f4(ortho(-hw, hw, -hh, hh, 1, 40 + wide * 3) @ look_at(np.float64((at[0], cy, 0)) + d * (20 + wide * 1.5), (at[0], cy, 0)))); SM = f4(ortho(-hw * 1.35, hw * 1.35, -hh * 1.6, hh * 1.6, 1, 40 + wide * 3) @ look_at(np.float64((at[0], cy, 0)) + SUN * (20 + wide * 1.5), (at[0], cy, 0), (0, 1, 0))); self.pr['SM'].write(SM); self.p0['SM'].write(SM); self.pr['sun'].value = tuple(SUN); self.pr['view'].value = tuple(d); self.pr['sh'].value = 0; self.hw = hw

    def draw(self, S):
        m = self.m; c = self.c; c.enable(m.DEPTH_TEST); c.enable(m.CULL_FACE); c.front_face = 'ccw'; G = {k: np.float32(v) for k, v in S.items() if len(v)}
        for ps, fb in ((1, self.sf), (0, self.ms)):
            fb.use(); fb.clear(.12, .13, .17, 1, depth=1.0) if ps == 0 else fb.clear(depth=1.0)
            if ps == 0: self.dt.use(0)
            for k, v in G.items(): self.inst.orphan(); self.inst.write(v.tobytes()); self.kind[k][ps].render(m.TRIANGLES, instances=len(v))
        c.copy_framebuffer(self.out, self.ms); a = np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(self.h, self.w, 3)[::-1]; return cv2.resize(a, self.size, interpolation=cv2.INTER_AREA)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    c, s = math.cos(yaw), math.sin(yaw); Z = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); c, s = math.cos(pitch), math.sin(pitch); X = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); c, s = math.cos(roll), math.sin(roll); return Z @ X @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


class Scene(dict):
    def __init__(self): super().__init__(ball=[], box=[], cyl=[])
    def add(self, kind, at, size, col, R=None, glow=0.0):
        M = (np.eye(3) if R is None else R) * np.float64(size); self[kind].append([*M[0], at[0], *M[1], at[1], *M[2], at[2], col[0] / 255, col[1] / 255, col[2] / 255, glow])
