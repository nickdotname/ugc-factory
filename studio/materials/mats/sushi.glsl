#define SHADOW
#define AO
//== WORLD
// the belt of a sushi bar: the ground is a bamboo mat, plates ride along both sides
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); if(p.y<.4&&abs(p.x)<1.9){ float f=(fract(w.z/.17)-.5)*.17; U(r,(length(vec2(f,p.y+.085))-.092)*.8,21.,70.); U(r,length(vec2(abs(abs(p.x)-.9)-.02,p.y-.012+.008*cos(w.z*36.96)))-.014,21.2,70.); } else U(r,abs(p.x)>1.9?p.y:max(p.y,.12),21.1,70.);
  float i=floor(w.z/2.6), f=w.z-(i+.5)*2.6, s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-3.0,p.y,f); float b=length(q-vec3(0,.7,0))-1.75; if(b>.3){ U(r,b,40.,71.); }
  else { U(r,min(cyl(q-vec3(0,.16,0),1.05,.03,.03),cyl(q-vec3(0,.07,0),.6,.07,.03)),40.+floor(k*4.)*.2,71.);
    if(k<.42){ U(r,cyl(q-vec3(0,.72,0),.70,.5,.07),41.,72.); }
    else if(k<.8){ vec3 h=q-vec3(0,.52,0); float rc=ell(h,vec3(.55,.36,.85)); U(r,rc,42.,72.); vec3 t=h-vec3(0,.30-.35*h.z*h.z*.5,0); U(r,box(t,vec3(.50,.11,.98),.10)*.8,43.+step(.6,k)*.2,72.); if(k>.6) U(r,max(abs(length(h.xy*vec2(.92,1.))-.47)-.02,abs(h.z)-.13),44.5,72.); }
    else { U(r,smin(ell(q-vec3(0,.4,0),vec3(.62,.6,.6)),length(q-vec3(.05,1.0,0))-.2,.35),45.,72.); U(r,ell(q-vec3(.5,.35,.6),vec3(.33,.24,.3)),46.,72.); } }
}
#define LOCAL(p,h) (h.y>=40.?vec3(p.x-sign(p.x)*3.0,p.y,p.z+uS-(floor((p.z+uS)/2.6)+.5)*2.6):p+vec3(0,0,uS))
//== LOOK
vec3 rice(vec3 L,float s,inout vec3 n,out float cr){ vec3 q=L*s; float k; q.x+=.6*sin(q.y*1.3); vec4 v=vorv(q*vec3(1.,.72,1.),k); cr=smoothstep(.0,.35,v.w); n=normalize(n+.75*normalize(-v.xyz+.001)*smoothstep(.75,.0,length(v.xyz)+.1)); return mix(hex(0xf6ead2),hex(0xffffff),k); }
void main(){ IR=ivec2(uR); vec2 px=gl_FragCoord.xy; if(maskHide(px/uR.y*1920.)) discard; G g=at(px); vec3 d=dir(px), v=-d, n=g.n, L=g.L; 
  // behind: a dark bar with paper lanterns out of focus
  vec3 bg; { vec2 q=vec2(atan(d.x,-d.z)*3.,d.y*3.4); bg=mix(hex(0x5c1f18),hex(0x1c0d12),sat(q.y*.42+.1)); for(int i=0;i<2;i++){ float sc=1.1+.5*float(i); vec2 e=q*sc+vec2(uT*(.25+.15*float(i)),float(i)*.35); vec2 c=vec2(floor(e.x)+.5,1.35+.5*h2(vec2(floor(e.x),float(i)))); vec2 z=(e-c)/vec2(.34,.44); float r=length(z); bg+=hex(0xff8a2a)*(smoothstep(1.08,.8,r)*(.55+.25*step(.5,fract(e.y*6.)))+.18*exp(-r*1.4)); } }
  if(g.id<.5){ oC=vec4(tone(bg),0); return; }
  float id=g.id, spec=.25, rough=.35, cr=1., wet=.0; vec3 b=paint(id,g.ex); vec3 P=uCo+d*g.t;
  bool skinD=id<1.7||id==9., skinN=id>=11.&&id<11.7||id==12.5;
  if(skinD||skinN){ // salmon, with its white lines
    float q=L.y*1.0+.35*abs(L.x)+.06*sin(L.x*9.)+.05*n3(L*7.); float s=abs(fract(q*(skinD?9.:9.))-.5); b=mix(skinD?hex(0xf98a5a):hex(0xffa98c),hex(0xffe2cd),smoothstep(.36,.47,s)*.85); wet=1.; rough=.2; }
  else if(id==2.){ // sweet eel glaze and sesame
    b=hex(0x4a1f0c)*(.8+.5*fb3(L*9.)); wet=1.4; rough=.14; float k; vec4 q=vorv(L*17.,k); if(k>.72&&length(q.xyz*vec3(1.,.55,1.))<.27){ b=hex(0xfbe3ae); wet=.3; n=normalize(n-q.xyz*.8); } }
  else if(id==12.||id==17.||id==27.||id==44.5){ // seaweed
    float f=fb3(L*vec3(26.,9.,26.)); b=mix(hex(0x0d1f16),hex(0x2c4a2f),f*f*1.3); rough=.42; wet=.55; n=bump(n,P,f,.02); }
  else if(id==4.){ float s=smoothstep(.40,.47,abs(fract(L.y*7.+L.x*3.)-.5)); b=mix(hex(0xb4591d),hex(0x4d1e0a),s)*(.8+.4*fb3(L*14.)); wet=1.; rough=.2; }                   // grilled eel
  else if(id==5.||id==42.){ b=rice(L,id==5.?19.:9.5,n,cr); wet=.35; rough=.3; }
  else if(id==6.){ float k; vec4 q=vorv(L*13.,k); cr=smoothstep(.0,.25,q.w); n=normalize(n-q.xyz*1.6); b=mix(hex(0xff6a14),hex(0xff9a2a),k); wet=1.8; rough=.1; }                      // roe
  else if(id==7.){ float s=smoothstep(.40,.49,abs(fract(L.y*5.+L.x*4.+.1*sin(L.z*9.))-.5)); b=mix(hex(0xb5162c),hex(0xe85a68),s); wet=1.; rough=.2; }                                         // tuna
  else if(id==8.||id==18.){ if(g.ex>.5||id==18.) b=rice(L,19.,n,cr); else { b=hex(0xf5522e); wet=1.; } }
  else if(id==14.||id==15.){ float f=fb3(L*vec3(5.,16.,5.)); b=mix(hex(0xd5e27a),hex(0x6d9a2c),sat(id==15.?1.:smoothstep(-.12,.34,L.y)+f*.3)); rough=.3; wet=.7; }                          // avocado
  else if(id==20.){ // the ball: rice with a belt of seaweed and a filling
    float w=abs(g.L.x); if(w>.30){ b=rice(L,8.,n,cr); float R=length(L.yz); if(w>.9){ b=R<.2?hex(0xffc62e):R<.33?hex(0xff7d3c):hex(0x7fae35); wet=1.; cr=1.; } } else { float f=fb3(L*vec3(16.,6.,6.)); b=mix(hex(0x0d1f16),hex(0x2a472d),f*f*1.3); rough=.4; wet=.6; } if(w>.30&&w<.33) cr=.3; }
  else if(id==22.) { if(g.ex>.6){ float s=smoothstep(.38,.48,abs(fract(L.x*2.2+L.y*3.+.08*sin(L.y*14.))-.5)); b=mix(hex(0xff5a2c),hex(0xffd9c0),s*.9); wet=1.2; rough=.16; } else { b=rice(L,20.,n,cr); } }
  else if(id==22.5){ b=rice(L,17.,n,cr); }
  else if(id==21.){ float k=floor(L.z/.17); b=mix(hex(0xd9b36a),hex(0xa9793a),fb(vec2(L.x*1.2+k*9.,k*3.))) ; float nd=smoothstep(.035,.01,abs(fract(L.x*.45+h2(vec2(k,3.)))-.5)); b*=1.-.4*nd; rough=.45; wet=.35; }
  else if(id==21.2) b=hex(0xf3ead6); else if(id==21.1){ float q=fb(vec2(L.x*7.,L.z*.7)); b=mix(hex(0x6e2f19),hex(0x9b4a24),q); wet=.9; rough=.22; }
  else if(id>=40.&&id<41.){ float k=floor(fract(id)*5.+.5); float R=length(L.xz); b=k<1.?hex(0x1f7fb8):k<2.?hex(0xe23b36):k<3.?hex(0xf5b52a):hex(0x2c9a72); if(R>.93) b=hex(0xfff6e2); if(abs(R-.80)<.03) b=hex(0xfff6e2); wet=1.6; rough=.12; }
  else if(id==41.){ float R=length(L.xz); if(L.y>1.17){ if(R<.62) b=rice(L,10.,n,cr); vec2 q=L.xz; if(R<.34){ float a=atan(q.y,q.x); b=a<-1.?hex(0xff6a3a):a<1.?hex(0x86b83a):hex(0xfbd24a); wet=1.; cr=1.; } if(R>.62) b=hex(0x14281b); } else { float f=fb3(L*vec3(9.,4.,9.)); b=mix(hex(0x0d1f16),hex(0x2c4a2f),f*f*1.3); wet=.6; rough=.4; } }
  else if(id>=43.&&id<44.){ float s=smoothstep(.38,.48,abs(fract(L.z*2.6+L.x*1.4+.1*sin(L.x*8.))-.5)); b=id<43.1?mix(hex(0xff7a3c),hex(0xffe0c8),s):mix(hex(0xc01d33),hex(0xef6a75),s*.8); wet=1.2; rough=.17; }
  else if(id==45.){ b=mix(hex(0x8fc13f),hex(0xb9dc6a),fb3(L*8.)); n=bump(n,P,fb3(L*9.),.06); wet=.25; } else if(id==46.){ b=mix(hex(0xff9fa0),hex(0xffd6c6),fb3(L*vec3(9.,2.,9.))); wet=.9; }
  float nl=sat(dot(n,LD)*.8+.2); vec3 li=vec3(1.,.88,.70)*2.3*nl*mix(.20,1.,g.sh)+mix(hex(0xb8552a)*.7,vec3(.60,.62,.72),n.y*.5+.5)*.72*g.ao; vec3 c=b*li*mix(.42,1.,cr); vec3 h=normalize(LD+v); float f=.04+.96*pow(1.-sat(dot(n,v)),5.);
  c+=wet*(vec3(1.,.93,.82)*ggx(sat(dot(n,h)),rough)*.055*g.sh); vec3 r=reflect(-v,n); c+=wet*f*g.ao*(vec3(1.,.8,.55)*2.2*smoothstep(.12,.0,abs(r.x*.8+r.z*.2+.25)-.16)*smoothstep(.1,.4,r.y)+hex(0xff9a4a)*.35); c+=b*hex(0xffa060)*pow(1.-sat(dot(n,v)),3.)*.5*g.ao;
  c=mix(c,bg,smoothstep(8.,20.,g.t)); oC=vec4(tone(c),0); }
