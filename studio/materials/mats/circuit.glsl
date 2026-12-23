#define SHADOW
#define AO
//== WORLD
// a town of parts on a green board
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); U(r,p.y,21.,70.); float i=floor(w.z/2.8), f=w.z-(i+.5)*2.8, s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-2.75,p.y,f); 
  if(k<.45){ float h=.35+.5*k; U(r,box(q-vec3(.2,h+.08,0),vec3(.85,h,1.0),.05),31.,71.); float z=(fract(f/.25)-.5)*.25; vec3 e=vec3(q.x+.75,q.y,z); if(abs(f)<1.0) U(r,min(box(e-vec3(0,.28,0),vec3(.12,.03,.06),.01),min(box(e-vec3(-.12,.16,0),vec3(.03,.15,.06),.01),box(e-vec3(-.2,.03,0),vec3(.1,.03,.06),.01))),32.,71.); }
  else if(k<.75){ for(int j=0;j<2;j++){ vec3 e=q-vec3(.1,0,float(j)*1.25-.62); float h=.75+.35*float(j); U(r,cyl(e-vec3(0,h,0),.45,h,.08),33.+.1*float(j),71.); } }
  else { vec3 e=q-vec3(0,.0,-.6); float d=min(cyl(e-vec3(0,.35,0),.38,.35,.03),length(e-vec3(0,.7,0))-.35); U(r,d,34.+.1*floor(h1(i*5.)*3.),71.); e=q-vec3(0,.42,.65); U(r,smin(cap(e,vec3(-.35,0,0),vec3(.35,0,0),.19),min(length(e-vec3(.38,0,0))-.24,length(e+vec3(.38,0,0))-.24),.05),35.,71.); U(r,min(cap(e,vec3(-.8,0,0),vec3(.8,0,0),.03),min(cap(e,vec3(-.8,0,0),vec3(-.8,-.5,0),.03),cap(e,vec3(.8,0,0),vec3(.8,-.5,0),.03))),32.,71.); }
}
#define LOCAL(p,h) (h.y>=31.?vec3(p.x-sign(p.x)*2.75,p.y,p.z+uS-(floor((p.z+uS)/2.8)+.5)*2.8):p+vec3(0,0,uS))
//== LOOK
// tracks: 45-degree runs between pads on a grid. x = copper, y = hole, z = number of the track
vec3 tracks(vec2 p){ vec2 i=floor(p), f=fract(p)-.5; float a=h2(i), cu=0.; float w=.085; vec2 q=f; if(a<.5) q.x=-q.x; float d=abs(abs(q.x+q.y)-.5)*.7071; float s=min(abs(f.x),abs(f.y)); if(a>.72) d=a>.86?abs(f.x):abs(f.y); cu=smoothstep(w,w-.03,d); float pad=0., ho=0.; vec2 c=floor(p+.5); if(h2(c+31.)>.80){ float r=length(p-c); pad=smoothstep(.25,.22,r); ho=smoothstep(.12,.09,r); } if(h2(i+77.)>.86){ float r=length(f); pad=max(pad,smoothstep(.22,.19,r)); ho=max(ho,smoothstep(.10,.07,r)); } return vec3(max(cu,pad),ho,pad); }
vec3 env(vec3 r){ float y=r.y; vec3 c=mix(vec3(.05,.06,.09),vec3(.75,.85,1.),smoothstep(-.1,.9,y)); c+=vec3(1.,.95,.85)*3.*smoothstep(.08,.0,abs(r.x*.7+r.z*.4+.2)-.12)*smoothstep(.0,.3,y); c+=vec3(.3,.7,1.)*1.2*smoothstep(.06,.0,abs(r.x-.6)-.08); return c; }
void main(){ IR=ivec2(uR); vec2 px=gl_FragCoord.xy; if(maskHide(px/uR.y*1920.)) discard; G g=at(px); vec3 d=dir(px), v=-d, n=g.n, L=g.L; float gl=0.;
  vec3 bg=mix(hex(0x06281f),hex(0x020a10),sat(d.y*1.4+.2)); { vec2 q=vec2(atan(d.x,-d.z)*3.,d.y*4.); vec3 k=tracks(q*1.7+vec2(uT*.1,0)); bg+=hex(0x1f8f5c)*k.x*.10; float f=smoothstep(.45,.5,fract(q.y*.5-uT*.5+h2(floor(q*1.7))))*k.x; bg+=hex(0x39ffa0)*f*.05; }
  if(g.id<.5){ oC=vec4(tone(bg),0); return; }
  float id=g.id, metal=0., rough=.25; vec3 b=paint(id,g.ex); vec2 T; vec3 an=abs(n); float dn=6.5;
  // each part is a board with its own solder mask; the copper runs in the part's own flat coordinates
  vec3 a2=vec3(L.x,L.y,L.z); if(id<20.){ T=vec2(atan(L.x,L.z)*.24+L.x*.4,L.y); if(id<4.||id>=9.&&id<14.) T=L.xy; } else if(id==20.) T=vec2(atan(L.y,L.z)*.9,L.x*1.1); else if(id>=21.&&id<22.) T=L.xz; else T=L.xy;
  bool face=id<1.7||id==9.||id>=11.&&id<11.7||id==12.5; bool board=false; vec3 mask=hex(0x0b6b45);
  if(id==4.){ board=true; mask=hex(0x8a3f12); } if(id==14.||id==15.){ board=true; mask=hex(0x4f7a16); } if(id==7.){ board=true; mask=hex(0x143f9c); } if(id==17.){ board=true; mask=hex(0x15161f); } if(id==20.){ board=true; mask=hex(0xa3141c); dn=5.; } if(id>=21.&&id<22.){ board=true; dn=2.4; } if(id==6.){ board=true; mask=hex(0xd9a50e); }
  if(id<20.&&board) dn=13.;
  if(board){ vec3 k=tracks(T*dn); vec3 k2=tracks(T*dn+vec2(.05,-.05)); b=mix(mask,mask*1.9+.02,k.x); float open=k.z; metal=open; b=mix(b,hex(0xffc247),open); b=mix(b,vec3(.01),k.y); if(k.y>.5) metal=0.; n=normalize(n+vec3(.0)+(k.x-k2.x)*.25*uCr); rough=mix(.22,.3,open);
    float pulse=smoothstep(.86,1.,fract(h2(floor(T*dn))*3.+uT*1.13)); if(id>=21.&&id<22.||id==20.){ gl=k.x*(1.-k.z)*pulse*.55; b+=hex(0x7dffc0)*gl*.8; }
    if(id>=21.&&id<22.){ vec2 q=abs(L.xz-vec2(0.,floor(L.z/2.)*2.+1.)); if(abs(abs(L.x)-1.55)<.022) b=vec3(.9); } }
  else if(face){ b=mix(id<9.5?hex(0xe2a25c):hex(0xf0bd86),hex(0xf6d3a0),.25+.2*fb3(L*9.)); float s=.5+.5*sin(L.x*120.)*sin(L.y*120.); b*=.90+.14*s; rough=.35; }                       // bare laminate
  else if(id==2.){ metal=1.; float w=L.x*70.+L.y*40.+8.*sin(L.z*9.); vec3 k=normalize(vec3(.7,.5,.2)); n=normalize(n+.45*k*sin(w)); b=hex(0xc8622a)*(.75+.25*sin(w)); rough=.25; }                                                     // copper wire
  else if(id==12.){ metal=1.; float w=L.x*85.; n=normalize(n+.40*vec3(1,0,0)*sin(w)); b=hex(0xb98a4a)*(.75+.25*sin(w)); rough=.3; }
  else if(id==5.){ metal=1.; b=vec3(.86,.88,.92); rough=.15; n=normalize(n+.3*(vec3(n3(L*30.),n3(L*30.+9.),n3(L*30.+20.))-.5)); }                                                                    // solder
  else if(id==22.){ if(g.ex>.6){ metal=1.; b=hex(0xffc23c); rough=.2; float q=smoothstep(.012,.0,abs(fract(L.y*6.)-.5)*.1); } else { b=vec3(.93); } } else if(id==22.5){ b=g.ex>.6?hex(0xb06a12):hex(0x3a4250); metal=.8; }
  else if(id==31.){ b=vec3(.018,.019,.022); rough=.4; float r=length(L.xz-vec2(-.35,.7)); if(L.y>.5&&abs(r-.08)<.015) b=vec3(.25); vec2 q=(L.zx-vec2(0.,.2))/vec2(.09,.13); vec2 c=floor(q); if(n.y>.8&&abs(c.x)<6.&&(c.y==0.||c.y==-2.)&&h2(c+floor(uCo.z))>.35) { vec2 f=fract(q); if(f.x>.2&&f.y>.25) b=vec3(.42); } }
  else if(id==32.){ metal=1.; b=vec3(.85,.86,.9); rough=.18; } else if(id>=33.&&id<34.){ if(n.y>.8){ metal=1.; b=vec3(.8); float x=min(abs(L.x-.1),abs(abs(L.z)-.62)); if(x<.02) b*=.3; } else { b=id<33.05?hex(0x23262e):hex(0x1c3f8c); if(L.x>.32) b=vec3(.8); } }
  else if(id>=34.&&id<35.){ float k=fract(id); vec3 l=k<.05?vec3(1.,.12,.10):k<.15?vec3(.15,1.,.35):vec3(1.,.62,.08); float on=.35+.85*uBeat; b=l*.5; gl=on*.9; b+=l*1.6*on; } else if(id==35.){ float x=L.x; b=hex(0xd9b98a); float q=floor((x+.35)*9.); if(mod(q,2.)<1.&&abs(x)<.36) b=q<1.?hex(0x7a3a16):q<3.?hex(0xd6242a):q<5.?hex(0xe8781a):hex(0xc9a227); }
  if(id==3.||id==23.){ b=vec3(.92,.97,1.); gl=.10; } if(id==27.){ b=vec3(.03); }
  float nl=sat(dot(n,LD)*.85+.15); vec3 li=vec3(1.,.95,.85)*2.1*nl*mix(.15,1.,g.sh)+vec3(.45,.58,.70)*.70*g.ao*(n.y*.35+.65); vec3 r=reflect(-v,n); float fr=pow(1.-sat(dot(n,v)),5.); vec3 F=mix(vec3(.045),b,metal); F+=(1.-F)*fr*.8; vec3 c=b*li*(1.-metal*.75)+env(r)*F*mix(.3,1.,g.ao)*mix(.8,1.1,metal); vec3 h=normalize(LD+v); c+=mix(vec3(1.),b,metal)*ggx(sat(dot(n,h)),rough)*.06*g.sh;
  c=mix(c,bg,smoothstep(9.,22.,g.t)); oC=vec4(tone(c),gl*(1.-smoothstep(9.,22.,g.t))); }
