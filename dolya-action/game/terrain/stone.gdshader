shader_type spatial;
render_mode cull_disabled;
#include "sight.gdshaderinc"
uniform sampler2D slate : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D slate_n : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D slate_r : filter_linear_mipmap, repeat_enable;
uniform sampler2D tiles : filter_linear, repeat_disable;
uniform vec2 extent;
uniform vec2 view_back;
uniform vec2 bodies[6];
uniform bool boulders = false;
uniform bool rim = false;
varying vec3 world;
varying vec3 axis;
varying float tone;
varying float base;
varying float height;

void vertex(){
    world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
    axis = normalize(MODEL_NORMAL_MATRIX * NORMAL);
    tone = COLOR.r;
    base = COLOR.g;
    height = 0.;
    if (boulders){
        base = 1.;
        tone = INSTANCE_CUSTOM.b;
        height = world.y - INSTANCE_CUSTOM.r;
        if (INSTANCE_CUSTOM.g > .5){
            // Lower only those buttresses projected onto walkable ground.
            // One scale per instance keeps each outcrop intact as the camera turns.
            vec2 anchor = MODEL_MATRIX[3].xz;
            float across = textureLod(tiles,(anchor-view_back*2.35)/extent,0.).r;
            float beyond = textureLod(tiles,(anchor-view_back*3.75)/extent,0.).r;
            float control = smoothstep(.03,.46,max(across,beyond));
            // A shoulder of a long plate can cross the sightline while its
            // central ray misses the corridor. Also protect nearby feet.
            vec2 side = vec2(-view_back.y,view_back.x);
            for (int i = 0; i < eyes; i++) {
                vec2 diff = anchor-bodies[i];
                float along = dot(diff,view_back);
                float close = smoothstep(-1.57,-.76,along)*(1.-smoothstep(3.2,5.8,along));
                float overlap = 1.-smoothstep(1.76,2.67,abs(dot(diff,side)));
                control = max(control,close*overlap);
            }
            float cap = mix(1.,.043,control);
            world.y -= max(0.,height-.12)*(1.-cap);
            VERTEX = (inverse(MODEL_MATRIX) * vec4(world,1.)).xyz;
        }
    }
}
vec3 triplanar(sampler2D img, vec3 coord, vec3 w){
    return texture(img,coord.zy).rgb*w.x + texture(img,coord.xz).rgb*w.y + texture(img,coord.xy).rgb*w.z;
}
void fragment(){
    vec3 v = world * vec3(.205,.285,.205);
    vec3 w = pow(abs(normalize(axis)),vec3(4.));
    w /= max(.001,w.x+w.y+w.z);
    vec3 c = triplanar(slate,v,w);
    vec3 n = triplanar(slate_n,v,w)*2.-1.;
    float rough = triplanar(slate_r,v,w).r;
    float top = smoothstep(1.4,6.8,height);
    float light = light_reach(world.xz, rim ? 2.45 : .35) * (1.-top*.89);
    float band = noise2(world.xz*.19 + vec2(world.y*.69,.21));
    vec3 grade = mix(vec3(.69,.78,.85),vec3(.96,.80,.62),smoothstep(.31,.77,band));
    float dissolve = mix(.52,.89,tone) * base;
    float dust = 1.-.64*smoothstep(8.,35.,distance(world.xz,center));
    ALBEDO = c*grade*dissolve*light*dust;
    // Small-scale chips on the large planes. World space avoids stretched UVs.
    vec3 perturb = vec3(n.z,n.y,n.x)*w.x + vec3(n.x,n.z,n.y)*w.y + n*w.z;
    vec3 rel = perturb - dot(perturb,axis)*axis;
    NORMAL = normalize(NORMAL+(VIEW_MATRIX*vec4(rel*.36,0.)).xyz);
    ROUGHNESS = mix(.61,.97,rough);
    SPECULAR = .22*light*base;
    EMISSION = shadow_ink*(1.-light*base);
}
