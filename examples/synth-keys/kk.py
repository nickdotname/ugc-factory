"""Video 3, scenes 2 to 10: shared parts"""
import k1
from k1 import *
from tl4 import S4
from scene7 import bighand
from scene8 import stage
TUNE=[64,71,68,73,71,66,68,64]              # our tune, E major
Hz=lambda m: 440*2**((m-69)/12)
rd=lambda x,n=2: round(float(x),n)
pop=lambda t,t0,d=.28: float(back((t-t0)/d)) if t>t0 else 0.
LG=(1,.98,.93); BRS=hexc('#e0a838'); RD=hexc('#d8402f'); NAVY=hexc('#2a3f66')
class R4(Reel):
    def __init__(s,n,shots,lab=(),notes=()): s.n=n; s.dur=S4(n).dur; s.shots=sorted(shots,key=lambda q:q[0]); s.lab=list(lab); s.notes=notes; assert s.shots[0][0]<=0; s.S=s.shots
def txt(m,s,p,z,col=Yl,k=1.,R_=None,depth=None,emis=2,center=True):
    if k<.03: return
    q=Mesh(); addtext(q,s,(0,-z*.35,0),z,col,depth=depth or z*.12,emis=emis,center=center); m.merge(q,mat(p,R_,k))
def P3(m,p,yaw,sc=1.,**k): m.merge(hum(**k),mat(p,rot((0,1,0),yaw),sc)); return m
SITK=dict(hip=(0,.60,-.02),chest=(0,.98,.02),headp=(0,1.305,.05),feet=((-.11,0,.40),(.11,0,.40)),sit=1,wr=((-.20,.74,.30),(.20,.74,.30)),hands=(((.1,-.1,1),(0,-1,0)),((-.1,-.1,1),(0,-1,0))))
def loc(p,yaw,q): return tuple(np.round(rot((0,1,0),yaw).T@(V(*q)-V(*p)),2))      # a world point as a person at p facing yaw sees it
def _st(nm,a,b_,c,**kw):
    def f(R): w=stage(R,a,b_,c); w.kw.update(kw); return w
    WORLDS[nm]=f
_st('teal','#1f5f66','#246c73',(.50,.60,.62)); _st('brick','#9a3f38','#a84a40',(.62,.44,.42)); _st('mustard','#d99a34','#e2a542',(.72,.52,.44)); _st('indigo','#2c3a78','#334488',(.46,.46,.66)); _st('leaf','#3d6f4a','#477c54',(.56,.56,.46)); _st('rose','#8a3f62','#97496d',(.62,.44,.54))
def vd(F,tint=(.030,.034,.085),**k): w=void(F,tint); w.kw.update(k); return w
def gwire(m,P,w=.045,k=1.): Pt,F,N=tube(P,w,8); m.add(Pt,F,N,col=np.array(GR)*k,emis=2)
def pulses(m,P,t,n=5,v=.4,r=.09,col=(.93,1.,.80)):
    """beads of light running along a wire"""
    L=len(P)
    for i in range(n): u=(t*v+i/n)%1; ico(m,P[int(u*(L-1))],r,col,2,emis=2)
def jack(m,p,d,s=1.,col=GR):
    """a plug: metal tip pointing along d"""
    p,d=V(*p),norm(V(*d)); cyl(m,p-d*.34*s,p,.075*s,.075*s,(.16,.13,.20),12,layer=FLAT); cyl(m,p,p+d*.16*s,.040*s,.040*s,(.86,.88,.90),12,layer=FLAT); ico(m,p+d*.19*s,.044*s,(.86,.88,.90),2,layer=FLAT); ring(m,p-d*.05*s,.077*s,.012*s,d,col,20)
def bigknob(m,c,r,a,col='#2a2438',ticks=11,R_=None,scale=True):
    """a big dial, facing +z; a is the angle from straight up, clockwise"""
    R_=np.eye(3) if R_ is None else R_; c=V(*c); q=Mesh(); lat(q,[(0,0),(r,0),(r*.97,r*.38),(r*.80,r*.46),(0,r*.46)],(0,0,0),hexc(col),40,R=rot((1,0,0),np.pi/2),layer=FLAT)
    for i in range(24): b_=a+i*2*np.pi/24; bx(q,(r*.985*math.sin(b_),r*.985*math.cos(b_),r*.18),(r*.05,r*.05,r*.34),np.array(hexc(col))*1.35,.0,R=rot((0,0,1),-b_),layer=FLAT)
    d=V(math.sin(a),math.cos(a),0); bx(q,d*r*.50+V(0,0,r*.47),(r*.10,r*.60,.03*r),CRM,.0,R=rot((0,0,1),-a),layer=FLAT)
    if scale:
        for i in range(ticks): b_=-2.4+4.8*i/(ticks-1); bx(q,(r*1.28*math.sin(b_),r*1.28*math.cos(b_),.01),(r*.045,r*.17,.02*r),INKP,.0,R=rot((0,0,1),-b_),layer=FLAT)
    m.merge(q,mat(c,R_))
def oscbox(m,c,a,s=1.,yaw=0.,col='#7fa39a'):
    """a lab tone maker: one big knob, one little window"""
    q=Mesh(); bx(q,(0,.62,-.35),(1.5,1.24,.7),hexc(col),.04,layer=FLAT); bx(q,(0,.62,.005),(1.38,1.12,.03),(.93,.90,.80),.02,layer=FLAT); bigknob(q,(0,.50,.02),.27,a); bx(q,(0,1.02,.02),(.62,.18,.03),(.20,.16,.24),.0,layer=FLAT); bx(q,(-.25+.50*(a+2.4)/4.8,1.02,.04),(.02,.16,.02),(1.,.45,.3),.0,emis=2); [ico(q,(sx*.60,y,.02),(.035,.035,.02),(.5,.48,.5),1,layer=FLAT) for sx in(-1,1) for y in(.14,1.10)]; [bx(q,(sx*.55,.03,-.35),(.16,.08,.5),INKP,.0) for sx in(-1,1)]; m.merge(q,mat(c,rot((0,1,0),yaw),s))
def reelm(m,c,r,a,full=.8,col='#c9ccd0',R_=None):
    q=Mesh(); lat(q,[(0,0),(r,0),(r,.02),(0,.02)],(0,0,0),hexc(col),40,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(q,[(r*.25,.02),(r*full,.02),(r*full,.09),(r*.25,.09)],(0,0,0),hexc('#7a4326'),40,R=rot((1,0,0),np.pi/2),layer=FLAT); lat(q,[(0,.02),(r*.27,.02),(r*.27,.11),(0,.11)],(0,0,0),hexc(col),30,R=rot((1,0,0),np.pi/2),layer=FLAT)
    for k in range(3): b_=a+k*2.0944; bx(q,(r*.62*math.cos(b_),r*.62*math.sin(b_),.10),(r*.72,r*.16,.02),np.array(hexc(col))*1.05,.0,R=rot((0,0,1),b_),layer=FLAT)
    ico(q,(0,0,.11),(r*.09,r*.09,.03),RD,2,layer=FLAT); m.merge(q,mat(c,R_))
def deck(m,c,t,s=1.,yaw=0.,v=1.,rec=True):
    """a tape recorder standing up"""
    q=Mesh(); bx(q,(0,.75,-.22),(1.9,1.5,.44),hexc('#5a6f7a'),.04,layer=FLAT); bx(q,(0,.75,.005),(1.78,1.38,.02),(.86,.86,.82),.02,layer=FLAT); reelm(q,(-.46,1.02,.02),.38,-t*1.7*v,.75); reelm(q,(.46,1.02,.02),.38,-t*2.4*v,.5); P=curve([(-.46-.28,1.02,.07),(-.50,.42,.07),(0,.36,.07),(.50,.42,.07),(.46+.19,1.02,.07)],10); Pt,F,N=tube(P,.014,5); q.add(Pt,F,N,col=hexc('#7a4326'),layer=FLAT); bx(q,(0,.40,.05),(.44,.18,.10),(.30,.28,.34),.02,layer=FLAT); [bx(q,(-.4+.2*i,.15,.03),(.13,.09,.05),RD if i==4 else (.25,.22,.28),.01,layer=FLAT) for i in range(5)]
    if rec: ico(q,(.70,.40,.03),(.05,.05,.03),(1,.25,.2),2,emis=2)
    m.merge(q,mat(c,rot((0,1,0),yaw),s))
def noteh(n): return (n-64)/12.
def board3(m,s,c,z,col=LG,back='#2a2438',R_=None,pad=.35):
    """a number on a dark plate"""
    w=letters(s.replace(' ','i'),z)[1]+z*.9; q=Mesh(); bx(q,(0,0,-.05),(w,z*1.55,.08),hexc('#e0a838'),.02,layer=FLAT); bx(q,(0,0,-.01),(w-.10,z*1.55-.10,.04),hexc(back),.01,layer=FLAT); txt(q,s,(0,0,.03),z,col,depth=.03); m.merge(q,mat(c,R_))
WI=[0,2,4,5,7,9,11]
def keyx(k,octv=2,w=.082):
    """x of a key on kbd() from its number, and whether it's black"""
    nw=7*octv+1; o,r=divmod(k,12); b=r in(1,3,6,8,10); i=WI.index(r-1 if b else r)+7*o; return -nw*w/2+w*(i+.5)+(w/2 if b else 0),b
def upright(m,p,yaw=0.,s=1.,col='#6a3a26',press={}):
    """an upright piano seen from the player's side; keys stick out toward +z"""
    q=Mesh(); bx(q,(0,.62,-.22),(1.56,1.24,.46),hexc(col),.02,layer=6); bx(q,(0,1.26,-.22),(1.64,.05,.54),np.array(hexc(col))*1.15,.01,layer=6); bx(q,(0,.66,.16),(1.50,.09,.40),hexc(col),.01,layer=6); [bx(q,(sx*.72,.66,.18),(.10,.16,.42),np.array(hexc(col))*1.1,.01,layer=6) for sx in(-1,1)]; [bx(q,(sx*.72,.31,.30),(.08,.62,.08),np.array(hexc(col))*.9,.01,layer=6) for sx in(-1,1)]; bx(q,(0,.98,.03),(1.1,.38,.03),np.array(hexc(col))*1.2,.01,layer=6); kbd(q,mat((0,.715,.34)),2,press,w=.088,L=.26,body=False); [cyl(q,(sx*.08,.05,.02),(sx*.08,.04,.16),.02,.03,BRS,8,layer=FLAT) for sx in(-1,1)]; m.merge(q,mat(p,rot((0,1,0),yaw),s))
def bnote(m,c,r,k=1.,col=CY,el=1.): 
    if k>.03: ico(m,c,(r*k*el,r*k,r*k),col,3,emis=1)
