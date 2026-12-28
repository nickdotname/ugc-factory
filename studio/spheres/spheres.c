// Thousands of balls: how they push each other, and how they look. Used through stage.py.
//
// Physics: soft spheres (a spring and a dashpot at every touch, Coulomb friction, real spin), so the push on a wall is
// a sum of real contact forces and can be read off. Every ball adds up its own contacts in a fixed order: the same
// start gives the same run whatever the number of threads.
// Picture: spheres drawn exactly (a ray against each), boxes, panes of glass and shards, one sun with a soft shadow,
// light that leaks from ball to ball (a coarse grid of colour), a studio reflected in the gloss.
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define MAXN 40000
#define MAXB 64
#define NB 28
#define CL(x, a, b) ((x) < (a) ? (a) : (x) > (b) ? (b) : (x))
typedef float F;
static inline F smooth(F a, F b, F x) { F t = CL((x - a) / (b - a), 0.f, 1.f); return t * t * (3 - 2 * t); }

// ---------------------------------------------------------------- physics
static int (*NL)[NB]; static int *NC; static uint64_t *BM; static F *P0; static int *HEAD, *NEXT;
static F SPIN_DAMP = .6f;
// tank: half width A, height T, stiffness; front (z = +A) may be gone; bend = how far the front pane is pushed out
void dem(F *p, F *v, F *w, F *q, int n, const F *box, int nb, const F *tank, int front, F r, F g, F k, F dt, int sub, F e_damp, F mu, F *load) {
    if (!NL) { NL = malloc(sizeof(int) * NB * MAXN); NC = malloc(sizeof(int) * MAXN); BM = malloc(8 * MAXN); P0 = malloc(sizeof(F) * 3 * MAXN); HEAD = malloc(sizeof(int) << 18); NEXT = malloc(sizeof(int) * MAXN); }
    const F A = tank[0], T = tank[1], bend = tank[2], y0 = tank[3]; const F skin = r * .6f, cut = 2 * r + skin, inv = 1 / cut; int fresh = 0;
    static F (*ac)[6]; if (!ac) ac = malloc(sizeof(F) * 6 * MAXN);
    double tot = 0;
    for (int s = 0; s < sub; s++) {
        F far = 0;
        if (fresh) for (int i = 0; i < n; i++) { F a = p[3*i] - P0[3*i], b = p[3*i+1] - P0[3*i+1], c = p[3*i+2] - P0[3*i+2], d = a*a + b*b + c*c; if (d > far) far = d; }
        if (!fresh || far > skin * skin * .22f) {
            fresh = 1; memcpy(P0, p, sizeof(F) * 3 * n); memset(HEAD, 255, sizeof(int) << 18);
            #define HS(a, b, c) ((((unsigned)(a) * 73856093u) ^ ((unsigned)(b) * 19349663u) ^ ((unsigned)(c) * 83492791u)) & 262143u)
            for (int i = n - 1; i >= 0; i--) { unsigned h = HS((int)floorf(p[3*i]*inv), (int)floorf(p[3*i+1]*inv), (int)floorf(p[3*i+2]*inv)); NEXT[i] = HEAD[h]; HEAD[h] = i; }
            #pragma omp parallel for schedule(static, 256)
            for (int i = 0; i < n; i++) {
                int c = 0, X = (int)floorf(p[3*i]*inv), Y = (int)floorf(p[3*i+1]*inv), Z = (int)floorf(p[3*i+2]*inv); unsigned seen[27]; int ns = 0;
                for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) for (int d = -1; d <= 1; d++) {
                    unsigned h = HS(X + a, Y + b, Z + d); int dup = 0; for (int m = 0; m < ns; m++) dup |= seen[m] == h; if (dup) continue; seen[ns++] = h;
                    for (int j = HEAD[h]; j >= 0; j = NEXT[j]) if (j != i) { F dx = p[3*j]-p[3*i], dy = p[3*j+1]-p[3*i+1], dz = p[3*j+2]-p[3*i+2]; if (dx*dx+dy*dy+dz*dz < cut*cut && c < NB) NL[i][c++] = j; }
                }
                NC[i] = c; uint64_t m = 0;
                for (int b = 0; b < nb; b++) { const F *B = box + 6*b; F R = r + skin; if (p[3*i] > B[0]-R && p[3*i] < B[3]+R && p[3*i+1] > B[1]-R && p[3*i+1] < B[4]+R && p[3*i+2] > B[2]-R && p[3*i+2] < B[5]+R) m |= 1ull << b; }
                BM[i] = m;
            }
        }
        double fr = 0;
        #pragma omp parallel for schedule(static, 256) reduction(+:fr)
        for (int i = 0; i < n; i++) {
            const F *a = p + 3*i, *va = v + 3*i, *wa = w + 3*i; F fx = 0, fy = -g, fz = 0, tx = 0, ty = 0, tz = 0;
            #define TOUCH(NX, NY, NZ, D, VX, VY, VZ, WX, WY, WZ, KK, MM, OUT) { /* n points from the other thing to this ball */ \
                F rx = va[0]-(VX), ry = va[1]-(VY), rz = va[2]-(VZ); F vn = rx*NX + ry*NY + rz*NZ; F fn = (KK)*(D) - e_damp*vn; if (fn < 0) fn = 0; \
                F sx = wa[0]+(WX), sy = wa[1]+(WY), sz = wa[2]+(WZ); /* surface speed: v - r (w x n) */ \
                F ux = rx - vn*NX - r*(sy*NZ - sz*NY), uy = ry - vn*NY - r*(sz*NX - sx*NZ), uz = rz - vn*NZ - r*(sx*NY - sy*NX); \
                F un = sqrtf(ux*ux+uy*uy+uz*uz) + 1e-6f, ft = e_damp*.5f*un; if (ft > (MM)*fn) ft = (MM)*fn; ft /= un; ux *= -ft; uy *= -ft; uz *= -ft; \
                fx += fn*NX + ux; fy += fn*NY + uy; fz += fn*NZ + uz; tx -= NY*uz - NZ*uy; ty -= NZ*ux - NX*uz; tz -= NX*uy - NY*ux; OUT = fn; }
            F o;
            for (int c = 0; c < NC[i]; c++) {
                int j = NL[i][c]; const F *b = p + 3*j; F dx = a[0]-b[0], dy = a[1]-b[1], dz = a[2]-b[2], d2 = dx*dx+dy*dy+dz*dz; if (d2 >= 4*r*r || d2 < 1e-9f) continue;
                F d = sqrtf(d2), id = 1/d; dx *= id; dy *= id; dz *= id; TOUCH(dx, dy, dz, 2*r-d, v[3*j], v[3*j+1], v[3*j+2], w[3*j], w[3*j+1], w[3*j+2], k, mu, o)
            }
            for (uint64_t m = BM[i]; m; m &= m - 1) {
                const F *B = box + 6*__builtin_ctzll(m); F cx = CL(a[0], B[0], B[3]), cy = CL(a[1], B[1], B[4]), cz = CL(a[2], B[2], B[5]); F dx = a[0]-cx, dy = a[1]-cy, dz = a[2]-cz, d2 = dx*dx+dy*dy+dz*dz;
                if (d2 >= r*r) continue;
                if (d2 < 1e-9f) { dy = 1; dx = dz = 0; TOUCH(dx, dy, dz, r + B[4]-a[1], 0, 0, 0, 0, 0, 0, k, mu, o) continue; }
                F d = sqrtf(d2), id = 1/d; dx *= id; dy *= id; dz *= id; TOUCH(dx, dy, dz, r-d, 0, 0, 0, 0, 0, 0, k*1.5f, mu, o)
            }
            if (A > 0 && a[1] < y0 + T && a[1] > y0 && fabsf(a[0]) < A + r && fabsf(a[2]) < A + 3*r) {
                #define PANE(C, W, NX, NZ, ACC) { F d = (C) - (W); if (fabsf(d) < r) { F sg = d < 0 ? -1 : 1; F nx_ = NX*sg, nz_ = NZ*sg; TOUCH(nx_, 0, nz_, r - fabsf(d), 0, 0, 0, 0, 0, 0, k*1.5f, mu*.3f, o) ACC } }
                if (fabsf(a[2]) < A) { PANE(a[0], A, 1, 0, ;) PANE(a[0], -A, 1, 0, ;) }
                if (fabsf(a[0]) < A) { PANE(a[2], -A, 0, 1, ;)
                    if (front) { F u = a[0]/A, h = CL((a[1]-y0)/T, 0, 1); F W_ = A + bend * (1-u*u) * sinf(3.14159f*powf(h, .7f)); PANE(a[2], W_, 0, 1, fr += o;) } }
            }
            ac[i][0] = fx; ac[i][1] = fy; ac[i][2] = fz; F I = 2.5f / (r); ac[i][3] = tx*I; ac[i][4] = ty*I; ac[i][5] = tz*I;   // mass 1, I = 2/5 r^2, torque r x f
        }
        tot += fr; F dw = 1 - SPIN_DAMP*dt;
        #pragma omp parallel for schedule(static, 512)
        for (int i = 0; i < n; i++) {
            for (int c = 0; c < 3; c++) { v[3*i+c] += ac[i][c]*dt; w[3*i+c] = (w[3*i+c] + ac[i][3+c]*dt)*dw; p[3*i+c] += v[3*i+c]*dt; }
            if (A > 0 && front) { F m = A - .35f*r; for (int c = 0; c < 3; c += 2) { F lim = c == 2 ? m + bend : m; if (p[3*i+c] > lim) { p[3*i+c] = lim; if (v[3*i+c] > 0) v[3*i+c] *= -.2f; } else if (p[3*i+c] < -m) { p[3*i+c] = -m; if (v[3*i+c] < 0) v[3*i+c] *= -.2f; } } }
            F *Q = q + 4*i, hx = w[3*i]*dt*.5f, hy = w[3*i+1]*dt*.5f, hz = w[3*i+2]*dt*.5f, a = Q[0], b = Q[1], c = Q[2], d = Q[3];
            Q[0] = a - hx*b - hy*c - hz*d; Q[1] = b + hx*a + hy*d - hz*c; Q[2] = c + hy*a + hz*b - hx*d; Q[3] = d + hz*a + hx*c - hy*b;
            F m = 1/sqrtf(Q[0]*Q[0]+Q[1]*Q[1]+Q[2]*Q[2]+Q[3]*Q[3]); Q[0] *= m; Q[1] *= m; Q[2] *= m; Q[3] *= m;
        }
    }
    *load = (F)(tot / sub);
}

// ---------------------------------------------------------------- picture
static int W, H; static F *ACC, *ZB; static int *ID; static F CP[3], CR[3], CU[3], CF[3], FO, PX, PY;      // camera: place, right, up, forward, focal
static F SUN[3], SR[3], SU[3], SUNC[3], SKY0[3], SKY1[3], SKY2[3]; static int SKYM; static F SKYA, FOG;
#define SM 2048
static F *SH, *SH0; static F SC[3], SX = 20;                                                              // sun map: centre, half size
#define GX 96
#define GY 64
#define GZ 96
static F *GV, *GT; static F G0[3], GS = .5f;                                                              // colour grid: rgb, fullness
static const F *BOX, *BC; static int NBX;
static F PANES[64][16]; static int NPA; static const F *CRK; static int CW, CH;                           // glass: corner, two edges, normal, tint, crack map
static const F *SHD; static int NSH;                                                                     // shards: three corners, normal, shade

void size(int w, int h) { if (w*h != W*H) { free(ACC); free(ZB); free(ID); ACC = malloc(sizeof(F)*3*w*h); ZB = malloc(sizeof(F)*w*h); ID = malloc(sizeof(int)*w*h); } W = w; H = h; memset(ACC, 0, sizeof(F)*3*W*H); }
void camera(const F *c) { memcpy(CP, c, 12); memcpy(CR, c+3, 12); memcpy(CU, c+6, 12); memcpy(CF, c+9, 12); FO = c[12]; PX = c[13]; PY = c[14]; }
void light(const F *c) { memcpy(SUN, c, 12); memcpy(SUNC, c+3, 12); memcpy(SKY0, c+6, 12); memcpy(SKY1, c+9, 12); memcpy(SKY2, c+12, 12); SKYM = (int)c[15]; SKYA = c[16]; FOG = c[17];
    F l = sqrtf(SUN[0]*SUN[0]+SUN[2]*SUN[2]) + 1e-6f; SR[0] = SUN[2]/l; SR[1] = 0; SR[2] = -SUN[0]/l; SU[0] = SUN[1]*SR[2]-SUN[2]*SR[1]; SU[1] = SUN[2]*SR[0]-SUN[0]*SR[2]; SU[2] = SUN[0]*SR[1]-SUN[1]*SR[0]; }
static inline F hitbox(const F *o, const F *d, const F *B, int *ax) { F a = -1e9f, b = 1e9f; int x = 0; for (int c = 0; c < 3; c++) { F id = 1/(fabsf(d[c]) < 1e-9f ? 1e-9f : d[c]), t0 = (B[c]-o[c])*id, t1 = (B[c+3]-o[c])*id; if (t0 > t1) { F t = t0; t0 = t1; t1 = t; } if (t0 > a) { a = t0; x = c; } if (t1 < b) b = t1; } *ax = x; return a < b && b > 0 && a > 1e-4f ? a : 1e9f; }
void boxes(const F *b, const F *c, int n, const F *centre, F half) {              // the still things, and their shadows (once)
    BOX = b; BC = c; NBX = n; memcpy(SC, centre, 12); SX = half; if (!SH) { SH = malloc(sizeof(F)*SM*SM); SH0 = malloc(sizeof(F)*SM*SM); }
    F d[3] = {-SUN[0], -SUN[1], -SUN[2]};
    #pragma omp parallel for schedule(dynamic, 32)
    for (int y = 0; y < SM; y++) for (int x = 0; x < SM; x++) { F u = ((x+.5f)/SM*2-1)*SX, v = ((y+.5f)/SM*2-1)*SX, o[3], t = 1e9f; for (int c = 0; c < 3; c++) o[c] = SC[c] + SR[c]*u + SU[c]*v + SUN[c]*80; for (int k = 0; k < NBX; k++) { int ax; F q = hitbox(o, d, BOX+6*k, &ax); if (q < t) t = q; } SH0[y*SM+x] = t; }
}
void sunmap(const F *p, const F *r, int n) {
    memcpy(SH, SH0, sizeof(F)*SM*SM); F s = SM/(2*SX);
    #pragma omp parallel for schedule(static)
    for (int band = 0; band < 16; band++) { int y0 = band*SM/16, y1 = (band+1)*SM/16;
        for (int i = 0; i < n; i++) { F d[3] = {p[3*i]-SC[0], p[3*i+1]-SC[1], p[3*i+2]-SC[2]}; F u = (d[0]*SR[0]+d[1]*SR[1]+d[2]*SR[2]+SX)*s, v = (d[0]*SU[0]+d[1]*SU[1]+d[2]*SU[2]+SX)*s, z = 80-(d[0]*SUN[0]+d[1]*SUN[1]+d[2]*SUN[2]), R = r[i]*s;
            int a = (int)fmaxf(y0, ceilf(v-R)), b = (int)fminf(y1-1, v+R); for (int y = a; y <= b; y++) { F h = R*R-(y-v)*(y-v); if (h <= 0) continue; F w = sqrtf(h); int x0 = (int)fmaxf(0, ceilf(u-w)), x1 = (int)fminf(SM-1, u+w); for (int x = x0; x <= x1; x++) { F q = z - sqrtf(fmaxf(0, h-(x-u)*(x-u)))/s; if (q < SH[y*SM+x]) SH[y*SM+x] = q; } } } }
}
static const F PD[8][2] = {{-.33f,-.94f},{.79f,-.55f},{-.92f,-.10f},{.14f,-.18f},{.95f,.28f},{-.52f,.62f},{.30f,.60f},{-.02f,.98f}};
static inline F sunlit(const F *q, F soft, F co, F si) { F d[3] = {q[0]-SC[0], q[1]-SC[1], q[2]-SC[2]}; F s = SM/(2*SX), u = (d[0]*SR[0]+d[1]*SR[1]+d[2]*SR[2]+SX)*s, v = (d[0]*SU[0]+d[1]*SU[1]+d[2]*SU[2]+SX)*s, z = 80-(d[0]*SUN[0]+d[1]*SUN[1]+d[2]*SUN[2]); F a = 0; for (int k = 0; k < 8; k++) { F ox = (PD[k][0]*co-PD[k][1]*si)*soft*s, oy = (PD[k][0]*si+PD[k][1]*co)*soft*s; int x = (int)(u+ox), y = (int)(v+oy); if (x < 0 || y < 0 || x >= SM || y >= SM) { a += 1; continue; } a += SH[y*SM+x] > z-.03f-soft*.6f; } return a*.125f; }
void grid(const F *p, const F *c, const F *r, int n, const F *org, F cell) {
    memcpy(G0, org, 12); GS = cell; size_t N = GX*GY*GZ*4; if (!GV) { GV = malloc(N*4); GT = malloc(N*4); } memset(GV, 0, N*4);
    for (int i = 0; i < n; i++) { if (r[i] > 1.6f*GS) continue; /* a body, not a grain: it would fill its cell many times over */ F f[3]; int a[3]; for (int k = 0; k < 3; k++) { f[k] = (p[3*i+k]-G0[k])/GS-.5f; a[k] = (int)floorf(f[k]); f[k] -= a[k]; } if (a[0] < 0 || a[1] < 0 || a[2] < 0 || a[0] >= GX-1 || a[1] >= GY-1 || a[2] >= GZ-1) continue; F m = 4.19f*r[i]*r[i]*r[i]/(GS*GS*GS);
        for (int e = 0; e < 8; e++) { int x = a[0]+(e&1), y = a[1]+((e>>1)&1), z = a[2]+(e>>2); F w = m*((e&1)?f[0]:1-f[0])*((e>>1&1)?f[1]:1-f[1])*((e>>2)?f[2]:1-f[2]); F *q = GV+4*((size_t)z*GY*GX+y*GX+x); q[0] += w*c[3*i]; q[1] += w*c[3*i+1]; q[2] += w*c[3*i+2]; q[3] += w; } }
    const size_t st[3] = {4, 4*GX, 4*GX*GY};
    for (int pass = 0; pass < 3; pass++) { size_t s = st[pass];
        #pragma omp parallel for
        for (int z = 1; z < GZ-1; z++) for (int y = 1; y < GY-1; y++) for (int x = 1; x < GX-1; x++) { size_t o = 4*((size_t)z*GY*GX+y*GX+x); for (int c_ = 0; c_ < 4; c_++) GT[o+c_] = .25f*GV[o+c_-s]+.5f*GV[o+c_]+.25f*GV[o+c_+s]; }
        F *t = GV; GV = GT; GT = t; }
}
static inline void leak(F x, F y, F z, F *o) { F f[3] = {(x-G0[0])/GS-.5f, (y-G0[1])/GS-.5f, (z-G0[2])/GS-.5f}; int a[3]; for (int k = 0; k < 3; k++) { a[k] = (int)floorf(f[k]); f[k] -= a[k]; } o[0] = o[1] = o[2] = o[3] = 0; if (!GV || a[0] < 1 || a[1] < 1 || a[2] < 1 || a[0] >= GX-2 || a[1] >= GY-2 || a[2] >= GZ-2) return;
    for (int e = 0; e < 8; e++) { F w = ((e&1)?f[0]:1-f[0])*((e>>1&1)?f[1]:1-f[1])*((e>>2)?f[2]:1-f[2]); const F *q = GV+4*((size_t)(a[2]+(e>>2))*GY*GX+(a[1]+((e>>1)&1))*GX+a[0]+(e&1)); for (int c = 0; c < 4; c++) o[c] += w*q[c]; } }
static inline void sky(const F *d, F *o) {                                         // the backdrop: a sweep of three colours, and what each world adds
    F h = d[1], a = smooth(-.25f, .22f, h), b = smooth(.15f, .85f, h); for (int c = 0; c < 3; c++) { F m = SKY0[c] + (SKY1[c]-SKY0[c])*a; o[c] = m + (SKY2[c]-m)*b; }
    if (SKYM == 1) { F an = atan2f(d[0], -d[2]) + SKYA, s = sinf(an*9 + 1.2f*h), k = smooth(-.12f, .12f, s)*.13f*(1-b*.5f); for (int c = 0; c < 3; c++) o[c] *= 1+k; }     // wide rays
    if (SKYM == 2) { F s = d[0]*SUN[0]+d[1]*SUN[1]+d[2]*SUN[2]; F k = smooth(.955f, .962f, s); for (int c = 0; c < 3; c++) o[c] += SUNC[c]*(.35f*k + .22f*powf(fmaxf(s, 0), 12)); }
}
static inline void studio(const F *d, F *o) {                                      // what the gloss sees: the backdrop, two soft windows
    sky(d, o); F u = d[0]*SR[0]+d[1]*SR[1]+d[2]*SR[2], v = d[0]*SU[0]+d[1]*SU[1]+d[2]*SU[2], w = d[0]*SUN[0]+d[1]*SUN[1]+d[2]*SUN[2]; F k = 0;
    if (w > .1f) { F a = u/w, b = v/w; k = smooth(.62f, .5f, fabsf(a+.05f))*smooth(.46f, .36f, fabsf(b))*smooth(.02f, .05f, fabsf(a+.05f)); }
    F e = smooth(.30f, .2f, fabsf(d[1]-.35f))*smooth(.75f, .9f, -u)*.5f; for (int c = 0; c < 3; c++) o[c] += (k*5.f + e)*(.5f+.5f*SUNC[c]*.5f); }

// one pass of the picture: balls p (n x 3), radii, colours, turns, pat (0 plain, 1 beach ball, 2 band, 3 metal, 4 glow, 5 dull), added to ACC
void paint(const F *p, const F *r, const F *c, const F *q, const int *pat, int n, F jx, F jy, int tick) {
    const int B = 48;
    F *V = malloc(sizeof(F)*5*n);                                                  // camera space, and reach on the screen
    #pragma omp parallel for
    for (int i = 0; i < n; i++) { F d[3] = {p[3*i]-CP[0], p[3*i+1]-CP[1], p[3*i+2]-CP[2]}; F x = d[0]*CR[0]+d[1]*CR[1]+d[2]*CR[2], y = d[0]*CU[0]+d[1]*CU[1]+d[2]*CU[2], z = d[0]*CF[0]+d[1]*CF[1]+d[2]*CF[2]; V[5*i] = x; V[5*i+1] = y; V[5*i+2] = z; V[5*i+3] = z > r[i]*1.15f ? FO*r[i]/(z-r[i])*1.02f*sqrtf(1+(x*x+y*y)/(z*z))+1 : -1; V[5*i+4] = x*x+y*y+z*z-r[i]*r[i]; }
    static F BB[MAXB][5];
    for (int k = 0; k < NBX; k++) { F x0 = 1e9f, x1 = -1e9f, Y0 = 1e9f, Y1 = -1e9f; int behind = 0; for (int e = 0; e < 8; e++) { F d[3] = {BOX[6*k+((e&1)?3:0)]-CP[0], BOX[6*k+1+((e&2)?3:0)]-CP[1], BOX[6*k+2+((e&4)?3:0)]-CP[2]}, z = d[0]*CF[0]+d[1]*CF[1]+d[2]*CF[2]; if (z < .05f) { behind = 1; break; } F x = PX+FO*(d[0]*CR[0]+d[1]*CR[1]+d[2]*CR[2])/z, y = PY-FO*(d[0]*CU[0]+d[1]*CU[1]+d[2]*CU[2])/z; x0 = fminf(x0, x); x1 = fmaxf(x1, x); Y0 = fminf(Y0, y); Y1 = fmaxf(Y1, y); }
        BB[k][0] = behind ? -1e9f : x0-2; BB[k][1] = behind ? 1e9f : x1+2; BB[k][2] = behind ? -1e9f : Y0-2; BB[k][3] = behind ? 1e9f : Y1+2; }
    #pragma omp parallel for schedule(dynamic, 1)
    for (int b = 0; b < (H+B-1)/B; b++) {
        int near_[MAXB], nn_ = 0;
        int y0 = b*B, y1 = y0+B < H ? y0+B : H; for (int k = y0*W; k < y1*W; k++) { ZB[k] = 1e9f; ID[k] = -1; }
        for (int i = 0; i < n; i++) { const F *v = V+5*i; if (v[3] < 0) continue; F sx = PX+FO*v[0]/v[2], sy = PY-FO*v[1]/v[2], R = v[3]; if (sy+R < y0 || sy-R >= y1 || sx+R < 0 || sx-R >= W) continue;
            int a = (int)fmaxf(y0, sy-R), e = (int)fminf(y1-1, sy+R+1), l = (int)fmaxf(0, sx-R), m = (int)fminf(W-1, sx+R+1);
            for (int y = a; y <= e; y++) { F dy = -(y+.5f+jy-PY)/FO; for (int x = l; x <= m; x++) { F dx = (x+.5f+jx-PX)/FO, dd = dx*dx+dy*dy+1, h = dx*v[0]+dy*v[1]+v[2], D = h*h-dd*v[4]; if (D <= 0) continue; F t = (h-sqrtf(D))/dd; if (t > .02f && t < ZB[y*W+x]) { ZB[y*W+x] = t; ID[y*W+x] = i; } } } }
        for (int X0 = 0; X0 < W; X0 += 40) { nn_ = 0; for (int k = 0; k < NBX; k++) if (BB[k][0] < X0+40 && BB[k][1] > X0 && BB[k][2] < y1 && BB[k][3] > y0) near_[nn_++] = k;
        for (int y = y0; y < y1; y++) for (int x = X0; x < X0+40 && x < W; x++) {
            F dx = (x+.5f+jx-PX)/FO, dy = -(y+.5f+jy-PY)/FO, L = sqrtf(dx*dx+dy*dy+1), d[3]; for (int k = 0; k < 3; k++) d[k] = (CR[k]*dx+CU[k]*dy+CF[k])/L;
            F t = ZB[y*W+x]*L; int id = ID[y*W+x], bx = -1, ax = 0; for (int m_ = 0; m_ < nn_; m_++) { int a_, k = near_[m_]; F u = hitbox(CP, d, BOX+6*k, &a_); if (u < t) { t = u; bx = k; ax = a_; } }
            F o[3], al[3], nn[3], P[3]; unsigned hs = (unsigned)(x*1973+y*9277+tick*26699); hs = (hs^(hs>>13))*1274126177u; F an = (hs>>8&1023)*.00614f, co = cosf(an), si = sinf(an);
            if (t > 1e8f) sky(d, o);
            else {
                int metal = 0, glow = 0; F gloss = .045f; for (int k = 0; k < 3; k++) P[k] = CP[k]+d[k]*t;
                if (bx >= 0) {
                    const F *B_ = BOX+6*bx, *C = BC+4*bx; nn[0] = nn[1] = nn[2] = 0; nn[ax] = d[ax] < 0 ? 1 : -1; F ed = 1e9f; for (int k = 0; k < 3; k++) if (k != ax) { ed = fminf(ed, fminf(P[k]-B_[k], B_[k+3]-P[k])); } F lip = smooth(.05f, .02f, ed); for (int k = 0; k < 3; k++) al[k] = C[k]*(1+.35f*lip); gloss = C[3];
                } else {
                    const F *Q = q+4*id; F m = 0; for (int k = 0; k < 3; k++) { nn[k] = P[k]-p[3*id+k]; m += nn[k]*nn[k]; al[k] = c[3*id+k]; } m = 1/sqrtf(m); for (int k = 0; k < 3; k++) nn[k] *= m; int pt = pat[id];
                    if (pt == 1 || pt == 2) { F a = Q[0], qx = -Q[1], qy = -Q[2], qz = -Q[3], tx = 2*(qy*nn[2]-qz*nn[1]), ty = 2*(qz*nn[0]-qx*nn[2]), tz = 2*(qx*nn[1]-qy*nn[0]); F lx = nn[0]+a*tx+qy*tz-qz*ty, ly = nn[1]+a*ty+qz*tx-qx*tz, lz = nn[2]+a*tz+qx*ty-qy*tx; F wh;
                        F aa = 1.6f*t/(FO*r[id]); if (pt == 1) { F g = atan2f(lz, lx)*3; wh = smooth(-aa*3, aa*3, sinf(g)-.45f); if (fabsf(ly) > .9f) wh = 1; } else wh = smooth(.42f-aa, .42f+aa, fabsf(ly)); for (int k = 0; k < 3; k++) al[k] = al[k]*(1-wh)+.86f*wh; }
                    metal = pt == 3; glow = pt == 4; if (pt == 5) gloss = -1; }
                F nd = -(nn[0]*d[0]+nn[1]*d[1]+nn[2]*d[2]); if (nd < 0) nd = 0; F nl = nn[0]*SUN[0]+nn[1]*SUN[1]+nn[2]*SUN[2]; F q0[3] = {P[0]+nn[0]*.04f, P[1]+nn[1]*.04f, P[2]+nn[2]*.04f}; F lit = nl > -.15f ? sunlit(q0, .07f, co, si) : 0; F df = fmaxf(0, nl*.88f+.12f)*lit;
                F g1[4], g2[4]; leak(P[0]+nn[0]*GS*.8f, P[1]+nn[1]*GS*.8f, P[2]+nn[2]*GS*.8f, g1); leak(P[0]+nn[0]*GS*2.2f, P[1]+nn[1]*GS*2.2f, P[2]+nn[2]*GS*2.2f, g2); F full = g1[3]*1.5f+g2[3]*1.2f, open = expf(-1.9f*full);
                F up = .5f+.5f*nn[1], am[3]; for (int k = 0; k < 3; k++) am[k] = .62f*(SKY0[k]*(1-up)+(SKY1[k]*.45f+SKY2[k]*.55f)*up)*open + (g1[k]*.55f+g2[k]*.6f)*(.35f+.65f*open);
                F R[3] = {d[0]+2*nd*nn[0], d[1]+2*nd*nn[1], d[2]+2*nd*nn[2]}, ev[3]; studio(R, ev); int dull = gloss < 0; if (dull) gloss = 0; F fr = dull ? 0 : gloss + (1-gloss)*powf(1-nd, 5)*.8f; F g3[4]; leak(P[0]+R[0]*GS*1.6f, P[1]+R[1]*GS*1.6f, P[2]+R[2]*GS*1.6f, g3); F ro = expf(-2.2f*(g3[3]+g1[3]*.5f)); if (bx < 0) ro *= .25f+.75f*lit; 
                if (bx >= 0) { F ac_[3] = {0,0,0}, T = 1; for (int s = 0; s < 4; s++) { F g4[4], l = GS*(.9f+s*(1.f+.5f*s)); leak(P[0]+R[0]*l, P[1]+R[1]*l, P[2]+R[2]*l, g4); F a = 1-expf(-g4[3]*(1.8f+s*1.6f)); for (int k = 0; k < 3; k++) ac_[k] += T*a*g4[k]/(g4[3]+1e-4f)*.8f; T *= 1-a; } for (int k = 0; k < 3; k++) ev[k] = fminf(ev[k], 1.4f)*T+ac_[k]; ro = 1; }
                F hx = SUN[0]-d[0], hy = SUN[1]-d[1], hz = SUN[2]-d[2], hl = 1/sqrtf(hx*hx+hy*hy+hz*hz), sp = powf(fmaxf(0, (nn[0]*hx+nn[1]*hy+nn[2]*hz)*hl), bx >= 0 ? 60 : 420)*lit*(bx >= 0 ? .5f*gloss*8 : dull ? 0.f : 3.f);
                for (int k = 0; k < 3; k++) { if (metal) o[k] = (.25f+.75f*al[k])*al[k]*(ev[k]*ro*1.15f+am[k]*.35f)+al[k]*SUNC[k]*df*.25f+sp*SUNC[k]; else if (glow) o[k] = al[k]*(1.1f+.5f*nd); else o[k] = al[k]*(SUNC[k]*df+am[k])*(1-fr)+ev[k]*fr*ro+sp*SUNC[k]*.6f; }
                if (FOG > 0) { F f = 1-expf(-powf(t*FOG, 2)), s[3], hd[3] = {d[0], fmaxf(d[1], -.02f), d[2]}; sky(hd, s); for (int k = 0; k < 3; k++) o[k] += (s[k]-o[k])*f; }
            }
            for (int s = 0; s < NPA; s++) { const F *G = PANES[s]; F dn = d[0]*G[9]+d[1]*G[10]+d[2]*G[11]; if (fabsf(dn) < 1e-5f) continue; F u_ = ((G[0]-CP[0])*G[9]+(G[1]-CP[1])*G[10]+(G[2]-CP[2])*G[11])/dn; if (u_ <= .01f || u_ >= t) continue;
                F h[3] = {CP[0]+d[0]*u_-G[0], CP[1]+d[1]*u_-G[1], CP[2]+d[2]*u_-G[2]}; F a = (h[0]*G[3]+h[1]*G[4]+h[2]*G[5])/(G[3]*G[3]+G[4]*G[4]+G[5]*G[5]), e = (h[0]*G[6]+h[1]*G[7]+h[2]*G[8])/(G[6]*G[6]+G[7]*G[7]+G[8]*G[8]); if (a < 0 || a > 1 || e < 0 || e > 1) continue;
                F bn = G[12]*sinf(3.14159f*a*2)*sinf(3.14159f*powf(e, .7f)), N[3] = {G[9]+bn*(G[3] != 0), G[10]-G[12]*.8f*cosf(3.14159f*e), G[11]}; F l = 1/sqrtf(N[0]*N[0]+N[1]*N[1]+N[2]*N[2]), nd = (d[0]*N[0]+d[1]*N[1]+d[2]*N[2])*l; F R[3] = {d[0]-2*nd*N[0]*l, d[1]-2*nd*N[1]*l, d[2]-2*nd*N[2]*l}, ev[3]; studio(R, ev); F fr = .05f+.6f*powf(1-fabsf(nd), 4); F ew = sqrtf(G[3]*G[3]+G[4]*G[4]+G[5]*G[5]), eh = sqrtf(G[6]*G[6]+G[7]*G[7]+G[8]*G[8]), ed = fminf(fminf(a, 1-a)*ew, (1-e)*eh); F rim = smooth(.09f, .02f, ed);
                F ck = 0; if (G[13] > 0 && CRK) { int cx = (int)(a*(CW-1)), cy = (int)((1-e)*(CH-1)); F v = CRK[cy*CW+cx]; ck = v > 0 && v <= G[13] ? 1 : 0; }
                for (int k = 0; k < 3; k++) { F tint = k == 0 ? .93f : k == 1 ? .985f : .97f; o[k] = o[k]*tint*(1-fr)+ev[k]*fr; o[k] += rim*(k == 0 ? .25f : .5f); if (ck) o[k] = o[k]*.35f+.95f; } }
            F *A = ACC+3*(y*W+x); A[0] += o[0]; A[1] += o[1]; A[2] += o[2]; ZB[y*W+x] = t/L;
        } }
        for (int s = 0; s < NSH; s++) {                                            // pieces of glass
            const F *S = SHD+16*s; F X[3], Y[3], Z[3]; int bad = 0; for (int k = 0; k < 3; k++) { F e[3] = {S[3*k]-CP[0], S[3*k+1]-CP[1], S[3*k+2]-CP[2]}; Z[k] = e[0]*CF[0]+e[1]*CF[1]+e[2]*CF[2]; if (Z[k] < .15f) { bad = 1; break; } X[k] = PX+FO*(e[0]*CR[0]+e[1]*CR[1]+e[2]*CR[2])/Z[k]-jx; Y[k] = PY-FO*(e[0]*CU[0]+e[1]*CU[1]+e[2]*CU[2])/Z[k]-jy; } if (bad) continue;
            F ar = (X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]); if (fabsf(ar) < .5f) continue; int a = (int)fmaxf(y0, fminf(Y[0], fminf(Y[1], Y[2]))), e = (int)fminf(y1-1, fmaxf(Y[0], fmaxf(Y[1], Y[2]))+1), l = (int)fmaxf(0, fminf(X[0], fminf(X[1], X[2]))), m = (int)fminf(W-1, fmaxf(X[0], fmaxf(X[1], X[2]))+1);
            F mx = (S[0]+S[3]+S[6])/3-CP[0], my = (S[1]+S[4]+S[7])/3-CP[1], mz = (S[2]+S[5]+S[8])/3-CP[2], ml = 1/sqrtf(mx*mx+my*my+mz*mz), d[3] = {mx*ml, my*ml, mz*ml}, nd = d[0]*S[9]+d[1]*S[10]+d[2]*S[11], R[3] = {d[0]-2*nd*S[9], d[1]-2*nd*S[10], d[2]-2*nd*S[11]}, ev[3]; studio(R, ev); F fr = .12f+.7f*powf(1-fabsf(nd), 3);
            F side[3]; for (int k = 0; k < 3; k++) { int j = (k+1)%3; side[k] = fabsf(ar)/(sqrtf((X[j]-X[k])*(X[j]-X[k])+(Y[j]-Y[k])*(Y[j]-Y[k]))+1e-3f); }
            for (int y = a; y <= e; y++) for (int x = l; x <= m; x++) { F fx = x+.5f, fy = y+.5f, w0 = ((X[1]-fx)*(Y[2]-fy)-(X[2]-fx)*(Y[1]-fy))/ar, w1 = ((X[2]-fx)*(Y[0]-fy)-(X[0]-fx)*(Y[2]-fy))/ar, w2 = 1-w0-w1; if (w0 < 0 || w1 < 0 || w2 < 0) continue; F z = 1/(w0/Z[0]+w1/Z[1]+w2/Z[2]); if (z > ZB[y*W+x]) continue; F ed = fminf(w2*side[0], fminf(w0*side[1], w1*side[2])), rim = smooth(3.f, .8f, ed); F *A = ACC+3*(y*W+x); (void)tick; for (int k = 0; k < 3; k++) A[k] += S[12]*(ev[k]*fr*.8f+(k == 0 ? .10f : .16f)+rim*.7f*(k == 0 ? .8f : 1)); }
        }
    }
    free(V);
}
void glass(const F *g, int n, const F *crk, int cw, int ch, const F *sh, int ns) { NPA = n; for (int i = 0; i < n; i++) memcpy(PANES[i], g+16*i, 64); CRK = crk; CW = cw; CH = ch; SHD = sh; NSH = ns; }
void out(F *o, F k) { for (int i = 0; i < 3*W*H; i++) o[i] = ACC[i]*k; }
