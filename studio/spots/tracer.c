/* One ray tracer for both senses (studio/spots, sonic.dancer's `spots`):
   bake(): how much of every lamp group reaches every vertex of a set, straight and off the other walls (RGB, linear);
   rir():  what a listener at a point hears of a loudspeaker: energy in octave bands, per ear, over time, with walls that
           absorb, scatter and let a little through (transmission), so a closed door or a concrete floor sounds like one.
   Built by studio/spots/rays.py with the runner's own cc. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif
#define NB 8
typedef struct { float x, y, z; } V;
static inline V v3(float x, float y, float z) { V r = {x, y, z}; return r; }
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float k) { return v3(a.x * k, a.y * k, a.z * k); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline V norm(V a) { float l = sqrtf(dot(a, a)); return l > 0 ? mul(a, 1 / l) : a; }
typedef struct { uint64_t s; } R;
static inline float rnd(R *r) { r->s ^= r->s << 13; r->s ^= r->s >> 7; r->s ^= r->s << 17; return (float)((r->s >> 40) / 16777216.0); }

typedef struct { float lo[3], hi[3]; int left, n; } Node;          /* n > 0: a leaf holding n triangles from `left` */
typedef struct { V a, e1, e2, ng; } Tri;
typedef struct { int nt; Tri *t; int *id; Node *nd; int nn; } Bvh;
static float *C_; static Tri *T_; static int ax_;
static int cmp(const void *a, const void *b) { float d = C_[3 * *(const int *)a + ax_] - C_[3 * *(const int *)b + ax_]; return d < 0 ? -1 : d > 0; }
static void bounds(Bvh *b, Node *n, int s, int c) {
    for (int k = 0; k < 3; k++) { n->lo[k] = 1e30f; n->hi[k] = -1e30f; }
    for (int i = s; i < s + c; i++) { Tri *t = &T_[b->id[i]]; V p[3] = {t->a, add(t->a, t->e1), add(t->a, t->e2)};
        for (int j = 0; j < 3; j++) { float *q = (float *)&p[j]; for (int k = 0; k < 3; k++) { if (q[k] < n->lo[k]) n->lo[k] = q[k]; if (q[k] > n->hi[k]) n->hi[k] = q[k]; } } }
}
static void split(Bvh *b, int me, int s, int c) {
    Node *n = &b->nd[me]; bounds(b, n, s, c);
    if (c <= 4) { n->left = s; n->n = c; return; }
    float clo[3] = {1e30f, 1e30f, 1e30f}, chi[3] = {-1e30f, -1e30f, -1e30f};
    for (int i = s; i < s + c; i++) for (int k = 0; k < 3; k++) { float q = C_[3 * b->id[i] + k]; if (q < clo[k]) clo[k] = q; if (q > chi[k]) chi[k] = q; }
    int best = -1, cut = 0; float bc = 1e30f;                       /* binned surface-area heuristic */
    for (int k = 0; k < 3; k++) { float w = chi[k] - clo[k]; if (w < 1e-6f) continue;
        int cnt[16] = {0}; float lo[16][3], hi[16][3]; for (int q = 0; q < 16; q++) for (int j = 0; j < 3; j++) { lo[q][j] = 1e30f; hi[q][j] = -1e30f; }
        for (int i = s; i < s + c; i++) { int t = b->id[i]; int q = (int)((C_[3 * t + k] - clo[k]) / w * 15.999f); cnt[q]++; V p[3] = {T_[t].a, add(T_[t].a, T_[t].e1), add(T_[t].a, T_[t].e2)};
            for (int j = 0; j < 3; j++) { float *z = (float *)&p[j]; for (int m = 0; m < 3; m++) { if (z[m] < lo[q][m]) lo[q][m] = z[m]; if (z[m] > hi[q][m]) hi[q][m] = z[m]; } } }
        float ra[16]; int rn[16]; float l[3] = {1e30f, 1e30f, 1e30f}, h[3] = {-1e30f, -1e30f, -1e30f}; int m = 0;
        for (int q = 15; q > 0; q--) { m += cnt[q]; for (int j = 0; j < 3; j++) { if (lo[q][j] < l[j]) l[j] = lo[q][j]; if (hi[q][j] > h[j]) h[j] = hi[q][j]; } float dx = h[0] - l[0], dy = h[1] - l[1], dz = h[2] - l[2]; rn[q] = m; ra[q] = m ? dx * dy + dy * dz + dz * dx : 0; }
        for (int j = 0; j < 3; j++) { l[j] = 1e30f; h[j] = -1e30f; } m = 0;
        for (int q = 0; q < 15; q++) { m += cnt[q]; for (int j = 0; j < 3; j++) { if (lo[q][j] < l[j]) l[j] = lo[q][j]; if (hi[q][j] > h[j]) h[j] = hi[q][j]; } if (!m || !rn[q + 1]) continue; float dx = h[0] - l[0], dy = h[1] - l[1], dz = h[2] - l[2]; float cost = (dx * dy + dy * dz + dz * dx) * m + ra[q + 1] * rn[q + 1]; if (cost < bc) { bc = cost; best = k; cut = q; } }
    }
    int mid;
    if (best < 0) mid = s + c / 2;
    else { float w = chi[best] - clo[best]; int i = s, j = s + c - 1; while (i <= j) { int q = (int)((C_[3 * b->id[i] + best] - clo[best]) / w * 15.999f); if (q <= cut) i++; else { int t = b->id[i]; b->id[i] = b->id[j]; b->id[j] = t; j--; } } mid = i; }
    if (mid == s || mid == s + c) { ax_ = 0; qsort(b->id + s, c, sizeof(int), cmp); mid = s + c / 2; }
    int l = b->nn; b->nn += 2; b->nd[me].left = l; b->nd[me].n = 0; split(b, l, s, mid - s); split(b, l + 1, mid, s + c - mid);
}
static Bvh *build(const float *P, const int *I, int nt) {
    Bvh *b = calloc(1, sizeof(Bvh)); b->nt = nt; b->t = malloc(sizeof(Tri) * nt); b->id = malloc(sizeof(int) * nt); b->nd = malloc(sizeof(Node) * (2 * nt + 2)); C_ = malloc(sizeof(float) * 3 * nt); T_ = b->t;
    for (int i = 0; i < nt; i++) { const float *p = P + 3 * I[3 * i], *q = P + 3 * I[3 * i + 1], *r = P + 3 * I[3 * i + 2]; V a = v3(p[0], p[1], p[2]); Tri *t = &b->t[i]; t->a = a; t->e1 = sub(v3(q[0], q[1], q[2]), a); t->e2 = sub(v3(r[0], r[1], r[2]), a); t->ng = norm(cross(t->e1, t->e2)); b->id[i] = i; for (int k = 0; k < 3; k++) C_[3 * i + k] = (p[k] + q[k] + r[k]) / 3; }
    b->nn = 1; split(b, 0, 0, nt); free(C_); return b;
}
static void drop(Bvh *b) { free(b->t); free(b->id); free(b->nd); free(b); }
static inline int box(const Node *n, V o, V iv, float tm) {
    float a = (n->lo[0] - o.x) * iv.x, b = (n->hi[0] - o.x) * iv.x, t0 = fminf(a, b), t1 = fmaxf(a, b);
    a = (n->lo[1] - o.y) * iv.y; b = (n->hi[1] - o.y) * iv.y; t0 = fmaxf(t0, fminf(a, b)); t1 = fminf(t1, fmaxf(a, b));
    a = (n->lo[2] - o.z) * iv.z; b = (n->hi[2] - o.z) * iv.z; t0 = fmaxf(t0, fminf(a, b)); t1 = fminf(t1, fmaxf(a, b));
    return t1 >= fmaxf(t0, 0) && t0 < tm;
}
static inline int hit1(const Tri *t, V o, V d, float *tm, float *u, float *v) {
    V p = cross(d, t->e2); float det = dot(t->e1, p); if (fabsf(det) < 1e-12f) return 0; float inv = 1 / det; V s = sub(o, t->a); float a = dot(s, p) * inv; if (a < 0 || a > 1) return 0;
    V q = cross(s, t->e1); float c = dot(d, q) * inv; if (c < 0 || a + c > 1) return 0; float z = dot(t->e2, q) * inv; if (z < 1e-4f || z >= *tm) return 0; *tm = z; *u = a; *v = c; return 1;
}
static int trace(const Bvh *b, V o, V d, float *tm, float *u, float *v, int any) {
    V iv = v3(1 / (fabsf(d.x) < 1e-9f ? 1e-9f : d.x), 1 / (fabsf(d.y) < 1e-9f ? 1e-9f : d.y), 1 / (fabsf(d.z) < 1e-9f ? 1e-9f : d.z)); int st[64], sp = 0, got = -1; st[sp++] = 0;
    while (sp) { const Node *n = &b->nd[st[--sp]]; if (!box(n, o, iv, *tm)) continue;
        if (n->n) { for (int i = 0; i < n->n; i++) if (hit1(&b->t[b->id[n->left + i]], o, d, tm, u, v)) { got = b->id[n->left + i]; if (any) return got; } }
        else { const float *dd = &d.x; int k = 0; const Node *l = &b->nd[n->left]; float m = 0; for (int q = 0; q < 3; q++) { float w = fabsf((l[0].lo[q] + l[0].hi[q]) - (l[1].lo[q] + l[1].hi[q])); if (w > m) { m = w; k = q; } } int nearl = ((l[0].lo[k] + l[0].hi[k]) < (l[1].lo[k] + l[1].hi[k])) == (dd[k] > 0); st[sp++] = n->left + (nearl ? 1 : 0); st[sp++] = n->left + (nearl ? 0 : 1); } }
    return got;
}
static void frame(V n, V *a, V *b) { *a = fabsf(n.x) > .6f ? norm(cross(n, v3(0, 1, 0))) : norm(cross(n, v3(1, 0, 0))); *b = cross(n, *a); }

/* E: emitters, 14 floats each: group, kind (0 rect one-sided, 1 rect two-sided, 2 ball, 3 a spot: ball radius and the cosine of its edge in u, where it points in v), centre xyz, u xyz (half edge; ball: radius), v xyz, r g b
   out: nv x ng x 3 */
void bake(int nv, const float *P, const float *N, const float *A, int nt, const int *I, int ne, const float *E, int ng, int nd, int ni, int bounces, float *out) {
    Bvh *b = build(P, I, nt); int G = ng * 3; memset(out, 0, sizeof(float) * nv * G);
    #pragma omp parallel for schedule(dynamic, 512)
    for (int i = 0; i < nv; i++) { R r = {(uint64_t)i * 0x9E3779B97F4A7C15ull + 88172645463325252ull}; for (int q = 0; q < 4; q++) rnd(&r); V n = v3(N[3 * i], N[3 * i + 1], N[3 * i + 2]), p = add(v3(P[3 * i], P[3 * i + 1], P[3 * i + 2]), mul(n, 2e-3f)); float *o = out + (size_t)i * G;
        for (int e = 0; e < ne; e++) { const float *q = E + 14 * e; int g = (int)q[0], kd = (int)q[1]; V c = v3(q[2], q[3], q[4]), u = v3(q[5], q[6], q[7]), w = v3(q[8], q[9], q[10]); V ln = kd < 2 ? norm(cross(u, w)) : n; if (kd == 3) ln = norm(w); float area = kd < 2 ? 4 * sqrtf(dot(cross(u, w), cross(u, w))) : 3.14159f * u.x * u.x; float far2 = dot(sub(c, p), sub(c, p));
            int m = far2 > 100 * area ? (nd + 3) / 4 : nd; int s = (int)ceilf(sqrtf((float)m)); m = s * s; float sum = 0;
            for (int k = 0; k < m; k++) { float x = ((k % s) + rnd(&r)) / s * 2 - 1, y = ((k / s) + rnd(&r)) / s * 2 - 1; V t;
                if (kd < 2) t = add(c, add(mul(u, x), mul(w, y))); else { V z = norm(sub(p, c)), a1, b1; frame(z, &a1, &b1); float rr = sqrtf((x + 1) / 2) * u.x, th = 3.14159f * y; t = add(c, add(mul(a1, rr * cosf(th)), mul(b1, rr * sinf(th)))); }
                V d = sub(t, p); float L2 = dot(d, d), L = sqrtf(L2); d = mul(d, 1 / L); float c1 = dot(n, d); if (c1 <= 0) continue; float c2 = kd == 2 ? 1 : -dot(ln, d); if (kd == 3) { float z = (c2 - u.y) / (1 - u.y); if (z <= 0) continue; c2 = z > .35f ? 1 : z / .35f; } if (kd == 1) c2 = fabsf(c2); if (c2 <= 0) continue;
                float tm = L - (kd >= 2 ? u.x : 0) - 1e-2f, a_, b_; if (tm > 0 && trace(b, p, d, &tm, &a_, &b_, 1) >= 0) continue; sum += c1 * c2 / (L2 + .01f); }
            sum *= area / m / 3.14159f; for (int k = 0; k < 3; k++) o[3 * g + k] += sum * q[11 + k]; } }
    if (bounces) { float *cur = malloc(sizeof(float) * (size_t)nv * G), *nxt = malloc(sizeof(float) * (size_t)nv * G); memcpy(cur, out, sizeof(float) * (size_t)nv * G);
        for (int bo = 0; bo < bounces; bo++) {
            #pragma omp parallel for schedule(dynamic, 256)
            for (int i = 0; i < nv; i++) { R r = {(uint64_t)i * 0xD1342543DE82EF95ull + 1234567ull + bo}; for (int q = 0; q < 4; q++) rnd(&r); V n = v3(N[3 * i], N[3 * i + 1], N[3 * i + 2]), p = add(v3(P[3 * i], P[3 * i + 1], P[3 * i + 2]), mul(n, 2e-3f)), a, c; frame(n, &a, &c); float *o = nxt + (size_t)i * G; memset(o, 0, sizeof(float) * G); int s = (int)sqrtf((float)ni); int m = s * s;
                for (int k = 0; k < m; k++) { float x = ((k % s) + rnd(&r)) / s, th = 6.28318f * ((k / s) + rnd(&r)) / s, rr = sqrtf(x); V d = add(mul(n, sqrtf(1 - x)), add(mul(a, rr * cosf(th)), mul(c, rr * sinf(th)))); float tm = 1e9f, u, w; int t = trace(b, p, d, &tm, &u, &w, 0); if (t < 0 || dot(b->t[t].ng, d) > 0) continue;
                    const int *q = I + 3 * t; float k0 = 1 - u - w; for (int g = 0; g < G; g++) { float e = 0; e += k0 * cur[(size_t)q[0] * G + g] * A[3 * q[0] + g % 3]; e += u * cur[(size_t)q[1] * G + g] * A[3 * q[1] + g % 3]; e += w * cur[(size_t)q[2] * G + g] * A[3 * q[2] + g % 3]; o[g] += e; } }
                for (int g = 0; g < G; g++) o[g] /= m; }
            /* smooth the bounced light over neighbours on the same surface */
            for (int it = 0; it < 2; it++) { float *sm = calloc((size_t)nv * G, sizeof(float)); float *ct = calloc(nv, sizeof(float));
                for (int t = 0; t < nt; t++) for (int e = 0; e < 3; e++) { int x = I[3 * t + e], y = I[3 * t + (e + 1) % 3]; ct[x]++; ct[y]++; for (int g = 0; g < G; g++) { sm[(size_t)x * G + g] += nxt[(size_t)y * G + g]; sm[(size_t)y * G + g] += nxt[(size_t)x * G + g]; } }
                for (int i = 0; i < nv; i++) if (ct[i]) for (int g = 0; g < G; g++) nxt[(size_t)i * G + g] = .35f * nxt[(size_t)i * G + g] + .65f * sm[(size_t)i * G + g] / ct[i]; free(sm); free(ct); }
            for (size_t i = 0; i < (size_t)nv * G; i++) out[i] += nxt[i]; float *t = cur; cur = nxt; nxt = t; }
        free(cur); free(nxt); }
    drop(b);
}

/* What reaches point L from source S in a straight line through whatever is in the way: per band energy factor. */
static void through(const Bvh *b, const float *TR, V o, V to, float *w) {
    for (int k = 0; k < NB; k++) w[k] = 1; V d = sub(to, o); float L = sqrtf(dot(d, d)); d = mul(d, 1 / L); float done = 0;
    for (int h = 0; h < 24; h++) { float tm = L - done - 1e-3f, u, v; if (tm <= 1e-3f) return; int t = trace(b, add(o, mul(d, done)), d, &tm, &u, &v, 0); if (t < 0) return; done += tm + 1e-3f; for (int k = 0; k < NB; k++) w[k] *= TR[NB * t + k]; }
}
/* the share of energy a sound from direction d leaves in each ear, by band: a head's shadow */
static inline void ears(V d, V right, const float *shade, int k, float *l, float *r) { float s = dot(d, right); float a = shade[k]; *r = (1 + a * s); *l = (1 - a * s); }
/* absorption AB, transmission TR, scatter SC per triangle; ns sources with position, aim (unit) and directivity per band (0 every way, 1 a cardioid, more = narrower);
   hist: ns x 2 x NB x nt_ (time bins of dt seconds from emission), diff: straight-line factors ns x NB */
void rir(int nv, const float *P, int nt, const int *I, const float *AB, const float *TR, const float *SC, const float *air, const float *shade,
         int nl, const float *Lp, const float *Lr, int ns, const float *S, const float *DR, int rays, int maxb, float dt, int nb, float *hist, float *direct) {
    Bvh *b = build(P, I, nt); const float c = 343.f; memset(hist, 0, sizeof(float) * (size_t)nl * ns * 2 * NB * nb);
    #pragma omp parallel for schedule(dynamic, 1)
    for (int l = 0; l < nl; l++) { V o = v3(Lp[3 * l], Lp[3 * l + 1], Lp[3 * l + 2]), rt = v3(Lr[3 * l], Lr[3 * l + 1], Lr[3 * l + 2]); float *H = hist + (size_t)l * ns * 2 * NB * nb;
        for (int s = 0; s < ns; s++) { V sp = v3(S[6 * s], S[6 * s + 1], S[6 * s + 2]), am = v3(S[6 * s + 3], S[6 * s + 4], S[6 * s + 5]); float w[NB]; through(b, TR, o, sp, w); V d = norm(sub(o, sp)); float co = dot(d, am); for (int k = 0; k < NB; k++) { float g = powf(fmaxf(1e-4f, (1 + co) / 2), DR[NB * s + k]); direct[((size_t)l * ns + s) * NB + k] = w[k] * g * g; } }
        R r = {77777ull * 2654435761ull + 99991ull}; for (int q = 0; q < 8; q++) rnd(&r);                     /* the same rays at every point: the tail glides, it does not flutter */
        for (int i = 0; i < rays; i++) { float z = 1 - 2 * (i + .5f) / rays, ph = 2.399963f * i, q = sqrtf(1 - z * z); V d = v3(q * cosf(ph), z, q * sinf(ph)), p = o; float e[NB], len = 0; float el[NB], er[NB];
            for (int k = 0; k < NB; k++) { ears(d, rt, shade, k, &el[k], &er[k]); e[k] = 1.f / rays; }
            for (int h = 0; h < maxb; h++) { float tm = 1e9f, u, v; int t = trace(b, p, d, &tm, &u, &v, 0); if (t < 0) break; len += tm; if (len > dt * nb * c) break; p = add(p, mul(d, tm)); V n = b->t[t].ng; if (dot(n, d) > 0) n = mul(n, -1); float tr = 0, ab = 0; for (int k = 0; k < NB; k++) { tr += TR[NB * t + k]; ab += AB[NB * t + k]; } tr /= NB; ab /= NB;
                float pt = tr <= 0 ? 0 : tr > .5f ? .9f : .12f;
                if (rnd(&r) < pt) { for (int k = 0; k < NB; k++) e[k] *= TR[NB * t + k] / pt; p = add(p, mul(d, 2e-3f)); continue; }
                for (int k = 0; k < NB; k++) e[k] *= fmaxf(0, 1 - AB[NB * t + k] - TR[NB * t + k]) / (1 - pt); p = add(p, mul(n, 1e-3f));
                for (int s = 0; s < ns; s++) { V sp = v3(S[6 * s], S[6 * s + 1], S[6 * s + 2]), am = v3(S[6 * s + 3], S[6 * s + 4], S[6 * s + 5]); V x = sub(sp, p); float L2 = dot(x, x), L = sqrtf(L2); x = mul(x, 1 / L); float cn = dot(n, x); if (cn <= 0) continue; float w[NB]; through(b, TR, p, sp, w); int bin = (int)((len + L) / c / dt); if (bin >= nb) continue; float co = -dot(x, am);
                    for (int k = 0; k < NB; k++) { float g = DR[NB * s + k] > 0 ? powf(fmaxf(1e-4f, (1 + co) / 2), DR[NB * s + k]) : 1; float f = e[k] * w[k] * 4 * cn / (L2 + 1.f) * g * g * expf(-air[k] * (len + L)); H[((size_t)(s * 2) * NB + k) * nb + bin] += f * el[k]; H[((size_t)(s * 2 + 1) * NB + k) * nb + bin] += f * er[k]; } }
                float mx = 0; for (int k = 0; k < NB; k++) if (e[k] > mx) mx = e[k]; if (mx * rays < 1e-6f) break;
                if (rnd(&r) < SC[t]) { V a, w; frame(n, &a, &w); float x = rnd(&r), th = 6.28318f * rnd(&r), rr = sqrtf(x); d = add(mul(n, sqrtf(1 - x)), add(mul(a, rr * cosf(th)), mul(w, rr * sinf(th)))); } else d = sub(d, mul(n, 2 * dot(d, n))); } } }
    drop(b);
}
