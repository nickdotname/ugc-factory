"""The dark tilted map of the city films, drawn from the real one (citydata/, city_data.py): a thick line with its stops, a huge number, what is said.
Pictures only so far (Dylan, 2026-12-26).      python studio/film/citymap.py OUTDIR"""
import gzip, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]; D = os.path.join(HERE, 'citydata') + os.sep
import numpy as np
from PIL import Image, ImageDraw
from nyc import big, lay, spoken, F, FAT, WHT, YEL


class C:
    def __init__(s,n): s.d=json.load(gzip.open(D+n+'.json.gz','rt')); s.la,s.lo=s.d['origin']; s.kx=111320*math.cos(math.radians(s.la))
    def at(s,la,lo): return np.array([(lo-s.lo)*s.kx/10,(la-s.la)*11113.2])
def way(P,R,step=24):
    P=[np.array(p,float) for p in P]; o=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        n=np.linalg.norm; r=min(R,n(a-b)*.48,n(c-b)*.48); s=b+(a-b)/n(a-b)*r; e=b+(c-b)/n(c-b)*r; o+=[s*(1-u)**2+b*2*u*(1-u)+e*u*u for u in np.linspace(0,1,25)]
    o.append(P[-1]); o=np.array(o); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]
    at=lambda s:np.array([np.interp(s,d,o[:,0]),np.interp(s,d,o[:,1])]); head=lambda s:(lambda v:v/np.linalg.norm(v))(at(min(d[-1],s+.3))-at(max(0,s-.3))); return at,head,d[-1]
def chart(name, line, col, tags, places, mid, deg, wide, title, y, said, sk, circle=None, tilt=.62):
    """Dark tilted map. mid: (la,lo) at picture centre; deg: turned; wide: metres across the middle."""
    c=C(name); SS=2; W,H=1080*SS,1920*SS; m=c.at(*mid); a=math.radians(deg); k=W/(wide/10)
    # ground plane seen from a tilted camera
    ca,sa=math.cos(a),math.sin(a); f=1.9*H
    def pr(P):
        P=np.asarray(P,float).reshape(-1,2)-m; x=(P[:,0]*ca+P[:,1]*sa)*k; y=(-P[:,0]*sa+P[:,1]*ca)*k; d=f+y*math.sin(tilt); d=np.maximum(d,f*.2); return np.c_[W/2+x*f/d, H*.54-y*math.cos(tilt)*f/d]
    im=Image.new('RGB',(W,H),(17,32,82)); d=ImageDraw.Draw(im); L=lambda l:np.asarray(l,float).reshape(-1,2)/100
    def fill(shapes,col,hole):
        for g in shapes:
            q=pr(L(g[0]))
            if q[:,0].max()<0 or q[:,0].min()>W or q[:,1].max()<0 or q[:,1].min()>H: continue
            d.polygon([tuple(p) for p in q],fill=col); [d.polygon([tuple(p) for p in pr(L(h))],fill=hole) for h in g[1:]]
    fill(c.d['land'],(42,54,98),(17,32,82)); fill(c.d['parks'],(33,84,78),(42,54,98)); fill(c.d['piers'],(42,54,98),(17,32,82))
    for cl,br,l in sorted(c.d['roads'],key=lambda r:r[0]!='residential'):
        q=pr(L(l)); w={'residential':1,'tertiary':2,'secondary':3,'primary':4,'trunk':6,'motorway':6}.get(cl,2)*SS*.8; d.line([tuple(p) for p in q],fill=(84,100,152) if w<3 else (122,140,196),width=max(1,int(w)))
    for l in c.d['houses'] if wide<9000 else []:
        q=pr(L(l[2])); d.polygon([tuple(p) for p in q],fill=(58,72,120))
    if name=='queens': [d.line([tuple(p) for p in pr(L(l))],fill=(190,200,235),width=int((14 if t=='runway' else 3)*SS)) for t,w,l in c.d['aero'] if t in('runway','taxiway')]
    if circle:
        cc,r=circle; o=c.at(*cc); q=[tuple(p) for p in pr([o+r/10*np.array([math.cos(t),math.sin(t)]) for t in np.linspace(0,2*math.pi,200)])]; g=Image.new('RGBA',(W,H)); e=ImageDraw.Draw(g); e.polygon(q,fill=(*col,70)); im.paste(g,(0,0),g); d=ImageDraw.Draw(im); d.line(q+q[:2],fill=(255,255,255),width=17*SS,joint='curve'); d.line(q+q[:2],fill=col,width=11*SS,joint='curve')
    for pts,co,wd,rd in line:
        at,_,n=way([c.at(*p) for p in pts],rd); q=[tuple(p) for p in pr([at(s) for s in np.linspace(0,n,900)])]; [(d.line(q,fill=k_,width=int(w_*SS)),[d.ellipse([x_-w_*SS/2,y_-w_*SS/2,x_+w_*SS/2,y_+w_*SS/2],fill=k_) for x_,y_ in q]) for k_,w_ in (((255,255,255),wd+8),(co,wd))]
    im=im.resize((1080,1920),Image.LANCZOS); sh=Image.linear_gradient('L').resize((1080,520)).transpose(Image.FLIP_TOP_BOTTOM); im.paste(Image.new('RGB',(1080,520),(8,14,40)),(0,0),sh.point(lambda v:int(v*.75))); im=im.convert('RGBA'); d=ImageDraw.Draw(im); P=lambda la,lo:tuple(pr([c.at(la,lo)])[0]/SS)
    for s,la,lo in places: x,yy=P(la,lo); d.text((x,yy),s,font=F(FAT,25),fill=(176,190,232),anchor='mm',stroke_width=4,stroke_fill=(14,22,52))
    for s,la,lo,dx,dy in tags:
        x,yy=P(la,lo); f_=F(FAT,36); w=f_.getlength(s); d.line([(x,yy),(x+dx,yy+dy)],fill=(255,255,255),width=5); d.ellipse([x-15,yy-15,x+15,yy+15],fill=(255,255,255),outline=(12,14,24),width=5); bx,by=x+dx,yy+dy; d.rounded_rectangle([bx-w/2-20,by-34,bx+w/2+20,by+34],12,fill=(8,9,14)); d.text((bx,by),s,font=f_,fill=(255,255,255),anchor='mm')
    lay(im,big(tuple(title)),y); lay(im,spoken(tuple(said),sk),1500); credit(im); return im
def credit(im):
    d=ImageDraw.Draw(im); d.text((540,1890),'Map data © OpenStreetMap contributors, NYC Open Data',font=F('LiberationSans-Regular.ttf',24),fill=(255,255,255,235),anchor='mm',stroke_width=2,stroke_fill=(10,12,24,200))
if __name__=='__main__':
    Y=(252,204,10)
    R_=[(40.6345,-74.0216),(40.6395,-74.0300),(40.6462,-74.0420),(40.6470,-74.0580),(40.6441,-74.0722)]
    A=chart('harbor',[(R_,Y,20,60)],Y,[('BAY RIDGE',40.6345,-74.0216,-10,110),('ST GEORGE',40.6441,-74.0722,60,-100)],[('STATEN ISLAND',40.6335,-74.0800),('BROOKLYN',40.6480,-74.0120),('UPPER BAY',40.6590,-74.0480)],(40.6520,-74.0480),0,7000,[('150 FEET',190,YEL),('DUG BY 1925',110,WHT)],330,['AND','THEY','STARTED','DIGGING.'],3)
    N_=[(40.7702,-73.9178),(40.7758,-73.9119),(40.7807,-73.9068),(40.7735,-73.8872),(40.7735,-73.8840)]
    B=chart('queens',[(N_[:2],(170,150,70),12,14),(N_[1:],Y,20,14)],Y,[('DITMARS BLVD',40.7751,-73.9120,-10,130),('LAGUARDIA',40.7735,-73.8840,-30,-120)],[('ASTORIA',40.7690,-73.9080),('RIKERS ISLAND',40.7915,-73.8850)],(40.7765,-73.8960),0,4300,[('$645 MILLION',150,YEL),('ALREADY IN THE PLAN',84,WHT)],330,['THEN','ASTORIA','SAID','NO.'],3)
    D_=chart('midtown',[],(255,150,90),[('21ST STREET',40.7415,-73.9960,-130,120),('64TH STREET',40.7672,-73.9745,150,-110)],[('HUDSON RIVER',40.7560,-74.0135),('EAST RIVER',40.7450,-73.9645),('CENTRAL PARK',40.7790,-73.9680)],(40.7541,-73.9845),-29,6200,[('1.9 MILES WIDE',150,YEL),('RIVER TO RIVER',84,WHT)],330,['ONE','DOME','OVER','MIDTOWN.'],1,circle=((40.7541,-73.9845),1500))
    for n,i in zip(('a','b','c'),(A,B,D_)): i.convert('RGB').save(os.path.join(sys.argv[1],'map_%s.jpg'%n),quality=93)
