from scene import *
from skimage.measure import marching_cubes
SK=hexc('#b5714a'); SKD=hexc('#8a4e30'); HAIR=hexc('#2c1a22'); HIDE=hexc('#d9a066'); HIDE2=hexc('#8f5236'); FUR=hexc('#f0ddba'); RED=hexc('#c8432b'); BONE=hexc('#fbf0d8')
def sm(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def E_(P,c,r): r=np.array(r,float); q=(P-np.array(c))/r; l=np.linalg.norm(q,axis=1); g=np.linalg.norm(q/r,axis=1)+1e-9; return l*(l-1)/g
def C_(P,a,b,ra,rb): a=np.array(a,float);b=np.array(b,float); d=b-a; t=np.clip(((P-a)@d)/(d@d),0,1); return np.linalg.norm(P-(a+t[:,None]*d),axis=1)-(ra+(rb-ra)*t)
def B_(P,c,h,r): q=np.abs(P-np.array(c))-np.array(h)+r; return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-r
def march(fn,lo,hi,h,B=6):
    """only works out the fine grid in blocks that the surface can pass through"""
    lo,hi=np.array(lo,float),np.array(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1; nb=-(-n//B); ax=[lo[i]+h*(np.arange(nb[i])*B+(B-1)/2) for i in range(3)]; C=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3); dc=fn(C); near=np.abs(dc)<h*B*.866*1.9+.012
    v=np.repeat(np.repeat(np.repeat(np.where(dc>0,1.,-1.).reshape(nb),B,0),B,1),B,2); ij=np.argwhere(near.reshape(nb)); o=np.stack(np.meshgrid(*[np.arange(B)]*3,indexing='ij'),-1).reshape(1,-1,3); G=(ij[:,None,:]*B+o).reshape(-1,3); G=G[(G<n).all(1)]; v[G[:,0],G[:,1],G[:,2]]=fn(lo+h*G); v=v[:n[0],:n[1],:n[2]]
    p,f,_,_=marching_cubes(v,0.,spacing=(h,)*3); t=trimesh.Trimesh(p+lo,f[:,::-1],process=True); trimesh.smoothing.filter_taubin(t,iterations=8); return t
FB=[(.036,.050,.078),(.012,.056,.088),(-.012,.053,.080),(-.035,.043,.060)]
def handsdf(P,curl=.25,spread=.12):
    d=B_(P,(0,0,0),(.045,.054,.017),.016); d=sm(d,C_(P,(.02,-.04,.008),(.040,.0,.010),.022,.018),.014); d=sm(d,C_(P,(0,-.05,0),(0,-.115,0),.028,.026),.02)
    for i,(x,y,L) in enumerate(FB):
        a=np.array((x,y-.01,0)); sp=(1.5-i)*spread; 
        for s,(l,r0,r1) in enumerate(((.45,.0125,.0115),(.30,.0115,.0108),(.25,.0108,.0092))):
            c=curl*(s+.4); dr=np.array((np.sin(sp)*np.cos(c),np.cos(sp)*np.cos(c),np.sin(c))); e=a+dr*L*l*1.12; d=sm(d,C_(P,a,e,r0,r1),.004 if s else .007); a=e
    a=(.034,-.018,.012); e=(.066,.014,.022); d=sm(d,C_(P,a,e,.018,.0135),.012); d=sm(d,C_(P,e,(.080,.050,.026),.0135,.0105),.004); return d
_h={}
def handmesh(curl=.25,spread=.12,h=.0035):
    k=(round(curl,2),round(spread,2),h)
    if k in _h: return _h[k]
    m=Mesh(); m.tm(march(lambda P:handsdf(P,curl,spread),(-.075,-.14,-.05),(.115,.17,.09),h),col=SK,angle=60,layer=-2)
    nid=newid()
    for i,(x,y,L) in enumerate(FB):
        a=np.array((x,y-.01,0)); sp=(1.5-i)*spread
        for s,l in enumerate((.45,.30,.25)): c=curl*(s+.4); dr=np.array((np.sin(sp)*np.cos(c),np.cos(sp)*np.cos(c),np.sin(c))); e=a+dr*L*l*1.12; a0,a=a,e
        s=trimesh.creation.icosphere(2); s.apply_scale((.0075,.0105,.0035)); nr=np.array((0,np.sin(c),-np.cos(c))); X=np.cross(dr,nr); s.apply_transform(mat(a-dr*.001+nr*.0085,np.c_[X/np.linalg.norm(X),dr,-nr])); m.tm(s,col=hexc('#e8b48c'),angle=60,oid=nid+i*.0)
    s=trimesh.creation.icosphere(2); s.apply_scale((.008,.011,.004)); s.apply_translation((.0805,.050,.0165)); m.tm(s,col=hexc('#e8b48c'),angle=60)
    _h[k]=m; return m
def loft(path,rx,rz,side,seg=20,cap=True):
    path=np.asarray(path,float); n=len(path); rx=np.broadcast_to(rx,(n,)); rz=np.broadcast_to(rz,(n,)); t=np.gradient(path,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; th=np.linspace(0,2*np.pi,seg,endpoint=False); P=[];F=[]
    for i in range(n):
        x=np.asarray(side,float)-t[i]*(np.dot(side,t[i])); x/=np.linalg.norm(x); z=np.cross(x,t[i]); P.append(path[i]+np.cos(th)[:,None]*x*rx[i]+np.sin(th)[:,None]*z*rz[i])
    j=np.arange(seg);k=(j+1)%seg
    for i in range(n-1): b_=i*seg; F+= [np.c_[b_+j,b_+seg+j,b_+k],np.c_[b_+k,b_+seg+j,b_+seg+k]]
    P=np.concatenate(P); F=np.concatenate(F)
    if cap: P=np.r_[P,[path[0],path[-1]]]; c=n*seg; F=np.r_[F,np.c_[j,k,np.full(seg,c)],np.c_[k+(n-1)*seg,j+(n-1)*seg,np.full(seg,c+1)]]
    return P,F
def curve(pts,n=14):
    pts=np.asarray(pts,float); m=len(pts); P=np.r_[[2*pts[0]-pts[1]],pts,[2*pts[-1]-pts[-2]]]; out=[]
    for i in range(1,m):
        a,b_,c,e=P[i-1:i+3]; t=np.linspace(0,1,max(3,n//(m-1)),endpoint=False)[:,None]; out.append(.5*((2*b_)+(-a+c)*t+(2*a-5*b_+4*c-e)*t**2+(-a+3*b_-3*c+e)*t**3))
    return np.r_[np.concatenate(out),[pts[-1]]]
IDS={k:newid() for k in ('skin','skin2','hide','hide2','fur','hair','belt','boot','leg','eye','iris','brow','mouth','band','cuff','paint','lid')}
_head={}
def head(look=0.,mouth=0.,wide=.0,blink=0.):
    k=(round(look,2),round(mouth,2),round(wide,2),round(blink,2))
    if k in _head: return _head[k]
    m=Mesh()
    def f(P):
        P=P*[1,1,1]; Q=P.copy(); Q[:,0]=np.abs(Q[:,0])
        d=E_(P,(0,.035,-.008),(.080,.100,.095)); d=sm(d,E_(P,(0,-.055-.012*mouth,.022),(.056,.058,.062)),.035); d=sm(d,E_(Q,(.040,-.020,.055),(.030,.032,.030)),.02)
        d=sm(d,C_(Q,(0,.040,.086),(.045,.044,.070),.011,.010),.014); d=sm(d,C_(P,(0,.030,.090),(0,-.016,.116),.009,.015),.010); d=sm(d,E_(Q,(.013,-.020,.100),(.011,.009,.011)),.006)
        d=sm(d,E_(Q,(.084,.005,-.008),(.014,.028,.018)),.006); d=sm(d,C_(P,(0,-.06,-.02),(0,-.17,-.035),.043,.046),.02)
        d=np.maximum(d,-(E_(Q,(.032,.013,.100),(.021,.015+.004*wide,.020)))) if False else d
        return d
    m.tm(march(f,(-.12,-.17,-.13),(.12,.15,.15),.0052),col=SK,angle=60,oid=IDS['skin'])
    for s in (-1,1):
        w=.0125+.0055*wide; e=trimesh.creation.icosphere(3); e.apply_scale((.0195,w*(1-.9*blink),.0125)); e.apply_translation((s*.034,.012,.0785)); m.tm(e,col=(1.,.98,.93),angle=70,oid=IDS['eye'])
        e=trimesh.creation.icosphere(2); r=.0085; e.apply_scale((r,r*(1-.9*blink),.004)); e.apply_translation((s*.034+.007*look,.012,.0898-.03*abs(.007*look))); m.tm(e,col=hexc('#2a1712'),angle=70,oid=IDS['iris'])
        e=trimesh.creation.icosphere(1); e.apply_scale(.0022); e.apply_translation((s*.034+.007*look+.003,.0155,.0935)); m.tm(e,col=(1,1,1),emis=2,oid=IDS['iris'])
        a=np.linspace(0,np.pi,9); p=np.c_[s*.034+.0205*np.cos(a),.012+(w+.001)*np.sin(a)*(1-.9*blink),.0815+.0075*np.sin(a)]; P,F,N=tube(p,.0034,6); m.add(P,F,N,col=SKD,oid=IDS['lid'])
        y=.044+.013*wide; P,F=loft(curve([(s*.012,y-.002,.098),(s*.032,y+.008,.092),(s*.058,y,.070)],8),[.0055]*8+[.003],[.004]*9,(0,1,0),8); m.add(P,F,col=HAIR,oid=IDS['brow'],angle=60)
        for q in range(2): # ochre paint stripes
            p=curve([(s*.026,-.012-.013*q,.0905-.004*q),(s*.044,-.014-.013*q,.0865-.004*q),(s*.058,-.012-.013*q,.075-.004*q)],8); P,F=loft(p,[.0036]*len(p),[.0024]*len(p),(0,1,0),6); m.add(P,F,col=RED,oid=IDS['paint'],angle=60)
    mw=.022-.006*mouth; e=trimesh.creation.icosphere(2); e.apply_scale((mw,.0028+.013*mouth,.010)); e.apply_translation((0,-.052-.006*mouth,.0785)); m.tm(e,col=hexc('#4a1a1c'),angle=70,oid=IDS['mouth'])
    a=np.linspace(0,2*np.pi,17); p=np.c_[mw*1.12*np.cos(a),-.052-.006*mouth+(.0040+.0135*mouth)*np.sin(a),.0845-.010*np.abs(np.cos(a))]; P,F,N=tube(p,.0042,6); m.add(P,F,N,col=hexc('#8c4032'),oid=IDS['skin2'])
    # hair
    def hr(P): 
        d=E_(P,(0,.050,-.022),(.091,.104,.098)); d=np.maximum(d,(P[:,2]-.040)-(P[:,1]-.070)*1.4); d=np.maximum(d,-(P[:,1]+.03+.5*(P[:,2]+.05)-.0)) ; return d
    m.tm(march(hr,(-.12,-.08,-.15),(.12,.18,.12),.006),col=HAIR,angle=50,oid=IDS['hair'],gloss=.6)
    r=np.random.default_rng(3)
    for i in range(22): # locks
        a=np.pi*(.02+.96*i/21); x0=np.array((.082*np.cos(a),.03+.03*r.random(),-.03-.085*np.sin(a))); L=r.uniform(.10,.19)
        p=curve([x0,x0+[.012*np.cos(a),-.4*L,-.010*np.sin(a)],x0+[.010*np.cos(a)+r.normal()*.01,-L,.004]],10); P,F,N=tube(p,np.linspace(.015,.003,len(p))*r.uniform(.8,1.15),7); m.add(P,F,N,col=np.array(HAIR)*r.uniform(.9,1.5),oid=IDS['hair']+.0+i*3000)
    for i in range(9): # fringe
        a=np.pi*(.12+.76*i/8); x0=np.array((.070*np.cos(a),.118,.03+.03*np.sin(a))); p=curve([x0,x0+[.012*np.cos(a),-.012,.030*np.sin(a)],x0+[.022*np.cos(a),-.045-.01*r.random(),.040*np.sin(a)]],8); P,F,N=tube(p,np.linspace(.013,.002,len(p)),7); m.add(P,F,N,col=np.array(HAIR)*r.uniform(1,1.5),oid=IDS['hair']+(i+40)*3000)
    b_=trimesh.creation.icosphere(2); b_.apply_scale((.042,.040,.040)); b_.apply_translation((0,.145,-.055)); m.tm(b_,col=HAIR,oid=IDS['hair']+2,gloss=.6)
    P,F,N=tube([(-.085,.150,-.055),(.085,.160,-.055)],[.004,.007],7); m.add(P,F,N,col=BONE)
    _head[k]=m; return m
def recolor(m,mp,drop=()):
    A,F=m.arr(); A=A.copy(); o=np.round(A[:,11]).astype(int)%1000000
    return A,F
def person(feet=((-.11,0,0),(.11,0,0)),hip=(0,.90,0),chest=(0,1.32,.02),headp=(0,1.60,.05),hd=(0,0),wr=((-.30,.85,.1),(.30,.85,.1)),elb=None,hands=None,head_kw={},toe=((0,1),(0,1)),curl=.25,hem=0.,torch=None):
    """person faces +z; +x is viewer-left when facing. returns Mesh"""
    m=Mesh(); hip,chest,hp=[np.array(v,float) for v in (hip,chest,headp)]; X=(1,0,0)
    sh=[chest+V(s*.165,.075,-.01) for s in (-1,1)]
    # legs
    for i,s in enumerate((-1,1)):
        f=np.array(feet[i],float); h=hip+V(s*.085,-.02,0); a=f+V(0,.09,0); d=np.linalg.norm(a-h); L=.41; k=(h+a)/2; b_=math.sqrt(max(L*L-(d/2)**2,0)); k=k+V(s*.03,.0,1)*b_
        p=curve([h,k,a],14); P,F=loft(p,np.interp(np.linspace(0,1,len(p)),[0,.5,1],[.098,.070,.055]),np.interp(np.linspace(0,1,len(p)),[0,.5,1],[.10,.074,.058]),X,14); m.add(P,F,uv=np.c_[P[:,0]+P[:,2],P[:,1]]*3,col=HIDE2,layer=2,oid=IDS['leg']+i*.0+i*7000)
        for j in range(4): # lacing
            q=a+V(0,.03+j*.055,0)+ (k-a)*0; t_=(.03+j*.055)/.4; q=a+(k-a)*t_; r_=.060+.004*j; th=np.linspace(0,2*np.pi,13); P,F,N=tube(np.c_[q[0]+r_*np.cos(th),q[1]+.012*np.sin(2*th),q[2]+r_*np.sin(th)],.008,6,False); m.add(P,F,N,col=BONE,oid=IDS['band']+i*7000)
        d_=np.array((toe[i][0],0,toe[i][1]),float); d_/=np.linalg.norm(d_); sd=np.cross((0,1,0),d_)
        P,F=loft(np.array([f+V(0,.055,0)-d_*.075,f+V(0,.07,0)-d_*.03,f+V(0,.06,0)+d_*.06,f+V(0,.04,0)+d_*.14,f+V(0,.035,0)+d_*.175]),[.04,.056,.056,.048,.02],[.05,.066,.055,.038,.02],sd,14); m.add(P,F,col=HIDE,layer=2,uv=np.c_[P[:,0],P[:,2]]*4,oid=IDS['boot']+i*7000)
    # torso
    base=hip+V(0,-.20,0); p=curve([base,hip+V(0,.02,-.0),(hip+chest)/2,chest,chest+V(0,.10,-.01),chest+V(0,.135,0)],24); u=np.linspace(0,1,len(p))
    rx=np.interp(u,[0,.2,.4,.62,.80,.93,1],[.215+hem,.165,.150,.180,.190,.115,.06]); rz=np.interp(u,[0,.2,.4,.62,.80,.93,1],[.19+hem,.135,.115,.135,.120,.085,.06]); P,F=loft(p,rx,rz,X,26)
    P[:26,1]+=.028*np.sin(np.arange(26)*2*np.pi/26*7); m.add(P,F,uv=np.c_[np.arctan2(P[:,2]-hip[2],P[:,0]-hip[0])*.35,P[:,1]]*1.6,col=HIDE,layer=2,oid=IDS['hide'])
    th=np.linspace(0,2*np.pi,25); q=hip+V(0,.06,0); P,F,N=tube(np.c_[q[0]+.166*np.cos(th),q[1]+.01*np.sin(3*th),q[2]+.138*np.sin(th)],.014,8,False); m.add(P,F,N,col=RED,oid=IDS['belt'])
    s_=trimesh.creation.icosphere(2); s_.apply_scale((.05,.06,.035)); s_.apply_translation(hip+V(.11,-.01,.125)); m.tm(s_,col=HIDE2,oid=IDS['belt']+1)
    # fur mantle : tufts
    r=np.random.default_rng(8)
    for ring,(ra,ya,n_,ln) in enumerate(((.205,.030,30,.13),(.180,.070,28,.12),(.135,.108,24,.11),(.092,.135,18,.085))):
        for i in range(n_):
            a=2*np.pi*(i+.5*(ring%2))/n_+r.normal()*.05; o=chest+V(ra*.98*np.cos(a),ya+.03*r.random(),ra*.68*np.sin(a)-.01); d_=V(np.cos(a)*.55,-1,np.sin(a)*.55); d_/=np.linalg.norm(d_); l_=ln*r.uniform(.8,1.2)
            P,F,N=tube(np.array([o-d_*.03,o-d_*.012,o+d_*l_*.25,o+d_*l_*.6,o+d_*l_*1.05])+np.array([0,0,0]),[.004,.024,.033,.022,.002],8); m.add(P,F,N,col=np.array(FUR)*r.uniform(.84,1.04),oid=IDS['fur']+(ring*40+i)*3000)
    for i in range(9): # bead necklace
        a=np.pi*(.2+.6*i/8); s_=trimesh.creation.icosphere(1); s_.apply_scale((.012,.017,.012)); s_.apply_translation(chest+V(.10*np.cos(a),.10-.075*np.sin(a),.085+.055*np.sin(a))); m.tm(s_,col=BONE if i%2 else RED,oid=IDS['belt']+2+i)
    # arms
    hm=[]
    for i,s in enumerate((-1,1)):
        w=np.array(wr[i],float); a=sh[i]; d=w-a; D=min(np.linalg.norm(d),.555); w=a+d/np.linalg.norm(d)*D; L=.285; b_=math.sqrt(max(L*L-(D/2)**2,1e-6)); pole=np.array(elb[i] if elb else (s*.9,-.6,-.3),float); n_=d/np.linalg.norm(d); pole=pole-n_*(pole@n_); pole/=np.linalg.norm(pole); e=(a+w)/2+pole*b_
        p=curve([a,(a+e)/2,e,(e+w)/2,w],20); u=np.linspace(0,1,len(p)); P,F=loft(p,np.interp(u,[0,.3,.5,.65,1],[.055,.050,.042,.045,.030]),np.interp(u,[0,.3,.5,.65,1],[.055,.050,.042,.045,.027]),np.cross(n_,pole)); m.add(P,F,col=SK,oid=IDS['skin']+i*7000,layer=-2)
        k=int(len(p)*.36); P,F=loft(p[:k],np.linspace(.080,.066,k),np.linspace(.082,.066,k),np.cross(n_,pole)); m.add(P,F,uv=np.c_[P[:,0],P[:,1]]*3,col=HIDE,layer=2,oid=IDS['cuff']+i*7000)
        P,F,N=tube(p[-4:-1],.037,12); m.add(P,F,N,col=HIDE2,oid=IDS['band']+3+i*7000)
        if hands is None: fd=p[-1]-p[-3]; pn=np.array((-s,0,.2),float)
        else: fd,pn=[np.array(v,float) for v in hands[i]]
        fd/=np.linalg.norm(fd); pn=pn-fd*(pn@fd); pn/=np.linalg.norm(pn); x=np.cross(fd,pn); Rm=np.c_[x,fd,pn]; H=handmesh(curl if np.isscalar(curl) else curl[i]); 
        if np.dot(x,V(0,0,1))*1<0 and False: pass
        mir=(s==1); 
        A,Ff=H.arr(); A=A.copy(); 
        if mir: A[:,0]*=-1; A[:,3]*=-1; Ff=Ff[:,::-1]
        T=Rm; A[:,:3]=A[:,:3]@T.T+w+fd*.105; A[:,3:6]=A[:,3:6]@T.T; A[:,11]+=i*9000+500; m.v.append(A.astype('f4')); m.f.append((Ff+m.n).astype('u4')); m.n+=len(A)
    if torch is not None:
        i,dr=torch; w=np.array(wr[i],float); fd=np.array(hands[i][0],float) if hands else V(0,-1,.2); fd/=np.linalg.norm(fd); c=w+fd*.10+V(0,0,.03); dr=np.array(dr,float); dr/=np.linalg.norm(dr); P,F,N=tube([c-dr*.22,c+dr*.42],[.022,.026],9); m.add(P,F,N,col=hexc('#8a5a38'),oid=IDS['belt']+30)
        P,F=loft([c+dr*.38,c+dr*.44,c+dr*.54,c+dr*.60],[.04,.060,.054,.026],[.04,.060,.054,.026],(1,0,0) if abs(dr[0])<.9 else (0,0,1),12); m.add(P,F,col=(.16,.12,.14),oid=IDS['belt']+31); m.tip=c+dr*.52
        for j in range(3): q=c+dr*(.40+.05*j); P,F,N=tube([q+rot(dr,a)@np.cross(dr,V(.3,.2,1))*.05 for a in np.linspace(0,6.3,13)],.010,6); m.add(P,F,N,col=(.42,.30,.24),oid=IDS['belt']+32)
    # head
    Rh=rot((0,1,0),hd[0])@rot((1,0,0),hd[1]); 
    from human import head2; m.merge(head2(**{**dict(skin='cave',hair='wild',haircol='#2c1a22',paint=True),**head_kw}),mat(hp,Rh))
    return m
