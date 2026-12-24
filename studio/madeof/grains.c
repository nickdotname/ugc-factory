// The moving parts of studio/madeof_video.py: every grain's flight, the powder standing in the jars, and the final mix of
// light. Positions are a function of time alone, so any frame can be drawn on its own. Units: metres, seconds, linear light.
#include <math.h>
#include <string.h>
#include <stdlib.h>
#define W 1080
#define H 1920
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ss(float u) { u = cl(u, 0, 1); return u * u * (3 - 2 * u); }
static inline float bez(float a, float b, float c, float d, float u) { float v = 1 - u; return v*v*v*a + 3*v*v*u*b + 3*v*u*u*c + u*u*u*d; }
static inline unsigned hs(unsigned x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; return x ^ (x >> 16); }
static inline float rf(unsigned x) { return (hs(x) & 0xffffff) / 16777216.0f; }

// g: CAM_Y CAM_Z F VC JAR_Y TOP NECK ; where grain i is, u seconds into its flight out (back = 0) or back (back = 1)
static int place(int i, const float *p, const float *q, float mx, float u, float d, int back, const float *g, float *o) {
    float a = rf(i * 7 + 1), b = rf(i * 7 + 2), c = rf(i * 7 + 3), e = rf(i * 7 + 4), jy = g[4], top = g[5];
    float na = 6.2831853f * a, nr = g[6] * .72f * sqrtf(b), nx = mx + nr * cosf(na), ny = jy + nr * sinf(na); u = cl(u / d, 0, 1);
    float sw = sinf(p[0] * 9 + p[2] * 7) , sv = cosf(p[2] * 11 - p[0] * 5);
    if (!back) {
        const float k = .74f;
        if (u < k) {                                                    // off the cloth, round, and into a stream over the jar
            float s = u / k; s = s * s * (1.9f - .9f * s);
            float hx = mx + (c - .5f) * .05f, hz = top + .17f + .05f * e;
            o[0] = bez(p[0], p[0] + .07f * sw + .05f * (a - .5f), hx, nx, s);
            o[1] = bez(p[1], p[1] - .10f - .10f * b, jy - .03f + (e - .5f) * .05f, ny, s);
            o[2] = bez(p[2], p[2] + .05f + .06f * sv, hz, top, s);
            float w = sinf(3.14159f * s) * .016f; o[0] += w * sinf(s * 9 + 6 * sw + 5 * c); o[2] += w * cosf(s * 8 + 6 * sv + 5 * a); o[1] += w * sinf(s * 7 + 6.28f * e);
            return 0;
        }
        float s = (u - k) / (1 - k), f = s * (.45f + .55f * s);          // and falls
        o[0] = nx + (q[0] - nx) * s; o[1] = ny + (q[1] - ny) * s; o[2] = top + (q[2] - top) * f; return o[2] < g[7];
    }
    const float k = .20f;
    if (u < k) { float s = u / k; o[0] = q[0] + (nx - q[0]) * ss(s); o[1] = q[1] + (ny - q[1]) * ss(s); o[2] = q[2] + (top - q[2]) * s; return o[2] < g[7]; }
    float s = (u - k) / (1 - k); s = 1 - powf(1 - s, 1.7f);
    float bx = (a - .5f) * .75f, bz = .12f + .42f * c, by = -.42f * b;
    o[0] = bez(nx, nx + bx * .5f, p[0] + bx * .55f, p[0], s); o[1] = bez(ny, jy + by, p[1] - .22f - .25f * e, p[1], s); o[2] = bez(top, top + bz, p[2] + .10f * sv + .12f * (e - .3f), p[2], s);
    return 0;
}

static inline void splat(float *B, float x, float y, float r, const float *c, float w) {
    int x0 = (int)floorf(x - r - .5f), x1 = (int)floorf(x + r + .5f), y0 = (int)floorf(y - r - .5f), y1 = (int)floorf(y + r + .5f);
    if (x0 < 0 || y0 < 0 || x1 >= W || y1 >= H) return;
    for (int j = y0; j <= y1; j++) for (int i = x0; i <= x1; i++) {      // the square of side 2r, exactly covered
        float cx = fminf(i + 1, x + r) - fmaxf(i, x - r), cy = fminf(j + 1, y + r) - fmaxf(j, y - r); if (cx <= 0 || cy <= 0) continue;
        float a = cx * cy * w, *b = B + 4 * (j * (long)W + i); b[0] += a * c[0]; b[1] += a * c[1]; b[2] += a * c[2]; b[3] += a;
    }
}

// Draw everything in the air at time t. on[i] = 1 while the grain is part of the picture; landed[k] counts grains lying in jar k.
void fly(int n, const float *P, const float *Q, const int *grp, const float *mx, const float *col, const float *irr, const float *room,
         const float *t0, const float *d0, const float *t1, const float *d1, float t, float dt, float size, const float *view, const float *g,
         float *air, float *in, float *dens, unsigned char *on, int *landed) {
    memset(air, 0, sizeof(float) * 4 * W * H); memset(in, 0, sizeof(float) * 4 * W * H); memset(dens, 0, sizeof(float) * (W / 4) * (H / 4));
    for (int i = 0; i < n; i++) {
        int back; float u, d;
        if (t < t0[i] || t >= t1[i] + d1[i]) { on[i] = 1; continue; }
        on[i] = 0;
        if (t < t0[i] + d0[i]) { back = 0; u = t - t0[i]; d = d0[i]; } else if (t < t1[i]) { landed[grp[i]]++; continue; } else { back = 1; u = t - t1[i]; d = d1[i]; }
        float A[3], Z[3]; int f = place(i, P + 3 * i, Q + 3 * i, mx[i], u, d, back, g, A); place(i, P + 3 * i, Q + 3 * i, mx[i], fmaxf(0, u - dt), d, back, g, Z);
        float ka = view[2] * g[2] / (A[1] - g[0]), kz = view[2] * g[2] / (Z[1] - g[0]);
        float xa = view[0] + ka * A[0], ya = view[1] - ka * (A[2] - g[1]), xz = view[0] + kz * Z[0], yz = view[1] - kz * (Z[2] - g[1]);
        float r = .5f * size * (.75f + .55f * rf(i * 7 + 5)) * ka, len = hypotf(xa - xz, ya - yz), w = cl(1.25f * 4 * r * r / (4 * r * r + 2 * r * len), .12f, 1) ;
        int m = 1 + (int)(len / (1.3f * r + .7f)); if (m > 14) m = 14;
        float s = ss(cl(u / d * 5, 0, 1)); if (back) s = ss(cl((1 - u / d) * 5, 0, 1));
        float gl = .82f + .40f * rf(i * 7 + 6), c[3]; for (int k = 0; k < 3; k++) c[k] = col[3 * i + k] * gl * (irr[3 * i + k] * (1 - s) + room[k] * s);
        if (f) for (int k = 0; k < 3; k++) c[k] = (col[3 * i + k] + .016f) * gl;     // behind glass: lit by that glass's own plate
        for (int k = 0; k < m; k++) { float v = m > 1 ? k / (float)(m - 1) : 0; splat(f ? in : air, xa + (xz - xa) * v, ya + (yz - ya) * v, r, c, w); }
        int dx = (int)(xa / 4), dy = (int)(ya / 4); if (!f && dx >= 0 && dy >= 0 && dx < W / 4 && dy < H / 4) dens[dy * (W / 4) + dx] += 4 * r * r / 16;
    }
}

// The powder standing in one jar: h metres of it, heaped by `cone`; with slope > 0 it is too little to cover the floor and lies there as a small cone
// of the same volume (h is then what it would be if spread flat); its colours run up the jar in the order they fell in.
// (+ .016: even black powder scatters a little, or a jar of it would look empty)
void pile(float *out, const float *view, const float *g, float jx, float R, float base, float h, float full, float cone, float slope, const float *col, int cn, float gs, int seed) {
    if (h <= 0 || cn < 1) return;
    float jy = g[4], dn = jy - R - g[0], df = jy + R - g[0], k = view[2] * g[2];
    int x0 = cl(view[0] + k * (jx - R) / dn - 2, 0, W - 1), x1 = cl(view[0] + k * (jx + R) / dn + 2, 0, W - 1);
    float r0 = slope > 0 ? cbrtf(3 * R * R * h / slope) : 0, tall = r0 * slope;
    int y0 = cl(view[1] - k * (base + h + tall + cone * 2 - g[1]) / df - 3, 0, H - 1), y1 = cl(view[1] - k * (base - g[1]) / dn + 3, 0, H - 1);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        float acc[4] = {0, 0, 0, 0};
        for (int s = 0; s < 4; s++) {
            float px = x + .25f + .5f * (s & 1), py = y + .25f + .5f * (s >> 1), dx = (px - view[0]) / k, dz = -(py - view[1]) / k;   // the ray: (dx, 1, dz) from the camera
            float oy = g[0] - jy, a = 1 + dx * dx, b = -dx * jx + oy, c = jx * jx + oy * oy - R * R, q = b * b - a * c; if (q <= 0) continue;
            float sq = sqrtf(q), l0 = (-b - sq) / a, l1 = (-b + sq) / a, z = g[1] + dz * l0, hx, hy, li = 1, zc; int side = 1;
            if (slope > 0) {                                             // the little heap: walk the ray in from the glass to its side
                if (dz >= 0) continue;
                float lf = (base - g[1]) / dz, le = fminf(l1, lf), l = l0, st = (le - l0) / 48; int hit = 0; if (le <= l0) continue;
                for (int it = 0; it <= 48 && !hit; it++, l += st) { hx = dx * l - jx; hy = oy + l; z = g[1] + dz * l; float rr = sqrtf(hx * hx + hy * hy); if (z <= base + slope * (r0 * (1 + .10f * sinf(3 * atan2f(hy, hx) + seed)) - rr)) hit = 1; }
                if (!hit) continue; side = 2;
                float u = hx / gs, v = hy / gs * .8f; int cu, cv = (int)floorf(v); u += .5f * (cv & 1); cu = (int)floorf(u); unsigned id = hs(cu * 73856093u ^ cv * 19349663u ^ seed * 83492791u); float fu = u - cu - .5f, fv = v - cv - .5f;
                const float *cc = col + 3 * (int)(rf(id) * .9999f * cn); li = (.72f + .5f * rf(id + 5)) * (1.1f - .9f * (fu * fu + fv * fv)) * (1.05f - .35f * hx / (r0 + 1e-6f));
                for (int m = 0; m < 3; m++) acc[m] += .25f * (cc[m] + .016f) * li; acc[3] += .25f; continue;
            }
            float edge = h - cone; if (edge < 0) edge = 0;
            if (z < base) continue;
            if (z > base + edge) {                                       // over the rim of the heap: down onto its top
                side = 0; float l = (g[1] - base - h) / -dz; int ok = 0;
                for (int it = 0; it < 5; it++) { hx = dx * l - jx; hy = oy + l; float rr = (hx * hx + hy * hy) / (R * R); if (rr > 1) rr = 1; l = (base + h + cone * (1 - 2 * rr) - g[1]) / dz; }
                hx = dx * l - jx; hy = oy + l; ok = l > l0 && l < l1; if (!ok || dz >= 0) continue; z = base + h;
            } else { hx = dx * l0 - jx; hy = oy + l0; }
            float u = side ? atan2f(hx, -hy) * R / gs : hx / gs, v = side ? z / gs : hy / gs * .8f; int cu, cv = (int)floorf(v); u += .5f * (cv & 1); cu = (int)floorf(u);
            unsigned id = hs(cu * 73856093u ^ cv * 19349663u ^ seed * 83492791u ^ side * 977u); float fu = u - cu - .5f, fv = v - cv - .5f;
            zc = (z - base) / full + (rf(id) - .5f) * .05f; int j = cl(zc, 0, .9999f) * cn; const float *cc = col + 3 * j;
            li = (.80f + .36f * rf(id + 5)) * (1.08f - .9f * (fu * fu + fv * fv)); if (!side) li *= 1.12f + .35f * hx / R * -1.0f * .5f; if (rf(id + 9) > .985f) li *= 1.5f;
            for (int m = 0; m < 3; m++) acc[m] += .25f * (cc[m] + .016f) * li; acc[3] += .25f;
        }
        if (acc[3] > 0) { float *o = out + 4 * (y * (long)W + x); float a = acc[3]; for (int m = 0; m < 4; m++) o[m] = o[m] * (1 - a) + acc[m]; }
    }
}

// base: the room with the picture on it. glass: what the jars add on their own; lit: light on white powder behind them. shade: how much of
// the light the cloud takes from what is behind it; thick: from the cloud itself. Everything in linear light; out is sRGB.
void mix(float *base, const float *glass, const float *lit, const float *pl, const float *in, const float *air, const float *shade, const float *thick, float expo, float vig, int seed, unsigned char *out) {
    static unsigned char lut[4097]; if (!lut[4096]) for (int i = 0; i <= 4096; i++) { float x = i / 4096.0f; x = x <= .0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - .055f; lut[i] = (unsigned char)(255 * x + .5f); }
    #pragma omp parallel for schedule(static, 32)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        long i = y * (long)W + x; const float *q = pl + 4 * i, *n = in + 4 * i, *r = air + 4 * i; float an = 1 - expf(-1.5f * n[3]), ar = 1 - expf(-1.5f * r[3]);
        float vx = (x - 540) / 540.0f, vy = (y - 930) / 960.0f, vg = 1 - vig * (vx * vx * .45f + vy * vy * .55f), gr = 1 + (rf((unsigned)i * 3u + seed * 7919u) - .5f) * .05f;
        for (int c = 0; c < 3; c++) {
            float b = base[3 * i + c] * shade[i];
            if (q[3] > 0) b = b * (1 - q[3]) + (glass[3 * i + c] * q[3] + lit[3 * i + c] * q[c]);
            if (an > 0) b = b * (1 - an) + (glass[3 * i + c] + lit[3 * i + c] * n[c] / n[3]) * an;
            if (ar > 0) b = b * (1 - ar) + r[c] / r[3] * thick[i] * ar;
            b *= expo * vg * gr; if (b > .68f) b = .68f + .32f * (1 - expf(-(b - .68f) / .32f));
            out[3 * i + c] = lut[(int)(cl(b, 0, 1) * 4096)];
        }
    }
}
