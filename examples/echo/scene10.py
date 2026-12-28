from kit import *
from timeline import S as TL
from paths import asset
import worlds as wl, film as fm
from scene8 import stage
from scene4 import choir, church, YOU, VAR
from scene2 import CLAP, clapk
from scene9 import tinychurch
from church import church_shell
s=TL[10]; W=s.w; G=s.g
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
# ------------------------------------------------ the concert
@world
def world_concert(R):
    """a modern stage seen from behind the singers: a dark hall, speakers all round"""
    w=World(R); m=Mesh(); m.add([(-12,0,-3),(12,0,-3),(12,0,6),(-12,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-12,-3),(12,-3),(12,6),(-12,6)])*.35,col=(.92,.66,.50),layer=6); bx(m,(0,-.55,-3.05),(24,1.1,.12),hexc('#5d3230'),.0)
    m.add([(-20,-1.1,-30),(20,-1.1,-30),(20,-1.1,-3),(-20,-1.1,-3)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=(.16,.13,.28),layer=FLAT); r=np.random.default_rng(3)
    cols=[hexc(c) for c in ('#5a4a8a','#3f5f8f','#7a4a6a','#4a6a7a','#6a5a4a')]; sk=[(.55,.36,.28),(.72,.50,.38),(.40,.26,.22),(.80,.60,.48)]
    for j in range(8):
        for i in range(25): x=(i-12)*.82+.4*(j%2)+r.normal()*.05; z=-5.2-1.25*j; y=-1.1+.28*j; c=np.array(cols[r.integers(5)])*.75; ico(m,(x,y+.62,z),(.26,.36,.20),c,2,layer=FLAT); ico(m,(x,y+1.10,z+.02),(.125,.155,.14),np.array(sk[r.integers(4)])*.85,2,layer=FLAT); ico(m,(x,y+1.17,z-.03),(.14,.13,.14),(.14,.09,.13),1,layer=FLAT); bx(m,(x,y+.25,z-.05),(.6,.75,.5),(.30,.12,.20),.05,layer=FLAT)
    for sx in(-1,1):
        for k in range(4): z=-5-3.2*k; bx(m,(sx*11.2,3.2+.3*k,z),(.7,1.5,.8),(.16,.14,.22),.05,layer=FLAT); [lat(m,[(0,0),(q,0),(q*.8,.04),(0,.02)],(sx*10.83,3.2+.3*k+y_,z),(.42,.40,.52),20,R=rot((0,0,1),sx*np.pi/2),layer=FLAT) for y_,q in((-.3,.30),(.38,.18))]
    for i in range(6): bx(m,(-7.5+3*i,3.6,-16.5),(1.2,1.0,.4),(.16,.14,.22),.05,layer=FLAT); lat(m,[(0,0),(.36,0),(.30,.05),(0,.02)],(-7.5+3*i,3.6,-16.28),(.42,.40,.52),20,R=rot((1,0,0),np.pi/2),layer=FLAT)
    bx(m,(0,4.,-17),(30,12,.3),(.13,.10,.24),.0,layer=FLAT); [ico(m,(-9+3.6*i,7.4,-4.),.16,(1.,.92,.65),2,emis=2) for i in range(6)]
    w.add(m); w.kw={**DAY,'ambLo':(.26,.22,.44),'ambHi':(.42,.36,.56),'sunC':(.95,.84,.72),'bgA':(.10,.08,.18),'bgB':(.10,.08,.18),'ds':9.,'TR':16.,'TP':(0,6.,-1.),'TC':(1.15,.88,.58)}; w.light=dict(L=(-.3,.8,.35),center=(0,0,-4),size=30); return w
def concert(F,t,T,D):
    w=F.world('concert'); d=Mesh(); q=int(t*4)%2; w.__dict__.setdefault('chs',{}); T0=T-t; sg=W('sing a note')-T0
    ck=(q if t>sg-.2 else 2)
    if ck not in w.chs: c=Mesh(); choir(c,(0,.03,.2),math.pi,1.,{0:(.2,.8),1:(.8,.35),2:(.05,.1)}[ck],15,1,.80,.022); w.chs[ck]=w.add(c)
    for k,o in w.chs.items(): o.vis=k==ck
    if t>sg:
        for i in range(30): x=(i%15-7)*.80; o=V(x,1.6,-.3); g=norm(V(x*.09+.25*math.sin(i*2.4),.32+.3*math.cos(i*1.7),-1)); ph=((t-sg)*.75+i*.29)%1.35; L=9.; dart(d,[o,o+g*L],ph*L-1.1,ph*L,.055) if (t-sg)*.75+i*.29>.2+(i*.29)%1 else None
        for sx in(-1,1):
            for k in range(4): y=((t-sg)*1.1+k*.25)%1; ring(d,(sx*10.7,3.2+.3*k,-5-3.2*k),.4+y*1.5,.05*(1-y),(1,0,0),CY,36)
    e=lerp((-2.6,2.5,5.2),(.6,3.2,8.4),ss(-.3,D,t)); return F.go(w,e,(0,1.55,-3),56,[(d,False)])
# ------------------------------------------------ the globe
def sph(lon,lat_,r): a,b_=np.radians(lon),np.radians(lat_); return np.stack([r*np.cos(b_)*np.sin(a),r*np.sin(b_),r*np.cos(b_)*np.cos(a)],-1)
def shp(path):
    import struct; b=open(path,'rb').read(); p=100; out=[]
    while p<len(b):
        _,L=struct.unpack('>2i',b[p:p+8]); q=p+8; ty=struct.unpack('<i',b[q:q+4])[0]
        if ty==5: np_,nt=struct.unpack('<2i',b[q+36:q+44]); pr=list(struct.unpack(f'<{np_}i',b[q+44:q+44+4*np_]))+[nt]; P=np.frombuffer(b,'<f8',2*nt,q+44+4*np_).reshape(-1,2); out+=[P[i:j] for i,j in zip(pr[:-1],pr[1:])]
        p+=8+2*L
    return out
RG=5.; SFO=(-122.2,37.4); IST=(28.98,41.0)
@world
def world_globe(R):
    w=World(R); m=Mesh(); lat(m,[(RG*.985*math.cos(t),RG*.985*math.sin(t)) for t in np.linspace(-np.pi/2,np.pi/2,90)],(0,0,0),hexc('#2f7fb8'),140,angle=80,layer=FLAT)
    land=unary_union([Polygon(p).buffer(0) for p in shp(asset('land.shp')) if len(p)>8]).buffer(.35).simplify(.35); C1=np.array(hexc('#8cc665')); C2=np.array(hexc('#e8c06a')); C3=np.array((.96,.97,1.)); st=6; o=newid(); V_=[];F_=[];K=[];n=0
    for x in range(-180,180,st):
        for y in range(-60,84,st):
            c=land.intersection(sbox(x-.02,y-.02,x+st+.02,y+st+.02))
            for g in (getattr(c,'geoms',[c])):
                if g.geom_type!='Polygon' or g.area<.05: continue
                g=shapely.segmentize(g,2.); v,f=trimesh.creation.triangulate_polygon(g,engine='earcut'); a=trimesh.Trimesh(np.c_[v,0*v[:,0]],f,process=False); a=a.subdivide().subdivide() if g.area>8 else a.subdivide(); q=a.vertices[:,:2]; V_.append(q); F_.append(a.faces+n); n+=len(q); la=np.abs(q[:,1:2]); nz=.5+.5*np.sin(q[:,:1]*.21+1)*np.cos(q[:,1:2]*.3); k=C1*(1-nz*.35)+C2*nz*.35; dr=np.clip(1-np.abs(la-23)/11,0,1)*np.clip((q[:,:1]+20)/12,0,1)*np.clip((60-q[:,:1])/12,0,1); k=k*(1-dr)+C2*dr; sn=np.clip((q[:,1:2]-62)/8,0,1); gr=((q[:,:1]>-60)&(q[:,:1]<-18)&(q[:,1:2]>59)); sn=np.where(gr,1.,sn*.8); K.append(k*(1-sn)+C3*sn)
    Q=np.concatenate(V_); P=sph(Q[:,0],Q[:,1],RG*1.012); F_=np.concatenate(F_); nn=np.cross(P[F_[:,1]]-P[F_[:,0]],P[F_[:,2]]-P[F_[:,0]]); fl_=(nn*P[F_[:,0]]).sum(1)<0; F_[fl_]=F_[fl_][:,::-1]; m.add(P,F_,n=P/np.linalg.norm(P,axis=1)[:,None],uv=np.zeros((len(P),2)),col=np.concatenate(K),oid=o,layer=FLAT); w.add(m)
    st_=Mesh(); r=np.random.default_rng(2); [ico(st_,norm(r.normal(size=3))*r.uniform(60,90),r.uniform(.08,.26),(.8,.88,1.) if i%3 else (1.,.86,.6),1,emis=2) for i in range(420)]; w.add(st_)
    w.kw=dict(DAY,ambLo=(.34,.36,.62),ambHi=(.52,.56,.78),sunC=(1.05,1.,.90),bgA=(.06,.06,.17),bgB=(.03,.03,.10),ds=9.,TR=0.); return w
def frame_at(ll): 
    u=sph(ll[0],ll[1],1.); e=norm(np.cross((0,1,0),u)); n=np.cross(u,e); return u,np.c_[e,u,-n]
def globe(F,t,T,D):
    """one note leaves the stage in California and lands in Istanbul"""
    w=F.world('globe'); d=Mesh(); m=Mesh(); T0=T-t; k=W('almost seven')-T0; ua,Ra=frame_at(SFO); ub,Rb=frame_at(IST); om=math.acos(ua@ub); mid=norm(ua+ub); sd=norm(np.cross(ub,ua)); 
    def gc(x): return (math.sin((1-x)*om)*ua+math.sin(x*om)*ub)/math.sin(om)
    q=Mesh(); tinychurch(q,(0,0,0),1.25,.5+.5*math.sin(t*5)); m.merge(q,mat(ub*RG*1.01,Rb)); q=Mesh(); lat(q,[(0,0),(.55,0),(.55,.12),(0,.12)],(0,0,0),hexc('#7a3f2c'),30,layer=FLAT); [ (ico(q,(-.42+.06*i,.30,.05*math.sin(i)),(.045,.07,.045),hexc('#d8402f') if i%2 else hexc('#ffc93c'),1,layer=FLAT),ico(q,(-.42+.06*i,.42,.05*math.sin(i)),.034,hexc('#c98f6a'),1,layer=FLAT)) for i in range(15)]; m.merge(q,mat(ua*RG*1.01,Ra))
    u=ss(.1,k+1.4,t); X=np.linspace(0,1,70); P=np.array([gc(x)*(RG*1.03+1.35*math.sin(np.pi*x)) for x in X]); 
    for i in range(int(48*u)): a=i/48.; j=int(a*69); dart(d,P[j:j+2] if False else [P[int(a*69)],P[min(69,int(a*69)+1)]],0,9,.045,(.95,.98,1.))
    L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); [dart(d,P+sd*.05*(i-1),((t*4.6+i*2.9)%(L+1))-1.2,min((t*4.6+i*2.9)%(L+1),L*u),.10) for i in range(3)]
    ey=norm(mid+sd*.0+V(0,-.42,0)+sd*lerp(.18,-.02,t/D))*15.5; Rv=face_cam(V(0,0,0),ey)
    if t>k: z=back((t-k)/.3); d2=Mesh(); addtext(d2,'almost 7,000 miles',(0,0,0),.72*z,Yl,depth=.10); d.merge(d2,mat(mid*(RG+2.15)+norm(ey)*1.2,Rv))
    w.light=dict(L=tuple(norm(norm(ey)*.8+V(-.3,.8,.0)+sd*.5)),center=(0,0,0),size=16); return F.go(w,ey,mid*2.0,42,[(m,True),(d,False)])
def answers(F,t,T,D):
    """the church answers"""
    w=F.world('istanbul'); d=Mesh(); 
    for i in range(5): u=(t+.1-i*.42); [ring(d,(0,24+u*2.5,0),11+u*13,.42*max(0,1-u/2.4),(0,1,0),CY,80)] if 0<u<2.4 else None
    for i in range(26): a=i*2.399; g=norm(V(math.cos(a),.25+.6*((i*.618)%1),math.sin(a))); ph=(t*.8+i*.23)%1; dart(d,[g*V(11,8,11)+V(0,24,0),g*46+V(0,24,0)],ph*36-7,ph*36,.30)
    e=lerp((-48,15,84),(-38,20,76),t/D); return F.go(w,e,(0,20,0),46,[(d,False)])
# ------------------------------------------------ back in the cave
def eyes(F,t,T,D): 
    """only the eyes, as in the opening"""
    return fm.A(F,min(4.62+t*.98,10.2),0)
def called(F,t,T,D): return fm.B1(F,t,T)
def back2(F,t,T,D):
    im=fm.B2(F,min(t,2.72),T); k=ss(2.3,3.1,t); return fm.fade(im,1-k)
def opening(F,t,T,D):
    """the call and its three echoes, exactly as the video opened"""
    import scene1; u=17.3+t
    if u>21.88: return fm.black(F)
    q=scene1.old(u)
    for a,b_,f in fm.SHOTS:
        if a<=q<b_: return fm.fade(f(F,q-a,q),1-ss(20.9,21.8,u))
    return fm.black(F)
def dark(F,t,T,D): return fm.black(F)
def contours(F,key,fn,vals,make):
    """slices of a surface, as little tubes, kept once"""
    w=F.world(key); 
    if not hasattr(w,'ctr'):
        tm=make(w); w.ctr=[]
        for o,n in vals:
            s_=trimesh.intersections.mesh_plane(tm,n,o); L=[]
            if len(s_):
                p=trimesh.load_path(s_); L=[np.array(q) for q in p.discrete if len(q)>5]
            w.ctr.append((np.array(o),L))
    return w.ctr
def tubes(m,L,r,col,step=.45):
    for q in L:
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        if l[-1]<1.: continue
        n=max(6,int(l[-1]/step)); x=np.linspace(0,l[-1],n); P=np.stack([np.interp(x,l,q[:,k]) for k in range(3)],1); a,F_,N=tube(P,r,4); m.add(a,F_,N,col=col,emis=1)
CX=[(V(x,2,0),V(1,0,0)) for x in np.arange(-7.5,33.6,1.1)]
def hallctr(F): return contours(F,'hall',None,CX,lambda w:w.tm)
DK=dict(sun=False,ambLo=(.030,.045,.10),ambHi=(.05,.08,.16),haze=(.02,.04,.09),bgA=(.01,.015,.04),bgB=(.01,.015,.04))
def draw1(F,t,T,D):
    """the echo sweeps down the rock and leaves the shape of the cave behind it"""
    w=F.world('hall'); w.sec.vis=False; C=hallctr(F); d=Mesh(); X=3+t*9.5; q=two(t)
    for o,L in C:
        g=X-o[0]
        if g>0 and o[0]>-3: k=.55+.45*math.exp(-g*.22); tubes(d,L,(.022+.0028*max(0,o[0]))*(1+1.2*math.exp(-g*.5)),np.array(CY)*k)
    hp=F.pmesh((2,.05,0),math.pi/2,**{**fm.CUP,'torch':None,'head_kw':dict(mouth=.2,wide=.9)}) if False else F.pmesh((2,.05,0),math.pi/2,wr=((-.155,1.44,.26),(.155,1.44,.26)),hands=(((.35,.85,.35),(.9,0,.3)),((-.35,.85,.35),(-.9,0,.3))),curl=(.3,.3),elb=((-1,-.7,.1),(1,-.7,.1)),head_kw=dict(mouth=.3,wide=.9)); e=lerp((-1.6,2.3,2.0),(-.5,2.4,1.7),t/D); return F.go(w,e,(13,2.6,-.6),56,[(hp,True),(d,False)],TP=(min(X,30),2.6,.0),TR=9.,TC=CYL,**DK)
def draw2(F,t,T,D):
    """fly with it: how far, how big, what it is made of"""
    w=F.world('hall'); w.sec.vis=False; C=hallctr(F); d=Mesh(); st=Mesh(); T0=T-t; a,b_,c=W('how far')-T0,W('how big')-T0,W('what it was')-T0
    x=np.interp(t,[0,a,b_,c,D],[7,11,17,24.5,27.6]); X=x+7+2*math.sin(t*1.3)
    for o,L in C:
        g=X-o[0]
        if g>-14 and o[0]>x-1: k=.55+.45*math.exp(-abs(g)*.25); tubes(d,L,(.018+.0035*min(12,max(0,o[0]-x)))*(1+1.2*math.exp(-abs(g)*.5)),np.array(CY)*k)
    ph=(t*26)%52; s0=ph if ph<26 else 52-ph
    for i in range(5): o=V(0,math.sin(i*1.257),math.cos(i*1.257))*.5; dart(d,[V(5,1.8,0)+o*.4,V(33,2.8,-.5)+o],s0-3.,s0,.08)
    if a-.1<t<b_: r_=Mesh(); ruler(r_,0,27,0,0,h=.5,n=55,big=9,upto=ss(a-.1,a+.8,t)); st.merge(r_,mat((6,.25,-1.0),rot((1,0,0),-1.2)))
    e=V(x,2.2+.4*ss(b_-.3,b_+.8,t),.9); return F.go(w,e,V(x+9,2.4+.9*ss(b_-.3,b_+.8,t)-.6*ss(c-.3,c+.5,t),-.5),56,[(d,False),(st,True)],TP=(float(min(X,30.5)),2.6,-.2),TR=9.5,TC=lerp(CYL,V(.9,1.1,1.15),ss(c-.3,c+.6,t)),**{**DK,'ambLo':lerp(DK['ambLo'],(.12,.2,.34),ss(c-.3,c+.6,t)),'ambHi':lerp(DK['ambHi'],(.24,.40,.54),ss(c-.3,c+.6,t))})
def listen(F,t,T,D):
    """a hand to the ear, and at last a smile"""
    w=F.world('hall'); w.sec.vis=False; q=two(t); C=hallctr(F); d=Mesh(); [tubes(d,L,.020,np.array(CY)*.42) for o,L in C if 4<o[0]<16]; T0=T-t; k=W('learn how')-T0; sm_=ss(k-.8,k+.2,q); m=F.pmesh((6,.05,0),.15,wr=((-.27,.86,.16),(.215,1.475,.055)),hands=(((-.1,-1,.15),(1,0,.1)),((-.30,.95,.02),(-.35,-.1,1.))),curl=(.3,.35),elb=((-1,-.9,-.2),(1,-.6,.0)),hd=(-.22,-.05),head_kw=dict(look=-.4*(1-sm_),wide=.45,smile=float(np.round(sm_,1)),blink=max(0,1-abs(q-1.3)/.09,1-abs(q-k-1.0)/.12)))
    for i in range(6): ph=(t*.7+i*.21)%1; a=(i-2.5)*.35; o=V(6.17,1.62,.02); g=norm(V(1.,.42*math.sin(a),.12+.10*math.cos(i*2))); dart(d,[o+g*2.6,o+g*.14],ph*2.6-.5,min(ph*2.6,2.4),.018)
    e=lerp((6.25,1.70,2.0),(6.12,1.66,1.35),eo(t/D)); return F.go(w,e,(6.05,1.56,0),38,[(m,True),(d,False)],sun=False,TP=(7.6,2.1,1.5),TR=5.5,TC=(.85,1.12,1.22),ds=2.8,mott=1.8,ambLo=(.10,.17,.34),ambHi=(.22,.38,.56))
# ------------------------------------------------ the bedroom
@world
def world_bedroom(R):
    w=World(R); m=Mesh(); m.add([(-3.4,0,-2.6),(3.4,0,-2.6),(3.4,0,4),(-3.4,0,4)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-3.4,-2.6),(3.4,-2.6),(3.4,4),(-3.4,4)])*.4,col=(.86,.64,.52),layer=6)
    wall=hexc('#3f7f8f'); P,F,U=grid(lambda u,v:(-3.4+6.8*u,3.2*v,-2.6+0*u),1,1); m.add(P,F,n=np.tile([0,0,1.],(4,1)),uv=U,col=wall)
    for sx in(-1,1): P,F,U=grid(lambda u,v:(sx*3.4+0*u,3.2*v,-2.6+6.6*u),1,1); m.add(P,F,n=np.tile([-sx*1.,0,0],(4,1)),uv=U,col=np.array(wall)*.92)
    bx(m,(0,.10,-2.56),(6.8,.20,.06),(1,.95,.84),.0); fr=hexc('#fff0d2')
    bx(m,(.55,1.85,-2.58),(1.5,1.5,.06),hexc('#223064'),.0,layer=FLAT); [bx(m,q[0],q[1],fr,.01) for q in (((.55,1.07,-2.50),(1.72,.10,.16)),((.55,2.63,-2.52),(1.66,.10,.10)),((-.22,1.85,-2.52),(.10,1.6,.10)),((1.32,1.85,-2.52),(.10,1.6,.10)),((.55,1.85,-2.53),(.05,1.5,.05)),((.55,1.95,-2.53),(1.5,.05,.05)))]; ico(m,(.95,2.25,-2.53),(.15,.15,.02),(1.,.95,.75),3,emis=2); [ico(m,(x,y,-2.545),(.014,.014,.01),(1,1,.9),1,emis=2) for x,y in((.0,2.4),(.2,2.05),(.35,2.3),(.75,1.6),(1.1,1.75),(.1,1.55),(1.2,2.45))]
    for sx in(-1,1): P,F,U=grid(lambda u,v:(.55+sx*(.92+.42*u),.75+2.1*v,-2.42+.05*np.sin(u*20)),22,1); m.add(P,F,col=hexc('#d8402f'),angle=80,layer=FLAT)
    cyl(m,(-.95,2.86,-2.42),(2.05,2.86,-2.42),.025,.025,hexc('#c9a24a'),8)
    bx(m,(-2.1,.28,-.9),(1.7,.32,3.0),hexc('#8a4a34'),.03); bx(m,(-2.1,.55,-.9),(1.6,.28,2.9),(1.,.96,.88),.10,layer=FLAT); bx(m,(-2.1,.63,-.35),(1.66,.24,1.85),hexc('#ffb52e'),.10,layer=FLAT); bx(m,(-2.1,.78,-1.95),(1.1,.20,.5),(1.,.98,.95),.09,layer=FLAT); bx(m,(-2.1,.75,-2.42),(1.8,1.2,.10),hexc('#7a3f2c'),.04)
    bx(m,(2.55,.42,-2.15),(1.3,.84,.7),hexc('#8a4a34'),.02); [bx(m,(2.55,y,-1.79),(1.15,.32,.03),hexc('#a85f3e'),.02) for y in(.24,.62)]; [ico(m,(2.55,y,-1.76),.03,hexc('#ffc93c'),1) for y in(.24,.62)]; cyl(m,(2.3,.84,-2.15),(2.3,1.12,-2.15),.03,.02,hexc('#c9a24a'),10); lat(m,[(.20,1.10),(.12,1.36)],(2.3,0,-2.15),(1.,.90,.62),24,emis=2); [bx(m,(2.72+.05*i,.98,-2.15),(.04,.28-.03*(i%3),.2),[hexc('#d8402f'),hexc('#2f8f8a'),hexc('#ffc93c'),hexc('#7a5cc8')][i%4],.0,layer=FLAT) for i in range(6)]
    for x,y,c,k in ((-2.75,2.15,'#e8697d',0),(-1.55,2.2,'#ffc93c',1)): bx(m,(x,y,-2.57),(.85,1.1,.03),hexc(c),.01,layer=FLAT); (ring(m,(x,y,-2.54),.26,.035,(0,0,1),(1,.96,.86),36),ring(m,(x,y,-2.54),.13,.03,(0,0,1),(1,.96,.86),30)) if k==0 else [bx(m,(x-.24+.12*i,y,-2.54),(.06,.2+.5*abs(math.sin(i*1.3+.6)),.02),hexc('#5d3230'),.0,layer=FLAT) for i in range(5)]
    lat(m,[(0,0),(1.3,0),(1.3,.03),(0,.03)],(.5,.0,.4),hexc('#e8d3a6'),44,layer=FLAT); ring(m,(.5,.03,.4),1.1,.03,(0,1,0),hexc('#d8402f'),44)
    from scene7 import guitar; guitar(m,(1.62,.72,-2.36),rot((1,0,0),-.12)@rot((0,0,1),1.57)); w.add(m)
    w.kw={**DAY,'ambLo':(.26,.26,.50),'ambHi':(.42,.42,.62),'sunC':(.62,.62,.78),'ds':5.,'bgA':(.2,.2,.3),'bgB':(.2,.2,.3),'TR':5.5,'TP':(2.0,1.7,-1.5),'TC':(1.45,1.08,.62)}; w.light=dict(L=(.30,.75,.55),center=(0,1,0),size=13); return w
def bedroom(F,t,T,D):
    """walking in; then the hands come up and wait"""
    w=F.world('bedroom'); q=two(t); T0=T-t; k=W('clap your')-T0; g=G(1,'clap')-T0; u=ss(0,k-.2,t); up=ss(k-.35,k+.25,q); st=q*6.*(u<1); z=lerp(2.6,.55,u).item(); f=lambda p:(max(0,math.sin(p))*.09*(u<.99),.20*math.cos(p)*(u<.99)); (l1,z1),(l2,z2)=f(st),f(st+math.pi); wr0=((-.28,.90,.12-.08*math.sin(st)),(.28,.90,.12+.08*math.sin(st))); c=CLAP(0.); wr=tuple(tuple(lerp(a,b_,up)) for a,b_ in zip(wr0,c['wr'])); hs=tuple((lerp((0,-1,.2),h[0],up),lerp((-1. if i else 1.,0,0),h[1],up)) for i,h in enumerate(c['hands'])); m=H((.5,.03,z),math.pi,**YOU,wr=wr,hands=hs,curl=.2,elb=((-1,-.6,.0),(1,-.6,.0)),feet=((-.11,l1,-z1),(.11,l2,-z2)),hd=(round(.35*math.sin(q*1.4)*(1-up),1),round(-.12*up,1)))
    e=lerp((1.9,1.9,5.6),(1.35,1.85,3.3),ss(0,D*.75,t)); return F.go(w,e,lerp((.3,1.25,0),(.42,1.38,0),u),44,[(m,True)])
def hands(F,t,T,D):
    """close on the hands: held, held, then black exactly on the clap"""
    w=F.world('bedroom'); q=two(t); T0=T-t; g=G(1,'clap')-T0; 
    if t>=g: return fm.black(F)
    k=max(0,1-(g-t)/.11)**1.5; m=H((.5,.03,.55),.12,**YOU,**CLAP(float(k)),hd=(0,.12),wide=.4,smile=.5,blink=1. if .5<q<.62 else 0.); e=lerp((.95,1.55,2.35),(.72,1.45,1.95),ss(0,g,t)); return F.go(w,e,(.50,1.33,.6),36,[(m,True)],ds=2.6)
NC=[(V(0,2,z),V(0,0,1)) for z in np.arange(-24,21,2.0)]+[(V(0,y,0),V(0,1,0)) for y in np.arange(2,30,2.4)]
def tail(F,t,T,D):
    """the clap keeps ringing: the church drawn in light, going out over eleven seconds"""
    u=T-G(1,'clap')
    if u<0: return fm.black(F)
    if not hasattr(F,'tw'):
        w=World(F.R); w.kw=dict(DAY,bgA=(0,0,0),bgB=(0,0,0),ambLo=(.2,.2,.3),ambHi=(.4,.4,.5),fade=200.,mott=0.,vig=0.); w.light=dict(L=(0,1,0),center=(0,10,0),size=60); F.tw=w; p,f=church_shell(); tm=trimesh.Trimesh(p,f,process=True); F.tl=[]
        for o,n in NC: s_=trimesh.intersections.mesh_plane(tm,n,o); F.tl.append((np.array(o),n[1]>.5,[np.array(q) for q in trimesh.load_path(s_).discrete if len(q)>5]))
    k=math.exp(-2.7*u/11.)*(1-ss(9.6,11.2,u)); d=Mesh(); R0=u*26.; 
    if k<.012: return fm.black(F)
    for o,hz,L in F.tl:
        ds=np.hypot(o[2]-3,(o[1]-1.5) if hz else 0); 
        if ds>R0: continue
        b_=k*(.35+.65*math.exp(-max(0,R0-ds)*.03)); tubes(d,L,.075 if not hz else .055,np.array(CY)*b_*(.8 if hz else 1.),1.1)
    for i in range(3): r_=(u*7-i*3.); ring(d,(0,1.5+r_*.35,3),r_,.05,(0,1,0),np.array(CY)*k*.8,70) if 0<r_<30 else None
    pp=F.world('church').__dict__.get('pv'); 
    if pp is None: from scene4 import paths; pp=paths(F.world('church'),'pv',V(0,1.8,-.5),230,10,8)
    rays(d,pp[:150],u*15.,2.4,.075,np.array(CY)*max(k,.0),None,jit=5.); return F.go(F.tw,(-2.4+.12*u,2.4,16.5-.12*u),(0,9.0,-3),64,[(d,False)],sun=False)
KK=' '.join(s.key)
SH=[(0,concert),(W('and a building')-.1,globe),(W('will answer')-.1,answers),(W('So go back')-.1,eyes),(G(0),opening),(W('There was never')-.15,draw1),(W('telling you')-.1,draw2),(W('It just took')-.1,listen),(W('So the next')-.1,bedroom),(W('and hear what')-.1,hands),(G(1,'clap'),tail)]
REEL=Reel(10,SH,[(W('in California')-.2,min(W('in California')+2.4,W('and a building')-.2),'Stanford, California','fifteen singers on a stage')],notes=[(G(1,'clap')+2.5,G(1,'clap')+9.,'Music: Close Quarters')])
