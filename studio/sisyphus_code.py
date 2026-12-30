from numpy import sin, cos, pi, sqrt, clip


def fly(u, start, home):
    # a letter leaves its word and finds its place
    e = u * u * (3 - 2 * u)
    x = start[0] + (home[0] - start[0]) * e
    y = start[1] + (home[1] - start[1]) * e
    return x + 70 * sin(pi * u), y


def hill(x, top):
    # it only ever goes up
    return top - 0.40 * (x - 470)


def push(t):
    # all day, and he gets nowhere
    return 6 * sin(2.1 * t)


def roll(go):
    # "rolling": the boulder gets away
    if go <= 0:
        return 0
    speed = 760 * min(1, go / 0.8) ** 0.5
    return speed * go


def boulder(x, y, turn):
    # a ball of lyrics, lit from the top left
    z = sqrt(clip(1 - x * x - y * y, 0, 1))
    light = 0.62 * z - 0.62 * y - 0.50 * x
    u = x * cos(turn) - y * sin(turn)
    v = x * sin(turn) + y * cos(turn)
    crack = abs(v - 0.25 * sin(4 * u)) < 0.035
    return light, crack, u, v
