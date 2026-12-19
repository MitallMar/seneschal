shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
void fragment() {
	vec2 p = (UV - vec2(.5))*2.;
	float core = 1. - smoothstep(.02,.84,length(p*vec2(1.45,1.06)));
	float edge = 1. - smoothstep(.12,1.,length(p));
	ALBEDO = vec3(.015,.021,.028);
	ALPHA = .5*core+.28*edge;
}
