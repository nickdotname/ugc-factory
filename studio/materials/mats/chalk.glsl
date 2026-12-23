#define SHADOW
//== WORLD
// high noon: a desert on a blackboard
void world(vec3 p,inout vec3 r){ vec3 w=p+vec3(0,0,uS); U(r,p.y,21.,70.); float i=floor(w.z/3.), f=w.z-(i+.5)*3., s=sign(p.x), k=h1(i+s*37.); vec3 q=vec3(abs(p.x)-2.7-k,p.y,f); 
  if(k<.6){ float d=cap(q,vec3(0),vec3(0,1.7,0),.24); d=min(d,min(cap(q,vec3(0,.8,0),vec3(.62,.8,0),.15),cap(q,vec3(.62,.8,0),vec3(.62,1.35,0),.15))); d=min(d,min(cap(q,vec3(0,1.05,0),vec3(-.55,1.05,0),.14),cap(q,vec3(-.55,1.05,0),vec3(-.55,1.6,0),.14))); U(r,d,31.,71.); }
  else { U(r,ell(q-vec3(0,.2,0),vec3(.6,.45,.5)),32.,71.); }
  { float g=6.; float e=floor(w.z/g); vec3 h=vec3(abs(p.x)-7.5-2.*h1(e+s),p.y,w.z-(e+.5)*g); U(r,box(h-vec3(0,1.6,0),vec3(1.5-.12*h.y,1.6,1.4),.1)*.9,33.,72.); }
}
//== LOOK
void main(){ IR=ivec2(uR); float S=uR.y/1920.; vec2 px=gl_FragCoord.xy; if(maskHide(px/S)) discard; vec2 q=px/S; float bo=floor(uT*12.); vec2 jt=vec2(h2(vec2(bo,1.)),h2(vec2(bo,2.)))*40.;
  // the line wobbles: look up the picture through a slow wave that is redrawn twelve times a second
  vec2 wb=vec2(n2(q*.012+jt)-.5,n2(q*.012+jt+50.)-.5)*9.*S; G g=at(px+wb); 
  vec3 bd=mix(hex(0x22332f),hex(0x2f4540),fb(q*.004+3.)); bd*=.88+.22*fb(q*vec2(.004,.05)+vec2(q.y*.01,0)); float dust=fb(q*.0035+vec2(7.,2.)); bd+=.045*smoothstep(.45,.7,dust)+.012*h2(q); vec3 c=bd;
  float tooth=.55*n2(q*.42)+.45*h2(floor(q*.5)); 
  vec3 k=vec3(1); float fill=0., ang=.8, dens=1.; float l=sat(dot(g.n,LD)*.6+.4)*mix(.45,1.,g.sh); vec3 d=dir(px);
  if(g.id<.5){ // sky: a big sun behind the ball and rays drawn long
    vec2 v=q-uA2; float a=atan(v.y,v.x), R=length(v); float ry=abs(fract(a*14./6.2832+uT*.12)-.5); fill=smoothstep(.17,.13,ry)*smoothstep(420.,520.,R)*smoothstep(1500.,700.,R)*.75; k=vec3(1.,.80,.30); ang=a; vec2 u=vec2(cos(a),sin(a)); dens=.8+.2*sin(dot(v,vec2(-u.y,u.x))*.9); }
  else { float id=g.id; k=paint(id,g.ex); k=pow(k,vec3(.45)); k=mix(k,vec3(1.),.16); fill=.42+.56*l; bool sk=id<1.7||id==9.||id==11.||id==11.5||id==12.5; if(sk) fill=max(fill,.76);
    if(id==2.) { k=vec3(.80,.52,.33); ang=2.3; fill*=.92; } if(id==12.) k=vec3(.80,.57,.36); if(id==17.) k=vec3(.45,.55,.85); if(id==7.) k=vec3(.42,.66,1.); if(id==4.) { k=vec3(.90,.58,.32); ang=2.2; } if(id==14.||id==15.) k=vec3(.66,.86,.42); if(id==5.||id==3.||id==16.||id==18.) k=vec3(1.); if(id<1.2) k=vec3(1.,.80,.64); if(id==11.) k=vec3(1.,.85,.75); if(id==8.&&g.ex<.5) k=vec3(1.,.42,.36);
    if(id==3.2||id==24.||id==13.||id==25.){ fill=0.; } if(id==27.) k=vec3(.95,.45,.25);
    if(id==20.){ k=vec3(1.,.82,.26); fill=.5+.4*l; ang=atan(q.y-uA2.y,q.x-uA2.x)+1.57; } if(id==22.){ k=g.ex>.6?vec3(1.,.88,.35):vec3(1.); fill=.96; ang=.5; } if(id==22.5){ k=vec3(1.,.45,.35); fill=.62; ang=2.2; }
    if(id==31.) { k=vec3(.45,.85,.55); ang=1.57; fill=.35+.6*l; } if(id==32.){ k=vec3(.80,.72,.95); } if(id==33.){ k=vec3(1.,.58,.45); fill=(.25+.5*l)*(.6+.4*step(.5,fract(g.L.y*1.4))); ang=.1; }
    if(id>=21.&&id<22.){ k=vec3(.98,.86,.66); float s=fract(g.L.z*.42+.13*sin(g.L.x*2.5)); fill=.16+.5*step(.80,s); if(g.sh<.5) { fill=.62; k=vec3(.55,.62,.95); } ang=.05; fill*=smoothstep(26.,9.,g.t); } }
  // the side of a stick: strokes one way, broken by the board's grain
  vec2 u=vec2(cos(ang),sin(ang)); vec2 e=vec2(dot(q,u),dot(q,vec2(-u.y,u.x))); float st=n2(vec2(e.x*.012,e.y*.16)+jt)*.6+n2(vec2(e.x*.03,e.y*.5)+jt)*.4; float m=smoothstep(1.02-fill,1.02-fill+.34,st*.55+tooth*.45+.18*fill); c=mix(c,k*.97,m*.93*step(.001,fill)*dens);
  float ed=edge(px+wb,3.4*S,g); float gr=smoothstep(.12,.42,tooth*.7+.3*n2(q*.05+jt)); bool prop=g.id>30.||g.id<.5; c=mix(c,vec3(.98,.97,.93),ed*gr*(g.id>30.?.7:.97)); if(g.id==3.2||g.id==24.) c=mix(c,bd*.5,.6);
  c+=.05*smoothstep(.72,.95,h2(floor(q/2.)+jt))*exp(-abs(q.y-300.)/500.); oC=vec4(c*vec3(1.02,1.,.97)*(pow(vec3(1.),vec3(1.)))*1.03,0); if(true){ float lum=1.; oC.rgb=pow(max(oC.rgb,0.),vec3(.92)); } }
