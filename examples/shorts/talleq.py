"""changes to single shots that only a tall picture needs"""
import kit, importlib; from kit import *
_eq=kit.eq; _add=kit.addtext
import scene3, scene6
def eq3(m,parts,size,pos,t,R_=None,gap=.26,center=True):
    """two short lines under the cave"""
    ans='ft' in parts[0][0] or '281' in parts[0][0]; U=size/1.85 if ans else 1.; parts=[('1,125' if s_=='1,125 ft/s' else s_,c,t0) for s_,c,t0 in parts]; rows=(2,len(parts)-2); i=0; W_=[]
    for n in rows: W_.append(sum(sum(letters(wd,1.)[1]+gap for wd in s_.split(' ') if wd) for s_,c,t0 in parts[i:i+n])); i+=n
    z=min(3.0,24.5/max(W_))*U; i=0
    for r,n in enumerate(rows): _eq(m,parts[i:i+n],z,(pos[0],(-4.5-4.5*r)*U,pos[2]),t,R_,gap,center); i+=n
scene3.eq=eq3
_ra=scene6.world_radio
def ra(R):
    w=_ra(R); m=Mesh(); bx(m,(0,4.05,1.5),(8.2,.1,9.2),hexc('#c99a78'),.0); [bx(m,(0,3.95,z),(8.1,.16,.22),hexc('#6a3c38'),.02) for z in (-1.2,.6,2.4)]; w.add(m,cast=False); return w
kit.WORLDS['radio']=ra
def add6(m,s,pos,size,col,**k):
    """the record: words above the disc, not beside it"""
    if s=='No. 1': pos=(-1.85,5.55,.6); size=size*1.15
    elif s=='copies': pos=(-1.85,4.25,.6)
    elif s[:1].isdigit(): pos=(-1.85,4.85,.6); 
    return _add(m,s,pos,size,col,**k)
scene6.addtext=add6
_tr=scene6.world_tworooms
def tr(R):
    w=_tr(R); m=Mesh(); bx(m,(0,-7.2,0),(30,12,5),hexc('#6a4038'),.0,layer=103); bx(m,(0,11.5,0),(30,12,5),hexc('#7a4a40'),.0,layer=103); w.add(m,cast=False); return w
kit.WORLDS['tworooms']=tr
