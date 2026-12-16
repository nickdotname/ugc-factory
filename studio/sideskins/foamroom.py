"""`foamroom` (campaign cq_producer): the band jamming in a cosy rehearsal room, in 3D (studio/planet/jam3d.py, Blender):
foam on the walls, two rugs, a couch, a strand of string lights a half. The drummer on the left plays the drum hits
(sticks down on each one), the bassist on the right plucks on every bass note; friends on each side dance, film and
nod along only to their own side. The one who never stops: a friend in headphones on a beanbag, nodding on every beat."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'planet'))
import jam3d

CAMPAIGN = 'cq_producer'
THREE_D = True
# A late-night home-studio page: a plum paper, a heavy grotesque title, soft serif captions; gels on warm bulbs.
THEME = dict(font='Montserrat-ExtraBold.ttf', wt=None, cap='Fraunces.ttf', cwt=600, bg=(20, 13, 19), ink=(248, 236, 230), dim=(170, 146, 160), rule=(60, 40, 56), case=None, px=1,
             palettes={'lamp': ((255, 166, 80), (110, 170, 255)), 'rose': ((255, 104, 140), (120, 230, 190)), 'violet': ((255, 214, 96), (176, 120, 255))})
SAYS = dict(open=('Two players in the room.', 'Each one plays when lit.'), left1=('Drummer, you start.', 'Just the {L}.'), left2=('Bass, let it ring.', 'Hands off the strings.'),
            right1=('Sticks down.', 'Bass, it is yours.'), right2=('Nice. Now trade.', 'Wait for your light.'), swap2='Two beats each.', swap1='One beat each.',
            count='Everybody stop.', all='THE WHOLE ROOM.', egg=('The one on the beanbag', 'never stopped nodding.'), ask=('Watch the {side}', 'when the lights went out.'))


class Skin(jam3d.Skin3D):
    SCENE = 'foamroom'
