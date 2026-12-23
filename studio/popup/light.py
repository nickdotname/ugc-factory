"""The room: every card drawn with real shadows from every lamp, light that comes through paper, folds that darken, gold that catches, and a lens."""
import numpy as np

VS = '''#version 330
in vec3 p; in vec3 n; in vec2 t; in float k; uniform mat4 uM, uVP; uniform float uU; out vec3 P; out vec3 N; out vec2 uv; out vec3 loc; flat out float kind; uniform vec4 uC0, uC1;
void main(){ vec4 w = uM*vec4(p,1.); gl_ClipDistance[0]=dot(uC0,w); gl_ClipDistance[1]=dot(uC1,w); P = w.xyz; N = mat3(uM)*n/uU; uv = t; loc = p; kind = k; gl_Position = uVP*w; }'''
VD = '''#version 330
in vec3 p; uniform mat4 uM, uVP; uniform vec4 uC0, uC1; void main(){ vec4 w = uM*vec4(p,1.); gl_ClipDistance[0]=dot(uC0,w); gl_ClipDistance[1]=dot(uC1,w); gl_Position = uVP*w; }'''
FD = '''#version 330
void main(){}'''
NL = 6
FS = '''#version 330
#define NL %d
in vec3 P; in vec3 N; in vec2 uv; in vec3 loc; flat in float kind; out vec4 o;
uniform sampler2D uT, uAO, uFib; uniform sampler2D uS0,uS1,uS2,uS3,uS4,uS5;
uniform mat4 uM; uniform float uPly, uU, uEmis, uTrans, uGloss; uniform vec3 uTint, uEye, uAmb, uAmbUp; uniform vec2 uRes; uniform int uN;
uniform mat4 uLM[NL]; uniform vec3 uLP[NL], uLD[NL], uLC[NL]; uniform vec4 uLQ[NL];  // Q: radius of falloff, size of source, tan(half fov), cos of cone edge
uniform vec2 uLZ[NL];
float dep(int i, vec2 u){ return i==0?texture(uS0,u).r:i==1?texture(uS1,u).r:i==2?texture(uS2,u).r:i==3?texture(uS3,u).r:i==4?texture(uS4,u).r:texture(uS5,u).r; }
float lin(int i, vec2 u){ float d=dep(i,u), n=uLZ[i].x, f=uLZ[i].y; return n*f/(f-d*(f-n)); }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
float shade(int i, float zl, vec2 u, float bias, float rot, float slope){
  float R = uLQ[i].y/(uLQ[i].z*2.); float n0=0., zb=0.;            // blockers first: how far is what casts this shadow?
  float rs = min(R*1.0/zl*.75, .05);
  for(int k=0;k<6;k++){ float a=rot+2.39996*float(k), r=sqrt((float(k)+.5)/6.); float z=lin(i,u+rs*r*vec2(cos(a),sin(a))); if(z<zl-bias){ n0+=1.; zb+=z; } }
  if(n0<.5) return 1.; zb/=n0;
  float w = clamp(R*(zl-zb)/(zb*zl), .0011, .05), s=0.;
  for(int k=0;k<11;k++){ float a=rot+1.3+2.39996*float(k), r=sqrt((float(k)+.5)/11.); float z=lin(i,u+w*r*vec2(cos(a),sin(a))); s += smoothstep(zl-bias*1.6, zl-bias*.7, z+slope*w*r*zl); }
  return s/11.; }
vec3 env(vec3 r){ float a=.5+.5*r.z; vec3 c=mix(vec3(.10,.06,.05),vec3(.9,.62,.32),smoothstep(.1,.95,a)); float b=smoothstep(.80,.97,sin(r.x*5.+1.2)*.5+.5)+.6*smoothstep(.86,.99,sin(r.z*9.-r.x*3.)*.5+.5); return c*.8+b*vec3(1.5,1.15,.7); }
void main(){
  vec3 n = normalize(N), V = normalize(uEye-P); vec3 T = normalize(uM[0].xyz), B = normalize(uM[1].xyz); float foil=0.; vec3 alb;
  vec3 paper = vec3(.90,.83,.69);
  if(kind<.5){ vec4 c=texture(uT,uv); alb=pow(c.rgb,vec3(2.2)); foil=c.a; }
  else if(kind<1.5){ alb = pow(paper,vec3(2.2))*.92; }
  else { float s=abs(uv.y-.5); alb = pow(vec3(.93,.87,.75),vec3(2.2))*(.80+.25*smoothstep(.02,.16,s)); if(uPly>0.) alb*=.62+.38*smoothstep(-.5,.5,sin(uv.y*uPly+.6*sin(uv.x*3.)))*(.8+.2*sin(uv.y*uPly*.37)); }                    // three plies, seen edge on
  if(kind<1.5){ vec2 f = texture(uFib, loc.xy*1.7).rg-.5; vec2 f2 = texture(uFib, loc.xy*.31).rg-.5; n = normalize(n + (T*(f.x*.22+f2.x*.10)+B*(f.y*.22+f2.y*.10))*(1.-.55*foil)); }
  alb *= uTint; vec2 su = gl_FragCoord.xy/uRes; float ao = texture(uAO,su).r; float rot = 6.2832*ign(gl_FragCoord.xy);
  vec3 dif=vec3(0.), spec=vec3(0.), thr=vec3(0.), fil=vec3(0.); float sh = mix(28., 60., foil);
  for(int i=0;i<uN;i++){
    vec3 L = uLP[i]-P; float d=length(L); L/=d; float zl = dot(P-uLP[i], uLD[i]); float at = 1./(1.+pow(d/uLQ[i].x,2.)); fil += uLC[i]*at*(.6+.4*dot(n,L));
    float cone = smoothstep(uLQ[i].w, mix(uLQ[i].w,1.,.35), dot(-L,uLD[i])); if(cone<=0.||zl<=0.) continue;
    float nl = dot(n,L); vec4 q = uLM[i]*vec4(P,1.); vec2 u=q.xy/q.w*.5+.5; float gnl=dot(normalize(N),L);
    if(gnl>0.){ if(nl<=0.) continue; float s = shade(i, zl, u, (.010+.02*(1.-gnl))*uU+.0025*zl, rot, .0); vec3 e = uLC[i]*(at*cone*s); dif += e*nl; vec3 h=normalize(L+V); spec += e*pow(max(dot(n,h),0.),sh)*mix(.10*uGloss,1.6,foil); }
    else if(kind<1.5 && uTrans>0.){ float s = shade(i, zl, u, .075*uU+.004*zl, rot, 0.); thr += uLC[i]*(at*cone*s*(-nl*.75+.25*smoothstep(0.,.3,-gnl))); }
  }
  vec3 amb = mix(uAmbUp, uAmb, .5+.5*n.z)*ao; dif *= mix(1.,ao,.45);
  vec3 through = thr*uTrans*alb*vec3(1.25,.86,.55) + thr*uTrans*.05*vec3(1.,.6,.3);
  vec3 c = alb*(1.-.78*foil)*(dif + amb + fil*.075*ao) + through + spec;
  if(foil>.02){ vec3 r=reflect(-V,n); c += foil*alb*env(r)*(.10+1.15*(dif+amb*1.2+fil*.12))*1.5; }
  c += alb*uEmis; o = vec4(c,1.); }''' % NL
Q = '''#version 330
in vec2 p; out vec2 uv; void main(){ uv=p*.5+.5; gl_Position=vec4(p,0.,1.); }'''
AO = '''#version 330
in vec2 uv; out vec4 o; uniform sampler2D uD; uniform vec2 uZ, uTan; uniform float uR;
float lz(vec2 u){ float d=texture(uD,u).r; return uZ.x*uZ.y/(uZ.y-d*(uZ.y-uZ.x)); }
vec3 vp(vec2 u){ float z=lz(u); return vec3((u*2.-1.)*uTan*z, z); }
void main(){ vec3 c=vp(uv); vec2 e=1./vec2(textureSize(uD,0));
  vec3 dx1=vp(uv+vec2(e.x*2.,0))-c, dx2=c-vp(uv-vec2(e.x*2.,0)), dy1=vp(uv+vec2(0,e.y*2.))-c, dy2=c-vp(uv-vec2(0,e.y*2.));
  vec3 n=normalize(cross(abs(dy1.z)<abs(dy2.z)?dy1:dy2, abs(dx1.z)<abs(dx2.z)?dx1:dx2)); if(n.z>0.) n=-n;
  float r0=6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))), s=0.; vec2 R=uR/(c.z*uTan*2.); R=min(R,vec2(.16,.09));
  for(int k=0;k<12;k++){ float a=r0+2.39996*float(k), r=sqrt((float(k)+.5)/12.); vec3 v=vp(uv+R*r*vec2(cos(a),sin(a)))-c; float d2=dot(v,v); s+=max(0.,dot(v,n)-.004*c.z)/(d2+.012*uR*uR+1e-6)*uR*smoothstep(uR*uR*2.2,0.,d2); }
  o=vec4(vec3(clamp(1.-s*.115,0.,1.)),1.); }'''
BL = '''#version 330
in vec2 uv; out vec4 o; uniform sampler2D uX; uniform vec2 uD; void main(){ vec4 s=vec4(0.); float w=0.; for(int i=-4;i<=4;i++){ float g=exp(-float(i*i)/8.); s+=g*texture(uX,uv+uD*float(i)); w+=g; } o=s/w; }'''
BR = '''#version 330
in vec2 uv; out vec4 o; uniform sampler2D uX; void main(){ vec3 c=vec3(0.); vec2 e=1./vec2(textureSize(uX,0)); for(int x=0;x<2;x++)for(int y=0;y<2;y++) c+=min(texture(uX,uv+e*(vec2(x,y)*2.-1.)).rgb,vec3(9.)); c*=.25; float l=max(c.r,max(c.g,c.b)); o=vec4(c*smoothstep(.75,2.2,l),1.); }'''
MB = '''#version 330
in vec2 uv; out vec4 o; uniform sampler2D uX, uD; uniform vec2 uZ, uTan; uniform mat4 uC2P; uniform float uF, uAp, uSh;
float lz(vec2 u){ float d=texture(uD,u).r; return uZ.x*uZ.y/(uZ.y-d*(uZ.y-uZ.x)); }
float coc(float z){ return clamp(abs(1./uF-1./z)*uAp, 0., .020); }
void main(){ float z=lz(uv); vec4 q=uC2P*vec4((uv*2.-1.)*uTan*z, -z, 1.); vec2 v=(uv-(q.xy/q.w*.5+.5))*uSh; float L=length(v*vec2(.5625,1.)); v*=min(1.,.05/max(L,1e-5));
  float r0=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); float c0=coc(z); vec3 s=texture(uX,uv).rgb; float w=1.; vec2 as=vec2(1.7778,1.);
  float big=max(c0,.008); int n = 20;
  for(int k=0;k<n;k++){ float a=6.2832*r0+2.39996*float(k), r=sqrt((float(k)+.5)/float(n)); float f=(float(k)+r0)/float(n)-.5; vec2 d=vec2(cos(a),sin(a))*r*big*as; vec2 u=uv+d+v*f; float zz=lz(u), c=coc(zz); c = zz>z ? min(c,c0) : c; float g=smoothstep(r*big-.0012, r*big+.0006, c); vec3 t=min(texture(uX, uv + d*g + v*f).rgb, vec3(6.)); float ww=g>.02?g:.0; if(L>.0008) ww=max(ww,.35); s+=t*ww; w+=ww; }
  o=vec4(s/w,1.); }'''
FN = '''#version 330
in vec2 uv; out vec4 o; uniform sampler2D uX, uB1, uB2; uniform float uE, uSeed;
vec3 aces(vec3 x){ return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
void main(){ vec3 c=texture(uX,uv).rgb + texture(uB1,uv).rgb*.35 + texture(uB2,uv).rgb*.55; vec2 q=(uv-.5)*vec2(.85,1.); c*=uE*(1.-.75*dot(q,q)); c=aces(c); c=pow(c,vec3(1./2.2)); c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,1.08); c+=(h(gl_FragCoord.xy+uSeed)-.5)*.022; o=vec4(c,1.); }'''


def look(eye, at, up=(0, 0, 1)):
    e, a = np.asarray(eye, float), np.asarray(at, float); f = a - e; f /= np.linalg.norm(f); s = np.cross(f, up); s /= np.linalg.norm(s) + 1e-12; u = np.cross(s, f); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = s, u, -f; m[:3, 3] = -m[:3, :3] @ e; return m


def persp(tx, ty, n, f): m = np.zeros((4, 4)); m[0, 0] = 1 / tx; m[1, 1] = 1 / ty; m[2, 2] = -(f + n) / (f - n); m[2, 3] = -2 * f * n / (f - n); m[3, 2] = -1; return m


class Room:
    def __init__(self, W=1080, H=1920, sm=1024, samples=4):
        import moderngl as mgl, os, sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import gl as GL
        self.mgl = mgl; c = self.c = GL.context(); self.W, self.H, self.sm = W, H, sm; T = lambda w, h, n=4, d='f2': self._t(w, h, n, d)
        self.main = c.program(vertex_shader=VS, fragment_shader=FS); self.dep = c.program(vertex_shader=VD, fragment_shader=FD)
        self.sh = []
        for _ in range(NL): d = c.depth_texture((sm, sm)); d.compare_func = ''; d.repeat_x = d.repeat_y = False; d.filter = (mgl.NEAREST, mgl.NEAREST); self.sh.append((d, c.framebuffer(depth_attachment=d)))
        self.ms = c.framebuffer([c.renderbuffer((W, H), 4, samples=samples, dtype='f2')], c.depth_renderbuffer((W, H), samples=samples))
        self.hdr = T(W, H); self.f_hdr = c.framebuffer([self.hdr]); self.zt = c.depth_texture((W, H)); self.zt.compare_func = ''; self.zt.filter = (mgl.NEAREST, mgl.NEAREST); self.zt.repeat_x = self.zt.repeat_y = False; self.f_z = c.framebuffer(depth_attachment=self.zt)
        self.a1, self.a2 = T(W // 2, H // 2), T(W // 2, H // 2); self.p1 = T(W, H); self.b = [T(W // 4, H // 4), T(W // 4, H // 4), T(W // 16, H // 16), T(W // 16, H // 16)]; self.out = c.texture((W, H), 4)
        self.fb = {id(t): c.framebuffer([t]) for t in [self.a1, self.a2, self.p1, self.out] + self.b}
        self.q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')); self.pp = {k: c.program(vertex_shader=Q, fragment_shader=s) for k, s in dict(ao=AO, bl=BL, br=BR, mb=MB, fn=FN).items()}; self.qa = {k: c.vertex_array(p, [(self.q, '2f', 'p')]) for k, p in self.pp.items()}
        import cv2; r = np.random.default_rng(5); h = np.zeros((512, 512), np.float32)
        for _ in range(5200):                                             # fibres
            x, y = r.integers(0, 512, 2); a = r.uniform(0, 6.283); L = r.uniform(6, 26); b = r.uniform(-.5, .5); p = [(x + L * k / 4 * np.cos(a + b * k / 4), y + L * k / 4 * np.sin(a + b * k / 4)) for k in range(5)]
            m = np.zeros_like(h); 
            for ox in (0,):
                cv2.polylines(h, [np.int32(np.array(p) * 16)], False, float(r.uniform(.3, 1)), 1, cv2.LINE_AA, 4)
        h = cv2.GaussianBlur(h, (0, 0), .8) + .5 * r.standard_normal((512, 512)).astype(np.float32) * .25; gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0); f = np.clip(np.dstack([gx, gy]) * .5 + .5, 0, 1).astype('f4')
        self.fib = c.texture((512, 512), 2, f.tobytes(), dtype='f4'); self.fib.build_mipmaps(); self.fib.filter = (mgl.LINEAR_MIPMAP_LINEAR, mgl.LINEAR)
        for i in range(NL): self._set(self.main, 'uS%d' % i, i)
        self._set(self.main, 'uT', 6); self._set(self.main, 'uAO', 7); self._set(self.main, 'uFib', 8)

    def _t(self, w, h, n, d): t = self.c.texture((w, h), n, dtype=d); t.repeat_x = t.repeat_y = False; return t
    def _set(self, p, k, v):
        if k in p:
            if isinstance(v, np.ndarray): p[k].write(v.astype('f4').tobytes())
            else: p[k].value = v

    def _mat(self, p, M, o):
        a, b = o.get('clip', (None, None)); self._set(p, 'uM', M.T); self._set(p, 'uC0', (0., 0., 0., 1.) if a is None else tuple(map(float, a))); self._set(p, 'uC1', (0., 0., 0., 1.) if b is None else tuple(map(float, b)))

    def card(self, cd):
        if cd.gl is None:
            c = self.c; h, w = cd.tex.shape[:2]; t = c.texture((w, h), 4, np.ascontiguousarray(cd.tex[::-1]).tobytes(), alignment=1); t.build_mipmaps(); t.filter = (self.mgl.LINEAR_MIPMAP_LINEAR, self.mgl.LINEAR); t.anisotropy = 4.; t.repeat_x = t.repeat_y = False
            b = c.buffer(cd.v.tobytes()); cd.tex = None; cd.gl = (t, c.vertex_array(self.main, [(b, '3f 3f 2f 1f', 'p', 'n', 't', 'k')]), c.vertex_array(self.dep, [(b, '3f 24x', 'p')]), len(cd.v)); cd.v = None
        return cd.gl

    def _pass(self, k, dst, tex, **u):
        self.c.disable_direct(0x3000); self.c.disable_direct(0x3001)
        self.fb[id(dst)].use(); p = self.pp[k]
        for i, (n, t) in enumerate(tex.items()): t.use(i); self._set(p, n, i)
        for n, v in u.items(): self._set(p, n, v)
        self.qa[k].render(self.mgl.TRIANGLE_STRIP)

    def draw(self, items, lamps, cam, prev=None, seed=0):
        """items: [(Card, 4x4, dict)]; lamps: [dict(p, d, c, r, size, fov)]; cam: dict(eye, at, fov, up, focus, ap, unit, exp, amb, up_amb)."""
        c, mgl = self.c, self.mgl; W, H = self.W, self.H; c.enable(mgl.DEPTH_TEST); c.disable(mgl.CULL_FACE); c.disable(mgl.BLEND); c.enable_direct(0x3000); c.enable_direct(0x3001)
        U = cam.get('unit', 1.); ty = np.tan(np.radians(cam['fov']) / 2); tx = ty * W / H; n, f = .03 * U, 60. * U
        View = look(cam['eye'], cam['at'], cam.get('up', (0, 0, 1))); VP = persp(tx, ty, n, f) @ View
        its = []
        for cd, M, o in items: g = self.card(cd); its.append((g, np.asarray(M, float), o, float(np.linalg.norm(M[:3, 0]))))
        lamps = lamps[:NL]; LM = []
        for i, l in enumerate(lamps):
            t = np.tan(np.radians(l['fov']) / 2); d = np.asarray(l['d'], float); d = d / np.linalg.norm(d); l['d'] = d; ln, lf = l.get('near', .03) * l['u'], l.get('far', 14.) * l['u']; l['z'] = (ln, lf)
            m = persp(t, t, ln, lf) @ look(l['p'], np.asarray(l['p']) + d, (0, 1, .01) if abs(d[2]) > .9 else (0, 0, 1)); LM.append(m); fb = self.sh[i][1]; fb.use(); fb.clear(depth=1.); self._set(self.dep, 'uVP', m.T)
            for g, M, o, s in its:
                if o.get('noshadow'): continue
                self._mat(self.dep, M, o); g[2].render(mgl.TRIANGLES)
        for fb in (self.f_z, self.ms):
            fb.use(); fb.clear(depth=1.) if fb is self.f_z else fb.clear(*cam.get('bg', (.004, .004, .007)), 1., depth=1.); self._set(self.dep, 'uVP', VP.T)
            for g, M, o, s in its: self._mat(self.dep, M, o); g[2].render(mgl.TRIANGLES)
        c.disable(mgl.DEPTH_TEST); self._pass('ao', self.a1, dict(uD=self.zt), uZ=(n, f), uTan=(tx, ty), uR=.34 * U); self._pass('bl', self.a2, dict(uX=self.a1), uD=(1.3 / (W // 2), 0.)); self._pass('bl', self.a1, dict(uX=self.a2), uD=(0., 1.3 / (H // 2))); c.enable(mgl.DEPTH_TEST)
        c.enable_direct(0x3000); c.enable_direct(0x3001); self.ms.use(); c.depth_func = '<='; P = self.main
        for i in range(NL): self.sh[i][0].use(i)
        self.a1.use(7); self.fib.use(8); z = lambda k, w: np.array([l[k] for l in lamps] + [np.zeros(w)] * (NL - len(lamps)), 'f4')
        self._set(P, 'uVP', VP.T); self._set(P, 'uEye', tuple(cam['eye'])); self._set(P, 'uRes', (W, H)); self._set(P, 'uN', len(lamps)); self._set(P, 'uAmb', tuple(cam.get('amb', (.05, .06, .10)))); self._set(P, 'uAmbUp', tuple(cam.get('up_amb', (.06, .04, .03))))
        self._set(P, 'uLM', np.array([m.T for m in LM] + [np.eye(4)] * (NL - len(LM)))); self._set(P, 'uLP', z('p', 3)); self._set(P, 'uLD', z('d', 3)); self._set(P, 'uLC', z('c', 3)); self._set(P, 'uLZ', z('z', 2))
        self._set(P, 'uLQ', np.array([(l['r'], l['size'], np.tan(np.radians(l['fov']) / 2), np.cos(np.radians(min(l['fov'] / 2 * l.get('edge', 1.), 88)))) for l in lamps] + [(1, 1, 1, 1)] * (NL - len(lamps)), 'f4'))
        for g, M, o, s in its:
            g[0].use(6); self._mat(P, M, o); self._set(P, 'uU', s); self._set(P, 'uPly', float(o.get('ply', 0.))); self._set(P, 'uEmis', float(o.get('emis', 0.))); self._set(P, 'uTrans', float(o.get('trans', .42))); self._set(P, 'uGloss', float(o.get('gloss', 1.))); self._set(P, 'uTint', tuple(o.get('tint', (1., 1., 1.)))); g[1].render(mgl.TRIANGLES)
        c.depth_func = '<'; c.copy_framebuffer(self.f_hdr, self.ms); c.disable(mgl.DEPTH_TEST)
        C2W = np.linalg.inv(View); pv = prev if prev is not None else VP
        self._pass('mb', self.p1, dict(uX=self.hdr, uD=self.zt), uZ=(n, f), uTan=(tx, ty), uC2P=(pv @ C2W).T, uF=float(cam['focus']), uAp=float(cam.get('ap', .02) * U), uSh=.5)
        b = self.b; self._pass('br', b[0], dict(uX=self.p1)); self._pass('bl', b[1], dict(uX=b[0]), uD=(1.4 / (W // 4), 0.)); self._pass('bl', b[0], dict(uX=b[1]), uD=(0., 1.4 / (H // 4)))
        self._pass('bl', b[2], dict(uX=b[0]), uD=(1.2 / (W // 16), 0.)); self._pass('bl', b[3], dict(uX=b[2]), uD=(0., 1.2 / (H // 16))); self._pass('bl', b[2], dict(uX=b[3]), uD=(2. / (W // 16), 0.)); self._pass('bl', b[3], dict(uX=b[2]), uD=(0., 2. / (H // 16)))
        self._pass('fn', self.out, dict(uX=self.p1, uB1=b[0], uB2=b[3]), uE=float(cam.get('exp', 1.)), uSeed=float(seed % 97))
        a = np.frombuffer(self.fb[id(self.out)].read(components=3), np.uint8).reshape(H, W, 3)[::-1]; return a[..., ::-1].copy(), VP
