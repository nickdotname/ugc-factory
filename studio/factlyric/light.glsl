// ---- the marcher and the light, the same for every world: a key with a soft shadow, a sky, a rim, up to one lamp (the words), light through soft things
uniform vec3 uKey, uKeyC, uFillC, uRimC, uLampC; uniform vec4 uLamp; uniform float uFar, uFogK;
vec3 nor(vec3 p,float e){ vec2 k=vec2(1,-1); return normalize(k.xyy*map(p+k.xyy*e)+k.yyx*map(p+k.yyx*e)+k.yxy*map(p+k.yxy*e)+k.xxx*map(p+k.xxx*e)); }
float shade(vec3 p,vec3 l,float far,float k){ float r=1.,t=.06; for(int i=0;i<30;i++){ float h=map(p+l*t); r=min(r,k*h/t); t+=clamp(h,.05,.55); if(r<.01||t>far) break; } r=sat(r); return r*r*(3.-2.*r); }
float occ(vec3 p,vec3 n){ float o=0.,s=1.; for(int i=0;i<4;i++){ float h=.05+.22*float(i); o+=(h-map(p+n*h))*s; s*=.62; } return sat(1.-1.15*o); }
vec3 lit(vec3 p,vec3 rd,float id){
  gExact=true;                                                          // a bound's short distance is fine to walk by, but draws false half shadows
  vec3 n=nor(p,.004); Mat m; mat(p,n,id,rd,m); gRough=m.rough; if(m.glow.x+m.glow.y+m.glow.z>90.) return m.glow-90.;
  float ao=occ(p,n),nl=dot(n,uKey),sh=nl>-.35?shade(p+n*.03,uKey,9.,9.):0.; vec3 h=normalize(uKey-rd); float nv=sat(dot(n,-rd)),fr=.04+.96*pow(1.-nv,5.);
  vec3 wrap=pow(vec3(sat((nl+.35*m.sss)/(1.+.35*m.sss))),vec3(1.)+m.sss*vec3(-.25,.35,.6)); vec3 c=m.alb*uKeyC*wrap*mix(vec3(sh),pow(vec3(sh),vec3(.55,.9,1.)),m.sss);
  c+=m.alb*uFillC*(.55+.45*n.y)*mix(vec3(ao),pow(vec3(ao),vec3(.6,1.,1.15)),m.sss); c+=m.alb*uRimC*pow(1.-nv,2.5)*(.35+.65*sat(dot(n,normalize(vec3(-uKey.x,.3,-uKey.z)))))*ao;
  vec3 tl=uLamp.xyz-p; float ld=length(tl); tl/=ld; float la=uLamp.w/(1.+ld*ld*.09); c+=m.alb*uLampC*la*sat((dot(n,tl)+.3)/1.3)*ao;
  if(m.sss>0.){ float th=sat(map(p-n*.12+uKey*.38)/.38+.45); c+=m.inner*uKeyC*th*m.sss*.55*(.4+.6*sh); c+=m.inner*(uFillC*.5+uLampC*la*.35)*m.sss*.5; }
  float pw=mix(320.,14.,m.rough); c+=m.gloss*uKeyC*pow(sat(dot(n,h)),pw)*sh*mix(2.6,.35,m.rough); c+=m.gloss*uLampC*la*pow(sat(dot(n,normalize(tl-rd))),pw)*.8;
  c+=m.gloss*sky(reflect(rd,n))*mix(fr*1.6+.05,fr*.35+.012,m.rough)*mix(ao,1.,.3); gExact=false; return c+m.glow; }
vec3 after(vec3 c,vec3 o,vec3 rd,float t);
vec3 back(vec3 rd);
vec4 view(vec3 o,vec3 d){
  float t=.02,x=1.; int i=0; for(;i<STEPS;i++){ x=map(o+d*t); if(x<.0012*t*(1.+.0008*float(i*i))||t>uFar) break; t+=x*STRIDE; }
  if(t>uFar) return vec4(back(d),uFar); gWant=true; vec3 p=o+d*t; map(p); gWant=false; vec3 c=lit(p,d,gId); return vec4(mix(back(d),c,exp(-pow(t*uFogK,2.))),t); }
#ifndef OWN_MAIN
void main(){ vec3 o,d; ray(o,d); vec4 v=view(o,d);
  if(uWater>-90.&&d.y<-.01){ float t=(uWater-o.y)/d.y; for(int i=0;i<5;i++) t+=(sea(o.xz+d.xz*t)-o.y-d.y*t)/d.y*.8;
    if(t>0.&&t<v.a&&t<uFar){ vec3 p=o+d*t; float e=.03,s0=sea(p.xz); vec3 n=normalize(vec3(s0-sea(p.xz+vec2(e,0)),e,s0-sea(p.xz+vec2(0,e))));
      vec4 u=view(p,normalize(refract(d,n,.80))); float k=exp(-u.a*.42); vec3 c=mix(uSea*(uFillC+uKeyC*.35),u.rgb*mix(vec3(.55,.88,1.),vec3(1.),k),k); gRough=0.; vec3 r=reflect(d,n); r.y=abs(r.y); float f=.03+.97*pow(1.-sat(dot(n,-d)),5.);
      float foam=smoothstep(.16,.02,abs(map(p)))*.5; c=mix(c,sky(r)*.9,f)+uKeyC*pow(sat(dot(r,uKey)),240.)*1.6; c=mix(c,vec3(.9,.97,1.)*(uFillC*.9+uKeyC*.45),foam); v=vec4(mix(back(d),c,exp(-pow(t*uFogK,2.))),t); } }
  O=vec4(after(v.rgb,o,d,v.a),v.a); }
#endif
