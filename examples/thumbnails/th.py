import sys; from v3 import *; from v3s10 import sleeper,fanblades,NIGHT2; from v2s1 import YOU,LY
import v2s1
W_,H_=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (960,540); F=Film3(W_,H_,2)
def head():
    w=F.world('inside'); d=Mesh(); m=Mesh(); floating(d,'tunnel',(.55,1.22,-1.35),2.18,1.2); quad(d,[(.55+.45*math.cos(x),1.22+.45*math.sin(x),-3.08) for x in np.linspace(0,6.283,41)[:-1]],(.05,.01,.07)); w0=dict(w.kw); w.kw={**w.kw,'bgA':hexc('#ffc93c'),'bgB':hexc('#ffb52e'),'vig':0.}; im=F.go(w,(-.5,.9,11.9),(-.55,.62,-.4),42,[(m,True),(d,False)]); w.kw=w0; return im
def bed():
    w=F.world('bed'); d=Mesh(); m=sleeper(1.,blink=.0,wide=.8,up=.8,smile=0.,mouth=.25); c=V(-1.75,1.95,-1.55); e=V(-1.0,2.1,1.9); floating(d,'tunnel',c,1.05,.9,face_cam(c,e)); return F.go(w,e,(-1.75,1.55,-1.2),56,[(m,True),(d,False)],ds=4.,**{**NIGHT2,'vig':.1})
def fall():
    w=voidw(F,bgA=PL,bgB=PL,ambLo=(.40,.36,.62),ambHi=(.62,.56,.80),sunC=(1.05,.98,.92),vig=.0,ds=8.); w.light=dict(L=(.35,.75,.45),center=(-2.1,0,-.9),size=8); d=Mesh(); R_=rot((1,0,0),-np.pi/2); c=V(3.0,-7.5,-1.2); floating(d,'tunnel',c,16.5,1.2,R_@rot((0,0,1),.2),rim=False); quad(d,[c+V(1.75*math.cos(x),-16.,1.75*math.sin(x)) for x in np.linspace(0,6.283,41)[:-1][::-1]],(.05,.01,.07))
    m=sleeper(1.,blink=1.,smile=.35); f=hexc('#8a4a34'); bx(m,(-2.1,.28,-.9),(1.7,.32,3.0),f,.03); bx(m,(-2.1,.55,-.9),(1.6,.28,2.9),(1.,.96,.88),.10,layer=FLAT); bx(m,(-2.1,.78,-1.95),(1.1,.20,.5),(1.,.98,.95),.09,layer=FLAT); bx(m,(-2.1,.75,-2.42),(1.8,1.3,.12),f,.05); q=Mesh(); q.merge(m,mat((0,0,0)))
    C=V(-2.1,.6,-.9); T_=mat(C+V(0,0,.0),rot((0,1,0),.42)@rot((1,0,0),.12))@mat(-C); z=Mesh(); z.merge(m,T_); return F.go(w,(-1.45,5.95,.9),(-1.45,.5,-.80),46,[(z,True),(d,False)])
def lids():
    w=voidw(F,bgA=hexc('#2f6fa8'),bgB=hexc('#24508a'),ambLo=(.46,.42,.60),ambHi=(.72,.66,.78),sunC=(1.,.94,.84),vig=.1,ds=3.); w.light=dict(L=(-.35,.55,.75),center=(0,0,0),size=3); m=Mesh(); m.merge(hum(**{**YOU,'res':.006},blink=1.,smile=.3,hd=(0,0)),mat((0,-1.56,0))); d=Mesh(); e=V(0,.03,.62)
    for sx in(-1,1): c=V(sx*.040,.022,.125); floating(d,'tunnel',c,.030,1.+sx,face_cam(c,e))
    return F.go(w,e,(0,.0,0),30,[(m,True),(d,False)])
for k in sys.argv[1].split(','): Image.fromarray(globals()[k]()).save(f'/tmp/th_{k}.png')
