shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
void fragment() {
	ALBEDO=vec3(.008,.009,.018);
	ALPHA=.74*(1.-smoothstep(.07,.5,distance(UV,vec2(.5))));
}
