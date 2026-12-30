shader_type spatial;
render_mode cull_back, specular_schlick_ggx;
varying vec3 world_p;
float hash(vec2 p){
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
    q+=dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
float value_noise(vec2 p){
    vec2 i=floor(p),u=fract(p);u*=u*(3.0-2.0*u);
    return mix(mix(hash(i),hash(i+vec2(1.,0.)),u.x),mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.)),u.x),u.y);
}
void vertex(){world_p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment(){
    vec2 p=world_p.xz;
    float r=length(p);
    vec2 q=vec2(dot(p,vec2(.79,.61)),dot(p,vec2(-.61,.79)));
    float a=value_noise(q*1.65);
    float b=value_noise(q*5.2);
    float c=value_noise(q*17.);
    float d=value_noise(q*65.);
    float g=value_noise(q*188.);
    float layer=.29*a+.23*b+.18*c+.16*d+.14*g;
    vec2 fiss=q*vec2(1.5,4.2)+vec2(.15*c,1.08*a+.4*b+.12*c+.025*d);
    float cut=abs(value_noise(fiss)-.49);
    float vein=(1.-smoothstep(.003,.022,cut))*(.23+.6*g);
    float lightwell=1.-smoothstep(.32,3.8,r);
    vec3 slate=mix(vec3(.059,.092,.11),vec3(.134,.187,.186),smoothstep(.20,.80,layer));
    slate+=vec3(.039,.016,.004)*smoothstep(.50,.90,b)*smoothstep(.23,.89,a);
    float metallic=smoothstep(.71,.85,g)*smoothstep(.51,.68,layer)*smoothstep(.67,.89,d);
    slate=mix(slate,vec3(.37,.267,.12),vein*(.27+.64*metallic));
    slate+=vec3(.22,.17,.08)*metallic*smoothstep(.57,.85,c);
    float shade=.74+.25*lightwell;
    float contact=mix(.44,1.,smoothstep(.18,.60,r+.044*b));
    ALBEDO=slate*shade*contact;
    METALLIC=.055+.32*metallic;
    ROUGHNESS=.89-.26*layer-.19*metallic;
    float relief=.012*(.3*a+.26*b+.21*c+.08*d)-.00037*vein;
    vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
    vec3 r1=cross(dy,NORMAL);
    vec3 r2=cross(NORMAL,dx);
    float det=dot(dx,r1);
    NORMAL=normalize(max(abs(det),.0000001)*NORMAL-sign(det)*(dFdx(relief)*r1+dFdy(relief)*r2)*.58);
}
