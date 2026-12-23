// Two garden ponds full of lily pads, one ray a pixel (studio/doubling/water.py compiles and calls this; what is what is said there).
#include <math.h>
#include <stdlib.h>
typedef struct { float x, y, z; } v3;
static inline v3 V(float a, float b, float c) { v3 r = {a, b, c}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 mul(v3 a, float k) { return V(a.x * k, a.y * k, a.z * k); }
static inline v3 had(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline v3 mix(v3 a, v3 b, float t) { return V(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t); }
static inline float cl(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static inline float mx(float a, float b) { return a > b ? a : b; }
static inline float mn(float a, float b) { return a < b ? a : b; }
static inline float H(int i, int j, int k) { unsigned h = (unsigned)i * 374761393u + (unsigned)j * 668265263u + (unsigned)k * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; return (h & 0xffffff) / 16777216.f; }
static inline float soft(float x, float y, int k) { int i = floorf(x), j = floorf(y); float a = x - i, b = y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); return (H(i, j, k) * (1 - a) + H(i + 1, j, k) * a) * (1 - b) + (H(i, j + 1, k) * (1 - a) + H(i + 1, j + 1, k) * a) * b; }
static inline void wave(float x, float y, float t, float *a, float *b) {
  *a = cosf(x * .31f + y * .17f + t * 1.1f) * .31f + cosf(x * .83f - y * .54f + t * 1.7f) * .5f + cosf(-x * 1.7f + y * 1.9f + t * 2.3f) * .55f;
  *b = cosf(y * .37f - x * .11f + t * .9f) * .37f + cosf(y * .92f + x * .61f - t * 1.4f) * .5f + cosf(y * 2.1f + x * 1.3f + t * 2.6f) * .55f; }
enum { HOR, TOP, GLOW, CLOUD, HILL, GRASS1, GRASS2, STONE, LIGHT, SHORE, DEEP, KOI1, KOI2, FL1, FL2, FL3, PAD1, PAD2, PADL };
static v3 sky(float dx, float dy, float dz, const v3 *P, const float *s, float t) {
  float z = mx(0, dz), a = powf(mn(1, z * 2.6f), .65f), g = mx(0, dx * s[0] + dy * s[1] + dz * s[2]), c = 0;
  if (z > .02f) { float u = dx / (z + .15f) * 1.1f + t * .03f, v = dy / (z + .15f) * 2.4f; c = sinf(u * 1.9f + 1.2f * sinf(v)) + .6f * sinf(u * 4.1f + v * 1.3f) + .3f * sinf(u * 9.1f - v * 3.3f); c = cl(mx(0, c - .3f) * .7f) * mn(1, z * 7); }
  v3 r = mix(mix(P[HOR], P[TOP], a), P[CLOUD], c * .7f); float g2 = g * g, g10 = g2 * g2 * g2 * g2 * g2; return add(r, mul(P[GLOW], .6f * g10 + .9f * powf(g10, 9) + (g > .9988f ? 5.f : 0))); }

void look(float *img, float *Z, int W, int Hh, const double *eye, const double *f, const double *r, const double *u_, double focal, double cx, double cy, const float *born, int R, int C, double now, double x0, double y0,
          const float *edge, int eh, int ew, const float *pal, const float *sun, const float *fish, int nf, const float *ring, int nr, double tt) {
  const v3 *P = (const v3 *)pal; const float ROW = .8660254f, t = tt;
#pragma omp parallel for schedule(dynamic, 8)
  for (int v = 0; v < Hh; v++) for (int u = 0; u < W; u++) {
    double px = 1 / focal, a = (u + .5 - cx) * px, b = (cy - v - .5) * px, Dx = f[0] + a * r[0] + b * u_[0], Dy = f[1] + a * r[1] + b * u_[1], Dz = f[2] + a * r[2] + b * u_[2], q = 1 / sqrt(Dx * Dx + Dy * Dy + Dz * Dz);
    float dx = Dx * q, dy = Dy * q, dz = Dz * q; v3 c; float *o = img + 3 * ((size_t)v * W + u);
    if (dz > -.004f) {                                    // sky, and three lines of hills in the mist
      c = sky(dx, dy, dz, P, sun, t); float an = atan2f(dx, dy);
      for (int k = 0; k < 3; k++) { float h = .085f - .026f * k + .020f * sinf(an * (5 + 3 * k) + k * 2) + .008f * sinf(an * (23 + 9 * k) + k) + .003f * sinf(an * (91 + 17 * k)); if (dz < h) { float m = .30f + .22f * k; c = mix(mix(P[HOR], P[HILL], m), P[HOR], .65f * cl((h - dz) / .05f)); } }
      o[0] = c.x; o[1] = c.y; o[2] = c.z; Z[(size_t)v * W + u] = 1e9f; continue; }
    double d = -eye[2] / dz; float x = eye[0] + d * dx, y = eye[1] + d * dy, depth = d * (dx * f[0] + dy * f[1] + dz * f[2]), foot = d * px / sqrtf(mx(.06f, -dz)); Z[(size_t)v * W + u] = depth;
    float gx0 = x - x0, gy0 = y - y0, e = -9; int i = floorf(gx0), j = floorf(gy0);
    if (i >= 0 && i < ew - 1 && j >= 0 && j < eh - 1) { float fx = gx0 - i, fy = gy0 - j; const float *E = edge + j * ew + i; e = (E[0] * (1 - fx) + E[1] * fx) * (1 - fy) + (E[ew] * (1 - fx) + E[ew + 1] * fx) * fy; }
    if (e <= 0) {                                         // the bank: grass and what flowers in it, a path between, a rim of stones
      float far = cl((.9f - foot) / .7f), n = .50f * soft(x * .021f + y * .008f, y * .023f, 31) + .30f * soft(x * .071f, y * .063f - x * .02f, 32) + .20f * soft(x * .23f, y * .19f, 33); n = cl(.5f + (n - .5f) * 1.9f); c = mix(P[GRASS1], P[GRASS2], n);
      float bl = H(floorf(x * 7 + sinf(y * 3)), floorf(y * 3.1f), 1), b2 = H(floorf(x * 15), floorf(y * 6 + x), 11); c = mul(c, 1 + far * (.40f * bl + .22f * b2 - .31f));
      if (far > 0 && fabsf(x) > 2.9f) { int gx = floorf(x / 1.7f), gy = floorf(y / 1.7f); float w = H(gx, gy, 5); if (w > .62f) { float rx = x - (gx + .3f + .4f * H(gx, gy, 6)) * 1.7f, ry = y - (gy + .3f + .4f * H(gx, gy, 7)) * 1.7f, s = hypotf(rx, ry), an = atan2f(ry, rx), pe = .15f + .07f * cosf(an * 5); if (s < pe) c = mix(c, mul(P[s > .055f ? FL1 + (int)(w * 97) % 3 : FL2], s > .055f ? 1 : 1.2f), far); else if (s < pe + .12f) c = mul(c, 1 - .3f * far); } }
      if (fabsf(x) < 2.9f && y > -80) { int gy = floorf(y / 2.7f); float rx = (x - .35f * sinf(gy * 2.1f)) / 1.75f, ry = (y - (gy + .5f) * 2.7f) / 1.12f, s = rx * rx * rx * rx + ry * ry * ry * ry;
        if (s < 1) { float m = cl((1 - s) * 5), l = 1 + .20f * (ry - rx) * s; c = mix(c, mul(P[STONE], l * (1 - .06f * H(floorf(x * 9), floorf(y * 9), 2) * far)), m); } else if (s < 2) c = mul(c, .68f + .32f * (s - 1)); }
      if (e > -1.9f) { float best = 9, bx = 0, by = 0, bk = 0; int gx = floorf(x / 1.5f), gy = floorf(y / 1.5f);
        for (int p = -1; p < 2; p++) for (int k = -1; k < 2; k++) { float rx = x - (gx + p + .5f + .5f * (H(gx + p, gy + k, 8) - .5f)) * 1.5f, ry = y - (gy + k + .5f + .5f * (H(gx + p, gy + k, 9) - .5f)) * 1.5f, s = hypotf(rx, ry); if (s < best) { best = s; bx = rx; by = ry; bk = H(gx + p, gy + k, 3); } }
        if (best < .84f) { float m = cl((.84f - best) / mx(.06f, foot)) * cl((e + 1.9f) * 2), l = .66f + .34f * bk + .5f * (by * .6f - bx * .7f) + .12f * (1 - best); c = mix(c, mul(P[STONE], l), m); } else c = mul(c, .55f); }
      c = had(c, P[LIGHT]);
    } else {                                              // the water: fish under it, the sky on it
      float wx, wy, rg = 0; wave(x, y, t, &wx, &wy);
      for (int k = 0; k < nr; k++) { const float *q_ = ring + 4 * k; if (q_[2] >= 1.8f) continue; float s = hypotf(x - q_[0], y - q_[1]), w = fabsf(s - 1 - 5.2f * q_[2]) / .34f; if (w < 3) { float g = expf(-w * w) * q_[3] * (1 - q_[2] / 1.8f); rg += g; wx += 3 * g * (x - q_[0]) / (s + .1f); wy += 3 * g * (y - q_[1]) / (s + .1f); } }
      float deep = mn(1, e / 9); c = mix(P[SHORE], P[DEEP], deep); float ca = sinf(x * 1.1f + 1.6f * sinf(y * .9f + t)) * sinf(y * 1.3f + 1.4f * sinf(x * .7f - t * .8f)); if (ca > 0) c = mul(c, 1 + .45f * ca * ca * ca * (1 - .4f * deep));
      for (int k = 0; k < nf; k++) { const float *q_ = fish + 6 * k; float ex = x + .10f * wx - q_[0], ey = y + .10f * wy - q_[1], L = q_[3]; if (ex * ex + ey * ey > L * L * .6f) continue;
        for (int sh = 1; sh >= 0; sh--) { float X = ex - .32f * sh, Y = ey + .30f * sh, ch = cosf(q_[2]), sn = sinf(q_[2]), s = (X * ch + Y * sn) / L, w = (Y * ch - X * sn) / L - .16f * sinf(6 * s + q_[4]) * (.5f - s) * (.5f - s); if (s < -.5f || s > .5f) continue;
          float hw = s > -.24f ? .105f * sqrtf(mx(0, 1 - powf((s - .14f) / .39f, 2))) : .020f + .55f * (-.24f - s) * (fabsf(w) > .30f * (-.34f - s)), aw = fabsf(w); int fin = aw < .21f - 1.5f * fabsf(s - .17f + .5f * aw) && aw > .06f, body = aw < hw; if (!body && !fin) continue;
          if (sh) { c = mul(c, .62f); break; }
          float pat = sinf(s * 13 + q_[5] * 5) + .8f * sinf(w * 30 + s * 9 + q_[5] * 3); v3 fc = body ? mul(P[pat > .15f ? KOI1 : KOI2], 1.12f - 3.4f * aw) : mul(P[KOI2], .85f); c = mix(c, fc, body ? .86f : .5f); } }
      float nx = -.050f * wx, ny = -.050f * wy, k1 = 1 + dz, fr = .03f + .75f * k1 * k1 * k1 * k1, rz = -dz; float sl = 1 / sqrtf((dx + 2 * nx) * (dx + 2 * nx) + (dy + 2 * ny) * (dy + 2 * ny) + rz * rz); v3 sk = sky((dx + 2 * nx) * sl, (dy + 2 * ny) * sl, rz * sl, P, sun, t); sk = V(mn(sk.x, 1.6f), mn(sk.y, 1.6f), mn(sk.z, 1.6f)); c = mix(c, sk, fr);
      float vx = dx + 2 * nx, vy = dy + 2 * ny, sp = mx(0, vx * sun[0] + vy * sun[1] + rz * sun[2]) / sqrtf(vx * vx + vy * vy + rz * rz); c = add(c, mul(P[GLOW], .9f * powf(sp, 160))); c = add(c, V(.32f * rg, .34f * rg, .34f * rg)); c = mul(c, .66f + .34f * mn(1, e / 1.4f));
      int jr = floorf(gy0 / ROW + .5f); float cover = 0, shade = 0, tiny = cl((foot - .30f) / .35f); v3 pc = V(0, 0, 0);      // the pads
      if (tiny < 1) { float bestk = -1;
        for (int p = -1; p < 2; p++) { int rr = jr + p; if (rr < 0 || rr >= R) continue; float od = .5f * (rr & 1); int ic = floorf(gx0 - od + .5f);
          for (int k = -1; k < 2; k++) { int s = ic + k; if (s < 0 || s >= C) continue; float z = now - born[rr * C + s]; if (!(z > 0)) continue; float kk = H(rr, s, 0), g = z > 14 ? 1 : 1 - expf(-.42f * z) * cosf(.62f * z), ox = gx0 - (s + od + .22f * (H(rr, s, 1) - .5f)), oy = gy0 - (rr * ROW + .22f * (H(rr, s, 2) - .5f)), rad = (.46f + .12f * H(rr, s, 3)) * g, w = hypotf(ox, oy), sw = hypotf(ox - .13f, oy + .10f);
            if (sw < rad) shade = mx(shade, cl((rad - sw) / .12f));
            if (w >= rad + foot || kk <= bestk) continue;
            float an = atan2f(oy, ox) - 6.2832f * H(rr, s, 4) + .05f * sinf(t * 1.3f + kk * 9); an -= 6.2832f * floorf(an / 6.2832f + .5f); if (fabsf(an) < .22f && w > .05f) continue;
            float m = cl((rad - w) / foot + .5f), h2 = H(rr, s, 5), w1 = w / rad, l = .84f + .32f * h2 + .34f * (oy * .6f - ox * .6f) / rad * w1 * w1, vein = mx(0, 1 - fabsf(sinf(an * 5.5f)) * w1 * 9 / (1 + foot * 25)); v3 col = mul(mix(P[PAD1], P[PAD2], h2), l); if (h2 > .93f) col = mix(col, V(.55f, .16f, .10f), .5f); col = mix(col, P[PADL], cl(.40f * vein + (w1 > .90f ? .5f : 0) + .8f * expf(-z / 5)));
            pc = col; cover = m; bestk = kk; } }
        c = mul(c, 1 - .5f * shade); }
      if (tiny > 0) { int rr = jr < 0 ? 0 : jr >= R ? R - 1 : jr, s = floorf(gx0 - .5f * (rr & 1) + .5f); s = s < 0 ? 0 : s >= C ? C - 1 : s; float z = now - born[rr * C + s], m = z > 0 ? .94f * mn(1, z / 4) : 0, h2 = .16f + .5f * H(rr, s, 5) * mx(0, 1.5f - foot) + .16f * sinf(x * .13f + y * .09f) + .10f * sinf(x * .31f - y * .23f); v3 col = mix(mix(P[PAD1], P[PAD2], cl(h2)), P[PADL], z > 0 ? .9f * expf(-z / 5) : 0); pc = mix(pc, col, tiny); cover = cover * (1 - tiny) + m * tiny; }
      c = mix(c, mul(had(pc, P[LIGHT]), 1 + .30f * k1 * k1 * k1), cover); }
    float cs = sinf(x * .013f + t * .55f + 1.2f * sinf(y * .011f)) + .7f * sinf(y * .017f - x * .009f + t * .32f) + .35f * sinf(x * .041f + y * .033f + t * .6f); c = mul(c, 1 - .30f * cl((cs - .25f) * 1.5f) * cl(d / 90 - .3f));      // clouds go over
    c = mix(c, P[HOR], 1 - expf(-powf(d / 3200.f, 1.5f))); o[0] = c.x; o[1] = c.y; o[2] = c.z; }
}
