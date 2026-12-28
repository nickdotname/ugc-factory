#!/usr/bin/env python3
"""nostalgia.hub.vhs `marbleplay` (2026-12-28, a sample until Dylan has seen it): one marble plays the song on a wooden run in a child's bedroom, and jumps the
gap where the song drops; the gate opens and some eight hundred others come down everything.

    python studio/marbleplay_video.py CHUNKS_DIR OUT.mp4        (joins c*.mp4 made by .github/workflows/marble_try.yml, or by scene.py)

22.07 s, Won't Be the Same Again from 12.209 s. The run is designed from the song's hits (studio/marbleplay/design.py: every eighth is a bar, a cup, a bell or
a drum), built, lit and simulated in Blender (scene.py; pour.npz is the simulated pour) and finished here: colour, the line, the credit, the song
as it is on the record. Nothing is added to the sound."""
import glob, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'marbleplay'))
import design as D
from onewait import font, fit, HEAD
W, H, N = 1080, 1920, 662
LINE = 'one marble.\nwill it make the gap?'
LOOK = 'scale=%d:%d:flags=lanczos,eq=contrast=1.07:saturation=1.22:gamma=.97,unsharp=5:5:.35' % (W, H)


def words(path, text, size, y):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); sh = Image.new('L', (W, H)); s = ImageDraw.Draw(sh); f = font(HEAD, size) if '\n' in text else fit(text, 'DejaVuSansMono-Bold.ttf', size, 830); k = dict(font=f, anchor='mm', align='center', **(dict(spacing=6) if '\n' in text else {}))
    s.text((W / 2, y + 3), text, fill=230, stroke_width=5 if size > 40 else 3, **k); sh = sh.filter(ImageFilter.GaussianBlur(6 if size > 40 else 3)); im.paste((18, 22, 34, 255), (0, 0), sh); im.putalpha(sh); d = ImageDraw.Draw(im); d.text((W / 2, y), text, fill=(255, 255, 255, 255), stroke_width=4 if size > 40 else 2, stroke_fill=(24, 30, 48, 255), **k); im.save(path)


def main():
    src, out = sys.argv[1], sys.argv[2]; t = tempfile.mkdtemp(prefix='marbleplay-'); song = os.path.join(HERE, 'songs', 'wont-be-the-same-again', 'master.ogg'); parts = sorted(glob.glob(os.path.join(src, 'c*.mp4'))); open(t + '/l.txt', 'w').write(''.join("file '%s'\n" % os.path.abspath(p) for p in parts)); words(t + '/a.png', LINE, 76, 330); words(t + '/b.png', "\u266a Won't Be the Same Again \u00b7 Close Quarters", 28, 1486); dur = N / 30
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', t + '/l.txt', '-loop', '1', '-framerate', '30', '-t', '4', '-i', t + '/a.png', '-i', t + '/b.png', '-ss', '%.4f' % D.T0, '-t', '%.4f' % dur, '-i', song, '-filter_complex', "[0:v]%s[v];[1:v]format=rgba,fade=t=out:st=3.3:d=0.35:alpha=1[a];[v][a]overlay=0:0:eof_action=pass[x];[x][2:v]overlay=0:0,format=yuv420p[o];[3:a]afade=t=in:d=0.01,afade=t=out:st=%.3f:d=0.02[s]" % (LOOK, dur - .02), '-map', '[o]', '-map', '[s]', '-frames:v', str(N), '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-maxrate', '16M', '-bufsize', '32M', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True)
    n = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip().strip(',')); print('done', out, n, 'frames of', N, '' if n == N else 'SHORT')


if __name__ == '__main__': main()
