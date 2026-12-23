#define SHADOW
#define AO
//== WORLD
// a record the size of a square: they run round it (once round is one loop of the film); toys of the same stuff stand on it
void world(vec3 p,inout vec3 r){ U(r,p.y,21.,70.); vec3 c=p-vec3(-8.985,0,0); float a=uS/8.985, R=length(c.xz), g=atan(c.z,c.x)+a;
  U(r,cyl(c-vec3(0,.02,0),4.2,.035,.02),31.,71.);
  float n=22., k=2.*PI/n, i=floor(g/k), f=(g-(i+.5)*k)*R; float hh=h1(mod(i,n)); float far=R-8.985;
  { vec3 q=vec3(far-2.7,p.y,f); float w=mod(i,3.); float d; if(w<1.){ d=cyl(q-vec3(0,.55,0),.42,.55,.12); d=min(d,cyl(q-vec3(0,1.25,0),.62,.13,.1)); } else if(w<2.) d=min(length(q-vec3(0,.62,0))-.62,length(q-vec3(0,1.5,0))-.38); else d=min(tor((q-vec3(0,.75,0)).xzy,.55,.2),box(q-vec3(0,.1,0),vec3(.5,.1,.4),.08)); U(r,d*.9,32.+mod(i,n)*.03,72.); }
  { vec3 q=vec3(far+2.6,p.y,f); float w=mod(i+1.,3.); float d; if(w<1.) d=box(q-vec3(0,.45,0),vec3(.42,.45,.42),.16); else if(w<2.) d=min(cyl(q-vec3(0,.3,0),.5,.3,.12),cyl(q-vec3(0,.95,0),.26,.4,.12)); else d=length(q-vec3(0,.55,0))-.55; U(r,d*.9,33.+mod(i,n)*.03,73.); }
}
//== LOOK
vec3 env(vec3 r){ vec3 c=mix(hex(0xff7a3c)*.55,hex(0xffd9a0)*.9,sat(r.y*.7+.3)); float a=smoothstep(.10,.0,abs(r.x*.8+r.z*.25+.35)-.20)*smoothstep(.05,.3,r.y); c+=vec3(1.,.97,.9)*3.6*a; c+=vec3(.75,.85,1.)*1.8*smoothstep(.05,.0,abs(r.x-.62)-.07)*smoothstep(-.2,.1,r.y); return c; }
void main(){ IR=ivec2(uR); vec2 px=gl_FragCoord.xy; if(maskHide(px/uR.y*1920.)) discard; G g=at(px); vec3 v=-dir(px); vec3 c;
  vec3 sky=mix(hex(0xff9a4a),hex(0xf2405e),sat(uv.y*1.05-.05)); { vec3 d=dir(px); float a=atan(d.x-uBall.x*.05,d.y+.06); sky=mix(sky,hex(0xffc85e),.42*step(.5,fract(a*18./6.2832*1.+uT*.0567*2.))); }
  if(g.id<.5){ oC=vec4(tone(sky),0); return; }
  vec3 b=paint(g.id,g.ex); float spec=1., F0=.045, rough=.16; vec3 n=g.n;
  if(g.id>=21.&&g.id<21.5||g.id>31.&&g.id<31.5||g.id==31.){ vec3 p=uCo-v*g.t; vec2 c2=p.xz-vec2(-8.985,0); float R=length(c2), a=atan(c2.y,c2.x);
    if(R<4.23){ float q=a+uS/8.985; b=mix(hex(0xffb21e),hex(0xf6412e),step(.5,fract(q*12./6.2832))); if(R<2.9) b=hex(0xfff0cf); if(abs(R-3.95)<.05) b=hex(0xfff0cf); }
    else { b=vec3(.012,.010,.014); float gr=fract(R*17.); float band=step(.06,abs(fract(R*.62)-.5)*2.); vec2 rd=c2/R, ta=vec2(-rd.y,rd.x); float nz=(gr-.5)*.55*band; n=normalize(vec3(rd.x*nz,1.,rd.y*nz)); vec3 h=normalize(LD+v); float th=dot(vec3(ta.x,0,ta.y),h); float sp=exp(-th*th*60.); vec3 h2b=normalize(normalize(vec3(.7,.6,-.5))+v); float t2=dot(vec3(ta.x,0,ta.y),h2b); sp+=.8*exp(-t2*t2*90.); float w=n2(vec2(R*22.,1.)); 
      vec3 ir=.6+.4*cos(6.283*(R*.35+th*2.5)+vec3(0,2.1,4.2)); b+=sp*(.03+.13*w)*mix(vec3(1.,.86,.7),ir,.45)*(.45+.55*g.sh); rough=.3; if(R>12.6) b=hex(0xf2405e)*.3; } }
  if(g.id>=32.&&g.id<34.) { float k=floor(fract(g.id)*33.+.5); int q=int(mod(k,5.)); b=q==0?hex(0x19a7a0):q==1?hex(0xffc42e):q==2?hex(0xf5487f):q==3?hex(0x5b49c8):hex(0xfff3dc); }
  if(g.id==20.){ float s=g.L.y*2.2+.35*sin(g.L.x*3.+g.L.z*2.); b=mix(hex(0xe9332c),hex(0xffc42e),smoothstep(.0,.03,abs(fract(s)-.5)-.25)); }
  if(g.id==22.) b=mix(hex(0xfff7e6),hex(0xffd23a),step(.6,g.ex)); if(g.id==22.5) b=hex(0xb01e3c);
  float nl=sat(dot(n,LD)*.75+.25); vec3 li=vec3(1.,.93,.82)*2.1*nl*mix(.18,1.,g.sh)+mix(hex(0xff6a4a)*.45,vec3(.62,.66,.85),n.y*.5+.5)*.75*g.ao; vec3 col=b*li; vec3 r=reflect(-v,n); float f=F0+(1.-F0)*pow(1.-sat(dot(n,v)),5.);
  float oc=mix(.25,1.,g.ao); col+=env(r)*f*oc*(rough>.25?.07:1.); vec3 h=normalize(LD+v); col+=vec3(1.,.95,.85)*ggx(sat(dot(n,h)),rough)*.045*g.sh; col+=b*hex(0xff8a5a)*pow(1.-sat(dot(n,v)),3.)*.5*g.ao;
  col=mix(col,pow(sky,vec3(1.)),smoothstep(12.,30.,g.t)); oC=vec4(tone(col),0); }
