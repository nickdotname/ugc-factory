"""cap.py FRAMES OUT.mp4 : loud colours, small subtitles in two languages, crushed like a tenth copy"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
T = json.load(open('times.json')); at = T['at']; sh = T['shift']; EN = ImageFont.truetype('/tmp/lock-c1/fonts/Inter-Bold.otf', 27); ZH = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 29, index=2) if os.path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc') else ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc', 29, index=2)
LN = dict(a=("This is my son.", "这是我儿子。"), b=("There's a worm in his ear.", "他耳朵里有条虫。"), c=("It sings.", "它会唱歌。"), d=("What does it sing?", "它唱什么？"), e=("The same song. Since November.", "同一首歌。从十一月开始。"), f=("Let me hear it.", "让我听听。"), g=("That's pretty good.", "还挺好听的。"), h=("What's it like in there?", "里面怎么样？"), i=("Close quarters.", "挺挤的。"), j=("Dad. You have one too.", "爸，你也有一条。"))
S = [(at[k][0] - .04, at[k][1] + .28, *v) for k, v in LN.items()] + [(103.50 + sh, 105.74 + sh, "Stuck in my own head like it's treason,", "困在自己的脑子里，像叛国一样"), (105.76 + sh, 107.74 + sh, "still thinkin' 'bout stress while I'm breathing", "呼吸的时候还在想压力"), (107.78 + sh, 109.36 + sh, "Can't go outside, it be freezing", "出不了门，外面太冷了")]
def sub(en, zh):
    im = Image.new('RGBA', (540, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = EN
    while d.textlength(en, font=f) > 470: f = ImageFont.truetype('/tmp/lock-c1/fonts/Inter-Bold.otf', f.size - 1)
    d.text((270, 34), en, font=f, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0)); d.text((270, 72), zh, font=ZH, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0)); return np.asarray(im).astype('f4')
S = [(a, b, sub(e, z)) for a, b, e, z in S]
def look(im, t):
    im = cv2.resize(im, (540, 960), interpolation=cv2.INTER_CUBIC).astype('f4'); g = im.mean(2, keepdims=True); im = (g + (im - g) * 1.34 - 128) * 1.10 + 132; r = np.random.default_rng(int(t * 24)); im += r.normal(0, 7, im.shape[:2])[..., None]
    for a, b, c in S:
        if a <= t < b: al = c[..., 3:] / 255; im[655:775] = im[655:775] * (1 - al) + c[..., 2::-1] * al
    im = cv2.resize(im.clip(0, 255).astype('u1'), (342, 608), interpolation=cv2.INTER_AREA); im = cv2.addWeighted(im, 1.7, cv2.GaussianBlur(im, (0, 0), 1.1), -.7, 0); im = cv2.imdecode(cv2.imencode('.jpg', im, [1, 24])[1], 1); return cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_CUBIC)
if __name__ == '__main__':
    d, out = sys.argv[1:3]
    if out.endswith('.png'): cv2.imwrite(out, np.hstack([cv2.resize(look(cv2.imread(os.path.join(d, x)), int(x[:4]) / 24), (360, 640)) for x in sorted(os.listdir(d))[:int(sys.argv[3])]])); sys.exit()
    N = int(T['end'] * 24); ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '24', '-i', '-', '-i', 's.wav', '-vf', 'fps=30,scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(N): ff.stdin.write(look(cv2.imread(os.path.join(d, '%04d.jpg' % f)), f / 24).tobytes())
    ff.stdin.close(); print(ff.wait())
