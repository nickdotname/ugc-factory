"""The PS2 finishing pass, for any renderer that draws a 3D picture small and wants it to read as a PS2 game.

    import ps2look
    post = ps2look.Post(bloom=0.6, trails=0.2, bits=5)      # one per video (it keeps the last frame, for the trails)
    small = post(small)                                       # HxWx3 uint8 at the internal size (e.g. 432x768) -> same
    big = ps2look.to_screen(small, 1080, 1920)                # smooth, like a PS2 on a TV (upscale(): hard pixels instead)

What it does, in order (docs/brain/reviews/2026-12-16-retro-listen.md has the checklist it serves):
  1. bloom: what is brighter than `thr` spills light around it (a blur at a quarter size, added back), so lamps, LEDs,
     neon and screens glow the way PS2 games' coronas and glow passes did;
  2. trails: a faint copy of the last frame stays on (GTA San Andreas' frame-blend smear); 0 turns it off;
  3. grade: saturation, a warm or cool lift in the shadows, contrast, and the haze: San Andreas' warm colour wash;
  4. colour depth: each channel cut to `bits` bits through a 4x4 ordered (Bayer) dither, the 16-bit-colour pattern
     visible in gradients (fog, lamp pools, skies). Done at the internal size, so the dots are as big as the pixels.
Fog belongs in the renderer (it needs depth); studio/listen/ps2kit.py mixes it in per material.
Cost: ~5 ms a frame at 432x768."""
import numpy as np, cv2

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0 - 0.5


def dither(a, bits=5):
    """Ordered dither of an HxWx3 float image (0..255) down to `bits` bits a channel; returns uint8."""
    h, w = a.shape[:2]; lv = 2 ** bits - 1
    th = np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    q = np.floor(a / 255.0 * lv + 0.5 + th)
    return np.clip(q / lv * 255.0, 0, 255).astype(np.uint8)


def to_screen(a, w, h):
    """Scale the small picture up smoothly to the screen size, the way a PS2 looked on a TV (soft, not blocky)."""
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)


def upscale(a, k=3):
    """Whole-number nearest-neighbour scale: every rendered pixel becomes a k x k block."""
    return np.repeat(np.repeat(a, k, axis=0), k, axis=1)


class Post:
    def __init__(self, bloom=0.55, thr=0.66, trails=0.35, bits=6, sat=1.08, contrast=1.04, lift=(0, 0, 0), gain=(1, 1, 1), haze=((255, 190, 120), 0.10)):
        self.bloom, self.thr, self.trails, self.bits = bloom, thr, trails, bits
        self.haze = (np.array(haze[0], np.float32)[None, None], float(haze[1])) if haze else None
        self.sat, self.contrast = sat, contrast
        self.lift = np.array(lift, np.float32)[None, None]; self.gain = np.array(gain, np.float32)[None, None]
        self.prev = None

    def reset(self):
        """Forget the last frame (call at a hard cut, so the trail does not smear one place into the next)."""
        self.prev = None

    def __call__(self, small):
        a = small.astype(np.float32)
        h, w = a.shape[:2]
        if self.bloom > 0:
            lum = a.max(2, keepdims=True) / 255.0
            hot = a * np.clip((lum - self.thr) / (1 - self.thr + 1e-6), 0, 1)
            q = cv2.resize(hot, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
            g = cv2.GaussianBlur(q, (0, 0), 2.2) * 0.6 + cv2.GaussianBlur(q, (0, 0), 6.0) * 0.6
            a = a + self.bloom * cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)
        if self.trails > 0 and self.prev is not None:
            a = a * (1 - self.trails) + self.prev * self.trails
        self.prev = a.copy()
        m = a.mean(2, keepdims=True)
        a = m + (a - m) * self.sat
        a = (a - 128.0) * self.contrast + 128.0
        a = a * self.gain + self.lift * 255.0
        if self.haze:                                                            # San Andreas' colour filter: a warm wash, strongest in the darks
            col, k = self.haze; w_ = k * (1.2 - a.mean(2, keepdims=True) / 255.0)
            a = a * (1 - w_) + col * w_
        return dither(np.clip(a, 0, 255), self.bits)
