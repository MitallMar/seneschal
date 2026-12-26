shader_type spatial;
uniform int facies;
uniform vec3 tint : source_color;
uniform sampler2D face : source_color, repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D detail : hint_normal,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D grit : repeat_enable,filter_linear_mipmap;
uniform float water;
uniform float dip;
uniform float course;
uniform float slide;
uniform float breadth=1.;
uniform bool neck=false;
uniform bool strata=true;
uniform bool trace=true;
varying vec3 w;
varying vec3 n;
void vertex(){
    if(neck){
        float t=VERTEX.x/7.;
        float mid=.99*(1.-t*t)+.18*sin(5.*t);
        VERTEX.z+=(VERTEX.z-mid)*(breadth-1.)*(1.-smoothstep(.0,.94,abs(t)));
    }
    w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    n=MODEL_NORMAL_MATRIX*NORMAL;
}
void fragment(){
    vec3 a=normalize(n);
    vec3 q=pow(abs(a),vec3(4.));
    q/=dot(q,vec3(1.));
    vec3 p=w*.239;
    vec3 col=texture(face,p.zy).rgb*q.x+texture(face,p.xz).rgb*q.y+texture(face,p.xy).rgb*q.z;
    vec2 dx=texture(detail,p.zy).rg-.5;
    vec2 dy=texture(detail,p.xz).rg-.5;
    vec2 dz=texture(detail,p.xy).rg-.5;
    vec3 bump=vec3(0,dx.y,dx.x)*q.x+vec3(dy.x,0,dy.y)*q.y+vec3(dz,0)*q.z;
    float flake=texture(grit,p.xy*.36+p.z*.29).r;
    float m=texture(grit,w.xz*.034+w.y*.052).r;
    vec2 axis=vec2(cos(course),sin(course));
    float l=w.y*cos(dip)-dot(w.xz-vec2(4.,-7.),axis)*sin(dip)+.14*sin(w.x*.94+w.z*.6)+.19*(flake-.5)+.37*(m-.5);
    float band=l*(facies==1?1.8:1.04);
    float aa=min(fwidth(band)*.6,.15);
    float seam=1.-smoothstep(.008,.051+aa,abs(fract(band+.5)-.5));
    float vein=1.-smoothstep(.0,.026+aa,abs(fract(band+.427)-.5));
    float bed=sin(floor(band)*21.77+w.x*.04);
    vec3 pigment=tint*(1.+.47*(m-.5));
    if(strata){
        pigment*=1.+.235*bed+.104*sin(2.4*l+.22*w.z);
        pigment*=1.-seam*.63+vein*.51;
    }
    float damp=(1.-smoothstep(water-.07,water+.48+.59*(flake-.5),w.y))*(1.-smoothstep(11.,14.,w.x));
    float mark=(trace?1.:0.)*(1.-smoothstep(.036,.104+aa*.39,abs(w.y-1.36+(flake-.5)*.084)))*(1.-smoothstep(10.,14.,w.x));
    vec3 ochre=vec3(.67,.54,.32);
    ALBEDO=mix(col*pigment*(1.-damp*.42),ochre,mark*.29);
    vec3 normal=normalize(a+1.23*(bump-dot(bump,a)*a));
    NORMAL=normalize((VIEW_MATRIX*vec4(normal,0.)).xyz);
    ROUGHNESS=mix(.89,.29,damp);
    SPECULAR=.28;
}
