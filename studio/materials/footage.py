"""The materials on real footage: a picture and a mask of the people in it go in, a painted frame comes out.

    from materials.footage import Painter
    P = Painter('felt')                          # vinyl stitch sushi chalk lava xray balloon circuit felt
    out = P(frame, mask, t)                      # frame: HxWx3 BGR uint8, mask: HxW (0-255 or 0-1), t: seconds; out: 1920x1080 BGR uint8

back='world' (default): the people stand in the material's own moving world. back='photo': the room behind them is painted too.
keep: how much of the picture's own colour stays (0 = the material's colours for skin, cloth, hair; 1 = the picture's).
parts: an HxW map of part numbers if you have one (1 skin, 2 hair, 4 jacket, 5 wool, 6 yellow, 7 jeans, 8 red, 14 green, 17 dark cloth; 0 = guess);
without it each pixel is taken for the part whose colour is nearest, smoothed over about 1% of the width.
The mask is blown up like a pillow for the light, so a clean mask matters more than a sharp picture. One Painter a process; frames in any order."""
import math
import numpy as np, cv2
import gl
from . import film as F, rig as R

W, H = F.W, F.H
PARTS = {1: (242, 185, 140), 4: (154, 84, 38), 5: (240, 232, 214), 6: (245, 190, 40), 7: (52, 98, 170), 8: (214, 52, 46), 14: (112, 134, 64), 17: (38, 38, 50)}      # RGB; hair is found by height
MERGE = '''layout(location=0) out vec4 oN; layout(location=1) out vec4 oL; layout(location=2) out vec4 oS; uniform vec2 uR; uniform sampler2D wN,wL,wS,pN,pL;
void main(){ ivec2 i=ivec2(gl_FragCoord.xy); vec4 a=texelFetch(pN,i,0), b=texelFetch(pL,i,0); if(b.w>0.){ oN=a; oL=b; oS=vec4(1.,1.,a.z*0.+.8,0.); } else { oN=texelFetch(wN,i,0); oL=texelFetch(wL,i,0); oS=texelFetch(wS,i,0); } }'''


def fit(im, interp=cv2.INTER_AREA):
    """Any size to 1080x1920, filled and cropped to the middle."""
    h, w = im.shape[:2]; k = max(W / w, H / h); im = cv2.resize(im, (int(round(w * k)), int(round(h * k))), interpolation=interp if k < 1 else cv2.INTER_LINEAR); h, w = im.shape[:2]; x, y = (w - W) // 2, (h - H) // 2; return im[y:y + H, x:x + W]


def guess(img, m):
    """Which part each pixel of the people is, from its colour; dark or brown at the top of the figure is hair."""
    s = cv2.GaussianBlur(img, (0, 0), 7); q = cv2.resize(s, (W // 4, H // 4), interpolation=cv2.INTER_AREA); lab = cv2.cvtColor(q.astype('f4') / 255, cv2.COLOR_BGR2LAB); ids = list(PARTS); pal = cv2.cvtColor(np.array([[c[::-1] for c in PARTS.values()]], 'f4') / 255, cv2.COLOR_BGR2LAB)[0]
    d = ((lab[:, :, None] - pal) ** 2 * np.array([.35, 1, 1], 'f4')).sum(-1); d = np.stack([cv2.GaussianBlur(d[:, :, i], (0, 0), 2.5) for i in range(len(ids))], -1); p = np.array(ids, np.uint8)[d.argmin(-1)]; mm = cv2.resize(m, (W // 4, H // 4)) > .5
    n, lb, st, _ = cv2.connectedComponentsWithStats(mm.astype(np.uint8))
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a > 400: top = (lb == i) & (np.arange(H // 4)[:, None] < y + .24 * h) & (lab[:, :, 0] < 42); p[top] = 2
    return cv2.resize(p, (W, H), interpolation=cv2.INTER_NEAREST)


class Painter:
    def __init__(s, material, back='world', keep=None, camera=None):
        s.mat, s.back, s.name = F.Mat(material), back, material; s.keep = {'stitch': .8, 'chalk': .35, 'felt': .7, 'vinyl': .7, 'balloon': .55}.get(material, .4) if keep is None else keep; s.camera = camera or (lambda t: (.10 * math.sin(t * .7), .08, 5.2, 1.75, 0., 2.2))
        c = gl.context(); s.merge = F.Pass(MERGE, W, H, 3, 'f4'); s.fx = F.Pass(F._read('fxaa.glsl'), W, H); s.tn, s.tl, s.tp, s.tw = c.texture((W, H), 4, dtype='f4'), c.texture((W, H), 4, dtype='f4'), c.texture((W, H), 4, dtype='f4'), c.texture((4, 4), 2, dtype='f4')
        for t in (s.tn, s.tl, s.tp, s.tw): t.repeat_x = t.repeat_y = False
    def __call__(s, img, mask, t=0., parts=None):
        img = fit(img); m = fit(np.asarray(mask, 'f4') / (255. if np.asarray(mask).max() > 1.5 else 1.)); on = m > .5; yaw, pit, dist, ty, roll, fl = s.camera(t); B = R.ry(yaw) @ R.rx(-pit); f, r, u = B @ np.array([0, 0, -1.]), B[:, 0], B[:, 1]; co = np.array([0, ty, 0]) - f * dist
        # the figure as a pillow: thick in the middle, round at the edge, with a little relief from the picture's own light
        d = cv2.distanceTransform(on.astype(np.uint8), cv2.DIST_L2, 5); Rr = .075 * W; h = np.sqrt(np.clip(1 - (1 - np.minimum(d / Rr, 1)) ** 2, 0, 1)) * Rr; h = cv2.GaussianBlur(h, (0, 0), 5); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype('f4'); h += .22 * (cv2.GaussianBlur(g, (0, 0), 3) - cv2.GaussianBlur(g, (0, 0), 26))
        nx, ny = -cv2.Sobel(h, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(h, cv2.CV_32F, 0, 1, scale=.125); nz = np.ones_like(nx) * .8; q = 1 / np.sqrt(nx * nx + ny * ny + nz * nz); N = (nx * q)[..., None] * r + (ny * q)[..., None] * u - (nz * q)[..., None] * f
        ys, xs = np.nonzero(on); y0, y1, cx = (ys.min(), ys.max() + 1, xs.mean()) if len(ys) else (0, H, W / 2); k = 2.2 / max(y1 - y0, 200); X, Y = np.meshgrid((np.arange(W, dtype='f4') - cx) * k, (y1 - np.arange(H, dtype='f4')) * k); pt = guess(img, m) if parts is None else fit(np.asarray(parts, np.uint8), cv2.INTER_NEAREST)
        pid = np.where(on, np.maximum(pt, 1), 5 if s.back == 'photo' else 0).astype('f4'); Tn = np.dstack([N, np.where(on, dist, dist + 1.5)]).astype('f4'); Tl = np.dstack([X, Y, h * k, pid]).astype('f4')
        if s.name == 'xray':                                    # no skeleton to be had from a mask: the deepest line of each limb glows as the bone
            core = np.clip((d - cv2.GaussianBlur(d, (0, 0), 14)) / np.maximum(d, 1) * 3.2, 0, 1) * on; det = np.clip((cv2.GaussianBlur(g, (0, 0), 2) - cv2.GaussianBlur(g, (0, 0), 30)) / 60, -.6, 1); Tn = np.dstack([np.clip(h * k * 5 + .5 * det, 0, None) * on, core * .16 + .16 * np.clip(det, 0, 1) * on, 0 * h, 0 * h + 1]).astype('f4'); Tl = np.dstack([0 * h, 0 * h, 0 * h, pid]).astype('f4')
        up = lambda tx, a: tx.write(np.ascontiguousarray(a[::-1]).tobytes()); up(s.tn, Tn); up(s.tl, Tl); up(s.tp, np.dstack([(img[:, :, ::-1].astype('f4') / 255) ** 2.2, m]))
        far = np.full((30, 3), -900., 'f4'); I = np.eye(3)
        for i in (1, 2, 4, 5, 7, 8, 10, 11, 13, 14): far[[i, i + 15]] += [0, .3, 0]
        U = dict(uT=t, uS=4.5 * t, uBeat=0., uCo=co, uCr=r, uCu=u, uCf=f, uFl=fl, J=far, HD=np.stack([I, I]), TR=np.stack([I, I]), FD=np.tile([0, 0, 1.], (4, 1)), EY=np.zeros((2, 4)), MO=np.zeros((2, 4)), uBall=np.array([0, -900., 0, 1.]), uRoll=0., uBF=I, uBE=np.zeros(4), uCurl=R.curls(t), uTc=co, uTr=r, uTu=u, uTn=-f, uTs=(1., 1.), uTd=0., uConeOn=1.,
                 uKind=0, uP=0., uN=1, uMine=0, uA0=np.array([W / 2, H / 2]), uA1=np.array([W / 2, H / 2]), uA2=np.array([W * .5, H * .62]))
        M = s.mat; c = M.cone(dict(U, uConeOn=0., uR=(M.cone.w, M.cone.h)), dict(uTxt=s.tw)); w = M.geo(dict(U, uR=(W, H)), dict(uTxt=s.tw, uCone=c[0])); z = s.merge(dict(uR=(W, H)), dict(wN=w[0], wL=w[1], wS=w[2], pN=s.tn, pL=s.tl)); o = M.look(dict(U, uR=(W, H), uPhoK=float(s.keep)), dict(gN=z[0], gL=z[1], gS=z[2], uPho=s.tp))
        o[0].filter = (9729, 9729); s.fx(dict(uR=(W, H)), dict(uI=o[0])); a = s.fx.read(); g = a[:, :, 3:]; im = a[:, :, :3]
        if g.max() > .01 and s.name in ('lava', 'circuit', 'xray'): q = cv2.GaussianBlur(cv2.resize(im * g, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 9); im = im + cv2.resize(q, (W, H)) * .8
        return (np.clip(im, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8)
