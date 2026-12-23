/* Line engraving, one shape at a time: the shape is a swelling body lit from the upper left; its lines are cuts of that body by parallel planes, so
   they bow over the form, and a line is as thick as its place is dark. Deep shade gets a second set of lines across the first. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float cut(float u, float g, float per, float duty) {      /* how much ink at phase u: distance to the middle of the nearest line, in pixels */
    float px = per / g, f = u / per, d = fabsf(f - floorf(f) - .5f) * px, c = cl(duty * px * .5f - d + .5f, 0, 1), k = cl((px - 1.6f) / 1.6f, 0, 1); if (duty * px < .55f) c *= cl(duty * px / .55f, 0, 1);
    return k * c + (1 - k) * cl(duty, 0, 1); }
/* the one foil: a silver that breaks light into colours; u runs with place, height and time, fine rules cross it like a hologram's */
static void foil(float x, float y, float z, float t, float *o) {
    float u = x * .00135f + y * .00085f + z * .012f + t; if (t >= 9) u = .85f + .085f * sinf(6.2831853f * u * 1.5f); float s = powf(.5f + .5f * cosf(6.2831853f * (u * 1.6f + t * .7f)), 6), g = .5f + .5f * cosf((x * .55f - y * .83f) * 1.05f);
    for (int k = 0; k < 3; k++) { float h = .5f + .5f * cosf(6.2831853f * (u + .02f - k * .333f)); o[k] = cl((.50f + .46f * h) * (1 - s) + s * (.92f + .06f * h) - .09f * g, 0, 1) * 255; } }
/* C: canvas (float rgb, W x H). M, D, Z, E: mask 0..255, depth inside the shape in px, height, the drawn edge 0..255 (or 0): all w x h with its corner at x0, y0 */
void engrave(float *C, int W, int H, const uint8_t *M, const float *D, const float *Z, const uint8_t *E, int x0, int y0, int w, int h, const float *p) {
    const float *ink = p, *tint = p + 3; float per = p[6], ax = p[7], ay = p[8], bul = p[9], lx = p[10], ly = p[11], lz = p[12], bias = p[13], con = p[14], xt = p[15], bx = p[16], by = p[17], soft = p[18], ox = p[19], oy = p[20], alpha = p[22], sh = p[23], fo = p[24], ft = p[25]; int mode = (int)p[21];
    float *U = malloc(sizeof(float) * w * h), *V = malloc(sizeof(float) * w * h);
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int i = y * w + x; if (!M[i] && !(x && M[i - 1]) && !(y && M[i - w]) && !(x + 1 < w && M[i + 1]) && !(y + 1 < h && M[i + w])) continue;
        float X = x + x0 - ox, Y = y + y0 - oy, z = Z[i];
        U[i] = mode == 1 ? sqrtf(X * X + Y * Y) + per * atan2f(Y, X) * ax / 6.2831853f : mode == 3 ? atan2f(Y, X) * per * ax : X * ax + Y * ay + bul * z;
        V[i] = X * bx + Y * by - bul * z; }
    for (int y = 0; y < h; y++) { int Yc = y + y0; if (Yc < 0 || Yc >= H) continue; for (int x = 0; x < w; x++) { int Xc = x + x0, i = y * w + x; if (Xc < 0 || Xc >= W || !M[i]) continue;
        int l = x && M[i - 1] ? i - 1 : i, r = x + 1 < w && M[i + 1] ? i + 1 : i, u = y && M[i - w] ? i - w : i, d = y + 1 < h && M[i + w] ? i + w : i; float ix = r - l ? 1.f / (r - l) : 0, iy = d - u ? (float)w / (d - u) : 0;
        float zx = (Z[r] - Z[l]) * ix, zy = (Z[d] - Z[u]) * iy, n = 1.f / sqrtf(1 + zx * zx + zy * zy), lam = (-zx * lx - zy * ly + lz) * n, tone = bias + con * (1 - lam);
        float gx = U[r] - U[l], gy = U[d] - U[u]; if (mode == 1 || mode == 3) { gx -= per * roundf(gx / per); gy -= per * roundf(gy / per); } gx *= ix; gy *= iy; float g = sqrtf(gx * gx + gy * gy) + 1e-4f;
        if (soft > 0) tone *= cl(D[i] / soft, 0, 1);
        float c = tone > .03f ? cut(U[i], g, per, cl(tone, 0, .86f)) : 0;
        if (tone > xt) { float hx = (V[r] - V[l]) * ix, hy = (V[d] - V[u]) * iy, q = sqrtf(hx * hx + hy * hy) + 1e-4f, e = cut(V[i], q, per, cl((tone - xt) * 1.3f, 0, .7f)); c = c + e - c * e; }
        if (E) { float e = E[i] / 255.f; c = c + e - c * e; }
        float m = M[i] / 255.f * alpha, *q = C + 3 * ((long)Yc * W + Xc), s = 1 - sh * cl(tone, 0, 1), fc[3]; if (fo > 0) foil(Xc, Yc, Z[i], ft, fc);
        for (int k = 0; k < 3; k++) { float f = fo > 0 ? fc[k] * s : tint[k] >= 0 ? tint[k] * s : q[k]; f += (ink[k] - f) * c; q[k] += (f - q[k]) * m; } } }
    free(U); free(V); }
/* a field: phase and darkness given for every pixel of a box (skies, floors, walls, beams) */
void field(float *C, int W, int H, const float *U, const float *T, int x0, int y0, int w, int h, const float *p) {
    float per = p[3];
    for (int y = 0; y < h; y++) { int Yc = y + y0; if (Yc < 0 || Yc >= H) continue; for (int x = 0; x < w; x++) { int Xc = x + x0, i = y * w + x; if (Xc < 0 || Xc >= W || T[i] < .01f) continue;
        int l = x ? i - 1 : i, r = x + 1 < w ? i + 1 : i, u = y ? i - w : i, d = y + 1 < h ? i + w : i; float gx = U[r] - U[l], gy = U[d] - U[u]; gx -= per * roundf(gx / per); gy -= per * roundf(gy / per); gx /= (r - l) ? r - l : 1; gy /= (d - u) ? (d - u) / (float)w : 1;
        float c = cut(U[i], sqrtf(gx * gx + gy * gy) + 1e-4f, per, cl(T[i], 0, 1)), *q = C + 3 * ((long)Yc * W + Xc); for (int k = 0; k < 3; k++) q[k] += (p[k] - q[k]) * c; } } }
/* lay a picture with its own cover (float rgba, colour already times cover) on the canvas */
void lay(float *C, int W, int H, const float *S, int x0, int y0, int w, int h, float a) {
    for (int y = 0; y < h; y++) { int Yc = y + y0; if (Yc < 0 || Yc >= H) continue; for (int x = 0; x < w; x++) { int Xc = x + x0; if (Xc < 0 || Xc >= W) continue; const float *s = S + 4 * ((long)y * w + x); if (s[3] <= 0) continue; float *q = C + 3 * ((long)Yc * W + Xc), k = 1 - s[3] * a; q[0] = q[0] * k + s[0] * a; q[1] = q[1] * k + s[1] * a; q[2] = q[2] * k + s[2] * a; } } }
/* rules: polylines with a width at every point, drawn into a cover buffer 0..255 (the darkest wins, so crossings stay one ink) */
void wire(uint8_t *A, int W, int H, const float *P, const float *w, const int *len, int nl, int closed) {
    int o = 0; for (int l = 0; l < nl; l++) { int n = len[l]; for (int i = 0; i < n - 1 + closed; i++) { int a = o + i, b = o + (i + 1) % n; float ax = P[2 * a], ay = P[2 * a + 1], bx = P[2 * b], by = P[2 * b + 1], wa = w[a] * .5f, wb = w[b] * .5f, wm = (wa > wb ? wa : wb) + 1;
            float lo = fminf(ax, bx) - wm, hi = fmaxf(ax, bx) + wm, to = fminf(ay, by) - wm, bo = fmaxf(ay, by) + wm; if (!(hi >= 0 && lo < W && bo >= 0 && to < H)) continue;
            int x0 = lo < 0 ? 0 : (int)lo, x1 = hi > W - 1 ? W - 1 : (int)hi + 0, y0 = to < 0 ? 0 : (int)to, y1 = bo > H - 1 ? H - 1 : (int)bo; float dx = bx - ax, dy = by - ay, q = dx * dx + dy * dy + 1e-6f;
            for (int y = y0; y <= y1; y++) { int xa = x0, xb = x1; if (fabsf(dy) > 1e-3f && (hi - lo) > 3 * wm) { float r = wm * sqrtf(q) / fabsf(dy), xm = ax + (y - ay) * dx / dy; xa = (int)fmaxf(x0, xm - r - 1); xb = (int)fminf(x1, xm + r + 1); }
                uint8_t *R = A + (long)y * W; for (int x = xa; x <= xb; x++) { float px = x - ax, py = y - ay, f = cl((px * dx + py * dy) / q, 0, 1), ex = px - f * dx, ey = py - f * dy, h = wa + (wb - wa) * f, k = h < .5f ? 2 * h : 1, c = k * cl(fmaxf(h, .5f) - sqrtf(ex * ex + ey * ey) + .5f, 0, 1); uint8_t v = (uint8_t)(c * 255); if (v > R[x]) R[x] = v; } } }
        o += n; } }
/* ink a cover buffer on the canvas; foil when fo > 0 */
void ink(float *C, const uint8_t *A, int W, int H, const float *p) { for (long i = 0; i < (long)W * H; i++) if (A[i]) { float a = A[i] / 255.f * p[3], fc[3] = {p[0], p[1], p[2]}; if (p[4] > 0) foil(i % W, i / W, 0, p[5], fc); for (int k = 0; k < 3; k++) C[3 * i + k] += (fc[k] - C[3 * i + k]) * a; } }
/* the sheet: grain and fibres in the paper, a printed line standing a hair proud of it, corners a little darker */
void finish(const float *C, const float *G, int W, int H, float dx, float vg, uint8_t *O) { for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { long i = (long)y * W + x; int u = y > 1 ? -2 * W : 0, l = x > 1 ? -2 : 0; const float *q = C + 3 * i; float e = (q[1] - C[3 * (i + u + l) + 1]) * .055f, a = (x - W * .5f) / W, b = (y - H * .5f) / H, v = 1 - vg * (a * a + b * b);
        for (int k = 0; k < 3; k++) { float f = (q[k] + e) * v * G[i]; O[3 * i + 2 - k] = (uint8_t)cl(f + .5f, 0, 255); } } }
