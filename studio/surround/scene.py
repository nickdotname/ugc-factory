"""The picture of the `surround` style: meshes, lights and worlds, drawn with OpenGL off-screen (EGL and Mesa's software renderer on a runner).

    G = Stage((1080, 1920)); G.begin(); G.add('ball', M, rgb, emit); ...; img = G.draw(cam, world, ...)      # uint8 H x W x 3

Everything solid is an instance of one of a few small meshes (all built here): add() collects them, draw() sends each mesh once. Then come the
glowing things (add with glow=True: added light, no depth written), the big word in the world, a bloom, and the tone curve.
Right-handed: x right, y up, the listener looks along -z."""
import math, os, sys
import numpy as np, moderngl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import gl as GL
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------ matrices (column vectors, M @ p)
def T(x, y=None, z=None): m = np.eye(4); m[:3, 3] = x if y is None else (x, y, z); return m
def Sc(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.0])
def Rx(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1:3, 1:3] = [[c, -s], [s, c]]; return m
def Ry(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = m[2, 2] = c; m[0, 2] = s; m[2, 0] = -s; return m
def Rz(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[:2, :2] = [[c, -s], [s, c]]; return m
def face(d, up=(0, 1, 0)):
    """A turn that points +z along d."""
    z = nrm(np.asarray(d, float)); x = np.cross(up, z); x = np.array([1., 0, 0]) if np.linalg.norm(x) < 1e-4 else nrm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, np.cross(z, x), z; return m
def rod(a, b, r):
    """The unit cylinder (along y, 0..1) laid from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d) + 1e-9; y = d / L; x = np.cross(y, (0, 0, 1.)); x = np.array([1., 0, 0]) if np.linalg.norm(x) < 1e-3 else nrm(x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * r, y * L, np.cross(x, y) * r, a; return m


# ------------------------------------------------------------ meshes: (positions, normals, triangles)
def grid(P, close_u=False):
    """A surface from an nu x nv grid of points, its normals smoothed over it."""
    nu, nv = P.shape[:2]; i = np.arange(nu * nv).reshape(nu, nv); j = np.roll(i, -1, 0) if close_u else i[1:]; i = i if close_u else i[:-1]; a, b, c, d = i[:, :-1].ravel(), j[:, :-1].ravel(), j[:, 1:].ravel(), i[:, 1:].ravel(); t = np.r_[np.c_[a, b, c], np.c_[a, c, d]]; p = P.reshape(-1, 3); return p, normals(p, t), t
def normals(p, t): n = np.zeros_like(p); f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); [np.add.at(n, t[:, k], f) for k in range(3)]; return nrm(n)
def lathe(prof, seg=28):
    """A profile [(r, y)] turned round the y axis."""
    pr = np.array(prof, float); a = np.arange(seg) / seg * 2 * np.pi; P = np.stack([np.cos(a)[:, None] * pr[None, :, 0], np.broadcast_to(pr[None, :, 1], (seg, len(pr))), -np.sin(a)[:, None] * pr[None, :, 0]], -1); p, n, t = grid(P, True); return p, n, t[:, ::-1]
def box(bev=.09, k=4):
    """A cube of side 1 with rounded edges."""
    u = np.r_[np.linspace(-.5, -.5 + bev, k), np.linspace(.5 - bev, .5, k)]; out = []; off = 0
    for ax in range(3):
        for s in (-1, 1):
            A, B = np.meshgrid(u, u, indexing='ij'); P = np.zeros(A.shape + (3,)); P[..., ax] = s * .5; P[..., (ax + 1) % 3] = A * s; P[..., (ax + 2) % 3] = B; q = np.clip(P, -.5 + bev, .5 - bev); n = nrm(P - q + 1e-9 * P); p = q + n * bev; _p, _n, t = grid(p); out.append((p.reshape(-1, 3), n.reshape(-1, 3), t + off)); off += p.shape[0] * p.shape[1]
    return tuple(np.concatenate([o[k] for o in out]) for k in range(3))
def ball(n=18): return lathe([(math.sin(a), -math.cos(a)) for a in np.linspace(0, math.pi, n)], 26)
def ring(r=.06): a = np.arange(40) / 40 * 2 * np.pi; b = np.linspace(0, 2 * np.pi, 11); P = np.stack([np.cos(a)[:, None] * (1 + r * np.cos(b)), np.sin(a)[:, None] * (1 + r * np.cos(b)), np.broadcast_to(r * np.sin(b), (40, 11))], -1); return grid(P, True)
def arc(r=.05): a = np.linspace(-.05, math.pi + .05, 30); return tube(np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.full(30, r), 10)
def tube(path, rad, seg=20):
    p = np.array(path, float); d = nrm(np.gradient(p, axis=0)); x = nrm(np.cross(d, (0, 0, 1.))); y = np.cross(x, d); a = np.arange(seg) / seg * 2 * np.pi; P = p[None] + (np.cos(a)[:, None, None] * x[None] + np.sin(a)[:, None, None] * y[None]) * np.array(rad)[None, :, None]; q, n, t = grid(P, True); c = p.mean(0); s = np.sum((q - np.repeat(p[None], seg, 0).reshape(-1, 3)) * n); return (q, n, t) if s > 0 else (q, -n, t[:, ::-1])
def meshes():
    u = np.linspace(0, 1, 18)
    # the hats, for a head of radius 1 at the origin (the outlines of studio/duo.py, in the round)
    sp = np.stack([1.75 * np.maximum(0, u - .32) ** 1.25 * 1.35, .58 + 1.35 * np.sin(np.minimum(1, u * 1.18) * math.pi * .60) - .55 * np.maximum(0, u - .55) ** 1.4 * 2, .12 * u], 1); santa = tube(sp, 1.0 * (1 - u ** 1.25) + .10)
    ep = np.stack([.26 * u ** 2, .58 + 1.95 * u, .10 * u], 1); elf = tube(ep, .98 * (1 - u) ** .85 + .04)
    cone = [(.0, -.30), (.16, -.30), (.24, -.26), (.80, -.02), (.86, .05), (.92, .07), (.98, .04), (1.0, 0)]
    return dict(ball=ball(), box=box(), slab=box(.03, 3), rod=lathe([(0, 0), (1, 0), (1, 1), (0, 1)][0:4], 18), cone=lathe(cone, 34), disc=lathe([(0, 1), (.96, 1), (1, .9), (1, 0), (0, 0)], 48), ring=ring(), arc=arc(), thin=ring(.028), rim=ring(.22), santa=santa, elf=elf, pill=lathe([(math.cos(a), (math.sin(a) if a < 0 else 0) + (1 + math.sin(a) if a >= 0 else 0) if a else 1) for a in np.linspace(-math.pi / 2, math.pi / 2, 16)], 20), horn=lathe([(.05, 0), (.10, .3), (.20, .6), (.42, .85), (.80, 1.0), (.86, 1.02), (.80, .98), (.38, .8), (.05, .4)], 30))


COMMON = """
uniform vec3 uTop, uHor, uSun, uSunCol, uGlow; uniform float uStars, uSunR, uTime, uCloud, uPlanet;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
vec3 skyBase(vec3 d){ float h=clamp(d.y,0.,1.); vec3 c=mix(uHor,uTop,1.-exp(-h*3.2)); float s=max(dot(d,uSun),0.); return c+uSunCol*(pow(s,8.)*.12+pow(s,40.)*.22); }
"""
SKY = "#version 330\nin vec2 uv; out vec4 o; uniform mat4 uInv; uniform vec3 uEye;" + COMMON + """
void main(){ vec4 q=uInv*vec4(uv*2.-1.,1.,1.); vec3 d=normalize(q.xyz/q.w-uEye); vec3 c=skyBase(d); float s=dot(d,uSun);
 float ang=acos(clamp(s,-1.,1.)); float disc=1.-smoothstep(uSunR-.006,uSunR+.004,ang); float bands=smoothstep(.0,.04,abs(fract((d.y-uSun.y)/uSunR*3.2)-.5)-.10*clamp(.4-(d.y-uSun.y)/uSunR,0.,2.)); 
 c=mix(c,uSunCol*1.6,disc*mix(1.,bands,.0+.85*step(d.y,uSun.y)*(1.-uPlanet)));
 if(uCloud>.01){ vec2 p=d.xz/(d.y+.18)*1.3+vec2(uTime*.05,0.); float n=vn(p)*.6+vn(p*2.7)*.28+vn(p*6.1)*.12; c=mix(c,mix(uSunCol,vec3(1.),.6)*1.05,uCloud*smoothstep(.50,.78,n)*smoothstep(-.02,.2,d.y)*.85); }
 if(uStars>.01){ vec2 p=vec2(atan(d.x,-d.z),asin(clamp(d.y,-1.,1.)))*26.; vec2 i=floor(p); vec2 f=fract(p)-.5; float r=h21(i); vec2 off=(vec2(h21(i+7.),h21(i+13.))-.5)*.7; float tw=.75+.25*sin(uTime*2.+r*40.); c+=uStars*step(.62,r)*smoothstep(.09,.0,length(f-off))*tw*mix(vec3(.7,.8,1.),vec3(1.,.85,.6),h21(i+3.))*1.7*(1.-disc);
   float mw=vn(p*.16+3.)*vn(p*.05+vec2(9.,uTime*.02)); c+=uStars*uGlow*mw*.55; }
 if(uPlanet>.01){ // a ringed one, low on the right
   vec3 pc=normalize(vec3(.38,.34,-1.)); vec3 x=normalize(cross(vec3(0,1,0),pc)),y=cross(pc,x); vec2 p=vec2(dot(d,x),dot(d,y))/.17; p=mat2(.94,-.34,.34,.94)*p; float R=length(p); float body=1.-smoothstep(.97,1.0,R); float lit=clamp(dot(vec3(p,sqrt(max(0.,1.-R*R))),normalize(vec3(-.6,.5,.5))),0.,1.); vec3 pcq=mix(uSunCol,uGlow*1.6,.5+.5*sin(p.y*9.+sin(p.x*2.)*.6))*(.10+lit); float rr=length(vec2(p.x,p.y*4.6)); float rg=smoothstep(1.3,1.36,rr)*(1.-smoothstep(2.1,2.2,rr))*(.45+.4*sin(rr*34.)); float front=step(0.,-p.y);
   if(dot(d,pc)>0.){ c=mix(c,pcq,body*uPlanet); c+=uSunCol*rg*.7*uPlanet*(1.-body*(1.-front)); } }
 o=vec4(c,1.); }"""
VS = """#version 330
in vec3 p; in vec3 n; in vec4 m0; in vec4 m1; in vec4 m2; in vec4 col; in vec4 mat;
uniform mat4 uVP; out vec3 P; out vec3 N; out vec3 L; flat out vec4 C; flat out vec4 K;
void main(){ vec4 q=vec4(p,1.); P=vec3(dot(m0,q),dot(m1,q),dot(m2,q)); vec3 a=vec3(m0.x,m1.x,m2.x),b=vec3(m0.y,m1.y,m2.y),c=vec3(m0.z,m1.z,m2.z); N=a*n.x/dot(a,a)+b*n.y/dot(b,b)+c*n.z/dot(c,c); L=p; C=col; K=mat; gl_Position=uVP*vec4(P,1.); }"""
LIGHT = COMMON + """
uniform vec3 uEye; uniform vec3 uLP[9]; uniform vec3 uLC[9]; uniform int uLN; uniform mat4 uSVP; uniform sampler2D uSh; uniform vec3 uKey, uAmbT, uAmbB; uniform vec3 uKeyDir; uniform float uFog;
float shadow(vec3 p,vec3 n){ vec4 q=uSVP*vec4(p+n*.03,1.); vec3 s=q.xyz*.5+.5; if(s.x<0.||s.x>1.||s.y<0.||s.y>1.) return 1.; float a=0.; for(int i=0;i<4;i++){ vec2 o=vec2(i&1,i>>1)*2.-1.; a+=step(s.z-.0022,texture(uSh,s.xy+o*.0007).r);} return a*.25; }
vec3 lit(vec3 P,vec3 N,vec3 alb,float rough,float rim,float sh){ vec3 V=normalize(uEye-P); vec3 c=alb*(mix(uAmbB,uAmbT,N.y*.5+.5)+uKey*max(dot(N,uKeyDir),0.)*sh); vec3 H=normalize(V+uKeyDir); float e=mix(90.,6.,rough); c+=uKey*sh*pow(max(dot(N,H),0.),e)*(1.-rough)*.7;
 for(int i=0;i<uLN;i++){ vec3 l=uLP[i]-P; float d2=dot(l,l); l*=inversesqrt(d2); float a=1./(.35+d2); float k=max(dot(N,l)*.8+.2,0.); c+=uLC[i]*a*(alb*k+pow(max(dot(N,normalize(l+V)),0.),40.)*(1.-rough)*.6); }
 float f=pow(1.-max(dot(N,V),0.),3.); c+=f*rim*(skyBase(reflect(-V,N))*.55+uKey*.10); return c; }
vec3 fog(vec3 c,vec3 P){ vec3 d=P-uEye; float l=length(d); return mix(c,skyBase(normalize(vec3(d.x,max(d.y,0.)+.02*l,d.z))),1.-exp(-l*l*uFog)); }
"""
FS = "#version 330\nin vec3 P; in vec3 N; in vec3 L; flat in vec4 C; flat in vec4 K; out vec4 o;" + LIGHT + """
void main(){ vec3 n=normalize(N); if(!gl_FrontFacing) n=-n; vec3 a=C.rgb; 
 if(K.w>.5&&K.w<1.5){ a*=mix(.80,1.0,step(.5,fract(L.x*3.))); }                     // striped wallpaper
 if(K.w>1.5&&K.w<2.5){ float r=length(L.xz); a=mix(a,a*vec3(1.6,1.5,1.4)+.05,step(.5,fract(r*5.))); }   // a rug's rings
 if(K.w>2.5){ a*=mix(.62,1.,smoothstep(.0,.06,abs(fract(L.x*2.+.5)-.5))); }             // boards
 vec3 c=lit(P,n,a,K.x,K.y,shadow(P,n))+C.rgb*C.a; o=vec4(fog(c,P)*1.,1.); }"""
FG = "#version 330\nin vec3 P; in vec3 N; in vec3 L; flat in vec4 C; flat in vec4 K; out vec4 o; uniform vec3 uEye; void main(){ vec3 V=normalize(uEye-P); float f=K.x>.5? pow(abs(dot(normalize(N),V)),2.0) : 1.; o=vec4(C.rgb*C.a*f,0.); }"
GV = """#version 330
in vec2 p; uniform mat4 uVP; uniform float uDune,uWave,uTime; uniform vec4 uRip[8]; uniform float uFloorY; out vec3 P; out vec3 N; out float Hh;
float H(vec2 q){ float r=length(q); float far=smoothstep(3.2,11.,r); float h=uDune*far*(sin(q.x*.21+1.3)*cos(q.y*.17)+.55*sin(q.x*.09-q.y*.13+2.)+.25*sin(q.x*.5+q.y*.3)+.55)*1.25; h+=uWave*(sin(q.x*1.1+uTime*1.7)*.10+sin(q.y*.9-uTime*1.3+q.x*.4)*.12+sin((q.x+q.y)*2.3+uTime*2.6)*.035)*(.35*smoothstep(1.25,2.4,r)+.65*smoothstep(1.8,5.,r));      // flat under the rug
 for(int i=0;i<8;i++){ float x=r-uRip[i].x; h+=uRip[i].y*exp(-x*x*3.2)*smoothstep(1.4,2.6,r)*exp(-r*.10); } return h; }
void main(){ vec2 q=sign(p)*pow(abs(p),vec2(2.2))*46.; float e=.06; float h=H(q); N=normalize(vec3(h-H(q+vec2(e,0)),e,h-H(q+vec2(0,e)))); Hh=h; P=vec3(q.x,h+uFloorY,q.y); gl_Position=uVP*vec4(P,1.); }"""
GF = "#version 330\nin vec3 P; in vec3 N; in float Hh; out vec4 o; uniform vec3 uGA,uGB; uniform float uGloss,uGrid,uKind; uniform vec4 uRip[8]; uniform vec3 uRipCol;" + LIGHT + """
void main(){ vec3 n=normalize(N); float r=length(P.xz); float detail=1.-smoothstep(6.,30.,distance(P,uEye)); if(uKind<.5){ float s=sin((P.x*2.4+P.z*5.+vn(P.xz*.7)*5.))*detail; n=normalize(n+vec3(.10*s,0.,.16*s)); } if(uKind>.5&&uKind<1.5){ float a=vn(P.xz*2.+uTime*.6)-.5,b=vn(P.xz*2.+9.-uTime*.5)-.5; n=normalize(n+vec3(a,0.,b)*.34*(.3+detail)); }
 vec3 a=mix(uGA,uGB,smoothstep(-.3,.9,Hh+.25*vn(P.xz*.8))); float sh=shadow(P,n); vec3 c=lit(P,n,a,.8-.6*uGloss,.25*(1.-uGloss),sh); vec3 V=normalize(uEye-P); vec3 R=reflect(-V,n); R.y=abs(R.y); float F=mix(.06,1.,pow(1.-max(dot(n,V),0.),4.)); 
 if(uGloss>.02){ vec3 s=skyBase(R)+uSunCol*pow(max(dot(R,uSun),0.),160.)*3.; c=mix(c,s,F*uGloss); for(int i=0;i<uLN;i++){ vec3 l=uLP[i]-P; vec3 q=normalize(l); c+=uLC[i]*pow(max(dot(R,q),0.),36.)*uGloss*.30/(1.+.12*dot(l,l)); } }
 if(uGrid>.01){ vec2 g=abs(fract(P.xz*.5)-.5); vec2 w=fwidth(P.xz*.5)*1.2; float l=max(1.-smoothstep(0.,w.x+.008,.5-g.x),1.-smoothstep(0.,w.y+.008,.5-g.y)); c+=uRipCol*l*uGrid*.8; }
 float rp=0.; for(int i=0;i<8;i++){ float x=r-uRip[i].x; rp+=uRip[i].y*exp(-x*x*9.); } c+=uRipCol*rp*.9*smoothstep(1.4,2.2,r); o=vec4(fog(c,P),1.); }"""
TV = "#version 330\nin vec3 p; in vec2 t; uniform mat4 uVP; out vec2 q; void main(){ q=t; gl_Position=uVP*vec4(p,1.); }"
TF = "#version 330\nin vec2 q; out vec4 o; uniform sampler2D uT; uniform vec3 uC; uniform float uA; void main(){ vec4 t=texture(uT,q); float a=t.r*uA; if(a<.01) discard; o=vec4(uC*t.r*uA+uC*t.g*.0,a); }"
PF = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uT; uniform vec2 uD; uniform float uCut;
void main(){ if(uCut>=0.){ vec3 c=vec3(0.); for(int i=0;i<4;i++) c+=min(texture(uT,uv+uD*(vec2(i&1,i>>1)-.5)).rgb,vec3(6.)); c*=.25; float l=max(c.r,max(c.g,c.b)); o=vec4(c*smoothstep(uCut,uCut+.9,l),1.); return; }
 vec3 c=texture(uT,uv).rgb*.1964; float w[4]=float[](.1745,.1217,.0663,.0400); for(int i=0;i<4;i++){ vec2 d=uD*float(i+1)*1.5; c+=(texture(uT,uv+d).rgb+texture(uT,uv-d).rgb)*w[i]; } o=vec4(c,1.); }"""
CF = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uT,uB1,uB2; uniform float uTime,uExp,uDark,uCA; uniform vec3 uTint; uniform vec2 uR;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){ vec2 d=(uv-.5)*uCA; vec3 c=vec3(texture(uT,uv+d).r,texture(uT,uv).g,texture(uT,uv-d).b); c+=texture(uB1,uv).rgb*.42+texture(uB2,uv).rgb*.34; vec2 q=(uv-.5)*vec2(.8,1.); c*=1.-.65*dot(q,q)*1.6; c*=uExp*uTint; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(1./2.2)); c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,1.20); c=mix(c,c*c*(3.-2.*c),.35); c=clamp(c,0.,1.); c+=(h(uv*uR+fract(uTime))-.5)*.022; o=vec4(c,1.); }"""


class Stage:
    def __init__(self, size, samples=4):
        self.W, self.H = size; c = self.c = GL.context(); self.samples = min(samples, c.max_samples); f = lambda w, h, s=0: c.framebuffer([c.renderbuffer((w, h), 4, samples=s, dtype='f2')] if s else [c.texture((w, h), 4, dtype='f2')], c.depth_renderbuffer((w, h), samples=s) if s else None)
        self.ms = f(self.W, self.H, self.samples); self.res = f(self.W, self.H); self.b1 = [f(self.W // 4, self.H // 4) for _ in '12']; self.b2 = [f(self.W // 12, self.H // 12) for _ in '12']; self.out = c.framebuffer([c.texture(size, 3)])
        self.sh_t = c.depth_texture((1024, 1024)); self.sh_t.compare_func = ''; self.sh = c.framebuffer(depth_attachment=self.sh_t)
        for t in [self.res.color_attachments[0]] + [b.color_attachments[0] for b in self.b1 + self.b2]: t.filter = (moderngl.LINEAR, moderngl.LINEAR); t.repeat_x = t.repeat_y = False
        P = lambda v, g: c.program(vertex_shader=v, fragment_shader=g); self.p = dict(sky=P(GL.VERT, SKY), solid=P(VS, FS), glow=P(VS, FG), shade=P(VS, "#version 330\nin vec3 P; in vec3 N; in vec3 L; flat in vec4 C; flat in vec4 K; void main(){}"), ground=P(GV, GF), text=P(TV, TF), post=P(GL.VERT, PF), comp=P(GL.VERT, CF))
        q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')); self.quad = {k: c.vertex_array(self.p[k], [(q, '2f', 'p')]) for k in ('sky', 'post', 'comp')}; self.mesh = {}; self.cap = 900
        for name, (p, n, t) in meshes().items():
            vb = c.buffer(np.c_[p, n].astype('f4')); ib = c.buffer(t.astype('i4')); inst = c.buffer(reserve=self.cap * 80); lay = [(vb, '3f 3f', 'p', 'n'), (inst, '4f 4f 4f 4f 4f/i', 'm0', 'm1', 'm2', 'col', 'mat')]; self.mesh[name] = (inst, {k: self.vao(self.p[k], vb, inst, ib) for k in ('solid', 'glow', 'shade')})
        g = np.linspace(-1, 1, 190); X, Y = np.meshgrid(g, g, indexing='ij'); i = np.arange(190 * 190).reshape(190, 190); a, b, d, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); self.gv = c.vertex_array(self.p['ground'], [(c.buffer(np.c_[X.ravel(), Y.ravel()].astype('f4')), '2f', 'p')], c.buffer(np.r_[np.c_[a, b, d], np.c_[a, d, e]].astype('i4')))
        self.tb = c.buffer(reserve=6 * 20); self.tv = c.vertex_array(self.p['text'], [(self.tb, '3f 2f', 'p', 't')]); self.tex = {}; self.begin()

    def vao(self, prog, vb, inst, ib):
        have = set(prog); names = ['p', 'n']; lay = []
        lay.append((vb, ' '.join('3f' if k in have else '12x' for k in names), *[k for k in names if k in have])); rest = ['m0', 'm1', 'm2', 'col', 'mat']; lay.append((inst, ' '.join('4f' if k in have else '16x' for k in rest) + '/i', *[k for k in rest if k in have])); return self.c.vertex_array(prog, lay, ib)

    def begin(self): self.solid, self.glow, self.signs = {}, {}, []

    def add(self, mesh, M, rgb, emit=0.0, rough=.55, rim=.5, pattern=0, glow=False, soft=False):
        r = np.empty(20, 'f4'); r[:12] = M[:3].ravel(); r[12:15] = rgb; r[15] = emit; r[16:] = (1.0 if soft else 0.0) if glow else rough, rim, 0, pattern; (self.glow if glow else self.solid).setdefault(mesh, []).append(r)

    def sign(self, key, img, M, w, h, rgb, alpha=1.0):
        """A flat word standing in the world: img, one channel, top row first."""
        self.signs.append((key, img, M, w, h, rgb, alpha))

    def u(self, prog, **k):
        for n, v in k.items():
            if n in prog: prog[n].value = v if np.isscalar(v) else tuple(float(x) for x in np.ravel(v)) if np.ndim(v) < 2 or np.shape(v) == (4, 4) else [tuple(map(float, r)) for r in v]

    def draw(self, eye, at, fov, world, lights, ripples, t, roll=0.0, expo=1.0, dark=0.0, ca=.002, floor=0.0):
        c = self.c; eye = np.asarray(eye, float); z = nrm(eye - np.asarray(at, float)); x = nrm(np.cross((math.sin(roll), math.cos(roll), 0), z)); y = np.cross(z, x); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = x, y, z; V[:3, 3] = -V[:3, :3] @ eye
        n, f = .08, 160.; s = 1 / math.tan(math.radians(fov) / 2); Pm = np.zeros((4, 4)); Pm[0, 0] = s * self.H / self.W; Pm[1, 1] = s; Pm[2, 2] = (f + n) / (n - f); Pm[2, 3] = 2 * f * n / (n - f); Pm[3, 2] = -1; VP = Pm @ V; w = world
        kd = nrm(np.asarray(w['key_dir'], float)); up = (0, 0, 1.) if abs(kd[1]) > .95 else (0, 1., 0); kx = nrm(np.cross(up, kd)); ky = np.cross(kd, kx); SV = np.eye(4); SV[0, :3], SV[1, :3], SV[2, :3] = kx, ky, kd; SV[:3, 3] = -SV[:3, :3] @ (np.array([0, 1.5, 0]) + kd * 12); R = 5.6; SP = np.diag([1 / R, 1 / R, -2 / 24., 1.]); SP[2, 3] = -1; SVP = SP @ SV
        L = sorted(lights, key=lambda l: -sum(l[1]))[:9]; lp = [tuple(l[0]) for l in L] + [(0, -99, 0)] * (9 - len(L)); lc = [tuple(l[1]) for l in L] + [(0, 0, 0)] * (9 - len(L)); rp = (list(ripples) + [(0, 0, 0, 0)] * 8)[:8]
        mat = lambda M: M.T.astype('f4').ravel()
        U = dict(uVP=mat(VP), uSVP=mat(SVP), uEye=eye, uLP=lp, uLC=lc, uLN=len(L), uKey=w['key'], uKeyDir=kd, uAmbT=w['amb'], uAmbB=w['amb2'], uTop=w['top'], uHor=w['hor'], uSun=nrm(np.asarray(w['sun'], float)), uSunCol=w['suncol'], uGlow=w['glow'], uStars=w['stars'], uSunR=w['sunr'], uTime=t, uCloud=w['cloud'], uPlanet=w['planet'], uFog=w['fog'], uSh=3, uInv=mat(np.linalg.inv(VP)), uDune=w['dune'], uWave=w['wave'], uRip=rp, uRipCol=w['rip'], uGA=w['ga'], uGB=w['gb'], uGloss=w['gloss'], uGrid=w['grid'], uKind=w['kind'], uFloorY=floor)
        for d in (self.solid, self.glow):
            pass
        data = {}; first = {}
        for name in set(self.solid) | set(self.glow): a = self.solid.get(name, []); b = self.glow.get(name, []); arr = np.array(a + b, 'f4')[:self.cap]; self.mesh[name][0].orphan(); self.mesh[name][0].write(arr.tobytes()); data[name] = (len(a), min(len(b), self.cap - len(a)))
        c.disable(moderngl.BLEND); c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.CULL_FACE); self.sh.use(); self.sh.clear(depth=1.0); self.u(self.p['shade'], uVP=mat(SVP))
        for name, (k, _b) in data.items():
            if k: self.mesh[name][1]['shade'].render(instances=k)
        self.sh_t.use(3); self.ms.use(); self.ms.clear(0, 0, 0, 1, depth=1.0); c.disable(moderngl.DEPTH_TEST); self.u(self.p['sky'], **U); self.quad['sky'].render(moderngl.TRIANGLE_STRIP); c.enable(moderngl.DEPTH_TEST)
        self.u(self.p['solid'], **U)
        for name, (k, _b) in data.items():
            if k: self.mesh[name][1]['solid'].render(instances=k)
        self.u(self.p['ground'], **U); self.gv.render()
        c.enable(moderngl.BLEND); self.ms.depth_mask = False; c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
        for key, img, M, sw, sh, rgb, al in self.signs:
            tx = self.tex.get(key)
            if tx is None:
                if len(self.tex) > 40: [q.release() for q in self.tex.values()]; self.tex.clear()
                tx = self.tex[key] = c.texture((img.shape[1], img.shape[0]), 1, np.ascontiguousarray(img[::-1]).tobytes(), alignment=1); tx.build_mipmaps(); tx.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); tx.anisotropy = 4
            pts = [(-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)]; self.tb.write(np.array([list((M @ np.array([a * sw / 2, b * sh / 2, 0, 1]))[:3]) + [a * .5 + .5, b * .5 + .5] for a, b in pts], 'f4').tobytes()); tx.use(0); self.u(self.p['text'], uVP=mat(VP), uT=0, uC=rgb, uA=al); self.tv.render()
        c.blend_func = moderngl.ONE, moderngl.ONE; self.u(self.p['glow'], uVP=mat(VP), uEye=eye)
        for name, (k, b) in data.items():
            if b: v = self.mesh[name][1]['glow']; inst = self.mesh[name][0]; v2 = inst.read(b * 80, offset=k * 80); inst.write(v2); v.render(instances=b)
        c.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA; c.disable(moderngl.BLEND); c.disable(moderngl.DEPTH_TEST); self.ms.depth_mask = True; c.copy_framebuffer(self.res, self.ms)
        def ps(dst, src, d, cut=-1.0): dst.use(); src.color_attachments[0].use(0); self.u(self.p['post'], uT=0, uD=d, uCut=cut); self.quad['post'].render(moderngl.TRIANGLE_STRIP)
        a, b = self.b1; W4, H4 = self.W // 4, self.H // 4; ps(a, self.res, (2. / self.W, 2. / self.H), .95); ps(b, a, (1. / W4, 0)); ps(a, b, (0, 1. / H4)); p, q = self.b2; W12, H12 = self.W // 12, self.H // 12; ps(p, a, (2. / W4, 2. / H4), 0.0); ps(q, p, (1. / W12, 0)); ps(p, q, (0, 1. / H12)); ps(q, p, (2. / W12, 0)); ps(p, q, (0, 2. / H12))
        self.out.use(); self.res.color_attachments[0].use(0); a.color_attachments[0].use(1); p.color_attachments[0].use(2); self.u(self.p['comp'], uT=0, uB1=1, uB2=2, uTime=t % 7, uExp=expo, uDark=dark, uCA=ca, uTint=w.get('tint', (1, 1, 1)), uR=(self.W, self.H)); self.quad['comp'].render(moderngl.TRIANGLE_STRIP)
        self.VP = VP; return np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(self.H, self.W, 3)[::-1]
