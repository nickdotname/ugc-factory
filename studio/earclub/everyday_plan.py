"""The timetables of the two everyday sights, shared by the Blender side (everyday.py) and the finish (everyday_film.py). Frames at 30 a second."""
import math
FPS = 30
# beds: Prologue: Before, beats of .5455 s from 64.368 s; the drop is 69.278 s = beat 9
BEAT = 60 / 110; BEDS = dict(song='prologue', start=64.368, frames=round(25 * BEAT * FPS)); RED = (6.8, 9.0); BLUE = (14.9, 17.0); HOME = (22.4, 24.5)      # in beats: take-off, landing
# tiles: Epilogue: Dismissal, the drop is 107.192 s = frame 159; the duck rocks once every 53 frames
DUCK = dict(song='epilogue-dismissal', start=107.192 - 159 / 30, frames=468); ROCK = 53; SLIDE = (116, 159); OUT = (265, 313); IN = (367, 415); BACK = (408, 445); POSES = ROCK + 48 + 1 + 48


def ease(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)


def land(x):
    """Leaves softly, arrives with some speed left: the arrival is heard and seen on the same frame."""
    y = min(1, max(0, x)); return .5 * ease(y) + .5 * (1.5 * y * y - .5 * y ** 3)


def pose_of(f):
    """Which of the drawn duck pictures frame f shows."""
    if f < OUT[0]: return f % ROCK
    if f < OUT[1]: return ROCK + f - OUT[0]
    if f < IN[0]: return ROCK + 48
    if f < IN[1]: return ROCK + 49 + f - IN[0]
    return (f - IN[1]) % ROCK


def duck_at(p):
    """x, height, tilt of the duck in drawn picture p."""
    if p < ROCK: a = 2 * math.pi * p / ROCK; return 0, .03 * abs(math.sin(a)), .05 * math.sin(a)
    if p == ROCK + 48: return 60, 0, 0
    k = (p - ROCK) / 48 if p < ROCK + 48 else (p - ROCK - 49) / 48; go = p < ROCK + 48; e = k * k * (1.6 - .6 * k) if go else 1 - (1 - k) ** 2 * (1.6 - .6 * (1 - k)); h = abs(math.sin(3 * math.pi * k)) * .55 * (min(1, 4 * k) if go else min(1, 4 * (1 - k)))
    return (-10.5 * e if go else 10.5 * (1 - e)), h, .09 * math.sin(3 * math.pi * k)


def cat_at(f):
    """The cat: awake 0..1, where it looks (0 the red bed, 1 the blue bed, None: at you), eyes open 0..1."""
    b = f / FPS / BEAT; up = ease((b - 6.4) / .8) * (1 - ease((b - 22.6) / 2.0)); r = ease((b - RED[0]) / (RED[1] - RED[0])); u = 1 - ease((b - BLUE[0]) / (BLUE[1] - BLUE[0])); you = ease((b - 10.2) / .7) * (1 - ease((b - 14.2) / .6)) + ease((b - 18.0) / .7) * (1 - ease((b - 21.8) / .6))
    blink = max([max(0, 1 - abs(b - q) / .16) for q in (12.6, 20.0)]); return up, (r if b < 13 else u), you, min(1, up * 1.4) * (1 - blink)
