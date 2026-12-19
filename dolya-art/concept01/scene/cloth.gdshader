shader_type spatial;
uniform float metal=0.;
uniform float rough=.86;
uniform bool wood=false;
uniform bool pole=false;
uniform sampler2D grain : source_color, repeat_enable,filter_linear_mipmap;
uniform sampler2D rel : hint_normal, repeat_enable,filter_linear_mipmap;
varying vec3 local;
void vertex(){local=VERTEX;}
void fragment(){
    vec2 p=local.xy+local.z*vec2(.36,.73);
    vec2 uv=wood?(pole?vec2(p.x*3.,p.y*.5):vec2(p.x*.28,p.y*5.5)):p*.98;
    vec3 n=texture(grain,uv).rgb;
    float l=clamp(dot(n,vec3(.29,.55,.16))*3.,.12,1.);
    float d=texture(grain,uv*.45+.19).g;
    vec3 dye=COLOR.rgb;
    float far_px=length(fwidth(p));
    dye=mix(dye,vec3(dot(dye,vec3(.33,.56,.11))),.105);
    if(wood){
        float line=.5+.5*sin(p.y*411.+n.g*14.+sin(p.x*7.+d*12.));
        if(pole) line=.5+.5*sin(p.x*260.+n.g*4.);
        dye*=mix(.33,.70,l)*mix(.71,1.,mix(line,.54,smoothstep(.002,.016,far_px)));
        dye*=pole?(.44+.58*smoothstep(-.19,.71,local.y)):1.;
    }else{
        float dust=1.-smoothstep(.06,.68,local.y+.17*l);
        dye=mix(dye,dye*.77+vec3(.038,.021,.01),dust*.67);
        dye*=clamp(.51+.56*l+.27*d,.55,1.05);
    }
    ALBEDO=dye;
    METALLIC=metal;
    ROUGHNESS=clamp(rough-l*.064+d*.09,.29,.98);
    NORMAL_MAP=texture(rel,uv).rgb;
    NORMAL_MAP_DEPTH=wood?.52:.29;
    SPECULAR=wood?.145:.26;
}
