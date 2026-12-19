shader_type spatial;
render_mode cull_disabled, unshaded;
uniform float time_s=0.;
varying vec3 world;
void vertex(){world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment(){
	vec2 p=world.xz;
	float wave=.5+.5*sin(p.x*3.5+sin(p.y*6.3+time_s)*1.3+time_s*.68);
	float glint=smoothstep(.947,1.,wave)*smoothstep(.2,.8,sin(p.x*.9+p.y*1.85+time_s));
	ALBEDO=mix(vec3(.015,.083,.107),vec3(.078,.255,.245),COLOR.r)+glint*.13;
}
