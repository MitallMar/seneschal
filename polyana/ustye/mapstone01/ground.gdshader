shader_type spatial;
uniform sampler2D sand:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D rock:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D fine:hint_normal,repeat_enable,filter_linear_mipmap;
uniform sampler2D slab:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D coarse:hint_normal,repeat_enable,filter_linear_mipmap;
varying vec3 w;
void vertex(){w=VERTEX;}
void fragment(){
    vec2 p=w.xz;
    float stains=texture(rock,p*.034).r;
    float stain_b=texture(sand,p*.011+.15).r;
    vec2 s=p*.238+vec2(.11,-.08)*stains;
    vec2 r=mat2(vec2(.81,.59),vec2(-.59,.81))*p*.183;
    vec3 a=texture(sand,s).rgb;
    vec3 b=texture(rock,r).rgb;
    vec3 shale=texture(slab,mat2(vec2(.49,.87),vec2(-.87,.49))*p*.106+stains*.026).rgb;
    float dry=COLOR.b;
    float wet=clamp(.06+.86*COLOR.g+.84*(stains-.28)-.36*(dry-.5),0.,1.);
    float gravel=smoothstep(.04,.77,COLOR.r+.58*COLOR.g+.53*dry+stain_b*.74+stains*.55-.38);
    float pavement=smoothstep(.43,.64,.36*stains+.28*stain_b+.42*COLOR.r+.32*COLOR.g+.15*(a.g+b.g)+.38*dry);
    vec3 tx=mix(mix(a,b,gravel),shale*.87,pavement*.92);
    vec3 tint=mix(vec3(.39,.42,.42),vec3(.69,.60,.48),dry);
    tint*=1.16-.5*COLOR.r+.79*(stain_b-.44)+.51*(stains-.36);
    ALBEDO=mix(tx,vec3(dot(tx,vec3(.31,.55,.14))),.58)*tint*mix(vec3(1.),vec3(.31,.43,.46),wet);
    vec2 bump=mix(texture(fine,s).rg,texture(coarse,r).rg,gravel)-.5;
    NORMAL=normalize(NORMAL+(VIEW_MATRIX*vec4(bump.x,0.,bump.y,0.)).xyz*.65);
    ROUGHNESS=mix(.92,.26,wet);
    SPECULAR=.27;
}
