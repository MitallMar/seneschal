shader_type spatial;
render_mode cull_back, specular_disabled;
uniform bool bank=false;
uniform bool river=false;
uniform bool warm=false;
uniform vec3 center;
uniform vec3 pads[8];
uniform vec3 palm;
uniform vec3 finger;
uniform sampler2D dirt:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
varying vec3 q;
void vertex(){q=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
float shade(vec2 p,vec3 source,float r){
    vec2 d=(p-source.xz)/r;
    return exp(-dot(d,d)-max(0.,source.y)*4.);
}
void fragment(){
    vec2 p=q.xz;
    float rim=smoothstep(.28,2.67,length(p*vec2(.73,.97)));
    vec3 studio=mix(vec3(.067,.079,.089),vec3(.013,.019,.027),rim);
    if(warm)studio*=vec3(1.,.88,.8);
    vec3 rock=texture(dirt,p*.152).rgb;
    if(bank){
        vec3 trace=p.x<0. && p.y>0. && p.y<1.31 && p.x<-.20 && p.y>.32 ?
           vec3(1.-smoothstep(.007,.044,abs(length(p)-1.32))) : vec3(0.);
        studio=mix(rock*.51,vec3(.116,.087,.065),.46);
        studio*=1.+.37*texture(dirt,p*1.35).r;
        if(river){
            trace=vec3(0.);
            float wet=1.-smoothstep(.06,.48,abs(p.x+.69+.094*sin(p.y*4.)));
            studio=mix(studio,studio*vec3(.46,.59,.63),.36+.56*wet);
        }
        studio*=1.-.56*trace;
        studio*=1.+.33*trace*(1.-smoothstep(.01,.026,abs(length(p)-1.294)));
    }
    vec2 d=(p-center.xz)/vec2(.75,.56);
    float v=.56*exp(-dot(d,d)*1.12);
    for(int i=0;i<8;i++){
        v+=.6*shade(p,pads[i],.048)+.23*shade(p,pads[i],.15);
    }
    v+=.35*shade(p,palm,.19)+.4*shade(p,finger,.19);
    ALBEDO=studio*clamp(1.-v,.17,1.);
    ROUGHNESS=.99;
}
