/* The ballpoint: a stroke is a chain of round-ended segments whose radius and density change along the way.
   Exact distance anti-aliasing; inside one layer the darkest pass wins, crossings add a little (as real ink does). */
#include <math.h>
#include <stdint.h>
void brush(uint8_t *im, int W, int H, const float *p, int n) {
    for (int i = 0; i + 1 < n; i++) {
        const float *a = p + 4 * i, *b = a + 4;
        float rm = fmaxf(a[2], b[2]) + 1.f;
        int x0 = (int)floorf(fminf(a[0], b[0]) - rm), x1 = (int)ceilf(fmaxf(a[0], b[0]) + rm);
        int y0 = (int)floorf(fminf(a[1], b[1]) - rm), y1 = (int)ceilf(fmaxf(a[1], b[1]) + rm);
        if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) continue;
        if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 >= W) x1 = W - 1; if (y1 >= H) y1 = H - 1;
        float dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy, iL = L > 1e-9f ? 1.f / L : 0.f;
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float px = x - a[0], py = y - a[1], u = (px * dx + py * dy) * iL;
            u = u < 0 ? 0 : u > 1 ? 1 : u;
            float ex = px - u * dx, ey = py - u * dy, r = a[2] + u * (b[2] - a[2]);
            float c = r - sqrtf(ex * ex + ey * ey) + .5f;
            if (c <= 0) continue;
            if (c > 1) c = 1;
            c *= (a[3] + u * (b[3] - a[3])) * 255.f; if (r < .5f) c *= r * 2.f;
            uint8_t *q = im + (long)y * W + x; if (c > *q) *q = (uint8_t)c;
        }
    }
}
