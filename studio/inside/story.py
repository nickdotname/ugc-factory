"""What's really inside a song? (@how.does.that): a knife halves 16 bars of Won't Be the Same Again again and again, and what plays is exactly the piece that is left, looped.
Everything here is arithmetic on the record: 140.0 beats a minute, so 16 bars = 64 beats = 27.42857 s = 1,209,600 samples at 44.1 kHz; n cuts leave 1,209,600 / 2**n."""
import os, subprocess
import numpy as np
SONG = 'wont-be-the-same-again'; HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, '..', 'songs', SONG)
BEAT = 60 / 140; SR, CD = 48000, 44100; START = .20863 + 201 * BEAT          # the record's second where the 16 bars begin: "I'm crying" (the bar line by drums and chord changes)
WHOLE = 64 * BEAT; TOP = 21
STAY = [2, 2, 3, 8, 8, 4, 4, 3, 3, 2, 2, 2, 2, 2, 2, 2, 1.5, 1.5, 1, 2, 3, 4]          # beats each piece is left alone: 64 in all
CUT = np.cumsum(STAY)[:-1] * BEAT                            # when the knife lands, cut 1 first
SLAM = sum(STAY) * BEAT; MUSIC = 20; DUR = SLAM + MUSIC * BEAT; FPS = 30; N = round(DUR * FPS)
RIGHT = {7}                                                  # the half that is kept: the left one, but at cut 7 the right (the snare)
def size(n): return WHOLE / 2 ** n
def begin(n):
    """where the piece starts, in seconds from START"""
    return sum(size(k) for k in RIGHT if k <= n)
def level(t): return int(np.searchsorted(CUT, t + 1e-9, 'right'))
def hz(n): return 1 / size(n)
def samples(n): return size(n) * CD


def label(n):
    """what the picture says: (how much is left, in plain words). Every number is size(n), hz(n) or samples(n)"""
    ms = size(n) * 1000; f = hz(n)
    a = ['16 bars', '8 bars', '4 bars', '2 bars', '1 bar', '2 beats', '1 beat', 'half a beat', '107 ms', '54 ms', '27 ms', '13 ms', '6.7 ms', '3.3 ms', '1.7 ms', '0.84 ms', '0.42 ms', '0.21 ms', '0.10 ms', '0.05 ms', '1 sample', '0'][n]
    b = ['27.4 seconds', '13.7 seconds', '6.9 seconds', '3.4 seconds', '1.7 seconds', '0.86 seconds', '0.43 seconds', 'one snare hit', 'half a snare hit', 'just the smack', '37 times a second: a buzz', '75 times a second: a low note', 'a note: 149 Hz', 'an octave up: 299 Hz', '597 Hz', '1,195 Hz', '2,389 Hz', '4,779 Hz', '9,557 Hz', '19,115 Hz: too high for most ears', 'one number. no sound.', 'nothing in here'][n]
    return a, b


def pcm(name, t, d, sr=SR, ch=2):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.6f' % t, '-t', '%.6f' % (d + .05), '-i', os.path.join(DIR, name), '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, ch); return y[:int(round(d * sr))].astype('f8')
