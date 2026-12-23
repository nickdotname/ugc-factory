// A desert at noon that is a blanket. uMap: the blanket seen from above: height, and where on the blanket each bit is, so the ripples ride on it.
uniform sampler2D uMap; uniform vec4 uBox; uniform vec3 uSand, uSky2, uSun;
float dune(vec2 p){ float a = .62 * p.x + .42 * p.y + 1.1 * sin(.31 * p.y + .4), s = sin(a), r = .5 + .5 * (s + .28 * sin(2. * a + .5)), b = .5 + .5 * sin(.23 * p.x - .55 * p.y + 2. + .8 * sin(.4 * p.x)); return .55 * r * r + .38 * b * r; }
vec4 at(vec2 p){ vec2 q = (p - uBox.xy) / (uBox.zw - uBox.xy); vec4 m = texture(uMap, q); vec2 e = abs(q - .5) * 2.; float k = smoothstep(.93, .985, max(e.x, e.y)); float far = dune(p) + .02; float d = max(0., max(abs(p.x) - 9., abs(p.y) - 14.)); far += (1. - exp(-d * .05)) * 4.4 * pow(n2(p * .055 + 3.), 1.5); vec2 g = mix(uBox.xy, uBox.zw, m.yz); return vec4(mix(m.x, far, k), mix(g, p, k), k); }
float rip(vec2 g){ float a = g.x * .8 + g.y * .6 + .5 * n2(g * .9) + .16 * n2(g * 3.); float s = sin(a * 30.); return (s + .3 * sin(a * 60. + 1.)) * smoothstep(.15, .6, n2(g * .7 + 7.)); }
float hgt(vec2 p){ return at(p).x; }
float mist(float t){ return 1. - exp(-pow(t / 58., 1.6)); }
void main(){
  vec3 ro = uRo; vec2 q = px(); vec3 w = normalize(uAt - uRo), u = normalize(cross(w, vec3(sin(uRoll), 0, cos(uRoll)))), v = cross(u, w); vec3 rd = normalize(u * q.x + v * q.y + w * uF);
  float y = max(rd.z, 0.); vec3 S = mix(rgb(0xfdeccb) * 1.25, uSky2, smoothstep(-.02, .55, y)); vec3 L = normalize(uSun); S += vec3(1., .85, .6) * pow(sat(dot(rd, L)), 60.) * .6;
  float t = .05, h = 0., pt = 0., ph = 0.; bool hit = false; for (int i = 0; i < 170; i++) { vec3 p = ro + rd * t; if (p.z > 6.5 && rd.z > 0.) break; h = p.z - hgt(p.xy); if (h < .0006 * t) { hit = true; break; } pt = t; ph = h; t += h * .55 + .0015 * t; if (t > 120.) break; }
  vec3 c = S; if (hit) { float a = pt, b = t; for (int i = 0; i < 5; i++) { float m = .5 * (a + b); vec3 p = ro + rd * m; if (p.z < hgt(p.xy)) b = m; else a = m; } t = b; vec3 p = ro + rd * t; vec4 M = at(p.xy); float e = max(.028, .0011 * t), f = .035 * smoothstep(16., 2., t); vec4 X = at(p.xy + vec2(e, 0)), X0 = at(p.xy - vec2(e, 0)), Y = at(p.xy + vec2(0, e)), Y0 = at(p.xy - vec2(0, e));
    vec2 g = vec2(X.x - X0.x, Y.x - Y0.x) / (2. * e); float r0 = rip(M.yz); vec2 k = vec2(rip(X.yz) - rip(X0.yz), rip(Y.yz) - rip(Y0.yz)) / (2. * e) * f * .30; vec3 n0 = normalize(vec3(-g, 1)), n = normalize(vec3(-g - clamp(k, -.5, .5) * step(length(M.yz - X.yz), .5), 1));
    float s = 1.; float st = .06; for (int i = 0; i < 34; i++) { vec3 z = p + n0 * .02 + L * st; float d = z.z - hgt(z.xy); s = min(s, 11. * d / st); st += clamp(d * .6, .05, .5); if (s < .005 || z.z > 5.5) break; } s = sat(s); s = s * s * (3. - 2. * s);
    vec3 a0 = uSand * (.90 + .16 * n2(M.yz * 1.3)) * (.96 + .08 * h2(floor(M.yz * 260.))); a0 = mix(a0, a0 * vec3(1.05, .84, .66), .35 * smoothstep(.2, -.8, r0)); 
    float cv = (X.x + X0.x + Y.x + Y0.x - 4. * M.x) / (e * e); float ao = clamp(1. - .010 * cv, .72, 1.1); float df = sat(dot(n, L)); c = a0 * (df * s * vec3(2.75, 2.45, 1.95) + ao * (vec3(.36, .44, .54) * (.55 + .45 * n.z) + uSand * vec3(.30, .20, .12)));
    c += vec3(1., .9, .7) * pow(sat(dot(reflect(rd, n), L)), 12.) * .10 * s; float gt = h2(floor(M.yz * 190.)); c += step(.9965, gt) * pow(sat(dot(n, normalize(L - rd))), 6.) * s * 1.1 * smoothstep(14., 4., t); c = mix(c, S, mist(t)); }
  o = vec4(film(c * .74), 1); }
