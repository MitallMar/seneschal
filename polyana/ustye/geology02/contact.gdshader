shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
void fragment(){
    ALBEDO=vec3(.008,.006,.003);
    ALPHA=.51*(1.-smoothstep(.0,.48,length(UV-.5)));
}
