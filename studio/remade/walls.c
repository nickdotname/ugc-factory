/* One ball on a board of square cells: 0 floor, 1 wall (never breaks), 2 block (breaks and, while there is room, gives one more ball).
   Real reflections, small steps, no tricks; the renderer looks for a launch whose own path is through each gap when the song wants it. */
#include <math.h>
#include <stdlib.h>
typedef unsigned char u8; typedef unsigned int u32;
static u32 rs; static float rnd(void){ rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return (rs & 0xffffff) / 16777216.0f; }
/* moves ball k by one step of length s; returns the block it broke (index) or -1; *wall = 1 if it touched a wall */
static int hop(float *b, u8 *g, int gw, int gh, float c, float r, float s, int *wall) {
    int hit = -1;
    for (int ax = 0; ax < 2; ax++) {
        float x = b[0], y = b[1]; if (ax) y += b[3] * s; else x += b[2] * s;
        int x0 = (int)floorf((x - r) / c), x1 = (int)floorf((x + r) / c), y0 = (int)floorf((y - r) / c), y1 = (int)floorf((y + r) / c), bad = 0; float best = 1e9f; int bi = -1;
        for (int j = y0; j <= y1; j++) for (int i = x0; i <= x1; i++) {
            if (i < 0 || j < 0 || i >= gw || j >= gh || !g[j * gw + i]) continue;
            float px = fmaxf(i * c, fminf(x, (i + 1) * c)), py = fmaxf(j * c, fminf(y, (j + 1) * c)), d = (x - px) * (x - px) + (y - py) * (y - py);
            if (d < r * r) { bad = 1; if (d < best) { best = d; bi = j * gw + i; } }
        }
        if (bad) { b[2 + ax] = -b[2 + ax]; if (g[bi] == 2) { g[bi] = 0; hit = bi; } else *wall = 1; } else { b[0] = x; b[1] = y; }
    }
    return hit;
}
/* the lone ball: n frames of q steps. out: x y per step, zone per frame. room[]: which part each cell is (0 outside, 1.. corridors, 9 inside).
   Stops when it breaks its first block (returns the step) or falls below `low` (returns -1) or runs out (-2). first[z] = step it first came into z; back = 1 if it ever went out again. */
int lone(float *b, u8 *g, u8 *room, int gw, int gh, float c, float r, float s, int steps, float pady, float padw, float low, u32 seed, float *out, int *first, int *back) {
    rs = seed * 2654435761u + 1; int z = 0; *back = 0;
    for (int k = 0; k < steps; k++) {
        int w = 0; int h = hop(b, g, gw, gh, c, r, s, &w);
        if (w) { float a = atan2f(b[3], b[2]) + (rnd() - .5f) * .05f; if (fabsf(sinf(a)) < .16f) a += (sinf(a) * cosf(a) >= 0 ? .1f : -.1f); if (fabsf(cosf(a)) < .16f) a += (sinf(a) * cosf(a) >= 0 ? -.1f : .1f); b[2] = cosf(a); b[3] = sinf(a); }
        if (b[0] < r) { b[0] = r; b[2] = fabsf(b[2]); } if (b[0] > gw * c - r) { b[0] = gw * c - r; b[2] = -fabsf(b[2]); }
        if (b[3] > 0 && b[1] > pady - r && b[1] < pady + 12) { float a = -1.5708f + (rnd() - .5f) * 1.5f; b[2] = cosf(a); b[3] = sinf(a); }
        out[k * 2] = b[0]; out[k * 2 + 1] = b[1];
        if (h >= 0) { first[9] = k; return k; }
        int i = (int)(b[0] / c), j = (int)(b[1] / c), q = (i >= 0 && j >= 0 && i < gw && j < gh) ? room[j * gw + i] : 0;
        if (q > z && q != 8) { z = q; if (first[z] < 0) first[z] = k; } else if (q < z && q != 8) { *back = 1; return -3; }
        if (b[1] > low) return -1;
    }
    return -2;
}
/* the crowd after it is in: balls B[cap][4], n of them; writes for each block the frame it went and which way it was hit. Returns how many balls. */
int crowd(float *B, int n, int cap, u8 *g, int gw, int gh, float c, float r, float s, int q, int f, float give, u32 seed, int *when, float *way, float floorv) {
    rs = seed * 747796405u + f * 7919u + 1; int m = n;
    for (int k = 0; k < q; k++) for (int i = 0; i < n; i++) {
        float *b = B + i * 4; int w = 0; float ox = b[2], oy = b[3]; int h = hop(b, g, gw, gh, c, r, s, &w);
        if (w) { float a = atan2f(b[3], b[2]) + (rnd() - .5f) * .12f; b[2] = cosf(a); b[3] = sinf(a); }
        if (b[0] < r) { b[0] = r; b[2] = fabsf(b[2]); } if (b[0] > gw * c - r) { b[0] = gw * c - r; b[2] = -fabsf(b[2]); }
        if (h >= 0) { when[h] = f; way[h * 2] = ox; way[h * 2 + 1] = oy; if (m < cap && rnd() < give) { float *d = B + m * 4; float a = rnd() * 6.2832f; d[0] = b[0]; d[1] = b[1]; d[2] = cosf(a); d[3] = sinf(a); m++; } }
    }
    return m;
}
