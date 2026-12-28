from kit import *
from timeline import S as TL
import worlds as wl, scene5, bisect
from scene5 import glassbox
from scene7 import bighand, dash
from scene4 import balloonm
from scene6 import knobm
import demos
s=TL[8]; W=s.w; G=s.g
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
@world
def world_plum(R): return stage(R,'#4a2f66','#553874',(.52,.40,.62))
@world
def world_navy(R): return stage(R,'#26406e','#2d4a7e',(.50,.52,.74))
@world
def world_ochre(R): return stage(R,'#d98a2e','#e39a3c',(.72,.48,.46),'#5d3230')
@world
def world_fern(R): return stage(R,'#2c6a5c','#327668',(.62,.56,.58))
def stage(R,c1,c2,fc,tr='#ffc93c'):
    """a plain striped stage"""
    w=World(R); m=Mesh(); m.add([(-14,0,-4),(14,0,-4),(14,0,9),(-14,0,9)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-14,-4),(14,-4),(14,9),(-14,9)])*.25,col=fc,layer=6)
    for i in range(24): bx(m,(-13.8+1.2*i,5,-4.05),(1.2,10,.1),hexc(c1) if i%2 else hexc(c2),.0,layer=FLAT)
    bx(m,(0,.12,-3.9),(28,.24,.12),hexc(tr),.0,layer=FLAT); w.add(m); w.kw={**DAY,'ambLo':(.34,.30,.56),'ambHi':(.54,.48,.70),'sunC':(1.1,.98,.92),'ds':8.,'bgA':(.2,.12,.3),'bgB':(.2,.12,.3),'TR':0.}; w.light=dict(L=(-.45,.75,.7),center=(0,1.5,0),size=24); return w
def tapeloop(m,c,r,t,wd=.42,n=64,col='#8a4a34'):
    """a band of tape running in a circle, with splices so it is seen to turn"""
    a=np.linspace(0,2*np.pi,n+1); c=V(*c); P=np.concatenate([np.c_[r*np.cos(a),r*np.sin(a),np.full(n+1,z)] for z in (-wd/2,wd/2)])+c; j=np.arange(n); F_=np.r_[np.c_[j,j+1,n+1+j],np.c_[j+1,n+2+j,n+1+j]]; N=np.tile(np.c_[np.cos(a),np.sin(a),0*a],(2,1)); m.add(P,F_,n=N,uv=np.zeros((len(P),2)),col=hexc(col),layer=FLAT); m.add(P,F_[:,::-1],n=-N,uv=np.zeros((len(P),2)),col=np.array(hexc(col))*.62,layer=FLAT); [ring(m,c+V(0,0,z),r,.022+.008*r,(0,0,1),hexc('#5d3230'),n) for z in(-wd/2,wd/2)]
    for k in range(6): b_=t+k*np.pi/3; bx(m,c+V(math.cos(b_),math.sin(b_),0)*r*1.012,(.03,.16*min(r,1),wd*.96),(.95,.86,.68),.0,R=rot((0,0,1),b_),layer=FLAT)
def headblk(m,p,col,on=1.): p=V(*p); bx(m,p+V(0,-.34,0),(.52,.62,.6),(.56,.60,.72),.04,layer=FLAT); bx(m,p+V(0,-.02,0),(.14,.10,.62),(.2,.16,.24),.0,layer=FLAT); ico(m,p+V(0,-.36,.34),.09,np.array(hexc(col))*(1.3 if on else .4),2,emis=2 if on else 0,layer=FLAT)
def around(c,r,a0,a1,z=0.,n=24): a=np.linspace(a0,a1,n); return np.c_[r*np.cos(a),r*np.sin(a),0*a+z]+V(*c)
def shrink(F,t,T,D):
    """the loop with the word SPACE still racing round it"""
    w=F.world('plum'); m=Mesh(); d=Mesh(); r=lerp(2.05,1.75,ss(D*.55,D,t)).item(); c=V(0,2.55,0); a=-t*2.9*2.05/r+1.; tapeloop(m,c,r,a,.55); headblk(m,c+V(0,-r-.05,0),'#d8402f'); 
    for k in range(3):
        b_=a+.0+k*2.094; p=c+V(math.cos(b_),math.sin(b_),0)*r*1.0; d.merge(word3d('SPACE',.42*(1-.12*k),p+V(math.cos(b_)*.30,math.sin(b_)*.30,.42),rot((0,0,1),b_-np.pi/2),np.array(CY)*(1-.22*k),t,amp=.0))
    e=lerp((2.0,3.1,8.2),(.3,2.8,7.4),ss(0,D,t)); return F.go(w,e,(0,2.45,0),42,[(m,True),(d,False)])
LT=demos.looptimes()
def clang(F,t,T,D):
    """demo: each lap is one clap; the loop keeps shrinking until the claps become a tone"""
    g=s.gaps[0]; u=T-g['t0']-.3; w=F.world('plum'); m=Mesh(); d=Mesh(); dl=demos.loopd(max(u,0)); r=1.85*(dl/.42)**.62+.0; r=max(r,.16); c=V(0,2.45,0); i=max(0,bisect.bisect_right(LT,max(u,0))-1); ph=(max(u,0)-LT[i])/max(dl,1e-3); a=-2*np.pi*(i+min(ph,1)); tapeloop(m,c,r,a,.5*min(1,r+.25)); headblk(m,c+V(0,-r-.05,0),'#d8402f') if r>.7 else None
    amp=1. if u<8.0 else max(0,1-(u-8.)/.8)
    if u>0 and amp>0:
        if dl>.045: b_=-np.pi/2+a; dart(d,around(c,r+.04,b_+1.3*min(1,.12/dl+.25),b_,.10,18),0,99,.10,CY); 
        else: ring(d,c+V(0,0,.05),r+.03,.05,(0,0,1),np.array(CY)*amp,56)
        for k in range(max(0,i-26),i+1): # each clap sends out a ring
            x=u-LT[k]; q=max(0,1-x/1.1)
            if x>0 and q>0: ring(d,c+V(0,0,-.3-.01*(k%9)),r+.25+x*4.6,.055*q*amp+.004,(0,0,1),np.array(CY)*(.35+.65*q)*(.5+.5*amp),64)
        burst(d,c+V(0,-r,.35),(u-LT[i])/.16,.42*min(1,r+.3),10,w=.045) if dl>.06 else None
    tx=f'{dl:.2f} s' if dl>=.095 else f'{dl*1000:.0f} ms' if dl>.0095 else f'{dl*1000:.0f} ms'; addtext(d,tx,(3.7,.55,1.2),.62,Yl,depth=.1); addtext(d,'one lap',(3.7,1.42,1.2),.36,(1,.98,.93),depth=.06)
    return F.go(w,(.45,2.9,8.0),(.45,2.45,0),42,[(m,True),(d,False)])
def buildroom(F,t,T,D):
    """thousands of echoes sort themselves into a room"""
    w=F.world('plum'); m=Mesh(); d=Mesh(); T0=T-t; k=W('you could')-T0; r=np.random.default_rng(7); u=ss(k-.5,k+1.3,t); lo,hi=V(-2.8,.35,-2.4),V(2.8,3.6,1.6); n=230
    ed=[(V(x,lo[1],z),V(x,hi[1],z)) for x in(lo[0],hi[0]) for z in(lo[2],hi[2])]+[(V(lo[0],y,z),V(hi[0],y,z)) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]+[(V(x,y,lo[2]),V(x,y,hi[2])) for x in(lo[0],hi[0]) for y in(lo[1],hi[1])]
    for i in range(n):
        a0=r.uniform(0,6.28); R_=r.uniform(.3,3.0); y=r.uniform(-1.4,1.4); sp=r.uniform(.8,1.7); a=a0+t*sp; p=V(R_*math.cos(a),2.1+y+.2*math.sin(t*2+i),R_*math.sin(a)*.8); g=V(-math.sin(a),.15*math.cos(t*2+i),math.cos(a)*.8); A,B=ed[i%12]; f=((i//12)+.5)/(n/12); q=A+(B-A)*f; x=np.clip(u*1.5-.5*r.random(),0,1); x=x*x*(3-2*x); pp=lerp(p,q,x); gg=norm(lerp(norm(g),norm(B-A),x)); L=lerp(.52,np.linalg.norm(B-A)/(n/12)*1.05,x).item(); dart(d,[pp-gg*L/2,pp+gg*L/2],0,9,lerp(.050,.055,x).item())
    if u>.95: rays(d,raysbox(lo+.1,hi-.1,(0,1.6,0),26,8,3),(t-k-1.2)*6,.8,.03,CY,None,jit=3)
    e=lerp((3.4,3.4,8.6),(1.7,3.0,7.8),t/D); return F.go(w,e,(0,1.95,-.3),42,[(d,False)])
@world
def world_lab61(R):
    """a computer that fills a room"""
    w=World(R); m=Mesh(); m.add([(-7,0,-3),(7,0,-3),(7,0,6),(-7,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-7,-3),(7,-3),(7,6),(-7,6)])*.45,col=(.72,.80,.88),layer=5); P,F,U=grid(lambda u,v:(-7+14*u,3.8*v,-2.9+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=hexc('#e8c890'))
    w.reels=[]
    for i in range(6):
        x=-4.1+1.64*i; col=hexc('#5f86a8'); bx(m,(x,1.15,-2.2),(1.52,2.3,1.0),col,.03,layer=FLAT); 
        if i in(0,1,4,5):
            bx(m,(x,1.45,-1.69),(1.3,1.45,.03),hexc('#2f3a52'),.02,layer=FLAT); bx(m,(x,.45,-1.69),(1.3,.36,.03),hexc('#d8d2c4'),.01,layer=FLAT)
            for sx in(-1,1):
                q=Mesh(); Rz=rot((1,0,0),np.pi/2); lat(q,[(0,0),(.29,0),(.29,.02),(0,.02)],(0,0,0),(.88,.9,.94),30,R=Rz,layer=FLAT); lat(q,[(0,.02),(.20,.02),(.20,.05),(0,.05)],(0,0,0),hexc('#7a3f2c'),30,R=Rz,layer=FLAT); [bx(q,(.10*math.cos(k*2.094),.10*math.sin(k*2.094),.055),(.20,.05,.015),(.88,.9,.94),.0,R=rot((0,0,1),k*2.094),layer=FLAT) for k in range(3)]; w.reels.append((w.add(q),V(x+sx*.33,1.80,-1.66),i*2+sx))
            P,F_,N=tube(curve([(x-.33,1.52,-1.65),(x-.12,1.05,-1.65),(x+.12,1.05,-1.65),(x+.33,1.52,-1.65)],16),.018,6); m.add(P,F_,N,col=hexc('#7a3f2c'),layer=FLAT)
        else: bx(m,(x,1.55,-1.69),(1.3,1.25,.03),hexc('#d8d2c4'),.02,layer=FLAT); [bx(m,(x-.5+.125*a,.35+.10*b_,-1.68),(.07,.05,.03),hexc('#3f5a7a'),.0,layer=FLAT) for a in range(9) for b_ in range(5)]
    bx(m,(0,.80,-.55),(3.4,.10,.95),hexc('#d8d2c4'),.02,layer=FLAT); bx(m,(0,.40,-.7),(3.0,.8,.5),hexc('#5f86a8'),.02,layer=FLAT); bx(m,(0,1.0,-.85),(2.6,.36,.25),hexc('#2f3a52'),.02,R=rot((1,0,0),-.25),layer=FLAT); w.add(m)
    w.kw={**DAY,'ambLo':(.42,.42,.62),'ambHi':(.62,.62,.74),'sunC':(1.05,1.02,.92),'ds':6.,'bgA':(.5,.42,.4),'bgB':(.5,.42,.4)}; w.light=dict(L=(-.35,.8,.7),center=(0,1,0),size=17); return w
MAN=dict(fit='shirt',col='#f4f0e4',col2='#3a4a68',hair='short',haircol='#5a3a24',skin='a')
def lab(F,t,T,D):
    w=F.world('lab61'); d=Mesh(); m=Mesh(); q=two(t); [setattr(o,'M',mat(p,rot((0,0,1),-t*(2.2+.3*(k%3))*(1 if (int(t*1.6+k)%3) else .15)-k))) for o,p,k in w.reels]; r=np.random.default_rng(int(q*7)); 
    for i in (2,3): x=-4.1+1.64*i; [ico(d,(x-.52+.13*a,1.12+.13*b_,-1.66),.034,[CY,Yl,hexc('#ff6a4a'),(1,1,1)][(a*3+b_)%4] if r.random()<.5 else (.36,.34,.36),1,emis=2,layer=FLAT) for a in range(9) for b_ in range(7)]
    [ico(d,(-1.1+.2*a,1.06,-.70),.035,Yl if r.random()<.5 else (.3,.25,.3),1,emis=2) for a in range(12)]
    a=round(.03*math.sin(q*14),2); m.merge(H((0,.02,.22),math.pi,**MAN,wr=((-.24,1.06+a,.46),(.24,1.06-a,.46)),hands=(((.1,-.35,1),(0,-1,0)),((-.1,-.35,1),(0,-1,0))),curl=.4,hd=(round(.15*math.sin(q),1),.15)))
    p=curve([(1.2,.87,-.6),(1.2,.87,-.12),(1.2,.60,.02),(1.2,.10,.06),(1.25,.04,.40)],24); P,F_=loft(p,[.20]*len(p),[.006]*len(p),(1,0,0),8); m.add(P,F_,col=(1.,.98,.92),layer=FLAT)
    e=lerp((1.8,2.0,4.6),(.6,1.9,3.8),t/D); return F.go(w,e,(0,1.42,-.8),46,[(m,True),(d,False)])
def oneline(F,t,T,D):
    """out = in + g × out, a moment ago; and the loop that carries it back"""
    w=F.world('fern'); m=Mesh(); d=Mesh(); T0=T-t; a,b_,c,e_=W('What comes out')-T0,W("whatever's going")-T0,W('plus a quieter')-T0,W('a moment ago')-T0
    X=eq(d,[('out',CY,T0+a),('=',Wt,T0+a+.7),('in',Or,T0+b_),('+',Wt,T0+c),('g',Yl,T0+c+.3),('×',Wt,T0+c+.5),('out',CY2*1.35,T0+c+.9)],.98,(0,2.35,.6),T)
    if t>e_: addtext(d,'a moment ago',(X[6],1.42,.75),.36*back((t-e_)/.3),(1,.98,.93),depth=.05)
    if t>c+.2: addtext(d,'quieter',(X[4],1.42,.75),.36*back((t-c-.2)/.3),Yl,depth=.05)
    u=ss(c+.6,e_+.6,t); p=curve([(X[0],3.35,.5),(X[0]+.5,4.45,.3),(0,4.75,.2),(X[6]-.5,4.45,.3),(X[6],3.35,.5)],50); n=max(2,int(len(p)*u))
    if u>.05: P,F_,N=tube(p[:n],.07,9); m.add(P,F_,N,col=hexc('#ffc93c'),layer=FLAT)
    if u>.98:
        lat(m,[(0,0),(.22,0),(0,.42)],p[-1]+V(0,.05,0),hexc('#ffc93c'),16,R=rot((1,0,0),np.pi),layer=FLAT); L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum(); [dart(d,p+V(0,0,.1),(t*4.2+i*2.6)%L-.9,(t*4.2+i*2.6)%L,.10) for i in range(3)]
    if t<a+.2: tapeloop(m,(0,2.6,0),1.6*(1-ss(a-.3,a+.2,t))+.02,-t*4,.5)
    e=lerp((.6,2.9,8.6),(0,2.8,8.0),t/D); return F.go(w,e,(0,2.75,0),42,[(m,True),(d,False)])
def pipe8(F,t,T,D):
    """the loop spins so fast it sets hard as a pipe, and rings when hit"""
    w=F.world('plum'); m=Mesh(); d=Mesh(); T0=T-t; k=W('you stop hearing')-T0; h=[W('hear a note')-T0+.25,W('so everything rings')-T0+.55,W('metal pipe')-T0+.1]; u=ss(k-.4,k+.9,t); r=.62; L=lerp(.30,5.4,u).item(); q=max([math.exp(-(t-x)*2.2)*(t>x) for x in h]); wob=.05*q*math.sin(t*70); c=V(0,2.5+wob,.3); R_=rot((0,1,0),np.pi/2)@rot((0,0,1),0)
    met=(.50,.64,.84); P,F_,U=lathe([(r,-L/2),(r,L/2)],48); m.add(P@rot((0,0,1),np.pi/2).T+c,F_,col=np.array(met)*lerp((.75,.42,.28),(1,1,1),u),layer=FLAT,gloss=1.); P,F_,U=lathe([(r*.88,-L/2),(r*.88,L/2)],48); m.add(P@rot((0,0,1),np.pi/2).T+c,F_[:,::-1],col=(.22,.26,.36),layer=FLAT); [ring(m,c+V(sx*L/2,0,0),r*.94,.045,(1,0,0),met,48) for sx in(-1,1)]
    if u<.9: [bx(m,c+V(0,math.cos(-t*16+i*1.047)*r*1.02,math.sin(-t*16+i*1.047)*r*1.02),(L*.98,.03,.10),(1,.9,.7),.0,R=rot((1,0,0),-t*16+i*1.047),layer=FLAT) for i in range(6)]
    if u<.98:
        th=W('two hundred')-T0; sp=2.2+5.*ss(0,k,t); a0=-t*sp*2.2; cR=lambda a,rr: c+V(0,math.cos(a)*rr,math.sin(a)*rr); [dart(d,np.array([cR(a0+q*2.094+x,r*1.06) for x in np.linspace(1.3,0,14)]),0,99,.055*(1-u)) for q in range(3)]
        rate=3+9*ss(0,k,t); ph=t*rate*.5
        for j in range(9): y=(ph%1+j)/rate*2.; q_=1-y/1.5; [ring(d,c+V(sx*(L/2+.05),0,0),r+.12+y*2.1,.040*q_,(1,0,0),np.array(CY)*(.4+.6*q_),44) for sx in (1,)] if q_>0 else None
        if t>th-.1: Rt=rot((0,1,0),.62); q=Mesh(); addtext(q,'200 a second',(0,0,0),.46*back((t-th+.1)/.3)*(1-u)+.001,(1,1,1),depth=.07); d.merge(q,mat(c+V(1.5,-1.05,.9),Rt))
    hz=min([(abs(t-x) if t<x else (t-x)*.6) for x in h]); sw=.9*min(1,hz/.35); tip=V(1.6,3.30+wob,.55); Rs=rot((0,0,1),-.55-sw*.8); o=tip+V(.0,.0,0)
    if t>h[0]-1.0: 
        q_=Mesh(); ico(q_,(0,0,0),(.30,.10,.20),(.88,.90,.95),3,layer=FLAT,gloss=1.); P,F_,N=tube([(.26,.02,0),(.8,.10,0),(1.7,.13,0)],[.05,.04,.06],8); q_.add(P,F_,N,col=(.88,.90,.95),layer=FLAT,gloss=1.); m.merge(q_,mat(o+V(sw*.5,sw*.75,0),rot((0,0,1),.45+sw*.5)))
    for x in h:
        for j in range(5): y=t-x-j*.13; [ring(d,c+V(sx*(L/2+y*2.4),0,0),r*(1+y*1.1),.05*max(0,1-y/1.1),(1,0,0),CY,46) for sx in(-1,1)] if 0<y<1.1 else None
        burst(d,tip+V(0,-.05,.2),(t-x)/.25,.5,10,w=.045)
    e=lerp((3.0,2.9,4.4),(3.9,3.1,6.2),ss(.5,k+1.,t)); return F.go(w,e,(0,2.45,0),44,[(m,True),(d,False)])
@world
def world_roof(R):
    w=World(R); m=Mesh(); n=150; P,F,U=grid(lambda u,v:(-9+18*u,.30*np.sin(u*2*np.pi*20)*.35+3.4-3.4*v+.0,-4.2+6.2*v),n*2,6); m.add(P,F,col=(.52,.62,.74),angle=60,layer=FLAT,gloss=.5); [bx(m,(-9+18*(i+.5)/10.,3.4-3.4*v+.14,-4.2+6.2*v),(.06,.06,.06),(.3,.34,.42),.0,layer=FLAT) for i in range(10) for v in(.12,.5,.9)]
    bx(m,(0,-.05,2.12),(18,.22,.22),hexc('#5d3230'),.02); bx(m,(0,-2.4,1.0),(17,4.4,.3),hexc('#b8602f'),.0); 
    for i,x in enumerate(np.arange(-30,34,6.5)): bx(m,(x,1.2+1.5*(i%3),-19-2*(i%2)),(5.8,6+3*(i%3),4),hexc(('#2f3f6e','#28365f','#3a4a80')[i%3]),.0,layer=FLAT); [bx(m,(x-1.6+1.6*a,2.2+1.5*b_,-16.9-2*(i%2)),(.7,.8,.1),(1.,.84,.5),.0,emis=2) for a in range(3) for b_ in range(3) if (a*5+b_*3+i)%3==0]
    w.add(m); w.kw={**DAY,'ambLo':(.26,.30,.54),'ambHi':(.42,.50,.72),'sunC':(.62,.76,.92),'bgA':hexc('#4a5f9a'),'bgB':hexc('#1f2a55'),'ds':8.}; w.light=dict(L=(-.4,.7,.7),center=(0,1,0),size=26); return w
def rainat(rate,dur=3.4,seed=5):
    r=np.random.default_rng(seed); n=int(rate*(dur+1)); return np.sort(r.uniform(-.6,dur,n)),r.uniform(-6.6,6.6,n),r.uniform(.12,.95,n)
RN={k:rainat(v,3.6,5+i) for i,(k,v) in enumerate((('10',10),('100',100),('1,000',1000)))}
def drops(d,key,u,a=1.):
    ts,xs,vs=RN[key]; big={'10':1.5,'100':1.0,'1,000':.62}[key]
    for i in np.nonzero((ts>u-.34)&(ts<u+.30))[0]:
        x,v=xs[i],vs[i]; g=V(x,3.4-3.4*v+.10,-4.2+6.2*v); y=u-ts[i]
        if y<0: p=g+V(0,-y*15.,0); dart(d,[p+V(0,.75,0),p],0,9,.050*big,CY)
        else:
            f=1-y/.34; N_=norm(V(0,6.2,3.4)); ring(d,g+N_*.05,.10+y*1.7*big,.034*big*f,N_,CY,14 if key=='1,000' else 26)
            if key!='1,000' or i%3==0: [dart(d,[g+V(0,.05,0),g+V(sx*.5*y*4*big*.5,.05+1.6*y*(1-y*2.6)*big,.1)],0,9,.026*big*f,CY) for sx in(-1,1)]
def roofintro(F,t,T,D):
    w=F.world('roof'); d=Mesh(); T0=T-t; k=W('a thousand echoes')-T0; key='10' if t<k-.2 else '100' if t<k+.6 else '1,000'; drops(d,key,(t*1.)%3.0); e=lerp((2.8,2.3,8.6),(.8,2.9,8.6),t/D); return F.go(w,e,(0,2.1,-1),44,[(d,False)])
def roofdemo(F,t,T,D):
    g=s.gaps[1]; T0=T-t; w=F.world('roof'); d=Mesh(); K=[('10',g['a']),('100',g['b']),('1,000',g['c'])]; key,st=[q for q in K if T-g['t0']>=q[1]-.3][-1] if T-g['t0']>=K[0][1]-.3 else K[0]; u=T-g['t0']-st; f=3.1; drops(d,key,u if u<f else 99.); k=back((u+.3)/.3); addtext(d,key,(-1.55 if len(key)<4 else -1.75,3.73,2.23),.86*k+.001,CY,depth=.12); addtext(d,'echoes a second',(1.15,3.79,2.23),.37,(1,1,1),depth=.06); return F.go(w,(0,3.0,8.8),(0,2.55,-1),44,[(d,False)])
LR=[c/43.7 for c in demos.COMBS]; LX=[-4.0,-1.85,.40,2.75]
def four(m,d,t,on,bx_=0,dim=False):
    """four loops, then two boxes; on = how many run"""
    for i in range(4):
        r=.72*LR[3-i]**1.5+.28 if False else [.62,.78,.88,.98][i]; c=V(LX[i],2.75,0); al=on>i; tapeloop(m,c,r,-t*3./LR[i] if al else i,.34,48,'#8a4a34' if al else '#5a4a5e')
        if al: b_=-t*7.2*LR[0]/LR[i]+i; dart(d,around(c,r+.04,b_+1.5,b_,.08,18),0,99,.075); 
        P,F_,N=tube(curve([(LX[i],2.75-r,0),(LX[i],1.45,.05),(LX[i]+.15,1.15,.1)],10),.030,6); m.add(P,F_,N,col=hexc('#ffc93c') if al else (.4,.36,.42),layer=FLAT)
        if al: y=((t*2.+i*.27)%1); dart(d,[(LX[i],2.75-r,.1),(LX[i],1.2,.12)],y*1.4-.4,y*1.4,.05)
    al=on>0; bx(m,(-.6,1.05,.1),(8.,.12,.14),hexc('#ffc93c') if al else (.4,.36,.42),.0,layer=FLAT)
    for i in range(2):
        on_=bx_>i; c=V(4.75+1.75*i-.4,1.05,.1); q=back(bx_-i) if bx_-i<1 else 1.; 
        if bx_>i: bx(m,c,(1.25*q,1.35*q,.9*q),hexc('#2f8f8a') if i==0 else hexc('#7a5cc8'),.05,layer=FLAT); addtext(d,'×',c+V(0,-.20,.47),.62*q,(1,1,1),depth=.05); bx(m,c+V(-.85,0,0),(.5,.12,.14),hexc('#ffc93c'),.0,layer=FLAT)
def fourloops(F,t,T,D):
    w=F.world('navy'); m=Mesh(); d=Mesh(); T0=T-t; k=W('four loops')-T0; e_=W('and then adds')-T0; on=int(np.clip((t-k+.1)/.35+1,0,4)) if t>k-.1 else 0; b_=np.clip((t-e_-.3)/.45,0,2) if t>e_ else 0; four(m,d,t,on,b_); x=lerp(-.6,.75,ss(e_-.5,e_+.8,t)).item(); return F.go(w,(x,2.9,lerp(7.4,9.6,ss(e_-.5,e_+.8,t)).item()),(x,2.1,0),44,[(m,True),(d,False)])
def sixroom(F,t,T,D):
    """the walls of a room draw themselves around the machine"""
    w=F.world('navy'); m=Mesh(); d=Mesh(); T0=T-t; four(m,d,t,4,2); u=ss(.0,1.0,t); lo,hi=V(-5.6,.05,-3.),V(7.4,4.7,2.4); 
    for i,(A,B) in enumerate([(V(x,lo[1],z),V(x,hi[1],z)) for x in(lo[0],hi[0]) for z in(lo[2],hi[2])]+[(V(lo[0],y,z),V(hi[0],y,z)) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]+[(V(x,y,lo[2]),V(x,y,hi[2])) for x in(lo[0],hi[0]) for y in(lo[1],hi[1])]): k=np.clip(u*2-i/12.,0,1); P,F_,N=tube([A,A+(B-A)*max(k,.01)],.05,6); d.add(P,F_,N,col=CY,emis=1)
    rays(d,raysbox(lo+.1,hi-.1,(5.9,2.0,.6),50,9,4),(t-.6)*9,1.1,.04,CY,None,jit=4) if t>.6 else None
    e=lerp((.9,3.1,11.4),(2.4,3.6,12.2),t/D); return F.go(w,e,(.9,2.25,0),44,[(m,True),(d,False)])
def cabinet(m,d,c,lv,t=0.,labels=True):
    """a room in a box: a cabinet with big levers"""
    c=V(*c); bx(m,c+V(0,1.05,0),(2.5,2.1,1.2),hexc('#d8402f'),.08,layer=FLAT); bx(m,c+V(0,1.62,.62),(2.25,.72,.05),hexc('#2f2438'),.03,layer=FLAT); bx(m,c+V(0,.60,.62),(2.25,.86,.05),hexc('#b8302a'),.03,layer=FLAT); [bx(m,c+V(0,.32+.13*i,.65),(2.0,.05,.04),hexc('#5a1c20'),.0,layer=FLAT) for i in range(5)]
    for i in range(4): x=-.82+.55*i; bx(m,c+V(x,2.14,.15),(.10,.06,.62),(.10,.08,.12),.0,layer=FLAT); a=-.45+.9*lv[i]; p=c+V(x,2.12,.15); q=p+V(0,math.cos(a)*.52,-math.sin(a)*.52); cyl(m,p,q,.030,.030,(.85,.87,.92),10,gloss=1.); ico(m,q,.095,(1.,.95,.82),3,layer=FLAT)
    r=np.random.default_rng(int(t*8)); [bx(m,c+V(-.95+.17*i,1.50+.062*j,.655),(.11,.04,.02),(CY if j<3 else Yl) if j<r.integers(1,7) else (.18,.14,.22),.0,emis=2,layer=FLAT) for i in range(12) for j in range(6)]
def price(F,t,T,D):
    w=F.world('ochre'); m=Mesh(); d=Mesh(); T0=T-t; k=W('for twenty')-T0; cabinet(m,d,(0,.45,-.6),[.5+.3*math.sin(two(t)*2+i) for i in range(4)],t); lat(m,[(0,0),(2.1,0),(2.1,.42),(2.0,.46),(0,.46)],(0,0,-.6),hexc('#2f8f8a'),48,layer=FLAT)
    if t>k-.1:
        u=t-k+.1; a=.35*math.exp(-u*2)*math.cos(u*9); Rt=rot((0,0,1),a); o=V(1.25,2.2,.35); q=Mesh(); bx(q,(0,-.95,0),(2.0,.92,.06),(1.,.96,.84),.03,layer=FLAT); addtext(q,'$20,000',(0,-1.12,.04),.44,hexc('#d8402f'),depth=.03); P,F_,N=tube([(0,0,0),(-.0,-.5,0)],.015,5); q.add(P,F_,N,col=(1,.95,.8),layer=FLAT); m.merge(q,mat(o,Rt,back(u/.3)+.001))
    rr=np.random.default_rng(1); e=lerp((-2.4,2.5,6.2),(1.1,2.3,5.8),ss(0,D,t)); return F.go(w,e,(.2,1.65,-.4),42,[(m,True),(d,False)])
def pieces8(F,t,T,D):
    """demo: one loop, four loops, the first stage, the second"""
    g=s.gaps[2]; u=T-g['t0']; tt=g['t']; n=sum(u>=x-.05 for x in tt); w=F.world('navy'); m=Mesh(); d=Mesh(); four(m,d,t,1 if n<=1 else 4,max(0,min(2,(u-tt[2]+.3)/.3)) if n<4 and u<tt[3]-.3 else 1+np.clip((u-tt[3]+.3)/.3,0,1) if u>tt[2] else 0) if False else four(m,d,t,1 if u<tt[1]-.25 else 4,0 if u<tt[2]-.3 else np.clip((u-tt[2]+.3)/.3,0,1)+np.clip((u-tt[3]+.3)/.3,0,1)); k=[x for x in tt if u>=x]; 
    if k:
        x=u-k[-1]; ns=[12,60,150,260][len(k)-1]; pth=raysbox(V(-5.5,.1,-3),V(7.4,5.2,3.2),((-4.,.75,3.2,5.6)[len(k)-1],1.4,.9),ns,9,len(k)); rays(d,pth,x*9,1.2 if ns<60 else .8,.070 if ns<60 else .042,CY,20.,jit=[0,1.,3.,5.][len(k)-1])
    return F.go(w,(.75,2.9,9.7),(.75,2.25,0),44,[(m,True),(d,False)])
def nochurch(F,t,T,D):
    """a hand looks along the knobs; there is no church; the red balloon drifts in"""
    w=F.world('fern'); m=Mesh(); d=Mesh(); T0=T-t; k=W('There was no knob')-T0; b_=W("and that's why")-T0; bx(m,(0,2.1,-.3),(7.6,2.9,.7),hexc('#d8402f'),.08,layer=FLAT); bx(m,(0,2.1,.07),(7.2,2.5,.05),hexc('#2f2438'),.04,layer=FLAT); N_=['SIZE','TIME','BASS','TREBLE']; X=[-2.7,-.9,.9,2.7]; hx=np.interp(t,[0,k-.6,k,k+.7,k+1.4,k+2.1,k+2.8,b_],[-3.4,-2.7,-2.7,-.9,.9,2.7,2.7,3.4])
    for x,nn in zip(X,N_): knobm(m,(x,2.35,.12),.52,-1.2+.6*(x>0)+x*.2); addtext(d,nn,(x,1.12,.14),.30,(1,.96,.86),depth=.03)
    if t>k+1.2: q=back((t-k-1.2)/.3); u_=.5+.5*math.sin(t*6); bx(d,(0,4.35,.0),(3.3*q,.86*q,.08),hexc('#fff0d2'),.03,layer=FLAT); addtext(d,'CHURCH ?',(0,4.18,.06),.50*q,hexc('#d8402f'),depth=.03)
    if t<b_+.4: bighand(m,(hx+.15,1.75-.10*math.sin(two(t)*3),1.35),(-.10,.85,-.55),(0,-.4,-1),4.0,'a',.35,'#f4f0e4',arm=3.)
    if t>b_-.6: u=ss(b_-.6,D,t); c=V(lerp(5.6,1.7,u).item(),lerp(1.2,2.75,u).item()+.08*math.sin(t*2.4),2.5); balloonm(d,c,.80); P,F_,N=tube(curve([c+V(0,-1.02,0),c+V(.08,-1.7,0),c+V(-.05,-2.4,0),c+V(.05,-3.6,0)],16),.012,5); d.add(P,F_,N,col=(1,.96,.9),layer=FLAT)
    e=lerp((-.8,2.6,8.2),(.2,2.7,7.4),t/D); return F.go(w,e,(0,2.45,0),44,[(m,True),(d,True)])
SH=[(0,shrink),(G(0)-.05,clang),(W('The echoes run')-.1,buildroom),(W('In nineteen sixty')-.1 if 'in nineteen sixty' in ' '.join(s.key) else W('In 1961')-.1,lab),(W('What comes out')-.6,oneline),(W('The trouble is')-.1,pipe8),(W('And it takes')-.1,roofintro),(G(1)-.05,roofdemo),(W('So Schroeder')-.1,fourloops),(W("That's a room")-.1,sixroom),(W('and by 1976')-.1 if 'and by 1976' in ' '.join(s.key) else W('and by nineteen')-.1,price),(G(2)-.05,pieces8),(W('But that room')-.1,nochurch)]
REEL=Reel(8,SH,[(SH[3][0]+.2,SH[3][0]+3.,'1961','Manfred Schroeder, Bell Labs'),(SH[10][0]+.2,SH[10][0]+2.4,'1976','a digital room in a box')])
