"""Scene 4: It isn't in your eyes"""
from v3 import *
s=S3(4); W=s.w
VIEW=dict(YOU,col='#ffc93c')
def ask(F,t,T,D):
    """someone, and a spiral hanging in the room"""
    w=F.world('ochre'); q=two(t); m=Mesh(); d=Mesh(); g=pop(t,.12,.5); P3(m,(-1.35,0,0),1.15,**VIEW,hd=(0,rd(-.05)),wide=.6,mouth=.25*float(ss(1.2,1.6,q)),up=.2,wr=((-.28,.88,.1),(.28,.88,.1)) if q<1.5 else ((-.36,1.05,.26),(.36,1.05,.26)),hands=None if q<1.5 else (((-.5,.3,.8),(0,1,0)),((.5,.3,.8),(0,1,0)))); floating(d,'spiral',(1.05,1.75+.05*math.sin(t*1.8),.35),.85*g,t,rot((0,1,0),-.55)) if g>.03 else None
    e=lerp((.7,1.6,5.0),(.3,1.6,4.3),t/D); return F.go(w,e,(-.05,1.42,0),42,[(m,True),(d,False)],ds=5.)
def follow(F,t,T,D):
    """the eyes go left, the spiral goes left"""
    w=F.world('ochre'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; a=W('when their')-T0+.1; K=[a,a+.55,W('the shapes move')-T0+.05,W('move too')-T0+.15]; lk=np.interp(q,[0,K[0],K[0]+.12,K[1],K[1]+.12,K[2],K[2]+.12,K[3],K[3]+.12],[0,0,-1,-1,1,1,-1,-1,1]); lt=np.interp(t,[0,K[0]+.05,K[0]+.30,K[1]+.05,K[1]+.35,K[2]+.05,K[2]+.35,K[3]+.05,K[3]+.35],[0,0,-1,-1,1,1,-1,-1,1])
    b1=W('both')-T0; P3(m,(0,0,0),0,**VIEW,look=rd(lk*1.1,1),wide=.8,hd=(rd(.16*lk),-.02),mouth=.15,blink=0.)
    # one soft ray from each eye while "both eyes" is said, meeting on the shape
    c=V(.70*lt,1.60+.40*(1-lt*lt),.62); floating(d,'spiral',c,.25,t,face_cam(c,V(0,1.62,3.)))
    for sx in(-1,1):
        k=ss(b1-.1,b1+.3,t)*(1-ss(b1+1.1,b1+1.5,t)); 
        if k>.02: dart(d,[V(sx*.037,1.64,.13),c+V(sx*.05,0,-.04)],0,9,.010*k,PEA)
    e=lerp((0,1.68,2.75),(0,1.70,2.55),t/D); return F.go(w,e,(0,1.66,0),36,[(m,True),(d,False)],ds=3.)
def cover(F,t,T,D):
    """hands over the eyes: still there. Then into the eye itself: nothing in it"""
    T0=T-t; k=W('not in the eyes')-T0-.25; q=two(t)
    if t<k:
        w=F.world('ochre'); m=Mesh(); d=Mesh(); u=ss(.1,.45,q); P3(m,(0,0,0),0,**VIEW,wr=tuple(tuple(rd(v) for v in lerp((sx*.28,.88,.1),(sx*.115,1.60,.24),u)) for sx in(-1,1)),hands=(((.55,.75,-.1),(.1,.1,-1)),((-.55,.75,-.1),(-.1,.1,-1))),curl=(.1,.1),elb=((-1.,-.6,.25),(1.,-.6,.25)),mouth=.35*float(ss(.5,.9,q)),wide=.8); c=V(.02*math.sin(t*2),2.10+.03*math.sin(t*1.7),.10); floating(d,'spiral',c,.27,t,face_cam(c,V(.3,1.7,3.)))
        e=lerp((.35,1.72,2.9),(.25,1.74,2.6),t/k); return F.go(w,e,(0,1.76,0),40,[(m,True),(d,False)],ds=3.)
    t2=t-k; w=voidw(F,bgA=hexc('#23305c'),bgB=hexc('#3a4a86'),ambLo=(.4,.36,.55),ambHi=(.62,.56,.70)); m=Mesh(); d=Mesh(); wob=.12*math.sin(q*1.4); R_=rot((0,1,0),-.5+wob); u=ss(.45,1.05,t2)
    # half a ball: outside white, inside warm; the front has its iris, the back a red screen with nothing on it
    n=48; f=lambda a,b_: (math.pi*0,0,0); P,F_,U=grid(lambda a,b_:(1.5*np.cos(np.pi*b_)*-1,1.5*np.sin(np.pi*b_)*np.cos(np.pi*(a)),-1.5*np.sin(np.pi*b_)*np.sin(np.pi*a)),30,30); q_=Mesh(); q_.add(P,F_,col=(1,.98,.94),angle=80,layer=FLAT); q_.add(P*.93,F_[:,::-1],col=hexc('#f0a07a'),angle=80,layer=FLAT)
    a=np.linspace(0,2*np.pi,49); ring(q_,(0,0,0),1.45,.06,(0,0,1),(1,.96,.90),60); ico(q_,(-1.30,0,-.05),(.16,.50,.50),hexc('#4a8fb0'),3,layer=FLAT); ico(q_,(-.95,0,-.10),(.22,.42,.40),(.86,.95,1.),3,layer=FLAT,gloss=1.); P,F_,N=tube(curve([(1.40,-.1,-.1),(1.9,-.2,-.15),(2.6,-.55,-.2),(3.6,-.75,-.3)],16),np.linspace(.22,.20,len(curve([(1,0,0),(2,0,0),(3,0,0),(4,0,0)],16))),12); q_.add(P,F_,N,col=hexc('#e8b06a'),layer=FLAT); m.merge(q_,mat((0,0,0),R_))
    for i in range(7): b_=(i-3)*.30; dart(d,[R_@V(-3.6,b_*.9,.0),R_@V(-1.2,b_*.35,.0),R_@V(1.30,-b_*.75,-.0)],((t2*1.6+i*.13)%1.5)*3.4-.9,((t2*1.6+i*.13)%1.5)*3.4,.030,Yl)
    txt(d,'nothing here',(.2,-2.05,.6),.42,Wt,pop(t2,W('eyes either')-T0-k+.1)); e=lerp((.4,.35,7.2),(.1,.2,6.3),t2/max(D-k,.1)); return F.go(w,e,(.35,-.15,0),40,[(m,True),(d,False)],ds=6.)
def ride(F,t,T,D):
    """follow the wire from the eye to the back, where a sheet hangs like a screen"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; wire(d,w,t,1.,12); k=ss(W('Everything')-T0+.2,W('a sheet')-T0+.2,t); z=ss(W("that's a few")-T0-.3,W('thick')-T0+.4,t); on=ss(W('a sheet')-T0,W('a sheet')-T0+.8,t)
    if not hasattr(F,'pic'): F.pic=scenepic()
    P=np.exp(SS); warp_pic(F,(F.pic*(.25+.75*on)).astype('u1')); insheet(d,t); P3(m,(1.05,-1.02,-.75),1.0+.3,1.1,**WK,hd=(0,-.28),wr=((-.28,.88,.1),(.28,.88,.1)))
    L=w.wire; u=k*(len(L)-1); i=int(min(u,len(L)-2)); p=L[i]+(L[i+1]-L[i])*(u-i); e0=V(-1.2,1.3,13.); e=lerp(e0,p*V(.75,.8,0)+V(0,.0,6.2),ss(0,.55,k)); e=lerp(e,V(1.2,.75,5.4),ss(.6,1.,k)); e=lerp(e,V(.2,.62,1.75),z); at=lerp(V(-.6,.7,0),p,ss(0,.4,k)); at=lerp(at,V(2.2,.7,-1.4),ss(.6,1.,k)); at=lerp(at,V(1.55,.65,-1.30),z)
    im=F.go(w,e,at,44,[(m,True),(d,False)]); return im
def scenepic():
    """what the person is looking at: a street with a house, a tree, a bike and a sun"""
    N=1024; im=Image.new('RGB',(N,N),(126,200,236)); d=ImageDraw.Draw(im); ol=(40,24,40)
    d.ellipse((690,110,850,270),fill=(255,232,150),outline=ol,width=8); [d.ellipse((x,y,x+r,y+r*.5),fill=(255,255,255)) for x,y,r in((120,190,190),(210,150,170),(300,200,170))]
    d.polygon([(0,640),(260,560),(560,620),(1024,560),(1024,1024),(0,1024)],fill=(126,190,96)); d.polygon([(380,1024),(470,660),(560,660),(760,1024)],fill=(206,190,170),outline=ol); 
    d.rectangle((400,380,640,650),fill=(236,120,84),outline=ol,width=9); d.polygon([(370,390),(520,250),(670,390)],fill=(122,60,70),outline=ol); d.polygon([(370,390),(520,250),(670,390)],outline=ol,width=9); d.rectangle((488,520,556,650),fill=(250,214,90),outline=ol,width=7); d.rectangle((425,430,485,490),fill=(190,236,250),outline=ol,width=7); d.rectangle((560,430,620,490),fill=(190,236,250),outline=ol,width=7)
    d.rectangle((170,560,205,730),fill=(120,74,52),outline=ol,width=7); [d.ellipse((x,y,x+r,y+r),fill=(70,150,84),outline=ol,width=7) for x,y,r in((80,400,150),(170,380,150),(120,320,160))]
    [d.ellipse((x,760,x+120,880),outline=ol,width=12) for x in(720,890)]; d.line([(780,820),(850,820),(900,740),(810,740),(850,820)],fill=(220,60,70),width=14); d.line([(950,820),(890,720),(930,710)],fill=(220,60,70),width=14); d.line([(780,820),(815,725)],fill=(220,60,70),width=14); d.line([(795,722),(840,722)],fill=ol,width=14)
    return np.array(im)
def tape(F,t,T,D):
    """one sheet on each side; a tiny worker tapes them together"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=W("but let's")-T0-.1; u=float(eo((t-k)/.40)); tp=W('tape')-T0; F.paint(SHEET,u8(np.ones((NT_,NT_,3))*PLUM)); h=2.1; g=.42*(1-u); y0=2.55
    # each half holds half the view, so they join along one edge: left half below, right half on top
    for sg,uvv in((1,(.5,1.)),(-1,(0.,.5))):
        q_=Mesh(); sheetm(q_,(0,0,0),h,w=2.9,t=t+sg,rail=False); m.merge(q_,mat((0,y0+sg*(h/2+g),0),rot((0,0,1),-.05*sg*(1-u))))
    txt(d,'left side' if False else 'one from each side',(0,y0+h+.95,0),.36,Wt,pop(t,.25)*(1-ss(k-.1,k+.1,t)))
    v=np.clip((t-tp+.05)/.75,0,1); 
    if v>0: L=2.7*v; bx(m,(-1.35+L/2,y0,.10),(L,.30,.03),hexc('#ffe08a'),.0,layer=FLAT); [bx(m,(-1.35+L*(i+.5)/6,y0,.118),(.02,.30,.006),hexc('#e8bc50'),.0,layer=FLAT) for i in range(6)]
    x=-1.62+2.95*v; bx(m,(x+.0,y0-1.02+.0,.52),(1.0,.08,.62),hexc('#a8704a'),.01,layer=FLAT); [cyl(m,(x+a,y0-1.05,.52+b_),(x+a*1.3,.0,.52+b_*1.6),.035,.035,hexc('#8a4a34'),8) for a in(-.4,.4) for b_ in(-.24,.24)]; [cyl(m,(x-.42,.5*i+.35,.80),(x+.42,.5*i+.35,.80),.025,.025,hexc('#8a4a34'),6) for i in range(3)]
    a=.12*math.sin(q*10)*(0<v<1); P3(m,(x-.12,y0-.98,.50),math.pi,.58,**WK,wr=((rd(-.16+a),1.62,.34),(rd(.16+a),1.62,.34)) if t>k-.2 else ((-.25,1.0,.2),(.25,1.0,.2)),hd=(rd(.2*math.sin(q)),-.05)); lat(m,[(.05,-.05),(.11,-.05),(.11,.05),(.05,.05)],(x+.22,y0+.0,.16),hexc('#ffd670'),20,R=rot((1,0,0),np.pi/2),layer=FLAT)
    e=lerp((.8,2.6,7.4),(.2,2.5,6.7),t/D); return F.go(w,e,(0,2.4,0),42,[(m,True),(d,False)],ds=6.)
CWN,CSH=(-2.35,2.62,0),(2.45,2.62,0)
def rig(d,t,h=3.9,r=1.95,**k): window(d,CWN,r); sheetm(d,CSH,h,t=t,**k)
def ongeo(p,r=1.95,h=3.9):
    """where a spot in the view lands: a point in the window and its point on the sheet"""
    x,y=p; rr=math.hypot(x,y); s0,t0=math.log(rr),math.atan2(x,y)%(2*np.pi); wd=h*LS/(2*np.pi); return V(*CWN)+V(x*r,y*r,.05),V(*CSH)+V((s0/LS+.5)*wd,(t0/(2*np.pi)-.5)*h,.10)
PINS=[((-.52,.70),'#ffd63d'),((.33,.30),'#ff8a4a'),((.10,-.20),'#7ad0ff'),((-.11,-.03),'#9be070'),((-.03,.055),'#ffffff')]
def pins(F,t,T,D):
    """every spot in the view has its own spot on the sheet"""
    w=F.world('navy'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=W('where every')-T0-.1; warp_pic(F,(scenepic_(F)*.55).astype('u1')) if False else F.paint(WIN,win_img(np.ones((NT_,NT_,3))*PLUM)); F.paint(SHEET,u8(np.ones((NT_,NT_,3))*PLUM)); rig(m,t)
    for i,(p,c) in enumerate(PINS):
        t0=k+.42*i; a,b_=ongeo(p); g=pop(t,t0); 
        if g<.03: continue
        ico(d,a,.105*g,hexc(c),2,emis=2); u=float(ss(t0+.08,t0+.55,t)); mid=(a+b_)/2+V(0,.9-.28*i,1.0); L=curve([a,mid,b_],30); n=max(2,int(len(L)*u)); P,F_,N=tube(L[:n],.022,6); d.add(P,F_,N,col=hexc(c),emis=2); (ico(d,L[n-1],.05,hexc(c),1,emis=2) if u<1 else ico(d,b_,.105*pop(t,t0+.5),hexc(c),2,emis=2))
    e=lerp((-.6,2.7,8.6),(.4,2.7,8.1),t/D); return F.go(w,e,(0,2.55,0),40,[(m,True),(d,False)],ds=8.)
def scenepic_(F):
    if not hasattr(F,'pic'): F.pic=scenepic()
    return F.pic
def warped(F,t,T,D):
    """the street in the window, and what it looks like on the sheet. This is the real map, not an artist's idea of it"""
    w=F.world('navy'); m=Mesh(); T0=T-t; k=W('WARPED')-T0; im=scenepic_(F); u=ss(.15,k+.1,t).item(); P=im; r=np.exp(SS); x=((r*np.sin(ST)+1)/2*1023); y=((1-r*np.cos(ST))/2*1023); x0,y0=SU*1023,(1-SV)*1023; xx,yy=(x0*(1-u)+x*u).astype(int).clip(0,1023),(y0*(1-u)+y*u).astype(int).clip(0,1023); F.paint(WIN,P); F.paint(SHEET,P[yy,xx]); rig(m,t)
    e=lerp((-.3,2.7,8.4),(1.5,2.65,6.6),ss(.5,D,t)); return F.go(w,e,lerp((0,2.55,0),(1.35,2.6,0),ss(.5,D,t)),40,[(m,True)],ds=8.)
LET='KRFSZHNEPB'
def letters2d(F,grow,dot=1.,k=1.,note=None):
    """the eye test, plain: a dot in the middle and ten letters around the edge. grow 0 small, 1 as big as the map asks for"""
    H_,W_=F.H,F.W; q=H_/1080; im=Image.new('RGB',(W_,H_),(24,10,32)); d=ImageDraw.Draw(im); cx,cy=W_/2,H_/2
    for i,c in enumerate(LET):
        a=2*np.pi*(i+.5)/10; x=cx+math.sin(a)*780*q; y=cy-math.cos(a)*400*q; r=math.hypot(x-cx,y-cy)/q; z=26+(r*.235-26)*grow; d.text((x,y),c,font=font('700',max(6,int(z*q))),fill=tuple(int(v*k) for v in(255,247,232)),anchor='mm')
    if grow>0:
        for j,(rr,off) in enumerate(((330,.0),(140,.5))):
            for i in range(8 if j==0 else 6):
                a=2*np.pi*(i+off)/(8 if j==0 else 6); x=cx+math.sin(a)*rr*1.35*q; y=cy-math.cos(a)*rr*.72*q; r=math.hypot(x-cx,y-cy)/q; z=r*.20*grow; (d.text((x,y),'ADGJLMQTUVWXYC'[i+8*j],font=font('700',max(6,int(z*q))),fill=tuple(int(v*k) for v in(255,214,61)),anchor='mm') if z>8 else None)
    z=14*q*dot; d.ellipse((cx-z,cy-z,cx+z,cy+z),fill=(255,79,163)) if False else d.ellipse((cx-z,cy-z,cx+z,cy+z),fill=(255,214,61)); 
    if note: d.text((cx,cy+72*q),note,font=font('600',int(38*q)),fill=(200,180,210),anchor='mm')
    return np.array(im)
def eyetest(F,t,T,D):
    T0=T-t; k=ss(0,.4,t); n=None if t<W('keep your')-T0-.1 or t>W('Now try')-T0-.1 else 'keep looking here'; pu=1+.35*math.exp(-t*3)*math.sin(t*9); return letters2d(F,0.,pu,float(k),n)
def bigletters(F,t,T,D):
    T0=T-t; g=float(back((t-(W('HUGE')-T0-.35))/.55)) if t>W('HUGE')-T0-.35 else 0.; return letters2d(F,g,1.)
def share(F,t,T,D):
    """the middle inch of the view takes half of the sheet"""
    w=F.world('navy'); m=Mesh(); d=Mesh(); T0=T-t; a=W('middle')-T0-.1; b_=W('edges')-T0-.1; c1,c2=np.array(hexc('#ffd63d')),np.array(hexc('#4f9ad8')); cut=math.log(1/8); ga=ss(a,a+.5,t); gb=ss(b_,b_+.5,t)
    wi=np.ones((NT_,NT_,3))*PLUM; sh=wi.copy(); k=(aa(cut-WS,wpx())*ga)[...,None]; wi=wi*(1-k)+c1*k; k=(aa(WS-cut,wpx())*gb)[...,None]; wi=wi*(1-k)+c2*k; k=(aa(cut-SS,SPX)*ga)[...,None]; sh=sh*(1-k)+c1*k; k=(aa(SS-cut,SPX)*gb)[...,None]; sh=sh*(1-k)+c2*k; F.paint(WIN,u8(wi)); F.paint(SHEET,u8(sh)); rig(m,t)
    wd=3.9*LS/(2*np.pi); xm=CSH[0]-wd/2+wd*(1+cut/LS)/2; flat_txt(d,'middle',(xm,2.62,.16),.30,(.25,.10,.20),pop(t,a+.5)); flat_txt(d,'edges',(CSH[0]+wd/2+wd*cut/LS/2,2.62,.16),.32,(1,1,1),pop(t,b_+.45))
    e=lerp((-.4,2.7,8.5),(.4,2.7,7.9),t/D); return F.go(w,e,(0,2.55,0),40,[(m,True),(d,False)],ds=8.)
@world
def world_scan(R):
    """a brain scanner cut in half, with someone lying in it"""
    w=World(R); m=Mesh(); m.add([(-9,0,-5),(9,0,-5),(9,0,6),(-9,0,6)],[(0,2,1),(0,3,2)],n=np.tile([0,1.,0],(4,1)),uv=np.array([(-9,-5),(9,-5),(9,6),(-9,6)])*.4,col=(.66,.78,.84),layer=5)
    for i in range(18): bx(m,(-8.5+1.*i,2.6,-3.05),(1.0,5.2,.1),hexc('#9fc8cc') if i%2 else hexc('#a9d0d2'),.0,layer=FLAT)
    # the ring: only its back half
    a=np.linspace(-np.pi/2,np.pi/2,2); O,I=2.05,1.02; c=V(-1.2,1.95,-.4); wd=1.35
    n=56; th=np.linspace(0,2*np.pi,n+1); cs=[(O*1.0,-wd),(O*1.03,-wd*.8),(O*1.03,wd*.8),(O,wd),(I*1.12,wd),(I,wd*.85),(I,-wd*.85),(I*1.12,-wd),(O,-wd)]; P,F,U=lathe([(r_,y) for r_,y in cs],72); T_=mat(c,rot((0,0,1),np.pi/2)); w.ring_=m.add(P,F,col=(.96,.95,.93),T=T_,angle=40,layer=FLAT); 
    # cut faces are drawn by hand: cover plates at z=c.z where the front is clipped away
    w.add(m,cast=True).clip=True; q=Mesh()
    for sg in(-1,1): y0=c[1]+sg*(O+I)/2; bx(q,(c[0],y0,c[2]+.0),(2*wd*.98,(O-I)*.98,.03),(1,.90,.80),.0,layer=FLAT); bx(q,(c[0],y0,c[2]+.02),(2*wd*.86,(O-I)*.74,.03),hexc('#c8603f'),.0,layer=FLAT); [bx(q,(c[0]-wd*.74+wd*.30*i,y0,c[2]+.04),(.10,(O-I)*.62,.03),hexc('#ffc06a'),.0,layer=FLAT) for i in range(6)]
    bx(q,(1.0,1.08,-.4),(6.4,.16,.72),hexc('#5f86a8'),.03,layer=FLAT); bx(q,(1.0,1.20,-.4),(6.3,.12,.62),(1,.98,.94),.04,layer=FLAT); bx(q,(3.4,.5,-.4),(.9,1.0,.6),hexc('#7a9ab8'),.03,layer=FLAT)
    w.add(q); w.c=c; w.cl=c[2]; w.kw={**DAY,'ambLo':(.46,.46,.62),'ambHi':(.66,.66,.76),'sunC':(1.02,1.0,.94),'ds':7.,'bgA':(.5,.6,.6),'bgB':(.5,.6,.6)}; w.light=dict(L=(-.35,.8,.75),center=(0,1,0),size=17); return w
def scanner(F,t,T,D):
    """a growing ring and a turning wedge on the little screen; at the same moment, stripes sweep over the sheet"""
    w=F.world('scan'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; r0=W('a growing')-T0-.1; w0=W('a turning')-T0-.05; mv=W('and watched')-T0-.1; ph=(t*.42)%1; wm=np.ones((NT_,NT_,3))*(.10,.10,.14); sm=np.ones((NT_,NT_,3))*PLUM; chk=np.sign(np.sin(WS*7.5)*np.sin(WT*9))*.5+.5; wedge=(w0<t<mv) or (t>=mv and int((t-mv)/1.1)%2==1)
    if t>r0:
        if wedge: d_=np.abs(np.mod(WT-(t-w0)*1.6+np.pi,2*np.pi)-np.pi); k=aa(.42-d_,.02); d2=np.abs(np.mod(ST-(t-w0)*1.6+np.pi,2*np.pi)-np.pi); k2=aa(.42-d2,.03)
        else: s0=-LS+ (((t-r0)*.60)%1.15)*LS; k=aa(.32-np.abs(WS-s0),wpx()*1.); k2=aa(.32-np.abs(SS-s0),SPX*1.5)
        wm=wm*(1-k[...,None])+(np.array((1,.97,.90))*(.25+.75*chk)[...,None])*k[...,None]; sm=sm*(1-k2[...,None])+np.array(Yl)*k2[...,None]
    F.paint(MISC,u8(wm)); F.paint(SHEET,u8(sm)); c=w.c
    h=hum(**VIEW,wr=((-.24,.82,.02),(.24,.82,.02)),blink=0.,up=.6,hd=(0,0)); LYX=np.c_[V(0,0,-1),V(-1,0,0),V(0,1,0)]; m.merge(h,mat((1.05,1.36,-.4),LYX,1.12))
    scr=V(-1.05,2.50,-.55); bx(m,scr+V(0,0,-.03),(.70,.70,.05),hexc('#3a3246'),.02,layer=FLAT); window(d,scr+V(0,0,.02),.30,MISC,rim=None); cyl(m,scr+V(0,.35,-.03),scr+V(0,.52,-.03),.03,.03,hexc('#3a3246'),8)
    # the sheet, pulled out large on a stand
    sheetm(d,(3.0,2.95,.4),3.0,t=t,wav=.02); [cyl(m,(3.0+a,1.4,.35),(3.0+a*1.25,.0,.3),.03,.03,hexc('#5d3230'),8) for a in(-1.0,1.0)] if False else None; P,F_,N=tube(curve([(-1.95,1.75,-.2),(-.9,3.9,.1),(1.0,4.35,.2),(1.95,3.6,.35)],30),.028,6); d.add(P,F_,N,col=hexc('#ffd670'),layer=FLAT)
    e=lerp((-1.2,2.3,7.4),(.9,2.55,8.0),ss(.4,mv+.4,t)); return F.go(w,e,lerp((-.7,1.9,0),(.95,2.15,0),ss(.4,mv+.4,t)),42,[(m,True),(d,False)],clipN=(0,0,1),clipD=w.cl,ds=7.)
def known(F,t,T,D):
    """the map itself: rings and spokes in the window, a plain grid on the sheet"""
    w=F.world('navy'); m=Mesh(); a=2*np.pi/12; u=ss(.0,1.1,t)*1.05; C=np.array(Yl); f=lambda s_,th,px:np.minimum(np.abs(np.mod(th/a+.5,1)-.5),np.abs(np.mod(s_/a+.5,1)-.5)); k=aa(.055-f(WS,WT,0),wpx()/a*1.2)*(WR<u); wi=PLUM*(1-k[...,None])+C*k[...,None]; k=aa(.055-f(SS,ST,0),SPX/a*1.2)*(np.exp(SS)<u); sh=PLUM*(1-k[...,None])+C*k[...,None]; F.paint(WIN,win_img(wi)); F.paint(SHEET,u8(sh)); rig(m,t)
    P3(m,(.42,0,.9),-.35+.0,.8,**WK,wr=((-.30,.95,.22),(.30,.95,.22)),hd=(rd(.4*math.sin(t*1.3)),-.25),smile=.6); e=lerp((-.3,2.4,8.6),(.2,2.5,8.0),t/D); return F.go(w,e,(0,2.45,0),40,[(m,True)],ds=8.)
SH=[(0,ask),(W('People usually')-.12,follow),(W("So it's not")-.12,cover),(W("It's further")-.12,ride),(W("There's one")-.12,tape),(W('It works')-.12,pins),(W('But the picture')-.12,warped),(W('Look at')-.35,eyetest),(W("It's hard")-.25,bigletters),(W('The middle of your')-.15,share),(W('In nineteen')-.15,scanner),(W('So we know')-.12,known)]
REEL=R3(4,SH,[(W('In nineteen')+.1,W('showed them')-.1,'1995','a team led by Martin Sereno')])
