/* Marbles (discs) on a carved board standing up a little: weight along the board, rolling, hits on the wood (a distance map), on each other, on the
   bucket and on the sluice. Units: 100 px; y down. */
#include <math.h>
#include <string.h>
#include <stdlib.h>
typedef struct { const float *D; int w, h; float q; } M;
static inline float at(const M *m, float x, float y, float *gx, float *gy){ float u = x*m->q-.5f, v = y*m->q-.5f; int i = (int)floorf(u), j = (int)floorf(v); if (i < 0) i = 0; if (j < 0) j = 0; if (i > m->w-2) i = m->w-2; if (j > m->h-2) j = m->h-2; float a = u-i, b = v-j; const float *d = m->D + j*m->w + i; float d0 = d[0], d1 = d[1], d2 = d[m->w], d3 = d[m->w+1]; *gx = ((d1-d0)*(1-b)+(d3-d2)*b)*m->q; *gy = ((d2-d0)*(1-a)+(d3-d1)*a)*m->q; return (d0*(1-a)+d1*a)*(1-b) + (d2*(1-a)+d3*a)*b; }
/* st: x y vx vy spin turn. par: g, bounce on wood, bounce on glass, rolling loss, r. box: bucket x, top, width, height, its fall now, its speed; the bin's floor: left end, right end, y, how far open, how quickly. */
static void hit(float *s, float nx, float ny, float pen, float wvx, float wvy, float e, float r, float mu){ s[0] += nx*pen; s[1] += ny*pen; float rx = s[2]-wvx, ry = s[3]-wvy, vn = rx*nx+ry*ny; if (vn < 0) { float k = -(1 + (vn < -.6f ? e : 0))*vn; s[2] += k*nx; s[3] += k*ny; } float tx = -ny, ty = nx, vt = (s[2]-wvx)*tx+(s[3]-wvy)*ty - s[4]*r, dv = vt*.2857f; if (dv > mu) dv = mu; if (dv < -mu) dv = -mu; s[2] -= dv*tx; s[3] -= dv*ty; s[4] += dv*2.5f/r; }
static void rod(float *s, float x0, float y0, float x1, float y1, float th, float wvy, float e, float r, float mu){ float dx = x1-x0, dy = y1-y0, t = ((s[0]-x0)*dx+(s[1]-y0)*dy)/(dx*dx+dy*dy); t = t < 0 ? 0 : t > 1 ? 1 : t; float ex = s[0]-x0-t*dx, ey = s[1]-y0-t*dy, l = sqrtf(ex*ex+ey*ey)+1e-6f; if (l < r+th) hit(s, ex/l, ey/l, r+th-l, 0, wvy, e, r, mu); }
void step(int n, float *S, const float *D, int w, int h, float q, const float *par, const float *box, int sub, float dt){
    M m = {D, w, h, q}; float g = par[0], e1 = par[1], e2 = par[2], loss = par[3], r = par[4]; float cs = 2*r; int gw = (int)(11/cs)+2, gh = (int)(24/cs)+2; int *hd = malloc(sizeof(int)*gw*gh), *nx = malloc(sizeof(int)*(n+1)); dt /= sub;
    for (int k = 0; k < sub; k++) {
        float by = box[1] + box[4] + box[5]*dt*k, bx = box[0], hw = box[2]/2, bh = box[3];
        for (int i = 0; i < gw*gh; i++) hd[i] = -1;
        for (int i = 0; i < n; i++) { float *s = S+6*i; s[3] += g*dt; float v = sqrtf(s[2]*s[2]+s[3]*s[3])+1e-6f, f = loss*dt; f = v > f ? 1-f/v : 0; s[2] *= f; s[3] *= f; if (v > 16) { s[2] *= 16/v; s[3] *= 16/v; } s[0] += s[2]*dt; s[1] += s[3]*dt; s[5] += s[4]*dt; int a = (int)(s[0]/cs), b = (int)(s[1]/cs); a = a < 0 ? 0 : a >= gw ? gw-1 : a; b = b < 0 ? 0 : b >= gh ? gh-1 : b; nx[i] = hd[b*gw+a]; hd[b*gw+a] = i; }
        for (int it = 0; it < 3; it++) for (int i = 0; i < n; i++) { float *s = S+6*i; int a = (int)(s[0]/cs), b = (int)(s[1]/cs);
            for (int bb = b-1; bb <= b+1; bb++) for (int aa = a-1; aa <= a+1; aa++) if (aa >= 0 && bb >= 0 && aa < gw && bb < gh) for (int o = hd[bb*gw+aa]; o >= 0; o = nx[o]) if (o > i) { float *t = S+6*o, dx = t[0]-s[0], dy = t[1]-s[1], d2 = dx*dx+dy*dy; if (d2 >= 4*r*r || d2 < 1e-9f) continue; float l = sqrtf(d2), ux = dx/l, uy = dy/l, p = (2*r-l)*.5f; s[0] -= ux*p; s[1] -= uy*p; t[0] += ux*p; t[1] += uy*p; float vn = (t[2]-s[2])*ux+(t[3]-s[3])*uy; if (vn < 0) { float j = -(1 + (vn < -.8f ? e2 : 0))*vn*.5f; s[2] -= j*ux; s[3] -= j*uy; t[2] += j*ux; t[3] += j*uy; } }
            float gx, gy, d = s[1] < 19.0f ? at(&m, s[0], s[1], &gx, &gy) : 9; if (d < r) { float l = sqrtf(gx*gx+gy*gy)+1e-6f; hit(s, gx/l, gy/l, r-d, 0, 0, e1, r, .05f); }
            if (s[0] < 7.4f && s[1] > box[8]-1 && s[1] < box[8]+2) { float len = (box[7]-box[6])/6, c = cosf(box[9]), sn = sinf(box[9]); for (int e = 0; e < 6; e++) { float hx = box[6]+e*len, t = (s[0]-hx)*c + (s[1]-box[8])*sn; if (s[0] < hx-.5f || s[0] > hx+len+.5f) continue; rod(s, hx, box[8]+.05f, hx+len*.98f*c, box[8]+.05f+len*.98f*sn, .06f, t > 0 && t < len ? box[10]*t*c : 0, .1f, r, .02f); } }       /* the floor: six slats that let go together */
            if (s[0] > 8.0f && s[1] > 8.6f && s[1] < 15) { float vy = box[5]; rod(s, bx-hw, by, bx-hw, by+bh, .05f, vy, .1f, r, .02f); rod(s, bx+hw, by, bx+hw, by+bh, .05f, vy, .1f, r, .02f); rod(s, bx-hw, by+bh, bx+hw, by+bh, .05f, vy, .1f, r, .02f); } }
    }
    free(hd); free(nx);
}
