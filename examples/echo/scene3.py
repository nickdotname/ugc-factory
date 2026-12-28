from kit import *
from timeline import S as TL
import scene2 as s2
from scene2 import CLAP,clapk,WARM,CUT,FL,flame
s=TL[3]; W=s.w; G=s.g
ARI=dict(fit='toga',col='#fff2dc',col2='#c85a3a',hair='bald',haircol='#e9e4da',beard='#e9e4da',skin='b',shoe='#8a5a38')
NEW=dict(fit='coat',col='#7a3f4a',col2='#2e3550',hair='wig',haircol='#a8845a',shoe='#2a1a20')
H=lambda p,yaw,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw)))
COL=V(3.7,1.55,-2.72); MAN=V(-.6,.05,1.7); HAND=V(-.10,1.62,1.35)
def hill(F): w=F.world('echo'); w.ch.vis=False; w.ch.stone=-1000; return w
def thrower(u):
    """u 0 wind up, 1 released"""
    d=norm(COL-MAN); yaw=math.atan2(d[0],d[2]); r=lerp((.34,1.50,-.18),(.30,1.42,.46),u); return H(MAN,yaw,**ARI,wr=((-.22,1.12,.34),tuple(np.round(r,2))),hands=((( -.2,.1,1),(1,0,0)),((0,.6,.8),(0,-.8,.6))),curl=.35,hd=(0,.0),chest=(0,1.30,round(.0+.05*u,2)),hip=(0,.92,0)),yaw
def ball(m,p,r,col): ico(m,p,r,col,3,layer=FLAT)
def bpath(u):
    """0..1 out to the column, 1..2 back"""
    a=HAND+V(.35,.1,-.3); k=u if u<=1 else 2-u; p=lerp(a,COL,k); p[1]+=.75*math.sin(math.pi*k)*(1 if u<=1 else .6); return p
def ari1(F,t,T,D):
    w=hill(F); q=two(t); t1=W('AIR' if 'air' in s.key else 'is')-(T-t)-.1; u=ss(t1-.35,t1,q); m,y=thrower(float(np.round(u*4)/4)); d=Mesh(); e=lerp((-3.3,2.0,5.2),(-2.6,1.9,4.4),eo(t/D))
    if t<t1: ball(d,V(*MAN)+rot((0,1,0),y)@lerp((.34,1.62,-.12),(.30,1.55,.60),u),.085,Or)
    else:
        b_=bpath(min((t-t1)/.75,2)); ball(d,b_,.085,Or if (t-t1)<.75 else CY)
        if t-t1>.75:
            for i in range(5): v=(t-t1)/.75; pts=[bpath(max(1,v-.05*j)) for j in range(8)][::-1]; dart(d,np.array(pts)+V(0,.10*math.sin(i*1.26),.10*math.cos(i*1.26)),0,9,.022)
    return F.go(w,e,lerp((.9,1.35,-.8),(1.3,1.45,-1.2),t/D),44,[(m,True),(d,True)])
def ari0(F,t,T,D):
    """the hill, and one man tossing a ball"""
    w=hill(F); q=two(t); k=abs(math.sin(q*2.6)); m=H(MAN,2.75,**ARI,wr=((-.22,1.12,.30),R3_((.24,1.06+.05*(k<.2),.34))),hands=(((-.2,.1,1),(1,0,0)),((-.1,.2,1),(0,1,0))),curl=.35,hd=(0,round(-.25*k,1)),chest=(0,1.30,.0),hip=(0,.92,0)); d=Mesh(); R_=rot((0,1,0),2.75); ball(d,V(*MAN)+R_@V(.24,1.16+.75*math.sin(math.pi*((t*2.6/math.pi)%1)),.42),.085,Or); e=lerp((-4.4,3.4,9.6),(-3.0,2.3,6.0),ss(-.4,D+.6,t)); return F.go(w,e,lerp((-.2,1.7,-3),(.1,1.4,-1),t/D),42,[(m,True),(d,True)],ds=9.)
R3_=lambda v: tuple(np.round(np.asarray(v,float),2))
def ari2(F,t,T,D):
    w=hill(F); d=Mesh(); h=.42; m,_=thrower(1.); u=t/h if t<h else 1+(t-h)/.55; 
    if u<2: b_=bpath(u); ball(d,b_,.085,Or if u<1 else CY)
    if u>1: burst(d,COL,(t-h)/.35,.55,11,face=face_cam(COL,(1.7,1.8,-.4)),w=.05); [ring(d,COL+norm(HAND-COL)*(.05+(t-h)*2.6-.22*i),max(.02,(t-h)*1.5-.13*i),.018,HAND-COL) for i in range(4) if t-h>.09*i]
    return F.go(w,lerp((1.55,1.75,.35),(1.35,1.7,.7),t/D),lerp((3.4,1.6,-2.7),(2.7,1.6,-1.9),ss(h,D,t)),46,[(m,True),(d,False)])
def ari3(F,t,T,D):
    """the ball goes out and back past a clock"""
    w=hill(F); m,_=thrower(1.); d=Mesh(); per=(D-.3)/2; u=np.clip((t-.15)/per,0,2); b_=bpath(u); ball(d,b_,.10,Or if u<1 else CY); c=V(1.15,1.05,1.25); 
    for a in (-.35,.35): cyl(d,c+V(a*.5,-.35,0),V(c[0]+a,.05,c[2]),.035,.03,hexc('#5d3230'),10,layer=FLAT)
    clockface(d,c,.46,.42*u/2+.0,rot((0,1,0),.10)); e=lerp((1.05,1.45,4.1),(1.45,1.42,3.7),t/D); return F.go(w,e,lerp((1.75,1.35,0),(2.0,1.38,0),t/D),44,[(m,True),(d,True)],ds=4.6)
def ari4(F,t,T,D):
    """and so the wall gets a distance"""
    w=hill(F); m,_=thrower(1.); d=Mesh(); a=V(MAN[0]+.35,.30,MAN[2]-.35); b_=V(COL[0]-.35,.30,COL[2]+.45); L=np.linalg.norm(b_-a); g=(b_-a)/L; ya=-math.atan2(g[2],g[0]); r_=Mesh(); u=back((t-.25)/.8) if t>.25 else 0
    if u>0: ruler(r_,0,L,0,0,h=.34,n=19,big=6,upto=min(u,1)); d.merge(r_,mat(a,rot((0,1,0),ya)@rot((1,0,0),-.9)))
    e=lerp((.2,4.6,5.4),(.9,4.1,4.9),t/D); return F.go(w,e,(1.5,.5,-.6),46,[(m,True),(d,True)])
def hallcut(F,sx=1.):
    w=F.world('hall'); w.sec.vis=True; 
    for o in w.objs: o.M=np.array([[sx,0,0,6*(1-sx)],[0,1.,0,0],[0,0,1.,0],[0,0,0,1.]])
    return w
def reset(F): 
    for o in F.world('hall').objs: o.M=np.eye(4)
def withreset(f):
    def g(F,t,T,D):
        im=f(F,t,T,D); reset(F); return im
    g.__name__=f.__name__; return g
def EQ1(d,T,y,size,x=19.6):
    k=[('distance',Or,W('Distance')),('=',Wt,W('equals')),('speed',Wt,W('speed')),('×',Wt,W('times')),('time',Yl,W('time',1)),('÷',Wt,W('divided')),('2',Wt,W('divided by two')+.6)]
    eq(d,k,size,(x,y,1.35),T)
@withreset
def eq1(F,t,T,D):
    w=hallcut(F); d=Mesh(); st=Mesh(); q=two(t); m=cave_p((6,.05,-.45),math.pi/2,**{**CUP,'head_kw':dict(wide=.6,mouth=.3)}); f=Mesh(); flame(f,V(6.28,1.55,-.18),.2,q); ruler(st,6.3,33.3,-.55,.95,upto=ss(-.2,.9,t)); EQ1(d,T,-3.4,1.6); L=27.; tt=W('there and back') if 'there' in s.key else T-t+4; tb=(T-tt+.1)*26
    if tb>0:
        for i in range(5): o=(i-2)*.32; dart(st,[V(6.4,1.6+o*.2,-.4),V(33.2,2.7+o,-.5),V(6.5,2.0+o*.8,-.4)],tb-3.4-abs(i-2)*.4,tb-abs(i-2)*.4,.12,CY if tb<L else CY2)
    e=lerp((16,2.2,18.5),(19.5,1.9,22.6),eo(t/2.4)); return F.go(w,e,(e[0],1.55,0),42,[(m,True),(d,True),(st,True),(f,False)],sun=False,TP=(float(np.clip(6+tb if tb<L else 6+2*L-tb,8,31)),2.7,-.1),TR=10,TC=CYL if tb>0 and tb<2*L else FL,**{**CUT,'ds':20.})
@withreset
def eq2(F,t,T,D):
    """how fast: a streak that outruns everything"""
    w=hallcut(F); d=Mesh(); st=Mesh(); T0=T-t; q=two(t); ruler(st,6.3,33.3,-.55,.95); k=W('eleven')-T0; eq(d,[('speed',Wt,T0+.05),('=',Wt,T0+.2),('1,125 feet',CY,T0+k),('a second',CY,T0+k+.35)],1.7,(19.6,-3.55,1.35),T); ph=(t*36)%54
    for i in range(6): o=(i-2.5)*.42; dart(st,[V(5,2.4+o,-.3),V(33.2,2.7+o,-.5),V(5,2.4+o,-.3)],ph-6-abs(i-2.5)*.6,ph-abs(i-2.5)*.6,.15)
    m=cave_p((6,.05,-.45),math.pi/2,**{**CUP,'head_kw':dict(wide=.9,mouth=.5)}); e=(19.5,1.9,22.6-.4*t); return F.go(w,e,(19.5,1.55,0),42,[(m,True),(d,True),(st,True)],sun=False,TP=(float(np.clip(6+ph if ph<27 else 60-ph,8,31)),2.7,-.1),TR=10,TC=CYL,**{**CUT,'ds':20.})
def ready(F,t,T,D):
    w=F.world('hall'); w.sec.vis=False; q=two(t); k=.0+.12*math.sin(q*6); m=cave_p((6.,.05,0),.0,**{**CLAP(.0+k*.3),'hd':(.12*math.sin(q*2),-.04),'head_kw':dict(wide=.5,smile=1.,look=.3*math.sin(q*1.7),blink=max(0,1-abs(q-1.0)/.09))}); e=lerp((6.5,1.62,2.5),(6.25,1.60,1.9),eo(t/D)); return F.go(w,e,(6.0,1.38,0),38,[(m,True)],sun=False,TP=(7.4,2.5,1.7),TR=8.5*fl(q,.03),TC=FL,ds=3.2,**WARM)
@withreset
def guess(F,t,T,D):
    """the clap, half a second, the echo; the number stays blank until people have guessed"""
    g=s.gaps[0]; T0=T-t; c0=g['t0']+g['clap']-T0; c1=g['t0']+g['echo']-T0; sh=g['t0']+g['show']; w=hallcut(F); d=Mesh(); st=Mesh(); L=27.; k=clapk(t,c0); m=cave_p((6,.05,-.45),math.pi/2-.5,**{**CLAP(k),'head_kw':dict(wide=.5+.5*max(0,1-abs(t-c1)/.3))}); ruler(st,6.3,33.3,-.55,.95); u=(t-c0)/(c1-c0)
    if 0<u<1.25:
        s_=2*L*u
        for i in range(5): o=(i-2)*.32; dart(st,[V(6.5,1.5+o*.2,-.35),V(33.2,2.7+o,-.5),V(6.5,1.6+o*.4,-.35),V(0,2.2+o*2,-.3)],s_-6-abs(i-2)*.5,s_-abs(i-2)*.5,.17,CY if u<.5 else CY2*1.15)
    burst(st,V(6.4,1.45,.1),(t-c0)/.3,.8,11,w=.07); burst(st,V(6.4,1.45,.1),(t-c1)/.35,1.1,13,w=.08,col=CY)
    pv=.5+.5*math.sin(t*7); eq(d,[('distance',Or,0),('=',Wt,0),('1,125',Wt,0),('×',Wt,0),('?' if T<sh else '0.5 s',Yl,0 if T<sh else sh),('÷',Wt,0),('2',Wt,0)],1.95,(19.6,-3.55,1.35),T)
    if T<sh and t>c1: ico(d,(29.5,-30,1.4),.12+.05*pv,Yl,2,emis=2)
    tp=float(np.clip(6+2*L*u if u<.5 else 6+2*L*(1-u),8,31)) if 0<u<1.1 else 8.; return F.go(w,(19.5,1.9,22.6-.12*t),(19.5,1.55,0),42,[(m,True),(d,True),(st,True)],sun=False,TP=(tp,2.7,-.1),TR=10,TC=CYL if 0<u<1.1 else FL,**{**CUT,'ds':20.})
@withreset
def answer(F,t,T,D):
    """the wall slides out to the real distance"""
    T0=T-t; u=ss(W('puts')-T0,W('eighty')-T0+.25,t); sx=1+2.17*u; w=hallcut(F,sx); X1=6+27.3*sx; d=Mesh(); st=Mesh(); sc=lerp(1,2.75,u).item(); cx=(6+X1)/2; ruler(st,6.3,X1,-.55*sc,.95,h=.62*sc,n=28); q=two(t); m=cave_p((6,.05,-.45),math.pi/2,**{**CUP,'head_kw':dict(wide=.9,smile=.6)})
    eq(d,[('? ft' if T<W('eighty')+.05 else '281 ft',Or,0 if T<W('eighty')+.05 else W('eighty')+.05),('=',Wt,0),('1,125 ft/s',Wt,0),('×',Wt,0),('0.5 s',Yl,0),('÷',Wt,0),('2',Wt,0)],1.85*sc,(cx,-3.55*sc,1.35),T); e=V(cx,1.9*sc**.6,22.4*sc**.985); return F.go(w,e,(cx,lerp(1.55,.4,u).item(),0),42,[(m,True),(d,True),(st,True)],sun=False,TP=(lerp(14,X1-8,u).item(),3.2,.2),TR=lerp(10,26,u).item(),TC=CYL,**{**CUT,'ds':20.*sc,'fade':200.})
def isruler(F,t,T,D):
    """the echo itself turns into a ruler"""
    w=F.world('hall'); w.sec.vis=False; T0=T-t; k=W('ruler',s.key[:s.key.index('isaac')].count('ruler')-1)-T0; q=two(t); a,b_=5.2,32.8; d=Mesh(); u=ss(k-.15,k+.35,t); r_=Mesh()
    if u<1: s_=np.clip(t/max(k-.2,.3),0,1)*27; [dart(d,[V(a,1.35+.25*math.sin(i*1.26),.25*math.cos(i*1.26)),V(b_,2.3+.25*math.sin(i*1.26)*3,.8*math.cos(i*1.26)-.4)],0 if t<k else s_*u,s_,.10*(1-u)) for i in range(5)]
    if u>0: ruler(r_,0,27.6,0,0,h=.95,n=55,big=9,upto=back(u)); d.merge(r_,mat((a,1.15,0),rot((0,0,1),.036)@rot((1,0,0),-.75)))
    m=cave_p((4.2,.05,.0),math.pi/2-.15,**{**TORCHP,'hd':(.1,-.05),'head_kw':dict(wide=.6,smile=1.)}); e=lerp((2.2,2.7,2.3),(2.6,2.55,2.1),t/D); return F.go(w,e,(9.5,1.45,-.4),50,[(m,True),(d,True)],sun=False,TP=(7.5,3.2,1.2),TR=13.,TC=(1.2,1.12,.95) if t>k else CYL,**WARM)
TORCHP=dict(wr=((-.27,.88,.14),(.30,1.0,.24)))
@world
def world_stoa(R):
    """a long covered walkway: wall on the left, arches on the right"""
    w=World(R); m=Mesh(); L=63.4; n=18; b_=L/n; st=(.98,.88,.72); m.add([(-2.2,0,3),(2.4,0,3),(2.4,0,-L),(-2.2,0,-L)],[(0,1,2),(0,2,3)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-2.2,3),(2.4,3),(2.4,-L),(-2.2,-L)])*.22,col=(.92,.84,.78),layer=5)
    P,F,U=grid(lambda u,v:(-2.2+0*u,5*v,3-(L+3)*u),1,1); m.add(P,F,n=np.tile([1.,0,0],(4,1)),uv=U,col=(.93,.76,.60)); bx(m,(-2.14,.35,(3-L)/2),(.10,.7,L+3),(.80,.58,.46),.0); 
    P,F,U=grid(lambda u,v:(-2.2+4.6*u,4.7+0*u,3-(L+3)*v),1,1); m.add(P,F,n=np.tile([0,-1.,0],(4,1)),uv=np.c_[U[:,0],U[:,1]*14],col=(.80,.62,.50),layer=6)
    end=(.97,.80,.62); P,F,U=grid(lambda u,v:(-2.2+4.6*u,5*v,-L+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=end); bx(m,(.1,1.3,-L+.06),(1.5,2.6,.12),hexc('#8a4a34'),.02); bx(m,(.1,1.25,-L+.13),(1.2,2.3,.06),hexc('#a85f3e'),.02)
    for i in range(n+1):
        z=1.5-i*b_; bx(m,(2.4,.25,z),(.62,.5,.62),np.array(st)*.93,.03); lat(m,[(.24,.5),(.22,.65),(.20,2.4),(.22,2.5),(.30,2.62)],(2.4,0,z),st,20); bx(m,(2.4,2.72,z),(.66,.18,.66),np.array(st)*.95,.02); bx(m,(.1,4.60,z),(4.6,.24,.24),(.52,.34,.28),.02); bx(m,(-2.10,2.35,z),(.16,4.7,.34),(.86,.64,.50),.02)
        if i<n:
            a=np.linspace(0,np.pi,13); sh=Polygon([(-b_/2,0),(-b_/2,2.0),(b_/2,2.0),(b_/2,0)]).difference(Polygon([(-(b_/2-.30),-.01),(b_/2-.30,-.01)]+[((b_/2-.30)*math.cos(q),(b_/2-.42)*math.sin(q)) for q in a])); t=trimesh.creation.extrude_polygon(sh,.5); m.tm(t,col=st,T=mat((2.65,2.80,z-b_/2),rot((0,1,0),-np.pi/2)))
            if i%2==0: bx(m,(-2.13,2.5,z-b_/2),(.08,1.5,1.0),(.98,.92,.80),.02); bx(m,(-2.09,2.5,z-b_/2),(.06,1.3,.8),hexc('#4a6fa8'),.0,layer=FLAT); bx(m,(-2.05,2.5,z-b_/2),(.04,1.3,.05),(.98,.92,.80)); bx(m,(-2.05,2.5,z-b_/2),(.04,.05,.8),(.98,.92,.80))
    terrain(m,lambda x,z:-.05+.05*np.sin(x*.4)*np.cos(z*.3),2.7,40,-L-10,8,40,(.52,.80,.36),107); r=np.random.default_rng(3)
    for i in range(12): x=r.uniform(9,26); z=r.uniform(-60,-6); P,F,N=tube(curve([(x,0,z),(x+.1,1.6,z),(x,2.6,z)],8),[.2]*4+[.14]*(len(curve([(x,0,z),(x+.1,1.6,z),(x,2.6,z)],8))-4),8); m.add(P,F,N,col=(.52,.36,.28)); [ico(m,(x+1.1*math.cos(k*2.4),3.3+.5*math.sin(k*3),z+1.1*math.sin(k*2.4)),r.uniform(.8,1.3),np.array((.36,.62,.34))*r.uniform(.85,1.15),1,angle=20) for k in range(6)]
    bx(m,(38,4,-28),(1,8,60),(.90,.72,.58)); [cloud(m,(40+20*i,30+4*i,-60-25*i),12,i+5) for i in range(3)]
    w.add(m); w.kw={**DAY,'bgA':hexc('#cdeefa'),'bgB':hexc('#3a93e6'),'ds':8.,'fade':70.,'sunC':(1.16,1.05,.86)}; w.light=dict(L=(.75,.55,.25),center=(1,1,-14),size=46); return w
def pend(m,top,L,a,col):
    p=top+V(math.sin(a),-math.cos(a),0)*L; P,F,N=tube([top,p],.006,6); m.add(P,F,N,col=(.95,.90,.8),layer=FLAT); ico(m,p,.050,col,3,layer=FLAT); ico(m,p+V(0,.05,0),.018,hexc('#5d3230'),1,layer=FLAT)
def newton(F,t,T,D):
    w=F.world('stoa'); q=two(t); d=Mesh(); a=.42*math.sin(t*2*np.pi/.95); hz=1.10; m=H((.1,0,.2),math.pi,**NEW,wr=((-.36,1.30,.34),(.36,1.30,.34)),hands=(((-.1,0,1),(0,-1,0)),((.1,0,1),(0,-1,0))),curl=.9)
    for sx in (-1,1): pend(d,V(.1+sx*.40,1.27,-.24),.42,a*(1 if sx>0 else .96),hexc('#d8402f') if sx<0 else hexc('#ffc93c'))
    L=62.; ph=((t*.95)%1.25)/1.; s_=ph*2*L
    for i in range(6): A=i*1.047; o=V(math.cos(A),math.sin(A),0); dart(d,[V(.1,1.6,-1.0)+o*.35,V(.1,2.2,-L)+o*1.4,V(.1,1.6,.5)+o*.5],s_-10-i*.8,s_-i*.8,.085,CY if s_<L else CY2*1.2)
    e=lerp((-1.0,2.35,3.6),(-.75,2.1,2.5),eo(t/D)); return F.go(w,e,(.15,1.75,-8),48,[(m,True),(d,True)])
def wall208(F,t,T,D):
    """sliding down the walkway to the wall"""
    w=F.world('stoa'); u=ss(-.1,D,t); d=Mesh(); T0=T-t; r_=Mesh(); ruler(r_,0,61.,0,0,h=.55,n=105,big=13); d.merge(r_,mat((-1.2,.04,.3),rot((0,1,0),np.pi/2)@rot((1,0,0),-np.pi/2))); k=W('feet away',1)-T0-.35 if s.key.count('feet')>2 else D*.5; k=min(k,D*.72)
    if t>k: addtext(d,'208 ft',(.1,2.85,-63.1),.95*back((t-k)/.3),(1,1,1),depth=.18)
    z=lerp(-2,-55.5,u).item(); s_=(t*46)%130; [dart(d,[V(.1+.6*math.cos(A),1.9+.6*math.sin(A),0),V(.1+.9*math.cos(A),2+.9*math.sin(A),-62.5),V(.1+.6*math.cos(A),1.9+.6*math.sin(A),0)],s_-7,s_,.07) for A in np.linspace(0,6.283,6)[:-1]]; return F.go(w,(.0,1.75,z),(.05,1.75,z-9),52,[(d,True)])
def pendclose(F,t,T,D):
    w=F.world('stoa'); d=Mesh(); T0=T-t; m=H((.1,0,-6.),0.0,**NEW,wr=((-.24,1.34,.42),(.24,1.34,.42)),hands=(((-.1,0,1),(0,-1,0)),((.1,0,1),(0,-1,0))),curl=.9,hd=(0,.12)); a=.5*math.sin(t*2*np.pi/.95)
    for sx in (-1,1): pend(d,V(.1+sx*.27,1.31,-5.38),.40,a*(1 if sx>0 else .94),hexc('#d8402f') if sx<0 else hexc('#ffc93c')); [ring(d,V(.1+sx*.27,1.31,-5.40),.40,.004,(0,0,1),col=(.98,.93,.8),a0=np.pi/2-.5,a1=np.pi/2+.5,seg=14)]
    e=lerp((.65,.98,-4.05),(.35,.96,-4.15),t/D); return F.go(w,e,(.1,.88,-5.5),34,[(m,True),(d,True)],ds=2.4)
SH=[(0,ari0),(W('Aristotle')-.1,ari1),(W('like a ball')-.1,ari2),(W('And if you time')-.1,ari3),(W('you can work')-.1,ari4),(W('Distance equals')-.15,eq1),(W('And sound moves')-.1,eq2),(W("So let's try")-.1,ready),(G(0)-.05,guess),(W('That was half')-.1,answer),(W('So an echo')-.1,isruler),(W('Isaac Newton')-.1,newton),(W('He knew')-.1,wall208),(W('so he timed')-.1,pendclose)]
REEL=Reel(3,SH,[(W('Aristotle')+.05,W('close',end=True)+.7,'Aristotle','Greece'),(W('Isaac')+.1,W('Isaac')+2.2,'1680s','Cambridge, England')])
