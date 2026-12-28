"""Scene 9: The headset"""
from v3 import *
from v3s6 import eqline
from v3s8 import dogpic,dogface,dogpart
s=S3(9); W=s.w
def cached(F,k,fn):
    if not hasattr(F,k): setattr(F,k,fn())
    return getattr(F,k)
def ours(F,t,T,D):
    """the dog cloud on the screen in someone's head"""
    p=cached(F,'dp9',lambda: dogpic(F)); w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; F.paint(SHEET,p); wire(d,w,t,.4); insheet(d,t); k=ss(W('OUR')-T0-.1,W('OUR')-T0+.2,q); P3(m,(.95,-1.02,-.8),1.0-1.25*float(k),1.25,**WK,wr=tuple(tuple(rd(v) for v in lerp((sx*.26,.92,.12),(sx*.38,1.15,.22),k)) for sx in(-1,1)),hands=(((-.5,.4,.7),(0,1,0)),((.5,.4,.7),(0,1,0))) if k>.5 else None,hd=(rd(.0),rd(-.22*(1-float(k)))),wide=.5*float(k),mouth=.2); e=lerp((2.2,.8,3.2),(-.3,1.0,12.2),ss(.3,D-.1,t)); return F.go(w,e,lerp((2.2,.75,-1.4),(0,.7,-.4),ss(.3,D-.3,t)),42,[(m,True),(d,False)])
@world
def world_campus(R):
    """brick buildings, trees and paving stones on a sunny day"""
    w=World(R); m=Mesh(); G=hexc('#8ac860'); m.add([(-40,-.02,-40),(40,-.02,-40),(40,-.02,20),(-40,-.02,20)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.zeros((4,2)),col=G,layer=107); r=np.random.default_rng(5); w.st=[]
    n=10
    for i in range(-n,n+1):
        for j in range(-16,9):
            x,z=i*.92+(.46 if j%2 else 0),j*.80; 
            if abs(x)>5.2+.8*math.sin(j*.7): continue
            c=np.array(hexc('#d8c4a4'))*r.uniform(.88,1.08); bx(m,(x,.02,z),(.86,.06,.74),c,.02,layer=FLAT); w.st.append((x,.05,z,r.random()))
    def build(x,z,wd,h,dp,c,fl,nw):
        bx(m,(x,h/2,z),(wd,h,dp),hexc(c),.0,layer=FLAT); bx(m,(x,h+.12,z),(wd+.4,.25,dp+.4),(.95,.92,.86),.0,layer=FLAT); zf=z+dp/2
        for a in range(nw):
            for b_ in range(fl): xx=x-wd/2+wd*(a+.5)/nw; yy=.95+(h-1.0)/fl*(b_+.35); bx(m,(xx,yy,zf+.02),(wd/nw*.60,(h-1.)/fl*.58,.06),(.95,.92,.86),.0,layer=FLAT); bx(m,(xx,yy,zf+.05),(wd/nw*.48,(h-1.)/fl*.46,.05),hexc('#7fc0dc'),.0,layer=FLAT)
        [ring(m,(x-wd/2+wd*(a+.5)/nw,.0,zf+.25),wd/nw*.42,.10,(0,0,1),(.95,.92,.86),30,0,np.pi) for a in range(nw)] if False else None
    build(-7.5,-15,9.,5.4,4.,'#c8684a',2,5); build(5.5,-18,13.,7.2,4.,'#d07a55',3,7); build(17,-11,6.,4.6,8.,'#c06045',2,3); build(-17,-9,6.,4.4,8.,'#cf7350',2,3)
    w.tr=[]
    for x,z,k in((-5.8,-7.5,1.),(6.6,-8.5,1.15),(9.4,-3.,1.05),(-9.2,-2.5,1.1),(1.2,-13,.9)): cyl(m,(x,0,z),(x,1.9*k,z),.20*k,.14*k,hexc('#7a4a34'),9); [ico(m,(x+a*k,2.6*k+b_*k,z+.1*c),1.05*k,np.array(hexc('#5fa850'))*c,2,angle=22) for a,b_,c in((-.75,0,1),(.75,.1,.95),(0,.75,1.1),(0,-.05,1.05))]; w.tr.append(V(x,2.8*k,z+1.15*k)); 
    w.bl=[(V(-7.5,3.0,-12.9),2.1,'#c8684a','#8a3a28'),(V(5.5,4.0,-15.9),2.8,'#d07a55','#8a4030')]; [cloud(m,(-20+18*i,12+1.6*(i%2),-38),3.6,i+4) for i in range(3)]; w.add(m); w.kw={**DAY,'bgA':hexc('#d5effa'),'bgB':hexc('#4a9fe8'),'ds':8.,'fade':60.}; w.light=dict(L=(-.45,.65,.65),center=(0,1,-3),size=30); return w
def campus(F,t,T,D):
    """a camera that looks everywhere at once"""
    w=F.world('campus'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; c=V(0,0,1.0); [cyl(m,c+V(0,1.05,0),c+V(.42*math.cos(a),.05,.42*math.sin(a)),.022,.022,(.2,.18,.24),8) for a in(.5,2.6,4.7)]; cyl(m,c+V(0,1.05,0),c+V(0,1.42,0),.025,.025,(.2,.18,.24),8); a0=t*1.6; bl=c+V(0,1.58,0); ico(m,bl,.18,hexc('#3a3246'),3,layer=FLAT)
    for i in range(6): a=a0+i*np.pi/3; g=V(math.cos(a),.0,math.sin(a)); ico(m,bl+g*.155,(.06,.06,.06),(.85,.88,.95),2,layer=FLAT); ico(m,bl+g*.19,(.04,.04,.04),(.1,.12,.2),2,layer=FLAT,gloss=1.2)
    k=ss(W('in every')-T0-.1,W('direction')-T0+.3,t)
    if k>0:
        for i in range(12): a=a0*.4+i*np.pi/6; g=V(math.cos(a),.12*math.sin(i*2.),math.sin(a)); u=(t*.8+i*.17)%1; dart(d,[bl+g*.3,bl+g*(1.5+2.0*k)],u*3-.6,u*3,.030,Yl)
    P3(m,(-1.7,.05,.3),.9,1.,fit='shirt',col='#ffc93c',col2='#3a4a68',hair='bun',haircol='#3a2620',skin='c',wr=((-.18,1.10,.26),(.18,1.10,.26)),hands=(((.4,.3,.8),(0,1,0)),((-.4,.3,.8),(0,1,0))),hd=(rd(.1*math.sin(q)),.15)); bx(m,V(-1.7,1.20,.3)+rot((0,1,0),.9)@V(0,0,.40),(.34,.03,.24),(.25,.22,.3),.01,R=rot((0,1,0),.9)@rot((1,0,0),.35),layer=FLAT)
    a=.5*math.sin(t*.35); e=lerp((2.0,1.7,6.2),(-.8,1.65,5.6),t/D); return F.go(w,e,(0,1.65,-2),50,[(m,True),(d,False)])
def headset(m,p,R_,sc=1.):
    """goggles and a strap, in the head's own space"""
    q=Mesh(); bx(q,(0,.016,.125),(.185,.098,.085),hexc('#2f2a3a'),.022,layer=FLAT); bx(q,(0,.016,.172),(.165,.078,.012),hexc('#8a90b8'),.006,layer=FLAT); a=np.linspace(-.35,np.pi+.35,26); P,F,N=tube(np.c_[.112*np.cos(a),.018+0*a,-.012-.118*np.sin(a)],.016,7); q.add(P,F,N,col=hexc('#2f2a3a'),layer=FLAT); a=np.linspace(0,np.pi*.95,18); P,F,N=tube(np.c_[0*a,.03+.135*np.sin(a),.10-.21*(1-np.cos(a))/2-.0],.013,7); q.add(P,F,N,col=hexc('#2f2a3a'),layer=FLAT); m.merge(q,mat(p,R_,sc))
VRP=dict(fit='tee',col='#7a5cc8',col2='#3a4a68',hair='short',haircol='#3a2620',skin='b')
def vrsit(m,p,yaw,q,turn=0.,**k):
    """someone on a stool with the headset on"""
    st=V(p[0],0,p[2]); lat(m,[(0,0),(.22,0),(.20,.03),(0,.04)],st,(.7,.7,.76),20); cyl(m,st,st+V(0,.5,0),.035,.035,(.7,.7,.76),8); lat(m,[(0,.48),(.21,.48),(.22,.53),(.20,.57),(0,.58)],st,hexc('#ffc93c'),24,layer=FLAT); hd_=(rd(turn),rd(-.06+.08*math.sin(q*.9))); m.merge(hum(**{**SITK,**VRP,**k},hd=hd_),mat(p,rot((0,1,0),yaw))); R_=rot((0,1,0),yaw); hp=V(*p)+R_@V(0,1.305,.05); headset(m,hp,R_@rot((0,1,0),hd_[0])@rot((1,0,0),hd_[1]))
def dreamcampus(F,t,T,D):
    """the same place, seen from inside the headset: it looks back"""
    w=F.world('campus'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k0=W('DeepDream')-T0-.35; vrsit(m,(0,.05,1.3),math.pi,q,turn=.55*math.sin(t*.9))
    for i,(x,y,z,r_) in enumerate(w.st):
        ds=math.hypot(x,z-1.3); 
        if ds<.75 or z>2.4: continue
        g=pop(t,k0+.10*ds+.4*r_,.35)
        if g<.03: continue
        if r_<.62:
            c=V(x,y+.03,z); lk=.05*math.sin(t*1.7+i); [ (ico(d,c+V(sx*.17,.03,-.04),(.125*g,.05*g,.15*g),(1,.99,.95),2,layer=FLAT),ico(d,c+V(sx*.17+lk,.07*g,-.0),(.055*g,.03*g,.07*g),(.1,.06,.08),1,layer=FLAT)) for sx in(-1,1)]; ico(d,c+V(0,.03,.17),(.075*g,.05*g,.055*g),(.14,.09,.11),1,layer=FLAT)
    [dogface(d,p,1.15,pop(t,k0+.7+.2*i,.4),t+i,hexc('#6fb85f'),ear='#3f8a45') for i,p in enumerate(w.tr)]; [dogface(d,p,sc,pop(t,k0+1.1+.3*i,.5),t*.7+i,hexc(c),ear=e_) for i,(p,sc,c,e_) in enumerate(w.bl)]
    a=.30*math.sin(t*.45-.2); e=lerp((-.6,2.0,5.6),(.7,2.1,4.4),t/D); return F.go(w,e,(a*1.5,1.55,-2.5),54,[(m,True),(d,True)])
def justvideo(F,t,T,D):
    """no drugs, just the video"""
    w=F.world('ochre'); q=two(t); m=Mesh(); vrsit(m,(0,0,0),.15,q,turn=.35*math.sin(t*1.1),mouth=.35+.2*math.sin(q*3),smile=.5,wr=((-.30,1.02+.03*math.sin(q*2),.42),(.30,1.08+.03*math.sin(q*2+1),.40)),hands=(((-.2,.4,.9),(0,-1,.2)),((.2,.4,.9),(0,-1,.2)))); e=lerp((.9,1.45,2.9),(.45,1.42,2.3),t/D); return F.go(w,e,(0,1.12,0),42,[(m,True)],ds=4.)
ROWS9=[('how vivid',.74,.79),('sense of space',.58,.63),('sense of time',.40,.44),('muddled',.30,.34),('how intense',.22,.88)]
def forms(F,t,T,D):
    """the same questions, two groups of people"""
    w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; hi=W('How intense')-T0-.1; b2=W('like the volunteers')-T0-.3
    for sg,c,tl in((-1,Yl,'headset'),(1,np.array(hexc('#7ad0ff')),'older study')):
        g=pop(t,.1 if sg<0 else b2,.4)
        if g<.03: continue
        q_=Mesh(); bx(q_,(0,0,0),(3.5,4.1,.10),(1,.98,.92),.02,layer=FLAT); bx(q_,(0,1.72,.04),(3.5,.62,.05),np.array(c)*.9,.0,layer=FLAT); flat_txt(q_,tl,(0,1.72,.075),.36,(.2,.1,.16))
        for i,(nm,a,b_) in enumerate(ROWS9):
            y=1.02-.68*i; hot=i==4; ap=pop(t,(.5+.28*i if not hot else hi+.05) if sg<0 else (b2+.35+.22*i if not hot else hi+.05)); flat_txt(q_,nm,(-.0,y+.17,.06),.23,(.2,.1,.16) if not hot else hexc('#c8302f'),min(ap,1.)); q_.add(*tube([(-1.4,y-.14,.06),(1.4,y-.14,.06)],.012,4)[:2],col=(.6,.55,.6),emis=2) if ap>.03 else None; [bx(q_,(-1.4+.7*j,y-.14,.06),(.02,.12,.01),(.6,.55,.6),.0,emis=2) for j in range(5)] if ap>.03 else None
            v=a if sg<0 else b_; ico(q_,(-1.4+2.8*v,y-.14,.09),.105*min(1.2,ap),hexc('#c8302f') if hot else hexc('#2f8f8a'),2,emis=2) if ap>.03 else None
        m.merge(q_,mat((sg*2.05,2.45,-.8),rot((0,1,0),-sg*.10)@rot((0,0,1),sg*.015),g))
    if t>hi+.3: 
        k=pop(t,hi+.35); y=2.45+1.02-.68*4-.14; x0,x1=-2.05-1.4+2.8*.22,2.05-1.4+2.8*.88; [d.add(*tube([(x0+(x1-x0)*i/22,y-.32,-.45),(x0+(x1-x0)*(i+.55)/22,y-.32,-.45)],.025*k,5)[:2],col=hexc('#ff6a5a'),emis=2) for i in range(22)]
    txt(d,'a hint, not proof',(0,.32,1.0),.46,Yl,pop(t,W('a hint')-T0-.05)); u=ss(hi-.2,hi+.8,t); e=lerp((-.6,2.5,7.4),(0,2.05,7.0),u); return note9(F.go(w,e,lerp((-.1,2.45,0),(0,1.9,0),u),42,[(m,True),(d,False)],ds=7.),'the dots are a sketch, not exact scores',ss(1.,1.4,t))
def note9(im,tx,k):
    from v3s6 import font,Image,ImageDraw
    if k<.02: return im
    H_,W_=im.shape[:2]; q=H_/1080; L=Image.fromarray(im).convert('RGBA'); O=Image.new('RGBA',L.size,(0,0,0,0)); ImageDraw.Draw(O).text((W_-46*q,H_-44*q),tx,font=font('600',int(30*q)),fill=(255,250,240,int(215*k)),anchor='rm'); L.alpha_composite(O); return np.array(L.convert('RGB'))
def cards():
    """what comes in: four plain pictures, two by two"""
    N=1024; im=Image.new('RGB',(N,N),(255,250,238)); d=ImageDraw.Draw(im); o=(50,30,46)
    d.rectangle((0,0,512,512),fill=(190,226,236)); d.polygon([(150,250),(360,250),(390,300),(130,300)],fill=(216,96,60),outline=o); d.rectangle((160,80,350,250),fill=(236,122,84),outline=o,width=9); [d.rectangle((x,300,x+22,440),fill=(150,80,54),outline=o,width=6) for x in(140,250,360)]
    d.rectangle((512,0,1024,512),fill=(246,222,170)); d.rectangle((660,60,880,452),fill=(74,140,136),outline=o,width=10); d.rectangle((700,100,840,240),fill=(96,168,162),outline=o,width=6); d.rectangle((700,270,840,410),fill=(96,168,162),outline=o,width=6); d.ellipse((838,240,868,270),fill=(255,214,61),outline=o,width=5)
    d.rectangle((0,512,512,1024),fill=(214,236,190)); d.rectangle((226,760,286,960),fill=(140,86,60),outline=o,width=8); [d.ellipse((x,y,x+r,y+r),fill=(96,168,90),outline=o,width=8) for x,y,r in((100,640,190),(230,640,190),(160,560,200))]
    d.rectangle((512,512,1024,1024),fill=(232,206,232)); d.rectangle((640,640,840,880),fill=(250,250,250),outline=o,width=10); d.arc((800,690,920,820),-90,90,fill=o,width=24); d.ellipse((640,610,840,670),fill=(150,96,70),outline=o,width=9)
    return np.array(im)
NM=('CHAIR','DOOR','TREE','CUP')
def card(m,p,k,sz,R_=None,wob=0.):
    u0,v0=(k%2)*.5,(.5 if k<2 else 0.); R_=np.eye(3) if R_ is None else R_; R_=R_@rot((0,0,1),wob); q=Mesh(); h=sz/2; q.add([(-h,-h,.02),(h,-h,.02),(h,h,.02),(-h,h,.02)],[(0,1,2),(0,2,3)],n=np.tile([0,0,1.],(4,1)),uv=[(u0,v0),(u0+.5,v0),(u0+.5,v0+.5),(u0,v0+.5)],col=(1,1,1),layer=MISC2,emis=2); bx(q,(0,0,-.005),(sz*1.10,sz*1.10,.03),(1,1,.96),.0,layer=FLAT); m.merge(q,mat(p,R_))
def stampmark(m,p,s_,z,k=1.,col=(.86,.16,.14),R_=None,ro=.12):
    if k<.03: return
    ms,w_=text3d(s_,z,.01); R_=(np.eye(3) if R_ is None else R_)@rot((0,0,1),ro); q=Mesh(); L=np.array([(-w_/2-.12*z,-.62*z,0),(w_/2+.12*z,-.62*z,0),(w_/2+.12*z,.62*z,0),(-w_/2-.12*z,.62*z,0),(-w_/2-.12*z,-.62*z,0)]); quad(q,L[:4]-V(0,0,.012),(1,.97,.92)); q.add(*tube(L,.05*z,5)[:2],col=col,emis=2); flat_txt(q,s_,(0,0,.012),z,col); m.merge(q,mat(p,R_,k))
def belt(m,x0,x1,y,z,t,col='#5a4a6a',w_=.75): bx(m,((x0+x1)/2,y-.07,z),(x1-x0,.12,w_),hexc(col),.03,layer=FLAT); n=int((x1-x0)/.4); [bx(m,(x0+((i*.4+t*.55)%(x1-x0)),y-.005,z),(.05,.02,w_*.98),np.array(hexc(col))*.6,.0,layer=FLAT) for i in range(n)]
GUE=dict(WK,glasses=True,hair='bun',haircol='#7a4a2c',skin='d',col='#ffc93c')
def desk9(F,m,t,q,rate,lazy=0.,x0=.1,sk=GUE,by=-.10,z=-1.35,words=NM,start=0.,half=False):
    """cards roll past; a small guesser stamps each one (or doesn't). lazy 1 = leaning back"""
    belt(m,-2.75,2.35,by,z,t); sp=.55; gap=1.10; L=5.1
    for i in range(-6,40):
        x=-2.75+sp*(t-start)*rate+gap*(-i)+.55
        if not -2.65<x<2.2: continue
        k=i%4; tx=(x-x0)/(sp*rate); card(m,V(x,by+.36,z+.05),k,.62,wob=.03*math.sin(i*3)); done=tx>-.02; skip=lazy>.5 and tx<1.2 and True if False else False
        if done and not (lazy and (x-x0)/(sp*rate)<(t-start)-999) : 
            st=(t-tx); ok=(st<lazy_at[0]) or (half and i%2==0); stampmark(m,V(x,by+.36,z+.12),words[k],.17,1.) if ok else None
    # how close the next stamp is
    ph=(((sp*(t-start)*rate+.55-2.75-x0)/gap)%1); dn=float(np.exp(-((min(ph,1-ph))*gap/(sp*rate)/.10)**2)); dn=0 if lazy>.5 else dn; return dn
lazy_at=[1e9]
def guesser(m,p,yaw,q,dn,lazy,sc=1.05,**k):
    """behind the belt, facing us, a stamp in one hand"""
    pp=V(*p); wr=lerp((.12,1.12-.30*dn,.50),(.34,1.30,-.10),lazy); wl=lerp((-.24,.72,.34),(-.34,1.30,-.10),lazy); lean=-.16*lazy; P3(m,tuple(pp),yaw,sc,**{**k},wr=(tuple(rd(v) for v in wl),tuple(rd(v) for v in wr)),hands=(((.1,-.1,1),(0,-1,0)),((0,-.35,1),(0,-1,0))) if lazy<.5 else (((.55,.5,-.6),(.3,-.2,1)),((-.55,.5,-.6),(-.3,-.2,1))),curl=(.3,.7) if lazy<.5 else .2,elb=None if lazy<.5 else ((-1.,.3,-.1),(1.,.3,-.1)),hd=(rd(.1*math.sin(q)),rd(.22*(1-lazy)-.25*lazy)),smile=.2+.6*lazy,blink=1. if lazy>.6 else (1. if q%2.3<.12 else .2),mouth=.0)
    if lazy<.5: h=pp+rot((0,1,0),yaw)@(V(*wr)*sc)+V(0,-.02,.10); cyl(m,h+V(0,.06,0),h+V(0,-.12,0),.035,.035,hexc('#8a4a34'),10,layer=FLAT); bx(m,h+V(0,-.15,0),(.24,.07,.16),hexc('#d8402f'),.01,layer=FLAT)
def rebus(F,t,T,D):
    """a theory: the brain is always guessing. Loosen the guesses, and more of the raw picture gets through"""
    F.paint(MISC2,cached(F,'cds',cards)); w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; lz=W('loosen')-T0; lazy=float(ss(lz,lz+.5,q)); lazy_at[0]=lz+.1; fast=1.; rate=1.6; dn=desk9(F,m,t,q,rate,lazy,x0=.1,start=-6.,by=-.52,z=-1.30); F.paint(SHEET,u8(np.ones((NT_,NT_,3))*PLUM)); wire(d,w,t,1.,9); guesser(m,(-.05,-1.02,-2.15),0.,q,dn,lazy,1.12,**GUE)
    bx(m,(.0,-.55,-1.72),(.0001,.0001,.0001),(0,0,0)); k=ss(W('so more')-T0,W('gets through')-T0+.3,t)
    if k>0: [ (lambda u,yy: ico(d,V(-2.7+4.6*u,.75+yy,-1.2+.3*math.sin(i)),.05+.03*(i%3),Yl,1,emis=2))((t*.45+i*.083)%1,.55*math.sin(i*2.4)+.15*math.sin(t*3+i)) for i in range(int(26*k))]
    e=lerp((-1.4,1.0,11.6),(.0,.55,6.2),ss(W('It says')-T0-.8,W('always')-T0+.3,t)); e=lerp(e,V(.2,.6,6.6),ss(lz,D,t)); return F.go(w,e,lerp((-.2,.8,-.4),(0,.30,-1.2),ss(W('It says')-T0-.8,W('always')-T0+.3,t)),42,[(m,True),(d,False)])
def robot(m,p,dn,t,sc=1.):
    q=Mesh(); c=hexc('#8fa0c0'); c2=np.array(c)*.72; bx(q,(0,.62,0),(.72,.80,.50),c,.06,layer=FLAT); bx(q,(0,.60,.26),(.50,.42,.03),c2,.02,layer=FLAT); [ico(q,(-.15+.15*i,.70,.29),.045,[hexc('#ff6a5a'),Yl,hexc('#7fe08a')][(i+int(t*4))%3],1,emis=2) for i in range(3)]; bx(q,(0,1.30,0),(.66,.50,.46),c,.07,layer=FLAT); bx(q,(0,1.30,.235),(.54,.34,.03),(.12,.12,.2),.03,layer=FLAT); [ico(q,(sx*.13,1.33,.26),(.075,.085,.03),PEA,2,emis=2) for sx in(-1,1)]; bx(q,(0,1.18,.26),(.20,.03,.02),PEA,.0,emis=2); cyl(q,(0,1.55,0),(0,1.75,0),.02,.02,c2,8); ico(q,(0,1.79,0),.055,PK,2,emis=2); cyl(q,(0,.0,0),(0,.25,0),.16,.12,c2,14,layer=FLAT)
    h=V(.10,1.16-.36*dn,.72); el=V(.62,.98,.30); [cyl(q,a,b_,.065,.06,c2,10,layer=FLAT) for a,b_ in((V(.36,.86,.05),el),(el,h))]; ico(q,el,.085,c,2,layer=FLAT); ico(q,h,.085,c,2,layer=FLAT); cyl(q,h,h+V(0,-.12,0),.035,.035,hexc('#8a4a34'),10,layer=FLAT); bx(q,h+V(0,-.16,0),(.28,.08,.18),PK,.01,layer=FLAT); [cyl(q,a,b_,.065,.06,c2,10,layer=FLAT) for a,b_ in((V(-.36,.86,.05),V(-.58,.55,.20)),(V(-.58,.55,.20),V(-.35,.45,.45)))]; m.merge(q,mat(p,None,sc))
def robostamp(F,t,T,D):
    """the other machine: DOG, DOG, DOG"""
    F.paint(MISC2,cached(F,'cds',cards)); w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; sp=lambda u: .9*u+.32*u*u; by=.62; z=.55; x0=.10; bx(m,(0,.45,z),(8.6,.10,.5),hexc('#3a3246'),.0) if False else None; belt(m,-4.6,4.6,by,z,t*1.6,'#4a4a6a',.85); [bx(m,(x,.27,z),(.14,.54,.6),hexc('#3a3246'),.0,layer=FLAT) for x in(-3.6,-1.2,1.2,3.6)]; s0=sp(t+1.); gap=1.12; best=9.
    for i in range(-8,30):
        x=-4.4+s0*1.0-gap*i+1.
        if not -4.5<x<4.5: continue
        card(m,V(x,by+.42,z+.02),i%4,.72,wob=.04*math.sin(i*2.3)); best=min(best,abs(x-x0)); stampmark(m,V(x,by+.42,z+.10),'DOG',.24,1.,PK2) if x>x0 else None
        if x>x0+.6: [ico(m,V(x+sx*.30,by+.86,z),(.10,.17,.05),hexc('#c8803f'),1,layer=FLAT) for sx in(-1,1)]
    dn=math.exp(-(best/.20)**2); robot(m,(0,.0,-.45),dn,t,1.35); e=lerp((-1.0,2.0,6.8),(.6,1.9,5.6),t/D); return F.go(w,e,lerp((0,1.35,0),(.3,1.35,0),t/D),44,[(m,True),(d,False)],ds=5.5)
def bothdesks(F,t,T,D):
    """maybe the brain does both; it isn't settled"""
    F.paint(MISC2,cached(F,'cds',cards)); w=F.world('plum'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; by=.66
    for sg in(-1,1):
        cx=sg*2.35; belt(m,cx-1.95,cx+1.95,by,.5,t,'#4a4a6a',.85); [bx(m,(cx+a,.29,.5),(.14,.58,.6),hexc('#3a3246'),.0,layer=FLAT) for a in(-1.4,1.4)]; bb=9.
        for i in range(-4,20):
            x=-1.9+.62*(t+3)-1.05*i
            if not -1.6<x<1.6: continue
            card(m,V(cx+x,by+.38,.52),i%4,.62,wob=.03*math.sin(i*3)); 
            if sg<0: (stampmark(m,V(cx+x,by+.38,.60),NM[i%4],.17,1.) if x>.05 and i%2==0 else None); bb=min(bb,abs(x-.05)) if i%2==0 else bb
            else: (stampmark(m,V(cx+x,by+.38,.60),'DOG',.22,1.,PK2) if x>.05 else None); bb=min(bb,abs(x-.05))
        dn=math.exp(-(bb/.16)**2); (guesser(m,(cx-.05,.0,-.30),0.,q,dn,0.,1.08,**GUE) if sg<0 else robot(m,(cx,.0,-.35),dn,t,1.2))
    txt(d,'?',(0,2.95,.2),1.25*(1+.03*math.sin(t*4)),Yl,pop(t,W("it's not")-T0-.05,.4)); e=lerp((-.8,1.9,7.6),(.2,1.85,6.9),t/D); return F.go(w,e,(0,1.55,0),44,[(m,True),(d,False)],ds=6.)
def halves(F,a,b_):
    H_,W_=a.shape[:2]; o=a.copy(); x=np.arange(W_)[None]; y=np.arange(H_)[:,None]; b0=W_*.5+W_*.03*(.5-y/H_)*2; k=(x>=b0); o[np.broadcast_to(k,(H_,W_))]=b_[np.broadcast_to(k,(H_,W_))]; e=np.clip(W_*.004-np.abs(x-b0)+.5,0,1)[...,None]; return (o*(1-e)+np.array((255,247,232))*e).astype('u1')
def alike(F,t,T,D):
    """side by side: the dog cloud with the photos behind it, the tunnel with the sheet behind it"""
    q=two(t); T0=T-t; k1=W('The dogs')-T0-.1; k2=99.; u=ss(k1,k1+.6,t); w=F.world('meadow'); m=Mesh(); C=V(1.2,5.6+.06*math.sin(t*1.5),-6.); w.cl.M=mat(C); dogpart(m,C+V(0,.35,1.15),1.75,1.,t); r=np.random.default_rng(4)
    if u>0:
        for i in range(16): v=float(eo(np.clip((t-k1-.10*i)/.45,0,1))); x=-.9+(i%4)*1.42; y=.2+1.0*(i//4)+(1-v)*-5; c=V(x,y+1.45,-4.4+.02*i); bx(m,c,(1.15,.92,.05),(1,.98,.92),.01,R=rot((0,0,1),.12*math.sin(i*4)),layer=FLAT) if v>.02 else None; bx(m,c+V(0,.03,.03),(1.0,.74,.02),hexc(['#7fc0d8','#e8a0a8','#a8d08a','#f0d080'][(i*3+i//4)%4]),.0,R=rot((0,0,1),.12*math.sin(i*4)),layer=FLAT) if v>.02 else None; dogface(m,c+V(0,-.02,.0),.36,1. if v>.5 else 0.,t+i,hexc(['#c8a070','#f4f0e8','#8a8a96','#e8d8b8'][i%4]),ear=['#8a4a24','#3a3034','#5a5a68','#c8a878'][(i*3)%4])
    a=F.go(w,lerp((1.2,4.9,5.8),(1.2,4.2,5.8),u),lerp((1.2,5.1,-5),(1.2,3.9,-5),u),46,[(m,True)]); w=voidw(F); d=Mesh(); specks(d,t); floating(d,'tunnel',(0,.1+.04*math.sin(t*1.6),0),1.75,t*.9); b_=F.go(w,(0,.1,6.6),(0,.05,0),44,[(d,False)]); W_=a.shape[1]; return halves(F,np.roll(a,-W_//4,1),np.roll(b_,W_//4,1))
def built(F,t,T,D):
    """the four shapes come from the sheet, and everybody has one"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; ph=.3*t; F.paint(SHEET,u8(pat('stripes',SS,ST,SPX,ph=ph,A=9.))); wire(d,w,t,0.,0); insheet(d,t); k=ss(W('from how')-T0-.2,W('BUILT')-T0+.4,t); a=pop(t,W('four shapes')-T0-.2,.5); floating(d,'tunnel',(-.75,1.15+.04*math.sin(t*1.7),-1.2),1.22*a,t*.9,rot((0,1,0),.12)) if a>.03 else None; P3(m,(.95,-1.02,-.7),1.2,1.15,**WK,hd=(0,-.2),smile=.6); e=lerp((.6,.8,6.0),(-.2,.9,13.2),k); return F.go(w,e,lerp((.5,.8,-1),(0,.45,-.4),k),42,[(m,True),(d,False)])
SH=[(0,ours),(W('In two')-.15,campus),(W('ran it')-.12,dreamcampus),(W("There weren't")-.15,justvideo),(W('But in a')-.15,forms),(W("There's also")-.2,rebus),(W('DeepDream is')-.15,robostamp),(W('Some researchers')-.15,bothdesks),(W('So two things')-.2,alike),(W('The four')-.15,built)]
REEL=R3(9,SH,[(W('at the University')-.1,W('campus in')+.6,'The Hallucination Machine','University of Sussex, 2017'),(W('REBUS')-1.4+1.0,W('is always')+.4,'REBUS, 2019','short for relaxed beliefs')])
