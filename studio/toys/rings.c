/* Rings in a small tank of water, with pegs to land on. Each ring is a stiff hoop: weight in water, drag felt all round it (more when it moves
   flat on), hits on pegs, walls and the other rings. A press of the button is a jet from the floor. Nothing is steered: the renderer
   tries presses until one story comes out by itself. Units: a ring's radius is 1. x right, y up, z towards us, floor y = 0. */
#include <math.h>
#include <string.h>
#include <stdlib.h>
typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z){ v3 a = {x, y, z}; return a; } static inline v3 add(v3 a, v3 b){ return V(a.x+b.x, a.y+b.y, a.z+b.z); } static inline v3 sub(v3 a, v3 b){ return V(a.x-b.x, a.y-b.y, a.z-b.z); } static inline v3 mul(v3 a, float k){ return V(a.x*k, a.y*k, a.z*k); }
static inline float dot(v3 a, v3 b){ return a.x*b.x+a.y*b.y+a.z*b.z; } static inline v3 crs(v3 a, v3 b){ return V(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); } static inline v3 nrm(v3 a){ return mul(a, 1/sqrtf(dot(a, a)+1e-20f)); }
#define NS 20
/* par: 0 half width, 1 half depth, 2 height, 3 ring thickness (radius), 4 peg thickness (radius), 5 weight in water, 6 drag flat on, 7 drag edge on, 8 stiffness, 9 damping, 10 swirl
   pegs: x z height each. jets: time, x, lean, strength, how long, each. st: per ring place 3, normal 3, speed 3, turn 3. out: per frame per ring place 3 normal 3 */
void run(const float *par, int np, const float *pegs, int nj, const float *jets, int n, float *st, int frames, int ns_, int f0, float *out, unsigned seed){
    float W = par[0], D = par[1], Ht = par[2], rm = par[3], rp = par[4], g = par[5], kn = par[6], kt = par[7], K = par[8], C = par[9], sw = par[10], dt = 1.0f/30/ns_; float cs[NS], sn[NS]; for (int i = 0; i < NS; i++) { cs[i] = cosf(6.2831853f*i/NS); sn[i] = sinf(6.2831853f*i/NS); }
    float ph = (seed % 1000)*.0063f;
    for (int f = 0; f < frames; f++) {
        for (int q = 0; q < ns_; q++) { float t = (f0 + f + (float)q/ns_)/30;
            float js[16], jx[16], jl[16]; for (int k = 0; k < nj; k++) { const float *J = jets + 5*k; float u = t - J[0]; js[k] = u < 0 ? 0 : J[3]*(u < .06f ? u/.06f : expf(-(u-.06f)/J[4])); jx[k] = J[1]; jl[k] = J[2]; }
            v3 F[24], T[24];
            for (int r = 0; r < n; r++) { float *s = st + 12*r; v3 c = V(s[0],s[1],s[2]), m = V(s[3],s[4],s[5]), v = V(s[6],s[7],s[8]), w = V(s[9],s[10],s[11]); v3 a = nrm(fabsf(m.y) < .9f ? crs(m, V(0,1,0)) : crs(m, V(1,0,0))), b = crs(m, a); v3 Fs = V(0, -g, 0), Ts = V(0,0,0);
                for (int i = 0; i < NS; i++) { v3 e = add(mul(a, cs[i]), mul(b, sn[i])), p = add(c, e), vp = add(v, crs(w, e)); v3 u = V(sw*sinf(p.y*.9f + t*.7f + ph), sw*.6f*sinf(p.x*.8f - t*.5f + ph*2), sw*.5f*cosf(p.x*.7f + p.y*.6f + t*.6f));
                    for (int k = 0; k < nj; k++) if (js[k] > .01f) { float y = fmaxf(0, p.y), x0 = jx[k] + jl[k]*y, sg = .55f + .16f*y, dx = (p.x - x0)/sg, up = js[k]*expf(-.5f*dx*dx)*(1.0f/(1+.10f*y))*(y > Ht-1.6f ? fmaxf(0, (Ht-y)/1.6f) : 1); u.y += up; u.x += up*jl[k] + js[k]*.25f*(y > Ht-2.5f ? (dx > 0 ? 1 : -1)*(1-expf(-dx*dx)) : -.35f*dx*expf(-.5f*dx*dx)); u.y -= js[k]*.16f*(1-expf(-.12f*dx*dx)); u.z += up*.10f*sinf(k*2.4f + ph); }
                    v3 rl = sub(u, vp); float nl = dot(rl, m); v3 fn = mul(m, nl*kn), ft = mul(sub(rl, mul(m, nl)), kt); v3 fo = mul(add(fn, ft), 1.0f/NS);
                    /* what it touches */
                    #define PUSH(nx, pen) { v3 nn = nx; float vn = dot(vp, nn); float k_ = K*(pen) - C*vn; if (k_ > 0) { v3 tv = sub(vp, mul(nn, vn)); fo = add(fo, add(mul(nn, k_), mul(tv, -.10f*C))); } }
                    if (p.y < rm) PUSH(V(0,1,0), rm-p.y) if (p.y > Ht-rm) PUSH(V(0,-1,0), p.y-Ht+rm) if (p.x < -W+rm) PUSH(V(1,0,0), -W+rm-p.x) if (p.x > W-rm) PUSH(V(-1,0,0), p.x-W+rm) if (p.z < -D+rm) PUSH(V(0,0,1), -D+rm-p.z) if (p.z > D-rm) PUSH(V(0,0,-1), p.z-D+rm)
                    for (int k = 0; k < np; k++) { const float *G = pegs + 3*k; float y = p.y < 0 ? 0 : p.y > G[2] ? G[2] : p.y; v3 d = V(p.x-G[0], p.y-y, p.z-G[1]); float l2 = dot(d, d), R = rm+rp; if (l2 < R*R) { float l = sqrtf(l2)+1e-6f; PUSH(mul(d, 1/l), R-l) } }
                    for (int o = 0; o < n; o++) if (o != r) { float *S = st + 12*o; v3 d = V(p.x-S[0], p.y-S[1], p.z-S[2]); if (dot(d, d) > 2.0f) continue; v3 M = V(S[3],S[4],S[5]); float hh = dot(d, M); v3 fl = sub(d, mul(M, hh)); float l = sqrtf(dot(fl, fl))+1e-6f; v3 cp = mul(fl, 1/l), df = sub(d, cp); float q2 = dot(df, df); if (q2 < 4*rm*rm) { float z = sqrtf(q2)+1e-6f; v3 vo = add(V(S[6],S[7],S[8]), crs(V(S[9],S[10],S[11]), cp)); v3 nn = mul(df, 1/z); float vn = dot(sub(vp, vo), nn), k_ = (K*(2*rm-z) - C*vn)*.5f; if (k_ > 0) fo = add(fo, mul(nn, k_)); } }
                    Fs = add(Fs, fo); Ts = add(Ts, crs(e, fo)); }
                F[r] = Fs; T[r] = Ts; }
            for (int r = 0; r < n; r++) { float *s = st + 12*r; v3 m = V(s[3],s[4],s[5]); for (int k = 0; k < 3; k++) { s[6+k] += (&F[r].x)[k]*dt; s[k] += s[6+k]*dt; s[9+k] += (&T[r].x)[k]*2*dt; } v3 w = V(s[9],s[10],s[11]); w = sub(w, mul(m, dot(w, m)*.02f)); float l = sqrtf(dot(w, w)); if (l > 14) w = mul(w, 14/l); s[9] = w.x; s[10] = w.y; s[11] = w.z; m = nrm(add(m, mul(crs(w, m), dt))); s[3] = m.x; s[4] = m.y; s[5] = m.z; }
        }
        for (int r = 0; r < n; r++) memcpy(out + (f*n+r)*6, st + 12*r, 24);
    }
}
