shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
uniform vec3 eyes[6];
uniform float light_range=29.;
uniform bool lantern=true;
varying vec3 world;
float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
	q += dot(q,q.yzx+33.33);
	return fract((q.x+q.y)*q.z);
}
float grain(vec2 p) {
	vec2 a=floor(p), b=fract(p);
	b=b*b*(3.-2.*b);
	return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);
}
void vertex() {
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment() {
	vec2 p=world.xz+world.y*vec2(.31,-.42);
	vec2 q=vec2(p.x+p.y*.55,p.y*.6-p.x*.18);
	float l=grain(q*.31)+.54*grain(q*1.7)+.39*grain(q*6.8)+.22*grain(q*24.);
	float chips=hash(floor(p*60.));
	vec3 base=COLOR.rgb*(.54+.46*l+.12*chips);
	float glow=1000.;
	for(int i=0;i<6;i++) glow=min(glow,distance(world.xz,eyes[i].xz));
	float reach=1.-smoothstep(6.,light_range,glow);
	float lamp=lantern ? (1.-smoothstep(0.,6.,glow)) : .0;
	float bank=smoothstep(.1,.85,COLOR.a);
	if(bank>.1) {
		float seam=smoothstep(.91,.99,grain(vec2(q.x*.9+q.y*.3,q.y*3.1+world.y*3.)));
		base+=seam*vec3(.17,.115,.066)*bank;
	} else {
		float dust=smoothstep(.54,.87,grain(q*.23+grain(q*.8)*.16));
		base=mix(base,vec3(.35,.235,.141)*(.35+.6*l),dust*.42);
	}
	vec3 far_color=vec3(.035,.056,.082)+base*(lantern?.43:.32);
	float d=clamp(1.-smoothstep(35.,92.,glow),0.,1.);
	vec3 near_color=base*(.79+reach*.21)+vec3(.1,.055,.01)*lamp;
	ALBEDO=mix(far_color,near_color,d);
	EMISSION=vec3(.018,.012,.008)*reach+vec3(.09,.048,.009)*lamp;
	ROUGHNESS=.9;
}
