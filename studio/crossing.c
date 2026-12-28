/* Cars at one crossing under four rules (crossing.py). Lengths in metres, times in seconds. Every car looks along its own way for the first
   thing in it and drives no faster than it can stop for; the rule only says who may cross the line. */
#include <math.h>
#include <string.h>
#define DT 0.05
#define DS 0.25
#define HL 2.25
#define BR 4.5
enum { RING, LIGHTS, STOP4, NONE };
/* PX PY VL: [12][np] the ways (arm * 3 + turn; turn 0 left, 1 straight, 2 right) and the speed allowed on them; line, clear: s of the line and of
   being out of the way; conf[12][12]; ring0, ring1: s where a way is on the ring, ang0: angle it joins at. out: [steps][n] s of every car. */
int run(int rule, int np, const double *PX, const double *PY, const double *VL, const double *line, const double *clear, const int *conf,
        const double *ring0, const double *ring1, int n, const int *way, const double *start, const double *lag, int steps, float *out, float *done, float *sig, double green)
{
    double s[128], v[128], stopped[128]; int in[128]; double wait[128];
    for (int i = 0; i < n; i++) { s[i] = start[i]; v[i] = 0; in[i] = 0; stopped[i] = -1; done[i] = -1; wait[i] = 0; }
#define X(i, q) PX[way[i] * np + (int)((q) / DS)]
#define Y(i, q) PY[way[i] * np + (int)((q) / DS)]
    for (int k = 0; k < steps; k++) {
        double t = k * DT, C = 2 * (green + 3.0), ph = fmod(t, C); int side = ph >= C / 2; double q = side ? ph - C / 2 : ph; int col = q < green ? 2 : q < green + 2.0 ? 1 : 0;   /* 2 green, 1 amber */
        sig[k] = side * 3 + col; double end = np * DS - 1;
        double cx[128][3], cy[128][3];
        for (int i = 0; i < n; i++) for (int m = 0; m < 3; m++) { double u = s[i] + (m - 1) * 1.5; if (u < 0) u = 0; cx[i][m] = X(i, u); cy[i][m] = Y(i, u); }
        double ns[128], nv[128];
        for (int i = 0; i < n; i++) {
            ns[i] = s[i]; nv[i] = v[i]; if (s[i] >= end - 24) { if (done[i] < 0) done[i] = t; ns[i] = s[i] + v[i] * DT; if (ns[i] > end - 1) ns[i] = end - 1; continue; }
            int w = way[i], arm = w / 3, turn = w % 3; double L = line[w], gap = 60;
            /* what is in the way */
            for (double a = HL + .1; a < 24; a += .5) {
                double u = s[i] + a; if (u > end) break; double x = X(i, u), y = Y(i, u); int hit = 0;
                for (int j = 0; j < n && !hit; j++) {
                    if (j == i || s[j] >= end - 2) continue; if (fabs(cx[j][1] - x) > 5 || fabs(cy[j][1] - y) > 5) continue;
                    for (int m = 0; m < 3; m++) { double dx = cx[j][m] - x, dy = cy[j][m] - y; if (dx * dx + dy * dy < 1.65 * 1.65) hit = 1; }
                }
                if (hit) { gap = a - HL - .9; break; }
            }
            /* may it cross the line? */
            double d = L - s[i] - HL;
            if (!in[i] && d > -1.0 && t > lag[i]) {
                int go = 0, busy = 0;
                if (v[i] < .25 && d < 1.6) { if (stopped[i] < 0) stopped[i] = t; }
                if (d < v[i] * v[i] / (2 * BR) + 3.0) {
                    for (int j = 0; j < n; j++) if (in[j] && conf[w * 12 + way[j]] && s[j] < clear[way[j]]) busy = 1;
                    if (rule == NONE) go = !busy;
                    else if (rule == LIGHTS) {
                        int mine = (arm % 2) == side; go = mine && (col == 2 || (col == 1 && (d < v[i] * v[i] / 9.0 || (turn == 0 && d < 1.6)))) && !busy;
                        if (go && turn == 0) for (int j = 0; j < n; j++) { int a = way[j] / 3; if (a == (arm + 2) % 4 && way[j] % 3 != 0 && s[j] < clear[way[j]] && s[j] > line[way[j]] - (col == 2 ? 26 : 5) && (col == 2 || v[j] > 2)) {
                            int held = 0; for (int m = 0; m < n; m++) if (way[m] / 3 == a && way[m] % 3 == 0 && !in[m] && s[m] > s[j] && s[m] < line[way[m]]) held = 1;   /* stuck behind somebody who waits to turn too */
                            if (!held) go = 0; } }
                    } else if (rule == STOP4) {
                        go = stopped[i] >= 0 && t - stopped[i] > .45 && !busy;
                        for (int j = 0; j < n && go; j++) if (j != i && !in[j] && stopped[j] >= 0 && stopped[j] < stopped[i] && conf[w * 12 + way[j]]) go = 0;
                    } else {
                        go = 1; double r0 = ring0[w], ex = X(i, r0), ey = Y(i, r0), A = atan2(ey, ex);
                        for (int j = 0; j < n && go; j++) {
                            if (!in[j] || way[j] / 3 == arm) continue; int o = way[j]; if (s[j] > ring1[o]) continue;
                            double p = s[j] < ring0[o] ? ring0[o] : s[j]; double b = atan2(Y(j, p), X(j, p)), g = fmod(A - b + 4 * M_PI, 2 * M_PI); if (g > M_PI * 1.86) g = 0;
                            double left = (ring1[o] - p) / hypot(ex, ey);              /* how much further round it goes: gone before my door? */
                            double Rr = hypot(ex, ey), me = (r0 - s[i]) / (v[i] > 3.2 ? v[i] : 3.2), it = g * Rr / 6.4, slow = g * Rr / (v[j] > 1 ? v[j] : 1) + (s[j] < ring0[o] ? 1.5 : 0);
                            if (left > g - .25 && it < me + 1.0 && !(g > 0 && slow < me - 1.2)) go = 0;
                        }
                    }
                }
                if (go) in[i] = 1; else if (d < gap) gap = d;
            }
            if (t <= lag[i]) gap = 0;
            double vm = VL[w * np + (int)(s[i] / DS)], sf = gap > .15 ? sqrt(2 * BR * .75 * (gap - .1)) : 0; if (sf < vm) vm = sf; double dv = vm - v[i]; if (dv > 3.0 * DT) dv = 3.0 * DT; if (dv < -9 * DT) dv = -9 * DT;
            nv[i] = v[i] + dv; if (nv[i] < 0) nv[i] = 0; ns[i] = s[i] + nv[i] * DT;
        }
        for (int i = 0; i < n; i++) { s[i] = ns[i]; v[i] = nv[i]; out[k * n + i] = s[i]; }
    }
    return 0;
}
