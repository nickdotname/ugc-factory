from kit import *
from timeline import S as TL
import worlds as wl
from scene8 import stage
from scene4 import balloonm, church, paths
import soundfile as sf, os
s=TL[9]; W=s.w; G=s.g
CB=np.array((.16,.74,.95)); 
_u=[(ax,sg) for ax in range(3) for sg in (-1,1)]
def _unit():
    P=[];N=[];F=[]
    for ax,sg in _u:
        n=np.zeros(3); n[ax]=sg; a=np.roll(n,1)*sg; b_=np.cross(n,a); q=[n+a*i+b_*j for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]; k=len(P); P+=q; N+=[n]*4; F+=[(k,k+1,k+2),(k,k+2,k+3)]
    return np.array(P)*.5,np.array(N),np.array(F)
UP,UN,UF=_unit()
def boxes(m,C,S_,col,oid=None,emis=0,**k):
    if len(C)==0: return
    """many plain blocks at once"""
    C=np.atleast_2d(C); n=len(C)
    if not n: return
    S_=np.broadcast_to(S_,(n,3)); col=np.broadcast_to(col,(n,3)); P=(C[:,None]+UP[None]*S_[:,None]).reshape(-1,3); N=np.tile(UN,(n,1)); F=(UF[None]+24*np.arange(n)[:,None,None]).reshape(-1,3); 
    if oid is None and n<700:
        for i in range(n): m.add(P[24*i:24*i+24],UF,n=UN,uv=np.zeros((24,2)),col=col[i],layer=FLAT,emis=emis,oid=newid(),**k)
    else: m.add(P,F,n=N,uv=np.zeros((len(P),2)),col=np.repeat(col,24,0),layer=FLAT,emis=emis,oid=oid or newid(),**k)
def block(m,c,w,h,z=.9,col=CB): bx(m,(c[0],c[1]+h/2,c[2]),(w,h,z),col,.035,layer=FLAT)
# ------------------------------------------------ the pop and its tail
BX=-5.6; TAILN=104; _r=np.random.default_rng(12); TH=[1.]+[(.30+.62*_r.random())*math.exp(-2.9*i/TAILN)*.62 for i in range(1,TAILN)]
def irchart(d,u,y0=1.35,z=0.,sc=5.6,L=11.8):
    """the spike, then every echo behind it, in the order they come back"""
    n=int(np.clip(u/11.*TAILN,0,TAILN)); C=[];S_=[];K=[]
    if u>0: h=sc*back(u/.18); C.append((BX,y0+h/2,z)); S_.append((.20,h,.34)); K.append((.75,1.,1.))
    for i in range(1,n+1):
        if i>=TAILN: break
        h=sc*TH[i]*back((u/11.*TAILN-i)/2.2); C.append((BX+.16+L*i/TAILN,y0+h/2,z)); S_.append((.075,max(h,.02),.30)); K.append(CB*(1.12-.45*i/TAILN))
    if C: boxes(d,C,S_,K)
    bx(d,(BX+L/2,y0-.05,z),(L+.8,.08,.5),(1.,.95,.82),.0,layer=FLAT)
def shards(d,B,u,r=.62,n=26):
    """the skin of the balloon hangs in the air: time has nearly stopped"""
    f=1-math.exp(-u*7); q=np.random.default_rng(4); f=f+.05*u
    for i in range(n):
        y=1-2*(i+.5)/n; a=i*2.399; g=V(math.sqrt(1-y*y)*math.cos(a),y,math.sqrt(1-y*y)*math.sin(a)); c=B+g*r*(1.0+1.25*f*q.uniform(.6,1.3)); Rr=rot(norm(q.normal(size=3)),q.uniform(0,3)+u*.35)
        P,F_=loft([c+Rr@V(-.17,0,0)*r,c+Rr@V(-.06,.05,0)*r,c+Rr@V(.07,.03,.03)*r,c+Rr@V(.20,-.04,.05)*r],np.array([.02,.13,.11,.01])*r,np.array([.02]*4)*r,Rr@V(0,0,1),7); d.add(P,F_,col=np.array(hexc('#ee3b30'))*q.uniform(.75,1.08),layer=FLAT,angle=50)
def freeze(F,t,T,D):
    g=s.gaps[0]; c0=g['t0']+g['pop']; u=T-c0; w=church(F,False); d=Mesh(); B=V(BX,3.3,0); 
    if u<0: balloonm(d,B+V(0,.05*math.sin(t*2.6),0),.66*(1+.10*ss(-.35,0,u))); P,Fc,N=tube(curve([B+V(0,-.86,0),B+V(.1,-1.5,0),B+V(-.05,-2.4,0),B+V(0,-3.2,0)],14),.012,5); d.add(P,Fc,N,col=(1,.96,.9),layer=FLAT)
    else:
        shards(d,B,u); irchart(d,u); burst(d,B,u/.35,1.5,18,w=.10); 
        for j in range(3): ring(d,B,.7+(u-j*.12)*7,.05*max(0,1-(u-j*.12)/1.3),(0,.15,1),CY,56) if 0<u-j*.12<1.3 else None
    k=ss(-.6,3.2,u); e=lerp((-6.3,3.0,4.6),(-.8,2.6,10.6),k); f=lerp((-5.5,3.5,0),(.3,3.75,0),k); return F.go(w,e,f,50,[(d,True)],TP=(-3.,8.,6.),TC=(.80,.68,.62))
@world
def world_ivory(R): return stage(R,'#2a3f66','#314a76',(.46,.40,.56))
def keys(F,t,T,D):
    """every key on the piano at once, and then it is over"""
    w=F.world('ivory'); d=Mesh(); m=Mesh(); T0=T-t; k=W('every pitch')-T0; o=W('almost instantly')-T0+.25; dn=ss(k-.08,k+.02,t)*(1-ss(o,o+.10,t)); n=29; x0=-6.4; ws=12.8/n; R_=rot((1,0,0),.34)
    c0=V(0,1.7,.2); P=lambda x,y,z:c0+R_@V(x,y,z); bx(m,P(0,-.30,-.2),(13.5,.40,4.6),hexc('#7a3f2c'),.05,R=R_,layer=FLAT); bx(m,P(0,.42,-2.1),(13.5,1.3,.55),hexc('#8a4a30'),.05,R=R_,layer=FLAT)
    for i in range(n):
        x=x0+ws*(i+.5); a=.10*dn; Rk=R_@rot((1,0,0),a); c=P(x,.05-.10*dn,.35); bx(m,c,(ws*.93,.26,3.2),lerp((1.,.97,.90),(.55,.93,1.),dn),.025,R=Rk,layer=FLAT)
        if i%7 not in (2,6) and i<n-1: bx(m,P(x+ws/2,.22-.10*dn,-.35),(ws*.55,.30,1.9),lerp((.15,.11,.17),(.10,.42,.60),dn),.03,R=Rk,layer=FLAT)
        if t>k: 
            u=t-k; f=max(0,1-u/1.5); dart(d,[P(x,.4,.6),P(x*1.10,.4,.6)+V(0,6,-1.5)],u*8.5-1.6*f,u*8.5,.085*f+.002) if f>.02 else None
    if t>k: burst(d,V(0,4.3,.5),(t-k)/.35,2.4,22,w=.09)
    e=lerp((-1.2,5.0,7.8),(.6,4.8,8.2),t/D); return F.go(w,e,(0,2.35,0),44,[(m,True),(d,False)])
def everyecho(F,t,T,D):
    """the tail again: when, and how loud"""
    g=s.gaps[0]; u=T-(g['t0']+g['pop']); w=church(F,False); d=Mesh(); T0=T-t; a,b_=W('when it arrived')-T0,W('how loud')-T0; irchart(d,max(u,11.*ss(-.4,a-.3,t))); st=Mesh(); A=lambda k:back((t-k)/.3) if t>k else 0
    if t>a: q=ss(a,a+.7,t); bx(st,(BX+.2+5.4*q,.95,.6),(10.8*q,.09,.09),(1,1,1),.0,layer=FLAT); lat(st,[(0,0),(.20,0),(0,.40)],(BX+.2+10.8*q,.95,.6),(1,1,1),14,R=rot((0,0,1),-np.pi/2),layer=FLAT); addtext(st,'when',(BX+2.0,.30,.7),.62*A(a),(1,1,1),depth=.10)
    if t>b_: q=ss(b_,b_+.6,t); bx(st,(BX-.6,1.35+2.6*q,.3),(.09,5.2*q,.09),Yl,.0,layer=FLAT); lat(st,[(0,0),(.20,0),(0,.40)],(BX-.6,1.35+5.2*q,.3),Yl,14,layer=FLAT); addtext(st,'how loud',(BX+1.75,6.35,.3),.70*A(b_),Yl,depth=.10)
    x=ss(a,D+.2,t); pt=BX+.2+10.8*x; ico(st,(pt,1.35+5.6*np.interp(x*TAILN,range(TAILN),TH)*1.0+.35,.2),.13,Yl,2,emis=2) if t>a else None
    e=lerp((-1.2,2.4,8.6),(.2,2.6,11.2),ss(0,a+.3,t)); return F.go(w,e,lerp((-1.6,2.7,0),(.2,3.6,0),ss(0,a+.3,t)),50,[(d,True),(st,True)],TP=(-1.,8.,6.),TC=(.80,.68,.62))
_x=None
def wavedata():
    global _x
    if _x is None:
        f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'voice/2a.ogg'); x,sr=sf.read(f); x=x if x.ndim==1 else x.mean(1); k=int(.62*sr); p=np.convolve(np.abs(x),np.ones(4000)/4000,'same'); i=int(np.argmax(p[:len(p)-sr])); b=[(np.std(x[q:q+90])-.7*abs(np.mean(x[q:q+90])),q) for q in range(i-5000,i+5000,7)]; i=max(b)[1]+45; _x=(x/np.abs(x[max(0,i-sr//2):i+sr//2]).max(),sr,i)
    return _x
def ribbon(F,t,T,D):
    """into a real recording of the voice, until the curve is a row of single clicks"""
    x,sr,c=wavedata(); w=F.world('ivory'); d=Mesh(); T0=T-t; k=W('a row of tiny')-T0 if 'a row of tiny' in ' '.join(s.key) else D*.55; u=ss(.2,k+.6,t); N_=150; span=math.exp(lerp(math.log(.75*sr),math.log(90),u).item()); st=span/N_; 
    if st>=1:
        e0=(c+np.linspace(-span/2,span/2,N_+1)).astype(int); hi=np.array([x[a:max(b_,a+1)].max() for a,b_ in zip(e0[:-1],e0[1:])]); lo=np.array([x[a:max(b_,a+1)].min() for a,b_ in zip(e0[:-1],e0[1:])]); X=np.linspace(-6.4,6.4,N_); wd=.066
    else: i0=np.arange(int(c-span/2),int(c+span/2)+1); X=(i0-c)/span*12.8; hi=np.maximum(x[i0],0); lo=np.minimum(x[i0],0); wd=min(.55*12.8/span,.10)
    if span<4*N_: g_=np.abs(x[int(c-span/2):int(c+span/2)+2]).max(); hi=hi/g_*lerp(1,1.,1); lo=lo/g_
    A=2.05; h=np.maximum((hi-lo)*A,.05); boxes(d,np.c_[X,3.05+(hi+lo)/2*A,0*X],np.c_[np.full(len(X),wd),h,np.full(len(X),.55)],np.array([CB*(.86+.24*((i%2)))for i in range(len(X))])); bx(d,(0,3.05,-.34),(13.2,.035,.05),(1,.95,.85),.0,layer=FLAT)
    q=W('forty eight')-T0
    if t>q: kk=back((t-q)/.3); addtext(d,'48,000 a second',(0,.62,1.5),.80*kk,Yl,depth=.12)
    e=lerp((-1.5,3.6,9.2),(.5,3.3,8.6),t/D); return F.go(w,e,(0,2.75,0),44,[(d,True)])
# ------------------------------------------------ two clicks in a small room, added up by hand
@world
def world_sums(R): return stage(R,'#7a3a52','#873f5a',(.66,.46,.50))
UN_=1.55; IN=[1,.5]; HR=[1,.5,.25]; NM={1:'1',.5:'1/2',.25:'1/4',.125:'1/8'}; COLX=[-2.7,-.9,.9,2.7]; CA=np.array((.16,.74,.95)); C2=np.array(hexc('#ff8a4a')); CR=np.array(hexc('#ffd63d'))
def two_and_room(F,t,T,D):
    w=F.world('sums'); d=Mesh(); T0=T-t; a,b_,c,r_=W('one loud')-T0,W('and one half')-T0,W('in a room')-T0,W('three echoes')-T0; H_=2.3
    for x,v,k,col in ((-4.4,1,a,CA),(-3.1,.5,b_,C2)):
        if t>k: h=H_*v; y=3.0*(1-min(1,(t-k)/.22))**2; block(d,(x,.02+y,.6),.95,h*back(.35+(t-k)/.3),.95,col); addtext(d,NM[v],(x,h+.25+y,.7),.55,(1,1,1),depth=.08) if t>k+.2 else None
    if t>a: addtext(d,'two clicks',(-3.75,.12,1.75),.46*back((t-a)/.3),(1,1,1),depth=.07)
    if t>c: 
        q=ss(c,c+.6,t); 
        for sx in (0,5.0): P,F_,N=tube([(1.0+sx,.05,-.9),(1.0+sx,.05+3.5*q,-.9)],.07,6); d.add(P,F_,N,col=CR,layer=FLAT)
        P,F_,N=tube([(1.0,3.55*q+.02,-.9),(3.5,3.55*q+.02+.9*q,-.9),(6.0,3.55*q+.02,-.9)],.07,6); d.add(P,F_,N,col=CR,layer=FLAT); addtext(d,'the room',(3.5,.12,1.75),.46*back((t-c)/.3),CR,depth=.07)
    for i,v in enumerate(HR):
        k=r_-.1+.28*i
        if t>k: block(d,(2.1+1.4*i,.02,.4),.95,H_*v*back((t-k)/.3)+.01,.95,CR); addtext(d,NM[v],(2.1+1.4*i,H_*v+.22,.5),.50,(1,1,1),depth=.08) if t>k+.2 else None
    e=lerp((-.8,2.8,10.4),(.7,2.7,9.9),t/D); return F.go(w,e,(.45,1.85,0),44,[(d,True)])
def addup(F,t,T,D):
    """first click's copy, second click's copy one step later, then every column stacks"""
    w=F.world('sums'); d=Mesh(); T0=T-t; a,b_,l,c=W('The first click')-T0+.3,W('The second gets')-T0+.2,W('one step later')-T0-.2,W('Add up')-T0; H_=1.55; dr=ss(c,c+.45,t); z1,z2=-1.1,1.0
    for i in range(3): # row one, at the back
        k=a+.35*i
        if t>k: y=2.5*(1-min(1,(t-k)/.22))**2; z=lerp(z1,0,dr).item(); block(d,(COLX[i],.02+y,z),1.1,H_*HR[i],1.0,CA)
    sh=ss(l,l+.4,t); 
    for i in range(3): # row two: half as loud, one step later
        k=b_+.35*i
        if t>k: v=.5*HR[i]; x=lerp(COLX[i],COLX[i+1],sh).item(); base=H_*HR[i+1] if i+1<3 else 0.; y=2.5*(1-min(1,(t-k)/.22))**2; z=lerp(z2,0,dr).item(); y2=lerp(0,base+.02,ss(c+.25,c+.7,t)).item()+1.6*math.sin(np.pi*min(1,max(0,(t-c)/.7)))*(t<c+.7); block(d,(x,.02+y+y2,z),1.1,H_*v,1.0,C2)
    if dr>.9:
        for i,v in enumerate((1,1,.5,.125)):
            k=c+.75+.22*i; k=min(k,D-.9+.12*i)
            if t>k: addtext(d,NM[v],(COLX[i],H_*v+.28,.2),.66*back((t-k)/.25),(1,1,1),depth=.10)
    else:
        if t>a+.9: [addtext(d,NM[HR[i]],(COLX[i],H_*HR[i]+.16,z1+.1),.40,(1,1,1),depth=.06) for i in range(3)]
        if t>b_+.9: [addtext(d,NM[.5*HR[i]],(lerp(COLX[i],COLX[i+1],sh).item(),.5*H_*HR[i]+.14,z2+.1),.36,(1,1,1),depth=.06) for i in range(3)]
    ks=c+1.7
    if t>ks and False: pass
    [bx(d,(x,.012,.0),(1.5,.02,4.2),(.98,.86,.76) if i%2 else (.88,.72,.66),.0,layer=FLAT) for i,x in enumerate((-3.6+1.8*0,)) if False]
    e=lerp((2.4,4.3,8.2),(.2,3.2,8.0),ss(0,c+.8,t)); return F.go(w,e,(0,1.05,0),44,[(d,True)])
def sigma(m,c,h,col,T_=None):
    """a sigma, since the type has none"""
    w_=h*.78; q=h*.15; sh=Polygon([(-w_/2,h/2),(w_/2,h/2),(w_/2,h/2-q*1.5),(w_/2-q*.8,h/2-q*1.5),(w_/2-q*.8,h/2-q),(-w_/2+q*1.75,h/2-q),(w_*.16,0),(-w_/2+q*1.75,-h/2+q),(w_/2-q*.8,-h/2+q),(w_/2-q*.8,-h/2+q*1.5),(w_/2,-h/2+q*1.5),(w_/2,-h/2),(-w_/2,-h/2),(-w_/2,-h/2+q*.8),(w_*.16-q*1.35,0),(-w_/2,h/2-q*.8)]).buffer(0); t=trimesh.creation.extrude_polygon(sh,.22*h*.8); m.tm(t,col=col,T=mat(V(*c)-V(0,0,.1)),layer=FLAT)
def onesum(F,t,T,D):
    """the columns squeeze into one line"""
    w=F.world('sums'); d=Mesh(); k0=T-t; X=eq(d,[('out[n]',CY,k0+.05),('=',Wt,k0+.3),('     ',Wt,k0+.3),('in[k]',C2*1.02,k0+.75),('×',Wt,k0+.95),('room[n − k]',CR,k0+1.1)],.86,(-.0,2.45,.4),T) if False else None
    A=lambda a:back((t-a)/.3) if t>a else 0
    for tx,x,a,col in (('out[n]',-5.15,.05,CY),('=',-3.45,.25,Wt),('in[k]',-.35,.70,C2),('×',1.05,.85,Wt),('room[n−k]',4.05,1.0,CR)):
        if t>a: addtext(d,tx,(x,2.25,.4),.86*A(a),col,depth=.16)
    if t>.45: sigma(d,(-2.25,2.55,.4),1.55*A(.45),(1,1,1)); addtext(d,'every click',(-2.25,1.18,.45),.30*A(.6),(1,1,1),depth=.05)
    for i,(v,v2) in enumerate(((1,0),(.5,.5),(.25,.25),(0,.125))):
        x=-1.2+.8*i; q=1-ss(.0,.55,t); 
        if q>.03: block(d,(COLX[i]*q,.02,0),1.1*q,1.55*v*q+.01,1.*q,CA) if v else None; block(d,(COLX[i]*q,.02+1.55*v*q,0),1.1*q,1.55*v2*q+.01,1.*q,C2) if v2 else None
    e=lerp((-.4,2.9,11.2),(.2,2.7,10.6),t/D); return F.go(w,e,(0,2.25,0),44,[(d,True)])
# ------------------------------------------------ the pour
def _pour():
    r=np.random.default_rng(21); n=2600; t=np.sort(6.2+2.25*r.random(n)**.62); a=r.uniform(0,6.283,n); q=5.6*np.sqrt(r.random(n)); x,z=q*np.cos(a),q*np.sin(a)-1.; hm={}; y=np.zeros(n); sz=r.uniform(.16,.34,n)
    for i in range(n): k=(int(x[i]//.42),int(z[i]//.42)); b_=hm.get(k,0.); y[i]=b_; hm[k]=b_+sz[i]*.92*(1.6-1.2*q[i]/5.6)
    return t,np.c_[x,y,z],sz
PO=_pour(); _rf=np.random.default_rng(9); FI=[(3.2+i*.05,V(-4.9+.2*i+0*.1,0,1.2*math.sin(i*.9)-.4),.25+.75*_rf.random()) for i in range(50)]
def pour(F,t,T,D):
    """2 clicks, 50 clicks, every click: then it is a voice"""
    g=s.gaps[1]; u=T-g['t0']; w=church(F,False); d=Mesh(); st=Mesh(); v=u-g['voice']; dim=1-.45*ss(0,.8,t)*(1-ss(-.05,.25,v)); H0=1.5
    if v<.0 and u<g['fifty']-.25:
        for j,(x,a) in enumerate(((-1.6,1.),(-.2,.5))):
            for i,h in enumerate((1,.5,.25)):
                k=g['two']+.42*j+.42*i*1.; 
                if u>k: y=2.6*(1-min(1,(u-k)/.16))**2; block(d,(x+1.4*i-.4*0,.05+y+(.0 if j==0 else H0*[.5,.25,0][i]),.5),1.0,H0*a*h,1.0,CA if j==0 else C2)
    if v<0 and u>g['fifty']-.25:
        A=[q for q in FI if u>q[0]-.18]; C=[];S_=[]
        for ta,p,a in A:
            y=max(0,(ta-u))**1*16; C.append(p+V(0,.05+a*.9+y,0)); S_.append((.16,1.8*a,.5))
        if u<g['more']+.8: boxes(d,C,S_,np.array([CB*(.8+.3*(i%2)) for i in range(len(C))])) 
    if u>g['more']-.35 and v<.5:
        tt,P,sz=PO; on=tt<u+.42; y=np.maximum(0,(tt[on]-u))*22; q=P[on].copy(); q[:,1]+=.05+sz[on]/2+y; rs=1-ss(.05,.5,v); boxes(d,q*V(1,rs,1),np.c_[sz[on],sz[on],sz[on]],np.array([CB*(.72+.45*((i*7)%5)/4) for i in range(on.sum())])*(1. if v<0 else 1.2),oid=None if on.sum()<500 else newid())
    if v>-.02:
        pv=paths(w,'pv',V(0,1.8,-.5),230,10,8); rays(d,pv,v*15.,3.0,.12,CY,150,jit=5.); [ring(d,(0,2.+v*3.2-j*1.3,-.5),2.2+.55*min(v*3.2-j*1.3,14),.07,(0,1,0),np.array(CY)*(1-.09*j),64) for j in range(9) if 0<v*3.2-j*1.3<19]; burst(d,V(0,2.2,.4),v/.5,3.2,22,w=.13)
    lab=None
    if u<g['fifty']-.25: lab='2 clicks'
    elif u<g['more']-.3: lab='50 clicks'
    elif v<-.05: lab='every click'
    zf=ss(g['more']-.6,g['voice'],u);
    if lab: addtext(st,lab,(0,.45,lerp(3.9,6.6,zf).item()),.62,(1,1,1),depth=.09)
    vv=ss(0,6.5,v); e=lerp((.8,2.4,8.6),(.4,4.0,12.6),zf) if v<0 else lerp((.4,4.0,12.6),(-1.6,5.2,17.0),vv); f=lerp((0,1.7,0),(0,3.0,-1),zf) if v<0 else lerp((0,3.0,-1),(0,10.2,-3),vv); im=F.go(w,e,f,50 if v<0 else lerp(50,64,vv).item(),[(d,v<.5),(st,True)],TP=(1.,8.,6.) if v<0 else (0,9.,2.),TR=26. if v<0 else 40.,TC=(1.05,.95,.72) if v<0 else (.70,1.10,1.25),desat=0. if v<0 else .55); 
    return im if v<0 else im
def empty(F,t,T,D):
    """nobody there: only the sound, still going"""
    w=church(F,False); d=Mesh(); pv=paths(w,'pv',V(0,1.8,-.5),230,10,8); g=s.gaps[1]; u=T-(g['t0']+g['voice']); k=max(.35,1-(u-8.4)/9); rays(d,pv[:int(200*k)],26+((u*9)%90),2.4,.10*k,CY,None,jit=6.); e=lerp((-3.8,1.7,14.),(-5.6,2.6,18.2),t/D); return F.go(w,e,(0,8.4,-4),66,[(d,False)],desat=.55,TC=(.62,1.02,1.18),TP=(0,8.,2.),TR=36.)
def tinychurch(m,c,s_,k=1.):
    c=V(*c); st=np.array(hexc('#e6a878')); ld=np.array(hexc('#7f8fc0')); q=np.linspace(0,np.pi/2,7); bx(m,c+V(0,.22*s_,0),(.70*s_,.44*s_,.60*s_),st,.0,layer=FLAT); lat(m,[(.30*s_,0),(.30*s_,.12*s_)],c+V(0,.44*s_,0),(1.,.9,.6),16,layer=FLAT); lat(m,[(.31*s_*math.cos(t),.24*s_*math.sin(t)) for t in q],c+V(0,.56*s_,0),lerp(ld,CB,k),16,layer=FLAT); [lat(m,[(.17*s_*math.cos(t),.14*s_*math.sin(t)) for t in q],c+V(sx*.33*s_,.40*s_,0),ld,12,layer=FLAT) for sx in(-1,1)]
def forty8(F,t,T,D):
    """convolution, forty eight times over"""
    w=F.world('ivory'); d=Mesh(); T0=T-t; k=W('California')-T0-.4; a=W('convolution')-T0; 
    if t>a-.1: addtext(d,'convolution',(0,5.0,-1.6),1.05*back((t-a+.1)/.35),CY,depth=.18)
    kn=W('forty eight',1)-T0 if ' '.join(s.key).count('forty eight')>1 else k; n=0
    for j in range(6):
        for i in range(8):
            q=(t-k-.028*(i+8*j))/.3
            if q>0: b_=.5+.5*math.sin(t*6-i*.8-j*.6); c=V(-5.25+1.5*i,.12+0*j,-2.2+1.05*j); tinychurch(d,c,1.12*back(q)+.001,b_); ph=((t*1.1+i*.31+j*.17)%1); dart(d,[c+V(0,.95,0),c+V(0,2.1,0)],ph*1.5-.4,ph*1.5,.035)
    if t>kn: addtext(d,'× 48',(4.9,3.5,-.6),.80*back((t-kn)/.3),Yl,depth=.12)
    e=lerp((-.8,5.4,9.4),(.4,5.0,9.0),t/D); return F.go(w,e,(0,2.75,-.6),48,[(d,True)])
def trillion(F,t,T,D):
    w=F.world('sums'); d=Mesh(); T0=T-t; k=W('almost two')-T0; u=ss(-.1,k+.9,t); v=1.0*10**(2+10.25*u) if t<k+.9 else 0; tx=f'{int(v):,}' if t<k+.6 else 'almost 2 trillion'; n_=len(tx); addtext(d,tx,(0,3.0,0),min(1.12,12.2/(n_*.62)),CY if t<k+.6 else Yl,depth=.18); addtext(d,'multiplications a second',(0,1.75,.4),.60*back(t/.3)+.001,(1,1,1),depth=.09); r=np.random.default_rng(int(two(t)*12))
    for i in range(46): x=r.uniform(-7.5,7.5); y=.3 if False else r.uniform(4.4,6.6); addtext(d,'×',(x,y,-2.6+r.random()),r.uniform(.18,.42),np.array(CB)*r.uniform(.5,1.),depth=.05) if i<6+40*u else None
    e=lerp((-.7,2.9,9.4),(.3,2.9,8.8),t/D); return F.go(w,e,(0,2.75,0),44,[(d,True)])
KK=' '.join(s.key)
SH=[(0,freeze),(W('A balloon pop')-.1,keys),(W('So everything')-.1,everyecho),(W('And if you zoom')-.1,ribbon),(W('So take two')-.1,two_and_room),(W('The first click')-.1,addup),(W('Now do that')-.1,onesum),(G(1)-.05,pour),(W("That's a voice")-.1,empty),(W("It's called")-.1,forty8),(W('Done the slow')-.1,trillion)]
REEL=Reel(9,SH,[],notes=[(G(0,'pop')+.1,G(0,'t1'),'our computer recreation of the church'),(G(1,'voice')+.2,G(1,'t1'),'our computer recreation of the church')])
