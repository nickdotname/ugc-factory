// The prop cupboard of the nightly lyric film. A prop is built round (0,0,0), about one unit in every direction, its front to +z. h is
// (distance, part, 0); the part numbers are the ones every material already paints (materials/look.glsl: 4 leather, 5 wool, 8 red, ...) and
// five of ours (28 orange, 28.5 gold, 29 purple, 29.5 green, 30 light blue), so a prop comes out in tonight's stuff by itself.
// x: a number the director moves (a lid, a hinge, a wing, a spin). Only the props of the scene at hand are compiled.
float puff(vec3 q){ return smin(smin(length(q-vec3(0,.05,0))-.5,length(q-vec3(.55,-.12,.05))-.36,.12),smin(length(q-vec3(-.55,-.1,0))-.4,length(q-vec3(.12,-.2,.2))-.4,.12),.12); }
float ringz(vec3 q,float R,float r){ return length(vec2(length(q.xy)-R,q.z))-r; }
float cylz(vec3 q,float r,float h,float e){ return cyl(q.xzy,r,h,e); }
void eyes2(vec3 q,vec3 c,float r,inout vec3 h){ vec3 m=vec3(abs(q.x)-c.x,q.y-c.y,q.z-c.z); U(h,length(m)-r,3.,0.); U(h,length(m-vec3(-.12*r,0,.55*r))-.56*r,3.2,0.); }
#ifdef K_HEART
void HEART(vec3 q,float x,inout vec3 h){ float zz=.07*sign(sin(q.y*12.)); q.x-=sign(q.x+zz)*x; vec3 m=vec3(abs(q.x),q.y,q.z*1.2); float d=smin(cone(m,vec3(.38,.28,0),vec3(.0,-.78,0),.43,.05),length(m-vec3(.12,.12,0))-.34,.16); if(x>.01) d=max(d,.012-abs(q.x+zz)); U(h,d*.75,8.,0.); }
#endif
#ifdef K_CUP
void CUP(vec3 q,float x,inout vec3 h){ float r=length(q.xz), R=.48+.10*q.y; float w=max(abs(r-R)-.045,abs(q.y+.05)-.72); w=min(w,cyl(q-vec3(0,-.74,0),.44,.05,.02)); U(h,w*.9,30.,0.); vec3 k=q-vec3(.66,-.02,0); U(h,length(vec2(length(k.xy*vec2(1.1,.8))-.27,k.z))-.065,30.,0.); U(h,max(r-R+.05,abs(q.y+.13)-.55),28.,0.); float f=length(q-vec3(0,.50,0)); U(h,max(smin(min(length(q-vec3(.24,.60,.1))-.27,length(q-vec3(-.22,.62,.12))-.29),length(q-vec3(.02,.64,-.18))-.30,.1),.42-q.y),5.,0.); }
#endif
#ifdef K_PIZZA
void PIZZA(vec3 q,float x,inout vec3 h){ vec2 p=vec2(abs(q.x),q.y-.75); float t=max(dot(p,vec2(.93,.37))-0.,-0.)-.0; float w=max(dot(vec2(abs(q.x),q.y+.95),vec2(.945,-.327)),q.y-.62); float d=max(w,abs(q.z)-.09); U(h,d-.03,6.,0.); U(h,cap(q,vec3(-.52,.68,0),vec3(.52,.68,0),.17),4.,0.); for(int i=0;i<4;i++){ vec3 c=i==0?vec3(-.22,.34,.1):i==1?vec3(.2,.22,.1):i==2?vec3(-.03,-.14,.1):vec3(.25,.5,.1); U(h,cylz(q-c,.125,.05,.03),8.,0.); } U(h,cap(q,vec3(.1,-.05,.05),vec3(.13,-.25-.25*x,.08),.075),6.,0.); }
#endif
#ifdef K_BREAD
void BREAD(vec3 q,float x,inout vec3 h){ q.y*=1.+.18*x; q.x*=1.-.12*x; float d=smin(cap(q,vec3(-.55,0,0),vec3(.55,0,0),.42),ell(q-vec3(0,.1,0),vec3(.8,.46,.45)),.1); float c=1.; for(int i=-1;i<2;i++) c=min(c,cap(q,vec3(float(i)*.38-.12,.35,.25),vec3(float(i)*.38+.12,.5,-.2),.07)); U(h,d,28.,0.); U(h,c,5.,0.); }
#endif
#ifdef K_PHONE
void PHONE(vec3 q,float x,inout vec3 h){ U(h,box(q,vec3(.50,.95,.07),.07),17.,0.); float s=30.; vec2 p=q.xy; if(p.y<.62){ float k=floor((p.y+.75)/.34), f=(fract((p.y+.75)/.34)-.5)*.34; float sd=mod(k,2.)<1.?-1.:1.; if(k<4.*x&&abs(p.x-sd*.10)<.27&&abs(f)<.11) s=sd<0.?16.:29.5; } U(h,box(q-vec3(0,0,.045),vec3(.43,.84,.045),.03),s,0.); U(h,box(q-vec3(0,.80,.09),vec3(.12,.02,.01),.01),17.,0.); }
#endif
#ifdef K_BIRD
void BIRD(vec3 q,float x,inout vec3 h){ float d=smin(ell(q-vec3(0,-.05,-.05),vec3(.34,.34,.52)),length(q-vec3(0,.30,.36))-.27,.18); d=smin(d,ell(q-vec3(0,-.02,-.62),vec3(.20,.06,.30)),.1); U(h,d,16.,0.); vec3 m=vec3(abs(q.x)-.22,q.y-.08,q.z+.05); float a=x; m.xy=rot(-a)*m.xy; U(h,ell(m-vec3(.42,0,-.04),vec3(.50,.055,.27)),5.,0.); U(h,cone(q,vec3(0,.27,.58),vec3(0,.22,.82),.09,.015),28.,0.); m=vec3(abs(q.x)-.16,q.y-.37,q.z-.54); U(h,length(m)-.055,3.2,0.); }
#endif
#ifdef K_DOG
void DOG(vec3 q,float x,inout vec3 h){ q.y+=.02; float d=cap(q,vec3(0,-.12,-.55),vec3(0,-.05,.12),.27); vec3 m=vec3(abs(q.x),q.yz); d=smin(d,length(q-vec3(0,.34,.32))-.36,.14); for(int i=0;i<2;i++){ float z=i==0?.12:-.58, sw=.30*sin(x+float(i)*3.14+(q.x>0.?3.14:0.)); d=smin(d,cap(m,vec3(.17,-.2,z),vec3(.18,-.72,z+sw),.095),.05); } d=smin(d,cap(q,vec3(0,.0,-.78),vec3(.22*sin(x*2.),.42,-1.),.07),.06); U(h,d,4.,0.); U(h,smin(ell(q-vec3(0,.24,.64),vec3(.21,.15,.17)),length(q-vec3(0,.12,.55))-.12,.08),5.,0.); U(h,ell(q-vec3(0,.33,.80),vec3(.085,.065,.06)),3.2,0.); U(h,cap(q,vec3(0,.10,.70),vec3(0,-.06+.03*sin(x*2.),.76),.055),10.,0.); vec3 e=m-vec3(.34,.40,.24); e.xy=rot(.25+.12*sin(x*2.))*e.xy; U(h,ell(e-vec3(.04,-.10,0),vec3(.09,.28,.17)),2.,0.); eyes2(q,vec3(.15,.46,.60),.095,h); U(h,tor((q-vec3(0,.05,.16)).xzy*vec3(1.,1.,1.),.27,.05),8.,0.); }
#endif
#ifdef K_HORSE
void HORSE(vec3 q,float x,inout vec3 h){ vec3 m=vec3(abs(q.x),q.yz); float d=cap(q,vec3(0,-.05,-.45),vec3(0,-.02,.28),.27); d=smin(d,cone(q,vec3(0,.05,.30),vec3(0,.62,.58),.20,.14),.12); d=smin(d,cone(q,vec3(0,.66,.56),vec3(0,.46,.95),.17,.11),.08); for(int i=0;i<2;i++){ float z=i==0?.28:-.48, sw=.35*sin(x+float(i)*2.2+(q.x>0.?.8:0.)); d=smin(d,cap(m,vec3(.15,-.2,z),vec3(.16,-.50,z+sw*.5),.085),.05); d=min(d,cap(m,vec3(.16,-.50,z+sw*.5),vec3(.16,-.86,z+sw),.07)); } U(h,d,28.,0.); U(h,smin(cap(q,vec3(0,.92,.50),vec3(0,.25,.16),.09+.02*sin(q.y*22.)),cap(q,vec3(0,.05,-.72),vec3(.1*sin(x),-.5,-.95),.10),.03),2.,0.); U(h,cone(m,vec3(.08,.80,.52),vec3(.11,1.0,.52),.06,.02),28.,0.); eyes2(q,vec3(.13,.66,.66),.07,h); U(h,box(q-vec3(0,.24,-.10),vec3(.22,.05,.26),.04),8.,0.); }
#endif
#ifdef K_STAR
void STAR(vec3 q,float x,inout vec3 h){ float a=atan(q.x,q.y), k=1.2566; a=mod(a+k*.5,k)-k*.5; float r=length(q.xy); vec2 p=r*vec2(sin(abs(a)),cos(a)); vec2 A=vec2(0,.95), B=vec2(.247,.34), n=normalize(vec2(A.y-B.y,B.x)); float d=dot(p-A,n); d=max(d,abs(q.z)-.17+.12*r)*.85-.05; U(h,d,6.,0.); eyes2(q,vec3(.13,.08,.17),.085,h); }
#endif
#ifdef K_MOON
void MOON(vec3 q,float x,inout vec3 h){ float d=max(length(q*vec3(1,1,1.6))-.92,-(length((q-vec3(.48,.16,0))*vec3(1,1,.8))-.76)); U(h,smin(d*.62,ell(q-vec3(-.12,-.10,.28),vec3(.16,.10,.12)),.05),28.5,0.); U(h,length(q-vec3(-.42,.14,.43))-.12,3.,0.); U(h,length(q-vec3(-.38,.14,.51))-.062,3.2,0.); }
#endif
#ifdef K_SUN
void SUN(vec3 q,float x,inout vec3 h){ U(h,length(q*vec3(1,1,1.2))-.56,6.,0.); float a=atan(q.x,q.y)+x, k=6.2832/10.; a=mod(a+k*.5,k)-k*.5; float r=length(q.xy); vec3 p=vec3(r*sin(a),r*cos(a),q.z); U(h,cone(p,vec3(0,.70,0),vec3(0,1.0,0),.12,.03)*.9,28.,0.); eyes2(q,vec3(.18,.10,.42),.12,h); vec3 m=q-vec3(0,-.08,.44); m.y-=.9*m.x*m.x; U(h,cap(m,vec3(-.24,-.1,0),vec3(.24,-.1,0),.045),13.,0.); }
#endif
#ifdef K_CLOUD
void CLOUD(vec3 q,float x,inout vec3 h){ U(h,puff(q),5.,0.); if(x>0.){ vec3 p=q-vec3(0,-.75,0); p.y+=0.; float c=.34; vec2 i=clamp(floor(p.xz/c+.5),vec2(-1.,0.),vec2(1.,0.)); p.xz-=i*c; float y=mod(p.y+x*2.+.37*i.x,.5)-.25; U(h,max(cap(vec3(p.x,y,p.z),vec3(0,-.07,0),vec3(0,.07,0),.045),abs(q.y+.85)-.4),30.,0.); } }
#endif
#ifdef K_BOLT
void BOLT(vec3 q,float x,inout vec3 h){ float d=min(cap(q,vec3(.28,.9,0),vec3(-.22,.02,0),.15),min(cap(q,vec3(-.22,.06,0),vec3(.24,.10,0),.15),cone(q,vec3(.24,.10,0),vec3(-.22,-.95,0),.15,.02))); U(h,d,6.,0.); }
#endif
#ifdef K_COIN
void COIN(vec3 q,float x,inout vec3 h){ float id=x>.5?19.:28.5; float d=cylz(q,.80,.10,.05); U(h,d,id,0.); U(h,length(vec2(length(q.xy)-.72,abs(q.z)-.10))-.06,id,0.); vec3 m=vec3(q.xy,abs(q.z)-.10); U(h,min(ringz(m-vec3(0,.02,0),.30,.07),cap(m,vec3(.12,-.18,0),vec3(.36,-.40,0),.075)),x>.5?17.:4.,0.); }
#endif
#ifdef K_SHELL
void SHELL(vec3 q,float x,inout vec3 h){ float rib=.02*sin(atan(q.x,q.z+.8)*26.); vec3 a=q-vec3(0,-.1,-.55); vec3 u=a; u.yz=rot(-x)*u.yz; u-=vec3(0,.02,.55); a-=vec3(0,-.02,.55); float s=length(q); float lo=max(abs(length(a*vec3(1,1.7,1))-.80)-.06,a.y); float up=max(abs(length(u*vec3(1,1.7,1))-.80)-.06,-u.y); U(h,(min(lo,up)+rib)*.55,29.,0.); U(h,length(q-vec3(0,-.10,.02))-.25,16.,0.); }
#endif
#ifdef K_MIC
void MIC(vec3 q,float x,inout vec3 h){ U(h,length(q-vec3(0,.52,0))-.36+.015*sin(q.x*40.)*sin(q.y*40.)*sin(q.z*40.),19.,0.); U(h,cyl(q-vec3(0,.24,0),.29,.06,.03),28.5,0.); U(h,cone(q,vec3(0,.18,0),vec3(0,-.85,0),.23,.14),17.,0.); U(h,box(q-vec3(0,-.1,.19),vec3(.04,.09,.03),.02),8.,0.); }
#endif
#ifdef K_GUITAR
void GUITAR(vec3 q,float x,inout vec3 h){ float d=smin(cylz(q-vec3(0,-.55,0),.42,.10,.05),cylz(q-vec3(0,-.08,0),.30,.10,.05),.12); U(h,d,8.,0.); U(h,cylz(q-vec3(0,-.22,.09),.13,.03,.01),3.2,0.); U(h,box(q-vec3(0,.45,.05),vec3(.065,.52,.05),.02),2.,0.); U(h,box(q-vec3(0,1.02,.04),vec3(.12,.15,.05),.03),17.,0.); U(h,box(q-vec3(0,-.62,.11),vec3(.16,.035,.03),.01),17.,0.); U(h,box(vec3(abs(abs(q.x)-.03)-.012,q.y-.18,q.z-.13),vec3(.007,.80,.007),.004),16.,0.); }
#endif
#ifdef K_BED
void BED(vec3 q,float x,inout vec3 h){ U(h,box(q-vec3(0,-.28,0),vec3(.68,.12,.98),.05),4.,0.); U(h,box(q-vec3(0,-.05,0),vec3(.63,.15,.93),.10),16.,0.); U(h,box(q-vec3(0,.02+.015*sin(q.z*9.+q.x*5.),.28),vec3(.67,.15,.66),.10),7.,0.); U(h,box(q-vec3(0,.03,-.32),vec3(.66,.13,.09),.06),5.,0.); U(h,ell(q-vec3(0,.16,-.68),vec3(.42,.15,.22)),5.,0.); U(h,box(q-vec3(0,.18,-1.0),vec3(.72,.55,.07),.07),4.,0.); vec3 m=vec3(abs(q.x)-.6,q.y+.52,abs(q.z)-.88); U(h,cyl(m,.07,.16,.02),4.,0.); }
#endif
#ifdef K_DOOR
void DOOR(vec3 q,float x,inout vec3 h){ float f=max(box(q,vec3(.62,1.0,.08),.02),-box(q-vec3(0,-.08,0),vec3(.48,.96,.3),.0)); U(h,f,5.,0.); vec3 a=q-vec3(-.48,-.06,0); a.xz=rot(-x)*a.xz; vec3 b=a-vec3(.47,0,0); U(h,box(b,vec3(.46,.92,.05),.02),8.,0.); U(h,min(box(vec3(b.x,abs(b.y-.02)-.43,abs(b.z)-.05),vec3(.30,.32,.02),.02),9.),4.,0.); U(h,length(vec3(b.x-.36,b.y,abs(b.z)-.10))-.065,28.5,0.); }
#endif
#ifdef K_CLOCK
void CLOCK(vec3 q,float x,inout vec3 h){ U(h,cylz(q,.66,.13,.04),5.,0.); U(h,ringz(q,.68,.11),8.,0.); vec3 b=vec3(abs(q.x)-.42,q.y-.76,q.z); U(h,max(length(b)-.24,-dot(b,normalize(vec3(.6,.8,0)))-.05),28.5,0.); U(h,cap(q,vec3(0,.7,0),vec3(.10*sin(x*30.),.98,0),.05),19.,0.); U(h,cap(vec3(abs(q.x),q.yz),vec3(.34,-.62,0),vec3(.48,-.90,0),.08),8.,0.); vec3 z=vec3(0,0,.17); U(h,min(cap(q,z,z+.50*vec3(sin(x),cos(x),0),.045),cap(q,z,z+.32*vec3(sin(x/12.),cos(x/12.),0),.06)),3.2,0.); float a=atan(q.x,q.y), k=6.2832/12.; a=mod(a+k*.5,k)-k*.5; float r=length(q.xy); U(h,box(vec3(r*sin(a),r*cos(a)-.54,q.z-.13),vec3(.022,.05,.02),.01),3.2,0.); }
#endif
#ifdef K_BRAIN
void BRAIN(vec3 q,float x,inout vec3 h){ vec3 m=vec3(abs(q.x)-.26,q.yz); float d=smin(ell(m,vec3(.44,.52,.68)),ell(q-vec3(0,-.36,-.42),vec3(.34,.24,.28)),.1); float g=sin(q.x*13.+3.*sin(q.y*6.))*sin(q.y*12.+3.*sin(q.z*6.))+.7*sin(q.z*13.+3.*sin(q.x*5.)); U(h,(d+.035*g)*.6,10.,0.); U(h,cap(q,vec3(0,-.4,-.1),vec3(0,-.85,-.2),.13),9.,0.); }
#endif
#ifdef K_CROWN
void CROWN(vec3 q,float x,inout vec3 h){ float a=atan(q.x,q.z), k=6.2832/6., r=length(q.xz); float b=mod(a+k*.5,k)-k*.5; float top=.02+.52*(1.-abs(b)/(k*.5)); float d=max(max(abs(r-.62-.12*q.y)-.05,q.y-top),-.42-q.y); U(h,d*.6,28.5,0.); vec3 p=vec3(r*sin(b),q.y,r*cos(b)); U(h,length(p-vec3(0,.60,.69))-.10,8.,0.); U(h,length(p-vec3(0,-.16,.66))-.10,8.,0.); }
#endif
#ifdef K_PLANE
void PLANE(vec3 q,float x,inout vec3 h){ U(h,ell(q,vec3(.27,.27,.95)),16.,0.); U(h,box(q-vec3(0,-.04,.12),vec3(1.05,.045,.24),.04),8.,0.); U(h,box(q-vec3(0,.05,-.80),vec3(.42,.035,.14),.03),8.,0.); U(h,box(q-vec3(0,.26,-.80),vec3(.035,.25,.15),.03),8.,0.); U(h,ell(q-vec3(0,.17,.38),vec3(.17,.17,.27)),30.,0.); vec3 p=q-vec3(0,0,.99); p.xy=rot(x)*p.xy; U(h,min(box(p,vec3(.42,.055,.02),.02),length(p)-.09),17.,0.); }
#endif
#ifdef K_CAR
void CAR(vec3 q,float x,inout vec3 h){ U(h,box(q-vec3(0,-.10,0),vec3(.50,.23,.98),.12),6.,0.); U(h,box(q-vec3(0,.24,-.08),vec3(.42,.24,.52),.12),30.,0.); U(h,box(q-vec3(0,.47,-.08),vec3(.41,.05,.47),.04),6.,0.); U(h,box(q-vec3(0,.58,-.08),vec3(.20,.08,.08),.03),5.,0.); vec3 w=vec3(abs(q.x)-.48,q.y+.36,abs(q.z)-.60); U(h,cyl(w.yxz,.23,.10,.04),3.2,0.); U(h,cyl(w.yxz,.11,.12,.02),19.,0.); U(h,length(vec3(abs(q.x)-.30,q.y+.02,q.z-.96))-.10,5.,0.); U(h,box(q-vec3(0,-.20,.98),vec3(.30,.05,.03),.02),19.,0.); }
#endif
#ifdef K_WORM
void WORM(vec3 q,float x,inout vec3 h){ float d=9.; vec3 a=vec3(-.95,-.35,0); for(int i=1;i<7;i++){ float s=float(i)/6.; vec3 b=vec3(-.95+1.5*s,-.35+.28*sin(s*9.-x)+.55*s*s,.12*cos(s*8.-x)); d=smin(d,cap(q,a,b,.17+.015*sin(s*40.)),.04); a=b; } d=smin(d,length(q-a-vec3(.06,.10,0))-.24,.08); U(h,d,10.,0.); eyes2(q-a-vec3(.08,.18,.12),vec3(.10,0,.06),.085,h); }
#endif
#ifdef K_FLOWER
void FLOWER(vec3 q,float x,inout vec3 h){ U(h,cap(q,vec3(0,-1.,0),vec3(.05*sin(q.y*3.),.25,0),.055),29.5,0.); U(h,ell(q-vec3(.22,-.55,0),vec3(.24,.06,.11)),29.5,0.); vec3 p=q-vec3(0,.42,0); if(x>.5){ float d=length(p)-.36; float a=atan(p.x,p.z)*7., b=acos(clamp(p.y/max(length(p),.01),-1.,1.))*7.; U(h,(d-.10*abs(sin(a)*sin(b)))*.6,5.,0.); } else { float a=atan(p.x,p.y), k=6.2832/8.; a=mod(a+k*.5,k)-k*.5; float r=length(p.xy); U(h,ell(vec3(r*sin(a),r*cos(a)-.40,p.z),vec3(.15,.25,.08)),29.,0.); U(h,length(p*vec3(1,1,1.3)-vec3(0,0,.05))-.22,6.,0.); } }
#endif
#ifdef K_BOMB
void BOMB(vec3 q,float x,inout vec3 h){ U(h,length(q-vec3(0,-.15,0))-.68,17.,0.); U(h,cyl(q-vec3(0,.55,0),.20,.10,.03),19.,0.); U(h,cap(q,vec3(0,.6,0),vec3(.18,.86,0),.045),5.,0.); float a=atan(q.x-.2,q.y-.9); U(h,(length(q-vec3(.2,.9,0))-.12-.07*sin(a*6.+x*20.))*.6,28.,0.); eyes2(q,vec3(.22,.0,.56),.16,h); }
#endif
#ifdef K_ROCKET
void ROCKET(vec3 q,float x,inout vec3 h){ U(h,ell(q-vec3(0,.08,0),vec3(.36,.90,.36)),16.,0.); U(h,max(ell(q-vec3(0,.08,0),vec3(.375,.915,.375)),.56-q.y),8.,0.); U(h,cylz(q-vec3(0,.22,.32),.17,.05,.03),28.5,0.); U(h,cylz(q-vec3(0,.22,.34),.12,.06,.03),30.,0.); float a=atan(q.x,q.z), k=6.2832/3.; a=mod(a+k*.5,k)-k*.5; float r=length(q.xz); vec3 p=vec3(r*sin(a),q.y,r*cos(a)); U(h,box(p-vec3(0,-.58,.40),vec3(.04,.26-.2*(p.z-.4),.18),.03),8.,0.); U(h,cone(q,vec3(0,-.80,0),vec3(.05*sin(x*17.),-1.25-.15*sin(x*23.),0),.20,.03),28.,0.); }
#endif
#ifdef K_BOOK
void BOOK(vec3 q,float x,inout vec3 h){ vec3 m=vec3(abs(q.x),q.yz); vec3 a=m; a.xz=rot(-x)*a.xz; U(h,box(a-vec3(.47,0,-.03),vec3(.48,.66,.03),.02),7.,0.); U(h,box(a-vec3(.44,0,.05),vec3(.43,.60,.06),.02),mod(floor(a.y*11.),2.)<1.&&abs(a.x-.44)<.30&&a.z>.10&&abs(a.y)<.46?17.:16.,0.); vec3 b=q; b.xz=rot(-1.57+1.1*sin(x*0.+uT*6.))*b.xz; }
#endif
#ifdef K_DIE
void DIE(vec3 q,float x,inout vec3 h){ U(h,box(q,vec3(.62),.12),16.,0.); vec3 a=abs(q); vec2 p; float n; if(a.z>a.x&&a.z>a.y){ p=q.xy; n=q.z>0.?5.:2.; } else if(a.x>a.y){ p=q.yz; n=q.x>0.?3.:4.; } else { p=q.xz; n=q.y>0.?6.:1.; } float d=9.; vec2 b=abs(p); if(n==1.||n==5.||n==3.) d=length(p); if(n==4.||n==5.||n==6.) d=min(d,length(b-.32)); if(n==2.||n==3.) d=min(d,min(length(p-.32),length(p+.32))); if(n==6.) d=min(d,length(b-vec2(.32,0))); if(d<.12&&h.x<.05) h.y=n==1.?8.:3.2; }
#endif
#ifdef K_CHEST
void CHEST(vec3 q,float x,inout vec3 h){ U(h,box(q-vec3(0,-.30,0),vec3(.80,.36,.52),.05),4.,0.); U(h,box(vec3(abs(q.x)-.52,q.y+.30,q.z),vec3(.07,.38,.54),.03),28.5,0.); vec3 a=q-vec3(0,.08,-.52); a.yz=rot(-x)*a.yz; a-=vec3(0,0,.52); U(h,max(length(a.yz)-.53,max(abs(a.x)-.80,-a.y))-.0,4.,0.); U(h,max(length(a.yz)-.56,max(abs(abs(a.x)-.52)-.07,-a.y)),28.5,0.); U(h,box(q-vec3(0,-.02,.54),vec3(.11,.13,.05),.03),28.5,0.); U(h,smin(ell(q-vec3(0,.02,0),vec3(.70,.12+.25*min(x,1.),.42)),length(q-vec3(.25,.15*x,.1))-.2,.1),6.,0.); }
#endif
#ifdef K_DEMON
void DEMON(vec3 q,float x,inout vec3 h){ vec3 m=vec3(abs(q.x),q.yz); float d=smin(length(q-vec3(0,.18,0))-.56,cone(q,vec3(0,0,0),vec3(.18*sin(x),-.95,-.1),.48,.05),.2); d=smin(d,cap(m,vec3(.45,0,.1),vec3(.84,.24+.12*sin(x*2.),.28),.11),.1); U(h,d,29.,0.); U(h,smin(cone(m,vec3(.30,.60,0),vec3(.52,.92,0),.13,.02),length(m-vec3(.30,.60,0))-.12,.05),8.,0.); vec3 e=m-vec3(.21,.28,.45); U(h,max(length(e)-.17,dot(e.xy,vec2(-.45,.89))-.08),6.,0.); U(h,length(e-vec3(-.02,-.02,.13))-.07,3.2,0.); vec3 w=q-vec3(0,-.06,.50); w.y-=.8*w.x*w.x; float t=max(abs(w.x)-.30,abs(w.y)-.10); U(h,max(t,abs(w.z)-.12)*.7,fract(w.x*7.)<.5+.5*sign(w.y)*.3&&abs(w.y)>.02?16.:13.,0.); }
#endif
#ifdef K_UMBRELLA
void UMBRELLA(vec3 q,float x,inout vec3 h){ vec3 p=q-vec3(0,.05,0); float a=atan(q.x,q.z)+x, r=length(q.xz); float s=.05*abs(sin(a*4.)); float d=max(abs(length(p*vec3(1,1.15,1))-.92)-.025,.10-s-p.y); U(h,d*.8,mod(floor(a*4./3.14159),2.)<1.?8.:16.,0.); U(h,cap(q,vec3(0,.92,0),vec3(0,-.85,0),.04),19.,0.); vec3 k=q-vec3(.14,-.85,0); U(h,max(length(vec2(length(k.xy)-.14,k.z))-.05,k.y),4.,0.); }
#endif
#ifdef K_SPEAKER
void SPEAKER(vec3 q,float x,inout vec3 h){ U(h,box(q,vec3(.62,.95,.42),.06),17.,0.); vec3 a=q-vec3(0,-.32,.42), b=q-vec3(0,.48,.42); float p=x*.10; U(h,ringz(a,.45,.06),19.,0.); U(h,ell(a-vec3(0,0,-.05+p),vec3(.40,.40,.12)),4.,0.); U(h,length(a-vec3(0,0,.04+p))-.15,3.2,0.); U(h,ringz(b,.25,.05),19.,0.); U(h,ell(b-vec3(0,0,p*.6),vec3(.21,.21,.09)),4.,0.); }
#endif
#ifdef K_TROPHY
void TROPHY(vec3 q,float x,inout vec3 h){ float r=length(q.xz); float d=max(r-.50+.55*max(.25-q.y,0.)*max(.25-q.y,0.)*3.,abs(q.y-.35)-.45); d=max(d,-(length((q-vec3(0,.85,0))*vec3(1,.7,1))-.40)); vec3 k=vec3(abs(q.x)-.55,q.y-.42,q.z); d=min(d*.8,ringz(k,.21,.06)); d=min(d,cone(q,vec3(0,-.1,0),vec3(0,-.55,0),.10,.16)); U(h,d,28.5,0.); U(h,box(q-vec3(0,-.75,0),vec3(.36,.18,.30),.04),4.,0.); U(h,box(q-vec3(0,-.75,.30),vec3(.2,.08,.02),.01),28.5,0.); }
#endif
#ifdef K_FLAME
void FLAME(vec3 q,float x,inout vec3 h){ q.x+=.13*sin(q.y*4.-x*5.)*(q.y+.6); q.z+=.08*cos(q.y*4.5-x*6.)*(q.y+.6); float d=smin(length(q-vec3(0,-.38,0))-.48,cone(q,vec3(0,-.25,0),vec3(0,.92,0),.38,.02),.1); d=smin(d,cone(q,vec3(.3,-.3,0),vec3(.42,.38,0),.2,.02),.08); d=smin(d,cone(q,vec3(-.3,-.3,0),vec3(-.44,.24,0),.2,.02),.08); U(h,d*.8,28.,0.); U(h,smin(length(q-vec3(0,-.42,.22))-.32,cone(q,vec3(0,-.3,.22),vec3(0,.25,.2),.24,.02),.1)*.8,6.,0.); }
#endif
#ifdef K_DROP
void DROP(vec3 q,float x,inout vec3 h){ U(h,smin(length(q-vec3(0,-.25,0))-.50,cone(q,vec3(0,-.05,0),vec3(0,.85,0),.38,.02),.12)*.9,30.,0.); }
#endif
#ifdef K_HAND
void HAND(vec3 q,float x,inout vec3 h){ float d=box(q-vec3(0,-.10,0),vec3(.36,.36,.17),.15); for(int i=0;i<4;i++){ float y=.17-.18*float(i); d=smin(d,cap(q,vec3(.22,y,.12),vec3(-.22,y,.20),.105),.03); } d=smin(d,cap(q,vec3(.12,.18,.02),vec3(.10,.78+.05*sin(x*8.),.02),.135),.10); U(h,d,1.,0.); U(h,cyl((q-vec3(.0,-.58,0)),.30,.13,.05),7.,0.); }
#endif
#ifdef K_BUBBLE
void BUBBLE(vec3 q,float x,inout vec3 h){ float d=ell(q-vec3(0,.15,0),vec3(.92,.58,.17)); d=smin(d,cone(q,vec3(-.30,-.20,0),vec3(-.58,-.82,0),.17,.02),.08); U(h,d*.9,16.,0.); for(int i=-1;i<2;i++){ float b=.09*max(0.,sin(x*9.-float(i)*1.1)); U(h,length(q-vec3(float(i)*.36,.15+b,.17))-.115,8.,0.); } }
#endif
#ifdef K_TRAP
void TRAP(vec3 q,float x,inout vec3 h){ U(h,box(q-vec3(0,-.35,0),vec3(.62,.07,.95),.02),4.,0.); vec3 a=q-vec3(0,-.24,0); a.yz=rot(x)*a.yz; vec3 b=vec3(abs(a.x),a.yz); U(h,min(cap(b,vec3(.48,0,0),vec3(.48,0,.80),.05),cap(b,vec3(0,0,.80),vec3(.48,0,.80),.05)),19.,0.); U(h,cyl((q-vec3(0,-.22,0)).yxz,.11,.50,.02),19.,0.); vec3 c=q-vec3(0,-.10,.42); float w=max(box(c,vec3(.30,.17,.22),.02),dot(c.xz,vec2(.6,.8))-.14); w=max(w,-(length(c-vec3(.05,.12,.10))-.09)); U(h,w,6.,0.); }
#endif
#ifdef K_ANVIL
void ANVIL(vec3 q,float x,inout vec3 h){ float d=box(q-vec3(0,.28,0),vec3(.62,.20,.30),.05); d=min(d,cone(q,vec3(-.55,.30,0),vec3(-1.05,.38,0),.18,.03)); d=smin(d,box(q-vec3(0,-.12,0),vec3(.26,.30,.20),.05),.10); d=smin(d,box(q-vec3(0,-.45,0),vec3(.56,.13,.34),.04),.10); U(h,d,17.,0.); }
#endif
#ifdef K_EIGHTBALL
void EIGHTBALL(vec3 q,float x,inout vec3 h){ float d=length(q)-.80, id=3.2; if(q.z>0.){ float r=length(q.xy); if(r<.42) id=16.; float e=min(abs(length(q.xy-vec2(0,.13))-.095),abs(length(q.xy+vec2(0,.12))-.125)); if(e<.036) id=3.2; } U(h,d,id,0.); }
#endif
#ifdef K_FAN
void FAN(vec3 q,float x,inout vec3 h){ vec3 p=q-vec3(0,.18,0); U(h,min(ringz(p-vec3(0,0,.12),.72,.045),ringz(p+vec3(0,0,.12),.72,.045)),19.,0.); vec3 b=p; b.xy=rot(x)*b.xy; float a=atan(b.x,b.y), k=6.2832/4.; a=mod(a+k*.5,k)-k*.5; float r=length(b.xy); vec3 c=vec3(r*sin(a),r*cos(a),b.z); c.xz=rot(.5)*c.xz; U(h,ell(c-vec3(0,.36,0),vec3(.21,.30,.035)),30.,0.); U(h,length(p*vec3(1,1,.8))-.14,8.,0.); U(h,cap(q,vec3(0,-.55,-.05),vec3(0,-.82,-.05),.07),19.,0.); U(h,cyl(q-vec3(0,-.88,0),.42,.06,.03),8.,0.); }
#endif
#ifdef K_SKULL
void SKULL(vec3 q,float x,inout vec3 h){ vec3 m=vec3(abs(q.x),q.yz); float d=smin(length(q-vec3(0,.18,-.03))-.62,box(q-vec3(0,-.32,.12),vec3(.32,.20,.30),.10),.14); d=max(d,-(length(m-vec3(.24,.10,.50))-.20)); d=max(d,-(length((m-vec3(0,-.14,.62))*vec3(1.6,1,1))-.12)); U(h,d*.9,16.,0.); vec3 j=q-vec3(0,-.60-.18*x,.14); U(h,box(j,vec3(.27,.10,.26),.07),16.,0.); U(h,length(m-vec3(.24,.10,.44))-.10,8.,0.); }
#endif
#ifdef K_COOKIE
void COOKIE(vec3 q,float x,inout vec3 h){ float d=cylz(q,.78,.13,.09); d=max(d,-(length(q-vec3(.62,.52,0))-.34*min(1.,x*9.))); U(h,d,28.,0.); for(int i=0;i<7;i++){ float a=float(i)*2.4, r=.15+.075*float(i); vec3 c=vec3(r*cos(a),r*sin(a),.14); U(h,length(q-c)-.09,2.,0.); } }
#endif
#ifdef K_FISH
void FISH(vec3 q,float x,inout vec3 h){ q.z+=.14*sin(q.x*3.+x)*(.5-q.x*.5); float d=ell(q-vec3(.12,0,0),vec3(.66,.38,.24)); U(h,d,30.,0.); float t=max(abs(q.y)-.10-.60*max(-q.x-.55,0.),max(abs(q.z)-.05,abs(q.x+.76)-.22)); U(h,t*.75-.02,28.,0.); U(h,ell(q-vec3(.05,.42,0),vec3(.28,.17,.05)),28.,0.); U(h,length(vec3(q.x-.46,q.y-.10,abs(q.z)-.17))-.11,3.,0.); U(h,length(vec3(q.x-.49,q.y-.10,abs(q.z)-.24))-.06,3.2,0.); }
#endif
#ifdef K_SNOW
void SNOW(vec3 q,float x,inout vec3 h){ float a=atan(q.x,q.y), k=6.2832/6.; a=mod(a+k*.5,k)-k*.5; float r=length(q.xy); vec3 p=vec3(abs(r*sin(a)),r*cos(a),q.z); float d=cap(p,vec3(0),vec3(0,.92,0),.07); d=min(d,min(cap(p,vec3(0,.45,0),vec3(.24,.68,0),.06),cap(p,vec3(0,.22,0),vec3(.16,.36,0),.06))); U(h,d,30.,0.); }
#endif
#ifdef K_GLOBE
void GLOBE(vec3 q,float x,inout vec3 h){ vec3 p=q; p.xz=rot(x)*p.xz; float n=sin(p.x*4.+1.)*sin(p.y*3.5+.5)+sin(p.z*4.6+2.)*sin(p.x*2.+p.y*3.); U(h,(length(q)-.78-.04*smoothstep(.12,.3,n))*.8,n>.22?29.5:7.,0.); vec3 r=q; r.xy=rot(.4)*r.xy; U(h,length(vec2(length(r.xz*vec2(1.,1.))-1.02,r.y))-.035,28.5,0.); }
#endif
#ifdef K_TRAIN
void TRAIN(vec3 q,float x,inout vec3 h){ U(h,box(q-vec3(0,.05,-.4),vec3(.60,.78,1.4),.14),19.,0.); U(h,box(q-vec3(0,.32,.98),vec3(.46,.26,.06),.05),30.,0.); U(h,box(q-vec3(0,-.10,1.0),vec3(.60,.06,.04),.02),8.,0.); U(h,cylz(q-vec3(0,.70,.99),.13,.05,.02),6.,0.); U(h,length(vec3(abs(q.x)-.38,q.y+.36,q.z-.98))-.11,5.,0.); U(h,box(vec3(q.x,q.y-.30,mod(q.z+2.,.62)-.31),vec3(.62,.20,.20),.03),30.,0.); U(h,box(q-vec3(0,-.78,-.4),vec3(.48,.10,1.3),.04),17.,0.); }
#endif
#ifdef K_EYE
void EYE(vec3 q,float x,inout vec3 h){ U(h,length(q)-.78,3.,0.); vec3 p=q; p.xz=rot(.55*sin(x))*p.xz; vec3 d=normalize(p); if(d.z>.80&&h.y==3.) h.y=d.z>.935?3.2:(d.z>.80?30.:3.); float l=max(length(q)-.86,-(q.y-.15-.9*max(0.,1.-6.*abs(fract(x*.23)-.5)*2.)*-1.)); U(h,max(length(q)-.86,.42-q.y),1.,0.); }
#endif
#ifdef K_TEETH
void TEETH(vec3 q,float x,inout vec3 h){ float o=.45*x; for(int s=-1;s<2;s+=2){ vec3 p=q; p.y*=float(s); p-=vec3(0,.10+o*.5,0); p.yz=rot(float(1)*-o*.5)*p.yz; float R=length(p.xz*vec2(1.,.95)-vec2(0,-.25)); float g=max(max(abs(R-.62)-.13,abs(p.y-.24)-.16),-p.z-.45)-.05; U(h,g*.85,8.,0.); float a=atan(p.x,p.z+.25), k=.30; a=mod(a+k*.5,k)-k*.5; U(h,max(box(vec3(R*sin(a),p.y-.02,R*cos(a)-.64),vec3(.082,.15,.09),.04),-p.z-.4),16.,0.); } vec3 k=q-vec3(.92,0,-.2); U(h,min(cap(q,vec3(.6,0,-.2),vec3(.9,0,-.2),.05),tor(vec3(k.x,k.z,k.y),.13,.05)),28.5,0.); }
#endif
#ifdef K_BULB
void BULB(vec3 q,float x,inout vec3 h){ U(h,smin(length(q-vec3(0,.28,0))-.58,cone(q,vec3(0,0,0),vec3(0,-.45,0),.38,.24),.12),6.,0.); U(h,cyl(q-vec3(0,-.65,0),.25-.02*sin(q.y*45.),.20,.03),19.,0.); U(h,length(q-vec3(0,-.86,0))-.12,17.,0.); float a=atan(q.x,q.y-.28)+x*.3, k=6.2832/9.; a=mod(a+k*.5,k)-k*.5; float r=length(q.xy-vec2(0,.28)); U(h,cap(vec3(r*sin(a),r*cos(a),q.z),vec3(0,.78,0),vec3(0,.92,0),.045),28.,0.); }
#endif
#ifdef K_BANANA
void BANANA(vec3 q,float x,inout vec3 h){ vec3 p=q-vec3(0,.65,0); float a=atan(p.x,-p.y); float r=length(p.xy); float R=.95, w=.24*sqrt(max(0.,1.-a*a*.92))+.03; U(h,max(length(vec2(r-R,p.z))-w,abs(a)-1.05)*.8,6.,0.); U(h,cap(q,vec3(.80,.18,0),vec3(.92,.42,0),.06),2.,0.); }
#endif
#ifdef K_GIFT
void GIFT(vec3 q,float x,inout vec3 h){ U(h,box(q-vec3(0,-.2,0),vec3(.60,.52,.60),.04),8.,0.); U(h,box(q-vec3(0,.36+x,0),vec3(.68,.12,.68),.04),8.,0.); U(h,min(box(q-vec3(0,-.2,0),vec3(.12,.53,.62),.02),min(box(q-vec3(0,-.2,0),vec3(.62,.53,.12),.02),min(box(q-vec3(0,.36+x,0),vec3(.13,.14,.70),.02),box(q-vec3(0,.36+x,0),vec3(.70,.14,.13),.02)))),6.,0.); vec3 b=vec3(abs(q.x)-.26,q.y-.66-x,q.z); b.xy=rot(.4)*b.xy; U(h,length(vec2(length(b.xy*vec2(1.,1.35))-.20,b.z))-.075,6.,0.); }
#endif
#ifdef K_SIGN
void SIGN(vec3 q,float x,inout vec3 h){ U(h,cyl(q-vec3(0,-.35,0),.07,.65,.02),19.,0.); vec3 p=q-vec3(0,.42,.06); vec2 e=abs(p.xy); float d=max(max(e.x,e.y),(e.x+e.y)*.74)-.52; U(h,max(d,abs(p.z)-.05),16.,0.); U(h,max(d+.06,abs(p.z)-.07),8.,0.); U(h,box(p-vec3(0,0,.07),vec3(.32,.09,.03),.02),16.,0.); }
#endif
#ifdef K_TRASH
void TRASH(vec3 q,float x,inout vec3 h){ float r=length(q.xz), a=atan(q.x,q.z); float R=.50+.09*q.y; U(h,max(r-R-.022*sin(a*18.),abs(q.y+.18)-.62)*.8,19.,0.); vec3 l=q-vec3(-.5,.50,0); l.xy=rot(-x)*l.xy; l-=vec3(.5,.06,0); U(h,cyl(l,.64,.06,.04),19.,0.); U(h,ringz(l-vec3(0,.08,0),.13,.04),17.,0.); U(h,smin(length(q-vec3(.1,.42,.1))-.28,length(q-vec3(-.2,.42,0))-.25,.1),29.5,0.); }
#endif
#ifdef K_PAD
void PAD(vec3 q,float x,inout vec3 h){ vec3 m=vec3(abs(q.x),q.yz); float d=smin(box(q-vec3(0,.12,0),vec3(.62,.28,.14),.12),cone(m,vec3(.58,.08,0),vec3(.74,-.46,.02),.27,.18),.14); U(h,d,17.,0.); U(h,min(box(q-vec3(-.52,.18,.18),vec3(.17,.055,.05),.02),box(q-vec3(-.52,.18,.18),vec3(.055,.17,.05),.02)),5.,0.); vec3 b=q-vec3(.52,.18,.19); U(h,length(b-vec3(0,.13,0))-.07,6.,0.); U(h,length(b+vec3(0,.13,0))-.07,29.5,0.); U(h,length(b-vec3(.13,0,0))-.07,8.,0.); U(h,length(b+vec3(.13,0,0))-.07,30.,0.); U(h,cylz(vec3(abs(q.x)-.22,q.y+.10,q.z-.20),.13,.07,.04),19.,0.); }
#endif
#ifdef K_NOTE
void NOTE(vec3 q,float x,inout vec3 h){ vec3 a=q; a.x=abs(a.x)-.42; float d=min(cap(vec3(a.x-.14,a.y,a.z),vec3(0,-.5,0),vec3(0,.70,0),.065),9.); vec3 b=vec3(a.x+.03,q.y+.55,q.z); b.xy=rot(sign(q.x)*.35)*b.xy; d=min(d,ell(b,vec3(.25,.19,.15))); vec3 c=q; if(q.x<0.) { d=min(cap(q,vec3(-.28,-.5,0),vec3(-.28,.62,0),.065),ell(q-vec3(-.45,-.55,0),vec3(.25,.19,.15))); } else d=min(cap(q,vec3(.62,-.36,0),vec3(.62,.80,0),.065),ell(q-vec3(.45,-.41,0),vec3(.25,.19,.15))); d=min(d,min(cap(q,vec3(-.28,.62,0),vec3(.62,.80,0),.11),cap(q,vec3(-.28,.40,0),vec3(.62,.58,0),.08))); U(h,d,29.,0.); }
#endif
#ifdef K_CAP
void CAP(vec3 q,float x,inout vec3 h){ U(h,max(ell(q-vec3(0,-.22,0),vec3(.52,.42,.52)),q.y-.02),17.,0.); vec3 p=q-vec3(0,.04,0); p.xz=rot(.785)*p.xz; U(h,box(p,vec3(.66,.045,.66),.02),17.,0.); U(h,cap(q,vec3(0,.10,0),vec3(.66,.06,.35),.03),28.5,0.); U(h,cone(q,vec3(.66,.06,.35),vec3(.70+.05*sin(x*6.),-.45,.37),.04,.09),28.5,0.); }
#endif
#ifdef K_SAUCER
void SAUCER(vec3 q,float x,inout vec3 h){ U(h,ell(q,vec3(.98,.24,.98)),19.,0.); U(h,ell(q-vec3(0,.16,0),vec3(.45,.42,.45)),30.,0.); float a=atan(q.x,q.z)+x, k=6.2832/9.; a=mod(a+k*.5,k)-k*.5; float r=length(q.xz); U(h,length(vec3(r*sin(a),q.y+.06,r*cos(a)-.82))-.085,6.,0.); }
#endif
#ifdef K_TORNADO
void TORNADO(vec3 q,float x,inout vec3 h){ q.x+=.12*sin(q.y*4.+x); float R=.14+.62*pow(clamp(q.y*.5+.5,0.,1.),1.4); float a=atan(q.x,q.z); float d=max(length(q.xz)-R-.05*sin(q.y*18.+a+x*4.),abs(q.y)-.95); U(h,d*.6,19.,0.); eyes2(q,vec3(.17,.45,.52),.13,h); }
#endif
void prop(int i,vec3 q,float x,inout vec3 h);
#ifdef K_BURGER
void BURGER(vec3 q,float x,inout vec3 h){ float a=atan(q.x,q.z), r=length(q.xz); U(h,cyl(q-vec3(0,-.62,0),.98,.05,.04),16.,0.); U(h,length(vec2(r-.92,q.y+.56))-.06,7.,0.); vec3 b=q-vec3(0,-.02-.05*x,0); U(h,cyl(b-vec3(0,-.42,0),.62,.12,.10),28.,0.); U(h,cyl(b-vec3(0,-.20,0),.68,.10,.09),2.,0.); U(h,cyl(b-vec3(0,-.07+.05*sin(a*4.),0),.70,.035,.02)*.8,6.,0.); U(h,cyl(b-vec3(0,.02+.05*sin(a*9.),0),.74,.04,.03)*.7,29.5,0.); U(h,cyl(b-vec3(0,.10,0),.60,.05,.04),8.,0.); vec3 t=b-vec3(0,.16+.10*x,0); U(h,max(ell(t,vec3(.68,.52,.68)),-t.y),28.,0.); for(int i=0;i<9;i++){ float k=float(i)*2.4, z=.12+.055*float(i); vec3 c=vec3(z*cos(k),0,z*sin(k)); c.y=.52*sqrt(1.-z*z/.4624); U(h,ell(t-c,vec3(.06,.03,.045)),5.,0.); } }
#endif
#ifdef K_CARD
void CARD(vec3 q,float x,inout vec3 h){ for(int i=0;i<3;i++){ vec3 p=q-vec3(0,-.75,.07*float(i)-.07); float a=(float(i)-1.)*(.30+.12*x); p.xy=rot(-a)*p.xy; p.y-=.85; float d=box(p,vec3(.42,.62,.025),.02); float id=16.; vec2 m=vec2(abs(p.x),p.y); if(i==1){ if(abs(m.x)+abs(m.y)<.24) id=8.; } else { vec2 k=vec2(abs(p.x)-.09,p.y-.05); float c=min(length(k)-.10,max(abs(p.x)+.55*(p.y+.22),-(p.y+.24))-.10*0.-.20); if(i==0){ if(min(length(vec2(abs(p.x)-.10,p.y+.03))-.10,length(p.xy-vec2(0,.12))-.10)<0.||(abs(p.x)<.035&&p.y<0.&&p.y>-.24)) id=17.; } else if(length(k)<.10||(abs(p.x)*.9<.17*(p.y+.24)/.29&&p.y<.03&&p.y>-.24)) id=8.; } vec2 g=abs(p.xy)-vec2(.31,.50); if(max(abs(g.x),abs(g.y))<.055) id=i==0?17.:8.; U(h,d,id,0.); } }
#endif
