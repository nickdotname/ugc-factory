# a donut made of lyrics. "Silver and Gold" by Close Quarters
# run it:  python3 donut.py      (nothing to install, ctrl+c to stop)
# change WORDS to anything you want

from math import sin, cos, pi
import shutil, sys, time

WORDS = "MAKE NEW FRIENDS BUT KEEP THE OLD SOME ARE SILVER SOME ARE GOLD "
PINK, SILVER, GOLD = (255, 112, 176), (206, 218, 236), (255, 186, 48)


def donut(theta, phi):
    # a small circle, swung around a big one
    ring = 1 + 0.46 * cos(phi)
    return ring * sin(theta), 0.46 * sin(phi), ring * cos(theta)


def metal(theta, sweep):
    # the new color runs once around the ring
    return max(0, min(1, 9 * (1.12 * sweep - theta / (2 * pi))))


def tilt(x, y, z, a):
    # lean the whole thing toward you
    return x, y * cos(a) - z * sin(a), y * sin(a) + z * cos(a)


def mix(a, b, k):
    return [p + (q - p) * k for p, q in zip(a, b)]


def frame(t, cols, rows):
    size = min(cols / 3.6, rows / 1.55)          # letters are twice as tall as wide
    screen, depth = {}, {}
    turn, lean = t * 0.55, 0.66 + 0.10 * sin(t * 0.9)
    silver, gold = (t % 12 - 4) / 0.9, (t % 12 - 8) / 0.9
    rings, around = 90, 260
    for i in range(rings):
        phi = 2 * pi * i / rings
        for j in range(around):
            theta = 2 * pi * j / around
            x, y, z = tilt(*donut(theta + turn, phi), lean)
            near = 6.2 / (6.2 - z)
            c = int(cols / 2 + x * size * near)
            r = int(rows / 2 - y * size * near / 2)
            if not (0 <= c < cols and 0 <= r < rows) or z <= depth.get((r, c), -9):
                continue
            nx, ny, nz = tilt(cos(phi) * sin(theta + turn), sin(phi), cos(phi) * cos(theta + turn), lean)
            light = max(0, -0.48 * nx + 0.70 * ny + 0.54 * nz)
            color = mix(mix(PINK, SILVER, metal(theta, silver)), GOLD, metal(theta, gold))
            glow = 255 * light ** 22 * 0.7
            depth[r, c] = z
            screen[r, c] = [min(255, int(v * (0.18 + 0.9 * light) + glow)) for v in color]
    out = []
    for r in range(rows):
        for c in range(cols):
            rgb = screen.get((r, c))
            letter = WORDS[(c + r * 23 - int(t * 4)) % len(WORDS)]
            out.append(" " if not rgb else "\033[38;2;%d;%d;%dm%s" % (*rgb, letter))
        out.append("\033[0m\n" if r < rows - 1 else "\033[0m")
    return "".join(out)


if __name__ == "__main__":
    start = time.time()
    print("\033[2J\033[?25l", end="")            # clear, hide the cursor
    try:
        while True:
            cols, rows = shutil.get_terminal_size((80, 40))
            sys.stdout.write("\033[H" + frame(time.time() - start, min(cols, 120), min(rows - 1, 56)))
            sys.stdout.flush()
    except KeyboardInterrupt:
        print("\033[0m\033[?25h")
