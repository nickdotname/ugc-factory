"""The Starry Night, Vincent van Gogh, June 1889 (Museum of Modern Art, New York; public domain, the Google Art Project scan on
Wikimedia Commons): the valley behind the picture, cut out of the scan in layers.

Picture points are in a 1500-wide copy of the scan. The eye stands EYE metres over the village green, level with the foot of the hills
(CY); x right, y up, z into the picture, metres. Every piece is upright and faces the eye, so from the eye it is the scan, stroke for
stroke; what the picture does not show behind it is painted in bake_night.py. What may be said: there are 11 stars and a moon; the big
white one low by the cypress is the morning star (to Theo, about 2 June 1889, letter 777: "nothing but the morning star, which looked
very big"); the church has no light on. The star falling into the village is ours."""
import numpy as np

FILE = 'File:Van Gogh - Starry Night - Google Art Project.jpg'          # on Wikimedia Commons (bake_night.fetch)
W, H = 1500, 1188
F, CX, CY, EYE = 1400.0, 750.0, 880.0, 10.9
SKY = 165.0
STAR = (535, 632, 118)                                     # the morning star: x, y, how far its rings go
STARS = [(163, 53, 72), (347, 42, 40), (517, 48, 56), (617, 80, 40), (355, 210, 58), (913, 105, 78), (1060, 277, 66), (489, 387, 42), (67, 537, 38), (200, 570, 46), STAR]
MOON = (1372, 205, 175); SWIRLS = [(770, 385, 215, 1), (1005, 560, 120, 1)]
CANVAS = (-500, -1500, 2000, 1000)                         # the sky that is painted: x0, y0, x1, y1


def ray(x, y, z): return ((x - CX) / F * z, EYE - (y - CY) / F * z, z)
def base(z): return CY + F * EYE / z                       # the picture row where something z away meets the ground
def seen(p): return np.array([p[0] / p[2] * F + CX, CY - (p[1] - EYE) / p[2] * F])


# name, z, thickness, puff, the way its strokes run ('h' along, 'v' up, 'c' curls), its outline (closed; the last side runs on down to the ground by itself)
def down(z, top): b = base(z) + 1.5; return top + [(top[-1][0], b), (top[0][0], b)]


LAYERS = [
    ('ridge', 160, 0, 0, 'h', down(160, [(1000, 800), (1050, 772), (1100, 747), (1180, 732), (1260, 706), (1308, 697), (1318, 664), (1360, 650), (1372, 622), (1430, 606), (1500, 598), (1800, 590)])),
    ('hills', 152, 0, 0, 'h', down(152, [(-300, 830), (0, 850), (60, 850), (110, 872), (170, 888), (230, 880), (400, 880), (545, 868), (600, 832), (640, 816), (682, 812), (722, 831), (745, 833), (800, 813), (850, 782), (900, 753), (960, 742), (1020, 740), (1062, 751), (1100, 786), (1150, 810), (1300, 830), (1800, 850)])),
    ('slope', 144, 0, 0, 'h', down(144, [(840, 893), (900, 884), (960, 870), (1040, 822), (1100, 796), (1200, 771), (1290, 746), (1332, 728), (1500, 722), (1800, 715)])),
    ('field', 134, 0, 0, 'h', down(134, [(-300, 870), (0, 885), (90, 905), (200, 895), (330, 900), (560, 886), (640, 892), (700, 903), (800, 925)])),
    ('grove0', 127, .8, .9, 'c', down(127, [(640, 905), (690, 878), (730, 888), (790, 880), (835, 905), (900, 893), (950, 912), (1010, 900), (1055, 868), (1090, 852), (1130, 862), (1175, 840), (1220, 846), (1262, 850), (1330, 846), (1370, 858), (1430, 838), (1500, 845), (1750, 835)])),
    ('grove1', 114, .8, 1.1, 'c', down(114, [(890, 925), (940, 935), (1000, 915), (1060, 905), (1120, 925), (1180, 912), (1250, 905), (1300, 925), (1360, 928), (1400, 905), (1450, 915), (1500, 935), (1750, 930)])),
    ('lefthouse', 104, 1, .1, 'h', down(104, [(-250, 960), (0, 950), (100, 1000), (120, 975), (180, 975), (230, 1000), (330, 1000)])),
    ('red', 97, 2, .1, 'h', down(97, [(598, 985), (650, 978), (697, 975), (702, 1000), (700, 1020)])),
    ('church', 95, 5, .0, 'v', [(845, 748), (851, 748), (858, 860), (868, 928), (884, 936), (879, 950), (892, 985), (896, 1043), (838, 1050), (800, 1040), (738, 1040), (737, 1010), (752, 990), (736, 978), (756, 964), (780, 966), (793, 942), (824, 976), (842, 966), (847, 946), (837, 936), (843, 860)]),
    ('grove2', 101, .8, 1.0, 'c', down(101, [(1100, 985), (1180, 975), (1240, 985), (1330, 990), (1400, 960), (1500, 965), (1750, 960)])),
    ('small', 91, 2, .1, 'v', down(91, [(702, 1012), (712, 994), (738, 996), (746, 1012)])),
    ('lit', 88, 2.5, .1, 'v', down(88, [(998, 1002), (1022, 984), (1060, 984), (1098, 972), (1140, 988), (1142, 1020)])),
    ('bush0', 86, .8, .8, 'c', down(86, [(655, 1050), (690, 1030), (720, 1036), (760, 1028), (800, 1040), (845, 1048), (870, 1062)])),
    ('row', 81, 2.5, .1, 'h', down(81, [(1090, 1030), (1130, 1022), (1200, 1028), (1255, 1016), (1262, 1040)])),
    ('row2', 74, 2.5, .1, 'h', down(74, [(1196, 1040), (1260, 1030), (1345, 1040), (1352, 1070)])),
    ('barn', 66, 3, .1, 'v', down(66, [(848, 1090), (862, 1052), (940, 1040), (956, 1035), (978, 1086), (975, 1100)])),
    ('bush1', 69, .8, .7, 'c', down(69, [(985, 1075), (1040, 1055), (1090, 1065), (1130, 1050), (1190, 1075)])),
    ('stripe', 51, 3, .1, 'v', down(51, [(904, 1160), (932, 1102), (1045, 1086), (1082, 1112), (1040, 1150)])),
    ('white', 47.5, 3, .1, 'v', down(47.5, [(1004, 1180), (1045, 1126), (1146, 1114), (1180, 1168)])),
    ('tree', 55, .8, .8, 'c', down(55, [(1145, 1120), (1165, 1085), (1210, 1072), (1250, 1100), (1256, 1140)])),
    ('right', 47, .8, .8, 'c', down(47, [(1330, 1130), (1345, 1085), (1400, 1055), (1450, 1080), (1500, 1070), (1750, 1080)])),
    ('leftbush', 46, .8, .8, 'c', down(46, [(-250, 1070), (0, 1075), (60, 1060), (110, 1085), (150, 1048), (200, 1062), (260, 1110)])),
    ('cypress', 26, .6, 1.5, 'v', down(26, [(186, 1010), (195, 940), (225, 880), (222, 780), (216, 700), (222, 640), (243, 596), (232, 500), (221, 372), (240, 420), (252, 470), (262, 470), (264, 378), (280, 372), (286, 310), (272, 270), (278, 130), (290, 75), (298, 60), (298, 90), (308, 130), (296, 230), (300, 310), (328, 350), (334, 480), (356, 500), (362, 590), (370, 640), (382, 720), (392, 690), (402, 740), (412, 850), (424, 740), (443, 694), (452, 740), (490, 800), (545, 850), (568, 890), (575, 960), (600, 965), (645, 920), (655, 922), (622, 970), (602, 1000), (620, 1040), (668, 1090), (692, 1150)])),
]
DOORS = [[(782, 1026), (781, 994), (790, 984), (799, 994), (800, 1027)], [(857, 1030), (858, 1000), (864, 990), (871, 1000), (872, 1030)]]                 # dark in the painting, both of them


def lane(z): return 4.2 + 3.2 * np.sin(z / 24.0 + 1.1) * np.clip((92 - z) / 60, 0, 1)            # the way to the church door


def under():
    """More of the same bushes, low enough to stand under the bottom edge of the picture: seen only from inside. (layer, x, z, scale, flip)"""
    r = np.random.RandomState(12); out = []; high = dict(tree=6.6, right=6.4, leftbush=5.9); wide = dict(tree=4.4, right=14, leftbush=16); out += [('leftbush', -7.5, 24.4, .62, 1, 3), ('right', -2.6, 24.7, .42, 1, 2)]
    for _ in range(4000):
        n = list(high)[r.randint(3)]; z = r.uniform(5, 40); x = r.uniform(-24, 28); room = EYE - .235 * z; s = r.uniform(.22, .62)
        if high[n] * s > room * .92 or z > 41: continue
        w = wide[n] * s / 2
        if abs(x - lane(z)) < w + 1.4 or any(abs(x - a) < (w + b) * .75 and abs(z - c) < 3 for a, b, c in [(q[1], q[5], q[2]) for q in out]): continue
        out.append((n, x, z, s, 1 if r.uniform() < .5 else -1, w))
        if len(out) >= 34: break
    return out
