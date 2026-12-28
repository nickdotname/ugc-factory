"""What a finished video looks like, for booking (src/cli.py): its print (eight tiny frames, src/lookalike.py), so a page never
shows two that look the same within a week, and its colour. The colour a finished video reads as ('purple dark'), from six small frames: written into its recipe by nightly.py
(`colour`), used at booking so two posts in a row are not the same colour (src/variety.py colour_of)."""
import os, subprocess, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import lookalike, variety

FRAMES = 6


def frames_of(path, frames, w, h):
    """`frames` raw RGB frames, evenly spread, w x h: a seek each, not a decode of the whole film."""
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True, timeout=30).stdout.strip())
    return b''.join(subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', '%.2f' % (d * (k + .5) / frames), '-i', path, '-frames:v', '1', '-vf', 'scale=%d:%d:flags=area' % (w, h), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                   capture_output=True, timeout=60).stdout for k in range(frames))


def colour(path, frames=FRAMES):
    """'' when the file cannot be read: a video is never lost over its colour."""
    try: return variety.colour_of(frames_of(path, frames, 36, 64))
    except (OSError, ValueError, subprocess.SubprocessError): return ''


def print_of(path):
    """The video's print (src/lookalike.py), '' when the file cannot be read: it is then never taken for a copy."""
    try: return lookalike.pack(frames_of(path, lookalike.FRAMES, lookalike.WIDTH, lookalike.HEIGHT))
    except (OSError, ValueError, subprocess.SubprocessError): return ''


if __name__ == '__main__':
    for p in sys.argv[1:]: print(colour(p), p)
