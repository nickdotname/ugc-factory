"""The cathedral: a stone wall of windows, piers, vault, candles, dust. Rasterised off screen by Mesa (moderngl, no GPU needed).
World: window slot k stands at x = k * PITCH, sill at y 0, one unit = 1000 of the window's own; z 0 is the glass, +z the nave.
The sun comes through every pane: the glass as seen from outside is drawn first (`light`), then thrown on stone, floor, dust and air."""
import math
import numpy as np
from .kit import OPEN, W as DW, H as DH, h1

W, H, PITCH, WALL, FLOOR = 1080, 1920, 1.52, .30, -.17
F = 1500.                                                          # focal length in pixels
LAYERS, TW, TH, LW, LH = 7, 1200, 1800, 500, 750
SUN = (.30, -.62, 1.)                                              # the way the light travels

COMMON = """
uniform sampler2DArray uLight; uniform sampler2D uNoise; uniform int uSlot[16]; uniform vec3 uSky, uNight; uniform float uT, uCand;
const vec3 SUN = vec3(%.3f, %.3f, %.3f); const float PITCH = %.3f;
vec3 win(vec2 p, float lod) {                                      // the light standing in the window plane at p
  float k = floor(p.x / PITCH + .5); vec2 q = vec2(p.x - k * PITCH + .5, 1. - p.y / 1.5); int s = uSlot[clamp(int(k) + 4, 0, 15)];
  float e = .5 * exp2(lod) / 500.; vec2 d = max(max(-q, q - 1.), 0.); float f = exp(-dot(d, d) / (e * e + 1e-5));
  return textureLod(uLight, vec3(clamp(q, .002, .998), float(s)), lod).rgb * f; }
vec3 beam(vec3 p, float soft) { float s = max(p.z, 0.) / SUN.z; vec2 h = p.xy - SUN.xy * s; return win(h, clamp(log2(1. + soft * s * 500.), 0., 7.)); }
float n2(vec2 p) { return texture(uNoise, p).r; }
""" % (*SUN, PITCH)

VS = """#version 330
in vec3 p; in vec3 n; in vec4 a; out vec3 P, N; flat out vec4 A; uniform mat4 uM;
void main() { P = p; N = n; A = a; gl_Position = uM * vec4(p, 1.); }"""

STONE = "#version 330\nin vec3 P, N; flat in vec4 A; out vec4 o; uniform vec3 uEye;" + COMMON + """
void main() {
  vec3 n = normalize(N), V = normalize(uEye - P); if (dot(n, V) < 0.) n = -n; int m = int(A.x + .5); vec3 col, an = abs(n);
  if (m == 3) {                                                    // wax, lit from inside by its own flame
    float up = clamp((P.y - A.y) / A.z, 0., 1.); col = vec3(1., .74, .42) * (.16 + 1.9 * pow(up, 2.)) * uCand + win(vec2(P.x, .5), 5.5) * .10; o = vec4(col, 1.); return; }
  if (m == 4) { float r = pow(max(0., dot(reflect(-V, n), normalize(vec3(.3, .9, .5)))), 12.); o = vec4(vec3(.012, .010, .009) + vec3(.5, .3, .14) * r * uCand + win(P.xy, 5.) * .05, 1.); return; }
  vec2 u = m == 2 ? P.xz : an.x > .7 ? P.zy : P.xy; vec2 bs = m == 2 ? vec2(.34, .34) : vec2(.40, .19); float row = floor(u.y / bs.y); vec2 b = vec2(u.x / bs.x + (m == 2 ? 0. : .5 * mod(row, 2.)), u.y / bs.y); vec2 id = floor(b), g = abs(fract(b) - .5);
  float mortar = m == 1 ? 1. : smoothstep(.5, .5 - .035, g.x) * smoothstep(.5, .5 - .05 * (m == 2 ? .7 : 1.), g.y), tone = fract(sin(dot(id, vec2(12.9, 78.2))) * 43758.5);
  float gr = n2(u * .9) * .6 + n2(u * 3.7) * .4; vec2 e = vec2(.004, 0.); vec3 bump = vec3(n2((u + e) * 3.) - n2((u - e) * 3.), n2((u + e.yx) * 3.) - n2((u - e.yx) * 3.), 0.) * .9;
  vec3 nb = normalize(n - (m == 2 ? bump.xzy : bump) * .8); vec3 alb = mix(vec3(.30, .27, .24), vec3(.52, .47, .41), gr) * (.78 + .34 * tone) * (.35 + .65 * mortar);
  vec3 S = normalize(-SUN); float nl = max(0., dot(nb, S)); 
  vec3 E = beam(P, .05) * nl * 3.4;                                // the sun itself, coloured, soft with distance
  vec2 q = P.xy; float z = max(P.z, 0.); float face = max(0., dot(nb, normalize(vec3(clamp(q.x, floor(q.x / PITCH + .5) * PITCH - .4, floor(q.x / PITCH + .5) * PITCH + .4) - q.x, clamp(q.y, .2, 1.2) - q.y, -z - .05))));
  float kc = floor(q.x / PITCH + .5) * PITCH; vec2 qc = vec2(clamp(q.x, kc - .42, kc + .42), clamp(q.y, .08, 1.30)); vec2 dq = q - qc; E += win(qc, clamp(4.2 + z * 3., 4.2, 7.)) * (.10 + 1.5 * face) / (1. + 1.2 * z + 14. * dot(dq, dq));        // the glow of the whole window
  E += win(vec2(floor(q.x / PITCH + .5) * PITCH, .75), 7.) * .035 / (1. + z);
  float kx = floor(P.x / PITCH + .5) * PITCH; for (int i = -1; i < 2; i += 2) { vec3 d = vec3(kx + float(i) * .56, .10, .52) - P; float r2 = dot(d, d) + .02; E += vec3(1., .52, .20) * (.05 * uCand) * max(0., dot(nb, d) / sqrt(r2) * .8 + .2) / r2; }
  float ao = m == 2 ? smoothstep(-.02, .5, P.z) * .5 + .5 : 1.; col = alb * E * ao + alb * vec3(.022, .022, .032);
  if (m == 2) { vec3 r = reflect(-V, normalize(vec3(bump.x * .25, 1., bump.y * .25))); if (r.z < -.02) { float s = -P.z / r.z; vec3 h = P + r * s; float fr = .10 + .7 * pow(1. - max(0., V.y), 4.); col += win(h.xy, clamp(2.2 + s * 2.2, 0., 7.)) * fr * (.4 + .6 * mortar) * 1.1; } }
  o = vec4(col, 1.); }"""

SKY = """
vec3 sky(vec2 w) { float k = floor(w.x / PITCH + .5); vec2 q = vec2(w.x - k * PITCH, w.y); vec2 s = vec2(.16 + .1 * sin(uT * .9), 1.02 + .05 * cos(uT * .7)); float d = length(q - s), c = n2(w * .16 + vec2(uT * .035, 0.));
  return uSky * (.62 + .95 * exp(-d * d * 5.) + .55 * (c - .5)); }
"""
GLASS_VS = """#version 330
in vec3 p; in vec3 n; in vec2 uv; in vec2 a; out vec3 P, N; out vec2 U; flat out vec2 A; uniform mat4 uM;
void main() { P = p; N = n; U = uv; A = a; gl_Position = uM * vec4(p, 1.); }"""
GLASS = "#version 330\nin vec3 P, N; in vec2 U; flat in vec2 A; out vec4 o; uniform sampler2DArray uTex; uniform vec3 uEye;" + COMMON + SKY + """
void main() {                                                      // A = (layer, how far the pane has left the lead)
  if (A.x < -.5) { float c = n2(P.xy * .22 + vec2(uT * .05, 0.)); o = vec4(mix(uSky * vec3(.55, .85, 1.25), uSky * 1.5, smoothstep(.42, .62, c)) * 1.0 + sky(P.xy) * .45, 1.); return; }      // nothing there: the sky itself
  vec2 wv = vec2(n2(U * 1.9 + A.x * .37) - .5, n2(U * 2.3 + .41) - .5); vec4 t = texture(uTex, vec3(U + wv * .006, A.x)); vec4 t3 = textureLod(uTex, vec3(U, A.x), 3.2);
  float lead = 1. - t.a; vec3 c = t.a > .02 ? t.rgb / max(t.a, .35) : t.rgb; vec3 T = pow(max(c, 0.), vec3(2.1)) * 1.05 + .004;
  float str = n2(vec2(U.x * 3.1 + wv.x, U.y * .55)) * .6 + n2(U * 7.) * .4; T *= .74 + .55 * str; T *= .42 + .62 * smoothstep(.45, 1., t3.a);       // streaks; soot along the lead
  float seed = smoothstep(.80, .86, n2(U * 11.)); T *= 1. + .35 * seed;
  vec3 V = normalize(uEye - P), n = normalize(N); if (dot(n, V) < 0.) n = -n; float loose = A.y;
  vec3 L = mix(sky(P.xy), uSky * (.55 + .5 * pow(max(0., dot(-V, normalize(vec3(-.25, .35, -1.)))), 3.)), loose) * 2.35;
  vec3 col = T * L;
  vec2 g = vec2(textureLod(uTex, vec3(U + vec2(.0016, 0.), A.x), 1.).a - textureLod(uTex, vec3(U - vec2(.0016, 0.), A.x), 1.).a, textureLod(uTex, vec3(U + vec2(0., .0011), A.x), 1.).a - textureLod(uTex, vec3(U - vec2(0., .0011), A.x), 1.).a);
  vec3 ln = normalize(vec3(g.x, -g.y, .55)); float hi = pow(max(0., dot(ln, normalize(vec3(-.5, -.55, .7)))), 10.); vec3 ld = vec3(.010, .010, .012) + vec3(.34, .19, .085) * hi * uCand + t3.rgb * uSky * .03;
  col = mix(col, ld, smoothstep(.25, .8, lead)); vec3 h = normalize(V + normalize(vec3(-.35, .4, .8))); col += vec3(1., .9, .75) * pow(max(0., dot(n, h)), 60.) * loose * .8 * uCand;
  o = vec4(col, 1.); }"""
LIGHT = "#version 330\nin vec3 P, N; in vec2 U; flat in vec2 A; out vec4 o; uniform sampler2DArray uTex; uniform vec3 uEye;" + COMMON + SKY + """
void main() { if (A.y > .35) discard; if (A.x < -.5) { o = vec4(sky(P.xy) * 1.35, 1.); return; } vec4 t = textureLod(uTex, vec3(U, A.x), 1.3); o = vec4(pow(t.rgb, vec3(1.9)) * sky(P.xy) * 1.35, 1.); }"""

FSQ = "#version 330\nin vec2 p; out vec2 uv; void main() { uv = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }"
AIR = "#version 330\nin vec2 uv; out vec4 o; uniform vec3 uEye; uniform mat3 uCam; uniform vec2 uF;" + COMMON + """
void main() {                                                      // shafts of colour in the dusty air
  vec3 d = uCam * vec3((uv - .5) * uF, 1.); float s1 = d.z < -.01 ? (uEye.z - .02) / -d.z : 6.; if (d.y < 0.) s1 = min(s1, (uEye.y + .17) / -d.y); s1 = min(s1, 7.); vec3 a = vec3(0.); float j = fract(sin(dot(gl_FragCoord.xy, vec2(12.98, 78.23))) * 43758.5);
  for (int i = 0; i < 18; i++) { vec3 q = uEye + d * s1 * (float(i) + j) / 18.; float ds = .35 + 1.3 * n2(q.xy * .35 + q.z * .21 + vec2(uT * .03, -uT * .05)); a += beam(q, .035) * ds * exp(-max(0., q.z) * .5); }
  o = vec4(a * s1 / 18., 1.); }"""
POST = "#version 330\nin vec2 uv; out vec4 o; uniform sampler2D uHdr, uAir, uNoise; uniform float uT, uAirK, uExp, uBloom;" + """
vec3 bl(float l) { vec2 e = exp2(l) / vec2(1080., 1920.) * .5; return (textureLod(uHdr, uv + e, l).rgb + textureLod(uHdr, uv - e, l).rgb + textureLod(uHdr, uv + vec2(e.x, -e.y), l).rgb + textureLod(uHdr, uv + vec2(-e.x, e.y), l).rgb) * .25; }
void main() { vec3 c = textureLod(uHdr, uv, 0.).rgb; vec3 b = bl(2.) * .22 + bl(3.5) * .26 + bl(5.) * .28 + bl(6.5) * .24; vec2 e = vec2(1., 1.) / vec2(270., 480.) * 1.2; vec3 air = (texture(uAir, uv + e).rgb + texture(uAir, uv - e).rgb + texture(uAir, uv + vec2(e.x, -e.y)).rgb + texture(uAir, uv + vec2(-e.x, e.y)).rgb) * .25;
  c = c * .86 + b * uBloom + air * uAirK; vec2 v = uv - .5; c *= uExp * (1. - .75 * dot(v, v)); c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14);
  c = pow(clamp(c, 0., 1.), vec3(1. / 2.05)); c = mix(vec3(dot(c, vec3(.3, .6, .1))), c, 1.22); c += (texture(uNoise, uv * vec2(4.2, 7.5) + fract(uT * vec2(7.13, 3.77))).g - .5) * .035; o = vec4(clamp(c, 0., 1.), 1.); }"""
SPR_VS = """#version 330
in vec3 p; in vec2 uv; in vec4 c; out vec2 U; flat out vec4 C; out vec3 P; uniform mat4 uM; void main() { U = uv; C = c; P = p; gl_Position = uM * vec4(p, 1.); }"""
SPR = "#version 330\nin vec2 U; flat in vec4 C; in vec3 P; out vec4 o;" + COMMON + """
void main() { vec2 q = U * 2. - 1.;
  if (C.w < 0.) { float x = q.x + .25 * sin(uT * 11. + C.x * 9. + q.y * 2.) * (q.y * .5 + .5), h = q.y * .5 + .5, w = .62 * pow(h + .04, .45) * pow(max(0., 1. - h), .75); float f = smoothstep(w + .002, w * .15, abs(x)) * step(h, .96); o = vec4(mix(vec3(1.9, .62, .12), vec3(3.4, 2.3, 1.1), f) * f * C.y + vec3(.9, .38, .12) * .16 * exp(-dot(q, q) * 3.5) * C.y, 1.); return; }
  float d = exp(-dot(q, q) * 4.) - .02; o = vec4(max(0., d) * (beam(P, .06) * 1.5 + vec3(.05, .03, .015)) * C.y, 1.); }"""


# ---- masonry
def _offset(p, d):
    """The outline moved out by d."""
    q = np.roll(p, 1, 0); r = np.roll(p, -1, 0); a, b = p - q, r - p; a /= np.linalg.norm(a, axis=1)[:, None]; b /= np.linalg.norm(b, axis=1)[:, None]; n1, n2 = np.stack([a[:, 1], -a[:, 0]], 1), np.stack([b[:, 1], -b[:, 0]], 1); n = n1 + n2; n /= np.linalg.norm(n, axis=1)[:, None]; k = 1 / np.maximum(.45, (n * n1).sum(1)); return p + n * (k * d)[:, None]
def world(kind): p = OPEN[kind]; return np.stack([(p[:, 0] - 500) / 1000, (1500 - p[:, 1]) / 1000], 1)
class Mesh:
    def __init__(s): s.v = []
    def quads(s, G, mat, flip=False, a=(0, 0, 0)):
        """A grid of points (u, v, 3), closed or not by its maker, smooth normals along the grid."""
        G = np.asarray(G, float); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = np.cross(du, dv) * (-1 if flip else 1); N /= np.linalg.norm(N, axis=2)[:, :, None] + 1e-9; V = np.concatenate([G, N], 2)
        q = [V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, :-1], V[1:, 1:], V[:-1, 1:]]; V = np.stack(q, 2).reshape(-1, 6); s.v.append(np.concatenate([V, np.tile([mat, *a], (len(V), 1))], 1))
    def lathe(s, x, z, prof, mat, n=20, a=(0, 0, 0)):
        w = np.linspace(0, math.tau, n + 1); P = np.array(prof); s.quads(np.stack([np.stack([x + r * np.cos(w), np.full_like(w, y), z + r * np.sin(w)], 1) for r, y in P]), mat, True, a)
    def tube(s, pts, r, mat, n=10):
        p = np.asarray(pts, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; u = np.cross(d, (0, 0, 1.)); bad = np.linalg.norm(u, axis=1) < .2; u[bad] = np.cross(d[bad], (1., 0, 0)); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u); w = np.linspace(0, math.tau, n + 1); s.quads(np.stack([p + r * (np.cos(a) * u + np.sin(a) * v) for a in w]), mat, True)
    def array(s): return np.concatenate(s.v).astype('f4')

def candle(m, fl, x, y, z, h, r=.017): m.lathe(x, z, [(r * .1, y + h - .003), (r * .7, y + h - .001), (r, y + h - .006), (r * 1.04, y + h * .5), (r, y)], 3, 10, (y, h, 0)); fl.append((x, y + h, z))

def build(slots):
    """slots: {k: opening}. Returns stone vertices and the flames."""
    m, fl = Mesh(), []; ks = sorted(slots); top = 1.86
    prof = [(-.004, -.02), (.0, .0), (.016, .012), (.016, .05), (.040, .062), (.052, .085), (.046, .108), (.052, .13), (.085, .14), (.098, .17), (.090, .20), (.098, .225), (.130, .235), (.148, .262), (.142, .29), (.150, WALL)]
    for k in ks:
        x0 = k * PITCH; o = world(slots[k])[::1]; o = o[::-1] if ((o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]).sum() > 0) else o      # clockwise
        o = np.stack([o[:, 0], o[:, 1]], 1); R = [_offset(o, -d if _offset(o, .01)[:, 1].max() < o[:, 1].max() else d) for d, _ in prof]; G = np.stack([np.concatenate([np.stack([r[:, 0] + x0, r[:, 1], np.full(len(r), z)], 1)] * 1 + [[(r[0, 0] + x0, r[0, 1], z)]]) for r, (_, z) in zip(R, prof)]); m.quads(G, 1, False)
        r = R[-1]; c = np.array([0, .74]); d = r - c; hw, y0, y1 = PITCH / 2, FLOOR, top; s = np.minimum(np.where(np.abs(d[:, 0]) > 1e-6, hw / np.maximum(np.abs(d[:, 0]), 1e-6), 1e9), np.where(d[:, 1] > 0, (y1 - c[1]) / np.maximum(d[:, 1], 1e-6), (c[1] - y0) / np.maximum(-d[:, 1], 1e-6))); e = c + d * s[:, None]
        ring = [np.concatenate([q, q[:1]]) for q in (r, e)]; m.quads(np.stack([np.stack([q[:, 0] + x0, q[:, 1], np.full(len(q), WALL)], 1) for q in ring]), 0)
        for sx in (-1, 1):                                        # corners the ring leaves open
            for yy in (y0, y1): m.quads(np.array([[(x0 + sx * hw * .5, c[1], WALL - .004), (x0 + sx * hw, c[1], WALL - .004)], [(x0 + sx * hw * .5, yy, WALL - .004), (x0 + sx * hw, yy, WALL - .004)]]) if False else np.array([[(x0 + sx * hw * .82, yy, WALL - .002), (x0 + sx * hw, yy, WALL - .002)], [(x0 + sx * hw * .82, yy + (.16 if yy < 0 else -.16), WALL - .002), (x0 + sx * hw, yy + (.16 if yy < 0 else -.16), WALL - .002)]]), 0)
        # upper oculus, in its own ring of stone
        a = np.linspace(0, math.tau, 33); cy, rr = 2.42, .30
        m.quads(np.stack([np.stack([x0 + (rr + d) * np.cos(a), cy + (rr + d) * np.sin(a), np.full(33, z)], 1) for d, z in ((0, .0), (.02, .03), (.05, .1), (.045, .16), (.1, .22), (.11, WALL))])[:, ::-1], 1)
        b = np.stack([np.cos(a), np.sin(a)], 1); s = np.minimum(hw / np.maximum(np.abs(b[:, 0]), 1e-6), np.where(b[:, 1] > 0, .95, .56) / np.maximum(np.abs(b[:, 1]), 1e-6)); m.quads(np.stack([np.stack([x0 + (rr + .11) * b[:, 0], cy + (rr + .11) * b[:, 1], np.full(33, WALL)], 1), np.stack([x0 + b[:, 0] * s, cy + b[:, 1] * s, np.full(33, WALL)], 1)])[:, ::-1], 0)
        for i in range(9): u = i / 8 - .5; candle(m, fl, x0 + u * 1.0, FLOOR + .045, .50 + .05 * (i % 2) - .16 * abs(u), .07 + .075 * h1(k, i, 9))
        m.tube([(x0 - .56, FLOOR + .035, .44), (x0 - .3, FLOOR + .035, .50), (x0, FLOOR + .035, .53), (x0 + .3, FLOOR + .035, .50), (x0 + .56, FLOOR + .035, .44)], .014, 4)
        for i in (-.5, 0, .5): m.tube([(x0 + i, FLOOR, .5 - .1 * abs(i)), (x0 + i, FLOOR + .035, .5 - .1 * abs(i))], .008, 4, 6)
    xa, xb = (ks[0] - .5) * PITCH, (ks[-1] + .5) * PITCH; n = 60; X = np.linspace(xa, xb, n)
    m.quads(np.stack([np.stack([X, np.full(n, y), np.full(n, z)], 1) for y, z in ((top - .02, WALL), (top, WALL + .05), (top + .03, WALL + .06), (top + .05, WALL))]), 1)      # string course
    Z = np.linspace(WALL - .02, 7, 30); m.quads(np.stack([np.stack([np.full(n, 0.) + X, np.full(n, FLOOR), np.full(n, z)], 1) for z in Z]), 2)
    for k in range(ks[0], ks[-1] + 2):                            # piers, and ribs that leave them for the dark
        x = (k - .5) * PITCH
        for dx, dz, r in ((0, .06, .085), (-.085, .03, .042), (.085, .03, .042), (-.05, .125, .036), (.05, .125, .036)):
            z = WALL + dz; m.lathe(x + dx, z, [(r, 3.05), (r, .10), (r * 1.25, .07), (r * 1.1, .04), (r * 1.6, 0.), (r * 1.7, -.05), (r * 1.5, -.06), (r * 1.7, FLOOR)], 1, 18); m.lathe(x + dx, z, [(r * 1.9, 3.2), (r * 1.9, 3.16), (r * 1.3, 3.06), (r * 1.3, 3.03), (r, 3.0)], 1, 18)
        u = np.linspace(0, 1, 22)
        for tx, tz in ((0, 3.4), (PITCH, 3.4), (-PITCH, 3.4), (PITCH / 2, .02), (-PITCH / 2, .02)): h = 1.15 if tz > 1 else .8; m.tube(np.stack([x + tx * u, 3.2 + h * np.sin(u * math.pi / 2), WALL + .1 + tz * (1 - np.cos(u * math.pi / 2))], 1), .055, 1, 10)
    m.quads(np.array([[(xa, 3.3, WALL), (xb, 3.3, WALL)], [(xa, 5.5, WALL), (xb, 5.5, WALL)]]), 0)
    return m.array(), np.array(fl, 'f4')


def shards(kind, n=11, seed=3):
    """The opening cut into loose panes: [(centre, polygon)] in window units."""
    import cv2
    from .kit import vor
    p = OPEN[kind].astype('f4'); out = []
    for k, c, q in vor((-20, -20, 1020, 1520), 1000 / n, seed):
        cen = np.array(c); a = q - q.mean(0); q = q[np.argsort(np.arctan2(a[:, 1], a[:, 0]))].astype('f4'); hull = p if kind == 'rose' else p
        r, pt = cv2.intersectConvexConvex(cv2.convexHull(q), cv2.convexHull(hull))
        if r > 40 and pt is not None: pt = pt.reshape(-1, 2); out.append((pt.mean(0), pt))
    return out


class Nave:
    def __init__(s, slots, openings=None):
        import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import gl, moderngl as M
        s.M, s.ctx = M, gl.context(); c = s.ctx; s.slots = slots; st, s.fl = build(slots)
        s.ps = {k: c.program(vertex_shader=v, fragment_shader=f) for k, v, f in (('stone', VS, STONE), ('glass', GLASS_VS, GLASS), ('light', GLASS_VS, LIGHT), ('air', FSQ, AIR), ('post', FSQ, POST), ('spr', SPR_VS, SPR))}
        s.stone = c.vertex_array(s.ps['stone'], [(c.buffer(st.tobytes()), '3f 3f 4f', 'p', 'n', 'a')]); q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); s.air, s.post = (c.vertex_array(s.ps[k], [(q, '2f', 'p')]) for k in ('air', 'post'))
        s.tex = c.texture_array((TW, TH, LAYERS), 4); s.tex.filter = (M.LINEAR_MIPMAP_LINEAR, M.LINEAR); s.tex.swizzle = 'BGRA'; s.tex.repeat_x = s.tex.repeat_y = False; s.tex.anisotropy = 4.
        s.light = c.texture_array((LW, LH, LAYERS), 4, dtype='f2'); s.light.filter = (M.LINEAR_MIPMAP_LINEAR, M.LINEAR); s.light.repeat_x = s.light.repeat_y = False; s.light.build_mipmaps(); s.lf = c.framebuffer([c.texture((LW, LH), 4, dtype='f2')])
        s.ms = c.framebuffer([c.renderbuffer((W, H), 4, samples=4, dtype='f2')], c.depth_renderbuffer((W, H), samples=4)); s.hdr = c.texture((W, H), 4, dtype='f2'); s.hdr.filter = (M.LINEAR_MIPMAP_LINEAR, M.LINEAR); s.hdr.repeat_x = s.hdr.repeat_y = False; s.hf = c.framebuffer([s.hdr])
        s.at = c.texture((W // 4, H // 4), 4, dtype='f2'); s.at.repeat_x = s.at.repeat_y = False; s.af = c.framebuffer([s.at]); s.of = c.framebuffer([c.texture((W, H), 4)])
        r = np.random.default_rng(5); f = np.fft.fftfreq(512)[:, None] ** 2 + np.fft.fftfreq(512)[None] ** 2; f[0, 0] = 1; z = np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(512, 512))) * np.where(f < 4e-5, 0, f ** -.95))); z = (z - z.mean()) / z.std() * .19 + .5; s.noise = c.texture((512, 512), 2, np.stack([np.clip(z, 0, 1), r.random((512, 512))], 2).astype('f4').tobytes(), dtype='f4'); s.noise.build_mipmaps(); s.noise.filter = (M.LINEAR_MIPMAP_LINEAR, M.LINEAR)
        rr = np.random.default_rng(8); s.dust = rr.random((420, 6)); s.ov = None

    def paint(s, layer, img): s.tex.write(img.tobytes(), viewport=(0, 0, layer, TW, TH, 1))

    def view(s, cam):
        x, y, z, yaw, pit, rol, f = cam; a, b, c = map(math.radians, (yaw, pit, rol)); fw = np.array([math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b)]); rt = np.array([math.cos(a), 0, math.sin(a)]); up = np.cross(rt, fw); rt, up = rt * math.cos(c) + up * math.sin(c), up * math.cos(c) - rt * math.sin(c); e = np.array([x, y, z]); n, q = .02, 30.
        V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = rt, up, -fw; V[:3, 3] = -V[:3, :3] @ e; P = np.zeros((4, 4)); P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = 2 * f / W, 2 * f / H, -(q + n) / (q - n), -2 * q * n / (q - n), -1
        return P @ V, e, np.stack([rt, up, fw], 1), f

    def _set(s, k, **u):
        p = s.ps[k]
        for n, v in u.items():
            if n in p: p[n].value = v if not isinstance(v, np.ndarray) else tuple(float(x) for x in v.ravel(order='F'))

    def render(s, t, cam, slotmap, meshes, sky, cand=1., airk=.16, exp=.62, bloom=.34, extra=None, again=False):
        """slotmap: {slot: layer}; meshes: {slot: (vertices p3 n3 uv2 a2, layer its light goes to)}; every other slot is a plain pane of its layer.
        again: the same moment from another camera (motion blur): the glass and its light are already there."""
        c, M = s.ctx, s.M; VM, eye, R, f = s.view(cam); sm = [slotmap.get(i - 4, 0) for i in range(16)]; again or s.tex.build_mipmaps(); s.tex.use(0); s.noise.use(1); s.light.use(2)
        for k in s.ps: s._set(k, uTex=0, uNoise=1, uLight=2, uT=float(t), uCand=float(cand * (1 + .05 * math.sin(t * 17) + .04 * math.sin(t * 29.3))), uSky=tuple(sky), uEye=eye, uM=VM)
        for k in ('stone', 'air', 'spr'): s.ps[k]['uSlot'].value = sm
        vb = {}
        for k, (v, _l) in meshes.items(): b = c.buffer(np.ascontiguousarray(v, 'f4').tobytes()); vb[k] = b
        fmt = ('3f 3f 2f 2f', 'p', 'n', 'uv', 'a'); done = set(); c.disable(M.DEPTH_TEST | M.CULL_FACE | M.BLEND)
        for k, (v, l) in meshes.items():                             # what each window lets through
            if again or l in done: continue
            done.add(l); s.lf.use(); s.lf.clear(0., 0., 0., 1.); x = k * PITCH; O = np.array([[2., 0, 0, -2 * x], [0, -2 / 1.5, 0, 1.], [0, 0, -.1, 0], [0, 0, 0, 1]]); s._set('light', uM=O); bb = c.buffer(_fan(OPEN[s.slots[k]], k, -1).astype('f4').tobytes()); c.vertex_array(s.ps['light'], [(bb, *fmt)]).render(M.TRIANGLES); c.vertex_array(s.ps['light'], [(vb[k], *fmt)]).render(M.TRIANGLES); bb.release()
            s.light.write(s.lf.read(components=4, dtype='f2'), viewport=(0, 0, l, LW, LH, 1))
        again or s.light.build_mipmaps(); s.light.use(2)
        c.enable(M.DEPTH_TEST); s.ms.use(); s.ms.clear(*[x * .9 for x in sky], 1.); s.stone.render(M.TRIANGLES)
        for k in meshes: v = _fan(OPEN[s.slots[k]], k, -1); v[:, 2] = -.012; bb = c.buffer(v.astype('f4').tobytes()); c.vertex_array(s.ps['glass'], [(bb, *fmt)]).render(M.TRIANGLES); bb.release()
        for k in meshes: c.vertex_array(s.ps['glass'], [(vb[k], *fmt)]).render(M.TRIANGLES)
        if extra is not None: eb = c.buffer(np.ascontiguousarray(extra, 'f4').tobytes()); c.vertex_array(s.ps['glass'], [(eb, *fmt)]).render(M.TRIANGLES); eb.release()
        # flames and dust: quads that face the camera
        d = s.dust; X = eye[0] + ((d[:, 0] - .5 + .02 * np.sin(t * .8 + d[:, 3] * 40) - eye[0] / 3.4 + .012 * t) % 1 - .5) * 3.4; Y = -.15 + ((d[:, 1] + t * .02 * (d[:, 4] - .3)) % 1) * 2.6; Z = .1 + d[:, 2] * max(1.4, eye[2] - .3); r = .0028 + .006 * d[:, 5] ** 3
        F1 = s.fl[np.abs(s.fl[:, 0] - eye[0]) < 3.6]; C = np.concatenate([np.stack([X, Y, Z], 1), F1 + (0, .036, 0)]); rx = np.concatenate([r, np.full(len(F1), .020)]); ry = np.concatenate([r, np.full(len(F1), .044)]); nd = len(X)
        col = np.concatenate([np.stack([d[:, 0], .5 + .5 * np.sin(t * 3 + d[:, 4] * 50), d[:, 0], np.ones(nd)], 1), np.stack([F1[:, 0] * 7.3, np.full(len(F1), cand * 1.1), F1[:, 0], -np.ones(len(F1))], 1)]); rt, up = R[:, 0], np.array([0, 1., 0]); V = []
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)): V.append(np.concatenate([C + rt * (a * rx)[:, None] + up * (b * ry)[:, None], np.tile([(a + 1) / 2, (b + 1) / 2], (len(C), 1)), col], 1))
        sb = c.buffer(np.stack(V, 1).reshape(-1, 9).astype('f4').tobytes()); s.ms.depth_mask = False; c.enable(M.BLEND); c.blend_func = M.ONE, M.ONE; c.vertex_array(s.ps['spr'], [(sb, '3f 2f 4f', 'p', 'uv', 'c')]).render(M.TRIANGLES); c.disable(M.BLEND); s.ms.depth_mask = True; c.disable(M.DEPTH_TEST)
        c.copy_framebuffer(s.hf, s.ms); s.hdr.build_mipmaps(); s.af.use(); s._set('air', uCam=R, uF=(W / f, H / f)); s.air.render(M.TRIANGLE_STRIP)
        s.hdr.use(3); s.at.use(4); s.of.use(); s._set('post', uHdr=3, uAir=4, uAirK=float(airk), uExp=float(exp), uBloom=float(bloom)); s.post.render(M.TRIANGLE_STRIP); a = np.frombuffer(s.of.read(components=3), np.uint8).reshape(H, W, 3)[::-1, :, ::-1]
        for b in vb.values(): b.release()
        sb.release(); return a


# ---- the panes of one window as triangles
def flat(kind, slot, layer):
    """The whole window at rest (a fan), and its oculus above."""
    return _fan(OPEN[kind], slot, layer)
def _fan(p, slot, layer, M=None, off=None, loose=0., n=(0, 0, 1)):
    c = p.mean(0); w = lambda q: np.stack([(q[:, 0] - 500) / 1000 + slot * PITCH, (1500 - q[:, 1]) / 1000, np.zeros(len(q))], 1); q = np.roll(p, -1, 0); T = np.stack([np.tile(c, (len(p), 1)), p, q], 1).reshape(-1, 2); P = w(T); uv = T / (DW, DH)
    if M is not None: o = w(c[None]); P = (P - o) @ M.T + o + off; n = M @ (0, 0, 1.)
    return np.concatenate([P, np.tile(n, (len(P), 1)), uv, np.tile([layer, loose], (len(P), 1))], 1)
def cut(p, layer, at, s, roll, flat_=False):
    """A loose piece of glass cut to the outline p (window units), standing in the nave at a point, s units per 1000."""
    c = p.mean(0); q = np.roll(p, -1, 0); T = np.stack([np.tile(c, (len(p), 1)), p, q], 1).reshape(-1, 2); d = (T - 500) * (s / 1000, -s / 1000); a, b = math.cos(roll), math.sin(roll); P = np.stack([at[0] + d[:, 0] * a - d[:, 1] * b, at[1] + d[:, 0] * b + d[:, 1] * a, np.full(len(d), at[2])], 1); return np.concatenate([P, np.tile((0, 0, 1), (len(P), 1)), T / (DW, DH), np.tile([layer, .9], (len(P), 1))], 1)
def oculus(slot, layer):
    a = np.linspace(0, math.tau, 24, endpoint=False); p = np.stack([np.cos(a), np.sin(a)], 1); q = np.roll(p, -1, 0); T = np.stack([p * 0, p, q], 1).reshape(-1, 2); P = np.concatenate([T * .305 + (slot * PITCH, 2.42), np.zeros((len(T), 1)) + .004], 1); uv = T * (.44, -.44 / 1.5) + (.5, 770 / 1500); return np.concatenate([P, np.tile((0, 0, 1), (len(P), 1)), uv, np.tile([layer, 0], (len(P), 1))], 1)
