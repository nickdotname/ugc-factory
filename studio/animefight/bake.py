import bpy,numpy as np
out={}
def grab(arm,acts,names):
    bs=[b.name for b in arm.data.bones]
    out.setdefault('bones',np.array(bs))
    def nm(b):
        if b in bs: return b
        import re
        m={'root':'root','DEF-hips':'pelvis','DEF-spine.001':'spine_01','DEF-spine.002':'spine_02','DEF-spine.003':'spine_03','DEF-neck':'neck_01','DEF-head':'Head'}
        if b in m: r=m[b]
        else:
            q,sd=b[4:].rsplit('.',1); sd=sd.lower(); q=q.replace('shoulder','clavicle').replace('upper_arm','upperarm').replace('forearm','lowerarm').replace('shin','calf').replace('toe','ball').replace('f_','').replace('.0','_0')
            r=q+'_'+sd
        c=[x for x in bs if x.lower()==r.lower()]
        assert c,(b,r); return c[0]
    N={b:nm(b) for b in out['bones']}
    for a in acts:
        n=a.name.split('|')[-1]
        if n not in names: continue
        arm.animation_data_create(); arm.animation_data.action=a
        if hasattr(arm.animation_data,'action_slot') and a.slots: arm.animation_data.action_slot=a.slots[0]
        f0,f1=map(int,a.frame_range); M=[]
        for f in range(f0,f1+1):
            bpy.context.scene.frame_set(f); W=arm.matrix_world
            M.append([np.array(W@arm.pose.bones[N[b]].matrix) for b in out['bones']])
        k=n+('2' if n in out else ''); out[k]=np.array(M); print(k,out[k].shape)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='a/ual/glTF/AnimationLibrary_Godot_Standard.gltf')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
A=list(bpy.data.actions); grab(arm,A,{'A_TPose','Punch_Cross','Punch_Enter','Punch_Jab','Sprint_Loop','Jog_Fwd_Loop','Idle_Loop','Hit_Chest','Hit_Head','Death01','Jump_Loop','Jump_Land','Sword_Idle','Sword_Attack','Walk_Loop','Idle_Talking_Loop','Spell_Simple_Enter','Spell_Simple_Shoot','Spell_Simple_Idle_Loop','Spell_Simple_Exit','Roll','Interact','Jump_Start','Push_Loop'})
par=[arm.data.bones[b].parent.name if arm.data.bones[b].parent else '' for b in out['bones']]; out['parents']=np.array(par); out['len']=np.array([arm.data.bones[b].length for b in out['bones']])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='a/humanoid-clips/com.humanoid.clips/Models/UAL2_Standard.fbx')
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
grab(arm,list(bpy.data.actions),{'A_TPose','Melee_Hook','Melee_Hook_Rec','Hit_Knockback','NinjaJump_Start','NinjaJump_Idle_Loop','NinjaJump_Land','Sword_Dash','Sword_Heavy_Combo','Sword_Regular_Combo','Sword_Regular_C','Zombie_Scratch','Zombie_Idle_Loop','Zombie_Walk_Fwd_Loop','Shield_Dash','Slide_Loop','Idle_FoldArms_Loop','OverhandThrow','Idle_No_Loop','Chest_Open','Idle_Rail_Call','Sword_Block','Yes'})
np.savez_compressed('clips.npz',**out)
b=list(out['bones'])
for k in ['A_TPose','A_TPose2','Punch_Cross','Sword_Heavy_Combo','Sword_Regular_C','Melee_Hook','Zombie_Scratch']:
    M=out[k]; h=b.index('DEF-hand.R'); hl=b.index('DEF-hand.L'); hp=b.index('DEF-hips')
    print(k,'hips',M[0,hp,:3,3].round(2),'handR',[tuple(M[f,h,:3,3].round(2)) for f in range(0,len(M),max(1,len(M)//12))])
