"""The rooms of the on-beat vacuum races (algorithm.races, style `beatvac`) and which race each one shows. No numpy: studio/nightly.py may read it.

ROOMS[room] = the things to go round, (x, y, w, h, kind) in cells of a 48 x 54 floor. The pictures are Blender plates of exactly these boxes
(studio/beatvac/plates.py draws them, studio/beatvac/<room>_{clean,dirty}.jpg are the result), so moving a box means drawing its room again.
beatraces.json (`python studio/beatvac_video.py --table`): the races worth showing, each really run:
[winner, runner-up, the other two, dock, dice, steps, the runner-up's share of the floor when the winner is done, spots it missed]."""
import json, os

GW, GH = 48, 54
ROOMS = {
    'kitchen': [(0, 0, 48, 9, 'counter'), (17, 21, 14, 14, 'table'), (0, 9, 9, 10, 'fridge'), (41, 38, 7, 7, 'plant')],
    'rehearsal': [(0, 0, 21, 16, 'drums'), (36, 0, 12, 8, 'amp'), (40, 19, 8, 22, 'keys'), (0, 30, 8, 14, 'case'), (22, 28, 6, 6, 'mic')]}


def races(room):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'beatraces.json'), encoding='utf-8') as fh: return json.load(fh)[room]
