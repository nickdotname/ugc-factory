/* Rubber bands (closed tubes) over a still picture, with real shadows. Points: x right, y away, z up, the desk is z = 0.
   geo: how far each picture point is, so what stands on the desk hides them; sun and shade: the same still with and without its sun. */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z){ v3 a = {x, y, z}; return a; } static inline v3 add(v3 a, v3 b){ return V(a.x+b.x, a.y+b.y, a.z+b.z); } static inline v3 sub(v3 a, v3 b){ return V(a.x-b.x, a.y-b.y, a.z-b.z); } static inline v3 mul(v3 a, float k){ return V(a.x*k, a.y*k, a.z*k); } static inline v3 had(v3 a, v3 b){ return V(a.x*b.x, a.y*b.y, a.z*b.z); }
static inline float dot(v3 a, v3 b){ return a.x*b.x+a.y*b.y+a.z*b.z; } static inline v3 crs(v3 a, v3 b){ return V(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); } static inline v3 nrm(v3 a){ return mul(a, 1/sqrtf(dot(a, a)+1e-20f)); } static inline float cl(float x, float a, float b){ return x < a ? a : x > b ? b : x; }
/* a ray against a rounded rod a-b; the distance or -1 */
static inline float rod(v3 o, v3 d, v3 a, v3 b, float r, v3 *n){
    v3 ba = sub(b, a), oa = sub(o, a); float bb = dot(ba, ba), bd = dot(ba, d), bo = dot(ba, oa), dq = dot(d, oa), oo = dot(oa, oa), A = bb - bd*bd, B = bb*dq - bo*bd, C = bb*oo - bo*bo - r*r*bb, h = B*B - A*C; float t = -1, y = 0;
    if (h >= 0 && A > 1e-9f) { t = (-B - sqrtf(h))/A; y = bo + t*bd; if (y > 0 && y < bb) { v3 p = add(oa, mul(d, t)); *n = mul(sub(p, mul(ba, y/bb)), 1/r); return t; } }
    v3 oc = (h >= 0 && A > 1e-9f ? y <= 0 : 1) ? oa : sub(o, b); float q = dot(d, oc), c = dot(oc, oc) - r*r; h = q*q - c; if (h < 0) return -1; t = -q - sqrtf(h); *n = mul(add(oc, mul(d, t)), 1/r); return t;
}
#define SM 1500
static float *sm = 0;
static inline float lit(v3 p, const float *S, float bias, float blur, int k0){ v3 r = V(S[0],S[1],S[2]), u = V(S[3],S[4],S[5]), l = V(S[6],S[7],S[8]); float x = (dot(p, r)-S[9])*S[11], y = (dot(p, u)-S[10])*S[11], z = dot(p, l) + bias; static const float D[12][2] = {{-.33f,-.94f},{.45f,-.82f},{-.90f,-.33f},{-.10f,-.38f},{.52f,-.22f},{.96f,.10f},{-.50f,.18f},{.12f,.28f},{-.86f,.48f},{-.28f,.80f},{.40f,.72f},{.74f,.55f}}; float s = 0; (void)k0; for (int k = 0; k < 12; k++) { int i = (int)(x + D[k][0]*blur), j = (int)(y + D[k][1]*blur); if (i < 0 || j < 0 || i >= SM || j >= SM || sm[j*SM+i] < z) s += 1; } return s/12; }
/* cam: eye 3, right 3, up 3, ahead 3, half height at distance 1. sun: right 3, up 3, to it 3, corner 2, px a unit. cup: x y r height. L: sun colour 3, sky 3.
   P: bands x nodes x 3 at the start and at the end of the shutter; col: rgb, thickness, glow, glitter per band */
void bands(const float *cam, const float *sun, const float *cup, const float *L, int W, int H, int nb, int nn, const float *P0, const float *P1, const float *col, const float *geo, const float *A, const float *B, float *out){
    v3 E = V(cam[0],cam[1],cam[2]), R = V(cam[3],cam[4],cam[5]), U = V(cam[6],cam[7],cam[8]), F = V(cam[9],cam[10],cam[11]), l = V(sun[6],sun[7],sun[8]); float hh = cam[12], asp = (float)W/H; const int SS = 3, N = SS*SS;
    if (!sm) sm = malloc(sizeof(float)*SM*SM); for (int i = 0; i < SM*SM; i++) sm[i] = -1e9f;
    float *occ = calloc(W*H, sizeof(float)), *tint = calloc(W*H*3, sizeof(float));
    #define NODE(P, b, i) V((P)[((b)*nn+(i))*3], (P)[((b)*nn+(i))*3+1], (P)[((b)*nn+(i))*3+2])
    v3 sr = V(sun[0],sun[1],sun[2]), su = V(sun[3],sun[4],sun[5]);
    for (int b = 0; b < nb; b++) for (int i = 0; i < nn; i++) { v3 a = mul(add(NODE(P0,b,i), NODE(P1,b,i)), .5f), c = mul(add(NODE(P0,b,(i+1)%nn), NODE(P1,b,(i+1)%nn)), .5f); float r = col[b*6+3], q = sun[11], x0 = (dot(a,sr)-sun[9])*q, y0 = (dot(a,su)-sun[10])*q, x1 = (dot(c,sr)-sun[9])*q, y1 = (dot(c,su)-sun[10])*q, z0 = dot(a,l), z1 = dot(c,l), rr = r*q, dx = x1-x0, dy = y1-y0, dd = dx*dx+dy*dy+1e-6f;
        for (int y = (int)(fminf(y0,y1)-rr); y <= (int)(fmaxf(y0,y1)+rr)+1; y++) for (int x = (int)(fminf(x0,x1)-rr); x <= (int)(fmaxf(x0,x1)+rr)+1; x++) { if (x < 0 || y < 0 || x >= SM || y >= SM) continue; float t = cl(((x-x0)*dx+(y-y0)*dy)/dd, 0, 1), ex = x-x0-t*dx, ey = y-y0-t*dy, e = ex*ex+ey*ey; if (e > rr*rr) continue; float z = z0 + t*(z1-z0) + sqrtf(rr*rr-e)/q; float *s = sm + y*SM + x; if (z > *s) *s = z; }
        /* what it takes from the light of the room, close by */
        v3 m = mul(add(a, c), .5f); float gz = 0; float len = sqrtf(dot(sub(c,a), sub(c,a))); if (m.z - gz > 1.6f) continue; float sg = .13f + .62f*(m.z-gz), am = len/(sg*2.5066f)*.55f*(r/.09f)*.16f/(.13f + 1.1f*(m.z-gz)); v3 g = sub(V(m.x, m.y, 0), E); float d = dot(g, F), px = (dot(g,R)/d/(hh*asp)*.5f+.5f)*W, py = (.5f-dot(g,U)/d/hh*.5f)*H, s1 = sg/d/hh*.5f*H, s2 = s1*.766f; int kx = (int)(s1*2.6f)+1, ky = (int)(s2*2.6f)+1;
        for (int y = (int)py-ky; y <= (int)py+ky; y++) for (int x = (int)px-kx; x <= (int)px+kx; x++) { if (x < 0 || y < 0 || x >= W || y >= H) continue; float ex = (x-px)/s1, ey = (y-py)/s2, e = am*expf(-.5f*(ex*ex+ey*ey)); int k = y*W+x; occ[k] += e; tint[k*3] += e*col[b*6]; tint[k*3+1] += e*col[b*6+1]; tint[k*3+2] += e*col[b*6+2]; } }
    int nr = nb*nn; int *bx = malloc(sizeof(int)*4*nr); int *cnt = calloc(H+1, sizeof(int));
    for (int k = 0; k < nr; k++) { int b = k/nn, i = k%nn, j = (i+1)%nn; float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; for (int e = 0; e < 4; e++) { v3 p = e == 0 ? NODE(P0,b,i) : e == 1 ? NODE(P1,b,i) : e == 2 ? NODE(P0,b,j) : NODE(P1,b,j); v3 g = sub(p, E); float d = dot(g,F), px = (dot(g,R)/d/(hh*asp)*.5f+.5f)*W, py = (.5f-dot(g,U)/d/hh*.5f)*H, rr = col[b*6+3]/d/hh*.5f*H + 1.5f; x0 = fminf(x0, px-rr); x1 = fmaxf(x1, px+rr); y0 = fminf(y0, py-rr); y1 = fmaxf(y1, py+rr); } bx[k*4] = (int)cl(x0,0,W-1); bx[k*4+1] = (int)cl(x1,0,W-1); bx[k*4+2] = (int)cl(y0,0,H); bx[k*4+3] = (int)cl(y1,-1,H-1); }
    #pragma omp parallel
    { float *zb = malloc(sizeof(float)*W*N), *nb_ = malloc(sizeof(float)*W*N*3); int *id = malloc(sizeof(int)*W*N);
    #pragma omp for schedule(dynamic, 8)
    for (int y = 0; y < H; y++) {
        for (int i = 0; i < W*N; i++) { zb[i] = 1e9f; id[i] = -1; }
        for (int k = 0; k < nr; k++) if (bx[k*4+2] <= y && y <= bx[k*4+3]) { int b = k/nn, i = k%nn, j = (i+1)%nn; v3 a0 = NODE(P0,b,i), a1 = NODE(P1,b,i), c0 = NODE(P0,b,j), c1 = NODE(P1,b,j); for (int x = bx[k*4]; x <= bx[k*4+1]; x++) for (int s = 0; s < N; s++) { static const int wh[9] = {4,0,7,2,5,8,1,6,3}; float t = (wh[s]+.5f)/N, u = ((x+(s%SS+.5f)/SS)/W*2-1)*hh*asp, v = (1-(y+(s/SS+.5f)/SS)/H*2)*hh; v3 d = nrm(add(F, add(mul(R,u), mul(U,v)))), n; float q = rod(E, d, add(a0, mul(sub(a1,a0),t)), add(c0, mul(sub(c1,c0),t)), col[b*6+3], &n); if (q > 0 && q < zb[x*N+s]) { v3 ta = sub(c0, NODE(P0,b,(i+nn-1)%nn)), tb = sub(NODE(P0,b,(j+1)%nn), a0), pt = sub(add(E, mul(d,q)), a0), ab = sub(c0,a0); float w = cl(dot(pt,ab)/(dot(ab,ab)+1e-9f), 0, 1); v3 T = nrm(add(mul(nrm(ta),1-w), mul(nrm(tb),w))); n = nrm(sub(n, mul(T, dot(n,T))));          /* the rods' joints do not show: the way it runs is blended along it */
            zb[x*N+s] = q; id[x*N+s] = b; float *z = nb_ + (x*N+s)*3; z[0] = n.x; z[1] = n.y; z[2] = n.z; } } }
        for (int x = 0; x < W; x++) { int k = y*W+x; float g = geo[k], u = ((x+.5f)/W*2-1)*hh*asp, v = (1-(y+.5f)/H*2)*hh; v3 d = nrm(add(F, add(mul(R,u), mul(U,v)))), p = add(E, mul(d, g)); float s = lit(p, sun, .05f, 5, 0), o = 1 - (1-expf(-occ[k]))*(p.z < .25f ? 1 : fmaxf(0, 1-(p.z-.25f)*3)); v3 bg; float w = occ[k] > 1e-5f ? 1/occ[k] : 0; float *q = &bg.x; for (int e = 0; e < 3; e++) { float t = .30f*tint[k*3+e]*w; q[e] = B[k*3+e] + (A[k*3+e]-B[k*3+e])*(s + (1-s)*.16f*t*3); q[e] *= o + (1-o)*t; }
            v3 C = V(0,0,0); 
            for (int e = 0; e < N; e++) { int b = id[x*N+e]; if (b < 0) { C = add(C, bg); continue; } const float *c = col+b*6; float uu = ((x+(e%SS+.5f)/SS)/W*2-1)*hh*asp, vv = (1-(y+(e/SS+.5f)/SS)/H*2)*hh; v3 dd = nrm(add(F, add(mul(R,uu), mul(U,vv)))), n = V(nb_[(x*N+e)*3],nb_[(x*N+e)*3+1],nb_[(x*N+e)*3+2]), h = add(E, mul(dd, zb[x*N+e])), al = V(c[0],c[1],c[2]);
                if (h.z > cup[3]-.05f || (h.y > cup[1] && (h.x-cup[0])*(h.x-cup[0]) < cup[2]*cup[2]*.95f)) { if (zb[x*N+e] > g + .06f) { C = add(C, bg); continue; } } else { float ox = E.x-cup[0], oy = E.y-cup[1], a = dd.x*dd.x+dd.y*dd.y, bb = ox*dd.x+oy*dd.y, D = bb*bb-a*(ox*ox+oy*oy-cup[2]*cup[2]); if (D > 0) { float t = (-bb-sqrtf(D))/a, z = E.z+t*dd.z, t2 = (cup[3]-E.z)/dd.z, qx = E.x+t2*dd.x-cup[0], qy = E.y+t2*dd.y-cup[1]; if ((z > 0 && z < cup[3] && t < zb[x*N+e]) || (qx*qx+qy*qy < cup[2]*cup[2] && t2 < zb[x*N+e])) { C = add(C, bg); continue; } } }
                float sh = lit(add(h, mul(n, .035f)), sun, .075f, 4.5f, e); { float ox = h.x-cup[0], oy = h.y-cup[1], a = l.x*l.x+l.y*l.y, bb = ox*l.x+oy*l.y, cc = ox*ox+oy*oy-cup[2]*cup[2], D = bb*bb-a*cc; if (D > 0 && cc > -.2f) { float t = (-bb+sqrtf(D))/a; float t0 = (-bb-sqrtf(D))/a; if (t0 > .02f && h.z + t0*l.z < cup[3]) sh = 0; (void)t; } }
                float nl = dot(n,l), nv = fmaxf(0,-dot(n,dd)), low = cl(.45f + h.z*3.2f, 0, 1)*(1-.5f*fmaxf(0,-n.z)*cl(1.2f-h.z,0,1)); v3 sk = V(L[3],L[4],L[5]), sn = V(L[0],L[1],L[2]);
                v3 dif = add(mul(sk, (.62f+.38f*n.z)*low), mul(sn, sh*fmaxf(0, nl*.82f+.18f))), deep = V(powf(al.x,1.35f),powf(al.y,1.35f),powf(al.z,1.35f)); dif = add(dif, mul(sn, .20f*fmaxf(0,-n.z)*cl(1.4f-h.z,0,1)*(.4f+.6f*sh)));
                v3 r = add(had(al, dif), mul(had(deep, sn), (.20f+.42f*(1-nv)*(1-nv))*(.35f+.65f*sh)*(1+c[4]))); v3 hv = nrm(sub(l,dd)); float sp = powf(fmaxf(0,dot(n,hv)), 60)*sh; v3 rf = sub(dd, mul(n, 2*dot(dd,n))); float fr = .035f+.5f*powf(1-nv,4), wn = cl((dot(rf, nrm(V(-.55f,.35f,.76f)))-.80f)*9, 0, 1); r = add(r, mul(sn, sp*.55f)); r = add(r, mul(sk, fr*(.5f+.5f*rf.z)*low + wn*.16f*low));
                if (c[5] > 0) { unsigned a = (unsigned)((int)(h.x*61+500)*73856093 ^ (int)(h.y*61+500)*19349663 ^ (int)(h.z*61+500)*83492791); a ^= a >> 13; a *= 1274126177u; a ^= a >> 16; if ((a & 1023) < 60*c[5]) r = add(r, mul(sn, .8f*(.3f+.7f*sh))); }
                C = add(C, r); }
            float *q2 = out+k*3; q2[0] = C.x/N; q2[1] = C.y/N; q2[2] = C.z/N; }
    } free(zb); free(nb_); free(id); }
    free(occ); free(tint); free(bx); free(cnt);
}
