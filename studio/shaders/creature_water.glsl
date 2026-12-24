#version 330
// The water of studio/creature_video.py: a lit dish seen from the side. Light comes down in soft shafts and lies on the floor as caustics; Nub's shadow is on it.
in vec2 uv; out vec4 o; uniform vec2 uR; uniform float uT, uBeat, uLight; uniform vec3 uTop, uLow, uSand; uniform vec3 uShadow; uniform vec2 uCam;
float caus(vec2 p) { float s = 0.; mat2 r = mat2(.8, .6, -.6, .8); vec2 q = p; for (int i = 0; i < 4; i++) { q = r * q * 1.25 + vec2(uT * .22, -uT * .17); q += .55 * sin(q.yx * 1.7 + uT * .5); s += 1. / (1. + 22. * abs(sin(q.x) * .6 + cos(q.y) * .6)); } return s / 4.; }
void main() {
    vec2 w = (uv - .5) * vec2(3.6, 6.4); float g = smoothstep(-.1, 1.05, uv.y); vec3 c = mix(uLow, uTop, g);
    vec2 a = vec2(w.x + 1.5, w.y - 5.2); float an = atan(a.x, -a.y); float sh = .5 + .5 * sin(an * 21. + sin(uT * .35) * 1.3) * sin(an * 9. - uT * .22 + 1.); c += uTop * .20 * sh * sh * smoothstep(.15, 1., uv.y);
    vec3 ro = vec3(uCam * .15, 11.), rd = normalize(vec3(w, 0.) - ro); float t = (-2.75 - ro.y) / min(rd.y, -1e-4); vec3 p = ro + rd * t;
    if (rd.y < 0. && p.z > -6.5) {                                                // the floor, a round one, with a glass edge
        float r = length(p.xz - vec2(0., -1.4)), in_ = smoothstep(4.62, 4.55, r), k = caus(p.xz * 1.5);
        vec3 f = uSand * (.80 + .85 * k) * (1. - .52 * uShadow.z * exp(-dot((p.xz - uShadow.xy) / vec2(.95, .8), (p.xz - uShadow.xy) / vec2(.95, .8))));
        float fog = smoothstep(4., -5.2, p.z); c = mix(c, mix(f, c, fog * .55), in_); c += vec3(.8, 1., 1.) * .30 * smoothstep(.07, .0, abs(r - 4.62));
    }
    vec2 v = uv - .5; c *= 1. - .42 * dot(v, v) * 1.5; o = vec4(c * uLight, 1.);
}
