#!/usr/bin/env python3
"""Satisfying dishes, simulated and lit like a studio shot (digital.petri.dish, style `satisfy`).

    python studio/satisfy_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/satisfy_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

Dylan's reference (2026-12-02): an @artvids reel, "A visual representation of the healing power of time": a round dish
of white foam turning under a fixed comb bar; a spoon scoops out a blob and, turn by turn, the bar sweeps the material
back until the grooves are perfect again. Everything here is a heightfield (the material's height at every point of the
dish), simulated, then lit: normals from the heights, a soft key light from the top left with real cast shadows (a
march toward the light over the heights), ambient occlusion in the grooves, a little sheen and a grain texture that
turns with the dish. Top-down, black background, the dish filling the width.

Scenes (knob `scene`, the bank key for captions/satisfy-<scene>.txt and keywords):
  groove    the reference. The dish turns under a bar through its centre (one turn = 8 or 16 beats). Ahead of the bar
            the material it scrapes off piles up (a ridge at the angle of repose that grows and shrinks with what it
            carries); behind it the bar's teeth leave concentric grooves. A disturbance lands on a beat (knob `disturb`):
            scoop (a spoon digs out a blob and drops it as a clump further round), swirl (a steel stylus drags a spiral
            trench, pushing berms up either side), pour (a spoon pours a stream of grains, the dish turning under it).
            Each pass of the bar fills what is missing back to the comb's profile, less what settles (SETTLE of the
            dent is left each pass, less when few passes remain, so it heals over several turns, never in one, and is
            under 4 % a pass before the end), and knocks what is too high into its
            pile. Loose material slumps to its angle of repose. The clip is a whole number of turns and the spoon or
            stylus is entering at both ends, so the end is frame 0 again (a seamless loop).
  ferro     ferrofluid in a white dish over a magnet: a mirror-black pool; on the beat the spikes stand up in their
            hexagonal lattice, ride the bass and follow the magnet round, then lie back down to a perfect mirror.
  sisyphus  a steel ball in a sand table (the Sisyphus table): the sand is raked in a fine spiral; the ball draws a
            rose, one petal on every beat (two on fast songs), each petal out to the rim and back to the centre, and
            ends on the finished flower. The last frames fade into frame 0.
Knobs: scene, material (groove/sisyphus: foam, sand, pink, black), dish (ferro: white, steel, blush), bar (groove: comb, tines), disturb
(groove), line (the optional neutral top line, from campaigns/petri_dish/satisfy_lines.txt: top 2 : none 1), opener.
No words but that line and the credit; nothing asks anything.

2026-12-19, the progress device (groove; knobs `progress` counter 5 : none 1 and `length` short 2 : long 1): a question
top-centre and a measured counter under the dish from frame one, no opener and no top line, the repair spread in a
straight line over the clip, an end on the finished dish held HOLD seconds and no loop fade. `none` is everything above,
unchanged. See the constants under LINES_FILE and docs/brain/styles.md.
"""
import json, math, os, random, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import linebank
from numba import njit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
S = 1080                       # the dish square (rendered at full resolution), its centre on the frame at (540, CY)
CY = 900
RM = 486.0                     # the material's radius in px; the dish's wall and rim go out to RD
RD = 528.0
NR, NT = 512, 3072             # the polar grid the material lives on (in the dish's own frame): ~0.95 px a ring, 3072 columns
DR = RM / NR; DT = 2 * np.pi / NT
LEVEL = 30.0                   # how deep the material is, in px (heights are in px, so the slopes are true)
SETTLE = 0.55                  # the share of a dent a pass of the bar leaves (the fill settles): 0.55 ** 5 = 5 % after five passes
REPOSE = 1.05                  # tan of the angle loose material slumps to
LOOP = 9                       # the last frames cross-fade into frame 0 (a safety: groove's end already is frame 0)
LINES_FILE = os.path.join(REPO, 'campaigns', 'petri_dish', 'satisfy_lines.txt')
# 2026-12-19, the progress device (groove; knob `progress`: counter 5 : none 1, `none` is the old seamless loop, kept as
# the control). The reference standard measured from the niche's top reels: a question top-centre and a large counter
# bottom-centre from frame one that never leave, a static top-down camera, no cuts, and an end on the finished state,
# held. The question comes from QUESTIONS_FILE (never the same line inside 60 days while the bank allows:
# studio/linebank.py); the counter is measured from the heights every frame (Groove.deficit), never animated by hand.
QUESTIONS_FILE = os.path.join(REPO, 'campaigns', 'petri_dish', 'progress_questions.txt')
HOLD = 2.0                     # the completion hold: the dish stands still, finished, for the last 2 s
SLOW = 0.8                     # the turn eases to a stop over this long before the hold
LENGTHS = {'short': (12.0, 14.0), 'long': (35.0, 45.0)}    # knob `length` (short 2 : long 1): the proven band, and a long completion arc
DISH_K = 0.9                   # with the device the dish is drawn at 90%, so question, dish, counter and credit all sit in y 250-1500

SCENES = ['groove', 'ferro', 'sisyphus']
SCENE_ODDS = [5, 2, 2]         # the reference first
MATERIALS = {                  # albedo (linear-ish 0..1), grain: height noise in px, foam: bubble noise in px, sheen, sparkle, sss, dish colour
    'foam':  dict(alb=(0.93, 0.925, 0.90), grain=0.22, foam=0.45, sheen=0.10, spark=0.0, sss=(0.10, 0.085, 0.07), dish=(0.62, 0.63, 0.66)),
    'sand':  dict(alb=(0.80, 0.60, 0.39), grain=0.55, foam=0.0, sheen=0.03, spark=0.15, sss=(0.05, 0.025, 0.0), dish=(0.90, 0.89, 0.87)),
    'pink':  dict(alb=(0.96, 0.66, 0.72), grain=0.45, foam=0.25, sheen=0.05, spark=0.05, sss=(0.10, 0.03, 0.04), dish=(0.92, 0.91, 0.90)),
    'black': dict(alb=(0.12, 0.12, 0.125), grain=0.5, foam=0.0, sheen=0.16, spark=1.0, sss=(0.0, 0.0, 0.0), dish=(0.30, 0.30, 0.32)),
    # 2026-12-14 audit: the coloured sands carry the page (sand 12,603 / pink 8,077 median for a scoop, foam 3,551, black
    # 2,335), so four more sands, the same grain and light: only the colour is new.
    'azure': dict(alb=(0.30, 0.56, 0.86), grain=0.5, foam=0.0, sheen=0.04, spark=0.12, sss=(0.01, 0.03, 0.07), dish=(0.91, 0.91, 0.90)),
    'mint':  dict(alb=(0.56, 0.84, 0.70), grain=0.5, foam=0.0, sheen=0.04, spark=0.10, sss=(0.02, 0.06, 0.04), dish=(0.92, 0.91, 0.90)),
    'lilac': dict(alb=(0.74, 0.62, 0.90), grain=0.5, foam=0.0, sheen=0.04, spark=0.10, sss=(0.05, 0.03, 0.08), dish=(0.92, 0.91, 0.91)),
    'clay':  dict(alb=(0.80, 0.42, 0.28), grain=0.55, foam=0.0, sheen=0.03, spark=0.12, sss=(0.07, 0.02, 0.0), dish=(0.90, 0.88, 0.85)),
}
# 2026-12-21 (network review): the page's best post did 28,629 and every breakout was this scene, but the last ~50 differ
# only in colour. Four LAYERED materials: a second colour under the top coat (`under`), so the grooves are drawn in it
# and whatever digs into the dish shows it, and the wound visibly changes colour as it heals.
MATERIALS.update({
    'lava':   dict(alb=(0.13, 0.12, 0.125), under=(1.0, 0.36, 0.07), grain=0.5, foam=0.0, sheen=0.08, spark=0.3, sss=(0.05, 0.01, 0.0), dish=(0.30, 0.29, 0.30)),
    'berry':  dict(alb=(0.95, 0.93, 0.91), under=(0.86, 0.10, 0.30), grain=0.4, foam=0.2, sheen=0.05, spark=0.05, sss=(0.06, 0.02, 0.03), dish=(0.92, 0.91, 0.90)),
    'cocoa':  dict(alb=(0.36, 0.20, 0.13), under=(0.99, 0.84, 0.62), grain=0.5, foam=0.0, sheen=0.05, spark=0.05, sss=(0.03, 0.015, 0.0), dish=(0.92, 0.90, 0.86)),
    'lagoon': dict(alb=(0.86, 0.70, 0.48), under=(0.02, 0.62, 0.66), grain=0.55, foam=0.0, sheen=0.03, spark=0.12, sss=(0.03, 0.03, 0.01), dish=(0.92, 0.91, 0.89)),
})
PLATE, GOLD = (.055, .05, .075), (1.0, .72, .22)
UNDER_FROM = 9.0               # how far under the surface the second colour starts, px (the comb's grooves are 8-9 deep: they just show it)
DISHES = {'white': (0.90, 0.90, 0.89), 'steel': (0.55, 0.57, 0.60), 'blush': (0.93, 0.80, 0.80)}   # ferro's dish
BARS = ['comb', 'tines']
DISTURB = ['scoop', 'swirl', 'pour', 'stamp', 'poke']
DISTURB_ODDS = [3, 2, 1, 3, 2]
# 2026-12-21: `pattern`, what the comb leaves. rings: the reference's circles. petals / star: the comb slides in and out as
# the dish turns under it (an even number of waves a turn, so both halves of the bar agree), drawing a flower or a
# pointed star of parallel lines. The bar is the plain comb then (its teeth move, so they are not drawn).
PATTERNS = ['rings', 'petals', 'star']; PATTERN_ODDS = [3, 2, 2]
STAMPS = ['heart', 'star', 'moon', 'flower', 'paw']       # the stamp's outline (knob `stamp`)
STAMP_HALF = 150.0             # half the stamp's box, px


# 2026-12-21, 49 groove posts: sand 8 of 10 broke out (over 3,300 views, median 8,415), pink 4 of 10, foam 9 of 19, black
# 1 of 12 (2,314): black is off. The layered ones start high so they get their posts.
MATERIAL_ODDS = {'sand': 4, 'pink': 2, 'foam': 2, 'black': 0, 'azure': 1, 'mint': 2, 'lilac': 1, 'clay': 1, 'lava': 3, 'berry': 3, 'cocoa': 2, 'lagoon': 3}


def stamp_sdf(name, m=300):
    """A stamp's outline as signed distances in px of the dish (negative inside), on an m x m square."""
    a = np.zeros((m, m), np.uint8); c = m / 2; P = lambda pts: np.array([[(c + x * c * 0.86, c - y * c * 0.86) for x, y in pts]], np.int32)
    if name == 'heart':
        t = np.linspace(0, 2 * np.pi, 200); cv2.fillPoly(a, P(list(zip(np.sin(t) ** 3, (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) / 16 + 0.1))), 255)
    elif name == 'star':
        cv2.fillPoly(a, P([((1 if k % 2 == 0 else 0.45) * math.sin(k * math.pi / 5), (1 if k % 2 == 0 else 0.45) * math.cos(k * math.pi / 5) - 0.06) for k in range(10)]), 255)
    elif name == 'moon':
        cv2.circle(a, (int(c), int(c)), int(c * 0.84), 255, -1); cv2.circle(a, (int(c * 1.42), int(c * 0.86)), int(c * 0.68), 0, -1)
    elif name == 'flower':
        for k in range(6): cv2.circle(a, (int(c + c * 0.50 * math.sin(k * math.pi / 3)), int(c - c * 0.50 * math.cos(k * math.pi / 3))), int(c * 0.33), 255, -1)
        cv2.circle(a, (int(c), int(c)), int(c * 0.36), 255, -1); cv2.circle(a, (int(c), int(c)), int(c * 0.17), 0, -1)
    else:                                                                    # paw
        cv2.ellipse(a, (int(c), int(c * 1.36)), (int(c * 0.46), int(c * 0.37)), 0, 0, 360, 255, -1)
        for x, y, w, h, r in ((-0.62, 0.02, .19, .26, -22), (-0.24, 0.52, .19, .28, -8), (0.24, 0.52, .19, .28, 8), (0.62, 0.02, .19, .26, 22)):
            cv2.ellipse(a, (int(c + x * c), int(c - y * c)), (int(c * w), int(c * h)), r, 0, 360, 255, -1)
    k = 2 * STAMP_HALF / m
    return ((cv2.distanceTransform(255 - a, cv2.DIST_L2, 5) - cv2.distanceTransform(a, cv2.DIST_L2, 5)) * k).astype(np.float64)

# the light: from the top left, ~33 degrees up (screen x right, y down, z up)
_L = np.array([-0.52, -0.62, 0.0]); _L[2] = math.tan(math.radians(33)) * np.hypot(_L[0], _L[1]); _L /= np.linalg.norm(_L)
LX, LY, LZ = (float(v) for v in _L)
_HV = _L + np.array([0, 0, 1.0]); _HV /= np.linalg.norm(_HV)


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


# where the progress device sits (y, px): the question, the dish's square, the counter, its label; the credit stays at 1476
Q_LINE_Y, Q_DISH_TOP, Q_NUM_Y, Q_LAB_Y = 282, 322, 1354, 1430


def fit_line(text, name, size, width, floor=52):
    """The font at `size`, stepped down until one line of text is no wider than `width` (never under `floor`)."""
    while True:
        f = font(name, size)
        try: f.set_variation_by_axes([600])
        except Exception: pass
        if size <= floor or f.getlength(text) <= width: return f, size
        size -= 2


def song_seconds(song_dir):
    """How long the song's master is."""
    import soundfile as sf
    m = next((os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e))), None)
    return float(sf.info(m).duration) if m else 1e9


def lines_bank():
    """The neutral top lines (campaigns/petri_dish/satisfy_lines.txt): `scene: line`, or a bare line for every scene."""
    out = {}
    if os.path.exists(LINES_FILE):
        for raw in open(LINES_FILE, encoding='utf-8'):
            s = raw.strip()
            if not s or s.startswith('#'): continue
            key, _, txt = s.partition(':') if ':' in s.split(' ')[0] else ('*', '', s)
            out.setdefault(key.strip(), []).append(txt.strip())
    return out


# ---------------------------------------------------------------------------------------------------- the simulation
@njit(cache=True)
def _sweep(h, loose, c, prof, j0, ncol, rr, settle):
    """One half of the bar crossing ncol columns of the dish, starting at column j0 and going down (the bar runs against
    the dish's turn). In each cell: what stands above the comb's profile is scraped into the pile (c: the pile's
    cross-section in px^2 at that ring); what is missing below it is filled from the pile, all but `settle` of it."""
    nr, nt = h.shape
    for k in range(ncol):
        j = (j0 - k) % nt
        for r in range(nr):
            w = max(rr[r] * (2 * np.pi / nt), 0.05)
            t = prof[r, j]; h0 = h[r, j]
            if h0 > t + 1e-4:
                c[r] += (h0 - t) * w; h[r, j] = t
                if h0 - t > 0.6: loose[r, j] = 1.0
            elif h0 < t - 1e-4:
                need = (t - h0) * (1.0 - settle)
                h[r, j] = h0 + need; c[r] = max(0.0, c[r] - need * w)


@njit(cache=True)
def _sweep_keep(h, loose, c, prof, j0, ncol, rr, settle, keep):
    """_sweep for the progress device: as above, and of what stands above the comb's profile `keep` is left standing
    (0 = all of it scraped, as _sweep does). A poured ridge is then shaved a layer a pass, as a dent is filled a layer
    a pass, so its counter climbs over the whole clip."""
    nr, nt = h.shape
    for k in range(ncol):
        j = (j0 - k) % nt
        for r in range(nr):
            w = max(rr[r] * (2 * np.pi / nt), 0.05)
            t = prof[r, j]; h0 = h[r, j]
            if h0 > t + 1e-4:
                cut = (h0 - t) * (1.0 - keep)
                c[r] += cut * w; h[r, j] = h0 - cut
                if h0 - t > 0.6: loose[r, j] = 1.0
            elif h0 < t - 1e-4:
                need = (t - h0) * (1.0 - settle)
                h[r, j] = h0 + need; c[r] = max(0.0, c[r] - need * w)


@njit(cache=True)
def _relax(h, loose, rr, prof, tanr, iters):
    """Loose material slides down to its angle of repose: between neighbours (along the ring and across rings) whose
    slope is steeper than tanr, height moves downhill, area-weighted so nothing is made or lost. Only where loose.
    Across rings the slope is measured against the comb's own profile (the grooves' walls are packed, not loose), so
    a groove never slumps by itself; what was dug or dropped does."""
    nr, nt = h.shape; dt = 2 * np.pi / nt
    for _ in range(iters):
        for r in range(1, nr - 1):
            a = max(rr[r], 0.5)
            for j in range(nt):
                if loose[r, j] < 0.02: continue
                jn = (j + 1) % nt
                # along the ring
                d = max(rr[r] * dt, 0.3); s = h[r, j] - h[r, jn]
                ex = abs(s) - tanr * d
                if ex > 0:
                    q = 0.12 * ex * (1.0 if s > 0 else -1.0) * loose[r, j]
                    h[r, j] -= q; h[r, jn] += q
                    loose[r, jn] = max(loose[r, jn], 0.5 * loose[r, j])
                # across rings (outward)
                s = (h[r, j] - prof[r, j]) - (h[r + 1, j] - prof[r + 1, j]); ex = abs(s) - tanr * 0.95
                if ex > 0:
                    a2 = max(rr[r + 1], 0.5)
                    q = 0.12 * ex * (1.0 if s > 0 else -1.0) * loose[r, j]
                    h[r, j] -= q * a2 / (a + a2) * 2; h[r + 1, j] += q * a / (a + a2) * 2
                    loose[r + 1, j] = max(loose[r + 1, j], 0.5 * loose[r, j])


@njit(cache=True)
def _carve(h, loose, rr, cx, cy, ca, sa, ax, by, zb, db, rim):
    """Press a spoon's bowl (an ellipse, semi-axes ax along (ca, sa) and by across, its underside zb at the centre rising
    db to the rim) into the material: nothing stays above it. Returns the volume taken (px^3). Coordinates are the
    dish's own frame, px from its centre."""
    nr, nt = h.shape; dr = rr[1] - rr[0]; dt = 2 * np.pi / nt
    R = math.sqrt(cx * cx + cy * cy); big = max(ax, by) + rim
    r0 = max(1, int((R - big) / dr)); r1 = min(nr - 1, int((R + big) / dr) + 1)
    vol = 0.0
    for r in range(r0, r1):
        rad = rr[r]
        if rad < 1: continue
        span = min(np.pi, big / rad + 0.02)
        th = math.atan2(cy, cx)
        j0 = int((th - span) / dt) - 1; j1 = int((th + span) / dt) + 2
        for jj in range(j0, j1):
            j = jj % nt; a = j * dt
            x = rad * math.cos(a) - cx; y = rad * math.sin(a) - cy
            u = (x * ca + y * sa) / ax; v = (-x * sa + y * ca) / by
            p = u * u + v * v
            if p < 1.0:
                z = zb + db * p
                if h[r, j] > z:
                    vol += (h[r, j] - z) * rad * dr * dt; h[r, j] = z
                loose[r, j] = 1.0
            elif p < (1.0 + rim / by) ** 2:
                loose[r, j] = max(loose[r, j], 0.6)
    return vol


@njit(cache=True)
def _mound(h, loose, rr, cx, cy, rad0, vol, seed):
    """Drop `vol` px^3 of material centred on (cx, cy) (dish frame) as a lumpy mound of radius rad0, loose."""
    nr, nt = h.shape; dr = rr[1] - rr[0]; dt = 2 * np.pi / nt
    R = math.sqrt(cx * cx + cy * cy); th = math.atan2(cy, cx)
    r0 = max(1, int((R - rad0) / dr)); r1 = min(nr - 1, int((R + rad0) / dr) + 1)
    # shape first (unit), then scaled to the volume
    tot = 0.0
    for p in range(2):
        for r in range(r0, r1):
            rad = rr[r]
            if rad < 1: continue
            span = min(np.pi, rad0 / rad + 0.02)
            for jj in range(int((th - span) / dt) - 1, int((th + span) / dt) + 2):
                j = jj % nt; a = j * dt
                x = rad * math.cos(a) - cx; y = rad * math.sin(a) - cy
                q = (x * x + y * y) / (rad0 * rad0)
                if q < 1:
                    an = math.atan2(y, x)
                    lump = 1.0 + 0.22 * math.sin(3 * an + seed) + 0.12 * math.sin(5 * an + 2.1 * seed) + 0.1 * math.sin(7 * an - seed)
                    s = max(0.0, 1 - q * lump) ** 0.9
                    if p == 0: tot += s * rad * dr * dt
                    else:
                        h[r, j] += s * vol / max(tot, 1e-6); loose[r, j] = 1.0


@njit(cache=True)
def _plough(h, loose, rr, cx, cy, rt, depth, floor):
    """A stylus tip at (cx, cy) (dish frame), radius rt: the material inside it is pushed out into a berm just outside
    (between rt and 2.2 rt), so the volume is kept. The trench bottom is floor + depth * (d/rt)^2."""
    nr, nt = h.shape; dr = rr[1] - rr[0]; dt = 2 * np.pi / nt
    R = math.sqrt(cx * cx + cy * cy); th = math.atan2(cy, cx); big = rt * 2.2
    r0 = max(1, int((R - big) / dr)); r1 = min(nr - 1, int((R + big) / dr) + 1)
    vol = 0.0; ring = 0.0
    for p in range(2):
        for r in range(r0, r1):
            rad = rr[r]
            if rad < 1: continue
            span = min(np.pi, big / rad + 0.02)
            for jj in range(int((th - span) / dt) - 1, int((th + span) / dt) + 2):
                j = jj % nt; a = j * dt
                x = rad * math.cos(a) - cx; y = rad * math.sin(a) - cy
                d = math.sqrt(x * x + y * y) / rt
                area = rad * dr * dt
                if p == 0 and d < 1:
                    z = floor + depth * d * d
                    if h[r, j] > z: vol += (h[r, j] - z) * area; h[r, j] = z
                    loose[r, j] = 1.0
                elif d >= 1 and d < 2.2:
                    wgt = math.sin((d - 1) / 1.2 * np.pi) ** 2
                    if p == 0: ring += wgt * area
                    else: h[r, j] += vol * wgt / max(ring, 1e-6); loose[r, j] = max(loose[r, j], 0.8)


@njit(cache=True)
def _press(h, loose, rr, cx, cy, ca, sa, sdf, half, zb):
    """Press a flat stamp into the material: `sdf` is its outline as signed distances (px, negative inside) on a square
    of half-width `half`, turned by (ca, sa), centred on (cx, cy) in the dish's frame. Inside, nothing stays above zb;
    round the edge a low berm of what was pushed out rises once (only where the stamp has just gone deeper)."""
    nr, nt = h.shape; dr = rr[1] - rr[0]; dt = 2 * np.pi / nt; m = sdf.shape[0]
    R = math.sqrt(cx * cx + cy * cy); th = math.atan2(cy, cx); big = half * 1.42
    r0 = max(1, int((R - big) / dr)); r1 = min(nr - 1, int((R + big) / dr) + 1); vol = 0.0
    for r in range(r0, r1):
        rad = rr[r]
        if rad < 1: continue
        span = min(np.pi, big / rad + 0.02) if rad > big * 0.5 else np.pi
        j0 = int((th - span) / dt) - 1; j1 = min(int((th + span) / dt) + 2, int((th - span) / dt) - 1 + nt)
        for jj in range(j0, j1):
            j = jj % nt; a = j * dt
            x = rad * math.cos(a) - cx; y = rad * math.sin(a) - cy
            u = (x * ca + y * sa + half) / (2 * half) * (m - 1); v = (-x * sa + y * ca + half) / (2 * half) * (m - 1)
            if u < 0 or v < 0 or u >= m - 1 or v >= m - 1: continue
            iu, iv = int(u), int(v); fu, fv = u - iu, v - iv
            d = (sdf[iv, iu] * (1 - fu) + sdf[iv, iu + 1] * fu) * (1 - fv) + (sdf[iv + 1, iu] * (1 - fu) + sdf[iv + 1, iu + 1] * fu) * fv
            if d < 0:
                z = zb + 5.0 * math.exp(d / 3.0)
                if h[r, j] > z: vol += (h[r, j] - z) * rad * dr * dt; h[r, j] = z
            elif d < 16:
                w = math.sin(d / 16 * np.pi) ** 2
                h[r, j] += 1.1 * w; loose[r, j] = max(loose[r, j], 0.25 * w)
    return vol


@njit(cache=True)
def _add_gauss(h, loose, rr, cx, cy, sig, vol):
    """Pour: vol px^3 landing as a little gaussian at (cx, cy) (dish frame)."""
    nr, nt = h.shape; dr = rr[1] - rr[0]; dt = 2 * np.pi / nt
    R = math.sqrt(cx * cx + cy * cy); th = math.atan2(cy, cx); big = 3 * sig
    r0 = max(1, int((R - big) / dr)); r1 = min(nr - 1, int((R + big) / dr) + 1)
    k = vol / (2 * np.pi * sig * sig)
    for r in range(r0, r1):
        rad = rr[r]
        if rad < 1: continue
        span = min(np.pi, big / rad + 0.02)
        for jj in range(int((th - span) / dt) - 1, int((th + span) / dt) + 2):
            j = jj % nt; a = j * dt
            x = rad * math.cos(a) - cx; y = rad * math.sin(a) - cy
            g = math.exp(-(x * x + y * y) / (2 * sig * sig))
            if g > 0.01: h[r, j] += k * g; loose[r, j] = 1.0


@njit(cache=True)
def _stamp_xy(h, cx, cy, rb, floor):
    """Sand table (cartesian, no turning): a ball of radius rb resting at (cx, cy) pushes the sand under it out to a
    berm round it (volume kept). The trench follows the ball's underside: floor + rb - sqrt(rb^2 - d^2)."""
    n, m = h.shape; big = rb * 2.4
    y0 = max(0, int(cy - big)); y1 = min(n, int(cy + big) + 2); x0 = max(0, int(cx - big)); x1 = min(m, int(cx + big) + 2)
    vol = 0.0; ring = 0.0
    for p in range(2):
        for y in range(y0, y1):
            for x in range(x0, x1):
                d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
                if p == 0 and d < rb * 0.92:
                    z = floor + rb - math.sqrt(max(rb * rb - d * d, 0.0))
                    if h[y, x] > z: vol += h[y, x] - z; h[y, x] = z
                elif d >= rb * 0.92 and d < big:
                    wgt = math.sin((d - rb * 0.92) / (big - rb * 0.92) * np.pi) ** 2
                    if p == 0: ring += wgt
                    else: h[y, x] += vol * wgt / max(ring, 1e-6)


# ---------------------------------------------------------------------------------------------------- the light
class Light:
    """Shades a heightfield: normals, a soft key from the top left with cast shadows, sky ambient with occlusion,
    sheen, env reflections for metal and wet black, and the material's grain."""

    def __init__(self, size):
        self.size = size
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        self.xx, self.yy = xx, yy
        d = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
        # the studio light pool: brightest up-left of centre, falling off to the edges
        dl = np.hypot(xx - size * 0.38, yy - size * 0.34) / size
        self.pool = (1.08 - 0.42 * np.clip(dl, 0, 1.2) ** 1.6).astype(np.float32)
        self.dist = d
        self.vx = (xx - size / 2) / 1400.0; self.vy = (yy - size / 2) / 1400.0
        n_ = np.sqrt(self.vx ** 2 + self.vy ** 2 + 1); self.vx /= n_; self.vy /= n_

    def shadow(self, Hs, scale=2, steps=34, step=3.0, soft=0.06):
        """Soft cast shadow over the heights, by marching toward the light at 1/scale size. 1 lit, 0 shadowed."""
        h = cv2.resize(Hs, (Hs.shape[1] // scale, Hs.shape[0] // scale), interpolation=cv2.INTER_AREA) / scale
        n, m = h.shape
        lit = np.ones_like(h)
        hl = math.hypot(LX, LY); dx, dy = LX / hl * step, LY / hl * step; rise = LZ / hl * step
        for k in range(1, steps + 1):
            ox, oy = dx * k, dy * k
            M = np.float32([[1, 0, ox], [0, 1, oy]])                            # q(p) = h(p + o): the height toward the light
            q = cv2.warpAffine(h, M, (m, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            occ = (q - h - rise * k) / (soft * step * k + 0.6)
            lit = np.minimum(lit, np.clip(1 - occ, 0, 1))
        lit = cv2.resize(lit, (Hs.shape[1], Hs.shape[0]), interpolation=cv2.INTER_LINEAR)
        return cv2.GaussianBlur(lit, (0, 0), 1.2)

    def shade(self, Hm, alb, rough_spec, metal, sss, sparkle=None, Hshadow=None, extra_shadow=None, ao_k=0.07, dark=None):
        Hs = Hm if Hshadow is None else Hshadow
        gx = cv2.Sobel(Hm, cv2.CV_32F, 1, 0, ksize=3) * 0.125
        gy = cv2.Sobel(Hm, cv2.CV_32F, 0, 1, ksize=3) * 0.125
        nz = 1.0 / np.sqrt(1 + gx * gx + gy * gy); nx = -gx * nz; ny = -gy * nz
        ndl = nx * LX + ny * LY + nz * LZ
        sh = self.shadow(Hs)
        if extra_shadow is not None: sh = sh * extra_shadow
        diff = np.clip((ndl + 0.12) / 1.12, 0, 1) * sh
        # occlusion: grooves and pits see less sky
        b1 = cv2.GaussianBlur(Hm, (0, 0), 4); b2 = cv2.GaussianBlur(cv2.resize(Hm, (Hm.shape[1] // 4, Hm.shape[0] // 4), interpolation=cv2.INTER_AREA), (0, 0), 6)
        b2 = cv2.resize(b2, (Hm.shape[1], Hm.shape[0]), interpolation=cv2.INTER_LINEAR)
        ao = np.clip(1 + ao_k * (Hm - b1) + 0.012 * (Hm - b2), 0.45, 1.08)
        sky = (0.55 + 0.45 * nz) * ao
        key, amb = 1.05, 0.30
        lum = (key * diff * self.pool + amb * sky)[..., None]
        out = alb * lum
        # subsurface: light that went into the foam comes back out in the shade, warm
        if sss is not None: out += sss * (1 - diff[..., None]) * ao[..., None] * 0.9
        # sheen (rough spec) and the env reflections metal and wet surfaces show
        ndh = np.clip(nx * _HV[0] + ny * _HV[1] + nz * _HV[2], 0, 1)
        if rough_spec is not None: out += (rough_spec * ndh ** 18 * sh * self.pool)[..., None]
        if metal is not None:
            rx, ry, rz = 2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1
            # a big softbox up-left (the key), a strip light right, the dark studio elsewhere
            box = np.exp(-(((rx - LX * 0.45) / 0.42) ** 2 + ((ry - LY * 0.45) / 0.36) ** 2) ** 1.5)      # the overhead softbox
            spot = np.exp(-(((rx - LX * 1.1) / 0.16) ** 2 + ((ry - LY * 1.1) / 0.13) ** 2) ** 1.5) * 0.9   # the key's hot spot
            strip = np.exp(-(((rx - 0.62) / 0.09) ** 2 + ((ry + 0.05) / 0.6) ** 2) ** 2) * 0.5             # a strip light right
            top = 0.08 + 0.10 * np.clip(rz, 0, 1)
            env = (box * 0.62 + spot + strip + top)
            if dark is not None:                                                # a wet black surface: the room is dark, only the lights show
                # seen from a camera 1,400 px up (not from infinitely far), so a flat pool mirrors the softbox as a patch
                ix, iy = self.vx, self.vy
                ndi = nx * ix + ny * iy - nz
                qx, qy, qz = ix - 2 * ndi * nx, iy - 2 * ndi * ny, -1 - 2 * ndi * nz
                qn = np.sqrt(qx * qx + qy * qy + qz * qz) + 1e-6; qx, qy = qx / qn, qy / qn
                spot2 = np.exp(-(((qx + 0.19) / 0.075) ** 2 + ((qy + 0.21) / 0.05) ** 2) ** 2.5) * 0.9
                spot2 += np.exp(-(((qx - LX * 0.85) / 0.26) ** 2 + ((qy - LY * 0.85) / 0.2) ** 2) ** 1.5) * 1.1
                strip2 = np.exp(-(((qx - 0.62) / 0.06) ** 2 + ((qy + 0.1) / 0.5) ** 2) ** 2) * 0.7
                slope = np.clip(1 - nz, 0, 1)
                ring = np.exp(-((np.hypot(qx, qy) - 0.6) / 0.16) ** 2) * (0.22 + 0.18 * np.clip(-(qx * LX + qy * LY) / 0.6 + 0.5, 0, 1.5))
                denv = spot2 + strip2 + ring + 0.02 + 0.10 * slope
                env = env * (1 - dark) + denv * dark
            env = env * (0.55 + 0.45 * sh)
            out = out * (1 - metal[..., None] * 0.7) + (metal * env)[..., None] * self.metal_tint
        if sparkle is not None:
            out += (sparkle * sh)[..., None]
        return out

    metal_tint = np.array([0.96, 0.97, 1.0], np.float32)


def soft_mask_shadow(mask, height, size, blur_k=0.22):
    """The shadow a floating thing (mask, height above the surface in px) casts: shifted away from the light by its
    height and blurred more the higher it is. 1 lit, down to ~0.35 under it."""
    hl = math.hypot(LX, LY); off = height * hl / LZ
    M = np.float32([[1, 0, -LX / hl * off], [0, 1, -LY / hl * off]])
    s = cv2.warpAffine(mask, M, (size, size), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    s = cv2.GaussianBlur(s, (0, 0), 2 + blur_k * height)
    return 1 - 0.62 * np.clip(s, 0, 1)


# ---------------------------------------------------------------------------------------------------- shared pieces
def noise(size, sigma, seed):
    g = np.random.default_rng(seed).standard_normal((size, size)).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), sigma) if sigma > 0 else g
    return g / (g.std() + 1e-6)


def dish_rim(size, level, top, rin, rout):
    """The dish around the material: an inner wall from the material's level up to the rim, a rounded rim, then down to
    the table (height 0). Returns (heights, mask of dish pixels, mask of material pixels)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5)
    hgt = np.zeros((size, size), np.float32)
    wall = np.clip((d - rin) / 7.0, 0, 1)
    mid = (rin + rout) / 2; half = (rout - rin) / 2
    u = np.clip((d - mid) / half, -1, 1)
    rim = top + 5 * np.sqrt(np.clip(1 - u * u, 0, 1)) - 4 * np.clip(u, 0, 1) ** 2
    hgt = np.where(d < rin, level, np.where(d <= rout, level + (rim - level) * np.sqrt(wall), 0.0))
    out = np.clip((d - rout) / 4.0, 0, 1)
    hgt = hgt * (1 - out)
    mat = np.clip(rin - d + 0.5, 0, 1)
    dish = np.clip(1 - mat, 0, 1) * (1 - out)
    return hgt.astype(np.float32), dish.astype(np.float32), mat.astype(np.float32)


def capsule_mask(size, p0, p1, r0, r1, ss=1):
    """Anti-aliased capsule from p0 (radius r0) to p1 (radius r1), plus t (0 at p0, 1 at p1) and v (-1..1 across)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    ax, ay = p1[0] - p0[0], p1[1] - p0[1]; L2 = ax * ax + ay * ay + 1e-6
    t = np.clip(((xx - p0[0]) * ax + (yy - p0[1]) * ay) / L2, 0, 1)
    px, py = p0[0] + t * ax - xx, p0[1] + t * ay - yy
    d = np.sqrt(px * px + py * py); rad = r0 + (r1 - r0) * t
    m = np.clip(rad - d + 0.5, 0, 1)
    v = np.clip(d / np.maximum(rad, 1e-3), 0, 1)
    return m, t, v


class Tool:
    """A thing held over the dish (spoon or stylus), keyframed in world px (dish square coordinates) and height."""

    def __init__(self, keys, period):
        self.keys = sorted(keys, key=lambda k: k[0]); self.period = period

    def at(self, t):
        for tt in (t, t - self.period, t + self.period):
            if self.keys[0][0] <= tt <= self.keys[-1][0]:
                ks = self.keys
                for a, b in zip(ks, ks[1:]):
                    if a[0] <= tt <= b[0]:
                        u = ease((tt - a[0]) / max(b[0] - a[0], 1e-6))
                        return tuple(a[1][k] + (b[1][k] - a[1][k]) * u for k in range(len(a[1]))), tt
        return None, None


# ---------------------------------------------------------------------------------------------------- groove
class Groove:
    """The reference: a dish of material turning under a comb bar; a disturbance on a beat; healed turn by turn."""

    def __init__(self, v, r):
        self.v = v; self.r = r
        self.mat_name = K.pick('material', sorted(MATERIALS), r, weights=[MATERIAL_ODDS[m] for m in sorted(MATERIALS)])
        self.mat = MATERIALS[self.mat_name]
        self.below = K.pick('below', ['nothing', 'name'], r, weights=[3, 1])          # 2026-12-27: the spoon finds the band's name on the bottom of the dish; the bar covers it again
        self.bar = K.pick('bar', BARS, r, weights=[2, 1])
        self.disturb = K.pick('disturb', DISTURB, r, weights=DISTURB_ODDS)
        r6 = random.Random(getattr(v, 'seed', 0) * 23 + 11)                                   # the 2026-12-21 knobs, on their own dice
        self.pattern = K.pick('pattern', PATTERNS, r6, weights=PATTERN_ODDS)
        if self.pattern != 'rings': self.bar = 'comb'; K.drop('bar')
        self.stamp = K.pick('stamp', STAMPS, r6)
        if self.disturb != 'stamp': K.drop('stamp')
        else: self.sdf = stamp_sdf(self.stamp)
        want_acts = K.pick('acts', ['one', 'two'], r6)
        self.rr = ((np.arange(NR) + 0.5) * DR).astype(np.float64)
        if self.bar == 'comb': self.pitch, self.tw, self.depth, self.bw = 24.0, 13.0, 8.0, 40.0
        else: self.pitch, self.tw, self.depth, self.bw = 30.0, 8.0, 9.0, 18.0
        u = (self.rr / self.pitch) % 1.0 - 0.5
        g = np.clip(1 - (2 * np.abs(u) * self.pitch / self.tw) ** 2, 0, 1) ** 0.55
        g[self.rr < 14] = 0                                                    # the hub
        self.g = g
        self.prof = (LEVEL - self.depth * g).astype(np.float64)
        # the comb's profile at every column of the dish: rings, or rings that swing in and out round the turn
        th = np.arange(NT) * DT; self.waves = {'rings': 0, 'petals': 8, 'star': 10}[self.pattern]
        if self.waves:
            w_ = np.sin(self.waves * th) if self.pattern == 'petals' else 2 / np.pi * np.arcsin(0.985 * np.sin(self.waves * th))
            q = np.clip(self.rr / RM, 0, 1)[:, None]
            rr2 = self.rr[:, None] - (27.0 if self.pattern == 'petals' else 30.0) * q * w_[None, :]
            u2 = (rr2 / self.pitch) % 1.0 - 0.5
            g2 = np.clip(1 - (2 * np.abs(u2) * self.pitch / self.tw) ** 2, 0, 1) ** 0.55
            g2[self.rr < 14] = 0
            self.prof2 = (LEVEL - self.depth * g2).astype(np.float64)
        else: self.prof2 = np.repeat(self.prof[:, None], NT, 1).astype(np.float64)
        self.h = self.prof2.copy()
        self.loose = np.zeros((NR, NT), np.float64)
        self.c0 = (230.0 * (0.35 + 0.65 * self.rr / RM)).astype(np.float64)    # the pile each half of the bar carries at rest (px^2)
        self.c = np.stack([self.c0.copy(), self.c0.copy()])
        # timing: one turn = 8 beats (16 on fast songs, 4 on slow ones); the clip is a whole number of half turns
        spb = v.spb
        bpr = 8 if 3.2 <= 8 * spb <= 6.4 else (16 if 8 * spb < 3.2 else 4)
        if self.below == 'name' and 2 * bpr * spb <= 7.5: bpr *= 2                       # slower: there is something to read
        self.rev = bpr * spb; self.omega = 2 * np.pi / self.rev
        L = v.n / FPS
        self.counter = getattr(v, 'progress', 'none') == 'counter'             # the progress device (Video picks the knob)
        if self.counter:
            # no loop: the clip ends on the finished dish, held. A whole number of bars inside the length's band when one
            # fits (else whole beats, else what the song has left), so the hold ends on a bar line.
            lo, hi = LENGTHS[getattr(v, 'length', 'short')]; bar = 4 * spb
            T = math.floor(min(L, hi) / bar + 1e-6) * bar
            if T < lo: T = math.floor(min(L, hi) / spb + 1e-6) * spb
            if T < lo: T = min(L, hi)
            if T < 8.0: print('not rendered: %.1f s is too short for a repair and its hold' % L); sys.exit(3)
            v.n = int(round(T * FPS))
        else:
            # whole turns when they fit (the grain texture is then exactly where it started), else whole half turns (the
            # bar is symmetric; the 9-frame fade covers the texture)
            unit = self.rev if int(min(L, 16.5) // self.rev) * self.rev >= 8.0 else self.rev / 2
            k = int(min(L, 16.5) // unit)
            if k * unit < 8.0: print('not rendered: %.1f s is too short for whole half turns of %.1f s' % (L, self.rev / 2)); sys.exit(3)
            v.n = int(round(k * unit * FPS))
        self.phi0 = r.uniform(0, 2 * np.pi)
        # the disturbance: on a beat 1.0-2.6 s in, the strongest kick if there is one. With the progress device it lands
        # on the first beat from 0.45 s (the tool is already over the dish on frame 0, the counter falls inside 2 s)
        w0, w1 = (0.45, 1.6) if self.counter else (1.0, 2.6)
        beats = [f / FPS for f in v.beat_frames if w0 * FPS <= f <= w1 * FPS]
        if not beats: beats = [0.8 if self.counter else 1.6]
        kicks = set(int(round(x)) for x in v.kicks)
        strong = [b for b in beats if any(abs(int(round(b * FPS)) - kf) <= 2 for kf in kicks)]
        self.tb = (strong or beats)[0]
        later = [f / FPS for f in v.beat_frames if f / FPS >= self.tb + 0.9]
        self.td = later[0] if later else self.tb + 1.0
        self.later2 = [f / FPS for f in v.beat_frames if f / FPS > self.tb]
        self.T = v.n / FPS
        self.t_stop = self.T - HOLD; self.t_slow = self.t_stop - SLOW          # counter: the turn eases from t_slow, stands still from t_stop
        self._tool_plan()
        # `acts` (2026-12-21): the 28,629 post and the rest are healed by ~5 s and nothing happens after, which is where the
        # average viewer leaves (6.5 s). two: the tool comes back once, on a beat, when the clip has the turns to heal it.
        self.act2 = None
        if self.counter: K.drop('acts')
        else:
            end0 = self.tool.keys[-1][0] - self.tool.keys[0][0]                # how long the tool needs the dish
            opts = [f / FPS - self.tb for f in v.beat_frames if f / FPS - self.tb >= max(end0 + 0.2, self.T * 0.36)]
            opts = [o for o in opts if self.T - (o + self.tool.keys[-1][0]) >= max(1.2 * self.rev / 2, 1.8)]
            if want_acts == 'two' and opts and self.below != 'name': self.act2 = opts[0]
            K.CHOSEN['acts'] = 'two' if self.act2 else 'one'                   # what was made
        self.act = 0
        # how much a pass leaves: SETTLE, or less when there are few passes left after the disturbance, so the dish is
        # perfect again (< 4 % of the dent) a pass before the end, whatever the song's tempo
        done = {'scoop': self.td, 'swirl': getattr(self, 'swirl', (0, self.tb))[1], 'pour': getattr(self, 'pour', (0, self.tb))[1],
                'stamp': self.tb + 0.2, 'poke': getattr(self, 'pokes', [self.tb])[-1] + 0.1}[self.disturb]
        passes = int((self.T - done - (self.act2 or 0)) // (self.rev / 2))
        self.settle = min(SETTLE, 0.04 ** (1.0 / max(passes - 1, 1)))
        if self.counter:
            # the repair is spread evenly over the clip: by time t a dent keeps rem(t) of itself, falling in a straight
            # line from 1 when the damage is done to 0 at heal_end, half a turn before the dish starts to slow, so the
            # last half turn at full speed leaves nothing (settle 0) and the counter reaches 100% before the hold
            self.done = {'scoop': self.carve[1] if self.disturb == 'scoop' else 0, 'swirl': done, 'pour': done, 'stamp': done, 'poke': done}[self.disturb]
            self.heal_end = max(self.t_slow - self.rev / 2, self.done + 0.5)
        self.load = 0.0; self.taken = 0.0; self.dropped = False; self.poured = 0.0
        self.substeps = 4
        self.barpos = [None, None]
        self.sim_i = -1
        # textures, in the dish's own frame (they turn with it)
        self.tex_grain = noise(S, 0.7, 11) * self.mat['grain']
        self.tex_foam = noise(S, 1.4, 12) * self.mat['foam']
        self.tex_tint = noise(S, 18, 13)
        if self.mat['spark'] > 0:
            g2 = np.random.default_rng(14)
            self.spark_a = (g2.random((S, S)) > 0.9965).astype(np.float32) * self.mat['spark']
            self.spark_a = cv2.GaussianBlur(self.spark_a, (0, 0), 0.6) * 9
            self.spark_p = g2.random((S, S)).astype(np.float32) * 2 * np.pi
        self.light = v.light
        self._static()
        self.pct = self.label = None
        if self.counter: self._measure()

    # -- the progress device: what the counter says, measured
    def settle_at(self, t):
        """The share of a dent a pass at time t leaves (counter): rem(t) / rem(half a turn ago), rem a straight line."""
        rem = lambda u: min(1.0, max(0.0, (self.heal_end - u) / max(self.heal_end - self.done, 1e-6)))
        b = rem(t - self.rev / 2)
        return rem(t) / b if b > 1e-6 else 0.0

    def deficit(self):
        """What is out of place, in px^3: the material missing below the comb's profile (scoop, swirl), or standing above
        it (pour, which takes nothing away)."""
        d = self.h - self.prof2
        d = np.clip(d, 0, None) if self.disturb == 'pour' else np.clip(-d, 0, None)
        return float((d * (self.rr[:, None] * DR * DT)).sum())

    def _measure(self):
        """Run the whole simulation once (no pictures: ~10 ms a frame) and read the deficit at every frame, then put the
        dish back. pct[f] = 100 * (1 - deficit / the worst it gets): 100 while intact, falling as the tool works,
        climbing as the bar repairs (never shown going back down), 100 only when under 0.5% is left."""
        keep = (self.h.copy(), self.loose.copy(), self.c.copy(), self.r.getstate())
        n = self.v.n; D = np.zeros(n)
        for f in range(n): self.step_to(f); D[f] = self.deficit()
        self.h, self.loose, self.c = keep[0], keep[1], keep[2]; self.r.setstate(keep[3])
        self.barpos = [None, None]; self.sim_i = -1; self.taken = 0.0; self.dropped = False; self.poured = 0.0
        peak = int(np.argmax(D)); worst = max(float(D[peak]), 1e-6)
        p = 1 - D / worst; p[peak:] = np.maximum.accumulate(p[peak:])
        self.pct = np.where(p >= 0.995, 100, np.minimum(99, np.floor(100 * p + 0.5))).astype(int)
        self.peak = peak; self.left = float(D[-1] / worst)
        full = np.nonzero(self.pct[peak:] >= 100)[0]
        self.full_at = (peak + int(full[0])) if len(full) else None

    # -- the plan of the hand-held tool
    def _tool_plan(self):
        r = self.r; tb, td, T = self.tb, self.td, self.T
        # where it happens (world px, dish square coords): away from the bar's line, inside the dish, clear of the centre
        # just past the bar (the dish turns clockwise on screen), so the crater rides round a while before the bar reaches it
        ang = r.choice([r.uniform(0.35, 0.95), r.uniform(np.pi + 0.35, np.pi + 0.95)])
        rad = r.uniform(0.42, 0.62) * RM
        c = S / 2
        P1 = (c + rad * math.cos(ang), c + rad * math.sin(ang))
        self.P1 = P1
        out_dir = np.array([P1[0] - c, P1[1] - c]); out_dir /= np.linalg.norm(out_dir)
        hand = math.atan2(out_dir[1], out_dir[0]) + r.uniform(-0.5, 0.5)       # the handle points out of the dish
        ux, uy = math.cos(hand), math.sin(hand)
        far = (P1[0] + 900 * ux, P1[1] + 900 * uy)
        if self.disturb == 'scoop':
            st = 80.0
            E = (P1[0] - st * 0.5 * ux, P1[1] - st * 0.5 * uy); X = (P1[0] + st * 0.5 * ux, P1[1] + st * 0.5 * uy)
            # the clump lands a little before the bar's other half, so it is bulldozed soon after it lands
            # ... and well away from the crater, which by then has ridden round (td - tb) * omega
            crater = (ang + (td - tb) * self.omega) % (2 * np.pi)
            a2 = (2 * np.pi if crater < np.pi else np.pi) - r.uniform(1.4, 1.9); rad2 = r.uniform(0.45, 0.62) * RM
            P2 = (c + rad2 * math.cos(a2), c + rad2 * math.sin(a2)); self.P2 = P2
            o2 = np.array([P2[0] - c, P2[1] - c]); o2 /= np.linalg.norm(o2)
            exit_ = (P2[0] + 900 * o2[0], P2[1] + 900 * o2[1])
            hand2 = math.atan2(o2[1], o2[0])
            dh = (hand2 - hand + np.pi) % (2 * np.pi) - np.pi
            # (t, (x, y, z above the dish base, handle angle))
            self.tool = Tool([(min(tb - 1.5, -0.25), (far[0], far[1], 140, hand)), (tb - 0.4, (E[0], E[1], 60, hand)),
                              (tb - 0.13, (E[0], E[1], LEVEL - 25, hand)), (tb + 0.2, (X[0], X[1], LEVEL - 24, hand)),
                              (tb + 0.45, (X[0] + 20 * ux, X[1] + 20 * uy, 75, hand)),
                              (td - 0.12, (P2[0], P2[1], 62, hand + dh)), (td + 0.18, (P2[0], P2[1], 44, hand + dh)),
                              (td + 1.25, (exit_[0], exit_[1], 150, hand + dh))], T if not self.counter else 1e9)
            self.carve = (tb - 0.13, tb + 0.2)
        elif self.disturb == 'swirl':
            self.loop_r = r.uniform(105, 140); self.turns = r.choice([1.75, 2.25])
            dur = max(3 * self.v.spb, 1.5)
            self.swirl = (tb, tb + dur)
            start = self.swirl_pt(0.0)
            far = (start[0] + 900 * ux, start[1] + 900 * uy)
            end = self.swirl_pt(1.0)
            self.tool = Tool([(min(tb - 1.5, -0.25), (far[0], far[1], 160, hand)), (tb - 0.3, (start[0], start[1], 50, hand)),
                              (tb, (start[0], start[1], LEVEL - 18, hand)), (tb + dur, (end[0], end[1], LEVEL - 18, hand)),
                              (tb + dur + 0.25, (end[0], end[1], 70, hand)),
                              (tb + dur + 1.3, (end[0] + 900 * ux, end[1] + 900 * uy, 160, hand))], T if not self.counter else 1e9)
        elif self.disturb == 'stamp':
            # straight down on the beat, rides round with the dish for a moment, straight up: a clean print, 300 px across
            P = (c + 0.5 * RM * math.cos(ang), c + 0.5 * RM * math.sin(ang)); self.P1 = P; self.hold = 0.22
            fx, fy = P[0] + 900 * ux, P[1] + 900 * uy; up = -math.pi / 2 + r.uniform(-0.25, 0.25); self.carve = (tb - 0.05, tb + self.hold)
            self.tool = Tool([(min(tb - 1.5, -0.25), (fx, fy, 150, up)), (tb - 0.35, (P[0], P[1], 110, up)), (tb, (P[0], P[1], LEVEL - 21, up)),
                              (tb + self.hold, (P[0], P[1], LEVEL - 21, up)), (tb + self.hold + 0.35, (P[0], P[1], 120, up)),
                              (tb + self.hold + 1.4, (fx, fy, 160, up))], T if not self.counter else 1e9)
        elif self.disturb == 'poke':
            # a round-ended rod pokes one hole a beat, four or five in a row, walking across the dish
            k = 5 if self.v.spb < 0.62 else 4; self.pokes = [tb + j * self.v.spb for j in range(k)]
            keys = [(min(tb - 1.5, -0.25), (far[0], far[1], 150, hand))]
            for j, tp in enumerate(self.pokes):
                rad_ = (0.24 + 0.62 * ((j * 0.62) % 1.0)) * RM; an = ang + 0.30 * math.sin(2.4 * j)
                x, y = c + rad_ * math.cos(an), c + rad_ * math.sin(an)
                keys += [(tp - min(0.16, 0.3 * self.v.spb), (x, y, 78, hand)), (tp, (x, y, LEVEL - 22, hand)), (tp + min(0.16, 0.3 * self.v.spb), (x, y, 78, hand))]
            x, y = keys[-1][1][:2]; keys.append((self.pokes[-1] + 1.3, (x + 900 * ux, y + 900 * uy, 160, hand)))
            self.tool = Tool(keys, T if not self.counter else 1e9)
        else:   # pour
            dur = max(2 * self.v.spb, 1.0)
            self.pour = (tb, tb + dur)
            self.tool = Tool([(min(tb - 1.5, -0.25), (far[0], far[1], 160, hand)), (tb - 0.25, (P1[0], P1[1], 110, hand)),
                              (tb + dur, (P1[0] - 30 * uy, P1[1] + 30 * ux, 105, hand)),
                              (tb + dur + 1.3, (P1[0] + 900 * ux, P1[1] + 900 * uy, 160, hand))], T if not self.counter else 1e9)
            self.load = 0.0

    def swirl_pt(self, u):
        """The stylus tip's path (world px) at 0..1 of the swirl: a spiral loop round P1."""
        u = ease(u) * 0.8 + 0.2 * u
        a = 2 * np.pi * self.turns * u
        rad = self.loop_r * (0.35 + 0.65 * u)
        return (self.P1[0] + rad * math.cos(a) - self.loop_r * 0.35, self.P1[1] + rad * math.sin(a))

    # -- static geometry: the dish, the bar, the pile's band
    def _static(self):
        c = S / 2
        self.rim_h, self.dish_m, self.mat_m = dish_rim(S, LEVEL, LEVEL + 12, RM, RD)
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        X, Y = xx - c + 0.5, yy - c + 0.5
        self.alpha = np.arctan2(Y, X)
        self.rad = np.hypot(X, Y)
        self.ridx = np.clip(self.rad / DR - 0.5, 0, NR - 1).astype(np.float32)
        aidx = (self.alpha / DT) % NT
        self.aidx = aidx.astype(np.float32)
        # the bar along y = c (world angle 0 and pi): t along it, q across (+ is where the right half's material goes)
        t, q = X, Y
        bw = self.bw
        half = np.where(t >= 0, 0, 1)
        ahead = np.where(t >= 0, -q, q) - bw / 2                       # distance in front of the bar's face (the pile side)
        behind = np.where(t >= 0, q, -q) - bw / 2
        self.band = np.where((ahead >= -1) & (ahead < 110) & (np.abs(t) < RM))
        self.band_half = half[self.band]; self.band_ahead = ahead[self.band]
        self.band_ring = np.clip(np.abs(t[self.band]) / DR, 0, NR - 1).astype(np.int64)
        # the bar's own heights: a rounded aluminium bar (comb) or a round rod with tines under its trailing edge
        top = LEVEL + 26
        if self.bar == 'comb':
            v = np.clip(np.abs(q) / (bw / 2), 0, 1)
            bh = top + 4 * np.sqrt(np.clip(1 - v ** 6, 0, 1)) - 1.5
            m = np.clip(bw / 2 - np.abs(q) + 0.5, 0, 1)
            gr = np.interp(np.abs(t), self.rr, self.g)
            tooth = (behind >= -0.5) & (behind < 4.5) & (gr > 0.35) & (np.abs(t) < RM + 2) & (self.waves == 0)
            tm = tooth.astype(np.float32)
            bh = np.where(tooth, LEVEL + 9, bh); m = np.maximum(m, tm)
        else:
            v = np.clip(np.abs(q) / (bw / 2), 0, 1)
            bh = top + 3 + (bw / 2) * np.sqrt(np.clip(1 - v * v, 0, 1)) * 0.9
            m = np.clip(bw / 2 - np.abs(q) + 0.5, 0, 1)
            gr = np.interp(np.abs(t), self.rr, self.g)
            # tines: a pin in every groove, just behind the rod
            pin_q = bw / 2 + 2.0
            dq = behind + bw / 2 - pin_q + bw / 2 - bw / 2
            pr = np.sqrt((np.where(t >= 0, q, -q) - pin_q) ** 2 + 0 * t)
            ph = (gr > 0.9) & (np.abs(np.where(t >= 0, q, -q) - pin_q) < 3.2) & (np.abs(t) < RM + 2)
            # round pins: use the groove's centre for the along-bar extent
            u = (np.abs(t) / self.pitch) % 1.0 - 0.5
            dpin = np.sqrt((u * self.pitch) ** 2 + (np.where(t >= 0, q, -q) - pin_q) ** 2)
            pm = np.clip(3.4 - dpin + 0.5, 0, 1) * (np.abs(t) < RM + 2) * (np.abs(t) > 14)
            bh = np.where(pm > 0, np.maximum(LEVEL + 14 + 3.4 * np.sqrt(np.clip(1 - (dpin / 3.4) ** 2, 0, 1)), bh * (m > 0.5)), bh)
            m = np.maximum(m, pm)
        # the centre: the bar's mounting cap
        cap = np.clip(26 - self.rad + 0.5, 0, 1)
        bh = np.where(cap > 0, np.maximum(bh, top + 8 + 10 * np.sqrt(np.clip(1 - (self.rad / 26) ** 2, 0, 1))), bh)
        m = np.maximum(m, cap)
        self.bar_h = bh.astype(np.float32); self.bar_m = m.astype(np.float32)

    # -- one step of the world
    def world_to_dish(self, x, y, phi):
        """World px (dish square) -> dish frame px from the centre."""
        X, Y = x - S / 2, y - S / 2
        cph, sph = math.cos(-phi), math.sin(-phi)
        return X * cph - Y * sph, X * sph + Y * cph

    def phi(self, t):
        if self.counter and t > self.t_slow:                                 # the turn eases to a stop, then the finished dish is held
            u = min(t - self.t_slow, SLOW); t = self.t_slow + u - u * u / (2 * SLOW)
        return self.phi0 + self.omega * t

    def tool_at(self, t):
        """The tool's state; while the spoon is in the material (and after) it rides round with the dish, so the scoop
        is one clean crater, not a smear."""
        st, tt = (None, None) if self.act2 is None or t - self.act2 < self.tool.keys[0][0] else self.tool.at(t - self.act2)
        if st is not None and tt > t - self.act2 + 1e-9: st = None                # the loop's wrap belongs to the first act
        if st is None: st, tt = self.tool.at(t)
        if st is not None and self.disturb == 'swirl' and self.swirl[0] <= tt <= self.swirl[1]:
            x, y = self.swirl_pt((tt - self.swirl[0]) / (self.swirl[1] - self.swirl[0]))
            return (x, y, st[2], st[3]), tt
        if st is None or self.disturb not in ('scoop', 'stamp') or tt < self.carve[0]: return st, tt
        ang = self.omega * (min(tt, self.carve[1]) - self.carve[0])
        x, y, z, a = st; X, Y = x - S / 2, y - S / 2
        ca, sa = math.cos(ang), math.sin(ang)
        return (S / 2 + X * ca - Y * sa, S / 2 + X * sa + Y * ca, z, a + ang), tt

    def step_to(self, i):
        while self.sim_i < i:
            self.sim_i += 1; f = self.sim_i
            for s in range(self.substeps):
                t = (f + (s + 1) / self.substeps) / FPS - 1.0 / FPS      # the sim is at frame f's time after the last substep
                self._substep(t, 1.0 / FPS / self.substeps)
            _relax(self.h, self.loose, self.rr, self.prof2, REPOSE, 4)
            self.loose *= 0.92; self.loose[self.loose < 0.03] = 0.0
            # the pile: topped up (from along the bar) when it has run thin, spilling over the dish's edge when too big
            for k in range(2):
                c = self.c[k]
                lo = c < self.c0
                c[lo] += (self.c0[lo] - c[lo]) * 0.05
                c[~lo] -= (c[~lo] - self.c0[~lo]) * 0.025
                c[1:-1] += 0.2 * (c[2:] + c[:-2] - 2 * c[1:-1])

    def _substep(self, t, dt):
        phi = self.phi(t)
        for k in range(2):
            pos = ((0.0 if k == 0 else np.pi) - phi) / DT
            prev = self.barpos[k]
            self.barpos[k] = pos
            if prev is None: continue
            j0 = int(math.floor(prev)); j1 = int(math.floor(pos))
            if j0 > j1 and self.counter:
                st_ = self.settle_at(t)
                _sweep_keep(self.h, self.loose, self.c[k], self.prof2, j0 % NT, j0 - j1, self.rr, st_, st_ if self.disturb == 'pour' else 0.0)
            elif j0 > j1: _sweep(self.h, self.loose, self.c[k], self.prof2, j0 % NT, j0 - j1, self.rr, self.settle)
        if self.act2 is not None and self.act == 0 and t >= self.act2 + self.tool.keys[0][0]: self.act = 1; self.taken = 0.0; self.dropped = False
        st, tt = self.tool_at(t)
        if st is None: return
        x, y, z, a = st
        if self.disturb == 'stamp':
            if self.carve[0] <= tt <= self.carve[1]:
                dx, dy = self.world_to_dish(x, y, phi); a2 = a + math.pi / 2 - phi      # the stamp's own up points along the handle angle
                self.taken += _press(self.h, self.loose, self.rr, dx, dy, math.cos(a2), math.sin(a2), self.sdf, STAMP_HALF, max(z, LEVEL - 21))
        elif self.disturb == 'poke':
            if z < LEVEL + 6 and any(abs(tt - p) < 0.05 for p in self.pokes):
                dx, dy = self.world_to_dish(x, y, phi); _plough(self.h, self.loose, self.rr, dx, dy, 36.0, 17.0, max(z, LEVEL - 22))
        elif self.disturb == 'scoop':
            big = 1.6 if self.below == 'name' else 1.0
            if self.carve[0] <= tt <= self.carve[1] + 1e-6:
                dx, dy = self.world_to_dish(x, y, phi); ca, sa = math.cos(a - phi), math.sin(a - phi)
                self.taken += _carve(self.h, self.loose, self.rr, dx, dy, ca, sa, 84.0 * big, 62.0 * big, z if big == 1 else z - 3, 30.0, 10.0)
            if self.td - 0.05 <= tt and not self.dropped and self.taken > 0:
                dx, dy = self.world_to_dish(x, y, phi)
                _mound(self.h, self.loose, self.rr, dx, dy, 66.0, self.taken, 3.0 + self.r.random()); self.dropped = True
        elif self.disturb == 'swirl':
            a0, a1 = self.swirl
            if a0 <= tt <= a1:
                dx, dy = self.world_to_dish(x, y, phi)
                _plough(self.h, self.loose, self.rr, dx, dy, 12.0, 8.0, LEVEL - 20)
        else:
            a0, a1 = self.pour
            if a0 <= tt <= a1:
                ux, uy = -math.cos(a), -math.sin(a)
                px, py = x + 58 * ux, y + 58 * uy                         # the stream leaves the spoon's tip
                dx, dy = self.world_to_dish(px, py, phi)
                rate = 150000.0 / (a1 - a0)
                _add_gauss(self.h, self.loose, self.rr, dx, dy, 8.0, rate * dt)
                self.poured += rate * dt

    # -- the picture
    def heights(self, i):
        """Heights, albedo and material masks of the dish square at frame i."""
        self.step_to(i)
        t = i / FPS; phi = self.phi(t)
        hp = np.concatenate([self.h, self.h[:, :1]], 1).astype(np.float32)
        mx = (self.aidx - phi / DT) % NT
        terr = cv2.remap(hp, mx, self.ridx, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        deg = -math.degrees(phi)
        M = cv2.getRotationMatrix2D((S / 2 - 0.5, S / 2 - 0.5), deg, 1.0)
        rot = lambda a: cv2.warpAffine(a, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        grain = rot(self.tex_grain + self.tex_foam)
        terr = terr + grain
        # the pile riding ahead of each half of the bar
        # its cross-section holds what it carries: up to HP_MAX tall at the angle of repose, wider (flatter) beyond that
        hpile = np.zeros((2, NR), np.float32); wpile = np.zeros((2, NR), np.float32)
        ker = np.exp(-0.5 * (np.arange(-54, 55) / 18.0) ** 2); ker /= ker.sum()
        for k in range(2):
            a = np.maximum(np.convolve(np.pad(self.c[k], 54, mode='edge'), ker, 'valid'), 0)
            hp_ = np.minimum(np.sqrt(2 * a * REPOSE * 0.8), 26.0)
            hpile[k] = hp_; wpile[k] = 2.4 * a / np.maximum(hp_, 1.0) + 3
        hh = hpile[self.band_half, self.band_ring]; wp = wpile[self.band_half, self.band_ring]
        d = np.clip(self.band_ahead, 0, None)
        u_ = np.clip(d / wp, 0, 1)
        pile = hh * (1 - u_ * u_) ** 1.6
        pile = pile * (1 + 0.12 * grain[self.band] / (abs(self.mat['grain']) + abs(self.mat['foam']) + 1e-3)) + 1.2 * grain[self.band] * (pile > 0.5)
        pile = np.maximum(pile, 0)
        top = LEVEL - 1.0 + pile + 0.4 * grain[self.band] - 14.0 * np.clip(1 - pile / 4.0, 0, 1)   # tapers into the grooves at its foot
        terr[self.band] = np.maximum(terr[self.band], top)
        mm = self.mat_m
        Hm = terr * mm + self.rim_h * (1 - mm)
        alb = np.empty((S, S, 3), np.float32)
        tint = 1 + 0.03 * rot(self.tex_tint)
        base = np.array(self.mat['alb'], np.float32)
        dish = np.array(self.mat['dish'], np.float32)
        under = self.mat.get('under'); show = None
        if under is not None:                                                  # the second colour, from UNDER_FROM px down (measured before the grain)
            show = np.clip((LEVEL - (terr - grain) - (UNDER_FROM - 5.5)) / 4.0, 0, 1).astype(np.float32)
        name = None
        if self.below == 'name' and self.disturb == 'scoop':                   # printed on the bottom: a dark plate, gold letters, turning with the dish
            deep = np.clip((LEVEL - (terr - grain) - 10.5) / 5.0, 0, 1).astype(np.float32)
            if not hasattr(self, 'plate') and t > self.carve[1] + .02 and deep.max() > .9: self.plate = self._plate(deep, phi)
            if hasattr(self, 'plate'): name = (deep, rot(self.plate))
        for ch in range(3):
            top_ = base[ch] if under is None else base[ch] * (1 - show) + under[ch] * show
            if name is not None: top_ = top_ * (1 - name[0]) + (PLATE[ch] * (1 - name[1]) + GOLD[ch] * name[1]) * name[0]
            alb[..., ch] = top_ * tint * mm + dish[ch] * self.dish_m + 0.012 * (1 - mm - self.dish_m)
        metal = np.zeros((S, S), np.float32)
        spec = (self.mat['sheen'] * mm + 0.25 * self.dish_m).astype(np.float32)
        sparkle = None
        if self.mat['spark'] > 0:
            sa = rot(self.spark_a); sp = rot(self.spark_p)
            sparkle = (sa * np.maximum(0, np.cos(sp + phi * 9)) ** 10 * mm).astype(np.float32)
        # the bar on top
        bm = self.bar_m
        Hs = Hm.copy()
        Hm = Hm * (1 - bm) + self.bar_h * bm
        Hs = np.maximum(Hs, self.bar_h * (bm > 0.5))
        for ch in range(3): alb[..., ch] = alb[..., ch] * (1 - bm) + 0.62 * bm
        metal = np.maximum(metal, bm)
        spec = spec * (1 - bm)
        return Hm, Hs, alb, metal, spec, sparkle, phi

    def _plate(self, deep, phi):
        """The letters on the dish's own map: in the hole the spoon really left, along its long side, the right way up while it can be seen."""
        n, lab, st, mid = cv2.connectedComponentsWithStats((deep > .5).astype(np.uint8)); k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); yy, xx = np.nonzero(lab == k); x, y = mid[k]; c = np.cov(np.stack([xx - x, yy - y])); w, v = np.linalg.eigh(c); ax = v[:, 1]; L, B = 4 * math.sqrt(w[1]), 4 * math.sqrt(w[0])
        a0 = math.degrees(math.atan2(ax[1], ax[0])); later = math.degrees(self.phi(self.carve[1] + .28 * self.rev) - self.phi(self.carve[1])); a0 += 180 * (abs((a0 + later + 180) % 360 - 180) > 90)      # of the two ways round, the one that is upright then
        im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); F = 'Montserrat-ExtraBold.ttf'; z = 140
        while z > 14 and (font(F, z).getlength('QUARTERS') > .86 * L or 1.95 * z > B * .98): z -= 1
        z0 = z
        while font(F, z0).getlength('CLOSE') < font(F, z).getlength('QUARTERS') and (z0 + z) * .95 < B * .98: z0 += 1
        d.text((x, y - z * .47), 'CLOSE', font=font(F, z0), fill=255, anchor='mm'); d.text((x, y + z0 * .47), 'QUARTERS', font=font(F, z), fill=255, anchor='mm')
        a = np.asarray(im, np.float32) / 255; a = cv2.warpAffine(a, cv2.getRotationMatrix2D((float(x), float(y)), -a0, 1.0), (S, S)); return cv2.warpAffine(a, cv2.getRotationMatrix2D((S / 2 - .5, S / 2 - .5), math.degrees(phi), 1.0), (S, S))

    def tool_layer(self, i, Hm, alb, metal, spec):
        """Draw the spoon or stylus into the height/albedo/metal maps; returns (its mask, its shadow on the rest)."""
        t = i / FPS
        st, tt = self.tool_at(t)
        if st is None: return None, None
        x, y, z, a = st
        ux, uy = math.cos(a), math.sin(a)
        if self.disturb in ('scoop', 'pour'):
            # load in the bowl: what was scooped, until it is dropped (scoop); the full spoon pouring out (pour)
            if self.disturb == 'scoop':
                load = self.taken if (tt >= self.carve[0] and tt < self.td + 0.1) else 0.0
                if tt >= self.td - 0.05: load *= max(0.0, 1 - (tt - (self.td - 0.05)) / 0.15)
            else:
                full = 150000.0
                load = full if tt < self.pour[0] else max(0.0, full * (1 - (tt - self.pour[0]) / (self.pour[1] - self.pour[0])))
            return self._spoon(x, y, z, ux, uy, load, Hm, alb, metal, spec)
        if self.disturb == 'stamp': return self._block(x, y, z, a, Hm, alb, metal, spec)
        if self.disturb == 'poke': return self._stylus(x, y, z, ux, uy, Hm, alb, metal, spec, tip=30.0)
        return self._stylus(x, y, z, ux, uy, Hm, alb, metal, spec)

    def _spoon(self, x, y, z, ux, uy, load, Hm, alb, metal, spec):
        ax, by = 86.0, 64.0
        yy, xx = self.light.yy, self.light.xx
        # a bounding box keeps it cheap
        x0, x1 = int(max(0, min(x - 90, x + 600 * ux - 40))), int(min(S, max(x + 90, x + 600 * ux + 40)))
        y0, y1 = int(max(0, min(y - 90, y + 600 * uy - 40))), int(min(S, max(y + 90, y + 600 * uy + 40)))
        if x1 <= x0 or y1 <= y0: return None, None
        X = xx[y0:y1, x0:x1] - x; Y = yy[y0:y1, x0:x1] - y
        u = (X * ux + Y * uy); v = (-X * uy + Y * ux)
        p = (u / ax) ** 2 + (v / by) ** 2
        bowl_m = np.clip((1 - np.sqrt(p)) * by + 0.5, 0, 1)
        lip = np.clip((np.sqrt(p) - 0.86) / 0.14, 0, 1)
        bowl_h = z + 16 * p ** 1.2 + 5 * lip
        # the handle: from the bowl's back, rising, tapering
        hl = 620.0
        tt = np.clip((u - ax * 0.8) / hl, 0, 1)
        wid = 13 - 4 * tt + 6 * np.clip((tt - 0.75) / 0.25, 0, 1)
        hm = np.clip(wid - np.abs(v) + 0.5, 0, 1) * (u > ax * 0.75) * (u < ax * 0.8 + hl)
        hh = z + 26 + 70 * tt + 3 * np.sqrt(np.clip(1 - (v / np.maximum(wid, 1)) ** 2, 0, 1))
        m = np.maximum(bowl_m, hm)
        sh_ = np.where(bowl_m >= hm, bowl_h, hh)
        loadm = None
        if load > 3000:
            mound = min(34.0, 3.2 * load ** (1 / 3))
            lp = np.clip(1 - p / 0.8, 0, 1)
            lh = z + 8 + mound * lp ** 0.7 + (self.tex_grain[y0:y1, x0:x1] * 1.5 + self.tex_foam[y0:y1, x0:x1]) * min(1.0, mound / 18)
            loadm = (lp > 0.02) & (lh > sh_)
            sh_ = np.where(loadm, lh, sh_)
        reg = (slice(y0, y1), slice(x0, x1))
        under = Hm[reg].copy()
        Hm[reg] = Hm[reg] * (1 - m) + sh_ * m
        metal[reg] = metal[reg] * (1 - m) + (m if loadm is None else m * (~loadm))
        spec[reg] = spec[reg] * (1 - m)
        for ch in range(3):
            a = 0.70 if loadm is None else np.where(loadm, self.mat['alb'][ch], 0.70)
            alb[reg][..., ch] = alb[reg][..., ch] * (1 - m) + a * m
        full = np.zeros((S, S), np.float32); full[reg] = m
        above = float(max(4.0, z - LEVEL + 10))
        shadow = soft_mask_shadow(full, above, S)
        # the handle is higher than the bowl: its shadow falls further (second, fainter pass)
        hfull = np.zeros((S, S), np.float32); hfull[reg] = hm * (tt > 0.3)
        shadow = shadow * soft_mask_shadow(hfull, above + 70, S) ** 0.6
        return full, shadow

    def _block(self, x, y, z, a, Hm, alb, metal, spec):
        """The stamp from above: a steel plate in its outline with a bevelled edge and a round knob; a little larger the
        higher it is held (it is nearer the camera)."""
        a2 = a + math.pi / 2; k = 1.0 + 0.0011 * max(0.0, z - LEVEL); half = STAMP_HALF * k; m_ = self.sdf.shape[0]
        ca, sa = math.cos(a2), math.sin(a2); X = self.light.xx - x; Y = self.light.yy - y
        u = ((X * ca + Y * sa) + half) / (2 * half) * (m_ - 1); v = ((-X * sa + Y * ca) + half) / (2 * half) * (m_ - 1)
        d = cv2.remap(self.sdf.astype(np.float32), u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=60.0) * k
        m = np.clip(0.5 - d, 0, 1).astype(np.float32)
        q = np.hypot(X, Y); knob = np.clip(34 * k - q + 0.5, 0, 1).astype(np.float32) * (m > 0.5 if self.stamp != 'moon' else 0)
        if self.stamp == 'flower': knob = knob * 0
        hh = z + 22 - 13 * np.clip(1 + d / 13, 0, 1) ** 2 + knob * (16 + 20 * np.sqrt(np.clip(1 - (q / (34 * k)) ** 2, 0, 1)))
        Hm[:] = Hm * (1 - m) + hh * m
        metal[:] = np.maximum(metal * (1 - m), 0.8 * m); spec[:] = spec * (1 - m)
        for ch, w in enumerate((0.60, 0.61, 0.64)): alb[..., ch] = alb[..., ch] * (1 - m) + w * m
        return m, soft_mask_shadow(m, float(max(4.0, z - LEVEL + 12)), S)

    def _stylus(self, x, y, z, ux, uy, Hm, alb, metal, spec, tip=0.0):
        ball = tip; tip = (x, y); far = (x + 700 * ux, y + 700 * uy)
        m, t, vv = capsule_mask(S, tip, far, 7.5, 13.0)
        hh = z + 9 + 160 * t + 6 * np.sqrt(np.clip(1 - vv * vv, 0, 1))
        if ball:                                                               # poke: a steel ball on the end of the rod
            q = np.hypot(self.light.xx - x, self.light.yy - y); bm = np.clip(ball - q + 0.5, 0, 1).astype(np.float32)
            hh = np.where(bm > 0, np.maximum(z + ball + ball * np.sqrt(np.clip(1 - (q / ball) ** 2, 0, 1)), 0), hh + ball); m = np.maximum(m, bm)
        Hm[:] = Hm * (1 - m) + hh * m
        metal[:] = np.maximum(metal * (1 - m), m); spec[:] = spec * (1 - m)
        for ch in range(3): alb[..., ch] = alb[..., ch] * (1 - m) + 0.66 * m
        # its shadow: the shaft's shadow moves away from the tip the higher it gets
        above = max(0.0, z - LEVEL + 9)
        hl = math.hypot(LX, LY)
        sx, sy = -LX / hl / LZ * hl, -LY / hl / LZ * hl
        s0 = (tip[0] + sx * above, tip[1] + sy * above); s1 = (far[0] + sx * (above + 160), far[1] + sy * (above + 160))
        sm = np.zeros((S, S), np.float32)
        cv2.line(sm, (int(s0[0]), int(s0[1])), (int(s1[0]), int(s1[1])), 1.0, 22, cv2.LINE_AA)
        if ball: cv2.circle(sm, (int(s0[0]), int(s0[1])), int(ball), 1.0, -1, cv2.LINE_AA)
        sm = cv2.GaussianBlur(sm, (0, 0), 3 + 0.12 * above)
        return m, 1 - 0.55 * np.clip(sm, 0, 1)

    def particles(self, img, i):
        """Pour: the falling grains around where the stream lands (drawn after the light, small and bright)."""
        if self.disturb != 'pour': return img
        t = i / FPS; st, tt = self.tool_at(t)
        if st is None or not (self.pour[0] <= tt <= self.pour[1]): return img
        x, y, z, a = st
        px, py = x - 58 * math.cos(a), y - 58 * math.sin(a)
        g = np.random.default_rng(i)
        n = 520
        rr_ = np.abs(g.normal(0, 13, n)); aa = g.uniform(0, 2 * np.pi, n)
        xs = px + rr_ * np.cos(aa); ys = py + rr_ * np.sin(aa)
        col = np.array(self.mat['alb'], np.float32) * 1.05 + 0.04
        hl = math.hypot(LX, LY)
        for k in range(n):
            hgt = g.uniform(0, 90)  # px above the surface
            sx, sy = int(xs[k] - LX / LZ * hgt), int(ys[k] - LY / LZ * hgt)
            if 1 <= sx < S - 1 and 1 <= sy < S - 1: img[sy - 1:sy + 1, sx - 1:sx + 1] *= 0.5
            ix, iy = int(xs[k]), int(ys[k])
            if 1 <= ix < S - 1 and 1 <= iy < S - 1:
                img[iy - 1:iy + 2, ix - 1:ix + 2] = img[iy - 1:iy + 2, ix - 1:ix + 2] * 0.25 + col * 0.75 * (0.85 + 0.3 * g.random())
        return img

    def picture(self, i):
        Hm, Hs, alb, metal, spec, sparkle, phi = self.heights(i)
        tm, tshadow = self.tool_layer(i, Hm, alb, metal, spec)
        extra = None
        if tm is not None:
            extra = tshadow * (1 - tm) + tm
            if self.disturb in ('stamp', 'poke'): Hs = np.where(tm > 0.5, LEVEL + 8, Hs)      # the tool does not wear the grooves' shadows
        sss = np.array(self.mat['sss'], np.float32)[None, None, :] * self.mat_m[..., None]
        out = self.light.shade(Hm, alb, spec, metal, sss, sparkle=sparkle, Hshadow=Hs, extra_shadow=extra)
        return self.particles(out, i)

    def plan(self):
        d = dict(material=self.mat_name, bar=self.bar, disturb=self.disturb, pattern=self.pattern, act2=None if self.act2 is None else round(self.act2 + self.tb, 3), turn_s=round(self.rev, 3),
                 disturb_at=round(self.tb, 3), settle=round(self.settle, 3), turns=round(self.T / self.rev, 2), taken=round(self.taken), poured=round(self.poured))
        if self.counter:
            d.update(seconds=round(self.T, 2), worst_at=round(self.peak / FPS, 2), full_at=None if self.full_at is None else round(self.full_at / FPS, 2),
                     hold_from=round(self.t_stop, 2), left_at_end=round(self.left, 4))
        return d


# ---------------------------------------------------------------------------------------------------- the video
def tonemap(x):
    """A soft shoulder so white foam in the key light stays white, not clipped flat."""
    x = np.maximum(x, 0)
    k = 0.78
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k))))


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.seed = seed
        self.slug = os.path.basename(os.path.normpath(song_dir))
        r = random.Random(seed); self.r = r
        self.scene_name = K.pick('scene', SCENES, r, weights=SCENE_ODDS)
        # the progress device and its length (groove only), on their own dice so every other knob comes out as before
        r4 = random.Random(seed * 17 + 9)
        self.progress = K.pick('progress', ['counter', 'none'], r4, weights=[1, 1])     # 5 : 1 until 2026-12-21: every post with numbers (n=49, 23 breakouts) is `none` and the counter had none yet, so they share the page evenly until it has
        self.length = K.pick('length', ['short', 'long'], r4, weights=[2, 1])
        if self.scene_name != 'groove': K.drop('progress'); K.drop('length'); self.progress = 'none'
        elif self.progress == 'none': K.drop('length')                    # the old loop has one length
        if self.progress == 'counter':
            # the clip's length is the knob's, not the section's: it runs on into the song as far as it needs (as
            # illusion_video.py does), so a 12-14 s or 35-45 s arc does not depend on nightly's cut or `join`
            end = song_seconds(song_dir)
            if self.length == 'long' and end - t0 < LENGTHS['long'][0]:
                print('satisfy: %.0f s of song left from %.1f s, too little for a long arc; made short' % (end - t0, t0), file=sys.stderr)
                self.length = 'short'; K.CHOSEN['length'] = 'short'       # recorded as what was made
            t1 = min(t0 + LENGTHS[self.length][1] + 0.05, end)
        else:
            t1 = min(t1, t0 + 24.0)
        a = audio.load(self.slug, t0, t1); self.n = a['n']
        self.spb = a['spb']
        self.beat_frames = sorted(f for _, f in a['beats'] if f >= -0.5)
        self.kicks = list(a['kicks']); self.snares = list(a['snares'])
        self.kick = audio.hits(a['kicks'], self.n, 7.0)
        self.bass = np.convolve(a['bass'], np.ones(5) / 5, 'same')
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.light = Light(S)
        r2 = random.Random(seed * 7 + 3)                                  # the scene's own dice
        self.scene = {'groove': Groove, 'ferro': Ferro, 'sisyphus': Sisyphus}[self.scene_name](self, r2)
        self.t0, self.t1 = t0, t0 + self.n / FPS
        r3 = random.Random(seed * 11 + 5)                                 # the line's own dice
        self.line = K.pick('line', ['top', 'none'], r3, weights=[3, 1])   # 2 : 1 until 2026-12-22: over 5,000 views with a line on 12 of 29, without on 3 of 20 (p = 0.06)
        bank = lines_bank(); opts = bank.get(self.scene_name, []) + bank.get('*', [])
        self.says = r3.choice(opts) if (self.line == 'top' and opts) else ''
        self.f_line, _ = fit_line(self.says, 'Figtree.ttf', 58, 900, floor=40); self.f_credit = font('DejaVuSansMono-Bold.ttf', 28)
        self.question = ''
        if self.progress == 'counter':
            # the question takes the top line's place (the `line` knob has no say, so it is not recorded)
            K.drop('line'); self.says = ''
            qb = linebank.load(QUESTIONS_FILE)
            self.question = linebank.fresh(qb.get('*', []) + qb.get(self.scene.disturb, []), 'petri_dish', 'question', random.Random(seed * 19 + 2))
            self.f_q, self.q_size = fit_line(self.question, 'Figtree.ttf', 67, 1000)      # ~3.5% of the frame's height
            self.f_num = font('Montserrat-ExtraBold.ttf', 124); self.f_lab = font('Figtree.ttf', 40)
            try: self.f_lab.set_variation_by_axes([600])
            except Exception: pass
        self._first = None
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        glow = np.exp(-(((xx * 4 - 470) / 720) ** 2 + ((yy * 4 - CY + 80) / 820) ** 2))
        self.bg = cv2.resize(glow * 0.035, (W, H))[..., None].astype(np.float32)
        self.times = []

    def draw(self, i):
        t = time.time()
        pic = self.scene.picture(i)
        out = np.repeat(self.bg, 3, 2).copy()
        if self.progress == 'counter':                                     # the dish at 90%, higher: room for the counter under it
            k = int(S * DISH_K); pic = cv2.resize(pic, (k, k), interpolation=cv2.INTER_AREA)
            x0 = (W - k) // 2; out[Q_DISH_TOP:Q_DISH_TOP + k, x0:x0 + k] = np.maximum(out[Q_DISH_TOP:Q_DISH_TOP + k, x0:x0 + k], pic)
        else:
            y0 = CY - S // 2
            out[y0:y0 + S] = np.maximum(out[y0:y0 + S], pic)
        out += np.random.default_rng(self.seed * 7919 + i).standard_normal((H, W, 1)).astype(np.float32) * 0.006   # a whisper of grain: no banding on the black
        img = (np.clip(tonemap(out), 0, 1) * 255 + 0.5).astype(np.uint8)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        if self.says:
            d.multiline_text((W / 2, 292), self.says, font=self.f_line, fill=(246, 246, 244), anchor='mm', align='center', spacing=10)
        if self.progress == 'counter': self.device(d, i)
        d.text((W / 2, 1476), self.credit, font=self.f_credit, fill=(170, 170, 172), anchor='mm')
        self.times.append(time.time() - t)
        return np.asarray(im)

    def device(self, d, i):
        """The progress device, on every frame: the question top-centre, the measured counter bottom-centre."""
        g = self.scene; f = min(i, len(g.pct) - 1); pct = int(g.pct[f])
        d.text((W / 2, Q_LINE_Y), self.question, font=self.f_q, fill=(246, 246, 244), anchor='mm')
        label = 'intact' if f < g.peak else 'repaired'
        fnt = self.f_num
        if g.full_at is not None and 0 <= f - g.full_at < 12:              # the number lands: a small swell over 0.4 s, nothing else moves
            fnt = font('Montserrat-ExtraBold.ttf', int(124 * (1 + 0.10 * math.sin(math.pi * (f - g.full_at) / 12))))
        done = pct >= 100 and f >= g.peak                                # green only for the finished repair, not the intact start
        d.text((W / 2, Q_NUM_Y), '%d%%' % pct, font=fnt, fill=(190, 255, 170) if done else (250, 250, 248), anchor='mm')
        d.text((W / 2, Q_LAB_Y), label, font=self.f_lab, fill=(200, 200, 202), anchor='mm')

    def frame(self, i):
        o = self.draw(i)
        if self.progress == 'counter': return o                            # no loop fade: it ends on the finished dish, held
        if i == 0: self._first = o.copy()
        if i >= self.n - LOOP and self._first is not None:
            a = (i - (self.n - LOOP) + 1) / (LOOP + 1)
            o = (o.astype(np.float32) * (1 - a) + self._first.astype(np.float32) * a).astype(np.uint8)
        return o

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [self.n - 1 if int(x) < 0 else min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = []
            for f in range(max(fs) + 1):
                if f in fs or f == 0:
                    im = self.frame(f)
                    if f in fs: ims.append(Image.fromarray(im).resize((540, 960), Image.LANCZOS))
                else: self.scene.step_to(f) if hasattr(self.scene, 'step_to') else None
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out)
            print('sheet', out, K.record()['knobs'], self.scene.plan(), 'n', self.n, 's/frame %.2f' % (np.mean(self.times) if self.times else 0)); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        t_start = time.time()
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, '%.2f s/frame' % ((time.time() - t_start) / (i + 1)), flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'simulated and lit in code (heightfield)'; rec['plan'] = self.scene.plan()
        rec['plan']['line'] = self.says
        if self.question: rec['plan']['question'] = self.question          # studio/linebank.py reads it back: no line twice in 60 days
        rec['plan']['s_per_frame'] = round((time.time() - t_start) / max(self.n, 1), 3)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


class Ferro:
    """Ferrofluid in a white dish over a magnet: a black mirror that grows spikes on the beat and lies flat again."""

    def __init__(self, v, r):
        self.v = v; self.r = r
        self.dish_name = K.pick('dish', sorted(DISHES), r)
        self.light = v.light
        spb = v.spb
        bpr = 8 if 3.2 <= 8 * spb <= 6.4 else (16 if 8 * spb < 3.2 else 4)
        self.bar_s = bpr * spb / 2                                     # one bar of four beats... (half of an 8-beat turn)
        L = v.n / FPS
        k = int(min(L, 15.5) // self.bar_s)
        if k * self.bar_s < 8.0: print('not rendered: %.1f s is too short' % L); sys.exit(3)
        v.n = int(round(k * self.bar_s * FPS)); self.T = v.n / FPS
        beats = [f / FPS for f in v.beat_frames if 1.0 * FPS <= f <= 2.6 * FPS] or [1.5]
        kicks = set(int(round(x)) for x in v.kicks)
        strong = [b for b in beats if any(abs(int(round(b * FPS)) - kf) <= 2 for kf in kicks)]
        self.tb = (strong or beats)[0]                                 # the spikes stand up on this beat
        self.tr = self.T - max(2.2, 4 * spb)                           # and lie back down from here
        self.orbit = r.uniform(90, 150); self.ph0 = r.uniform(0, 2 * np.pi)
        self.turns = max(1, int(round(self.T / (8 * spb)))) * r.choice([-1, 1])
        self.a = r.choice([58.0, 66.0])                                # the lattice spacing
        self.level = 16.0
        self.rim_h, self.dish_m, self.mat_m = dish_rim(S, self.level, self.level + 22, RM, RD)
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        self.X, self.Y = xx - S / 2 + 0.5, yy - S / 2 + 0.5
        self.rad = np.hypot(self.X, self.Y)
        self.menisc = 5.0 * np.exp(-(RM - self.rad).clip(0) / 9.0)    # the fluid climbs the wall a little
        self.kick = v.kick; self.bass = v.bass
        self.kf = sorted(int(round(x)) for x in v.kicks)

    def magnet(self, t):
        a = self.ph0 + 2 * np.pi * self.turns * t / self.T
        return self.orbit * math.cos(a), self.orbit * math.sin(a)

    def gain(self, i):
        """How hard the magnet pulls (0 = a flat mirror): up on the beat, riding the bass, down at the end."""
        t = i / FPS
        if t < self.tb: return 0.0
        up = 1 - math.exp(-(t - self.tb) / 0.07)
        down = 1.0 if t < self.tr else max(0.0, 1 - ease((t - self.tr) / (self.T - self.tr - 0.35)))
        b = float(self.bass[min(i, len(self.bass) - 1)]); k = float(self.kick[min(i, len(self.kick) - 1)])
        return up * down * (0.62 + 0.3 * b + 0.25 * k)

    def picture(self, i):
        t = i / FPS; g = self.gain(i)
        mx, my = self.magnet(t)
        X, Y = self.X - mx, self.Y - my
        a = self.a; hb = a * math.sqrt(3)
        # nearest point of the hexagonal lattice (two rectangular lattices), centred on the magnet
        i1 = np.round(X / a); j1 = np.round(Y / hb)
        p1x, p1y = i1 * a, j1 * hb
        i2 = np.round(X / a - 0.5); j2 = np.round(Y / hb - 0.5)
        p2x, p2y = (i2 + 0.5) * a, (j2 + 0.5) * hb
        d1 = (X - p1x) ** 2 + (Y - p1y) ** 2; d2 = (X - p2x) ** 2 + (Y - p2y) ** 2
        near = d1 < d2
        px = np.where(near, p1x, p2x); py = np.where(near, p1y, p2y); d = np.sqrt(np.minimum(d1, d2))
        # each spike's height from the field at its foot: strongest over the magnet, reaching further the stronger it pulls
        sig = 95 + 85 * g
        field = g * np.exp(-(px * px + py * py) / (2 * sig * sig))
        hk = np.clip(field - 0.1, 0, None) * 150
        rs = a * 0.5
        u = np.clip(d / rs, 0, 1)
        spike = hk * (1 - u) ** 2.7                                     # a cone with concave sides and a sharp wet tip
        # the bulge over the magnet before the spikes break out, and a ring on every kick while it is still a mirror
        dm = np.hypot(X, Y)
        hump = 4.0 * np.exp(-dm ** 2 / (2 * 120 ** 2)) * (0.3 + 0.7 * (1 - min(1.0, g * 3)))
        rip = np.zeros_like(dm)
        if g < 0.05 or t > self.tr:
            for kf in self.kf:
                dtk = t - kf / FPS
                if 0 <= dtk < 1.2:
                    rr_ = 260 * dtk
                    rip += 0.9 * np.exp(-dtk * 2.5) * np.sin((dm - rr_) * 0.12) * np.exp(-((dm - rr_) / 50) ** 2)
        vol = float(spike[self.rad < RM].mean())
        Hm = self.level - vol + spike + hump + rip + self.menisc
        mm = self.mat_m
        Hm = Hm * mm + self.rim_h * (1 - mm)
        dish = np.array(DISHES[self.dish_name], np.float32)
        alb = np.empty((S, S, 3), np.float32)
        for ch in range(3): alb[..., ch] = 0.02 * mm + dish[ch] * self.dish_m
        metal = (0.95 * mm).astype(np.float32)
        spec = (0.3 * self.dish_m).astype(np.float32)
        out = self.light.shade(Hm, alb, spec, metal, None, dark=mm, ao_k=0.03)
        return out

    def step_to(self, i): pass

    def plan(self):
        return dict(dish=self.dish_name, spikes_at=round(self.tb, 3), calm_from=round(self.tr, 3), lattice=self.a, orbit=round(self.orbit))


class Sisyphus:
    """A steel ball in a raked sand table draws a rose, one petal a beat (two on fast songs)."""

    def __init__(self, v, r):
        self.v = v; self.r = r
        self.mat_name = K.pick('material', sorted(MATERIALS), r, weights=[0 if 'under' in MATERIALS[m] else 3 if m == 'sand' else 2 for m in sorted(MATERIALS)])
        self.mat = MATERIALS[self.mat_name]
        self.light = v.light
        spb = v.spb
        per = 1 if spb >= 0.55 else 2                                  # beats a petal
        self.D = per * spb
        L = min(v.n / FPS, 16.0)
        P = int((L - 1.4) // self.D)
        P = max([p for p in (8, 10, 12, 14, 16, 18, 20, 24) if p <= P] or [0])
        if P < 8: print('not rendered: too short for 8 petals'); sys.exit(3)
        self.P = P
        f0 = v.beat_frames[0] / FPS if v.beat_frames else 0.0
        # each petal starts (the ball at the centre) on a beat; the first just before frame 0, so it is already moving
        self.t_start = f0 - math.ceil((f0 + 0.02) / spb) * spb
        self.t_end = self.t_start + P * self.D
        v.n = int(round(min(v.n / FPS, self.t_end + 1.6) * FPS)); self.T = v.n / FPS
        self.overlap = r.choice([1.6, 2.0])
        self.rb = 18.0; self.level = 22.0; self.R = RM - 30
        self.rot0 = r.uniform(0, 2 * np.pi)
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        X, Y = xx - S / 2 + 0.5, yy - S / 2 + 0.5
        rad = np.hypot(X, Y); th = np.arctan2(Y, X)
        pitch = 18.0
        ph = ((rad - pitch * (th + np.pi) / (2 * np.pi)) / pitch) % 1.0 - 0.5
        g = np.clip(1 - (2 * np.abs(ph) * pitch / 8.0) ** 2, 0, 1) ** 0.6
        self.h = (self.level - 4.5 * g * (rad > 10)).astype(np.float64)
        self.rim_h, self.dish_m, self.mat_m = dish_rim(S, self.level, self.level + 14, RM, RD)
        self.tex_grain = noise(S, 0.7, 21) * self.mat['grain'] + noise(S, 1.4, 22) * self.mat['foam']
        self.tex_tint = noise(S, 18, 23)
        if self.mat['spark'] > 0:
            g2 = np.random.default_rng(24)
            self.spark_a = cv2.GaussianBlur((g2.random((S, S)) > 0.9965).astype(np.float32) * self.mat['spark'], (0, 0), 0.6) * 9
        self.sim_t = None
        self.yy, self.xx = yy, xx

    def ball_at(self, t):
        """(x, y) of the ball (dish square px) at time t, or None before it starts."""
        if t < self.t_start: t = self.t_start
        t = min(t, self.t_end)
        k = min(int((t - self.t_start) // self.D), self.P - 1)
        tau = (t - self.t_start - k * self.D) / self.D
        tau = tau - 0.5 * math.sin(2 * np.pi * tau) / (2 * np.pi)      # slower at the centre (on the beat), fastest at the rim
        w = 2 * np.pi / self.P * self.overlap
        th = self.rot0 + 2 * np.pi * k / self.P + (tau - 0.5) * w
        rad = self.R * math.sin(np.pi * tau)
        return S / 2 + rad * math.cos(th), S / 2 + rad * math.sin(th)

    def step_to(self, i):
        t1 = i / FPS
        if self.sim_t is None: self.sim_t = self.t_start
        while self.sim_t < t1:
            x0, y0 = self.ball_at(self.sim_t)
            dt = 1.0 / FPS / 8
            x1, y1 = self.ball_at(self.sim_t + dt)
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2.5))
            for k in range(1, n + 1):
                _stamp_xy(self.h, x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, self.rb, self.level - 9.0)
            self.sim_t += dt

    def picture(self, i):
        self.step_to(i)
        t = i / FPS
        mm = self.mat_m
        terr = self.h.astype(np.float32) + self.tex_grain
        Hm = terr * mm + self.rim_h * (1 - mm)
        bx, by = self.ball_at(t)
        d2 = (self.xx - bx) ** 2 + (self.yy - by) ** 2
        bm = np.clip(self.rb - np.sqrt(d2) + 0.5, 0, 1)
        bh = self.level - 9.0 + self.rb + np.sqrt(np.clip(self.rb ** 2 - d2, 0, None))
        Hs = np.maximum(Hm, bh * (bm > 0.5))
        Hm = Hm * (1 - bm) + bh * bm
        alb = np.empty((S, S, 3), np.float32)
        tint = 1 + 0.03 * self.tex_tint
        base = np.array(self.mat['alb'], np.float32); dish = np.array(self.mat['dish'], np.float32)
        for ch in range(3): alb[..., ch] = (base[ch] * tint * mm + dish[ch] * self.dish_m) * (1 - bm) + 0.6 * bm
        spec = ((self.mat['sheen'] * mm + 0.25 * self.dish_m) * (1 - bm)).astype(np.float32)
        sparkle = None
        if self.mat['spark'] > 0:
            sparkle = (self.spark_a * mm * (1 - bm) * (0.6 + 0.4 * math.sin(t * 3))).astype(np.float32)
        sss = np.array(self.mat['sss'], np.float32)[None, None, :] * (mm * (1 - bm))[..., None]
        return self.light.shade(Hm, alb, spec, bm.astype(np.float32), sss, sparkle=sparkle, Hshadow=Hs)

    def plan(self):
        return dict(material=self.mat_name, petals=self.P, beats_a_petal=round(self.D / self.v.spb), overlap=self.overlap)


import opener as _opener
_opener.attach(Video, 'satisfy', lambda v: dict(scene=v.scene_name))      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)
_credit.attach(Video, 'satisfy')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)


def _static_camera(init):
    """With the progress device the camera never moves and nothing is laid over frame one: no opener (punch is a
    zoom, sweep a glint across the question), and the knob is left out of the record."""
    def __init__(self, *a, **k):
        init(self, *a, **k)
        if self.progress == 'counter': self.opener = None; K.drop('opener')
    return __init__
Video.__init__ = _static_camera(Video.__init__)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 46.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
