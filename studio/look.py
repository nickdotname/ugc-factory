"""The colour a finished video reads as ('purple dark'), from six small frames: written into its recipe by nightly.py
(`colour`), used at booking so two posts in a row are not the same colour (src/variety.py colour_of)."""
import os, subprocess, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import variety

FRAMES = 6


def colour(path, frames=FRAMES):
    """'' when the file cannot be read: a video is never lost over its colour."""
    try:
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True, timeout=30).stdout.strip())
        rgb = b''
        for k in range(frames):              # six seeks, not a decode of the whole film
            rgb += subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', '%.2f' % (d * (k + .5) / frames), '-i', path, '-frames:v', '1', '-vf', 'scale=36:64:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  capture_output=True, timeout=60).stdout
        return variety.colour_of(rgb)
    except (OSError, ValueError, subprocess.SubprocessError): return ''


if __name__ == '__main__':
    for p in sys.argv[1:]: print(colour(p), p)
