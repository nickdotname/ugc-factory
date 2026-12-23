// Two dyed oils between two clock glasses, a projector lamp behind. uA, uC: the two oils (phase fields, 0..1), uH: loose dye in the water.
uniform sampler2D uA, uC, uH; uniform vec2 uCell; uniform vec3 uP1, uP2, uP3, uP4; uniform float uEye; uniform vec2 uLook;
float bic(sampler2D s, vec2 p){ vec2 q = p / uCell - .5, i = floor(q), f = q - i; f = f * f * f * (f * (f * 6. - 15.) + 10.) * .35 + f * .65; vec2 e = uCell; // softened lookups in a cross: round edges from a coarse grid
  vec2 c = (i + f + .5) * e; return texture(s, c).r * .4 + .15 * (texture(s, c + vec2(e.x, 0) * .8).r + texture(s, c - vec2(e.x, 0) * .8).r + texture(s, c + vec2(0, e.y) * .8).r + texture(s, c - vec2(0, e.y) * .8).r); }
void main(){
  vec2 p = px(); vec2 q = (uv * uR + uJit) / uR; float l = length(p * vec2(1., .9));
  vec2 e = uCell * 1.2; float a0 = bic(uA, q), c0 = bic(uC, q);
  vec2 ga = vec2(bic(uA, q + vec2(e.x, 0)) - bic(uA, q - vec2(e.x, 0)), bic(uA, q + vec2(0, e.y)) - bic(uA, q - vec2(0, e.y)));
  vec2 gc = vec2(bic(uC, q + vec2(e.x, 0)) - bic(uC, q - vec2(e.x, 0)), bic(uC, q + vec2(0, e.y)) - bic(uC, q - vec2(0, e.y)));
  float a = smoothstep(.42, .58, a0), c = smoothstep(.42, .58, c0);
  float dye = bic(uH, q + (ga + gc) * .02), dy2 = bic(uH, q.yx * vec2(.9, .55) + .13 - ga * .02);
  // the light that comes through: each oil is a filter, thickest in the middle of its drop
  vec3 lamp = mix(vec3(1.32, 1.24, 1.04), vec3(1.02, .84, .56), smoothstep(.5, 2.1, l));
  vec3 w = mix(uP3, uP4, smoothstep(.35, .75, dye) * .85);
  vec3 f1 = mix(uP1, uP1 * vec3(1., .52, .30), sat((a0 - .5) * 1.4 + (dy2 - .5) * 1.3)), f2 = mix(uP2, uP2 * vec3(.50, .56, .42), sat((c0 - .5) * 1.2 + (dye - .4) * 1.2));
  vec3 col = lamp * mix(w, vec3(1), 0.) * mix(vec3(1), f1, a) * mix(vec3(1), f2, c);
  // a meniscus is a little lens: dark line at the edge, a bright one inside it, a glint towards the lamp
  float ra = exp(-pow((a0 - .5) / .11, 2.)), rc = exp(-pow((c0 - .5) / .11, 2.));
  col *= 1. - .62 * ra; col *= 1. - .55 * rc;
  col += lamp * uP1 * .55 * exp(-pow((a0 - .74) / .08, 2.)) * a; col += lamp * uP2 * .8 * exp(-pow((c0 - .74) / .08, 2.)) * c;
  vec2 L = normalize(vec2(-.5, .8)); float ga1 = dot(ga, L), gc1 = dot(gc, L);
  col += vec3(1., .96, .85) * (smoothstep(.10, .34, ga1) * exp(-pow((a0 - .62) / .10, 2.)) + smoothstep(.10, .34, gc1) * exp(-pow((c0 - .62) / .10, 2.))) * .75;
  vec2 z0 = p - uLook; col *= 1. - uEye * .90 * c * smoothstep(.30, .16, length(z0));
  // iris threads, only while it looks at you
  vec2 z = p - uLook; float r = length(z), th = atan(z.y, z.x); float fib = n2(vec2(th * 14., r * 5.)) * .6 + n2(vec2(th * 37., r * 9. + 4.)) * .4;
  col *= 1. - uEye * a * (1. - c) * smoothstep(.62, .40, r) * (.62 * smoothstep(.42, .75, fib) - .10);
  col += uEye * a * vec3(.9, .55, .08) * exp(-pow((r - .30) / .06, 2.)) * smoothstep(.35, .6, fib) * .8;
  col += uEye * vec3(1.2) * smoothstep(.075, .055, length(z - vec2(-.13, .17))) + uEye * vec3(.6) * smoothstep(.035, .02, length(z - vec2(.14, -.12)));
  // the rim of the glass, breath of dust
  col *= 1. - .45 * smoothstep(1.55, 2.05, length(p)); col *= .97 + .06 * h2(gl_FragCoord.xy + uT);
  o = vec4(film(col * .82), 1); }
