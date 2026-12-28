/* The brush of the painted films. Every stroke belongs to a point of a surface (painter.py), so paint moves with what it is on.
 * raster: what is nearest at each pixel. paint: strokes laid one over the other, with bristles, ragged ends and thickness. light: the thickness lit from the side. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static void tri(const float *a, const float *b, const float *c, int id, float f, float cx, float cy, int W, int H, float *z, int *ids) {
  float X[3] = {cx + f * a[0] / a[2], cx + f * b[0] / b[2], cx + f * c[0] / c[2]}, Y[3] = {cy - f * a[1] / a[2], cy - f * b[1] / b[2], cy - f * c[1] / c[2]}, iz[3] = {1 / a[2], 1 / b[2], 1 / c[2]};
  float A = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (fabsf(A) < 1e-6f) return;
  float x0 = fminf(X[0], fminf(X[1], X[2])), x1 = fmaxf(X[0], fmaxf(X[1], X[2])), y0 = fminf(Y[0], fminf(Y[1], Y[2])), y1 = fmaxf(Y[0], fmaxf(Y[1], Y[2]));
  if (x1 < 0 || y1 < 0 || x0 > W || y0 > H) return;
  int i0 = cl(floorf(x0), 0, W - 1), i1 = cl(ceilf(x1), 0, W - 1), j0 = cl(floorf(y0), 0, H - 1), j1 = cl(ceilf(y1), 0, H - 1); float iA = 1 / A;
  for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) {
    float px = i + .5f, py = j + .5f, w1 = ((px - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (py - Y[0])) * iA, w2 = ((X[1] - X[0]) * (py - Y[0]) - (px - X[0]) * (Y[1] - Y[0])) * iA, w0 = 1 - w1 - w2;
    if (w0 < -1e-4f || w1 < -1e-4f || w2 < -1e-4f) continue;
    float d = 1 / (w0 * iz[0] + w1 * iz[1] + w2 * iz[2]); int o = j * W + i; if (d < z[o]) { z[o] = d; ids[o] = id; } }
}
void raster(const float *V, const int *F, int m, float f, float cx, float cy, int W, int H, float *z, int *ids) {
  const float N = .03f; for (int i = 0; i < W * H; i++) { z[i] = 1e9f; ids[i] = -1; }
  for (int k = 0; k < m; k++) {
    const float *p[3] = {V + 3 * F[3 * k], V + 3 * F[3 * k + 1], V + 3 * F[3 * k + 2]}; int in = (p[0][2] > N) + (p[1][2] > N) + (p[2][2] > N);
    if (in == 3) { tri(p[0], p[1], p[2], k, f, cx, cy, W, H, z, ids); continue; } if (!in) continue;
    float q[4][3]; int n = 0;
    for (int e = 0; e < 3; e++) { const float *a = p[e], *b = p[(e + 1) % 3]; if (a[2] > N) { memcpy(q[n++], a, 12); } if ((a[2] > N) != (b[2] > N)) { float t = (N - a[2]) / (b[2] - a[2]); for (int c = 0; c < 3; c++) q[n][c] = a[c] + (b[c] - a[c]) * t; q[n][2] = N + 1e-5f; n++; } }
    for (int e = 1; e + 1 < n; e++) tri(q[0], q[e], q[e + 1], k, f, cx, cy, W, H, z, ids);
  }
}
static inline uint32_t hsh(uint32_t h) { h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2654435761u; return h ^ (h >> 15); }
#define NB 96
#define NH 22
static float BR[NB][NH + 1], BE[NB][NH + 1];
static void bristles(void) { static int done; if (done) return; done = 1;
  for (int b = 0; b < NB; b++) { float q = 0; for (int i = 0; i <= NH; i++) { q = .5f * q + ((hsh(b * 977 + i * 31 + 5) & 0xffff) / 65535.f - .5f) * 1.5f; BR[b][i] = q; BE[b][i] = (hsh(b * 1313 + i * 77 + 9) & 0xffff) / 65535.f; } } }
/* st: x y dx dy halflen halfwid r g b depth tol alpha curve thick ; rgb 0..1 as shown; img W*H*3 float, ht W*H */
void paint(const float *st, const uint32_t *seed, int n, const float *z, int W, int H, float *img, float *ht) {
  bristles();
  for (int s = 0; s < n; s++) { const float *p = st + 14 * s; uint32_t sd = hsh(seed[s] + 77); const float *br = BR[sd % NB], *be = BE[(sd >> 8) % NB]; float dx = p[2], dy = p[3], L = p[4], w = p[5], R = L + w;
    int i0 = cl(p[0] - R, 0, W - 1), i1 = cl(p[0] + R + 1, 0, W - 1), j0 = cl(p[1] - R, 0, H - 1), j1 = cl(p[1] + R + 1, 0, H - 1); float iL = 1 / L, iw = 1 / w, zc = p[9] - p[10], sf = cl(w * .55f, 1, 3);
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) {
      float x = i + .5f - p[0], y = j + .5f - p[1], u = (x * dx + y * dy) * iL, v = (-x * dy + y * dx) * iw + p[12] * (u * u - .4f); if (u < -1 || u > 1 || v < -1 || v > 1) continue;
      int o = j * W + i; if (z[o] < zc) continue;
      float h = (v * .5f + .5f) * NH; int k = h; float t = h - k, b = br[k] + (br[k + 1 > NH ? NH : k + 1] - br[k]) * t, e = be[k] + (be[k + 1 > NH ? NH : k + 1] - be[k]) * t;
      float a = cl((1 - .16f * e + u) * L * .4f, 0, 1) * cl((1 - .42f * e - u) * L * .3f, 0, 1) * cl((1 - fabsf(v)) * w / sf, 0, 1) * p[11]; if (a <= 0) continue;
      if (u > .1f) a *= cl(1 - (u - .1f) * (.35f - b) * .7f, .1f, 1);
      float m = 1 + .13f * b, *c = img + 3 * o; for (int q = 0; q < 3; q++) c[q] += (p[6 + q] * m - c[q]) * a;
      float th = p[13] * (.55f + .5f * b + .55f * v * v * v * v + .30f * u * u * u); ht[o] += (ht[o] * .25f + th - ht[o]) * a; } }
}
/* the thickness, lit from the upper left */
void light(float *img, const float *ht, int W, int H, float k, float spec) {
  float *g = malloc(sizeof(float) * W * H); 
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { int a = i ? i - 1 : 0, b = i < W - 1 ? i + 1 : i, c = j ? j - 1 : 0, d = j < H - 1 ? j + 1 : j; g[j * W + i] = .4f * ht[j * W + i] + .15f * (ht[j * W + a] + ht[j * W + b] + ht[c * W + i] + ht[d * W + i]); }
  for (int j = 1; j < H - 1; j++) for (int i = 1; i < W - 1; i++) { int o = j * W + i; float gx = g[o + 1] - g[o - 1], gy = g[o + W] - g[o - W], q = (gx * .62f + gy * .78f) * k; q = q / (1 + .6f * fabsf(q));
    float s = q > .22f ? (q - .22f) * spec : 0; for (int c = 0; c < 3; c++) { float *x = img + 3 * o + c; *x = cl(*x * (1 + q) + s, 0, 1); } }
  free(g);
}
