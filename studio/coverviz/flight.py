"""The one-take music video on @ascii.terminal.dreams (style onetake, look `ascii`, 2026-12-20): the 3D flight
(studio/animkit/skills/blox/onetake.html, drawn at 9:8 for this grid) set in letters by the page's own shader
(shade.letters: the letter whose shape fits each cell, coloured by its cell), laid out by page.py like every other
scene on the page. The panel under the picture shows this file from the `# ---` line down: the code that turns each
rendered frame into letters. studio/onetake_looks.py hands the frames over through `take`."""
import numpy as np
from shade import letters

FILE = 'flight.py'
CELL, GRID = (9, 16), (60, 120)
PALETTE = {'accent': (120, 200, 255), 'hud': (170, 176, 190)}
BACKING = 0.3            # page.py: each cell's colour, dimmed, behind its letter, so the duo read as solid figures
take = None

# ---
# one camera, five worlds, no cut. every frame of the flight
# comes out of the 3D renderer and is set in 7,200 letters

def setup(s):
    global S
    S = s                                   # the song: beats, kicks, bars

def draw(i):
    rgb = take.frame(i)                     # 180 x 240 samples, 0..1
    light = np.float32(rgb) ** 2.2          # back to linear light
    kick = S.pulse[i]
    light = light * (1.0 + 0.4 * kick)      # the kick lifts the exposure
    lum = light.mean(-1)
    far = 4.0 / (lum + 0.03)                # dark reads as far: outlines where the light jumps
    ch, col = letters(light, depth=far, exposure=1.1, black=0.2)
    return ch, col
