#!/usr/bin/env python3
"""Line art for fourier.reveal's guess-the-face videos, made once on a workstation (not on Actions): the Informative
Drawings line model (Chan, Durand, Isola, CVPR 2022; MIT; the "lineart" weights sk_model.pth from
lllyasviel/Annotators on Hugging Face) turns a public-domain portrait into a pen drawing. The drawing is cleaned
(specks removed) and saved as studio/csviz/faces/<key>.png, which is all the renderer reads.

    python studio/csviz/faceprep.py KEY X0,Y0,X1,Y1 [HEIGHT]    (the picture from studio/art's library; crop as fractions)
Needs torch and the weights at /tmp/lineart_models/sk_model.pth."""
import os, sys, json
import torch, torch.nn as nn, numpy as np, cv2
class RB(nn.Module):
    def __init__(s, c):
        super().__init__(); s.conv_block = nn.Sequential(nn.ReflectionPad2d(1), nn.Conv2d(c, c, 3), nn.InstanceNorm2d(c), nn.ReLU(inplace=True), nn.ReflectionPad2d(1), nn.Conv2d(c, c, 3), nn.InstanceNorm2d(c))
    def forward(s, x): return x + s.conv_block(x)
class G(nn.Module):
    def __init__(s, inc=3, outc=1, n=3):
        super().__init__()
        s.model0 = nn.Sequential(nn.ReflectionPad2d(3), nn.Conv2d(inc, 64, 7), nn.InstanceNorm2d(64), nn.ReLU(inplace=True))
        m = []; i, o = 64, 128
        for _ in range(2): m += [nn.Conv2d(i, o, 3, stride=2, padding=1), nn.InstanceNorm2d(o), nn.ReLU(inplace=True)]; i, o = o, o * 2
        s.model1 = nn.Sequential(*m)
        s.model2 = nn.Sequential(*[RB(i) for _ in range(n)])
        m = []; o = i // 2
        for _ in range(2): m += [nn.ConvTranspose2d(i, o, 3, stride=2, padding=1, output_padding=1), nn.InstanceNorm2d(o), nn.ReLU(inplace=True)]; i, o = o, o // 2
        s.model3 = nn.Sequential(*m)
        s.model4 = nn.Sequential(nn.ReflectionPad2d(3), nn.Conv2d(64, outc, 7), nn.Sigmoid())
    def forward(s, x): return s.model4(s.model3(s.model2(s.model1(s.model0(x)))))


INK = float(os.environ.get('CQ_FACE_INK', 0.8))


def run(key, box, H=900):
    net = G(); net.load_state_dict(torch.load('/tmp/lineart_models/sk_model.pth', map_location='cpu')); net.eval()
    here = os.path.dirname(os.path.abspath(__file__))
    lib = {w['key']: w for w in json.load(open(os.path.join(here, '..', 'art', 'index.json')))['works']}
    im = cv2.imread(os.path.join('/tmp/cq_art', lib[key]['asset'])); hh, ww = im.shape[:2]
    crop = im[int(box[1] * hh):int(box[3] * hh), int(box[0] * ww):int(box[2] * ww)]
    crop = cv2.resize(crop, (int(crop.shape[1] * H / crop.shape[0]) // 8 * 8, H), interpolation=cv2.INTER_AREA)
    x = torch.from_numpy(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)).float().permute(2, 0, 1)[None] / 255.0
    with torch.no_grad(): y = net(x)[0, 0].numpy()
    sys.path.insert(0, os.path.join(here, '..')); import salient
    m = salient.mask(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)) > 0.5               # the sitter, not the wall behind
    m = cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    ink = ((y < INK) & m).astype(np.uint8)                                  # dark enough to be a line, on the sitter
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 30   # specks (background dots, paint texture) go
    clean = np.where(keep[lab], 0, 255).astype(np.uint8)
    out = os.path.join(here, 'faces', key.replace(':', '_') + '.png'); os.makedirs(os.path.dirname(out), exist_ok=True)
    cv2.imwrite(out, clean); cv2.imwrite(out[:-4] + '_crop.jpg', crop, [cv2.IMWRITE_JPEG_QUALITY, 70])
    print(out, clean.shape, (clean == 0).mean())


if __name__ == '__main__':
    run(sys.argv[1], [float(v) for v in sys.argv[2].split(',')], int(sys.argv[3]) if len(sys.argv) > 3 else 900)
