#version 330
// Nub (studio/creature_video.py): a jelly creature made of round cones, ray marched. Every part is a prim (from, to, two radii, colour, kind) worked out
// in Python; this file only joins, lights and paints them. Output is premultiplied, with the coverage in alpha.
#define MAXP 112
in vec2 uv; out vec4 o;
uniform vec2 uR; uniform vec2 uC; uniform vec2 uSpan;            // pixels; centre and size of the window in world units (z = 0 plane)
uniform int uNB, uNS, uN;                                        // prims: [0,uNB) the body, joined softly; [uNB,uNS) skin parts; [uNS,uN) hard parts
uniform vec4 uA[MAXP], uB[MAXP]; uniform vec4 uK[MAXP];          // xyz r | xyz r | rgb, kind (0 skin, 1 its own colour, 2 glossy, 3 matt)
uniform vec4 uHead; uniform mat3 uM;                             // centre and radius; world -> head
uniform int uNE; uniform vec4 uE[8]; uniform vec2 uLook; uniform float uLid, uPupil, uHappy;
uniform vec3 uCol, uBelly, uSss; uniform vec4 uMouth;            // width, open, smile, blush
uniform float uSpots, uStripes, uGlow, uClear, uStars, uMetal, uT, uBeat;
uniform vec4 uHeart, uFood; uniform vec3 uFoodC;                 // what shows through: xyz r

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float cone(vec3 p, vec4 a, vec4 b, out float h) { vec3 pa = p - a.xyz, ba = b.xyz - a.xyz; h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0., 1.); return length(pa - ba * h) - mix(a.w, b.w, h); }
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float skin(vec3 p) { float d = 1e3, h; for (int i = 0; i < uNB; i++) d = smin(d, cone(p, uA[i], uB[i], h), .20); for (int i = uNB; i < uNS; i++) d = smin(d, cone(p, uA[i], uB[i], h), .07); return d; }
float hard(vec3 p) { float d = 1e3, h; for (int i = uNS; i < uN; i++) d = min(d, cone(p, uA[i], uB[i], h)); return d; }
float eyes(vec3 p, out int id) { float d = 1e3; id = 0; for (int i = 0; i < uNE; i++) { float e = length(p - uE[i].xyz) - uE[i].w; if (e < d) { d = e; id = i; } } return d; }
float map(vec3 p) { int e; return min(min(skin(p), hard(p)), eyes(p, e)); }
vec3 nrm(vec3 p) { vec2 e = vec2(.004, -.004); return normalize(e.xyy * map(p + e.xyy) + e.yyx * map(p + e.yyx) + e.yxy * map(p + e.yxy) + e.xxx * map(p + e.xxx)); }

void main() {
    vec2 w = uC + (uv - .5) * uSpan; vec3 ro = vec3(0., 0., 11.), rd = normalize(vec3(w, 0.) - ro); float px = uSpan.x / uR.x;
    float t = 5., d = 0., best = 1e3, bt = t; bool hit = false;
    for (int i = 0; i < 64; i++) {
        d = map(ro + rd * t); if (d < best) { best = d; bt = t; }
        if (d < .0015) { hit = true; break; }
        t += d * .92; if (t > 13.5) break;
    }
    float cov = hit ? 1. : 1. - smoothstep(0., px * 1.3, best); if (cov <= 0.) { o = vec4(0.); return; }
    if (!hit) t = bt;
    vec3 p = ro + rd * t, n = nrm(p); int eid; float ds = skin(p), dh = hard(p), de = eyes(p, eid);
    vec3 key = normalize(vec3(-.45, .75, .62)), fil = normalize(vec3(.8, -.1, .45)), hv = normalize(normalize(vec3(-.62, 1.25, .62)) - rd);
    float ndl = dot(n, key), fre = pow(clamp(1. + dot(n, rd), 0., 1.), 2.6); vec3 c; float open_ = 0.;
    if (de < min(ds, dh)) {                                                        // an eye: white, a big dark pupil that looks, two lights in it, a lid
        vec3 q = uM * (p - uE[eid].xyz) / uE[eid].w; vec2 g = q.xy - uLook * .42; float r = length(g), aa = px / uE[eid].w * 1.5;
        c = vec3(1., .985, .96) * (.74 + .30 * max(ndl, 0.));
        vec3 iris = mix(uCol * .45, vec3(.10, .05, .10), .35); float R = .70 * uPupil;
        c = mix(c, iris, smoothstep(R + aa, R - aa, r)); c = mix(c, vec3(.028, .015, .05), smoothstep(R * .84 + aa, R * .84 - aa, r));
        c += iris * .8 * smoothstep(R * .8, R * .2, length(g - vec2(0., -R * .55))) * step(r, R * .84);
        c = mix(c, vec3(1.), smoothstep(.20 + aa, .20 - aa, length(g - vec2(-.24, .28) * uPupil)));
        c = mix(c, vec3(1.), .85 * smoothstep(.09 + aa, .09 - aa, length(g - vec2(.24, -.20) * uPupil)));
        float lid = mix(1.25, -1.2, uLid), low = mix(-1.3, -.12, uHappy);          // blink from above; a happy eye is pushed up from below
        float cl = max(smoothstep(lid - aa, lid + aa, q.y + .10 * q.x * q.x), smoothstep(low + aa, low - aa, q.y + .45 * q.x * q.x - .1));
        c = mix(c, uCol * (.62 + .45 * max(ndl, 0.)), cl);
    } else {
        float ao = clamp(.45 + map(p + n * .16) / .16 * .55, 0., 1.), thin = clamp(skin(p - n * .30) / -.30, 0., 1.);
        float wrap = clamp(ndl * .5 + .5, 0., 1.); vec3 base = uCol; float gloss = 1., soft = 1.;
        // the colour: the skin, and every part that has its own
        float near = 1e3, h, along = 0., ang = 0.; int id = 0;
        for (int i = 0; i < uN; i++) { float e = cone(p, uA[i], uB[i], h); if (e < near) { near = e; id = i; along = float(i) + h; vec3 ax = p - mix(uA[i].xyz, uB[i].xyz, h); ang = atan(ax.x, ax.z); } }
        vec3 q = uM * (p - uHead.xyz) / uHead.w; bool face = dot(q, q) < 1.7;
        float bel = smoothstep(.1, -.9, q.y) * smoothstep(-.3, .6, face ? q.z : n.z); base = mix(base, uBelly, bel * .55);
        if (uK[id].w < .5) {
            vec2 s = face ? vec2(atan(q.x, q.z + .35) * 2.1, q.y * 2.3) : vec2(ang * 1.5, along * 2.2 + 7.);
            if (uStripes > 0.) base = mix(base, uCol * vec3(.34, .26, .46), uStripes * .8 * smoothstep(.15, .42, sin((face ? q.y * 6.5 + abs(q.x) * 1.6 : along * 7.5) + .5)) * (face ? smoothstep(.35, .8, length(q.xy - vec2(0., -.05))) : 1.));
            if (uSpots > 0.) { vec2 f = floor(s), u = fract(s) - .5; float k = hash(f); u -= (vec2(hash(f + 3.), hash(f + 9.)) - .5) * .45; float r = .17 + .16 * k; base = mix(base, vec3(1., .97, .90), uSpots * .92 * smoothstep(r + .03, r - .03, length(u)) * (face ? smoothstep(.30, .62, length(q.xy - vec2(0., -.08))) : 1.)); }
        } else { float k = id < uNB ? 1. : smoothstep(.05, -.01, near); base = mix(base, uK[id].rgb, k); soft = uK[id].w > 2.5 ? .25 : .7; gloss = uK[id].w > 2.5 ? .15 : 1.; }
        c = base * (.42 + .76 * wrap * wrap) * mix(.62, 1., ao) + base * vec3(.55, .80, .85) * .20 * max(dot(n, fil), 0.);
        c += uSss * (1. - thin) * .42 * soft + base * uSss * .35 * pow(clamp(dot(rd, key) * .5 + .5, 0., 1.), 2.) * soft;      // light that has come through
        // what is inside: a heart on the kick, and the last thing it ate
        if (uK[id].w < .5) {
            vec3 v = uHeart.xyz - ro; float m = length(v - rd * dot(v, rd)) / uHeart.w; c = mix(c, vec3(1., .16, .26), (.55 + .35 * uBeat) * exp(-m * m * 1.6) * mix(.75, 1., uClear));
            v = uFood.xyz - ro; m = length(v - rd * dot(v, rd)) / max(uFood.w, 1e-3); c = mix(c, uFoodC, step(.001, uFood.w) * .75 * smoothstep(1.2, .45, m));
        }
        if (q.z > 0. && face && uK[id].w < .5) {                                    // the mouth and the cheeks
            float aa = px / uHead.w * 1.4; vec2 m = q.xy - vec2(0., -.30); m.y -= uMouth.z * m.x * m.x * 1.5;
            for (int s = -1; s < 2; s += 2) { vec2 b = (q.xy - vec2(float(s) * .66, -.27)) / vec2(.17, .11); c = mix(c, vec3(1., .36, .42), uMouth.w * .60 * exp(-dot(b, b))); }
            vec2 e = vec2(uMouth.x, max(uMouth.y, .030)); float f = (length(m / e) - 1.) * min(e.x, e.y); float in_ = smoothstep(aa, -aa, f);
            vec3 mc = mix(vec3(.34, .03, .09), vec3(1., .42, .46), smoothstep(.0, -.05, length((m - vec2(0., -e.y * .75)) / vec2(e.x * .75, e.y * .7)) - 1.) * step(.05, uMouth.y));
            c = mix(c, mc, in_); open_ = in_;
        }
        if (uStars > 0.) { vec2 g = (face ? q.xy * 7. : vec2(ang * 3., along * 5.)); vec2 f = floor(g), u = abs(fract(g) - .5); float k = hash(f); c += uStars * step(.72, k) * vec3(1., .95, .7) * pow(.5 + .5 * sin(uT * (1.5 + 2. * k) + k * 40.), 3.) * smoothstep(.10, .0, u.x * u.y * 14. + (u.x + u.y) * .22); }
        if (uMetal > 0. && uK[id].w < .5) {                                         // polished: the room in it, light above, a dark band, the floor
            vec3 rf = reflect(rd, n); float e = smoothstep(-.12, .05, rf.y) * .55 + smoothstep(.35, .95, rf.y) * .75 + .18 * smoothstep(-.3, -.9, rf.y) + .35 * smoothstep(.93, .99, sin(rf.x * 5. + rf.y * 2.));
            c = mix(c, mix(uCol, vec3(.86, .92, 1.), .45) * (.12 + 1.05 * e) + vec3(1., .3, .35) * uMouth.w * 0., uMetal * .82 * (1. - open_));
        }
        float sp = max(dot(n, hv), 0.); c += gloss * (1. - open_) * (vec3(1.) * .80 * smoothstep(.982, .990, sp) + vec3(.9, 1., 1.) * .20 * pow(sp, 22.)); // the softbox
        c += gloss * vec3(.62, .95, 1.) * fre * .55;
        float gw = uGlow * (1. - open_); c = mix(c, uCol * 1.25 + .10, gw * .42 * (1. - fre * .4)); c += gw * uCol * (.16 + .20 * uBeat) * (.35 + fre);
        cov *= 1. - uClear * .45 * (1. - fre) * (uK[id].w < .5 ? 1. : 0.);
    }
    o = vec4(clamp(c, 0., 1.4) * cov, cov);
}
