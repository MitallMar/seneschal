shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never;
void fragment() {
    float edge=pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),2.);
    ALBEDO=vec3(.18,.8,1.);
    ALPHA=.22+.53*edge;
}
