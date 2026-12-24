// studio/evolution_video.py: one body of 57 round bones that every stage shares, and the places around it. Two passes from this file:
// WORLD (places, the body's shadow) and BODY (the body alone, tile by tile, with coverage). Distances are signed fields; nothing is cross-faded.
#version 330
#define N 57
uniform vec2 uR; uniform vec4 uRect; in vec2 uv;
layout(location=0) out vec4 oC; layout(location=1) out vec4 oD;
uniform vec3 uRo, uX, uY, uZ; uniform float uF;                       // camera; uF: half height at distance 1
uniform vec4 uA[N], uB[N], uN[N], uQ[N], uC[N], uM[N];                // a+ra | b-a, rb | flat axis, 1/f-1 | 1/|ba|^2, k, scale, belly | colour, fur | cloth, streak, pattern, glow
uniform int uL[N]; uniform int uNL; uniform vec4 uBS;                 // the bones of this tile; a sphere around the whole body
uniform vec4 uE[2]; uniform vec3 uGaze, uIris; uniform float uLid, uPup, uGlass, uNuc, uWet, uScale, uStripe, uSpot, uGill;
uniform vec3 uHf, uHu, uHp; uniform float uHs, uMouth;
uniform vec4 uPh[4];                                                  // phone: centre+on | right, half w | up, half h | normal, half d
uniform vec3 uSun, uSunC, uSky, uGnd, uFog; uniform float uFogD, uWl, uT, uScr, uGy, uKick;
uniform int uW0, uW1; uniform float uWipe, uMix;                      // this place, the next, and how far the next has spread
uniform float uP[10];                                                 // how grown: rim, sea fronds, ferns, trunks, branch, acacias, grass, dinosaur, room, shore plants
uniform vec3 uDo; uniform vec4 uDa[20], uDb[20];

uint H(uvec3 q){ q = q * 1664525u + 1013904223u; q.x += q.y*q.z; q.y += q.z*q.x; q.z += q.x*q.y; q ^= q >> 16u; q.x += q.y*q.z; q.y += q.z*q.x; q.z += q.x*q.y; return q.x ^ q.z; }
float h1(vec3 p){ return float(H(uvec3(ivec3(floor(p)) + 32768)) >> 8u) / 16777216.; }
vec2 h2(vec2 p){ uint a = H(uvec3(ivec3(floor(vec3(p, 3.)))+32768)); return vec2(float(a & 65535u), float(a >> 16u)) / 65536.; }
float vn(vec3 p){ vec3 i = floor(p), f = p - i; f = f*f*(3.-2.*f); vec2 e = vec2(0,1);
  return mix(mix(mix(h1(i), h1(i+e.yxx), f.x), mix(h1(i+e.xyx), h1(i+e.yyx), f.x), f.y), mix(mix(h1(i+e.xxy), h1(i+e.yxy), f.x), mix(h1(i+e.xyy), h1(i+e.yyy), f.x), f.y), f.z); }
float vn2(vec2 p){ vec2 i = floor(p), f = p - i; f = f*f*(3.-2.*f); vec2 e = vec2(0,1); return mix(mix(h1(vec3(i,1.)), h1(vec3(i+e.yx,1.)), f.x), mix(h1(vec3(i+e.xy,1.)), h1(vec3(i+e.yy,1.)), f.x), f.y); }
float fb2(vec2 p){ return .5*vn2(p) + .3*vn2(p*2.1+7.) + .2*vn2(p*4.3+3.); }
float smin(float a, float b, float k){ float h = max(k-abs(a-b), 0.)/k; return min(a,b) - h*h*k*.25; }
float sat(float x){ return clamp(x, 0., 1.); }
mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c,-s,s,c); }

// ------------------------------------------------ the body
float bone(int i, vec3 p, out float h){ vec3 q = p - uA[i].xyz; q += uN[i].xyz * dot(q, uN[i].xyz) * uN[i].w; vec3 ba = uB[i].xyz; ba += uN[i].xyz * dot(ba, uN[i].xyz) * uN[i].w;
  h = clamp(dot(q, ba) * uQ[i].x, 0., 1.); return (length(q - ba*h) - mix(uA[i].w, uB[i].w, h)) * uQ[i].z; }
float body(vec3 p){ float d = 9., h; for(int j=0;j<uNL;j++){ int i = uL[j]; d = smin(d, bone(i, p, h), uQ[i].y); } return d; }
float shell(vec3 p){ float d = 9., h; for(int j=0;j<uNL;j++){ int i = uL[j]; d = smin(d, bone(i, p, h)-uC[i].w, uQ[i].y); } return d; }      // the tips of the fur
float bodyAll(vec3 p){ float d = 9., h; for(int i=0;i<N;i++) d = smin(d, bone(i, p, h), uQ[i].y); return d; }
float phone(vec3 p, out vec3 q){ p -= uPh[0].xyz; q = vec3(dot(p,uPh[1].xyz), dot(p,uPh[2].xyz), dot(p,uPh[3].xyz)); vec3 b = vec3(uPh[1].w,uPh[2].w,uPh[3].w); vec3 e = abs(q) - b*vec3(1.06,1.05,1.) + .02; return length(max(e,0.)) + min(max(e.x,max(e.y,e.z)),0.) - .02; }
float bodyShadow(vec3 p, vec3 l, float far){ vec3 o = uBS.xyz - p; float b = dot(o,l), c = dot(o,o)-b*b; if(b < -uBS.w || c > uBS.w*uBS.w*1.6) return 1.;
  float t = max(.03, b-uBS.w*1.2), r = 1.; for(int i=0;i<18;i++){ float d = bodyAll(p+l*t); r = min(r, .5+.5*d/(.10*t+.02)); t += clamp(d, .05, .4); if(r < .02 || t > b+uBS.w) break; } r = sat(r); return r*r*(3.-2.*r); }

// ------------------------------------------------ light in water
float caus(vec2 p){ float v = 0.; mat2 m = rot(.9); for(int i=0;i<3;i++){ p = m*p*1.25; vec2 q = p + vec2(sin(p.y*1.3+uT*1.1+float(i)), cos(p.x*1.2-uT*.9)); v += pow(1.-abs(vn2(q*1.4+float(i)*9.)*2.-1.), 5.); } return v*.62; }
vec2 alongSun(vec3 p){ return p.xz - uSun.xz/max(uSun.y,.25)*p.y; }

// ------------------------------------------------ far away
vec3 bokeh(vec2 q, float s, vec3 dark, vec3 lite, float amt){ vec3 c = mix(dark, lite, .25*fb2(q*s*.35)); for(int k=0;k<2;k++){ float z = s*(k==0?1.:.55); vec2 g = q*z + float(k)*17.; vec2 i = floor(g); 
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 j = i+vec2(x,y), r = h2(j+float(k)*31.); float d = length(g-j-.5-(r-.5)*.8), R = .28+.42*r.x; float a = smoothstep(R, R-.12, d)*(.65+.35*smoothstep(R*.5,R,d)); c = mix(c, mix(dark,lite,r.y*r.y*1.3), a*amt*(.25+.75*r.y)); } } return c; }
vec3 far(int w, vec3 d){ float y = d.y; vec2 q = vec2(atan(d.z, d.x), y*1.15);
  if(w==0) return mix(vec3(.60,.90,.82), vec3(1.05,1.20,1.06), sat(.5+y*1.2)) * (.94+.06*fb2(q*7.));
  if(w==1){ vec3 c = mix(vec3(.01,.13,.24), vec3(.10,.52,.62), sat(.32+y*1.1)); return c; }
  if(w==2){ vec3 c = mix(vec3(1.,.66,.40), vec3(.30,.50,.74), sat(y*1.8+.05)); float cl = fb2(vec2(q.x*3.+uT*.02, y*11.)); c = mix(c, vec3(1.,.80,.62), smoothstep(.45,.75,cl)*.55*sat(1.-y*1.4)); float hl = .055+.05*fb2(vec2(q.x*5.,1.)); return mix(c, vec3(.36,.38,.44), smoothstep(hl+.008,hl-.008,y)*.8); }
  if(w==3){ vec3 c = bokeh(q+3., 5., vec3(.03,.10,.05), vec3(.62,.78,.36), .8); return mix(c, vec3(.82,.92,.66), .55*exp(-pow((y-.12)*3.,2.))); }
  if(w==4){ vec3 c = mix(vec3(.05,.11,.22), vec3(.012,.03,.09), sat(y*1.6)); vec2 g = q*34.; vec2 r = h2(g); float st = smoothstep(.13,.0,length(fract(g)-.5-(r-.5)*.7))*step(.80,r.x)*r.y; c += st*vec3(.8,.9,1.)*smoothstep(.1,.35,y); 
    vec3 M = normalize(vec3(-.80,.34,-.50)); float m = length(d-M); c += vec3(.55,.68,.95)*(.20*exp(-m*5.)) ; c = mix(c, vec3(1.0,1.0,.94)*(.84+.24*fb2((d-M).xy*22.)), smoothstep(.092,.086,m)); float hl = .10+.16*fb2(vec2(q.x*7.,2.)); return mix(c, vec3(.016,.045,.07), smoothstep(hl+.02,hl-.02,y)); }
  if(w==5){ vec3 c = bokeh(q, 6., vec3(.05,.19,.06), vec3(.86,.95,.44), .95); return mix(c, vec3(.93,.98,.80), .5*smoothstep(.15,.7,y)); }
  if(w==6){ vec3 c = bokeh(q+5., 5., vec3(.09,.16,.06), vec3(.92,.84,.42), .8); return mix(c, vec3(.98,.92,.70), .5*exp(-pow((y-.18)*2.6,2.))); }
  if(w==7){ vec3 c = mix(vec3(1.25,.62,.24), vec3(.34,.30,.46), sat(y*1.9)); vec3 M = normalize(vec3(-.70,.115,-.70)); float m = length(d-M); c += vec3(.95,.46,.14)*exp(-m*4.2); float cl = fb2(vec2(q.x*2.4, y*8.+4.)); c = mix(c, vec3(1.15,.66,.42), smoothstep(.48,.78,cl)*.45); c = mix(c, vec3(1.9,1.45,.80), smoothstep(.112,.106,m));      // a low sun, straight behind whoever walks here
    float hl = .03+.05*exp(-pow((q.x+2.75)*2.6,2.))+.02*vn2(vec2(q.x*9.,2.)); return mix(c, vec3(.52,.27,.17), smoothstep(hl+.004,hl-.004,y)*.85); }
  return vec3(.92,.86,.78); }
vec3 sky(vec3 d){ float e = sat((uMix*1.5 - (d.y*.5+.35))*3.); if(uW0==uW1 || e <= 0.) return far(uW0, d); if(e >= 1.) return far(uW1, d); return mix(far(uW0,d), far(uW1,d), e); }

// ------------------------------------------------ the medium: fog, water, its surface
vec3 waveN(vec2 p){ vec2 e = vec2(.03,0); vec2 q = p+vec2(uScr,0); float a = fb2(q*1.6+uT*.5)+.4*vn2(q*5.-uT*.8), b = fb2((q+e.xy)*1.6+uT*.5)+.4*vn2((q+e.xy)*5.-uT*.8), c = fb2((q+e.yx)*1.6+uT*.5)+.4*vn2((q+e.yx)*5.-uT*.8);
  float r = length(p-uBS.xz); vec2 rp = normalize(p-uBS.xz+1e-4)*cos(r*9.-uT*8.)*.35*exp(-r*.8); return normalize(vec3((a-b)/.03*.10+rp.x*.3, 1., (a-c)/.03*.10+rp.y*.3)); }
vec3 waterCol(vec3 d){ return mix(vec3(.010,.17,.27), vec3(.16,.62,.66), sat(.30+d.y*1.3)); }
vec3 medium(vec3 ro, vec3 rd, float t, vec3 c){
  if(uWl < -3.) return mix(c, uFog, (1.-exp(-max(t-6.8,0.)*uFogD))*sat(1.2-rd.y));
  float y1 = ro.y+rd.y*1.3 - uWl - .035*sin(dot(rd,uX)*16.+uT*7.); float line = smoothstep(.030,.0,abs(y1));          // the water stands against the lens: its edge crosses the picture, it does not switch
  if(y1 < 0.){ float ts = rd.y > .001 ? max((uWl-ro.y)/rd.y, 1.3) : 1e3; 
    if(ts < t){ vec3 n = waveN((ro+rd*ts).xz); float cs = rd.y+n.x*.8+n.z*.5; vec3 s = sky(refract(rd,-n,1.2)+vec3(0,.001,0)); c = mix(waterCol(rd), mix(waterCol(rd)*1.5, s*1.2, smoothstep(.25,.75,cs)), exp(-ts*.13)); }
    float w = max(min(t, ts)-3.5, 0.), g = 0.; vec3 k = exp(-w*vec3(.10,.035,.032)*uFogD*12.); c = mix(waterCol(rd), c, k);
    for(int i=0;i<7;i++){ vec3 p = ro+rd*(1.+min(w,16.)*(float(i)+.5)/7.); g += pow(vn2(alongSun(p)*.75+vec2(uT*.10,0.)), 3.)*smoothstep(-1.,4.,p.y); } return c + vec3(.45,.85,.80)*g*.085*uSunC.g + vec3(.25,.30,.28)*line; }
  c = mix(c, c*.55+vec3(.18,.24,.24), line); float ts = rd.y < -.001 ? max((ro.y-uWl)/-rd.y, 1.3) : 1e3; if(ts < t){ vec3 n = waveN((ro+rd*ts).xz); c = mix(vec3(.05,.16,.17), c, exp(-(t-ts)*vec3(1.6,.9,.8))); vec3 r = reflect(rd,n); r.y = abs(r.y); float f = .04+.96*pow(1.-max(dot(-rd,n),0.),5.); c = mix(c, sky(r), sat(f*1.25)); c += uSunC*pow(max(dot(r,uSun),0.),180.)*2.; float sh = smoothstep(.10,.0,t-ts); c = mix(c, vec3(.95,.97,.95), sh*.45*smoothstep(.35,.6,fb2((ro+rd*ts).xz*7.+vec2(uScr*7.,uT)))); t = ts; }
  return mix(c, uFog, (1.-exp(-max(t-6.8,0.)*uFogD))*sat(1.2-rd.y)); }

// ================================================================ the body, close
#ifdef BODY
vec3 nrm(vec3 p){ vec2 e = vec2(.004,-.004); return normalize(vec3(0,1e-5,0)+e.xyy*shell(p+e.xyy)+e.yyx*shell(p+e.yyx)+e.yxy*shell(p+e.yxy)+e.xxx*shell(p+e.xxx)); }
void look(vec3 p, out vec4 col, out vec4 mat, out float belly, out vec3 dir, out vec3 loc){ float m = 9., h, d[N]; for(int j=0;j<uNL;j++){ int i = uL[j]; d[j] = bone(i,p,h); if(d[j] > 0.) d[j] /= max(uQ[i].z,.05); m = min(m,d[j]); }      // a flat bone's field runs slow: its colour must not reach further
  float s = 0., best = 9.; col = vec4(0); mat = vec4(0); belly = 0.; dir = vec3(0); for(int j=0;j<uNL;j++){ int i = uL[j]; float w = exp(-(d[j]-m)*mix(26.,150.,uM[i].x)); s += w; col += uC[i]*w; mat += uM[i]*w; belly += uQ[i].w*w; dir += uB[i].xyz*sqrt(uQ[i].x)*w; } col /= s; mat /= s; belly /= s; dir = normalize(dir+1e-4);
  loc = p; }
vec4 bones2(vec3 p){ float a = 9., b = 9.; int ia = 0, ib = 0; float h; for(int j=0;j<uNL;j++){ int i = uL[j]; float d = bone(i,p,h); if(d < a){ b = a; ib = ia; a = d; ia = i; } else if(d < b){ b = d; ib = i; } } return vec4(float(ia), float(ib), sat(.5-.5*(b-a)/.10), a); }
vec3 local(int i, vec3 p){ vec3 u = uB[i].xyz*sqrt(uQ[i].x), n = uN[i].xyz; n = normalize(n-u*dot(n,u)+vec3(1e-4,2e-4,0)); vec3 q = p-uA[i].xyz; return vec3(dot(q,u), dot(q,n), dot(q,cross(u,n))) + float(i)*3.7; }
float skinNoise(vec4 bb, vec3 p, vec3 f){ float a = vn(local(int(bb.x),p)*f); return bb.z < .02 ? a : mix(a, vn(local(int(bb.y),p)*f), bb.z); }
void main(){
  vec2 s = uRect.xy + uv*uRect.zw; vec3 rd = normalize(uZ + (uX*s.x + uY*s.y)*uF); float px = uF*2./1920.*1.1; oC = vec4(0); oD = vec4(0);
  vec3 o = uBS.xyz-uRo; float b = dot(o,rd), c2 = dot(o,o)-b*b; float R = uBS.w+.1; float t = max(.02, b-sqrt(max(R*R-c2,0.))), tm = b+sqrt(max(R*R-c2,0.)); vec3 q;
  float fl = 0.; for(int j=0;j<uNL;j++) fl = max(fl, uC[uL[j]].w);
  bool ph = uPh[0].w > .5; if((c2 > R*R || uNL==0) && !ph) return; if(c2 > R*R || uNL==0){ t = .02; tm = 0.; }
  float cov = 0., tc = -1.; int id = 0; float best = 9.; float t0 = t;
  if(uNL > 0) for(int i=0;i<110;i++){ float d = shell(uRo+rd*t); float r = d/(t*px); if(r < best){ best = r; tc = t; } if(d < .0012*t*.25) { best = -1.; break; } t += d*.86; if(t > tm) break; }
  float tb = best < 1. ? tc : 1e3; cov = sat(.5-best*.5+.0); if(best < 0.) cov = 1.; else cov = sat(1.-best);
  for(int k=0;k<2;k++){ vec4 E = uE[k]; if(E.w < .004) continue; vec3 oc = uRo-E.xyz; float B = dot(oc,rd), C = dot(oc,oc)-E.w*E.w, D = B*B-C; if(D > 0.){ float te = -B-sqrt(D); if(te < tb+.004){ tb = te; cov = 1.; id = 1+k; } } }
  if(ph){ float tt = .02, d = 9.; for(int i=0;i<90;i++){ d = phone(uRo+rd*tt, q); if(d < .0004*tt || tt > tb || tt > 14.) break; tt += d; } if(d < .001*tt && tt < tb){ tb = tt; id = 3; cov = 1.; } }
  if(cov <= 0.) return; vec3 p = uRo+rd*tb, n, col; float scr = 0.;
  if(id == 3){ phone(p, q); vec2 e = q.xy/vec2(uPh[1].w,uPh[2].w); n = abs(q.z) > uPh[3].w*.9 ? uPh[3].xyz*sign(q.z) : normalize(uPh[1].xyz*q.x*2.+uPh[2].xyz*q.y); col = vec3(.03)+.10*uSky*max(n.y,0.)+pow(max(dot(reflect(rd,n),uSun),0.),20.)*.3; if(q.z > 0. && max(abs(e.x),abs(e.y)) < 1.) scr = 1.; oC = vec4(medium(uRo,rd,tb,col),1.); oD = vec4(tb, scr, 0, 1); return; }
  if(id > 0){ vec4 E = uE[id-1]; n = (p-E.xyz)/E.w; float a = acos(clamp(dot(n,uGaze),-1.,1.)); vec3 up = uHu; float lid = dot(n,up); 
    col = mix(uIris*(.55+.9*sat(-dot(n,uSun)*.5+.6)), vec3(.012), smoothstep(uPup+.05,uPup,a)); col = mix(col, vec3(.86,.83,.78), smoothstep(uPup*1.9,uPup*1.9+.10,a)*uHs); col = mix(col, uIris*.18, smoothstep(.12,.0,abs(a-uPup*1.9))*.7*uHs);
    float li = .35+.65*max(dot(n,uSun),0.); col *= li*uSunC*.55+uSky*.6; float lidy = mix(1.1,-.9,uLid); vec3 r = reflect(rd,n); if(lid > lidy || lid < -mix(1.1,.75,sat(uLid*3.))){ vec4 cc, mm; float bl; vec3 dd, ll; look(E.xyz+uHu*E.w*1.05, cc, mm, bl, dd, ll); col = cc.rgb*.8*(max(dot(n,uSun),0.)*uSunC+uSky*.7); } else { col += pow(max(dot(r,normalize(uSun+vec3(.2,.4,.3))),0.),50.)*1.6*(uSunC*.4+.5); col += pow(1.-max(dot(-rd,n),0.),4.)*uSky*.4; }
    oC = vec4(medium(uRo,rd,tb,col),1.); oD = vec4(tb,0,0,1); return; }
  n = nrm(p); vec4 cf, mt; float belly; vec3 dir, loc;
  if(uGlass > .5){                                                     // a living cell under the lens: membrane, grains, its loop of DNA (or, later, a nucleus in every cell)
    float tt = tb, thick = 0., gr = 0., nu = 0., st = .075; vec3 c0 = uHp; for(int i=0;i<30;i++){ tt += st; vec3 x = uRo+rd*tt; float d = body(x); if(d > .0 && i > 2 && thick > .3) break; if(d < 0.){ thick += st; float g = vn(x*17.+vec3(0,uT*.5,0)); gr += smoothstep(.70,.86,g)*sat(-d*9.)*st; 
        vec3 y = (x-c0)*vec3(1.25,2.2,2.2); float a = atan(y.y,y.x); float rr = .52+.13*sin(a*5.+uT*.6)+.08*sin(a*11.-uT*.4); float th = min(length(vec2(length(y.xy)-rr, y.z-.18*sin(a*7.+uT))), length(vec2(length(y.xy)-rr*.55, y.z+.15*sin(a*4.))))-.055; float bl = 9.; for(int j=0;j<uNL;j++){ int k = uL[j]; bl = min(bl, length(x-uA[k].xyz-uB[k].xyz*.5)-uA[k].w*.38); }
        nu += mix(smoothstep(.05,-.03,th), smoothstep(.03,-.02,bl), uNuc)*st; } }
    float fr = pow(1.-sat(dot(-rd,n)),2.2); look(p, cf, mt, belly, dir, loc); vec3 bg = medium(uRo,rd,30.,sky(refract(rd,n,.96))); vec3 tint = cf.rgb; vec3 abso = exp(-thick*(1.-tint)*1.15); col = bg*abso; col = mix(col, tint*vec3(.55,.75,.70), sat(gr*1.7)); col = mix(col, mix(vec3(.10,.30,.52), vec3(.42,.12,.34), uNuc), sat(nu*5.5)*.85);
    col *= 1.-.62*smoothstep(.45,1.,fr); col += vec3(.85,1.,.92)*smoothstep(.25,.55,fr)*smoothstep(.85,.6,fr)*.42; col += pow(max(dot(reflect(rd,n),normalize(vec3(-.3,.8,.6))),0.),60.)*1.1*vec3(1); oC = vec4(col, 1.)*cov; oD = vec4(tb,0,0,1); return; }
  float a2 = 1.; float shade = 1.; vec4 bb = bones2(p); look(p, cf, mt, belly, dir, loc); float fur = max(cf.w, body(p));
  if(fur > .006){                                                      // fur: strands combed back, marched through their own length
    vec3 cb = normalize(dir - n*dot(dir,n) + 1e-4); float acc = 0., dn = max(abs(dot(rd,n)), .18), ds = fur*1.25/12./dn; vec3 x = p; float hit = 0., dep = 0.; float nz = 0.;
    for(int i=0;i<14;i++){ float d = body(x); float e = sat(d/fur); vec3 r = x - n*d - cb*d*1.9; vec3 l0 = local(int(bb.x), r); float w = vn(l0*vec3(15.,64.,64.))*.62+vn(l0*vec3(7.,26.,26.))*.48; if(bb.z > .02){ vec3 l1 = local(int(bb.y), r); w = mix(w, vn(l1*vec3(15.,64.,64.))*.62+vn(l1*vec3(7.,26.,26.))*.48, bb.z); } float k = smoothstep(0.,.16, .12+w*1.05-e); if(k > .02 && hit < .01){ hit = 1.; dep = e; nz = w; p = x; } acc += (1.-acc)*k*.75; if(d < .001 || acc > .96){ acc = 1.; break; } x += rd*ds; }
    cov *= mix(acc, 1., step(1.,acc)); if(hit < .5) { cov *= .0; } shade = mix(.42,1.12,sat(dep*.9+.25))*(.80+.42*nz); n = normalize(n + cb*(nz-.5)*.9 + .25*cb); }
  if(cov < .01) return;
  // the pattern of the skin
  vec3 alb = cf.rgb; float dn = dot(n, vec3(0,-1,0)); alb = mix(alb, alb*.45+vec3(.52,.49,.42), smoothstep(-.15,.75,dn)*belly);
  vec3 l0 = local(int(bb.x),p); float mo = skinNoise(bb,p,vec3(5.)), fi = skinNoise(bb,p,vec3(28.)); alb *= 1.-uSpot*(1.-mt.x)*smoothstep(.50,.62,mo)*.62; alb *= .90+.2*fi;
  float sx = p.x-uHp.x; if(uStripe > .01){ float zz = abs(p.y-uHp.y)*1.0; alb *= 1.-uStripe*.45*smoothstep(.2,.9,sin((sx-zz*.8)*21.))*smoothstep(-.45,-.8,sx); }
  if(uGill > .01) for(int g=0;g<5;g++){ vec3 x = p-(uHp+uHf*(-.30-.14*float(g))+vec3(0,-.10,0)); alb *= 1.-uGill*.6*smoothstep(.05,.03,length(x.xy*vec2(1.35,.62))); }
  if(uScale > .01){ vec2 sc = vec2(l0.x*22., atan(l0.y-float(int(bb.x))*3.7,l0.z-float(int(bb.x))*3.7)*9.); sc.x += .5*mod(floor(sc.y),2.); vec2 g = fract(sc)-.5; float e = smoothstep(.30,.55,length(g*vec2(1.,.9))); alb *= 1.-.32*uScale*e; n = normalize(n+(uB[int(bb.x)].xyz*sqrt(uQ[int(bb.x)].x))*g.x*.55*uScale); }
  float clo = mt.x; if(clo > .05){ float wv = vn(l0*vec3(8.,3.,3.)); vec3 x = p*2.2; float f0 = vn(vec3(x.x,x.y*2.6,x.z)*1.7), f1 = vn(vec3(x.x,(x.y+.05)*2.6,x.z)*1.7); n = normalize(n + vec3(0,(f0-f1)*2.4,0)*clo + clo*.10*(vec3(vn(l0*70.),vn(l0*70.+9.),vn(l0*70.+19.))-.5)); alb *= mix(1., .86+.28*fi, clo); }
  else n = normalize(n + (vec3(vn(p*34.),vn(p*34.+9.),vn(p*34.+17.))-.5)*.22*(1.-uHs*.6)*step(fur,.006));
  if(uMouth > .001){ vec3 x = p-uHp; float f = dot(x,uHf), u = dot(x,uHu); float ml = exp(-pow((u+uMouth+.05*f)/.011,2.))*smoothstep(.10,.2,f+.02); float si = abs(dot(x,cross(uHf,uHu))); ml *= uScale > .5 ? 1. : smoothstep(uMouth*.46,uMouth*.36,si)*step(0.,f); alb *= 1.-.65*ml*step(clo,.3)*step(fur,.05); }
  float ao = 1.; { float s0 = 0., w = 1.; for(int i=1;i<=4;i++){ float h = .06*float(i)*float(i)*.6+.02; s0 += (h-min(shell(p+n*h),h))*w; w *= .62; } ao = sat(1.-1.5*s0); ao = mix(ao,1.,.12); }
  float gy = uP[4] > .5 ? .0 : uGy; ao *= mix(.55,1.,smoothstep(0.,.55,p.y-gy)*.6+.4);
  float nl = dot(n,uSun), wr = mix(.22,.42,sat(fur*9.)); float sh = nl > -wr ? bodyShadow(p+n*(.03+fur*.8), uSun, 3.) : 0.; float df = sat((nl+wr)/(1.+wr)); vec3 lit = uSunC*df*mix(vec3(sh), vec3(1.,.55,.42)*sqrt(sh)+0., .30*(1.-clo)*step(fur,.02)*0.+0.);
  lit = uSunC*df*(sh + (1.-clo)*step(fur,.02)*vec3(.16,.05,.03)*(1.-sh)); lit += ao*mix(uGnd, uSky, .5+.5*n.y); 
  if(p.y < uWl) lit += uSunC*caus(alongSun(p)*1.5)*.55*sat(n.y+.3); if(uPh[0].w > .5){ vec3 v = uPh[0].xyz-p; float r2 = dot(v,v); lit += vec3(.50,.85,.88)*.075/(r2+.05)*sat(dot(n,normalize(v)))*sat(dot(normalize(-v),uPh[3].xyz)); }
  col = alb*lit*shade; vec3 r = reflect(rd,n), hv = normalize(uSun-rd); float fre = pow(1.-sat(dot(-rd,n)),4.); float wet = uWet*(1.-clo)*step(fur,.02); vec3 sk = sky(normalize(r+vec3(0,.15,0)));
  col += wet*(sk*(.05+.55*fre)*ao + uSunC*pow(sat(dot(n,hv)),70.)*.75*sh); col += (1.-wet)*uSunC*sh*pow(sat(dot(n,hv)),14.)*.10*(1.-clo*.8); col += fre*(uSky*.35+uSunC*.16)*ao*(1.-wet)*(1.-.75*clo);
  col += alb*mt.w;
  oC = vec4(medium(uRo,rd,tb,col),1.)*cov; oD = vec4(tb,0,0,1); }
#endif

// ================================================================ the places
#ifdef WORLD
float gh(vec2 p){ vec2 q = p+vec2(uScr,0); float r = length(p); int w = r < uWipe ? uW1 : uW0; float a = 0.; if(w==0 || w==8 || w==5) return 0.; a = (fb2(q*.55)-.5)*.9*smoothstep(1.2,4.5,abs(p.y)+max(0.,abs(p.x)-2.5)*.5); if(w==1) a += .035*sin(q.x*7.+2.*vn2(q*1.2)+q.y*2.); a += .05*(fb2(q*4.)-.5); if(w==2) a += -.10*p.x*0. + .16*smoothstep(1.,-6.,p.y); return a; }
float box(vec3 p, vec3 b, float r){ vec3 q = abs(p)-b+r; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r; }
float cap(vec3 p, vec3 a, vec3 b, float r0, float r1){ vec3 q = p-a, d = b-a; float h = sat(dot(q,d)/dot(d,d)); return length(q-d*h)-mix(r0,r1,h); }
float clearing(vec2 c){ vec2 cam = uRo.xz; float h = clamp(dot(c,cam)/dot(cam,cam),0.,1.6); return smoothstep(1.3,2.3,length(c-cam*h)); }
float gm;                                                              // what was hit
void U(inout float d, float e, float m){ if(e < d){ d = e; gm = m; } }
float spray(vec3 p, float n, float len, float arch, float wid, float sd){ float r = length(p.xz), a = atan(p.z,p.x)+sd; float s = 6.2832/n; float k = floor(a/s+.5); a -= k*s; float L = len*(.75+.4*h1(vec3(k,sd*7.,2.))); vec2 q = vec2(cos(a),sin(a))*r; float u = sat(q.x/L); float y = arch*(sin(u*2.2)*.9-u*u*.45)*L; float w = wid*L*(.12+sin(u*3.1416)*.9)*(.72+.28*sin(q.x*46./len)); vec3 e = vec3(max(q.x-L,0.), (p.y-y)*.62, max(abs(q.y)-w,0.)); return length(e)*.62-.008; }
float world(vec3 p){ gm = 0.; float y0 = uGy; float d = (p.y-y0-gh(p.xz))*.85; if(p.y > 6.5 && uP[7] < .01 && uP[3] < .01) return max(d*.7, .4);
  float r = length(p.xz);
  if(uP[0] > .001){ float R = 2.7/uP[0]; vec2 q = vec2(r-R, p.y-.16/uP[0]); float e = length(max(abs(q)-vec2(.03,.20)/uP[0],0.))-.03; U(d, e*.8, 1.); }
  vec2 w = p.xz+vec2(uScr,0);
  for(int kind=1;kind<=5;kind++){ int pi = kind==1?1:kind==2?2:kind==3?3:kind==4?5:9; float g = uP[pi]; if(g < .01) continue; float S = kind==3 ? 3.4 : kind==4 ? 9. : kind==1 ? 1.9 : 2.0; if(p.y-y0 > (kind==1?2.3:kind==2?1.8:kind==5?1.5:99.)){ continue; }
    vec2 ww = w+float(kind)*13.7; vec2 i = floor(ww/S), hh = h2(i+float(kind)*51.); vec2 c = (i+.5+(hh-.5)*.42)*S; vec2 cw = c-float(kind)*13.7-vec2(uScr,0); vec3 q = p-vec3(cw.x, y0+gh(cw), cw.y); vec2 bd = S*.5-abs(ww-(i+.5)*S); float edge = min(bd.x,bd.y)+.06; float keep = clearing(cw)*smoothstep(kind==4?5.5:kind==3?2.5:1.05, kind==4?7.:kind==3?3.6:1.5, length(cw)); float gg = sat(g*1.35-.35*hh.x*0.-.02*length(cw)*(1.-g))*keep; if(gg < .03 || (kind==4 && hh.y < .35)){ d = min(d, max(edge,.12)); continue; }
    q /= gg; float e = 9.;
    if(kind==1){ q.x += .10*sin(uT*1.6+q.y*2.+hh.x*6.)*q.y; float a = hh.x*6.; q.xz = rot(a)*q.xz; float ht = 1.0+1.2*hh.y; float u = sat(q.y/ht); float rib = abs(fract(q.y*7.-abs(q.x)*5.)-.5); e = length(vec3(max(abs(q.x)-.30*sin(u*2.9+.12)*(.8+.4*rib),0.), max(q.y-ht,0.), q.z+.10*sin(q.y*2.)))*.6-.035; e = min(e, cap(q,vec3(0),vec3(0,ht*.9,0),.035,.02)); }
    if(kind==2){ e = min(spray(q,7.,1.15,.75,.16,hh.x*6.), spray(q-vec3(0,.05,0),5.,.8,1.5,.18,hh.y*6.)); }
    if(kind==3){ float R = .26+.24*hh.x; float a = atan(q.z,q.x); float flare = .35*exp(-q.y*2.2); e = (length(q.xz+.12*sin(q.y*.35+hh.y*6.))-R-flare*(.6+.4*sin(a*5.+hh.x*9.)) - .035*sin(a*12.+q.y*4.)*sin(-a*12.+q.y*4.) )*.7; }
    if(kind==4){ float ht = 3.2+1.2*hh.x; e = cap(q,vec3(0),vec3(.35,ht*.62,0),.16,.10); e = min(e, cap(q,vec3(.35,ht*.6,0),vec3(1.4,ht*.95,.3),.10,.05)); e = min(e, cap(q,vec3(.35,ht*.6,0),vec3(-1.0,ht*.95,-.3),.10,.05)); vec3 z = (q-vec3(.2,ht,0))/vec3(2.3,.36,1.9); float cn = (length(z)-1.)*.36+.16*(vn(q*3.2)-.5)*2.; if(cn < e){ e = cn; if(e*gg < d && e*gg < max(edge,.12)) { d = e*gg*.7; gm = 8.; } } }
    if(kind==5){ float a = atan(q.z,q.x); vec2 z = vec2(length(q.xz),q.y); float s = floor(a/1.047+.5)*1.047; z = vec2(dot(q.xz,vec2(cos(s),sin(s))), length(q.xz-vec2(cos(s),sin(s))*dot(q.xz,vec2(cos(s),sin(s))))); float ht = .5+.7*hh.y; float lx = .05+.16*q.y*q.y/ht; e = length(vec3(z.x-lx-.03, z.y, max(q.y-ht,0.)))*.7-.022*(1.2-sat(q.y/ht)); }
    U(d, min(e*gg, max(edge,.12)), e*gg < max(edge,.12) ? float(1+kind) : gm); }
  if(uP[4] > .01){ float g = uP[4]; vec3 q = p-vec3(0,-.37-(1.-g)*4.,0); q.y += .05*sin((q.x+uScr)*.9)-.0; float a = atan(q.z,q.y); float R = .36+.05*vn2(vec2(q.x+uScr,a)*2.)+.025*vn2(vec2((q.x+uScr)*3.,a*9.)); U(d, (length(q.yz)-R)*.8, 9.);
    vec3 z = p; z.x += uScr; for(int s=0;s<1;s++){ float S = 2.6; float i = floor(z.x/S+.5*float(s)); vec3 f = vec3(z.x-(i+.5-.5*float(s))*S, p.y+.45+(1.-g)*4., p.z+1.9); float hx = h1(vec3(i,s,4.)); f.y -= (hx-.35)*1.6; float bx = S*.5-abs(f.x)+.08; float e = spray(f/(1.2+hx*.5),9.,.95,.55,.24,hx*6.)*(1.2+hx*.5); if(s==1) e = max(e, 0.); U(d, min(e,max(bx,.1)), e < bx ? 10. : gm); } }
  if(uP[6] > .01){ float hgt = .62*uP[6]*mix(.12,1.,clearing(p.xz)*smoothstep(.55,1.7,length(p.xz))); float yy = p.y-y0-gh(p.xz); if(yy < hgt+.3){ vec2 g = w*vec2(15.,15.); g += .5*sin(uT*1.7+w.x*.9)*yy*6.; float b = vn2(g)*.62+vn2(g*2.3+5.)*.42; float e = (yy - hgt*b*1.15)*.30; U(d, e, 11.); } }
  if(uP[7] > .01){ vec3 q = p-uDo; if(length(q) > 6.5) d = min(d, length(q)-5.8); else { float e = 9.; for(int i=0;i<20;i++) e = smin(e, cap(p,uDa[i].xyz,uDb[i].xyz,uDa[i].w,uDb[i].w), .45); U(d, e*.9, 12.); } }
  if(uP[8] > .01){ float g = uP[8], up = (1.-g)*7.; float X = -3.1, Z = -3.3; vec3 q = p; q.y += up; float e = min(p.x-X, p.z-Z); float wa = max(e, q.y-6.); vec3 wi = p-vec3(-.4,2.75-up,Z); float hole = box(wi, vec3(.95,1.15,.5), .02); wa = max(wa,-hole); U(d, wa, 13.); float fr = max(box(wi-vec3(0,0,.03),vec3(1.05,1.25,.07),.02), -box(wi,vec3(.93,1.13,.5),.01)); fr = min(fr, box(wi,vec3(.03,1.2,.04),.01)); fr = min(fr, box(wi,vec3(1.,.03,.04),.01)); U(d, fr, 14.);
    U(d, box(q-vec3(-1.95,.42,-1.2),vec3(1.0,.22,1.9),.05), 15.); float fl = .05*vn(q*3.)+.03*vn(q*7.); U(d, box(q-vec3(-1.9,.72,-.9),vec3(1.05,.20,1.7),.18)-fl, 16.); U(d, box(q-vec3(-2.0,.95,-2.55),vec3(.72,.17,.36),.16)-fl*.6, 17.);
    U(d, box(q-vec3(1.15,.48,-2.85),vec3(.42,.48,.36),.03), 15.); U(d, cap(q,vec3(1.15,.96,-2.85),vec3(1.15,1.35,-2.85),.05,.03), 14.); vec3 l = q-vec3(1.15,1.62,-2.85); U(d, max(abs(l.y)-.25, length(l.xz)-.34+.28*l.y)*.8, 18.); U(d, max(length(q.xz-vec2(.1,.1))-1.75, abs(q.y)-.025), 19.);
    vec3 po = q-vec3(X,2.7,.4); U(d, box(po,vec3(.04,.85,.62),.01), 20.); vec3 sh = q-vec3(1.55,.10,-1.3); U(d, box(sh,vec3(.28,.10,.12),.09), 21.); }
  return d; }
vec3 nrmW(vec3 p, float t){ float e = .0015*t+.002; vec2 k = vec2(e,-e); return normalize(vec3(0,1e-5,0)+k.xyy*world(p+k.xyy)+k.yyx*world(p+k.yyx)+k.yxy*world(p+k.yxy)+k.xxx*world(p+k.xxx)); }
vec3 ground(int w, vec2 q, vec2 p, out float wet){ wet = 0.; float a = fb2(q*2.2), b = fb2(q*9.), c = vn2(q*42.); 
  if(w==0){ float g = smoothstep(.02,.0,min(abs(fract(q.x*.5)-.5),abs(fract(q.y*.5)-.5))*2.); return vec3(.74,.86,.80)-.10*g; }
  if(w==1) return mix(vec3(.62,.54,.38),vec3(.84,.76,.56),b)*(.75+.35*c)*(.8+.3*a);
  if(w==2){ wet = .75; return mix(vec3(.17,.12,.075),vec3(.36,.26,.16),b)*(.7+.5*a)*(.8+.3*c); }
  if(w==3){ wet = .25; vec3 l = mix(vec3(.16,.11,.05),vec3(.38,.26,.11),b); return mix(l, vec3(.16,.30,.08), smoothstep(.45,.65,a))*(.6+.6*c); }
  if(w==4){ wet = .30; vec3 l = mix(vec3(.13,.11,.07),vec3(.28,.22,.13),b); return mix(l, vec3(.12,.22,.10), smoothstep(.45,.65,a))*(.6+.6*c); }
  if(w==5) return vec3(.10,.20,.06)*(.6+.9*a);
  if(w==6){ vec3 l = mix(vec3(.26,.18,.09),vec3(.48,.35,.18),b); return mix(l, vec3(.30,.36,.10), smoothstep(.42,.62,a))*(.6+.6*c); }
  if(w==7) return mix(vec3(.50,.32,.15),vec3(.78,.56,.28),b)*(.7+.5*c);
  float pl = floor(p.y*3.2); vec2 g = vec2(p.x*.55+h1(vec3(pl,2.,5.))*7., p.y*3.2); float gr = vn2(vec2(g.x*5.,g.y*22.)); vec3 wd = mix(vec3(.42,.24,.12),vec3(.62,.39,.21),gr)*(.82+.3*h1(vec3(floor(g.x),pl,1.))); float ln = min(fract(g.y),1.-fract(g.y)); wet = .35; return wd*(1.-.6*smoothstep(.03,.0,ln)); }
void main(){
  vec2 s = uv*2.-1.; s.x *= uR.x/uR.y; vec3 rd = normalize(uZ + (uX*s.x + uY*s.y)*uF); float t = .3, d = 1.; vec3 p; float tm = 34.; bool hit = false;
  for(int i=0;i<120;i++){ p = uRo+rd*t; d = world(p); if(d < .0012*t){ hit = true; break; } t += d; if(t > tm) break; }
  if(!hit){ vec3 c = sky(rd); oC = vec4(medium(uRo,rd,uWl > uRo.y+rd.y*1.3 ? 60. : 9.,c),1.); oD = vec4(60.,0,0,1); return; }
  float m = gm; vec3 n = nrmW(p,t); vec2 q = p.xz+vec2(uScr,0); vec3 alb = vec3(.5); float wet = 0., tr = 0., em = 0.; 
  if(m < .5){ float r = length(p.xz), e = uWipe+(fb2(p.xz*2.)-.5)*1.4; int w = r < e ? uW1 : uW0; alb = ground(w,q,p.xz,wet); if(w==5){ oC = vec4(sky(vec3(rd.x,abs(rd.y)*.6,rd.z))*mix(1.,.55,sat(-rd.y*2.)),1.); oD = vec4(40.,0,0,1); return; } if(uW0!=uW1) alb *= 1.+.0*smoothstep(.25,0.,abs(r-e)); if(w==0) em = .35; }
  else if(m < 1.5){ alb = vec3(.75,.92,.90); em = .30; wet = 1.; }
  else if(m < 2.5){ alb = mix(vec3(.55,.20,.30),vec3(.80,.52,.30),sat(p.y*.7))*(.6+.6*vn(p*6.)); tr = .5; }
  else if(m < 3.5){ alb = mix(vec3(.05,.17,.03),vec3(.26,.46,.10),sat((p.y-uGy)*1.3))*(.6+.6*vn(vec3(q*9.,p.y*9.).xzy)); tr = .8; }
  else if(m < 4.5){ vec3 z = vec3(q.x,p.y,q.y); float b = vn(z*vec3(9.,2.5,9.)); alb = mix(vec3(.13,.10,.07),vec3(.36,.29,.20),b); alb = mix(alb, vec3(.18,.30,.10), smoothstep(.5,.75,vn(z*1.7))*.6); }
  else if(m < 5.5){ alb = vec3(.26,.18,.11); }
  else if(m < 6.5){ alb = mix(vec3(.10,.24,.06),vec3(.34,.50,.16),sat(p.y*1.2)); tr = .5; }
  else if(m < 8.5) { alb = mix(vec3(.16,.22,.06),vec3(.44,.48,.16),vn(p*5.)); tr = .4; }
  else if(m < 9.5){ vec3 z = vec3(q.x,p.y,q.y); float b = vn(z*vec3(3.,17.,17.)); alb = mix(vec3(.17,.11,.07),vec3(.46,.34,.22),b); alb = mix(alb, vec3(.20,.36,.09), smoothstep(.45,.70,vn(z*2.4))*sat(n.y+.2)*.75); }
  else if(m < 10.5){ alb = mix(vec3(.10,.30,.05),vec3(.36,.58,.12),vn(p*4.)); tr = 1.; }
  else if(m < 11.5){ float y = sat((p.y-uGy)/.5); alb = mix(vec3(.30,.19,.07),vec3(.92,.72,.32),y)*(.8+.4*vn2(q*1.3)); tr = .5; n = normalize(mix(n,vec3(0,1,0),.65)); }
  else if(m < 12.5){ alb = mix(vec3(.20,.22,.20),vec3(.34,.35,.29),vn(p*1.6))*(.75+.4*vn(p*11.)); n = normalize(n+(vec3(vn(p*9.),vn(p*9.+5.),vn(p*9.+11.))-.5)*.4); }
  else if(m < 13.5){ alb = p.x-(-3.1) < .05 ? vec3(.30,.46,.50) : vec3(.36,.53,.56); if(p.y < .22) alb = vec3(.86); }
  else if(m < 14.5) alb = vec3(.90,.88,.84);
  else if(m < 15.5) alb = mix(vec3(.38,.22,.12),vec3(.55,.35,.20),vn(p*vec3(4.,30.,4.)));
  else if(m < 16.5){ vec2 z = p.xz*2.6; alb = mix(vec3(.90,.45,.32),vec3(.96,.84,.66), step(.5,fract(z.y))*.9); }
  else if(m < 17.5) alb = vec3(.94,.92,.88);
  else if(m < 18.5){ alb = vec3(1.,.82,.52); em = 1.1; }
  else if(m < 19.5){ float r = length(p.xz-vec2(.1,.1)); alb = mix(vec3(.86,.80,.70),vec3(.20,.30,.42), step(.5,fract(r*2.3)))*(.8+.4*vn(p*60.)); }
  else if(m < 20.5){ vec2 z = vec2(p.z-.4,p.y-2.7); alb = vec3(.96,.90,.78); if(abs(z.x) < .55 && abs(z.y) < .78){ alb = mix(vec3(.98,.55,.30),vec3(.22,.20,.45), sat(.5+z.y*.8)); alb = mix(alb, vec3(1.,.86,.50), smoothstep(.24,.23,length(z-vec2(0,.15)))); alb = mix(alb, vec3(.10,.14,.26), step(z.y,-.28+.10*sin(z.x*7.))); } }
  else alb = vec3(.86,.86,.88);
  float nl = dot(n,uSun); float sh = 1.; { float r = 1., tt = .06; for(int i=0;i<14;i++){ float e = world(p+n*.03+uSun*tt); r = min(r, e/(tt*.09)); tt += clamp(e,.10,1.2); if(r < .02 || tt > 9.) break; } sh = sat(r); }
  if(uP[8] > .5){ vec3 z = p+uSun*((-3.3-p.z)/uSun.z); }
  sh *= bodyShadow(p+n*.02, uSun, 5.); float ao = 1.; { float s0 = 0., w = 1.; for(int i=1;i<=4;i++){ float h = .10*float(i); s0 += (h-min(world(p+n*h),h))*w; w *= .7; } ao = sat(1.-1.1*s0); } { float bd = length(p-uBS.xyz) < uBS.w+1. ? bodyAll(p+n*.10) : 9.; ao *= mix(.35,1.,smoothstep(-.08,.45,bd)); }
  float back = tr*.55*sat(dot(rd,uSun)*.5+.6); vec3 lit = uSunC*sh*(sat(nl)+back*(.5+.5*abs(nl))) + ao*mix(uGnd,uSky,.5+.5*n.y); if(p.y < uWl) lit += uSunC*caus(alongSun(p)*1.1)*.75*sh*sat(n.y);
  if(uP[8] > .5){ vec3 v = vec3(1.15,1.62,-2.85)-p; lit += vec3(1.,.62,.28)*.28/(dot(v,v)+.25); }
  vec3 c = alb*lit; vec3 r = reflect(rd,n); if(p.y < uWl+.10+.10*fb2(q*3.)) { c *= .72; wet = max(wet,.9)*step(uWl,p.y); } float fr = pow(1.-sat(dot(-rd,n)),5.); c += wet*(sky(r)*(.03+.40*fr)*ao + uSunC*pow(sat(dot(r,uSun)),40.)*.30*sh); c = mix(c, alb*max(1.,uSky.g*1.2), em);
  if(uP[8] > .5 && p.z < -3.32) c = vec3(1.,.95,.82)*1.3;
  oC = vec4(medium(uRo,rd,t,c),1.); oD = vec4(t,0,0,1); }
#endif
