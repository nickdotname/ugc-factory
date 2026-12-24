"""Materials of the beach at night (Blender 4.x). All procedural. The small wiring helper is the one of studio/realkit (PR #674)."""
import bpy


def lin(h):
    if not isinstance(h, str): return tuple(h)[:3] + (1.0,)
    h = h.lstrip('#'); c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.0,)


class Mat:
    """m('ShaderNodeX', input=value-or-socket) adds a node; i0, i1.. are inputs by number."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.b = self.t.nodes['Principled BSDF']; self.out = self.t.nodes['Material Output']; self.v = {}; self.m.cycles.emission_sampling = 'NONE'

    def __call__(self, kind, _set=None, **inp):
        n = self.t.nodes.new(kind)
        for k, v in (_set or {}).items(): setattr(n, k, v)
        self.put(n, inp); return n

    def put(self, n, inp):
        for k, v in inp.items():
            k = k.replace('_', ' '); s = n.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
            else: s.default_value = v

    def set(self, **inp): self.put(self.b, inp); return self
    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self('ShaderNodeMath', dict(operation=op, use_clamp=clamp), i0=a, i1=b)
        if c is not None: self.put(n, {'i2': c})
        return n.outputs[0]
    def mul(self, a, b): return self.math('MULTIPLY', a, b)
    def add(self, a, b): return self.math('ADD', a, b)
    def noise(self, vec, scale, detail=3, rough=.55, dist=0.0): return self('ShaderNodeTexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def step(self, x, a, b): return self('ShaderNodeMapRange', dict(interpolation_type='SMOOTHSTEP'), i0=x, i1=a, i2=b, i3=0.0, i4=1.0).outputs[0]
    def mix(self, fac, a, b, how='MIX'): n = self('ShaderNodeMix', dict(data_type='RGBA', blend_type=how)); self.put(n, {'i0': fac, 'i6': a, 'i7': b}); return n.outputs[2]
    def attr(self, name, kind='GEOMETRY', out='Fac'): return self('ShaderNodeAttribute', dict(attribute_name=name, attribute_type=kind)).outputs[out]
    def vec(self, name): return self.attr(name, out='Vector')
    def objcol(self): return self('ShaderNodeObjectInfo').outputs['Color']
    def rnd(self): return self('ShaderNodeObjectInfo').outputs['Random']
    def pos(self): return self('ShaderNodeNewGeometry').outputs['Position']
    def value(self, name, v=1.0): n = self('ShaderNodeValue'); n.outputs[0].default_value = v; self.v[name] = n.outputs[0]; return n.outputs[0]
    def bump(self, h, strength=.2, dist=.02): return self('ShaderNodeBump', Height=h, Strength=strength, Distance=dist).outputs[0]
    def emit(self, col, strength): self.t.links.new(self('ShaderNodeEmission', Color=col, Strength=strength).outputs[0], self.out.inputs[0]); return self
    def __setitem__(self, k, x): self.v[k].default_value = float(x)


def skin(big=False):
    """Soft matte hide: the object's colour, a paler belly (m1), rosy cheeks (m2), freckles on the back that belong to the animal."""
    m = Mat('hide' + ('_big' if big else '')); r = m.vec('rest'); c = m.objcol(); k = 1.0
    hsv = lambda col, h, s, v: m('ShaderNodeHueSaturation', Color=col, Hue=h, Saturation=s, Value=v).outputs[0]
    vor = m('ShaderNodeTexVoronoi', Vector=r, Scale=9.0 if not big else 13.0, Randomness=1.0).outputs['Distance']; y = m('ShaderNodeSeparateXYZ', Vector=r); back = m.mul(m.step(m.math('MULTIPLY', y.outputs[1], -1.0), -.08, .22), m.step(y.outputs[2], .25, .7)); spots = m.mul(m.math('SUBTRACT', 1.0, m.step(vor, .20, .27)), back)
    base = m.mix(m.mul(m.noise(r, 5, 4), .5), c, hsv(c, .53, 1.1, .62)); base = m.mix(m.mul(spots, .75), base, hsv(c, .46, .75, 1.7)); rib = m.step(m.math('SINE', m.mul(y.outputs[2], 62.0)), -.75, -.15); pale = m.mix(.40, hsv(c, .45, .8, 1.6), lin('#ffd9b0')) if not big else m.mix(.80, c, lin('#ffa765')); base = m.mix(m.attr('m1'), base, m.mix(rib, m.mix(.45, pale, c), pale)); base = m.mix(m.mul(m.attr('m2'), .55), base, lin('#ff5a66'))
    if big: warts = m.noise(r, 26, 6, .65); pores = m('ShaderNodeTexVoronoi', Vector=r, Scale=60.0).outputs['Distance']; base = m.mix(m.mul(m.step(m.noise(r, 7, 6, .7), .52, .68), .7), base, lin('#2f5b3a')); m.set(Normal=m.bump(m.add(m.mul(warts, 1.4), m.mul(pores, .5)), .42, .30), Roughness=m.add(m.mul(warts, .5), .12), Coat_Weight=.35, Coat_Roughness=.25)
    else: m.set(Normal=m.bump(m.noise(r, 38, 3), .10, .01), Roughness=.50, Sheen_Weight=.35, Sheen_Roughness=.4, Coat_Weight=.12, Coat_Roughness=.3)
    return m.set(Base_Color=base)


def eye():
    """m1 is the cosine to where it looks: pupil, a lit ring of iris, warm white."""
    m = Mat('eye'); a = m.attr('m1'); p = m.step(a, .800, .822); i = m.step(a, .585, .61); ring = m.mix(m.step(a, .60, .80), m.attr('glow', 'OBJECT', 'Color'), lin('#1c1030')); c = m.mix(i, lin('#fff6e8'), ring); c = m.mix(p, c, lin('#050308')); m.set(Base_Color=c, Roughness=.12, Coat_Weight=1.0, Coat_Roughness=.03, Emission_Color=c, Emission_Strength=.10); return m


def mouth(): m = Mat('mouth'); t = m.step(m.attr('m1'), -.25, -.45); m.set(Base_Color=m.mix(m.step(m.math('MULTIPLY', m.attr('m1'), -1.0), .15, .35), lin('#3a0a1c'), lin('#ff6f7d')), Roughness=.35); return m


def crest():
    m = Mat('crest'); g = m.attr('glow', 'OBJECT', 'Color'); rib, rho = m.attr('m1'), m.attr('m2'); r2 = m.math('POWER', rib, 2.2); lit = m.mul(m.add(m.mul(r2, .85), .15), m.add(m.mul(m.math('POWER', rho, 1.6), 1.0), .12)); lev = m.value('level', 1.0); amp = m.attr('lit', 'OBJECT')
    m.set(Base_Color=m.mix(r2, m.mix(.55, m.objcol(), g), g), Roughness=.35, Emission_Color=g, Emission_Strength=m.mul(m.mul(lit, lev), amp), Coat_Weight=.3); return m


def glow(name='glowstick'): m = Mat(name); return m.emit(m.attr('glow', 'OBJECT', 'Color'), m.mul(m.value('level', 6.0), 1.0))
def lamp(): """Things that shine in their own colour: ob.color x its alpha as strength."""; m = Mat('lamp'); o = m('ShaderNodeObjectInfo'); return m.emit(o.outputs['Color'], m.mul(o.outputs['Alpha'], 1.0))


def beam(name='beam', power=1.5):
    """Light you can see in the haze: adds to what is behind it, soft at the sides, thinner along m1."""
    m = Mat(name); m.m.blend_method = 'BLEND'; o = m('ShaderNodeObjectInfo'); f = m('ShaderNodeLayerWeight', Blend=.5).outputs['Facing']; s = m.mul(m.math('POWER', m.math('SUBTRACT', 1.0, f), power), m.math('POWER', m.math('SUBTRACT', 1.0, m.attr('m1')), 1.7)); s = m.mul(s, m.add(m.mul(m.noise(m.pos(), .45, 3), .9), .4))
    e = m('ShaderNodeEmission', Color=o.outputs['Color'], Strength=m.mul(s, o.outputs['Alpha'])); a = m('ShaderNodeAddShader'); m.t.links.new(e.outputs[0], a.inputs[0]); m.t.links.new(m('ShaderNodeBsdfTransparent').outputs[0], a.inputs[1]); m.t.links.new(a.outputs[0], m.out.inputs[0]); return m


def plain(col, rough=.6, **k): m = Mat('plain'); m.set(Base_Color=lin(col), Roughness=rough, **k); return m
def tinted(rough=.5, **k): m = Mat('tinted'); m.set(Base_Color=m.objcol(), Roughness=rough, **k); return m


def sand():
    """m1: metres from the water's edge (+ on land). Trodden dry sand, a dark wet band that mirrors the lights."""
    m = Mat('sand'); p = m.pos(); sd = m.attr('m1'); n = m.noise(p, 1.3, 5); wob = m.add(sd, m.mul(m.math('SUBTRACT', n, .5), 2.2)); dry = m.step(wob, 1.3, 3.0)
    prints = m('ShaderNodeTexVoronoi', Vector=p, Scale=3.1).outputs['Distance']; grain = m.noise(p, 60, 2); h = m.add(m.mul(m.step(prints, .0, .32), m.mul(dry, .6)), m.add(m.mul(m.noise(p, 6, 4), .5), m.mul(grain, .10)))
    c = m.mix(m.noise(p, 9, 4), lin('#c69a6a'), lin('#e6c79a')); wet = m.mix(n, lin('#4a3626'), lin('#5d4631')); m.set(Base_Color=m.mix(dry, wet, c), Roughness=m.add(m.mul(dry, .78), m.mul(m.step(n, .35, .7), .16)), Normal=m('ShaderNodeBump', Height=h, Strength=m.add(m.mul(dry, .9), .05), Distance=.16).outputs[0], Specular_IOR_Level=m.add(m.mul(m.math('SUBTRACT', 1.0, dry), .6), .3)); return m


def water():
    """m1: metres from the shore (+ out to sea), m2: churned water. Foam lines run in; what stirs the water makes it glow."""
    m = Mat('water'); p = m.pos(); mp = m('ShaderNodeCombineXYZ', X=m.value('dx', 0), Y=m.value('dy', 0), Z=m.value('dz', 0)); q = m('ShaderNodeVectorMath', dict(operation='ADD'), i0=p, i1=mp.outputs[0]).outputs[0]
    rip = m.add(m.noise(q, 1.1, 4, .55), m.mul(m.noise(q, 5.5, 3), .22)); sd = m.attr('m1'); n = m.noise(q, 1.6, 4, .6); n2 = m.noise(q, 7.0, 3, .65)
    line = m.math('PINGPONG', m.add(m.add(sd, m.mul(n, 2.6)), m.value('run', 0.0)), 1.7); band = m.mul(m.math('SUBTRACT', 1.0, m.step(line, .06, .38)), m.math('SUBTRACT', 1.0, m.step(sd, 2.0, 6.5))); foam = m.math('MAXIMUM', band, m.attr('m2')); foam = m.mul(foam, m.step(m.add(m.mul(n2, .6), m.mul(m.noise(q, 1.9, 5, .7, 1.2), .55)), m.math('SUBTRACT', .74, m.mul(foam, .22)), m.math('SUBTRACT', .82, m.mul(foam, .18)))); fc = m.math('MINIMUM', foam, 1.0)
    m.set(Base_Color=m.mix(fc, lin('#04161f'), lin('#bfe6ea')), Roughness=m.add(m.mul(fc, .5), .055), IOR=1.33, Specular_IOR_Level=.75, Normal=m.bump(rip, .55, .16), Emission_Color=lin('#19c7ff'), Emission_Strength=m.mul(m.math('POWER', fc, 1.3), m.value('bio', .5))); return m


def sky():
    w = bpy.data.worlds.new('night'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; N = t.nodes.new; L = t.links.new
    c = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); L(c.outputs['Generated'], s.inputs[0]); r = N('ShaderNodeValToRGB'); L(s.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].position, e[0].color = 0.0, lin('#5a2f6e'); e[1].position, e[1].color = .75, lin('#050a22'); x = e.new(.07); x.color = lin('#3b2b72'); x = e.new(.26); x.color = lin('#121a4a')
    v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 70; L(c.outputs['Generated'], v.inputs['Vector']); q = N('ShaderNodeMapRange'); L(v.outputs['Distance'], q.inputs[0]); q.inputs[1].default_value = .0; q.inputs[2].default_value = .062; q.inputs[3].default_value = 1; q.inputs[4].default_value = 0; pw = N('ShaderNodeMath'); pw.operation = 'MULTIPLY'; L(q.outputs[0], pw.inputs[0]); L(v.outputs['Color'], pw.inputs[1])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.4; nz.inputs['Detail'].default_value = 6; L(c.outputs['Generated'], nz.inputs['Vector']); cl = N('ShaderNodeMapRange'); L(nz.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = .50; cl.inputs[2].default_value = .78
    m1 = N('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'ADD'; L(cl.outputs[0], m1.inputs[0]); L(r.outputs[0], m1.inputs[6]); m1.inputs[7].default_value = lin('#3a2a6c'); a = N('ShaderNodeMix'); a.data_type = 'RGBA'; a.blend_type = 'ADD'; a.inputs[0].default_value = 1; L(m1.outputs[2], a.inputs[6]); g = N('ShaderNodeMath'); g.operation = 'MULTIPLY'; L(pw.outputs[0], g.inputs[0]); g.inputs[1].default_value = 5.0; L(g.outputs[0], a.inputs[7]); L(a.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = .75; return bg
