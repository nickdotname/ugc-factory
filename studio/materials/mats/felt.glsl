#define SHADOW
#define AO
//== WORLD
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); float hl=max(abs(p.x)-1.7,0.); U(r,(p.y-.10*sin(w.z*1.9)*sin(p.x*1.3+1.)*step(0.,hl)*min(hl,1.)-.28*hl*(1.+.5*sin(w.z*.8+p.x*.6)))*.8,21.,70.); float i=floor(w.z/2.7), f=w.z-(i+.5)*2.7, s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-3.0-.6*k,p.y-.35,f); 
  if(k<.55){ U(r,cone(q,vec3(0),vec3(0,.8,0),.16,.11),31.,71.); float d=smin(length(q-vec3(0,1.35,0))-.62,min(length(q-vec3(.42,1.0,.1))-.42,length(q-vec3(-.42,1.05,0))-.42),.2); U(r,d,32.+.1*floor(k*8.),71.); }
  else { U(r,cone(q,vec3(0),vec3(0,.45,0),.2,.17),33.,72.); vec3 h=q-vec3(0,.5,0); U(r,max(ell(h,vec3(.62,.50,.62)),-h.y-.02),34.,72.); }
  { float g=4.2, e=floor(w.z/g), z=h1(e*7.+s); vec3 h=vec3(abs(p.x)-2.6-1.4*z,p.y-3.7-z,w.z-(e+.5)*g); float d=smin(length(h)-.5,smin(length(h-vec3(.55,-.08,0))-.36,length(h+vec3(.55,.1,0))-.38,.15),.15); U(r,d,35.,73.); }
}
#define LOCAL(p,h) (h.y==34.?vec3(p.x,p.y,p.z+uS):p+vec3(0,0,uS))
//== LOOK
vec3 wool(G g,vec3 d){ float id=g.id; vec3 bg=mix(hex(0xf7c9a6),hex(0x7fb7c9),sat(d.y*1.5+.25)); if(id<.5) return bg*(.92+.12*fb(vec2(atan(d.x,-d.z)*9.,d.y*22.)));
  vec3 b=paint(id,g.ex); b=mix(b,vec3(dot(b,vec3(.33))),.10); if(id==20.){ float s=sin(g.L.y*8.+3.*sin(g.L.x*2.5)+2.*g.L.z); b=mix(hex(0xe0503c),hex(0xf5b04a),smoothstep(-.2,.2,s)); } if(id==22.) b=g.ex>.6?hex(0xd8325a):hex(0xfff4e2); if(id==22.5) b=hex(0x7a1c3c); if(id==27.) b=hex(0x4a2616);
  if(id>=21.&&id<22.){ b=mix(hex(0x8fae5d),hex(0xa9c274),n2(g.L.xz*1.3)); if(abs(g.L.x)<1.45+.1*sin(g.L.z*1.5)) b=mix(hex(0xe6c79a),hex(0xd9b382),n2(g.L.xz*2.)); }
  if(id==31.) b=hex(0x8a5a38); if(id>=32.&&id<33.){ float k=fract(id); b=k<.15?hex(0x4f8f5a):k<.35?hex(0x7da84a):hex(0xe08a3c); } if(id==33.||id==35.) b=hex(0xfff3e2); if(id==34.){ float k; vec4 v=vorv(g.L*2.2,k); b=length(v.xyz)<.33?hex(0xfff3e2):hex(0xd2433a); }
  float nl=sat(dot(g.n,LD)*.6+.4); vec3 li=vec3(1.,.92,.80)*1.75*nl*mix(.35,1.,g.sh)+mix(vec3(.55,.42,.36),vec3(.62,.70,.82),g.n.y*.5+.5)*.70*mix(.45,1.,g.ao); float rim=pow(1.-sat(dot(g.n,-d)),2.2); vec3 c=b*li+(b*.55+.18)*rim*.55*g.ao; return mix(c,bg,smoothstep(8.,22.,g.t)); }
void main(){ IR=ivec2(uR); float S=uR.y/1920.; vec2 px=gl_FragCoord.xy; if(maskHide(px/S)) discard; vec2 q=px/S; G g0=at(px); vec3 o=vec3(0); float wt=0.; vec2 st=vec2(floor(uT*12.)*.0);
  // loose fibres: every pixel is mixed from places a few hairs away, along threads that curl; the edges go soft and hairy
  for(int i=0;i<5;i++){ float s=float(i)*7.3; vec2 a=q*(.045+.012*float(i))+s; float an=n2(a)*9.+float(i)*1.25; vec2 u=vec2(cos(an),sin(an)); float th=n2(vec2(dot(q,vec2(-u.y,u.x))*.42,dot(q,u)*.05)+s); float len=(3.+20.*pow(th,3.5)); vec2 e=px+u*len*S*(mod(float(i),2.)<1.?1.:-1.); G g=at(e); vec3 c=wool(g,dir(px)); float k=.35+1.4*th*th; float near=g.t<g0.t-.05?1.9:1.; c*=.72+.62*th; o+=c*k*near; wt+=k*near; }
  o/=wt; float h=n3(g0.L*(g0.id>=21.&&g0.id<22.?14.:46.)); float hr=n2(vec2(q.x*.5+q.y*.22,q.y*.09-q.x*.05)); o*=.80+.26*h+.18*hr; oC=vec4(tone(o*1.12),0); }
