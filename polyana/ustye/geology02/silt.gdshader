shader_type spatial;
uniform sampler2D sand : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D shale : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D normal_s : hint_normal,repeat_enable,filter_linear_mipmap;
uniform sampler2D normal_g : hint_normal,repeat_enable,filter_linear_mipmap;
uniform float water;
uniform float slide;
uniform float heap;
uniform bool trace;
varying vec3 w;
varying float fan;
void vertex(){
    fan=UV2.x;
    VERTEX.y+=slide*fan+heap*UV2.y;
    w=VERTEX;
}
void fragment(){
    vec2 uv=w.xz*.275;
    vec3 fine=texture(sand,uv).rgb;
    vec3 gravel=texture(shale,uv*1.14).rgb;
    float grit=texture(shale,uv*.17).r;
    float mud=1.-smoothstep(water-.03,water+.65+(grit-.23)*.5,w.y);
    float dry=smoothstep(10.,15.,w.x);
    float coast=1.-smoothstep(.18,.75,abs(w.y-.44+grit*.38));
    float debris=smoothstep(.04,.79,fan*slide);
    float rough=clamp(.24+grit*.66+debris*.64+dry*.18+coast*.28,0.,1.);
    vec3 tex=mix(fine,gravel,rough);
    vec3 base=mix(vec3(.49,.51,.49),vec3(.57,.532,.445),dry);
    base=mix(base,vec3(.67,.64,.59),debris*.86);
    base=mix(base,vec3(.32,.33,.32),mud*.82);
    vec3 shore=vec3(.59,.57,.49);
    float high=(1.-smoothstep(.025,.19,abs(w.y-1.36+.14*(grit-.21))))*(1.-dry);
    if(trace)base=mix(base,shore,high*.56*smoothstep(.04,.34,grit));
    float track=1.-smoothstep(.46,1.88,abs(w.z-(3.1+sin(w.x*.57)*1.12)));
    base*=1.+track*.145+.24*(grit-.25);
    ALBEDO=base*mix(tex,vec3(dot(tex,vec3(.3,.56,.14))),.54);
    vec3 rel=mix(texture(normal_s,uv).rgb,texture(normal_g,uv*1.14).rgb,rough)*2.-1.;
    vec3 slope=normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
    if(dot(slope,NORMAL)<0.)slope=-slope;
    NORMAL=normalize(mix(NORMAL,slope,debris*.74)+(VIEW_MATRIX*vec4(vec3(rel.x,0.,rel.y),0.)).xyz*.47);
    ROUGHNESS=.89-.54*mud;
    SPECULAR=.28;
}
