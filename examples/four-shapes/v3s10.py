"""Scene 10: Nothing's on"""
from v3 import *
from v3s4 import scenepic
from v3s6 import eqline
s=S3(10); W=s.w
def bed_again(F,t,T,D):
    """the bedroom from the start, the same drift down to the pillow"""
    w=F.world('bed'); q=two(t); m=sleeper(q,blink=float(np.clip(.45+.35*math.sin(q*.9+1.2)+.5*ss(D-1.6,D-.6,q),.25,1)),up=.3,smile=.3); fo=getattr(F,'fan0',None) or fanblades(F); m.merge(fo,mat((.55,3.0,-.35),rot((1,0,0),-np.pi/2)@rot((0,0,1),t*2.6))); e=lerp((.35,4.9,2.6),(-1.15,3.0,.7),ss(-.4,D+.6,t)); return F.go(w,e,lerp((-.95,.35,-.75),(-1.9,.75,-1.15),ss(-.4,D+.6,t)),44,[(m,True)],roll=lerp(.06,-.03,t/D).item(),**NIGHT2)
def shows(F,t,T,D):
    """eyes shut; a spiral hangs in the dark above the bed"""
    w=F.world('bed'); q=two(t); d=Mesh(); T0=T-t; m=sleeper(q,blink=1.,smile=.35,turn=.18); k=W('a spiral')-T0-.1; g=pop(t,.35,.7)*(1-ss(k-.05,k+.2,t)); g2=pop(t,k+.1,.6); e=lerp((-.55,1.75,.55),(-.85,1.70,.15),t/D); c=V(-1.95,1.83+.04*math.sin(t*1.5),-1.85); R_=face_cam(c,e)
    if g>.03: Q=Mesh(); n=6; h=.32; quad(Q,[(-1.0,-1.0,-.02),(1.0,-1.0,-.02),(1.0,1.0,-.02),(-1.0,1.0,-.02)],(.13,.04,.16)); [quad(Q,[((u_-n/2+dx)*h,(v_-n/2+dy)*h,0) for dx,dy in((.05,.05),(.95,.05),(.95,.95),(.05,.95))],PK if (u_+v_)%2 else PL) for u_ in range(n) for v_ in range(n)]; d.merge(Q,mat(c,R_@rot((0,0,1),.08*math.sin(t)),.50*g))
    if g2>.03: floating(d,'spiral',c,.52*g2,t*.8,R_)
    return F.go(w,e,(-2.0,1.50,-1.75),50,[(m,True),(d,False)],ds=3.2,mott=1.8,**NIGHT2)
def allday(F,t,T,D):
    """everything the sleeper saw today, on the one small warped screen"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t
    if not hasattr(F,'day'):
        import v3s8,v3s9; from v3s9 import cards
        def shot(wn,e,at,f=60,ex=()): im=F.go(F.world(wn),e,at,f,list(ex)); H_,W_=im.shape[:2]; return np.array(Image.fromarray(im[:,(W_-H_)//2:(W_+H_)//2]).resize((NT_,NT_)))
        F.day=[scenepic(),shot('campus',(0,1.7,5.),(0,1.7,-3)),shot('sitting',(.8,1.6,2.6),(0,1.4,-1)),shot('meadow',(-1,2.6,7.),(1.,3.,-3)),shot('apt',(.6,1.5,1.4),(-.1,1.2,-1.4),60)]
    L=F.day; pr=1.05; i=int(t/pr)%5; u=t/pr-int(t/pr); k=ss(.75,1.,u); P=(L[i]*(1-k)+L[(i+1)%5]*k); r=np.exp(SS); x=((r*np.sin(ST)+1)/2*(NT_-1)).astype(int).clip(0,NT_-1); y=((1-r*np.cos(ST))/2*(NT_-1)).astype(int).clip(0,NT_-1); F.paint(SHEET,P[y,x].astype('u1')); insheet(d,t); wire(d,w,t,1.,12); tn=ss(W('never notice')-T0-.2,W('never notice')-T0+.3,q); P3(m,(.55,-1.02,-.75),1.05-2.2*float(tn),1.15,**WK,hd=(0,rd(-.18*(1-float(tn)))),smile=.5,blink=1. if q%2.6<.12 else 0.)
    e=lerp((1.9,.8,2.0),(-.3,1.0,12.4),ss(.4,W('all day')-T0+.6,t)); return F.go(w,e,lerp((2.2,.72,-1.4),(0,.6,-.4),ss(.4,W('all day')-T0+.6,t)),42,[(m,True),(d,False)])
DK=dict(ambLo=(.10,.08,.19),ambHi=(.17,.14,.30),sunC=(.20,.18,.32),bgA=(.02,.012,.04),bgB=(.03,.018,.06),vig=.5)
def nothing(F,t,T,D):
    """the lights are off in there. The sheet glows with its own stripes, then they go out one at a time"""
    w=F.world('inside'); q=two(t); m=Mesh(); d=Mesh(); T0=T-t; k=ss(0,1.0,t); a=ss(W('nothing on')-T0+.4,W('So for')-T0-.1,t); out=W('SCREEN',2)-T0+1.0; f=np.floor((SS+LS)/(2*np.pi/9.)); n=6; g=pat('stripes',SS,ST,SPX,A=9.,ph=.0); lv=a*(1-np.clip((t-out-.42*np.mod(f*2,n))/.5,0,1)); F.paint(SHEET,u8(PLUM2*(1-lv[...,None])+g*lv[...,None])); insheet(d,t); wire(d,w,t,0.,0); P3(m,(.55,-1.02,-.75),1.05,1.15,**WK,hd=(0,rd(-.18)),smile=.3,blink=0. if t<out+3 else 1.); kw={x:tuple(lerp(w.kw.get(x,(.5,.5,.5)),y,k)) for x,y in DK.items() if x!='vig'}; u=ss(.5,out,t); e=lerp((-.3,1.0,12.4),(1.35,.70,3.4),u); return F.go(w,e,lerp((0,.6,-.4),(1.95,.66,-1.3),u),42,[(m,True),(d,False)],vig=.5,**kw)
def endscreen(F,t,T,D):
    """dark, slow specks, room for the next video"""
    w=voidw(F,bgA=(.045,.015,.07),bgB=(.02,.008,.035)); d=Mesh(); specks(d,t,80,k=.45); floating(d,'tunnel',(0,.95+.03*math.sin(t*.9),0),1.45,t*.45,dim=.80); txt(d,'Close Quarters Explains',(0,-1.45,.4),.50,Yl,pop(t,.5,.5)); txt(d,'Music: Close Quarters',(0,-2.15,.4),.27,(.92,.86,.94),pop(t,.9,.5)); im=F.go(w,(0,-.2,8.2),(0,-.25,0),44,[(d,False)]); return fm.fade(im,ss(0,1.,t)*(1-ss(D-1.0,D-.1,t)))
SH=[(0,bed_again),(W('and a grid')-.15,shows),(W('Your brain')-.2,allday),(W('But right')-.5,nothing),(W('SCREEN',2,end=True)+4.7,endscreen)]
REEL=R3(10,SH)
