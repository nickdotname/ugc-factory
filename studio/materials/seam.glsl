// Which material a pixel belongs to. Kind 0: one material. 1-8: the new one grows out of something in the scene. 9: the bands.
uniform int uKind, uN, uMine; uniform float uP; uniform vec2 uA0, uA1, uA2;
float sh(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float sn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(sh(i),sh(i+vec2(1,0)),f.x),mix(sh(i+vec2(0,1)),sh(i+vec2(1,1)),f.x),f.y); }
float sf(vec2 p){ return sn(p)*.5+sn(p*2.03+7.)*.27+sn(p*4.1+3.)*.15+sn(p*8.3)*.08; }
float bandY(vec2 p){ return (p.y+.16*p.x+90.*sin(p.x*.0045+uP*2.)*.35)/205.+uP*5.2; }
// above 0 = the new material, in pixels from the seam
float seamF(vec2 p){
  float e=uP; vec2 a=.5*(uA0+uA1);
  if(uKind==1){ vec2 c=floor(p/24.)*24.+12.; return e*1750.-length(c-uA0)-260.*sh(c)-60.; }                      // stitches put in, cell by cell, out from Dylan
  if(uKind==2){ float y=1920.-p.y; vec2 q=vec2(p.x*.0042,y*.0042); return e*2650.-y-420.*sf(q*1.3)-260.*sn(vec2(p.x*.011,1.)) ; }             // sauce poured from the top
  if(uKind==3){ vec2 c=vec2(p.x,p.y*.35+p.x*.25); return e*1700.-p.x-150.*sn(vec2(p.y*.045,2.))-90.*sn(vec2(p.y*.16,5.))-110.; }                  // the side of the chalk dragged across
  if(uKind==4){ return e*1950.-length(p-uA2)-620.*sf(p*.006)+40.; }                                               // the paper sun burns through
  if(uKind==5){ return p.y-1960.+e*2010.; }                                                                       // a scanner's bar comes down
  if(uKind==6){ vec2 d=p-uA2; float g=atan(d.y,d.x); return e*e*1900.-length(d)*(1.+.05*sin(g*9.+e*9.)); }         // the ball blows up
  if(uKind==7){ vec2 d=abs(p-a); vec2 c=floor(p/30.); float r=max(max(d.x,d.y),(d.x+d.y)*.7071); return e*1750.-r-240.*sh(vec2(floor((d.x>d.y?p.y:p.x)/30.),7.)); }  // traces routed outwards
  if(uKind==8){ return e*1900.-length(p-uA1)-160.*sn(p*.012)-120.*sn(vec2(p.x*.09+p.y*.03,p.y*.012))-50.; }          // wool creeps out from Nick
  return -1e4; }
int bandOf(vec2 p,out float f){ float y=bandY(p); f=fract(y); int k=int(floor(y)); int n=uN; return ((k*4)%n+n)%n; }
float openF(vec2 p){ float e=1.-clamp(uP*1.755/.32,0.,1.); return e; }
int ownerOf(vec2 p){ if(uN==1) return 0; if(uKind<9) return seamF(p)>0.?1:0; float f; int k=bandOf(p,f);
  float a=clamp(uP/.16,0.,1.), z=clamp((uP-.80)/.17,0.,1.); float side=mod(floor(bandY(p)),2.)<1.?p.x:1080.-p.x; if(side>a*a*(3.-2.*a)*1100.) return uN-1; if(length(p-uA0)<z*z*1800.) return 0; return k; }
bool maskHide(vec2 p){ if(uN==1) return false; if(uKind<9){ float f=seamF(p); return uMine==0?f>14.:f<-14.; }
  if(ownerOf(p)==uMine) return false; return ownerOf(p+vec2(0,14))!=uMine&&ownerOf(p-vec2(0,14))!=uMine; }
