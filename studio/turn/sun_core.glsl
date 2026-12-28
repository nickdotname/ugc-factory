// inside the Sun: a piece of light knocking about between hot particles. uBead = where it is and how bright, uTrail = where it has been
uniform sampler2D uOrbs;                                             // 16 x 16 x 16 particles, one to a cell: offset and size
vec4 orb(ivec3 c){ ivec3 m=c&15; vec4 q=texelFetch(uOrbs,ivec2(m.x,255-(m.y*16+m.z)),0); return vec4(vec3(c)+q.xyz,q.w); }
void main(){ vec3 o,d; ray(o,d); float far=13.,T=far,L=0.; vec4 hit=vec4(0);
  ivec3 c=ivec3(floor(o)); vec3 inv=1./(abs(d)+1e-6),sd=sign(d); vec3 side=(sd*(vec3(c)-o)+sd*.5+.5)*inv; ivec3 st=ivec3(sd);
  for(int i=0;i<44;i++){ vec4 s=orb(c); if(length(o-s.xyz)>s.w+.28){ vec2 h=sph(o,d,s); if(h.x>.02&&h.x<T){ T=h.x; hit=s; } }
    float m=min(side.x,min(side.y,side.z)); if(m>T||m>far) break;
    if(side.x==m){ side.x+=inv.x; c.x+=st.x; } else if(side.y==m){ side.y+=inv.y; c.y+=st.y; } else { side.z+=inv.z; c.z+=st.z; } }
  float haze=1.-exp(-T*.105); float boil=fbm(d*3.1+vec3(0,uT*.25,uT*.1)); float bg=.035+.30*boil*boil*boil*2.;
  if(T<far){ vec3 p=o+d*T,n=(p-hit.xyz)/hit.w; vec3 q=p*4.+hit.xyz*7.; float g=fbm(q+fbm(q*1.3+uT*.4)*1.4+vec3(0,uT*.35,0)); float cr=smoothstep(.36,.62,g);   // a crust with fire in the cracks
    vec3 bump=normalize(n+.35*(vec3(vn(q*2.),vn(q*2.+9.),vn(q*2.+17.))-.5)); vec3 l=uBead.xyz-p; float r=length(l); l/=r;
    float dif=sat(dot(bump,l)*.85+.15),sp=pow(sat(dot(reflect(d,bump),l)),36.); float near=uBead.w/(.05+r*r*1.4);
    float rim=pow(1.-sat(-dot(n,d)),3.); float touch=exp(-max(0.,length(uBead.xyz-hit.xyz)-hit.w)*5.);
    L=(.012+.05*cr*cr)+.62*near*(dif*(.25+.75*cr)+sp*1.6)+rim*(.055+.22*near)+(1.-cr)*(.10+.75*touch*uBead.w)*smoothstep(.40,.30,g); }
  L=mix(L,bg,haze);
  float gl=0.; for(int i=0;i+1<uN;i++){ float k=1.-float(i)/float(uN); float r=rayseg(o,d,uTrail[i].xyz,uTrail[i+1].xyz,T); gl+=k*k*(.00055/(r*r+.00012)+.0028/(r+.03)); }
  vec3 b=uBead.xyz-o; float tb=dot(b,d); float rb=length(b-d*max(tb,0.)); float vis=tb<T+.05?1.:.0; L+=gl*.30*(uBead.w*.6+.4)+vis*uBead.w*(.0022/(rb*rb+.0004))+uBead.w*.008/(rb+.10);
  L=mix(L,2.6,uA*uA);                                                // the way out: everything goes to light
  O=vec4(L,T,0,1); }
