// Irregular mineral faces in rest space. X sign is retained to break bilateral repeats.
vec2 fragments(vec3 p) {
 vec3 i=floor(p),u=fract(p);
 float a=8.,b=8.,id=0.;
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){
   vec3 c=vec3(float(x),float(y),float(z)),q=i+c;
   vec3 d=c+.09+.82*vec3(grain(q+73.),grain(q+11.),grain(q+43.))-u;
   float f=dot(d,d);
   if(f<a){b=a;a=f;id=grain(q+19.7);}else b=min(b,f);
 }
 return vec2(sqrt(b)-sqrt(a),id);
}
vec3 flaked(vec3 n,float height,vec3 d){
 vec3 x=dFdx(d),y=dFdy(d);
 vec3 a=cross(y,n),b=cross(n,x);
 float m=dot(x,a);
 vec3 grad=sign(m)*(a*dFdx(height)+b*dFdy(height))/max(abs(m),1.e-10);
 return normalize(n-grad/(1.+length(grad)*1.3));
}
