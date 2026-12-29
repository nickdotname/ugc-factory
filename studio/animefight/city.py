import bpy,math,random,numpy as np
from mathutils import Matrix,Vector
from people import link,mesh,lathe,ball,torus; import look
C={}
def M(n,rgb,glow=False,idx=40):
    if n not in C: C[n]=look.mat('c_'+n,rgb,glow=glow,idx=idx)
    return C[n]
class B:
    """one mesh of boxes, a material each"""
    def __init__(s): s.V=[];s.F=[];s.m=[];s.M=[]
    def mi(s,m):
        if m not in s.M: s.M.append(m)
        return s.M.index(m)
    def box(s,x0,x1,y0,y1,z0,z1,m):
        i=len(s.V); s.V+=[(x,y,z) for z in(z0,z1) for y in(y0,y1) for x in(x0,x1)]; k=s.mi(m)
        s.F+=[(i,i+2,i+3,i+1),(i+4,i+5,i+7,i+6),(i,i+1,i+5,i+4),(i+2,i+6,i+7,i+3),(i,i+4,i+6,i+2),(i+1,i+3,i+7,i+5)]; s.m+=[k]*6
    def quad(s,p,m): i=len(s.V); s.V+=p; s.F.append((i,i+1,i+2,i+3)); s.m.append(s.mi(m))
    def add(s,V,F,m,T=Matrix()):
        i=len(s.V); s.V+=[tuple(T@Vector(v)) for v in V]; s.F+=[tuple(a+i for a in f) for f in F]; s.m+=[s.mi(m)]*len(F)
    def done(s,n): return mesh(n,s.V,s.F,s.M,False,s.m)
WALL=[('brick1',(.30,.075,.055)),('brick2',(.40,.13,.075)),('brick3',(.22,.06,.07)),('tan',(.46,.30,.19)),('grey',(.20,.22,.30)),('brown',(.20,.095,.07)),('teal',(.09,.19,.23))]
def building(b,side,y0,y1,h,r,X=9.5,D=14):
    """side -1 left / +1 right of the avenue; the front faces the street"""
    S=side; w,rgb=r.choice(WALL); wall=M(w,rgb); trim=M('trim',(.50,.42,.36)); dark=M('winframe',(.05,.045,.07)); lit=[M('lit1',(1,.70,.26),True,45),M('lit2',(1,.50,.16),True,45),M('lit3',(.75,.86,1),True,45)]; off=[M('off1',(.055,.085,.17),idx=46),M('off2',(.085,.13,.24),idx=46)]
    f=lambda d0,d1:(min(S*(X+d0),S*(X+d1)),max(S*(X+d0),S*(X+d1)))
    b.box(*f(0,D),y0,y1,0,h,wall); fl=3.4; n=max(2,int((y1-y0)/2.6)); pitch=(y1-y0)/n
    b.box(*f(-.10,.3),y0,y1,4.0,4.35,trim); b.box(*f(-.55,.4),y0-.05,y1+.05,h-.2,h+.35,trim); b.box(*f(-.32,.4),y0,y1,h-.75,h-.2,wall)
    for q in range(int((y1-y0)/.9)): b.box(*f(-.42,0),y0+.3+q*.9,y0+.5+q*.9,h-.7,h-.2,trim)
    # shop
    sc=r.choice([(.65,.06,.06),(.06,.28,.22),(.08,.14,.45),(.62,.36,.05),(.35,.08,.32)]); aw=M('aw%d'%(int(sc[0]*100)),sc); 
    for q in range(max(1,n//2)):
        ya=y0+.4+q*(y1-y0)/max(1,n//2); yb=ya+(y1-y0)/max(1,n//2)-.8
        b.box(*f(-.06,.1),ya,yb,.5,3.1,dark); b.box(*f(-.10,.1),ya+.12,yb-.12,.62,2.95,r.choice(lit[:2]) if r.random()<.75 else off[0])
        for k in range(1,3): b.box(*f(-.13,0),ya+(yb-ya)*k/3-.04,ya+(yb-ya)*k/3+.04,.5,3.1,dark)
        i=len(b.V); x0,x1=S*(X-.02),S*(X-1.25); b.V+=[(x0,ya-.1,3.75),(x0,yb+.1,3.75),(x1,yb+.1,2.95),(x1,ya-.1,2.95),(x1,ya-.1,2.7),(x1,yb+.1,2.7)]; b.F+=[(i,i+1,i+2,i+3),(i+3,i+2,i+5,i+4)]; b.m+=[b.mi(aw),b.mi(trim)]
    z=5.2; k=0
    while z+2.4<h:
        for q in range(n):
            yc=y0+(q+.5)*pitch; hw=min(.62,pitch*.27); m=r.choice(lit) if r.random()<.36 else r.choice(off)
            b.box(*f(-.07,.1),yc-hw-.10,yc+hw+.10,z-.10,z+1.98,trim); b.box(*f(-.09,.1),yc-hw,yc+hw,z,z+1.86,m); b.box(*f(-.13,0),yc-hw,yc+hw,z+.9,z+.98,dark); b.box(*f(-.2,0),yc-hw-.16,yc+hw+.16,z-.2,z-.08,trim)
            if r.random()<.10: b.box(*f(-.5,0),yc-.35,yc+.35,z,z+.5,M('ac',(.34,.36,.42)))
        z+=fl; k+=1
    if w!='teal' and r.random()<.7 and h>13:           # fire escape
        ir=M('iron',(.035,.035,.055)); yc=y0+(r.randrange(n)+.5)*pitch; z=5.2-.35; hw=1.55; fli=1
        while z+2.4<h:
            b.box(*f(-1.15,0),yc-hw,yc+hw,z,z+.07,ir)
            for zz in(.5,.95): b.box(*f(-1.15,-1.11),yc-hw,yc+hw,z+zz,z+zz+.04,ir); [b.box(*f(-1.15,0),yy,yy+.04,z+zz,z+zz+.04,ir) for yy in(yc-hw,yc+hw)]
            for q in range(8): b.box(*f(-1.15,-1.12),yc-hw+q*2*hw/7-.015,yc-hw+q*2*hw/7+.015,z,z+.95,ir)
            if z+fl+2.4<h:
                for q in range(10): u=q/9; yy=yc+fli*(-1.2+2.4*u); b.box(*f(-.95,-.45),yy-.13,yy+.13,z+.1+u*(fl-.15),z+.15+u*(fl-.15),ir)
                fli=-fli
            z+=fl
    if r.random()<.55:                                 # water tower
        xc=S*(X+4);yc=(y0+y1)/2; wd=M('wood',(.24,.12,.07)); 
        for dx in(-1,1):
            for dy in(-1,1): b.box(xc+dx*1.0-.08,xc+dx*1.0+.08,yc+dy*1.0-.08,yc+dy*1.0+.08,h,h+2.6,M('iron',(.035,.035,.055)))
        b.add(*lathe([(0,0,0),(0,0,3.4)],[1.6,1.5],16),wd,Matrix.Translation((xc,yc,h+2.5))); b.add(*lathe([(0,0,0),(0,0,1.3)],[1.8,.08],16),M('roofc',(.13,.07,.08)),Matrix.Translation((xc,yc,h+5.9)))
def car(b,x,y,yaw,rgb,name,taxi=False):
    T=Matrix.Translation((x,y,0))@Matrix.Rotation(yaw,4,'Z'); body=M(name,rgb); gl=M('glass',(.05,.09,.17),idx=46); tr=M('tyre',(.02,.02,.03)); ch=M('chrome',(.45,.48,.55))
    side=[(-2.35,.42),(-2.4,.80),(-2.25,1.0),(-1.45,1.08),(-.85,1.55),(.55,1.58),(1.15,1.06),(2.15,.95),(2.38,.75),(2.35,.42)]
    n=len(side); V=[]; W=[.86,.92,.90,.88,.68,.68,.88,.88,.86,.84]
    for s in(-1,1): V+=[(s*W[i],p[0],p[1]) for i,p in enumerate(side)]
    F=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]; b.add(V,F,body,T)
    e=.012
    for s in(-1,1):
        for ya,yb,yc,yd in((-1.28,-.32,-.32,-.78),(-.22,.98,.50,-.22)): b.add([(s*(.875+e),ya,1.10),(s*(.875+e),yb,1.10),(s*(.70+e),yc,1.50),(s*(.70+e),yd,1.50)],[(0,1,2,3),(3,2,1,0)],gl,T)
        for yw in(-1.45,1.42): b.add(*lathe([(s*.70,yw,.36),(s*.95,yw,.36)],[.37,.35],18),tr,T); b.add(*lathe([(s*.90,yw,.36),(s*.965,yw,.36)],[.21,.18],12),ch,T)
        b.add(*ball(.11,0,2),M('head',(1,.93,.70),True,45),T@Matrix.Translation((s*.62,2.33,.76))); b.add(*ball(.10,0,2),M('tail',(1,.05,.04),True,45),T@Matrix.Translation((s*.66,-2.38,.82)))
    b.add([(-.72,-1.36,1.12),(.72,-1.36,1.12),(.60,-.92,1.49),(-.60,-.92,1.49)],[(0,1,2,3),(3,2,1,0)],gl,T@Matrix.Translation((0,-.05,.03))); b.add([(-.74,1.10,1.12),(.74,1.10,1.12),(.60,.62,1.52),(-.60,.62,1.52)],[(0,1,2,3),(3,2,1,0)],gl,T@Matrix.Translation((0,.03,.03)))
    q=B(); q.box(-.88,.88,2.25,2.44,.40,.58,ch); q.box(-.88,.88,-2.46,-2.3,.40,.58,ch)
    if taxi: q.box(-.34,.34,-.30,-.02,1.57,1.80,M('taxi',(1,.86,.45),True,45)); [q.box(s*.90-.02,s*.90+.02,-1.9+k*.34,-1.9+k*.34+.17,.80+.08*(k%2),.88+.08*(k%2),M('chk',(.02,.02,.03))) for s in(-1,1) for k in range(11)]
    for f,m in zip(q.F,q.m): pass
    i=len(b.V); b.V+=[tuple(T@Vector(v)) for v in q.V]; b.F+=[tuple(a+i for a in f) for f in q.F]; b.m+=[b.mi(q.M[k]) for k in q.m]
def city(seed=4):
    r=random.Random(seed); b=B(); rd=M('road',(.060,.065,.105),idx=50); sw=M('walk',(.20,.21,.27),idx=51); ln=M('line',(.75,.72,.62),idx=52); yl=M('yline',(.80,.45,.07),idx=52); cb=M('curb',(.30,.31,.37),idx=51)
    b.box(-6.5,6.5,-60,170,-.4,0,rd)
    for s in(-1,1): b.box(min(s*6.5,s*9.6),max(s*6.5,s*9.6),-60,170,-.3,.16,sw); b.box(min(s*6.42,s*6.62),max(s*6.42,s*6.62),-60,170,-.3,.17,cb); [b.box(min(s*6.62,s*9.5),max(s*6.62,s*9.5),y,y+.035,.16,.163,M('joint',(.10,.105,.15),idx=51)) for y in np.arange(-58,120,1.6)]
    for y in np.arange(-58,165,4.2): [b.box(x-.07,x+.07,y,y+2.0,0,.012,ln) for x in(-3.2,3.2)]
    for x in(-.12,.12): b.box(x-.05,x+.05,-60,4.4,0,.012,yl); b.box(x-.05,x+.05,9.4,170,0,.012,yl)
    for k in range(11): b.box(-6.1+k*1.15,-6.1+k*1.15+.62,5.2,8.6,0,.014,ln)
    for x,y in((2.0,-2.2),(-2.6,2.6),(1.2,13)): b.add(*lathe([(x,y,-.01),(x,y,.02)],[.42,.42],20),M('man',(.10,.10,.15),idx=52))
    for s in(-1,1):
        y=-58.0
        while y<165:
            w=r.uniform(8,15); building(b,s,y,y+w,r.choice([14.5,18,21.5,25,28,35,42]) if y>14 or y<-14 else r.choice([18,21.5,25]),r); y+=w+(0 if r.random()<.93 else 3)
    car(b,-5.35,-3.6,0,(.86,.50,.03),'taxiy',True); car(b,5.35,3.0,math.pi,(.86,.50,.03),'taxiy',True); car(b,-5.35,13.5,0,(.10,.22,.42),'carb'); car(b,5.35,-7.5,math.pi,(.40,.05,.06),'carr'); car(b,5.35,17,math.pi,(.30,.32,.38),'carg'); car(b,-3.9,22,.6,(.86,.50,.03),'taxiy',True); car(b,3.0,31,-.9,(.10,.22,.42),'carb'); car(b,-5.35,-13,0,(.30,.32,.38),'carg')
    ir=M('iron',(.035,.035,.055))
    for s,y in((-1,-6),(1,9.5),(-1,24),(1,40),(-1,56)):
        X=s*7.0; b.add(*lathe([(X,y,.1),(X,y,.6),(X,y,8.2),(X-s*.5,y,8.8),(X-s*2.4,y,9.0)],[.16,.09,.07,.055,.05],8),ir); b.box(min(X-s*2.2,X-s*3.0),max(X-s*2.2,X-s*3.0),y-.16,y+.16,8.92,9.06,ir); b.box(min(X-s*2.3,X-s*2.9),max(X-s*2.3,X-s*2.9),y-.12,y+.12,8.88,8.92,M('lamp',(1,.85,.5),True,45))
    hy=M('hyd',(.75,.07,.05)); b.add(*lathe([(7.2,1.0,.16),(7.2,1.0,.3),(7.2,1.0,.75),(7.2,1.0,.92)],[.19,.13,.13,.03],12),hy); b.box(6.98,7.42,.94,1.06,.52,.64,hy)
    b.done('city')
    t=B(); w=M('esb',(.26,.24,.34)); wl=M('esbw',(1,.66,.30),True,45); dk=M('esbd',(.10,.10,.18)); cx,cy=-4,235
    for hw,z0,z1 in((26,0,38),(20,38,80),(15,80,135),(12,135,150),(8,150,160),(4,160,176)): t.box(cx-hw,cx+hw,cy-hw,cy+hw,z0,z1,w); [t.box(cx-hw+q*2*hw/7+hw*.07,cx-hw+q*2*hw/7+hw*.17,cy-hw-.4,cy,z0+3,z1-3,dk) for q in range(7)]
    rr=random.Random(3)
    for hw,z0,z1 in((26,0,38),(20,38,80),(15,80,135)):
        for z in np.arange(z0+4,z1-3,5):
            for q in range(14):
                if rr.random()<.34: x=cx-hw+(q+.5)*2*hw/14; t.box(x-.55,x+.55,cy-hw-.7,cy,z,z+2.2,wl)
    t.add(*lathe([(cx,cy,176),(cx,cy,186),(cx,cy,215)],[2.6,1.4,.25],10),w)
    for q in range(34):
        s=rr.choice((-1,1)); hw=rr.uniform(7,14); x=s*rr.uniform(26,150); y=rr.uniform(185,330); h=rr.uniform(45,130); t.box(x-hw,x+hw,y-hw,y+hw,0,h,M('far%d'%(q%3),[(.13,.11,.24),(.17,.13,.27),(.11,.12,.25)][q%3]))
        for z in np.arange(8,h-4,6):
            for k in range(6):
                if rr.random()<.22: xx=x-hw+(k+.5)*hw/3; t.box(xx-.7,xx+.7,y-hw-.3,y,z,z+2.4,wl)
    t.done('far')
def ship(at=(6,175,150),R=44):
    b=B(); hull=M('hull',(.040,.040,.075),idx=58); pl=M('plate',(.085,.085,.14),idx=59); red=M('sred',(1,.05,.03),True,60); hot=M('shot',(1,.62,.42),True,61); pit=M('spit',(.015,.01,.025),idx=59)
    b.add(*ball(R,0,5),hull)
    look_=Vector((0,-14,1.2))-Vector(at); q=look_.normalized(); Q=q.to_track_quat('Z','Y').to_matrix().to_4x4()
    def ring(a,r,m,n=72): z=R*math.cos(a); b.add(*torus(R*math.sin(a),r,n,10),m,Q@Matrix.Translation((0,0,z)))
    ring(.52,1.6,pl); ring(.60,.5,red); ring(.86,1.1,pl); ring(1.25,1.0,pl); ring(1.32,.35,red); ring(1.57,1.8,pl)
    b.add(*lathe([(0,0,R*.88),(0,0,R*.955)],[R*.45,R*.40],64),pit,Q); b.add(*ball(R*.33,0,4),red,Q@Matrix.Translation((0,0,R*.78))); b.add(*ball(R*.15,0,3),hot,Q@Matrix.Translation((0,0,R*.98))); b.add(*lathe([(0,0,R*1.118),(0,0,R*1.135)],[R*.055,R*.05],24),pit,Q)
    for k in range(18): a=k*math.pi/9; b.add(*lathe([(math.cos(a)*R*.72,math.sin(a)*R*.72,R*.70),(math.cos(a)*R*.97,math.sin(a)*R*.97,R*.30)],[.9,.9],6),pl,Q)
    r=random.Random(8)
    for k in range(22):
        a=r.uniform(0,6.28); q0=r.uniform(.1,.62)*R; L=r.uniform(14,52); x,y=math.cos(a)*q0,math.sin(a)*q0; z=-math.sqrt(R*R-q0*q0); b.add(*lathe([(x,y,z+1),(x+r.uniform(-2,2),y,z-L*.5),(x+r.uniform(-4,4),y,z-L)],[.55,.40,.12],6),pit)
    o=b.done('ship'); o.location=at; 
    for p in o.data.polygons: p.use_smooth=True
    return o
