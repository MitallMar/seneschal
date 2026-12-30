shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform sampler2D hide : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D orm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D wrinkles : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 state = vec2(0.0);

void fragment(){
    vec3 surface = texture(orm,UV).rgb;
    vec3 n = texture(normal_tex,UV).rgb;
    vec2 local = (UV*2048.0-vec2(1041.,1317.))/vec2(998.,722.);
    vec4 k = texture(wrinkles,local);
    float stress = state.r * k.a;
    float pleat = state.g * k.b;
    vec3 pigment = texture(hide, UV).rgb*COLOR.rgb;
    // Relaxed -> filled membrane -> deep creases. No extra vertex displacement.
    ALBEDO = pigment * (vec3(1.)+stress*vec3(.17,.24,.13)-pleat*vec3(.34,.42,.29));
    ROUGHNESS = clamp(surface.g-.093*stress+.135*pleat,.29,.88);
    SPECULAR = .5;
    METALLIC = surface.b;
    AO = surface.r*(1.-.30*pleat);
    vec2 extra = (k.xy-.5)*state.g;
    n.xy = .5 + (n.xy-.5)*(1.-.38*stress) + extra*(.56+.64*k.b);
    NORMAL_MAP = n;
    NORMAL_MAP_DEPTH = .84;
}