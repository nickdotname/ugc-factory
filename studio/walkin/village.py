"""The Starry Night, Vincent van Gogh, June 1889 (Museum of Modern Art, New York; public domain, the Google Art Project scan on
Wikimedia Commons): the valley behind the picture, cut out of the scan in layers.

Picture points are in a 1500-wide copy of the scan. The eye stands EYE metres over the village green, level with the foot of the hills
(CY); x right, y up, z into the picture, metres. Every piece is upright and faces the eye, so from the eye it is the scan, stroke for
stroke; what the picture does not show behind it is painted in bake_night.py. What may be said: there are 11 stars and a moon; the big
white one low by the cypress is the morning star (to Theo, about 2 June 1889, letter 777: "nothing but the morning star, which looked
very big"); the church has no light on. The star falling into the village is ours."""
import math
import numpy as np

FILE = 'File:Van Gogh - Starry Night - Google Art Project.jpg'          # on Wikimedia Commons (bake_night.fetch)
W, H = 1500, 1188
F, CX, CY, EYE = 1400.0, 750.0, 880.0, 10.9
SKY = 165.0
STAR = (535, 632, 118)                                     # the morning star: x, y, how far its rings go
STARS = [(163, 53, 72), (347, 42, 40), (517, 48, 56), (617, 80, 40), (355, 210, 58), (913, 105, 78), (1060, 277, 66), (489, 387, 42), (67, 537, 38), (200, 570, 46), STAR]
MOON = (1372, 205, 175); SWIRLS = [(770, 385, 215, 1), (1005, 560, 120, 1)]
PAD = (450, 1600)                                          # how far the ground's own copy of the picture goes on, to the sides and down
GROUND = (100.0, (1.6, 164.0))                             # half its width; its depth (metres)
CANVAS = (-500, -2100, 2000, 1000)                         # the sky that is painted: x0, y0, x1, y1


def ray(x, y, z): return ((x - CX) / F * z, EYE - (y - CY) / F * z, z)
def base(z): return CY + F * EYE / z                       # the picture row where something z away meets the ground
def seen(p): return np.array([p[0] / p[2] * F + CX, CY - (p[1] - EYE) / p[2] * F])


# name, z, thickness, puff, the way its strokes run ('h' along, 'v' up, 'c' curls), its outline (closed)
def down(z, top): b = base(z) + 1.5; return top + [(top[-1][0], b), (top[0][0], b)]


def leafy(z, top, lobe=30, amp=6):
    """The outline of a grove: what he drew of its top, in scallops, and round sides down to a narrower foot (nothing he drew: behind other things)."""
    b = base(z) + 1.5; (x0, y0), (x1, y1) = top[0], top[-1]; h0, h1 = b - y0, b - y1; k = min(.45, 60 / max(20, x1 - x0)) * (x1 - x0); r = np.random.RandomState(int(z * 10))
    p = [(x0 + .30 * k, b), (x0 + .05 * k, b - .22 * h0), (x0 - .10 * k, b - .55 * h0)] + top + [(x1 + .10 * k, b - .55 * h1), (x1 - .05 * k, b - .22 * h1), (x1 - .30 * k, b)]; p = np.float32(p); out = []
    for q0, q1 in zip(p[:-1], p[1:]):
        d = q1 - q0; L = float(np.hypot(*d)); n = max(1, round(L / lobe)); nrm = np.array([d[1], -d[0]]) / max(L, 1e-6)
        for i in range(n):
            a = amp * r.uniform(.5, 1.3)
            for u in (0, .25, .5, .75): out.append(tuple(q0 + d * (i + u) / n + nrm * a * math.sin(math.pi * u)))
    m = max(4, int((x1 - x0 - .6 * k) / 16)); return out + [(x1 - .30 * k - (x1 - x0 - .60 * k) * i / m, b - (r.uniform(3, 9) if i % 2 else 0)) for i in range(m)]                 # and an uneven foot


# the cypress stands on the ground: under the picture's edge it widens like a flame turned over, and ends in roots and grass
FOOT = [(700, 1186), (714, 1240), (706, 1290), (722, 1340), (716, 1385), (735, 1420), (738, 1452), (745, 1467), (722, 1467), (714, 1457), (706, 1453), (699, 1459), (694, 1467), (678, 1467), (668, 1457), (659, 1452), (651, 1459), (646, 1467), (626, 1467), (620, 1454), (613, 1448), (607, 1456), (603, 1467), (589, 1467), (576, 1449), (562, 1441), (551, 1452), (543, 1467), (515, 1467), (503, 1456), (491, 1451), (480, 1458), (473, 1467), (447, 1467), (437, 1455), (426, 1450), (417, 1458), (411, 1467), (390, 1467), (382, 1457), (375, 1453), (368, 1459), (364, 1467), (348, 1467), (340, 1447), (332, 1438), (325, 1451), (321, 1467), (305, 1467), (292, 1448), (279, 1440), (268, 1452), (261, 1467), (234, 1467), (222, 1456), (209, 1452), (198, 1458), (191, 1467), (140, 1467), (131, 1440), (162, 1360), (150, 1310), (172, 1262), (164, 1210), (184, 1150), (190, 1080)]
LAYERS = [
    ('ridge', 160, 0, 0, 'h', down(160, [(960, 830), (1050, 772), (1100, 747), (1180, 732), (1260, 706), (1308, 697), (1318, 664), (1360, 650), (1372, 622), (1430, 606), (1500, 598), (1600, 604), (1720, 640), (1860, 632), (2020, 690), (2300, 720)])),
    ('hills', 152, 0, 0, 'h', down(152, [(-900, 800), (-760, 772), (-600, 790), (-470, 838), (-330, 812), (-190, 796), (-80, 830), (0, 850), (60, 850), (110, 872), (170, 888), (230, 872), (300, 850), (380, 838), (460, 842), (520, 858), (545, 868), (600, 832), (640, 816), (682, 812), (722, 831), (745, 833), (800, 813), (850, 782), (900, 753), (960, 742), (1020, 740), (1062, 751), (1100, 786), (1150, 810), (1300, 830), (1800, 850), (2300, 840)])),
    ('slope', 144, 0, 0, 'h', down(144, [(700, 984), (745, 956), (785, 930), (815, 908), (840, 893), (900, 884), (960, 870), (1040, 822), (1100, 796), (1200, 771), (1290, 746), (1332, 728), (1500, 722), (1660, 730), (1850, 772), (2050, 768), (2300, 800)])),
    ('field', 134, 0, 0, 'h', down(134, [(-900, 880), (-640, 868), (-420, 888), (-200, 868), (0, 885), (90, 905), (200, 895), (330, 900), (560, 886), (640, 892), (700, 903), (780, 920), (850, 944), (920, 962), (985, 990)])),
    ('grove0', 127, .8, .9, 'c', leafy(127, [(640, 905), (690, 878), (730, 888), (790, 880), (835, 905), (900, 893), (950, 912), (1010, 900), (1055, 868), (1090, 852), (1130, 862), (1175, 840), (1220, 846), (1262, 850), (1330, 846), (1370, 858), (1430, 838), (1500, 845), (1620, 850), (1750, 835), (1900, 855), (2100, 846)])),
    ('grove1', 114, .8, 1.1, 'c', leafy(114, [(890, 925), (940, 935), (1000, 915), (1060, 905), (1120, 925), (1180, 912), (1250, 905), (1300, 925), (1360, 928), (1400, 905), (1450, 915), (1500, 935), (1750, 930)])),
    ('lefthouse', 104, 1, .1, 'h', down(104, [(-250, 960), (0, 950), (100, 1000), (120, 975), (180, 975), (230, 1000), (330, 1000)])),
    ('red', 97, 2, .1, 'h', down(97, [(598, 985), (650, 978), (697, 975), (702, 1000), (700, 1020)])),
    ('church', 95, 5, .0, 'v', [(845, 748), (851, 748), (858, 860), (868, 928), (884, 936), (879, 950), (892, 985), (896, 1043), (838, 1050), (800, 1040), (738, 1040), (737, 1010), (752, 990), (736, 978), (756, 964), (780, 966), (793, 942), (824, 976), (842, 966), (847, 946), (837, 936), (843, 860)]),
    ('grove2', 101, .8, 1.0, 'c', leafy(101, [(1100, 985), (1180, 975), (1240, 985), (1330, 990), (1400, 960), (1500, 965), (1750, 960)])),
    ('small', 91, 2, .1, 'v', down(91, [(702, 1012), (712, 994), (738, 996), (746, 1012)])),
    ('lit', 88, 2.5, .1, 'v', down(88, [(998, 1002), (1022, 984), (1060, 984), (1098, 972), (1140, 988), (1142, 1020)])),
    ('bush0', 86, .8, .8, 'c', leafy(86, [(655, 1050), (690, 1030), (720, 1036), (760, 1028), (800, 1040), (845, 1048), (870, 1062)])),
    ('row', 81, 2.5, .1, 'h', down(81, [(1090, 1030), (1130, 1022), (1200, 1028), (1255, 1016), (1262, 1040)])),
    ('row2', 74, 2.5, .1, 'h', down(74, [(1196, 1040), (1260, 1030), (1345, 1040), (1352, 1070)])),
    ('barn', 66, 3, .1, 'v', down(66, [(848, 1090), (862, 1052), (940, 1040), (956, 1035), (978, 1086), (975, 1100)])),
    ('bush1', 69, .8, .7, 'c', leafy(69, [(985, 1075), (1040, 1055), (1090, 1065), (1130, 1050), (1190, 1075)])),
    ('stripe', 51, 3, .1, 'v', down(51, [(904, 1160), (932, 1102), (1045, 1086), (1082, 1112), (1040, 1150)])),
    ('white', 47.5, 3, .1, 'v', down(47.5, [(1004, 1180), (1045, 1126), (1146, 1114), (1180, 1168)])),
    ('tree', 55, .8, .8, 'c', leafy(55, [(1145, 1120), (1165, 1085), (1210, 1072), (1250, 1100), (1256, 1140)])),
    ('right', 47, .8, .8, 'c', leafy(47, [(1330, 1130), (1345, 1085), (1400, 1055), (1450, 1080), (1500, 1070), (1750, 1080)])),
    ('leftbush', 46, .8, .8, 'c', leafy(46, [(-250, 1070), (0, 1075), (60, 1060), (110, 1085), (150, 1048), (200, 1062), (260, 1110)])),
    ('cypress', 26, .6, 1.5, 'v', [(186, 1010), (195, 940), (225, 880), (222, 780), (216, 700), (222, 640), (243, 596), (232, 500), (221, 372), (240, 420), (252, 470), (262, 470), (264, 378), (280, 372), (286, 310), (272, 270), (278, 130), (290, 75), (298, 60), (298, 90), (308, 130), (296, 230), (300, 310), (328, 350), (334, 480), (356, 500), (362, 590), (370, 640), (382, 720), (392, 690), (402, 740), (412, 850), (424, 740), (443, 694), (452, 740), (490, 800), (545, 850), (568, 890), (575, 960), (600, 965), (645, 920), (655, 922), (622, 970), (602, 1000), (620, 1040), (668, 1090), (692, 1150)] + FOOT),
]
DOORS = [[(782, 1026), (781, 994), (790, 984), (799, 994), (800, 1027)], [(857, 1030), (858, 1000), (864, 990), (871, 1000), (872, 1030)]]                 # dark in the painting, both of them


def lane(z): return 4.2 - 2.1 * np.exp(-((z - 60) / 15) ** 2) + 3.0 * np.sin(z / 24.0 + 1.1) * np.clip((56 - z) / 36, 0, 1)            # the way to the church door


KIT = dict(shrub0=(3.4, 2.0), shrub1=(2.4, 1.5), shrub2=(4.6, 2.4), tree0=(5.4, 5.6), tree1=(4.2, 4.4), tree2=(7.4, 5.0), hedge0=(11, 1.7), hedge1=(8, 1.4), cyp0=(2.3, 8.6), cyp1=(1.8, 6.6)                )                # what we planted ourselves, in his paint: width, height (metres)
GRAIN = dict(shrub=26., tree=21., hedge=24., cyp=24.)                                                           # picture points a metre on their own canvases


def size(n): p = next(l for l in LAYERS if l[0] == n); xs = [max(0, min(W, q[0])) for q in p[5]]; return (max(xs) - min(xs)) / F * p[1], EYE - (min(q[1] for q in p[5]) - CY) / F * p[1]
WALK = [(-2, 0), (.6, 17), (1.0, 34), (.3, 53), (.8, 63), (1.8, 70), (4.2, 76)]
NEAR = (-7.0, 13.0, 48.0, 97.0)                            # the ground we fly low over: painted a second time, twice as fine (x0, x1, z0, z1)               # where the camera goes: nothing stands in its way


def props():
    """What stands where outside the picture: (name, x, z, scale, flip). The nearest of it is under the picture's lower edge, the rest rises while we go in."""
    r = np.random.RandomState(21); out = []; foot = []
    for n, z, th, puff, way, p in LAYERS[4:]: xs = [q[0] for q in p]; foot.append(((min(xs) - CX) / F * z, (max(xs) - CX) / F * z, z - 1, z + th + 1))
    walk = lambda z: np.interp(z, [q[1] for q in WALK], [q[0] for q in WALK])
    def put(n, x, z, s=1.0, f=1, gap=.4, clear=2.2, free=False):
        w = (KIT[n] if n in KIT else size(n))[0] * s / 2; hgt = (KIT[n] if n in KIT else size(n))[1] * s
        if z < 96 and (abs(x - lane(z)) < w + 1.9 or (z < 78 and hgt > .8 and abs(x - walk(z)) < w + (clear if hgt < 3 else 6.5))): return 0
        if any(a - .3 < x + w and b + .3 > x - w and c - .8 < z < d + 1.2 for a, b, c, d in foot): return 0
        if any(abs(x - q[1]) < (w + q[5]) * (1 - gap) and abs(z - q[2]) < 1.7 for q in out): return 0
        if z < 46 and hgt > (EYE - .235 * z) * 1.0: return 0
        if not free and 84 < z < 122 and -3 < x < 13: return 0                                # the star's nest and the church stay clear
        if not free and 58 < z < 125 and -10 < x < 15 and hgt > 2.6: return 0                 # and the view of it
        out.append((n, x, z, s, f, w)); return 1
    for n, x, z, s, f in (('lit', -17, 93, 1.15, -1), ('red', -25, 100, 1.1, 1), ('white', -33, 88, 1.25, 1), ('row', -44, 97, 1.1, -1), ('stripe', -21, 79, 1.15, -1), ('barn', -39, 76, 1.2, 1), ('lit', -52, 84, 1.2, 1), ('red', -13.5, 109, 1.1, -1), ('small', -29, 111, 1.5, 1), ('white', -48, 112, 1.2, -1), ('lit', 25, 70, 1.1, 1), ('stripe', 31, 78, 1.1, 1), ('row2', 38, 90, 1.1, -1), ('white', 27, 60, 1.05, -1), ('red', 45, 80, 1.1, 1), ('lit', -26, 62, 1.1, -1), ('barn', 40, 66, 1.1, -1)): put(n, x, z, s, f)
    for i in range(7): put(('tree1', 'tree0', 'tree2')[i % 3], -9.5 + i * 3.5, 124.4 + (i % 2) * .7, (.95, .80, .84)[i % 3], 1 if i % 2 else -1, .6, free=True)          # behind the church, before the first grove
    for i in range(24): put(('tree2', 'tree0', 'tree1')[i % 3], -78 + i * 6.6 + r.uniform(-1.5, 1.5), 129.5 + r.uniform(-1.5, 2), r.uniform(.95, 1.35), 1 if r.randint(2) else -1, .55)          # along the foot of the hills
    for x0, x1, z in ((-62, -16, 119), (-70, -34, 104), (-60, -20, 70), (-46, -9, 56), (-30, -4, 41), (20, 66, 104), (22, 60, 54), (14, 40, 41)):                                                            # hedges between the fields
        x = x0
        while x < x1: n = 'hedge%d' % r.randint(2); s = r.uniform(.85, 1.15); put(n, x, z + 1.2 * math.sin(x * .13) + r.uniform(-.3, .3), s, 1 if r.randint(2) else -1, .15); x += KIT[n][0] * s * .86
    want = dict(tree=62, shrub=70, cyp=12)
    for k, m in want.items():
        got = 0
        for _ in range(6000):
            n = str(r.choice([q for q in KIT if q.startswith(k)])); z = r.uniform(28 if k == 'shrub' else 44, 126); x = r.uniform(-.62, .62) * (z * .8 + 26)
            got += put(n, x, z, r.uniform(.75, 1.25), 1 if r.randint(2) else -1)
            if got >= m: break
    return out
