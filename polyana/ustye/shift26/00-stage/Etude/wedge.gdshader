shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
void fragment(){
    vec2 d=min(UV,vec2(1.)-UV);
    float edge=1.-smoothstep(.006,.026,min(d.x*1.4,d.y));
    ALBEDO=mix(vec3(.71,.113,.034),vec3(.99,.48,.12),edge);
    ALPHA=.28+.64*edge;
}
