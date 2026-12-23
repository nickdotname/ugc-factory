// out of the Sun and across: Mercury, Venus, the Earth coming up. The camera rides behind the light; the Sun is at its back
float crat(vec3 n,float f){ vec3 p=n*f,i=floor(p); float r=0.; for(int a=0;a<8;a++){ vec3 g=i+vec3(a&1,(a>>1)&1,(a>>2)&1); vec3 h=h33(g); float d=length(p-g-h*.5+.25*0.),s=.18+.28*h.x; r+=smoothstep(s,s*.7,d)*-.8+smoothstep(s*.25,0.,abs(d-s))*.7; } return r; }
void main(){ vec3 o,d; ray(o,d); float T=1e4,L=0.; vec3 S=normalize(vec3(.42,.38,-1.)); vec4 P[3]; P[0]=vec4(-2.35,.5,34.,1.7); P[1]=vec4(2.9,-1.0,76.,2.6); P[2]=vec4(0.,-.6,132.,8.); int id=-1;
  for(int i=0;i<3;i++){ vec2 h=sph(o,d,P[i]); if(h.x>0.&&h.x<T){ T=h.x; id=i; } }
  // dust and stars drawn out by the speed
  float a=atan(d.y,d.x),rr=length(d.xy)/max(d.z,.05); for(int k=0;k<4;k++){ float n=46.+31.*float(k); float c=floor((a/(2.*PI)+.5)*n+float(k)*.37),x=fract((a/(2.*PI)+.5)*n+float(k)*.37)-.5; float h=h11(c*7.3+float(k)*91.); float z=fract(1./max(rr,.02)*(.10+.05*float(k))+h*9.+uT*(.45+.6*h)*uA); float w=.10+.35*rr; L+=(id<0?1.:.25)*smoothstep(w,0.,abs(x))*pow(z,14.)*(.25+.9*h)*sat(rr*2.6)*uA; }
  if(id<0) L+=step(.9975,h31(floor(d*210.)))*.5*h31(floor(d*210.)+3.);
  if(id>=0){ vec3 p=o+d*T,n=(p-P[id].xyz)/P[id].w; float mu=sat(dot(n,S)),lim=1.-sat(-dot(n,d));
    if(id==0){ float cr=crat(n,3.)+.6*crat(n,7.)+.35*crat(n,15.); vec3 q=n*9.; vec3 m=normalize(n+.22*vec3(crat(n+.02,3.)-crat(n,3.),crat(n+vec3(0,.03,0),7.)-crat(n,7.),0)); L=sat(dot(m,S)*1.05)*(.36+.22*fbm(q)+.16*cr); }
    if(id==1){ float b=fbm(vec3(n.x*1.6+uT*.05,n.y*7.+1.6*fbm(n*3.+uT*.05),n.z*1.6)); L=(mu*.9+.06)*(.55+.55*b)+pow(lim,4.)*.5*mu; }
    if(id==2){ float ld=smoothstep(.49,.55,fbm(n*2.6+4.)),cl=smoothstep(.44,.72,fbm(n*4.6+vec3(uT*.02,0,0)+.9*fbm(n*9.))); vec3 hv=normalize(S-d); L=mu*(mix(.07,.24+.12*fbm(n*22.),ld)+cl*.85)+(1.-ld)*(1.-cl)*pow(sat(dot(n,hv)),40.)*.9+pow(lim,3.5)*.75*(mu*.8+.2); } }
  if(id!=2){ vec3 e=P[2].xyz-o; float t=dot(e,d),r=length(e-d*t)-P[2].w; if(t>0.&&r>0.) L+=.55*exp(-r*2.6); }
  float gl=0.; for(int i=0;i+1<uN;i++){ float k=1.-float(i)/float(uN); float r=rayseg(o,d,uTrail[i].xyz,uTrail[i+1].xyz,min(T,300.)); gl+=k*(.0009/(r*r+.0004)+.008/(r+.05)); }
  vec3 b=uBead.xyz-o; float rb=length(b-d*max(dot(b,d),0.)); L+=gl*.5+uBead.w*(.004/(rb*rb+.0012)+.02/(rb+.12));
  L=mix(L,2.8,uB*uB); O=vec4(L,min(T,300.),0,1); }
