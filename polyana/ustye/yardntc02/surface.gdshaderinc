shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// NETWORK
uniform float bump_strength=1.;
uniform int samples_per_fragment=1;
uniform bool has_orm=true;
uniform float solid_roughness=.84;
uniform bool diagnostic=false;
vec3 linear_rgb(vec3 c){
    vec3 e=pow((c+vec3(.055))/1.055,vec3(2.4));
    return mix(c/12.92,e,step(vec3(.04045),c));
}
void fragment() {
    vec2 uv=UV;
    vec2 sx=dFdx(uv)*lod_info[0].x;
    vec2 sy=dFdy(uv)*lod_info[0].x;
    float lod=0.5*log2(max(1.,max(dot(sx,sx),dot(sy,sy))));
    vec4 level=lod_info[int(clamp(floor(lod+.5),0.,float(last_level)))];
    vec2 p=fract(uv)*level.x;
    vec2 cell=floor(p-.5);
    vec2 f=p-.5-cell;
    vec3 pigment=vec3(0.);
    vec3 relief=vec3(0.);
    vec3 surface=vec3(0.);
    for(int tap=0;tap<samples_per_fragment;tap++) {
        vec2 shift=vec2(float(tap%2),float(tap/2));
        vec2 w=mix(1.-f,f,shift);
        float weight=samples_per_fragment==1?1.:w.x*w.y;
        vec2 coord=samples_per_fragment==1?floor(p):mod(cell+shift,level.x);
        vec3 a,b,c;
        infer_nt(coord,level,a,b,c);
        pigment+=weight*linear_rgb(a);
        relief+=weight*b;
        surface+=weight*c;
    }
    ALBEDO=pigment*COLOR.rgb;
    NORMAL_MAP=relief;
    NORMAL_MAP_DEPTH=bump_strength;
    ROUGHNESS=has_orm?surface.g:solid_roughness;
    METALLIC=has_orm?surface.b:0.0;
    if(diagnostic) ALBEDO=vec3(1.,0.,1.);
}
