"""Makes the globe textures for zd episodes once (committed in zd/assets/): an equirectangular day colour map from
Natural Earth land (public domain, studio/earthdata/110m_land.geojson) with ocean depth tint, latitude biomes and
fractal detail, and a cloud map from fractal noise.   python studio/zd/make_earth.py"""
import json, math, os
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 4096, 2048


def fractal(w, h, seed, octaves=7, base=6, gain=0.5):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gw, gh = base * 2 ** o, max(2, base * 2 ** o // 2)
        g = rng.random((gh + 1, gw + 1)).astype(np.float32); g[:, -1] = g[:, 0]      # wraps in longitude
        out += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= gain
    out /= tot; return (out - out.min()) / (out.max() - out.min())

DESERTS = [(10, 23, 32, 8), (45, 24, 14, 7), (60, 30, 8, 5), (133, -25, 13, 8), (-112, 33, 8, 6), (-70, -24, 3, 9),
           (105, 42, 15, 5), (20, -24, 6, 5), (-68, -42, 4, 6), (70, 42, 10, 5), (80, 38, 8, 3)]


def main():
    gj = json.load(open(os.path.join(HERE, '..', 'earthdata', '110m_land.geojson')))
    m = np.zeros((H, W), np.uint8)
    for f in gj['features']:
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for poly in polys:
            pts = np.array([[(lo + 180) / 360 * W, (90 - la) / 180 * H] for lo, la in poly[0]], np.int32)
            cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA)
    # roughen the 110m coast a little with noise so it isn't polygonal up close
    n = fractal(W, H, 3, 8, 16)
    soft = cv2.GaussianBlur(m, (0, 0), 3.0).astype(np.float32) / 255
    land = np.clip((soft + (n - 0.5) * 0.35 - 0.5) * 6 + 0.5, 0, 1)
    lat = np.repeat(np.linspace(90, -90, H, dtype=np.float32)[:, None], W, 1); alat = np.abs(lat)
    # ocean: deep navy, lighter and greener near coasts
    dist = cv2.distanceTransform((land < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    shallow = (0.7 * np.exp(-dist / 10.0))[..., None]
    deep = np.array([0.008, 0.035, 0.11], np.float32); shal = np.array([0.03, 0.20, 0.32], np.float32)
    ocean = deep * (1 - shallow) + shal * shallow
    # land biomes by latitude + noise: forest green, dry tan in the subtropics, tundra, ice
    n2 = fractal(W, H, 7, 8, 10)[..., None]
    green = np.array([0.10, 0.22, 0.07]); dark = np.array([0.05, 0.13, 0.05]); tan = np.array([0.55, 0.43, 0.26])
    tundra = np.array([0.35, 0.33, 0.27]); ice = np.array([0.92, 0.94, 0.97])
    lon = np.repeat(np.linspace(-180, 180, W, dtype=np.float32)[None, :], H, 0)
    big = fractal(W, H, 9, 5, 4, 0.6)
    dry = np.zeros((H, W), np.float32)
    for lo, la, rx, ry in DESERTS:                       # the world's dry places, as soft blobs broken up by noise
        dry = np.maximum(dry, np.clip(1.4 - np.sqrt(((lon - lo) / rx) ** 2 + ((lat - la) / ry) ** 2), 0, 1))
    nm = fractal(W, H, 13, 7, 24, 0.6)
    dry = np.clip((dry * 1.1 - 0.45 + (nm - 0.5) * 1.6 + (big - 0.5) * 0.6) * 2.2, 0, 1)[..., None] * 0.9
    lush = np.clip(1 - alat / 14, 0, 1)[..., None] * 0.7
    col = green * (1 - n2) + dark * n2
    col = col * (1 - lush) + dark * 0.8 * lush
    col = col * (1 - dry) + tan * dry
    tun = np.clip((alat - 60 + (nm - 0.5) * 16) / 6, 0, 1)[..., None] * 0.8; col = col * (1 - tun) + tundra * tun
    ic = np.clip((alat - 70 + (nm - 0.5) * 10) / 4, 0, 1)[..., None]; col = col * (1 - ic) + ice * ic
    detail = (fractal(W, H, 11, 8, 48, 0.65)[..., None] - 0.5) * 0.5 + 1
    col = col * detail
    out = ocean * (1 - land[..., None]) + col * land[..., None]
    sea_ice = np.clip((alat - 76) / 4, 0, 1)[..., None]; out = out * (1 - sea_ice) + ice * sea_ice
    srgb = np.clip(out, 0, 1) ** (1 / 2.2)
    cv2.imwrite(os.path.join(HERE, 'assets', 'earth_day.jpg'), (srgb[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    cv2.imwrite(os.path.join(HERE, 'assets', 'earth_spec.png'), ((1 - land) * 255).astype(np.uint8))
    # clouds: stretched fractal noise in bands, thinner over the subtropics
    cw, ch = W // 2, H // 2
    wx = (fractal(cw, ch, 31, 6, 6) - 0.5) * 110; wy = (fractal(cw, ch, 32, 6, 6) - 0.5) * 55
    gx, gy = np.meshgrid(np.arange(cw, dtype=np.float32), np.arange(ch, dtype=np.float32))
    base = fractal(cw, ch, 21, 8, 10, 0.62)
    c = cv2.remap(base, (gx + wx) % cw, np.clip(gy + wy, 0, ch - 1), cv2.INTER_LINEAR)
    latc = np.repeat(np.linspace(90, -90, ch, dtype=np.float32)[:, None], cw, 1)
    band = 0.5 + 0.22 * np.cos(np.radians(latc) * 3.3)
    cl = np.clip((c - (1 - band) * 0.5 - 0.22) * 3.2, 0, 1) ** 1.6
    cl = cv2.resize(cl, (W, H), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(HERE, 'assets', 'earth_clouds.png'), (cl * 255).astype(np.uint8))


if __name__ == '__main__': main()
