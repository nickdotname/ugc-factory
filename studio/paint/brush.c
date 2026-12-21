/* brush: repaint video frames with brush strokes (2026-12-21, @psychedelic.station spirit episodes).
 * stdin: rgb24 frames W x H; stdout: the same frames, painted.   ./brush W H [strength 0-1] [seed] [r1,g1,b1,r2,g2,b2] [lift]
 * The two colours are what the shadows are painted with (no black: dark parts turn into strokes of these two); lift raises the mids.
 * Three passes of strokes, big to small. A stroke takes its colour from the frame under its middle and lies along the
 * edges there (structure tensor); where the picture is flat it follows a slow swirling flow. Small strokes go only where the
 * painting is still far from the frame, so faces keep their eyes and mouths. Each stroke has bristles (streaks along its
 * length) and is re-laid every HOLD frames on a phase of its own, so the paint shimmers without flickering. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define HOLD 7
static int W, H; static float K = 1; static uint32_t SEED = 1;
static inline uint32_t hsh(uint32_t a, uint32_t b, uint32_t c) { uint32_t h = a * 374761393u + b * 668265263u + c * 2246822519u + SEED * 3266489917u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2654435761u; return h ^ (h >> 15); }
static inline float u01(uint32_t h) { return (h & 0xffffff) / 16777216.f; }
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }

/* box blur of one float plane, twice (close to a gaussian) */
static void blur(float *p, float *tmp, int w, int h, int r) {
  float k = 1.f / (2 * r + 1);
  for (int it = 0; it < 2; it++) {
    for (int y = 0; y < h; y++) { float *s = p + y * w, *d = tmp + y * w, a = 0; for (int i = -r; i <= r; i++) a += s[i < 0 ? 0 : i >= w ? w - 1 : i];
      for (int x = 0; x < w; x++) { d[x] = a * k; int o = x - r, n = x + r + 1; a += s[n >= w ? w - 1 : n] - s[o < 0 ? 0 : o]; } }
    static float *acc; static int aw; if (aw < w) { acc = realloc(acc, sizeof(float) * w); aw = w; }
    memset(acc, 0, sizeof(float) * w);
    for (int i = -r; i <= r; i++) { float *s = tmp + (i < 0 ? 0 : i >= h ? h - 1 : i) * w; for (int x = 0; x < w; x++) acc[x] += s[x]; }
    for (int y = 0; y < h; y++) { float *d = p + y * w; int o = y - r, n = y + r + 1; float *so = tmp + (o < 0 ? 0 : o) * w, *sn = tmp + (n >= h ? h - 1 : n) * w;
      for (int x = 0; x < w; x++) { d[x] = acc[x] * k; acc[x] += sn[x] - so[x]; } }
  }
}

int main(int c, char **v) {
  if (c < 3) return 2;
  W = atoi(v[1]); H = atoi(v[2]); if (c > 3) K = atof(v[3]); if (c > 4) SEED = atoi(v[4]);
  float SA[3] = {30, 28, 92}, SB[3] = {20, 78, 96}, LIFT = .8f; if (c > 5) sscanf(v[5], "%f,%f,%f,%f,%f,%f", SA, SA + 1, SA + 2, SB, SB + 1, SB + 2); if (c > 6) LIFT = atof(v[6]);
  static uint8_t lut[256]; for (int i = 0; i < 256; i++) { float x = i / 255.f; x = powf(x, LIFT); lut[i] = 255 * cl(x, 0, 1); }
  const int D = 4, w = W / D, h = H / D, N = W * H, n = w * h;                 /* tensor at quarter size */
  uint8_t *in = malloc(N * 3), *cv = malloc(N * 3);
  float *L = malloc(n * 4), *xx = malloc(n * 4), *yy = malloc(n * 4), *xy = malloc(n * 4), *tmp = malloc(n * 4);
  uint8_t *sm = malloc(n * 3);
  static float br[64][32];                                                    /* bristle rows: 64 brushes, 32 hairs */
  for (int b = 0; b < 64; b++) { float q = 0; for (int i = 0; i < 32; i++) { q = .45f * q + (u01(hsh(b, i, 77)) - .5f); br[b][i] = q; } }
  for (int f = 0; fread(in, 1, N * 3, stdin) == (size_t)(N * 3); f++) {
    for (int o = 0; o < N * 3; o++) in[o] = lut[in[o]];
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {                    /* shadows: a slow marbling of the two colours */
      uint8_t *p = in + (y * W + x) * 3; int m = p[0] > p[1] ? p[0] : p[1]; if (p[2] > m) m = p[2]; if (m > 120) continue;
      float q = 1 - m / 120.f; q *= q * (.32f + .8f * cl(m / 46.f, 0, 1));                   /* the blackest things take less, so a tree still stands against its sky */ static float *mar; if (!mar) { mar = malloc(N * 4); for (int i = 0; i < N; i++) { float X = (i % W) / (float)W * 4, Y = (i / W) / (float)W * 4; mar[i] = .5f + .5f * sinf(X * 1.4f + 1.7f * sinf(Y * 1.1f + .6f * sinf(X * 2.1f)) + 1.3f * cosf(Y * 1.7f)); } }
      float k = mar[y * W + x]; for (int i = 0; i < 3; i++) p[i] = cl(p[i] + q * (SA[i] + (SB[i] - SA[i]) * k), 0, 255); }
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int r = 0, g = 0, b = 0;
      for (int j = 0; j < D; j++) { uint8_t *p = in + ((y * D + j) * W + x * D) * 3; for (int i = 0; i < D; i++) { r += p[i * 3]; g += p[i * 3 + 1]; b += p[i * 3 + 2]; } }
      int o = y * w + x; sm[o * 3] = r / (D * D); sm[o * 3 + 1] = g / (D * D); sm[o * 3 + 2] = b / (D * D); L[o] = (.3f * r + .59f * g + .11f * b) / (D * D); }
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int o = y * w + x; float gx = L[y * w + (x < w - 1 ? x + 1 : x)] - L[y * w + (x ? x - 1 : 0)], gy = L[(y < h - 1 ? y + 1 : y) * w + x] - L[(y ? y - 1 : 0) * w + x];
      xx[o] = gx * gx; yy[o] = gy * gy; xy[o] = gx * gy; }
    blur(xx, tmp, w, h, 3); blur(yy, tmp, w, h, 3); blur(xy, tmp, w, h, 3);
    for (int o = 0; o < N; o++) { int s = (o / W / D) * w + (o % W) / D; if (s >= n) s = n - 1; cv[o * 3] = sm[s * 3]; cv[o * 3 + 1] = sm[s * 3 + 1]; cv[o * 3 + 2] = sm[s * 3 + 2]; }
    static const float GR[4] = {23, 14, 7.5f, 4.2f}, HW[4] = {9.5f, 5.8f, 3.3f, 1.8f}, LEN[4] = {74, 40, 16, 7}, THR[4] = {0, 27, 30, 30}, AL[4] = {.95f, .92f, .9f, .85f};
    const float sc = W / 1080.f;
    for (int l = 0; l < 4; l++) {
      float g = GR[l] * sc, hw0 = HW[l] * sc, ln0 = LEN[l] * sc; int nx = W / g + 2, ny = H / g + 2, tot = nx * ny;
      uint32_t st = 0; { int a = 7919; while (tot % a == 0) a += 2; st = a; }       /* a scrambled order, so strokes overlap every way */
      for (int q = 0; q < tot; q++) {
        int id = (int)(((uint64_t)q * st) % tot), ix = id % nx, iy = id / nx; uint32_t ph = hsh(id, l, 5) % HOLD, k = (f + ph) / HOLD, r0 = hsh(id, l * 131 + 9, k);
        float cx = (ix + u01(r0) - .5f) * g + g * .5f, cy = (iy + u01(hsh(r0, 1, 2)) - .5f) * g + g * .5f; int px = cx, py = cy; if (px < 0 || py < 0 || px >= W || py >= H) continue;
        uint8_t *s = in + (py * W + px) * 3; int sx = px / D, sy = py / D; if (sx >= w) sx = w - 1; if (sy >= h) sy = h - 1; int so = sy * w + sx;
        float cr, cg, cb; if (l < 2) { cr = sm[so * 3]; cg = sm[so * 3 + 1]; cb = sm[so * 3 + 2]; } else { cr = s[0]; cg = s[1]; cb = s[2]; }
        if (l) { uint8_t *d = cv + (py * W + px) * 3; float e = fabsf(d[0] - (float)s[0]) + fabsf(d[1] - (float)s[1]) + fabsf(d[2] - (float)s[2]); if (e < THR[l] * (1.6f - .6f * K) * 1.5f * (l == 1 ? 1 : 1.0f)) continue; }
        float a = xx[so] - yy[so], b2 = 2 * xy[so], mag = sqrtf(a * a + b2 * b2), th = .5f * atan2f(b2, a) + 1.5707963f;
        float fx = cx / W * 3.1f, fy = cy / W * 3.1f, T = f / 30.f * .12f, flow = 1.3f * sinf(fx * 1.7f + 1.1f * sinf(fy * 1.3f + T)) + 1.1f * cosf(fy * 1.9f - .8f * sinf(fx * 1.6f - T));
        float m = cl(mag / 60.f, 0, 1); { float ca = cosf(2 * th) * m + cosf(2 * flow) * (1 - m), sa = sinf(2 * th) * m + sinf(2 * flow) * (1 - m); th = .5f * atan2f(sa, ca); }
        th += (u01(hsh(r0, 3, 4)) - .5f) * .35f;
        float hw = hw0 * (.7f + .6f * u01(hsh(r0, 5, 6))), hl = ln0 * (.65f + .7f * u01(hsh(r0, 7, 8))) * .5f + hw * .4f; if (l == 0 && m > .5f) hl *= .75f;
        float j = (u01(hsh(r0, 9, 1)) - .5f) * (l < 2 ? .17f : .08f) * K, lum = 1 + j, w1 = (u01(hsh(r0, 2, 9)) - .5f) * (l < 2 ? 26 : 6) * K; if (l < 2) { float big = u01(hsh(r0, 8, 3)), kk = big < .16f ? 1.38f : big > .88f ? .68f : 1; lum *= 1 + (kk - 1) * K; }      /* one stroke in four is clearly lighter or darker than its neighbours */
        cr = cr * lum + w1; cb = cb * lum - w1; cg = cg * lum + (u01(hsh(r0, 4, 4)) - .5f) * (l < 2 ? 12 : 3) * K;
        float ct = cosf(th), sn = sinf(th); int R = (int)(hl + hw) + 2, x0 = px - R < 0 ? 0 : px - R, x1 = px + R >= W ? W - 1 : px + R, y0 = py - R < 0 ? 0 : py - R, y1 = py + R >= H ? H - 1 : py + R; const float *B = br[r0 >> 9 & 63]; float ih = 15.f / hw, bend = (u01(hsh(r0, 6, 6)) - .5f) * .5f / hl;
        for (int y = y0; y <= y1; y++) { float dy = y - cy; uint8_t *d = cv + (y * W + x0) * 3;
          for (int x = x0; x <= x1; x++, d += 3) { float dx = x - cx, U = dx * ct + dy * sn; if (U > hl + hw || U < -hl - hw) continue; float V = -dx * sn + dy * ct + bend * U * U * .5f; if (V > hw || V < -hw) continue;
            int bi = (int)(V * ih + 16); float bb = B[bi & 31]; float end = hl + hw * (.35f + .9f * bb); float e = end - fabsf(U); if (e <= 0) continue; float al = AL[l] * cl(e * .6f, 0, 1) * cl((hw - fabsf(V)) * 1.1f, 0, 1);
            if (U > 0) al *= 1 - cl(-bb - .1f, 0, .6f) * (U / hl);                      /* the brush runs dry toward the end */
            float hi = bb * 30 * K * (l < 2 ? 1 : .55f) + (V < -hw * .55f ? 9 * K : V > hw * .6f ? -10 * K : 0);       /* bristles, and a lit and a dark edge: thick paint */
            float lk = .35f + .65f * cl((cr + cg + cb) / 300.f, 0, 1); hi *= lk;
            d[0] += (cl(cr + hi, 0, 255) - d[0]) * al; d[1] += (cl(cg + hi, 0, 255) - d[1]) * al; d[2] += (cl(cb + hi, 0, 255) - d[2]) * al; } }
      }
    }
    fwrite(cv, 1, N * 3, stdout);
  }
  return 0;
}
