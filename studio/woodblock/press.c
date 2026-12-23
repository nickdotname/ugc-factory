/* The press: fills polygons (nonzero winding, exact horizontal cover, 4 lines a pixel) into the sheet, and pulls the print from it.
   Sheet: 6 bytes a pixel: B G R, plane (which layer of the scroll), grain (how much wood shows), key (the black block). */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef struct { float x0, y0, x1, y1; int d; } E;
typedef struct { float x; int d; } X;
static int ce(const void *a, const void *b) { float p = ((const E*)a)->y0, q = ((const E*)b)->y0; return p < q ? -1 : p > q; }
#define SS 4
/* mode bits: 1 lay colour, 2 clear the key under it, 4 add to the key; 8: cover goes to `clip` (max) instead */
void fill(uint8_t *im, int W, int H, uint8_t *clip, int useclip, const float *p, const int *cnt, int nc, float dx, float dy, const float *c1, const float *c2,
          const float *g, float op, int plane, int grain, int mode) {
  int n = 0; for (int i = 0; i < nc; i++) n += cnt[i];
  if (n < 3) return;
  E *e = malloc(sizeof(E) * n); X *xs = malloc(sizeof(X) * (n + 2)); float *cov = calloc(W + 2, 4); int m = 0; const float *q = p; float lo = 1e9, hi = -1e9;
  for (int c = 0; c < nc; c++) {
    for (int i = 0; i < cnt[c]; i++) {
      int j = (i + 1) % cnt[c]; float ax = q[2*i] + dx, ay = q[2*i+1] + dy, bx = q[2*j] + dx, by = q[2*j+1] + dy;
      if (ay == by) continue;
      if (ay < by) e[m++] = (E){ax, ay, bx, by, 1}; else e[m++] = (E){bx, by, ax, ay, -1};
      if (e[m-1].y0 < lo) lo = e[m-1].y0; if (e[m-1].y1 > hi) hi = e[m-1].y1;
    }
    q += 2 * cnt[c];
  }
  int ya = (int)floorf(lo), yb = (int)ceilf(hi); if (ya < 0) ya = 0; if (yb > H) yb = H;
  if (!m || ya >= yb) { free(e); free(xs); free(cov); return; }
  qsort(e, m, sizeof(E), ce); int *act = malloc(sizeof(int) * m), na = 0, nx = 0;
  float gx = 0, gy = 0, gl = 0; if (g) { gx = g[2] - g[0]; gy = g[3] - g[1]; gl = gx*gx + gy*gy; gl = gl > 0 ? 1 / gl : 0; }
  for (int y = ya; y < yb; y++) {
    int l = W, r = -1;
    for (int s = 0; s < SS; s++) {
      float yy = y + (s + .5f) / SS;
      while (nx < m && e[nx].y0 <= yy) act[na++] = nx++;
      int k = 0, t = 0;
      for (int i = 0; i < na; i++) { E *v = e + act[i]; if (v->y1 <= yy) continue; act[t++] = act[i]; X w = {v->x0 + (yy - v->y0) * (v->x1 - v->x0) / (v->y1 - v->y0), v->d};
        int a = k++; while (a > 0 && xs[a-1].x > w.x) { xs[a] = xs[a-1]; a--; } xs[a] = w; }
      na = t; int wn = 0;
      for (int i = 0; i < k; i++) { int was = wn; wn += xs[i].d; static __thread float st; if (!was && wn) st = xs[i].x; else if (was && !wn) {
          float a = st < 0 ? 0 : st, b = xs[i].x > W ? W : xs[i].x; if (b <= a) continue; int ia = (int)a, ib = (int)b; if (ia < l) l = ia; if (ib > r) r = ib;
          if (ia == ib) cov[ia] += (b - a) / SS; else { cov[ia] += (ia + 1 - a) / SS; for (int z = ia + 1; z < ib; z++) cov[z] += 1.f / SS; cov[ib] += (b - ib) / SS; } } }
    }
    if (r >= W) r = W - 1;
    uint8_t *o = im + (size_t)6 * (y * W + l), *cp = clip + (size_t)y * W + l;
    for (int x = l; x <= r; x++, o += 6, cp++) {
      float c = cov[x]; cov[x] = 0; if (c > 1) c = 1; if (c <= 0) continue;
      if (mode & 8) { int v = (int)(c * 255 + .5f); if (v > *cp) *cp = v; continue; }
      if (useclip) c *= *cp / 255.f;
      if (mode & 2) o[5] = (uint8_t)(o[5] * (1 - c) + .5f);
      float k = c * op;
      if (mode & 4) { float v = o[5] + (255 - o[5]) * k; o[5] = (uint8_t)(v + .5f); }
      if (mode & 1) { float u = 0; if (g) { u = ((x + .5f - g[0]) * gx + (y + .5f - g[1]) * gy) * gl; u = u < 0 ? 0 : u > 1 ? 1 : u; u = u * u * (3 - 2 * u); }
        for (int j = 0; j < 3; j++) { float v = c1[j] + (g ? (c2[j] - c1[j]) * u : 0); o[j] = (uint8_t)(o[j] + (v - o[j]) * k + .5f); }
        if (k > .5f) { o[3] = plane; o[4] = grain; } }
    }
    cov[W] = cov[W+1] = 0;
  }
  free(e); free(xs); free(cov); free(act);
}
/* grain, fibre: N x N tiles (0..255). off: for each plane its x, y in the picture and its size, so the wood travels with the paper */
void pull(const uint8_t *im, uint8_t *out, int W, int H, const uint8_t *grain, const uint8_t *fib, int N, const float *off, const float *paper, const float *ink, float vig) {
  int M = N - 1;
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    const uint8_t *i = im + (size_t)6 * (y * W + x); uint8_t *o = out + (size_t)3 * (y * W + x); const float *f = off + 3 * i[3];
    int gx = (int)((x - f[0]) * f[2] + 65536.f * 4) & M, gy = (int)((y - f[1]) * f[2] + 65536.f * 4) & M;
    float g = grain[gy * N + gx] / 255.f, b = fib[gy * N + gx] / 255.f, gs = i[4] / 255.f;
    float k = i[5] / 255.f, d = 1 - gs * g;  k *= 1 - .22f * (g > .62f ? (g - .62f) * 2.6f : 0);
    float u = (x - W * .5f) / W, v = (y - H * .5f) / H, sh = 1 - vig * (u * u + v * v);
    for (int j = 0; j < 3; j++) { float c = paper[j] + (i[j] - paper[j]) * d; c = c + (ink[j] - c) * k; c *= (.93f + .1f * b) * sh; o[j] = c > 255 ? 255 : c < 0 ? 0 : (uint8_t)(c + .5f); }
  }
}
