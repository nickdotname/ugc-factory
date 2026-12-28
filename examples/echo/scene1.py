"""The approved cave opening, retimed to the approved recording. Its finished sound is full/scene-01-approved-mix.wav"""
from kit import *
from timeline import S as TL
import film as fm
from scipy.interpolate import PchipInterpolator
AN=np.array([(0,0),(2.6,2.6),(4.95,5.6),(8.3,9.9),(9.4,14.6),(10.549,17.299),(10.55,17.3),(12.299,18.319),(12.3,18.32),(13.35,19.42),(14.2,20.7),(15.099,21.899),(15.1,21.9),(16.7,24.2),(18.6,27.2),(20.9,30.3),(24.25,33.6),(25.72,36.1),(26.9,37.4),(27.8,38.8),(29.95,40.9),(30.15,41.1),(31.12,42.0),(32.27,43.1),(33.05,43.75),(37.6,49.8),(39.72,53.4),(42.95,56.3),(43.3,56.6),(44.68,58.4),(46.75,60.9),(47.0,61.2),(47.25,61.9),(48.95,63.9),(51.15,64.9),(54.85,70.45),(56.0,71.4),(58.5,73.9),(61.6,79.6),(64.3,83.3),(66.5,86.1),(68.3,87.9),(69.3,89.45),(71.0,92.55),(74.45,96.1),(78,99.65)],float)
DUR1=99.5
def old(T): return float(np.interp(T,AN[:,1],AN[:,0]))
def new(t): return float(np.interp(t,AN[:,0],AN[:,1]))
fm.LAB1=[(new(a),new(b_),x,y) for a,b_,x,y in [(39.0,43.3,'dvergmál','dwarf talk'),(44.7,47.1,'yamabiko','mountain spirit'),(48.5,50.8,'Echo','the nymph')]]
def small_hello(F,T):
    """only the eyes; a small hello goes out and a smaller one comes back"""
    t=T-15.25; m=Mesh(); w=World(F.R); w.light=dict(L=(0,1,0)); w.kw=dict(fm.NIGHT,bgA=(0,0,0),bgB=(0,0,0),ink=(0,0,0)); u=two(t); op=1.
    for b0 in (-.35,1.72): op*=1-max(0,1-abs(u-b0)/.10)
    look=0. if t<.5 else .85 if t<1.65 else -.2; wd=1. if t>.9 else .85
    for s_ in (-1,1):
        ico(m,(s_*.040,0,0),(.027,.030*wd*max(op,.03),.012),(.97,.96,.90),3,emis=2); ico(m,(s_*.040+.011*look,-.001,.011),(.0125,.0145*max(op,.03),.004),(.05,.03,.06),2,emis=2); ico(m,(s_*.040+.011*look+.004,.005,.0165),(.0036,.0036*max(op,.03),.002),(1,1,1),1,emis=2)
    if t>0:
        k=np.clip(t/.95,0,1); 
        if k<1: m.merge(word3d('hello?',.052*(1-.35*k),(.03+.34*eo(k),-.075+.09*k,.05-.3*k),np.eye(3),np.array(CY)*(1-.55*k),t))
        v=(t-.95)/1.0
        if 0<v<1: m.merge(word3d('hello?',.030*(1-.2*v),(.40-.30*v,.105-.06*v,-.2),np.eye(3),np.array(CY)*V(.42,.5,.74)*(1-ss(.5,1,v)),t+2))
    im=F.go(w,(.02,.02,1.25-.03*3-.02*max(t,0)),(0,.0,0),30,[(m,False)],sun=False,ds=1.); return im
class R1:
    n=1; dur=DUR1; shots=[(new(a),f) for a,b_,f in fm.SHOTS]; lab=fm.LAB1
    def frame(s,F,T):
        if 14.9<=T<17.3: return small_hello(F,T)
        t=old(T); im=fm.black(F)
        for a,b_,f in fm.SHOTS:
            if a<=t<b_: im=f(F,t-a,t); break
        if T>DUR1-.5: im=fade(im,1-ss(DUR1-.5,DUR1-.05,T))
        return labels(np.ascontiguousarray(im),T,s.lab)
REEL=R1()
