// The places of the nightly lyric film, laid under any material: gworld(p, r) in the same numbers as a material's own road. Numbers under 20
// are the painted parts of studio/materials/look.glsl, so a house is made of tonight's stuff as well. uS: how far they have run.
#define G(d,id) U(r,(d),(id),90.)
#define N(d,id) U(r,max((d),2.3-length(p-uCo)),(id),90.)           // the same, but never right in front of the camera
#define M(d,id) U(r,max((d),3.4-length(p-uCo)),(id),90.)
#if WORLD==1
// a street at night: houses with lit windows, street lamps
void gworld(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); G(p.y,21.); float s=sign(p.x), c=2.5, i=floor(w.z/c), f=w.z-(i+.5)*c, k=h1(i+s*37.); G(max(abs(abs(p.x)-2.1)-.10,p.y-.10),5.);
  float hh=2.2+3.4*k; vec3 q=vec3(abs(p.x)-3.75-.5*h1(i*3.+s),p.y-hh*.5,f); float d=box(q,vec3(1.05,hh*.5,1.08),.04); float n=floor(k*5.); float id=n<1.?8.:n<2.?28.:n<3.?7.:n<4.?29.:15.;
  if(d<.2){ vec2 u=abs(q.x)>1.0?vec2(q.z,p.y):vec2(q.x,p.y); vec2 g=fract(vec2(u.x/.62+.5,u.y/.72))-.5; vec2 e=floor(vec2(u.x/.62+.5,u.y/.72)); if(abs(g.x)<.27&&abs(g.y)<.30&&e.y<floor(hh/.72)&&abs(u.x)<.92&&p.y>.72) id=h2(e+i*7.+s)>.38?6.:17.; if(p.y<.62&&abs(u.x)<.24) id=4.; } N(d,id);
  N(box(q-vec3(0,hh*.5+.05,0),vec3(1.13,.07,1.14),.03),5.); if(k>.5){ vec3 t=q-vec3(.1,hh*.5+.62,.2); G(cyl(t,.36,.34,.04),4.); G(cone(t,vec3(0,.34,0),vec3(0,.72,0),.38,.03),17.); }
  { float g=5., e=floor(w.z/g); vec3 h=vec3(abs(p.x)-2.35,p.y,w.z-(e+.5)*g); M(cap(h,vec3(0),vec3(0,2.7,0),.055),17.); M(cap(h,vec3(0,2.7,0),vec3(-.42,2.85,0),.05),17.); M(length(h-vec3(-.46,2.72,0))-.17,6.); } }
#elif WORLD==2
// the sea: they ride a raft, islands and fins go by
float wav(vec2 w){ return .15*sin(w.y*1.25+.5*sin(w.x*.8))+.085*sin(w.y*2.7+w.x*1.6)+.05*sin(w.x*3.1-w.y*1.2+uT*2.5); }
void gworld(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); float hl=max(abs(p.x)-1.6,0.); float v=wav(w.xz)*(1.+.5*min(hl,2.)); float d=(p.y+.22-v)*.62; G(d,v>.16?5.:7.);
  vec3 q=p-vec3(0,-.08,.1); float k=(fract(q.x/.42+.5)-.5)*.42; if(abs(q.x)<1.24) G(max(length(vec2(k,q.y))-.17,abs(q.z)-1.0),4.); else G(length(vec3(max(abs(q.x)-1.2,0.),q.y,max(abs(q.z)-.9,0.)))-.15,4.); G(box(vec3(q.x,q.y-.14,abs(q.z)-.62),vec3(1.22,.035,.07),.02),5.);
  float s=sign(p.x), c=5.2, i=floor(w.z/c), f=w.z-(i+.5)*c, z=h1(i+s*9.); vec3 h=vec3(abs(p.x)-3.6-.9*z,p.y+.25,f); if(z>.42){ G(ell(h,vec3(1.25,.55,1.1)),6.); vec3 t=h; t.x+=.18*t.y*t.y*.5; G(cap(t,vec3(0,.4,0),vec3(0,2.1,0),.10),4.); t-=vec3(0,2.15,0); float a=atan(t.x,t.z), b=1.2566; a=mod(a+b*.5,b)-b*.5; float R=length(t.xz); G(ell(vec3(R*sin(a),t.y+.42*R*R,R*cos(a)-.55),vec3(.20,.06,.62))*.7,29.5); G(length(t-vec3(.12,-.12,.1))-.14,2.); }
  else { vec3 t=h+vec3(.9,-.10,0); t.yz=rot(.35)*t.yz; G(max(ell(t,vec3(.07,.62,.42)),-t.y),17.); } }
#elif WORLD==3
// a small planet rolls under them
void gworld(vec3 p,inout vec3 r){ const float R=4.3; vec3 q=p+vec3(0,R,0); float l=length(q), hh=l-R; float a=atan(q.z,q.y)+uS/R; float n=6.2832/12., i=floor(a/n), f=(a-(i+.5)*n)*length(q.yz), s=sign(p.x), k=h1(mod(i,12.)+s*37.); vec2 m=vec2(p.x*1.1+3.,a*R*.7); float la=n2(m); G(hh-.05*smoothstep(.48,.6,la),la>.54?29.5:7.);
  float x0=1.55+.45*k; vec3 h=vec3(abs(p.x)-x0,hh,f); h.y=l*cos(clamp((abs(p.x)-x0)/R,-1.,1.))-R; 
  if(hh<2.9){ if(k<.36){ M(cap(h,vec3(0),vec3(0,.5,0),.10),4.); M(smin(length(h-vec3(0,.95,0))-.42,length(h-vec3(.1,1.35,0))-.28,.12)*.85,29.5); } else if(k<.68){ M(box(h-vec3(0,.36,0),vec3(.36,.38,.36),.03)*.85,k<.5?8.:28.); vec3 e=h-vec3(0,.74,0); M(max(dot(vec2(abs(e.x),e.y),vec2(.707))-.32,max(-e.y,abs(e.z)-.42))*.8,17.); M(box(h-vec3(-.34,.30,0),vec3(.06,.18,.11),.01)*.85,6.); } else { M(cone(h,vec3(0,0,0),vec3(0,1.15,0),.46,.05)*.8,16.); } } else M(hh-2.6,5.);
  { float g=6.2832/7., e=floor((a+.2*uT*.2)/g); float z=(a-(e+.5)*g)*length(q.yz); vec3 t=vec3(abs(p.x)-2.3,l-R-3.0,z); M(smin(length(t)-.36,length(t-vec3(0,-.05,.42))-.26,.12)*.8,5.); } }
#elif WORLD==4
// up in the air: clouds all round, nothing under their feet
void gworld(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS*1.3); float s=sign(p.x), c=3.1, i=floor(w.z/c), f=w.z-(i+.5)*c, k=h1(i+s*37.); vec3 h=vec3(abs(p.x)-2.6-.8*k,p.y-.2-3.4*k,f); M(puff(h/1.25)*1.25*.9,5.);
  h=vec3(p.x-.7*(k-.5),p.y+1.75+.3*k,f); h.x=abs(p.x)-.9; M(puff(h/1.5)*1.5*.9,5.); { float g=5.7, e=floor(w.z/g), z=h1(e*5.+s); h=vec3(abs(p.x)-3.2,p.y-3.6-z,w.z-(e+.5)*g); M(puff(h.zyx/.9)*.9*.9,16.); } }
#elif WORLD==5
// a stage: amps, a drum kit, footlights, a curtain
void gworld(vec3 p,inout vec3 r){ G(p.z<1.75?p.y:length(vec2(max(p.y,0.),p.z-1.75)),21.); if(p.z>1.7) G(p.y+.75,17.); G((p.z+4.2-.20*sin(p.x*3.6+.4*sin(uT*1.4+p.y)))*.72,8.); 
  vec3 q=vec3(abs(p.x)-2.35,p.y,p.z+1.7); float y=floor(clamp(p.y/1.05,0.,2.)); vec3 b=vec3(q.x,p.y-1.05*y-.52,q.z); float d=box(b,vec3(.62,.50,.42),.05); G(d,17.); if(d<.3){ vec3 e=b-vec3(0,0,.42); e.x=abs(e.x)-.28; G(length(vec2(length(e.xy)-.22,e.z))-.035,19.); G(ell(e+vec3(0,0,.03-.05*uBeat),vec3(.19,.19,.08)),4.); }
  q=p-vec3(0,.78,-2.3); G(cyl(q.xzy,.76,.36,.06),8.); G(cyl((q-vec3(0,0,.34)).xzy,.64,.05+.05*uBeat,.02),16.); vec3 m=vec3(abs(q.x)-.72,q.y-.86,q.z-.05); m.yz=rot(-.5)*m.yz; G(cyl(m,.36,.22,.04),7.); G(cyl(m-vec3(0,.23,0),.33,.02,.01),16.); m=vec3(abs(q.x)-1.35,q.y-1.45-.05*sin(uT*9.),q.z); m.xy=rot(.25)*m.xy; G(cyl(m,.50,.02,.01),28.5);
  q=vec3((fract(p.x/.62+.5)-.5)*.62,p.y-.12,p.z-1.55); if(abs(p.x)<4.) G(length(q)-.13,6.); }
#elif WORLD==6
// a hallway of doors, pictures and lamps
void gworld(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); G(p.y,21.); G(max(abs(p.x)-.95,p.y-.025),8.); float s=sign(p.x), X=2.35-abs(p.x); G(X,p.y>1.25?(mod(floor(w.z/.42),2.)<1.?6.:28.):4.); G(max(abs(X)-.07,abs(p.y-1.25)-.06),16.); G(max(abs(X)-.06,abs(p.y-.12)-.12),16.);
  float c=2.4, i=floor(w.z/c+.5*step(0.,p.x)), f=w.z-(i+.5-.5*step(0.,p.x))*c, k=h1(i+s*37.); float dr=box(vec3(X,p.y-1.15,f),vec3(.10,1.15,.56),.02); G(dr,16.); G(box(vec3(X,p.y-1.08,f),vec3(.14,1.03,.46),.02),k<.33?7.:k<.66?29.5:29.); G(length(vec3(X-.18,p.y-1.05,f-.33))-.07,28.5);
  float e=f-sign(f)*1.2; G(box(vec3(X,p.y-2.1,e),vec3(.07,.34,.27),.02),28.5); G(box(vec3(X-.04,p.y-2.1,e),vec3(.07,.27,.20),.01),k<.5?30.:6.);
  { float g=3.6, z=w.z-(floor(w.z/g)+.5)*g; vec3 h=vec3(p.x+.18*sin(uT*2.),p.y-4.5,z); M(cap(h,vec3(0,.2,0),vec3(0,3.,0),.02),17.); M(max(abs(cone(h,vec3(0,.2,0),vec3(0,-.10,0),.10,.42))-.02,-h.y-.12)*.8,8.); M(length(h+vec3(0,.10,0))-.17,6.); } }
#elif WORLD==7
// a dinner table for giants
void gworld(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); G(p.y,21.); { vec2 k=floor(w.xz/.9); G(max(p.y-.012,abs(p.x)-1.55),mod(k.x+k.y,2.)<1.?8.:5.); } float s=sign(p.x), c=3.0, i=floor(w.z/c), f=w.z-(i+.5)*c, k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-3.15,p.y,f);
  if(k<.34){ G(cyl(q-vec3(0,.12,0),1.22,.05,.04),16.); G(length(vec2(length(q.xz)-1.12,q.y-.17))-.06,7.); G(smin(length(q-vec3(-.25,.45,.2))-.42,length(q-vec3(.3,.4,-.2))-.40,.12),28.); G(ell(q-vec3(0,.28,.62),vec3(.55,.18,.25)),29.5); G(length(q-vec3(-.25,.92,.2))-.13,8.); }
  else if(k<.62){ float R=length(q.xz); float d=max(abs(R-.62)-.06,abs(q.y-.75)-.75); G(d,7.); G(max(R-.6,abs(q.y-.65)-.62),4.); G(length(vec2(length(vec2(q.z-.86,(q.y-.75)*.9))-.34,q.x))-.09,7.); }
  else if(k<.82){ G(cyl(q-vec3(0,.85,0),.46,.85,.12),8.); G(cone(q,vec3(0,1.75,0),vec3(0,2.4,0),.26,.10),16.); G(box(q-vec3(0,.85,0),vec3(.47,.36,.47),.2),6.); }
  else { G(cyl(q-vec3(0,1.0,0),.22,1.0,.04),5.); float fl=uT*8.; G(smin(length(q-vec3(0,2.25,0))-.16,cone(q,vec3(0,2.25,0),vec3(.06*sin(fl),2.75,0),.13,.01),.05),28.); G(cyl(q-vec3(0,.08,0),.55,.08,.04),28.5); }
  { float g=6., z=w.z-(floor(w.z/g)+.5)*g; vec3 h=vec3(abs(p.x)-1.86,p.y-.06,z); G(box(h-vec3(0,0,.55),vec3(.06,.04,1.1),.03),19.); if(p.x>0.) G(ell(h+vec3(0,0,.85),vec3(.22,.07,.36)),19.); else G(box(vec3((fract(h.x/.12+.5)-.5)*.12,h.y,h.z+.8),vec3(.03,.04,.4),.02)+step(.2,abs(h.x))*.1,19.); } }
#else
// a garden: grass hills, flowers as tall as they are, toadstools
void gworld(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); float hl=max(abs(p.x)-1.6,0.); G((p.y-.30*hl*(.7+.3*sin(w.z*.7+p.x)))*.82,hl<=0.?21.:29.5); float s=sign(p.x), c=1.7, i=floor(w.z/c), f=w.z-(i+.5)*c, k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-2.35-.7*h1(i*3.+s),p.y-.2,f); q.x+=.06*sin(uT*2.+i)*q.y;
  if(k<.66){ float H=1.25+1.3*k; M(cap(q,vec3(0),vec3(0,H,0),.055),15.); M(ell(q-vec3(.22,H*.45,0),vec3(.26,.06,.12)),15.); vec3 h=q-vec3(0,H,.05); h.yz=rot(-.35)*h.yz; float a=atan(h.x,h.y), b=6.2832/8.; a=mod(a+b*.5,b)-b*.5; float R=length(h.xy); float n=floor(k*7.); M(ell(vec3(R*sin(a),R*cos(a)-.34,h.z),vec3(.14,.25,.07))*.9,n<1.?8.:n<2.?29.:n<3.?28.:10.); M(length(h*vec3(1,1,1.4))-.2,6.); }
  else { M(cone(q,vec3(0),vec3(0,.7,0),.22,.17),5.); vec3 h=q-vec3(0,.72,0); float d=max(ell(h,vec3(.72,.58,.72)),-h.y-.02); float a=atan(h.x,h.z)*2.2, b=h.y*5.; M(d,length(vec2(fract(a)-.5,fract(b)-.5))<.30?5.:8.); } }
#endif
#undef G
#undef N
#undef M
