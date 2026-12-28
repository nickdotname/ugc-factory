// A fruit on a tree. In one of its pores is the next season, whole, with a fruit on a tree. uS: the season we are in, uD0: how far we start from
// the fruit, uE: the last step's size, uDist: how far we are from the pore. Through the pore everything is uD0/uE times bigger, so the dive never stops.
uniform float uS, uDist, uD0, uE; uniform vec3 uA;
const float R = .42, RP = .0175; float gS;
vec3 sunny(float s){ return s < .5 ? vec3(2.7, 2.4, 1.9) : s < 1.5 ? vec3(2.35, 2.2, 2.05) : vec3(2.7, 2.35, 2.1); }
float hill(vec2 p, float s){ return -2.7 + .9 * sin(p.x * .11 + s * 2.) * sin(p.y * .09 + s) + smoothstep(14., 60., length(p)) * 7. * n2(p * .045 + s * 9.); }
vec3 leafC(vec3 q, float r){ if (gS < .5) return mix(rgb(0x2f7d22), rgb(0x9ac52b), r); if (gS < 1.5) return mix(rgb(0xf4f8fb), rgb(0xcfdde2), r * .5); return mix(rgb(0xff9dba), rgb(0xffe9ee), r); }
vec2 tree(vec3 p, float seed, float near_){                        // foot at the origin
  float tr = cap(p, vec3(0), vec3(.12 * sin(seed * 9.), 2.2, 0), .20 - .045 * p.y) - .03 * n3(p * 7.); vec2 d = vec2(tr, 2.);
  float bump = (.34 * n3(p * 2.9 + seed * 7.) + .15 * n3(p * 8.3) + (near_ > .5 ? .06 * n3(p * 21.) : 0.)) * (gS > .5 && gS < 1.5 ? .85 : 1.);
  float f = length(p - vec3(0, 3.5, 0)) - 1.45; f = smin(f, length(p - vec3(1.05, 3.0, .1)) - .95, .4); f = smin(f, length(p - vec3(-1.05, 3.1, -.1)) - 1.0, .4); f = smin(f, length(p - vec3(.1, 4.3, 0)) - .95, .4); f += bump - .15; return f < d.x ? vec2(f, 3.) : d; }
vec2 map(vec3 p){ gFar = false;
  float g = p.y - hill(p.xz, gS); vec2 d = vec2(g * .75, 1.);
  float fr = length(p) - R; if (fr < d.x) d = vec2(fr, 5.);
  float st = cap(p, vec3(0, R - .02, 0), vec3(.05, R + .42, -.05), .022); st = min(st, cap(p, vec3(.05, R + .42, -.05), vec3(-.4, 1.0, -2.2), .030 - .014 * p.z)); if (st < d.x) d = vec2(st, 2.);
  vec3 l = p - vec3(.20, R + .16, .02); l.xy *= rot(-.5); l.yz *= rot(.35); l.y += l.x * l.x * .8; float lf = ell(l, vec3(.26, .014, .12)); vec3 l2 = p - vec3(-.22, R + .22, -.10); l2.xy *= rot(.6); l2.y += l2.x * l2.x * .8; lf = min(lf, ell(l2, vec3(.24, .014, .11))); if (lf * .7 < d.x) d = vec2(lf * .7, 4.);
  vec3 t = p - vec3(-.6, hill(vec2(-.6, -3.1), gS), -3.1); bool f1 = length(t - vec3(0, 3, 0)) > 4.; vec2 a = f1 ? vec2(length(t - vec3(0, 3, 0)) - 3.4, 3.) : tree(t, 1., 1.); a.x *= .72; if (a.x < d.x) { d = a; gFar = f1; }
  vec2 c = vec2(6.4, 6.4), i = floor(p.xz / c + .5); if (i.y < -.5 && i.y > -9.) { if (i.x == 0. && i.y > -1.5) { } else { vec2 o = (h22(i + gS * 13.) - .5) * 1.6, w = i * c + o; vec3 q = vec3(p.x - w.x, p.y - hill(w, gS), p.z - w.y); float bb = length(q - vec3(0, 2.8, 0)) - 3.0; vec2 b = bb > .8 ? vec2(bb, 3.) : tree(q, h2(i), 0.); b.x *= .7; if (b.x < d.x) { d = b; gFar = bb > .8; } } }
  if (i.y >= -.5 || abs(fract(p.x / c.x + .5) - .5) > .40 || abs(fract(p.z / c.y + .5) - .5) > .40) if (d.x > 1.6) { d.x = 1.6; gFar = true; } 
  return d; }
vec3 nor(vec3 p, float e_){ vec2 e = vec2(e_, -e_); return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x); }
float shade(vec3 p, vec3 l){ float r = 1., t = .04; for (int i = 0; i < 22; i++) { float h = map(p + l * t).x; if (!gFar) r = min(r, 10. * h / t); t += clamp(h, .04, .8); if (r < .01 || t > 9.) break; } return sat(r); }
vec3 sky(vec3 d, vec3 L){ float y = max(d.y, 0.); vec3 a = gS < .5 ? rgb(0x3fb2dc) : gS < 1.5 ? rgb(0xa9d3dc) : rgb(0x8edccf), b = gS < .5 ? rgb(0xf5f3da) : gS < 1.5 ? rgb(0xfdf4ea) : rgb(0xfff0d8); vec3 c = mix(b, a, smoothstep(-.02, .42, y)); float f = fbm(d.xz / (y + .22) * 1.7 + gS * 5. + uT * .03); return mix(c, vec3(1.35), smoothstep(.50, .72, f) * smoothstep(.0, .15, y) * .9); }
// the peel: pits a pore apart, each a little cup with a dark bottom. Returns the push on the normal and the depth
vec4 pores(vec3 p, float s){ vec3 q = p * s, i = floor(q), f = q - i; vec4 r = vec4(0); float best = 9.; for (int x = 0; x < 27; x++) { vec3 g = vec3(x % 3 - 1, (x / 3) % 3 - 1, x / 9 - 1); vec3 c = g + .5 + (vec3(h3(i + g), h3(i + g + 31.), h3(i + g + 77.)) - .5) * .7 - f; float l = length(c); if (l < best) { best = l; r = vec4(c, l); } } return r; }
vec3 peelC(float s){ return s < .5 ? rgb(0xff8410) : s < 1.5 ? rgb(0xd3202c) : rgb(0xffd21f); }
bool scene(vec3 ro, vec3 rd, float t0, float s, out vec3 col, out float far){
  gS = s; vec3 L = normalize(gS < .5 ? vec3(.55, .75, .50) : gS < 1.5 ? vec3(-.60, .50, .55) : vec3(.50, .62, .62)); float t = t0; vec2 h; bool hit = false; for (int i = 0; i < 150; i++) { h = map(ro + rd * t); if (h.x < .0006 * (t - t0) + .00025) { hit = true; break; } t += h.x; if (t - t0 > 90.) break; }
  far = t; if (hit && t - t0 < .06) { ro.y += 3.; }
  vec3 S = sky(rd, L); col = S; if (!hit) return false; vec3 p = ro + rd * t; float m = h.y; vec3 sun = sunny(gS); float e = clamp(.0012 * (t - t0), .0004, .02); vec3 n = nor(p, m > 4.5 ? .001 : max(e, .003)), a = vec3(.7); float gl = .03, tr = 0.;
  if (m < 1.5) { float q = n2(p.xz * 1.2), g = n2(p.xz * 19.), g2 = n2(p.xz * vec2(60., 60.)); if (gS < .5) { a = mix(rgb(0x5f9f28), rgb(0xc9bd44), q * .8) * (.6 + .35 * g + .3 * g2); vec2 k = floor(p.xz * 2.3); vec2 w = fract(p.xz * 2.3) - .5 - (h22(k) - .5) * .7; if (length(w) < .07 && h2(k + 5.) < .3) a = h2(k + 8.) < .5 ? rgb(0xffa21a) : vec3(.95); } else if (gS < 1.5) { a = vec3(1.0, 1.02, 1.04) * (.92 + .10 * q); gl = .10; } else { a = mix(rgb(0x7fb93c), rgb(0xbfd960), q) * (.7 + .3 * g + .15 * g2); vec2 k = floor(p.xz * 5.); if (h2(k) < .42 && length(fract(p.xz * 5.) - .5 - (h22(k) - .5) * .6) < .16) a = rgb(0xffa9c2); } }
  else if (m < 2.5) { a = gS > .5 && gS < 1.5 ? mix(rgb(0x4d3526), vec3(.95), smoothstep(.35, .65, n.y)) : rgb(0x7a5130) * (.7 + .5 * n3(p * vec3(20., 5., 20.))); }
  else if (m < 3.5) { float r = n3(p * 13.); a = leafC(p, r); tr = .35; vec3 k = floor(p * 3.1); vec3 w = fract(p * 3.1) - .5; if (gS < 1.5 ? h3(k) < .20 && length(w) < .36 : false) { a = peelC(gS); gl = .3; } n = normalize(n + (vec3(n3(p * 27.), n3(p * 27. + 9.), n3(p * 27. + 19.)) - .5) * .9); }
  else if (m < 4.5) { a = gS < .5 ? rgb(0x4f9a24) : gS < 1.5 ? rgb(0x7d5a2a) : rgb(0x7fbf3a); gl = .35; tr = .5; }
  else { a = peelC(gS); vec3 d = normalize(p); float near_ = t - t0; float want = gS > .5 && gS < 1.5 ? .45 : 1.; n = d;
    float r0 = length(d - uA) * R; float hold = smoothstep(RP * 1.2, RP * 2.6, r0);      // the pore we are going to has room round it
    for (int o = 0; o < 2; o++) { float s = o == 0 ? 34. : 150.; float fade = smoothstep(2.6 * 34. / s, .5 * 34. / s, near_); if (fade < .01) continue; vec4 q = pores(p + 3.7, s); float c = smoothstep(.46, .10, q.w) * hold * fade * want; n = normalize(n - q.xyz * c * (1. - c) * 5.5 * (o == 0 ? .55 : .3)); a *= 1. - .50 * c * (o == 0 ? 1. : .75); a = mix(a, a * vec3(1.12, .93, .6), (o == 0 ? .5 : .3) * (1. - c) * fade * smoothstep(.35, .7, q.w)); }
    a *= .94 + .12 * n3(p * 9.); a *= mix(1., .80 + .34 * n3(p * 240.), smoothstep(.8, .1, near_)); if (gS > .5 && gS < 1.5) { a = mix(a, rgb(0xf2b04a), .55 * smoothstep(.55, .85, n3(vec3(atan(d.z, d.x) * 7., d.y * 1.6, 3.))) ); float dt = length(fract(p * 46.) - .5); a = mix(a, rgb(0xffd9a0), smoothstep(.14, .06, dt) * step(.6, h3(floor(p * 46.))) * .8); a = mix(a, vec3(.95), smoothstep(.62, .80, d.y + .08 * n3(p * 20.))); }
    vec3 dir = d - uA * dot(d, uA); float lip = exp(-pow((r0 - RP * 1.12) / (RP * .42), 2.)); n = normalize(n - normalize(dir + 1e-6) * lip * 1.0 * smoothstep(3., .3, near_)); a = mix(a, gS < .5 ? rgb(0xffd9a0) : gS < 1.5 ? rgb(0xffe9d2) : rgb(0xfffbd9), .75 * smoothstep(RP * 1.45, RP * 1.02, r0) * smoothstep(2., .2, near_)); gl = .55; tr = .15; }
  float s_ = shade(p + n * .006, L), df = sat(dot(n, L)); float ao = sat(.35 + map(p + n * .22).x * 2.6); if (m > 4.5) ao = .65 + .35 * n.y;
  vec3 amb = gS > .5 && gS < 1.5 ? vec3(.50, .62, .74) : vec3(.46, .58, .62); col = a * (df * s_ * sun + tr * sat(dot(-n, L) * .5 + .5) * sun * .28 + ao * (amb * (.65 + .4 * n.y) + a * vec3(.16, .13, .06)));
  vec3 H = normalize(L - rd); col += gl * pow(sat(dot(n, H)), m > 4.5 ? 34. : 26.) * s_ * .8 * sun * .5; if (m > 4.5) col += .10 * pow(1. - sat(dot(n, -rd)), 3.) * S;
  col = mix(col, S, 1. - exp(-pow((t - t0) / 85., 2.))); return true; }
vec3 bits(vec3 c, vec2 p, float s, float k){                       // snow, petals, seeds: a few layers in the air
  if (k <= 0.) return c; for (int i = 0; i < 5; i++) { float f = float(i), z = 1.4 + f * .8; vec2 q = p * z + vec2(sin(uT * .6 + f) * .3 + f * 3.1, uT * (.55 + .1 * f)); vec2 g = floor(q * 2.2), w = fract(q * 2.2) - .5 - (h22(g + f * 17.) - .5) * .6; if (h2(g + f) > .55) continue; w *= rot(uT * 1.5 + h2(g) * 6.); float r = s > 1.5 ? length(w * vec2(1., 1.9)) : length(w); c = mix(c, s < .5 ? vec3(1., .97, .8) : s < 1.5 ? vec3(1.) : vec3(1., .62, .74), smoothstep(.070, .040, r * (s < .5 ? 2.6 : 1.)) * k * .9); } return c; }
void main(){
  vec2 q = px(); vec3 A = uA, w = -A, u = normalize(cross(w, vec3(sin(uRoll), cos(uRoll), 0))), v = cross(u, w), rd = normalize(u * q.x + v * q.y + w * uF); vec3 ro = A * (R + uDist); float s = uS, s2 = mod(uS + 1., 3.); vec3 c; float far; float t0 = .0;
  float tp = uDist / max(dot(rd, -A), 1e-4); vec3 at = ro + rd * tp - A * R; float r = length(at); float K = (uD0 + uE) / uE;
  bool pore = r < RP; if (pore) { vec3 r2 = A * (R + uD0) + (ro - A * R) * K; scene(r2, rd, tp * K, s2, c, far); c = bits(c, q, s2, smoothstep(.06, .0, uDist)); c *= mix(1., .75, smoothstep(RP * .88, RP, r)); }
  else { scene(ro, rd, t0, s, c, far); c = bits(c, q, s, smoothstep(.6, 3., uDist)); }
  o = vec4(film(c * .84), 1); }
