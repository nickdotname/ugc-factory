/* A small ray tracer for things standing on a wall in the sun: a board of square blocks, balls, blocks in the air.
   Units: 100 px. x right, y DOWN, z towards us, the wall is z = 0. Sun with real shadows, one bounce of light (so green blocks tint the wall),
   sky, a window's shadow from a picture (gobo), real reflections in the balls. About 100 times quicker than a general renderer on this scene. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef unsigned int u32; typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z){ v3 a = {x, y, z}; return a; }
static inline v3 add(v3 a, v3 b){ return V(a.x+b.x, a.y+b.y, a.z+b.z); } static inline v3 sub(v3 a, v3 b){ return V(a.x-b.x, a.y-b.y, a.z-b.z); }
static inline v3 mul(v3 a, float k){ return V(a.x*k, a.y*k, a.z*k); } static inline v3 had(v3 a, v3 b){ return V(a.x*b.x, a.y*b.y, a.z*b.z); }
static inline float dot(v3 a, v3 b){ return a.x*b.x + a.y*b.y + a.z*b.z; } static inline v3 norm(v3 a){ return mul(a, 1.0f / sqrtf(dot(a, a) + 1e-20f)); }
static inline v3 lerp(v3 a, v3 b, float t){ return add(mul(a, 1-t), mul(b, t)); }
static inline float cl(float x, float a, float b){ return x < a ? a : x > b ? b : x; }
static inline float rn(u32 *s){ *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return (*s & 0xffffff) / 16777216.0f; }
static inline u32 hs(u32 a, u32 b, u32 c){ u32 h = a * 374761393u + b * 668265263u + c * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; return h | 1; }

/* a light: 8 floats: place 3, colour 3, how far it reaches (0: everywhere, and its shadows are sharp), its size */
/* a thing: 24 floats. 0 kind (1 ball 2 block 3 egg: half sizes 7, 20, 21; 4 a flat three-cornered piece: from place, its two sides 8-13, which way it faces 14-16, 7 how far it reaches), 1-3 place, 4-6 how far it goes in a frame, 7 size (radius / half side), 8-16 its turn (rows), 17-19 colour, 20 bevel, 21 half height, 22 material, 23 its number */
typedef struct {
    int gw, gh, nm, n1, n2, mats; float c, ox, oy, ztop, shut; const float *cell; /* per cell: height, r, g, b, material, bevel, number, how it lies (0..1) */
    const float *mv; int *st, *li; const float *gobo; int gx, gy; const float *noise; int nn; v3 sun, sunc; const float *mat; /* per material: rough, metal, coat, grain, grain size, stretch x, stretch y, bump */
    v3 wall, wall2, sky, room; float gox, goy, gos; const float *lt; int nl; int *ls, *lk;
} S;
typedef struct { float t; v3 n, a; int m; float id; } H;

static inline float tex(const S *s, float x, float y){ int n = s->nn; float fx = floorf(x), fy = floorf(y), u = x - fx, v = y - fy; int i = ((int)fx) & (n-1), j = ((int)fy) & (n-1), i1 = (i+1) & (n-1), j1 = (j+1) & (n-1); u = u*u*(3-2*u); v = v*v*(3-2*v); const float *N = s->noise; return (N[j*n+i]*(1-u) + N[j*n+i1]*u)*(1-v) + (N[j1*n+i]*(1-u) + N[j1*n+i1]*u)*v; }
static inline float fbm(const S *s, float x, float y){ return tex(s, x, y)*.5f + tex(s, x*2.03f+17, y*2.03f+5)*.27f + tex(s, x*4.1f+3, y*4.1f+31)*.15f + tex(s, x*8.3f+11, y*8.3f+7)*.08f; }

/* a block with soft edges: the plain box is hit, its normal leans over near an edge */
static inline int box(v3 o, v3 d, float hx, float hy, float hz, float bev, float *t, v3 *n){
    float ix = 1/(fabsf(d.x) < 1e-7f ? 1e-7f : d.x), iy = 1/(fabsf(d.y) < 1e-7f ? 1e-7f : d.y), iz = 1/(fabsf(d.z) < 1e-7f ? 1e-7f : d.z);
    float ax = (-hx-o.x)*ix, bx = (hx-o.x)*ix, ay = (-hy-o.y)*iy, by = (hy-o.y)*iy, az = (-hz-o.z)*iz, bz = (hz-o.z)*iz, q;
    if (ax > bx) { q = ax; ax = bx; bx = q; } if (ay > by) { q = ay; ay = by; by = q; } if (az > bz) { q = az; az = bz; bz = q; }
    float a = fmaxf(ax, fmaxf(ay, az)), b = fminf(bx, fminf(by, bz)); if (a > b || a < 1e-4f || a >= *t) return 0;
    if (n) { v3 p = add(o, mul(d, a)); v3 e = V(fmaxf(0, fabsf(p.x) - (hx-bev)), fmaxf(0, fabsf(p.y) - (hy-bev)), fmaxf(0, fabsf(p.z) - (hz-bev))); if (e.x+e.y+e.z < 1e-6f) { if (a == ax) e.x = 1; else if (a == ay) e.y = 1; else e.z = 1; } *n = norm(V(copysignf(e.x, p.x), copysignf(e.y, p.y), copysignf(e.z, p.z))); }
    *t = a; return 1;
}
static inline int thing(const float *m, v3 o, v3 d, float tm, float *t, v3 *n){
    v3 c = V(m[1]+m[4]*tm, m[2]+m[5]*tm, m[3]+m[6]*tm), q = sub(o, c); float r = m[7];
    if (m[0] < 1.5f) { float b = dot(q, d), k = dot(q, q) - r*r, D = b*b - k; if (D <= 0) return 0; float a = -b - sqrtf(D); if (a < 1e-4f || a >= *t) return 0; *t = a; if (n) *n = mul(add(q, mul(d, a)), 1/r); return 1; }
    if (m[0] > 3.5f) { v3 a = V(m[8], m[9], m[10]), b = V(m[11], m[12], m[13]), N = V(m[14], m[15], m[16]), h = V(d.y*b.z-d.z*b.y, d.z*b.x-d.x*b.z, d.x*b.y-d.y*b.x); float D = dot(a, h); if (fabsf(D) < 1e-9f) return 0; float iD = 1/D, u = dot(q, h)*iD; if (u < 0 || u > 1) return 0; v3 g = V(q.y*a.z-q.z*a.y, q.z*a.x-q.x*a.z, q.x*a.y-q.y*a.x); float v = dot(d, g)*iD; if (v < 0 || u+v > 1) return 0; float z = dot(b, g)*iD; if (z < 1e-4f || z >= *t) return 0; *t = z; if (n) *n = dot(N, d) > 0 ? mul(N, -1) : N; return 1; }
    if (m[0] > 2.5f) { const float *M = m + 8; float ir = 1/r, is = 1/m[20], it = 1/m[21]; v3 X = V(M[0], M[1], M[2]), Y = V(M[3], M[4], M[5]), Z = V(M[6], M[7], M[8]), oo = V(dot(q, X)*ir, dot(q, Y)*is, dot(q, Z)*it), dd = V(dot(d, X)*ir, dot(d, Y)*is, dot(d, Z)*it); float A = dot(dd, dd), b = dot(oo, dd), k = dot(oo, oo) - 1, D = b*b - A*k; if (D <= 0) return 0; float a = (-b - sqrtf(D))/A; if (a < 1e-4f || a >= *t) return 0; *t = a; if (n) { v3 p = add(oo, mul(dd, a)); *n = norm(add(add(mul(X, p.x*ir), mul(Y, p.y*is)), mul(Z, p.z*it))); } return 1; }
    float R = fmaxf(r, m[21]) * 1.75f, b = dot(q, d); if (b*b - dot(q, q) + R*R <= 0) return 0;
    const float *M = m + 8; v3 X = V(M[0], M[1], M[2]), Y = V(M[3], M[4], M[5]), Z = V(M[6], M[7], M[8]), oo = V(dot(q, X), dot(q, Y), dot(q, Z)), dd = V(dot(d, X), dot(d, Y), dot(d, Z)), nn;
    if (!box(oo, dd, r, r, m[21], m[20], t, n ? &nn : 0)) return 0; if (n) *n = add(add(mul(X, nn.x), mul(Y, nn.y)), mul(Z, nn.z)); return 1;
}
/* any: stop at the first thing (a shadow) */
static int hit(const S *s, v3 o, v3 d, float far, float tm, int any, H *h){
    float best = far; int got = 0; v3 n = V(0,0,1); const float *cb = 0, *mb = 0; float t0 = 0, t1 = far;
    if (d.z < -1e-6f) { float t = -o.z / d.z; if (t > 1e-4f && t < best) { if (any) best = t; else { best = t; got = 3; } } if (o.z > s->ztop) t0 = (s->ztop - o.z) / d.z; t1 = fminf(t1, t); }
    else if (d.z > 1e-6f) { t1 = fminf(t1, (s->ztop - o.z) / d.z); }
    if (t1 > t0) {
        float c = s->c, x = (o.x + d.x*t0 - s->ox)/c, y = (o.y + d.y*t0 - s->oy)/c, dx = d.x/c, dy = d.y/c; int i = (int)floorf(x), j = (int)floorf(y), si = dx > 0 ? 1 : -1, sj = dy > 0 ? 1 : -1;
        float ax = fabsf(dx) < 1e-9f ? 1e9f : 1/fabsf(dx), ay = fabsf(dy) < 1e-9f ? 1e9f : 1/fabsf(dy), tx = t0 + (si > 0 ? i+1-x : x-i)*ax, ty = t0 + (sj > 0 ? j+1-y : y-j)*ay;
        for (int k = 0; k < 400; k++) {
            float te = fminf(tx, ty);
            if (i >= 0 && j >= 0 && i < s->gw && j < s->gh) {
                int q = j*s->gw + i; const float *C = s->cell + q*8;
                if (C[0] > 0) { v3 oo = V(o.x - s->ox - (i+.5f)*c, o.y - s->oy - (j+.5f)*c, o.z - C[0]*.5f), nn; float hh = c*.5f*(C[7] > 0 ? C[7] : .955f); if (box(oo, d, hh, hh, C[0]*.5f, C[5], &best, any ? 0 : &nn)) { if (any) return 1; got = 1; n = nn; cb = C; } }
                for (int e = s->st[q]; e < s->st[q+1]; e++) { v3 nn; const float *m = s->mv + 24*s->li[e]; if (thing(m, o, d, tm, &best, any ? 0 : &nn)) { if (any) return 1; got = 2; n = nn; mb = m; } }
            } else if ((i < 0 && si < 0) || (j < 0 && sj < 0) || (i >= s->gw && si > 0) || (j >= s->gh && sj > 0)) break;
            if (best <= te || te > t1) break;
            if (tx < ty) { tx += ax; i += si; } else { ty += ay; j += sj; }
        }
    }
    if (any) return 0;
    if (!got) return 0;
    h->t = best; h->n = n; if (got == 3) { h->m = 0; h->a = s->wall; h->id = 0; h->n = V(0,0,1); } else if (got == 1) { h->m = (int)cb[4]; h->a = V(cb[1], cb[2], cb[3]); h->id = cb[6]; } else { h->m = (int)mb[22]; h->a = V(mb[17], mb[18], mb[19]); h->id = mb[23]; }
    return got;
}
static inline float gobo(const S *s, v3 p){ float x = (p.x - s->sun.x/s->sun.z*p.z - s->gox)*s->gos, y = (p.y - s->sun.y/s->sun.z*p.z - s->goy)*s->gos; if (x < 0 || y < 0 || x >= s->gx-1 || y >= s->gy-1) return .0f; int i = (int)x, j = (int)y; float u = x-i, v = y-j; const float *g = s->gobo + j*s->gx + i; return (g[0]*(1-u)+g[1]*u)*(1-v) + (g[s->gx]*(1-u)+g[s->gx+1]*u)*v; }
static inline v3 sky(const S *s, v3 d){ float u = cl(-d.y*.6f + d.z*.45f + .35f, 0, 1); v3 c = lerp(s->room, s->sky, u*u*(3-2*u)); return c; }
/* what a shiny thing sees when it sees nothing: the sky, and the window it comes through */
static inline v3 glint(const S *s, v3 d){ v3 c = sky(s, d); float k = dot(d, norm(V(.55f, -.62f, .56f))); float w = cl((k - .86f)*14, 0, 1); float k2 = dot(d, s->sun); return add(add(c, mul(V(1.0f, 1.05f, 1.15f), 2.6f*w)), mul(s->sunc, 1.2f*cl((k2 - .93f)*16, 0, 1))); }
/* the plaster is worked out once: how dark, and which way it leans */
#define BX 14.0f
#define BY 24.0f
#define BS 100
static float *plaster = 0;
static void bake(const S *s){ int w = (int)(BX*BS), h = (int)(BY*BS); float *b = malloc(sizeof(float)*3*w*h);
    #pragma omp parallel for schedule(static)
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { float x = i/(float)BS - BX/2, y = j/(float)BS - BY/2, g = fbm(s, x*9, y*9), *o = b + 3*(j*w+i); o[0] = cl((fbm(s, x*.55f+9, y*.55f+4)-.35f)*3, 0, 1); o[1] = g - fbm(s, x*9+.35f, y*9); o[2] = g - fbm(s, x*9, y*9+.35f); }
    plaster = b; }
static v3 paint(const S *s, H *h, v3 p, int fine){
    v3 a = h->a; const float *M = s->mat + 8*h->m; if (h->m == 0) { int w = (int)(BX*BS); float x = cl((p.x+BX/2)*BS, 0, BX*BS-2), y = cl((p.y+BY/2)*BS, 0, BY*BS-2); int i = (int)x, j = (int)y; const float *o = plaster + 3*(j*w+i); if (!fine) return lerp(s->wall, s->wall2, o[0]); float u = x-i, v = y-j, q[3]; for (int e = 0; e < 3; e++) q[e] = (o[e]*(1-u) + o[e+3]*u)*(1-v) + (o[e+3*w]*(1-u) + o[e+3*w+3]*u)*v; h->n = norm(V(q[1]*M[7], q[2]*M[7], 1)); return lerp(s->wall, s->wall2, q[0]); }
    if (M[3] > 0) { float r = h->id*37.7f, u = fabsf(h->n.z) > .7f ? p.x : p.z*1.3f + p.x, v = p.y; float f = fbm(s, u*M[4]*M[5] + r, v*M[4]*M[6] + r*1.7f); a = mul(a, 1 + M[3]*(f-.5f)*2); if (fine && M[7] > 0) { h->n = norm(add(h->n, V((f-.5f)*M[7], (tex(s, v*60+r, u*60)-.5f)*M[7]*.5f, 0))); } }
    return a;
}
static inline v3 sunat(const S *s, v3 p, v3 n, float tm, u32 *r, float sx, float sy){ float k = dot(n, s->sun); if (k <= 0) return V(0,0,0); float g = gobo(s, p); if (g < .004f) return V(0,0,0); v3 d = s->sun; if (sx != 0) d = norm(V(d.x + sx + (rn(r)-.5f)*.008f, d.y + sy + (rn(r)-.5f)*.008f, d.z)); H q; if (hit(s, add(p, mul(n, 2e-3f)), d, 40, tm, 1, &q)) return V(0,0,0); return mul(s->sunc, k*g); }

/* the small lights near p: soft, each with its own shadow if asked */
static v3 small(const S *s, v3 p, v3 n, int shadow){ int i = (int)floorf((p.x - s->ox)/s->c), j = (int)floorf((p.y - s->oy)/s->c); v3 o = V(0,0,0); if (i < 0 || j < 0 || i >= s->gw || j >= s->gh) return o; int q = j*s->gw + i;
    for (int e = s->ls[q]; e < s->ls[q+1]; e++) { const float *l = s->lt + 8*s->lk[e]; v3 d = sub(V(l[0], l[1], l[2]), p); float r2 = dot(d, d), r = sqrtf(r2); if (r >= l[6]) continue; d = mul(d, 1/(r+1e-6f)); float k = dot(n, d)*.8f + .2f; if (k <= 0) continue; float w = 1 - r/l[6]; k *= w*w/(r2 + .035f); if (k < .004f) continue; H h; if (shadow && hit(s, add(p, mul(n, 3e-3f)), d, r - l[7] - .01f, 0, 1, &h)) continue; o = add(o, mul(V(l[3], l[4], l[5]), k)); } return o; }
static v3 lamp(const S *s, v3 p, v3 n, float jx, float jy, int shadow){ v3 o = V(0,0,0); for (int e = 0; e < s->nl; e++) { const float *l = s->lt + 8*e; if (l[6] > 0) continue; v3 c = V(l[0] + jx*l[7], l[1] + jy*l[7], l[2]), d = sub(c, p); float r2 = dot(d, d), r = sqrtf(r2); d = mul(d, 1/r); float k = dot(n, d); if (k <= 0) continue; k /= r2*.16f + .6f; if (k*(l[3]+l[4]) < .003f) continue; H h; if (shadow && hit(s, add(p, mul(n, 3e-3f)), d, r - l[7]*1.6f, 0, 1, &h)) continue; o = add(o, mul(V(l[3], l[4], l[5]), k)); } return o; }

void draw(const float *P, const int *I, const float *cell, const float *mv, const float *mat, const float *gb, const float *noise, float *out, const float *lights){
    /* P: camera place 3, right 3, down 3, ahead 3 (right and down are the half sizes of the picture at distance 1), sun 3, sun colour 3, wall 3, wall2 3, sky 3, room 3, c ox oy, gobo ox oy scale, shutter, reach of the bounce */
    S s; const float *q = P; v3 ey = V(q[0],q[1],q[2]), rt = V(q[3],q[4],q[5]), dn = V(q[6],q[7],q[8]), fw = V(q[9],q[10],q[11]); s.sun = norm(V(q[12],q[13],q[14])); s.sunc = V(q[15],q[16],q[17]); s.wall = V(q[18],q[19],q[20]); s.wall2 = V(q[21],q[22],q[23]); s.sky = V(q[24],q[25],q[26]); s.room = V(q[27],q[28],q[29]); s.c = q[30]; s.ox = q[31]; s.oy = q[32]; s.gox = q[33]; s.goy = q[34]; s.gos = q[35]; s.shut = q[36]; float reach = q[37];
    int W = I[0], Hh = I[1], aa = I[2], gi = I[3]; s.gw = I[4]; s.gh = I[5]; s.nm = I[6]; s.gx = I[7]; s.gy = I[8]; s.nn = I[9]; s.cell = cell; s.mv = mv; s.mat = mat; s.gobo = gb; s.noise = noise; s.ztop = 0; s.lt = lights; s.nl = I[10];
    for (int k = 0; k < s.gw*s.gh; k++) if (cell[k*8] > s.ztop) s.ztop = cell[k*8];
    int N = s.gw*s.gh; s.st = calloc(N+2, sizeof(int)); int *bb = malloc(sizeof(int)*4*(s.nm+1));
    for (int k = 0; k < s.nm; k++) { const float *m = mv + 24*k; float r = m[0] < 1.5f || m[0] > 3.5f ? m[7] : m[0] > 2.5f ? fmaxf(m[7], fmaxf(m[20], m[21])) : fmaxf(m[7], m[21])*1.74f; float x0 = fminf(m[1], m[1]+m[4]*s.shut)-r, x1 = fmaxf(m[1], m[1]+m[4]*s.shut)+r, y0 = fminf(m[2], m[2]+m[5]*s.shut)-r, y1 = fmaxf(m[2], m[2]+m[5]*s.shut)+r; s.ztop = fmaxf(s.ztop, fmaxf(m[3], m[3]+m[6]*s.shut)+r);
        int *b = bb + 4*k; b[0] = (int)cl(floorf((x0-s.ox)/s.c), 0, s.gw); b[1] = (int)cl(floorf((x1-s.ox)/s.c), -1, s.gw-1); b[2] = (int)cl(floorf((y0-s.oy)/s.c), 0, s.gh); b[3] = (int)cl(floorf((y1-s.oy)/s.c), -1, s.gh-1); for (int j = b[2]; j <= b[3]; j++) for (int i = b[0]; i <= b[1]; i++) s.st[j*s.gw+i+2]++; }
    for (int k = 2; k < N+2; k++) s.st[k] += s.st[k-1]; s.li = malloc(sizeof(int)*(s.st[N+1]+1)); for (int k = 0; k < s.nm; k++) { int *b = bb + 4*k; for (int j = b[2]; j <= b[3]; j++) for (int i = b[0]; i <= b[1]; i++) s.li[s.st[j*s.gw+i+1]++] = k; } free(bb);
    s.ls = calloc(N+2, sizeof(int)); s.lk = 0; for (int go = 0; go < 2; go++) { if (go) { for (int k = 2; k < N+2; k++) s.ls[k] += s.ls[k-1]; s.lk = malloc(sizeof(int)*(s.ls[N+1]+1)); }
        for (int k = 0; k < s.nl; k++) { const float *l = lights + 8*k; if (l[6] <= 0) continue; int a = (int)cl(floorf((l[0]-l[6]-s.ox)/s.c), 0, s.gw), b = (int)cl(floorf((l[0]+l[6]-s.ox)/s.c), -1, s.gw-1), c = (int)cl(floorf((l[1]-l[6]-s.oy)/s.c), 0, s.gh), d = (int)cl(floorf((l[1]+l[6]-s.oy)/s.c), -1, s.gh-1); for (int j = c; j <= d; j++) for (int i = a; i <= b; i++) { if (go) s.lk[s.ls[j*s.gw+i+1]++] = k; else s.ls[j*s.gw+i+2]++; } } }
    if (!plaster) bake(&s);
    /* 1. the light that comes round corners, at half size, then smoothed along the surfaces */
    int w = W/2, h = Hh/2; float *g = malloc(sizeof(float)*w*h*8), *g2 = malloc(sizeof(float)*w*h*8);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        float *G = g + (y*w+x)*8; v3 d = norm(add(fw, add(mul(rt, (x+.5f)/w*2-1), mul(dn, (y+.5f)/h*2-1)))); H k; u32 r = hs(x, y, 5); rn(&r); if (!hit(&s, ey, d, 1e4f, 0, 0, &k)) { memset(G, 0, 32); G[6] = 1e5f; continue; }
        v3 p = add(ey, mul(d, k.t)), n = k.n, L = V(0,0,0), tt = fabsf(n.z) < .9f ? V(0,0,1) : V(1,0,0), a = norm(V(n.y*tt.z-n.z*tt.y, n.z*tt.x-n.x*tt.z, n.x*tt.y-n.y*tt.x)), b = V(n.y*a.z-n.z*a.y, n.z*a.x-n.x*a.z, n.x*a.y-n.y*a.x); p = add(p, mul(n, 2e-3f)); float j0 = rn(&r), j1 = rn(&r);
        for (int e = 0; e < gi; e++) { float u = (e + j0)/gi, v = fmodf(e*.61803399f + j1, 1), sr = sqrtf(u), ph = 6.2831853f*v; v3 q2 = add(add(mul(a, sr*cosf(ph)), mul(b, sr*sinf(ph))), mul(n, sqrtf(fmaxf(0, 1-u)))); H f;
            if (hit(&s, p, q2, reach, 0, 0, &f)) { v3 pp = add(p, mul(q2, f.t)), al = paint(&s, &f, pp, 0); if (f.m == 5) continue; v3 lt = add(add(small(&s, pp, f.n, 0), lamp(&s, pp, f.n, 0, 0, 1)), add(sunat(&s, pp, f.n, 0, &r, 0, 0), mul(sky(&s, f.n), .55f))); L = add(L, had(al, lt)); } else if (q2.z > 0) L = add(L, sky(&s, q2)); else L = add(L, had(s.wall, mul(s.sky, .5f))); }
        L = mul(L, 1.0f/gi); if (s.nl) L = add(L, small(&s, p, n, 1)); G[0] = L.x; G[1] = L.y; G[2] = L.z; G[3] = n.x; G[4] = n.y; G[5] = n.z; G[6] = k.t; G[7] = p.z; }
    for (int pass = 0; pass < 3; pass++) { int sp = 1 << pass;
        #pragma omp parallel for schedule(static)
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { float *G = g + (y*w+x)*8, sum = 0, a0 = 0, a1 = 0, a2 = 0; if (G[6] > 9e4f) { memcpy(g2 + (y*w+x)*8, G, 32); continue; } for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { int X = x+i*sp, Y = y+j*sp; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; float *K = g + (Y*w+X)*8, nn = G[3]*K[3]+G[4]*K[4]+G[5]*K[5]; if (nn < .8f) continue; float dz = fabsf(G[7]-K[7]); if (dz > .05f) continue; float k = (1.0f/(1+i*i+j*j))*(nn-.8f)*5*(1-dz*20); sum += k; a0 += K[0]*k; a1 += K[1]*k; a2 += K[2]*k; } float *O = g2 + (y*w+x)*8; memcpy(O, G, 32); if (sum > 0) { O[0] = a0/sum; O[1] = a1/sum; O[2] = a2/sum; } }
        float *z = g; g = g2; g2 = z; }
    /* 2. the picture */
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < Hh; y++) for (int x = 0; x < W; x++) {
        v3 C = V(0,0,0); u32 r = hs(x, y, 11); rn(&r); float j0 = rn(&r); int n1 = aa*aa, got = 0; float lo = 1e9f, hi = -1e9f; static const int order[9] = {0, 8, 2, 6, 4, 1, 3, 5, 7}, when[9] = {1, 5, 3, 7, 0, 8, 4, 2, 6};
        for (int kk = 0; kk < n1; kk++) { int k = aa == 3 ? order[kk] : kk; if (aa == 3 && kk == 4 && hi - lo < .035f + .05f*hi) break; got++;
            float u = (k%aa + .5f)/aa, v = (k/aa + .5f)/aa, tm = s.shut*((aa == 3 ? when[kk] : k*3%n1) + j0)/n1; v3 d = norm(add(fw, add(mul(rt, (x+u)/W*2-1), mul(dn, (y+v)/Hh*2-1)))); H q; if (!hit(&s, ey, d, 1e4f, tm, 0, &q)) { C = add(C, s.wall); lo = fminf(lo, .8f); hi = fmaxf(hi, .8f); continue; }
            v3 p = add(ey, mul(d, q.t)), n0 = q.n, al = paint(&s, &q, p, 1), n = q.n; const float *M = mat + 8*q.m; if (q.m == 5) { float e = fmaxf(0, -dot(d, n0)); C = add(C, mul(q.a, .35f + .65f*e*e)); lo = fminf(lo, 0); hi = fmaxf(hi, 2); continue; } v3 L = V(0,0,0); float sum = 0;
            int gx = (int)floorf((x+u)*.5f - .5f), gy = (int)floorf((y+v)*.5f - .5f); float fx = (x+u)*.5f - .5f - gx, fy = (y+v)*.5f - .5f - gy;
            for (int e = 0; e < 4; e++) { int X = cl(gx + (e&1), 0, w-1), Y = cl(gy + (e>>1), 0, h-1); float *G = g + (Y*w+X)*8, nn = n0.x*G[3]+n0.y*G[4]+n0.z*G[5], kk = ((e&1) ? fx : 1-fx)*((e>>1) ? fy : 1-fy)*(fmaxf(0, nn-.6f)*2.5f + 1e-3f)*(1/(1+400*(p.z-G[7])*(p.z-G[7]))) + 1e-7f; sum += kk; L = add(L, mul(V(G[0],G[1],G[2]), kk)); }
            L = mul(L, 1/sum); v3 sl = sunat(&s, p, n0, tm, &r, ((k*2+k/2)%4 - 1.5f)*.0105f, (k%4 - 1.5f)*.0105f); if (dot(n0, s.sun) > 0) sl = mul(sl, fmaxf(0, dot(n, s.sun))/fmaxf(.05f, dot(n0, s.sun)));
            if (s.nl) sl = add(sl, lamp(&s, p, n0, (k%3 - 1)*.75f + rn(&r)*.5f - .25f, (k/3 - 1)*.75f + rn(&r)*.5f - .25f, 1));
            if (q.m == 6) { float w = 1 - fmaxf(0, -dot(d, n)); w = w*w; L = add(mul(L, .8f + 1.1f*w), mul(sl, .35f*w)); }
            float met = M[1]; v3 c = mul(had(al, add(L, sl)), 1-met), rf = sub(d, mul(n, 2*dot(d, n))); float ct = fmaxf(0, -dot(d, n)), fr = powf(1-ct, 5);
            /* the shine: a lobe of the sun, the room seen in the coat; a ball shows what is really round it */
            v3 hv = norm(sub(s.sun, d)); float nh = fmaxf(0, dot(n, hv)), ro = M[0]*M[0], de = nh*nh*(ro*ro-1)+1, D = ro*ro/(3.14159f*de*de); float spec = D*.25f/fmaxf(.15f, ct); v3 F0 = lerp(V(.04f,.04f,.04f), al, met); c = add(c, mul(had(F0, sl), fminf(spec, 24)));
            if (met > .5f) { H f; v3 e; float fuzz = M[0]*.35f; rf = norm(add(rf, V((rn(&r)-.5f)*fuzz, (rn(&r)-.5f)*fuzz, (rn(&r)-.5f)*fuzz))); if (hit(&s, add(p, mul(n, 3e-3f)), rf, 30, tm, 0, &f)) { v3 pp = add(p, mul(rf, f.t)), a2 = paint(&s, &f, pp, 0); e = had(a2, add(sunat(&s, pp, f.n, tm, &r, 0, 0), mul(sky(&s, f.n), .8f))); } else e = glint(&s, rf); c = add(c, had(lerp(al, V(1,1,1), fr), e)); }
            else if (M[2] > 0) { float oc = cl(dot(L, V(.3f,.5f,.2f))/fmaxf(1e-3f, dot(s.sky, V(.3f,.5f,.2f)))*1.5f, 0, 1); c = add(c, mul(glint(&s, rf), M[2]*(.04f + .96f*fr)*oc)); }
            C = add(C, c); { float y0 = c.x*.3f + c.y*.55f + c.z*.15f; lo = fminf(lo, y0); hi = fmaxf(hi, y0); }
        }
        float *O = out + (y*W+x)*3; C = mul(C, 1.0f/got); O[0] = C.x; O[1] = C.y; O[2] = C.z;
    }
    free(g); free(g2); free(s.st); free(s.li); free(s.ls); free(s.lk);
}
