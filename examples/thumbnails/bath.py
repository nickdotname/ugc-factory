from thumbs import *
import thumbs
LX,LY=3.2,5.2
def world_loo2(R,TT=(.62,0,-1.25)):
    src=open('thumbs.py').read(); a=src.index("def world_loo(R)"); b_=src.index("WORLDS['loo']"); g=dict(globals()); exec(src[a:b_].replace("T=V(.86,0,-1.25)",f"T=V(*{TT})").replace("pk,5,.34","pk,5,.27").replace("pk*.94,5,.34","pk*.94,5,.27"),g); return g['world_loo'](R)
def mic2(m,c,ax,R0=.50):
    """round grille head on a tapered handle, pointing along ax"""
    c=V(*c); ax=norm(V(*ax)); X=look_rot(ax); T=lambda q:c+X@np.asarray(q,float)
    G=(.80,.84,.95); lat(m,[(0,R0)]+[(R0*math.sin(a),R0*math.cos(a)) for a in np.linspace(.1,2.45,26)],c,(.50,.54,.68),56,R=X,gloss=.5)
    for a in np.linspace(.26,2.3,8): ring(m,T((0,R0*math.cos(a),0)),R0*math.sin(a)+.004,.017,ax,G,64)
    for k in range(14):
        t=2*np.pi*k/20; P=[T(((R0+.004)*math.sin(a)*math.cos(t),(R0+.004)*math.cos(a),(R0+.004)*math.sin(a)*math.sin(t))) for a in np.linspace(.22,2.3,26)]; p_,F_,N_=tube(np.array(P),.017,7); m.add(p_,F_,N_,col=G,gloss=.8)
    lat(m,[(R0*.98,.045),(R0*1.05,.035),(R0*1.065,-.01),(R0*1.05,-.055),(R0*.98,-.065)],c,hexc('#ffc93c'),56,R=X,gloss=1.)
    lat(m,[(R0*.72,-.36),(R0*.74,-.42),(R0*.70,-.55),(R0*.42,-2.6),(0,-2.62)],c,hexc('#3a2f5c'),48,R=X,gloss=.6); lat(m,[(R0*.70,-.34),(R0*.80,-.38),(R0*.80,-.47),(R0*.70,-.51)],c,hexc('#ffc93c'),48,R=X,gloss=1.)
def fold(p):
    """bounce a wavefront off floor, ceiling and side walls"""
    p=p.copy(); lo=V(-LX+.06,.07); hi=V(LX-.06,LY-.06)
    for d in (0,1):
        w=hi[d]-lo[d]; q=np.mod(p[:,d]-lo[d],2*w); p[:,d]=lo[d]+np.where(q>w,2*w-q,q)
    return p
def waves(d,c,radii,w,z,col=CY):
    """the wave as it goes out, thick, and the same wave after it hits the tiles, thinner"""
    for r in radii:
        a=np.linspace(0,2*np.pi,int(120+r*140)); raw=np.c_[c[0]+r*np.cos(a),c[1]+r*np.sin(a),0*a+z]; p=fold(raw); inn=np.linalg.norm(p-raw,axis=1)<1e-6
        k=np.flatnonzero(np.diff(inn.astype(int)))+1; parts=np.split(np.arange(len(a)),k)
        if len(parts)>1 and inn[0]==inn[-1]: parts=[np.r_[parts[-1],parts[0]]]+parts[1:-1]
        for q in parts:
            if len(q)<4 or np.linalg.norm(np.diff(p[q],axis=0),axis=1).sum()<.6: continue
            if inn[q[0]]: P,F,N=tube(p[q],w,14); d.add(P,F,N,col=col,emis=1)
            else: P,F,N=tube(p[q]+V(0,0,-.10),w*.42,10); d.add(P,F,N,col=np.array(col)*V(.80,.86,.95),emis=1)
WV=.062
CFG=dict(solo=dict(cam=((.10,1.55,2.35),(.10,.965,-1.5),36),mic=(-.31,1.36,.10),ax=(.74,-.52,-.20),R0=.38),
         word=dict(cam=((.42,1.55,2.55),(.42,1.04,-1.5),37),mic=(-.22,1.38,.10),ax=(.74,-.52,-.20),R0=.38))
def pic(F,mode):
    g=CFG[mode]; 
    if 'loo2' not in F.w: F.w['loo2']=world_loo2(F.R)
    w=F.w['loo2']; d=Mesh(); m=Mesh(); mic2(m,g['mic'],g['ax'],g['R0'])
    waves(d,(.62,.92),(.80,1.225,1.65,2.075,2.50),WV,-1.95); return F.go(w,*g['cam'],[(m,True),(d,False)])
VER=[('no-words','solo',[]),('why-here','word',[('WHY',.842,.135,.16,YW),('HERE?',.842,.295,.16,YW)]),('rec','word',[('REC',.865,.15,.185,CR)])]
def dot(im):
    """the red recording light"""
    H,W=im.shape[:2]; k=2; O=Image.new('RGBA',(W*k,H*k),(0,0,0,0)); e=ImageDraw.Draw(O); x,y,r=.70*W*k,.15*H*k,.056*H*k; b_=.02*H*k
    e.ellipse((x-r-b_,y-r-b_+.008*H*k,x+r+b_,y+r+b_+.008*H*k),fill=(30,18,30,255)); e.ellipse((x-r-b_,y-r-b_,x+r+b_,y+r+b_),fill=(30,18,30,255)); e.ellipse((x-r,y-r,x+r,y+r),fill=(238,52,44,255))
    return np.array(Image.alpha_composite(Image.fromarray(im).convert('RGBA'),O.resize((W,H),Image.LANCZOS)).convert('RGB'))
if __name__=='__main__':
    W=int(sys.argv[1]) if len(sys.argv)>1 else 960; F=Film2(W,W*9//16,2); F.R.par['lw']=2.5; P_={k:np.ascontiguousarray(pic(F,k)) for k in CFG}
    for n,m_,t in VER:
        im=P_[m_]; im=dot(im) if n=='rec' else im; Image.fromarray(words(im,t) if t else im).save(f'thumb/b_{n}.png')
