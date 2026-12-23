// the room behind the curtain. The window is in the wall z = 0, out of doors is -z. uA curtains open 0..1, uB sun outside, uP minutes on the clock (419 = 6:59), uSun where it comes from, uBead a phone or the last of the light on the cloth
uniform vec3 uSun; uniform float uSpot; float W;
float gapx(){ return mix(.012,.72,uA); }
float ap(vec3 p){                                                     // how much sun gets to p through the window and between the curtains
  if(p.z<.13) return 0.; float t=(p.z-.13)/max(-uSun.z,.02)*-1.; vec3 q=p-uSun*((p.z-.13)/uSun.z); q=p+uSun*((p.z-.13)/max(-uSun.z,.02)); float s=.006+.012*(p.z);
  float g=gapx()+.010*sin(q.y*5.+uT*.8)*(1.-uA); float a=smoothstep(s,-s,abs(q.x)-g)*smoothstep(s,-s,abs(q.y-1.45)-.78)*smoothstep(-s,s,abs(q.y-1.45)-.022); return a*smoothstep(-s,s,abs(q.x)-.018*uA+.03*(1.-uA)); }
float cloth(vec3 p){ float sx=sign(p.x),x=abs(p.x),g=gapx(); float u=(x-g)/(1.12-g); float am=mix(.030,.062,uA),fr=mix(46.,92.,uA); float k=sin(u*fr*.9+sx*1.3+.35*sin(p.y*1.6+uT*.9+sx))+.35*sin(u*fr*2.1+p.y*.8); float z=.13+am*k*(.55+.45*sat((2.3-p.y)*.8))+.02*sin(uT*1.1+p.y*2.+x*3.)*(1.-uA*.5); float d=abs(p.z-z)-.006; d=max(d*mix(.55,.33,uA),max(x-1.12,g-x)); return max(d,max(p.y-2.42,.16-p.y)); }
void put(inout float r,float d,float m){ if(d<r){ r=d; W=m; } }
float seg(vec2 p,float n){ int k=int(n+.5); int b[10]=int[10](119,36,93,109,46,107,123,37,127,111); int v=b[clamp(k,0,9)]; float r=9.; p.x-=p.y*.08; vec2 q;
  if((v&1)>0){ q=p-vec2(0,1); r=min(r,max(abs(q.x)-.38,abs(q.y)-.10)); } if((v&2)>0){ q=p-vec2(-.5,.5); r=min(r,max(abs(q.x)-.10,abs(q.y)-.38)); } if((v&4)>0){ q=p-vec2(.5,.5); r=min(r,max(abs(q.x)-.10,abs(q.y)-.38)); }
  if((v&8)>0){ q=p; r=min(r,max(abs(q.x)-.38,abs(q.y)-.10)); } if((v&16)>0){ q=p-vec2(-.5,-.5); r=min(r,max(abs(q.x)-.10,abs(q.y)-.38)); } if((v&32)>0){ q=p-vec2(.5,-.5); r=min(r,max(abs(q.x)-.10,abs(q.y)-.38)); } if((v&64)>0){ q=p-vec2(0,-1); r=min(r,max(abs(q.x)-.38,abs(q.y)-.10)); } return r; }
const vec3 CK=vec3(1.18,.66,1.28);
float map(vec3 p){ float R=p.y; W=1.; put(R,2.62-p.y,2.); put(R,2.05-abs(p.x),2.); put(R,5.2-p.z,2.); vec3 q;
  q=p-vec3(0,1.45,0); float wl=max(p.z,-1.*(p.z+.2)); wl=max(p.z-.0,-box(q,vec3(.80,.82,.4),.01)); put(R,wl,2.);
  put(R,min(max(min(abs(q.x),abs(q.y))-.02,max(max(abs(q.x),abs(q.y))-.82,abs(p.z+.08)-.025)),1e3),3.); put(R,box(p-vec3(0,.60,.05),vec3(.92,.025,.12),.01),3.);
  float c=cloth(p); put(R,c,4.); put(R,cone2(p,vec3(-1.3,2.45,.14),vec3(1.3,2.45,.14),.014,.014),5.);
  q=p-vec3(0,.33,.17); if(q.z<.3){ q.x-=clamp(floor(q.x/.11+.5),-6.,6.)*.11; put(R,box(q-vec3(0,0,-.05),vec3(.04,.24,.045),.03),3.); }                   // radiator
  q=p-vec3(-1.35,.0,2.35); float b=box(q-vec3(0,.20,0),vec3(.62,.16,1.05),.03); put(R,b,5.); b=box(q-vec3(0,.47,.0),vec3(.62,.13,1.03),.08); if(b<.3) b-=.10*(fbm(vec3(q.x*2.6,q.y,q.z*2.2)*1.3+4.)-.35)+.03*sin(q.x*9.+q.z*5.+3.*vn(q*3.)); put(R,b*.75,6.); put(R,box(q-vec3(-.05,.70,-.72),vec3(.36,.10,.24),.10),6.);
  q=p-vec3(1.45,0,1.25); put(R,box(q-vec3(0,.28,0),vec3(.33,.28,.28),.02),5.); put(R,box(p-CK,vec3(.185,.062,.05),.018),7.); q=p-vec3(1.62,.57,1.2); put(R,min(cone2(q,vec3(0),vec3(0,.30,0),.012,.012),max(length(q*vec3(1,.0,1))-.07,abs(q.y)-.012)),5.); put(R,max(abs(length(q.xz)-.13+.22*(q.y-.40))-.006,abs(q.y-.40)-.10),6.);
  for(int i=0;i<4;i++){ vec3 m=vec3(-.42+.23*float(i)+.05*float(i%2),0,1.55+.17*float((i*3)%4)); q=p-m; float u=max(abs(length(q.xz)-.036)-.004,abs(q.y-.05)-.05); u=min(u,max(length(q.xz)-.036,abs(q.y-.012)-.01)); vec3 h=q-vec3(.052,.05,0); u=min(u,length(vec2(length(h.xy)-.024,h.z))-.006); put(R,u,3.); }
  q=p-vec3(1.25,.05,2.5); if(length(q)<1.){ float s=smin(length(q*vec3(1,1.6,1))-.26,length((q-vec3(.25,.02,.22))*vec3(1,1.7,1))-.2,.15)+.05*(vn(q*9.)-.5); put(R,s*.7,6.); }
  put(R,box(p-vec3(2.03,1.55,2.3),vec3(.02,.42,.30),.01),5.); put(R,box(p-vec3(-2.03,1.6,1.4),vec3(.02,.32,.42),.01),5.);
  float g=person(p); put(R,g*.85,8.); return R; }
vec3 nor(vec3 p){ vec2 e=vec2(1,-1)*.0022; return normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); }
float sha(vec3 p,vec3 l,float mx,int n){ float r=1.,t=.03; for(int i=0;i<n;i++){ float h=person(p+l*t); r=min(r,18.*h/t); t+=clamp(h,.03,.4); if(r<.02||t>mx) break; } return sat(r); }
void main(){ vec3 o,d; ray(o,d); float t=.02; bool hit=false; for(int i=0;i<96;i++){ float h=map(o+d*t); if(h<.0009+.0006*t){ hit=true; break; } t+=h*.9; if(t>9.) break; }
  vec3 p=o+d*t; map(p); float m=W,L=0.; float out_=(.75+1.0*exp(-dot(p.xy-vec2(.1,1.8),p.xy-vec2(.1,1.8))*1.2))*uB;
  if(!hit||p.z<-.12){ L=out_*1.5; t=min(t,8.); }
  else { vec3 n=nor(p); float alb=m<2.?.20*(.75+.25*step(.03,abs(fract(p.x*5.5)-.5)*1.)+.25*vn(vec3(p.x*33.,0,p.z*2.))):m<3.?.42:m<4.?.62:m<5.?.40:m<6.?.20:m<7.?.52:m<8.?.05:.26; if(m>7.5&&m<9.&&p.y>uJ[2].y+.03) alb=.16;
    float a=ap(p+n*.01),k=max(dot(n,uSun),0.)*a; if(k>.001) k*=sha(p+n*.015,uSun,3.,22);
    float sky=0.; { vec3 w=vec3(0,1.45,.2)-p; float r2=dot(w,w); w/=sqrt(r2); sky=sat(dot(n,w)*.7+.3)*sat(w.z*-1.+.15)/(.6+r2)*(uA*1.55+.05)*uB; if(uA>.05) sky*=mix(1.,sha(p+n*.02,w,sqrt(r2),16),.8); }
    float ao=sat(map(p+n*.18)/.18)*.65+.35; L=alb*(k*mix(5.6,3.4,uA)*uB+sky*1.05*ao+ao*(.085+.05*n.y+.05*n.z*sat(1.-p.z*.2))*(.55+.45*min(uB,1.))*(1.+uA*1.6*uB));
    vec3 l=uBead.xyz-p; float r2=dot(l,l); l/=sqrt(r2); L+=alb*uBead.w*sat(dot(n,l)*.8+.2)/(.03+r2);
    if(m>3.9&&m<4.5){ float th=.5+.5*n.z; L+=uB*(.10+.10*th*th)*(1.-.35*uA)*smoothstep(1.02,.7,abs(p.x))*smoothstep(.98,.7,abs(p.y-1.45))+.35*uB*uA*alb*sat(1.3-abs(p.x)); vec2 s=p.xy-vec2(.05,1.42); float w=.055+.05*(1.-uSpot); L+=uSpot*(1.6*exp(-dot(s,s)/(w*w*3.))+.35*exp(-dot(s,s)*5.))*(.6+.6*th); }
    L+=.6*alb*pow(1.-sat(-dot(n,d)),3.)*(uB*(.22+uA)); }
  // the clock's figures
  { vec3 q=p-CK; if(m>6.9&&m<7.5&&q.z>.044){ float mn=uP,h=mod(floor(mn/60.)+11.,12.)+1.,mm=mod(mn,60.); vec2 g=q.xy/.030; float r=min(min(seg(g-vec2(-2.35,0),mod(h,10.)),h>9.5?seg(g-vec2(-4.1,0),1.):9.),min(seg(g-vec2(.55,0),floor(mm/10.)),seg(g-vec2(2.5,0),mod(floor(mm),10.)))); r=min(r,min(length(g-vec2(-.95,.4)),length(g-vec2(-.95,-.4)))-.13); L+=2.2*smoothstep(.06,-.03,r)+.10*exp(-max(r,0.)*2.5); } vec3 w=CK+vec3(0,0,.1)-o; float tb=dot(w,d); if(tb>0.&&tb<t+.2) L+=.0016/(dot(w-d*tb,w-d*tb)+.02); }
  // dust in the light
  float z=0.,dz=min(t,5.5)/22.,j=h21(gl_FragCoord.xy+fract(uT)*91.); float v=0.; for(int i=0;i<22;i++){ vec3 q=o+d*(z+dz*j); float a=ap(q); if(a>.004){ if(uA>.03) a*=sha(q,uSun,2.6,9); v+=a*dz*(.55+.9*vn(q*7.+vec3(0,uT*.12,uT*.05))); } z+=dz; } L+=v*uB*(.46-.24*uA)*(1.+1.6*pow(sat(dot(d,uSun)),6.));
  vec3 sp=vec3(0); for(int k=1;k<4;k++){ float zz=.5*float(k)+.35; if(zz<t){ vec3 q=o+d*zz; vec3 c=floor(q*14.),f=fract(q*14.)-.5; vec3 h=h33(c+floor(vec3(0,uT*.0,0)))-.5; f-=h*.6+.12*sin(uT*.8+h*40.); L+=ap(q)*uB*smoothstep(.07,.0,length(f))*1.3*step(.72,h31(c)); } }
  L=mix(L,3.2,uC*uC*0.+uD*0.+uRoll*0.); O=vec4(L,t,0,1); }
