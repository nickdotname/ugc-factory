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
// a thread wherever a slow noise crosses a level: thin, curling, never straight
float hairs(vec2 p,float n,float w){ float v=n2(p)*n; float d=abs(fract(v)-.5)/max(fwidth(v),1e-4); return smoothstep(w,w*.35,d); }
void main(){ IR=ivec2(uR); float S=uR.y/1920.; vec2 px=gl_FragCoord.xy; if(maskHide(px/S)) discard; vec2 q=px/S; vec3 d=dir(px); G g=at(px); vec3 o=wool(g,d); float id=g.id;
  vec2 T=id<.5?vec2(atan(d.x,-d.z),d.y)*3.:id>=21.&&id<22.?g.L.xz*.8:id==22.||id==22.5?g.L.xy*1.6:id==20.?vec2(atan(g.L.x,g.L.z)*1.3,g.L.y*1.6)*1.3:abs(g.L.z)<.12&&id<20.?g.L.xy+g.L.z:g.L.xy; T*=1.25;
  // the mat of wool: lumps, then long fibres over them, light and dark
  float lump=fb(T*9.+3.); o*=.78+.42*lump; bool bead=id==3.2||id==24.||id==3.5||id==23.5; float k=bead?.0:id<.5?.35:1.;
  o*=1.-.34*k*hairs(T*7.+vec2(3.,9.),9.,1.3); o*=1.-.24*k*hairs(T.yx*11.+vec2(31.,2.),8.,1.2); vec3 up=o*1.25+.045; o=mix(o,up*1.12,.62*k*hairs(T*8.+vec2(17.,5.),9.,1.25)); o=mix(o,up*1.05,.5*k*hairs(T.yx*13.+vec2(7.,40.),8.,1.1)); o=mix(o,up*.95,.45*k*hairs(T*18.+vec2(1.,70.),6.,1.1));
  // stray hairs leave the edge of whatever is nearer
  float far=99.; G z=g; for(int i=0;i<8;i++){ float a=float(i)*.7854+.3, R=(i%2==0?6.:14.)*S; G e=at(px+R*vec2(cos(a),sin(a))); if(e.t<g.t-.10&&e.t<far&&e.id>.5){ far=e.t; z=e; } }
  if(far<90.){ bool n6=false; for(int i=0;i<4;i++){ float a=float(i)*1.5708; if(at(px+5.*S*vec2(cos(a),sin(a))).t<g.t-.10) n6=true; } float h=max(hairs(q*.030,9.,1.15),max(hairs(q*.041+9.,8.,1.1),hairs(q.yx*.055+40.,7.,1.0))); if(n6) h=max(h,.35+.65*hairs(q*.09+5.,5.,1.4)); o=mix(o,wool(z,d)*1.12+.02,h*(n6?.95:.75)); }
  oC=vec4(tone(o*1.18),0); }
