#version 330
// One of the chums (studio/follow_video.py): a round clay creature with a very big mouth, ray-marched. uCast 0 hippo, 1 toad.
in vec2 uv; out vec4 o;
uniform vec2 uR, uLook, uAt; uniform vec4 uObj; uniform vec3 uSkin, uBelly;
uniform float uCast, uObjKind, uYaw, uPitch, uView, uMouth, uSquash, uGulp, uGlow, uHeat, uLid, uArm, uTime;
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float smax(float a, float b, float k) { return -smin(-a, -b, k); }
float ell(vec3 p, vec3 r) { float a = length(p / r), b = length(p / (r * r)); return a * (a - 1.) / b; }
float cap(vec3 p, vec3 a, vec3 b, float r) { vec3 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0., 1.)) - r; }
float rbox(vec3 p, vec3 b, float r) { vec3 q = abs(p) - b + r; return length(max(q, 0.)) + min(max(q.x, max(q.y, q.z)), 0.) - r; }
float h1(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float vn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(mix(h1(i), h1(i + vec3(1, 0, 0)), f.x), mix(h1(i + vec3(0, 1, 0)), h1(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(h1(i + vec3(0, 0, 1)), h1(i + vec3(1, 0, 1)), f.x), mix(h1(i + vec3(0, 1, 1)), h1(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
vec3 jawUp(vec3 p) { p -= vec3(0, .14, .02); p.yz = rot(-.42 * uMouth) * p.yz; return p + vec3(0, .14, .02); }
vec3 jawLo(vec3 p) { p -= vec3(0, .14, .02); p.yz = rot(.72 * uMouth) * p.yz; return p + vec3(0, .14, .02); }
vec3 eyeC() { return uCast < .5 ? vec3(.19, .71 + .10 * uMouth, .20 - .10 * uMouth) : vec3(.31, .63 + .10 * uMouth, .20 - .10 * uMouth); }
float eyeR() { return uCast < .5 ? .145 : .195; }
float cave(vec3 p) { return ell(p - vec3(0, .10 - .06 * uMouth, .46), vec3(.43, .02 + .30 * uMouth, .46)); }
float skin(vec3 p) {
  vec3 s = vec3(abs(p.x), p.yz);
  float d = ell(p - vec3(0, -.50, 0), vec3(.60, .50, .52));
  if (uGulp >= 0.) { float g = uGulp; d = smin(d, length(p - mix(vec3(0, -.02, .16), vec3(0, -.52, .30), g)) - .27 * smoothstep(1., .75, g) , .22); }
  d = smin(d, ell(p - vec3(0, .30, -.02), vec3(.47, .40, .40)), .18);
  vec3 u = jawUp(p), l = jawLo(p); vec3 us = vec3(abs(u.x), u.yz);
  float up = ell(u - vec3(0, .25, .42), uCast < .5 ? vec3(.50, .21, .36) : vec3(.56, .17, .30));
  if (uCast < .5) up = smin(up, length(us - vec3(.20, .36, .64)) - .11, .10);
  d = smin(d, up, .12);
  d = smin(d, ell(l - vec3(0, .01, .37), uCast < .5 ? vec3(.47, .14, .34) : vec3(.54, .13, .30)), mix(.05, .10, uMouth));
  float lip = ell(p - vec3(0, .125, .60), vec3(.52, .022, .40)); if (uMouth < .2) d = smax(d, -lip, .03);      // the line of a shut mouth
  if (uMouth > .02) d = smax(d, -cave(p), .05);
  if (uCast < .5) { d = smax(d, -(ell(us - vec3(.20, .40, .745), vec3(.035, .045, .06))), .03); float e = ell(s - vec3(.43, .66, -.06), vec3(.12, .15, .06)); e = smax(e, -ell(s - vec3(.44, .67, .0), vec3(.07, .10, .05)), .03); d = smin(d, e, .06); }
  vec3 h = vec3(.62 + .10 * uArm, -.52 + .75 * uArm, .34); d = smin(d, cap(s, vec3(.46, -.28, .10), h, .105), .08); d = smin(d, length(s - h) - .125, .06);
  d = smin(d, ell(s - vec3(.31, -.96, .16), vec3(.23, .13, .30)), .08);
  vec3 c = eyeC(); d = smin(d, length(s - c) - eyeR() * .98, .07);
  return d; }
float obj(vec3 p) {
  if (uObj.w <= 0.) return 9.; vec3 q = (p - uObj.xyz) / uObj.w;
  if (uObjKind < .5) return (length(q) - 1.) * uObj.w;
  q.xy = rot(.5) * q.xy; q.x += .35 * q.y * q.y; float r = .34 * smoothstep(-1.25, .5, q.y) + .03; float d = cap(q, vec3(0, -1.1, 0), vec3(0, .55, 0), r) * .7;
  d = min(d, cap(q, vec3(0, .85, 0), vec3(-.18, 1.3, 0), .08)); return min(d, ell(q - vec3(0, .82, 0), vec3(.30, .12, .30))) * uObj.w; }
vec2 map(vec3 p) {
  p.y = (p.y + 1.08) / (1. - uSquash) - 1.08; p.xz /= 1. + uSquash * .55;
  vec2 r = vec2(skin(p), 1.); vec3 s = vec3(abs(p.x), p.yz), c = eyeC(); float R = eyeR();
  float e = length(s - c) - R * 1.04; vec3 n = normalize(vec3(-.18, 1., .30)); float lid = dot(s - c, n) - R * (1.05 - 2. * uLid);
  if (e < r.x) { r = vec2(e, 2.); } float L = max(length(s - c) - R * 1.14, -lid); if (L < r.x) r = vec2(L, 1.);
  if (uCast < .5) { vec3 l = jawLo(p), u = jawUp(p); float t = rbox(vec3(abs(l.x), l.yz) - vec3(.17, .185, .60), vec3(.062, .085, .045), .03); t = min(t, uMouth > .1 ? rbox(vec3(abs(u.x), u.yz) - vec3(.09, .08, .66), vec3(.055, .055, .04), .025) : 9.); if (t < r.x) r = vec2(t, 3.); }
  if (uMouth > .15) { float g = ell(jawLo(p) - vec3(0, .115, .40), vec3(.27, .06, .30)); if (g < r.x) r = vec2(g, 4.); }
  float b = obj(p); if (b < r.x) r = vec2(b, 5. + uObjKind);
  return r; }
vec3 nrm(vec3 p) { vec2 e = vec2(.0015, -.0015); return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x); }
float shade(vec3 p, vec3 l) { float t = .03, r = 1.; for (int i = 0; i < 16; i++) { float h = map(p + l * t).x; r = min(r, 9. * h / t); t += clamp(h, .03, .16); if (r < .01 || t > 1.9) break; } return clamp(r, 0., 1.); }
float occ(vec3 p, vec3 n) { float a = 0., s = 1.; for (int i = 1; i < 6; i++) { float h = .055 * float(i); a += (h - map(p + n * h).x) * s; s *= .78; } return clamp(1. - 1.7 * a, 0., 1.); }
vec3 party(float a) { return .55 + .45 * cos(6.283 * (a + vec3(0., .33, .67))); }
void main() {
  vec2 q = (uv - .5) * vec2(uR.x / uR.y, 1.) * 2. * uView + uAt; vec3 ro = vec3(q * .30, 6.), rd = normalize(vec3(q * .70, -6.));
  mat2 P = rot(uPitch), Y = rot(uYaw); ro.yz = P * ro.yz; rd.yz = P * rd.yz; vec3 L = normalize(vec3(-.55, .85, .62)); ro.xz = Y * ro.xz; rd.xz = Y * rd.xz; L.xz = Y * L.xz;
  float t = 3.6; vec2 h = vec2(1.); bool hit = false;
  for (int i = 0; i < 90; i++) { h = map(ro + rd * t); if (h.x < .0012 * t * .4) { hit = true; break; } t += h.x * .82; if (t > 8.4) break; }
  if (!hit) { o = vec4(0.); return; }
  vec3 p = ro + rd * t, n = nrm(p); float m = h.y; vec3 w = p; w.y = (w.y + 1.08) / (1. - uSquash) - 1.08; w.xz /= 1. + uSquash * .55; vec3 s = vec3(abs(w.x), w.yz);
  float clay = vn(w * 19.) * .6 + vn(w * 43.) * .4; if (m < 1.5 || m > 5.5) n = normalize(n + .10 * (vec3(vn(w * 19.), vn(w * 19. + 7.), vn(w * 19. + 13.)) - .5));
  vec3 col; float gloss = .25, sss = .35;
  if (m < 1.5) {
    col = mix(uSkin, uBelly, smoothstep(.06, -.10, ell(w - vec3(0, -.52, .30), vec3(.40, .36, .34)))) * (.93 + .12 * clay);
    if (uCast > .5) { float k = 1.; vec3 c = vec3(.34, .02, -.02); for (int i = 0; i < 7; i++) { float a = float(i) * 2.4; vec3 z = vec3(.52 * cos(a), .10 + .34 * sin(a * 1.7), .22 * sin(a) + .02); k = min(k, length(w - z) - .10 - .03 * sin(a * 5.)); } col = mix(uSkin * vec3(.55, .62, .5), col, smoothstep(-.01, .02, k)); }
    col = mix(col, vec3(1., .45, .48), .55 * smoothstep(.17, .04, length(s - vec3(.36, .20, .52))));
    if (uCast < .5) col = mix(col, vec3(.30, .16, .28), smoothstep(.02, -.01, ell(vec3(abs(jawUp(w).x), jawUp(w).yz) - vec3(.20, .40, .745), vec3(.045, .055, .07))));
    float cv = cave(w); if (uMouth > .02) col = mix(vec3(.36, .03, .08), col, smoothstep(.01, .05, cv));
    col = mix(col, vec3(.95, .12, .06), uHeat * (.35 + .65 * smoothstep(-.5, .5, w.y)));
  } else if (m < 2.5) { vec3 c = eyeC(); vec3 d = normalize(s - c); float sg = sign(w.x); vec3 g = normalize(vec3((uLook.x - .16 * sg) * sg, uLook.y, 1.)); float a = dot(d, g); col = vec3(.97, .96, .92); col = mix(col, vec3(.07, .05, .09), smoothstep(.845, .86, a)); col = mix(col, vec3(1.), smoothstep(.985, .99, dot(d, normalize(g + vec3(-.22 * sg, .26, 0.))))); gloss = .9; sss = .1; }
  else if (m < 3.5) { col = vec3(1., .95, .80); gloss = .6; }
  else if (m < 4.5) { col = vec3(.95, .36, .42); gloss = .5; }
  else if (m < 5.5) { vec3 d = normalize(w - uObj.xyz); d.xz = rot(uTime * .7) * d.xz; float la = floor(asin(clamp(d.y, -1., 1.)) * 4.6 + .5), k = max(3., floor(20. * cos(la / 4.6))); float lo = floor(atan(d.z, d.x) / 6.2832 * k); vec2 f = fract(vec2(atan(d.z, d.x) / 6.2832 * k, asin(clamp(d.y, -1., 1.)) * 4.6 + .5)); float e = step(.08, f.x) * step(.08, f.y); float r = h1(vec3(la, lo, 1.)), z = h1(vec3(la, lo, floor(uTime * 3.))); col = e * mix(vec3(.45, .50, .62) * (.5 + r), party(r + uTime * .1), .45) + e * step(.86, z) * 1.6; gloss = 1.; sss = 0.; }
  else { col = w.y > uObj.y + .62 * uObj.w ? vec3(.22, .55, .16) : vec3(.90, .07, .05); gloss = 1.; }
  float dif = max(dot(n, L), 0.), sh = dif > 0. ? shade(p + n * .01, L) : 0., ao = occ(p, n), wrap = max((dot(n, L) + sss) / (1. + sss), 0.); vec3 V = -rd, H = normalize(L + V);
  vec3 F = normalize(vec3(.8, .1, .5)); F.xz = Y * F.xz; vec3 up = vec3(0, 1, 0);
  vec3 lit = vec3(1.30, 1.18, 1.02) * mix(wrap * .45, dif, .6) * (.25 + .75 * sh) * 1.25 + vec3(.62, .60, .78) * (.5 + .5 * dot(n, up)) * ao * .75 + vec3(1., .62, .45) * max(dot(n, F), 0.) * .30 * ao + vec3(.75, .42, .30) * max(-n.y, 0.) * .28 * ao;
  col = col * col; vec3 c = col * lit; c += gloss * .55 * pow(max(dot(n, H), 0.), mix(18., 90., gloss)) * sh; c += .22 * pow(1. - max(dot(n, V), 0.), 3.5) * ao * vec3(1., .9, .95);
  if (uGlow > 0. && m < 4.6) { float cv = cave(w); float k = smoothstep(.16, .02, cv); float a = atan(w.y - .1, w.x); vec3 g = party(floor(a * 3. + uTime * 4.) * .17 + floor(length(w.xy) * 9.) * .21); g = g * g * g; c = mix(c, g * 1.5, .75 * uGlow * k); }
  c = c / (1. + .22 * c); o = vec4(pow(clamp(c * 1.12, 0., 1.), vec3(.4545)), 1.); }
