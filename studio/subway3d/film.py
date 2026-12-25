"""Rule 1: never get in the empty car. The clock (90.00 a minute, nine bars and a beat and a half, 25 seconds) and what everybody does at a moment."""
import math, sys, os
import numpy as np
BEAT = 60 / 90; BAR = 4 * BEAT; FPS = 30; DUR = 9 * BAR + 1.5 * BEAT; N = round(DUR * FPS)
OPEN, POP, IN, SHUT, SNIFF, LOOK, STOP, PA, GO, SPLAT = 2 * BAR, 2 * BAR + BEAT, 3 * BAR - BEAT, 3 * BAR, 4.75 * BAR, 5 * BAR, 6 * BAR, 7 * BAR, 8 * BAR, 0.
SUNG = dict(that=106.43, station=106.77, **{'is': 107.85}, under=108.19, maintenance=109.26)          # in the song, as in lines.json (Dylan, 2026-12-23)
LINE = 105.452                                                                                       # the bar of the song that sits on PA (beat 158 of its grid)
WORD = {k: PA + v - LINE for k, v in SUNG.items()}; SPLAT = PA + 109.97 - LINE                          # his face meets the glass on "te-NANCE"
CUTS = [('glass', 0), ('vista', BAR), ('no', 1.5 * BAR), ('run', OPEN), ('bliss', SHUT), ('lie', 4 * BAR), ('nose', SNIFF), ('him', LOOK), ('lurch', 5.5 * BAR), ('held', STOP), ('sign', PA), ('gone', GO), ('back', SPLAT - .10)]
PATS, SCOOT = [STOP + k * BEAT for k in (1.33, 1.67, 2.75, 3.08)], STOP + 2.1 * BEAT                      # "sit, sit"; he makes room; "sit, sit"
def shot(t): return [c for c in CUTS if t >= c[1] - 1e-4][-1]


class Film:
    def __init__(self, w=1080, samples=32):
        import bpy, kit, car, people
        global K; K = kit; self.bpy, self.carm = bpy, car; bpy.ops.wm.read_factory_settings(use_empty=True); s = self.s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.max_bounces = 5; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transparent_max_bounces = 14; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.use_light_tree = False
        s.render.resolution_x, s.render.resolution_y = w, w * 16 // 9; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.render.image_settings.file_format = 'PNG'
        wd = bpy.data.worlds.new('w'); s.world = wd; wd.use_nodes = True; self.bg = wd.node_tree.nodes['Background']; cam = bpy.data.cameras.new('c'); self.cam = bpy.data.objects.new('c', cam); s.collection.objects.link(self.cam); s.camera = self.cam; cam.sensor_fit = 'HORIZONTAL'; cam.dof.use_dof = True; cam.clip_start = .02; cam.clip_end = 200
        self.lamps = {}
        for n, size in (('key', .9), ('rim', .7), ('fill', 1.4)): l = bpy.data.lights.new(n, 'AREA'); l.size = size; o = bpy.data.objects.new(n, l); s.collection.objects.link(o); o.visible_camera = False; self.lamps[n] = o
        self.B = car.Car(0, 'B'); self.A = None; self.out = car.Outside(); self.plat = None; P = people.Person
        self.hero = P('hero'); self.fish = people.Fish()
        self.crowd = [P('c0', '#b8a2ff', '#1d1b26', 'bun', '#4b2a63', eye='#1c3a2a'), P('c1', '#8fd8c4', '#5b1f33', 'phones', '#ff4f6d'), P('c2', '#ffe45c', '#22242e', 'brim', '#c23a52', size=.93, eye='#22405a'), P('c3', '#9cc8ff', '#3c4a2c', 'cap', '#e8e2d0'), P('c4', '#8fe3ff', '#191a22', 'curl', '#a4472a', size=.97), P('c5', '#d8e07a', '#2b2f52', 'pompom', '#ff8a3c', size=.9), P('c6', '#aebbd6', '#17171d', 'phones', '#35c9ff', size=1.05), P('c7', '#ff9a4d', '#403048', 'beanie', '#2fae7a', size=1.04)]
        self.fog = K.obj('fog', K.mist('fog')); K.fill(self.fog.data, [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [[(0, 1, 2, 3)]]); self.fog.visible_shadow = False

    def look(self, at, to, fov, focus=None, f=.6, roll=0., up=None):
        from mathutils import Matrix, Vector
        a, b = Vector(at), Vector(to); q = (b - a).to_track_quat('-Z', 'Y').to_euler() if up is None else (lambda z: (lambda x: Matrix((x, z.cross(x), z)).transposed().to_euler())(Vector(up).cross(z).normalized()))((a - b).normalized()); self.cam.location = a; q.rotate_axis('Z', roll); self.cam.rotation_euler = q; self.cam.data.lens = 18 / math.tan(math.radians(fov / 2)); self.cam.data.dof.focus_distance = float(np.linalg.norm(np.asarray(focus if focus is not None else to, float) - at)); self.cam.data.dof.aperture_fstop = f

    def light(self, key=None, rim=None, fill=None, amb=(.5, .55, .75, .25)):
        from mathutils import Vector
        for n, v in (('key', key), ('rim', rim), ('fill', fill)):
            o = self.lamps[n]; o.hide_render = v is None
            if v: at, to, e, c = v; o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); o.data.energy = e; o.data.color = K.lin(c)[:3]
        self.bg.inputs[0].default_value = (*amb[:3], 1); self.bg.inputs[1].default_value = amb[3]

    def breath(self, t, k, at, much): self.fog.hide_render = much < .02; self.fog.location = (at[0], -.012, at[1]); self.fog.scale = (.10 + .05 * k, 1, .075 + .045 * k); self.fog.data.materials[0].node_tree.nodes['much'].inputs[1].default_value = .55 * much * (.35 + .65 * k)

    # ---- the packed car: everybody faces the end window, heads shaking together when they are asked to
    PACK = [(-.58, .60, 1.0), (.60, .58, 1.0), (-.24, 1.06, 1.20), (.98, 1.05, 1.14), (-1.02, 1.10, 1.14), (.36, 1.16, 1.22), (-.66, 1.62, 1.40), (.06, 1.72, 1.46)]
    def pack(self, t, no=0., y0=0., bob=0., gaze=(0, 0), squash=0.):
        for i, (c, (x, y, z)) in enumerate(zip(self.crowd, self.PACK)):
            b = t / BEAT + i * .31; sw = math.sin(t * 2.1 + i) * .03; tired = .35 + .25 * math.sin(i * 1.9); sh = no * .55 * math.sin(math.pi * (t / BEAT) * 1.0 + 0) 
            c.draw(at=(x + sw * .6, y0 + y, (z - 1) * 1.), rot=(0, sw, 0), head=(.05 * math.sin(b) + bob * .05, sw, sh + (1 - no) * .16 * math.sin(t * .7 + i * 2)), lid=[(.55 + .35 * (1 - tired)) * (1 - no) + .42 * no] * 2, low=[-.75] * 2, gaze=(gaze[0] * no - (0 if no else .2 * math.sin(i * 3)), gaze[1] - .1), brow=(-.2 + .5 * no * (i % 2), .25 - .5 * (i % 3 == 0)), smile=-.55 if not no else -.9, wide=.8, lh=(-.24, -.24, .80), rh=(.30, -.10, 1.28 if i % 3 == 1 else .70))

    def draw(self, t):
        name, t0 = shot(t); u = t - t0; b = t / BEAT; self.car = self.B; hero, fish, B, out = self.hero, self.fish, self.B, self.out
        if self.A: self.A.off()
        if name == 'run' and not self.plat: self.plat = self.carm.Platform()
        if self.plat: self.plat.show(name == 'run')
        if name != 'run': [c.hide() for c in self.crowd]
        fish.hide(); hero.hide(); self.fog.hide_render = True; rattle = .004 * math.sin(t * 31) + .003 * math.sin(t * 47 + 1) if t < STOP or t > GO - .7 else 0
        moving = t if t < STOP else STOP + max(0, t - GO + .55); getattr(self, 's_' + name)(t, u, b, rattle, moving)

    # 1. his face on the glass
    def s_glass(self, t, u, b, r, mv, late=0.):
        K_ = K.keys; look = K.ease(t, 1.25, 1.65); off = K.ease(t, 1.95, 2.35); self.B.show('PS', lamps=.85, sway=.10 * math.sin(t * 2.2)); self.out.show(mv * 9); push = .05 * math.sin(t * 5.2) * (1 - off) + .02 * K.ring(u - .0, 4, 20)
        sq = 1 - off; blink = max(0, 1 - abs(t - 1.18) / .09)
        self.hero.draw(at=(-.02 + .02 * math.sin(t * 2), .42 - .165 * sq - .02 * push, .03), rot=(.08 * sq, .05, 0), head=(-.10 * sq - .05 * off, .22 * sq - .02, -.66 * sq), lid=[K_(t, (0, .45), (1.2, .40), (1.5, 1.25))] * 2 if not blink else [.45 - 1.2 * blink] * 2, low=[K_(t, (0, -.35), (1.2, -.35), (1.6, -1.2))] * 2, gaze=(K_(t, (0, .75), (.55, .75), (.75, -.35), (1.25, -.3), (1.45, .55 * sq)), K_(t, (0, .1), (.7, -.2), (1.3, .0))), pupil=1 + .35 * look, brow=(K_(t, (0, -.4), (1.25, -.3), (1.6, 1.1)), K_(t, (0, -.7), (1.6, -.3))), smile=K_(t, (0, -.8), (1.7, -.3), (2.4, .9)), open=K_(t, (0, .10), (1.3, .08), (1.75, .5), (2.4, .32)), wide=K_(t, (0, .7), (1.7, .75), (2.4, 1.05)), puff=.5 * sq, lh=(-.27, -.115, 1.10), rh=(.29, -.13, .96), glass=.0 if sq > .02 else None)
        self.pack(t, 0); self.look((.0 + r, -.84 - .14 * off, 1.39 + r), (.0, .3, 1.43), 47, (0, .02, 1.35), 1.8); self.breath(t, .5 + .5 * math.sin(t * 3.1), (.02, 1.17), .55 * sq); self.light(key=((-.75, -.85, 1.95), (0, .1, 1.35), 19, '#fff0dc'), rim=((.9, .55, 2.15), (0, .3, 1.4), 9, '#9fd0ff'), fill=((.8, -1.2, 1.0), (0, .2, 1.3), 5, '#ffd9c8'))

    # 2. what he sees: nobody
    def s_vista(self, t, u, b, r, mv):
        k = K.ease(t, BAR - .1, 1.5 * BAR + .3); self.B.show('E', lamps=1.35, warm=.75, sway=.10 * math.sin(t * 2.2)); self.B.say(['PLENTY', 'OF SEATS'], None, (0, 3.30, 2.03)); self.out.show(mv * 9); self.look((0 + r, .10 + 1.25 * k, 1.25 + r), (0, 6, 1.18), 58, (0, 4.6, 1.4), 4); self.light(key=((0, 7.6, 2.2), (0, 3, .6), 90, '#ffc46a'), amb=(1., .78, .45, .30))

    # 3. he beams; behind him the whole car says no
    def s_no(self, t, u, b, r, mv):
        self.B.show('PS', lamps=.95, warm=.15, sway=.10 * math.sin(t * 2.2)); self.out.show(mv * 9); h = abs(math.sin(math.pi * b)); self.pack(t, 1, gaze=(0, 0))
        self.hero.draw(at=(-.10, .40, -.15 + .025 * h), head=(.02 - .05 * h, .06 * math.sin(math.pi * b), 0), lid=(1.25, 1.25), low=(-1.15, -1.15), gaze=(.25 * math.sin(u * 5), 0), pupil=1.4, brow=(1.1, -.2), smile=1.25, open=.55, wide=1.25, lh=(-.27, -.24, 1.02 + .03 * h), rh=(.27, -.24, 1.02 + .03 * h))
        self.look((0 + r, -1.12 + .10 * u, 1.40 + r), (0, .3, 1.425), 47, (0, .35, 1.36), 4.5); self.light(key=((-.30, -.62, 1.80), (-.1, .2, 1.2), 11, '#ffeed2'), rim=((.9, .55, 2.15), (0, .3, 1.4), 9, '#9fd0ff'), fill=((.8, -1.2, 1.0), (0, .2, 1.3), 6, '#ffd08a'))

    # 4. out like a cork, and in next door
    def s_run(self, t, u, b, r, mv):
        if not self.A: self.A = self.carm.Car(-(self.carm.L + .55), 'A', False)
        o = K.ease(t, OPEN + .02, OPEN + .30); shut = K.ease(t, SHUT - .26, SHUT - .02); A0 = -(self.carm.L + .55); yA, yB = A0 + 7.85, 1.85
        self.A.show('', lamps=1.2, door=0, doorL=o * (1 - K.ease(t, POP + 1.0, POP + 1.3))); self.B.show('', lamps=1.35, warm=.6, doorL=o * (1 - shut)); self.B.say(['PLENTY', 'OF SEATS'], None, (0, 3.30, 2.03)); self.out.show(None); q = t - POP
        # the crowd fills the doorway and bulges when he is squeezed out
        bul = .12 * K.ease(t, OPEN + .2, POP) * (1 - K.ease(t, POP, POP + .25)) + .05 * K.ring(q, 5, 22)
        spots = [(-.42, -.95), (.40, -.93), (-.02, -.62), (.52, -.35), (-.55, -.40), (.10, .05), (-.40, .35), (.45, .42)]
        for i, (c, (dy, x)) in enumerate(zip(self.crowd, spots)): away = K.ease(t, POP + .3 + .05 * i, POP + .8 + .05 * i); c.draw(at=(x - bul * (1 if x < -.5 else .3), yA + dy, (i > 4) * .10), rot=(0, 0, -math.pi / 2 + .1 * math.sin(i)), head=(.02, .05 * math.sin(t * 3 + i), .75 * away), lid=(.6, .6), low=(-.8, -.8), gaze=(.5 * away, 0), brow=(.1, .3), smile=-.7, wide=.8, lh=(-.22, -.24, .72), rh=(.22, -.22, .72 if i % 2 else 1.15))
        # him: a squeeze, a pop, four steps, a dive
        y = float(K.keys(t, (OPEN, yA), (POP, yA), (POP + .30, yA + .35), (IN + .02, yB - .14), (IN + .42, yB + .02))); x = float(K.keys(t, (OPEN, -1.02), (POP - .05, -1.14), (POP + .20, -2.15), (IN - .12, -2.05), (IN + .32, -.75))); run = K.ease(t, POP + .18, POP + .34) * (1 - K.ease(t, IN - .05, IN + .1)); ph = (t - POP) / (BEAT / 2) * math.pi; jump = math.sin(math.pi * min(1, max(0, (t - IN + .10) / .42))) * .34 + math.sin(math.pi * min(1, max(0, q / .28))) * .22
        yaw = float(K.keys(t, (POP, -math.pi / 2), (POP + .30, -math.pi / 2 - 1.10), (IN - .10, -math.pi / 2 - 1.10), (IN + .20, -math.pi / 2 - .7), (IN + .42, -math.pi / 2))); squeeze = K.ease(t, OPEN + .25, POP) * (1 - K.ease(t, POP, POP + .10)); st = .34 * run; s1, s2 = math.sin(ph), math.sin(ph + math.pi)
        self.hero.draw(at=(x, y, .02 + jump + .07 * run * abs(math.sin(ph))), rot=(.22 * run, 0, yaw), squash=1 + .16 * squeeze - .10 * K.ring(q, 6, 24), head=(-.12 * run + .05, 0, .30 * run - .55 * K.ease(t, OPEN + .3, POP - .1) * (1 - K.ease(t, POP, POP + .2))), lid=(1.2, 1.2), low=(-1.1, -1.1), gaze=(-.5 * (1 - K.ease(t, IN, IN + .3)), .0), pupil=1.25, brow=(1.0 - 1.6 * squeeze, -.3 - .6 * squeeze), smile=1.1 - 1.9 * squeeze, open=.55 - .3 * squeeze, wide=1.1 - .4 * squeeze, puff=squeeze, lf=(-.11, -st * s1, .13 * run * max(0, math.cos(ph))), rf=(.11, -st * s2, .13 * run * max(0, -math.cos(ph))), lh=(-.33 - .1 * jump, -.05 + st * s1 * 1.0, .74 + .5 * jump * 2), rh=(.33 + .1 * jump, -.05 + st * s2 * 1.0, .74 + .5 * jump * 2))
        cy = float(np.mean([K.keys(t + d, (OPEN, yA), (POP, yA), (POP + .30, yA + .35), (IN + .02, yB - .14), (IN + .42, yB)) for d in np.linspace(-.12, .22, 9)])); hit = .02 * K.ring(t - SHUT + .03, 9, 40) + .015 * K.ring(q, 8, 36); self.look((-5.6, cy - .15, 1.35 + hit), (0, cy, 1.32 + hit), 27, (-1.6, y, 1.2), 1.3); self.light(key=((-5.2, cy - 1.6, 3.1), (-1, cy, 1.0), 170, '#ffe9cc'), fill=((-5, cy + 2.6, 1.6), (-1, cy, 1.0), 60, '#bcd6ff'), amb=(.5, .5, .8, .22))

    # 5. all of it is his
    def s_bliss(self, t, u, b, r, mv):
        self.B.show('LbS', lamps=1.15, warm=.45, sway=.12 * math.sin(math.pi * b)); self.out.show(mv * 9, left=False); h = abs(math.sin(math.pi * b)); y0 = 3.55; a = u * TAU_ / (2 * BEAT) * .5; k = K.ease(u, 2 * BEAT - .1, 2 * BEAT + .25)      # half: round the pole, half: arms out
        if u < 2 * BEAT:
            an = -math.pi / 2 - .3 + u / (2 * BEAT) * TAU_; x, y = .42 * math.cos(an), y0 + .42 * math.sin(an); yaw = an + .30; Rz = np.array([[math.cos(yaw), math.sin(yaw)], [-math.sin(yaw), math.cos(yaw)]]); hd = Rz @ np.array([-x, y0 - y]); self.hero.draw(at=(x, y, .05 + .05 * h), rot=(.0, 0, yaw), head=(-.15, .12, 0), lid=(.55, .55), low=(-.45, -.45), gaze=(0, .1), brow=(1., -.1), smile=1.3, open=.6, wide=1.25, lh=(hd[0], hd[1], 1.05), rh=(.52, -.10, 1.10), lf=(-.10, .0, 0), rf=(.22, .25, .22))
        else:
            sw = math.sin(math.pi * b); self.hero.draw(at=(-.18, 4.35, .03 * h), rot=(0, .10 * sw, -math.pi / 2 + .12 * sw), lean=(.05 * sw, 0), hip=.48 + .03 * h, head=(-.12 + .10 * h, .16 * sw, 0), lid=(.42, .42), low=(-.25, -.25), gaze=(0, 0), brow=(1.1, -.2), smile=1.35, open=.5, wide=1.2, lh=(-.62, -.10, 1.16 + .16 * h), rh=(.62, -.10, 1.16 + .16 * h), lf=(-.15, 0, .07 * max(0, sw)), rf=(.15, 0, .07 * max(0, -sw)))
        y = 3.55 + .8 * K.ease(u, 2 * BEAT - .15, 2 * BEAT + .25); kick = .03 * math.exp(-6 * (b % 1)); self.look((-2.75 + kick + .10 * u, y - .35 + r, 1.12 + r), (.2, y, 1.17), 44, (0, y, 1.2), 1.6); self.light(key=((-2.0, y - 1.3, 2.2), (0, y, 1.0), 42, '#ffe2b0'), rim=((.9, y + 1.0, 2.1), (0, y, 1.2), 14, '#ffb060'), fill=((-2.2, y + 1.6, .9), (0, y, 1.), 14, '#ffd9c8'))

    def s_lie(self, t, u, b, r, mv):
        """From above, the length of the bench: three seats would do, he has five."""
        self.B.show('CHS', lamps=1.1, warm=.4); self.out.show(mv * 9); h = abs(math.sin(math.pi * b)); s = math.sin(math.pi * b)
        self.hero.draw(at=(1.08, 3.55, .66), rot=(-math.pi / 2, 0, 0), hip=.50, head=(-.10 + .06 * h, .20 * s, -.20), lid=(.10, .10), low=(.0, .0), brow=(.9, -.1), smile=1.35, wide=1.15, lh=(-.46 - .06 * s, -.22, 1.28 + .16 * h), rh=(.30, .05, 1.46), lf=(-.13, -.14, -.02), rf=(.10 + .16 * s, -.34, .06 + .05 * h))
        self.look((.92 + r, 4.24 - .08 * u, 4.0 - .16 * u), (.99, 4.26, .5), 27, (1., 4.3, .8), 2.0, up=(.16 - .05 * u, 1, 0)); self.light(key=((-.6, 3.3, 2.6), (1.1, 4.3, .6), 44, '#ffe2b0'), fill=((-.9, 5.6, 1.9), (1.1, 4.5, .7), 16, '#ffd9c8'))

    # 6. the nose knows
    def s_nose(self, t, u, b, r, mv):
        self.B.show('LbS', lamps=1.05, warm=.3, sway=.1 * math.sin(t * 2)); self.out.show(mv * 9); s1 = K.ring(u - .02, 9, 26) + K.ring(u - BEAT / 2, 9, 26); w = K.ease(u, .42, .62)
        self.hero.draw(at=(.30, 4.35, .0), rot=(0, 0, -math.pi / 2 - .1), head=(-.10 - .10 * s1, 0, .0), up=.03 * s1, lid=[.35 + .85 * w] * 2, low=[-.25 - .7 * w] * 2, gaze=(.95 * K.ease(u, .50, .62), 0), brow=(.6 + .5 * w, -.2), smile=1.2 - 1.9 * w, wide=1.1 - .4 * w, puff=.25 * abs(s1), lh=(-.30, -.1, .72), rh=(.30, -.1, .72))
        self.look((-.72, 4.30, 1.36), (.30, 4.35, 1.33), 50, (.08, 4.35, 1.33), 1.6); self.light(key=((-1.0, 3.5, 2.0), (.3, 4.35, 1.3), 14, '#ffe2b0'), rim=((.9, 5.0, 2.1), (.3, 4.35, 1.3), 9, '#b8ff7a'), fill=((-1.0, 5.2, 1.0), (.3, 4.35, 1.3), 5, '#ffd9c8'))

    # 7. the reason
    FISH = (1.17, 5.65, .455)
    def s_him(self, t, u, b, r, mv):
        self.B.show('LbS', lamps=1.0, warm=.1, sway=.1 * math.sin(t * 2)); self.out.show(mv * 9); k = K.ease(u, 0, .30); n = K.ease(u, BEAT, BEAT + .22); nod = .22 * math.sin(math.pi * min(1, max(0, (u - 1.40 * BEAT) / .36)))
        self.fish.draw(self.FISH, rz=-math.pi / 2, turn=-.62 * n, gaze=-.5 * n, blink=max(0, 1 - abs(u - BEAT * .8) / .08), mouth=.25 + .5 * max(0, math.sin(t * 9)) * (u < BEAT), t=t, nod=nod)
        self.look((-.85, 4.95 + .55 * k, 1.12 + r), (1.2, 5.60, 1.08), 47, (1.0, 5.62, 1.1), 1.6); self.light(key=((-.6, 4.7, 2.1), (1.1, 5.6, .9), 26, '#fff0d8'), rim=((.9, 6.6, 2.0), (1.1, 5.6, 1.0), 10, '#a8ff5a'), fill=((-.9, 6.4, .8), (1.1, 5.6, .8), 9, '#c8ffd8'))

    def s_lurch(self, t, u, b, r, mv):
        """Out. He runs at us with everything he has, and the train has other plans."""
        self.B.show('', lamps=1.0 - .3 * K.ease(t, STOP - .1, STOP), warm=.1, sway=.1 * math.sin(t * 2)); self.B.say(['NEXT STOP:', 'FRESH AIR'], None, *self.SIGN); self.out.show(mv * 9); ph = u / (BEAT / 2) * math.pi; s1, s2 = math.sin(ph), -math.sin(ph); go = min(1, u / (2 * BEAT)); wv = math.sin(ph * 2)
        self.hero.draw(at=(-.20 - .14 * go, 4.6 - 1.35 * go, .06 * abs(s1)), rot=(.18, .06 * s1, .05), head=(-.10, .05 * s2, 0), lid=(1.35, 1.35), low=(-1.2, -1.2), gaze=(0, .05), pupil=.7, brow=(1.2, -1.2), smile=-.7, open=.8, wide=1.05, sweat=t, lf=(-.12, -.30 * s1, .12 * max(0, math.cos(ph))), rf=(.12, -.30 * s2, .12 * max(0, -math.cos(ph))), lh=(-.45, -.15 + .1 * wv, 1.42 + .10 * wv), rh=(.45, -.15 - .1 * wv, 1.42 - .10 * wv))
        self.him2(t, turn=-.35, gaze=-.3); p, q, f = self.CAM; self.look((p[0] + r, p[1], p[2] + r), q, f, (-.2, 3.6, 1.3), 3.0); self.stage(t, 1.)

    def him2(self, t, **kw): m = min(1, max(0, (t - SCOOT) / .3)); self.fish.draw((1.15, 3.78 + .42 * K.ease(m, 0, 1), .455 + .07 * math.sin(math.pi * m)), **dict(dict(rz=-math.pi / 2 - .35, turn=-.35, gaze=-.55, t=t, mouth=.18, s=1.12), **kw))
    SIGN = ((.12, 2.84, 2.05), -.19)

    def two(self, t, **kw):
        """The two of them down the aisle, the sign over them: he holds his nose, the fish has room beside him."""
        d = dict(at=(-.34, 3.25, 0), rot=(0, 0, .12), lh=(-.27, -.12, .60), rh=(.27, -.12, .60)); d.update(kw); self.hero.draw(**d)

    CAM = ((-.22, .98, 1.18), (.44, 4.4, 1.38), 56)
    def s_held(self, t, u, b, r, mv):
        jolt = K.ring(u, 4.5, 17); self.B.show('', lamps=.62, warm=.25, sway=.45 * jolt); self.B.say(['BEING HELD', 'MOMENTARILY'], None, *self.SIGN); self.out.show(mv * 9); g = K.ease(u, .3, 2.6); pat = sum(math.sin(math.pi * min(1, max(0, (t - k) / .22))) for k in PATS)
        yw = float(K.keys(u, (.95, 0), (1.15, .75), (1.95, .75), (2.12, 0))); self.two(t, rot=(.20 * jolt, 0, .12), head=(.05, .04 * jolt, yw), rh=(.075 + .17 * math.sin(yw), -.40 + .06 * yw, 1.185), green=.4 * K.ease(u, .15, .40) + .4 * g, puff=1.0 * K.ease(u, .15, .4) + .12 * math.sin(t * 23) * g, lid=[1.25 - .15 * g] * 2, low=[-1.1] * 2, gaze=(float(K.keys(u, (.75, 0), (.95, .95), (2.0, .95), (2.15, 0))), 0), pupil=.8, brow=(.8, -.9), smile=-.35, wide=.45, sweat=t)
        self.him2(t, blink=max(0, 1 - abs(u - 1.45) / .08), pat=pat)
        p, q, f = self.CAM; self.look((p[0], p[1] + .06 * u, p[2] + .02 * jolt), q, f, (-.2, 3.3, 1.3), 3.0, roll=.035 * jolt); self.stage(t, .85)

    def stage(self, t, k): self.light(key=((-.9, 1.7, 2.1), (-.2, 3.3, 1.2), 20 * k, '#ffe6c4'), rim=((.3, 4.3, 2.2), (-.2, 3.3, 1.2), 11 * k, '#a8ff5a'), fill=((1.0, 1.9, 1.2), (.4, 3.5, .9), 9 * k, '#bcd0ff'), amb=(.4, .45, .75, .16))

    # 8. the driver's voice is the song: "that station is..."
    def s_sign(self, t, u, b, r, mv):
        n = sum(t >= WORD[w] - .03 for w in ('that', 'station', 'is')); hope = K.ease(t, WORD['that'], WORD['that'] + .2); go = K.ease(t, GO - .55, GO); self.B.show('', lamps=.62 + .25 * go, warm=.25, sway=-.16 * go); self.B.say(*((['THAT STATION', 'IS'], n) if n else (['BEING HELD', 'MOMENTARILY'], None)), *self.SIGN); self.out.show(mv * 9); k = K.ease(u, 0, 1.6)
        self.two(t, head=(-.22 * hope, 0, .10), green=.8, puff=1. + .10 * math.sin(t * 25), lid=(1.3, 1.3), low=(-1.1, -1.1), gaze=(.1, .9 * hope), pupil=1 + .3 * hope, brow=(1.2, -.9), smile=-.1 + .4 * hope, wide=.45, sweat=t, rh=(.075, -.40, 1.185 + .04 * hope))
        self.him2(t, gaze=-.3, blink=max(0, 1 - abs(u - .5) / .08), nod=-.18 * hope)
        p, q, f = self.CAM; self.look((p[0], p[1] + .06 * BAR + .06 * k, p[2]), (q[0], q[1], q[2] + .06 * k), f, (-.2, 3.3, 1.3), 3.0); self.stage(t, .9)

    # 9. "...under maintenance", and it goes by
    def s_gone(self, t, u, b, r, mv):
        n = 1 + (t >= WORD['maintenance'] - .03); y = 4.85; self.B.show('LbH', lamps=.95, warm=.1); self.B.say(['UNDER', 'MAINTENANCE'], n, (-.15, y - .10, 2.04), -math.pi / 2); self.out.show(None, 13 - 12 * u); fall = K.ease(t, WORD['maintenance'] - .1, WORD['maintenance'] + .25); tr = float(K.keys(u, (0, .2), (.5, -.9), (.75, -.9), (1.05, .0)))
        self.hero.draw(at=(.32, y + .28, 0), rot=(0, 0, -math.pi / 2 + .25), head=(-.05 + .2 * fall, 0, -tr * .9), green=.85, puff=1.0 * (1 - fall), lid=[1.35 - .45 * fall] * 2, low=[-1.2, -1.2], gaze=(-tr * .8, .1), pupil=.8, brow=(1.2, -1.2), smile=-.5 - .7 * fall, open=.85 * fall, wide=.6 + .5 * fall, sweat=t, lh=(-.30, -.20, .80 + .62 * fall), rh=(.30 - .225 * (1 - fall), -.20 - .20 * (1 - fall), 1.150 + .26 * fall))
        self.fish.draw((1.12, y - .62, .455), rz=-math.pi / 2 + .15, turn=.45, gaze=.5, blink=max(0, 1 - abs(u - .9) / .08), t=t, mouth=.18, nod=.12 * fall, s=1.1)
        self.look((-2.35 + r, y - .10, 1.30 + r), (1.0, y - .10, 1.40), 45, (.2, y, 1.3), 3.0); self.light(key=((-1.7, y + 1.3, 2.2), (.4, y, 1.2), 34, '#ffe6c4'), rim=((1.3, y + 1.2, 1.9), (.3, y, 1.3), 16, '#d8f0ff'), fill=((-1.8, y - 1.6, 1.1), (.6, y - .3, 1.), 16, '#bcd0ff'), amb=(.4, .45, .75, .2))

    # 10. the first picture again, from the wrong side
    def s_back(self, t, u, b, r, mv):
        hit = K.ease(t, SPLAT - .10, SPLAT); sq = hit; sl = K.ease(t, SPLAT + .45, DUR + .3); self.B.show('PS', lamps=.95, warm=.1, sway=.1 * math.sin(t * 3)); self.out.show(mv * 9); j = K.ring(t - SPLAT, 7, 30)
        self.hero.draw(at=(-.165, .62 - .365 * hit, .03 - .07 * sl), rot=(.08 * sq, .05, 0), head=(-.10, .10 * sq - .10 * sl, -.66 * sq), green=.7, lid=(.95 - .5 * sl, .95 - .5 * sl), low=(-.8, -.8), gaze=(.1 * sl, .0), pupil=.9, brow=(.9, -1.2), smile=-.9, open=.45 - .3 * sl, wide=.85, puff=.5, sweat=t, lh=(-.27, -.105, 1.18 - .10 * sl), rh=(.27, -.12, 1.02 - .10 * sl), glass=0. if hit > .3 else None)
        up = K.ease(t, SPLAT + .30, SPLAT + .62); self.fish.draw((1.10 - .52 * up, .78, .88 + .03 * abs(math.sin(math.pi * t / BEAT))), rz=-.25, s=1.1, turn=0, gaze=-.15, t=t, wave=K.ease(t, SPLAT + .75, SPLAT + .9), mouth=.2, blink=max(0, 1 - abs(t - SPLAT - 1.3) / .07))
        self.look((r + .012 * j, -.90, 1.39 + r), (0, .3, 1.43), 47, (0, .02, 1.35), 3.2); self.breath(t, .5 + .5 * math.sin(t * 6), (-.08, 1.16), .6 * hit); self.light(key=((-.75, -.85, 1.95), (0, .1, 1.35), 19, '#fff0dc'), rim=((.9, .55, 2.15), (0, .3, 1.4), 8, '#a8ff5a'), fill=((.8, -1.2, 1.0), (0, .2, 1.3), 5, '#ffd9c8'))


TAU_ = 2 * math.pi


def render(out, frames, w=1080, samples=32):
    import time; os.makedirs(out, exist_ok=True); F = Film(w, samples)
    for i in frames:
        a = time.time(); F.draw(i / FPS); F.s.render.filepath = os.path.join(out, '%05d.png' % i); F.bpy.ops.render.render(write_still=True); print('picture %d %s %.1f s' % (i, shot(i / FPS)[0], time.time() - a), flush=True)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); a = sys.argv[1:]; g = lambda k, d: a[a.index(k) + 1] if k in a else d
    fr = [int(x) for x in g('--pictures', '').split(',') if x] or [min(N - 1, round(float(x) * FPS)) for x in g('--at', '0').split(',')]
    render(a[0], fr, int(g('--w', 1080)), int(g('--samples', 32)))
