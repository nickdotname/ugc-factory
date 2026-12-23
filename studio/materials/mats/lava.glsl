#define AO
//== WORLD
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); float hl=max(abs(p.x)-1.9,0.); float n=n2(w.xz*1.3)*.5+n2(w.xz*3.1)*.2; U(r,(p.y+.12-.16*n-.30*hl*n)*.75,21.,70.); float i=floor(w.z/3.4), f=w.z-(i+.5)*3.4, s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-3.4-k,p.y,f); float h=1.4+1.8*k; float R=mix(1.25,.35,clamp(q.y/h,0.,1.)); U(r,max(length(q.xz)-R-.12*n2(w.xy*4.+f),q.y-h)*.7,31.,71.); U(r,max(length(q.xz)-.30,abs(q.y-h)-.03),32.,71.); }
//== LOOK
vec3 heat(float x){ x=sat(x); return vec3(1.6,.0,.0)*smoothstep(.0,.45,x)*.7+vec3(1.5,.62,.05)*smoothstep(.25,.75,x)+vec3(.6,.9,.9)*smoothstep(.7,1.,x); }
void main(){ IR=ivec2(uR); vec2 px=gl_FragCoord.xy; if(maskHide(px/uR.y*1920.)) discard; G g=at(px); vec3 d=dir(px), v=-d, n=g.n, L=g.L; vec2 sp=vec2(atan(d.x,-d.z),d.y);
  float sm=fb(sp*vec2(2.2,3.)+vec2(uT*.15,-uT*.5)); vec3 bg=mix(hex(0x2a0508),hex(0xd23a0a),pow(sat(.62-sp.y*.85+sm*.35),2.2))*(.45+1.1*sm); float glow=0.;
  { for(int i=0;i<3;i++){ vec2 q=gl_FragCoord.xy/uR.y*(16.+7.*float(i)); q.y-=uT*(3.+1.6*float(i)); q.x+=.6*sin(q.y*.7+uT*2.); vec2 c=floor(q); vec2 o=vec2(h2(c),h2(c+9.)); float r=length(fract(q)-.2-.6*o); float e=smoothstep(.10,.02,r)*step(.72,h2(c+4.)); bg+=vec3(1.6,.7,.15)*e; glow=max(glow,e); } }
  if(g.id<.5){ oC=vec4(tone(bg),glow); return; }
  float id=g.id, sc=5.2, hot=.0, base=.0; float k; bool face=id<1.7||id==9.||id>=11.&&id<11.7||id==12.5; vec3 tint=vec3(1.);
  if(id==20.) sc=3.4; if(id>=21.&&id<22.) sc=1.5; if(id==31.) sc=1.2; if(id==2.||id==12.) { hot=id==2.?.24:.14; sc=7.; } if(id==5.) { hot=.44; sc=10.; } if(id==22.){ hot=g.ex>.6?.66:.80; } 
  vec4 c=vorv(L*sc+.35*vec3(n3(L*sc*1.7),n3(L*sc*1.7+9.),0.),k); float w=c.w; float pul=.75+.25*sin(uT*3.+k*6.)+.35*uBeat; float cr=smoothstep(.11,.0,w)*pul*.86; float halo=exp(-w*10.)*.20*pul;
  vec3 pl=normalize(n-c.xyz*.35); float ro=fb3(L*sc*4.); vec3 rock=mix(vec3(.035,.028,.030),vec3(.13,.10,.095),ro)*(.8+.5*k); if(face) rock=mix(vec3(.26,.10,.055),vec3(.44,.19,.10),ro); if(id==4.) rock=mix(vec3(.16,.05,.02),vec3(.30,.12,.05),ro); if(id==14.||id==15.) rock=mix(vec3(.05,.10,.05),vec3(.12,.20,.09),ro); if(id==7.) rock=mix(vec3(.03,.05,.14),vec3(.08,.11,.24),ro); if(id==17.) rock*=.8;
  float up=sat(-n.y*.5+.5); vec3 li=vec3(1.,.40,.14)*(.9*up*g.ao+.14)+vec3(1.,.62,.36)*sat(dot(pl,normalize(vec3(.6,.25,-.5))))*.9+vec3(1.,.72,.52)*sat(dot(pl,LD))*1.15; vec3 o=rock*li*2.1*mix(.45,1.,g.ao); vec3 h=normalize(normalize(vec3(-.4,.5,.7))+v); o+=vec3(1.,.55,.3)*pow(sat(dot(pl,h)),40.)*.35;
  float e=max(cr,halo*.55); if(hot>0.){ float fl=fb3(L*vec3(6.,6.,6.)-vec3(0,uT*2.2,0)); e=max(e,hot+.55*fl-.25+.25*(1.-sat(dot(n,v)))*0.+.12*uBeat); }
  if(face) e*=.55; if(id==3.||id==23.) { o=vec3(1.05,.86,.50); e=.0; glow=.06; } if(id==3.5||id==23.5){ o=vec3(2.); e=0.; } if(id==3.2||id==24.){ o=vec3(.03,.0,.0); e=0.; } if(id==13.||id==25.){ e=.62+.3*fb3(L*8.+uT); } if(id==16.||id==26.) { o=vec3(1.3,.8,.35); e=0.; } if(id==10.) { e=.75; } if(id==27.) e*=.3; if(id==32.) e=1.;
  if(id==22.5){ o=vec3(.07,.02,.015)*2.; e=max(e*.6,smoothstep(.03,-.05,L.z)*.35); } float rim=pow(1.-sat(dot(n,v)),3.); if(id<20.||id==20.||id==27.) o+=vec3(1.4,.42,.08)*rim*.7;
  if(id>=21.&&id<22.){ float ri=smoothstep(.55,.75,n2(L.xz*vec2(.8,.35)+3.)); e=max(e,ri*(.42+.22*fb(L.xz*3.+uT))); }
  o=o*(1.-sat(e))+heat(e)*(e>.02?1.:0.); glow=max(glow,sat(e*1.1-.12)); if(id==22.&&g.ex>.6) glow*=.8; float fg=smoothstep(7.,20.,g.t); o=mix(o,bg,fg); glow*=1.-fg*.6; oC=vec4(tone(o*.98),glow*.42); }
