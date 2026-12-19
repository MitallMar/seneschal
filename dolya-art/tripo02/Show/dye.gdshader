shader_type spatial;
render_mode cull_disabled;
uniform mat4 garment_space;
uniform sampler2D fabric : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D surface : filter_linear_mipmap_anisotropic;
uniform sampler2D ridges : hint_normal, filter_linear_mipmap_anisotropic;
uniform bool has_relief=false;
uniform bool has_pbr=false;
uniform vec3 pivot;
uniform float height=1.0;
uniform int pattern=0;
varying vec3 pos;
void vertex(){
    pos=((garment_space*vec4(VERTEX,1.)).xyz-pivot)/height;
}
float line(float d,float half_width){
    float aa=max(fwidth(d)*.7,.00045);
    return 1.-smoothstep(half_width-aa,half_width+aa,abs(d));
}
void fragment(){
    if(!FRONT_FACING){NORMAL=-NORMAL;TANGENT=-TANGENT;BINORMAL=-BINORMAL;}
    vec3 old=texture(fabric,UV).rgb;
    vec3 pbr=texture(surface,UV).rgb;
    float m=has_pbr?pbr.b:0.;
    float rough=has_pbr?pbr.g:.78;
    float value=dot(old,vec3(.27,.57,.16));
    float h=pos.y+.5;
    float x=abs(pos.z);
    float face=smoothstep(.02,.075,pos.x);
    float braid=face*(1.-smoothstep(.013,.023,x));
    float button=face*(1.-smoothstep(.046,.060,x))*smoothstep(.14,.28,value);
    float sleeve=smoothstep(.26,.32,x);
    float leather=clamp(braid+button+smoothstep(.2,.65,m)+smoothstep(.942,.959,h),0.,1.);
    float hem=h-.08*pow(x*2.,3.);
    vec3 tone=vec3(1.);
    vec3 seam=vec3(1.);
    float welt=0.;
    float strip=0.;
    if(pattern==1){
        tone=vec3(.64,.193,.127);
        seam=vec3(1.58,1.02,.52);
        strip=line(hem-.048,.014)*(1.-sleeve);
        welt=max(line(hem-.029,.0027),line(hem-.068,.0027))*(1.-sleeve);
        welt=max(welt,line(x-.029,.0024)*face);
    }
    if(pattern==2){
        tone=vec3(.25,.394,.257);
        seam=vec3(1.25,1.04,.60);
        float yoke=h+.16*x;
        strip=max(smoothstep(.774,.79,yoke),sleeve*(1.-smoothstep(.40,.417,h)));
        welt=max(line(yoke-.758,.0026),line(yoke-.77,.0026));
        welt=max(welt,line(h-.418,.004)*sleeve);
    }
    if(pattern==3){
        tone=vec3(.17,.28,.53);
        seam=vec3(1.84,1.29,.62);
        strip=max(line(hem-.085,.032)*(1.-sleeve),line(x-.046,.023)*face);
        welt=max(line(hem-.118,.0034),line(hem-.05,.0034))*(1.-sleeve);
        welt=max(welt,max(line(x-.029,.0023),line(x-.064,.0023))*face);
        float diamond=abs(fract(x*21.)-.5)*.045+abs(hem-.084);
        welt=max(welt,line(diamond-.016,.0024)*(1.-sleeve));
    }
    if(pattern>0){
        vec3 dyed=value*mix(tone,vec3(.29,.145,.082),strip*.84);
        dyed=mix(dyed,(value*1.52+.042)*seam,welt*.88);
        float across=pos.z+.39*(h-.69);
        float badge=max(line(across+.128,.0055),line(across+.154,.0055))*line(h-.696,.031)*face;
        dyed=mix(dyed,(value*1.4+.12)*seam,badge);
        old=mix(dyed,old,leather);
    }
    ALBEDO=old;
    METALLIC=m;
    ROUGHNESS=rough;
    if(has_relief){NORMAL_MAP=texture(ridges,UV).rgb;}
}
