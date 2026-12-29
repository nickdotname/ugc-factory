"""Sound for earclub: how loud each note is in the song, 30 times a second, one note a cell. The full song, nothing taken out.
    python prep.py SONG_DIR START SECONDS OUT.npz"""
import subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt
from plan import FPS, crowd
SR = 44100


def main(song, t0, sec, out):
    t0, sec = float(t0), float(sec); pre = min(1.0, t0)
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0 - pre), '-i', song + '/master.ogg', '-t', str(sec + pre + .2), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
    C = crowd(); n = int(round(sec * FPS)); cf = np.geomspace(max(45, C[:, 8].min()), min(15000, C[:, 8].max()), 40); B = []
    for f in cf:
        y = np.abs(sosfilt(butter(2, [f / 1.19, min(f * 1.19, SR * .49)], 'band', fs=SR, output='sos'), x)); e = 0.0; hop = SR // FPS; o = []
        k = y[:len(y) // 147 * 147].reshape(-1, 147).max(1); up, dn = np.exp(-1 / 2.0), np.exp(-1 / (.11 * 300)); q = np.empty(len(k))
        for i, v in enumerate(k): e = up * e + (1 - up) * v if v > e else dn * e + (1 - dn) * v; q[i] = e
        B.append(np.interp(pre + np.arange(n) / FPS + .5 / FPS, np.arange(len(k)) / 300, q))
    B = np.array(B); B /= np.percentile(B, 96, axis=1, keepdims=True) + 1e-9; B = np.clip(B, 0, 1.25) ** .75
    j = np.interp(np.log(np.clip(C[:, 8], cf[0], cf[-1])), np.log(cf), np.arange(40)); a = np.floor(j).astype(int); b = np.minimum(a + 1, 39); w = (j - a)[:, None]
    np.savez_compressed(out, e=(B[a] * (1 - w) + B[b] * w).astype(np.float16), bands=B.astype(np.float16), cf=cf, start=t0, sec=sec)
    print(len(C), 'cells', n, 'frames'); return B, cf


if __name__ == '__main__':
    B, cf = main(*sys.argv[1:5])
    for k in range(0, 40, 4): print(round(cf[k]), ' '.join('%2d' % round(9 * v) for v in B[k, ::9]))
