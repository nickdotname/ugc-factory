// a street of row houses at seven in the morning. The light comes along +z; the window it is heading for is at (0, 4.35, 0). uA sun height, uB cloud, uC white, uD how far the houses' sun is up
vec2 M; float W;                                                     // material
void put(inout float r,float d,float m){ if(d<r){ r=d; W=m; } }
float house(vec3 p,float s){                                          // one row; its front is z = 0 and looks at -z
  float id=floor(p.x/6.+.5),h=h11(id*3.7+s*11.),top=9.6+floor(h*3.)*.9; if(id==0.) top=10.2; vec3 q=vec3(p.x-id*6.,p.y,p.z);
  float r=box(q-vec3(0,top*.5,5.),vec3(2.985,top*.5,5.),.03); float R=1e5; float m=1.+floor(h*5.)*.1;
  vec2 w=vec2(mod(q.x+1.,2.)-1.,q.y); w.x=abs(q.x)<3.?q.x-clamp(floor(q.x/1.9+.5),-1.,1.)*1.9:9.; if(id==0.) w.x=q.x-clamp(floor(q.x/2.1+.5),-1.,1.)*2.1; float fl=clamp(floor((q.y-1.35)/3.+.5),0.,floor((top-3.)/3.)); w.y=q.y-1.35-fl*3.;
  float hole=max(max(abs(w.x)-.62,abs(w.y)-.82),abs(q.z)-.16); r=max(r,-hole); put(R,r,m);
  put(R,max(max(abs(w.x)-.62,abs(w.y)-.82),abs(q.z-.15)-.02),2.);        // glass
  put(R,max(min(abs(w.x),abs(w.y))-.028,max(max(abs(w.x)-.62,abs(w.y)-.82),abs(q.z-.10)-.03)),3.);
  put(R,box(vec3(w.x,w.y+.90,q.z+.06),vec3(.76,.07,.16),.02),3.); put(R,box(vec3(w.x,w.y-.92,q.z+.03),vec3(.74,.10,.10),.02),3.);
  put(R,box(q-vec3(0,top-.15,-.18),vec3(2.98,.22,.34),.05),3.); put(R,box(q-vec3(0,top-.62,-.05),vec3(2.98,.09,.14),.03),3.);
  float ty=h>.55?1.:0.; put(R,length(vec2(length(q.xz-vec2(1.6-3.*h,4.))-.8*0.,0.))*0.+box(q-vec3(1.4-2.6*h,top+.7,4.5),vec3(.5,.8,.4),.05),1.6);
  vec3 st=q-vec3(-1.9,0,0); put(R,box(st-vec3(0,.3,-.7),vec3(.75,.3,.7),.03),3.); put(R,box(st-vec3(0,.12,-1.5),vec3(.75,.15,.35),.03),3.); W=W; return R; }
float map(vec3 p){ float R=p.y,mm=4.; W=4.;
  float s=floor((p.z+9.)/36.); vec3 q=p; q.z=p.z-s*36.; float d;                    // rows every 36 m, facing each other across a street
  if(q.z>-4.5){ if(q.z<13.){ d=house(q,s); if(d<R){ R=d; mm=W; } } else R=min(R,q.z<18.?1.5+0.*R:R); }
  vec3 g=vec3(q.x,q.y,-(q.z+18.)); vec3 g2=vec3(p.x+3.,p.y,-(p.z+16.)); if(p.z<-8.&&p.z>-34.){ d=house(vec3(p.x+3.,p.y,-(p.z+16.)),7.); if(d<R){ R=d; mm=W; } }
  if(p.z<-1.&&p.z>-15.){ d=box(vec3(p.x,p.y-.0,p.z+8.),vec3(900.,.02,3.6),.0); if(d<.03&&p.y<.06){ mm=5.; }
    float k=floor(p.x/9.+.5); float h=h11(k+3.); vec3 t=vec3(p.x-k*9.-(h-.5)*2.,p.y,p.z+3.4);                 // street trees, bare below and round above
    d=cone2(t,vec3(0),vec3(.1,3.4,0),.13,.08); if(d<R){ R=d; mm=6.; } d=min(length(t-vec3(.1,4.6,0))-1.25,min(length(t-vec3(.9,4.,.4))-.8,length(t-vec3(-.7,4.1,-.3))-.9)); if(k==0.) d=9.; if(d<.5) d+=.28*(vn(p*5.)-.5)+.14*(vn(p*13.)-.5); if(d<R){ R=d*.8; mm=6.; }
    float c=floor(p.x/5.4+.5); vec3 v=vec3(p.x-c*5.4,p.y,p.z+5.4); if(h11(c+40.)>.25){ d=smin(box(v-vec3(0,.62,0),vec3(2.1,.32,.85),.2),box(v-vec3(-.15,1.05,0),vec3(1.05,.36,.72),.26),.18); if(d<R){ R=d; mm=7.; } vec2 u=vec2(abs(v.x)-1.3,v.y-.33); d=max(length(u)-.33,abs(abs(v.z)-.8)-.1); if(d<R){ R=d; mm=8.; } }
    float l=floor(p.x/18.); vec3 z=vec3(p.x-l*18.-7.,p.y,p.z+3.9); d=min(cone2(z,vec3(0),vec3(0,6.4,0),.09,.05),cone2(z,vec3(0,6.4,0),vec3(0,6.7,-1.5),.05,.08)); if(d<R){ R=d; mm=6.; } }
  W=mm; return R; }
vec3 nor(vec3 p){ vec2 e=vec2(1,-1)*.004; return normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); }
float sha(vec3 p,vec3 l){ float r=1.,t=.06; for(int i=0;i<34;i++){ float h=map(p+l*t); r=min(r,14.*h/t); t+=clamp(h,.05,2.5); if(r<.01||t>46.) break; } return sat(r); }
void main(){ vec3 o,d; ray(o,d); vec3 S=normalize(vec3(-.32,uA,-1.)); float su=sat(dot(d,S)); float sky=mix(.62,.10,sat(d.y*1.7))+.35*pow(su,8.)+.8*pow(su,60.)+smoothstep(.9985,.9992,su)*7.; float cl=smoothstep(.45,.8,fbm(vec3(d.xz/(abs(d.y)+.12)*1.3,uT*.03))); sky=mix(sky,sky+.25,cl*sat(d.y*4.));
  float far=170.,t=.05,L; bool hit=false; for(int i=0;i<190;i++){ vec3 p=o+d*t; if(p.y>13.5&&d.y>=0.) break; if(p.y>13.5){ t+=max((p.y-13.2)/-d.y,.05); if(t>far) break; continue; } float h=map(p); if(h<.0012*t+.001){ hit=true; break; } t+=max(h*.9,.0015*t); if(t>far) break; }
  if(!hit){ L=sky; t=far; } else { vec3 p=o+d*t; map(p); float m=W; vec3 n=nor(p); float alb=.3,sp=0.;
    if(m<2.){ alb=.20+.34*(m-1.); vec2 b=vec2(p.x*4.4,p.y*12.); b.x+=.5*mod(floor(b.y),2.); vec2 f=abs(fract(b)-.5); if(n.y>.5){ f=vec2(0); b=floor(p.xz*.4)*.0; } float mort=smoothstep(.40,.47,max(f.x,f.y)); alb*=mix(.82+.36*h21(floor(b)),1.5,mort*.45*sat(14./t)); }
    else if(m<3.){ alb=.03; sp=1.; } else if(m<4.) alb=.62; else if(m<5.) alb=.34*(.85+.3*vn(p*3.)); else if(m<6.) alb=.11*(.8+.4*vn(p*9.))+.5*step(abs(p.z+8.),.07)*step(.5,fract(p.x*.2)); else if(m<7.) alb=.16; else if(m<8.){ alb=.13+.4*step(.6,h11(floor(p.x/5.4+.5))); sp=.55; } else alb=.03;
    float k=max(dot(n,S),0.); if(k>0.) k*=sha(p+n*.02,S); float ao=sat(map(p+n*.35)/.35)*.6+.4; L=alb*(k*2.1+ao*(.16+.20*n.y+.1*sat(-n.z)));
    if(sp>0.){ vec3 r=reflect(d,n); float rs=sat(dot(r,S)); float env=mix(.6,.1,sat(r.y*1.6))+.6*pow(rs,8.)+5.*pow(rs,300.); float fr=.06+.94*pow(1.-sat(-dot(n,d)),4.); L+=sp*env*(fr*.8+.12); if(m<3.){ float cu=.5+.5*sin(p.x*42.+sin(p.x*9.)*2.); L+=.10*(.4+.6*cu)*step(.2,h21(floor(vec2(p.x/1.9,p.y/3.)))+(abs(p.x)<1.&&abs(p.y-4.35)<1.?1.:0.)); } }
    L=mix(L,.60+.5*pow(su,6.),1.-exp(-t*.0085)); }
  // the cloud it comes down through
  if(uB>0.){ float a=1.,c=0.,z=1.5+2.*h21(gl_FragCoord.xy+uT); for(int i=0;i<22;i++){ vec3 p=o+d*z; if(z>t) break; float q=smoothstep(26.,34.,p.y)*smoothstep(74.,58.,p.y); if(q>0.){ float e=sat(fbm(p*.085+vec3(0,0,uT*.2))*1.9-.72)*q*uB; if(e>0.){ float li=.55+.9*sat((fbm(p*.085+vec3(0,0,uT*.2))-fbm((p+S*5.)*.085+vec3(0,0,uT*.2)))*3.+.3); float k=exp(-e*3.6*.55); c+=a*(1.-k)*li; a*=k; } } z+=2.6; if(a<.03) break; } L=L*a+c; }
  float gl=0.; for(int i=0;i+1<uN;i++){ float k=1.-float(i)/float(uN); float r=rayseg(o,d,uTrail[i].xyz,uTrail[i+1].xyz,t); gl+=k*(.0011/(r*r+.0006)+.012/(r+.06)); }
  if(uBead.w>0.){ vec3 b=uBead.xyz-o; float tb=dot(b,d); if(tb<t+.3){ float rb=length(b-d*max(tb,0.)); L+=uBead.w*(.006/(rb*rb+.0016)+.03/(rb+.15)); } L+=gl*.55; }
  // tomorrow's: everything the Sun sends, coming the other way
  if(uD>0.){ for(int k=0;k<3;k++){ vec3 u=normalize(cross(S,vec3(0,1,0))),v=cross(u,S); float dn=dot(d,S); vec2 pr=vec2(dot(d,u),dot(d,v))/max(dn,.04); float an=atan(pr.y,pr.x),ra=length(pr),n=70.+50.*float(k); float c=floor((an/(2.*PI)+.5)*n),x=fract((an/(2.*PI)+.5)*n)-.5,h=h11(c*3.1+float(k)*50.); float z=fract(.12/max(ra,.01)+h*7.-uT*(.7+h)); L+=uD*step(.04,dn)*smoothstep(.32,0.,abs(x))*pow(z,9.)*sat(ra*1.4)*.8*h; } }
  L=mix(L,3.2,uC*uC); O=vec4(L,t,0,1); }
