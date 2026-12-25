#version 300 es
precision highp float;
uniform vec2 res;
uniform float time;
out vec4 outColor;
const float PI=3.14159265;
float ease(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
float press(){return ease((time-.12)/1.55)*(1.-ease((time-2.4)/2.3));}
vec3 orbcenter(){return vec3(-.12+.09*ease(time/4.7),1.57-.56*press(),-.1);}
float sdBox(vec3 p,vec3 b,float r){vec3 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float smoothMax(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return max(a,b)+h*h*k*.25;}
float sphere(vec3 p){return length(p-orbcenter())-.64;}
float jelly(vec3 p){
 float pr=press();vec3 c=orbcenter();
 float rr=length(p.xz-c.xz);
 float top=smoothstep(.15,.80,p.y);
 float wave=(.037*pr+.035*exp(-pow((time-4.1)/.7,2.)))*sin(13.*(rr-.55)-5.*time)*exp(-pow((rr-.93)/.58,2.));
 float bulge=.145*pr*exp(-pow((rr-.78)/.30,2.));
 vec3 q=p;
 q.xz/=1.+.045*pr*sin(clamp(p.y/.82,0.,1.)*PI);
 q.y-=top*(wave+bulge);
 float g=sdBox(q-vec3(0.,.43,0.),vec3(1.09,.17,.98),.24);
 return smoothMax(g,-sphere(p)+.009,.055);
}
vec2 scene(vec3 p){float j=jelly(p),s=sphere(p);return j<s?vec2(j,1.):vec2(s,2.);}
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
vec3 normal(vec3 p,float type){
 const float e=.0016;vec2 h=vec2(e,0.);
 if(type==2.)return normalize(p-orbcenter());
 return normalize(vec3(jelly(p+h.xyy)-jelly(p-h.xyy),jelly(p+h.yxy)-jelly(p-h.yxy),jelly(p+h.yyx)-jelly(p-h.yyx)));
}
vec2 trace(vec3 ro,vec3 rd,float maxT){
 // Use bounding sphere to avoid evaluating the heavy material on empty pixels.
 vec3 oc=ro-vec3(0.,.85,0.); float b=dot(oc,rd);
 float d=b*b-dot(oc,oc)+5.5;
 if(d<0.)return vec2(-1.,0.);
 float th=max(.01,-b-sqrt(d));float end=min(maxT,-b+sqrt(d));
 for(int i=0;i<75;i++){
  if(th>end)break;
  vec2 s=scene(ro+rd*th);
  if(s.x<.0017)return vec2(th,s.y);
  th+=max(s.x*.72,.002);
 }
 return vec2(-1.,0.);
}
float softbox(vec3 r,vec3 dir,float wx,float wy){
 dir=normalize(dir);vec3 side=normalize(cross(dir,vec3(0.,1.,0.)));
 vec3 up=cross(side,dir);
 float x=abs(dot(r,side)),y=abs(dot(r,up));
 return (1.-smoothstep(wx,wx+.07,x))*(1.-smoothstep(wy,wy+.07,y))*smoothstep(.55,.78,dot(r,dir));
}
vec3 environment(vec3 r){
 vec3 color=mix(vec3(.013,.029,.04),vec3(.12,.17,.20),smoothstep(-.15,.85,r.y));
 color+=vec3(3.2,2.45,1.58)*softbox(r,vec3(-.7,1.,.7),.38,.26);
 color+=vec3(1.15,2.05,3.0)*softbox(r,vec3(.65,.61,-.95),.27,.41);
 color+=vec3(2.6,2.45,2.2)*softbox(r,vec3(1.,.48,.5),.09,.50);
 color+=vec3(.45,.14,.08)*softbox(r,vec3(-.45,.2,-1.),.45,.18);
 return color;
}
float sphereShadow(vec3 p,vec3 l){
 vec3 sc=orbcenter()-p;float h=dot(sc,l);
 float r=length(sc-h*l);
 return h>0.?mix(.35,1.,smoothstep(.44,.9,r)):1.;
}
vec3 shade(vec3 p,vec3 n,vec3 rd,float kind){
 vec3 l1=normalize(vec3(-.65,1.15,.7)),l2=normalize(vec3(.65,.8,-1.));
 float d1=max(0.,dot(n,l1)),d2=max(0.,dot(n,l2));
 vec3 v=-rd;float facing=max(0.,dot(n,v));float fresnel=.035+.965*pow(1.-facing,5.);
 vec3 r=reflect(rd,n);
 if(kind==2.){
  // Dark iridescent ceramic, broad specular reflections, warm and cool edge lights.
  vec3 base=vec3(.027,.19,.23);
  vec3 coat=environment(normalize(r+vec3(.005*sin(45.*p.x),0.,0.)));
  return base*(.38+.93*d1+.68*d2)+coat*(.42+.45*fresnel)+vec3(.012,.035,.047);
 }
 float tone=.58+.25*sin(2.6*p.x+1.5*p.z)+.13*sin(8.*p.z+2.7*p.x);
 vec3 base=mix(vec3(.32,.021,.005),vec3(.98,.20,.018),clamp(tone+.18*p.y,0.,1.));
 // Warm subsurface glow beneath the lacquer-like wet specular layer.
 float occ=sphereShadow(p,l1);
 vec3 diffuse=base*(.23+1.20*d1*occ+.37*d2);
 vec3 rim=base*vec3(1.0,.38,.07)*(.37*pow(1.-facing,2.)+.15*max(0.,dot(-n,l2)));
 vec3 spec=environment(r)*(.13+.72*fresnel);
 float fine=hash(floor(p.xz*123.))*0.018;
 return diffuse+rim+spec+fine;
}
vec3 floorColor(vec3 p,vec3 rd){
 float rr=length(p.xz*vec2(.82,.93));
 float shadow=1.-.83*exp(-pow(rr/1.53,6.));
 float halo=.022+ .067*exp(-dot(p.xz-vec2(-.8,.8),p.xz-vec2(-.8,.8))*.075);
 float noise=(hash(floor(p.xz*160.))-.5)*.006;
 vec3 c=vec3(.75,1.,1.02)*(halo+noise)*shadow;
 // Shallow reflective stage: a soft mirror reflection of actual moving geometry.
 if(rr<3.6){
  vec3 refl=reflect(rd,vec3(0.,1.,0.)); vec2 h=trace(p+vec3(0.,.008,0.),refl,10.);
  if(h.x>0.){
   vec3 pp=p+vec3(0.,.008,0.)+refl*h.x;
   float fade=.15*exp(-.30*h.x*h.x)*(1.-smoothstep(2.5,3.6,rr));
   c+=fade*shade(pp,normal(pp,h.y),refl,h.y);
  }
 }
 return c;
}
void main(){
 vec2 uv=(gl_FragCoord.xy-.5*res)/res.x;
 float q=ease(time/6.);
 vec3 ro=vec3(3.00-.18*q,2.55-.08*q,4.90-.14*q);
 vec3 target=vec3(0.,.76,0.);
 vec3 fw=normalize(target-ro),right=normalize(cross(fw,vec3(0.,1.,0.))),up=cross(right,fw);
 vec3 rd=normalize(fw+.56*(uv.x*right+uv.y*up));
 float tf=rd.y<-.001?-ro.y/rd.y:100.;
 vec2 h=trace(ro,rd,tf);
 vec3 c;
 if(h.x>0.){
  vec3 p=ro+rd*h.x;vec3 n=normal(p,h.y);c=shade(p,n,rd,h.y);
 }else if(tf<100.)c=floorColor(ro+rd*tf,rd);
 else c=vec3(.019,.028,.034);
 // Photograph-like tone curve, gentle vignette, not a text or image overlay.
 c*=1.08*(1.-.15*dot(uv,uv));
 c=c/(1.+c);c=pow(max(c,0.),vec3(.4545));
 outColor=vec4(c,1.);
}
