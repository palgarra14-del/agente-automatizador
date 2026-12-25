#version 300 es
precision highp float;
uniform vec2 res;
uniform float time;
out vec4 outColor;
const float PI=3.14159265359;
const float R=1.42;
const float r=R*.5;
float ease(float x){x=clamp(x,0.,1.);return x*x*(3.-2.*x);}
// Start moving at frame one. The disk turns against the direction of orbit.
float theta(){return .36+2.*PI*time/6.4;}
vec2 center(){return r*vec2(cos(theta()),sin(theta()));}
vec2 point(){return vec2(2.*r*cos(theta()),0.);}
float cyl(vec3 p,float rad,float h,float rounding){vec2 q=vec2(length(p.xz)-rad,abs(p.y)-h)+rounding;return min(max(q.x,q.y),0.)+length(max(q,0.))-rounding;}
float ring(vec3 p,float rad,float width,float height,float roundoff){vec2 q=vec2(abs(length(p.xz)-rad)-width,abs(p.y)-height)+roundoff;return min(max(q.x,q.y),0.)+length(max(q,0.))-roundoff;}
float capsule(vec3 p,vec3 a,vec3 b,float rad){vec3 v=b-a;return length(p-a-v*clamp(dot(p-a,v)/dot(v,v),0.,1.))-rad;}
vec2 best(vec2 a,float d,float id){return d<a.x?vec2(d,id):a;}
vec2 map(vec3 p){
 // The contact between the fixed circle R and a disk r=R/2 is exact.
 // Trace and pin float above the pitch plane, preventing physical intersections.
 vec2 a=vec2(cyl(p-vec3(0,.045,0),1.66,.08,.035),1.);
 a=best(a,ring(p-vec3(0,.22,0),R+.09,.09,.13,.025),2.);
 vec2 c=center();vec3 q=p-vec3(c.x,.227,c.y);
 a=best(a,cyl(q,r,.093,.017),3.);
 a=best(a,ring(q-vec3(0,.065,0),r-.055,.023,.02,.008),4.);
 a=best(a,cyl(q-vec3(0,.102,0),.10,.033,.014),2.);
 vec2 v=point();
 a=best(a,capsule(p,vec3(c.x,.345,c.y),vec3(v.x,.345,v.y),.027),4.);
 a=best(a,length(p-vec3(v.x,.365,v.y))-.062,5.);
 // The traced segment is generated from extrema actually traversed so far.
 float t=theta();float from=.36;float mx=t>=2.*PI?R:R*cos(from);float mn=t>=PI?-R:R*cos(t);
 mx=max(mx,R*cos(t));
 if(mx-mn>.013){a=best(a,capsule(p,vec3(mn,.406,0),vec3(mx,.406,0),.011),5.);}
 return a;
}
vec2 trace(vec3 ro,vec3 rd,float limit){
 vec3 oc=ro-vec3(0,.22,0);float b=dot(oc,rd),disc=b*b-dot(oc,oc)+3.13;
 if(disc<0.)return vec2(100,0);float t=max(.01,-b-sqrt(disc)),end=min(limit,-b+sqrt(disc));
 for(int i=0;i<80;i++){if(t>end)break;vec2 a=map(ro+t*rd);if(a.x<.0010)return vec2(t,a.y);t+=max(.0014,a.x*.83);}
 return vec2(100,0);
}
vec3 norm(vec3 p){vec2 e=vec2(.0013,0);return normalize(vec3(map(p+e.xyy).x-map(p-e.xyy).x,map(p+e.yxy).x-map(p-e.yxy).x,map(p+e.yyx).x-map(p-e.yyx).x));}
float softbox(vec3 r,vec3 d,float wx,float wy){d=normalize(d);vec3 side=normalize(cross(d,vec3(0,1,0))),up=cross(side,d);return (1.-smoothstep(wx,wx+.12,abs(dot(r,side))))*(1.-smoothstep(wy,wy+.10,abs(dot(r,up))))*smoothstep(.50,.75,dot(r,d));}
vec3 env(vec3 r){vec3 c=mix(vec3(.012,.019,.027),vec3(.08,.13,.17),smoothstep(-.4,.85,r.y));c+=vec3(1.7,1.48,1.2)*softbox(r,vec3(-.2,.95,-.35),.52,.25);c+=vec3(3.1,2.52,1.8)*softbox(r,vec3(-.6,.9,.52),.41,.25);c+=vec3(1.4,2.8,3.8)*softbox(r,vec3(.85,.72,-.83),.23,.43);c+=vec3(2.6,2.45,2.2)*softbox(r,vec3(.8,.3,.5),.09,.45);return c;}
float hash(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
vec3 shade(vec3 p,vec3 n,vec3 rd,float id){
 vec3 l=normalize(vec3(-.6,1.25,.7));float diff=max(0.,dot(n,l));float facing=max(0.,dot(n,-rd));float fresnel=pow(1.-facing,3.);
 vec2 q=p.xz-center();float aa=atan(p.z,p.x);float rad=length(p.xz);float fine=hash(floor(p.xz*230.));
 vec3 rdir=reflect(rd,n);vec3 c;
 if(id==1.){
  // Subtle engraved geometry on the dark machine base, not an image overlay.
  float rails=1.-smoothstep(.003,.008,abs(rad-1.10));float ax=1.-smoothstep(.002,.006,abs(p.z));
  c=vec3(.027,.047,.061)*(.48+1.15*diff)+env(rdir)*.035+vec3(.045,.075,.09)*max(rails,ax)*step(.45,n.y);
 }else if(id==2.){
  float grain=sin(aa*210.+fine*.8)*.008;
  vec3 refl=env(normalize(rdir+grain*vec3(n.z,0,-n.x)));
  c=vec3(.13,.21,.23)*(.35+diff*.9)+refl*(.43+.36*fresnel);
  if(n.y>.5&&rad>R+.02){float tick=1.-smoothstep(.025,.065,abs(fract(aa/(2.*PI)*48.+.5)-.5));float tickrad=smoothstep(R+.038,R+.065,rad)*(1.-smoothstep(R+.135,R+.15,rad));c+=vec3(.36,.44,.47)*tick*tickrad;}
 }else if(id==3.){
  // Brushed copper disk: concentric machining texture + broad reflections.
  float turn=sin(240.*length(q)+fine*.8);vec3 refl=env(normalize(rdir+.012*turn*vec3(n.z,.2,-n.x)));
  c=vec3(.32,.095,.023)*(.22+.55*diff)+refl*vec3(.77,.37,.14)*(.65+.4*fresnel);
  if(n.y>.7){float a=atan(q.y,q.x)+theta();float tick=1.-smoothstep(.023,.055,abs(fract(a/(2.*PI)*24.+.5)-.5));c+=vec3(.23,.115,.045)*tick*smoothstep(r-.15,r-.115,length(q));}
 }else if(id==4.){c=vec3(.18,.34,.38)*(.35+diff)+env(rdir)*.40;}
 else{c=vec3(.10,.82,.77)*(1.+diff)+env(rdir)*.20+vec3(.03,.16,.16)*fresnel;}
 // Contact shading from the moving wheel, smooth and geometry dependent.
 if(id==1.)c*=mix(.48,1.,smoothstep(r-.05,r+.20,length(q)));
 c*=.97+.06*fine;
 return c;
}
void main(){
 vec2 uv=(gl_FragCoord.xy-.5*res)/res.x;
 float q=ease(time/8.);vec3 ro=vec3(.47-.38*q,5.8,2.25-.35*q);vec3 target=vec3(0,.16,0);
 vec3 fw=normalize(target-ro),right=normalize(cross(fw,vec3(0,1,0))),up=cross(right,fw);vec3 rd=normalize(fw+.65*(uv.x*right+uv.y*up));
 float tf=rd.y<0.?(-.04-ro.y)/rd.y:100.;vec2 h=trace(ro,rd,tf);vec3 c;
 if(h.x<100.){vec3 p=ro+h.x*rd;c=shade(p,norm(p),rd,h.y);}
 else{vec3 p=ro+tf*rd;float r=length(p.xz);float vign=.59+.41*exp(-dot(p.xz,p.xz)*.12);float sh=mix(.28,1.,smoothstep(1.57,2.15,r));c=vec3(.036,.054,.071)*sh*vign;}
 c*=1.08*(1.-.15*dot(uv,uv));c=pow(c/(1.+c),vec3(.4545));outColor=vec4(c,1.);
}
