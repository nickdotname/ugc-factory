"""Canonical clips (world rotation deltas from the T-pose, facing -Y) and two ways to wear them: a VRoid model and a robot of rigid parts."""
import bpy, math, numpy as np
from mathutils import Matrix, Quaternion, Vector
Z=np.load('clips.npz'); BN=list(Z['bones']); PAR=[BN.index(p) if p in BN else -1 for p in Z['parents']]; LEN=Z['len']
def q_of(M):
    M=Matrix(M).to_3x3(); M.normalize(); return M.to_quaternion()
RZ=Matrix.Rotation(math.pi,4,'Z')
REST1=[Matrix(m) for m in Z['A_TPose'][0]]; REST2=[RZ@Matrix(m) for m in Z['A_TPose2'][0]]
CL={}
for k in Z.files:
    if k in('bones','parents','len','A_TPose','A_TPose2'): continue
    two=k in('Idle_FoldArms_Loop','OverhandThrow','Idle_No_Loop','Chest_Open','Idle_Rail_Call','Sword_Block','Yes','Hit_Knockback','Melee_Hook','Melee_Hook_Rec','NinjaJump_Idle_Loop','NinjaJump_Land','NinjaJump_Start','Shield_Dash','Slide_Loop','Sword_Dash','Sword_Heavy_Combo','Sword_Regular_C','Sword_Regular_Combo','Zombie_Idle_Loop','Zombie_Scratch','Zombie_Walk_Fwd_Loop')
    R=[q_of(m).inverted() for m in (REST2 if two else REST1)]; fr=[]
    for F in Z[k]:
        W=[(RZ@Matrix(m)) if two else Matrix(m) for m in F]
        fr.append(([q_of(m)@r for m,r in zip(W,R)],W[1].translation.copy()))
    CL[k]=fr
def pose(name,t,loop=False):
    """t in clip frames (24 a second) -> ([dQ per bone], hips position)"""
    C=CL[name]; n=len(C); t=t%(n-1) if loop else min(max(t,0),n-1); i=int(t); j=min(i+1,n-1); u=t-i
    return [a.slerp(b,u) for a,b in zip(C[i][0],C[j][0])],C[i][1].lerp(C[j][1],u)
def mix(a,b,u): return [x.slerp(y,u) for x,y in zip(a[0],b[0])],a[1].lerp(b[1],u)
def twist(p,bone,axis,deg):
    """turn a bone and all below it about a world axis (canonical space)"""
    r=Quaternion(axis,math.radians(deg)); i0=BN.index(bone); s={i0}; q=list(p[0])
    for i in range(i0,len(BN)):
        if i in s or PAR[i] in s: s.add(i); q[i]=r@q[i]
    return q,p[1]
def fk(p):
    """world matrices of the canonical skeleton: joint positions from the T-pose offsets"""
    q,h=p; W=[None]*len(BN)
    for i in range(len(BN)):
        if i==0: W[i]=REST1[0]; continue
        rot=q[i]@q_of(REST1[i])
        if i==1: loc=h
        else:
            P=PAR[i]; off=REST1[i].translation-REST1[P].translation; loc=W[P].translation+(q[P]@off)
        W[i]=Matrix.Translation(loc)@rot.to_matrix().to_4x4()
    return W
MAP={'J_Bip_C_Hips':'DEF-hips','J_Bip_C_Spine':'DEF-spine.001','J_Bip_C_Chest':'DEF-spine.002','J_Bip_C_UpperChest':'DEF-spine.003','J_Bip_C_Neck':'DEF-neck','J_Bip_C_Head':'DEF-head'}
for s in 'LR':
    for a,b in(('Shoulder','shoulder'),('UpperArm','upper_arm'),('LowerArm','forearm'),('Hand','hand'),('UpperLeg','thigh'),('LowerLeg','shin'),('Foot','foot'),('ToeBase','toe')): MAP[f'J_Bip_{s}_{a}']=f'DEF-{b}.{s}'
    for a,b in(('Index','f_index'),('Middle','f_middle'),('Ring','f_ring'),('Little','f_pinky'),('Thumb','thumb')):
        for k in '123': MAP[f'J_Bip_{s}_{a}{k}']=f'DEF-{b}.0{k}.{s}'
class Hero:
    """a VRoid model; its armature faces +Y, so canonical space is its own turned half round"""
    def __init__(s,arm):
        s.arm=arm; B=arm.data.bones; s.order=[b.name for b in B]; s.rest={b.name:b.matrix_local.copy() for b in B}; s.par={b.name:b.parent.name if b.parent else None for b in B}
        s.base=arm.matrix_world.to_3x3().to_4x4(); s.k=(s.base@s.rest['J_Bip_C_Hips']).translation.z/REST1[1].translation.z; s.W={}
        for p in arm.pose.bones: p.rotation_mode='QUATERNION'
    def set(s,p,loc,yaw,sway=None):
        q,h=p; O=RZ; Oi=O.inverted(); Bi=s.base.inverted(); R3=lambda m:m.to_3x3().to_4x4(); P={}
        for b in s.order:
            r=s.rest[b]; pb=s.par[b]; rel=(s.rest[pb].inverted()@r) if pb else r; base=(P[pb]@rel) if pb else r.copy()
            M=base
            if b in MAP:
                i=BN.index(MAP[b]); D=q[i].to_matrix().to_4x4()
                rot=Bi@Oi@D@O@s.base@R3(r); M=Matrix.Translation(base.translation)@R3(rot)
                if b=='J_Bip_C_Hips':
                    d=h*s.k; M.translation=(Bi@Oi@Matrix.Translation(d)).translation if False else (Bi@Oi)@Vector((d.x,d.y,d.z))
            elif sway is not None and b.startswith('HairJoint'):
                ax=(base.to_3x3().inverted()@Vector(sway)); 
                if ax.length>1e-5: M=base@Matrix.Rotation(min(ax.length,.5),4,ax.normalized())
            P[b]=M; s.arm.pose.bones[b].matrix_basis=base.inverted()@M
        s.arm.matrix_world=Matrix.Translation(loc)@Matrix.Rotation(yaw,4,'Z')@O@s.base
        s.W={b:s.arm.matrix_world@P[b] for b in P}
