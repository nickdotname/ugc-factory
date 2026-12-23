// A garden street at eye level. Every thing beside the path is on its way to being the thing after it. uStage: how many changes so far; uRun: how far they have hopped.
uniform float uStage, uRun, uHop, uRoll2, uTake; uniform vec3 uSky, uGr;
const float SP = 2.9; const float N = 7.;
float gK = 0., gM = 0., gT = 0.; vec3 gP;
float thing(vec3 p, float k){                                    // seven things about two and a half metres tall, each a foot, a stem and a top
  if (k < .5) { float d = cyl(p - vec3(0, 1.1, 0), .05, 1.1); d = min(d, cyl(p - vec3(0, .10, 0), .16, .10) - .02); return min(d, length(p - vec3(0, 2.42, 0)) - .30); }                                   // a lamp
  if (k < 1.5) { float d = cap(p, vec3(0), vec3(0, 1.4, 0), .11 - .02 * p.y); return smin(d, length(p - vec3(0, 2.05, 0)) - .82 + .06 * sin(p.x * 9.) * sin(p.y * 9.) * sin(p.z * 9.), .15); }                     // a tree
  if (k < 2.5) { float d = cyl(p - vec3(0, 1.2, 0), .035, 1.25); vec3 q = p - vec3(0, 1.75, 0); float a = atan(q.z, q.x), sc = .05 * abs(sin(a * 4.)); float r = length(q.xz); float c = abs(q.y - .62 * (1. - pow(r / 1.12, 1.6))) * .62 - .02; return min(d, max(c, r - 1.12 + sc)); }                                     // a parasol
  if (k < 3.5) { vec3 q = p - vec3(0, 1.35, 0); float st = cap(p, vec3(0), vec3(0, 1.4, 0), .22 - .06 * sin(p.y * 1.6)); return smin(st, max(ell(q, vec3(.95, .78, .95)), -q.y + .05 * sin(length(q.xz) * 5.)) - .03, .10); }                       // a mushroom
  if (k < 4.5) { float y = p.y; float r = length(p.xz); float co = max((r - .50 * y / 1.55) * .93, y - 1.55); float d = max(co, -y); return min(d, min(length(p - vec3(0, 1.80, 0)) - .56, length(p - vec3(.10, 2.42, 0)) - .40)); }                                     // an ice cream
  if (k < 5.5) { float d = cap(p, vec3(0), vec3(0, 1.4, 0), .07); vec3 q = p - vec3(0, 1.95, 0); float a = atan(q.z, q.x), r = length(q.xz); float w = .62 * sqrt(max(0., 1. - pow((q.y + .02) / .72, 2.))) * (1. - .30 * smoothstep(0., .6, q.y)); float c = max((r - w) * .75, q.y - .42 - .20 * abs(cos(a * 3.))); vec3 l = p - vec3(.26, .62, 0); l.xy *= rot(.45); l.z = l.z; float lf = ell(l, vec3(.07, .60, .17)); l = p - vec3(-.26, .55, 0); l.xy *= rot(-.45); lf = min(lf, ell(l, vec3(.07, .54, .17))); return min(smin(d, c, .08), lf * .8); }     // a tulip
  vec3 q = p - vec3(0, 1.55, 0); float d = max(abs(length(q.xz) - .0) - .62, 0.); d = ell(q, vec3(.74, .92, .74)); d = min(d, cap(p, vec3(0, .62, 0), vec3(0, .30, 0), .012)); return min(d, box(p - vec3(0, .17, 0), vec3(.20, .16, .20), .03)); }                  // a balloon
float type(float i){ return mod(i * 3., N); }                     // neighbours are never alike
float roll(float z){ return uRoll2 * smoothstep(5., 22., z) * .75 * (sin(z * .30 - uB * PI * .5) - sin(-uB * PI * .5) * .3); }
vec2 map(vec3 p){
  float zz = p.z - uRo.z; float gy = .05 * sin(p.z * .35) * sin(p.x * .5) + roll(zz) + smoothstep(1.35, 1.65, abs(p.x)) * .07; vec2 d = vec2((p.y - gy) * .8, 1.);
  float sd = p.x < 0. ? 0. : 1.; float z = p.z - uRun - sd * SP * .5; float i = floor(z / SP + .5); float hop = uHop * (h1(i * 7. + sd) * .35 + .85);
  float zo = i * SP + uRun + sd * SP * .5 - uRo.z; vec3 q = vec3(abs(p.x) - 2.15 + .95 * uTake * (.6 + .4 * h1(i * 3.3 + sd)), p.y - .06 - hop - roll(zo), z - i * SP); float bd = length(q.xz) - 1.5; gFar = false; if (bd > .35) { if (bd < d.x) { d.x = bd; gFar = true; } } else {
    float dist = i * SP + uRun + sd * SP * .5 - uRo.z; float st = uStage + i * .0 - .05 * dist; float s0 = floor(st), m = smoothstep(.30, .95, st - s0); float k0 = type(i + s0 + sd * 3.), k1 = type(i + s0 + 1. + sd * 3.);
    float sq = 1. + .16 * sin(m * PI) ; vec3 qq = q; float tw = sin(m * PI) * 1.2 * (q.y - 1.); qq.xz *= rot(tw + (uHop > 0. ? 0. : .0)); qq.y /= sq; float a = thing(qq, k0), b = m > .001 ? thing(qq, k1) : a; float t = mix(a, b, m) * .78; t -= .10 * sin(m * PI) * .5; if (t < d.x) { d = vec2(t, 2.); gK = k0; gT = k1; gM = m; gP = qq; } }
  // houses, breathing on the beat
  float hs = 5.2; float hz = mod(p.z + hs * .5, hs) - hs * .5, hi = floor((p.z + hs * .5) / hs) + sd * 31.; float hh = 2.0 + 1.1 * h1(hi); vec3 h = vec3(abs(p.x) - 7.4, p.y - roll(zz), hz); float w = box(h - vec3(0, hh * .5, 0), vec3(1.6, hh * .5 + .05 * uK, 2.0), .04); float ro = max(dot(vec2(abs(h.z), h.y - hh - 1.55), normalize(vec2(.72, 1.))) , hh - .02 - h.y); ro = max(ro, abs(h.x) - 1.8); float ho = min(w, ro * .9); if (ho < d.x) gFar = false; if (ho < d.x) d = vec2(ho, ro * .9 < w ? 4. : 3.);
  float he = box(vec3(abs(p.x) - 4.3, p.y - .35 - roll(zz), mod(p.z, 1.) - .5), vec3(.28, .42, .6), .14) - .05 * n3(p * 6.); if (he < d.x) { d = vec2(he * .8, 5.); gFar = false; }
  return d; }
vec3 nor(vec3 p){ vec2 e = vec2(.002, -.002); return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x); }
float shade(vec3 p, vec3 l){ float r = 1., t = .05; for (int i = 0; i < 30; i++) { float h = map(p + l * t).x; if (!gFar) r = min(r, 9. * h / t); t += clamp(h * .8, .04, .5); if (r < .01 || t > 11.) break; } return sat(r); }
vec3 paint(float k, vec3 p, vec3 n){
  if (k < .5) return p.y > 2.08 ? rgb(0xfff6cf) * 1.25 : rgb(0x1f6f6a);
  if (k < 1.5) return p.y < 1.25 ? rgb(0x8a5a34) : mix(rgb(0x3f9a3a), rgb(0x8ccf3f), n3(p * 7.));
  if (k < 2.5) return p.y < 1.72 ? rgb(0xf6efe2) : (sin(atan(p.z, p.x) * 8.) > 0. ? rgb(0xf2392c) : rgb(0xfff8ea));
  if (k < 3.5) { if (p.y < 1.36) return rgb(0xfbeed4); vec3 q = normalize(p - vec3(0, 1.35, 0)); vec2 g = vec2(atan(q.z, q.x) * 1.6, q.y * 3.6); vec2 c = fract(g + vec2(.5 * mod(floor(g.y), 2.), 0)) - .5; return length(c) < .27 ? rgb(0xfff8ea) : rgb(0xf5511e); }
  if (k < 4.5) return p.y < 1.50 ? mix(rgb(0xe8a24c), rgb(0xb8702a), smoothstep(.82, .95, max(sin((p.y + atan(p.z, p.x) * .3) * 24.), sin((p.y - atan(p.z, p.x) * .3) * 24.)))) : p.y < 2.16 ? rgb(0xffb3a0) : rgb(0xfff1c9);
  if (k < 5.5) return p.y < 1.28 ? rgb(0x3f9d3a) : mix(rgb(0xffb400), rgb(0xffe04a), smoothstep(1.4, 2.4, p.y + .2 * sin(atan(p.z, p.x) * 9.)));
  return p.y < .6 ? rgb(0xc98d4e) : (sin(atan(p.z, p.x) * 6.) > 0. ? rgb(0x17a398) : rgb(0xfff3d6)); }
vec3 sky(vec3 d){ float y = max(d.y, 0.); vec3 c = mix(rgb(0xe9f7ec), uSky, smoothstep(0., .55, y)); vec2 q = d.xz / (y + .18) * 1.1; q.y += uT * .12; float f = fbm(q * 1.3 + 3.); float k = smoothstep(.50, .66, f) * smoothstep(.02, .16, y); return mix(c, vec3(1.5, 1.46, 1.38) * (1. - .22 * smoothstep(.62, .85, f)), k); }
void main(){
  vec3 ro = uRo, rd = ray(px()); float t = .3; vec2 h; bool hit = false; for (int i = 0; i < 130; i++) { h = map(ro + rd * t); if (h.x < .0009 * t + .0006) { hit = true; break; } t += h.x; if (t > 70.) break; }
  vec3 S = sky(rd), c = S; if (hit) { vec3 p = ro + rd * t; vec2 m = map(p); float k0 = gK, k1 = gT, mm = gM; vec3 q = gP; vec3 n = nor(p), a = vec3(.8); float gl = .05;
    if (m.y < 1.5) { float x = abs(p.x); vec2 g = p.xz / vec2(.55, .42); g.x += .5 * mod(floor(g.y), 2.); vec2 f = fract(g) - .5; float st = smoothstep(.49, .42, max(abs(f.x), abs(f.y))); vec3 pav = mix(rgb(0xc9ab84), mix(rgb(0xf7e6c6), rgb(0xf2cfa8), h2(floor(g))), st); vec3 gr = mix(uGr, uGr * vec3(1.5, 1.25, .7), n2(p.xz * 1.4)) * (.72 + .5 * n2(p.xz * 26.)); vec2 fl = p.xz * 2.6, fi = floor(fl); float r = h2(fi); vec2 fo = fract(fl) - .5 - (h22(fi + 9.) - .5) * .6; if (r < .3 && length(fo) < .10) gr = length(fo) < .035 ? rgb(0xffd23a) : r < .15 ? vec3(.98) : rgb(0xff5a3c); a = mix(pav, gr, smoothstep(1.42, 1.50, x)); }
    else if (m.y < 2.5) { a = mix(paint(k0, q, n), paint(k1, q, n), smoothstep(.35, .65, mm)); gl = .30; }
    else if (m.y < 3.5) { float sd = p.x < 0. ? 0. : 1., hi = floor((p.z + 2.6) / 5.2) + sd * 31.; float r = h1(hi * 3.1); a = r < .25 ? rgb(0xffe1a8) : r < .5 ? rgb(0xf9b7a2) : r < .75 ? rgb(0xc7e6d0) : rgb(0xfff4e2); vec2 w = vec2(mod(p.z + 2.6, 5.2) - 2.6, p.y); if (abs(w.x) < .34 && w.y < 1.35) a = rgb(0xd8402a); else { vec2 g = vec2(abs(w.x) - 1.15, w.y - 1.15); float b = max(abs(g.x) - .36, abs(g.y) - .42); if (b < 0.) { a = max(-abs(g.x) + .03, -abs(g.y) + .03) > 0. ? vec3(1) : rgb(0x7fb8c4); gl = .4; } else if (b < .07) a = vec3(1); } }
    else if (m.y < 4.5) a = mix(rgb(0xd9603a), rgb(0xb9452c), step(.5, fract(p.y * 5.))); else a = mix(rgb(0x2f8a3a), rgb(0x79b83a), n3(p * 9.));
    vec3 L = normalize(vec3(-.52, .78, -.36)); float s = shade(p + n * .01, L), df = sat(dot(n, L)) * s; float ao = clamp(.45 + map(p + n * .25).x * 2.2, 0., 1.);
    c = a * (df * vec3(2.6, 2.35, 1.95) + ao * (vec3(.42, .56, .62) * (.62 + .5 * n.y) + vec3(.20, .22, .10) * sat(.5 - n.y))); vec3 hh = normalize(L - rd); c += gl * pow(sat(dot(n, hh)), 50.) * s * 1.3; float rim = pow(1. - sat(dot(n, -rd)), 3.); c += rim * .12 * S; c = mix(c, S, 1. - exp(-pow(t / 66., 2.))); }
  o = vec4(film(c * .92), 1); }
