shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, fog_disabled, cull_disabled;
uniform sampler2D actors : filter_nearest, repeat_disable;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform float selected;
void vertex() { POSITION=vec4(VERTEX.xy,1.,1.); }
void fragment() {
	vec3 data=texture(actors,SCREEN_UV).rgb;
	if (data.b<.5) discard;
	float depth=texture(scene_depth,SCREEN_UV).r;
	vec4 view=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,depth,1.);
	float behind=(data.g-.5)*64.+1000.+view.z/view.w;
	if (behind<.85) discard;
	bool gold=selected==0. || abs(data.r-selected)<.1;
	vec2 step_uv=vec2(1.6)/VIEWPORT_SIZE;
	float edge=0.;
	for (int i=0;i<8;i++){
		float a=float(i)*.785398;
		vec3 other=texture(actors,SCREEN_UV+step_uv*vec2(cos(a),sin(a))).rgb;
		edge=max(edge,step(.1,abs(data.r-other.r)));
	}
	ALBEDO=gold?vec3(1.,.58,.075):vec3(.62,.87,1.);
	ALPHA=mix(gold?.36:.27,.98,edge);
}
