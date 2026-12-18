shader_type spatial;
render_mode cull_disabled;
varying vec3 world;
uniform float rise=0.;
uniform bool cutaway=false;

void vertex() {
	if (cutaway && COLOR.a<.999) VERTEX.y=.55+(VERTEX.y-.55)*.40;
	else VERTEX.y+=rise*(1.-COLOR.a);
	world = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
}

float hash(vec2 p) {
	vec3 v = fract(p.xyx * vec3(.1031,.11369,.13787));
	v += dot(v,v.yzx + 19.19);
	return fract((v.x+v.y)*v.z);
}

float grain(vec2 p) {
	vec2 f=fract(p);
	f=f*f*(3.-2.*f);
	vec2 i=floor(p);
	return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
	           mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
}

void fragment() {
	vec2 p=world.xz+world.y*vec2(.16,.29);
	float a=grain(p*.115);
	float b=grain(p*.53 + a);
	float c=grain(p*2.7 + b);
	float grit=grain(p*12.);
	float detail=.58+.34*a+.26*b+.16*c+.10*grit;
	float height=world.y*.82+dot(world.xz,vec2(.052,.031))+a*.93+.17*b;
	float seam=smoothstep(.72,.93,fract(height));
	float slope=1.-abs((INV_VIEW_MATRIX*vec4(NORMAL,0.)).y);
	float band=mix(1.,.84+.18*grain(vec2(floor(height),a))-.21*seam,slope);
	vec3 base=pow(COLOR.rgb,vec3(2.2));
	ALBEDO=base*detail*band*mix(vec3(.84,.91,1.),vec3(1.05,1.,.92),a);
	if (rise>0.) ALBEDO=mix(ALBEDO,vec3(.006,.011,.021),smoothstep(3.,rise*.95,world.y));
	ROUGHNESS=.93;
	SPECULAR=.18;
}
