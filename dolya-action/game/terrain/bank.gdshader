shader_type spatial;
render_mode cull_disabled;
#include "sight.gdshaderinc"
varying vec3 world;
uniform sampler2D fiber : source_color, filter_linear_mipmap, repeat_enable;
void vertex(){
    world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
}
void fragment(){
    vec2 p = world.xz;
    float light = light_reach(p,.07);
    float d = distance(p,center);
    vec3 n = abs(normalize((INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz));
    vec2 uv = n.x > .73 ? world.zy : (n.y > .73 ? world.xz : world.xy);
    float grain = texture(fiber,uv * vec2(1.7,.39)).r;
    float stain = noise2(p * 4.1 + world.y * 3.9);
    ALBEDO = COLOR.rgb * (.53+grain+.39*stain) * light * (1.-.56*smoothstep(8.,34.,d));
    SPECULAR = .17*light;
    ROUGHNESS = .87;
    EMISSION = shadow_ink*(1.-light);
}
