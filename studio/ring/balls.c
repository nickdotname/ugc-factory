/* Balls in a ring, seen flat: small steps, contacts solved by position, bounce put back on the velocities (studio/ring_video.py). */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define MAXN 4096
#define G 90
static int head[G * G], nxt[MAXN];
static float px[MAXN], py[MAXN];
/* segs: ns x 7 = ax ay bx by radius, and the speed it moves at (vx, vy) */
void step(int n, float *x, float *y, float *vx, float *vy, float *r, float R, int ring, float g, float dt, int sub, int ns, float *segs, float *heat) {
    float h = dt / sub, big = 0; for (int i = 0; i < n; i++) if (r[i] > big) big = r[i]; float cell = big * 2 + 3 > 30 ? big * 2 + 3 : 30.f, off = cell * G / 2;
    for (int s = 0; s < sub; s++) {
        for (int i = 0; i < n; i++) { vy[i] += g * h; float sp = hypotf(vx[i], vy[i]); if (sp > 3800) { vx[i] *= 3800 / sp; vy[i] *= 3800 / sp; } px[i] = x[i]; py[i] = y[i]; x[i] += vx[i] * h; y[i] += vy[i] * h; }
        memset(head, -1, sizeof head);
        for (int i = 0; i < n; i++) { int a = (int)((x[i] + off) / cell), b = (int)((y[i] + off) / cell); if (a < 0) a = 0; if (b < 0) b = 0; if (a >= G) a = G - 1; if (b >= G) b = G - 1; nxt[i] = head[b * G + a]; head[b * G + a] = i; }
        float lim = 900 * h;                                       /* overlaps come apart no faster than this, so that a split never explodes */
        for (int ii = 0; ii < n; ii++) { int i = s & 1 ? n - 1 - ii : ii, a = (int)((x[i] + off) / cell), b = (int)((y[i] + off) / cell); if (a < 1 || b < 1 || a > G - 2 || b > G - 2) continue;
            for (int v = b - 1; v <= b + 1; v++) for (int u = a - 1; u <= a + 1; u++) { if (u < 0 || v < 0 || u >= G || v >= G) continue;
                for (int j = head[v * G + u]; j >= 0; j = nxt[j]) if (j > i) { float dx = x[j] - x[i], dy = y[j] - y[i], q = r[i] + r[j], d2 = dx * dx + dy * dy; if (d2 >= q * q) continue;
                    float d = sqrtf(d2) + 1e-4f, o = (q - d) * .5f; if (o > lim) o = lim; dx /= d; dy /= d; float w = (vx[j] - vx[i]) * dx + (vy[j] - vy[i]) * dy; x[i] -= dx * o; y[i] -= dy * o; x[j] += dx * o; y[j] += dy * o;
                    if (w < -60) { float k = -.42f * w * .5f * h; px[i] += dx * k; py[i] += dy * k; px[j] -= dx * k; py[j] -= dy * k; } } } }
        for (int k = 0; k < ns; k++) { float *S = segs + 7 * k, ax = S[0] + S[5] * h * (s + 1), ay = S[1] + S[6] * h * (s + 1), ex = S[2] - S[0], ey = S[3] - S[1], L = ex * ex + ey * ey + 1e-6f;
            for (int i = 0; i < n; i++) { float t = ((x[i] - ax) * ex + (y[i] - ay) * ey) / L; t = t < 0 ? 0 : t > 1 ? 1 : t; float dx = x[i] - ax - ex * t, dy = y[i] - ay - ey * t, q = r[i] + S[4], d2 = dx * dx + dy * dy; if (d2 >= q * q) continue;
                float d = sqrtf(d2) + 1e-4f; dx /= d; dy /= d; float w = (vx[i] - S[5]) * dx + (vy[i] - S[6]) * dy, o = q - d; float m = 3 * lim + fabsf(S[6]) * h; if (o > m) o = m; x[i] += dx * o; y[i] += dy * o; if (w < -60) { float kk = -.5f * w * h; px[i] -= dx * kk; py[i] -= dy * kk; } } }
        if (ring) for (int i = 0; i < n; i++) { float d = hypotf(x[i], y[i]), q = R - r[i]; if (d <= q) continue; float dx = x[i] / d, dy = y[i] / d, w = vx[i] * dx + vy[i] * dy; x[i] = dx * q; y[i] = dy * q; if (w > 60) { float k = .55f * w * h; px[i] += dx * k; py[i] += dy * k; }
            float a = atan2f(dy, dx) / 6.2831853f; if (a < 0) a += 1; heat[(int)(a * 360) % 360] += w > 0 ? w * h : 0; }
        for (int i = 0; i < n; i++) { vx[i] = (x[i] - px[i]) / h * .9995f; vy[i] = (y[i] - py[i]) / h * .9995f; }
    }
}
/* adds shaded balls to a float picture (h x w x 3) and their cover to a (h x w); c: n x 3, f: how white each one is */
void draw(int n, float *x, float *y, float *r, float *c, float *f, int w, int h, float *o, float *a, float k) {
    for (int i = 0; i < n; i++) { float R = r[i]; int x0 = (int)floorf(x[i] - R - 1), x1 = (int)ceilf(x[i] + R + 1), y0 = (int)floorf(y[i] - R - 1), y1 = (int)ceilf(y[i] + R + 1); if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > w) x1 = w; if (y1 > h) y1 = h;
        for (int v = y0; v < y1; v++) for (int u = x0; u < x1; u++) { float dx = u + .5f - x[i], dy = v + .5f - y[i], d = sqrtf(dx * dx + dy * dy), e = R - d + .5f; if (e <= 0) continue; if (e > 1) e = 1;
            float q = d / R; if (q > 1) q = 1; float nz = sqrtf(1 - q * q * .98f), li = .34f + .74f * (nz * .62f - dx / R * .36f - dy / R * .52f); if (li < .2f) li = .2f; float hx = dx / R + .34f, hy = dy / R + .40f, sp = 1 - (hx * hx + hy * hy) * 13; if (sp < 0) sp = 0; sp = sp * sp * .85f;
            float al = e * k; int p = v * w + u; a[p] += al; for (int m = 0; m < 3; m++) { float z = c[3 * i + m] * li; z = z * (1 - f[i]) + 255 * f[i]; z += (255 - z) * sp; o[3 * p + m] += z * al; } } }
}

/* turned pictures (sprites: nk of s x s x 4, straight alpha, floats 0..255), each k[i] at its place, b across the half */
void stamp(int n, float *x, float *y, float *r, float *an, int *k, float *f, float *spr, int S, int w, int h, float *o, float *a, float wt, float over) {
    for (int i = 0; i < n; i++) { float R = r[i] * over, c = cosf(an[i]), sn = sinf(an[i]), z = S / (2 * R); int x0 = (int)floorf(x[i] - R * 1.42f), x1 = (int)ceilf(x[i] + R * 1.42f), y0 = (int)floorf(y[i] - R * 1.42f), y1 = (int)ceilf(y[i] + R * 1.42f); if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > w) x1 = w; if (y1 > h) y1 = h; float *T = spr + (size_t)k[i] * S * S * 4;
        for (int v = y0; v < y1; v++) for (int u = x0; u < x1; u++) { float dx = u + .5f - x[i], dy = v + .5f - y[i], q = (dx * c + dy * sn) * z + S * .5f - .5f, t = (-dx * sn + dy * c) * z + S * .5f - .5f; int qi = (int)floorf(q), ti = (int)floorf(t); if (qi < 0 || ti < 0 || qi >= S - 1 || ti >= S - 1) continue; float fx = q - qi, fy = t - ti; float *A = T + (ti * S + qi) * 4, *B = A + S * 4, m[4];
            for (int j = 0; j < 4; j++) m[j] = (A[j] * (1 - fx) + A[j + 4] * fx) * (1 - fy) + (B[j] * (1 - fx) + B[j + 4] * fx) * fy; float al = m[3] / 255 * wt; if (al <= 0) continue; float li = 1.06f - .16f * (dx + dy) / R; int p = v * w + u;                    /* rgb is already times alpha */
            a[p] += al; for (int j = 0; j < 3; j++) { float c0 = m[j] * li; c0 = c0 * (1 - f[i]) + m[3] * f[i]; o[3 * p + j] += c0 * wt; } } }
}
