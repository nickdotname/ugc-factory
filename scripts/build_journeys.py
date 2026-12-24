#!/usr/bin/env python3
"""The ground under `journeys` (studio/journeys_video.py), made on GitHub Actions and committed small: the strip of the planet a message
from New York to Tokyo crosses, 40 pixels a degree, and the whole world's city lights.

    python scripts/build_journeys.py DOWNLOAD_DIR OUT_DIR        (numpy, opencv, rasterio)

  relief   NOAA NCEI ETOPO 2022, 60 arc-seconds, ice surface (US government work, public domain)
  lights   NASA Earth Observatory, Black Marble 2016, 3 km (NASA imagery, no copyright; credit NASA)"""
import os, sys, urllib.request
import cv2, numpy as np

os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 34); OFF = 11000
TEXT = (120.0, 300.0, 15.0, 63.0, 40)                 # west, east (degrees east, past the date line), south, north, pixels a degree
ETOPO = 'https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/60s/60s_surface_elev_gtif/ETOPO_2022_v1_60s_N90W180_surface.tif'
LIGHTS = ['https://eoimages.gsfc.nasa.gov/images/imagerecords/144000/144898/BlackMarble_2016_3km_gray.jpg', 'https://eoimages.gsfc.nasa.gov/images/imagerecords/144000/144897/BlackMarble_2016_3km_gray.jpg',
          'https://eoimages.gsfc.nasa.gov/images/imagerecords/144000/144898/BlackMarble_2016_3km.jpg', 'https://eoimages.gsfc.nasa.gov/images/imagerecords/144000/144897/BlackMarble_2016_3km.jpg']


def get(url, path):
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300) as r, open(path + '.part', 'wb') as f:
            while (b := r.read(1 << 20)): f.write(b)
        os.rename(path + '.part', path)
    print(path, os.path.getsize(path), url, flush=True); return path


def strip(im, box):
    """A strip of a whole-world picture (north up, 180 W first) that may run past the date line."""
    w, e, s, n, q = box; H, W = im.shape[:2]; lo = w + (np.arange(int((e - w) * q)) + .5) / q; la = n - (np.arange(int((n - s) * q)) + .5) / q
    x = ((lo + 180) % 360) / 360 * W - .5; y = (90 - la) / 180 * H - .5; k = W / 360 / q
    if k > 1.2: im = cv2.GaussianBlur(im, (0, 0), k * .42)
    im = np.concatenate([im, im[:, :4]], 1); X, Y = np.meshgrid(x.astype(np.float32), y.astype(np.float32)); return cv2.remap(im, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def main():
    import rasterio
    dl, out = sys.argv[1:3]; os.makedirs(dl, exist_ok=True); os.makedirs(out, exist_ok=True)
    for i, u in enumerate(LIGHTS):
        try: p = get(u, os.path.join(dl, 'lights%d.jpg' % i))
        except Exception as e: print('no', u, e, flush=True); continue
        im = cv2.imread(p)
        if im is not None: break
    else: sys.exit('no night lights')
    g = im.astype(np.float32); print('lights', g.shape, g.mean(), g.max())
    # land and sea are painted dark blue in the colour picture: what is warm or bright is light
    v = np.clip(g[..., 2] - .55 * g[..., 0] if 'gray' not in u else g[..., 2], 0, 255)
    cv2.imwrite(os.path.join(out, 'text_lights.webp'), np.clip(strip(v, TEXT), 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 80])
    cv2.imwrite(os.path.join(out, 'world_lights.webp'), cv2.resize(v, (4096, 2048), interpolation=cv2.INTER_AREA).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 75])
    with rasterio.open(get(ETOPO, os.path.join(dl, 'etopo.tif'))) as f: z = f.read(1).astype(np.float32)
    print('relief', z.shape, z.min(), z.max()); s = strip(z, TEXT)
    cv2.imwrite(os.path.join(out, 'text.jp2'), np.clip(np.round(s + OFF), 0, 65535).astype(np.uint16), [cv2.IMWRITE_JPEG2000_COMPRESSION_X1000, 90])
    for f in os.listdir(out): print(f, os.path.getsize(os.path.join(out, f)))


if __name__ == '__main__': main()
