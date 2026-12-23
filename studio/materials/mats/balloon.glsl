#define SHADOW
#define AO
//== WORLD
float heart(vec3 q){ q.x=abs(q.x); return smin(cap(q,vec3(.22,.24,0),vec3(.02,-.28,0),.24),length(q-vec3(.26,.22,0))-.28,.1); }
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); { float c=.62, i=floor(w.z/c), f=w.z-(i+.5)*c; float pin=.02*cos(p.x*5.5+i*2.); U(r,(length(vec2(f,p.y+.30))-.335+pin)*.85,21.+.1*mod(i,5.),70.); }
  float i=floor(w.z/2.9), f=w.z-(i+.5)*2.9, s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-2.9-.5*k,p.y,f); float cc=floor(k*50.); cc=mod(cc,5.)*.1;
  if(k<.4){ float d=cap(q,vec3(0,1.0,-.35),vec3(0,1.0,.35),.24); d=min(d,min(cap(vec3(abs(q.x),q.yz),vec3(.13,.2,.45),vec3(.13,.75,.42),.16),cap(vec3(abs(q.x),q.yz),vec3(.13,.2,-.45),vec3(.13,.75,-.42),.16))); d=min(d,cap(q,vec3(0,1.15,.5),vec3(0,1.6,.62),.15)); d=min(d,cap(q,vec3(0,1.78,.7),vec3(0,1.72,1.08),.17)); d=min(d,cap(vec3(abs(q.x),q.yz),vec3(.13,1.92,.58),vec3(.18,2.22,.5),.11)); d=min(d,cap(q,vec3(0,1.2,-.62),vec3(0,1.65,-.75),.09)); U(r,d*.92,31.+cc,71.); }
  else { U(r,cap(q,vec3(0),vec3(0,1.6,0),.015),40.,71.); vec3 h=(q-vec3(0,2.0+.12*sin(uT*3.+i),0))/1.3; float d=k<.7?heart(h):ell(h,vec3(.42,.52,.42)); U(r,d*1.2,31.+cc,71.); U(r,cone(q,vec3(0,1.42,0),vec3(0,1.52,0),.07,.02),31.+cc,71.); }
  { float g=2.3, e=floor(w.z/g), z=h1(e*7.+s); vec3 h=vec3(abs(p.x)-2.2-1.6*z,p.y-3.3-1.2*z-.15*sin(uT*2.+e),w.z-(e+.5)*g); U(r,ell(h,vec3(.40,.50,.40)),31.+.1*mod(e+2.,5.),73.); U(r,cap(h,vec3(0,-.5,0),vec3(.05,-1.5,0),.012),40.,73.); }
}
//== LOOK
vec3 cols(float k){ k=floor(k*10.+.5); return k<1.?hex(0xff4f8b):k<2.?hex(0xffc928):k<3.?hex(0x2fb9f2):k<4.?hex(0x9a5cf0):hex(0x3fd08c); }
vec3 env(vec3 r){ vec3 c=mix(hex(0xffc2dd)*.7,hex(0x9fe0ff),sat(r.y*.6+.5)); vec2 w=vec2(dot(r,normalize(vec3(.8,0,.6))),r.y); vec2 q=(vec2(dot(r,normalize(vec3(.75,.0,-.66))),r.y)-vec2(-.42,.55))/vec2(.24,.26); float in1=step(max(abs(q.x),abs(q.y)),1.)*step(.09,abs(q.x))*step(.08,abs(q.y)); c+=vec3(1.,.99,.95)*5.*in1; q=(vec2(r.x,r.y)-vec2(.55,-.15))/vec2(.10,.35); c+=vec3(1.)*1.6*smoothstep(1.1,.9,length(q)); return c; }
void main(){ IR=ivec2(uR); vec2 px=gl_FragCoord.xy; if(maskHide(px/uR.y*1920.)) discard; G g=at(px); vec3 d=dir(px), v=-d, n=g.n;
  vec3 bg=mix(hex(0xffd3e6),hex(0x4db8f0),sat(d.y*1.1+.25)); { vec2 q=vec2(atan(d.x,-d.z)*2.,d.y*2.3); float cl=smoothstep(.50,.62,fb(q*vec2(1.6,2.6)+vec2(uT*.05,0.))); bg=mix(bg,vec3(1.),cl*.7*smoothstep(-.1,.4,d.y)); }
  { vec2 q=px/uR.y*13.; q.y+=uT*1.6; vec2 c=floor(q), o=vec2(h2(c),h2(c+5.)); vec2 e=(fract(q)-.2-.6*o)*rot(uT*4.*(o.x-.5)+o.y*6.); if(h2(c+8.)>.62&&abs(e.x)<.10&&abs(e.y)<.045*abs(sin(uT*5.+o.x*9.))+.01) bg=cols(floor(o.y*5.)*.1)*1.1; }
  if(g.id<.5){ oC=vec4(tone(bg),0); return; }
  float id=g.id; vec3 b=paint(id,g.ex); if(id>2.&&id<9.||id>12.&&id<30.) b=mix(b,b*b*1.1,.35); if(id>=21.&&id<22.) b=cols(fract(id)); if(id>=31.&&id<32.) b=cols(fract(id)); if(id==40.) b=vec3(.9); if(id==20.) b=hex(0xffc81a); if(id==22.) b=g.ex>.6?hex(0xff2f74):hex(0xffffff); if(id==22.5) b=g.ex>.6?hex(0xb5124f):hex(0x6aa6e8); if(id==27.) b=hex(0x7a3a12); if(id==14.||id==15.) b=hex(0x7fae2a); if(id==4.) b=hex(0xb05a1e); if(id==17.) b=hex(0x3a3b56);
  float nv=sat(dot(n,v)), f=.05+.95*pow(1.-nv,4.); float nl=sat(dot(n,LD)*.6+.4); vec3 thin=mix(b,sqrt(b),.45); vec3 c=mix(b,thin,pow(1.-nv,1.6))*(vec3(1.,.96,.88)*1.75*nl*mix(.35,1.,g.sh)+vec3(.62,.72,.85)*.65*mix(.4,1.,g.ao)); c+=b*.45*pow(sat(dot(-n,LD)*.7+.5),2.)*g.ao;
  c+=env(reflect(-v,n))*f*1.0*mix(.4,1.,g.ao)*(id==40.?0.:1.); vec3 h=normalize(LD+v); c+=vec3(1.)*pow(sat(dot(n,h)),260.)*2.2*mix(.3,1.,g.sh); c=mix(c,bg,smoothstep(9.,24.,g.t)*.85); oC=vec4(tone(c),0); }
