shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
uniform vec2 eyes[3];
uniform vec4 walls[5];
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
bool clear_ray(vec2 a,vec2 p) {
	vec2 d=p-a;
	vec2 inv=sign(d+vec2(.00001))/max(abs(d),vec2(.00001));
	for(int i=0;i<5;i++){
		vec2 f=(walls[i].xy-a)*inv;
		vec2 g=(walls[i].zw-a)*inv;
		vec2 n=min(f,g);
		vec2 h=max(f,g);
		if(max(max(n.x,n.y),0.)<min(min(h.x,h.y),1.)) return false;
	}
	return true;
}
void vertex() {
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment() {
	vec2 p=world.xz;
	vec2 q=vec2(p.x+p.y*.55,p.y*.6-p.x*.18);
	float l=grain(q*1.6)+.48*grain(q*5.)+.26*grain(q*14.);
	float light=.61+.34*l+.09*hash(floor(p*60.));
	vec3 base=COLOR.rgb*light;
	if(world.y<.09) {
		float path=1.-smoothstep(.15,2.4,abs(p.y-8.5+sin(p.x*.8)*.72+l*.5));
		base=mix(base,vec3(.24,.182,.123)*light,path*.34);
		bool seen=false;
		for(int i=0;i<3;i++){
			if(eyes[i].x>0. && clear_ray(eyes[i],p)){seen=true;break;}
		}
		if(!seen)base=mix(base*.33,vec3(.031,.055,.084),.37);
	}
	ALBEDO=base;
	ROUGHNESS=.88;
}
