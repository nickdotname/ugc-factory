"""When and where in the song each New York film stands, and what is heard besides the song. No Blender here, so tests and the sound run anywhere."""
FPS = 30


def text(im, lines, y, size, a=1.0, font='Montserrat', gap=1.18, x=540):
    """White words with a soft shadow on a BGR picture; y is the middle of the first line."""
    import os, numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts'); f = ImageFont.truetype(os.path.join(d, FONT), size); m = Image.new('L', (im.shape[1], im.shape[0])); q = ImageDraw.Draw(m)
    try: f.set_variation_by_axes([720])
    except Exception: pass
    for k, l in enumerate(lines): q.text((x, y + k * size * gap), l, font=f, fill=255, anchor='mm')
    sh = np.asarray(m.filter(ImageFilter.GaussianBlur(size * .16)), 'f4')[..., None] / 255; t = np.asarray(m, 'f4')[..., None] / 255 * a; sh = np.clip(sh * 1.5, 0, 1) * .62 * a; o = im.astype('f4') * (1 - sh); return np.clip(o * (1 - t) + 255 * t, 0, 255).astype('u1')


FONT = 'Figtree.ttf'


class Pigeon:
    """Talk, from the pick-up bar before its drop (beat 28 of song.json): the drop is beat 4 of the film, 1.97 s in."""
    SONG, BEAT0, BEATS, BPM = 'talk', 28, 48, 122.0; SPB = 60 / BPM; N = int(round(BEATS * SPB * FPS))
    EVENTS = dict(snap=.52, snap2=3.06, drop=4, tower=8, tower2=11, cab=14, arch=16, flatiron=20, pop=28, blimp=32, ring=36, bagel_down=45)

    @staticmethod
    def noises(n):
        from . import noises as Z
        K = Z.Track(n); t = lambda b: b * Pigeon.SPB; A = K.add
        A(t(.02), Z.coo(1.12), .10, .3); A(t(.52), Z.snap(), .55, .1); A(t(2.62), Z.wing(.2), .30, .2); A(t(3.06), Z.snap(), .60, .1); A(t(3.5), Z.squeak(.25), .05, -.3); A(t(4.0), Z.whoosh(1.0, 120, 2200, .12), .55)
        for k in range(9, 87):                                    # a wing beat every half beat, on it
            b = k / 2
            if 28.9 < b < 32 or 36.6 < b < 39 or b > 43.9: continue
            A(t(b) - .02, Z.wing(.16), .11 if not 26 < b < 29 else .24, .15 * (-1) ** k)
        for b, g, s in ((8, .5, .5), (11, .45, .45), (16, .55, .5), (18.6, .3, .7), (22.5, .3, .9), (33, .3, 1.2), (35.0, .45, .8), (41, .3, 1.2), (43.2, .4, .7)): A(t(b), Z.whoosh(s, 160, 3200), g, 0, True)
        A(t(14), Z.clunk(), .75); A(t(14), Z.boing(150, .4), .22); A(t(27.45), Z.squeak(.27), .26, .1); A(t(28), Z.pop(), 1.25); A(t(28.35), Z.coo(1.3)[:int(.36 * Z.SR)], .16); A(t(29.0), Z.fall(1.45), .11); A(t(29.3), Z.wind(1.4), .22); A(t(32), Z.boing(92, .8), .62); A(t(32), Z.plop(), .4)
        A(t(36), Z.ding(1318), .42, -.1); A(t(36.08), Z.ding(1318), .10, -.1); A(t(36.75), Z.clunk(), .22)
        for b in (38.05, 38.52): A(t(b), Z.squeak(.13), .16); 
        A(t(39.98), Z.ding(1975, .9), .22); A(t(39.0), Z.slide(.5), .14); A(t(44.2), Z.plop(), .30, .2); A(t(45.02), Z.plop(), .55, -.2); A(t(45.7), Z.coo(1.0), .17, .2); A(t(46.9), Z.slide(.35), .06, -.2); A(t(47.35), Z.squeak(.2), .05, -.3); return K.out()

    @staticmethod
    def words(im, i): return text(im, ['talk / close quarters'], 1500, 30, .62)

    MUTE = [(27.5, 28.0)]                                          # the half beat before the pop: only his wings and the rubber


class Ferry:
    """Myth of Sisyphus, from five bars before its band stops (beat 253) to two bars after it comes back (beat 285): loud, eight bars of almost nothing, loud.
    Measured on the drum stem: the loud part sits on 135.70 bpm (coherence .996); the band is cut at 113.15 s (beat 20.1), its fill starts at 126.06 (49.4) and it lands at 127.20 (51.9).
    song.json's beats wander in the quiet part, so the film keeps the drums' own grid."""
    SONG, BEAT0, BEATS = 'myth-of-sisyphus', 233, 60; SPB = 60 / 135.70; N = int(round(BEATS * SPB * FPS)); STOP, DROP = 20, 52
    EVENTS = dict(catch=1, catch2=11, catch3=18, stop=20, photo=44, drop=52)
    MUTE = []

    @staticmethod
    def words(im, i):
        b = i / FPS / Ferry.SPB; a = min(1, max(0, (9.2 - b) / .7)); im = text(im, ['he takes this ferry', 'every day.'], 330, 74, a) if a > 0 else im
        return text(im, ['myth of sisyphus / close quarters'], 1500, 30, .62)

    @staticmethod
    def noises(n):
        from . import noises as Z
        K = Z.Track(n); t = lambda b: b * Ferry.SPB; A = K.add; dur = n / Z.SR
        A(0, Z.engine(dur), .055); A(0, Z.sea(dur), .030); A(t(.15), Z.horn(1.5), .42)
        for a, b, g in ((4.0, 7.2, .55), (9, 11.6, .55), (13.4, 15.6, .55), (16.4, 18.2, .6), (18.4, 20.1, .6), (51.7, 54.6, .8)): A(t(a), Z.steps(34, t(b - a), int(a * 10)), g * .5, -.3 if a in (4, 13.4, 18.4) else .3)
        for b in (.45, 10.6, 17.7): A(t(b), Z.slide(.34), .13, -.4)
        for b in (1, 11, 18): A(t(b), Z.clunk()[:9000], .30, -.4)
        A(t(6.2), Z.slide(.3), .12, -.2); A(t(6.6), Z.plop(), .22, -.1)
        for b in (6.9, 10.9, 15.3, 18.1): A(t(b), Z.clunk(), .42, .3 if b in (6.9, 15.3) else -.3)
        A(t(20.0), Z.squeak(.5) * .5, .10); A(t(21.0), Z.steps(22, t(5), 5), .13)                              # they go in, it is cold
        A(t(28.8), Z.click(), .05); A(t(33), Z.slide(.4), .07); A(t(44), Z.click(), .42, -.1); A(t(44.12), Z.click(), .30, -.1); A(t(48.7), Z.coo(1.0), .15, .35)
        A(t(50.4), Z.steps(26, t(1.4), 9) * np_ramp(Z, t(1.4) + .3), .30); A(t(51.35), Z.slide(.2), .22); A(t(52), Z.horn(1.9), .50); A(t(59.5), Z.slide(.3), .12, -.4); return K.out()


def np_ramp(Z, s): x = Z.X(s); return x / s


FILMS = {'pigeon': Pigeon, 'ferry': Ferry}
