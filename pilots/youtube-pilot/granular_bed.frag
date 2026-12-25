#version 300 es
precision highp float;
uniform vec2 res;
uniform float time;
uniform highp sampler2D heightfield;
uniform vec3 toolPose;
out vec4 outColor;
const vec2 HALF=vec2(1.2,1.8);
const float RAD=.39;
float hash(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float surface(vec2 p){
 vec2 size=vec2(textureSize(heightfield,0));vec2 uv=clamp((p/HALF*.5+.5)*size-.5,vec2(0),size-1.);
 ivec2 i=ivec2(floor(uv)),j=min(i+1,ivec2(size)-1);vec2 f=fract(uv);
 float a=texelFetch(heightfield,i,0).r,b=texelFetch(heightfield,ivec2(j.x,i.y),0).r;
 float c=texelFetch(heightfield,ivec2(i.x,j.y),0).r,d=texelFetch(heightfield,j,0).r;
 return mix(mix(a,b,f.x),mix(c,d,f.x),f.y);
}
vec3 surfaceNormal(vec2 p){float e=.012;vec2 x=vec2(e,0);return normalize(vec3(surface(p-x)-surface(p+x),2.*e,surface(p-x.yx)-surface(p+x.yx)));}
vec2 boxRange(vec3 ro,vec3 rd,vec3 lo,vec3 hi){vec3 a=(lo-ro)/rd,b=(hi-ro)/rd;vec3 mn=min(a,b),mx=max(a,b);return vec2(max(max(mn.x,mn.y),mn.z),min(min(mx.x,mx.y),mx.z));}
float ballHit(vec3 ro,vec3 rd){vec3 oc=ro-toolPose;float b=dot(oc,rd),c=dot(oc,oc)-RAD*RAD,d=b*b-c;return d>=0.&&-b-sqrt(d)>0.?-b-sqrt(d):100.;}
float bedHit(vec3 ro,vec3 rd){
 vec2 q=boxRange(ro,rd,vec3(-HALF.x,.12,-HALF.y),vec3(HALF.x,.86,HALF.y));
 if(q.x>q.y||q.y<0.)return 100.;float t=max(q.x,0.);
 for(int i=0;i<80;i++){
  if(t>q.y)return 100.;vec3 p=ro+t*rd;float d=p.y-surface(p.xz);
  if(d<.0017){return t;}
  t+=max(.0015,d*.48);
 }
 return 100.;
}
float shadowBall(vec3 p,vec3 l){vec3 d=toolPose-p;float proj=dot(d,l);float away=length(d-proj*l);return proj>0.?mix(.30,1.,smoothstep(RAD*.78,RAD+.17,away)):1.;}
vec3 light1=normalize(vec3(-.75,1.5,.7));
vec3 light2=normalize(vec3(.8,1.,-.7));
float softbox(vec3 r,vec3 d,vec2 w){d=normalize(d);vec3 side=normalize(cross(d,vec3(0,1,0))),up=cross(side,d);return (1.-smoothstep(w.x,w.x+.065,abs(dot(r,side))))*(1.-smoothstep(w.y,w.y+.065,abs(dot(r,up))))*smoothstep(.55,.8,dot(r,d));}
vec3 studio(vec3 r){vec3 c=mix(vec3(.13,.15,.18),vec3(.64,.69,.74),smoothstep(-.5,.95,r.y));c+=vec3(3.1,2.7,2.25)*softbox(r,vec3(-.7,1.,.2),vec2(.31,.39));c+=vec3(1.45,2.1,2.9)*softbox(r,vec3(.7,.82,-.7),vec2(.18,.51));c+=vec3(1.6)*softbox(r,vec3(.55,.15,1.),vec2(.08,.38));return c;}
vec3 sand(vec3 p,vec3 rd,vec3 n){
 // A deterministic microfacet field on the actual height surface. It supplies
 // visible grain-scale shading, not individually simulated grains.
 vec2 grain=p.xz*145.;float a=hash(floor(grain)),b=hash(floor(grain)+42.);
 vec2 f=fract(grain)-.5;float pebble=exp(-dot(f,f)*13.);
 float coarse=noise(p.xz*14.);float fine=noise(p.xz*63.);
 vec3 micro=normalize(n+vec3((a-.5)*.36*pebble,0.,(b-.5)*.36*pebble));
 float shade=.25+1.12*max(0.,dot(micro,light1))*shadowBall(p,light1)+.23*max(0.,dot(micro,light2));
 float cavity=clamp(.65+.35*n.y,0.,1.);
 vec3 base=mix(vec3(.26,.095,.025),vec3(.91,.55,.18),.48+.20*coarse+.13*fine+.25*(a-.5));
 float tiny=pow(max(0.,dot(reflect(-light1,micro),-rd)),40.)*pebble*.15;
 return base*shade*cavity*(.79+.27*pebble)+tiny;
}
vec3 sphere(vec3 p,vec3 rd){
 vec3 n=normalize(p-toolPose);vec3 r=reflect(rd,n);
 // Brushed ceramic-metal sphere with tactile grooves that rotate as it travels.
 float theta=atan(n.z,n.y)+time*.3;float bands=sin(theta*145.+sin(n.x*12.)*.6);
 r=normalize(r+.009*bands*vec3(n.z,0,-n.x));
 vec3 ref=studio(r);
 float facing=max(0.,dot(n,-rd));
 vec3 col=vec3(.11,.18,.21)*(.45+.8*max(0.,dot(light1,n)))+ref*vec3(.67,.79,.83)*(.53+.19*pow(1.-facing,3.));
 // Warm ground bounced light towards the lower half.
 return col+vec3(.3,.14,.044)*pow(max(0.,-n.y),1.3);
}
vec3 floorColor(vec3 p){
 float boxdist=length(max(abs(p.xz)-HALF,0.));
 float sh=.42+.58*smoothstep(0.,.75,boxdist);
 float texture=.013*(noise(p.xz*90.)-.5);
 return vec3(.17,.21,.23)*(sh+texture)*(.94+.12*exp(-dot(p.xz,p.xz)*.12));
}
void main(){
 vec2 uv=(gl_FragCoord.xy-.5*res)/res.x;
 // Portrait framing: a slow orbit keeps the entire deformation readable.
 float q=smoothstep(5.8,8.,time);
 vec3 target=mix(vec3(toolPose.x*.72,.46,toolPose.z*.82),vec3(0.,.35,0.),q);
 vec3 ro=target+mix(vec3(1.13,3.4,2.1),vec3(.85,5.7,3.3),q);
 vec3 fw=normalize(target-ro),right=normalize(cross(fw,vec3(0.,1.,0.))),up=cross(right,fw);
 vec3 rd=normalize(fw+.57*(uv.x*right+uv.y*up));
 float tf=rd.y<0.?-ro.y/rd.y:100.;
 vec2 bx=boxRange(ro,rd,vec3(-HALF.x-.045,.055,-HALF.y-.045),vec3(HALF.x+.045,.18,HALF.y+.045));
 float base=bx.x<bx.y&&bx.x>0.?bx.x:100.;
 // Low dark tray walls physically contain the granular layer.
 float wall=100.;
 for(int k=0;k<4;k++){
  vec3 lo,hi;float xx=k==0?-1.27:1.2,zz=k==2?-1.87:1.8;
  if(k<2){lo=vec3(xx,.14,-1.87);hi=vec3(xx+.07,.437,1.87);}
  else{lo=vec3(-1.27,.14,zz);hi=vec3(1.27,.437,zz+.07);}
  vec2 hit=boxRange(ro,rd,lo,hi);if(hit.x>0.&&hit.x<hit.y)wall=min(wall,hit.x);
 }
 base=min(base,wall);
 float soil=bedHit(ro,rd),ball=ballHit(ro,rd);float t=min(tf,min(base,min(soil,ball)));
 vec3 p=ro+t*rd;vec3 c;
 if(t==ball)c=sphere(p,rd);
 else if(t==soil){vec3 n=surfaceNormal(p.xz);if(p.y<surface(p.xz)-.02){n=abs(p.x)>HALF.x-.006?vec3(sign(p.x),0,0):vec3(0,0,sign(p.z));}c=sand(p,rd,n);}
 else if(t==base){float edge=abs(p.x)>HALF.x+.035||abs(p.z)>HALF.y+.035?.65:1.;float streak=noise(vec2(p.x*11.+p.z*7.,p.y*190.));c=vec3(.075,.052,.04)*edge*(.84+.4*streak)*(p.y>.40?1.7:1.);}
 else c=floorColor(p);
 c*=1.08*(1.-.13*dot(uv,uv));c=pow(c/(1.+c),vec3(.4545));outColor=vec4(c,1.);
}
