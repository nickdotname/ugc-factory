import sys, os; os.environ["MESA_SHADER_CACHE_DISABLE"]="true"
from kit import *
from scene2 import CLAP
from human import *
H=lambda p,yaw,sc=1.,**k: mm(hum(**k),mat(p,rot((0,1,0),yaw),sc))
def quad(m,a,b,c,d,n,col,layer=0,uv=.4):
    P=np.array([a,b,c,d],float); U=np.array([(0,0),(np.linalg.norm(P[1]-P[0]),0),(np.linalg.norm(P[1]-P[0]),np.linalg.norm(P[3]-P[0])),(0,np.linalg.norm(P[3]-P[0]))])*uv
    nn=np.cross(P[1]-P[0],P[2]-P[0]); f=[(0,1,2),(0,2,3)] if nn@np.array(n)>0 else [(0,2,1),(0,3,2)]; m.add(P,f,n=np.tile(np.array(n,float),(4,1)),uv=U,col=col,layer=layer)
def ribbon(m,path,r,col=CY,s1=None,r1=None):
    P,F,N=tube(np.asarray(path,float),np.full(len(path),r) if r1 is None else np.linspace(r,r1,len(path)),12); m.add(P,F,N,col=col,emis=1)
def flat(m,x,y,z,w,h): bx(m,(x,y,z),(w+.24,h+.24,.10),(1,.95,.84),.01,layer=FLAT)
def seg(p,a,b_,n=60):
    p=np.asarray(p,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; q=np.linspace(a,min(b_,d[-1]),n); return np.stack([np.interp(q,d,p[:,k]) for k in range(3)],1)
def scr(P,e,t,f):
    """screen place (0..1, y down) of points for a camera"""
    e,t=np.array(e,float),np.array(t,float); z=norm(t-e); x=norm(np.cross(z,(0,1,0))); y=np.cross(x,z); q=P-e; w=q@z; k=1/math.tan(math.radians(f)/2); return np.c_[.5+.5*(q@x)/w*k*9/16,.5-.5*(q@y)/w*k]
def clear(P,cam,boxes):
    S=scr(P,*cam); return not any(((S[:,0]>a)&(S[:,0]<c)&(S[:,1]>b_)&(S[:,1]<d)).any() for a,b_,c,d in boxes)
def spread(d,ps,cam,boxes,starts,L,r,n,area=(0,0,1,1),col=CY):
    """pick the streaks that fill the empty parts of the picture most evenly"""
    C=[]
    for i,p in enumerate(ps):
        for a in starts:
            P=seg(p,a,a+L)
            if np.linalg.norm(P[-1]-P[0])<.25*L or not clear(P,cam,boxes): continue
            S=scr(P,*cam)
            if np.ptp(S,0).max()<.13: continue
            ok=(S[:,0]>area[0])&(S[:,0]<area[2])&(S[:,1]>area[1])&(S[:,1]<area[3]); C.append((i,a,set(map(tuple,(S[ok]*(20,11)).astype(int)))))
    cnt={}; used=set()
    for _ in range(n):
        b_=max((c for c in C if c[0] not in used),key=lambda c:sum(1./(1+3*cnt.get(q,0))**2 for q in c[2])-.35*len(c[2]),default=None)
        if b_ is None: break
        used.add(b_[0]); dart(d,ps[b_[0]],b_[1],b_[1]+L,r,col)
        for q in b_[2]: cnt[q]=cnt.get(q,0)+1
def pillow(c,w=1.1,h=.42,d=.85,n=13):
    q=Mesh(); u=np.linspace(-1,1,n); U,V_=np.meshgrid(u,u); U=U.ravel(); V_=V_.ravel(); T=(np.clip(1-U**4,0,1)*np.clip(1-V_**4,0,1))**.5; k=1-.10*(U*U*V_*V_==0)*0; X=U*w/2*(1-.12*(1-V_**2)); Z=V_*d/2*(1-.12*(1-U**2)); f=[]
    for i in range(n-1):
        for j in range(n-1): a=i*n+j; f+=[(a,a+n,a+1),(a+1,a+n,a+n+1)]
    f=np.array(f); o=newid(); 
    for s_ in (1,-1): q.add(np.c_[X,s_*T*h/2,Z],f if s_>0 else f[:,::-1],col=c,layer=FLAT,oid=o,angle=80)
    return q
# ---------------------------------------------------------------- A: one clap
def world_dolls(R):
    w=World(R); m=Mesh(); W,D,Hh=5.2,4.2,3.4; wall=hexc('#7a2f7f'); w2=hexc('#8f3a86'); t=.22
    bx(m,(0,-t/2,0),(W+2*t,t,D+2*t),hexc('#5d2c26'),.02,layer=FLAT); quad(m,(-W/2,.005,D/2),(W/2,.005,D/2),(W/2,.005,-D/2),(-W/2,.005,-D/2),(0,1,0),(.95,.70,.50),6,.45)
    bx(m,(0,Hh/2,-D/2-t/2),(W+2*t,Hh,t),wall,.01,layer=FLAT); bx(m,(-W/2-t/2,Hh/2,0),(t,Hh,D+2*t),w2,.01,layer=FLAT)
    bx(m,(0,Hh+.03,-D/2-t/2),(W+2*t+.04,.08,t+.04),(1,.95,.84),.01,layer=FLAT); bx(m,(-W/2-t/2,Hh+.03,0),(t+.04,.08,D+2*t+.04),(1,.95,.84),.01,layer=FLAT)
    bx(m,(0,.12,-D/2+.03),(W,.24,.06),(1,.95,.84),.0,layer=FLAT); bx(m,(-W/2+.03,.12,0),(.06,.24,D),(1,.95,.84),.0,layer=FLAT)
    # window on back wall, door on the left wall
    flat(m,.9,1.95,-D/2+.02,1.5,1.4); bx(m,(.9,1.95,-D/2+.06),(1.5,1.4,.06),hexc('#ffe9a8'),.0,layer=FLAT); bx(m,(.9,1.95,-D/2+.10),(.07,1.4,.05),(1,.95,.84)); bx(m,(.9,1.95,-D/2+.10),(1.5,.07,.05),(1,.95,.84))
    bx(m,(-W/2+.03,1.12,.5),(.10,2.24,1.16),(1,.95,.84),.01,layer=FLAT); bx(m,(-W/2+.07,1.08,.5),(.10,2.12,.96),hexc('#ff8a4a'),.01,layer=FLAT); ico(m,(-W/2+.16,1.05,.15),.06,hexc('#ffe08a'),2)
    w.add(m); w.kw={**DAY,'ambLo':(.42,.36,.60),'ambHi':(.66,.58,.74),'sunC':(1.1,1.0,.82),'bgA':hexc('#ffc21f'),'bgB':hexc('#ffb40a'),'ds':5.,'vig':.06}; w.light=dict(L=(.35,.80,.62),center=(0,1.4,0),size=9); w.box=(V(-W/2+.09,.08,-D/2+.09),V(W/2-.05,Hh-.05,D/2-.05)); return w
WORLDS['dolls']=world_dolls
def picA(F,v=0):
    w=F.world('dolls'); d=Mesh(); m=Mesh(); lo,hi=w.box; src=V(.33,2.02,.93)
    cam=((5.0,4.3,7.8),(1.10,1.42,0),33); ps=raysbox(lo,hi,src,400,4,11); spread(d,ps,cam,[(.345,.17,.445,.80)],(1.05,),5.2,.080,19)
    Q=face_cam(src,cam[0])
    for a in (-35,-8,18,44,136,162,188,215): g=Q@V(math.cos(math.radians(a)),math.sin(math.radians(a)),0); dart(d,[src+g*.62,src+g*(1.0+.12*(a%4==0))],0,9,.075,(1,1,1))
    m.merge(H((.15,0,.30),.35,1.62,fit='shirt',col='#ffd63d',col2='#26406e',hair='short',haircol='#241818',skin='c',**CLAP(1.),wide=.9,mouth=.0,smile=.6))
    return F.go(w,(5.0,4.3,7.8),(1.10,1.42,0),33,[(m,True),(d,False)])
# ---------------------------------------------------------------- B: same room twice
def world_twin(R):
    w=World(R); m=Mesh(); W,D,Hh=5.6,4.6,4.9; z0=-D/2; z1=3.2
    for s in (-1,1):
        cx=s*(W/2+.14); wl_=np.array(hexc('#ff8f3a'))
        quad(m,(cx-W/2,0,z0),(cx+W/2,0,z0),(cx+W/2,Hh,z0),(cx-W/2,Hh,z0),(0,0,1),wl_,FLAT,.25)
        quad(m,(cx-W/2,0,z0),(cx-W/2,0,z1),(cx-W/2,Hh,z1),(cx-W/2,Hh,z0),(1,0,0),wl_*.86,FLAT,.25); quad(m,(cx+W/2,0,z0),(cx+W/2,0,z1),(cx+W/2,Hh,z1),(cx+W/2,Hh,z0),(-1,0,0),wl_*.86,FLAT,.25)
        quad(m,(cx-W/2,0,z1),(cx+W/2,0,z1),(cx+W/2,0,z0),(cx-W/2,0,z0),(0,1,0),(.86,.56,.44),6,.4); quad(m,(cx-W/2,Hh,z1),(cx+W/2,Hh,z1),(cx+W/2,Hh,z0),(cx-W/2,Hh,z0),(0,-1,0),(1,.93,.80),FLAT,.3)
        bx(m,(cx,.14,z0+.03),(W,.28,.06),(1,.95,.84),.0,layer=FLAT); bx(m,(cx,2.75,z0+.02),(1.9,1.9,.10),(1,.95,.84),.01,layer=FLAT); bx(m,(cx,2.75,z0+.06),(1.6,1.6,.08),hexc('#26406e'),.0,layer=FLAT); bx(m,(cx,2.75,z0+.11),(.08,1.6,.05),(1,.95,.84)); bx(m,(cx,2.75,z0+.11),(1.6,.08,.05),(1,.95,.84))
    bx(m,(0,Hh/2,.6),(.30,Hh,5.6),(1,.97,.90),.0,layer=FLAT); w.add(m,cast=False); w.W=W; w.Hh=Hh; w.D=D
    w.kw={**DAY,'ambLo':(.46,.38,.56),'ambHi':(.70,.60,.70),'sunC':(1.0,.92,.78),'bgA':(1,.95,.85),'bgB':(1,.95,.85),'ds':6.,'vig':.10,'TR':0.}; w.light=dict(L=(.1,.75,.9),center=(0,1.6,0),size=14); return w
WORLDS['twin']=world_twin
def cushm(c):
    q=Mesh(); bx(q,(0,0,0),(1.05,.34,.80),c,.13,layer=2); ico(q,(0,.17,0),.045,np.array(c)*.6,1); return q
def picB(F,v=0):
    w=F.world('twin'); d=Mesh(); m=Mesh(); cx=-(w.W/2+.14); lo,hi=V(cx-w.W/2+.1,.1,-2.2),V(cx+w.W/2-.1,w.Hh-.5,2.0)
    ps=raysbox(lo,hi,V(cx,1.9,.2),90,6,7)
    
    spread(d,ps,((0,2.3,9.9),(0,2.22,0),35),[(.05,-1,.46,.225),(.462,-1,2,2)],np.arange(.5,9,.9),3.6,.095,27,(0,.2,.46,1))
    cs=[pillow(hexc(h)) for h in('#e23b2e','#ffd63d','#7a3fc8','#ff6f9f','#2fa36b','#fff0d2')]; last=[]; r=np.random.default_rng(3); c2=-cx
    for k in range(230):
        x=r.uniform(-2.3,2.3); z=r.uniform(-1.9,2.3); h=2.0+.7*(-z/1.9)+.45*math.cos(x*1.1); y=r.uniform(.15,1)**.7*h
        P0=V(c2+x,y,z); near=[c for q,c in last if np.linalg.norm(q-P0)<1.15]; j=min(range(6),key=lambda c:(near.count(c),r.random())); last.append((P0,j))
        m.merge(cs[j],mat((c2+x,y,z),rot((0,1,0),r.uniform(0,6.3))@rot((1,0,0),r.normal()*.35)@rot((0,0,1),r.normal()*.35)))
    dart(d,[(c2-.7,3.5,1.),(c2+.5,3.15,1.)],0,9,.085,CY)
    return F.go(w,(0,2.3,9.9),(0,2.22,0),35,[(m,True),(d,False)])
# ---------------------------------------------------------------- C: the bathroom
def world_loo(R):
    w=World(R); m=Mesh(); W,D,Hh=6.4,3.4,5.2
    pk=np.array(hexc('#ff9fb4')); quad(m,(-W/2,0,-D),(W/2,0,-D),(W/2,Hh,-D),(-W/2,Hh,-D),(0,0,1),pk,5,.34)
    quad(m,(-W/2,0,-D),(-W/2,0,2),(-W/2,Hh,2),(-W/2,Hh,-D),(1,0,0),pk*.94,5,.34); quad(m,(W/2,0,-D),(W/2,0,2),(W/2,Hh,2),(W/2,Hh,-D),(-1,0,0),pk*.94,5,.34)
    quad(m,(-W/2,0,2),(W/2,0,2),(W/2,0,-D),(-W/2,0,-D),(0,1,0),(.42,.62,.86),5,.45)
    # toilet
    wh=(1.,.98,.95); T=V(.86,0,-1.25); 
    P=[(0,.0),(.24,.0),(.22,.06),(.17,.18),(.20,.34),(.33,.46),(.38,.56),(.39,.62),(.34,.63),(.29,.56),(.18,.46),(0,.44)]; lat(m,P,T+V(0,0,.12),wh,40,gloss=.9)
    lat(m,[(.27,.63),(.42,.63),(.43,.66),(.41,.69),(.28,.69),(.26,.66)],T+V(0,0,.12),hexc('#8a4a34'),44,gloss=.6)
    bx(m,T+V(0,1.02,-.50),(.98,.72,.36),wh,.06,layer=FLAT); bx(m,T+V(0,1.42,-.50),(1.06,.10,.44),wh,.03,layer=FLAT); bx(m,T+V(-.32,1.25,-.30),(.20,.06,.05),hexc('#c9a24a'),.01,layer=FLAT)
    lat(m,[(.40,0),(.42,.02),(.42,.05),(.40,.07),(0,.07)],T+V(0,.98,-.27),hexc('#8a4a34'),44,R=rot((1,0,0),1.45))
    cyl(m,(2.0,1.25,-D+.12),(2.32,1.25,-D+.12),.13,.13,(1,1,1),20)
    w.add(m); w.kw={**DAY,'ambLo':(.50,.40,.56),'ambHi':(.74,.64,.72),'sunC':(1.0,.92,.82),'bgA':(.3,.2,.2),'bgB':(.3,.2,.2),'ds':5.,'vig':.10,'TR':0.}; w.light=dict(L=(-.45,.72,.75),center=(0,1.2,-1),size=8); return w
WORLDS['loo']=world_loo
def bigmic(m,c,ax,R0=.50):
    """round grille head on a tapered handle, pointing along ax"""
    c=V(*c); ax=norm(V(*ax)); X=look_rot(ax); T=lambda q:c+X@np.asarray(q,float)
    G=(.80,.84,.95); lat(m,[(0,R0)]+[(R0*math.sin(a),R0*math.cos(a)) for a in np.linspace(.1,2.45,26)],c,(.50,.54,.68),56,R=X,gloss=.5)
    for a in np.linspace(.22,2.3,11): ring(m,T((0,R0*math.cos(a),0)),R0*math.sin(a)+.004,.0135,ax,G,64)
    for k in range(20):
        t=2*np.pi*k/20; P=[T(((R0+.004)*math.sin(a)*math.cos(t),(R0+.004)*math.cos(a),(R0+.004)*math.sin(a)*math.sin(t))) for a in np.linspace(.22,2.3,26)]; p_,F_,N_=tube(np.array(P),.0135,7); m.add(p_,F_,N_,col=G,gloss=.8)
    lat(m,[(R0*.98,.08),(R0*1.08,.05),(R0*1.10,-.03),(R0*1.08,-.11),(R0*.98,-.14)],c,hexc('#ffc93c'),56,R=X,gloss=1.)
    lat(m,[(R0*.72,-.36),(R0*.74,-.42),(R0*.70,-.55),(R0*.42,-2.6),(0,-2.62)],c,hexc('#2b2440'),48,R=X,gloss=.6); lat(m,[(R0*.70,-.34),(R0*.80,-.38),(R0*.80,-.47),(R0*.70,-.51)],c,hexc('#ffc93c'),48,R=X,gloss=1.)
def picC(F,v=0):
    w=F.world('loo'); d=Mesh(); m=Mesh(); bigmic(m,(-.42,1.72,.55),(.86,.36,-.42)); src=V(1.0,1.5,-1.6)
    ps=raysbox(V(-3.0,.1,-3.3),V(3.0,3.9,-.2),src,90,5,9); spread(d,ps,((.25,1.55,3.0),(.20,1.52,-1.5),43),[(.53,.38,.74,1.02),(.53,-1,.98,.29),(.83,.82,1.3,1.3)],np.arange(.5,9,.8),2.6,.066,15)
    return F.go(w,(.25,1.55,3.0),(.20,1.52,-1.5),43,[(m,True),(d,False)])
def words(im,items):
    """items: text, x, y (0..1, center), size as share of height, color"""
    H,W=im.shape[:2]; k=4 if W<1500 else 1; L=Image.fromarray(im)
    for t,x,y,sz,c in items:
        O=Image.new('RGBA',(W*k,H*k),(0,0,0,0)); d=ImageDraw.Draw(O); fo=font('700',int(sz*H*k)); w=int(sz*H*k*.075); so=int(sz*H*k*.05)
        d.text((x*W*k+so*.6,y*H*k+so),t,font=fo,fill=(30,18,30,255),stroke_width=w,stroke_fill=(30,18,30,255),anchor='mm'); d.text((x*W*k,y*H*k),t,font=fo,fill=c+(255,),stroke_width=w,stroke_fill=(30,18,30,255),anchor='mm')
        L.paste(Image.alpha_composite(L.convert('RGBA'),O.resize((W,H),Image.LANCZOS)).convert('RGB'))
    return np.array(L)
YW=(255,214,61); CR=(255,250,240)
TX=dict(A=[('ONE',.866,.15,.165,CR),('CLAP',.866,.32,.165,CR)],B=[('5.6 SEC',.245,.125,.175,YW),('1.1 SEC',.755,.125,.175,YW)],C=[('#1 HIT',.76,.15,.23,YW)])
if __name__=='__main__':
    W=int(sys.argv[3]) if len(sys.argv)>3 else 960; k=sys.argv[2]; F=Film2(W,W*9//16,2); F.R.par['lw']=2.5; im=np.ascontiguousarray(globals()['pic'+k](F)); Image.fromarray(im).save(sys.argv[1].replace('.png','_plain.png')); Image.fromarray(words(im,TX[k])).save(sys.argv[1])
