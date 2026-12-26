shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D face : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 pigment: source_color;
uniform float water_line = -100.0;
uniform float mica = 0.0;
uniform float grain_amount = 1.0;
varying vec3 world;
varying vec3 nr;
void vertex(){
    world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
    nr = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}
void fragment(){
    vec3 n=pow(abs(nr),vec3(3.));
    n/=dot(n,vec3(1.));
    vec3 p=world*.48;
    p.y+=world.x*.134;
    vec3 c=texture(face,p.zy).rgb*n.x+texture(face,p.xz).rgb*n.y+texture(face,p.xy).rgb*n.z;
    vec2 h=(world.xz+world.y*vec2(.45,.83));
    float speck=texture(grain,h*1.35).r;
    float noise=texture(grain,h*.35).r;
    float wet=1.-smoothstep(water_line+.03,water_line+.53,world.y+noise*.21-.135);
    float breaks=smoothstep(.72,.93,noise)*.44;
    float lamina=.97+.06*sin(p.y*160.+noise*9.);
    vec3 base=pigment*mix(vec3(1.),clamp(c*4.85+.22,vec3(.39),vec3(1.58)),.72*grain_amount);
    base=mix(base,base*vec3(1.16,.83,.68),breaks*grain_amount);
    ALBEDO=base*lamina*clamp(.65+speck*.5,.53,1.21)*mix(vec3(1.),vec3(.4,.51,.53),wet);
    ROUGHNESS=mix(.69+speck*.27,.21+speck*.21,wet)*(1.-.41*mica);
    METALLIC=.28*mica;
    SPECULAR=.24+.14*wet;
}
