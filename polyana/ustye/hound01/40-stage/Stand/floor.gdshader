shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D sand : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D coarse : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sn : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cn : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool studio = false;
uniform vec2 focus = vec2(0.);
varying vec3 world;
void vertex(){ world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz; }
void fragment(){
    vec2 p = world.xz;
    float n = texture(grain,p*.051).r;
    float t = texture(grain,p*1.72).r;
    float m = texture(grain,p*.314).r;
    if(studio){
        vec2 q = p-focus;
        float vignette = smoothstep(.12,2.7,length(q));
        float e = mix(1.,.26,vignette);
        ALBEDO = vec3(.077,.092,.118)*e*(.83+t*.13+n*.09);
        ROUGHNESS = .91;
        SPECULAR = .155;
    }else{
        float road = abs(p.x + sin(.41*p.y+.7)*1.3 + .72*sin(p.y*.95-.6) + (n-.65)*4.);
        float dust = 1.-smoothstep(.72,4.0,road+2.6*(m-.6)+.76*(t-.5));
        vec2 q = p*vec2(.31,-.31);
        vec2 r = vec2(p.x*.229,-p.y*.229)+.56;
        vec3 a = texture(sand,q).rgb;
        vec3 b = texture(coarse,r).rgb;
        float v = clamp(.27+.66*(1.-dust)+.22*(n-.51)+.38*(m-.61),.08,.94);
        vec3 c = mix(a,b,v);
        float tone = dot(c,vec3(.29,.62,.09));
        float wet = smoothstep(.73,1.,v) * smoothstep(.54,.89,n+.093*sin(p.y*1.8+p.x*.72));
        vec3 al = mix(c,vec3(tone),.45)*mix(vec3(.39,.45,.54),vec3(.57,.48,.41),dust);
        al = mix(al,al*vec3(.34,.44,.47),wet);
        float stain = .92+.13*sin(.47*p.y+.72*p.x+2.25*n)*sin(p.x*.54-p.y*.31+1.6*m);
        float in_path = 1.-smoothstep(3.,16.,abs(p.x)+sin(p.y*.82+.65)*1.7+n);
        ALBEDO = al*stain*mix(vec3(.25,.28,.36),vec3(.60,.65,.72),in_path);
        NORMAL_MAP = mix(texture(sn,q).rgb,texture(cn,r).rgb,v);
        NORMAL_MAP_DEPTH = mix(.18,.43,v);
        ROUGHNESS = mix(.76+m*.14,.38,wet);
        SPECULAR = mix(.16,.29,wet);
    }
}
