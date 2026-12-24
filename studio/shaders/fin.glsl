// studio/fin_video.py: one limb, held up to the camera. The skin is one signed distance field (round bones and one flat web of skin), and the skeleton
// inside it is a second one that is traced on from where the skin was hit, so the bones glow through whatever the limb has become.
#version 330
#define N 57
#define M 42
uniform vec4 uRect; in vec2 uv; layout(location=0) out vec4 oC; layout(location=1) out vec4 oD;
uniform vec3 uRo, uX, uY, uZ; uniform float uF, uT;
uniform vec4 uA[N], uB[N], uN[N], uQ[N], uC[N], uM[N];                // a, ra | b-a, rb | flat axis, 1/f-1 | 1/|ba|^2, k, scale, - | colour, fur | cloth, horn, -, -
uniform vec4 uSa[M], uSb[M], uSc[M];                                  // the skeleton: a, ra | b-a, rb | colour, pieces
uniform int uL[N]; uniform int uNL; uniform int uK[M]; uniform int uNK; uniform vec4 uBS;
uniform sampler2D uWeb; uniform vec4 uWp; uniform vec3 uWc, uWr; uniform float uRay, uVein;     // the flat skin: its outline as a distance map; half thickness, on, trailing thinness, see-through; colour; the wrist it fans from
uniform vec4 uHoof; uniform vec4 uBend;                                                   // how the whole limb bows towards the camera: from (x, y), how much, which way
uniform float uScale, uSpot, uWet, uGlow; uniform vec3 uSun, uSunC, uSky, uGnd; uniform vec4 uPh[4]; uniform vec4 uBa, uBb;

uint H(uvec3 q){ q = q * 1664525u + 1013904223u; q.x += q.y*q.z; q.y += q.z*q.x; q.z += q.x*q.y; q ^= q >> 16u; q.x += q.y*q.z; q.y += q.z*q.x; q.z += q.x*q.y; return q.x ^ q.z; }
float h1(vec3 p){ return float(H(uvec3(ivec3(floor(p)) + 32768)) >> 8u) / 16777216.; }
float vn(vec3 p){ vec3 i = floor(p), f = p - i; f = f*f*(3.-2.*f); vec2 e = vec2(0,1);
  return mix(mix(mix(h1(i), h1(i+e.yxx), f.x), mix(h1(i+e.xyx), h1(i+e.yyx), f.x), f.y), mix(mix(h1(i+e.xxy), h1(i+e.yxy), f.x), mix(h1(i+e.xyy), h1(i+e.yyy), f.x), f.y), f.z); }
float smin(float a, float b, float k){ float h = max(k-abs(a-b), 0.)/k; return min(a,b) - h*h*k*.25; }
float sat(float x){ return clamp(x, 0., 1.); }

vec3 bow(vec3 p){ float s = max(dot(p.xy-uBend.xy, vec2(cos(uBend.w), sin(uBend.w))), 0.); p.z -= uBend.z*s*s; return p; }
float bone(int i, vec3 p, out float h){ vec3 q = p - uA[i].xyz; q += uN[i].xyz * dot(q, uN[i].xyz) * uN[i].w; vec3 ba = uB[i].xyz; ba += uN[i].xyz * dot(ba, uN[i].xyz) * uN[i].w;
  h = clamp(dot(q, ba) * uQ[i].x, 0., 1.); return (length(q - ba*h) - mix(uA[i].w, uB[i].w, h)) * uQ[i].z; }
float web(vec3 p){ if(uWp.y < .5) return 9.; vec2 c = p.xy*.4 + .5; float d = texture(uWeb, c).r; float th = uWp.x*mix(1., 1.+uWp.z, sat(length(p.xy-uWr.xy)/.55)); vec2 w = vec2(d+th*.65, abs(p.z)-th*.35); return min(max(w.x,w.y),0.) + length(max(w,0.)) - th*.65; }
float sole(vec3 p, float d){ if(uHoof.w < .5) return d; return -smin(-d, uHoof.z-dot(p.xy,uHoof.xy), .012); }      // a hoof is flat underneath
float shell(vec3 p){ p = bow(p); float d = web(p), h; for(int j=0;j<uNL;j++){ int i = uL[j]; d = smin(d, bone(i, p, h)-uC[i].w, uQ[i].y); } return sole(p, d); }
float body(vec3 p){ p = bow(p); float d = web(p), h; for(int j=0;j<uNL;j++){ int i = uL[j]; d = smin(d, bone(i, p, h), uQ[i].y); } return sole(p, d); }
// a bone: thick at both ends, thin in the middle, with a gap where it is in pieces
float skel(vec3 p, out int id){ p = bow(p); float m = 9.; id = 0; for(int j=0;j<uNK;j++){ int i = uK[j]; float r0 = uSa[i].w; if(r0 < .0015) continue; vec3 q = p-uSa[i].xyz, b = uSb[i].xyz; float L2 = dot(b,b), L = sqrt(L2), h = sat(dot(q,b)/L2); float r = mix(r0, uSb[i].w, h); float n = max(uSc[i].w, 1.);
    float lg = smoothstep(1.2, 3., L/n/r); float g = fract(h*n), e = abs(2.*g-1.); r *= mix(1., .60+.40*e*e*e, lg); if(n > 1.05){ float dj = min(g,1.-g)*L/n; if(h > .02 && h < .98) r *= 1.-.55*exp(-dj*dj/(r0*r0*.05)); }
    float d = length(q-b*h)-r; if(d < m){ m = d; id = i; } } return m; }
float phone(vec3 p, out vec3 q){ p -= uPh[0].xyz; q = vec3(dot(p,uPh[1].xyz), dot(p,uPh[2].xyz), dot(p,uPh[3].xyz)); vec3 b = vec3(uPh[1].w,uPh[2].w,uPh[3].w); vec3 e = abs(q) - b*vec3(1.06,1.035,1.) + .02; return length(max(e,0.)) + min(max(e.x,max(e.y,e.z)),0.) - .02; }
float branch(vec3 p){ vec3 q = p-uBa.xyz, d = uBb.xyz; float h = dot(q,d)/dot(d,d); float r = mix(uBa.w,uBb.w,h) + .010*vn(vec3(h*9.,p.y*16.,p.z*16.)) + .007*vn(vec3(h*30.,p.y*60.,p.z*60.)); return (length(q-d*h)-r)*.8; }
float solid(vec3 p, out int w){ vec3 q; float a = uPh[0].w > .5 ? phone(p,q) : 9., b = uBa.w > .004 ? branch(p) : 9.; w = a < b ? 3 : 4; return min(a,b); }
vec3 nrm(vec3 p){ vec2 e = vec2(.0022,-.0022); return normalize(vec3(0,0,1e-5)+e.xyy*shell(p+e.xyy)+e.yyx*shell(p+e.yyx)+e.yxy*shell(p+e.yxy)+e.xxx*shell(p+e.xxx)); }
vec3 nrmS(vec3 p){ vec2 e = vec2(.0015,-.0015); int k; return normalize(vec3(0,0,1e-5)+e.xyy*skel(p+e.xyy,k)+e.yyx*skel(p+e.yyx,k)+e.yxy*skel(p+e.yxy,k)+e.xxx*skel(p+e.xxx,k)); }
vec4 bones2(vec3 p){ float a = 9., b = 9.; int ia = 0, ib = 0; float h; for(int j=0;j<uNL;j++){ int i = uL[j]; float d = bone(i,p,h)-uC[i].w; if(d < a){ b = a; ib = ia; a = d; ia = i; } else if(d < b){ b = d; ib = i; } } return vec4(float(ia), float(ib), sat(.5-.5*(b-a)/.05), a); }
vec3 local(int i, vec3 p){ vec3 u = uB[i].xyz*sqrt(uQ[i].x), n = uN[i].xyz; n = normalize(n-u*dot(n,u)+vec3(1e-4,2e-4,0)); vec3 q = p-uA[i].xyz; return vec3(dot(q,u), dot(q,n), dot(q,cross(u,n))); }
float skinN(vec4 bb, vec3 p, float f){ float a = vn(local(int(bb.x),p)*f+bb.x*3.7); return bb.z < .02 ? a : mix(a, vn(local(int(bb.y),p)*f+bb.y*3.7), bb.z); }
float shadow(vec3 p, vec3 l){ float t = .02, r = 1.; int w; for(int i=0;i<16;i++){ float d = min(shell(p+l*t), solid(p+l*t,w)); r = min(r, .5+.5*d/(.09*t+.008)); if(r < .02) break; t += clamp(d,.012,.10); if(t > .7) break; } r = sat(r); return r*r*(3.-2.*r); }

void main(){
  vec2 s = uRect.xy + uv*uRect.zw; vec3 rd = normalize(uZ + (uX*s.x + uY*s.y)*uF); float px = uF*2./1920.*1.1; oC = vec4(0); oD = vec4(0);
  float t = .02, tm = length(uRo)+1.2; if(length(uRo) > 2.) t = length(uRo)-1.5; float best = 9., tc = t; bool some = uNL > 0 || uWp.y > .5;
  if(some) for(int i=0;i<130;i++){ float d = shell(uRo+rd*t); float r = d/(t*px); if(r < best){ best = r; tc = t; } if(d < .0004*t){ best = -1.; break; } t += d*.78; if(t > tm) break; }
  float cov = best < 0. ? 1. : sat(1.-best), tb = cov > 0. ? tc : 1e3; int ob = 0;
  { float tt = .02, d = 9.; int w = 0; for(int i=0;i<100;i++){ d = solid(uRo+rd*tt,w); if(d < .0003*tt || tt > tb || tt > tm) break; tt += d; } if(d < .001*tt && tt < tb){ tb = tt; ob = w; cov = 1.; } }
  if(cov <= 0.) return; vec3 p = uRo+rd*tb, n, col; vec3 l = uSun;
  if(ob == 3){ vec3 q; phone(p,q); vec2 e = q.xy/vec2(uPh[1].w,uPh[2].w); n = abs(q.z) > uPh[3].w*.9 ? uPh[3].xyz*sign(q.z) : normalize(uPh[1].xyz*q.x*2.+uPh[2].xyz*q.y); float scr = q.z > 0. && max(abs(e.x),abs(e.y)) < 1. ? 1. : 0.; col = vec3(.03)+.10*uSky*max(n.y,0.)+pow(max(dot(reflect(rd,n),l),0.),20.)*.4; oC = vec4(col,1.); oD = vec4(tb,scr,0,1); return; }
  if(ob == 4){ vec2 e = vec2(.003,-.003); n = normalize(e.xyy*branch(p+e.xyy)+e.yyx*branch(p+e.yyx)+e.yxy*branch(p+e.yxy)+e.xxx*branch(p+e.xxx)); float b = vn(vec3(p.x*7.,p.y*40.,p.z*40.)); col = mix(vec3(.17,.11,.07),vec3(.48,.36,.23),b); col = mix(col, vec3(.20,.36,.09), smoothstep(.45,.70,vn(p*vec3(6.,9.,9.)))*sat(n.y+.3)*.8);
    float sh = shadow(p+n*.012,l); col *= uSunC*sat(dot(n,l)*.85+.15)*sh + mix(uGnd,uSky,.5+.5*n.y); oC = vec4(col,1.); oD = vec4(tb,0,0,1); return; }
  n = nrm(p); vec3 ps = p; vec3 pb = bow(p); vec4 bb = bones2(pb);
  // whose skin is it: every bone near by, and the web between them
  float m = 9., h, dd[N]; for(int j=0;j<uNL;j++){ int i = uL[j]; dd[j] = (bone(i,pb,h)-uC[i].w)/max(uQ[i].z,.05); m = min(m,dd[j]); } float dw = web(pb)*1.; float mw = min(m,dw), sm = 0.; vec4 cf = vec4(0), mt = vec4(0); vec3 dir = vec3(1e-4);
  for(int j=0;j<uNL;j++){ int i = uL[j]; float w = exp(-(dd[j]-mw)*mix(55.,260.,sat(uM[i].x+uM[i].y))); sm += w; cf += uC[i]*w; mt += uM[i]*w; dir += uB[i].xyz*sqrt(uQ[i].x)*w; } float ww = uWp.y > .5 ? exp(-(dw-mw)*90.) : 0.; sm += ww; cf += vec4(uWc,0.)*ww; cf /= sm; mt /= sm; float wb = ww/sm; dir = normalize(dir);
  float fur = cf.w, a = 1., shade = 1.;
  if(fur > .003){ vec3 cb = normalize(dir-n*dot(dir,n)+1e-4); float acc = 0., dn = max(abs(dot(rd,n)),.18), ds = fur*1.25/12./dn, hit = 0., dep = 0., nz = 0.; vec3 x = p;
    for(int i=0;i<14;i++){ float d = body(x), e = sat(d/fur); vec3 r = bow(x)-n*d-cb*d*1.7; vec3 l0 = local(int(bb.x),r)+bb.x*3.7; float w = vn(l0*vec3(22.,105.,105.))*.62+vn(l0*vec3(12.,44.,44.))*.48; if(bb.z > .02){ vec3 l1 = local(int(bb.y),r)+bb.y*3.7; w = mix(w, vn(l1*vec3(22.,105.,105.))*.62+vn(l1*vec3(12.,44.,44.))*.48, bb.z); }
      float k = smoothstep(0.,.16,.12+w*1.05-e); if(k > .02 && hit < .01){ hit = 1.; dep = e; nz = w; ps = x; } acc += (1.-acc)*k*.75; if(d < .0006 || acc > .96){ acc = 1.; break; } x += rd*ds; }
    float bare = smoothstep(.013,.007,fur); a = max(hit < .5 ? 0. : acc, bare); if(hit < .5) nz = .5; shade = mix(.45,1.12,sat(dep*.9+.25))*(.78+.46*nz); n = normalize(n+cb*(nz-.5)*.9+.25*cb); }
  cov *= a; if(cov < .01) return;
  vec3 l0 = local(int(bb.x),pb); float an = atan(l0.y,l0.z); float ms = skinN(bb,pb,13.), fi = skinN(bb,pb,80.), pore = skinN(bb,pb,170.); ms = mix(ms,vn(pb*13.),sat(wb*2.)); fi = mix(fi,vn(pb*80.),sat(wb*2.)); pore = mix(pore,vn(pb*170.),sat(wb*2.)); vec3 alb = cf.rgb; float soft = (1.-sat(mt.x+mt.y));
  alb *= 1.-uSpot*soft*smoothstep(.50,.62,ms)*.55; alb *= mix(1., .84+.32*fi, soft);
  float sc = uScale*soft*(1.-wb); if(sc > .01){ vec2 g = vec2(l0.x*46., an*mix(4.,11.,sat(uA[int(bb.x)].w*6.))); g.x += .5*mod(floor(g.y),2.); vec2 f = fract(g)-.5; float e = smoothstep(.28,.55,length(f*vec2(1.,.9))); alb *= 1.-.34*sc*e; n = normalize(n+uB[int(bb.x)].xyz*sqrt(uQ[int(bb.x)].x)*f.x*.6*sc); }
  if(wb > .02){ vec2 q = pb.xy-uWr.xy; float th = atan(q.y,q.x), rr = length(q); float st = sin(th*78.+1.2*vn(vec3(q*6.,2.))+rr*2.), jn = smoothstep(.40,.5,abs(fract(rr*17.+.3*floor(th*7.32))-.5)); alb *= 1.-uRay*wb*(.34*smoothstep(-.2,.9,st)+.16*jn); vec2 tg = vec2(-sin(th),cos(th)); n = normalize(n+vec3(tg,0)*cos(th*78.+rr*2.)*.28*uRay*wb);
    float v = abs(vn(vec3(q*7.,5.))-.5)+.5*abs(vn(vec3(q*17.,9.))-.5); alb *= 1.-uVein*wb*.55*smoothstep(.075,.0,v); alb += uVein*wb*vec3(.16,.05,.03)*sat(1.2-abs(dot(n,rd))*.4)*.6; }
  float kn = mt.x; if(kn > .02){ float R = max(uA[int(bb.x)].w,.03); float k0 = floor(R*95.+3.); vec2 g = vec2(l0.x*30., an/6.2832*k0); float v = abs(fract(g.y)-.5); float st = abs(fract(g.x+v*1.1)-.5)*2.; float e = smoothstep(.10,.70,st)*(1.-smoothstep(.36,.5,v)*.8); float fx = (1.-bb.z*1.4); alb *= mix(1., (.42+.74*e), kn*sat(fx)); n = normalize(n + (vec3(vn(pb*150.),vn(pb*150.+9.),vn(pb*150.+19.))-.5)*.35*kn + kn*fx*.35*(fract(g.y)-.5)*cross(dir,n)); }
  else n = normalize(n+(vec3(pore,fi,ms)-.5)*.16*step(fur,.004)*soft);
  float ao = 0., w = 1.; for(int i=1;i<=4;i++){ float g = .016*float(i)*float(i)+.006; ao += (g-min(shell(p+n*g),g))*w; w *= .6; } ao = mix(sat(1.-6.*ao),1.,.15);
  float nl = dot(n,l), wr = mix(.25,.42,sat(fur*20.)), sh = nl > -wr ? shadow(p+n*(.010+fur*.8),l) : 0., df = sat((nl+wr)/(1.+wr)); vec3 lit = uSunC*df*(sh+soft*step(fur,.02)*vec3(.16,.05,.03)*(1.-sh))+ao*mix(uGnd,uSky,.5+.5*n.y);
  if(uPh[0].w > .5){ vec3 v = uPh[0].xyz+uPh[3].xyz*.2-p; lit += vec3(.45,.80,.85)*.03/(dot(v,v)+.06)*sat(dot(n,normalize(v))*.7+.3); }
  col = alb*lit*shade; vec3 r = reflect(rd,n), hv = normalize(l-rd); float fre = pow(1.-sat(dot(-rd,n)),4.), wet = max(uWet*soft,mt.y*.7)*step(fur,.012); col += wet*((.04+.55*fre)*mix(uGnd,uSky*1.5,.5+.5*r.y)*ao+uSunC*pow(sat(dot(n,hv)),80.)*.8*sh); col += (1.-wet)*uSunC*sh*pow(sat(dot(n,hv)),14.)*.08*soft; col += fre*(uSky*.5+uSunC*.18)*ao*(1.-wet)*mix(1.,.5,mt.x);
  // ---- the bones: go on from the skin, inwards
  float ts = tb, bst = 9., tk = tb, dm = 9.; int id = 0, ib = 0; for(int i=0;i<34;i++){ float d = skel(uRo+rd*ts,id); if(d < dm){ dm = d; ib = id; } float q = d/(ts*px); if(q < bst){ bst = q; tk = ts; } if(d < .0004*ts){ bst = -1.; break; } ts += max(d*.9,.0015); if(ts > tb+.62) break; }
  if(dm < 1.){ vec3 bc = uSc[ib].rgb; float hal = exp(-max(dm,0.)/.030)*.12+exp(-max(dm,0.)/.008)*.24; float cb = bst < 0. ? 1. : sat(1.-bst); col = col*(1.-.30*exp(-max(dm,0.)/.05)) + bc*hal*uGlow*(.55+.45*sat(fi+.2)); if(cb > 0.){ vec3 x = uRo+rd*tk, bn = nrmS(x); float f = sat(dot(-rd,bn)); float grain = vn(bow(x)*vec3(55.))*.6+vn(bow(x)*140.)*.4; vec3 bcol = bc*(.16+.66*pow(f,1.6))*(.72+.45*grain)+vec3(1.,.98,.92)*(.10*pow(f,4.)+.32*pow(sat(dot(bn,normalize(l+vec3(0,0,.5)))),6.)); float veil = exp(-max(tk-tb,0.)*1.1)*mix(.90,.96,sat(uGlow-.6)); col = mix(col, bcol*(.82+.25*uGlow), cb*veil); } }
  oC = vec4(col,1.)*cov; oD = vec4(tb,0,0,1); }
