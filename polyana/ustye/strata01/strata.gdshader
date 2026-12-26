shader_type spatial;
uniform int facies;
uniform vec3 tint : source_color;
uniform sampler2D face : source_color, repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D detail : hint_normal,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D grit : repeat_enable,filter_linear_mipmap;
varying vec3 w;
varying vec3 n;
void vertex(){
    w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    n=MODEL_NORMAL_MATRIX*NORMAL;
}
void fragment(){
    vec3 a=normalize(n);
    vec3 q=pow(abs(a),vec3(5.));
    q/=dot(q,vec3(1.));
    vec3 p=w*.232;
    vec3 col=texture(face,p.zy).rgb*q.x+texture(face,p.xz).rgb*q.y+texture(face,p.xy).rgb*q.z;
    vec2 dx=texture(detail,p.zy).rg-.5;
    vec2 dy=texture(detail,p.xz).rg-.5;
    vec2 dz=texture(detail,p.xy).rg-.5;
    vec3 bump=vec3(0,dx.y,dx.x)*q.x+vec3(dy.x,0,dy.y)*q.y+vec3(dz,0)*q.z;
    float flake=texture(grit,p.xy*.36+p.z*.29).r;
    float m=texture(grit,w.xz*.034+w.y*.052).r;
    float strata=w.y+.12*w.x-.17*w.z+.18*sin(w.x*.94+w.z*.6)+.14*(flake-.5)+.6*(m-.5);
    float band=facies==0?strata*1.14:(facies==1?strata*2.03: (w.y+.055*w.z)*.62+flake*.16);
    float crack=abs(fract(band+.5)-.5);
    float aa=min(fwidth(band)*.7,.18);
    float seam=1.-smoothstep(.006,.026+aa,crack);
    float chalk=1.-smoothstep(.0,.018+aa,abs(fract(band+.455)-.5));
    float bed=sin(floor(band)*21.77+w.x*.04);
    vec3 pigment=tint*(.94+.14*bed+.41*(m-.5));
    pigment*=1.+.12*sin(2.4*strata+.23*w.z);
    pigment*=1.-seam*.51+chalk*.33;
    float wet=1.-smoothstep(-.28,.25+.54*(flake-.5),w.y);
    float echo=1.-smoothstep(.012,.065+aa,abs(w.y-.44+.1*(flake-.5)));
    vec3 salt=vec3(.39,.36,.25);
    ALBEDO=mix(col*pigment*(1.-wet*.36),salt,echo*.25);
    vec3 normal=normalize(a+1.35*(bump-dot(bump,a)*a));
    NORMAL=normalize((VIEW_MATRIX*vec4(normal,0.)).xyz);
    ROUGHNESS=mix(.86,.34,wet);
    SPECULAR=.27;
}
