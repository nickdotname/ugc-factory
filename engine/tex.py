import numpy as np, math
from PIL import Image, ImageDraw, ImageFilter
N=1024; K=2
def wob(r,p0,p1,n=14,a=.02):
    t=np.linspace(0,1,n); p=np.outer(1-t,p0)+np.outer(t,p1); d=np.linalg.norm(np.subtract(p1,p0)); q=np.cumsum(r.normal(size=(n,2)),0)*a*d; q-=np.outer(t,q[-1]); return p+q
def vline(d,p,w0,w1,col,off):
    n=len(p)
    for i in range(n-1):
        w=w0+(w1-w0)*i/n; w=max(1,w)
        for ox,oy in off:
            a=(p[i][0]+ox,p[i][1]+oy); b=(p[i+1][0]+ox,p[i+1][1]+oy); d.line([a,b],fill=col,width=int(round(w)))
def base(col): return Image.new('RGBA',(N*K,N*K),col+(255,))
S=N*K; OFF=[(i*S,j*S) for i in (-1,0,1) for j in (-1,0,1)]
def blob(r,c,R,n=16,j=.25,ax=1.): 
    a=np.linspace(0,2*np.pi,n,endpoint=False); q=R*(1+r.normal(size=n)*j); return [(c[0]+q[i]*np.cos(a[i])*ax,c[1]+q[i]*np.sin(a[i])) for i in range(n)]
def poly(d,p,col):
    for ox,oy in OFF: d.polygon([(x+ox,y+oy) for x,y in p],fill=col)
def rock(seed=1,tones=((232,222,206),(212,200,184),(246,238,224)),ink=(70,52,50)):
    r=np.random.default_rng(seed); im=base((228,217,200)); d=ImageDraw.Draw(im)
    for i in range(60): poly(d,blob(r,r.uniform(0,S,2),r.uniform(40,190),ax=1.8),tones[r.integers(3)]+(255,))
    im=im.filter(ImageFilter.GaussianBlur(5)); d=ImageDraw.Draw(im)
    for i in range(9): # strata
        y=r.uniform(0,S); p=wob(r,(-20,y),(S*.5+r.uniform(0,S*.5),y+r.uniform(-60,60)),30,.012); vline(d,p,4,1,ink,OFF); vline(d,p+[0,9],7,2,(196,182,166),OFF)
    for i in range(12): # cracks with forks
        p0=r.uniform(0,S,2); a=r.uniform(0,2*np.pi); L=r.uniform(160,560); p1=p0+L*np.array([np.cos(a),np.sin(a)]); p=wob(r,p0,p1,16,.05); vline(d,p,8,1,ink,OFF)
        for k in range(r.integers(1,3)):
            j=r.integers(3,12); a2=a+r.choice([-1,1])*r.uniform(.4,.9); vline(d,wob(r,p[j],p[j]+L*.35*np.array([np.cos(a2),np.sin(a2)]),8,.05),4,1,ink,OFF)
    for i in range(150): # chips: little hatch ticks
        c=r.uniform(0,S,2); a=r.uniform(-.5,.5); l=r.uniform(12,46); 
        for k in range(r.integers(1,4)): q=c+[k*9,k*11]; vline(d,np.array([q,q+[l*np.cos(a),l*np.sin(a)]]),3,2,(120,98,92),OFF)
    for i in range(260): c=r.uniform(0,S,2); R=r.uniform(2,6); poly(d,blob(r,c,R,8),(104,84,80,255))
    return im
def floor(seed=4):
    r=np.random.default_rng(seed); im=base((226,206,176)); d=ImageDraw.Draw(im)
    for i in range(60): poly(d,blob(r,r.uniform(0,S,2),r.uniform(30,170),ax=1.5),[(214,192,160),(236,218,190),(204,182,152)][r.integers(3)]+(255,))
    im=im.filter(ImageFilter.GaussianBlur(4)); d=ImageDraw.Draw(im); ink=(82,60,50)
    for i in range(7): p0=r.uniform(0,S,2); a=r.uniform(0,6.3); vline(d,wob(r,p0,p0+r.uniform(200,600)*np.array([np.cos(a),np.sin(a)]),18,.06),4,1,ink,OFF)
    for i in range(420): c=r.uniform(0,S,2); poly(d,blob(r,c,r.uniform(2,7),8,ax=1.5),(120,94,76,255))
    for i in range(34): 
        c=r.uniform(0,S,2); R=r.uniform(9,26); b=blob(r,c,R,9,.15,1.4); poly(d,b,(168,150,132,255))
        for ox,oy in OFF: d.line([(x+ox,y+oy) for x,y in b+b[:1]],fill=ink,width=3)
    return im
def hide(seed=5): # leather w/ stitches & fur ticks
    r=np.random.default_rng(seed); im=base((235,225,212)); d=ImageDraw.Draw(im)
    for i in range(1500):
        c=r.uniform(0,S,2); l=r.uniform(14,34); a=np.pi/2+r.normal()*.25; vline(d,np.array([c,c+[l*np.cos(a),l*np.sin(a)]]),4,2,[(150,120,100),(190,165,140),(120,92,76)][r.integers(3)],OFF[4:5])
    return im
def section(seed=6): # cut rock face with strata & fossils
    r=np.random.default_rng(seed); im=base((210,150,110)); d=ImageDraw.Draw(im); ink=(74,44,40); y=0
    cols=[(206,146,104),(190,126,92),(220,166,120),(176,112,86),(214,156,112)]; ys=np.linspace(0,S,9)
    for i in range(8):
        a=ys[i]; x=np.linspace(0,S,40); f=lambda y0,k: y0+34*np.sin(2*np.pi*x/S*1+k)+14*np.sin(2*np.pi*x/S*3+k*2)
        top=f(a,ys[i]*.01%6 if i else 0); poly(d,list(zip(x,top))+[(S,a+S/8+90),(0,a+S/8+90)],cols[i%5]+(255,))
    for i in range(1,8):
        a=ys[i]; x=np.linspace(0,S,60); vline(d,np.c_[x,a+34*np.sin(2*np.pi*x/S+a*.01%6)+14*np.sin(2*np.pi*x/S*3+(a*.01%6)*2)],5,4,ink,[(0,0)])
    for i in range(90): c=r.uniform(0,S,2); b=blob(r,c,r.uniform(8,30),9,.15,1.5); poly(d,b,(158,104,84,255)); [d.line([(x+ox,y+oy) for x,y in b+b[:1]],fill=ink,width=3) for ox,oy in OFF]
    for i in range(300): c=r.uniform(0,S,2); poly(d,blob(r,c,r.uniform(2,6),7),(120,74,62,255))
    for i in range(7): # ammonites
        c=r.uniform(100,S-100,2); t=np.linspace(0,5.5*np.pi,90); R=4+t*3.4; s=r.uniform(.7,1.2); p=np.c_[c[0]+R*np.cos(t)*s,c[1]+R*np.sin(t)*s]; vline(d,p,3,7,(238,206,166),[(0,0)]); vline(d,p+[3,3],2,3,ink,[(0,0)])
    return im
def paint(seed=7): # painted wall, transparent bg handled as multiply: white bg
    r=np.random.default_rng(seed); W=S; im=Image.new('RGBA',(W,W),(255,255,255,0)); d=ImageDraw.Draw(im)
    red=(150,46,26); och=(204,120,40); blk=(52,34,32)
    def bez(P,n=12):
        P=np.array(P,float); out=[]; m=len(P)
        for i in range(m):
            a,b,c,e=P[(i-1)%m],P[i],P[(i+1)%m],P[(i+2)%m]; t=np.linspace(0,1,n,endpoint=False)[:,None]
            out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-e)*t**2+(-a+3*b-3*c+e)*t**3))
        return np.concatenate(out)
    def bison(cx,cy,s,fl=1,col=red):
        f=lambda P:[(cx+fl*x*s,cy+y*s) for x,y in P]
        body=[(-1.5,-.05),(-1.35,-.45),(-.8,-.62),(-.1,-.78),(.45,-1.12),(.95,-1.0),(1.25,-.62),(1.6,-.45),(1.78,-.05),(1.62,.28),(1.38,.22),(1.2,.45),(.9,.62),(.62,.52),(.2,.42),(-.4,.40),(-.8,.42),(-1.15,.50),(-1.42,.35)]
        b=f(bez(body)); d.polygon(b,fill=col+(255,))
        for lx,lw,k in ((.95,.17,.12),(.62,.15,-.05),(-.95,.2,-.1),(-1.22,.17,.08)): d.polygon(f([(lx-lw,.3),(lx+lw,.3),(lx+k+.07,.85),(lx+k+.09,1.22),(lx+k-.07,1.22),(lx+k-.09,.85)]),fill=col+(255,))
        d.polygon(f(bez([(.35,-1.05),(.95,-.98),(1.3,-.6),(1.1,-.1),(.8,.45),(.45,.2),(.2,-.5)])),fill=tuple(int(v*.62) for v in col)+(255,))
        for h in ((1.42,-.55),(1.22,-.68)): d.line(f(bez([h,(h[0]+.22,h[1]-.12),(h[0]+.2,h[1]-.42),(h[0]+.2,h[1]-.42)])[:36]),fill=blk+(255,),width=int(.07*s))
        d.line(f([(-1.45,-.2),(-1.75,.1),(-1.72,.55)]),fill=blk+(255,),width=int(.05*s)); d.line(b+b[:1],fill=blk+(255,),width=int(.05*s))
        x,y=f([(1.45,-.2)])[0]; d.ellipse([x-.05*s,y-.05*s,x+.05*s,y+.05*s],fill=(250,226,190,255))
    def horse(cx,cy,s,fl=1,col=och):
        f=lambda P:[(cx+fl*x*s,cy+y*s) for x,y in P]
        b=f(bez([(-1.3,-.2),(-1.0,-.5),(-.3,-.42),(.4,-.5),(.75,-.95),(1.0,-1.2),(1.12,-1.1),(1.5,-.78),(1.42,-.66),(1.15,-.72),(1.0,-.4),(.85,.1),(.4,.32),(-.3,.42),(-.9,.3),(-1.25,.15)])); d.polygon(b,fill=col+(255,))
        for lx,k in ((.62,.2),(.35,.05),(-.75,-.12),(-1.05,-.25)): d.polygon(f([(lx-.14,.1),(lx+.14,.1),(lx+k+.05,.7),(lx+k+.05,1.05),(lx+k-.06,1.05),(lx+k-.06,.7)]),fill=col+(255,))
        d.line(f([(.35,-.55),(.62,-.95),(.95,-1.25)]),fill=blk+(255,),width=int(.14*s)); d.line(b+b[:1],fill=blk+(255,),width=int(.045*s))
        for i in range(9): x,y=f([(-.8+i*.17,-.15+.12*((i*7)%3-1))])[0]; d.ellipse([x-.035*s,y-.035*s,x+.035*s,y+.035*s],fill=blk+(255,))
    bison(.36*W,.42*W,.17*W); bison(.80*W,.70*W,.10*W,-1,(178,70,30)); horse(.74*W,.36*W,.13*W,-1); horse(.26*W,.74*W,.10*W,1,(214,140,60))
    def hand(cx,cy,s,a,col): # negative stencil: sprayed cloud with hand gap
        L=Image.new('L',(W,W),0); q=ImageDraw.Draw(L)
        for i in range(900): 
            t=r.uniform(0,6.3); R=abs(r.normal())*s*.62+s*.35; x,y=cx+R*np.cos(t),cy+R*np.sin(t); w=r.uniform(3,s*.09); q.ellipse([x-w,y-w,x+w,y+w],fill=255)
        q.ellipse([cx-s*.95,cy-s*1.0,cx+s*.95,cy+s*.95],fill=255)
        H=ImageDraw.Draw(L); c,sn=np.cos(a),np.sin(a); T=lambda x,y:(cx+(x*c-y*sn)*s,cy+(x*sn+y*c)*s)
        def capl(p,q2,w):
            p,q2=T(*p),T(*q2); H.line([p,q2],fill=0,width=int(w*s)); 
            for z in (p,q2): H.ellipse([z[0]-w*s/2,z[1]-w*s/2,z[0]+w*s/2,z[1]+w*s/2],fill=0)
        capl((0,.2),(0,.05),.5); capl((-.19,-.1),(-.32,-.62),.13); capl((-.06,-.12),(-.1,-.76),.14); capl((.07,-.12),(.1,-.72),.14); capl((.2,-.05),(.3,-.52),.12); capl((-.2,.2),(-.55,-.08),.14); capl((0,.3),(0,.8),.3)
        im.paste(Image.new('RGBA',(W,W),col+(255,)),(0,0),L)
    hand(.55*W,.70*W,.085*W,.15,(172,58,32)); hand(.52*W,.17*W,.08*W,-.3,(172,58,32)); hand(.14*W,.24*W,.075*W,.3,(120,40,30))
    for i in range(26): x,y=(.33+.02*(i%13))*W,(.62+.03*(i//13))*W; d.ellipse([x-9,y-9,x+9,y+9],fill=red+(255,))
    return im
def tiles(seed=8):
    r=np.random.default_rng(seed); im=base((92,70,72)); d=ImageDraw.Draw(im); n=8; w=S//n
    for i in range(n):
        for j in range(n):
            v=r.uniform(.90,1.03); c=tuple(int(min(255,q*v)) for q in (236,240,232)); d.rounded_rectangle([i*w+7,j*w+7,(i+1)*w-7,(j+1)*w-7],18,fill=c+(255,))
            d.line([(i*w+26,j*w+24),(i*w+w*.45,j*w+24)],fill=(255,255,255,255),width=8)
            if r.random()<.1: vline(d,wob(r,(i*w+20,j*w+r.uniform(30,200)),(i*w+w-20,j*w+r.uniform(30,200)),8,.05),4,2,(120,104,104),[(0,0)])
    return im
def wood(seed=9):
    r=np.random.default_rng(seed); im=base((214,160,106)); d=ImageDraw.Draw(im); n=5; h=S//n; ink=(92,52,34)
    for i in range(n):
        v=r.uniform(.86,1.05); d.rectangle([0,i*h,S,(i+1)*h],fill=tuple(int(q*v) for q in (214,160,106))+(255,))
        for k in range(9):
            y=i*h+r.uniform(20,h-20); x=np.linspace(0,S,50); a=r.uniform(4,16); vline(d,np.c_[x,y+a*np.sin(2*np.pi*x/S*r.integers(1,4)+r.uniform(0,6))],3,2,(170,116,72),[(0,0)])
        d.line([(0,i*h),(S,i*h)],fill=ink+(255,),width=11); x=r.uniform(0,S); d.line([(x,i*h),(x,(i+1)*h)],fill=ink+(255,),width=8)
        for sx in (x-34,x+34):
            for sy in (i*h+50,(i+1)*h-50): d.ellipse([sx-9,sy-9,sx+9,sy+9],fill=(100,66,50,255))
    return im
def grass(seed=10):
    r=np.random.default_rng(seed); im=base((222,232,196)); d=ImageDraw.Draw(im)
    for i in range(50): poly(d,blob(r,r.uniform(0,S,2),r.uniform(40,180),ax=1.5),[(206,220,176),(236,242,214)][r.integers(2)]+(255,))
    for i in range(420):
        c=r.uniform(0,S,2); 
        for k in (-1,0,1): vline(d,np.array([c+[k*7,0],c+[k*13,-r.uniform(18,34)]]),5,2,(120,146,96),OFF[4:5])
    return im
def fin(im): return np.array(im.resize((N,N),Image.LANCZOS).convert('RGBA'))
def all_tex(): return [fin(f()) for f in (rock,floor,hide,section,paint,tiles,wood,grass)]
if __name__=='__main__':
    T=all_tex(); Image.fromarray(np.concatenate(T,1)).convert('RGB').resize((2000,400)).save('tex.png')
