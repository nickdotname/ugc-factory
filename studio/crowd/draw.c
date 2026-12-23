/* The crowd games' picture (studio/crowd_video.py), drawn into one linear-light float page and developed at the end.
   Everybody is a pile of tapered capsules with a real normal, so the light behind them draws a true rim and the light
   in front models them. Called from Python (stage.py) through ctypes; compiled there: cc -O3 -shared draw.c -lm      */
#include <math.h>
#include <string.h>
#include <stdlib.h>
#define W 1080
#define H 1920
#define LW 270
#define LH 480
static float B[H][W][3], S[LH][LW][3], T[LH][LW][3], ang[H][W], rad[H][W], BX[H][W], BY[H][W];      /* BX BY: where each pixel is on the far picture (sky, sun, skyline), which the camera pans, zooms and tilts */
static unsigned char gr[H + 64][W + 64];
static inline float cl(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static inline float sm(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline float mix(float a, float b, float t) { return a + (b - a) * t; }
static unsigned rs = 12345; static float rnd(void) { rs = rs * 1664525u + 1013904223u; return (rs >> 8) / 16777216.f; }

/* smooth value noise, tiled 64 */
static float nt[64][64];
static float noise(float x, float y) {
    int a = (int)floorf(x), b = (int)floorf(y); float u = x - a, v = y - b; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    #define N(i, j) nt[(b + j) & 63][(a + i) & 63]
    return mix(mix(N(0, 0), N(1, 0), u), mix(N(0, 1), N(1, 1), u), v);
}
static float fbm(float x, float y) { return .55f * noise(x, y) + .3f * noise(x * 2.1f + 7, y * 2.1f) + .15f * noise(x * 4.3f, y * 4.3f + 3); }

void init(unsigned seed) {
    rs = seed * 2654435761u + 99; for (int i = 0; i < 64; i++) for (int j = 0; j < 64; j++) nt[i][j] = rnd();
    for (int y = 0; y < H + 64; y++) for (int x = 0; x < W + 64; x++) gr[y][x] = (unsigned char)(127 + 60 * (rnd() + rnd() - 1));
}
void aim(float cx, float cy, float zoom, float roll, float px, float py) {      /* the far picture's (540, 905) is at px py on the page, zoomed and rolled; cx cy: the middle of the burst on it */
    float co = cosf(roll) / zoom, si = sinf(roll) / zoom;
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float ex = x + .5f - px, ey = y + .5f - py, u = 540 + ex * co + ey * si, v = 905 - ex * si + ey * co, dx = u - cx, dy = v - cy; BX[y][x] = u; BY[y][x] = v; ang[y][x] = atan2f(dy, dx); rad[y][x] = sqrtf(dx * dx + dy * dy); }
}

#define la_(p) p[15]
#define lb_(p) p[16]
/* The sky, its burst of rays, the split sun. p: 0 cx 1 cy 2 r, 3-5 sky top, 6-8 sky low, 9-11 A, 12-14 B, 15 level A, 16 level B, 17 turn, 18 rays, 19 split softness,
   20 grooves turn, 21 star amount, 22 ring pulse, 23 horizon y, 24 split x, 25 26 how much of A and B lies on the ground */
void sky(const float *p) {
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float X = BX[y][x], Y = BY[y][x], g = sm(-100, p[23], Y), ddx = X - p[0], ddy = Y - p[1], r = sqrtf(ddx * ddx + ddy * ddy), a = ang[y][x], side = sm(-p[19], p[19], X - p[24]), *o = B[y][x];
        float n = 12 / (float)M_PI, w = (a + p[17]) * n; w -= floorf(w); float e = 10.f / (r * .26f + 1); float ray = sm(.25f - e, .25f + e, w) - sm(.75f - e, .75f + e, w);
        float fall = 1.f / (1 + (r - p[2]) * (r - p[2]) * (r > p[2]) / 160000.f), la = p[15], lb = p[16];
        for (int c = 0; c < 3; c++) {
            float hue = mix(p[9 + c] * la, p[12 + c] * lb, side), v = mix(p[3 + c], p[6 + c], g);
            v += hue * fall * (.10f + p[18] * ray);
            v += hue * .30f * expf(-fmaxf(0, r - p[2]) / 90.f);
            o[c] = v;
        }
        if (Y < p[23]) { int gx = (int)floorf(X / 34), gy = (int)floorf(Y / 34); unsigned q = (unsigned)(gx * 73856093) ^ (unsigned)(gy * 19349663); q = (q ^ (q >> 13)) * 1274126177u; float hx = (gx + .1f + .8f * ((q >> 4 & 255) / 255.f)) * 34 - X, hy = (gy + .2f + .6f * ((q >> 12 & 255) / 255.f)) * 34 - Y, tw = .5f + .5f * sinf(p[27] + (q & 63)); if ((q >> 20 & 15) < 4) { float s = p[21] * tw * expf(-(hx * hx + hy * hy) / (1.5f + 3 * (q >> 24 & 3))) * (1 - g * .8f); o[0] += s; o[1] += s * .95f; o[2] += s * .85f; } }
        if (Y > p[23]) { float dy = fminf(1.2f, (Y - p[23]) / 1015.f), wv = .5f + .5f * noise(X * .010f, 40 * powf(dy + .02f, .6f)), k = (.05f + .55f * expf(-dy * 3.4f) * wv) * expf(-powf((X - p[24]) / (130 + 900 * dy), 2));      /* the ground: the sun lying along the aisle */
            for (int c = 0; c < 3; c++) o[c] = p[6 + c] * .22f + mix(p[9 + c] * la_(p) * p[25], p[12 + c] * lb_(p) * p[26], sm(-40 - 260 * dy, 40 + 260 * dy, X - p[24])) * k; }
        if (r < p[2] + 2 && Y < p[23] + 3) {                                                   /* the sun: a record, half and half */
            float cov = sm(p[2] + 1.2f, p[2] - 1.2f, r), q = r / p[2], gv = .5f + .5f * sinf(r * .62f), sheen = powf(fabsf(cosf(a + p[20])), 14.f), ring = expf(-powf((q - p[22]) * 9, 2)) * (p[22] > 0);
            float s2 = sm(-2.f, 2.f, X - p[24]);
            for (int c = 0; c < 3; c++) {
                float la2 = p[15], lb2 = p[16], h = mix(p[9 + c] * (.10f + 1.02f * la2), p[12 + c] * (.10f + 1.02f * lb2), s2), lv = mix(la2, lb2, s2);
                float v = h * (.78f + .22f * q * q) * (1 - .10f * gv) + h * sheen * .16f + (.35f * h + .06f * lv) * ring; if (q > .985f) v = v * 1.5f + .05f * lv;
                o[c] = mix(o[c], v, cov);
            }
        }
    }
}

/* A flat shape from an 8-bit mask over the whole page (hills, a skyline, a gym wall): col under light from the sun */
void plate(const unsigned char *m, const float *p) {                          /* p: 0-2 col, 3-5 A glow, 6-8 B glow, 9 split x, 10 reach, 11 the ground, 12 13 how much the left and the right jump, 14 where in the ripple */
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float X = BX[y][x], s = sm(-160, 160, X - p[9]), st = 1 + mix(p[12], p[13], s) * (.6f + .4f * sinf(X * .012f + p[14])), Y = p[11] - (p[11] - BY[y][x]) / st;
        if (Y < 500 || BY[y][x] > 912) continue; X = X < 1 ? 1 - X : X > W - 2 ? 2 * W - 3 - X : X; X = cl(X, 0, W - 1.01f); int i = (int)X, j = (int)Y; float u = X - i, v = Y - j; const unsigned char *q = m + j * W + i; float a = mix(mix(q[0], q[1], u), mix(q[W], q[W + 1], u), v) / 255.f; if (a <= 0) continue; float k = expf(-rad[y][x] / p[10]);
        for (int c = 0; c < 3; c++) B[y][x][c] = mix(B[y][x][c], p[c] + k * mix(p[3 + c], p[6 + c], s), a); }
}

/* Capsules, back to front (flags 2: a beach ball, turned by shade0). 20 floats each: x0 y0 r0 x1 y1 r1 | albedo 3 | fill 3 | rim 3 | shade0 shade1 | rim dir x y | flags(1: flat ink) */
#define NP 20
static void cap(const float *p, int ya, int yb) {
    float x0 = p[0], y0 = p[1], r0 = p[2], x1 = p[3], y1 = p[4], r1 = p[5], m = fmaxf(r0, r1) + 1.5f, bx = x1 - x0, by = y1 - y0, L = bx * bx + by * by + 1e-4f;
    int X0 = (int)fmaxf(0, floorf(fminf(x0, x1) - m)), X1 = (int)fminf(W - 1, ceilf(fmaxf(x0, x1) + m)), Y0 = (int)fmaxf(ya, floorf(fminf(y0, y1) - m)), Y1 = (int)fminf(yb - 1, ceilf(fmaxf(y0, y1) + m));
    float lx = p[17], ly = p[18]; int flat = p[19] > .5f && p[19] < 1.5f, ball = p[19] > 1.5f;
    for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) {
        float px = x + .5f - x0, py = y + .5f - y0, t = cl((px * bx + py * by) / L, 0, 1), r = r0 + (r1 - r0) * t, dx = px - bx * t, dy = py - by * t, d2 = dx * dx + dy * dy;
        if (d2 > (r + .7f) * (r + .7f)) continue;
        float d = sqrtf(d2), cov = cl(r + .5f - d, 0, 1) * fminf(1, r * 2), *o = B[y][x];
        if (flat) { for (int c = 0; c < 3; c++) o[c] = mix(o[c], p[6 + c], cov); continue; }
        float q = d / (r + 1e-3f); if (q > 1) q = 1; float nx = dx / (r + 1e-3f), ny = dy / (r + 1e-3f), nz = sqrtf(1 - q * q), sh = ball ? 1 : mix(p[15], p[16], t), wh = 0;
        if (ball) { float ca = cosf(p[15]), sa = sinf(p[15]), bu = nx * ca + nz * sa, bw = nz * ca - nx * sa, bv = ny * .8f + bw * .6f, bz = bw * .8f - ny * .6f, seg = atan2f(bz, bu) * 3 / (float)M_PI; seg -= 2 * floorf(seg / 2); wh = seg < 1 || fabsf(bv) > .93f; }
        /* cut like a silkscreen: a shadow tone, a lit tone, and the sun behind them as a hard bright edge */
        float aa = 1.2f / (r + 1), li = nz * .50f - ny * .72f + nx * .22f * (lx > 0 ? 1 : -1), dif = .20f + .55f * sm(.38f - aa, .38f + aa, li) + .25f * fmaxf(0, li);
        float rim = nx * lx + ny * ly, e = r < 6 ? .62f : .80f; rim = sm(e - aa * .7f, e + aa * .7f, rim * (.30f + .70f * q));
        for (int c = 0; c < 3; c++) { float v = (wh > .5f ? .95f : p[6 + c]) * p[9 + c] * dif * sh + p[12 + c] * rim * (.35f + .65f * sh); o[c] = mix(o[c], v, cov); }
    }
}
/* the crowd: rows of capsules, far row first; after each row the haze that hangs between it and the next. rows: per row 11 floats:
   first, count, haze y0, haze y1, amount, colour on the left 3, on the right 3 */
void crowd(const float *caps, const float *rows, int nr, float splitx) {
    #pragma omp parallel for schedule(dynamic, 1)
    for (int band = 0; band < 48; band++) { int ya = band * 40, yb = ya + 40;
        for (int k = 0; k < nr; k++) { const float *R = rows + 11 * k; int a = (int)R[0], n = (int)R[1];
            for (int i = a; i < a + n; i++) { const float *p = caps + NP * i; float m = fmaxf(p[2], p[5]) + 2; if (fminf(p[1], p[4]) - m > yb || fmaxf(p[1], p[4]) + m < ya) continue; cap(p, ya, yb); }
            if (R[4] > 0) for (int y = ya > (int)R[2] ? ya : (int)R[2]; y < yb; y++) { float v = R[4] * sm(R[2], R[3], y); if (v <= 0) continue;
                for (int x = 0; x < W; x++) { float s = sm(-190, 190, x - splitx); for (int c = 0; c < 3; c++) B[y][x][c] = mix(B[y][x][c], mix(R[5 + c], R[8 + c], s), v); } }
        }
    }
}
void caps_over(const float *caps, int n) { for (int i = 0; i < n; i++) cap(caps + NP * i, 0, H); }

/* Light in the air, at a quarter size: beams (8 floats: x y dirx diry half-angle r g b), then added with drifting haze in it */
void air(const float *bm, int n, float ox, float oy, float gain) {
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < LH; y++) for (int x = 0; x < LW; x++) { float X = x * 4 + 2, Y = y * 4 + 2, *o = S[y][x]; o[0] = o[1] = o[2] = 0;
        float hz = .35f + 1.1f * fbm(X * .0042f + ox, Y * .0060f + oy);
        for (int k = 0; k < n; k++) { const float *b = bm + 8 * k; float dx = X - b[0], dy = Y - b[1], al = dx * b[2] + dy * b[3]; if (al < 1) continue; float ac = fabsf(dx * b[3] - dy * b[2]) / (al * b[4]); if (ac > 1.6f) continue;
            float v = expf(-ac * ac * 3.2f) / (1 + al * .00075f) * sm(0, 90, al) * hz; o[0] += v * b[5]; o[1] += v * b[6]; o[2] += v * b[7]; } }
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < H; y++) { float fy = cl((y - 1.5f) / 4, 0, LH - 1.001f); int j = (int)fy; float v = fy - j; for (int x = 0; x < W; x++) { float fx = cl((x - 1.5f) / 4, 0, LW - 1.001f); int i = (int)fx; float u = fx - i;
        for (int c = 0; c < 3; c++) B[y][x][c] += gain * mix(mix(S[j][i][c], S[j][i + 1][c], u), mix(S[j + 1][i][c], S[j + 1][i + 1][c], u), v); } }
}
/* A letter mask, scaled about its centre. mode 0 paint, 1 add; edge: a soft dark behind it, from the second mask */
void mask(const unsigned char *m, int w, int h, float cx, float cy, float s, float r, float g, float b, float a, int add, float rot, float wave, float ph) {      /* turned by rot; wave: the letters ride a swell that many pixels high */
    float cr = cosf(rot), sr = sinf(rot), hw = (w * fabsf(cr) + h * fabsf(sr)) * .5f * s, hh = (h * fabsf(cr) + w * fabsf(sr)) * .5f * s + fabsf(wave), c3[3] = {r, g, b}; int X0 = (int)fmaxf(0, cx - hw), X1 = (int)fminf(W, cx + hw + 1), Y0 = (int)fmaxf(0, cy - hh), Y1 = (int)fminf(H, cy + hh + 1);
    #pragma omp parallel for
    for (int y = Y0; y < Y1; y++) for (int x = X0; x < X1; x++) { float ex = (x + .5f - cx) / s, ey = (y + .5f - cy) / s, u = ex * cr + ey * sr + w * .5f - .5f, v = ey * cr - ex * sr + h * .5f - .5f + wave * sinf(u * .0085f + ph); if (u < 0 || v < 0 || u >= w - 1 || v >= h - 1) continue; int i = (int)u, j = (int)v; u -= i; v -= j; const unsigned char *q = m + j * w + i;
        float k = a / 255.f * mix(mix(q[0], q[1], u), mix(q[w], q[w + 1], u), v); if (k <= 0) continue; for (int c = 0; c < 3; c++) B[y][x][c] = add ? B[y][x][c] + k * c3[c] : mix(B[y][x][c], c3[c], k); }
}
/* everything outside a soft circle goes darker: a spotlight */
void spot(float cx, float cy, float r, float dark) {
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float d = hypotf(x - cx, y - cy), k = mix(1, dark, sm(r, r * 1.5f, d)); for (int c = 0; c < 3; c++) B[y][x][c] *= k; }
}
/* soft smoke: x y radius, colour, amount */
void puffs(const float *p, int n) {
    for (int i = 0; i < n; i++, p += 7) { float R = p[2] * 2.2f; int X0 = (int)fmaxf(0, p[0] - R), X1 = (int)fminf(W, p[0] + R), Y0 = (int)fmaxf(0, p[1] - R), Y1 = (int)fminf(H, p[1] + R);
        #pragma omp parallel for
        for (int y = Y0; y < Y1; y++) for (int x = X0; x < X1; x++) { float dx = x - p[0], dy = y - p[1], a = p[6] * (.15f + 1.3f * noise(x * .030f + i * 3.1f, y * .030f + i)) * expf(-(dx * dx + dy * dy) / (p[2] * p[2])); if (a > .9f) a = .9f; for (int c = 0; c < 3; c++) B[y][x][c] = mix(B[y][x][c], p[3 + c], a); } }
}
/* a whip of the camera: everything drawn so far dragged n pixels sideways */
void smear(int n) {
    #pragma omp parallel for
    for (int y = 0; y < H; y++) { float t[W][3]; memcpy(t, B[y], sizeof t); for (int c = 0; c < 3; c++) { float s = 0; for (int x = -n; x <= n; x++) s += t[x < 0 ? 0 : x][c]; for (int x = 0; x < W; x++) { B[y][x][c] = s / (2 * n + 1); s += t[x + n + 1 > W - 1 ? W - 1 : x + n + 1][c] - t[x - n < 0 ? 0 : x - n][c]; } } }
}
static void blur(int r) {                                                     /* box, both ways, S -> S */
    #pragma omp parallel for
    for (int y = 0; y < LH; y++) for (int c = 0; c < 3; c++) { float s = 0; for (int x = -r; x <= r; x++) s += S[y][x < 0 ? 0 : x][c]; for (int x = 0; x < LW; x++) { T[y][x][c] = s / (2 * r + 1); s += S[y][x + r + 1 > LW - 1 ? LW - 1 : x + r + 1][c] - S[y][x - r < 0 ? 0 : x - r][c]; } }
    #pragma omp parallel for
    for (int x = 0; x < LW; x++) for (int c = 0; c < 3; c++) { float s = 0; for (int y = -r; y <= r; y++) s += T[y < 0 ? 0 : y][x][c]; for (int y = 0; y < LH; y++) { S[y][x][c] = s / (2 * r + 1); s += T[y + r + 1 > LH - 1 ? LH - 1 : y + r + 1][x][c] - T[y - r < 0 ? 0 : y - r][x][c]; } }
}
static void glow(float g) {
    #pragma omp parallel for
    for (int y = 0; y < H; y++) { float fy = cl((y - 1.5f) / 4, 0, LH - 1.001f); int j = (int)fy; float v = fy - j; for (int x = 0; x < W; x++) { float fx = cl((x - 1.5f) / 4, 0, LW - 1.001f); int i = (int)fx; float u = fx - i;
        for (int c = 0; c < 3; c++) B[y][x][c] += g * mix(mix(S[j][i][c], S[j][i + 1][c], u), mix(S[j + 1][i][c], S[j + 1][i + 1][c], u), v); } }
}
void finish(unsigned char *out, float expo, float bloom, int f) {
    #pragma omp parallel for
    for (int y = 0; y < LH; y++) for (int x = 0; x < LW; x++) for (int c = 0; c < 3; c++) { float s = 0; for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) s += fminf(3.f, fmaxf(0, B[y * 4 + j][x * 4 + i][c] - .42f)); S[y][x][c] = s / 16; }
    blur(3); blur(3); glow(bloom * .55f); blur(14); blur(14); glow(bloom);
    int ox = (f * 37) & 63, oy = (f * 23) & 63;
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float vx = (x - 540) / 900.f, vy = (y - 900) / 1500.f, vg = 1 - .55f * (vx * vx + vy * vy), n = (gr[y + oy][x + ox] - 127) / 255.f, *o = B[y][x];
        float q[3], l; for (int c = 0; c < 3; c++) q[c] = fmaxf(0, o[c]) * expo * vg; l = .30f * q[0] + .55f * q[1] + .15f * q[2];
        for (int c = 0; c < 3; c++) { float v = fmaxf(0, l + (q[c] - l) * 1.18f); v = v * (1 + v * .10f) / (1 + v * .70f); v = powf(v, 1 / 2.2f); v = v + .16f * v * (1 - v) * (2 * v - 1) * 1.6f; v += n * .045f * (1 - .6f * v); out[(y * W + x) * 3 + c] = (unsigned char)(cl(v, 0, 1) * 255 + .5f); } }
}
