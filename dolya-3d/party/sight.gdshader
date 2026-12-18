shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, fog_disabled, cull_disabled;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D ranges : filter_nearest, repeat_enable;
uniform vec2 eyes[3];
uniform float radius;
uniform sampler2D memory_map : filter_linear, repeat_disable;
uniform vec2 center;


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

float visibility(vec2 offset,int actor,float haze,float surface){
	float d=length(offset);
	if (d<1.) return 1.;
	if (d>=radius) return 0.;
	vec2 uv=vec2(atan(offset.y,offset.x)/TAU,(float(actor)+.5)/3.);
	float wall=texture(ranges,uv).r;
	// Keep the near face readable. Never smooth through an opaque wall.
	float open=1.-smoothstep(.03,.16,d-wall);
	if (open<=0.) return 0.;
	float fade=smoothstep(min(20.,radius*.4),radius,d+haze*max(0.,d-20.)*.23);
	float side=min(texture(ranges,uv+vec2(.002,0.)).r,texture(ranges,uv-vec2(.002,0.)).r);
	float feather=mix(.54,1.,smoothstep(-.8,1.2,side-d));
	return open*mix(feather,1.,surface)*(1.-fade);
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
	// A solid face seen head-on should remain readable even though the
	// samples immediately behind it are dark.
	float surface=smoothstep(.85,2.5,p.y);
	for(int i=0;i<3;i++){
		light=max(light,visibility(p.xz-eyes[i],i,m,surface));
	}
	light*=1.-smoothstep(4.,22.,p.y);
	ALBEDO=mix(vec3(.001,.002,.006),vec3(.009,.021,.036),m*m);
	ALBEDO+=vec3(.008,.028,.052)*light*(1.-light)*(1.+m);
	float far_mix=smoothstep(8.,36.,length(p.xz-center));
	light*=1.-.15*far_mix;
	// Only terrain has a memory. Future NPCs must be culled by current sight.
	float known=smoothstep(.55,1.,texture(memory_map,p.xz/500.).r);
	float archive=known*(1.-smoothstep(2.,6.,p.y))*(1.-smoothstep(.0,.012,light));
	// Replace the veil with a muted map tint. Do not blend today's water or actors into yesterday's map.
	vec3 tint=abs(p.y+.28)<.002 ? vec3(.006,.013,.033) : vec3(.024,.022,.036);
	ALBEDO=mix(ALBEDO,tint,archive);
	ALPHA=1.-light;
}
