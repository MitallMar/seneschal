shader_type spatial;
#include "sight.gdshaderinc"

uniform sampler2D silt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D silt_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D silt_r : filter_linear_mipmap, repeat_enable;
uniform sampler2D road : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_r : filter_linear_mipmap, repeat_enable;
uniform sampler2D track : filter_linear, repeat_disable;
uniform vec4 track_rect;
uniform bool old_road = false;
uniform vec4 landing = vec4(-200.,-200.,1.,0.);
varying vec3 world;

void vertex() {
    world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
}
void fragment() {
    vec2 p = world.xz;
    float light = light_reach(p,.07);
    float d = distance(p,center);
    float banks = UV2.x;
    float shore = UV2.y;
    vec2 q = vec2(dot(p,vec2(.65,.76)),dot(p,vec2(-.76,.65)))*.215;
    vec2 r = vec2(dot(p,vec2(.86,-.51)),dot(p,vec2(.51,.86)))*.29;
    float coarse = texture(road_r, r).r;
    float fine = texture(silt_r, q).r;
    vec2 bend = vec2(noise2(p*.45),noise2(p*.55+17.))-.5;
    float pattern = noise2((p+bend)*.12);
    float grit = noise2(p*.73);
    float patch = .68*pattern + .32*grit;
    float dirt = .47*(coarse-.71)+.37*(fine-.75);
    float wear = smoothstep(.49,.74,patch + dirt + .64*banks);
    float crack = smoothstep(.28,.65,banks + dirt + (grit-.5)*.51);
    float basin = noise2((p+bend*1.54)*.24+vec2(51.,0.));
    float pool = .45*basin+.24*grit+.17*pattern+.38*shore+.09*noise2(p*3.1);
    float damp = smoothstep(.585,.715,pool + dirt*.44);
    float wet = max(smoothstep(.689,.735,pool+dirt*.31),.66*shore);
    float beaten = 0.;
    float rut = 0.;
    if (old_road) {
        vec2 shift = vec2(noise2(p*.13),noise2(p*.175+41.))-.5;
        vec2 at = p+shift*.77 + bend*.15;
        float offset = (1.-texture(track,(at-track_rect.xy)*track_rect.zw).r)*3.2;
        float loose = grit*.49+pattern*.21+basin*.30;
        beaten = (1.-smoothstep(.72,2.1,offset+.31*bend.x+dirt))*mix(.39,1.,loose);
        float cut = noise2(p*4.3);
        float lane = abs(offset-.71 + .14*bend.y+dirt*.66+(cut-.5)*.11);
        rut = (1.-smoothstep(.027,.27,lane))*smoothstep(.29,.64,loose+.31*(cut-.5)+dirt*.38);
        damp *= 1.-beaten*.6;
        wear *= 1.-beaten*.76;
    }
    float mixstone = mix(.13,.96,wear);
    vec3 lo = texture(silt,q).rgb * vec3(1.,.945,.84);
    vec3 hi = texture(road,r).rgb * vec3(.88,.9,.9);
    vec3 color = mix(lo,hi,mixstone);
    color = mix(color, vec3(dot(color,vec3(.21,.72,.07))),.43);
    color *= vec3(1.,.87,.79) * (.6+.24*grit) * mix(.97,.55,crack);
    color *= mix(vec3(1.),vec3(.48,.52,.56),damp) * (1.-.39*wet);
    color *= (1.+beaten*vec3(.39,.31,.22)) * (1.-.39*rut);
    vec3 large = mix(vec3(.64,.74,.81),vec3(1.11,1.05,.94),smoothstep(.19,.89,noise2(.07*p)));
    float canopy = .62*noise2(.092*p + 24.)+.38*noise2(p*.31);
    float dark = (1.-.61*smoothstep(6.,31.,d))*mix(.56,1.02,smoothstep(.21,.72,canopy));
    ALBEDO = color * large * dark * light;
    vec2 gap = p-landing.xy;
    vec2 rel = abs(vec2(dot(gap,vec2(landing.z,-landing.w)),dot(gap,landing.wz)));
    float edge = max(rel.x-3.1,rel.y-2.56);
    float base_shadow = smoothstep(-.07,.59,edge+(grit-.5)*.24);
    float apron = smoothstep(-.04,.73,length(vec2(rel.x-3.66,rel.y-1.6)));
    ALBEDO *= (.36+.64*base_shadow)*(.51+.49*apron);
    vec3 n = texture(silt_n,q).rgb*2.-1.;
    vec3 m = texture(road_n,r).rgb*2.-1.;
    NORMAL_MAP = .5+.5*normalize(mix(n,m,mixstone));
    NORMAL_MAP_DEPTH = mix(.36,.79,mixstone)*(1.-wet*.88);
    ROUGHNESS = mix(max(.65,mix(fine,coarse,mixstone)),.238,wet);
    SPECULAR = light * mix(.14,.29,wet);
    ALBEDO += vec3(.005,.014,.017)*shore*light*(.63+.62*grit);
    EMISSION = shadow_ink*(1.-light);
}
