// smooths the stair steps the ray pass leaves (one sample a pixel), along the edge it finds
layout(location=0) out vec4 oC; in vec2 uv; uniform vec2 uR; uniform sampler2D uI;
float L(vec3 c){ return dot(min(c,1.),vec3(.299,.587,.114)); }
void main(){ vec2 e=1./uR; vec4 m=texture(uI,uv); float M=L(m.rgb), a=L(texture(uI,uv+vec2(-1,-1)*e).rgb), b=L(texture(uI,uv+vec2(1,-1)*e).rgb), c=L(texture(uI,uv+vec2(-1,1)*e).rgb), d=L(texture(uI,uv+e).rgb);
  float lo=min(M,min(min(a,b),min(c,d))), hi=max(M,max(max(a,b),max(c,d))); if(hi-lo<max(.05,hi*.10)){ oC=m; return; }
  vec2 g=vec2(-((a+b)-(c+d)),(a+c)-(b+d)); float r=max((a+b+c+d)*.03,.0078), k=1./(min(abs(g.x),abs(g.y))+r); g=clamp(g*k,-8.,8.)*e;
  vec4 A=.5*(texture(uI,uv+g*(1./3.-.5))+texture(uI,uv+g*(2./3.-.5))), B=A*.5+.25*(texture(uI,uv-g*.5)+texture(uI,uv+g*.5)); float l=L(B.rgb); oC=l<lo||l>hi?A:B; oC.a=m.a; }
