"""Liminal places for @nostalgia.hub.vhs, built and rendered in Blender (bpy, Cycles on the CPU): one still a video.

Why (2026-12-08, docs/brain/reviews/2026-12-08.md): the page's tapes were a dim ray-cast room under fact text (3-5
views). The posts that lead "liminal spaces" on Instagram are bright, clean 3D pictures of one familiar object alone in
a very large empty place (a lit doorway standing in a shallow sea, a door on a green hill, a tiled pool hall), in
saturated dusk or daylight colour, with water or a long shadow, no words, and a slow push toward the object.

render(scene, seed, out_png, w, h, samples) writes the picture and, beside it, <out>_aux.png: red = how far each pixel
is (0 near .. 1 far, for the push-in's parallax), green = 1 on water (for the shimmer). studio/dream_video.py animates
the still. Every object is a primitive made here: no downloaded models, textures, signs or logos.
"""
import math, random


def render(scene, seed, out, w=1242, h=2208, samples=48):
    import bpy
    from mathutils import Vector
    r = random.Random(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5; sc.cycles.use_adaptive_sampling = True; sc.cycles.seed = seed % 9973
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = 'PNG'
    for look in ('AgX', 'Filmic', 'Standard'):
        try: sc.view_settings.view_transform = look; break
        except Exception: pass
    for look in ('AgX - Punchy', 'Punchy', 'AgX - High Contrast', 'High Contrast'):
        try: sc.view_settings.look = look; break
        except Exception: pass

    def mat(name, col, rough=0.5, emit=None, strength=0.0, metal=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
        return m

    def box(loc, size, m, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object
        o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); o.data.materials.append(m); return o

    def sky(elev, turn, strength=1.0):
        """The real sky for a sun at this height (degrees) and compass turn: dusk colours come out of the physics."""
        wd = bpy.data.worlds.new('sky'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
        tex = nt.nodes.new('ShaderNodeTexSky')
        for kind in ('MULTIPLE_SCATTERING', 'NISHITA', 'HOSEK_WILKIE'):
            try: tex.sky_type = kind; break
            except Exception: pass
        for k, v in (('sun_elevation', math.radians(elev)), ('sun_rotation', math.radians(turn)), ('sun_size', math.radians(2.2)), ('sun_intensity', 0.6)):
            if hasattr(tex, k): setattr(tex, k, v)
        nt.links.new(tex.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = strength

    def dome(stops, strength=1.0):
        """A painted sky: colours by height above the horizon (0 = horizon, 1 = straight up)."""
        wd = bpy.data.worlds.new('dome'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
        tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); rp = nt.nodes.new('ShaderNodeValToRGB')
        nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], rp.inputs[0]); nt.links.new(rp.outputs[0], nt.nodes['Background'].inputs[0])
        el = rp.color_ramp.elements
        while len(el) < len(stops): el.new(0.5)
        for e_, (pos, col) in zip(el, stops): e_.position = pos; e_.color = (*col, 1)
        nt.nodes['Background'].inputs[1].default_value = strength

    def sun(elev, turn, energy, colour=(1, 0.95, 0.85)):
        ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = energy; ld.color = colour; ld.angle = math.radians(1.5)
        lo = bpy.data.objects.new('sun', ld); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(90 - elev), 0, math.radians(turn))

    def water(colour, rough=0.05, ripple=0.18, scale=5.0, z=0.0, size=600):
        bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; o.name = 'WATER'
        m = mat('water', colour, rough=rough); o.data.materials.append(m); nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 4
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = ripple
        nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
        return o

    def camera(at, look, lens=30):
        cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
        co.location = at; cam.lens = lens; cam.clip_end = 2000
        co.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); return co

    def doorframe(x, y, z, m, glow=None, wide=1.1, tall=2.5, turn=0.0):
        t = 0.14
        for dx in (-(wide + t) / 2, (wide + t) / 2): box((x + dx, y, z + tall / 2), (t, 0.3, tall), m)
        box((x, y, z + tall + t / 2), (wide + 2 * t, 0.3, t), m)
        if glow: box((x, y + 0.1, z + tall / 2), (wide, 0.02, tall), glow)

    white = mat('white', (0.86, 0.84, 0.78), rough=0.55)
    info = dict(scene=scene)
    if scene == 'doorway':                                   # a lit doorway standing in a shallow sea at dusk
        dusk = r.choice([[(0.0, (1.0, 0.36, 0.20)), (0.06, (0.95, 0.30, 0.42)), (0.2, (0.42, 0.20, 0.62)), (0.5, (0.05, 0.07, 0.30))],
                         [(0.0, (1.0, 0.62, 0.30)), (0.07, (0.98, 0.42, 0.52)), (0.22, (0.30, 0.34, 0.80)), (0.5, (0.03, 0.10, 0.36))],
                         [(0.0, (0.55, 0.85, 0.95)), (0.08, (0.42, 0.55, 0.95)), (0.25, (0.25, 0.20, 0.70)), (0.5, (0.04, 0.03, 0.22))]])
        dome(dusk, 1.0)
        water((0.01, 0.03, 0.06), rough=0.04, ripple=0.16, scale=r.uniform(3.5, 6))
        warm = r.choice([(1.0, 0.70, 0.34), (1.0, 0.55, 0.45), (0.95, 0.85, 0.55)])
        doorframe(0, 0, 0.1, white, mat('glow', warm, emit=warm, strength=2.2))
        for k in range(3): box((0, -0.55 - 0.44 * k, 0.04), (1.5, 0.42, 0.12 - 0.02 * k), white)
        dark = mat('far', (0.03, 0.04, 0.08), rough=1)
        for k in range(6):
            s = r.uniform(18, 40); bpy.ops.mesh.primitive_uv_sphere_add(location=(r.uniform(-160, 160), r.uniform(240, 300), -s * 0.5), radius=s)
            o = bpy.context.object; o.scale = (r.uniform(1.8, 3.2), 1, r.uniform(0.7, 1.1)); o.data.materials.append(dark)
        camera((r.uniform(-0.5, 0.5), -10.5, 1.2), (0, 0, 1.55), 32); info.update(subject=(0.5, 0.52))
    elif scene == 'hill':                                    # a door on a green hill, mid-afternoon, nothing else for miles
        dome([(0.0, (0.62, 0.82, 1.0)), (0.12, (0.25, 0.52, 0.98)), (0.5, (0.03, 0.20, 0.80))], 1.0)
        sun(r.uniform(30, 48), r.choice([-60, -40, 45, 65]), 3.2)
        g = mat('grass', (0.07, 0.50, 0.05), rough=0.9); nt = g.node_tree
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 90; n.inputs['Detail'].default_value = 6
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 7; n2.inputs['Detail'].default_value = 5      # mown stripes of lighter and darker green
        mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (0.04, 0.36, 0.04, 1); mx.inputs[2].default_value = (0.16, 0.62, 0.08, 1)
        nt.links.new(n2.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.5; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
        bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 14, -60), radius=62, segments=128, ring_count=64); o = bpy.context.object; o.scale = (2.4, 1.6, 1); o.data.materials.append(g)
        bpy.ops.object.shade_smooth()
        top = 2.0
        doorframe(0, 14, top - 0.05, white)
        door = mat('door', r.choice([(0.85, 0.83, 0.78), (0.72, 0.12, 0.10), (0.10, 0.25, 0.55)]), rough=0.4)
        box((0, 14.02, top + 1.22), (1.1, 0.07, 2.44), door)
        for px in (-0.26, 0.26):
            for pz in (0.62, 1.72): box((px, 13.97, top + pz), (0.36, 0.03, 0.8), door)
        knob = mat('knob', (0.9, 0.7, 0.2), rough=0.2, metal=1.0)
        bpy.ops.mesh.primitive_uv_sphere_add(location=(0.42, 13.93, top + 1.15), radius=0.055); bpy.context.object.data.materials.append(knob)
        cloud = mat('cloud', (1, 1, 1), rough=1, emit=(1, 1, 1), strength=0.8)
        for k in range(r.randint(5, 8)):
            cx, cy, cz = r.uniform(-90, 90), r.uniform(200, 320), r.uniform(60, 130)
            for j in range(r.randint(4, 7)):
                s = r.uniform(7, 15); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, location=(cx + r.uniform(-18, 18), cy + r.uniform(-6, 6), cz + r.uniform(-3, 4)), radius=s)
                o = bpy.context.object; o.scale = (1.5, 1, 0.62); o.data.materials.append(cloud); bpy.ops.object.shade_smooth()
        camera((r.uniform(-1.0, 1.0), 2.5, 2.9), (0, 14, top + 2.3), 40); info.update(subject=(0.5, 0.47))
    elif scene == 'pool':                                    # a tiled pool hall with nobody in it, daylight at the far end
        wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.7, 0.85, 1.0, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 0.25
        tile = mat('tile', (0.9, 0.93, 0.92), rough=0.18); nt = tile.node_tree
        br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = 5.0; br.inputs['Mortar Size'].default_value = 0.012
        tint = r.choice([(0.80, 0.92, 0.94), (0.93, 0.90, 0.80), (0.84, 0.90, 0.99)])
        br.inputs['Color1'].default_value = (0.92, 0.95, 0.94, 1); br.inputs['Color2'].default_value = (*tint, 1); br.inputs['Mortar'].default_value = (0.55, 0.6, 0.6, 1)
        br.inputs['Brick Width'].default_value = 0.5; br.inputs['Row Height'].default_value = 0.5
        nt.links.new(br.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.3; nt.links.new(br.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
        L, Wd, Hh = 46.0, 9.0, 5.2
        box((0, L / 2, -0.6), (Wd, L, 0.2), tile); box((0, L / 2, Hh), (Wd, L, 0.2), tile)
        box((-Wd / 2, L / 2, Hh / 2 - 0.3), (0.2, L, Hh + 1), tile); box((Wd / 2, L / 2, Hh / 2 - 0.3), (0.2, L, Hh + 1), tile)
        box((0, -0.5, Hh / 2), (Wd, 0.2, Hh + 1), tile)
        water((0.02, 0.30, 0.34), rough=0.03, ripple=0.10, scale=2.4, z=0.0, size=120)
        for k in range(1, 7):                                # pillars down both sides, lamps between them
            for sx in (-1, 1):
                bpy.ops.mesh.primitive_cylinder_add(location=(sx * 2.7, k * 6.2, Hh / 2 - 0.3), radius=0.42, depth=Hh + 0.6, vertices=40); o = bpy.context.object; o.data.materials.append(tile); bpy.ops.object.shade_smooth()
            ld = bpy.data.lights.new('l', 'AREA'); ld.energy = 260; ld.size = 2.2; ld.color = (1.0, 0.96, 0.88)
            lo = bpy.data.objects.new('l', ld); sc.collection.objects.link(lo); lo.location = (0, k * 6.2 - 3, Hh - 0.2)
        sun = mat('day', (1, 1, 1), emit=r.choice([(1.0, 0.92, 0.75), (0.8, 0.92, 1.0)]), strength=7.0)
        box((0, L + 0.2, 1.9), (3.4, 0.1, 3.8), sun)                                      # the way out, too bright to see through
        box((-3.1, L, Hh / 2), (2.8, 0.3, Hh + 1), tile); box((3.1, L, Hh / 2), (2.8, 0.3, Hh + 1), tile); box((0, L, 4.55), (3.4, 0.3, 1.5), tile)
        camera((r.uniform(-0.6, 0.6), 1.2, 1.55), (0, L, 1.7), 24); info.update(subject=(0.5, 0.5))
    else: raise SystemExit('no such dream scene: %s' % scene)

    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    # the second picture: distance in red, water in green (one flat sample a pixel)
    far = 320.0 if scene != 'pool' else 50.0
    aux = bpy.data.materials.new('aux'); aux.use_nodes = True; nt = aux.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); cd = nt.nodes.new('ShaderNodeCameraData')
    mp = nt.nodes.new('ShaderNodeMath'); mp.operation = 'DIVIDE'; mp.inputs[1].default_value = far; mp.use_clamp = True
    oi = nt.nodes.new('ShaderNodeObjectInfo'); cb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(cd.outputs['View Distance'], mp.inputs[0]); nt.links.new(mp.outputs[0], cb.inputs['X']); nt.links.new(oi.outputs['Object Index'], cb.inputs['Y'])
    nt.links.new(cb.outputs[0], em.inputs['Color']); nt.links.new(em.outputs[0], o_.inputs['Surface'])
    for ob in bpy.data.objects:
        if ob.type == 'MESH': ob.pass_index = 1 if ob.name.startswith('WATER') else 0
    bpy.context.view_layer.material_override = aux
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.0
    for n in list(sc.world.node_tree.links): sc.world.node_tree.links.remove(n)
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 0, 0, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.cycles.filter_width = 0.01
    sc.render.filepath = out[:-4] + '_aux.png'; bpy.ops.render.render(write_still=True)
    return info


if __name__ == '__main__':
    import sys
    print(render(sys.argv[1], int(sys.argv[2]), sys.argv[3], *(int(x) for x in sys.argv[4:7])))
