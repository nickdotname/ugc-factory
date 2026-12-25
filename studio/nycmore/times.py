"""When and where in the song each New York film stands, and what is heard besides the song. No Blender here, so tests and the sound run anywhere."""
FPS = 30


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

    MUTE = [(27.5, 28.0)]                                          # the half beat before the pop: only his wings and the rubber


FILMS = {'pigeon': Pigeon}
