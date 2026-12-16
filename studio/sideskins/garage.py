"""`garage` (campaign cq_band): a garage jam at dusk, in 3D (studio/planet/jam3d.py, Blender): the door half up on an
orange sky, a bare bulb over each half, a pegboard, a cooler. The drummer on the left plays the drum hits, the bassist
on the right plucks on every bass note; a friend on the cooler and one dancing go with the drums, a friend in the old
armchair and one filming go with the bass. The one who never stops: the white dog, tail wagging on every beat."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'planet'))
import jam3d

CAMPAIGN = 'cq_band'
CAMPAIGNS = ('cq_band', 'nick_studio')    # 2026-12-16, Dylan: the 3D sprouts on the Loose Change too
THREE_D = True
# Dusk in a driveway: a deep blue-brown paper, a tall condensed title, round bold captions in lower case.
THEME = dict(font='BarlowCondensed-Medium.ttf', wt=None, cap='Poppins-Bold.ttf', cwt=None, bg=(16, 13, 20), ink=(252, 240, 226), dim=(176, 150, 138), rule=(58, 46, 54), case='lower', px=1,
             palettes={'dusk': ((255, 140, 60), (100, 160, 255)), 'sodium': ((255, 196, 70), (240, 90, 140)), 'mint': ((255, 110, 80), (90, 230, 180))})
SAYS = dict(open=('garage is open.', 'play only when your bulb is on.'), left1=('drums, count us in.', 'just the {L}.'), left2=('bass, wait for it.', 'not a note.'),
            right1=('drums, rest.', 'bass, your turn.'), right2=('okay, now trade.', 'and it gets faster.'), swap2='two beats each.', swap1='one beat each.',
            count='everybody drop out.', all='EVERYBODY IN.', egg=('the dog on the {side}', 'never stopped wagging.'), ask=('did the dog stop', 'when the bulbs went out?'))


class Skin(jam3d.Skin3D):
    SCENE = 'garage'
