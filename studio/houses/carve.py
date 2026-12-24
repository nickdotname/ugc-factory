"""A maze in numbers (no Blender here, so the tests can walk it)."""
import numpy as np


def carve(n, seed=4):
    """n x n rooms, every one reachable by exactly one way. -> the set of open pairs {(x, y), (u, v)}"""
    r = np.random.default_rng(seed); seen = {(n // 2, n // 2)}; st = [(n // 2, n // 2)]; op = set()
    while st:
        x, y = st[-1]; q = [(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + a < n and 0 <= y + b < n and (x + a, y + b) not in seen]
        if q: c = q[r.integers(len(q))]; seen.add(c); op.add(frozenset(((x, y), c))); st.append(c)
        else: st.pop()
    return op
