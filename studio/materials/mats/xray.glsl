#define XMAIN
//== WORLD
void world(vec3 p,inout vec3 r){ }
//== AFTER
float bone(vec3 p,vec3 a,vec3 b,float r){ vec3 d=normalize(b-a)*.03; float k=cap(p,a,b,r); k=smin(k,length(p-a-d)-r*1.75,.05); return smin(k,length(p-b+d)-r*1.7,.05); }
float skull(vec3 q){ vec3 m=vec3(abs(q.x),q.yz); float d=smin(ell(q-vec3(0,.07,-.03),vec3(.29,.28,.29)),box(q-vec3(0,-.12,.10),vec3(.15,.10,.15),.07),.10); float in1=ell(q-vec3(0,.08,-.04),vec3(.235,.225,.23)); d=max(d,-in1); d=max(d,-(length((m-vec3(.12,.02,.24))*vec3(1.,1.,.7))-.085)); d=max(d,-(length((m-vec3(.0,-.075,.27))*vec3(1.6,1.,.7))-.04)); return d; }
float jaw(vec3 q,float o){ vec3 h=q-vec3(0,-.20-.07*o,.10); float d=max(abs(length(h.xz*vec2(1.,.9))-.155)-.028,abs(h.y)-.055); d=max(d,-(h.z+.09)); return d; }
float bones(vec3 p,int c){ int o=c*15; if(length(p-J[o+1])>1.4) return length(p-J[o+1])-1.2; float d=9.; vec3 q=(p-J[o+2])*HD[c]; d=jaw(q,MO[c].x);
  for(int i=-3;i<4;i++){ if(i==0) continue; vec3 t=q-vec3(float(i)*.042-.021*sign(float(i)),-.150-.0*MO[c].x,.245-.0045*float(i*i)); d=min(d,box(t,vec3(.016,.030,.018),.008)); t.y+=.055+.07*MO[c].x; d=min(d,box(t,vec3(.016,.026,.018),.008)); }
  vec3 a=J[o],b=J[o+1]; q=(p-b)*TR[c]; { float y=clamp(q.y,-.36,.32); float f=(fract((y)/.075)-.5)*.075; d=min(d,box(vec3(q.x,q.y<-.36||q.y>.32?q.y-y:f,q.z+.03),vec3(.045,.024,.045),.012)); }
  for(int i=0;i<4;i++){ vec3 h=q-vec3(0,.13-.09*float(i),0); float R=.195-.012*float(i*i)*.5; h.y+=h.z*.35; d=min(d,max(length(vec2(length(h.xz*vec2(1.,1.25))-R,h.y))-.016,abs(h.x)<.03&&h.z>0.&&i>1?.02:-1.)); } d=min(d,cap(q,vec3(0,.13,.15),vec3(0,-.03,.17),.02)); d=min(d,min(cap(q,vec3(0,.19,.08),vec3(.25,.16,.0),.016),cap(q,vec3(0,.19,.08),vec3(-.25,.16,.0),.016)));
  q=(p-a)*TR[c]; { vec3 m=vec3(abs(q.x),q.yz); d=min(d,max(ell(m-vec3(.10,.0,.0),vec3(.095,.11,.07)),-(length(m-vec3(.10,-.045,.0))-.035))); }
  for(int s=0;s<2;s++){ int k=o+9+s*3; d=min(d,bone(p,J[k],J[k+1],.034)); d=min(d,bone(p,J[k+1],J[k+2],.029)); vec3 z=FD[c*2+s], x=normalize(cross(vec3(0,1,.01),z)), f=J[k+2]-vec3(0,.05,0); d=min(d,length(f-p-z*.0)-.045); for(int i=-1;i<2;i++) d=min(d,cap(p,f,f+z*.24+x*float(i)*.05,.015));
    k=o+3+s*3; d=min(d,bone(p,J[k],J[k+1],.028)); vec3 u=normalize(J[k+2]-J[k+1]), w=normalize(cross(u,vec3(.3,.2,1.))); d=min(d,cap(p,J[k+1]+w*.018,J[k+2]+w*.018,.014)); d=min(d,cap(p,J[k+1]-w*.018,J[k+2]-w*.018,.013)); vec3 h=J[k+2]; for(int i=-1;i<3;i++) d=min(d,cap(p,h+u*.03,h+u*(.17-.012*float(i*i))+w*(float(i)-.5)*.042,.011)); }
  return d; }
float heads(vec3 p){ float d=9.; for(int c=0;c<2;c++) d=min(d,skull((p-J[c*15+2])*HD[c])); return d; }
float arch(vec3 p){ vec3 w=p+vec3(0,0,uS); float f=w.z-(floor(w.z/1.9)+.5)*1.9; vec2 q=p.xy-vec2(0,.9); float d=length(vec2(length(q*vec2(.86,.75))-2.5,f+.22*q.y))-.15; d=max(d,abs(p.x)<.25?.2:-1.); float sp=(length(vec3(p.x,p.y-4.35,(fract(w.z/.62)-.5)*.62)*vec3(.8,1.,1.))-.26); return min(d,sp)*.8; }
float gskull(vec3 p){ vec3 q=(p-uBall.xyz)*uBF/uBall.w; float R=length(q); if(R>1.25) return (R-1.05)*uBall.w; vec3 m=vec3(abs(q.x),q.yz); float d=abs(R-.93)-.07; d=max(d,-ell(m-vec3(.30,.18,.85),vec3(.25,.29,.4))); d=max(d,-ell(q-vec3(0,-.13,.95),vec3(.09,.15,.3))); vec2 k=q.xy-vec2(0,-.34); k.y-=1.0*k.x*k.x; if(q.z>0.){ d=max(d,-(max(abs(k.x)-.56,abs(k.y)-.18))); float tx=(fract(k.x*8.)-.5)/8.; d=min(d,max(box(vec3(tx,abs(k.y)-.085,q.z-sqrt(max(.80-dot(q.xy,q.xy),0.))),vec3(.052,.075,.05),.02),abs(k.x)-.5)); } return d*uBall.w*.8; }
void xmain(vec3 ro,vec3 rd,float t){ float sf=0., bn=0., bg=0., wd=0., ey=0., pu=0., mt=0.; float j=h2(gl_FragCoord.xy)*.02; t+=j; for(int i=0;i<170;i++){ vec3 p=ro+rd*t; if(t>16.) break;
    vec3 r=vec3(60.,0,0); chr(p,0,r); chr(p,1,r); float d=r.x; float b=min(bones(p,0),bones(p,1)), hd=heads(p); float a=arch(p), s=gskull(p), g=p.y;
#ifdef NOBALL
    s=60.;
#endif
#ifdef GWORLD
    { vec3 w=vec3(60.,0,0); gworld(p,w); a=max(abs(w.x)-.05,0.)+(w.y==21.?.2:0.); g=9.; }
#endif
#ifdef PROPS
    vec3 pr=vec3(60.,0,0); props(p,pr); float pd=pr.y<.5?max(pr.x,.12):pr.x;
#else
    float pd=60.;
#endif
    float st=max(.022,min(min(min(d,min(b,hd)),min(a,s)),min(abs(g)+.02,abs(pd)+.012))*.8); if(d<0.) st=min(st,.03);
    if(d<0.){ if(r.y==3.) ey+=st*3.; else if(r.y==2.||r.y==12.) sf+=st*.62; else if(r.y==19.) mt+=st*9.; else if(r.y==5.) sf+=st*1.0; else sf+=st*.8; if(d>-.022) sf+=st*1.6; }
    bn+=st*(smoothstep(.012,-.012,b)+.36*smoothstep(.014,-.014,hd)); bg+=st*smoothstep(.03,-.03,a)*exp(-t*.11); mt+=st*smoothstep(.02,-.02,s)*.85; if(pd<.02){ float sh=smoothstep(.035,.0,abs(pd)); mt+=st*(sh*3.4+.12); }
    if(g<0.){ bg+=.02; break; } t+=st; }
  // the words are cut out of lead: one flat sheet, sharp, with a fainter edge behind for the thickness
  if(uTd>0.) for(int i=0;i<3;i++){ vec3 n=uTn, o=uTc-n*float(i)*.03; float x=dot(o-ro,n)/dot(rd,n); vec3 q=ro+rd*x-o; vec2 k=vec2(dot(q,uTr),dot(q,uTu))/uTs; if(max(abs(k.x),abs(k.y))<1.) wd+=(i==0?.16:.012)*smoothstep(.006,-.006,texture(uTxt,k*.5+.5).r); }
  // pupils stay, so the faces can act
  for(int c=0;c<2;c++){ vec3 h=J[c*15+2]; vec3 q0=(ro-h)*HD[c], qd=rd*HD[c]; if(qd.z<0.){ for(int s=-1;s<2;s+=2){ float x=(.34-q0.z)/qd.z; vec3 e=q0+qd*x; vec4 E=EY[c]; vec2 k=(E.xy-vec2(float(s)*E.w,0.))*vec2(.05,.055); pu=max(pu,smoothstep(1.1,.9,length((e.xy-vec2(float(s)*.127,.055)-k)/vec2(.045,.06)))); } } }
  oN=vec4(sf,bn,bg,1.); oL=vec4(wd,ey,mt,1.); oS=vec4(1.,1.,pu,0.); }
//== LOOK
void main(){ IR=ivec2(uR); float S=uR.y/1920.; vec2 px=gl_FragCoord.xy; if(maskHide(px/S)) discard; vec4 a=vec4(0),b=vec4(0),c=vec4(0); for(int i=0;i<5;i++){ ivec2 q=clamp(ivec2(px+vec2(i==1?1.:i==2?-1.:0.,i==3?1.:i==4?-1.:0.)*1.1*S),ivec2(0),IR-1); a+=texelFetch(gN,q,0); b+=texelFetch(gL,q,0); c+=texelFetch(gS,q,0); } a/=5.; b/=5.; c/=5.;
  vec2 q=px/S; float x=.0; x+=1.-exp(-a.x*1.15); x*=.46; x+=.78*(1.-exp(-a.y*8.)); x+=.42*(1.-exp(-a.z*7.)); x+=1.1*(1.-exp(-b.x*22.))+.40*(1.-exp(-b.y*3.))+.72*(1.-exp(-b.z*3.4)); x=mix(x,.05,c.z*.88);
  float cloud=fb(q*.0022+vec2(0,uT*.05)); x+=.05+.07*cloud; x=x/(1.+x*.18); x+=.035*(h2(q+floor(uT*30.)*7.)-.5)+.02*(n2(q*.35)-.5);
  vec3 o=mix(vec3(.004,.016,.045),vec3(.03,.17,.36),smoothstep(0.,.28,x)); o=mix(o,vec3(.20,.62,.86),smoothstep(.2,.62,x)); o=mix(o,vec3(.93,1.,1.),smoothstep(.55,1.08,x)); 
  // the film's own marks: clips, a scale, a letter of lead
  if(q.x>1012.&&q.x<1016.+(mod(floor(q.y/24.),5.)<1.?34.:18.)&&fract(q.y/24.)<.13&&q.y>250.&&q.y<1650.) o=mix(o,vec3(.8,.95,1.),.7);
  oC=vec4(o,smoothstep(.75,1.1,x)*.55); }
