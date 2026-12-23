import sys,json,time;sys.path.insert(0,'studio/inside')
import bpy,render,types
real=bpy.ops.render.render
P=json.load(open('prof/p.json'));P['frames']=[84];P['w'],P['h'],P['spp']=540,960,6;json.dump(P,open('prof/p2.json','w'))
import os
def go(write_still=True):
    s=bpy.context.scene;c=s.cycles;f=s.frame_current
    def t(n,k=0):
        a=time.process_time();w=time.time();s.frame_set(f+k) if k else None;real(write_still=False);print('%-28s cpu %.1f wall %.1f'%(n,time.process_time()-a,time.time()-w),flush=True)
    t('first');t('again');t('next frame',1)
    c.use_denoising=False;t('no denoise',2)
    c.samples=1;t('1 spp no denoise',1);c.use_denoising=True
    for q in('BALANCED','FAST'):
        c.denoising_quality=q;t('1spp '+q,2)
    c.denoising_prefilter='FAST';t('1spp prefilter fast',1);c.denoising_prefilter='NONE';t('1spp prefilter none',2)
    c.samples=6;s.render.use_motion_blur=False;t('6 prefnone nomb',1);t('same',2);s.camera.data.dof.use_dof=False;t('nodof',1)
    os._exit(0)
render.bpy=types.SimpleNamespace(**{k:getattr(bpy,k) for k in('context','data')},ops=types.SimpleNamespace(wm=bpy.ops.wm,render=types.SimpleNamespace(render=go)))
render.main('prof/p2.json','/tmp')
