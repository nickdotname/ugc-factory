"""The C ray tracer (tracer.c) from Python: built once per machine into the temp folder with the system's cc."""
import ctypes as C, hashlib, os, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); _lib = None


def lib():
    global _lib
    if _lib: return _lib
    src = os.path.join(HERE, 'tracer.c'); h = hashlib.sha1(open(src, 'rb').read()).hexdigest()[:12]; so = os.path.join(tempfile.gettempdir(), 'spots-%d-%s.so' % (os.getuid(), h))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    _lib = C.CDLL(so); return _lib


f = lambda a: np.ascontiguousarray(a, np.float32); i = lambda a: np.ascontiguousarray(a, np.int32); p = lambda a: a.ctypes.data_as(C.c_void_p)


def bake(P, N, A, I, E, groups, direct=16, gather=144, bounces=3):
    P, N, A, I, E = f(P), f(N), f(A), i(I), f(E); out = np.zeros((len(P), groups, 3), np.float32)
    lib().bake(len(P), p(P), p(N), p(A), len(I), p(I), len(E), p(E), groups, direct, gather, bounces, p(out)); return out


def rir(P, I, AB, TR, SC, air, shade, L, right, S, DR, rays=6000, bounces=60, dt=.004, nb=600):
    """hist (listeners, sources, ear, band, time) of energy, and what is left of the straight line (listeners, sources, band)."""
    P, I, AB, TR, SC, air, shade, L, right, S, DR = f(P), i(I), f(AB), f(TR), f(SC), f(air), f(shade), f(L), f(right), f(S), f(DR)
    H = np.zeros((len(L), len(S), 2, 8, nb), np.float32); D = np.zeros((len(L), len(S), 8), np.float32)
    lib().rir(len(P), p(P), len(I), p(I), p(AB), p(TR), p(SC), p(air), p(shade), len(L), p(L), p(right), len(S), p(S), p(DR), rays, bounces, C.c_float(dt), nb, p(H), p(D)); return H, D
