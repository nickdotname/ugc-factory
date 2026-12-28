from film import *
F=Film(1920,1080,2); w=F.world('hall'); w.sec.vis=True; import film
_o=film.letters
def line(parts,y,size,x):
    for s,c in parts:
        for wd in s.split(' '):
            W=letters(wd,size)[1]; m.merge(word3d(wd,size,(x+W/2,y,z+.4),np.eye(3),c,0.,amp=0.)); x+=W+size*.24
        x+=size*.12
m=Mesh(); X0,X1=6.3,33.3; z=.95
hp=F.pmesh((6,.05,-.45),math.pi/2,**{**CUP,'head_kw':dict(mouth=.3,wide=.6)})
bx(m,((X0+X1)/2,-.55,z),(X1-X0,.62,.10),hexc('#ffd670'),.02)
for i in range(28):
    x=X0+(X1-X0)*i/27; h=.36 if i%9==0 else .18; bx(m,(x+(.05 if i==0 else -.05 if i==27 else 0),-.24-h/2,z+.07),(.05,h,.04),(.18,.10,.12))
Yl=hexc('#ffd63d'); Wt=(1,.98,.93); Or=hexc('#ff8a4a')
line([('distance',Or),('=',Wt),('speed',Wt),('×',Wt),('time',Yl),('÷',Wt),('2',Wt)],-2.35,1.45,7.6)
line([('89 ft',Or),('=',Wt),('1,125 ft/s',Wt),('×',Wt),('0.158 s',Yl),('÷',Wt),('2',Wt)],-4.35,1.20,7.6)
d=Mesh(); 
for i in range(7): o=(i-3)*.30; dart(d,[V(20,2.2+o,-.4),V(33.1,2.7+o,-.5)],3.0-abs(i-3)*.4,8.6-abs(i-3)*.4,.13)
im=F.go(w,(19.6,.6,24),(19.6,.2,0),42,[(hp,True),(m,True),(d,False)],sun=False,TP=(27,2.6,-.2),TR=10.,TC=CYL,clipD=.5,clipN=(0,0,1),ambLo=(.34,.38,.62),ambHi=(.66,.70,.92),ds=20.,vig=.3,desat=.25)
Image.fromarray(np.ascontiguousarray(im)).save('equation-still.png')
