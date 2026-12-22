#!/usr/bin/env python3
"""The planes of a `flight` painting, cut once on a workstation and kept in the repo as small grey masks (the renderer
only reads them).

    python studio/flight/prep.py hunters PAINTING.jpg [CHECK.jpg]

PAINTING is the cropped picture (studio/flight/fetch.py). The outlines are drawn by hand in the coordinates of an
1,800 px wide copy of the uncropped scan; inside `trees`, everything over the open sky that is not sky colour is
branch, so even the twigs are cut out."""
import os, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); MW = 3000
CROP = (24, 37, 1758, 1274)                                  # of the 1,800 px copy: the panel without its frame edge


def hunters(img):
    h, w = img.shape[:2]; s = w / (CROP[2] - CROP[0]); X = lambda P: np.round((np.array(P, float) - CROP[:2]) * s).astype(np.int32)
    def poly(*Ps):
        m = np.zeros((h, w), np.uint8)
        for P in Ps: cv2.fillPoly(m, [X(P)], 255, cv2.LINE_AA)
        return m
    soft = lambda m, r: cv2.GaussianBlur(m, (0, 0), r)
    # --- trees: trunks by hand, branches by colour over the sky
    trunks = poly([(372, 28), (408, 28), (412, 250), (420, 330), (416, 400), (428, 420), (424, 640), (430, 900), (433, 1180), (436, 1200), (418, 1214), (372, 1214), (354, 1200), (360, 1100), (366, 900), (364, 640), (371, 480), (366, 380), (376, 330), (350, 270), (330, 150), (314, 28)],
                  [(560, 150), (600, 340), (612, 380), (640, 330), (652, 360), (640, 420), (645, 640), (650, 890), (600, 890), (599, 620), (605, 470), (598, 410), (556, 250)],
                  [(818, 300), (832, 300), (830, 430), (836, 640), (834, 1010), (820, 1018), (804, 1010), (806, 640), (818, 440)],
                  [(908, 520), (918, 520), (932, 660), (934, 860), (938, 1000), (916, 1000), (920, 830), (918, 660)],
                  [(28, 440), (48, 440), (54, 560), (52, 740), (60, 915), (34, 928), (32, 820), (22, 640)],
                  [(278, 330), (300, 330), (304, 440), (316, 520), (314, 640), (322, 742), (300, 742), (296, 620), (292, 470)])
    sky = poly([(24, 28), (1240, 28), (1240, 100), (1120, 372), (1040, 400), (960, 420), (740, 444), (560, 440), (440, 408), (300, 372), (170, 352), (150, 280), (110, 200), (24, 100)])
    f = img.astype(np.float32); k = int(.030 * w) | 1; q = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(q, cv2.COLOR_BGR2LAB); L, a = lab[..., 0], lab[..., 1]                                                           # the open sky is mid green: take its colour, close over the rest
    green = ((a < 122) & (L > 75) & (L < 150)).astype(np.float32); near = cv2.GaussianBlur(q.astype(np.float32) * green[..., None], (0, 0), 14) / np.maximum(cv2.GaussianBlur(green, (0, 0), 14), 1e-3)[..., None]
    near = cv2.resize(near, (w, h), interpolation=cv2.INTER_LINEAR); d = np.abs(f - near).max(2)
    twig = np.clip((d - 16) / 22, 0, 1) * 255; twig = np.minimum(twig, soft(sky, 2)).astype(np.uint8)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32); thin_ = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))) - g      # the fourth tree's boughs stand against the valley: thin and dark
    bough = np.minimum(np.clip((thin_ - 26) / 26, 0, 1) * 255, soft(poly([(846, 436), (1012, 436), (1016, 500), (960, 600), (940, 700), (926, 700), (904, 560), (880, 500)]), 3)).astype(np.uint8); twig = np.maximum(twig, bough)
    trees = np.maximum(soft(trunks, 1.2).astype(np.uint8), twig)
    bird = poly([(1200, 325), (1252, 306), (1272, 318), (1284, 350), (1266, 398), (1244, 400), (1240, 366), (1202, 344)])
    bird = np.minimum(np.clip((78 - g) / 22, 0, 1) * 255, soft(bird, 2)).astype(np.uint8); trees[poly([(1150, 280), (1300, 280), (1300, 420), (1150, 420)]) > 0] = 0
    # --- the pack: three hunters and the dogs, against snow by darkness, elsewhere by hand
    two = poly([(420, 690), (430, 684), (478, 742), (478, 722), (494, 716), (510, 716), (540, 736), (546, 764), (590, 812), (600, 850), (556, 846), (550, 900), (520, 962), (448, 950), (452, 860), (440, 800), (446, 762), (478, 744)],
               [(560, 916), (600, 896), (626, 880), (660, 884), (670, 920), (664, 944), (690, 990), (742, 1078), (736, 1086), (690, 1024), (640, 1036), (648, 1080), (640, 1130), (640, 1148), (606, 1150), (604, 1086), (560, 1084), (520, 1160), (498, 1156), (506, 1110), (536, 1060), (524, 1036), (544, 980)])
    dk = (np.clip((132 - g) / 26, 0, 1) * 255).astype(np.uint8); dk = cv2.morphologyEx(dk, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    two = np.minimum(cv2.dilate(two, np.ones((13, 13), np.uint8)), dk)                    # on snow the figure is whatever is dark near the outline
    men = np.maximum(two, poly([(648, 732), (656, 732), (736, 830), (752, 824), (764, 850), (756, 900), (736, 930), (744, 976), (730, 994), (716, 990), (716, 940), (690, 976), (676, 980), (704, 930), (690, 910), (700, 850)]))
    area = poly([(40, 880), (330, 870), (440, 940), (560, 960), (560, 1050), (470, 1070), (470, 1110), (350, 1230), (180, 1270), (40, 1270)])
    dark = np.clip((128 - g) / 30, 0, 1) * 255; dogs = np.minimum(cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), area)
    pack = np.maximum(soft(men, .9), soft(dogs, .8)).astype(np.uint8)
    # --- the snow hill they walk on, and the inn with its yard
    hill = poly([(10, 800), (330, 780), (372, 690), (430, 676), (520, 678), (604, 690), (640, 800), (690, 900), (752, 936), (806, 966), (850, 972), (930, 1000), (990, 1040), (1090, 1080), (1160, 1120), (1206, 1180), (1290, 1190), (1420, 1232), (1600, 1290), (10, 1290)])
    inn = poly([(10, 60), (24, 110), (180, 380), (186, 440), (238, 450), (238, 480), (232, 520), (300, 508), (366, 510), (470, 520), (500, 580), (560, 590), (594, 650), (600, 700), (430, 690), (372, 700), (372, 830), (10, 850)])
    # --- the gardens and roofs under the hill
    mid = poly([(560, 640), (640, 600), (690, 574), (720, 610), (760, 680), (800, 668), (880, 664), (918, 740), (1010, 770), (1068, 800), (1050, 850), (1030, 868), (1110, 870), (1130, 910), (1200, 880), (1270, 900), (1300, 980), (1310, 1100), (1340, 1200), (1420, 1240), (1300, 1290), (560, 1290)])
    valley = poly([(10, 446), (700, 446), (960, 432), (1200, 452), (1420, 470), (1500, 470), (1640, 500), (1800, 540), (1800, 1300), (10, 1300)])
    return dict(valley=soft(valley, 5), mid=soft(mid, 4), inn=soft(inn, 2), hill=soft(hill, 2.5), pack=pack, trees=trees, bird=bird)


if __name__ == '__main__':
    img = cv2.imread(sys.argv[2]); img = cv2.resize(img, (MW, int(round(MW * img.shape[0] / img.shape[1]))), interpolation=cv2.INTER_AREA)
    ms = globals()[sys.argv[1]](img)
    for k, m in ms.items(): cv2.imwrite(os.path.join(HERE, '%s_%s.png' % (sys.argv[1], k)), np.clip(m, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    if len(sys.argv) > 3:
        o = img.astype(np.float32); C = dict(valley=(200, 120, 0), mid=(0, 200, 0), inn=(200, 0, 200), hill=(0, 200, 255), pack=(0, 0, 255), trees=(255, 255, 0), bird=(0, 0, 255)); gm = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[..., None] * .55 + 60
        o = np.repeat(gm, 3, 2)
        for k, m in ms.items(): a = np.asarray(m, np.float32)[..., None] / 255 * .55; o = o * (1 - a) + np.array(C[k], np.float32) * a
        cv2.imwrite(sys.argv[3], o)
