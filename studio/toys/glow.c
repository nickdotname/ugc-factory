/* The rings (soft see-through plastic in lit water) and the bubbles, drawn over a still picture of the toy. Same camera as plate.py.
   out: rgba, colour already times alpha; add: light to add (bubbles). Units: a ring's radius; x right, y up, z towards us. */
#include <math.h>
#include <string.h>
typedef unsigned int u32; typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z){ v3 a = {x, y, z}; return a; } static inline v3 add(v3 a, v3 b){ return V(a.x+b.x, a.y+b.y, a.z+b.z); } static inline v3 sub(v3 a, v3 b){ return V(a.x-b.x, a.y-b.y, a.z-b.z); } static inline v3 mul(v3 a, float k){ return V(a.x*k, a.y*k, a.z*k); } static inline v3 had(v3 a, v3 b){ return V(a.x*b.x, a.y*b.y, a.z*b.z); }
static inline float dot(v3 a, v3 b){ return a.x*b.x+a.y*b.y+a.z*b.z; } static inline v3 nrm(v3 a){ return mul(a, 1/sqrtf(dot(a, a)+1e-20f)); } static inline float cl(float x, float a, float b){ return x < a ? a : x > b ? b : x; } static inline v3 lerp(v3 a, v3 b, float t){ return add(mul(a, 1-t), mul(b, t)); }
static inline float hoop(v3 p, v3 c, v3 m, float r){ v3 d = sub(p, c); float h = dot(d, m); v3 f = sub(d, mul(m, h)); float q = sqrtf(dot(f, f)) - 1; return sqrtf(q*q + h*h) - r; }
static inline float caust(float x, float y, float t){ float a = sinf(x*1.9f + 1.3f*sinf(y*1.1f + t*.9f) + t*.7f), b = sinf(y*2.3f + 1.5f*sinf(x*1.3f - t*.8f) - t*.6f), c = sinf((x+y)*1.5f + 1.2f*sinf((x-y)*1.2f + t)); float s = 1 - fabsf(a+b+c)*.45f; return s > 0 ? s*s : 0; }
/* R: per ring place 3, normal 3, then how far both go in the frame 6, colour 3. pegs: x z height. bub: x y z r, speed up */
void rings(const float *cam, int W, int H, int x0, int y0, int x1, int y1, int aa, int n, const float *R, int np, const float *pegs, float rm, float rp, float t, float shut, const float *lt, float *out, float *cau){
    float ex = cam[0], ey = cam[1], ez = cam[2], hh = cam[3]; /* hh: half the picture's height at z = 0 */ v3 E = V(ex, ey, ez), Lb = nrm(V(-.50f, .62f, -.60f)), Lf = nrm(V(-.62f, .52f, .59f)); v3 warm = V(lt[0], lt[1], lt[2]), cool = V(lt[3], lt[4], lt[5]), water = V(lt[6], lt[7], lt[8]);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) {
        float *O = out + ((y-y0)*(x1-x0) + x-x0)*4; float A = 0; v3 C = V(0,0,0); int hits = 0, n1 = aa*aa; u32 s = (x*374761393u + y*668265263u)|1; s ^= s >> 13; s *= 1274126177u; float j0 = ((s >> 8)&0xffff)/65536.0f;
        for (int k = 0; k < n1; k++) { static const int wh[9] = {4, 0, 7, 2, 5, 8, 1, 6, 3}; float tm = shut*((aa == 3 ? wh[k] : k) + j0)/n1; float px = ex + ((x + (k%aa+.5f)/aa)/W*2-1)*hh*W/H, py = ey - ((y + (k/aa+.5f)/aa)/H*2-1)*hh; v3 d = nrm(sub(V(px, py, 0), E)); float best = 1e9f; int bi = -1; v3 bc, bm;
            for (int r = 0; r < n; r++) { const float *q = R + 15*r; v3 c = V(q[0]+q[6]*tm, q[1]+q[7]*tm, q[2]+q[8]*tm); v3 o = sub(E, c); float b = dot(o, d), D = b*b - dot(o, o) + (1+rm)*(1+rm); if (D <= 0) continue; float sq = sqrtf(D), a = -b - sq, z = -b + sq; if (a > best) continue; v3 m = nrm(V(q[3]+q[9]*tm, q[4]+q[10]*tm, q[5]+q[11]*tm)); for (int e = 0; e < 40 && a < z; e++) { float g = hoop(add(E, mul(d, a)), c, m, rm); if (g < .003f) { if (a < best) { best = a; bi = r; bc = c; bm = m; } break; } a += g*.96f; } }
            if (bi < 0) continue; v3 p = add(E, mul(d, best)); int hid = 0;
            for (int g = 0; g < np; g++) { const float *G = pegs + 3*g; float dx = d.x, dz = d.z, ox = E.x-G[0], oz = E.z-G[1], a = dx*dx+dz*dz, b = ox*dx+oz*dz, c = ox*ox+oz*oz-rp*rp, D = b*b-a*c; if (D <= 0) continue; float z = (-b - sqrtf(D))/a; float yy = E.y + d.y*z; if (z < best && yy < G[2] + sqrtf(fmaxf(0, 1 - (px-G[0])*(px-G[0])/(rp*rp)))*rp) hid = 1; }
            if (hid) continue; hits++;
            const float *q = R + 15*bi; v3 col = V(q[12], q[13], q[14]); v3 dd = sub(p, bc); float h = dot(dd, bm); v3 f = sub(dd, mul(bm, h)); v3 nn = nrm(sub(dd, nrm(f)));
            /* what is close by takes the light away */
            float ao = 1; for (int e = 1; e <= 3; e++) { v3 u = add(p, mul(nn, .11f*e)); float g = cl(u.y, 0, 1); for (int r = 0; r < n; r++) { const float *q2 = R + 15*r; v3 c2 = V(q2[0], q2[1], q2[2]); v3 w = sub(u, c2); if (dot(w, w) > 2.6f) continue; g = fminf(g, hoop(u, c2, V(q2[3], q2[4], q2[5]), rm)); } for (int r = 0; r < np; r++) { const float *G = pegs + 3*r; if (u.y < G[2]+rp) g = fminf(g, hypotf(u.x-G[0], u.z-G[1]) - rp); } ao -= fmaxf(0, .11f*e - g)*(1.7f/e); } ao = cl(ao, .18f, 1);
            float nb = dot(nn, Lb), nf = dot(nn, Lf), ndv = fmaxf(0, -dot(nn, d)), cs = caust(p.x - p.y*.3f, p.y*.8f + p.z, t);
            v3 deep = V(col.x*col.x, col.y*col.y, col.z*col.z); float th = ndv; /* the thick middle is deeper, the thin rim lets the light through */
            v3 c = add(had(col, add(mul(warm, (.62f*cl(nf*.75f+.25f, 0, 1) + .16f*cs)*ao), mul(cool, (.40f + .25f*nn.y)*ao))), had(lerp(col, deep, .55f*th), mul(warm, (.42f*cl(nb*.6f+.4f, 0, 1) + .30f*(1-th)*(1-th))*(.35f+.65f*ao)*(1 + .9f*cs))));
            v3 hv = nrm(sub(Lf, d)); float sp = powf(fmaxf(0, dot(nn, hv)), 70)*1.1f; v3 rf = sub(d, mul(nn, 2*dot(d, nn))); float fr = .03f + .5f*powf(1-ndv, 4); float wnd = cl((rf.y + .1f)*1.2f, 0, 1); c = add(c, mul(warm, sp*ao)); c = add(c, mul(cool, fr*wnd*ao*.8f));
            float fog = cl(.10f - p.z*.09f, 0, .3f); c = lerp(c, water, fog); C = add(C, c); A += 1; }
        O[0] = C.x/n1; O[1] = C.y/n1; O[2] = C.z/n1; O[3] = A/n1;
        float px = ex + ((x+.5f)/W*2-1)*hh*W/H, py = ey - ((y+.5f)/H*2-1)*hh; cau[(y-y0)*(x1-x0) + x-x0] = caust(px - py*.3f, py*.8f, t);
    }
}
void bubbles(const float *cam, int W, int H, int x0, int y0, int x1, int y1, int n, const float *b, float *add_, float *dark){
    float ex = cam[0], ey = cam[1], ez = cam[2], hh = cam[3];
    for (int k = 0; k < n; k++) { const float *q = b + 5*k; float s = ez/(ez-q[2]), px = ((q[0]-ex)*s/(hh*W/H)*.5f+.5f)*W, py = (.5f-(q[1]-ey)*s/hh*.5f)*H, r = q[3]*s/hh*.5f*H, st = q[4]/hh*.5f*H; int a = (int)(px-r-2), z = (int)(px+r+2), u = (int)(py-r-2-st), v = (int)(py+r+2+st); if (a < x0) a = x0; if (z >= x1) z = x1-1; if (u < y0) u = y0; if (v >= y1) v = y1-1;
        for (int y = u; y <= v; y++) for (int x = a; x <= z; x++) { float dx = (x+.5f-px)/r, e = (y+.5f-py), dy = (fabsf(e) <= st ? 0 : e - copysignf(st, e))/r, d2 = dx*dx+dy*dy; float ed = cl((1-sqrtf(d2))*r+.5f, 0, 1); if (ed <= 0) continue; float nz = sqrtf(fmaxf(0, 1-d2)), rim = powf(1-nz, 2.2f); float hl = expf(-((dx+.42f)*(dx+.42f)+(dy+.45f)*(dy+.45f))*22), lo = expf(-((dx-.40f)*(dx-.40f)+(dy-.48f)*(dy-.48f))*9); float f = 1/(1+st/r*1.2f); int i = (y-y0)*(x1-x0)+x-x0; add_[i] += ed*(rim*.55f + hl*1.1f*f + lo*.35f + .03f); dark[i] *= 1 - ed*.35f*rim*(dy < 0 ? 1 : .5f); } }
}
