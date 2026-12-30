from numpy import sin, cos, pi, clip


def donut(theta, phi):
    # a small circle, swung around a big one
    ring = 1 + 0.46 * cos(phi)
    x = ring * sin(theta)
    y = 0.46 * sin(phi)
    z = ring * cos(theta)
    return x, y, z


def shine(facing, mirror):
    # soft light, plus one hard highlight
    soft = 0.16 + 0.84 * clip(facing, 0, 1)
    hard = clip(mirror, 0, 1) ** 22
    return soft, hard


def metal(theta, sweep):
    # the new color runs once around the ring
    turn = theta / (2 * pi)
    return clip(9 * (1.12 * sweep - turn), 0, 1)


def friends(x, y, z, apart):
    # "make new friends": one ring becomes two
    old = x - 0.52 * apart, y, z
    new = x + 0.52 * apart, z, -y
    return old, new
