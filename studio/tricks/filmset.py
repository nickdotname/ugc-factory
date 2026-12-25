"""A small film set in OpenGL (off-screen, Mesa's software renderer on a runner) for the `tricks` formats.

Every picture is the mean of N quick ones, and nearly everything that makes it look like a photograph of a model comes out of that: each quick one
is drawn a moment later (motion blur), through another point of the lens (depth of field), a fraction of a pixel aside (smooth edges), with the sun
moved within its own width (soft shadows) and the sky's light coming from another part of the sky (what is under something is darker).

    W = Set(parts, period)         # what stands still, once: parts from Kit.add(...); period: it repeats every so many units along x, or None
    G.begin(); G.add('ball', M, rgb); img = G.shoot(lambda q: dict(eye, at, fov, focus, lens, scroll, dyn), sky, W)       # q: 0..1 within the shutter
Colours are linear. Right-handed, y up. Meshes and matrices: studio/surround/scene.py."""
import math, os, sys
import numpy as np, moderngl
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'surround')]
import scene as S, gl as GL
from scene import T, Sc, Rx, Ry, Rz, rod, face, nrm
lin = lambda *c: tuple((v / 255.0) ** 2.2 for v in (c[0] if len(c) == 1 else c))
hexc = lambda h: lin([int(h[i:i + 2], 16) for i in (0, 2, 4)])
v3 = lambda *a: np.array(a, float)


def rock(seed=3):
    p, n, t = S.ball(12); r = np.random.default_rng(seed); q = p.copy()
    for _ in range(9): d = nrm(r.normal(0, 1, 3)); h = np.maximum(0, q @ d - r.uniform(.55, .8)); q = q - d * h[:, None]
    return q, S.normals(q, t), t


def fir():
    """A fir of five skirts, each a little ragged."""
    a = np.arange(22) / 22 * 2 * np.pi; P, N, Tr = [], [], []; off = 0
    for k in range(5):
        y0, y1, r = .16 + .155 * k, .42 + .155 * k - .02 * k, .34 * (1 - k / 5.6); rr = r * (1 + .16 * np.where(np.arange(22) % 2, 1, -1)); ring = np.stack([np.cos(a + k) * rr, np.full(22, y0) - .035 * np.where(np.arange(22) % 2, 1, -.4), np.sin(a + k) * rr], 1); p = np.vstack([ring, [[0, y1, 0]], [[0, y0 + .07, 0]]]); i = np.arange(22); j = (i + 1) % 22; t = np.vstack([np.c_[j, i, np.full(22, 22)], np.c_[i, j, np.full(22, 23)]]); n = S.normals(p, t); n[:22] = nrm(np.c_[np.cos(a + k), np.full(22, .5), np.sin(a + k)]); P.append(p); N.append(n); Tr.append(t + off); off += 24
    return np.vstack(P), np.vstack(N), np.vstack(Tr)


def frustum(top=.72, seg=20): return S.lathe([(0, 1), (top * .96, 1), (top, .96), (1, .02), (1, 0), (0, 0)], seg)


def dish():
    """A bowl looking along +y, thin, with an inside."""
    r = np.linspace(0, 1, 12); return S.lathe([(x, .34 * x * x) for x in r] + [(1.0, .37)] + [(x, .34 * x * x - .035) for x in r[::-1]], 40)


def flat(): p = np.array([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], float); return p, np.tile([0, 0, 1.], (4, 1)), np.array([(0, 1, 2), (0, 2, 3)])


MESH = dict(S.meshes(), blob=S.lathe([(math.sin(a), -math.cos(a)) for a in np.linspace(0, math.pi, 9)], 12), dot=S.lathe([(math.sin(a), -math.cos(a)) for a in np.linspace(0, math.pi, 5)], 6), bead=S.lathe([(math.sin(a), -math.cos(a)) for a in np.linspace(0, math.pi, 8)], 10), rock=rock(), rock2=rock(8), fir=fir(), post=frustum(), prism=frustum(.0, 4), peak=frustum(.03, 9), can=S.lathe([(0, 1), (1, 1), (1, 0), (0, 0)], 12), dish=dish(), flat=flat(), dome=S.lathe([(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, 10)][::1], 24),
            shell=S.lathe([(math.cos(a) * (1 + .05 * (i == 1)), math.sin(a) * .78) for i, a in enumerate(np.linspace(0, math.pi / 2, 10))], 24), cap=S.lathe([(.16, -.02), (.92, -.10), (1.0, .02), (.94, .26), (.72, .50), (.40, .66), (0, .72)], 26))

SKYF = """
uniform vec3 uTop,uHor,uLow,uSunDir,uSunCol; uniform float uAurW,uStars,uSunR,uTime,uCloud,uAur,uAurE[12]; uniform vec3 uAurC[12]; uniform int uAurN;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fb(vec2 p){ return vn(p)*.5+vn(p*2.1+3.)*.27+vn(p*4.3+7.)*.15+vn(p*8.7)*.08; }
vec3 air(vec3 d){ float h=d.y; vec3 c=h>0.? mix(uHor,uTop,1.-exp(-h*3.4)) : mix(uHor,uLow,1.-exp(h*7.)); float s=max(dot(d,uSunDir),0.); return c+uSunCol*(pow(s,6.)*.10+pow(s,60.)*.22); }
"""
FAR = "#version 330\nin vec2 p; out vec2 uv; void main(){ uv=p*.5+.5; gl_Position=vec4(p,1.,1.); }"
SKY = "#version 330\nin vec2 uv; out vec4 o; uniform mat4 uInv; uniform vec3 uEye; uniform vec2 uPix;" + SKYF + """
void main(){ vec4 q=uInv*vec4(uv*2.-1.,1.,1.); vec3 d=normalize(q.xyz/q.w-uEye); vec3 c=air(d); float ang=acos(clamp(dot(d,uSunDir),-1.,1.)); c=mix(c,uSunCol*2.2,1.-smoothstep(uSunR-.004,uSunR+.004,ang));
 if(uCloud>.01&&d.y>-.02){ vec2 p=vec2(atan(d.x,-d.z)*2.2,d.y*7.)+vec2(uTime*.01,0.); float n=fb(p*vec2(1.,1.)+fb(p*1.7)*.8); float m=smoothstep(.47,.72,n)*smoothstep(-.02,.05,d.y)*exp(-d.y*1.3); float l=fb(p+vec2(-.10,.16)*sign(1.)); c=mix(c,mix(uHor*.95,uSunCol*.55+uHor*.6,clamp((n-l)*3.+.5,0.,1.)),m*uCloud); }
 if(uStars>.01&&d.y>0.){ for(int k=0;k<2;k++){ float z=k==0?30.:62.; vec2 p=vec2(atan(d.x,-d.z)*cos(d.y),d.y)*z; vec2 i=floor(p),f=fract(p)-.5; float r=h21(i+float(k)*17.); vec2 off=(vec2(h21(i+7.),h21(i+13.))-.5)*.7; c+=uStars*step(k==0?.80:.70,r)*smoothstep(.10,.0,length(f-off))*(k==0?1.5:.6)*mix(vec3(.65,.8,1.),vec3(1.,.86,.66),h21(i+3.)); } }
 if(uAur>.01&&d.y>0.){ float a=atan(d.x,-d.z); vec3 s=vec3(0.); for(int k=0;k<uAurN;k++){ float u=(float(k)+.5)/float(uAurN); float x=(u-.5)*uAurW+.050*sin(d.y*5.+u*9.+uTime*.5)+.018*sin(d.y*17.-uTime*1.1+u*30.); float w=(.040+.012*sin(uTime*.7+u*20.))*uAurW; float e=uAurE[k]; float foot=.30+.05*sin(u*7.+1.); float hgt=d.y-foot; float v=smoothstep(-.012,.035,hgt)*exp(-max(hgt,0.)*(5.6-4.4*e)); float g=exp(-pow((a-x)/w,2.)); float ray=.62+.38*vn(vec2((a-x)*150.+u*40.,uTime*1.2+d.y*1.5)); s+=uAurC[k]*(g*v*ray*(.10+3.4*e)+exp(-pow((a-x)/(w*3.6),2.))*v*(.03+.40*e)); } c+=s*uAur; }
 o=vec4(c,1.); }"""
VS = """#version 330
in vec3 p; in vec3 n; in vec4 m0; in vec4 m1; in vec4 m2; in vec4 col; in vec4 mat;
uniform mat4 uVP; uniform vec3 uOff; out vec3 P; out vec3 N; out vec3 L; flat out vec4 C; flat out vec4 K;
void main(){ vec4 q=vec4(p,1.); P=vec3(dot(m0,q),dot(m1,q),dot(m2,q)); L=P; P+=uOff; vec3 a=vec3(m0.x,m1.x,m2.x),b=vec3(m0.y,m1.y,m2.y),c=vec3(m0.z,m1.z,m2.z); N=a*n.x/dot(a,a)+b*n.y/dot(b,b)+c*n.z/dot(c,c); C=col; K=mat; gl_Position=uVP*vec4(P,1.); }"""
VB = """#version 330
in vec3 p; in vec3 n; in vec4 col; in vec4 mat;
uniform mat4 uVP; uniform vec3 uOff; out vec3 P; out vec3 N; out vec3 L; out vec4 C; flat out vec4 K;
void main(){ L=p; P=p+uOff; N=n; C=col; K=mat; gl_Position=uVP*vec4(P,1.); }"""
FS = "#version 330\nin vec3 P; in vec3 N; in vec3 L; %s in vec4 C; flat in vec4 K; out vec4 o;" + SKYF + """
uniform vec3 uEye,uKey,uKeyDir,uAmbT,uAmbB,uSkyDir,uLP[6],uLC[6]; uniform int uLN; uniform mat4 uSVP,uAVP; uniform sampler2D uSh,uAo; uniform float uFog,uFogY,uSparkle;
float sm(sampler2D m,mat4 V,vec3 p,float b){ vec3 s=(V*vec4(p,1.)).xyz*.5+.5; if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.) return 1.; float a=0.; vec2 e=.6/vec2(textureSize(m,0)); for(int i=0;i<4;i++) a+=step(s.z-b,texture(m,s.xy+e*(vec2(i&1,i>>1)*2.-1.)).r); return a*.25; }
void main(){ vec3 n=normalize(N); vec3 V=normalize(uEye-P); if(dot(n,V)<0.&&!gl_FrontFacing) n=-n; vec3 a=C.rgb; float kind=K.z; float rough=K.x;
 if(kind>.5&&kind<1.5){ float g=fb(L.xz*1.1)+.5*vn(L.xz*9.); a*=.62+.52*g; n=normalize(n+vec3(vn(L.xz*5.)-.5,0.,vn(L.xz*5.+9.)-.5)*.22); }                // ground
 if(kind>1.5&&kind<2.5){ vec2 q=L.xz; float A=vn(q*1.3+uTime*.5)+.5*vn(q*3.1-uTime*.8),B=vn(q*1.3+11.-uTime*.4)+.5*vn(q*3.1+5.+uTime*.7); float dd=1./(1.+.012*dot(P-uEye,P-uEye)); n=normalize(vec3((A-.75)*.42*(.25+.75*dd),1.,(B-.75)*.42*(.25+.75*dd))); }         // water
 if(kind>2.5&&kind<3.5){ a*=.80+.30*vn(L.xy*vec2(1.2,14.)+L.z*3.); }                            // wood
 if(kind>3.5&&kind<4.5){ a*=mix(vec3(1.),vec3(.72,.62,.62),smoothstep(.45,.6,vn(vec2(L.y*3.2+vn(L.xz*.3),1.)))) ; }         // strata
 float sh=sm(uSh,uSVP,P+n*.03,.0012), ao=sm(uAo,uAVP,P+n*.05,.0025); float up=n.y*.5+.5; float wd=max(dot(n,uSkyDir),0.)*2.;
 vec3 c=a*(mix(uAmbB,uAmbT,up)*(.30+.85*ao*wd*.62+.10)+uKey*max(dot(n,uKeyDir),0.)*sh+uKey*.10*max(0.,.4-dot(n,uKeyDir))*.5); vec3 H=normalize(V+uKeyDir); c+=uKey*sh*pow(max(dot(n,H),0.),mix(140.,8.,rough))*(1.-rough)*.8;
 for(int i=0;i<uLN;i++){ vec3 l=uLP[i]-P; float d2=dot(l,l); l*=inversesqrt(d2); float q=1./(.3+d2); c+=uLC[i]*q*(a*max(dot(n,l)*.85+.15,0.)+pow(max(dot(n,normalize(l+V)),0.),50.)*(1.-rough)*.6); }
 float f=pow(1.-max(dot(n,V),0.),3.5); c+=f*K.y*(air(reflect(-V,n))*.42+uKey*.05)*(.4+.6*ao);
 if(uSparkle>.01&&kind>.5&&kind<1.5){ vec2 g=L.xz*26.; float r=h21(floor(g)); c+=uSparkle*step(.985,r)*smoothstep(.4,.0,length(fract(g)-.5))*pow(max(0.,sin(r*900.+dot(V,vec3(31.,17.,23.)))),6.)*1.2; }
 if(kind>1.5&&kind<2.5){ vec3 R=reflect(-V,n); R.y=abs(R.y)+.01; R=normalize(R); float F=.05+.95*pow(1.-max(dot(n,V),0.),5.); c=mix(a*(uAmbT*.8+uKey*.35),air(R),clamp(F*1.25,0.,1.))+uSunCol*pow(max(dot(R,uSunDir),0.),260.)*5.; }
 c+=C.rgb*C.a; vec3 D=P-uEye; float l=length(D); float fo=1.-exp(-l*l*uFog*exp(-max(P.y,0.)*uFogY)); o=vec4(mix(c,air(normalize(vec3(D.x,max(D.y,0.)*.5+.015*l,D.z))),fo),1.); }"""
NUL = "#version 330\nvoid main(){}"
FG = "#version 330\nin vec3 P; in vec3 N; in vec3 L; flat in vec4 C; flat in vec4 K; out vec4 o; uniform vec3 uEye; void main(){ vec3 V=normalize(uEye-P); float f=K.x>.5? pow(abs(dot(normalize(N),V)),2.2) : 1.; o=vec4(C.rgb*C.a*f,0.); }"
ACC = "#version 330\nin vec2 uv; out vec4 o; uniform sampler2D uT; uniform float uK; void main(){ o=vec4(min(texture(uT,uv).rgb,vec3(14.))*uK,1.); }"
END = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uT,uB1,uB2; uniform float uTime,uExp,uSat,uVig; uniform vec3 uTint; uniform vec2 uR;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){ vec3 c=texture(uT,uv).rgb; c+=texture(uB1,uv).rgb*.30+texture(uB2,uv).rgb*.26; vec2 q=(uv-.5)*vec2(.8,1.); c*=1.-uVig*dot(q,q); c*=uExp*uTint; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(1./2.2)); c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,uSat); c=clamp(mix(c,c*c*(3.-2.*c),.22),0.,1.); o=vec4(c+(h(uv*uR+fract(uTime))-.5)*.018,1.); }"""


class Kit:
    """A list of things to stand still, or this moment's moving ones."""
    def __init__(s): s.a = {}; s.raw = []
    def add(s, mesh, M, rgb, emit=0.0, rough=.75, rim=.5, kind=0, **k):
        r = np.empty(20, 'f4'); r[:12] = np.asarray(M)[:3].ravel(); r[12:15] = rgb; r[15] = emit; r[16:] = rough, rim, kind, 0; s.a.setdefault(mesh, []).append(r)
    def sheet(s, P, rgb, kind=1, rough=.95, rim=.25, emit=0.0):
        """A surface from a grid of points (nu, nv, 3); rgb one colour or one a point."""
        p, n, t = S.grid(P); n = np.where((n[:, 1] < 0)[:, None], -n, n); s.raw.append((p, n, t, np.broadcast_to(np.asarray(rgb, float).reshape(-1, 3) if np.ndim(rgb) > 1 else np.asarray(rgb, float)[None], p.shape), (emit, rough, rim, kind)))


class Stage:
    def __init__(s, size, n=8, out=None):
        s.W, s.H = size; s.n = n; s.ow, s.oh = out or size; c = s.c = GL.context(); f = lambda w, h, t='f2', d=False: c.framebuffer([c.texture((w, h), 4, dtype=t)], c.depth_renderbuffer((w, h)) if d else None)
        s.one = f(s.W, s.H, d=True); s.sum = f(s.ow, s.oh, 'f4'); s.b1 = [f(s.ow // 4, s.oh // 4) for _ in '12']; s.b2 = [f(s.ow // 14, s.oh // 14) for _ in '12']; s.out = c.framebuffer([c.texture((s.ow, s.oh), 3)])
        for b in [s.one, s.sum] + s.b1 + s.b2: t = b.color_attachments[0]; t.filter = (moderngl.LINEAR, moderngl.LINEAR); t.repeat_x = t.repeat_y = False
        def sm(z): t = c.depth_texture((z, z)); t.compare_func = ''; t.filter = (moderngl.NEAREST, moderngl.NEAREST); return t, c.framebuffer(depth_attachment=t)
        s.sh, s.shf = sm(1536); s.ao, s.aof = sm(768)
        P = lambda v, g: c.program(vertex_shader=v, fragment_shader=g); s.p = dict(sky=P(FAR, SKY), solid=P(VS, FS % 'flat'), baked=P(VB, FS % ''), shade=P(VS, NUL), bshade=P(VB, NUL), glow=P(VS, FG), acc=P(GL.VERT, ACC), post=P(GL.VERT, S.PF), end=P(GL.VERT, END))
        q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')); s.quad = {k: c.vertex_array(s.p[k], [(q, '2f', 'p')]) for k in ('sky', 'acc', 'post', 'end')}; s.mesh = {}; s.cap = 9000; s.has = set()

    def vao(s, prog, vb, inst, ib):
        have = set(prog); return s.c.vertex_array(prog, [(vb, ' '.join('3f' if k in have else '12x' for k in 'pn'), *[k for k in 'pn' if k in have]), (inst, ' '.join('4f' if k in have else '16x' for k in ('m0', 'm1', 'm2', 'col', 'mat')) + '/i', *[k for k in ('m0', 'm1', 'm2', 'col', 'mat') if k in have])], ib)
    def get(s, name):
        if name not in s.mesh: p, n, t = MESH[name]; vb, ib, inst = s.c.buffer(np.c_[p, n].astype('f4')), s.c.buffer(np.asarray(t).astype('i4')), s.c.buffer(reserve=s.cap * 80); s.mesh[name] = (inst, {k: s.vao(s.p[k], vb, inst, ib) for k in ('solid', 'shade', 'glow')})
        return s.mesh[name]

    def bake(s, kit):
        """Everything in a Kit as one buffer."""
        V, I, off = [], [], 0
        for name, rows in kit.a.items():
            p, n, t = MESH[name]
            for r in rows: M = r[:12].reshape(3, 4).astype(float); A = M[:, :3]; q = p @ A.T + M[:, 3]; m = nrm(n @ np.linalg.inv(A + 1e-12 * np.eye(3))); V.append(np.c_[q, m, np.broadcast_to(r[12:20], (len(p), 8))].astype('f4')); I.append(t + off); off += len(p)
        for p, n, t, c, (e, ro, ri, ki) in kit.raw: V.append(np.c_[p, n, c, np.broadcast_to((e, ro, ri, ki, 0), (len(p), 5))].astype('f4')); I.append(t + off); off += len(p)
        V, I = np.vstack(V), np.vstack(I); c = V[I].mean(1)[:, :3]; key = np.floor(c[:, 0] / 8).astype(int) * 4 + np.digitize(np.abs(c[:, 2]), (5, 12, 30)); out = []      # in pieces: only what is seen is drawn, only what is near casts a shadow
        for q in np.unique(key):
            tri = I[key == q]; ids, inv = np.unique(tri, return_inverse=True); v = V[ids]; vb, ib = s.c.buffer(v.tobytes()), s.c.buffer(inv.reshape(-1, 3).astype('i4').tobytes()); e = dict(lo=v[:, :3].min(0), hi=v[:, :3].max(0))
            for k in ('baked', 'bshade'): have = set(s.p[k]); L = [('p', 3), ('n', 3), ('col', 4), ('mat', 4)]; e[k] = s.c.vertex_array(s.p[k], [(vb, ' '.join('%d%s' % (m if a in have else 4 * m, 'f' if a in have else 'x') for a, m in L), *[a for a, _ in L if a in have])], ib)
            out.append(e)
        return out

    @staticmethod
    def seen(e, off, VP):
        c = np.array([[(e['lo'], e['hi'])[i >> k & 1][k] + off[k] for k in range(3)] + [1.] for i in range(8)]) @ VP.T; w = c[:, 3:4]; return not any((c[:, k] > w[:, 0]).all() or (c[:, k] < -w[:, 0]).all() for k in range(3))

    def u(s, prog, **k):
        for n, v in k.items():
            if n in prog: prog[n].value = v if np.isscalar(v) else tuple(float(x) for x in np.ravel(v)) if np.ndim(v) < 2 or np.shape(v) == (4, 4) else [tuple(map(float, r)) for r in v]

    @staticmethod
    def light(d, at, R, depth=60.):
        d = nrm(np.asarray(d, float)); up = (0, 0, 1.) if abs(d[1]) > .95 else (0, 1., 0); x = nrm(np.cross(up, d)); y = np.cross(d, x); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = x, y, d; V[:3, 3] = -V[:3, :3] @ (np.asarray(at, float) + d * depth / 2); O = np.diag([1 / R, 1 / R, -2 / depth, 1.]); O[2, 3] = -1; return O @ V

    def shoot(s, film, sky, sets, t=0.0, n=None):
        """film(q) -> dict(eye, at, fov, focus, lens, dyn=Kit, glow=Kit, lights=[(p, rgb)], scroll=x, roll). sets: [(baked, period or None)]."""
        c = s.c; n = n or s.n; w = sky; c.disable(moderngl.BLEND); s.sum.use(); s.sum.clear(0, 0, 0, 1); mat = lambda M: M.T.astype('f4').ravel(); L_ = lambda k, d: w.get(k, d); g = (math.sqrt(5) - 1) / 2; kd0 = nrm(np.asarray(w['key_dir'], float)); a0 = nrm(np.cross(kd0, (.1, 1, .2))); a1 = np.cross(kd0, a0)
        for i in range(n):
            q = (i + .5) / n; F = film(q); eye0, at = np.asarray(F['eye'], float), np.asarray(F['at'], float); z = nrm(eye0 - at); ro = F.get('roll', 0.); x = nrm(np.cross((math.sin(ro), math.cos(ro), 0), z)); y = np.cross(z, x); fd = F.get('focus') or np.linalg.norm(eye0 - at); r, a = math.sqrt((i + .5) / n), 2 * math.pi * i * g; lens = F.get('lens', .03); du, dv = lens * r * math.cos(a), lens * r * math.sin(a); eye = eye0 + x * du + y * dv
            V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = x, y, z; V[:3, 3] = -V[:3, :3] @ eye; near, far = .10, 420.; f = 1 / math.tan(math.radians(F['fov']) / 2); Pm = np.zeros((4, 4)); Pm[0, 0] = f * s.H / s.W; Pm[1, 1] = f; Pm[2, 2] = (far + near) / (near - far); Pm[2, 3] = 2 * far * near / (near - far); Pm[3, 2] = -1
            jx, jy = ((i * g) % 1 - .5) * 2 / s.W, (((i + .5) / n) - .5) * 2 / s.H; Pm[0, 2] = -du / fd * Pm[0, 0] + jx; Pm[1, 2] = -dv / fd * Pm[1, 1] + jy; VP = Pm @ V      # the lens slides, the focal plane stays
            kd = nrm(kd0 + (a0 * math.cos(a) + a1 * math.sin(a)) * r * L_('soft', .035)); el = math.asin(math.sqrt((i + .5) / n * .92 + .05)); b = 2 * math.pi * i * g + 1.; sd = v3(math.cos(el) * math.cos(b), math.sin(el), math.cos(el) * math.sin(b)); mid = F.get('mid', at); SVP = s.light(kd, mid, L_('reach', 9.)); AVP = s.light(sd, mid, L_('reach', 9.) * .8)
            Vc = V.copy(); Vc[:3, 3] = -V[:3, :3] @ eye0; Pc = Pm.copy(); Pc[0, 2], Pc[1, 2] = jx, jy      # the sky without the lens, or every star is a ring of dots
            lights = (list(F.get('lights', []))[:6]); e = [(0., -99., 0.)] * (6 - len(lights)); el_ = list(w.get('aur', []))[:12]; ac = list(w.get('aurc', []))[:12]
            U = dict(uVP=mat(VP), uInv=mat(np.linalg.inv(VP)), uEye=eye, uSVP=mat(SVP), uAVP=mat(AVP), uKey=w['key'], uKeyDir=kd, uSkyDir=sd, uAmbT=w['amb'], uAmbB=w['amb2'], uTop=w['top'], uHor=w['hor'], uLow=L_('low', w['hor']), uSunDir=nrm(np.asarray(w['sun'], float)), uSunCol=w['suncol'], uSunR=L_('sunr', .05), uStars=L_('stars', 0.), uCloud=L_('cloud', 0.), uTime=t, uFog=w['fog'], uFogY=L_('fogy', 0.), uSparkle=L_('sparkle', 0.), uLP=[tuple(l[0]) for l in lights] + e, uLC=[tuple(l[1]) for l in lights] + e, uLN=len(lights), uSh=3, uAo=4, uAur=L_('aurg', 1.) if el_ else 0., uAurW=L_('aurw', .74), uAurN=len(el_), uAurE=tuple(el_ + [0.] * (12 - len(el_))), uAurC=ac + [(0., 0., 0.)] * (12 - len(ac)))
            sc = F.get('scroll', 0.); offs = [(st, (((-sc) % pr if pr else 0) + (j * pr if pr else 0), 0, 0)) for st, pr in sets for j in ((-3, -2, -1, 0, 1, 2) if pr else (0,))]
            dyn, glow = F['dyn'], F.get('glow'); cnt = {}
            for name in set(dyn.a) | set(glow.a if glow else ()): A, B = dyn.a.get(name, []), glow.a.get(name, []) if glow else []; inst, _ = s.get(name); arr = np.array((B + A)[:s.cap], 'f4'); inst.orphan(); inst.write(arr.tobytes()); cnt[name] = (len(B), len(A))      # the glowing ones first
            c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.CULL_FACE)
            for fb, M in ((s.shf, SVP), (s.aof, AVP)):
                fb.use(); fb.clear(depth=1.0); s.u(s.p['bshade'], uVP=mat(M))
                for st, o in offs:
                    for e_ in st:
                        if s.seen(e_, o, M): s.p['bshade']['uOff'].value = o; e_['bshade'].render()
                s.u(s.p['shade'], uVP=mat(M), uOff=(0, 0, 0))
                for name, (g0, k) in cnt.items():
                    if k: s.draw(name, 'shade', g0, k)
            s.sh.use(3); s.ao.use(4); s.one.use(); s.one.clear(0, 0, 0, 1, depth=1.0); s.u(s.p['solid'], **U, uOff=(0, 0, 0)); s.u(s.p['baked'], **U)
            for name, (g0, k) in cnt.items():
                if k: s.draw(name, 'solid', g0, k)
            for st, o in offs:
                for e_ in st:
                    if s.seen(e_, o, VP): s.p['baked']['uOff'].value = o; e_['baked'].render()
            c.depth_func = '<='; s.u(s.p['sky'], **dict(U, uInv=mat(np.linalg.inv(Pc @ Vc)), uEye=eye0)); s.sky_last()
            if glow and any(v[0] for v in cnt.values()):
                c.enable(moderngl.BLEND); c.blend_func = moderngl.ONE, moderngl.ONE; s.one.depth_mask = False; s.u(s.p['glow'], uVP=mat(VP), uEye=eye, uOff=(0, 0, 0))
                for name, (g0, _k) in cnt.items():
                    if g0: s.draw(name, 'glow', 0, g0)
                s.one.depth_mask = True; c.disable(moderngl.BLEND)
            c.disable(moderngl.DEPTH_TEST); c.enable(moderngl.BLEND); c.blend_func = moderngl.ONE, moderngl.ONE; s.sum.use(); s.one.color_attachments[0].use(0); s.u(s.p['acc'], uT=0, uK=1. / n); s.quad['acc'].render(moderngl.TRIANGLE_STRIP); c.disable(moderngl.BLEND)
        s.VP = VP; W, H = s.ow, s.oh
        def ps(dst, src, d, cut=-1.0): dst.use(); src.color_attachments[0].use(0); s.u(s.p['post'], uT=0, uD=d, uCut=cut); s.quad['post'].render(moderngl.TRIANGLE_STRIP)
        a, b = s.b1; W4, H4 = W // 4, H // 4; ps(a, s.sum, (2. / W, 2. / H), L_('cut', 1.0)); ps(b, a, (1. / W4, 0)); ps(a, b, (0, 1. / H4)); p, q = s.b2; Wl, Hl = W // 14, H // 14; ps(p, a, (3. / W4, 3. / H4), 0.); ps(q, p, (1. / Wl, 0)); ps(p, q, (0, 1. / Hl)); ps(q, p, (2. / Wl, 0)); ps(p, q, (0, 2. / Hl))
        s.out.use(); s.sum.color_attachments[0].use(0); a.color_attachments[0].use(1); p.color_attachments[0].use(2); s.u(s.p['end'], uT=0, uB1=1, uB2=2, uTime=t % 7, uExp=L_('expo', 1.), uSat=L_('sat', 1.12), uVig=L_('vig', .7), uTint=L_('tint', (1, 1, 1)), uR=(W, H)); s.quad['end'].render(moderngl.TRIANGLE_STRIP)
        return np.frombuffer(s.out.read(components=3, alignment=1), np.uint8).reshape(H, W, 3)[::-1].copy()

    def sky_last(s): s.quad['sky'].render(moderngl.TRIANGLE_STRIP)
    def draw(s, name, prog, first, k):
        """k instances from `first` on: the glowing ones lie before the solid ones in the buffer."""
        inst, v = s.mesh[name]
        if first: inst2 = s.get2(name); inst2[0].orphan(); inst2[0].write(inst.read(k * 80, offset=first * 80)); inst2[1][prog].render(instances=k)
        else: v[prog].render(instances=k)
    def get2(s, name):
        if name + '/2' not in s.mesh: p, n, t = MESH[name]; vb, ib, inst = s.c.buffer(np.c_[p, n].astype('f4')), s.c.buffer(np.asarray(t).astype('i4')), s.c.buffer(reserve=s.cap * 80); s.mesh[name + '/2'] = (inst, {k: s.vao(s.p[k], vb, inst, ib) for k in ('solid', 'shade', 'glow')})
        return s.mesh[name + '/2']


def smooth(a, b, x): u = np.clip((x - a) / (b - a + 1e-12), 0, 1); return u * u * (3 - 2 * u)
