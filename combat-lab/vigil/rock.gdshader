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
float fissure(vec2 p) {
	vec2 cell=floor(p);
	vec2 uv=fract(p);
	float a=4., b=4.;
	for(int y=-1;y<2;y++) {
		for(int x=-1;x<2;x++) {
			vec2 i=vec2(float(x),float(y));
			vec2 feature=.12+.76*vec2(hash(cell+i),hash(1.7*cell+1.7*i+27.));
			vec2 d=i+feature-uv;
			float v=dot(d,d);
			b=min(b,max(a,v));
			a=min(a,v);
		}
	}
	return sqrt(b)-sqrt(a);
}
void vertex() {
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment() {
	vec2 p=world.xz+world.y*vec2(.31,-.42);
	vec2 q=vec2(p.x+p.y*.55,p.y*.6-p.x*.18);
	float l=grain(q*.31)+.54*grain(q*1.7)+.39*grain(q*6.8)+.22*grain(q*24.);
	float chips=hash(floor(p*32.));
	vec3 base=COLOR.rgb*(.56+.42*l+.095*chips);
	float glow=1000.;
	for(int i=0;i<6;i++) glow=min(glow,distance(world.xz,eyes[i].xz));
	float reach=1.-smoothstep(6.,light_range,glow);
	float lamp=lantern ? (1.-smoothstep(0.,6.,glow)) : .0;
	float bank=smoothstep(.1,.85,COLOR.a);
	if(bank>.1) {
		float seam=smoothstep(.91,.99,grain(vec2(q.x*.9+q.y*.3,q.y*3.1+world.y*3.)));
		base+=seam*vec3(.12,.101,.071)*bank;
		float strata=grain(vec2(q.x*.68,world.y*6.+q.y*.32+grain(.71*q)));
		base*=.75+.48*smoothstep(.22,.85,strata);
		base+=vec3(.012,.025,.032)*smoothstep(.41,.9,strata);
	} else {
		float dust=smoothstep(.54,.87,grain(q*.23+grain(q*.8)*.16));
		base=mix(base,vec3(.28,.225,.17)*(.35+.6*l),dust*.32);
		vec2 layer=vec2(.57,.86)*q+.16*grain(q*1.6)+.026*grain(q*7.);
		float ridge=fissure(layer);
		float seam=1.-smoothstep(.006,.026+fwidth(ridge)*.59,ridge);
		float shelf=smoothstep(.24,.69,grain(q*.32)-.22*dust);
		base=mix(base,base*vec3(.63,.89,1.12),shelf*.62);
		base*=1.-seam*(.10+.42*shelf);
		base+=vec3(.037,.042,.047)*shelf*(1.-smoothstep(0.,.04,abs(ridge-.051)));
	}
	vec3 far_color=vec3(.035,.056,.082)+base*(lantern?.43:.32);
	float d=clamp(1.-smoothstep(35.,92.,glow),0.,1.);
	vec3 near_color=base*(.66+reach*.26)+vec3(.052,.031,.009)*lamp;
	if(!lantern) near_color*=vec3(.53,.69,.83);
	ALBEDO=mix(far_color,near_color,d);
	EMISSION=vec3(.018,.012,.008)*reach+vec3(.066,.037,.009)*lamp;
	ROUGHNESS=.9;
}
