in vec2 uv; out vec4 o;
uniform vec2 uR, uJit; uniform float uT, uB, uK, uD, uSeed;      // seconds, beats, kick 0..1, seconds since the drop (negative before)
uniform vec3 uRo, uAt; uniform float uF, uRoll;
#define PI 3.14159265
bool gFar = false;            // map's answer came from a bounding ball, not from the thing in it: no half shadow is read off it
float h1(float n){ return fract(sin(n * 127.1) * 43758.5453); }
float h2(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec2 h22(vec2 p){ return vec2(h2(p), h2(p + 71.7)); }
float h3(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float n2(vec2 p){ vec2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + 1.), f.x), f.y); }
float n3(vec3 p){ vec3 i = floor(p), f = p - i; f = f * f * (3. - 2. * f);
  return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + 1.), f.x), f.y), f.z); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a * n2(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= .5; } return s; }
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
float sat(float x){ return clamp(x, 0., 1.); }
vec3 rgb(int h){ vec3 c = vec3((h >> 16) & 255, (h >> 8) & 255, h & 255) / 255.; return pow(c, vec3(2.2)); }
float cap(vec3 p, vec3 a, vec3 b, float r){ vec3 q = p - a, d = b - a; return length(q - d * sat(dot(q, d) / dot(d, d))) - r; }
float cyl(vec3 p, float r, float h){ vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h); return min(max(d.x, d.y), 0.) + length(max(d, 0.)); }
float box(vec3 p, vec3 b, float r){ vec3 q = abs(p) - b + r; return length(max(q, 0.)) + min(max(q.x, max(q.y, q.z)), 0.) - r; }
float ell(vec3 p, vec3 r){ float a = length(p / r), b = length(p / (r * r)); return a * (a - 1.) / max(b, 1e-4); }
vec2 px(){ return ((uv * uR + uJit) - .5 * uR) / uR.x * 2.; }                 // x -1..1, y -1.78..1.78, up
vec3 ray(vec2 p){ vec3 w = normalize(uAt - uRo), u = normalize(cross(w, vec3(sin(uRoll), cos(uRoll), 0))), v = cross(u, w); return normalize(u * p.x + v * p.y + w * uF); }
vec3 film(vec3 c){ c = max(c, 0.); c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
