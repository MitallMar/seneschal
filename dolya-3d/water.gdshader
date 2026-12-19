shader_type spatial;
render_mode cull_disabled;
uniform sampler2D shore_mask : filter_linear_mipmap, repeat_disable;
uniform bool show_shore = false;
uniform float extent = 500.;
varying vec3 world;
void vertex(){
	world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
}
void fragment(){
	vec2 p = world.xz;
	p+=vec2(.31*sin(p.y*.54)+sin(p.x*.095+p.y*.23),.24*sin(p.x*1.6)+sin(p.x*.25+p.y*.19));
	float surf = sin(p.y*2.1+sin(p.x*1.1+TIME*.5)+TIME*.65);
	float rip = sin(p.y*3.8+p.x*.78+sin(p.x*1.4-TIME*.7)+TIME*1.03);
	float edge = COLOR.r;
	float glint = smoothstep(1.54,2.,surf+rip);
	vec3 col = mix(vec3(.009,.10,.155),vec3(.035,.38,.395),edge);
	if (UV.x>1.5) {
		col=mix(vec3(.032,.026,.174),vec3(.34,.20,.64),edge);
	} else if (UV.x>.5) {
		col=mix(vec3(.174,.044,.008),vec3(.76,.38,.04),edge);
	}
	col += vec3(.07,.14,.12)*glint*(.26+edge);
	col += vec3(.15,.29,.26)*smoothstep(.85,1.,edge+.045*surf);
	if (show_shore) {
		float rim = texture(shore_mask,world.xz/extent).r;
		col += vec3(.024,.20,.16)*rim + vec3(.13,.25,.19)*smoothstep(.66,.96,rim+.081*surf);
	}
	ALBEDO=col;
	ROUGHNESS=.42;
	SPECULAR=.28;
	NORMAL=normalize(NORMAL + vec3(.028*rip,.014*surf,.023*surf));
}
