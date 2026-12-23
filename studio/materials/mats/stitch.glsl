#define SHADOW
//== WORLD
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); float hl=max(abs(p.x)-2.2,0.); U(r,(p.y-.35*hl*(.6+.4*sin(w.z*.7+p.x)))*.8,21.,70.);
  float i=floor(w.z/3.2), f=w.z-(i+.5)*3.2, s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-3.1-k*.6,p.y-.3,f); 
  if(k<.45){ U(r,box(q-vec3(0,.6,0),vec3(.62,.6,.5),.02),31.+floor(k*9.)*.1,71.); vec3 h=q-vec3(0,1.2,0); U(r,max(dot(vec2(abs(h.x),h.y),vec2(.707))-.58,max(-h.y,abs(h.z)-.58)),32.,71.); U(r,box(q-vec3(0,.35,.5),vec3(.15,.35,.05),.01),33.,71.); U(r,box(vec3(abs(q.x)-.38,q.y-.75,q.z-.5),vec3(.11,.13,.05),.01),34.,71.); }
  else { U(r,cap(q,vec3(0,0,0),vec3(0,.6,0),.1),33.,71.); for(int j=0;j<3;j++){ vec3 h=q-vec3(0,.6+.5*float(j),0); float R=.72-.18*float(j); U(r,max((length(h.xz)-R+h.y*R/.75)*.72,-h.y),35.+.2*float(j),71.); } }
  { float g=1.05; float e=floor(w.z/g); vec3 h=vec3(abs(p.x)-1.75-.3*h1(e+s*9.),p.y,w.z-(e+.5)*g); float z=h1(e*3.+s); U(r,cap(h,vec3(0,0,0),vec3(0,.3,0),.03),35.,72.); U(r,ell(h-vec3(0,.42,0),vec3(.13,.17,.13)),36.+floor(z*3.)*.2,72.); }
}
//== LOOK
vec3 col(vec2 px,out float bare){ G g=at(px); bare=0.; vec3 c; vec3 d=dir(px);
  if(g.id<.5){ // the cloth shows; clouds and a few stars are sewn on
    vec2 q=vec2(atan(d.x,-d.z)*2.4+uT*.02,d.y*2.4); float n=fb(vec2(q.x*1.5,q.y*3.2)); bare=1.; c=hex(0x20a39e); if(n>.60&&q.y>.15){ bare=0.; c=n>.66?hex(0xffffff):hex(0xc9ecea); } return c; }
  c=paint(g.id,g.ex); if(g.id>=31.&&g.id<32.) { float k=floor(fract(g.id)*10.+.5); c=k<1.?hex(0xffd7a8):k<2.?hex(0xf7a6b8):hex(0xfff1cf); } if(g.id==32.) c=hex(0xd6362b); if(g.id==33.) c=hex(0x7a4522); if(g.id==34.) c=hex(0xffcf3a); if(g.id>=35.&&g.id<36.) c=mix(hex(0x0f6b4a),hex(0x3aa65a),fract(g.id)*2.); if(g.id>=36.) c=g.id<36.1?hex(0xff5b7f):g.id<36.3?hex(0xffc832):hex(0xf2603a);
  if(g.id>=21.&&g.id<22.){ float s=abs(g.L.x); float w=g.L.z; c=s<1.45?mix(hex(0xe9b872),hex(0xd99a52),step(.5,fract(w*.55+.12*sin(g.L.x*3.)))):mix(hex(0x5cb85a),hex(0x3f9a4f),step(.5,fract(w*.4+g.L.x*.3))); if(abs(s-1.45)<.06) c=hex(0xfff0cf); }
  if(g.id==20.||g.id==23.||g.id==27.||(g.id>23.&&g.id<27.)){ // the ball is a clock at ten to seven
    vec3 q=g.L; if(g.id==20.){ vec3 e=(uCo+d*g.t-uBall.xyz)/uBall.w; float R=length(e.xy); c=hex(0xfff3d6); if(R>.84) c=hex(0xd6362b); float a=atan(e.x,e.y); if(R>.66&&R<.8&&abs(a)>1.4&&abs(fract(a*12./6.2832+.5)-.5)<.12) c=hex(0x1f2c56); 
      float m=radians(300.), h=radians(205.); vec2 md=vec2(sin(m),cos(m)), hd=vec2(sin(h),cos(h)); float x; x=dot(e.xy,md); if(false&&x<.72&&abs(dot(e.xy,vec2(md.y,-md.x)))<.045) c=hex(0x1f2c56); x=dot(e.xy,hd); if(false&&x<.5&&abs(dot(e.xy,vec2(hd.y,-hd.x)))<.06) c=hex(0x1f2c56); } }
  if(g.id==22.) c=g.ex>.6?hex(0xe5243b):hex(0xffc21c); if(g.id==22.5) c=hex(0x1f2c56);
  float l=dot(g.n,LD)*.55+.45; l*=mix(.45,1.,g.sh); if(g.id<22.||g.id>=23.) c*=l>.62?1.12:l>.34?.80:.50; else c*=1.08; return c; }
void main(){ IR=ivec2(uR); float S=uR.y/1920.; vec2 px=gl_FragCoord.xy; if(maskHide(px/S)) discard; float C=9.*S; vec2 id=floor(px/C), f=fract(px/C)-.5; float br; vec3 c=col((id+.5)*C,br); G g=at((id+.5)*C);
  // aida cloth: a basket weave with a hole at every corner
  vec2 w=px/C*4.; float wv=.5+.5*sin(w.x*3.1416)*sin(w.y*3.1416)*.6; vec3 cl=hex(0x20a39e)*(.62+.35*wv)*(.92+.12*h2(floor(w))); if(br<.5) cl=c*.42*(.7+.3*wv); vec2 hc=abs(f); float hole=smoothstep(.30,.10,length(.5-hc)); cl*=1.-.72*hole; vec3 o=cl;
  if(br<.5){ // two strands across each other, the later one on top; both catch the light along their length
    float J=(h2(id)-.5)*.10; vec2 a=vec2(f.x+f.y,f.x-f.y)*.7071+J*.5; float ht=.175, L=.66; float lay=h2(id+3.); c*=.90+.22*lay;
    float s1=abs(a.y)/ht, s2=abs(a.x)/ht; o*=1.-.55*max(smoothstep(1.7,.9,s1),smoothstep(1.7,.9,s2));
    if(s1<1.&&abs(a.x)<L){ float z=sqrt(1.-s1*s1), tw=.82+.18*sin((a.x*3.+a.y*4.)*9.); o=c*(.36+.62*z)*tw*(1.-.45*smoothstep(1.9,1.,s2))*(1.-.5*smoothstep(.42,.66,abs(a.x))); o+=c*.18*pow(z,6.); }
    if(s2<1.&&abs(a.y)<L){ float z=sqrt(1.-s2*s2), tw=.82+.18*sin((a.y*3.-a.x*4.)*9.); float k=(a.x>0.?.86:1.08); o=c*(.40+.72*z)*tw*k*(1.-.55*smoothstep(.42,.66,abs(a.y))); o+=(c*.5+.10)*.42*pow(z,9.)*smoothstep(.45,.0,abs(a.y)); } 
    // back stitch: a dark thread where one part ends
    float e=0.; vec2 q=(id+.5)*C; G r=at(q+vec2(C,0)), u=at(q+vec2(0,C)); vec2 z=f; if(g.id<30.||r.id<30.){ if(floor(r.id)!=floor(g.id)&&!(r.id>=3.&&r.id<4.&&g.id>=3.&&g.id<4.)) e=max(e,smoothstep(.15,.07,abs(.5-f.x))); if(floor(u.id)!=floor(g.id)&&!(u.id>=3.&&u.id<4.&&g.id>=3.&&g.id<4.)) e=max(e,smoothstep(.15,.07,abs(.5-f.y))); G lft=at(q-vec2(C,0)), dn=at(q-vec2(0,C)); if(floor(lft.id)!=floor(g.id)&&!(lft.id>=3.&&lft.id<4.&&g.id>=3.&&g.id<4.)) e=max(e,smoothstep(.15,.07,abs(.5+f.x))); if(floor(dn.id)!=floor(g.id)&&!(dn.id>=3.&&dn.id<4.&&g.id>=3.&&g.id<4.)) e=max(e,smoothstep(.15,.07,abs(.5+f.y))); }
    o=mix(o,hex(0x221a2c),e*.88); }
  vec2 q=px/uR; float sag=n2(q*vec2(5.,7.)); o*=.94+.14*sag; oC=vec4(tone(o*1.55),0); }
