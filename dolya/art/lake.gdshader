shader_type spatial;
render_mode cull_disabled, unshaded, fog_disabled;

uniform float clock = 0.0;
uniform vec2 outline[22];
varying vec2 world;

float hash(vec2 p) {
	p = fract(p * vec2(.1031, .11369));
	p += dot(p, p.yx+19.19);
	return fract((p.x+p.y)*p.x);
}

float noise(vec2 p) {
	vec2 i=floor(p);
	vec2 u=fract(p);
	u=u*u*(3.0-2.0*u);
	return mix(mix(hash(i),hash(i+vec2(1.,0.)),u.x),
		mix(hash(i+vec2(0.,1.)),hash(i+vec2(1.,1.)),u.x),u.y);
}

float segment(vec2 p,vec2 a,vec2 b) {
	vec2 ab=b-a;
	return length(p-a-ab*clamp(dot(p-a,ab)/dot(ab,ab),0.,1.));
}
void vertex() {
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
}
void fragment() {
	float t=clock;
	vec2 p=world;
	float d=10.0;
	for(int i=0;i<22;i++) {
		d=min(d,segment(p,outline[i],outline[(i+1)%22]));
	}
	float sh=segment(p+vec2(.15,-.06),vec2(-2.58,-3.95),vec2(3.38,4.0));
	float w=noise(p*vec2(1.32,2.52)+t*.12);
	float m=noise(p*.73-vec2(t*.06,t*.13));
	float r=noise(p*vec2(2.94,14.)+2.*w-t*.32);
	float depth=d*.76+.23*m+.13*w;
	vec3 color=mix(vec3(.021,.444,.37),vec3(.006,.126,.166),smoothstep(.0,1.67,depth));
	color=mix(color,vec3(.006,.052,.098),smoothstep(1.55,3.8,depth));
	color*=.66+.23*w+.21*m+.10*r;
	color+=vec3(.012,.065,.074)*m*smoothstep(.57,.98,r);
	float curl=d+w*.106+.05*r+.03*sin(t*1.6+p.x*4.);
	float crest=(1.-smoothstep(.0,.046,abs(curl-.19)))*.83+(1.-smoothstep(.0,.024,abs(curl-.32)))*.36;
	color+=vec3(.26,.65,.52)*crest*(.42+.58*w);
	color+=vec3(.069,.27,.25)*smoothstep(.77,.91,r)*smoothstep(.37,.84,w);
	color+=vec3(.079,.295,.25)*max(0.,1.-length(p-vec2(-3.64,1.))*.66);
	color*=.53+.47*smoothstep(.66,1.52,sh);
	ALBEDO=color;
}

