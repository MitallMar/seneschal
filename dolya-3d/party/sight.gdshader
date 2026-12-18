shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, fog_disabled, cull_disabled;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D ranges : filter_nearest, repeat_enable;
uniform vec2 eyes[3];
uniform float radius;
uniform sampler2D memory_map : filter_linear, repeat_disable;
uniform vec2 center;
uniform bool soft_fog=true;
uniform float drift_time=0.;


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

// New edge
float veil_visibility(vec2 offset,int actor,float haze,float surface){
	float d=length(offset);
	if (d<.001) return 1.;
	if (d>=radius) return 0.;
	vec2 uv=vec2(atan(offset.y,offset.x)/TAU,(float(actor)+.5)/3.);
	float wall=texture(ranges,uv).r;
	if(d>=wall+.16) return 0.;
	float open=1.-smoothstep(.03,.16,d-wall);
	float width=mix(.42,4.7,smoothstep(4.,20.,d))*(.64+.77*haze);
	float du=width/(TAU*max(1.,d));
	float edge=1.;
	float side=0.;
	float rim=1.;
	// Along a silhouette, depth changes abruptly even when the centre ray is clear.
	for(int j=1;j<=5;j++){
		float u=float(j)*.2;
		float a=texture(ranges,uv+vec2(du*u,0.)).r;
		float b=texture(ranges,uv-vec2(du*u,0.)).r;
		float clearance=min(a,b)-d;
		float shade=smoothstep(-1.2,.8,clearance);
		rim=min(rim,mix(smoothstep(.03,1.,u),1.,shade));
		if(clearance< -1.2){
			side=a<b ? du : -du;
			edge=u;
			break;
		}
	}
	if(side!=0.){
		float lo=edge-.2;
		for(int j=0;j<5;j++){
			float mid=(edge+lo)*.5;
			if(texture(ranges,uv+vec2(side*mid,0.)).r<d-1.2) edge=mid;
			else lo=mid;
		}
	}
	float radial=smoothstep(-.18,min(1.9,width*.83),wall-d);
	float coverage=mix(radial,.69,surface);
	float fade=smoothstep(min(20.,radius*.4),radius,d+haze*max(0.,d-20.)*.23);
	float visible=min(rim,smoothstep(.03,1.,edge));
	return open*(1.-fade)*mix(1.,visible*coverage,smoothstep(.9,2.9,d));
}

// Both layers are anchored in the world. The projection deliberately ignores
// unseen relief; moving the camera cannot paint silhouettes into the mist.
float vapor(vec2 ground){
	vec2 t=drift_time*vec2(.115,-.071);
	vec2 curl=vec2(mist(ground*.115+t*.15),mist(ground.yx*.102+17.3-t*.14))-.5;
	vec2 q=(ground+t+curl*3.1)*vec2(.146,.22);
	float cloud=mist(q)*.48;
	q=mat2(vec2(1.63,1.12),vec2(-1.12,1.63))*q;
	cloud+=mist(q-t*.43)*.27;
	cloud+=mist(q*2.08+curl*1.6+t*.26)*.16;
	cloud+=mist(q*4.37-t*.66)*.09;
	return smoothstep(.12,.89,cloud);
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
	float cloud=soft_fog ? vapor(plane) : m;
	float light=0.;
	// A solid face seen head-on should remain readable even though the
	// samples immediately behind it are dark.
	float surface=smoothstep(.85,2.5,p.y);
	for(int i=0;i<3;i++){
		if (soft_fog) {
			light=max(light,veil_visibility(p.xz-eyes[i],i,cloud,surface));
		} else {
			light=max(light,visibility(p.xz-eyes[i],i,m,surface));
		}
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
	if (soft_fog) {
		// Blend the recorded ground independently of live colour. A remembered
		// patch must not reveal a present-day object when it leaves direct sight.
		vec2 mem=p.xz/500.;
		vec2 h=vec2(.0016,0.);
		float neighbors=texture(memory_map,mem+h).r+texture(memory_map,mem-h).r
			+texture(memory_map,mem+h.yx).r+texture(memory_map,mem-h.yx).r;
		float history=texture(memory_map,mem).r*(.36+.16*neighbors);
		history*=1.-smoothstep(1.25,4.,p.y);
		float billow=cloud*.73+m*.27;
		vec3 fog=mix(vec3(.0015,.003,.008),vec3(.012,.026,.046),billow*billow);
		fog+=history*tint*mix(.68,1.08,billow);
		float fringe=4.*light*(1.-light);
		fog+=vec3(.028,.065,.09)*fringe*(.21+billow);
		ALBEDO=fog;
	}
	ALPHA=1.-light;
}
