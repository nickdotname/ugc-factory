// A pale 1970s kitchen, noon light from the left. The wallpaper breathes; uW: how far its flowers have come out of it (0 print, 1 on foot).
uniform float uW, uBr, uS; uniform vec3 uC1, uC2, uC3, uC4, uC5, uC6;    // uS: steps walked, in cells; wall, petals a b c, cupboards, tiles
const float CW = .46, CH = .52;
float gW = 0.;
float swell(vec2 p){ return uBr * (.105 * sin(p.x * 2.3 + sin(p.y * 1.7) + uT * .35) * sin(p.y * 2.1 - uT * .27) + .035 * sin(p.x * 4.1 - p.y * 3. + uT * .5)); }
vec2 warp(vec2 p){ return p + uBr * .075 * vec2(sin(p.y * 3.1 + uT * .9), cos(p.x * 2.7 - uT * .8)); }
// one flower, standing at the origin, its face to +z; w: print .. body, s: its walk (one step a unit), id: its own number
vec2 flower(vec3 p, float w, float s, float id){
  float th = mix(.16, 1., w); float bob = abs(sin(s * PI)) * .045 * w; p.y -= bob; p.xy *= rot(.16 * sin(s * PI) * w); vec3 q = p; q.z /= th; q.z -= .02;
  float a = atan(q.y, q.x) + id * 6.3 + .25 * sin(s * PI) * w, n = 8. + floor(h1(id * 91.7) * 2.) * 2., k = 2. * PI / n; a = mod(a + k * .5, k) - k * .5; float r = length(q.xy); vec3 e = vec3(r * cos(a) - .108, r * sin(a), q.z);
  float pet = ell(e, vec3(.070, .036 * 8. / n + .006, .026)); float mid = ell(q - vec3(0, 0, .018), vec3(.056, .056, .040));
  vec2 d = vec2(pet, 1.); if (mid < d.x) d = vec2(mid, 2.);
  if (w > .02){ float l = .20 * w;
    vec3 v = p; v.y += .15; float sw = sin(s * PI) * .085; for (int i = 0; i < 2; i++) { float g = i == 0 ? 1. : -1.; vec3 h = vec3(g * .030, 0, 0), f = vec3(g * .034 + g * sw, -l + max(0., g * cos(s * PI)) * .05 * w, .012); float c = min(cap(v, h, f, .013), ell(v - f - vec3(.022, -.002, .006), vec3(.045, .022, .028))); if (c < d.x) d = vec2(c, 3.); }
    vec3 u = p - vec3(0, .012, .055 * w + .012); u.x = abs(u.x) - .022; float ey = length(u) - .0115 * w; if (ey < d.x) d = vec2(ey, 4.); }
  d.x *= mix(.35, .8, w); return d; }
vec4 cellof(vec2 p, out float id){ float j = floor(p.y / CH); float dir = mod(j, 2.) < .5 ? 1. : -1.; float x = p.x - dir * uS * CW * .5 + mod(j, 2.) * CW * .5; float i = floor(x / CW); id = h2(vec2(i, j) + uSeed); return vec4(x - (i + .5) * CW, p.y - (j + .5) * CH, dir, id); }
float gId = 0.; 
vec2 U(vec2 a, vec2 b){ return a.x < b.x ? a : b; }
vec2 map(vec3 p){ gFar = false;
  float s = swell(p.xy); float dw = (p.z - s) * .8; vec2 d = vec2(dw, 10.);
  if (dw < .24 && p.y > 1.02) { float id; vec4 c = cellof(warp(p.xy), id); float w = sat(uW * 1.6 - .6 * id); if (w > .02) { vec3 q = vec3(c.x * c.z, c.y - .05, p.z - s - .02 * w); vec2 f = flower(q, w, uS + id * .0, id); if (f.x < d.x) { d = f; gId = id; } } }
  // cupboards, a worktop, the wall of tiles is left out: all paper
  float cb = box(p - vec3(0, .40, .30), vec3(6, .56, .34), .01); if (cb < .1) { vec2 g = vec2(mod(p.x + .31, .62) - .31, p.y - .43); float pan = max(abs(g.x) - .27, abs(g.y) - .40); cb += .016 * (1. - smoothstep(0., .012, pan)) - .016; cb = min(cb, length(vec3(mod(p.x + .31, .62) - .31 - .20, p.y - .72, p.z - .665)) - .026); }
  d = U(d, vec2(cb * .8, 11.)); d = U(d, vec2(box(p - vec3(0, .985, .33), vec3(6, .035, .40), .018), 12.)); d = U(d, vec2(p.y + .16, 13.));
  vec3 k = p - vec3(-.62, 1.02, .34); float kick = uK; k.y -= .03 * kick; k.xy *= rot(.06 * kick); float ke = 9.; if (length(k - vec3(0, .15, 0)) < .5) { ke = max(ell(k - vec3(0, .13, 0), vec3(.20, .16, .20)), -k.y); ke = smin(ke, cap(k, vec3(.15, .14, 0), vec3(.29, .27, 0), .022), .04); ke = min(ke, length(k - vec3(0, .305, 0)) - .026); vec3 h = k - vec3(0, .23, 0); float ha = length(vec2(length(h.xy) - .165, h.z)) - .013; ke = min(ke, max(ha, -h.y)); } else { ke = length(k - vec3(0, .15, 0)) - .42; gFar = ke < d.x; } d = U(d, vec2(ke, 14.));
  vec3 b = p - vec3(.66, 1.02, .33); float bo = max(abs(length(b - vec3(0, .20, 0)) - .20) - .008, b.y - .13); d = U(d, vec2(max(bo, -b.y - .0), 15.)); float fr = 9.; for (int i = 0; i < 4; i++) { float a = float(i) * 1.57 + .5; fr = min(fr, length(b - vec3(cos(a) * .085, .13 + (i == 3 ? .05 : 0.), sin(a) * .085)) - .078); } d = U(d, vec2(fr, 16.));
  vec3 l = p - vec3(.10, 3.62, .95); l.xy *= rot(.05 * sin(uT * 1.3)); float la = max(abs(length(l * vec3(1, 1.15, 1)) - .33) - .008, -l.y - .02); la = min(la, cap(l, vec3(0, .28, 0), vec3(0, 3, 0), .008)); d = U(d, vec2(la * .85, 17.)); d = U(d, vec2(length(l - vec3(0, .07, 0)) - .085, 18.));
  if (uW > .3) { float g = smoothstep(.3, 1., uW), id = floor((p.x - uS * .21) / .42); vec3 q = vec3(mod(p.x - uS * .21, .42) - .21, p.y - 1.02 - .345 * g, p.z - .60); if (abs(q.z) < .2 && q.y > -.5) { q.xz *= rot(-.5); vec2 f = flower(q, g, uS + id, h1(id + 3.)); if (f.x < d.x) { d = f; gId = h1(id + 3.); } } }
  return d; }
vec3 nor(vec3 p){ vec2 e = vec2(.0012, -.0012); return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x); }
float shade(vec3 p, vec3 l){ float r = 1., t = .015; for (int i = 0; i < 26; i++) { float h = map(p + l * t).x; if (!gFar) r = min(r, 9. * h / t); t += clamp(h, .012, .22); if (r < .01 || t > 2.6) break; } r = sat(r); return r * r * (3. - 2. * r); }
void main(){
  vec3 ro = uRo, rd = ray(px()); float t = 1.2, m = 0.; for (int i = 0; i < 110; i++) { vec2 h = map(ro + rd * t); m = h.y; if (h.x < .0007 * t) break; t += h.x; if (t > 14.) break; }
  vec3 p = ro + rd * t; vec2 mm = map(p); m = mm.y; float id = gId; vec3 n = nor(p), a = vec3(.8); float gl = 0.;
  if (m < 9.) { a = id < .36 ? uC2 : id < .70 ? uC3 : uC4; if (m > 1.5) a = id < .36 ? rgb(0x7a4a1c) : id < .7 ? rgb(0xf2c14a) : rgb(0xfff1d0); if (m > 2.5) a = uC5 * .8; if (m > 3.5) a = vec3(.012); gl = .12; }
  else if (m < 10.5) { float i2; vec4 c = cellof(warp(p.xy), i2); vec2 q = c.xy - vec2(0, .05); a = uC1; float lw = smoothstep(.006, .002, abs(q.x - .02 * sin(q.y * 14.)) - .003) * step(q.y, -.06) * step(-.27, q.y); vec2 lf = vec2(abs(q.x) - .045, q.y + .185 - abs(q.x) * .7); float le = smoothstep(.004, -.004, (length(lf / vec2(.045, .017)) - 1.) * .017); a = mix(a, uC5 * 1.15, max(lw, le) * (1. - uW)); float dots = smoothstep(.013, .009, length(vec2(abs(abs(c.x) - CW * .5), abs(c.y) - CH * .5 + .02))); a = mix(a, uC2, dots * .9);
    { float an = atan(q.y, q.x) + i2 * 6.3, nn = 8. + floor(h1(i2 * 91.7) * 2.) * 2., kk = 2. * PI / nn; an = mod(an + kk * .5, kk) - kk * .5; float rr = length(q); vec2 e = (rr * vec2(cos(an), sin(an)) - vec2(.108, 0)) / vec2(.070, .036 * 8. / nn + .006); float pr = smoothstep(1.04, .97, length(e)); float ln = smoothstep(.16, .05, abs(e.y)) * step(-.5, e.x) * step(e.x, .55); vec3 pc = i2 < .36 ? uC2 : i2 < .70 ? uC3 : uC4 * .93; pc *= 1. - .22 * ln; float ol = smoothstep(1.16, 1.10, length(e)); vec3 pp = mix(a, uC5 * .55, ol * .55); pp = mix(pp, pc, pr); pp = mix(pp, i2 < .36 ? rgb(0x7a4a1c) : i2 < .7 ? rgb(0xc9571f) : rgb(0xf0b23a), smoothstep(.060, .055, rr)); a = mix(a, pp, 1. - smoothstep(.02, .25, sat(uW * 1.6 - .6 * i2))); }
    float gh = smoothstep(.012, -.004, length(q) - .155) * smoothstep(.25, .8, uW); a = mix(a, uC1 * vec3(1.06, 1.08, 1.12), gh * .6); }
  else if (m < 11.5) { a = uC5; gl = .25; if (length(vec3(mod(p.x + .31, .62) - .31 - .20, p.y - .72, p.z - .665)) < .03) a = uC2; }
  else if (m < 12.5) { a = rgb(0xf7ecd6); gl = .3; if (p.z > .70) a = rgb(0xe9d2ab); } else if (m < 13.5) { vec2 g = floor(p.xz / .34); a = mod(g.x + g.y, 2.) < .5 ? uC6 : rgb(0xf6ead2); gl = .3; }
  else if (m < 14.5) { a = uC3; gl = .8; if (p.y > 1.02 + .24 && abs(p.x + .62) < .19) a = mix(a, rgb(0x54311a), step(1.31, p.y)); if (abs(p.y - 1.13) < .035 && length(p.xz - vec2(-.62, .34)) < .23) a = mix(a, rgb(0xfff1d0), step(.0, sin(atan(p.x + .62, p.z - .34) * 14.))); }
  else if (m < 15.5) { a = rgb(0xfdf6e6); gl = .7; if (abs(p.y - 1.11) < .012) a = uC2; } else if (m < 16.5) { a = rgb(0xf07a12) * (1. - .12 * n3(p * 130.)); gl = .35; } else if (m < 17.5) { a = uC2 * 1.05; gl = .4; } else a = vec3(1);
  vec3 L = normalize(vec3(-.62, .72, .66)); float s = shade(p + n * .004, L), df = sat(dot(n, L)) * s; float ao = 1.; for (int i = 1; i < 5; i++) { float e = .035 * float(i * i) * .6; ao -= (e - map(p + n * e).x) * .9 / float(i) * 1.2; } ao = clamp(ao, .25, 1.);
  // the window's bars laid over the wall, moving a little, as light through a tree does
  vec3 wp = p + L * (3. / L.z); float bars = smoothstep(.035, .075, abs(mod(wp.x + .25, 1.5) - .75)) * smoothstep(.035, .075, abs(mod(wp.y + .9, 1.6) - .8)); bars = mix(1., bars, .75); 
  vec3 c = a * (df * bars * vec3(2.25, 2.02, 1.62) + ao * (vec3(.60, .60, .58) + .32 * sat(n.y) + vec3(.22, .16, .08) * sat(-n.y + .3))); vec3 h = normalize(L - rd); c += gl * (pow(sat(dot(n, h)), 70.) * s * 1.4 + .10 * pow(1. - sat(dot(n, -rd)), 4.));
  if (m > 17.5) c = vec3(1.7, 1.5, 1.1); o = vec4(film(c * .74), 1); }
