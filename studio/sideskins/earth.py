"""`earth` (campaign earth_data): The planet as two globes, the western half and the eastern half, the land from the
account's own map (Natural Earth). A half's lights leave the ground on its part's hits and its air glows; the other half
is a grey, still planet. The lights are drawn for the song: they are not data, and the picture says so."""
import json, math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'earth_data'
# the page of earth_video.py's `night` look: its near-black, its blue-white type (Montserrat), and its own inks two by two
THEME = dict(font='Montserrat-ExtraBold.ttf', wt=None, cap='Montserrat-ExtraBold.ttf', cwt=None, bg=(2, 3, 8), ink=(235, 240, 255), dim=(116, 132, 172), rule=(26, 38, 66), case=None, px=1,
             palettes={'night': ((255, 200, 90), (120, 230, 255)), 'marble': ((120, 235, 255), (255, 96, 150)), 'aurora': ((150, 255, 160), (255, 110, 170))})
# the members are lights and the halves are halves of the planet; the account writes its lines small and its counts in capitals
SAYS = dict(open=('pick a half of the planet.', 'yours only moves on its own sound.'), left1=('left globe, you are up.', 'you get the {L}.'), left2=('right globe, stay dark.', 'not one light moves.'),
            right1=('left, lights down.', 'right, the {R} is yours.'), right2=('that was the slow part.', 'now you trade.'), swap2='two beats a hemisphere.', swap1='now one beat each.',
            count='the whole planet holds still.', all='BOTH HEMISPHERES. GO.', egg=('one light on the {side}', 'never held still.'), ask=('did you spot it', 'while the planet stood still?'))

DATA = os.path.join(REPO, 'studio', 'earthdata')
OCEAN, LAND, COAST, GRID, ATMO = (6, 12, 28), (26, 38, 54), (90, 150, 190), (14, 24, 44), (70, 140, 255)      # earth_video.PALETTES['night']
BG = (2, 3, 8)
R = 236; CY = 388; CX = (262, 818); LON0 = (-90.0, 90.0)                      # each globe looks straight down on its own half: 180 W-0 and 0-180 E


def land_mask(tw=2048, th=1024):
    """Land = 255 on a flat (equirectangular) map, from the outlines the account's globe is drawn from."""
    m = np.zeros((th, tw), np.uint8)
    px = lambda c: np.round(np.stack([(c[:, 0] + 180) / 360 * tw, (90 - c[:, 1]) / 180 * th], -1) * 4).astype(np.int32)
    for f in json.load(open(os.path.join(DATA, '110m_land.geojson')))['features']:
        g = f['geometry']
        for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
            cv2.fillPoly(m, [px(np.array(poly[0]))], 255, cv2.LINE_AA, 2)
            for hole in poly[1:]: cv2.fillPoly(m, [px(np.array(hole))], 0, cv2.LINE_AA, 2)
    return m


class Skin:
    """Two globes side by side. Each light is a pin on the land: on a hit of its half's part it leaves the ground (out
    from the planet near the edge, towards you in the middle) and falls back. One white light does that on every beat."""

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); mask = land_mask(); th, tw = mask.shape
        self.font = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 21)
        self.note = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 16)
        cities = json.load(open(os.path.join(DATA, 'cities.json')))['cities']
        hw = PW // 2; yy, xx = np.mgrid[0:PH, 0:hw].astype(np.float32)
        self.off = []; self.lo = []; self.hi = []; self.pins = []
        for side in (0, 1):
            cx = CX[side] - side * hw; x = (xx - cx) / R; y = (CY - yy) / R; q = x * x + y * y; inside = q < 1.0
            z = np.sqrt(np.clip(1 - q, 0, 1)); lat = np.degrees(np.arcsin(np.clip(y, -1, 1))); lon = LON0[side] + np.degrees(np.arctan2(x, z))
            u = ((lon + 180) % 360) / 360 * tw; v = (90 - lat) / 180 * th
            land = cv2.remap(mask, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255 * inside
            edge = cv2.GaussianBlur(land, (0, 0), 1.6); coast = np.clip(1 - np.abs(edge - 0.5) * 5.0, 0, 1) * inside       # a line where land meets sea
            wl = np.degrees(1.1 / R) / np.maximum(0.2, z)                                                               # a grid line about two pixels wide wherever it is
            grid = ((np.abs((lon / 30 + 0.5) % 1 - 0.5) * 30 < wl * 1.3 / np.maximum(0.25, np.cos(np.radians(lat)))) | (np.abs((lat / 30 + 0.5) % 1 - 0.5) * 30 < wl)) & inside
            d = np.sqrt(q) * R - R                                                                                     # pixels outside the edge
            air = np.where(inside, 0.55 * (1 - z) ** 3.2, np.exp(-np.clip(d, 0, None) / 13.0) * 0.9)                    # the glow of the air, inside the rim and out
            limb = (0.42 + 0.58 * z)[..., None]
            lights = self.speckle(r, side, mask, hw)                                                                  # the small lights of the land: texture, never members

            def planet(ocean, landc, coastc, gridc, airc, lightc, gain):
                a = np.zeros((PH, hw, 3), np.float32); a[:] = BG
                body = np.array(ocean, np.float32) + land[..., None] * (np.array(landc, np.float32) - ocean)
                body = np.where(grid[..., None] & (land[..., None] < 0.5), np.array(gridc, np.float32), body)
                body = body + coast[..., None] * (np.array(coastc, np.float32) - body) * 0.9
                a = np.where(inside[..., None], body * limb, a)
                a += lights[..., None] * np.array(lightc, np.float32) * limb
                a += air[..., None] * np.array(airc, np.float32) * gain
                return a

            col = np.array(cols[side], np.float32); mix = lambda c, k: tuple(np.array(c, np.float32) * (1 - k) + col * k)
            name = ('WESTERN HEMISPHERE', 'EASTERN HEMISPHERE')[side]
            grey = self.words(planet((9, 10, 13), (27, 29, 35), (64, 68, 82), (15, 16, 21), (40, 43, 54), (46, 49, 60), 0.45), name, (74, 78, 94), CX[side] - side * hw, side)
            lo = self.words(planet(OCEAN, mix(LAND, 0.10), mix(COAST, 0.35), GRID, mix(ATMO, 0.55), mix((255, 236, 190), 0.5), 0.75), name, shade(cols[side], 0.8), CX[side] - side * hw, side)
            hi = self.words(planet(mix(OCEAN, 0.07), mix(LAND, 0.24), mix(COAST, 0.6), mix(GRID, 0.12), mix(ATMO, 0.8), mix((255, 240, 200), 0.6), 1.55), name, cols[side], CX[side] - side * hw, side)
            self.off.append(grey); self.lo.append(lo); self.hi.append(hi)
            # the members: a pin at each of the account's hub cities on this half, then land picked at random, well apart
            got = []
            def place(lat_, lon_, need_land):
                la, dl = math.radians(lat_), math.radians(lon_ - LON0[side]); nx, ny, nz = math.cos(la) * math.sin(dl), math.sin(la), math.cos(la) * math.cos(dl)
                if nz < 0.42 or lat_ < -58: return False
                if need_land and mask[int((90 - lat_) / 180 * th) % th, int((lon_ + 180) / 360 * tw) % tw] < 128: return False
                gx, gy = CX[side] + R * nx, CY - R * ny
                if any((gx - p['gx']) ** 2 + (gy - p['gy']) ** 2 < 31 ** 2 for p in got): return False
                s = math.hypot(nx, ny); dx, dy = (nx / s, -ny / s) if s > 0.08 else (0.0, -1.0)
                got.append(dict(side=side, gx=gx, gy=gy, dx=dx, dy=dy, out=s, nz=nz, r=r.choice([5, 5, 6, 7]), gain=r.uniform(0.7, 1.0), lag=r.choice([0, 0, 1, 1, 2]), tint=r.uniform(0.8, 1.1), egg=False))
                return True
            for c in cities: place(c['lat'], c['lon'], False)
            for _try in range(6000):
                if len(got) >= 46: break
                place(math.degrees(math.asin(r.uniform(-0.93, 0.93))), LON0[side] + r.uniform(-70, 70), True)
            self.pins += got
        want = 1 if egg_side == 'right' else 0; tx, ty = CX[want] + (70 if want else -70), CY - 96
        e = min((p for p in self.pins if p['side'] == want and p['out'] > 0.3), key=lambda p: (p['gx'] - tx) ** 2 + (p['gy'] - ty) ** 2)
        e.update(egg=True, r=6, gain=1.0, lag=0); self.e = e
        self.pins.sort(key=lambda p: (p['egg'], p['gy']))

    def speckle(self, r, side, mask, hw):
        """(PH, hw) 0..1: a few hundred pin-pricks of light scattered over this half's land, drawn once."""
        th, tw = mask.shape; a = np.zeros((PH, hw), np.float32); n = 0
        for _try in range(20000):
            if n >= 420: break
            lat = math.degrees(math.asin(r.uniform(-0.9, 0.95))); lon = LON0[side] + r.uniform(-85, 85)
            if mask[int((90 - lat) / 180 * th) % th, int((lon + 180) / 360 * tw) % tw] < 128 or lat < -58: continue
            la, dl = math.radians(lat), math.radians(lon - LON0[side]); x = CX[side] - side * hw + R * math.cos(la) * math.sin(dl); y = CY - R * math.sin(la)
            if 1 <= x < hw - 1 and 1 <= y < PH - 1:
                a[int(y), int(x)] += r.uniform(0.25, 0.8); n += 1
        return np.clip(cv2.GaussianBlur(a, (0, 0), 0.8) * 2.4, 0, 1)

    def words(self, a, name, col, cx, side):
        """The half's name under its globe, and what the picture is, small: said once, in the picture, in both lights."""
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); x = cx
        for ch_w in [sum(self.font.getlength(ch) + 5 for ch in name)]: x = cx - ch_w / 2
        for ch in name: d.text((x, CY + R + 44), ch, font=self.font, fill=tuple(int(c) for c in col)); x += self.font.getlength(ch) + 5
        note = ('map: Natural Earth', 'lights drawn for the song, not data')[side]
        d.text((cx, PH - 34), note, font=self.note, fill=(78, 86, 110), anchor='mm')
        return np.asarray(im).copy()

    def tip(self, p, i, st):
        """(x, y, radius, lift 0..1) of a pin's light at frame i: on the ground unless its half's part (or, for the white one, the beat) lifts it."""
        h = height(at(st, 'E' if p['egg'] else 'LR'[p['side']], i, p['lag'])) if (p['egg'] or st['on'][p['side']]) else 0.0
        lift = h * p['gain'] * (9 + 34 * p['out'])
        return p['gx'] + p['dx'] * lift, p['gy'] + p['dy'] * lift, p['r'] + 3.2 * h * p['nz'], h

    def draw(self, i, st):
        hw = PW // 2; img = np.empty((PH, PW, 3), np.uint8)
        for side in (0, 1):
            f = float(st['flash'][side]); half = img[:, side * hw:(side + 1) * hw]
            if not st['on'][side]: half[:] = self.off[side]
            else: cv2.addWeighted(self.lo[side], 1 - f, self.hi[side], f, 0, dst=half)
        lit = np.zeros((PH // 4, PW // 4, 3), np.uint8)
        for p in self.pins:
            on = st['on'][p['side']]; x, y, rad, h = self.tip(p, i, st); g = (int(round(p['gx'])), int(round(p['gy']))); c = (int(round(x)), int(round(y)))
            if p['egg']: col = (255, 255, 255)
            elif on: col = shade(self.cols[p['side']], p['tint'] * (0.72 + 0.28 * st['flash'][p['side']]))
            else: col = shade((70, 74, 90), p['tint'])
            if h > 0.02:
                cv2.line(img, g, c, shade(col, 0.55), 2, cv2.LINE_AA); cv2.circle(img, g, 2, shade(col, 0.7), -1, cv2.LINE_AA)
            if on or p['egg']:
                cv2.circle(img, c, int(round(rad)) + 3, shade(col, 0.32), -1, cv2.LINE_AA)
                cv2.circle(lit, (c[0] // 4, c[1] // 4), 2 if p['egg'] else max(2, int(rad) // 3 + 1), shade(col, (0.5 if p['egg'] else 0.38) + 0.5 * h), -1)
            cv2.circle(img, c, int(round(rad)), col, -1, cv2.LINE_AA)
            if on and not p['egg']: cv2.circle(img, c, max(1, int(rad) - 3), tuple(int(v + (255 - v) * 0.3) for v in col), -1, cv2.LINE_AA)
        for side in (0, 1):                                                     # each half glows on its own: a lit half's light never spills onto a dark one
            q = PW // 8; half = img[:, side * hw:(side + 1) * hw]
            cv2.add(half, cv2.resize(cv2.GaussianBlur(np.ascontiguousarray(lit[:, side * q:(side + 1) * q]), (0, 0), 4), (hw, PH)), dst=half)
        confetti(img, st, self.cols, self.seed, n=70, size=5)
        return img

    def egg(self, i, st):
        x, y, rad, _h = self.tip(self.e, i, st)
        return (int(x), int(y - rad))
