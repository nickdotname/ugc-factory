"""Materials: Emission = the flat colour, Diffuse white = the light. The two come out as separate passes and comp.py makes the cel."""
import bpy
def mat(name,rgb=(1,1,1),img=None,mul=(1,1,1),lum=None,glow=False,cut=False,facehead=None,idx=1):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.pass_index=idx; nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); e=N.new('ShaderNodeEmission'); add=N.new('ShaderNodeAddShader'); d=N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(1,1,1,1)
    e.inputs[0].default_value=(*rgb,1); last=add.outputs[0]
    if img:
        t=N.new('ShaderNodeTexImage'); t.image=img; src=t.outputs[0]
        if lum:                                   # recolour by brightness: dark -> light colour
            bw=N.new('ShaderNodeRGBToBW'); L.new(src,bw.inputs[0]); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=lum[0]; r.color_ramp.elements[1].position=lum[1]
            r.color_ramp.elements[0].color=(*lum[2],1); r.color_ramp.elements[1].color=(*lum[3],1); L.new(bw.outputs[0],r.inputs[0]); src=r.outputs[0]
        x=N.new('ShaderNodeVectorMath'); x.operation='MULTIPLY'; x.inputs[1].default_value=mul; L.new(src,x.inputs[0]); L.new(x.outputs[0],e.inputs[0])
    if facehead:
        tc=N.new('ShaderNodeTexCoord'); tc.object=facehead; nr=N.new('ShaderNodeVectorMath'); nr.operation='NORMALIZE'; L.new(tc.outputs['Object'],nr.inputs[0])
        vt=N.new('ShaderNodeVectorTransform'); vt.vector_type='NORMAL'; vt.convert_from='OBJECT'; vt.convert_to='WORLD'
        # the empty is unrotated: its object axes are world axes
        L.new(nr.outputs[0],d.inputs['Normal'])
    L.new(e.outputs[0],add.inputs[0]); L.new(d.outputs[0],add.inputs[1])
    if glow: last=e.outputs[0]
    if cut and img:
        mx=N.new('ShaderNodeMixShader'); tr=N.new('ShaderNodeBsdfTransparent'); gt=N.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=.45
        if cut=='blend': L.new(t.outputs[1],mx.inputs[0])
        else: L.new(t.outputs[1],gt.inputs[0]); L.new(gt.outputs[0],mx.inputs[0])
        L.new(tr.outputs[0],mx.inputs[1]); L.new(last,mx.inputs[2]); last=mx.outputs[0]
    L.new(last,out.inputs[0])
    try: m.cycles.emission_sampling='NONE'
    except Exception as x: print('es',x)
    return m
def setup(sc,W,H,spp,gpu=False):
    sc.render.engine='CYCLES'; c=sc.cycles; c.samples=spp; c.use_adaptive_sampling=False; c.use_denoising=False; c.max_bounces=0; c.diffuse_bounces=0; c.glossy_bounces=0; c.transmission_bounces=0; c.transparent_max_bounces=24
    c.pixel_filter_type='BOX'; c.filter_width=1.0; c.sampling_pattern='AUTOMATIC'
    sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100; sc.view_settings.view_transform='Raw'; sc.render.film_transparent=True; sc.render.use_persistent_data=True
    v=sc.view_layers[0]; v.use_pass_emit=True; v.use_pass_diffuse_direct=True; v.use_pass_normal=True; v.use_pass_position=True; v.use_pass_material_index=True; v.use_pass_object_index=True; v.pass_alpha_threshold=.5
    f=sc.render.image_settings
    try: f.media_type='MULTI_LAYER_IMAGE'
    except Exception: pass
    f.file_format='OPEN_EXR_MULTILAYER'; f.color_depth='32'; f.exr_codec='ZIP'
    if gpu:
        p=bpy.context.preferences.addons['cycles'].preferences
        for t in('METAL','OPTIX','CUDA'):
            try:
                p.compute_device_type=t; p.get_devices(); ds=[d for d in p.devices if d.type==t]
                if ds:
                    for d in p.devices: d.use=d.type==t
                    c.device='GPU'; print('GPU',t,ds[0].name); break
            except Exception as x: print(t,x)

def back(m):
    """drawn only where it faces away: a coloured shell with its hot middle showing"""
    nt=m.node_tree; N=nt.nodes; o=[n for n in N if n.type=='OUTPUT_MATERIAL'][0]; src=o.inputs[0].links[0].from_socket; g=N.new('ShaderNodeNewGeometry'); t=N.new('ShaderNodeBsdfTransparent'); x=N.new('ShaderNodeMixShader'); nt.links.new(g.outputs['Backfacing'],x.inputs[0]); nt.links.new(t.outputs[0],x.inputs[1]); nt.links.new(src,x.inputs[2]); nt.links.new(x.outputs[0],o.inputs[0]); return m
