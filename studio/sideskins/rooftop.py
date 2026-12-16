"""`rooftop` (campaign cq_band): a jam on a roof at night, in 3D (studio/planet/jam3d.py, Blender): the city behind,
a water tower, a strand of string lights a half on poles. The drummer on the left plays the drum hits and that half of
the city's windows breathe with them; the bassist on the right plucks on every bass note and the right half of the city
goes with the bass; friends on lawn chairs, one dancing with a glow stick, one filming. The one who never stops: a white
metronome on a crate, swinging on every beat."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'planet'))
import jam3d

CAMPAIGN = 'cq_band'
CAMPAIGNS = ('cq_band', 'nick_studio')    # 2026-12-16, Dylan: the 3D sprouts on the Loose Change too
THREE_D = True
# Night over the city: a near-black navy paper, a round bold title, condensed captions in capitals like a street sign.
THEME = dict(font='Poppins-Bold.ttf', wt=None, cap='BarlowCondensed-Medium.ttf', cwt=None, bg=(6, 8, 16), ink=(236, 240, 255), dim=(130, 140, 176), rule=(30, 36, 60), case='upper', px=1,
             palettes={'neon': ((255, 80, 150), (70, 220, 255)), 'amber': ((255, 176, 60), (120, 130, 255)), 'lime': ((190, 255, 90), (255, 110, 90))})
SAYS = dict(open=('UP ON THE ROOF.', 'PLAY ONLY WHEN YOUR LIGHTS ARE ON.'), left1=('DRUMS, TAKE THE CITY.', 'JUST THE {L}.'), left2=('BASS, HOLD IT.', 'NOT ONE NOTE.'),
            right1=('DRUMS, LAY OFF.', 'BASS, YOU GOT IT.'), right2=('NOW TRADE.', 'KEEP UP.'), swap2='TWO BEATS EACH.', swap1='ONE BEAT EACH.',
            count='EVERYBODY DROP OUT.', all='WHOLE BAND.', egg=('THE METRONOME ON THE {side}', 'NEVER STOPPED.'), ask=('DID IT MISS A BEAT', 'WHEN THE LIGHTS WENT OUT?'))


class Skin(jam3d.Skin3D):
    SCENE = 'rooftop'
