"""What's really inside a ___? (@how.does.that): the scales of each thing. (cuts, plain label). The size is START / 2**cuts, never typed by hand. Sources: docs/brain/styles.md, "whats"."""
THINGS = {
    'candy': dict(ask='popping candy?', start=5e-3, scales=[(0, 'one grain'), (2, 'sugar, but it is a glass'), (3, 'full of bubbles'), (4, 'gas, pushed in at 50x air pressure'), (22, 'a sugar molecule'), (24, 'the gas: one CO2 molecule'), (25, 'a carbon atom, and then...'), (40, "a carbon atom's core"), (41, 'a proton'), (56, 'nobody knows what is in here')]),
    'icecream': dict(ask='ice cream?', start=6e-2, scales=[(0, 'one scoop'), (9, 'half of it is air'), (10, 'crystals of ice'), (17, 'a drop of fat'), (27, 'water, frozen in hexagons'), (28, 'one water molecule'), (43, "an oxygen atom's core"), (45, 'a proton'), (59, 'nobody knows what is in here')]),
    'pearl': dict(ask='a pearl?', start=8e-3, scales=[(0, 'one pearl'), (1, 'a ball of somebody else\'s shell'), (8, 'layer on layer on layer'), (10, 'it is a brick wall'), (14, 'one brick'), (19, 'the glue between bricks'), (23, 'the same stuff as chalk'), (40, "a calcium atom's core"), (42, 'a proton'), (56, 'nobody knows what is in here')]),
    'phone': dict(ask='a phone?', start=.15, scales=[(0, 'one phone'), (1, 'the battery'), (4, 'the chip: about 19 billion switches'), (20, 'a wall of switches, wired in copper'), (24, 'one fin of a switch: about 25 atoms wide'), (29, 'silicon atoms'), (44, "a silicon atom's core"), (46, 'a proton'), (60, 'nobody knows what is in here')])}


def size(k, n):
    """the size after n cuts, in words"""
    x = THINGS[k]['start'] / 2 ** n
    if 5e-5 <= x < .95e-3: return '%.2f mm' % (x * 1e3)
    for u, f in (('cm', 1e-2), ('mm', 1e-3), ('µm', 1e-6), ('nm', 1e-9), ('pm', 1e-12), ('fm', 1e-15)):
        if x >= f * (.95 if u != 'nm' else .1): v = x / f; return ('%.0f' % v if v >= 9.95 else '%.1f' % v if v >= .95 else '%.2f' % v) + ' ' + u
    return 'under a billionth of a billionth of a metre'
