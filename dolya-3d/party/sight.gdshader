shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, fog_disabled, cull_disabled;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D ranges : filter_nearest, repeat_enable;
uniform vec2 eyes[3];
uniform float radius;
uniform sampler2D coverage : filter_linear_mipmap, repeat_disable;
uniform vec2 center;
uniform float field_span;

void vertex() { POSITION=vec4(VERTEX.xy,1.,1.); }

float hash(vec2 p){
	vec3 v=fract(p.xyx*vec3(.1031,.11369,.13787));
	v+=dot(v,v.yzx+19.19);
	return fract((v.x+v.y)*v.z);
}
float mist(vec2 p){
	vec2 t=smoothstep(vec2(0.),vec2(1.),fract(p));
	vec2 i=floor(p);
	return mix(mix(hash(i),hash(i+vec2(1,0)),t.x),mix(hash(i+vec2(0,1)),hash(i+1.),t.x),t.y);
}

float visibility(vec2 offset,int actor,float haze,float coverage_factor){
	float d=length(offset);
	if (d<1.) return 1.;
	if (d>=radius) return 0.;
	vec2 uv=vec2(atan(offset.y,offset.x)/TAU,(float(actor)+.5)/3.);
	float wall=texture(ranges,uv).r;
	// Keep the near face readable. Never smooth through an opaque wall.
	float open=1.-smoothstep(.03,.16,d-wall);
	if (open<=0.) return 0.;
	float fade=smoothstep(min(20.,radius*.4),radius,d+haze*max(0.,d-20.)*.23);
	return open*coverage_factor*(1.-fade);
}

void fragment(){
	float depth=texture(scene_depth,SCREEN_UV).r;
	vec4 view=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,depth,1.);
	vec3 p=(INV_VIEW_MATRIX*vec4(view.xyz/view.w,1.)).xyz;
	// Sample the veil on a flat reference plane, so the unknown area cannot
	// betray the heights, shore lines or contours of unseen geometry.
	vec3 dir=INV_VIEW_MATRIX[2].xyz;
	vec2 plane=p.xz-dir.xz*p.y/dir.y;
	float m=mist(plane*.076)*.57+mist(plane*.194)*.29+mist(plane*.45)*.14;
	float light=0.;
	vec2 uv=(p.xz-center)/field_span+.5;
	vec3 soft=textureLod(coverage,uv,4.).rgb*.55+textureLod(coverage,uv,2.65).rgb*.45;
	vec3 edge=smoothstep(vec3(.4),vec3(.98),soft);
	// A solid face seen head-on should remain readable even though the
	// samples immediately behind it are dark.
	float surface=smoothstep(.85,2.5,p.y);
	for(int i=0;i<3;i++){
		float strength=mix(.04+.96*edge[i],.67+.33*edge[i],surface);
		light=max(light,visibility(p.xz-eyes[i],i,m,strength));
	}
	light*=1.-smoothstep(4.,22.,p.y);
	ALBEDO=mix(vec3(.001,.002,.006),vec3(.009,.021,.036),m*m);
	ALBEDO+=vec3(.008,.028,.052)*light*(1.-light)*(1.+m);
	float far_mix=smoothstep(8.,36.,length(p.xz-center));
	light*=1.-.32*far_mix;
	ALPHA=1.-light;
}
