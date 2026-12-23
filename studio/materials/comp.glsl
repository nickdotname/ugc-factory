layout(location=0) out vec4 oC; in vec2 uv; uniform vec2 uR; uniform float uT; uniform float uGlow[10];
uniform sampler2D uL0,uL1,uL2,uL3,uL4,uL5,uL6,uL7,uL8,uL9;
//MASK
vec4 T(int i){ return i==0?texture(uL0,uv):i==1?texture(uL1,uv):i==2?texture(uL2,uv):i==3?texture(uL3,uv):i==4?texture(uL4,uv):i==5?texture(uL5,uv):i==6?texture(uL6,uv):i==7?texture(uL7,uv):i==8?texture(uL8,uv):texture(uL9,uv); }
void main(){ vec2 p=gl_FragCoord.xy/uR.y*1920.; int k=ownerOf(p); vec4 a=T(k); vec3 c=a.rgb; float g=a.a*uGlow[k];
  if(uN>1&&uKind<9){ float f=seamF(p);
    if(uKind==1){ if(abs(f)<70.&&f>0.) c=mix(c,vec3(1.,.95,.8),.35*(1.-f/70.)); }
    if(uKind==2){ float h=smoothstep(130.,0.,f); if(f>0.){ c=mix(c,vec3(.10,.028,.012),h); c+=vec3(1.,.8,.6)*.9*smoothstep(9.,0.,abs(f-34.-10.*sn(p*.03)))*sn(p*.012); } else c*=1.-.45*smoothstep(-60.,0.,f); }
    if(uKind==3&&f>0.){ float h=smoothstep(170.,0.,f)*step(.42,sh(floor(p/3.))*.5+.5*sn(vec2(p.x*.02,p.y*.22))); c=mix(c,vec3(.93,.92,.88),h*.9); }
    if(uKind==4){ if(f>0.){ float h=exp(-f/26.); c=mix(c,vec3(1.,.55,.12)*1.3,h); g=max(g,h); } else c*=1.-.93*smoothstep(-110.,0.,f+30.*sn(p*.05)); }
    if(uKind==5){ float h=exp(-abs(f)/16.); c+=vec3(.75,.95,1.)*h*1.1+vec3(.2,.5,.8)*exp(-abs(f)/90.)*.6; g=max(g,h); }
    if(uKind==6){ float h=exp(-abs(f)/11.); c=mix(c,vec3(1.),h*.95); if(f<0.) c*=1.-.3*exp(f/60.); }
    if(uKind==7){ float h=smoothstep(26.,4.,abs(f-10.)); c=mix(c,vec3(1.,.78,.32)*1.15,h); g=max(g,h*.7); }
    if(uKind==8&&f<0.) c*=1.-.4*exp(f/28.); }
  if(uN>1&&uKind==9){ float f; bandOf(p,f); float y=f*205.; int up=ownerOf(p+vec2(0,24)), dn=ownerOf(p-vec2(0,7)); 
    if(up!=k){ float h=1.; for(int i=1;i<8;i++){ if(ownerOf(p+vec2(0,3.*float(i)))!=k){ h=float(i)/8.; break; } } c*=.35+.65*h; g*=h; } if(dn!=k){ c=mix(c,vec3(1.,.97,.9),.85); } }
  c*=1.-.16*dot(uv-.5,uv-.5)*2.; oC=vec4(c,g); }
