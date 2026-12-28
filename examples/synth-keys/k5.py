"""Scene 5: nobody on the end of the wire"""
from kk import *
import k2,k4
s=S4(5); W=s.w; d_=s.d
BUC=dict(k1.MB); USS=k4.USS
def kn(m,c,r,a,hot=0.,col='#2a2438'):
    """a knob on a panel facing +z"""
    q=Mesh(); lat(q,[(0,0),(r*1.08,0),(r,r*.55),(r*.75,r*.68),(0,r*.68)],(0,0,0),np.array(hexc(col))*(1-hot)+np.array(GR)*hot,22,R=rot((1,0,0),np.pi/2),layer=FLAT); d=V(math.sin(a),math.cos(a),0); bx(q,d*r*.45+V(0,0,r*.70),(r*.17,r*.85,.03),CRM if hot<.5 else INKP,.0,R=rot((0,0,1),-a),layer=FLAT)
    for i in range(9): b_=-2.3+4.6*i/8; bx(q,(r*1.35*math.sin(b_),r*1.35*math.cos(b_),.01),(r*.07,r*.20,.015),INKP,.0,R=rot((0,0,1),-b_),layer=FLAT)
    m.merge(q,mat(c))
ang=lambda n: (n-68.5)*.36
def seq(m,d,n,vals,cur=-1,sp=.60,r=.19,c=(0,0,0),yh=1.05,on=1.,R_=None):
    """a row of knobs, a lamp over each one"""
    q=Mesh(); g=Mesh(); Wd=n*sp+.30; bx(q,(0,0,-.16),(Wd,yh,.30),hexc('#e8e4d8'),.02,layer=FLAT); bx(q,(0,0,-.17),(Wd+.12,yh+.12,.26),hexc('#7a4326'),.02,layer=6); [bx(q,(0,sy*(yh/2-.05),-.002),(Wd-.06,.035,.02),hexc('#4f7fb8'),.0,layer=FLAT) for sy in(-1,1)]
    for i in range(n):
        x=-(n-1)*sp/2+sp*i; h=1. if i==cur and on>.5 else 0.; kn(q,(x,-.10,.0),r,ang(vals[i%len(vals)]),h); (g if h else q).merge(_lamp(h),mat((x,.32,.02)))
    m.merge(q,mat(c,R_)); mg(d,g,mat(c,R_)); return [-(n-1)*sp/2+sp*i for i in range(n)]
def mg(a,b_,T): a.merge(b_,T) if b_.v else None
def _lamp(h): 
    q=Mesh(); ico(q,(0,0,.02),(.075,.075,.06),(1.,.96,.62) if h else (.45,.36,.34),2,emis=2 if h else 0,**({} if h else dict(layer=FLAT))); return q
YN=lambda n: 2.02+.115*(n-63)
SQ=TUNE; 
def off(F,t,T,D):
    """the hand goes away and the wire finds somewhere else to go"""
    w=F.world('indigo'); m=Mesh(); d=Mesh(); a=W('take')-.10; b_=W('OFF')-.05; PC=V(-2.0,.62,1.0); PR=rot((1,0,0),.20); up=float(ss(b_-.35,b_+.35,T)); on={} if up>.15 else {5:1.}; plates(m,mat(PC,PR,2.2),12,on); bx(m,(-2.0,.17,.6),(3.8,.34,.9),hexc('#4a3a4a'),.02,layer=FLAT); fp=PC+PR@(V(k4.platex(5),.03,-.12)*2.2)+V(.2*up,1.1*up,2.2*up); fd=(.02,-.05,-1.); bighand(m,k4.tip(fp,fd,2.3),fd,(0,-1.,.25),2.3,'c',.35,'#4f8f6a',arm=4.8)
    xs=seq(m,d,8,SQ,-1,.44,.15,(2.0,.98,.1),1.05); bx(m,(2.0,.22,.0),(3.7,.44,.7),hexc('#4a3a4a'),.02,layer=FLAT)
    u=float(ss(b_+.10,b_+.75,T)); A_=V(-1.0,.72,.05); B_=V(.32,1.10,.20); e_=lerp(A_,B_,u)+V(0,1.0*math.sin(np.pi*u),.5*math.sin(np.pi*u)); S0=V(0,3.05,-1.2); P=curve([S0,V(-.3,2.4,-.6),lerp(V(-.8,1.6,-.2),V(-.2,1.7,-.1),u),e_+V(-.10,.32,.10),e_],14); gwire(d,P,.035,1.); jack(m,e_,(-.1,-1,-.1),.55); bx(m,(0,3.15,-1.35),(1.35,.62,.35),(.35,.33,.42),.03,layer=FLAT); txt(m,'voltage',(0,3.15,-1.14),.26,GR)
    if up<.15: ico(d,fp,(.17,.06,.17),GR,2,emis=2)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-1.4,2.3,6.2),(.3,2.2,6.8),e),lerp((-1.0,1.25,0),(.1,1.45,0),e),42,[(m,True),(d,False)]),.5)
def stepsof(T):
    """which knob the light is on, and since when"""
    ts,tf=d_['slow'],d_['fast']
    if T>=tf-.02: i=int(max(0,(T-tf-.02))//.1125); return (i%8,T-tf-.02-i*.1125,i) if T<tf+8.12 else (-1,9,72)
    if T>=ts-.02: i=int(max(0,(T-ts-.02))//.47); return (i,T-ts-.02-i*.47,i) if i<8 else (-1,9,8)
    return None
def row(F,t,T,D):
    """sixteen knobs, one light"""
    w=F.world('teal'); m=Mesh(); d=Mesh(); six=W('sixteen')-.35; lr=W('light')-.10; vals=[SQ[i%8]+(0 if i<8 else (2,-3,4,0,-5,3,-1,5)[i-8]) for i in range(16)]; n=16; cur=-1
    if T>lr: u=(T-lr)/.21; cur=int(u)%16
    xs=seq(m,d,16,vals,cur,.60,.20,(0,.95,.1)); bx(m,(0,.20,.0),(9.6,.42,.7),hexc('#4a3a4a'),.02,layer=FLAT)
    g=pop(T,W('voltage')-.15)
    if g>.03: 
        for i in range(16): k=pop(T,W('voltage')-.20+.03*i); h=(vals[i]-60)*.13*k; bx(d if i==cur else m,(xs[i],1.62+h/2,.0),(.28,max(h,.01),.2),np.array(GR)*(.55 if i!=cur else 1.),.0,layer=FLAT,emis=2 if i==cur else 0)
        txt(d,'volts',(xs[0]+.20,3.35,.0),.50,GR,g)
    e=ss(0,D,t); return bloom(F.go(w,lerp((-3.6,1.9,5.2),(.0,2.5,9.4),min(1,e*1.6)),lerp((-2.9,1.25,0),(0,1.55,0),min(1,e*1.6)),42,[(m,True),(d,False)]),.4)
def eight(F,t,T,D,fast=False):
    """eight of them, and the note each one throws up"""
    w=F.world('teal' if not fast else 'indigo'); m=Mesh(); d=Mesh(); st=stepsof(T); st=None if fast and T<d_['fast']-.02 else st; vals=list(SQ); tf=d_['fast']; tu=tf+4.5
    ch=float(ss(tu,tu+.35,T)); vals[3]=SQ[3]+(78-SQ[3])*ch if fast else SQ[3]; land=W('Every')-.05; cur,since,i=(st if st else (0,T-land,0) if T>land and not fast else (-1,9,-1))
    if fast and st is None:
        # it reaches the end, and goes back
        be=W('end',1)-.05; bk=W('BACK')-.05; 
        if T<be: cur=int(np.clip(7-(be-T)/.30,0,7)); 
        elif T<bk: cur=7
        elif T<W('speed'): cur=int((T-bk)/.30)%8
        else: u=T-W('speed'); cur=int(u/.30*(1+.55*u))%8+0 if T<tf-.35 else -1
        since=9
    xs=seq(m,d,8,vals,cur,.78,.25,(0,.95,.1),1.15); bx(m,(0,.18,.0),(6.6,.38,.7),hexc('#4a3a4a'),.02,layer=FLAT)
    for n_ in(64,76): bx(m,(0,YN(n_)-.0,-.9),(7.2,.02,.02),(.42,.52,.62),.0,layer=FLAT)
    if st or (not fast and T>W('hear')-.05):
        for j in range(8):
            if st and fast: tj=(i-j)//8*8+j; age=(T-tf-.02)-tj*.1125; ok=tj>=0
            elif st: age=T-d_['slow']-.02-.47*j; ok=age>=0
            else: age=T-W('hear')+.05; ok=j==0 and T<d_['slow']-.3
            if not ok or age<0: continue
            k=min(back(age/.10),1.25)*(1. if not fast else float(np.clip(1.15-.55*age/.9,.35,1.1))); y=YN(vals[j]); cl=np.array(CY)*(1 if age<.5 else .85); bnote(d,(xs[j],y,-.1),.17,k,tuple(cl),1.35); cyl(m,(xs[j],1.62,-.1),(xs[j],y-.12,-.1),.012,.012,(.35,.50,.58),6,layer=FLAT)
            if age<.4: ring(d,(xs[j],y,.0),.24+.9*age,.03*(1-age/.4),(0,0,1),CY,36)
    if fast:
        # the way back: an arrow that loops from the last knob to the first
        k=float(ss(W('BACK')-.1,W('BACK')+.35,T)); 
        if k>.02: P=curve([(xs[7]+.05,.28,.75),(xs[7]+.40,.08,1.3),(0,.05,1.75),(xs[0]-.40,.08,1.3),(xs[0]-.05,.28,.75)],24); L=max(2,int(len(P)*k)); Pt,F_,N=tube(P[:L],.045,7); d.add(Pt,F_,N,col=Yl,emis=1); dv=norm(P[L-1]-P[L-2]); cyl(d,P[L-1],P[L-1]+dv*.26,.13,.005,Yl,14)
        if tu-.45<T<tu+.9:
            h=float(ss(tu-.45,tu-.05,T)*(1-ss(tu+.45,tu+.85,T))); fp=V(xs[3]+.10,.86-.0,.42)+V(.5*(1-h),-1.0*(1-h),2.0*(1-h)); fd=norm(V(-.15,.12,-1)); bighand(m,fp-fd*.36,fd,(-.8,-.5,-.1),2.3,'c',.75,'#4f8f6a',arm=3.6)
    e=ss(0,D,t); 
    if fast: return bloom(F.go(w,lerp((1.9,2.4,6.6),(0,2.5,7.4),min(1,e*2)),lerp((.6,1.5,0),(0,1.65,0),min(1,e*2)),42,[(m,True),(d,False)]),.35)
    return bloom(F.go(w,lerp((-1.6,2.0,5.8),(0,2.45,7.3),e),lerp((-.9,1.4,0),(0,1.65,0),e),42,[(m,True),(d,False)]),.4)
def eightf(F,t,T,D): return eight(F,t,T,D,True)
def blades(F,t,T,D):
    """sixteen cuts he won't have to make"""
    w=F.world('brick'); m=Mesh(); d=Mesh(); a=W('save')-.35; lat(m,[(0,0),(.95,0),(1.12,1.55),(1.05,1.55),(.90,.06),(0,.06)],(0,0,0),(.55,.60,.66),36,layer=FLAT); [ring(m,(0,y,0),.97+.11*y,.02,(0,1,0),(.40,.44,.5),40) for y in(.35,.75,1.15)]; r=np.random.default_rng(3); sh=shapely.box(-.42,-.24,.42,.24).difference(shapely.unary_union([shapely.box(-.24,-.035,.24,.035),shapely.Point(-.27,0).buffer(.06),shapely.Point(.27,0).buffer(.06)])) if hasattr(shapely,'unary_union') else shapely.box(-.42,-.24,.42,.24).difference(shapely.union_all([shapely.box(-.24,-.035,.24,.035),shapely.Point(-.27,0).buffer(.06),shapely.Point(.27,0).buffer(.06)])); g=trimesh.creation.extrude_polygon(sh,.022); nn=0
    for i in range(16):
        u=T-a-.135*i; q=Mesh(); q.tm(g,col=(.84,.87,.92),layer=FLAT)
        if u<0: x=-2.55+.34*i; y=3.15+.05*math.sin(t*3+i); R_=rot((0,1,0),.25)@rot((0,0,1),1.57); p=V(x,y,.2)
        else:
            f=min(1,u/.55); nn+=u>.5; x0=-2.55+.34*i; p=V(x0*(1-f)+r.uniform(-.4,.4)*f,3.15+1.2*f*(1-f)*1.4-2.4*f*f,.2*(1-f)); R_=rot((.4,1,.3),9*f+i)@rot((0,0,1),1.57)
            if u>.62: continue
        m.merge(q,mat(p,R_,.78))
    if nn: k=1+.15*math.exp(-((T-a-.5)%.135)*20); board3(d,str(nn),(0,.82,1.13),.62,Yl)
    e=ss(0,D,t); return F.go(w,lerp((-1.2,2.5,6.6),(.6,2.4,6.0),e),lerp((0,1.75,0),(0,1.7,0),e),42,[(m,True),(d,False)])
def dance(F,t,T,D):
    """bend the row into a ring and people show up"""
    w=F.world('rose'); m=Mesh(); d=Mesh(); bt=60/142; ph=t/bt; cur=int(ph*4)%8 if T>0 else 0; bend_=float(ss(W("That's")-.1,W('SEQUENCER')-.05,T)); n=8; Rg=1.35
    for i in range(n):
        a=np.pi/2+2*np.pi*(i+.0)/n; P0=V(-2.45+.70*i,.30,.4); P1=V(Rg*math.cos(a),.30,Rg*math.sin(a)*1.); u=back(bend_) if bend_<1 else 1.; p=P0*(1-u)+P1*u; h=1. if i==cur else 0.; q=Mesh(); g=Mesh(); bx(q,(0,-.10,0),(.62,.22,.62),hexc('#e8e4d8'),.02,layer=FLAT); k_=Mesh(); kn(k_,(0,0,0),.20,ang(SQ[i]),h); q.merge(k_,mat((0,.02,.05),rot((1,0,0),-np.pi/2))); (g if h else q).merge(_lamp(h),mat((0,.03,-.22),rot((1,0,0),-np.pi/2))); mg(m,q,mat(p)); mg(d,g,mat(p))
        if h: v=(ph*4)%1; ring(d,p+V(0,.25,0),.25+.55*v,.035*(1-v),(0,1,0),CY,40)
    dn=W('dance')-.5; CL=['#3f7fd0','#e8562f','#2f8f6a','#e0a030','#8a5ab0','#d85a7a','#3aa0a0','#c8c03a']; up=int(math.floor(ph))%2; f=ph%1
    for i in range(8):
        k=pop(T,dn+.07*i)
        if k<.05: continue
        a=np.pi/2+2*np.pi*(i+.5)/8; p=V(2.65*math.cos(a),0,2.55*math.sin(a)); yw=math.atan2(-p[0],-p[2]); s_=(up+i)%2; bob=.10*abs(math.sin(np.pi*f)); lf=.16*(f<.5); fr=dict(feet=((-.12,rd(lf) if s_ else 0,.05),(.12,0 if s_ else rd(lf),.05)),wr=((-.34,1.25 if s_ else 1.0,.22),(.34,1.0 if s_ else 1.25,.22))); P3(m,p+V(0,bob*.4,0),yw+.25*(1 if s_ else -1)*0,1.15*min(k,1.1),fit=('tee','dress','shirt')[i%3],col=CL[i],col2='#2f3350' if i%3!=1 else CL[i],hair=('short','bun','long','afro' if False else 'short')[i%4],haircol=('#2a1c1a','#c8803f','#5d3230','#231a1a')[i%4],skin='abcd'[i%4],**fr)
    txt(d,'sequencer',(0,3.35,-1.4),.62,Yl,pop(T,W('SEQUENCER')-.05))
    e=ss(0,D,t); return bloom(F.go(w,lerp((-.6,3.1,6.6),(.8,3.7,7.9),e),lerp((0,1.05,.2),(0,1.15,0),e),42,[(m,True),(d,False)]),.3)
PIP={1:[(0,0)],2:[(-1,-1),(1,1)],3:[(-1,-1),(0,0),(1,1)],4:[(-1,-1),(1,1),(-1,1),(1,-1)],5:[(-1,-1),(1,1),(-1,1),(1,-1),(0,0)],6:[(-1,-1),(1,1),(-1,1),(1,-1),(-1,0),(1,0)]}
def _die():
    q=Mesh(); bx(q,(0,0,0),(1,1,1),(1.,.97,.90),.10,layer=FLAT)
    for n_,R_ in((1,np.eye(3)),(6,rot((0,1,0),np.pi)),(2,rot((0,1,0),np.pi/2)),(5,rot((0,1,0),-np.pi/2)),(3,rot((1,0,0),np.pi/2)),(4,rot((1,0,0),-np.pi/2))):
        for a,b_ in PIP[n_]: p=R_@V(a*.25,b_*.25,.5); e_=np.abs(R_@V(1,1,.18))*.09; ico(q,p,tuple(e_),RD if n_==1 else INKP,2,layer=FLAT)
    return q
DIE=_die()
def unc(m,d,c,s,t,cut,a=0.,tape=0):
    """the box that rolls dice"""
    q=Mesh(); bx(q,(0,1.95,-.6),(2.9,.10,1.3),hexc('#7a4326'),.01,layer=6); bx(q,(0,.05,-.6),(2.9,.10,1.3),hexc('#7a4326'),.01,layer=6); [bx(q,(sx*1.40,1.0,-.6),(.10,1.9,1.3),hexc('#7a4326'),.01,layer=6) for sx in(-1,1)]; bx(q,(0,1.0,-1.2),(2.8,1.9,.08),hexc('#4a3038'),.0,layer=FLAT); P=Mesh(); bx(P,(0,.95,0),(2.72,1.82,.06),hexc('#e8e4d8'),.01,layer=FLAT); bx(P,(0,1.62,.03),(2.5,.34,.03),hexc('#4f7fb8'),.0,layer=FLAT); addtext(P,'UNCERTAINTY',(0,1.53,.05),.235,(1.,.98,.92),depth=.02); bigknob(P,(-.45,.72,.03),.38,a); [ring(P,(.75,.45+.32*j,.04),.08,.03,(0,0,1),(.45,.42,.46),20) for j in range(3)]; q.merge(P,mat((-3.0*cut*0,0,.03),rot((1,0,0),1.75*cut))) if cut<.99 or True else None
    m.merge(q,mat(c,None,s))
def rolls(m,c,s,t,rate=1.):
    for j,(ph,x0) in enumerate(((0,-.55),(.45,.55))):
        u=(t*rate*1.15+ph); n_=int(u); f=u-n_; r=np.random.default_rng(n_*7+j); y=.10+.21*1.0+ .95*4*f*(1-f)*(.5 if f>.62 else 1) if False else .33+1.0*4*f*(1-f)*.75; ax=norm(r.normal(size=3)); m.merge(DIE,mat(V(*c)+V(x0+.28*math.sin(u*2.1+j),y,-.55)*s,rot(tuple(ax),u*7.),.44*s))
def random_(F,t,T,D):
    """slice it open, and there are two dice in there"""
    w=F.world('leaf'); m=Mesh(); d=Mesh(); ct=float(back((T-W('random')+.30)/.55)) if T>W('random')-.30 else 0.; ct=min(ct,1.06); unc(m,d,(-1.0,.0,.2),1.25,t,ct,-1.6+1.1*math.sin(t*1.3)); rolls(m,(-1.0,.0,.2),1.25,t,1.0); t0=d_['rand']; X0=1.55
    P=curve([(.85,.9,-.2),(1.2,.5,.3),(1.6,.5,.4),(2.0,.45,.3)],10); gwire(d,P,.03,.8)
    if T>t0:
        r=np.random.default_rng(12); N=r.integers(52,88,22)
        for i in range(22):
            age=T-t0-.15*i
            if age<0: continue
            x=X0+.0+(3.0*((i%11)/10)); 
            if i<int((T-t0)/.15)-9: continue
            y=.95+.055*(N[i]-52); bnote(d,(x,y,.1),.15,min(back(age/.08),1.2)*float(np.clip(1.5-age,.0,1)),CY,1.2); [ring(d,(x,y,.2),.2+.9*age,.028*(1-age/.35),(0,0,1),CY,30) for _ in(0,) if age<.35]
    k=pop(T,W('UNCERTAINTY')-.05); txt(d,'a source of uncertainty',(.75,3.62,-.4),.46,Yl,k) if k>.03 else None
    e=ss(0,D,t); a_=ss(W('He called')-.3,W('He called')+.8,T).item(); return bloom(F.go(w,lerp(lerp((-.9,1.9,5.0),(-.8,1.8,4.6),e),(.9,2.2,7.2),a_),lerp((-1.0,1.2,0),(.75,1.75,0),a_),42,[(m,True),(d,False)]),.35)
def three(F,t,T,D):
    """three of his machines arrive in New York"""
    w=F.world('columbia'); m=Mesh(); d=Mesh(); a=W('three')-.35
    for i in range(3):
        u=float(np.clip((T-a-.17*i)/.24,0,1)); 
        if u<=0: continue
        q=Mesh(); c,J=cabinet('B',4,2,1.35,1.0); q.merge(c); g=Mesh(); cables(g,J,t,4,8+i,.8); q.merge(g); m.merge(q,mat((-1.12+1.12*i,.99+2.2*(1-u*u),-.05),None,.72))
    P3(m,(1.72,0,1.15),math.pi+.75,1.,**USS,hd=(rd(.12*math.sin(two(t)*2)),.1)); e=ss(0,D,t); return bloom(F.go(w,lerp((-1.0,1.85,4.5),(-.4,1.8,4.1),e),lerp((.0,1.45,0),(.15,1.45,0),e),42,[(m,True),(d,False)]),.3)
STU=[dict(fit='tee',col='#e8562f',col2='#2f3350',hair='long',haircol='#c8803f',skin='a'),dict(fit='shirt',col='#3f7fd0',col2='#3a3a30',hair='short',haircol='#231a1a',skin='d'),dict(fit='tee',col='#e0a030',col2='#2f3350',hair='bun',haircol='#5d3230',skin='c')]
def taped(F,t,T,D):
    """strip after strip, with the students leaning in"""
    w=F.world('columbia'); m=Mesh(); d=Mesh(); q=two(t); C=V(-.10,.97,.10); S=.50; unc(m,d,C,S,t,0.,-1.6+1.1*math.sin(t*.8)); a=W('TAPE',1)-.45; TS=[(-.05,1.18,.42),(.03,.92,-.38),(-.02,.60,.18),(.02,1.45,-.10),(0,.32,-.22),(.04,1.62,.10),(-.03,.78,.55)]; nx=0
    for i,(x,y,r_) in enumerate(TS):
        k=float(ss(a+.36*i,a+.36*i+.24,T)); 
        if k<.02: continue
        L=2.9*k; nx=i; bx(m,C+V(x-1.45*(1-k)*math.cos(r_),y-.0-1.45*(1-k)*math.sin(r_),.26+.014*i)*S,(L*S,.30*S,.02*S),np.array(hexc('#d9c48a'))*(1-.03*(i%2)),.0,R=rot((0,0,1),r_),layer=FLAT); last=(C+V(x+1.45*(2*k-1)*math.cos(r_),y+1.45*(2*k-1)*math.sin(r_),.30)*S)
    tg=last if T>a+.02 else C+V(.9,.8,.6)*S; p=V(.92,0,1.02); yw=math.pi+.62; hb=(rd(tg[0]),rd(tg[1]),rd(tg[2]+.05)); P3(m,p,yw,1.,**USS,chest=(0,1.26,.07),headp=(0,1.58,.13),hd=(rd(-.05),.16),wr=(loc(p,yw,hb),(.27,1.0,.25)))
    ln=float(ss(W('students')-.4,W('students')+.1,T)); 
    for i,k in enumerate(STU): p=V(-1.95+.46*i,0,1.25+.22*(i%2)); yy=math.pi-.75-.05*i; P3(m,p,yy,1.,**k,chest=(0,1.24,rd(.06+.12*ln)),headp=(rd(.05*math.sin(q*1.3+i)),rd(1.56+.03*(i%2)),rd(.12+.18*ln)),hd=(rd(.12*math.sin(q*1.1+2*i)),.12))
    e=ss(0,D,t); return bloom(F.go(w,lerp((.3,1.85,4.6),(-.35,1.75,3.7),e),lerp((-.2,1.45,.1),(-.2,1.45,.1),e),42,[(m,True),(d,False)]),.25)
def neither(F,t,T,D):
    """not the piano, not the dice"""
    w=F.world('mustard'); m=Mesh(); d=Mesh(); q=two(t); a,b_=W('piano')-.05,W('DICE')-.05; kbd(m,mat((-2.15,.92,.7),rot((0,1,0),.25)@rot((1,0,0),.45),1.75),2); bx(m,(-2.15,.40,.25),(2.0,.8,.6),hexc('#4a3a4a'),.02,R=rot((0,1,0),.25),layer=FLAT); bx(m,(2.15,.40,.25),(2.0,.8,.9),hexc('#4a3a4a'),.02,R=rot((0,1,0),-.25),layer=FLAT)
    for j,(x,yw) in enumerate(((1.75,.5),(2.55,1.1))): h=max(0,abs(math.sin((t*1.6+j*.4)*np.pi)))*.35*(T<b_+.2) ; m.merge(DIE,mat((x,.80+.32+h,.35+.1*j),rot((0,1,0),yw+t*.6*(T<b_))@rot((1,0,0),(.0 if T>b_ else t*4)),.60))
    P3(m,(0,0,.5),0.0,1.35,**USS,hd=(rd(.35*math.sin(q*5.2)*float(ss(a-.8,a-.5,T))),.03),face=0 if False else 1) if False else P3(m,(0,0,.6),math.pi,1.35,**USS,hd=(rd(.30*math.sin(q*5.2)),.03),wr=((-.02,1.12,.30),(.02,1.20,.27)),hands=(((.9,.2,.3),(0,-.2,1)),((-.9,.2,.3),(0,-.2,1))))
    for tt,x,z,yw in((a,-2.15,1.15,.25),(b_,2.15,1.05,-.25)):
        k=pop(T,tt)
        if k>.03: [bx(d,(x,1.35,z),(2.1*k,.20,.07),RD,.01,R=rot((0,1,0),yw)@rot((0,0,1),sx*.62),emis=2) for sx in(-1,1)]
    e=ss(0,D,t); return F.go(w,lerp((-.7,2.1,7.2),(.4,2.1,6.6),e),lerp((0,1.45,0),(0,1.4,0),e),42,[(m,True),(d,False)])
SH=[(0,off),(W('He builds')-.14,row),(W('Every')-.14,eight),(W('He was')-.12,blades),(W('But when')-.14,eightf),(W("That's a")-.12,dance),(W("He's")-.14,random_),(W('Columbia')-.14,three),(W('and the way')-.12,taped),(W('So he')-.14,neither)]
LAB=[(W('USSACHEVSKY')-.05,W('USSACHEVSKY')+2.4,'Vladimir Ussachevsky','the same guy who said to skip the keyboard')]
REEL=R4(5,SH,LAB)
