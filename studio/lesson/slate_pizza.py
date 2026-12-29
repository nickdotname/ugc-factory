"""A pizza in two halves that are one when they meet. Half 'a' lies at x >= 0 of the pizza's own frame; half 'b' is the same shape for a frame turned half round."""
import math
import numpy as np


def pizza_parts(mesh, sculpt, cap, lathe, mat, C, inst, r=.27):
    an = np.linspace(-math.pi / 2, math.pi / 2, 26); base = lambda P: np.maximum(np.maximum(np.hypot(P[..., 0], P[..., 1]) - r, np.abs(P[..., 2] - .018) - .015), -P[..., 0] + .002); v, f, c = sculpt([(base, C('FFC94A'), 0)] + [(cap((r * math.cos(a), r * math.sin(a), .026), (r * math.cos(b), r * math.sin(b), .026), .029), C('D9964A'), .01) for a, b in zip(an, an[1:])], (-.02, -r - .05, -.03), (r + .05, r + .05, .09), .0065)
    cheese = mat('cheese', rough=.35, coat=.3, bump=.3, bscale=18); X, q = lathe([(0, .013), (.030, .011), (.035, .0), (0, .0)], 18); P = mesh('pep', X, q, C('C8281E'), [mat('pep', rough=.4, coat=.3)]); P.location = (0, 0, -30); T = lambda x, y: np.array([[1, 0, 0, x * r], [0, 1, 0, y * r], [0, 0, 1, .036], [0, 0, 0, 1.]]); new = lambda: inst(P, np.eye(4)); I = np.eye(4)
    odd = [(.62, .05), (.36, .48), (.33, -.45), (.72, -.42), (.70, .46)]; F_ = [(-.40, .55), (-.40, .29), (-.40, .03), (-.40, -.23), (-.40, -.49), (-.13, .55), (.14, .55), (.41, .55), (-.13, .08), (.14, .08)]
    turn = np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]])                          # the letter is read from the front of the desk
    return dict(a=[(mesh('pza', v, f, c, [cheese]), I)], b=[(mesh('pzb', v, f, c, [cheese]), I)] + [(new(), T(x, y)) for x, y in odd], odd=[(new(), T(x, y)) for x, y in odd], F=[(new(), turn.T @ T(x, y)) for x, y in F_])
