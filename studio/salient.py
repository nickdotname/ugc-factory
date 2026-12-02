"""The salient object in a frame: U²-Netp (Qin et al. 2020, Apache-2.0; the 4.6 MB ONNX copy rembg publishes on GitHub
releases), run on CPU with onnxruntime at 320 x 320. ascii.cinema.tty draws letters only on it.

    m = salient.mask(rgb)        # float32 0..1, the frame's size

The weights are downloaded once into studio/models/ (not in git) and checked against their SHA-256.
"""
import hashlib, os, urllib.request
import numpy as np, cv2

URL = 'https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx'
SHA = '309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8'
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'u2netp.onnx')
_S = None
MEAN, STD = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def _session():
    global _S
    if _S is None:
        if not os.path.exists(PATH):
            os.makedirs(os.path.dirname(PATH), exist_ok=True)
            data = urllib.request.urlopen(URL, timeout=120).read()
            if hashlib.sha256(data).hexdigest() != SHA: raise RuntimeError('u2netp.onnx: checksum mismatch')
            open(PATH + '.part', 'wb').write(data); os.replace(PATH + '.part', PATH)
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1))
        _S = ort.InferenceSession(PATH, o, providers=['CPUExecutionProvider'])
    return _S


def mask(rgb):
    """Salient-object mask (0..1, float32) for an RGB uint8 frame, at the frame's size."""
    s = _session(); h, w = rgb.shape[:2]
    x = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
    x = (x / max(1.0, float(x.max())) - MEAN) / STD
    out = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    lo, hi = float(out.min()), float(out.max())
    out = (out - lo) / max(hi - lo, 1e-6)
    return cv2.resize(out.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
