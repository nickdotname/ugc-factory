/* Solid things for a flat scene, lit as if they stood there: every shape is written into one height map (discs of a tube, ellipsoids), then the whole
   map is shaded once: key light, sky, a warm light from the glowing ring, wet highlights, skin that lets light through (studio/crush_video.py). */
#include <math.h>
#include <stdlib.h>
#include <string.h>
/* k tubes' discs: n x 6 = x y r z s(0..1 along) side; flat: 1 round .. 0 flat-topped */
void discs(int n, float *d, int mat, float flat, int w, int h, float *H, int *M, float *U, float *V) {
    for (int i = 0; i < n; i++) { float x = d[6 * i], y = d[6 * i + 1], r = d[6 * i + 2], z = d[6 * i + 3]; int x0 = (int)(x - r) - 1, x1 = (int)(x + r) + 2, y0 = (int)(y - r) - 1, y1 = (int)(y + r) + 2; if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > w) x1 = w; if (y1 > h) y1 = h;
        for (int v = y0; v < y1; v++) for (int u = x0; u < x1; u++) { float dx = u + .5f - x, dy = v + .5f - y, q = dx * dx + dy * dy; if (q >= r * r) continue; float e = z + r * powf(1 - q / (r * r), .5f * flat); int p = v * w + u; if (e > H[p]) { H[p] = e; M[p] = mat; U[p] = d[6 * i + 4]; V[p] = d[6 * i + 5]; } } }
}
/* one ellipsoid: centre, half axes a b, turn t, height c at base z; cut: only where y (its own, -1..1) is below / above */
void ell(float x, float y, float a, float b, float c, float t, float z, float lo, float hi, int mat, int w, int h, float *H, int *M, float *U, float *V) {
    float R = a > b ? a : b, cs = cosf(t), sn = sinf(t); int x0 = (int)(x - R) - 1, x1 = (int)(x + R) + 2, y0 = (int)(y - R) - 1, y1 = (int)(y + R) + 2; if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > w) x1 = w; if (y1 > h) y1 = h;
    for (int v = y0; v < y1; v++) for (int u = x0; u < x1; u++) { float dx = u + .5f - x, dy = v + .5f - y, p = (dx * cs + dy * sn) / a, q = (-dx * sn + dy * cs) / b, e = p * p + q * q; if (e >= 1 || q < lo || q > hi) continue; float g = z + c * sqrtf(1 - e); int k = v * w + u; if (g > H[k]) { H[k] = g; M[k] = mat; U[k] = p; V[k] = q; } }
}
/* mats: nm x 12 = r g b (top), r g b (under), spec, gloss, through, spots, bump, own light; ao: height minus its blur; nz: a noise tile h x w.
   hot: rgb of the light from the ring; seam: a white flash at x = sx between y0 and y1, strength fl */
void shade(int w, int h, float *H, float *AO, int *M, float *U, float *V, float *nz, float *mats, float *hot, float sx, float sy0, float sy1, float fl, float cx, float cy, float R, float *out) {
    for (int v = 1; v < h - 1; v++) for (int u = 1; u < w - 1; u++) { int p = v * w + u; float *o = out + 4 * p; if (M[p] < 0) { o[0] = o[1] = o[2] = o[3] = 0; continue; } float *m = mats + 12 * M[p];
        float hc = H[p], l = M[p - 1] < 0 ? hc - 3 : H[p - 1], r = M[p + 1] < 0 ? hc - 3 : H[p + 1], t = M[p - w] < 0 ? hc - 3 : H[p - w], b = M[p + w] < 0 ? hc - 3 : H[p + w]; if (l < hc - 14) l = hc - 14; if (r < hc - 14) r = hc - 14; if (t < hc - 14) t = hc - 14; if (b < hc - 14) b = hc - 14;
        float bu = m[10]; float nx = (l - r) * .5f - bu * (nz[p + 1] - nz[p - 1]), ny = (t - b) * .5f - bu * (nz[p + w] - nz[p - w]), n = 1 / sqrtf(nx * nx + ny * ny + 1); nx *= n; ny *= n; float nzv = n;
        float key = nx * -.46f + ny * -.62f + nzv * .64f; key = key < 0 ? 0 : key; float wrap = (nx * -.46f + ny * -.62f + nzv * .64f + .45f) / 1.45f; if (wrap < 0) wrap = 0; float sky = .5f - .5f * ny;
        float ao = 1 + AO[p] * .016f; if (ao > 1.08f) ao = 1.08f; if (ao < .22f) ao = .22f;
        float dx = (u - cx) / R, dy = (v - cy) / R, dr = sqrtf(dx * dx + dy * dy) + 1e-4f, rim = (nx * dx + ny * dy) / dr; if (rim < 0) rim = 0; rim *= rim * (dr > 1 ? 1 : dr * dr);             /* light from the ring all round */
        float fr = 1 - nzv; fr = fr * fr; float hx = -.46f, hy = -.62f, hz = 1.64f, hl = 1 / sqrtf(hx * hx + hy * hy + hz * hz), sp = (nx * hx + ny * hy + nzv * hz) * hl; sp = sp > 0 ? powf(sp, m[7]) * m[6] : 0;
        float sd = fabsf(u - sx), sv = v < sy0 ? sy0 - v : v > sy1 ? v - sy1 : 0, fd = sqrtf(sd * sd + sv * sv), fg = fl * expf(-fd / 70) * (.35f + .65f * (nx * (sx > u ? 1 : -1) * .7f + .5f)); if (fg < 0) fg = 0;
        float mix = .5f + .5f * (V[p] > 1 ? 1 : V[p] < -1 ? -1 : V[p]); float sq = m[9] * (nz[p] > .75f ? (nz[p] - .75f) * 1.6f : 0); if (sq > .55f) sq = .55f;
        for (int k = 0; k < 3; k++) { float c = m[k] * (1 - mix) + m[3 + k] * mix; c *= 1 - sq; float lit = (.62f * key + .34f * wrap + .16f * sky) * ao + .05f; float s = c * lit + m[8] * c * fr * .55f * ao + rim * hot[k] * (.35f + c * 1.1f) + sp * ao + fg * (.5f + c) + m[11] * c; o[k] = s < 0 ? 0 : s; } o[3] = 1; }
}
/* soft discs that can be pressed flat: n x 7 = x y a b r g b */
void press(int n, float *q, int w, int h, float *o, float *a) {
    for (int i = 0; i < n; i++, q += 7) { float A = q[2], B = q[3]; int x0 = (int)(q[0] - A) - 1, x1 = (int)(q[0] + A) + 2, y0 = (int)(q[1] - B) - 1, y1 = (int)(q[1] + B) + 2; if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > w) x1 = w; if (y1 > h) y1 = h;
        for (int v = y0; v < y1; v++) for (int u = x0; u < x1; u++) { float dx = (u + .5f - q[0]) / A, dy = (v + .5f - q[1]) / B, d = sqrtf(dx * dx + dy * dy), m = A < B ? A : B, e = (1 - d) * m + .5f; if (e <= 0) continue; if (e > 1) e = 1; float nz = sqrtf(d < 1 ? 1 - d * d * .98f : .02f), li = .34f + .74f * (nz * .62f - dx * .36f - dy * .52f); if (li < .2f) li = .2f; float hx = dx + .34f, hy = dy + .4f, sp = 1 - (hx * hx + hy * hy) * 13; if (sp < 0) sp = 0; sp = sp * sp * .85f; int p = v * w + u; float ia = 1 - e; a[p] = a[p] * ia + e; for (int k = 0; k < 3; k++) { float z = q[4 + k] * li; z += (255 - z) * sp; o[3 * p + k] = o[3 * p + k] * ia + z * e; } } }
}
