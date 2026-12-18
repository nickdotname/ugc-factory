"""A night-blue Earth for the journey explainers: land rasterised once from Natural Earth (public domain) into an
equirectangular mask, then each frame a sphere is sampled from it (cv2.remap, orthographic), lit from one side, with
an atmosphere rim. Lines on the globe (cable arcs, routes) are projected with the same rotation, so cairo can draw
them over it, hidden behind the limb."""
import json, math, os
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
_MASK = None


def land_mask(w=2048, h=1024):
    global _MASK
    if _MASK is None:
        gj = json.load(open(os.path.join(HERE, '..', 'earthdata', '110m_land.geojson')))
        m = np.zeros((h, w), np.uint8)
        for f in gj['features']:
            g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            for poly in polys:
                for ring in poly[:1]:
                    pts = np.array([[(lo + 180) / 360 * w, (90 - la) / 180 * h] for lo, la in ring], np.int32)
                    cv2.fillPoly(m, [pts], 255)
        _MASK = cv2.GaussianBlur(m, (0, 0), 1.2)
    return _MASK


def rot(lon0, lat0):
    """Rotation taking (lon0, lat0) to face the viewer (+z), north up."""
    a, b = math.radians(lon0), math.radians(lat0)
    Ry = np.array([[math.cos(-a), 0, math.sin(-a)], [0, 1, 0], [-math.sin(-a), 0, math.cos(-a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    return Rx @ Ry


def xyz(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)], -1)


class Globe:
    """draw(img, cx, cy, r, lon0, lat0): paints the globe into a BGR uint8 image in place."""
    def __init__(self, size=900):
        self.size = size
        m = land_mask()
        self.tex_land = m
        n = size; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        self.u = (xx - n / 2 + 0.5) / (n / 2); self.v = -(yy - n / 2 + 0.5) / (n / 2)
        self.rr = self.u ** 2 + self.v ** 2; self.inside = self.rr < 1
        self.z = np.sqrt(np.clip(1 - self.rr, 0, 1))

    def picture(self, lon0, lat0, light=(-0.6, 0.5, 0.62), night=0.0):
        n = self.size; R = rot(lon0, lat0).T                    # screen -> world
        P = np.stack([self.u, self.v, self.z], -1) @ R.T
        lon = np.degrees(np.arctan2(P[..., 0], P[..., 2])); lat = np.degrees(np.arcsin(np.clip(P[..., 1], -1, 1)))
        h, w = self.tex_land.shape
        mx = ((lon + 180) / 360 * w).astype(np.float32); my = ((90 - lat) / 180 * h).astype(np.float32)
        land = cv2.remap(self.tex_land, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255
        L = np.array(light) / np.linalg.norm(light)
        lam = np.clip(self.u * L[0] + self.v * L[1] + self.z * L[2], 0, 1)
        ocean = np.array([60, 26, 8], np.float32); landc = np.array([150, 96, 40], np.float32)       # BGR: deep navy, steel blue
        col = ocean * (1 - land[..., None]) + landc * land[..., None]
        shade = (0.25 + 0.95 * lam)[..., None]
        col = col * shade
        coast = np.abs(cv2.Laplacian(land, cv2.CV_32F))
        col += np.clip(coast * 900, 0, 120)[..., None] * np.array([1.0, 0.75, 0.45])
        rim = np.clip((self.rr - 0.80) / 0.2, 0, 1) ** 2
        col += (rim * 170)[..., None] * np.array([1.0, 0.62, 0.25])
        a = self.inside.astype(np.float32)
        # the atmosphere outside the limb
        glow = np.clip(1 - (np.sqrt(self.rr) - 1) / 0.06, 0, 1) * (~self.inside)
        out = col * a[..., None] + (glow ** 2 * 200)[..., None] * np.array([1.0, 0.6, 0.25])
        alpha = np.clip(a + glow ** 2 * 0.9, 0, 1)
        return np.clip(out, 0, 255).astype(np.uint8), alpha

    def project(self, lon, lat, lon0, lat0, cx, cy, r, alt=0.0):
        """Screen points (x, y) and whether each faces us, for points at altitude alt (fraction of radius)."""
        P = xyz(np.asarray(lon, float), np.asarray(lat, float)) * (1 + alt)
        Q = P @ rot(lon0, lat0).T
        return np.stack([cx + Q[..., 0] * r, cy - Q[..., 1] * r], -1), Q[..., 2] > -0.02 * (1 + alt)


def arc(lon1, lat1, lon2, lat2, n=80, lift=0.08):
    """A great-circle arc raised in the middle (lift, fraction of radius): (lons, lats, alts)."""
    a, b = xyz(lon1, lat1), xyz(lon2, lat2); om = math.acos(np.clip(np.dot(a, b), -1, 1))
    t = np.linspace(0, 1, n)
    P = (np.sin((1 - t) * om)[:, None] * a + np.sin(t * om)[:, None] * b) / math.sin(om)
    lon = np.degrees(np.arctan2(P[:, 0], P[:, 2])); lat = np.degrees(np.arcsin(np.clip(P[:, 1], -1, 1)))
    return lon, lat, lift * np.sin(np.pi * t)
