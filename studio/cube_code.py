from numpy import sin, cos, pi, where


def spin(p, axis, angle):
    # turn every point about x, y or z
    a, b = (axis + 1) % 3, (axis + 2) % 3
    q = p.copy()
    q[:, a] = p[:, a] * cos(angle) - p[:, b] * sin(angle)
    q[:, b] = p[:, a] * sin(angle) + p[:, b] * cos(angle)
    return q


def twist(p, slot, axis, layer, angle):
    # only one slice of the cube moves
    hit = abs(slot[:, axis] - layer) < 0.5
    return where(hit[:, None], spin(p, axis, angle), p)


def click(u):
    # fast, then it snaps into place
    return pi / 2 * (1 - (1 - u) ** 3)


def stuck(t):
    # "stuck in my own head": it jams halfway
    return 0.62 + 0.045 * sin(38 * t)
