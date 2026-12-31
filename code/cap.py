"""cap.py FRAMES OUT.mp4 : captions (white, the word being said yellow, every curse big and red) and the sound"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
T = json.load(open('times.json')); FP = '/tmp/lock-c1/fonts/TitanOne-Regular.ttf'; F = ImageFont.truetype(FP, 88); G = ImageFont.truetype(FP, 118); hk = T['hk']; SUNG = [('Walk', 54.75), ('to', 54.99), ('the', 55.13), ('Uber', 55.27), ('talking', 55.59), ('about', 55.91), ('the', 56.17), ('next', 56.31), ('date', 56.63), ('Got', 57.03), ('a', 57.21), ('full', 57.29), ('platter', 57.57), ('yeah', 57.95), ("I'm", 58.13), ('eating', 58.25), ('from', 58.47), ('the', 58.65), ('best', 58.79), ('plate', 59.11), ("I'm", 59.59), ('the', 59.75), ('main', 59.89), ('show', 60.19), ('yeah', 60.43), ('I', 60.55), ('show', 60.71), ('up', 60.93), ('to', 61.03), ('the', 61.13), ('set', 61.31), ('late', 61.61)]
bad = lambda s: any(k in s.lower() for k in ('***', '*t', 'goddamn'))
W = [(k, q, a, b) for k, q, a, b in T['W']]
i = 0
while i < len(W): # "$4 .99"
    if W[i][1] == '$4': W[i] = (W[i][0], '$4.99' + ('?' if '?' in W[i + 1][1] else ''), W[i][2], W[i + 1][3]); W.pop(i + 1)
    i += 1
C, cur = [], []
for j, x in enumerate(W):
    cur.append(x); n = W[j + 1] if j + 1 < len(W) else None
    if n is None or n[0] != x[0] or x[1][-1] in '.,?:' or len(cur) >= 4 or sum(len(q[1]) + 1 for q in cur) > 15 or n[2] - x[3] > .35: C.append(cur); cur = []
S = [('s', q, hk + a - 54.72, 0) for q, a in SUNG]; C += [S[a:b] for a, b in ((0, 4), (4, 6), (6, 9), (9, 13), (13, 16), (16, 20), (20, 24), (24, 28), (28, 32))]
def card(g, k):
    im = Image.new('RGBA', (1080, 460), (0, 0, 0, 0)); d = ImageDraw.Draw(im); L = [[]]; x = 0
    for j, q in enumerate(g):
        s = q[1].upper().rstrip('.,:'); f = G if bad(s) else F; l = d.textlength(s, font=f)
        if L[-1] and x + 26 + l > 900: L.append([]); x = 0
        L[-1].append((j, s, f, l)); x += l + 26
    y = 150 if len(L) == 1 else 60
    for r in L:
        x = (1080 - sum(q[3] for q in r) - 26 * (len(r) - 1)) / 2
        for j, s, f, l in r: d.text((x, y + (0 if f is F else -18)), s, font=f, fill=(255, 40, 48) if bad(s) else (255, 222, 40) if j <= k else (255, 255, 255), stroke_width=14, stroke_fill=(22, 10, 40)); x += l + 26
        y += 118
    return np.asarray(im).astype('f4')
ev = []
for n, g in enumerate(C):
    e = min(C[n + 1][0][2] - .05, (g[-1][3] or T['end']) + .35) if n + 1 < len(C) else T['end']
    for j, q in enumerate(g): ev.append((q[2] - .05, g[j + 1][2] - .05 if j + 1 < len(g) else e, card(g, j), bad(q[1])))
def main(d, out):
    N = int(T['end'] * 24); ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '24', '-i', '-', '-i', 's.wav', '-vf', 'fps=30,scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(N):
        im = cv2.imread(os.path.join(d, '%04d.jpg' % f)); im = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_LANCZOS4); im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0).astype('f4'); t = f / 24
        for a, b, c, z in ev:
            if a <= t < b:
                if z and t - a < .12: k = 1 + .22 * (1 - (t - a) / .12); c = cv2.warpAffine(c, cv2.getRotationMatrix2D((540, 230), 4 * (1 - (t - a) / .12), k), (1080, 460))
                al = c[..., 3:] / 255; im[1090:1550] = im[1090:1550] * (1 - al) + c[..., 2::-1] * al
        ff.stdin.write((im + .5).clip(0, 255).astype('u1').tobytes())
    ff.stdin.close(); print(ff.wait())
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
